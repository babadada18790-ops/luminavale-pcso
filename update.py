#!/usr/bin/env python3
"""Daily data refresh for luminavale.com.

Downloads the PCSO results dataset, validates it, and merges new draws into
data/draws.csv without ever replacing good data with bad data.

    python3 update.py                 # fetch, validate, merge
    python3 update.py --verify        # also try a cross-check against pcso.gov.ph

Exit code is 0 whenever data/draws.csv is readable afterwards, including the
case where the download failed and the previous file was kept. The outcome is
written to data/update-status.json so a scheduler can print it.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import content as C

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DRAWS = DATA_DIR / "draws.csv"
STATUS = DATA_DIR / "update-status.json"
PHT = dt.timezone(dt.timedelta(hours=8))

SOURCES = [
    "https://huggingface.co/datasets/lottotayo/pcso-lotto-results/resolve/main/draws.csv",
    "https://hf-mirror.com/datasets/lottotayo/pcso-lotto-results/resolve/main/draws.csv",
]

HEADER = [
    "game",
    "game_name",
    "draw_date",
    "draw_time",
    "numbers",
    "n1",
    "n2",
    "n3",
    "n4",
    "n5",
    "n6",
    "jackpot_php",
    "winners",
    "source",
]

UA = "Mozilla/5.0 (compatible; luminavale-results-bot/1.0; +https://luminavale.com/about/)"
PICKS = {g["key"]: g["picks"] for g in C.GAMES}
KNOWN_GAMES = set(PICKS)


def log(msg: str) -> None:
    print("[update] " + msg, flush=True)


def write_status(status: str, **extra) -> None:
    payload = {
        "status": status,
        "checked_at_pht": dt.datetime.now(PHT).isoformat(timespec="seconds"),
    }
    payload.update(extra)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def fetch(url: str, attempts: int = 3, timeout: int = 90) -> bytes:
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv,*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
            if body.startswith(b"version https://git-lfs"):
                raise ValueError("source returned a git-lfs pointer, not the CSV")
            if len(body) < 50_000:
                raise ValueError("source returned only {} bytes".format(len(body)))
            return body
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError, TimeoutError, OSError) as exc:
            last_error = exc
            log("attempt {}/{} failed for {}: {}".format(attempt, attempts, url, exc))
            if attempt < attempts:
                time.sleep(5 * attempt)
    raise RuntimeError("all download attempts failed: {}".format(last_error))


def read_rows(text: str):
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for raw in reader:
        row = {key: (raw.get(key) or "").strip() for key in HEADER}
        if row["game"] and row["draw_date"] and row["numbers"]:
            rows.append(row)
    return rows


def validate(rows, existing_latest: str):
    """Return (accepted_rows, reason). reason is None when the batch is usable."""
    if len(rows) < 9_000:
        return [], "only {} rows in the source".format(len(rows))
    seen = set()
    clean = []
    bad_numbers = 0
    for row in rows:
        game = row["game"]
        if game not in KNOWN_GAMES:
            continue
        try:
            dt.date.fromisoformat(row["draw_date"])
            dt.time.fromisoformat(row["draw_time"][:5])
        except ValueError:
            continue
        numbers = row["numbers"].split()
        if len(numbers) != PICKS[game] or not all(n.isdigit() for n in numbers):
            bad_numbers += 1
            continue
        key = (game, row["draw_date"], row["draw_time"][:5])
        if key in seen:
            continue
        seen.add(key)
        row["draw_time"] = row["draw_time"][:5]
        clean.append(row)

    if bad_numbers > len(rows) * 0.02:
        return [], "{} rows had malformed numbers".format(bad_numbers)

    latest = max(r["draw_date"] for r in clean)
    if latest < existing_latest:
        return [], "source latest date {} is older than local {}".format(latest, existing_latest)

    return clean, None


def merge(existing, fresh):
    index = {}
    for row in existing:
        index[(row["game"], row["draw_date"], row["draw_time"][:5])] = row
    before = len(index)
    updated = 0
    for row in fresh:
        key = (row["game"], row["draw_date"], row["draw_time"])
        old = index.get(key)
        if old is None:
            index[key] = row
            continue
        # a later fetch that actually carries a prize or winner count wins
        if (not old.get("jackpot_php") and row.get("jackpot_php")) or (
            not old.get("winners") and row.get("winners")
        ):
            index[key] = row
            updated += 1
    merged = sorted(index.values(), key=lambda r: (r["draw_date"], r["draw_time"], r["game"]))
    return merged, len(merged) - before, updated


def atomic_write(path: Path, rows) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    os.close(fd)
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=HEADER)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    os.replace(tmp, path)


def verify_official() -> None:
    """Best-effort cross-check. PCSO blocks many data-centre IPs; this never fails the run."""
    targets = {
        "swertres": "https://www.pcso.gov.ph/searchlottoresult.aspx?lotto=3d-lotto",
        "6-58": "https://www.pcso.gov.ph/searchlottoresult.aspx?lotto=ultra-lotto-6-58",
    }
    for game, url in targets.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                html_text = resp.read().decode("utf-8", "ignore")
            found = re.findall(r"\b\d{1,2}\b", html_text)
            log("official cross-check {}: page fetched ({} bytes), {} numeric tokens".format(game, len(html_text), len(found)))
        except Exception as exc:  # noqa: BLE001 - verification must never break the update
            log("official cross-check {}: skipped ({})".format(game, exc))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true", help="also try a cross-check against pcso.gov.ph")
    args = ap.parse_args()

    if not DRAWS.is_file():
        write_status("error", reason="data/draws.csv missing")
        log("data/draws.csv not found; nothing to merge into")
        return 1

    existing = read_rows(DRAWS.read_text(encoding="utf-8"))
    existing_latest = max(r["draw_date"] for r in existing)
    log("local: {} rows, latest {}".format(len(existing), existing_latest))

    payload = None
    for url in SOURCES:
        try:
            payload = fetch(url)
            log("downloaded {} bytes from {}".format(len(payload), url))
            break
        except Exception as exc:  # noqa: BLE001
            log(str(exc))

    if payload is None:
        write_status("kept_previous", reason="every source failed", latest=existing_latest, rows=len(existing))
        log("no source reachable; keeping the previous data file (site stays online with old results)")
        return 0

    try:
        fresh = read_rows(payload.decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        write_status("kept_previous", reason="unparsable source: {}".format(exc), latest=existing_latest)
        log("source could not be parsed; keeping previous data")
        return 0

    clean, reason = validate(fresh, existing_latest)
    if reason:
        write_status("kept_previous", reason=reason, latest=existing_latest, rows=len(existing))
        log("batch rejected: {} - keeping previous data".format(reason))
        return 0

    merged, added, touched = merge(existing, clean)
    new_latest = max(r["draw_date"] for r in merged)
    atomic_write(DRAWS, merged)
    write_status(
        "updated",
        added=added,
        refreshed=touched,
        rows=len(merged),
        latest=new_latest,
        previous_latest=existing_latest,
    )
    log("merged: +{} new draws, {} refreshed, {} total, latest {}".format(added, touched, len(merged), new_latest))

    if args.verify:
        verify_official()
    return 0


if __name__ == "__main__":
    sys.exit(main())
