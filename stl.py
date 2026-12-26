#!/usr/bin/env python3
"""STL (Small Town Lottery) Visayas/Mindanao results for luminavale.com.

PCSO publishes no national STL result page: each area is drawn locally by
its authorised agent corporation (AAC). Numbers here are therefore only
published when at least TWO independent aggregator sources agree on the
same date, area and draw slot (verified 2026-12-26: PhilNews and The
Summit Express matched on every Cebu/Mandaue/Lapu-Lapu/Davao slot for
Dec 25 and Dec 26; LottoResulta and PCSO Lotto Hub matched on the other
Visayas/Mindanao areas). Luzon/NCR Pares numbers are deliberately NOT
published from those all-area collectors (one shared upstream dataset).
Luzon Pares for Batangas/Laguna/Quezon/Cavite IS published since
2026-12-27: stlupdate.com (dated archive rows) and stlpacode.online
(same-day board) are independent collectors and matched on every
Dec 26, 2026 slot (Batangas 08-21/39-17/36-29, Quezon 33-04/26-27/
26-25, Cavite 24-23/03-28/23-23; Laguna no draw, both agree), also
matching operator Facebook posts. Same >=2-vote rule per slot.

data/stl.json is the archive. update_data() (called from update.py on
every pipeline run) fetches today + yesterday, cross-checks, and merges
only agreed slots; a failed or disagreeing fetch leaves the archive
untouched, and pages always label the date their numbers belong to.
"""
from __future__ import annotations

import collections
import datetime as dt
import html as html_mod
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "stl.json"
PHT = dt.timezone(dt.timedelta(hours=8))
UA = "Mozilla/5.0 (compatible; luminavale-results-bot/1.0; +https://luminavale.com/about/)"

# slug, name, region, draw times (PHT, as published by the area operators)
AREAS = [
    ("lapu-lapu-city", "Lapu-Lapu City", "Visayas", ("10:30 AM", "3:00 PM", "7:00 PM")),
    ("mandaue-city", "Mandaue City", "Visayas", ("10:30 AM", "3:00 PM", "7:00 PM")),
    ("cebu-city", "Cebu City", "Visayas", ("10:30 AM", "3:00 PM", "7:00 PM")),
    ("cebu-province", "Cebu Province", "Visayas", ("10:30 AM", "3:00 PM", "7:00 PM")),
    ("negros-oriental", "Negros Oriental", "Visayas", ("10:30 AM", "3:00 PM", "7:00 PM")),
    ("bohol", "Bohol Province", "Visayas", ("10:30 AM", "3:00 PM", "7:00 PM")),
    ("davao-city", "Davao City", "Mindanao", ("10:30 AM", None, "8:00 PM")),
    ("cagayan-de-oro", "Cagayan de Oro", "Mindanao", ("11:00 AM", "4:00 PM", "8:00 PM")),
    ("misamis-oriental", "Misamis Oriental", "Mindanao", ("11:00 AM", "4:00 PM", "8:00 PM")),
    ("bukidnon", "Bukidnon", "Mindanao", ("10:30 AM", "3:00 PM", "8:00 PM")),
    ("general-santos", "General Santos", "Mindanao", ("10:30 AM", "3:00 PM", "7:30 PM")),
    ("sarangani", "Sarangani Province", "Mindanao", ("10:30 AM", "3:00 PM", "8:00 PM")),
    ("surigao-del-norte", "Surigao del Norte", "Mindanao", ("10:30 AM", "3:00 PM", "8:00 PM")),
    ("batangas", "Batangas (Pares)", "Luzon", ("12:00 PM", "4:30 PM", "8:30 PM")),
    ("laguna", "Laguna (Pares)", "Luzon", ("12:00 PM", "5:00 PM", "9:00 PM")),
    ("quezon", "Quezon (Pares)", "Luzon", ("12:00 PM", "4:30 PM", "8:30 PM")),
    ("cavite", "Cavite (Pares)", "Luzon", ("11:00 AM", "4:00 PM", "8:00 PM")),
]
LUZON = ("batangas", "laguna", "quezon", "cavite")
AREA_BY_SLUG = {a[0]: a for a in AREAS}
SOURCES = ("PhilNews", "The Summit Express", "LottoResulta", "PCSO Lotto Hub", "STLResult", "STLUpdate", "STLPacode")


