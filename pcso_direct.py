#!/usr/bin/env python3
"""Direct PCSO source for luminavale.com (single-draw merge path).

Fetches the official PCSO results page (pcso.gov.ph/SearchLottoResult.aspx),
parses the latest-results table, and merges only the draws it carries into
data/draws.csv. The Hugging Face dataset remains the primary source; this
module is the fast path that closes the 9-17 hour upstream lag.

Design constraints (do not break them):
  * Never touches update.validate() or the full-dataset path. Single draws
    are validated per row by validate_single() below, independently.
  * Never overwrites a draw the HF dataset already carries with different
    numbers. A (game, date, time) key that exists locally with different
    numbers is a CONFLICT: the PCSO row is dropped and reported.
  * Never writes a future-dated draw, and only merges draws dated today or
    yesterday (PHT). History belongs to the HF path.
  * A blocked/unreachable PCSO page is NOT fatal: exit code 0 with
    blocked=true in the status file, so the scheduled HF workflow keeps
    working. Exit 1 is reserved for local errors (unreadable draws.csv).

    python3 pcso_direct.py              # fetch PCSO, merge new draws
    python3 pcso_direct.py --dry-run    # parse + report, write nothing

Exit codes: 0 ok (merged / nothing new / PCSO blocked), 1 local error.
Status is written to data/pcso-direct-status.json; when GITHUB_OUTPUT is
set, `changed`, `blocked` and `added` are exported for the workflow.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import content as C
import update as U

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DRAWS = DATA_DIR / "draws.csv"
STATUS = DATA_DIR / "pcso-direct-status.json"
PHT = dt.timezone(dt.timedelta(hours=8))

PCSO_URL = "https://www.pcso.gov.ph/SearchLottoResult.aspx"
PCSO_SOURCE = "https://www.pcso.gov.ph/SearchLottoResult.aspx"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# PCSO table label -> (site game key, draw time). Labels copied from the
# live page (verified against a 2026-12-04 capture of SearchLottoResult.aspx).
LABEL_MAP = {
    "Ultra Lotto 6/58": ("6-58", "21:00"),
    "Grand Lotto 6/55": ("6-55", "21:00"),
    "Superlotto 6/49": ("6-49", "21:00"),
    "Megalotto 6/45": ("6-45", "21:00"),
    "Lotto 6/42": ("6-42", "21:00"),
    "6D Lotto": ("6d", "21:00"),
    "4D Lotto": ("4d", "21:00"),
    "3D Lotto 2PM": ("swertres", "14:00"),
    "3D Lotto 5PM": ("swertres", "17:00"),
    "3D Lotto 9PM": ("swertres", "21:00"),
    "2D Lotto 2PM": ("ez2", "14:00"),
    "2D Lotto 5PM": ("ez2", "17:00"),
    "2D Lotto 9PM": ("ez2", "21:00"),
}

# Valid number range per game (inclusive). EZ2 is 1-31, digit games 0-9.
RANGES = {
    "6-58": (1, 58),
    "6-55": (1, 55),
    "6-49": (1, 49),
    "6-45": (1, 45),
    "6-42": (1, 42),
    "6d": (0, 9),
    "4d": (0, 9),
    "swertres": (0, 9),
    "ez2": (1, 31),
}

# draws.csv pads 6-number games and EZ2 to two digits, digit games not.
PADDED = {"6-58", "6-55", "6-49", "6-45", "6-42", "ez2"}

PICKS = {g["key"]: g["picks"] for g in C.GAMES}
GAME_NAME = {g["key"]: g["name"] for g in C.GAMES}


def log(msg: str) -> None:
    print("[pcso-direct] " + msg, flush=True)


def fetch_pcso(attempts: int = 3, timeout: int = 30) -> bytes:
    """Return the raw page, or raise RuntimeError('blocked: ...')."""
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(
                PCSO_URL,
                headers={
                    "User-Agent": UA,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
            text = body.decode("utf-8", "ignore")
            if resp.status == 403 or "Access Denied" in text[:2000]:
                raise RuntimeError("blocked: HTTP {} (Access Denied)".format(resp.status))
            if len(body) < 5_000:
                raise RuntimeError("blocked: suspiciously short page ({} bytes)".format(len(body)))
            return body
        except RuntimeError:
            raise
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            last_error = exc
            log("attempt {}/{} failed: {}".format(attempt, attempts, exc))
            if isinstance(exc, urllib.error.HTTPError) and exc.code == 403:
                raise RuntimeError("blocked: HTTP 403 from PCSO (Akamai)")
            if attempt < attempts:
                time.sleep(5 * attempt)
    raise RuntimeError("unreachable: {}".format(last_error))


def parse_pcso_html(html_text: str):
    """Parse the latest-results table into raw row dicts.

    Returns a list of dicts with keys: game, draw_date (ISO), draw_time,
    numbers (list of int), jackpot_php (str), winners (str). Rows whose
    label is unknown or whose cells do not parse are skipped and counted.
    """
    rows = []
    skipped = 0
    tables = re.findall(r"<table[^>]*>(.*?)</table>", html_text, re.S | re.I)
    for table in tables:
        if "LOTTO GAME" not in table.upper():
            continue
        cells = re.findall(r"<td[^>]*>(.*?)</td>", table, re.S | re.I)
        cells = [re.sub(r"<[^>]+>", "", c).strip() for c in cells]
        for i in range(0, len(cells) - 4, 5):
            label, combo, date_s, jackpot_s, winners_s = cells[i : i + 5]
            mapped = LABEL_MAP.get(label)
            if not mapped:
                skipped += 1
                continue
            game, draw_time = mapped
            m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})$", date_s.strip())
            if not m:
                skipped += 1
                continue
            month, day, year = (int(x) for x in m.groups())
            try:
                draw_date = dt.date(year, month, day).isoformat()
            except ValueError:
                skipped += 1
                continue
            parts = [p for p in combo.replace(",", " ").split("-") if p.strip() != ""]
            try:
                numbers = [int(p) for p in parts]
            except ValueError:
                skipped += 1
                continue
            jackpot = jackpot_s.replace(",", "").strip()
            winners = winners_s.replace(",", "").strip()
            rows.append(
                {
                    "game": game,
                    "draw_date": draw_date,
                    "draw_time": draw_time,
                    "numbers": numbers,
                    "jackpot_php": jackpot,
                    "winners": winners,
                }
            )
    return rows, skipped


def validate_single(row, today: dt.date):
    """Per-draw validation. Returns an error string, or None when usable."""
    game = row["game"]
    if game not in PICKS:
        return "unknown game {}".format(game)
    if len(row["numbers"]) != PICKS[game]:
        return "expected {} numbers, got {}".format(PICKS[game], len(row["numbers"]))
    lo, hi = RANGES[game]
    if not all(lo <= n <= hi for n in row["numbers"]):
        return "number out of range {}-{}: {}".format(lo, hi, row["numbers"])
    try:
        d = dt.date.fromisoformat(row["draw_date"])
    except ValueError:
        return "bad date {}".format(row["draw_date"])
    if d > today:
        return "future date {}".format(row["draw_date"])
    if d < today - dt.timedelta(days=1):
        return "too old {}".format(row["draw_date"])
    if row["jackpot_php"] and not re.match(r"^\d+(\.\d+)?$", row["jackpot_php"]):
        return "bad jackpot {}".format(row["jackpot_php"])
    if row["winners"] and not row["winners"].isdigit():
        return "bad winners {}".format(row["winners"])
    return None


def to_draw_row(row) -> dict:
    game = row["game"]
    nums = ["{:02d}".format(n) if game in PADDED else str(n) for n in row["numbers"]]
    out = {key: "" for key in U.HEADER}
    out.update(
        {
            "game": game,
            "game_name": GAME_NAME[game],
            "draw_date": row["draw_date"],
            "draw_time": row["draw_time"],
            "numbers": " ".join(nums),
            "jackpot_php": row["jackpot_php"],
            "winners": row["winners"],
            "source": PCSO_SOURCE,
        }
    )
    for i, n in enumerate(nums, start=1):
        out["n{}".format(i)] = n
    return out


def write_status(status: str, **extra) -> None:
    payload = {
        "status": status,
        "checked_at_pht": dt.datetime.now(PHT).isoformat(timespec="seconds"),
    }
    payload.update(extra)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def set_output(name: str, value) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("{}={}\n".format(name, value))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="parse + report, write nothing")
    args = ap.parse_args()

    today = dt.datetime.now(PHT).date()
    if not DRAWS.is_file():
        write_status("error", reason="data/draws.csv missing")
        log("data/draws.csv not found; nothing to merge into")
        return 1

    try:
        body = fetch_pcso()
    except RuntimeError as exc:
        write_status("blocked", reason=str(exc), latest=None)
        set_output("blocked", "true")
        set_output("changed", "false")
        set_output("added", 0)
        log("PCSO source unavailable ({}); keeping HF path as fallback".format(exc))
        return 0

    parsed, skipped = parse_pcso_html(body.decode("utf-8", "ignore"))
    log("parsed {} rows from PCSO page ({} skipped)".format(len(parsed), skipped))
    if not parsed:
        write_status("blocked", reason="PCSO page returned no recognizable result rows (layout changed?)")
        set_output("blocked", "true")
        set_output("changed", "false")
        set_output("added", 0)
        return 0

    existing = U.read_rows(DRAWS.read_text(encoding="utf-8"))
    index = {(r["game"], r["draw_date"], r["draw_time"][:5]): r for r in existing}

    fresh, rejected, conflicts = [], [], []
    for row in parsed:
        err = validate_single(row, today)
        if err:
            rejected.append("{} {} {}: {}".format(row["game"], row["draw_date"], row["draw_time"], err))
            continue
        key = (row["game"], row["draw_date"], row["draw_time"])
        old = index.get(key)
        new_row = to_draw_row(row)
        if old is not None and old["numbers"] != new_row["numbers"]:
            conflicts.append(
                "{} {} {}: local '{}' vs PCSO '{}' - kept local".format(
                    row["game"], row["draw_date"], row["draw_time"], old["numbers"], new_row["numbers"]
                )
            )
            continue
        fresh.append(new_row)
    for msg in rejected:
        log("rejected: " + msg)
    for msg in conflicts:
        log("CONFLICT: " + msg)

    if args.dry_run:
        log("dry-run: {} mergeable rows, {} rejected, {} conflicts".format(len(fresh), len(rejected), len(conflicts)))
        return 0

    merged, added, touched = U.merge(existing, fresh)
    if added == 0 and touched == 0:
        write_status("no_change", rows=len(merged), parsed=len(parsed), rejected=len(rejected), conflicts=len(conflicts))
        set_output("blocked", "false")
        set_output("changed", "false")
        set_output("added", 0)
        log("no new draws from PCSO")
        return 0

    U.atomic_write(DRAWS, merged)
    new_latest = max(r["draw_date"] for r in merged)
    write_status(
        "updated",
        added=added,
        refreshed=touched,
        rows=len(merged),
        latest=new_latest,
        rejected=len(rejected),
        conflicts=len(conflicts),
    )
    set_output("blocked", "false")
    set_output("changed", "true")
    set_output("added", added)
    log("merged from PCSO: +{} new draws, {} refreshed, {} total".format(added, touched, len(merged)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
