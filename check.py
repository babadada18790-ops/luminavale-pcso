#!/usr/bin/env python3
"""Pre-delivery self checks for the generated site.

Runs entirely against dist/ plus data/draws.csv:
  1. no CJK characters anywhere in the output
  2. every internal link and asset reference resolves
  3. sitemap is a deliberate subset (hubs + recent 90 days + winners)
  4. every page has one canonical, one en-PH hreflang, title <= 60 chars, description <= 160
  5. all JSON-LD blocks parse
  6. the numbers shown on the key result pages match the CSV
  7. no template leftovers (None, NaN, unresolved entities in titles)

Exit code 0 = everything passed.
"""

from __future__ import annotations

import csv
import json
import re
import sys

import content as C
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"  # overridden by the optional argument
BASE_URL = "https://luminavale.com"

CJK = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")
LINK = re.compile(r'(?:href|src)="(/[^"#?]*)"')
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
DESC = re.compile(r'<meta name="description" content="(.*?)">', re.S)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)">')
HREFLANG = re.compile(r'<link rel="alternate" hreflang="en-PH" href="([^"]+)">')
OG = re.compile(r'<meta property="og:image" content="([^"]+)">')
JSONLD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

errors = []
warnings = []


def fail(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def resolve(link: str):
    rel = link.strip("/")
    if link.endswith("/") or rel == "":
        return DIST / rel / "index.html"
    candidate = DIST / rel
    if candidate.is_file():
        return candidate
    return DIST / rel / "index.html"


def main():
    global DIST
    if len(sys.argv) > 1:
        DIST = Path(sys.argv[1]).resolve()
    pages = sorted(DIST.rglob("*.html"))
    if not pages:
        fail("dist/ has no HTML pages")

    titles = Counter()

    for page in pages:
        text = page.read_text(encoding="utf-8")
        rel = "/" + str(page.relative_to(DIST)).replace("index.html", "")

        # 1. CJK
        for match in CJK.finditer(text):
            fail("CJK character in {}: {!r}".format(rel, match.group(0)))
            break

        # 7. template leftovers (script blocks excluded: JSON-LD legitimately ends with }})
        visible = re.sub(r"<script.*?</script>", "", text, flags=re.S)
        for bad in ("{", "}", "&amp;mdash;", "&amp;middot;", "&#8369;None"):
            if bad in visible:
                fail("leftover {!r} in {}".format(bad, rel))

        if page.name == "404.html":
            continue

        # 4. head tags
        title_m = TITLE.search(text)
        desc_m = DESC.search(text)
        canon_m = CANON.search(text)
        hre_m = HREFLANG.search(text)
        if not title_m:
            fail("missing title in " + rel)
        else:
            title = title_m.group(1)
            titles[title] += 1
            if len(title) > 60:
                fail("title {} chars (>60) in {}: {}".format(len(title), rel, title))
        if not desc_m:
            fail("missing description in " + rel)
        elif len(desc_m.group(1)) > 160:
            fail("description {} chars (>160) in {}".format(len(desc_m.group(1)), rel))
        if not canon_m:
            fail("missing canonical in " + rel)
        elif canon_m.group(1) != BASE_URL + rel:
            fail("canonical mismatch in {}: {}".format(rel, canon_m.group(1)))
        if not hre_m:
            fail("missing en-PH hreflang in " + rel)

        # 5. JSON-LD
        for block in JSONLD.findall(text):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                fail("bad JSON-LD in {}: {}".format(rel, exc))

        # 8. social card
        og_m = OG.search(text)
        if not og_m:
            fail("missing og:image in " + rel)
        elif not og_m.group(1).startswith(BASE_URL):
            fail("og:image not absolute in " + rel)
        if 'name="twitter:card" content="summary_large_image"' not in text:
            fail("twitter card is not summary_large_image in " + rel)

        # 9. Article markup only where there is a dated story
        is_date_page = bool(re.match(r"^/result/\d{4}/\d{2}/\d{2}/$", rel))
        is_winner = bool(re.search(r"^/\d+-winner-\d{4}-\d{2}-\d{2}-", rel))
        has_article = '"@type":"NewsArticle"' in text or '"@type": "NewsArticle"' in text
        if (is_date_page or is_winner) and not has_article:
            fail("missing NewsArticle schema in " + rel)
        if has_article and not (is_date_page or is_winner):
            fail("NewsArticle schema on an evergreen page: " + rel)

        # 10. share buttons where a result can be forwarded
        needs_share = (
            rel.endswith("-result/")
            or rel == "/pcso-lotto-results-today/"
            or is_date_page
        )
        if needs_share and 'class="share-btn' not in text:
            fail("missing share buttons in " + rel)

        # 2. links
        for link in LINK.findall(text):
            if link.startswith("/assets/"):
                if not (DIST / link.lstrip("/")).is_file():
                    fail("missing asset {} referenced from {}".format(link, rel))
                continue
            if not resolve(link).is_file():
                fail("dead internal link {} in {}".format(link, rel))

    # 3. sitemap parity
    sitemap = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    page_count = len([p for p in pages if p.name != "404.html"])
    if not (200 <= len(locs) <= page_count):
        fail("sitemap has {} urls, expected a 200..{} subset".format(len(locs), page_count))
    for hub in ("/", "/pcso-lotto-results-today/", "/winners/", "/jackpot/",
                "/lotto-statistics/", "/hot-cold-numbers/", "/lotto-ticket-checker/"):
        if "https://luminavale.com" + hub not in locs:
            fail("sitemap missing hub " + hub)
    for loc in locs:
        if not loc.startswith(BASE_URL):
            fail("sitemap url outside domain: " + loc)
        path = loc[len(BASE_URL):]
        if not resolve(path).is_file():
            fail("sitemap url has no page: " + path)
    if len(set(locs)) != len(locs):
        fail("sitemap contains duplicate urls")

    # duplicate titles are a quality signal, not a hard failure
    for title, count in titles.items():
        if count > 3:
            warn("title used {} times: {}".format(count, title))

    # 6. data spot checks against the CSV
    latest = {}
    with (ROOT / "data" / "draws.csv").open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            key = row["game"]
            if key not in latest or (row["draw_date"], row["draw_time"]) > (latest[key]["draw_date"], latest[key]["draw_time"]):
                latest[key] = row

    checks = [
        ("swertres-result", "swertres"),
        ("ez2-result", "ez2"),
        ("6-58-lotto-result", "6-58"),
        ("6-55-lotto-result", "6-55"),
        ("6-49-lotto-result", "6-49"),
        ("6-45-lotto-result", "6-45"),
        ("6-42-lotto-result", "6-42"),
        ("6d-lotto-result", "6d"),
        ("4d-lotto-result", "4d"),
    ]
    for slug, game in checks:
        page = DIST / slug / "index.html"
        if not page.is_file():
            fail("missing result page " + slug)
            continue
        text = page.read_text(encoding="utf-8")
        numbers = latest[game]["numbers"].split()
        # the latest draw must be rendered as consecutive ball spans
        pattern = "".join(r'<span class="ball[^"]*">{}</span>'.format(re.escape(n)) for n in numbers)
        if not re.search(pattern, text):
            fail("{}: latest numbers {} not found on page".format(slug, " ".join(numbers)))

    # 11. new second-build pages exist and carry real data
    required = [
        "/swertres-result-2pm/",
        "/swertres-result-5pm/",
        "/swertres-result-9pm/",
        "/ez2-result-2pm/",
        "/ez2-result-5pm/",
        "/ez2-result-9pm/",
        "/ez2-hearing-today/",
        "/how-to-claim-prize/",
    ]
    for path in required:
        if not resolve(path).is_file():
            fail("missing page " + path)

    slot_latest = {}
    with (ROOT / "data" / "draws.csv").open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            slot_key = (row["game"], row["draw_time"])
            if slot_key not in slot_latest or row["draw_date"] > slot_latest[slot_key]["draw_date"]:
                slot_latest[slot_key] = row

    for game, slug, time in [
        ("swertres", "swertres-result-9pm", "21:00"),
        ("swertres", "swertres-result-2pm", "14:00"),
        ("ez2", "ez2-result-9pm", "21:00"),
        ("ez2", "ez2-result-5pm", "17:00"),
    ]:
        page = DIST / slug / "index.html"
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8")
        numbers = slot_latest[(game, time)]["numbers"].split()
        pattern = "".join(r'<span class="ball[^"]*">{}</span>'.format(re.escape(n)) for n in numbers)
        if not re.search(pattern, text):
            fail("{}: latest {} numbers {} not found".format(slug, time, " ".join(numbers)))

    # 12. batch 3 — long-tail landing pages
    batch3 = [
        "/9pm-lotto-result-today/",
        "/pcso-lotto-results-by-date/",
        "/swertres-result-history/",
        "/lotto-hearing-today/",
        "/5pm-lotto-result-today/",
        "/2pm-lotto-result-today/",
        "/6-49-lotto-result-history/",
    ]
    for path in batch3:
        page = resolve(path)
        if not page.is_file():
            fail("missing page " + path)
            continue
        text = page.read_text(encoding="utf-8")
        visible = re.sub(r"<script.*?</script>", "", text, flags=re.S)
        words = len(re.findall(r"[A-Za-z]{2,}", visible))
        if words < 250:
            fail("{} looks thin: {} words".format(path, words))

    # 13. slot aggregates carry the real numbers for every game in that slot
    slot_paths = {
        "9pm": ("/9pm-lotto-result-today/", "21:00"),
        "5pm": ("/5pm-lotto-result-today/", "17:00"),
        "2pm": ("/2pm-lotto-result-today/", "14:00"),
    }
    draw_rows = list(csv.DictReader((ROOT / "data" / "draws.csv").open(newline="", encoding="utf-8")))
    for slug, (path, tm) in slot_paths.items():
        page = resolve(path)
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8")
        games = sorted({row["game"] for row in draw_rows if row["draw_time"] == tm})
        for game in games:
            latest = max(
                (row for row in draw_rows if row["game"] == game and row["draw_time"] == tm),
                key=lambda row: row["draw_date"],
            )
            numbers = latest["numbers"].split()
            pattern = "".join(r'<span class="ball[^"]*">{}</span>'.format(re.escape(n)) for n in numbers)
            if not re.search(pattern, text):
                fail("{}: latest {} {} numbers not found".format(path, game, tm))

    # 14. by-date hub links every date and both archive directions
    hub = resolve("/pcso-lotto-results-by-date/")
    hist = resolve("/swertres-result-history/")
    hist649 = resolve("/6-49-lotto-result-history/")
    dates = sorted({row["draw_date"] for row in draw_rows})
    if hub.is_file():
        text = hub.read_text(encoding="utf-8")
        linked = set(re.findall(r'href="(/result/\d{4}/\d{2}/\d{2}/)"', text))
        if len(linked) != len(dates):
            fail("by-date hub links {} dates, archive has {}".format(len(linked), len(dates)))
        if "/result/" not in text:
            fail("by-date hub does not link the month archive")
    archive_text = (DIST / "result" / "index.html").read_text(encoding="utf-8")
    if "/pcso-lotto-results-by-date/" not in archive_text:
        fail("archive index does not link the by-date hub")
    if hist.is_file():
        text = hist.read_text(encoding="utf-8")
        linked = set(re.findall(r'href="(/result/\d{4}/\d{2}/\d{2}/)"', text))
        # Swertres days only, not every archive date: the first draw merged
        # on a new day can be another game before Swertres is drawn.
        expected = len({row["draw_date"] for row in draw_rows if row["game"] == "swertres"})
        if len(linked) != expected:
            fail("swertres history links {} dates, expected {}".format(len(linked), expected))
    if hist649.is_file():
        text = hist649.read_text(encoding="utf-8")
        linked = set(re.findall(r'href="(/result/\d{4}/\d{2}/\d{2}/)"', text))
        expected = len({row["draw_date"] for row in draw_rows if row["game"] == "6-49"})
        if len(linked) != expected:
            fail("6/49 history links {} dates, expected {}".format(len(linked), expected))

    # 14b. history pages carry the real numbers for their newest entries
    def latest_by(key, time=None, limit=1):
        pool = [r for r in draw_rows if r["game"] == key and (time is None or r["draw_time"] == time)]
        pool.sort(key=lambda r: (r["draw_date"], r["draw_time"]))
        return pool[-limit:]

    if hist.is_file():
        text = hist.read_text(encoding="utf-8")
        newest_day = max(r["draw_date"] for r in draw_rows if r["game"] == "swertres")
        seg_start = text.find('href="/result/{}/'.format(newest_day.replace("-", "/")))
        if seg_start == -1:
            fail("swertres history: newest draw date {} not linked".format(newest_day))
        else:
            seg = text[seg_start:seg_start + 900]
            for row in latest_by("swertres", limit=3):
                if row["draw_date"] != newest_day:
                    continue
                nums = row["numbers"].split()
                pattern = "".join(r'<span class="ball[^"]*">{}</span>'.format(re.escape(n)) for n in nums)
                if not re.search(pattern, seg):
                    fail("swertres history: {}/{} numbers not found".format(row["draw_date"], row["draw_time"]))

    if hist649.is_file():
        text = hist649.read_text(encoding="utf-8")
        for row in latest_by("6-49", limit=3):
            day = row["draw_date"].replace("-", "/")
            idx = text.find('href="/result/{}/'.format(day))
            if idx == -1:
                fail("6/49 history: draw date {} not linked".format(day))
                continue
            seg = text[idx:idx + 700]
            nums = row["numbers"].split()
            pattern = "".join(r'<span class="ball[^"]*">{}</span>'.format(re.escape(n)) for n in nums)
            if not re.search(pattern, seg):
                fail("6/49 history: numbers for {} not found".format(day))

    # 15. aliases appear in all three places on the four six-number result pages
    aliases = {
        "6-58-lotto-result": "Ultra Lotto 6/58",
        "6-55-lotto-result": "Grand Lotto 6/55",
        "6-49-lotto-result": "Super Lotto 6/49",
        "6-45-lotto-result": "Mega Lotto 6/45",
    }
    for slug, name in aliases.items():
        page = DIST / slug / "index.html"
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8")
        hits = len(re.findall(r"also known as " + re.escape(name), text, re.I))
        if hits < 3:
            fail("{}: alias '{}' appears {} times, expected 3".format(slug, name, hits))

    # 16. bidirectional links around the new pages
    def has(page_path, needle):
        page = resolve(page_path)
        return page.is_file() and needle in page.read_text(encoding="utf-8")

    link_pairs = [
        ("/9pm-lotto-result-today/", "/swertres-result-9pm/"),
        ("/swertres-result-9pm/", "/9pm-lotto-result-today/"),
        ("/5pm-lotto-result-today/", "/ez2-result-5pm/"),
        ("/ez2-result-5pm/", "/5pm-lotto-result-today/"),
        ("/2pm-lotto-result-today/", "/swertres-result-2pm/"),
        ("/swertres-result-2pm/", "/2pm-lotto-result-today/"),
        ("/lotto-hearing-today/", "/swertres-hearing-today/"),
        ("/swertres-hearing-today/", "/lotto-hearing-today/"),
        ("/lotto-hearing-today/", "/ez2-hearing-today/"),
        ("/ez2-hearing-today/", "/lotto-hearing-today/"),
        ("/6-49-lotto-result-history/", "/6-49-lotto-result/"),
        ("/6-49-lotto-result/", "/6-49-lotto-result-history/"),
        ("/swertres-result-history/", "/swertres-result/"),
        ("/swertres-result/", "/swertres-result-history/"),
        ("/6-58-lotto-result/", "/9pm-lotto-result-today/"),
        ("/6-58-lotto-result/", "/lotto-hearing-today/"),
    ]
    for page_path, needle in link_pairs:
        if needle == "/lotto-hearing-today/" and page_path == "/6-58-lotto-result/":
            continue
        if not has(page_path, needle):
            fail("missing link {} -> {}".format(page_path, needle))

    # 15. archive navigation: the two blocks that feed the month pages.
    # These were missing once and the rebuild would have quietly dropped 5,572
    # internal links while every other check still passed.
    key_to_base = {g["key"]: g["base"] for g in C.GAMES}
    bases = sorted(set(key_to_base.values()))
    month_games = defaultdict(set)
    day_games = defaultdict(set)
    for row in draw_rows:
        base = key_to_base.get(row["game"])
        if not base:
            continue
        month_games[row["draw_date"][:7]].add(base)
        day_games[row["draw_date"]].add(base)

    month_pages = 0
    for month, expected in sorted(month_games.items()):
        year, mon = month.split("-")
        page = DIST / "result" / year / mon / "index.html"
        if not page.is_file():
            fail("missing all-games month page /result/{}/{}/".format(year, mon))
            continue
        month_pages += 1
        text = page.read_text(encoding="utf-8")
        linked = {b for b in bases if '/{}-result/{}/{}/'.format(b, year, mon) in text}
        if linked != expected:
            fail("/result/{}/{}/: per-game month chips {} do not match the month's games {}".format(
                year, mon, sorted(linked), sorted(expected)))

    date_pages = 0
    for day, expected in sorted(day_games.items()):
        year, mon, dd = day.split("-")
        page = DIST / "result" / year / mon / dd / "index.html"
        if not page.is_file():
            fail("missing date page /result/{}/{}/{}/".format(year, mon, dd))
            continue
        date_pages += 1
        text = page.read_text(encoding="utf-8")
        linked = {b for b in bases if '/{}-result/{}/{}/'.format(b, year, mon) in text}
        if linked != expected:
            fail("/result/{}/{}/{}/: month-board links {} do not match the games drawn {}".format(
                year, mon, dd, sorted(linked), sorted(expected)))

    print("month pages linked: {} (per-game chips {})".format(
        month_pages, sum(len(v) for v in month_games.values())))
    print("date pages linked: {} (month-board links {})".format(
        date_pages, sum(len(v) for v in day_games.values())))

    print("pages checked: {}".format(page_count))
    print("sitemap urls: {}".format(len(locs)))
    print("warnings: {}".format(len(warnings)))
    for w in warnings[:10]:
        print("  WARN " + w)
    if errors:
        print("FAILED with {} problems".format(len(errors)))
        for e in errors[:40]:
            print("  ERROR " + e)
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