def load():
    if DATA.exists():
        try:
            return json.loads(DATA.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {"days": {}}


def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def _lines(page):
    page = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S | re.I)
    page = re.sub(r"<[^>]+>", "\n", page)
    return [l.strip() for l in html_mod.unescape(page).splitlines() if l.strip()]


def _date_ok(page, day):
    return day.strftime("%B ") + str(day.day) + day.strftime(", %Y") in page or \
        day.strftime("%b ") + str(day.day) + day.strftime(", %Y") in page


def _norm(num):
    return num if re.fullmatch(r"\d-\d-\d", num or "") else None


def fetch_philnews(day):
    """Cebu Province / Mandaue / Cebu City Swer3, dated article URL."""
    slug = "stl-result-today-{}-{}-{}-{}".format(
        day.strftime("%A").lower(), day.strftime("%B").lower(), day.day, day.year)
    page = _fetch("https://philnews.ph/{:%Y/%m/%d}/{}".format(day, slug))
    if not _date_ok(page, day):
        return {}
    lines = _lines(page)
    out = {}
    names = {"(Cebu Province) Visayas": "cebu-province",
             "(Mandaue City) Visayas": "mandaue-city",
             "(Cebu City) Visayas": "cebu-city"}
    for i, line in enumerate(lines):
        if line in names:
            slots = []
            for tok in lines[i + 1:i + 10]:
                if _norm(tok):
                    slots.append(tok)
                elif tok == "_-_-_":
                    slots.append(None)
            if len(slots) == 3:
                out[names[line]] = slots
    return out


def fetch_summit(day):
    """Lapu-Lapu / Mandaue / Cebu City / Cebu Province / Davao, dated URL."""
    slug = "stl-result-today-{}-{}-{}-visayas-mindanao.html".format(
        day.strftime("%B").lower(), day.day, day.year)
    page = _fetch("https://www.thesummitexpress.com/{:%Y/%m}/{}".format(day, slug))
    if not _date_ok(page, day):
        return {}
    lines = _lines(page)
    out = {}

    def table(pair):
        # rows: time, num_a, num_b  (num may be '*')
        for i in range(len(lines) - 8):
            if lines[i] == pair[0] and lines[i + 1] == pair[1]:
                a, b = [], []
                j = i + 2
                for _ in range(3):
                    if j + 2 >= len(lines):
                        return
                    a.append(_norm(lines[j + 1]))
                    b.append(_norm(lines[j + 2]))
                    j += 3
                out[pair[2]] = a
                out[pair[3]] = b
                return

    table(("Lapu-Lapu City", "Mandaue City", "lapu-lapu-city", "mandaue-city"))
    table(("Cebu City", "Cebu Province", "cebu-city", "cebu-province"))
    # Davao: Draw Time | Swer2 | Swer3 | Swer4, then 10:30 AM row, 8:00 PM row
    for i in range(len(lines) - 10):
        if lines[i:i + 4] == ["Swer2", "Swer3", "Swer4", "10:30 AM"] or \
                lines[i:i + 3] == ["Swer2", "Swer3", "Swer4"]:
            seg = lines[i:i + 14]
            nums = [t for t in seg if _norm(t) or re.fullmatch(r"\d-\d", t or "")]
            if len(nums) >= 2:
                # morning: Swer2 (x-x) then Swer3 (x-x-x); evening Swer3 later
                swer3 = [n for n in nums if _norm(n)]
                out["davao-city"] = [swer3[0] if swer3 else None, None,
                                     swer3[1] if len(swer3) > 1 else None]
                swer2 = [n for n in nums if re.fullmatch(r"\d-\d", n)]
                if swer2:
                    out["davao-city-swer2"] = [swer2[0], None,
                                               swer2[1] if len(swer2) > 1 else None]
            break
    return out


