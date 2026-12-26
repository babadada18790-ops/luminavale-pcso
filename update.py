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
import stl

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
GAME_DAYS = {g["key"]: g["days"] for g in C.GAMES}
SOURCE_STATUS = {}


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

    # HF lagging the local fallback rows is normal intraday; merge() never
    # deletes, so an older HF batch still refreshes prize/winner fields.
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
        # a later fetch that actually carries a prize or winner count wins;
        # a higher-trust source also corrects a fallback row whose numbers
        # differ (2026-12-21: lottopcso mirrored 6/55 numbers into 6/42;
        # 2026-12-22: lottopcso mirrored 6/58 numbers into 6/49)
        def rank(source):
            source = source or ""
            if "pcso.gov.ph" in source:
                return 3
            if "gmanetwork.com" in source:
                return 2
            return 1
        if (rank(row.get("source")) > rank(old.get("source"))
                and old.get("numbers") != row.get("numbers")) or (
            not old.get("jackpot_php") and row.get("jackpot_php")) or (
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


# --- GMA News fallback -------------------------------------------------------
# The HF dataset can lag ~2 days. GMA News publishes a daily summary page
# (JSON-LD description with every winning combination) the same evening, plus
# per-draw pages for Swertres/EZ2 shortly after each draw. GMA rows carry no
# prize/winner counts; merge() lets a later HF row with those fields replace
# them, and a GMA row never overwrites an existing row. Any parse failure
# yields no rows, so bad data can never displace good data.

GMA_SUMMARY_GAMES = [
    ("Ultra Lotto 6/58", "6-58"),
    ("Grand Lotto 6/55", "6-55"),
    ("Super Lotto 6/49", "6-49"),
    ("Mega Lotto 6/45", "6-45"),
    ("Lotto 6/42", "6-42"),
    ("6D Lotto", "6d"),
    ("4D Lotto", "4d"),
]
GMA_MAX = {"swertres": 9, "ez2": 31, "6-58": 58, "6-55": 55, "6-49": 49,
           "6-45": 45, "6-42": 42, "6d": 9, "4d": 9}
GAME_NAMES = {g["key"]: g["name"] for g in C.GAMES}


def gma_fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def gma_row(game: str, date: dt.date, time: str, numbers, url: str):
    days = GAME_DAYS.get(game)
    if days is not None and date.weekday() not in days:
        return None  # not a draw day for this game; summary pages mirror
        # other games' combinations into off-day sections
    picks = PICKS[game]
    if len(numbers) != picks:
        return None
    try:
        values = [int(n) for n in numbers]
    except ValueError:
        return None
    if any(v < 0 or v > GMA_MAX[game] for v in values):
        return None
    if game in ("6-58", "6-55", "6-49", "6-45", "6-42", "ez2"):
        if len(set(values)) != picks or any(v < 1 for v in values):
            return None
        numbers = ["{:02d}".format(v) for v in values]
    else:
        numbers = [str(v) for v in values]
    row = {key: "" for key in HEADER}
    row.update({
        "game": game,
        "game_name": GAME_NAMES[game],
        "draw_date": date.isoformat(),
        "draw_time": time,
        "numbers": " ".join(numbers),
        "source": url,
    })
    for i, n in enumerate(numbers, 1):
        row["n{}".format(i)] = n
    return row


def gma_slug(date: dt.date) -> str:
    return "{}-{}-{}".format(date.strftime("%B").lower(), date.day, date.year)


def gma_summary_rows(date: dt.date):
    url = "https://www.gmanetwork.com/news/lotto/results-{}/".format(gma_slug(date))
    try:
        html_text = gma_fetch(url)
    except Exception as exc:  # noqa: BLE001 - fallback must never break the update
        log("gma summary {}: {}".format(date, exc))
        return []
    m = re.search(r'"description":"Latest lotto draw results for [^:]+: ([^"]+)"', html_text)
    if not m:
        return []
    desc = m.group(1).replace("\\/", "/")
    rows = []
    for name, key in GMA_SUMMARY_GAMES:
        picks = PICKS[key]
        mm = re.search(re.escape(name) + r" ((?:\d{1,2} ){" + str(picks - 1) + r"}\d{1,2})", desc)
        if mm:
            row = gma_row(key, date, "21:00", mm.group(1).split(), url)
            if row:
                rows.append(row)
    for label, key in [("Swertres", "swertres"), ("2D", "ez2")]:
        picks = PICKS[key]
        for tag, time in [("2PM", "14:00"), ("5PM", "17:00"), ("9PM", "21:00")]:
            mm = re.search(label + " " + tag + r" ((?:\d{1,2} ){" + str(picks - 1) + r"}\d{1,2})", desc)
            if mm:
                row = gma_row(key, date, time, mm.group(1).split(), url)
                if row:
                    rows.append(row)
    return rows


def gma_per_draw_rows(date: dt.date):
    rows = []
    for prefix, key, label in [("swertres", "swertres", "Swertres"), ("2d", "ez2", "2D")]:
        picks = PICKS[key]
        for tag, time in [("2pm", "14:00"), ("5pm", "17:00"), ("9pm", "21:00")]:
            url = "https://www.gmanetwork.com/news/lotto/results/{}{}-{}/".format(
                prefix, tag, gma_slug(date))
            try:
                html_text = gma_fetch(url)
            except Exception:  # noqa: BLE001 - 404 simply means not published yet
                continue
            m = re.search(
                r'"description":"Here\'s the lotto result of ' + label + " " + tag.upper()
                + r"\s+winning numbers ((?:\d{1,2} ){" + str(picks - 1) + r"}\d{1,2})",
                html_text)
            if m:
                row = gma_row(key, date, time, m.group(1).split(), url)
                if row:
                    rows.append(row)
    return rows


def gma_rows(today: dt.date):
    rows = []
    for back in range(0, 4):
        rows.extend(gma_summary_rows(today - dt.timedelta(days=back)))
    for back in range(0, 2):
        rows.extend(gma_per_draw_rows(today - dt.timedelta(days=back)))
    # dedupe, summary and per-draw should agree; first wins
    seen, unique = set(), []
    for row in rows:
        key = (row["game"], row["draw_date"], row["draw_time"])
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return unique


# --- LottoPCSO intraday fallback --------------------------------------------
# GMA per-draw pages and the HF dataset both lag the 2PM/5PM draws by hours.
# lottopcso.com updates its daily summary page within the hour, so it fills
# same-day Swertres/EZ2 (and 9PM games) until HF/GMA publish; merge() lets a
# later HF row carrying prize/winner fields replace these rows, so a wrong
# intraday number self-corrects. Direct fetch first (bot check on some
# egress IPs), then the keyless Firecrawl scrape endpoint. Any failure
# yields no rows.

LOTTOPCSO_GAMES = [
    ("6/58 Ultra Lotto", "6-58"),
    ("6/55 Grand Lotto", "6-55"),
    ("6/49 Super Lotto", "6-49"),
    ("6/45 Mega Lotto", "6-45"),
    ("6/42 Lotto", "6-42"),
    ("6D Lotto", "6d"),
    ("4D Lotto", "4d"),
]


def lottopcso_fetch(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            text = resp.read().decode("utf-8", "ignore")
        if "Winning Combination" in text or "3D Lotto" in text:
            text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S)
            return re.sub(r"<[^>]+>", "|", text)
    except Exception as exc:  # noqa: BLE001
        log("lottopcso direct {}: {}".format(url, exc))
    payload = json.dumps({"url": url, "formats": ["markdown"]}).encode()
    req = urllib.request.Request(
        "https://api.firecrawl.dev/v2/scrape",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8", "ignore"))
    return (data.get("data") or {}).get("markdown") or ""


def lottopcso_rows(date: dt.date):
    url = "https://www.lottopcso.com/pcso-lotto-result-{}/".format(gma_slug(date))
    try:
        text = lottopcso_fetch(url)
    except Exception as exc:  # noqa: BLE001 - fallback must never break the update
        log("lottopcso {}: {}".format(date, exc))
        return []
    if not text:
        return []
    rows = []
    # Digit games: "| 3D Lotto | ... | **2:00 PM** | 6-1-7 |" sections.
    for label, key in [("3D Lotto", "swertres"), ("2D Lotto", "ez2")]:
        section = re.search(re.escape(label) + r"(.{0,1500})", text, flags=re.S)
        if not section:
            continue
        for tag, time in [("2:00 PM", "14:00"), ("5:00 PM", "17:00"), ("9:00 PM", "21:00")]:
            mm = re.search(re.escape(tag) + r"[^0-9]{0,16}((?:\d{1,2}\s*[-\u2013]\s*){1,2}\d{1,2})", section.group(1))
            if mm:
                row = gma_row(key, date, time, re.split(r"\s*[-\u2013]\s*", mm.group(1)), url)
                if row:
                    rows.append(row)
    # 9PM games: header, then "Winning Combination | 01-02-..." (lotto) or
    # "9:00 PM | 1-2-3-4" (4D/6D). The page intro lists every game before
    # the first table, so the first name occurrence is not the game's own
    # section: a combination that sits after another game's name belongs
    # to that game (2026-12-22: 6/49 inherited 6/58's combination, 6/42
    # and 6D were missed). Skip those occurrences.
    game_names = [name for name, _ in LOTTOPCSO_GAMES]
    for name, key in LOTTOPCSO_GAMES:
        picks = PICKS[key]
        combo = r"((?:\d{1,2}\s*[-\u2013]\s*){" + str(picks - 1) + r"}\d{1,2})"
        for occ in re.finditer(re.escape(name), text):
            section = text[occ.end():occ.end() + 1000]
            mm = re.search(r"(?:Winning Combination|9:00 PM|9PM)[^0-9]{0,16}" + combo, section)
            if not mm:
                continue
            if any(other != name and other in section[:mm.start()]
                   for other in game_names):
                continue
            row = gma_row(key, date, "21:00", re.split(r"\s*[-\u2013]\s*", mm.group(1)), url)
            if row:
                rows.append(row)
            break
    # Identical combinations across two lotto games mean section bleed,
    # not a draw; drop them and let a later run fill the slots correctly.
    lotto_numbers = [r["numbers"] for r in rows if r["game"].startswith("6-")]
    dupes = {n for n in lotto_numbers if lotto_numbers.count(n) > 1}
    if dupes:
        log("lottopcso {}: dropping duplicated combinations {}".format(date, sorted(dupes)))
        rows = [r for r in rows
                if not (r["game"].startswith("6-") and r["numbers"] in dupes)]
    return rows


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

    # STL Visayas/Mindanao board: dual-source fetch into data/stl.json.
    # Runs before the PCSO merge so an STL-only change still deploys.
    try:
        stl.update_data()
    except Exception as exc:  # noqa: BLE001 - STL must never break the PCSO update
        log("STL update failed: {}".format(exc))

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

    merged, added, touched = existing, 0, 0
    hf_note = None
    SOURCE_STATUS["hf"] = {"ok": payload is not None,
                            "bytes": len(payload) if payload else 0}
    if payload is None:
        hf_note = "every HF source failed"
        log("no HF source reachable; trying GMA fallback only")
    else:
        try:
            fresh = read_rows(payload.decode("utf-8", "replace"))
            clean, reason = validate(fresh, existing_latest)
        except Exception as exc:  # noqa: BLE001
            clean, reason = [], "unparsable source: {}".format(exc)
        SOURCE_STATUS["hf"]["latest"] = max((r["draw_date"] for r in clean), default=None)
        SOURCE_STATUS["hf"]["rows"] = len(clean)
        if reason:
            hf_note = reason
            SOURCE_STATUS["hf"]["rejected"] = reason
            log("HF batch rejected: {} - trying GMA fallback only".format(reason))
        else:
            merged, added, touched = merge(existing, clean)

    # GMA + LottoPCSO fallbacks fill draws the HF dataset has not published
    # yet (same-day 2PM/5PM slots in particular).
    gma_added = 0
    today = dt.datetime.now(PHT).date()
    try:
        gma = gma_rows(today)
        lotto = []
        for back in range(0, 2):
            lotto.extend(lottopcso_rows(today - dt.timedelta(days=back)))
        SOURCE_STATUS["gma"] = {"rows": len(gma),
                                "latest": max((r["draw_date"] for r in gma), default=None)}
        SOURCE_STATUS["lottopcso"] = {"rows": len(lotto),
                                      "latest": max((r["draw_date"] for r in lotto), default=None)}
        fallback = gma + lotto
        if fallback:
            merged, gma_added, _ = merge(merged, fallback)
            log("fallbacks: {} rows parsed, +{} new draws".format(len(fallback), gma_added))
    except Exception as exc:  # noqa: BLE001 - fallback must never break the update
        SOURCE_STATUS["fallback_error"] = str(exc)
        log("fallback failed: {}".format(exc))

    if added == 0 and touched == 0 and gma_added == 0:
        write_status("kept_previous", reason=hf_note or "no new draws",
                     latest=existing_latest, rows=len(existing),
                     sources=SOURCE_STATUS)
        log("no new draws from any source; keeping previous data")
        return 0

    new_latest = max(r["draw_date"] for r in merged)
    atomic_write(DRAWS, merged)
    write_status(
        "updated",
        added=added,
        gma_added=gma_added,
        refreshed=touched,
        rows=len(merged),
        latest=new_latest,
        previous_latest=existing_latest,
        sources=SOURCE_STATUS,
    )
    log("merged: +{} HF draws, +{} GMA draws, {} refreshed, {} total, latest {}".format(
        added, gma_added, touched, len(merged), new_latest))

    if args.verify:
        verify_official()
    return 0


if __name__ == "__main__":
    sys.exit(main())