def fetch_lottoresulta(day):
    """All 13 areas, today only; the page title carries the date."""
    if day != dt.datetime.now(PHT).date():
        return {}
    page = _fetch("https://lottoresulta.com/stl")
    if not _date_ok(page, day):
        return {}
    lines = _lines(page)
    out = {}
    name_to_slug = {a[1]: a[0] for a in AREAS}
    name_to_slug["General Santos"] = "general-santos"
    for i, line in enumerate(lines):
        slug = name_to_slug.get(line)
        if not slug or slug in out or i == 0 or lines[i - 1] != "STL":
            continue
        # block: History, then per slot: time, digits... or countdown
        seg = lines[i + 1:i + 30]
        slots, digits = [], []
        for tok in seg:
            if tok == "STL":
                break
            if re.fullmatch(r"\d", tok):
                digits.append(tok)
                if len(digits) == 3:
                    slots.append("-".join(digits))
                    digits = []
            elif re.fullmatch(r"\d\d:\d\d:\d\d", tok):
                slots.append(None)
        if slug == "davao-city":
            # morning Swer2 (2 digits) + Swer3 (3 digits) come first
            raw = []
            for tok in seg:
                if tok == "STL":
                    break
                if re.fullmatch(r"\d", tok):
                    raw.append(tok)
            if len(raw) >= 5:
                out[slug] = ["-".join(raw[2:5]), None, slots[1] if len(slots) > 1 else None]
                out["davao-city-swer2"] = ["-".join(raw[0:2]), None, None]
            continue
        if slots:
            out[slug] = (slots + [None, None, None])[:3]
    return out


def fetch_hub(day):
    """PCSO Lotto Hub, today only, 12 areas (no Davao). Per-area date is
    checked because a sister site was seen serving today's numbers under
    yesterday's date (2026-12-26)."""
    if day != dt.datetime.now(PHT).date():
        return {}
    page = _fetch("https://www.pcsolottohub.com/stl-results-today/")
    lines = _lines(page)
    out = {}
    names = {"Lapu Lapu City": "lapu-lapu-city", "Mandaue City": "mandaue-city",
             "Cebu City": "cebu-city", "Cebu Province": "cebu-province",
             "Negros Oriental": "negros-oriental", "Bohol Province": "bohol",
             "STL Bukidnon": "bukidnon", "Cagayan De Oro": "cagayan-de-oro",
             "Misamis Oriental": "misamis-oriental", "STL Gensan": "general-santos",
             "Sarangani Province": "sarangani", "STL Surigao": "surigao-del-norte"}
    want = day.strftime("%b ") + str(day.day) + day.strftime(", %Y")
    for i, line in enumerate(lines):
        slug = None
        for name, s in names.items():
            if line == name + " - STL":
                slug = s
        if not slug or i + 1 >= len(lines) or lines[i + 1] != want:
            continue
        slots, digits = [], []
        for tok in lines[i + 2:i + 26]:
            if tok.endswith(" - STL"):
                break
            if re.fullmatch(r"\d", tok):
                digits.append(tok)
                if len(digits) == 3:
                    slots.append("-".join(digits))
                    digits = []
            elif tok == "TBA":
                slots.append(None)
        if slots:
            out[slug] = (slots + [None, None, None])[:3]
    return out


def fetch_stlresult(day):
    """STLResult board (today/yesterday). Only its Visayas/Mindanao rows
    are used, as a third check; its Luzon board is a shared upstream
    dataset with a stale-carryover flaw and is never published here."""
    today = dt.datetime.now(PHT).date()
    if day == today:
        url = "https://stlresult.ph/"
    elif day == today - dt.timedelta(days=1):
        url = "https://stlresult.ph/stl-result-yesterday/"
    else:
        url = "https://stlresult.ph/stl-result/{}/".format(day.isoformat())
    page = _fetch(url)
    if not _date_ok(page, day):
        return {}
    rows = dict(re.findall(r'data-slug="([^"]+)"[^>]*data-draws="([^"]*)"', page))
    out = {}
    for slug, _, _, _ in AREAS:
        if slug in rows:
            slots = [_norm(x) for x in rows[slug].split("|")]
            out[slug] = (slots + [None, None, None])[:3]
    return out


def _pares(a, b):
    a, b = int(a), int(b)
    return "{:02d}-{:02d}".format(a, b) if 1 <= a <= 40 and 1 <= b <= 40 else None


def fetch_stlupdate(day):
    """Luzon Pares dated archive rows (stlupdate.com), exact date only."""
    out = {}
    for slug in LUZON:
        page = _fetch("https://stlupdate.com/stl-{}-result-today/".format(slug))
        m = re.search(re.escape(day.isoformat()) + r"\s+\w+\s+"
                      r"(\d{1,2})[\u2013-](\d{1,2})\s+(\d{1,2})[\u2013-](\d{1,2})\s+"
                      r"(\d{1,2})[\u2013-](\d{1,2})",
                      " ".join(_lines(page)))
        if m:
            g = m.groups()
            out[slug] = [_pares(g[0], g[1]), _pares(g[2], g[3]), _pares(g[4], g[5])]
    return out


def fetch_stlpacode(day):
    """Luzon Pares same-day board (stlpacode.online); date must match."""
    if day != dt.datetime.now(PHT).date():
        return {}
    out = {}
    for slug in LUZON:
        page = _fetch("https://stlpacode.online/stl-results/{}".format(slug))
        text = " ".join(_lines(page))
        if day.strftime("%b") + str(day.day) not in text.replace(" ", "") and \
                day.strftime("%b ") + str(day.day) not in text:
            continue
        m = re.search(r"Draw Results Today\s+(\d{1,2})x(\d{1,2})\s+"
                      r"(\d{1,2})x(\d{1,2})\s+(\d{1,2})x(\d{1,2})", text)
        if m:
            g = m.groups()
            out[slug] = [_pares(g[0], g[1]), _pares(g[2], g[3]), _pares(g[4], g[5])]
    return out


FETCHERS = [("PhilNews", fetch_philnews), ("The Summit Express", fetch_summit),
            ("LottoResulta", fetch_lottoresulta), ("PCSO Lotto Hub", fetch_hub),
            ("STLResult", fetch_stlresult),
            ("STLUpdate", fetch_stlupdate), ("STLPacode", fetch_stlpacode)]


def verified_day(day):
    """Return {slug: [slots]} keeping only slots >=2 sources agree on."""
    votes = collections.defaultdict(lambda: [collections.Counter() for _ in range(3)])
    used = []
    for name, fn in FETCHERS:
        try:
            got = fn(day)
        except Exception as exc:  # noqa: BLE001 - one source down must not break the run
            print("[stl] {} {}: {}".format(name, day, exc))
            continue
        if got:
            used.append(name)
        for slug, slots in got.items():
            for idx, num in enumerate(slots[:3]):
                if num:
                    votes[slug][idx][num] += 1
    areas = {}
    for slug, counters in votes.items():
        slots = []
        for counter in counters:
            best = counter.most_common(1)
            slots.append(best[0][0] if best and best[0][1] >= 2 else None)
        if any(slots):
            areas[slug] = slots
    return areas, used


def update_data():
    """Fetch today + yesterday, merge agreed slots into data/stl.json."""
    data = load()
    today = dt.datetime.now(PHT).date()
    changed = 0
    for day in (today, today - dt.timedelta(days=1)):
        areas, used = verified_day(day)
        if not areas:
            print("[stl] {}: no dual-verified slots; archive kept".format(day))
            continue
        entry = data["days"].setdefault(day.isoformat(), {"areas": {}, "sources": []})
        for slug, slots in areas.items():
            old = entry["areas"].get(slug, [None, None, None])
            merged = [new or old[i] for i, new in enumerate(slots)]
            if merged != old:
                entry["areas"][slug] = merged
                changed += 1
        entry["sources"] = sorted(set(entry.get("sources", [])) | set(used))
        print("[stl] {}: {} areas dual-verified via {}".format(day, len(areas), ", ".join(used)))
    if changed:
        DATA.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    return changed


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def _day_entry(data, day):
    return data["days"].get(day.isoformat(), {"areas": {}, "sources": []})


def _table(ctx, entry, day):
    rows = []
    for slug, name, region, times in AREAS:
        slots = entry["areas"].get(slug, [None, None, None])
        cells = ["<strong>{}</strong><br><span class=\"muted\">{}</span>".format(
            ctx["esc"](name), region)]
        for idx in range(3):
            if times[idx] is None:
                cells.append("<span class=\"muted\">No draw</span>")
            elif slots[idx]:
                extra = ""
                if slug == "davao-city":
                    swer2 = entry["areas"].get("davao-city-swer2", [None] * 3)[idx]
                    if swer2:
                        extra = "<br><span class=\"muted\">Swer2 {}</span>".format(swer2)
                cells.append("<strong>{}</strong>{}<br><span class=\"muted\">{}</span>".format(
                    slots[idx], extra, times[idx]))
            else:
                cells.append("<span class=\"muted\">Not released yet</span><br>"
                             "<span class=\"muted\">{}</span>".format(times[idx]))
        rows.append(cells)
    return ctx["table"](["STL area", "1st draw", "2nd draw", "3rd draw"], rows,
                         caption="STL Swer3 results for {} (Philippine time)".format(
                             ctx["long_date"](day)))


def _faq(day_label):
    return [
        ("What is the STL result today?",
         "The STL result for {} is in the table above, area by area. STL is drawn "
         "locally by each area's authorised agent corporation, so Cebu City, "
         "Mandaue City, Lapu-Lapu City, Davao City and every other area have "
         "their own Swer3 numbers; there is no single national STL result.".format(day_label)),
        ("What time are the STL draws?",
         "Visayas areas (Cebu City, Cebu Province, Mandaue City, Lapu-Lapu City, "
         "Negros Oriental and Bohol) draw at 10:30 AM, 3:00 PM and 7:00 PM. "
         "Mindanao varies: Davao City at 10:30 AM and 8:00 PM, Cagayan de Oro "
         "and Misamis Oriental at 11:00 AM, 4:00 PM and 8:00 PM, Bukidnon, "
         "Sarangani and Surigao del Norte at 10:30 AM, 3:00 PM and 8:00 PM, "
         "and General Santos at 10:30 AM, 3:00 PM and 7:30 PM. All times are "
         "Philippine time."),
        ("Which Luzon STL areas are published here?",
         "Batangas, Laguna, Quezon and Cavite Pares (two numbers from 1 to "
         "40), because two independent collectors report those provinces "
         "and a slot is shown only when both agree. Other Luzon and Metro "
         "Manila areas are posted only on each operator's own page with no "
         "second source to verify against, so they are not published here; "
         "check your operator's page or your outlet for those draws."),
        ("Is STL the same as Swertres?",
         "No. Swertres is the national 3D Lotto drawn by PCSO at 2:00 PM, "
         "5:00 PM and 9:00 PM for the whole country. STL Swer3 is also three "
         "digits from 0 to 9 in exact order, but it is drawn locally for one "
         "area at that area's own times, so the numbers differ."),
        ("How are these STL numbers verified?",
         "PCSO does not publish an official STL results page. Each number here "
         "is published only after at least two independent results sources "
         "report the same combination for the same area, date and draw; a "
         "slot that sources disagree on, or that only one source has, stays "
         "marked not released. Always confirm a winning ticket with the "
         "outlet where you bought it."),
        ("What STL games are drawn in these areas?",
         "The areas on this page draw Swer3: three digits from 0 to 9 matched "
         "in exact order. Davao City also draws Swer2 (two digits) and Swer4 "
         "(four digits) in the evening. STL Pares, two numbers from 1 to 40, "
         "is the Luzon and Metro Manila game."),
    ]


def _body(ctx, day, entry, kind):
    label = ctx["long_date"](day)
    filled = sum(1 for s in entry["areas"].values() for x in s if x)
    cebu = entry["areas"].get("cebu-city", [None] * 3)
    latest = next((x for x in reversed(cebu) if x), None)
    if kind == "today":
        h1 = "STL Result Today"
        lede = ("STL result today, {}: the Swer3 winning numbers for Cebu City, "
                "Cebu Province, Mandaue City, Lapu-Lapu City, Davao City and the "
                "other Visayas and Mindanao STL areas, draw by draw in Philippine "
                "time.{}").format(label, " Cebu City's latest released draw is "
                                  "{}.".format(latest) if latest else "")
    else:
        h1 = "STL Result Yesterday"
        lede = ("STL result yesterday, {}: the complete Swer3 board for the "
                "Visayas and Mindanao STL areas, all three draws, in Philippine "
                "time.").format(label)
    parts = ['<section class="page-head"><div class="wrap"><h1>{}</h1>'
             '<p class="lede">{}</p></div></section>'.format(h1, ctx["esc"](lede))]
    parts.append('<section class="section"><div class="wrap">'
                 '<p class="updated-line">{} dual-verified draw results for {}. '
                 'A slot is shown only when at least two independent sources '
                 'agree on it.</p>{}</div></section>'.format(
                     filled, label, _table(ctx, entry, day)))
    parts.append(
        '<section class="section"><div class="wrap">'
        "<h2>How STL works</h2>"
        "<p>STL, the Small Town Lottery, is the PCSO-supervised local lottery "
        "run province by province and city by city through authorised agent "
        "corporations. Each operator holds its own draw with its own machine "
        "and posts the result locally, which is why the Cebu City number is "
        "not the Davao City number and why no single board covers the whole "
        "country. In the Visayas and Mindanao areas published here the game "
        "is Swer3, three digits from 0 to 9 that must match in exact order; "
        "Davao City adds Swer2 and an evening Swer4.</p>"
        "<p>Draw times follow the operator: 10:30 AM, 3:00 PM and 7:00 PM "
        "across the Visayas, and 10:30 or 11:00 AM with afternoon and 7:30 or "
        "8:00 PM draws in Mindanao. Results are added here after each draw "
        "once two sources agree, usually within the hour. For the national "
        "games drawn by PCSO itself, see the "
        '<a href="/swertres-result/">Swertres (3D) result today</a>, the '
        '<a href="/ez2-result/">EZ2 (2D) result today</a> and '
        '<a href="/pcso-lotto-results-today/">all PCSO lotto results today</a>.</p>'
        "<h2>Yesterday and history</h2>"
        '<p>Missed a draw? The <a href="/stl-result-yesterday/">STL result '
        'yesterday</a> page holds the full previous board, and the '
        '<a href="/stl-result-history/">STL result history</a> lists every '
        "verified day in this archive, newest first. Past draws do not "
        "change the odds of the next draw.</p>"
        "</div></section>")
    faq = _faq(label)
    items = "".join('<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(
        ctx["esc"](q), ctx["esc"](a)) for q, a in faq)
    parts.append('<section class="section section--tint"><div class="wrap">'
                 '<h2>Frequently asked questions</h2><div class="faq">{}</div>'
                 "</div></section>".format(items))
    parts.append('<section class="section"><div class="wrap">{}</div></section>'.format(
        ctx["share_bar"](ctx["C"].BASE_URL + ("/stl-result-today/" if kind == "today"
                                             else "/stl-result-yesterday/"),
                         "STL result {} - Visayas and Mindanao Swer3".format(
                             "today" if kind == "today" else "yesterday"))))
    return "".join(parts), faq


def build_all(ctx):
    data = load()
    today = ctx["TODAY"]
    for kind, day, path in (("today", today, "/stl-result-today/"),
                            ("yesterday", today - dt.timedelta(days=1),
                             "/stl-result-yesterday/")):
        entry = _day_entry(data, day)
        body, faq = _body(ctx, day, entry, kind)
        title = "STL Result {}, {}: Swer3 Results".format(
            "Today" if kind == "today" else "Yesterday", ctx["short_date"](day))
        desc = ("STL result {} ({}): Cebu, Mandaue, Lapu-Lapu, Davao and all "
                "Visayas and Mindanao Swer3 winning numbers, every draw, "
                "Philippine time.").format(kind, ctx["short_date"](day))
        crumbs = [("Home", "/"), ("STL result " + kind, path)]
        schemas = [ctx["breadcrumb_schema"](crumbs), ctx["faq_schema"](faq),
                   ctx["dataset_schema"](
                       "STL Swer3 results, Visayas and Mindanao",
                       "Daily Small Town Lottery Swer3 results by area, published "
                       "only when two independent sources agree.",
                       path, day.isoformat())]
        ctx["write_page"](path, ctx["shell"](path, title, desc, body,
                                             schemas=schemas, crumbs=crumbs,
                                             dates=(day.isoformat(), day.isoformat())),
                          day.isoformat(), "0.9")
    # History: every verified day, newest first.
    days = sorted(data["days"], reverse=True)
    rows = []
    for iso in days:
        day = dt.date.fromisoformat(iso)
        entry = data["days"][iso]
        cebu = entry["areas"].get("cebu-city", [None] * 3)
        davao = entry["areas"].get("davao-city", [None] * 3)
        filled = sum(1 for s in entry["areas"].values() for x in s if x)
        rows.append([ctx["long_date"](day),
                     " / ".join(x or "-" for x in cebu),
                     " / ".join(x or "-" for x in davao),
                     str(filled)])
    body = ('<section class="page-head"><div class="wrap"><h1>STL Result History</h1>'
            '<p class="lede">STL result history: every dual-verified Visayas and '
            'Mindanao Swer3 board in this archive, newest first, with the Cebu '
            'City and Davao City draws for each day. The full board for today is '
            'on the <a href="/stl-result-today/">STL result today</a> page and '
            'yesterday\'s on the <a href="/stl-result-yesterday/">STL result '
            'yesterday</a> page.</p></div></section>'
            '<section class="section"><div class="wrap">'
            "<p>Each day below lists the three Cebu City draws (10:30 AM, "
            "3:00 PM, 7:00 PM) and the Davao City draws (10:30 AM and "
            "8:00 PM), plus how many area draws were verified that day across "
            "the 13 Visayas and Mindanao areas. A number enters the archive "
            "only when at least two independent sources agree on it, so a "
            "missing slot means no second source confirmed it, not that the "
            "draw did not happen. Past draws do not change the odds of the "
            "next draw.</p>"
            + ctx["table"](["Date", "Cebu City Swer3", "Davao City Swer3",
                            "Verified draws"], rows,
                           caption="STL Swer3 archive by day")
            + "</div></section>")
    faq = _faq("the day you are checking")
    items = "".join('<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(
        ctx["esc"](q), ctx["esc"](a)) for q, a in faq)
    body += ('<section class="section section--tint"><div class="wrap">'
             '<h2>Frequently asked questions</h2><div class="faq">{}</div>'
             "</div></section>").format(items)
    body += '<section class="section"><div class="wrap">{}</div></section>'.format(
        ctx["share_bar"](ctx["C"].BASE_URL + "/stl-result-history/",
                         "STL result history - Visayas and Mindanao Swer3"))
    path = "/stl-result-history/"
    crumbs = [("Home", "/"), ("STL result history", path)]
    schemas = [ctx["breadcrumb_schema"](crumbs), ctx["faq_schema"](faq),
               ctx["dataset_schema"](
                   "STL Swer3 results archive, Visayas and Mindanao",
                   "Daily Small Town Lottery Swer3 results by area, published "
                   "only when two independent sources agree.",
                   path, (days[-1] + "/" + days[0]) if days else today.isoformat())]
    ctx["write_page"](path, ctx["shell"](
        path, "STL Result History: Visayas & Mindanao Swer3",
        "STL result history: dual-verified Visayas and Mindanao Swer3 boards "
        "by day, with Cebu City and Davao City draws, newest first.",
        body, schemas=schemas, crumbs=crumbs,
        dates=(today.isoformat(), today.isoformat())), today.isoformat(), "0.8")
    return 3


if __name__ == "__main__":
    update_data()
