#!/usr/bin/env python3
"""Static site builder for luminavale.com.

Reads data/draws.csv and writes a complete static site into dist/.
Standard library only - requires Python 3.12+.

Usage:
    python3 build.py            # clean build into ./dist
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

import content as C
import hubs
import insights
import month_pages
import stl

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "draws.csv"
OUT = ROOT / "dist"
PHT = dt.timezone(dt.timedelta(hours=8))
NOW = dt.datetime.now(PHT)
TODAY = NOW.date()

# PCSO Paskong Pakabog 2026 (verified via PNA/PCSO release 2026-12-22):
# Christmas Day Ultra Lotto 6/58 jackpot one-off raised to PHP500M.
# Date-gated: renders only through the draw day (PHT); from 2026-12-26
# builds omit it automatically, no manual removal needed.
CHRISTMAS_658_DATE = dt.date(2026, 12, 25)
CHRISTMAS_658_TEXT = (
    "Next draw: Friday, December 25, 2026, 9:00 PM PHT. Under PCSO's "
    "2026 Paskong Pakabog promo, the Christmas Day Ultra Lotto 6/58 "
    "jackpot is set at \u20b1500 million \u2014 raised from the usual "
    "\u20b175 million starting jackpot after the \u20b1788.6 million "
    "prize was won on December 22 (15-43-06-12-36-18)."
)
CHRISTMAS_658_FAQ = (
    "How much is the Ultra Lotto jackpot on Christmas Day 2026?",
    "\u20b1500 million, a one-time Paskong Pakabog boost announced by "
    "PCSO; a play still costs \u20b125 and odds are unchanged "
    "(1 in 40,475,358).",
)


def christmas_658_active():
    return TODAY <= CHRISTMAS_658_DATE


def christmas_658_notice(link=False):
    if not christmas_658_active():
        return ""
    tail = ' <a href="/6-58-lotto-result/">Ultra Lotto 6/58 result</a>' if link else ""
    return (
        '<p class="lede"><strong>Christmas Day jackpot: \u20b1500 million.</strong> '
        + html.escape(CHRISTMAS_658_TEXT) + tail + "</p>\n"
    )

# Title alias: swertres=3D / ez2=2D search terms (3d result today 673k,
# 2d result today 40.5k) must appear in every swertres/ez2 page title.
TITLE_ALIAS = {"Swertres": "Swertres (3D)", "EZ2": "EZ2 (2D)"}


def title_short(g):
    return TITLE_ALIAS.get(g["short"], g["short"])


# One version hash per asset file: styles.css edits used to leave app.js cached
# (and vice versa) because both URLs shared a single styles.css hash.
ASSET_CSS_VER = hashlib.md5((ROOT / "assets" / "styles.css").read_bytes()).hexdigest()[:8]
ASSET_JS_VER = hashlib.md5((ROOT / "assets" / "app.js").read_bytes()).hexdigest()[:8]

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_draws(path: Path):
    if not path.exists():
        raise SystemExit("data/draws.csv not found. Run update.py first.")
    rows = []
    with path.open(newline="", encoding="utf-8") as fh:
        for raw in csv.DictReader(fh):
            key = (raw.get("game") or "").strip()
            date_s = (raw.get("draw_date") or "").strip()
            time_s = (raw.get("draw_time") or "").strip()[:5]
            numbers = (raw.get("numbers") or "").split()
            if not key or not date_s or not numbers:
                continue
            try:
                day = dt.date.fromisoformat(date_s)
            except ValueError:
                continue
            try:
                hh, mm = (int(x) for x in time_s.split(":"))
            except ValueError:
                continue
            jackpot = None
            if raw.get("jackpot_php"):
                try:
                    jackpot = float(raw["jackpot_php"])
                except ValueError:
                    jackpot = None
            winners = None
            if raw.get("winners"):
                try:
                    winners = int(float(raw["winners"]))
                except ValueError:
                    winners = None
            rows.append(
                {
                    "game": key,
                    "date": day,
                    "time": time_s,
                    "stamp": dt.datetime.combine(day, dt.time(hh, mm), PHT),
                    "numbers": numbers,
                    "jackpot": jackpot,
                    "winners": winners,
                    "source": (raw.get("source") or "").strip(),
                }
            )
    rows.sort(key=lambda r: (r["date"], r["time"], r["game"]))
    return rows


def index_draws(rows):
    by_game, by_date = {}, {}
    for r in rows:
        by_game.setdefault(r["game"], []).append(r)
        by_date.setdefault(r["date"], []).append(r)
    for value in by_game.values():
        value.sort(key=lambda r: r["stamp"])
    for value in by_date.values():
        value.sort(key=lambda r: (r["time"], r["game"]))
    return by_game, by_date


ROWS = load_draws(DATA_FILE)
BY_GAME, BY_DATE = index_draws(ROWS)
ALL_DATES = sorted(BY_DATE)
LATEST_DATE = ALL_DATES[-1] if ALL_DATES else TODAY

# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

esc = html.escape


def peso(value, short=False):
    if value is None:
        return "n/a"
    if short:
        if value >= 1_000_000:
            return "&#8369;{:.1f}M".format(value / 1_000_000)
        return "&#8369;{:,.0f}".format(value)
    if abs(value - round(value)) < 0.005:
        return "&#8369;{:,.0f}".format(value)
    return "&#8369;{:,.2f}".format(value)


def peso_plain(value):
    if value is None:
        return "not announced"
    if abs(value - round(value)) < 0.005:
        return "PHP {:,.0f}".format(value)
    return "PHP {:,.2f}".format(value)


def short_date(day):
    return day.strftime("%b ") + str(day.day) + day.strftime(", %Y")


def long_date(day):
    return day.strftime("%A, %B ") + str(day.day) + day.strftime(", %Y")


def fmt_time(t):
    hh, mm = (int(x) for x in t.split(":"))
    suffix = "AM" if hh < 12 else "PM"
    h12 = hh % 12 or 12
    return "{:d}:{:02d} {}".format(h12, mm, suffix)


def slot_label(t):
    hh, mm = (int(x) for x in t.split(":"))
    h12 = hh % 12 or 12
    return "{}{}PM".format(h12, "" if mm == 0 else ":{:02d}".format(mm)) if hh >= 12 else "{}{}AM".format(h12, "" if mm == 0 else ":{:02d}".format(mm))


def draw_days_text(g):
    if g["days"] is None:
        return "Daily"
    return ", ".join(C.WEEKDAY_NAMES[d][:3] for d in g["days"])


def balls(nums, gold=False, small=False):
    cls = "ball ball--gold" if gold else "ball"
    if small:
        cls += " ball--small"
    inner = "".join('<span class="{}">{}</span>'.format(cls, esc(n)) for n in nums)
    return '<span class="balls" aria-label="{}">{}</span>'.format(" ".join(nums), inner)


def date_href(day):
    return "/result/{}/{:02d}/{:02d}/".format(day.year, day.month, day.day)


def upcoming(limit=8):
    events = []
    for g in C.GAMES:
        for offset in range(0, 8):
            day = TODAY + dt.timedelta(days=offset)
            if g["days"] is not None and day.weekday() not in g["days"]:
                continue
            for t in g["times"]:
                hh, mm = (int(x) for x in t.split(":"))
                stamp = dt.datetime.combine(day, dt.time(hh, mm), PHT)
                if stamp > NOW:
                    events.append((stamp, g, t))
    events.sort(key=lambda e: e[0])
    return events[:limit]


def next_draw_for(g):
    for offset in range(0, 8):
        day = TODAY + dt.timedelta(days=offset)
        if g["days"] is not None and day.weekday() not in g["days"]:
            continue
        for t in g["times"]:
            hh, mm = (int(x) for x in t.split(":"))
            stamp = dt.datetime.combine(day, dt.time(hh, mm), PHT)
            if stamp > NOW:
                return stamp
    return None


def iso(stamp):
    return stamp.isoformat()


def med_date(day):
    """'December 1, 2026' — full month name, used in titles."""
    return day.strftime("%B ") + str(day.day) + day.strftime(", %Y")


def dates_for(rows):
    """(datePublished, dateModified) for a page built from draw rows.

    Published is the earliest draw on the page (stable: it never moves), and
    modified is the latest draw (moves only when a new draw lands). The build
    time is deliberately NOT used: a rebuild with no new data must not claim
    the page was updated.
    """
    if not rows:
        return None
    stamps = [r["stamp"] for r in rows]
    return (min(stamps).isoformat(), max(stamps).isoformat())


def webpage_schema(path, published, modified):
    return {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": C.BASE_URL + path,
        "url": C.BASE_URL + path,
        "datePublished": published,
        "dateModified": modified,
        "inLanguage": "en-PH",
    }


def updated_line(stamp):
    """Visible freshness line, e.g. 'Updated Dec 1, 2026 at 9:00 PM PHT'."""
    return '<p class="updated-line">Updated {} at {} PHT</p>'.format(
        short_date(stamp.date()), fmt_time(stamp.strftime("%H:%M"))
    )


# ---------------------------------------------------------------------------
# Page shell
# ---------------------------------------------------------------------------

NAV_GAMES = [
    ("swertres", "Swertres"),
    ("ez2", "EZ2"),
    ("6-58", "6/58"),
    ("6-55", "6/55"),
    ("6-49", "6/49"),
    ("6-45", "6/45"),
    ("6-42", "6/42"),
    ("6d", "6D"),
    ("4d", "4D"),
]

FAVICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#0b5b57"/>'
    '<circle cx="32" cy="32" r="17" fill="none" stroke="#e8c179" stroke-width="3"/>'
    '<circle cx="32" cy="32" r="8" fill="#e8c179"/>'
    "</svg>\n"
)


def header(path):
    items = []
    for key, label in NAV_GAMES:
        g = C.GAME_BY_KEY[key]
        href = "/" + g["base"] + "-result/"
        cls = "nav-link is-active" if path.startswith(href) else "nav-link"
        items.append('<a class="{}" href="{}">{}</a>'.format(cls, href, esc(label)))
    archive_active = " is-active" if path.startswith("/result/") else ""
    items.append('<a class="nav-link{}" href="/result/">Archive</a>'.format(archive_active))
    for href, label in (("/winners/", "Winners"), ("/jackpot/", "Jackpot"),
                        ("/lotto-statistics/", "Statistics"),
                        ("/lotto-ticket-checker/", "Checker")):
        cls = "nav-link is-active" if path.startswith(href) else "nav-link"
        items.append('<a class="{}" href="{}">{}</a>'.format(cls, href, label))
    nav = "".join(items)
    return (
        '<header class="site-header">\n'
        '  <div class="wrap header-inner">\n'
        '    <a class="brand" href="/" aria-label="Luminavale home">\n'
        '      <svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true">'
        '<rect width="64" height="64" rx="14" fill="#0b5b57"/>'
        '<circle cx="32" cy="32" r="17" fill="none" stroke="#e8c179" stroke-width="3"/>'
        '<circle cx="32" cy="32" r="8" fill="#e8c179"/></svg>\n'
        "      <span class=\"brand-text\"><strong>Luminavale</strong><em>PCSO lotto results</em></span>\n"
        "    </a>\n"
        '    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">'
        'Games<span class="nav-toggle-bars" aria-hidden="true"></span></button>\n'
        '    <nav class="nav" id="site-nav" aria-label="Games">' + nav + "</nav>\n"
        "  </div>\n"
        "</header>"
    )


def footer():
    game_links = "".join(
        '<li><a href="/{}-result/">{} result today</a></li>'.format(C.GAME_BY_KEY[k]["base"], esc(label))
        for k, label in NAV_GAMES
    )
    return (
        '<footer class="site-footer">\n'
        '  <div class="wrap footer-grid">\n'
        '    <div class="footer-brand">\n'
        '      <p class="footer-logo">Luminavale</p>\n'
        '      <p class="footer-note">Independent PCSO lotto results, published in Philippine time. '
        "No betting links, no operator recommendations.</p>\n"
        "    </div>\n"
        '    <nav class="footer-col" aria-label="Results by game">\n'
        "      <h2>Results by game</h2>\n"
        "      <ul>" + game_links + "</ul>\n"
        "    </nav>\n"
        '    <nav class="footer-col" aria-label="Site">\n'
        "      <h2>Site</h2>\n"
        "      <ul>\n"
        '        <li><a href="/pcso-lotto-results-today/">PCSO lotto results today</a></li>\n'
        '        <li><a href="/2pm-lotto-result-today/">PCSO midday result (2PM)</a></li>\n'
        '        <li><a href="/5pm-lotto-result-today/">PCSO 5PM lotto result today</a></li>\n'
        '        <li><a href="/9pm-lotto-result-today/">PCSO 9PM lotto result today</a></li>\n'
        '        <li><a href="/swertres-result-history/">Swertres result history</a></li>\n'
        '        <li><a href="/ez2-result-history/">EZ2 result history</a></li>\n'
        '        <li><a href="/pcso-lotto-schedule/">PCSO lotto schedule</a></li>\n'
        '        <li><a href="/pcso-lotto-results-yesterday/">Results yesterday</a></li>\n'
        '        <li><a href="/stl-result-today/">STL result today</a></li>\n'
        '        <li><a href="/stl-result-yesterday/">STL result yesterday</a></li>\n'
        '        <li><a href="/stl-result-history/">STL result history</a></li>\n'
        '        <li><a href="/swertres-hearing-today/">Swertres hearing today</a></li>\n'
        '        <li><a href="/ez2-hearing-today/">EZ2 hearing today</a></li>\n'
        '        <li><a href="/lotto-hearing-today/">Lotto hearing today</a></li>\n'
        '        <li><a href="/how-to-claim-prize/">How to claim a prize</a></li>\n'
        '        <li><a href="/winners/">Jackpot winners</a></li>\n'
        '        <li><a href="/jackpot/">Jackpot history</a></li>\n'
        '        <li><a href="/lotto-statistics/">Lotto statistics</a></li>\n'
        '        <li><a href="/hot-cold-numbers/">Hot and cold numbers</a></li>\n'
        '        <li><a href="/lotto-ticket-checker/">Ticket checker</a></li>\n'
        '        <li><a href="/result/">Daily archive</a></li>\n'
        '        <li><a href="/about/">About</a></li>\n'
        '        <li><a href="/methodology/">Methodology</a></li>\n'
        '        <li><a href="/data-sources/">Data sources</a></li>\n'
        "      </ul>\n"
        "    </nav>\n"
        "  </div>\n"
        '  <div class="wrap footer-legal">\n'
        "    <p>" + esc(C.DISCLAIMER) + "</p>\n"
        '    <p class="footer-copy">&copy; ' + str(NOW.year) + " Luminavale. Results data: PCSO official result pages.</p>\n"
        "  </div>\n"
        "</footer>"
    )


def breadcrumbs(items):
    parts = []
    for i, (label, href) in enumerate(items):
        if href and i < len(items) - 1:
            parts.append('<a href="{}">{}</a>'.format(href, esc(label)))
        else:
            parts.append('<span aria-current="page">{}</span>'.format(esc(label)))
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="crumb-sep" aria-hidden="true">/</span>'.join(parts) + "</nav>"


def breadcrumb_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": label,
                "item": C.BASE_URL + href if href else C.BASE_URL + "/",
            }
            for i, (label, href) in enumerate(items)
        ],
    }


def dataset_schema(name, desc, path, coverage):
    return {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": name,
        "description": desc,
        "url": C.BASE_URL + path,
        "creator": {"@type": "Organization", "name": "Philippine Charity Sweepstakes Office"},
        "publisher": {"@type": "Organization", "name": C.SITE_NAME, "url": C.BASE_URL},
        "temporalCoverage": coverage,
        "spatialCoverage": "Philippines",
        "isAccessibleForFree": True,
        "keywords": ["PCSO lotto result", "Swertres result", "EZ2 result", "lotto result today"],
    }


def faq_schema(pairs):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    }


def article_schema(headline, desc, path, published, section, keywords=None):
    return {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": headline,
        "description": desc,
        "url": C.BASE_URL + path,
        "mainEntityOfPage": {"@type": "WebPage", "@id": C.BASE_URL + path},
        "datePublished": published,
        "dateModified": published,
        "inLanguage": "en-PH",
        "articleSection": section,
        "author": {"@type": "Organization", "name": C.SITE_NAME, "url": C.BASE_URL},
        "publisher": {
            "@type": "Organization",
            "name": C.SITE_NAME,
            "url": C.BASE_URL,
            "logo": {
                "@type": "ImageObject",
                "url": C.BASE_URL + "/assets/og-image.png",
                "width": 1200,
                "height": 630,
            },
        },
        "image": [C.BASE_URL + "/assets/og-image.png"],
        "keywords": keywords or ["PCSO lotto result", "lotto result today"],
    }


def share_bar(url, text):
    quoted_url = quote(url, safe="")
    quoted_text = quote(text, safe="")
    buttons = [
        ("whatsapp", "WhatsApp", "https://wa.me/?text=" + quoted_text + "%20" + quoted_url),
        ("facebook", "Facebook", "https://www.facebook.com/sharer/sharer.php?u=" + quoted_url),
        ("viber", "Viber", "viber://forward?text=" + quoted_text + "%20" + quoted_url),
        ("telegram", "Telegram", "https://t.me/share/url?url=" + quoted_url + "&amp;text=" + quoted_text),
    ]
    links = "".join(
        '<a class="share-btn share-btn--{cls}" href="{href}" target="_blank" rel="noopener nofollow">'
        "{label}</a>".format(cls=cls, href=href, label=label)
        for cls, label, href in buttons
    )
    return (
        '<div class="share" aria-label="Share this page">'
        '<span class="share-label">Share</span>' + links + "</div>"
    )


def table(headers, rows, caption=None, cls="data-table"):
    head = "".join("<th scope=\"col\">{}</th>".format(h) for h in headers)
    plain = [re.sub(r"<[^>]+>", "", h) for h in headers]
    body = "".join(
        "<tr>"
        + "".join(
            '<td data-label="{}">{}</td>'.format(plain[i] if i < len(plain) else "", c)
            for i, c in enumerate(row)
        )
        + "</tr>"
        for row in rows
    )
    cap = "<caption>{}</caption>".format(caption) if caption else ""
    return (
        '<div class="table-scroll"><table class="' + cls + '">' + cap
        + "<thead><tr>" + head + "</tr></thead><tbody>" + body + "</tbody></table></div>"
    )


_DESC_TAILS = (
    " Results are posted after each draw, with the announced prize and winner count.",
    " Results are posted after each draw, with prizes and winners.",
    " Results posted after each draw, with winners.",
    " Results posted after each draw.",
    " Updated after each draw.",
    " Updated daily.",
)


def fit_desc(desc):
    """Keep a meta description inside 140-160 characters.

    Fixed templates are written to land in range on their own; data-driven
    ones (game hubs, winner stories, month boards) vary with the numbers, so
    a short tail is appended when the text falls short, and a long one is
    clipped at a word boundary. Every tail states something true about the
    page: results are posted after each draw, never estimated.
    """
    if len(desc) > 158:
        return desc[:155].rsplit(" ", 1)[0] + "..."
    if len(desc) >= 140:
        return desc
    for tail in _DESC_TAILS:
        if 140 <= len(desc) + len(tail) <= 158:
            return desc + tail
    return desc


def geo_fallback(path, title, desc, body, schemas, dates):
    """GEO central fallback (2026-12-21), regen-proof via shell().

    Every page ends up with: a direct-answer lede at the top (the page's
    own unique description, only when the body has no lede), a visible
    'Last updated' + source line after the H1, and a visible FAQ with
    matching FAQPage schema. Pages that already render a visible FAQ
    keep it verbatim — the schema is extracted from that same visible
    text instead of inventing new Q&A. The updated date is the page's
    own dateModified when declared, else the latest draw date in the
    data; nothing is fabricated.
    """
    if path == "/404.html":
        return body, schemas
    schemas = list(schemas or [])
    modified = None
    if dates and dates[1]:
        try:
            modified = dt.date.fromisoformat(str(dates[1])[:10])
        except ValueError:
            modified = None
    if modified is None:
        modified = LATEST_DATE
    updated_label = med_date(modified)

    # Direct answer + timestamp + source line, right after the H1.
    head_block = ""
    if 'class="lede"' not in body[:4000]:
        head_block += '<p class="lede">' + esc(desc) + "</p>\n"
    _source = ("Source: two independent STL results sources in agreement; "
               "PCSO publishes no national STL board."
               if path.startswith("/stl-") else
               "Source: PCSO official result pages.")
    head_block += (
        '<p class="updated-line">Last updated: ' + updated_label + " (Philippine time). "
        + _source + "</p>\n"
    )
    if "</h1>" in body:
        body = body.replace("</h1>", "</h1>\n" + head_block, 1)
    else:
        body = head_block + body

    # FAQ schema without a visible FAQ (e.g. ez2-hearing): render the
    # schema's own Q&A visibly so the two always match.
    faq_schemas = [s for s in schemas if s and s.get("@type") == "FAQPage"]
    if faq_schemas and 'class="faq-item"' not in body:
        items = "".join(
            '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(
                esc(e.get("name", "")), esc((e.get("acceptedAnswer") or {}).get("text", ""))
            )
            for s in faq_schemas for e in s.get("mainEntity", [])
            if e.get("name") and (e.get("acceptedAnswer") or {}).get("text")
        )
        if items:
            body += (
                '\n<section class="section"><div class="wrap">'
                "<h2>Frequently asked questions</h2>"
                '<div class="faq">' + items + "</div></div></section>\n"
            )

    # FAQ: schema from the visible FAQ when one exists, else generated
    # from the page's unique title/description and appended visibly.
    if not faq_schemas:
        visible = re.findall(
            r'<details class="faq-item"><summary>(.*?)</summary><p>(.*?)</p></details>',
            body, flags=re.S,
        )
        if visible:
            pairs = [
                (html.unescape(re.sub(r"<[^>]+>", "", q)).strip(),
                 html.unescape(re.sub(r"<[^>]+>", "", a)).strip())
                for q, a in visible
            ]
            pairs = [(q, a) for q, a in pairs if q and a]
        else:
            title_core = re.split(r"\s[—|:]\s", title)[0].strip()
            pairs = [
                ("What does this page show about {}?".format(title_core), desc),
                (
                    "When was this page last updated?",
                    "Last updated: {}. New PCSO results are added after each draw; "
                    "archive pages keep the results of the dates they cover.".format(updated_label),
                ),
                (
                    "Where do these results come from?",
                    "Source: PCSO official result pages. Winning combinations are "
                    "republished exactly as released; prize amounts are the announced "
                    "figures for that draw. Always confirm with PCSO before claiming.",
                ),
            ]
            items = "".join(
                '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
                for q, a in pairs
            )
            body += (
                '\n<section class="section"><div class="wrap">'
                "<h2>Frequently asked questions</h2>"
                '<div class="faq">' + items + "</div></div></section>\n"
            )
        if pairs:
            schemas.append(faq_schema(pairs))
    return body, schemas


def shell(path, title, desc, body, schemas=None, crumbs=None, og_type="website", dates=None):
    # dates: (datePublished, dateModified) ISO strings, or None. When given,
    # a WebPage block carries them and og:updated_time is emitted. Evergreen
    # pages (schedule, prizes, how-to, FAQ, hearing, claiming, about) pass
    # None on purpose: their content does not change when a draw lands.
    desc = fit_desc(desc)
    body, schemas = geo_fallback(path, title, desc, body, schemas, dates)
    canonical = C.BASE_URL + path
    blocks = []
    for s in schemas or []:
        if s:
            blocks.append(
                '<script type="application/ld+json">'
                + json.dumps(s, ensure_ascii=False, separators=(",", ":"))
                + "</script>"
            )
    if dates:
        blocks.append(
            '<script type="application/ld+json">'
            + json.dumps(webpage_schema(path, dates[0], dates[1]), ensure_ascii=False, separators=(",", ":"))
            + "</script>"
        )
    elif path != "/404.html":
        # Evergreen pages show a visible "Last updated" line (geo_fallback,
        # latest draw date); carry the same dateModified in schema so the
        # machine-readable and visible timestamps agree (2026-12-25 audit:
        # 44/397 pages had no dateModified).
        blocks.append(
            '<script type="application/ld+json">'
            + json.dumps(webpage_schema(path, LATEST_DATE.isoformat(),
                                        LATEST_DATE.isoformat()),
                         ensure_ascii=False, separators=(",", ":"))
            + "</script>"
        )
    if path != "/404.html":
        # Entity layer on every page (2026-12-25 audit: Organization on
        # only 297/397). No sameAs: the site has no official social
        # profiles to point at (share links are not profiles).
        blocks.append(
            '<script type="application/ld+json">'
            + json.dumps({
                "@context": "https://schema.org",
                "@graph": [
                    {"@type": "Organization", "@id": C.BASE_URL + "/#organization",
                     "name": C.SITE_NAME, "url": C.BASE_URL + "/",
                     "logo": {"@type": "ImageObject",
                              "url": C.BASE_URL + "/assets/og-image.png",
                              "width": 1200, "height": 630},
                     "description": "Independent PCSO lotto results page: "
                                    "Swertres, EZ2 and six-number Lotto "
                                    "results in Philippine time."},
                    {"@type": "WebSite", "@id": C.BASE_URL + "/#website",
                     "name": C.SITE_NAME, "url": C.BASE_URL + "/",
                     "inLanguage": "en-PH",
                     "publisher": {"@id": C.BASE_URL + "/#organization"}},
                ]}, ensure_ascii=False, separators=(",", ":"))
            + "</script>"
        )
    jsonld = "\n".join(blocks)
    og_updated = (
        '<meta property="og:updated_time" content="' + esc(dates[1]) + '">\n' if dates else ""
    )
    crumb_html = breadcrumbs(crumbs) if crumbs else ""
    head = (
        "<!doctype html>\n"
        '<html lang="en-PH">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<script async src="https://www.googletagmanager.com/gtag/js?id=G-FWE6886PKG"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag("js",new Date());gtag("config","G-FWE6886PKG");</script>\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="robots" content="'
        + ("noindex, follow" if path == "/404.html" else "index, follow")
        + '">\n'
        "<title>" + esc(title) + "</title>\n"
        '<meta name="description" content="' + esc(desc) + '">\n'
        '<link rel="canonical" href="' + canonical + '">\n'
        '<link rel="alternate" hreflang="en-PH" href="' + canonical + '">\n'
        '<link rel="alternate" hreflang="x-default" href="' + canonical + '">\n'
        '<meta property="og:site_name" content="Luminavale">\n'
        '<meta property="og:type" content="' + og_type + '">\n'
        '<meta property="og:locale" content="en_PH">\n'
        '<meta property="og:title" content="' + esc(title) + '">\n'
        '<meta property="og:description" content="' + esc(desc) + '">\n'
        '<meta property="og:url" content="' + canonical + '">\n'
        + og_updated +
        '<meta property="og:image" content="' + C.BASE_URL + '/assets/og-image.png">\n'
        '<meta property="og:image:type" content="image/png">\n'
        '<meta property="og:image:width" content="1200">\n'
        '<meta property="og:image:height" content="630">\n'
        '<meta property="og:image:alt" content="Luminavale: PCSO lotto results, every draw">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        '<meta name="twitter:image" content="' + C.BASE_URL + '/assets/og-image.png">\n'
        '<meta name="twitter:title" content="' + esc(title) + '">\n'
        '<meta name="twitter:description" content="' + esc(desc) + '">\n'
        '<meta name="theme-color" content="#0b5b57">\n'
        '<link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">\n'
        '<link rel="icon" type="image/x-icon" sizes="48x48" href="/favicon.ico">\n'
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=IBM+Plex+Sans:wght@400;500;600&family=JetBrains+Mono:wght@600&display=swap">\n'
        '<link rel="stylesheet" href="/assets/styles.css?v=' + ASSET_CSS_VER + '">\n'
        + jsonld
        + "\n</head>\n<body>\n"
        '<a class="skip" href="#main">Skip to results</a>\n'
    )
    # Contextual draw-hub links (2026-12-25 inlink audit: homepage had
    # 0 body source pages, /5pm/ 7 and /9pm/ 16 total vs /2pm/ 395 --
    # footer-only. Varied anchors, self-link excluded.)
    # 2026-12-27 audit (406 sitemap pages): yesterday/STL/hearing/
    # schedule hubs had 0-3 contextual source pages (footer only) and
    # /stl-result-history/ only 2 inbound. Pool widened to 12 hubs;
    # each page links a rotating window of 4, so every hub earns
    # contextual links from roughly a third of the site.
    _hubs = [
        ("/pcso-lotto-results-today/",
         ["all PCSO lotto results today", "every game and draw today",
          "the full results board for today"]),
        ("/pcso-lotto-results-yesterday/",
         ["PCSO lotto results yesterday", "yesterday's winning numbers",
          "the full results board for yesterday"]),
        ("/stl-result-today/",
         ["the STL result today", "today's STL Pares and Swer3 results",
          "STL results by province today"]),
        ("/stl-result-yesterday/",
         ["the STL result yesterday", "yesterday's STL results",
          "STL Pares and Swer3 yesterday"]),
        ("/swertres-hearing-today/",
         ["Swertres hearing today", "today's Swertres hearing numbers",
          "the Swertres hearing board"]),
        ("/ez2-hearing-today/",
         ["EZ2 hearing today", "today's EZ2 hearing numbers",
          "the EZ2 hearing board"]),
        ("/2pm-lotto-result-today/",
         ["the 2PM lotto result today", "2PM Swertres and EZ2 results",
          "today's midday PCSO draws"]),
        ("/5pm-lotto-result-today/",
         ["the 5PM lotto draw results", "5PM Swertres and EZ2 results",
          "today's 5PM PCSO draws"]),
        ("/9pm-lotto-result-today/",
         ["the 9PM lotto results", "9PM Swertres and EZ2 results",
          "tonight's 9PM PCSO draws"]),
        ("/pcso-lotto-schedule/",
         ["the PCSO lotto schedule", "draw days and times for every game",
          "when each PCSO game draws"]),
        ("/stl-result-history/",
         ["STL result history", "past STL results by date",
          "the STL results archive"]),
        ("/lotto-hearing-today/",
         ["lotto hearing today", "how hearing numbers work",
          "the lotto hearing guide"]),
    ]
    _variant = sum(path.encode()) % 3
    _start = sum(path.encode()) % len(_hubs)
    _window = [_hubs[(_start + i) % len(_hubs)] for i in range(5)]
    _links = [
        '<a href="{}">{}</a>'.format(href, labels[_variant])
        for href, labels in _window if href != path
    ][:4]
    _hub_block = (
        '\n<div class="wrap"><section aria-label="Draw hubs">'
        "<p>Checking another draw? See " + ", ".join(_links[:-1])
        + " and " + _links[-1] + ", all in Philippine time.</p>"
        "</section></div>\n"
    ) if path != "/404.html" else ""
    tail = (
        _hub_block
        + "\n</main>\n"
        + footer()
        + '\n<script src="/assets/app.js?v=' + ASSET_JS_VER + '" defer></script>\n'
        "</body>\n</html>\n"
    )
    return (
        head
        + header(path)
        + '\n<main id="main">\n<div class="wrap">\n'
        + crumb_html
        + "\n</div>\n"
        + body
        + tail
    )


PAGES = []  # (path, lastmod, priority)


def write_page(path, html_text, lastmod, priority="0.6"):
    if path == "/":
        target = OUT / "index.html"
    else:
        target = OUT / path.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html_text, encoding="utf-8")
    PAGES.append((path, lastmod, priority))


# ---------------------------------------------------------------------------
# Shared components
# ---------------------------------------------------------------------------


def result_panel(g, row, big=True):
    cls = "panel panel--hero" if big else "panel"
    meta = []
    if row["jackpot"] is not None:
        meta.append(
            '<div class="stat"><span class="stat-label">{}</span>'
            '<span class="stat-value">{}</span></div>'.format(
                esc(g["prize_label"]), peso(row["jackpot"], short=big)
            )
        )
    if row["winners"] is not None:
        meta.append(
            '<div class="stat"><span class="stat-label">Winners</span>'
            '<span class="stat-value">{:,}</span></div>'.format(row["winners"])
        )
    meta_html = '<div class="stat-row">{}</div>'.format("".join(meta)) if meta else ""
    return (
        '<article class="{}">\n'
        '  <header class="panel-head">\n'
        "    <div>\n"
        '      <p class="panel-game">{}</p>\n'
        '      <p class="panel-date">{} &middot; {} PHT</p>\n'
        "    </div>\n"
        '    <span class="slot">{} draw</span>\n'
        "  </header>\n"
        '  <div class="panel-balls">{}</div>\n'
        "  {}\n"
        "</article>"
    ).format(
        cls,
        esc(g["name"]),
        short_date(row["date"]),
        fmt_time(row["time"]),
        slot_label(row["time"]),
        balls(row["numbers"], gold=(g["kind"] == "lotto")),
        meta_html,
    )


def draw_row(g, row, show_game=False):
    prize = ""
    if row["jackpot"] is not None:
        prize = '<span class="row-prize">{}</span>'.format(peso(row["jackpot"], short=True))
    game_tag = '<span class="row-game">{}</span>'.format(esc(g["short"])) if show_game else ""
    win = ""
    if row["winners"] is not None:
        win = '<span class="row-winners">{:,} winners</span>'.format(row["winners"])
    return (
        '<li class="draw-row">\n'
        '  <div class="row-left">\n'
        '    <span class="row-date">{} &middot; {}</span>\n'
        "    {}\n"
        "  </div>\n"
        "  {}\n"
        '  <div class="row-right">{}{}</div>\n'
        "</li>"
    ).format(short_date(row["date"]), fmt_time(row["time"]), game_tag, balls(row["numbers"]), prize, win)


def game_links(g):
    base = g["base"]
    return (
        '<nav class="quick-links" aria-label="More for {}">\n'
        '  <a href="/{}-result/">Latest result</a>\n'
        '  <a href="/{}-result-yesterday/">Yesterday</a>\n'
        '  <a href="/{}-schedule/">Draw schedule</a>\n'
        '  <a href="/{}-prize/">Prizes</a>\n'
        '  <a href="/how-to-play-{}/">How to play</a>\n'
        '  <a href="/{}-faq/">FAQ</a>\n'
        "</nav>"
    ).format(esc(g["short"]), base, base, base, base, base, base)


def source_note():
    return (
        '<p class="source-note">Source: PCSO official result pages. Winning combinations are '
        "republished exactly as released; prize amounts are the announced figures for that draw. "
        "Always confirm with PCSO before claiming.</p>"
    )


def prize_tier_table(g):
    """The prize-tier table for a game, identical to its /{game}-prize/ page.

    Lotto games get the full Match 6/5/4/3 table with pool amounts; digit
    games and 6D/4D get the fixed-tier list. Per-draw, per-tier winner counts
    are NOT shown: the source data only carries the jackpot winner count, so
    anything more specific would be invented.
    """
    if g["key"] in C.PRIZE_TIERS:
        rows = []
        for match, amount, note in C.PRIZE_TIERS[g["key"]]:
            if amount == "Jackpot":
                shown = "Jackpot (pari-mutuel)"
            else:
                shown = "<strong>&#8369;{}</strong>".format("{:,}".format(int(amount.replace(",", ""))))
            rows.append((esc(match), shown, esc(note)))
        return table(
            ["Your ticket matches", "Prize", "How it is paid"],
            rows,
            caption="{} prize tiers (Match 5 and Match 4 are shared pools)".format(g["name"]),
        )
    if g["kind"] == "lotto":
        tiers = [("Exact order", "Prize pool for the draw, shared between the winning tickets")]
    else:
        if g["key"] == "swertres":
            tiers = [
                ("Straight", "Exact order match, P4,500 per P10 play"),
                ("Rambolito", "Any order match: P750 per P10 play with three different digits, "
                               "P1,500 per P10 play when one digit repeats"),
            ]
        elif g["key"] == "ez2":
            tiers = [
                ("Straight", "Exact order match, P4,000 per P10 play"),
                ("Rambol", "Either order match, P2,000 per P10 play"),
            ]
        else:
            tiers = [
                ("Straight", "Exact order match, fixed prize per P10 play"),
                ("Rambolito / Rambol", "Any order match, lower fixed prize per P10 play"),
            ]
    tier_html = "".join(
        '<li><span class="tier-name">{}</span><span class="tier-desc">{}</span></li>'.format(esc(a), esc(b))
        for a, b in tiers
    )
    return '<ul class="tier-list">' + tier_html + "</ul>"


def recent_winners_block(game=None, limit=6):
    """'Recent jackpot winners' — links to the newest winner-story pages.

    game=None takes the newest winners across all five lotto games; otherwise
    that game only. Digit games and 6D/4D have no winner-story pages, so the
    block is empty for them and the caller omits the section.
    """
    keys = ("6-58", "6-55", "6-49", "6-45", "6-42") if game is None else [game["key"]]
    pool = []
    for key in keys:
        g = C.GAME_BY_KEY[key]
        for r in BY_GAME.get(key, []):
            p = month_pages.winner_path(g, r)
            if p:
                pool.append((r["stamp"], g, r, p))
    pool.sort(key=lambda x: x[0], reverse=True)
    pool = pool[:limit]
    if not pool:
        return ""
    items = "".join(
        '<li><a href="{}">{} &middot; {} &middot; {:,} winner{} &middot; {} jackpot</a></li>'.format(
            p,
            esc(g["short"]),
            short_date(r["date"]),
            r["winners"],
            "" if r["winners"] == 1 else "s",
            peso(r["jackpot"], short=True) if r["jackpot"] is not None else "Jackpot",
        )
        for _, g, r, p in pool
    )
    return '<ul class="winners-list">' + items + "</ul>"


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------


def build_home():
    latest_stamp = ROWS[-1]["stamp"]
    events = upcoming(6)
    next_items = "".join(
        '<li><span class="next-name">{}</span>'
        '<time datetime="{}">{}</time></li>'.format(
            esc(g["short"]), iso(stamp), short_date(stamp.date()) + " &middot; " + fmt_time(t)
        )
        for stamp, g, t in events
    )
    countdown_attr = ' data-next="{}"'.format(iso(events[0][0])) if events else ""

    cards = []
    today_draws = []
    for g in C.GAMES:
        rows = BY_GAME.get(g["key"], [])
        if not rows:
            continue
        today_rows = [r for r in rows if r["date"] == TODAY]
        for t in g["times"]:
            if g["days"] is not None and TODAY.weekday() not in g["days"]:
                continue
            match = next((r for r in today_rows if r["time"] == t), None)
            today_draws.append((g, t, match))
        latest = rows[-1]
        label = "Today" if latest["date"] == TODAY else short_date(latest["date"])
        jack = ""
        if latest["jackpot"] is not None:
            jack = '<p class="card-prize">{} {}</p>'.format(esc(g["prize_label"]), peso(latest["jackpot"], short=True))
        cards.append(
            '<a class="game-card" href="/{}-result/">\n'
            '  <div class="card-head"><span class="card-name">{}</span><span class="card-when">{}</span></div>\n'
            "  {}\n"
            "  {}\n"
            '  <span class="card-cta">{} result today</span>\n'
            "</a>".format(
                g["base"],
                esc(g["short"]),
                label,
                balls(latest["numbers"], gold=(g["kind"] == "lotto")),
                jack,
                esc(g["name"]),
            )
        )

    today_html = []
    for g, t, match in today_draws:
        if match:
            today_html.append(
                '<li class="today-row is-done"><span class="today-game">{}</span>'
                '<span class="today-time">{}</span>{}'
                '<span class="today-state">Released</span></li>'.format(
                    esc(g["short"]), fmt_time(t), balls(match["numbers"], gold=(g["kind"] == "lotto"))
                )
            )
        else:
            today_html.append(
                '<li class="today-row"><span class="today-game">{}</span>'
                '<span class="today-time">{}</span>'
                '<span class="today-empty">Not released yet</span>'
                '<span class="today-state">Pending</span></li>'.format(esc(g["short"]), fmt_time(t))
            )

    # GEO (2026-12-20): computed conclusion in the hero, from the same
    # today_draws / BY_GAME rows the cards below render, so an AI answer
    # engine can cite today's numbers without scraping the cards. When no
    # draw for TODAY is in the archive yet, it says so and names the latest
    # released result per game instead of passing old numbers off as today's.
    released_today = [(g, t, m) for g, t, m in today_draws if m]
    if released_today:
        hero_conclusion = (
            "PCSO results released today, {} (Philippine Time): ".format(long_date(TODAY))
            + "; ".join(
                "{} {} at {}".format(g["short"], "-".join(m["numbers"]), fmt_time(t))
                for g, t, m in released_today
            )
            + ". Draws not listed here have not been released yet."
        )
    else:
        latest_bits = []
        for g in C.GAMES:
            rows_g = BY_GAME.get(g["key"], [])
            if rows_g:
                r = rows_g[-1]
                latest_bits.append(
                    "{} {} ({}, {})".format(
                        g["short"], "-".join(r["numbers"]),
                        short_date(r["date"]), fmt_time(r["time"]),
                    )
                )
        hero_conclusion = (
            "No PCSO draw for today, {}, is in the archive yet. "
            "The latest released results are: ".format(long_date(TODAY))
            + "; ".join(latest_bits)
            + " (Philippine Time)."
        )

    # Real GSC query alignment (2026-12-25 audit): "swertres result
    # today" is the top query (37 imp/28d, pos 7.3 last 7d) landing on
    # the homepage, whose FAQ never asked it. Computed from the same
    # released_today rows as the hero conclusion.
    sw_today = [(t, m) for g, t, m in released_today if g["key"] == "swertres"]
    if sw_today:
        sw_answer = (
            "The Swertres result today, {} (Philippine Time), is: ".format(long_date(TODAY))
            + "; ".join("{} at {}".format("-".join(m["numbers"]), fmt_time(t))
                        for t, m in sw_today)
            + ". Swertres is drawn at 2:00 PM, 5:00 PM and 9:00 PM PHT; "
              "slots not listed have not been released yet."
        )
    else:
        sw_rows = BY_GAME.get("swertres", [])
        sw_last = sw_rows[-1] if sw_rows else None
        sw_answer = (
            "No Swertres draw for today, {}, has been released yet. "
            "Swertres is drawn at 2:00 PM, 5:00 PM and 9:00 PM Philippine "
            "Time.".format(long_date(TODAY))
            + (" The latest released Swertres result is {} on {} at {} PHT.".format(
                "-".join(sw_last["numbers"]), short_date(sw_last["date"]),
                fmt_time(sw_last["time"])) if sw_last else "")
        )
    faq_pairs = [("What is the Swertres result today?", sw_answer)] + C.HOME_FAQ + C.HOME_FAQ_EXTRA
    if christmas_658_active():
        faq_pairs = [CHRISTMAS_658_FAQ] + faq_pairs
    faq_html = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
        for q, a in faq_pairs
    )

    latest_rows = []
    for g in C.GAMES:
        rows = BY_GAME.get(g["key"], [])
        if not rows:
            continue
        r = rows[-1]
        latest_rows.append(
            (
                '<a href="/{}-result/">{}</a>'.format(g["base"], esc(g["name"])),
                '<a href="{}">{}</a>'.format(date_href(r["date"]), short_date(r["date"])),
                fmt_time(r["time"]),
                balls(r["numbers"], gold=(g["kind"] == "lotto"), small=True),
                peso(r["jackpot"], short=True) if r["jackpot"] is not None else "Fixed",
                "{:,}".format(r["winners"]) if r["winners"] is not None else "n/a",
            )
        )
    latest_table = table(
        ["Game", "Latest draw", "Time", "Winning numbers", "Prize", "Winners"],
        latest_rows,
        caption="Most recent draw for each of the nine PCSO games",
    )

    schedule_rows = []
    for g in C.GAMES:
        schedule_rows.append(
            (
                '<a href="/{}-result/">{}</a>'.format(g["base"], esc(g["short"])),
                draw_days_text(g),
                ", ".join(fmt_time(t) for t in g["times"]),
                '<a href="/{}-schedule/">Schedule</a>'.format(g["base"]),
            )
        )
    schedule_table = table(
        ["Game", "Draw days", "Draw times (PHT)", "Details"],
        schedule_rows,
        caption="PCSO draw schedule, Philippine time (UTC+8)",
    )

    # Prizes at a glance (foundation pass 2026-12-02): the homepage carried
    # only the results and schedule tables. One summary row per game, built
    # only from data this site already publishes: the PCSO prize matrix in
    # C.PRIZE_TIERS (lotto games), the fixed per-P10 rates in the game copy
    # (Swertres P4,500, EZ2 P4,000), and the pari-mutuel rule for 6D/4D.
    # The full tier table for each game stays on its own prize page.
    prize_rows = []
    for g in C.GAMES:
        rows = BY_GAME.get(g["key"], [])
        if not rows:
            continue
        if g["key"] in C.PRIZE_TIERS:
            top = "Jackpot (pari-mutuel), from {}".format(peso(g["minjackpot"]))
            how = "Shared equally between all jackpot tickets"
        elif g["key"] == "swertres":
            top = "P4,500 per P10 play (Straight)"
            how = "Fixed prize per P10 play"
        elif g["key"] == "ez2":
            top = "P4,000 per P10 play (Straight)"
            how = "Fixed prize per P10 play"
        else:  # 6D / 4D: pari-mutuel, the amount varies per draw
            top = "Varies per draw (pari-mutuel)"
            how = "Shared between the exact-order winners"
        prize_rows.append(
            (
                '<a href="/{}-result/">{}</a>'.format(g["base"], esc(g["name"])),
                top,
                how,
                '<a href="/{}-prize/">Full prize tiers</a>'.format(g["base"]),
            )
        )
    prize_table = table(
        ["Game", "Top prize", "How it is paid", "Details"],
        prize_rows,
        caption="Top prize for each of the nine PCSO games",
    )

    month_start = TODAY.replace(day=1)
    month_days = [d for d in ALL_DATES if d.year == TODAY.year and d.month == TODAY.month]
    month_days.sort(reverse=True)
    calendar_rows = [
        (
            '<a href="{}">{}</a>'.format(date_href(d), short_date(d)),
            d.strftime("%A"),
            "{} draws".format(len(BY_DATE[d])),
            ", ".join(
                C.GAME_BY_KEY[key]["short"]
                for key in dict.fromkeys(r["game"] for r in BY_DATE[d])
            ),
        )
        for d in month_days
    ]
    calendar_table = table(
        ["Draw date", "Day", "Results", "Games"],
        calendar_rows,
        caption="Draw dates in " + month_start.strftime("%B %Y"),
    ) if calendar_rows else ""

    # Descriptive anchors on purpose (2026-12-13): GSC showed the homepage
    # taking 113/117 impressions while game hubs were invisible, and the
    # homepage carried zero "result today" anchor text. Hub chips name the
    # page they point at; slot chips point at the slot aggregate pages,
    # which previously had no homepage link at all.
    hub_chips = "".join(
        '<a class="chip" href="/{}-result/">{} result today</a>'.format(g["base"], esc(g["short"]))
        for g in C.GAMES
    )
    quick_links = (
        '<div class="chips chips--tight">'
        '<a class="chip" href="/pcso-lotto-results-today/">PCSO lotto results today</a>'
        + hub_chips
        + "</div>"
        '<div class="chips chips--tight">'
        '<a class="chip" href="/2pm-lotto-result-today/">PCSO midday result (2PM)</a>'
        '<a class="chip" href="/5pm-lotto-result-today/">5PM lotto draw results</a>'
        '<a class="chip" href="/9pm-lotto-result-today/">9PM lotto results</a>'
        '<a class="chip" href="/swertres-result-9pm/">Swertres 9PM result</a>'
        '<a class="chip" href="/swertres-result-5pm/">Swertres 5PM result</a>'
        '<a class="chip" href="/swertres-result-2pm/">Swertres 2PM result</a>'
        '<a class="chip" href="/ez2-result-9pm/">EZ2 9PM result</a>'
        '<a class="chip" href="/ez2-result-5pm/">EZ2 5PM result</a>'
        '<a class="chip" href="/ez2-result-2pm/">EZ2 2PM result</a>'
        '<a class="chip" href="/pcso-lotto-results-yesterday/">Results yesterday</a>'
        '<a class="chip chip--ghost" href="/swertres-hearing-today/">Swertres hearing today</a>'
        '<a class="chip chip--ghost" href="/ez2-hearing-today/">EZ2 hearing today</a>'
        '<a class="chip chip--ghost" href="/how-to-claim-prize/">How to claim a prize</a>'
        "</div>"
    )
    recent_dates = '<div class="chips chips--tight">' + "".join(
        '<a class="chip" href="{}">{}</a>'.format(date_href(d), short_date(d))
        for d in sorted(ALL_DATES, reverse=True)[:12]
    ) + '<a class="chip chip--ghost" href="/result/">All dates</a></div>'

    prose_html = "".join(
        '<div class="prose-block"><h2>{}</h2>{}</div>'.format(
            esc(heading), "".join("<p>{}</p>".format(p) for p in paras)
        )
        for heading, paras in C.HOME_SECTIONS
    )

    months = sorted({(d.year, d.month) for d in ALL_DATES}, reverse=True)[:6]
    month_links = "".join(
        '<a class="chip" href="/result/{}/{:02d}/">{}</a>'.format(y, m, dt.date(y, m, 1).strftime("%B %Y"))
        for y, m in months
    )

    body = (
        '<section class="hero">\n'
        '  <div class="wrap hero-inner">\n'
        "    <h1>PCSO Lotto Results Today</h1>\n"
        '    <p class="lede">Results from the Philippine Charity Sweepstakes Office (PCSO): '
        "Swertres (3D), EZ2 (2D) and the six-number Lotto games, with winning "
        "combinations, announced prizes and winner counts, in Philippine time.</p>\n"
        '    <p class="lede"><strong>' + esc(hero_conclusion) + "</strong></p>\n"
        + christmas_658_notice(link=True)
        + '    <div class="hero-bar">\n'
        '      <div class="hero-date">\n'
        '        <span class="hero-date-label">Today</span>\n'
        "        <strong>" + long_date(TODAY) + "</strong>\n"
        '        <span class="hero-date-zone">Philippine Time (UTC+8)</span>\n'
        '        <span class="hero-updated">Updated {} at {} PHT</span>\n'.format(
            short_date(latest_stamp.date()), fmt_time(latest_stamp.strftime("%H:%M"))
        )
        + "      </div>\n"
        '      <div class="countdown" id="countdown"' + countdown_attr + ">\n"
        '        <span class="countdown-label">Next draw</span>\n'
        '        <span class="countdown-value" id="countdown-value">--:--:--</span>\n'
        '        <span class="countdown-note" id="countdown-note">&nbsp;</span>\n'
        "      </div>\n"
        "    </div>\n"
        "  </div>\n"
        "</section>\n\n"
        '<section class="section">\n'
        '  <div class="wrap">\n'
        '    <div class="section-head">\n'
        "      <h2>Latest results</h2>\n"
        "      <p>Most recent draw for each game. The date on every card is the draw date, so nothing is "
        "passed off as newer than it is.</p>\n"
        "    </div>\n"
        '    <div class="card-grid">' + "".join(cards) + "</div>\n"
        "    <h2 class=\"sub-head\">Jump straight to a result</h2>\n"
        + quick_links
        + "\n  </div>\n"
        "</section>\n\n"
        '<section class="section section--tint">\n'
        '  <div class="wrap">\n'
        "    <h2>Recent jackpot winners</h2>\n"
        '    <p class="section-sub">The most recent draws that produced a jackpot winner, with the '
        "announced jackpot. Each story names the winning combination and the draw date.</p>\n"
        + recent_winners_block(None, limit=4)
        + '\n    <p class="muted">Full index: <a href="/winners/">every jackpot-winning draw</a> '
        '&middot; <a href="/jackpot/">jackpot history and rollovers</a></p>\n'
        "  </div>\n"
        "</section>\n\n"
        '<section class="section">\n'
        '  <div class="wrap">\n'
        "    <h2>Statistics and tools</h2>\n"
        '    <p class="section-sub">Computed from the full published archive, '
        "refreshed after each draw.</p>\n"
        '    <div class="chips">'
        '<a class="chip" href="/lotto-statistics/">Lotto statistics by draw time</a>'
        '<a class="chip" href="/hot-cold-numbers/">Hot and cold numbers</a>'
        '<a class="chip" href="/lotto-ticket-checker/">Ticket checker</a>'
        '<a class="chip" href="/winners/">Jackpot winners</a>'
        '<a class="chip" href="/jackpot/">Jackpot history</a>'
        "</div>\n"
        "  </div>\n"
        "</section>\n\n"
        '<section class="section">\n'
        '  <div class="wrap">\n'
        '    <div class="section-head">\n'
        "      <h2>Every game on one table</h2>\n"
        "      <p>The same nine results in a single table, with the draw date linked to that "
        "day&rsquo;s full PCSO board.</p>\n"
        "    </div>\n"
        + latest_table
        + '\n    <div class="section-head section-head--spaced">\n'
        "      <h2>PCSO draw schedule</h2>\n"
        "      <p>Swertres and EZ2 run three times a day. The other seven games draw once, at "
        "9:00 PM, on the days listed.</p>\n"
        "    </div>\n"
        + schedule_table
        + '\n    <div class="section-head section-head--spaced">\n'
        "      <h2>Prizes at a glance</h2>\n"
        "      <p>What each game pays at the top, and how the prize is shared. "
        "Match 5 and Match 4 pay from shared pools and Match 3 pays a fixed amount "
        "per ticket; PCSO reviews the matrix from time to time and the ticket is "
        "the authority.</p>\n"
        "    </div>\n"
        + prize_table
        + "\n  </div>\n"
        "</section>\n\n"
        '<section class="section section--tint">\n'
        '  <div class="wrap two-col">\n'
        "    <div>\n"
        "      <h2>Today&rsquo;s draw board</h2>\n"
        '      <p class="section-sub">' + long_date(TODAY) + " &middot; all draw times in PHT.</p>\n"
        '      <ul class="today-list">' + "".join(today_html) + "</ul>\n"
        '      <p class="muted">Draws that have not been released are marked as pending. We never fill a '
        "missing draw with an older result.</p>\n"
        "    </div>\n"
        '    <aside class="next-box">\n'
        "      <h2>Coming up</h2>\n"
        '      <ul class="next-list">' + next_items + "</ul>\n"
        '      <a class="btn" href="/pcso-lotto-results-today/">Full results for today</a>\n'
        "    </aside>\n"
        "  </div>\n"
        "</section>\n\n"
        '<section class="section">\n'
        '  <div class="wrap">\n'
        '    <div class="section-head">\n'
        "      <h2>Browse the archive</h2>\n"
        "      <p>Every draw date since January 2024, one page per day.</p>\n"
        "    </div>\n"
        '    <div class="chips">' + month_links + '<a class="chip chip--ghost" href="/result/">All dates</a>'
        '<a class="chip chip--ghost" href="/pcso-lotto-results-by-date/">PCSO results by date</a></div>\n'
        "    <h2 class=\"sub-head\">" + month_start.strftime("%B %Y") + " draw calendar</h2>\n"
        "    <p class=\"muted\">Every date below has a page with all nine games, the announced prizes "
        "and the winner counts.</p>\n"
        "    <h2 class=\"sub-head\">Recent draw dates</h2>\n"
        + recent_dates
        + "\n"
        + calendar_table
        + "\n  </div>\n"
        "</section>\n\n"
        '<section class="section">\n'
        '  <div class="wrap">\n'
        + prose_html
        + "\n  </div>\n"
        "</section>\n\n"
        '<section class="section section--tint">\n'
        '  <div class="wrap">\n'
        "    <h2>Questions about PCSO results</h2>\n"
        '    <div class="faq">' + faq_html + "</div>\n"
        "  </div>\n"
        "</section>"
    )

    write_page(
        "/",
        shell(
            "/",
            "Swertres 3D & PCSO Lotto Results Today, " + short_date(TODAY),
            "Swertres result today plus EZ2 (2D), 6/58, 6/55, 6/49, 6/45, 6/42, 6D and 4D PCSO lotto results in Philippine time, with prizes and winners.",
            body,
            schemas=[
                faq_schema(faq_pairs),
                {
                    "@context": "https://schema.org",
                    "@type": "WebSite",
                    "name": C.SITE_NAME,
                    "url": C.BASE_URL,
                    "inLanguage": "en-PH",
                },
            ],
            dates=dates_for(ROWS),
        ),
        LATEST_DATE.isoformat(),
        "1.0",
    )


# ---------------------------------------------------------------------------
# Per-game pages
# ---------------------------------------------------------------------------


def extra_landing_links(g):
    chips = []
    if g["key"] in C.GAME_HISTORY_COPY:
        chips.append('<a class="chip" href="{}">Full {} history</a>'.format(
            C.GAME_HISTORY_COPY[g["key"]]["path"], esc(g["short"])))
    for slug in ("9pm", "5pm", "2pm"):
        if C.SLOT_BY_SLUG[slug]["time"] in g["times"]:
            chips.append('<a class="chip chip--ghost" href="{}">All {} results</a>'.format(
                C.SLOT_AGG[slug]["path"], C.SLOT_BY_SLUG[slug]["label"]))
    return '<div class="chips landing-chips">{}</div>'.format("".join(chips)) if chips else ""


def build_game_result(g):
    rows = BY_GAME.get(g["key"], [])
    if not rows:
        return
    base = "/" + g["base"] + "-result/"
    alias = C.GAME_ALIASES.get(g["key"])
    latest = rows[-1]
    alias_html = (
        '<p class="alias-line">Also known as {}. Latest result: {} on {} '
        'at {} PHT.</p>'.format(
            esc(alias), "-".join(latest["numbers"]),
            short_date(latest["date"]), fmt_time(latest["time"]))
        if alias else ""
    )
    latest_day = latest["date"]
    day_rows = sorted([r for r in rows if r["date"] == latest_day], key=lambda r: r["time"])
    panels = "".join(result_panel(g, r, big=(r is day_rows[-1])) for r in day_rows)
    recent = list(reversed(rows[-45:] if g["days"] is None else rows[-30:]))
    history = table(
        [
            "Draw date",
            "Draw time",
            "Winning numbers",
            "Prize",
            "Winners",
        ],
        [
            (
                '<a href="{}">{}</a>'.format(date_href(r["date"]), short_date(r["date"])),
                fmt_time(r["time"]),
                balls(r["numbers"], gold=(g["kind"] == "lotto"), small=True),
                peso(r["jackpot"], short=True) if r["jackpot"] is not None else "Fixed prize",
                "{:,}".format(r["winners"]) if r["winners"] is not None else "n/a",
            )
            for r in recent
        ],
        caption="Last {} {} draws with date, prize and winner count".format(len(recent), esc(g["short"])),
    )
    slot_html = ""
    if g["days"] is None and len(g["times"]) > 1:
        links = "".join(
            '<a class="chip" href="/{}-result-{}/">{} {} result</a>'.format(g["base"], s["slug"], esc(g["short"]), s["label"])
            for s in C.SLOTS
        )
        slot_html = (
            '<h2>Results by draw time</h2>'
            '<p class="section-sub">Each {} draw settles on its own, so every slot has its own page '
            "with the numbers and the full history for that time.</p>"
            '<div class="chips">{}</div>'
        ).format(esc(g["short"]), links)
    notes = list(C.RESULT_NOTES.get(g["key"], []))
    if alias and notes:
        notes[0] = "Also known as {}. {}".format(alias, notes[0])
    notes_html = '<div class="prose-block"><h2>About this board</h2>{}</div>'.format(
        "".join("<p>{}</p>".format(p) for p in notes)
    )
    prize_alias = (
        '<p class="muted alias-prize">Prize figures in each panel are the announced amounts for that '
        "draw. The game is also known as {}, and if nobody matches all six numbers the jackpot rolls "
        "over into the next scheduled draw.</p>".format(esc(alias))
        if alias
        else ""
    )
    page_share = share_bar(
        C.BASE_URL + base,
        "{} result for {}: {}".format(g["short"], short_date(latest_day), " ".join(latest["numbers"])),
    )
    nxt = next_draw_for(g)
    next_line = (
        "Next {} draw: <strong>{} at {} PHT</strong>.".format(
            esc(g["short"]), long_date(nxt.date()), fmt_time(nxt.strftime("%H:%M"))
        )
        if nxt
        else "Draw times for this game are listed in the schedule."
    )

    stat_blocks = [
        '<div class="stat"><span class="stat-label">Latest draw</span><span class="stat-value">{}</span></div>'.format(
            short_date(latest_day)
        ),
        '<div class="stat"><span class="stat-label">Draw time</span><span class="stat-value">{} PHT</span></div>'.format(
            fmt_time(latest["time"])
        ),
    ]
    if g["minjackpot"]:
        stat_blocks.append(
            '<div class="stat"><span class="stat-label">Starting jackpot</span><span class="stat-value">{}</span></div>'.format(
                peso(g["minjackpot"], short=True)
            )
        )
    stat_blocks.append(
        '<div class="stat"><span class="stat-label">Numbers drawn</span><span class="stat-value">{} from {}</span></div>'.format(
            g["picks"], esc(g["rng"])
        )
    )

    if g["days"] is None:
        schedule = '<li><span>Every day</span><span>{}</span></li>'.format(
            ", ".join(fmt_time(t) for t in g["times"])
        )
    else:
        schedule = "".join(
            "<li><span>{}</span><span>{}</span></li>".format(
                esc(C.WEEKDAY_NAMES[d]), ", ".join(fmt_time(t) for t in g["times"])
            )
            for d in g["days"]
        )

    # Prize tiers inline, directly after the latest results (benchmark gap 3),
    # and recent jackpot winners (benchmark gap 2). Digit games and 6D/4D have
    # no winner-story pages, so that section is omitted for them.
    if g["key"] in C.PRIZE_TIERS:
        prize_note = (
            "Amounts are the PCSO prize matrix for {}. Match 5 and Match 4 pay from shared pools, "
            "so what each winner takes home depends on how many tickets matched. Full payout rules "
            'and claiming steps are on the <a href="/{}-prize/">{} prizes</a> page.'
        ).format(esc(g["name"]), g["base"], esc(g["short"]))
    else:
        prize_note = (
            "Prizes are fixed per play for this game. Full payout rules and claiming steps are on "
            'the <a href="/{}-prize/">{} prizes</a> page.'
        ).format(g["base"], esc(g["short"]))
    prize_section = (
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Prize tiers</h2>\n"
        "    {}\n"
        '    <p class="muted">{}</p>\n'
        "  </div>\n</section>\n\n"
    ).format(prize_tier_table(g), prize_note)
    winners_html = recent_winners_block(g, limit=6)
    winners_section = (
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Recent {} jackpot winners</h2>\n"
        '    <p class="section-sub">The most recent draws that produced a jackpot winner for this game.</p>\n'
        "    {}\n"
        "  </div>\n</section>\n\n"
    ).format(esc(g["short"]), winners_html) if winners_html else ""

    heading = short_date(latest_day) + ("" if len(day_rows) == 1 else ", all three draws")
    if g["key"] == "ez2":
        # Synonym merge (2026-12-21): searchers also call EZ2 the "2 numbers"
        # game. Title unchanged; phrase goes in lede, H2 and FAQ only.
        heading = short_date(latest_day) + " \u2014 EZ2 2 numbers, all three draws"
    lede = (
        "The EZ2 2 numbers for today (2D Lotto), published in Philippine time with the announced {} "
        "and winner count.".format(esc(g["prize_label"]))
        if g["key"] == "ez2"
        else "Winning numbers for {}, published in Philippine time with the announced {} "
        "and winner count.".format(esc(g["name"]), esc(g["prize_label"]))
    )
    crumbs = [("Home", "/"), (g["short"] + " result", base)]
    body = (
        '<section class="page-head">\n<div class="wrap">\n'
        "    <h1>{} Today</h1>\n"
        "    {}\n"
        '    <p class="lede">{}</p>\n'
        "    {}\n"
        '    <div class="meta-strip">{}</div>\n'
        '    <p class="next-line">{}</p>\n'
        "    {}\n"
        "  </div>\n</section>\n\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{}</h2>\n"
        '    <div class="panel-stack">{}</div>\n'
        "    {}\n"
        "    {}\n"
        "  </div>\n</section>\n\n"
        "{}"
        '<section class="section section--tint">\n  <div class="wrap two-col">\n    <div>\n'
        '      <h2>Recent {} draws</h2>\n'
        "      {}\n"
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>Draw schedule</h2><ul class="schedule-list">{}</ul></div>\n'
        '      <div class="side-box"><h2>About {}</h2><p>{}</p></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n\n"
        "{}"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>More on {}</h2>\n"
        "    {}\n"
        "  </div>\n</section>"
    ).format(
        esc(g["kw"]),
        alias_html,
        lede,
        updated_line(latest["stamp"]),
        "".join(stat_blocks),
        next_line,
        christmas_658_notice() if g["key"] == "6-58" else "",
        heading,
        panels,
        prize_alias,
        source_note() + page_share,
        prize_section,
        esc(g["short"]),
        history,
        schedule,
        esc(g["short"]),
        esc(g["about"][0]),
        winners_section,
        esc(g["name"]),
        notes_html + slot_html + extra_landing_links(g) + game_links(g),
    )

    if g["key"] == "ez2":
        faq_items = "".join(
            '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
            for q, a in g["faq"]
        )
        body += (
            '\n\n<section class="section section--tint">\n  <div class="wrap">\n'
            "    <h2>EZ2 2 numbers questions</h2>\n"
            '    <div class="faq">{}</div>\n'
            "  </div>\n</section>"
        ).format(faq_items)

    if g["key"] == "6-58" and christmas_658_active():
        q, a = CHRISTMAS_658_FAQ
        body += (
            '\n\n<section class="section section--tint">\n  <div class="wrap">\n'
            "    <h2>Ultra Lotto 6/58 Christmas Day jackpot</h2>\n"
            '    <div class="faq"><details class="faq-item"><summary>{}</summary>'
            "<p>{}</p></details></div>\n"
            "  </div>\n</section>"
        ).format(esc(q), esc(a))

    # Per-game monthly archive. The block links every month page and each month
    # page links back here, so the archive is crawlable from both directions.
    # The month list is derived from the data, never hard-coded.
    body += "\n\n" + month_pages.archive_section(
        globals(), g, month_pages.months_for(BY_GAME.get(g["key"], []))
    )

    # Titles carry the date, like the top-ranked result pages: daily games use
    # today (the page is today's board), lotto games use the latest draw date.
    if g["key"] == "swertres":
        title = "Swertres Result Today, {}: 3D Lotto 2PM, 5PM, 9PM".format(short_date(TODAY))
    elif g["key"] == "ez2":
        title = "EZ2 Result Today, {}: 2D Lotto 2PM, 5PM, 9PM".format(short_date(TODAY))
    else:
        title = "{} Today - Latest Draw {}".format(g["kw"], short_date(latest_day))

    alt = "2PM, 5PM and 9PM" if g["days"] is None else draw_days_text(g)
    desc = "{} result for {}: {}. {} {}. Draws {} in Philippine time.".format(
        g["name"],
        short_date(latest_day),
        " ".join(latest["numbers"]),
        g["prize_label"],
        peso_plain(latest["jackpot"]),
        alt,
    )
    if len(desc) > 158:
        desc = desc[:155].rsplit(" ", 1)[0] + "..."

    write_page(
        base,
        shell(
            base,
            title,
            desc,
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                faq_schema(g["faq"]) if g["key"] == "ez2" else None,
                dataset_schema(
                    g["name"] + " results",
                    "Winning combinations and announced prizes for {} (PCSO), with the latest draw and the twelve most recent draws.".format(g["name"]),
                    base,
                    "2024-01-02/" + LATEST_DATE.isoformat(),
                ),
            ],
            crumbs=crumbs,
            dates=dates_for(rows),
        ),
        latest_day.isoformat(),
        "0.9",
    )


def build_game_yesterday(g):
    rows = BY_GAME.get(g["key"], [])
    if not rows:
        return
    base = "/" + g["base"] + "-result-yesterday/"
    target = TODAY - dt.timedelta(days=1)
    day_rows = sorted([r for r in rows if r["date"] == target], key=lambda r: r["time"])
    if not day_rows:
        prior = [r for r in rows if r["date"] < TODAY]
        if prior:
            last_day = prior[-1]["date"]
            day_rows = sorted([r for r in prior if r["date"] == last_day], key=lambda r: r["time"])
    shown_day = day_rows[0]["date"] if day_rows else None

    if day_rows:
        panels = "".join(result_panel(g, r, big=(i == len(day_rows) - 1)) for i, r in enumerate(day_rows))
        intro = "{} results for <strong>{}</strong>, in Philippine time.".format(esc(g["name"]), long_date(shown_day))
        note = source_note()
    else:
        panels = (
            '<div class="empty-state"><p>No draw has been released for this date yet.</p>'
            "<p>We publish a draw only after PCSO releases it, so this page stays empty instead of "
            "reusing an older result.</p></div>"
        )
        intro = "There is no released draw for this date."
        note = ""

    earlier = [r for r in rows if shown_day and r["date"] < shown_day]
    prev_link = ""
    if earlier:
        prev_day = earlier[-1]["date"]
        prev_link = '<a class="btn btn--ghost" href="/result/{}/{:02d}/{:02d}/">Earlier: {}</a>'.format(
            prev_day.year, prev_day.month, prev_day.day, short_date(prev_day)
        )

    crumbs = [("Home", "/"), (g["short"] + " result", "/" + g["base"] + "-result/"), ("Yesterday", base)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{} Result Yesterday</h1>\n"
        '    <p class="lede">{}</p>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <div class="panel-stack">{}</div>\n'
        "    {}\n"
        '    <div class="actions"><a class="btn" href="/{}-result/">Latest {} result</a>{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>More on {}</h2>\n    {}\n"
        "  </div>\n</section>"
    ).format(
        esc(g["short"]),
        intro,
        panels,
        note,
        g["base"],
        esc(g["short"]),
        prev_link,
        esc(g["name"]),
        game_links(g),
    )
    # CTR title (2026-12-27 teardown: bpspin/lottoagad put the winning
    # numbers in the yesterday title): numbers first-class, date kept,
    # honest shown_day when the game did not draw yesterday.
    title = title_short(g) + " Result Yesterday"
    if shown_day:
        title += ", " + short_date(shown_day)
    if day_rows:
        if len(day_rows) == 1:
            # label the slot for multi-draw games so a lone 2PM row in a
            # lagging dataset never reads as the full day
            slot = fmt_time(day_rows[0]["time"]).replace(":00 ", "") + " " if len(g["times"]) > 1 else ""
            title += ": " + slot + "-".join(day_rows[0]["numbers"])
        else:
            slots = ", ".join(
                "{} {}".format(fmt_time(r["time"]).replace(":00 ", ""), "-".join(r["numbers"]))
                for r in reversed(day_rows)
            )
            short_day = short_date(shown_day).rsplit(", ", 1)[0]
            title = g["short"].split(" (")[0] + " Yesterday " + short_day + ": " + slots
    desc = "{} result for {}: all draw slots with winning numbers, announced prizes and winner counts, published in Philippine time.".format(
        g["name"], short_date(shown_day) if shown_day else "yesterday"
    )
    if day_rows:
        desc = "{} winning numbers for {}: {}. Prizes and winner counts, Philippine time.".format(
            g["name"], short_date(shown_day),
            "; ".join("{} {}".format(fmt_time(r["time"]), "-".join(r["numbers"])) for r in day_rows),
        )[:160]
    write_page(
        base,
        shell(base, title, desc[:160], body, schemas=[breadcrumb_schema(crumbs)], crumbs=crumbs,
              dates=dates_for(day_rows) if day_rows else dates_for(rows)),
        (shown_day or TODAY).isoformat(),
        "0.7",
    )


def build_game_schedule(g):
    base = "/" + g["base"] + "-schedule/"
    nxt = next_draw_for(g)
    if g["days"] is None:
        rows = "".join(
            '<li><span>{}</span><span class="muted">Daily draw</span></li>'.format(fmt_time(t)) for t in g["times"]
        )
        rhythm = "This game runs three draws a day, seven days a week, holidays included."
    else:
        rows = "".join(
            '<li><span>{}</span><span class="muted">{}</span></li>'.format(
                esc(C.WEEKDAY_NAMES[d]), ", ".join(fmt_time(t) for t in g["times"])
            )
            for d in g["days"]
        )
        rhythm = "{} runs {} draws a week. There is no draw on the other days, and any schedule change is announced by PCSO in advance.".format(
            g["name"], len(g["days"])
        )
    next_html = (
        '<p class="next-line">Next draw: <strong>{} at {} PHT</strong>.</p>'.format(
            long_date(nxt.date()), fmt_time(nxt.strftime("%H:%M"))
        )
        if nxt
        else ""
    )
    crumbs = [("Home", "/"), (g["short"] + " result", "/" + g["base"] + "-result/"), ("Schedule", base)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{} Draw Schedule</h1>\n"
        '    <p class="lede">Draw days and times for {}, in Philippine time (UTC+8). {}</p>\n'
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>Draw days</h2>\n"
        '      <ul class="schedule-list schedule-list--wide">{}</ul>\n'
        "      <h2>Cut-off and results</h2>\n"
        "      <p>Ticket sales close before the numbers are drawn; a ticket bought after the cut-off is "
        "entered into the next draw. Results are published within minutes of the draw and appear on this "
        "site automatically.</p>\n"
        "      <p>All times on this page are Philippine time. From another time zone, convert from UTC+8: "
        "the 9:00 PM draw is 13:00 UTC.</p>\n"
        "    </div>\n"
        '    <aside class="side"><div class="side-box"><h2>At a glance</h2>\n'
        '      <ul class="fact-list">'
        "<li><span>Game</span><span>{}</span></li>"
        "<li><span>Numbers</span><span>{} from {}</span></li>"
        "<li><span>Draw days</span><span>{}</span></li>"
        "<li><span>Draw time</span><span>{} PHT</span></li>"
        "<li><span>Top prize</span><span>{}</span></li>"
        "      </ul></div></aside>\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>More on {}</h2>\n    {}\n"
        "  </div>\n</section>"
    ).format(
        esc(g["short"]),
        esc(g["name"]),
        rhythm,
        next_html,
        rows,
        esc(g["name"]),
        g["picks"],
        esc(g["rng"]),
        esc(draw_days_text(g)),
        ", ".join(fmt_time(t) for t in g["times"]),
        peso(g["minjackpot"], short=True) if g["minjackpot"] else "Fixed prize",
        esc(g["name"]),
        game_links(g),
    )
    write_page(
        base,
        shell(
            base,
            title_short(g) + " Draw Schedule: Times in PHT",
            "{} draw days and times in Philippine time, with the ticket cut-off, when results are posted, and the next scheduled draw for this game.".format(g["name"]),
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.5",
    )


def build_game_prize(g):
    base = "/" + g["base"] + "-prize/"
    crumbs = [("Home", "/"), (g["short"] + " result", "/" + g["base"] + "-result/"), ("Prizes", base)]
    paras = "".join("<p>{}</p>".format(esc(p)) for p in g["prize_paras"])
    tier_block = prize_tier_table(g)
    if g["key"] in C.PRIZE_TIERS:
        tier_block += '<p class="muted">' + C.PRIZE_TABLE_NOTE + ' Full claiming steps are on the <a href="/how-to-claim-prize/">how to claim a PCSO prize</a> page.</p>'
    jack = (
        '<div class="stat"><span class="stat-label">Starting jackpot</span><span class="stat-value">{}</span></div>'.format(
            peso(g["minjackpot"])
        )
        if g["minjackpot"]
        else '<div class="stat"><span class="stat-label">Prize type</span><span class="stat-value">{}</span></div>'.format(
            "Fixed prize" if g["rng"] == "0-9" else "Pari-mutuel"
        )
    )
    # ---- recent jackpots (C1, 2026-12-03) ---------------------------------
    # Last-12-months range and the six most recent draws, computed from
    # draws.csv. Wording branches on where the latest jackpot sits in the
    # window, so the section reads differently per game.
    pc = insights.prize_context(g, BY_GAME.get(g["key"], []), LATEST_DATE)
    last_rows = []
    for r in pc["last_draws"]:
        last_rows.append(
            (
                short_date(r["date"]),
                fmt_time(r["time"]),
                peso(r["jackpot"]) if r.get("jackpot") is not None else "n/a",
                "{:,}".format(r["winners"]) if r.get("winners") is not None else "n/a",
            )
        )
    recent_table = table(
        ["Draw date", "Draw time", "Announced jackpot" if pc["varies"] else "Prize per P10 play", "Winners"],
        last_rows,
        caption="The six most recent {} draws".format(g["short"]),
    )
    if pc["varies"]:
        spread = "a wide range" if pc["win_max"] >= 3 * pc["win_min"] else "a narrow range"
        s1 = "Across the last 12 months the announced jackpot ran from {} to {}, {}, with a median of {}.".format(
            peso(pc["win_min"]), peso(pc["win_max"]), spread, peso(pc["win_median"])
        )
        if pc.get("latest_jackpot") is None:
            # GMA fallback rows can land before the announced jackpot figure;
            # prize_context then has no latest_branch. Say so, do not crash.
            s2 = "The latest draw, on {}, has no announced jackpot figure in our data yet.".format(
                short_date(pc["latest"]["date"])
            )
        elif pc["latest_branch"] == "near_top":
            s2 = "The latest announced jackpot, {} on {}, sits near the top of that range.".format(
                peso(pc["latest_jackpot"]), short_date(pc["latest"]["date"])
            )
        elif pc["latest_branch"] == "near_bottom":
            s2 = "The latest announced jackpot, {} on {}, sits near the bottom of that range.".format(
                peso(pc["latest_jackpot"]), short_date(pc["latest"]["date"])
            )
        else:
            s2 = "The latest announced jackpot, {} on {}, sits near the middle of that range.".format(
                peso(pc["latest_jackpot"]), short_date(pc["latest"]["date"])
            )
        s3 = "The largest jackpot in that window came on {}, at {}.".format(
            short_date(pc["max_draw"]["date"]), peso(pc["max_draw"]["jackpot"])
        )
        if pc["win_max"] == pc["archive_max"]:
            s4 = "That window high is also the largest jackpot in the game's whole archive."
        else:
            s4 = "The game's all-time high of {} sits above anything in the last 12 months.".format(
                peso(pc["archive_max"])
            )
        if pc["max_draws_ago"] == 0:
            s5 = "That draw was the most recent one."
        elif pc["max_draws_ago"] <= 31:
            s5 = "That draw was {} draws ago.".format(insights.word_num(pc["max_draws_ago"]))
        else:
            s5 = "That draw was {} draws back.".format(pc["max_draws_ago"])
        recent_head = "Recent jackpots"
    else:
        spread = "a wide spread" if pc["win_max"] >= 2 * max(pc["win_min"], 1) else "a narrow spread"
        s1 = "The prize is fixed, so the last 12 months differ in winner counts, not amounts: from {:,} to {:,} winners in a single draw, {}, with a median of {:,}.".format(
            pc["win_min"], pc["win_max"], spread, pc["win_median"]
        )
        s2 = "The busiest draw in that window paid {:,} winners, on {}; the quietest paid {:,}, on {}.".format(
            pc["win_max"],
            short_date(pc["max_draw"]["date"]),
            pc["win_min"],
            short_date(pc["min_draw"]["date"]),
        )
        s3 = ""
        s4 = ""
        s5 = ""
        recent_head = "Recent winner counts"
    recent_html = (
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{}</h2>\n"
        "    {}\n"
        '    <div class="prose">{}</div>\n'
        "  </div>\n</section>\n"
    ).format(
        recent_head,
        recent_table,
        "".join("<p>{}</p>".format(p) for p in (s1, s2, s3, s4, s5) if p),
    )
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{} Prizes and Payout Rules</h1>\n"
        '    <p class="lede">How {} pays, what the advertised amounts mean, and where the official figures '
        "come from.</p>\n"
        '    <div class="meta-strip">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
        "      {}\n"
        "      <h2>Prize tiers</h2>\n"
        "      {}\n"
        '      <p class="muted">Prize amounts are set and published by PCSO. The figures printed on your '
        "ticket, or the official PCSO prize matrix, are the authority when they differ from anything "
        "written here.</p>\n"
        "    </div>\n"
        '    <aside class="side"><div class="side-box"><h2>Claiming</h2>\n'
        "      <p>Prizes are claimed at PCSO branches or authorised outlets within one year from the draw "
        "date. Bring the winning ticket; a damaged or unreadable ticket can be refused.</p>\n"
        '      <a class="btn" href="/{}-result/">See the latest result</a>\n'
        "    </div></aside>\n"
        "  </div>\n</section>\n"
        "{}"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>More on {}</h2>\n    {}\n"
        "  </div>\n</section>"
    ).format(
        esc(g["short"]),
        esc(g["name"]),
        jack,
        paras,
        tier_block,
        g["base"],
        recent_html,
        esc(g["name"]),
        game_links(g),
    )
    write_page(
        base,
        shell(
            base,
            title_short(g) + " Prizes: Payout Rules and Tiers",
            "How {} prizes work: jackpot sharing, consolation prize tiers, fixed payouts and claiming rules, in Philippine pesos. Updated for 2026.".format(g["name"]),
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.5",
    )


def build_game_howto(g):
    base = "/how-to-play-" + g["base"] + "/"
    steps = "".join(
        '<li><span class="step-num">{}</span><p>{}</p></li>'.format(i + 1, esc(s)) for i, s in enumerate(g["how_steps"])
    )
    extra = "<p>{}</p>".format(esc(g["about"][1])) if len(g["about"]) > 1 else ""
    crumbs = [("Home", "/"), (g["short"] + " result", "/" + g["base"] + "-result/"), ("How to play", base)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>How to Play {}</h1>\n"
        '    <p class="lede">The rules of {} in plain English: how many numbers you pick, how the draw '
        "works, and how a ticket wins.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>Step by step</h2>\n"
        '      <ol class="step-list">{}</ol>\n'
        "      <h2>What the draw looks like</h2>\n"
        "      <p>{}</p>\n      {}\n"
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>Quick facts</h2><ul class="fact-list">'
        "<li><span>Numbers per play</span><span>{}</span></li>"
        "<li><span>Number range</span><span>{}</span></li>"
        "<li><span>Draw days</span><span>{}</span></li>"
        "<li><span>Draw time</span><span>{} PHT</span></li>"
        "      </ul></div>\n"
        '      <div class="side-box"><h2>Play responsibly</h2>\n'
        "        <p>Lottery games are games of chance. Every combination has the same probability in a "
        "given draw, and past results do not change the odds. Set a limit before you play.</p>\n"
        "      </div>\n"
        "    </aside>\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>More on {}</h2>\n    {}\n"
        "  </div>\n</section>"
    ).format(
        esc(g["short"]),
        esc(g["name"]),
        steps,
        esc(g["about"][0]),
        extra,
        g["picks"],
        esc(g["rng"]),
        esc(draw_days_text(g)),
        ", ".join(fmt_time(t) for t in g["times"]),
        esc(g["name"]),
        game_links(g),
    )
    write_page(
        base,
        shell(
            base,
            "How to Play {}: PCSO Rules Explained".format(title_short(g)),
            "Rules of {}: numbers to pick, draw times, play types and how a ticket wins, explained step by step for new players, in plain English.".format(g["name"]),
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.5",
    )


def build_game_faq(g):
    base = "/" + g["base"] + "-faq/"
    items = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a)) for q, a in g["faq"]
    )
    crumbs = [("Home", "/"), (g["short"] + " result", "/" + g["base"] + "-result/"), ("FAQ", base)]
    if g["key"] == "ez2":
        faq_lede = (
            "The questions people ask most about the EZ2 2 numbers: draw times, prize rules and how "
            "results are published."
        )
        more_h2 = "More on EZ2 2 numbers"
    else:
        faq_lede = (
            "The questions people ask most about {}: draw times, prize rules and how "
            "results are published.".format(esc(g["name"]))
        )
        more_h2 = "More on {}".format(esc(g["name"]))
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{} FAQ</h1>\n"
        '    <p class="lede">{}</p>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <div class="faq">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>{}</h2>\n    {}\n"
        "  </div>\n</section>"
    ).format(esc(g["short"]), faq_lede, items, more_h2, game_links(g))
    write_page(
        base,
        shell(
            base,
            "{} FAQ: Draw Times and Prizes".format(title_short(g)),
            "Answers about {}: draw schedule, prize tiers, play types, ticket cost and how results are verified against the PCSO release.".format(g["name"]),
            body,
            schemas=[breadcrumb_schema(crumbs), faq_schema(g["faq"])],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.5",
    )


# ---------------------------------------------------------------------------
# Per-slot pages (Swertres and EZ2 run three draws a day)
# ---------------------------------------------------------------------------


def build_session_pages():
    for key in ("swertres", "ez2"):
        g = C.GAME_BY_KEY[key]
        rows = BY_GAME.get(key, [])
        if not rows:
            continue
        base = "/" + g["base"] + "-result/"
        for slot in C.SLOTS:
            copy = C.SESSION_COPY[(key, slot["slug"])]
            path = "/{}-result-{}/".format(g["base"], slot["slug"])
            slot_rows = [r for r in rows if r["time"] == slot["time"]]
            if not slot_rows:
                continue
            latest = slot_rows[-1]
            today_rows = [r for r in slot_rows if r["date"] == TODAY]
            if today_rows:
                panel = result_panel(g, today_rows[-1], big=True)
            else:
                stale = "No draw released for {} yet".format(short_date(TODAY))
                panel = (
                    '<article class="panel panel--pending panel--hero">'
                    '<header class="panel-head"><div>'
                    '<p class="panel-game">{}</p>'
                    '<p class="panel-date">{} draw &middot; {}</p></div>'
                    '<span class="slot slot--pending">Pending</span></header>'
                    '<p class="pending-note">The {} draw has not been released yet. Latest available '
                    '{} draw: {}, {}</p></article>'
                ).format(
                    esc(g["name"]),
                    slot["label"],
                    stale,
                    slot["label"],
                    slot["label"],
                    short_date(latest["date"]),
                    " ".join(latest["numbers"]),
                )

            recent = list(reversed(slot_rows[-30:]))
            table_rows = [
                (
                    '<a href="{}">{}</a>'.format(date_href(r["date"]), short_date(r["date"])),
                    balls(r["numbers"], gold=(g["kind"] == "lotto"), small=True),
                    peso(r["jackpot"], short=True) if r["jackpot"] is not None else "Fixed prize",
                    "{:,}".format(r["winners"]) if r["winners"] is not None else "n/a",
                )
                for r in recent
            ]
            history_table = table(
                ["Draw date", "Winning numbers", "Prize", "Winners"],
                table_rows,
                caption="Last {} draws at {:.0f} PM".format(len(recent), int(slot["time"].split(":")[0]) % 12 or 12),
            )

            window = slot_rows[-90:]
            counts = {}
            for r in window:
                for n in r["numbers"]:
                    counts[n] = counts.get(n, 0) + 1
            ranked = sorted(counts.items(), key=lambda kv: (-kv[1], int(kv[0]) if kv[0].isdigit() else 0))
            top = ranked[:8]
            freq_rows = [
                (
                    '<span class="ball ball--small">{}</span>'.format(esc(n)),
                    str(c),
                    "{:.1f}%".format(100.0 * c / max(1, len(window))),
                )
                for n, c in top
            ]
            freq_table = table(
                ["Number", "Times drawn", "Share of draws"],
                freq_rows,
                caption="Most drawn {} in the last {} {:.0f} PM draws".format(
                    "digits" if key == "swertres" else "numbers",
                    len(window),
                    int(slot["time"].split(":")[0]) % 12 or 12,
                ),
            )

            other_slots = "".join(
                '<a class="chip" href="/{}-result-{}/">{} {}</a>'.format(g["base"], s["slug"], esc(g["short"]), s["label"])
                for s in C.SLOTS
                if s["slug"] != slot["slug"]
            )
            other_slots += '<a class="chip chip--ghost" href="{}">All {} games</a>'.format(
                C.SLOT_AGG[slot["slug"]]["path"], slot["label"]
            )
            crumbs = [("Home", "/"), (g["short"] + " result", base), (slot["label"] + " result", path)]
            faq_html = "".join(
                '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
                for q, a in copy["faq"]
            )
            body = (
                '<section class="page-head">\n  <div class="wrap">\n'
                "    <h1>{}</h1>\n"
                '    <p class="lede">{}</p>\n'
                "  </div>\n</section>\n"
                '<section class="section">\n  <div class="wrap">\n'
                "    {}\n"
                '    <p class="next-line">{}</p>\n'
                "    {}\n"
                "  </div>\n</section>\n"
                '<section class="section section--tint">\n  <div class="wrap">\n'
                "    <h2>{}</h2>\n"
                "    {}\n"
                "    <p>{} draws are held for this slot in our archive, the oldest dated {}.</p>\n"
                "  </div>\n</section>\n"
                '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
                "      <h2>About the {} draw</h2>\n"
                "      {}\n"
                "    </div>\n"
                '    <aside class="side">\n'
                '      <div class="side-box"><h2>Other {} draws</h2><div class="chips">{}</div></div>\n'
                '      <div class="side-box"><h2>Full game page</h2><p>All three draws for the day, '
                "the prize table and the draw schedule are on the {} result page.</p>"
                '<a class="btn" href="{}">All {} results</a></div>\n'
                '      <div class="side-box"><h2>Digit frequency</h2><p>Counts from the last {} draws '
                "in this slot. A past count is not a forecast.</p>{}</div>\n"
                "    </aside>\n"
                "  </div>\n</section>\n"
                '<section class="section section--tint">\n  <div class="wrap">\n'
                "    <h2>{} {} draw questions</h2>\n"
                '    <div class="faq">{}</div>\n'
                "  </div>\n</section>"
            ).format(
                esc(copy["h1"]),
                copy["lede"],
                panel,
                "Latest released {} draw: <strong>{} at {} PHT</strong>.".format(
                    slot["label"], long_date(latest["date"]), slot["full"]
                ),
                share_bar(
                    C.BASE_URL + path,
                    "{}: {}".format(copy["h1"], short_date(latest["date"])),
                ),
                (
                    "EZ2 2 numbers history at {} PHT".format(slot["full"])
                    if key == "ez2"
                    else "{} history at {} PHT".format(esc(g["short"]), slot["full"])
                ),
                history_table,
                len(slot_rows),
                short_date(slot_rows[0]["date"]),
                slot["label"],
                "".join("<p>{}</p>".format(p) for p in copy["paras"]),
                esc(g["short"]),
                other_slots,
                esc(g["short"]),
                base,
                esc(g["short"]),
                len(window),
                freq_table,
                esc(g["short"]),
                slot["label"],
                faq_html,
            )

            desc = "{} {} draw result for {}: winning numbers {} with the announced prize and winner count. Full {} PHT history and schedule.".format(
                g["name"], slot["label"], short_date(latest["date"]), " ".join(latest["numbers"]), slot["full"]
            )
            if len(desc) > 158:
                desc = desc[:155].rsplit(" ", 1)[0] + "..."

            write_page(
                path,
                shell(
                    path,
                    copy["title"],
                    desc,
                    body,
                    schemas=[
                        breadcrumb_schema(crumbs),
                        dataset_schema(
                            "{} {} draw results".format(g["name"], slot["label"]),
                            "Winning combinations for the {} PHT {} draw with prize and winner count for each draw.".format(slot["full"], g["name"]),
                            path,
                            "2024-01-02/" + LATEST_DATE.isoformat(),
                        ),
                        faq_schema(copy["faq"]),
                    ],
                    crumbs=crumbs,
                    dates=dates_for(slot_rows),
                ),
                latest["date"].isoformat(),
                "0.8",
            )


# ---------------------------------------------------------------------------
# Today / yesterday aggregates
# ---------------------------------------------------------------------------


def build_today_page():
    path = "/pcso-lotto-results-today/"
    blocks = []
    any_today = False
    for g in C.GAMES:
        rows = [r for r in BY_GAME.get(g["key"], []) if r["date"] == TODAY]
        if rows:
            any_today = True
            for r in rows:
                blocks.append(result_panel(g, r, big=False))
        else:
            latest = BY_GAME[g["key"]][-1]
            off_day = g["days"] is not None and TODAY.weekday() not in g["days"]
            if off_day:
                head_note = "No draw today &middot; draws {}".format(esc(draw_days_text(g)))
                badge = "No draw"
            else:
                head_note = "No draws released for {} yet".format(short_date(TODAY))
                badge = "Pending"
            blocks.append(
                '<article class="panel panel--pending">'
                '<header class="panel-head"><div>'
                '<p class="panel-game">{}</p>'
                '<p class="panel-date">{}</p></div>'
                '<span class="slot slot--pending">{}</span></header>'
                '<p class="pending-note">Latest available: {}, {}</p></article>'.format(
                    esc(g["name"]),
                    head_note,
                    badge,
                    short_date(latest["date"]),
                    " ".join(latest["numbers"]),
                )
            )
    status = (
        '<p class="next-line">{}. Draws released so far are shown above. A slot appears here only '
        "after PCSO publishes it.</p>".format(long_date(TODAY))
        if any_today
        else '<p class="next-line">No {} draw has been released yet. The board fills in through the day, '
        "starting with the 2:00 PM Swertres and EZ2 draws.</p>".format(short_date(TODAY))
    )
    crumbs = [("Home", "/"), ("Results today", path)]
    today_rows = [r for r in ROWS if r["date"] == TODAY]
    today_dates = dates_for(today_rows) or dates_for(ROWS)
    today_stamp = max(r["stamp"] for r in today_rows) if today_rows else ROWS[-1]["stamp"]
    sched_rows = []
    for g in C.GAMES:
        if g["days"] is not None and TODAY.weekday() not in g["days"]:
            continue
        for t in g["times"]:
            match = next(
                (r for r in BY_GAME.get(g["key"], []) if r["date"] == TODAY and r["time"] == t),
                None,
            )
            slot = next((s for s in C.SLOTS if s["time"] == t), None)
            if match:
                state = '<span class="state state--ok">Released</span>'
                value = balls(match["numbers"], gold=(g["kind"] == "lotto"), small=True)
                prize = peso(match["jackpot"], short=True) if match["jackpot"] is not None else "Fixed"
            else:
                state = '<span class="state state--wait">Pending</span>'
                value = "n/a"
                prize = "n/a"
            if slot and g["key"] in ("swertres", "ez2"):
                value = value + ' <a class="inline-link" href="/{}-result-{}/">{} page</a>'.format(
                    g["base"], slot["slug"], slot["label"]
                )
            sched_rows.append(
                (
                    '<a href="/{}-result/">{}</a>'.format(g["base"], esc(g["short"])),
                    fmt_time(t),
                    state,
                    value,
                    prize,
                )
            )
    today_schedule = table(
        ["Game", "Draw time (PHT)", "Status", "Winning numbers", "Prize"],
        sched_rows,
        caption="Every PCSO draw scheduled for " + long_date(TODAY),
    )
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>PCSO Lotto Results Today: All Games, All Draws</h1>\n"
        '    <p class="lede">Every PCSO draw for {} in Philippine time: Swertres, EZ2, 6/58, 6/55, 6/49, '
        "6/45, 6/42, 6D and 4D.</p>\n"
        "    {}\n"
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <div class="panel-grid">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Today&rsquo;s full draw schedule</h2>\n"
        '    <p class="section-sub">Every draw scheduled for today, with the status of each slot. '
        "A slot stays Pending until PCSO releases it.</p>\n"
        "    {}\n"
        "  </div>\n</section>\n"
                '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Check, compare and dig deeper</h2>\n"
        '    <p class="section-sub">Tools computed from the full draw archive: '
        '<a href="/lotto-ticket-checker/">ticket checker</a>, '
        '<a href="/hot-cold-numbers/">hot and cold numbers</a>, '
        '<a href="/lotto-statistics/">lotto statistics</a>, '
        '<a href="/jackpot/">jackpot history</a> and '
        '<a href="/winners/">jackpot winners</a>.</p>\n'
        "  </div>\n</section>\n"
'<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Jump to a game</h2>\n"
        '    <div class="chips">{}</div>\n'
        "    {}\n"
        '    <p class="muted">Yesterday&rsquo;s numbers are on the <a href="/pcso-lotto-results-yesterday/">'
        'results yesterday</a> page, and every past date is in the <a href="/result/">archive</a>.</p>\n'
        "  </div>\n</section>"
    ).format(
        long_date(TODAY),
        status,
        updated_line(today_stamp),
        "".join(blocks),
        today_schedule,
        "".join('<a class="chip" href="/{}-result/">{}</a>'.format(g["base"], esc(g["short"])) for g in C.GAMES),
        share_bar(C.BASE_URL + path, "PCSO lotto results today: " + short_date(TODAY)),
    )
    if christmas_658_active():
        banner = (
            '<section class="section">\n  <div class="wrap">\n    '
            + christmas_658_notice(link=True)
            + "  </div>\n</section>\n"
        )
        marker = '<section class="section">\n  <div class="wrap">\n    <div class="panel-grid">'
        assert marker in body
        body = body.replace(marker, banner + marker, 1)
    write_page(
        path,
        shell(
            path,
            "PCSO Lotto Results Today, " + short_date(TODAY) + ": All Games",
            "All PCSO lotto results for today in Philippine time: Swertres, EZ2, 6/58, 6/55, 6/49, 6/45, 6/42, 6D and 4D, with prizes and winners. Fresh after each draw.",
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
            dates=today_dates,
        ),
        LATEST_DATE.isoformat(),
        "0.9",
    )


def build_yesterday_page():
    path = "/pcso-lotto-results-yesterday/"
    target = TODAY - dt.timedelta(days=1)
    # PCSO does not draw on every date, and the upstream dataset can lag a day.
    # The chip has to point at a date page that exists, so fall back to the most
    # recent date we actually hold rather than minting a dead /result/ URL.
    link_day = target if target in BY_DATE else (ALL_DATES[-1] if ALL_DATES else target)
    blocks = []
    if target in BY_DATE:
        for r in BY_DATE[target]:
            blocks.append(result_panel(C.GAME_BY_KEY[r["game"]], r, big=False))
        intro = "All PCSO draws released for {}.".format(long_date(target))
    else:
        intro = "No draws were released for {}.".format(long_date(target))
    crumbs = [("Home", "/"), ("Results yesterday", path)]
    yest_rows = BY_DATE.get(target, [])
    yest_dates = dates_for(yest_rows)
    yest_line = updated_line(max(r["stamp"] for r in yest_rows)) if yest_rows else ""
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>PCSO Lotto Results Yesterday</h1>\n"
        '    <p class="lede">{}</p>\n'
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Other dates</h2>\n"
        '    <div class="chips"><a class="chip" href="/pcso-lotto-results-today/">Today</a>'
        '<a class="chip" href="/result/{}/{:02d}/{:02d}/">{}</a>'
        '<a class="chip chip--ghost" href="/result/">Full archive</a></div>\n'
        "  </div>\n</section>"
    ).format(
        intro,
        yest_line,
        '<div class="panel-grid">' + "".join(blocks) + "</div>" if blocks else '<div class="empty-state"><p>No draws were released on this date.</p></div>',
        link_day.year,
        link_day.month,
        link_day.day,
        short_date(link_day),
    )
    write_page(
        path,
        shell(
            path,
            "PCSO Lotto Results Yesterday, " + short_date(target) + ": All Draws",
            "Complete PCSO lotto results for {}: Swertres, EZ2, 6/58, 6/55, 6/49, 6/45 and 6/42, with prizes and winner counts, in Philippine time.".format(short_date(target)),
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
            dates=yest_dates,
        ),
        target.isoformat(),
        "0.8",
    )


# ---------------------------------------------------------------------------
# Archive
# ---------------------------------------------------------------------------


def build_date_page(day):
    path = "/result/{}/{:02d}/{:02d}/".format(day.year, day.month, day.day)
    rows = BY_DATE[day]
    groups = {}
    for r in rows:
        groups.setdefault(r["game"], []).append(r)
    sections = []
    for g in C.GAMES:
        if g["key"] not in groups:
            continue
        panels = "".join(result_panel(g, r, big=False) for r in groups[g["key"]])
        sections.append('<div class="date-group"><h2>{}</h2><div class="panel-stack">{}</div></div>'.format(esc(g["name"]), panels))
    idx = ALL_DATES.index(day)
    nav = ""
    if idx > 0:
        prev_day = ALL_DATES[idx - 1]
        nav += '<a class="btn btn--ghost" href="/result/{}/{:02d}/{:02d}/">&larr; {}</a>'.format(
            prev_day.year, prev_day.month, prev_day.day, short_date(prev_day)
        )
    if idx + 1 < len(ALL_DATES):
        next_day = ALL_DATES[idx + 1]
        nav += '<a class="btn btn--ghost" href="/result/{}/{:02d}/{:02d}/">{} &rarr;</a>'.format(
            next_day.year, next_day.month, next_day.day, short_date(next_day)
        )
    crumbs = [("Home", "/"), ("Archive", "/result/"), (short_date(day), path)]
    # ---- what stood out on this date (C1, 2026-12-03) --------------------
    # Computed from draws.csv: this date's draw count against the site's
    # daily average, any jackpot won that day, and the day's largest
    # announced jackpot against that game's archive median.
    dc = insights.date_context(day, rows, ROWS, ALL_DATES)
    avg = dc["avg_draws"]
    weekday = day.strftime("%A")
    if dc["volume_branch"] == "busy":
        d1 = "{} draws were released on {}, above the site's average of {:.1f} draws a day.".format(
            insights.word_num(dc["draws"]).capitalize(), weekday, avg
        )
    elif dc["volume_branch"] == "quiet":
        d1 = "{} draws were released on {}, below the site's average of {:.1f} draws a day.".format(
            insights.word_num(dc["draws"]).capitalize(), weekday, avg
        )
    else:
        d1 = "{} draws were released on {}, close to the site's average of {:.1f} draws a day.".format(
            insights.word_num(dc["draws"]).capitalize(), weekday, avg
        )
    # The masked test erases game names ("6/55" -> "n/n") and digits, so
    # what makes these sentences differ per page is the weekday, the
    # lotto-draw count as a word, and the ratio/month-rank branch words.
    lotto_count = dc["lotto_draws"]
    rollover = "both lotto jackpots rolled over" if lotto_count == 2 else "all {} lotto jackpots rolled over".format(
        insights.word_num(lotto_count)
    )
    if not dc["wins"]:
        d2 = "No jackpot was won on {}: {}.".format(weekday, rollover)
    elif len(dc["wins"]) == 1:
        w = dc["wins"][0]
        wg = C.GAME_BY_KEY[w["game"]]
        d2 = "One jackpot was won on {}: {} paid {} to {} winning ticket{}.".format(
            weekday,
            esc(wg["short"]),
            peso(w["jackpot"]),
            insights.word_num(w["winners"]),
            "" if w["winners"] == 1 else "s",
        )
    else:
        names = ", ".join(
            esc(C.GAME_BY_KEY[w["game"]]["short"]) for w in dc["wins"][:-1]
        ) + " and " + esc(C.GAME_BY_KEY[dc["wins"][-1]["game"]]["short"])
        d2 = "{} jackpots were won on {}, in {}.".format(
            insights.word_num(len(dc["wins"])).capitalize(), weekday, names
        )
    if dc["biggest"] is not None:
        bg = C.GAME_BY_KEY[dc["biggest"]["game"]]
        ratio = dc["biggest_ratio"]
        if ratio is not None and ratio >= 2:
            ratio_words = "more than twice the game's archive median"
        elif dc["biggest_above_median"]:
            ratio_words = "above the game's archive median"
        elif ratio is not None and ratio >= 0.75:
            ratio_words = "just below the game's archive median"
        else:
            ratio_words = "well below the game's archive median"
        d3 = "The largest announced jackpot of the day was {}, {}.".format(
            peso(dc["biggest"]["jackpot"]), ratio_words
        )
        rank = dc["biggest_month_rank"]
        total = dc["biggest_month_total"]
        month_name = day.strftime("%B")
        if rank == 1:
            d4 = "That was the largest {} jackpot of {}.".format(esc(bg["short"]), month_name)
        elif rank is not None and rank <= 3:
            d4 = "That was one of the three largest {} jackpots of {}.".format(esc(bg["short"]), month_name)
        elif rank is not None and total and rank > total / 2:
            d4 = "That was one of the smallest {} jackpots of {}.".format(esc(bg["short"]), month_name)
        else:
            d4 = ""
    else:
        d3 = ""
        d4 = ""
    standout_html = (
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>What stood out on {}</h2>\n"
        '    <div class="prose">{}</div>\n'
        "  </div>\n</section>\n"
    ).format(
        short_date(day),
        "".join("<p>{}</p>".format(p) for p in (d1, d2, d3, d4) if p),
    )
    related = []
    if idx > 0:
        related.append(('prev', ALL_DATES[idx - 1]))
    if idx + 1 < len(ALL_DATES):
        related.append(('next', ALL_DATES[idx + 1]))
    week_ago = day - dt.timedelta(days=7)
    if week_ago in BY_DATE:
        related.append(('week', week_ago))
    month_days = [d for d in ALL_DATES if d.year == day.year and d.month == day.month and d != day]
    month_days.sort(key=lambda d: abs((d - day).days))
    for d in month_days[:6]:
        related.append(('same-month', d))
    labels = {
        "prev": "Previous draw day",
        "next": "Next draw day",
        "week": "Same day last week",
        "same-month": "Other date this month",
    }
    related_html = "".join(
        '<a class="chip" href="{}">{}: {}</a>'.format(date_href(d), labels[kind], short_date(d))
        for kind, d in related
    )
    game_chips = "".join(
        '<a class="chip chip--ghost" href="/{}-result/">{}</a>'.format(g["base"], esc(g["short"]))
        for g in C.GAMES
        if g["key"] in groups
    )
    # One link per game drawn today, straight to that game's current month board.
    # The board exists because the game drew inside this month (month_pages
    # builds a page for every game/month pair that has at least one draw).
    month_boards = ", ".join(
        '<a href="/{}-result/{}/{:02d}/">{}, {}</a>'.format(
            g["base"], day.year, day.month, esc(g["short"]), day.strftime("%B %Y")
        )
        for g in C.GAMES
        if g["key"] in groups
    )
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>PCSO Lotto Results: {}</h1>\n"
        '    <p class="lede">Every draw released on {}, Philippine time. {} draw{} on this date.</p>\n'
        "    {}\n"
        '    <div class="actions">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">{}{}</div>\n</section>\n'
        "{}"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Results around {}</h2>\n"
        '    <div class="chips">{}</div>\n'
        "    <h2>Games drawn on this date</h2>\n"
        '    <div class="chips">{}</div>\n'
        '    <p class="muted">The <a href="/result/{}/{:02d}/">{}</a> page lists every draw date in '
        'that month, and the <a href="/result/">archive index</a> starts from the most recent.</p>\n'
        '    <p class="muted">Monthly boards for the games drawn on this date: {}</p>\n'
        "  </div>\n</section>"
    ).format(
        short_date(day),
        long_date(day),
        len(rows),
        "" if len(rows) == 1 else "s",
        updated_line(max(r["stamp"] for r in rows)),
        nav,
        "".join(sections),
        source_note() + share_bar(C.BASE_URL + path, "PCSO lotto results for " + short_date(day)),
        standout_html,
        short_date(day),
        related_html,
        game_chips,
        day.year,
        day.month,
        day.strftime("%B %Y"),
        month_boards,
    )
    write_page(
        path,
        shell(
            path,
            "PCSO Lotto Results: " + short_date(day),
            "All PCSO draw results for {}: Swertres, EZ2 and Lotto winning numbers, with announced prizes and winner counts for every draw.".format(short_date(day)),
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                article_schema(
                    "PCSO Lotto Results: " + short_date(day),
                    "Every PCSO draw released on {}: winning combinations, announced prizes and winner counts.".format(long_date(day)),
                    path,
                    "{}T{}:00+08:00".format(day.isoformat(), max(r["time"] for r in rows)[:2]),
                    "PCSO draw results",
                    ["PCSO lotto result", "lotto result " + short_date(day), "Swertres result", "EZ2 result"],
                ),
            ],
            crumbs=crumbs,
            dates=dates_for(rows),
        ),
        day.isoformat(),
        "0.6",
    )


def build_month_page(year, month):
    path = "/result/{}/{:02d}/".format(year, month)
    days = sorted([d for d in ALL_DATES if d.year == year and d.month == month], reverse=True)
    rows_html = "".join(
        '<li><a href="/result/{}/{:02d}/{:02d}/"><span class="row-date">{}</span>'
        '<span class="row-day">{}</span><span class="row-count">{} draws</span></a></li>'.format(
            d.year, d.month, d.day, short_date(d), d.strftime("%A"), len(BY_DATE[d])
        )
        for d in days
    )
    month_name = dt.date(year, month, 1).strftime("%B %Y")
    month_rows = [r for r in ROWS if r["date"].year == year and r["date"].month == month]
    month_stamp = max(r["stamp"] for r in month_rows) if month_rows else None
    # Every game that actually drew this month, in the site's game order. The
    # target page is written by month_pages.build_all() from the same rows, so a
    # chip can never point at a month page that does not exist.
    game_month_chips = "".join(
        '<a class="chip" href="/{}-result/{}/{:02d}/">{}</a>'.format(
            g["base"], year, month, esc(g["short"])
        )
        for g in C.GAMES
        if any((r["date"].year, r["date"].month) == (year, month) for r in BY_GAME.get(g["key"], []))
    )
    crumbs = [("Home", "/"), ("Archive", "/result/"), (month_name, path)]
    # ---- this month at a glance (C1, 2026-12-03) -------------------------
    mac = insights.month_all_context(year, month, month_rows, ALL_DATES)
    if mac["wins"] == 0:
        win_sentence = "No jackpot was won that month."
    elif mac["wins"] == 1:
        win_sentence = "A jackpot was won once."
    else:
        win_sentence = "Jackpots were won {} times.".format(insights.word_num(mac["wins"]))
    if mac["biggest"] is not None:
        biggest_sentence = " The largest announced jackpot was {}, in {}, on {}.".format(
            peso(mac["biggest"]["jackpot"]),
            esc(C.GAME_BY_KEY[mac["biggest"]["game"]]["short"]),
            short_date(mac["biggest"]["date"]),
        )
    else:
        biggest_sentence = ""
    glance = (
        "<p>The month held {} draws across {} games. {} {} The busiest day was {}, with {} draws.</p>".format(
            insights.word_num(mac["draws"]),
            insights.word_num(mac["games"]),
            win_sentence,
            biggest_sentence,
            short_date(mac["busiest_day"]),
            insights.word_num(mac["busiest_count"]),
        )
    )
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>PCSO Lotto Results: {}</h1>\n"
        '    <p class="lede">{} draw dates in {}. Each date page lists every game drawn that day.</p>\n'
        "    {}\n"
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <ul class="day-list">{}</ul>\n'
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        '    <div class="chips"><a class="chip chip--ghost" href="/result/">All months</a>'
        '<a class="chip chip--ghost" href="/pcso-lotto-results-today/">Today</a></div>\n'
        "    <h2>This month by game</h2>\n"
        '    <p class="section-sub">Jump straight to one game&rsquo;s {} board.</p>\n'
        '    <div class="chips">{}</div>\n'
        "  </div>\n</section>"
    ).format(month_name, len(days), month_name, updated_line(month_stamp) if month_stamp else "", glance, rows_html, month_name, game_month_chips)
    write_page(
        path,
        shell(
            path,
            "PCSO Lotto Results: " + month_name,
            "PCSO lotto results archive for {}: every draw date that month, all nine games, with winning numbers, prizes and winner counts, in Philippine time.".format(month_name),
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
            dates=dates_for(month_rows),
        ),
        max(days).isoformat() if days else TODAY.isoformat(),
        "0.4",
    )


def build_archive_index():
    path = "/result/"
    months = sorted({(d.year, d.month) for d in ALL_DATES}, reverse=True)
    month_html = "".join(
        '<a class="chip" href="/result/{}/{:02d}/">{}</a>'.format(y, m, dt.date(y, m, 1).strftime("%b %Y"))
        for y, m in months
    )
    recent = "".join(
        '<li><a href="/result/{}/{:02d}/{:02d}/"><span class="row-date">{}</span>'
        '<span class="row-day">{}</span><span class="row-count">{} draws</span></a></li>'.format(
            d.year, d.month, d.day, short_date(d), d.strftime("%A"), len(BY_DATE[d])
        )
        for d in sorted(ALL_DATES, reverse=True)[:20]
    )
    crumbs = [("Home", "/"), ("Archive", path)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>PCSO Lotto Results Archive</h1>\n"
        '    <p class="lede">Every draw date from {} to {}, {:,} dates and {:,} draws in all.</p>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Recent dates</h2>\n"
        '    <ul class="day-list">{}</ul>\n'
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>By month</h2>\n"
        '    <div class="chips">{}</div>\n'
        '    <p class="section-sub">Looking for a single date rather than a month? The '
        '<a class="inline-link" href="/pcso-lotto-results-by-date/">results by date</a> page lists every '
        "draw date in the archive and summarises the newest five.</p>\n"
        "  </div>\n</section>"
    ).format(short_date(ALL_DATES[0]), short_date(ALL_DATES[-1]), len(ALL_DATES), len(ROWS), recent, month_html)
    write_page(
        path,
        shell(
            path,
            "PCSO Lotto Results Archive: Every Draw Date",
            "Browse every PCSO lotto result date since January 2024: Swertres, EZ2 and all Lotto games, day by day, with winning numbers, prizes and winner counts.",
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
            dates=dates_for(ROWS),
        ),
        ALL_DATES[-1].isoformat(),
        "0.7",
    )


# ---------------------------------------------------------------------------
# Winners
# ---------------------------------------------------------------------------


def build_winner_pages():
    for key in ("6-58", "6-55", "6-49", "6-45", "6-42"):
        g = C.GAME_BY_KEY[key]
        for r in BY_GAME.get(key, []):
            if not r["winners"]:
                continue
            n = r["winners"]
            path = "/{}-winner-{}-{}/".format(n, r["date"].isoformat(), key)
            crumbs = [
                ("Home", "/"),
                (g["short"] + " result", "/" + g["base"] + "-result/"),
                ("{} winner {}".format(n, short_date(r["date"])), path),
            ]
            # ---- putting this win in context (C1, 2026-12-03) --------------
            # Where this jackpot sits in the game's archive, how long the
            # wait since the previous win was, what each ticket took home,
            # and what the next draw announced after the reset. All figures
            # come from draws.csv. Sentence wording branches on the computed
            # values. The previous/next win links also give winner pages
            # more than the single inlink most of them had.
            wc = insights.winner_context(g, r, BY_GAME.get(key, []))
            ctx_rows = [
                ("Announced jackpot", peso(wc["jackpot"])),
                (
                    "Rank in the game's archive",
                    "No. {} of {:,} draws".format(wc["archive_rank"], wc["archive_count"]),
                ),
                (
                    "Each winning ticket took home",
                    peso(wc["per_winner"]) if wc["per_winner"] is not None else "n/a",
                ),
            ]
            if wc["gap_branch"] == "first":
                ctx_rows.append(("Draws since the previous jackpot win", "First win in the archive"))
            else:
                ctx_rows.append(
                    ("Draws since the previous jackpot win", "{:,}".format(wc["draws_since_prev_win"]))
                )
            if wc["next_draw"] is not None:
                ctx_rows.append(
                    (
                        "Next draw's announced jackpot",
                        "{} &middot; {}".format(short_date(wc["next_draw"]["date"]), peso(wc["next_draw"]["jackpot"])),
                    )
                )
            else:
                ctx_rows.append(("Next draw's announced jackpot", "No later draw in the archive yet"))
            if wc["standing"] == "archive_high":
                w1 = "This was the largest jackpot {} has announced in the archive, ahead of every other draw since {}.".format(
                    esc(g["name"]), wc["first_date"].strftime("%B %Y")
                )
            elif wc["standing"] == "top_ten":
                more = wc["archive_rank"] - 1
                w1 = "Only {} in the archive announced a larger jackpot.".format(
                    "one draw" if more == 1 else "{} draws".format(insights.word_num(more))
                )
            elif wc["standing"] == "above_median":
                w1 = "The jackpot sat above the game's archive median of {}.".format(peso(wc["archive_median"]))
            else:
                w1 = "The jackpot sat below the game's archive median of {}.".format(peso(wc["archive_median"]))
            if wc["gap_branch"] == "first":
                w2 = "No earlier draw in the archive produced a jackpot winner, so this was the game's first recorded jackpot win."
            elif wc["gap_branch"] == "longest":
                w2 = "It ended the longest wait between jackpot wins in the archive: {} draws since the previous win, on {}.".format(
                    wc["draws_since_prev_win"], short_date(wc["prev_win"]["date"])
                )
            elif wc["draws_since_prev_win"] == 1:
                w2 = "It came one draw after the previous jackpot win, on {}.".format(
                    short_date(wc["prev_win"]["date"])
                )
            elif wc["gap_branch"] == "short":
                w2 = "It followed the previous jackpot win, on {}, by {} draws.".format(
                    short_date(wc["prev_win"]["date"]), wc["draws_since_prev_win"]
                )
            else:
                w2 = "The wait since the previous jackpot win, on {}, ran {} draws.".format(
                    short_date(wc["prev_win"]["date"]), wc["draws_since_prev_win"]
                )
            if wc["next_draw"] is not None:
                if wc.get("reset_branch") == "same":
                    w3 = "The next {} draw, on {}, announced a jackpot of {}, the same as the one just won.".format(
                        esc(g["short"]),
                        short_date(wc["next_draw"]["date"]),
                        peso(wc["next_draw"]["jackpot"]),
                    )
                else:
                    w3 = "The next {} draw, on {}, announced a jackpot of {}, down from {} after the reset.".format(
                        esc(g["short"]),
                        short_date(wc["next_draw"]["date"]),
                        peso(wc["next_draw"]["jackpot"]),
                        peso(wc["jackpot"]),
                    )
            else:
                w3 = "No later {} draw is in the archive yet, so the reset jackpot after this win is not recorded here.".format(
                    esc(g["short"])
                )
            win_links = ""
            if wc["prev_win"] is not None:
                win_links += '<a class="chip" href="/{}-winner-{}-{}/">&larr; Previous jackpot win: {}</a>'.format(
                    wc["prev_win"]["winners"], wc["prev_win"]["date"].isoformat(), key, short_date(wc["prev_win"]["date"])
                )
            if wc["next_win"] is not None:
                win_links += '<a class="chip" href="/{}-winner-{}-{}/">Next jackpot win: {} &rarr;</a>'.format(
                    wc["next_win"]["winners"], wc["next_win"]["date"].isoformat(), key, short_date(wc["next_win"]["date"])
                )
            ctx_html = (
                '<section class="section section--tint">\n  <div class="wrap">\n'
                "    <h2>Putting this win in context</h2>\n"
                "    {}\n"
                '    <div class="prose">{}</div>\n'
                '    <div class="chips">{}</div>\n'
                "  </div>\n</section>"
            ).format(
                table(
                    ["Figure", "Value"],
                    ctx_rows,
                    caption="This {} jackpot win against the game's full archive".format(g["short"]),
                ),
                "".join("<p>{}</p>".format(p) for p in (w1, w2, w3)),
                win_links,
            )
            body = (
                '<section class="page-head">\n  <div class="wrap">\n'
                "    <h1>{} Jackpot Winner{}, {}, {}</h1>\n"
                '    <p class="lede">{} winning ticket{} matched all six numbers in the {} draw of {}, '
                "splitting the {} jackpot.</p>\n"
                "    {}\n"
                "  </div>\n</section>\n"
                '<section class="section">\n  <div class="wrap">\n'
                "    {}\n"
                '    <div class="prose">\n'
                "      <h2>What this result means</h2>\n"
                "      <p>The {} draw on {} produced the combination <strong>{}</strong>. PCSO recorded "
                "{} jackpot winner{} for that draw, so the announced jackpot of {} was {}.</p>\n"
                "      <p>Winners have one year from the draw date to claim at a PCSO branch or authorised "
                "outlet. PCSO does not publish the name of a jackpot winner, so this page does not "
                "identify anyone.</p>\n"
                "      <p>A past jackpot win does not change the odds of the next draw. Every combination "
                "remains equally likely, and the jackpot resets to its minimum after a win.</p>\n"
                "    </div>\n"
                '    <div class="actions"><a class="btn" href="/{}-result/">Latest {} result</a>'
                '<a class="btn btn--ghost" href="/result/{}/{:02d}/{:02d}/">All results for {}</a></div>\n'
                "  </div>\n</section>\n"
                "{}"
            ).format(
                n,
                "" if n == 1 else "s",
                short_date(r["date"]),
                esc(g["short"]),
                n,
                "" if n == 1 else "s",
                esc(g["name"]),
                long_date(r["date"]),
                peso(r["jackpot"]),
                updated_line(r["stamp"]),
                result_panel(g, r, big=True),
                esc(g["name"]),
                long_date(r["date"]),
                " - ".join(r["numbers"]),
                n,
                "" if n == 1 else "s",
                peso(r["jackpot"]),
                "divided equally between them" if n > 1 else "paid to a single ticket",
                g["base"],
                esc(g["short"]),
                r["date"].year,
                r["date"].month,
                r["date"].day,
                short_date(r["date"]),
                ctx_html,
            )
            desc = "{} jackpot winner{} for {} on {}: winning numbers {} and a {} jackpot.".format(
                n, "" if n == 1 else "s", g["name"], short_date(r["date"]), ", ".join(r["numbers"]), peso_plain(r["jackpot"])
            )
            write_page(
                path,
                shell(
                    path,
                    "{} {} Winner: {}".format(n, g["short"], short_date(r["date"])),
                    desc[:160],
                    body,
                    schemas=[
                        breadcrumb_schema(crumbs),
                        article_schema(
                            "{} {} Jackpot Winner: {}".format(n, g["short"], short_date(r["date"])),
                            desc[:160],
                            path,
                            "{}T{}:00+08:00".format(r["date"].isoformat(), r["time"][:2]),
                            "Jackpot winners",
                            [g["short"] + " jackpot winner", g["short"] + " result " + short_date(r["date"])],
                        ),
                    ],
                    crumbs=crumbs,
                    dates=(r["stamp"].isoformat(), r["stamp"].isoformat()),
                ),
                r["date"].isoformat(),
                "0.4",
            )


# ---------------------------------------------------------------------------
# Hearing
# ---------------------------------------------------------------------------


def build_hearing_page():
    path = "/swertres-hearing-today/"
    rows = BY_GAME.get("swertres", [])[-120:]
    counts = {}
    for r in rows:
        for n in r["numbers"]:
            counts[n] = counts.get(n, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    hot = [n for n, _ in ordered[:6]]
    cold = [n for n, _ in ordered[-6:]]
    sample = len(rows)
    heat = "".join(
        '<li><span class="ball ball--small">{}</span>'
        '<span class="heat-bar"><span style="width:{}%"></span></span>'
        '<span class="heat-count">{}</span></li>'.format(esc(n), min(100, counts[n] * 4), counts[n])
        for n, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    )
    seed = int(ALL_DATES[-1].strftime("%Y%m%d"))
    pick_a = [hot[(seed + i) % len(hot)] for i in range(3)]
    pick_b = [cold[(seed + i) % len(cold)] for i in range(3)]
    crumbs = [("Home", "/"), ("Swertres result", "/swertres-result/"), ("Hearing today", path)]
    body = (
        '<section class="page-head page-head--warn">\n  <div class="wrap">\n'
        "    <h1>Swertres Hearing Today</h1>\n"
        '    <p class="lede">&ldquo;Hearing&rdquo; is the local word for numbers players pass around before the 2PM, 5PM and 9PM '
        "draw. These are <strong>not</strong> official results and they are <strong>not</strong> a forecast. "
        "Below is a plain statistical summary of recent draws, plus two sample combinations built from "
        "it.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <div class="warn-box"><strong>Read this first.</strong> Every Swertres draw is independent. A '
        "digit that has appeared often is not &ldquo;due&rdquo; to appear again, and a digit that has been "
        "missing is not more likely to come out. The numbers below are a record of what already "
        "happened, nothing more.</div>\n"
        '    <div class="panel-grid">\n'
        '      <article class="panel panel--hero">\n'
        '        <header class="panel-head"><div><p class="panel-game">Sample combination A</p>'
        '<p class="panel-date">Built from the most frequent digits</p></div>'
        '<span class="slot slot--warn">Unofficial</span></header>\n'
        '        <div class="panel-balls">{}</div>\n'
        "      </article>\n"
        '      <article class="panel">\n'
        '        <header class="panel-head"><div><p class="panel-game">Sample combination B</p>'
        '<p class="panel-date">Built from the least frequent digits</p></div>'
        '<span class="slot slot--warn">Unofficial</span></header>\n'
        '        <div class="panel-balls">{}</div>\n'
        "      </article>\n"
        "    </div>\n"
        "    <h2>Digit frequency, last {} draws</h2>\n"
        '    <p class="muted">Counts combine the 2:00 PM, 5:00 PM and 9:00 PM draws, so each digit can appear '
        "up to {} times across all slots.</p>\n"
        '    <ul class="heat-list">{}</ul>\n'
        "    <h2>How to read a hearing</h2>\n"
        "    <p>A hearing is a conversation, not a computation. Someone posts three digits, other players "
        "repeat them, and by the evening the same numbers look like a consensus. That is why hearing "
        "numbers spread quickly and why they carry no statistical weight. If you enjoy following them, "
        "treat them as entertainment and never as a reason to spend more than you planned.</p>\n"
        '    <p>The official result for today is on the <a href="/swertres-result/">Swertres result page</a>, '
        "and it appears only after PCSO releases the draw. For what a hearing is and how these pages "
        'differ from official results, see the <a href="/lotto-hearing-today/">lotto hearing hub</a>.</p>\n'
        "  </div>\n</section>"
    ).format(balls(pick_a), balls(pick_b), sample, sample * 3, heat)
    write_page(
        path,
        shell(
            path,
            "Swertres (3D) Hearing Today: Unofficial Prediction",
            "Swertres hearing numbers for today, clearly labelled as unofficial: digit frequency from the last 120 draws and how to read a hearing. Entertainment only.",
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.5",
    )


def build_ez2_hearing():
    path = "/ez2-hearing-today/"
    rows = BY_GAME.get("ez2", [])[-120:]
    counts = {}
    for r in rows:
        for n in r["numbers"]:
            counts[n] = counts.get(n, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], int(kv[0])))
    hot = [n for n, _ in ordered[:8]]
    cold = [n for n, _ in ordered[-8:]]
    heat = "".join(
        '<li><span class="ball ball--small">{}</span>'
        '<span class="heat-bar"><span style="width:{}%"></span></span>'
        '<span class="heat-count">{}</span></li>'.format(
            esc(n), min(100, int(round(counts[n] * 100 / max(1, len(rows)) / 2))), counts[n]
        )
        for n, _ in ordered
    )
    seed = int(ALL_DATES[-1].strftime("%Y%m%d"))
    pick_a = [hot[(seed + i) % len(hot)] for i in range(2)]
    pick_b = [cold[(seed + i) % len(cold)] for i in range(2)]
    crumbs = [("Home", "/"), ("EZ2 result", "/ez2-result/"), ("Hearing today", path)]
    body = (
        '<section class="page-head page-head--warn">\n  <div class="wrap">\n'
        "    <h1>EZ2 Hearing Today</h1>\n"
        '    <p class="lede">Two-number combinations passed around before the EZ2 draw. These are '
        "<strong>not</strong> official results and they are <strong>not</strong> a forecast. "
        "Below is a frequency count of recent draws plus two sample pairs built from it.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <div class="warn-box"><strong>Read this first.</strong> Every EZ2 draw is independent. A '
        "number that has appeared often is not more likely to appear again, and a number that has not "
        "appeared for a while is not &ldquo;due&rdquo;. The counts below describe the past only.</div>\n"
        '    <div class="panel-grid">\n'
        '      <article class="panel panel--hero">\n'
        '        <header class="panel-head"><div><p class="panel-game">Sample pair A</p>'
        '<p class="panel-date">Built from the most drawn numbers</p></div>'
        '<span class="slot slot--warn">Unofficial</span></header>\n'
        '        <div class="panel-balls">{}</div>\n'
        "      </article>\n"
        '      <article class="panel">\n'
        '        <header class="panel-head"><div><p class="panel-game">Sample pair B</p>'
        '<p class="panel-date">Built from the least drawn numbers</p></div>'
        '<span class="slot slot--warn">Unofficial</span></header>\n'
        '        <div class="panel-balls">{}</div>\n'
        "      </article>\n"
        "    </div>\n"
        "    {}\n"
        "    <h2>Number frequency, last {} EZ2 draws</h2>\n"
        '    <p class="muted">Counts cover the 2:00 PM, 5:00 PM and 9:00 PM draws together. EZ2 uses '
        "numbers 1 to 31, and the same number can be drawn twice in one result.</p>\n"
        '    <ul class="heat-list">{}</ul>\n'
        "    <h2>More on EZ2</h2>\n"
        '    <div class="chips"><a class="chip" href="/ez2-result/">EZ2 result today</a>'
        '<a class="chip" href="/ez2-result-9pm/">EZ2 9PM result</a>'
        '<a class="chip" href="/ez2-schedule/">Draw schedule</a>'
        '<a class="chip chip--ghost" href="/swertres-hearing-today/">Swertres hearing today</a>'
        '<a class="chip chip--ghost" href="/lotto-hearing-today/">Hearing guide</a></div>\n'
        "  </div>\n</section>"
    ).format(
        balls(pick_a), balls(pick_b),
        "".join("<p>{}</p>".format(p) for p in C.EZ2_HEARING_PARAS),
        len(rows), heat,
    )
    write_page(
        path,
        shell(
            path,
            "EZ2 Hearing Today: Unofficial 2D Combinations",
            "EZ2 hearing numbers for today, clearly labelled as unofficial: number frequency from the last 120 draws and how to read a 2D hearing. Entertainment only.",
            body,
            schemas=[breadcrumb_schema(crumbs), faq_schema(C.EZ2_HEARING_FAQ)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.5",
    )


# ---------------------------------------------------------------------------
# Claiming a prize
# ---------------------------------------------------------------------------


def build_claim_page():
    path = "/how-to-claim-prize/"
    steps = "".join(
        '<li class="claim-step"><span class="step-num">{}</span><div><h3>{}</h3><p>{}</p></div></li>'.format(
            i + 1, esc(title), esc(body)
        )
        for i, (title, body) in enumerate(C.CLAIM_STEPS)
    )
    faq_html = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
        for q, a in C.CLAIM_FAQ
    )
    crumbs = [("Home", "/"), ("How to claim a prize", path)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>How to Claim a PCSO Prize</h1>\n"
        '    <p class="lede">' + esc(C.CLAIM_INTRO) + "</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n'
        '    <div>\n'
        "      <h2>Step by step</h2>\n"
        '      <ol class="claim-steps">' + steps + "</ol>\n"
        '      <h2>Before you travel to an office</h2>\n'
        '      <p class="muted">' + C.CLAIM_PUBLICITY + "</p>\n"
        '      <div class="warn-box"><strong>Scam check.</strong> ' + C.CLAIM_WARN + "</div>\n"
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>The short version</h2><ul class="fact-list">'
        "<li><span>Deadline</span><span>1 year from draw date</span></li>"
        "<li><span>What to bring</span><span>Ticket + valid ID</span></li>"
        "<li><span>Sign the ticket</span><span>Yes, on the back</span></li>"
        "<li><span>Tax on larger prizes</span><span>20% final tax</span></li>"
        "<li><span>Lost ticket</span><span>Cannot be claimed</span></li>"
        "      </ul></div>\n"
        '      <div class="side-box"><h2>Official source</h2><p>PCSO sets the claiming rules and the '
        "prize matrix. Where this page and PCSO differ, PCSO is correct.</p>"
        '<a class="btn" href="https://www.pcso.gov.ph/" rel="noopener nofollow" target="_blank">'
        "pcso.gov.ph</a></div>\n"
        '      <div class="side-box"><h2>Check your numbers</h2><p>Compare the combination, the draw '
        "date and the draw time printed on the ticket.</p>"
        '<a class="btn btn--ghost" href="/pcso-lotto-results-today/">Results today</a></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Claiming questions</h2>\n"
        '    <div class="faq">' + faq_html + "</div>\n"
        "  </div>\n</section>"
    )
    write_page(
        path,
        shell(
            path,
            "How to Claim a PCSO Prize: Steps and Rules",
            "How to claim a PCSO prize: deadline, where to claim, what to bring, signing the ticket and the 20% final tax on larger winnings. Step by step.",
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                faq_schema(C.CLAIM_FAQ),
                {
                    "@context": "https://schema.org",
                    "@type": "HowTo",
                    "name": "How to claim a PCSO prize",
                    "description": "The steps PCSO requires before a winning ticket is paid.",
                    "totalTime": "P1D",
                    "step": [
                        {"@type": "HowToStep", "position": i + 1, "name": title, "text": body}
                        for i, (title, body) in enumerate(C.CLAIM_STEPS)
                    ],
                },
            ],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.7",
    )


# ---------------------------------------------------------------------------
# About / static files
# ---------------------------------------------------------------------------

def build_about():
    path = "/about/"
    paras = "".join("<p>{}</p>".format(esc(p)) for p in C.ABOUT_PARAS)
    paras += (
        '<p class="muted">How results are collected and checked: '
        '<a href="/methodology/">methodology</a> &middot; '
        '<a href="/data-sources/">data sources</a> &middot; '
        'Maintained by Luminavale.</p>'
    )
    crumbs = [("Home", "/"), ("About", path)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>About Luminavale</h1>\n"
        '    <p class="lede">An independent PCSO lotto results page covering 9 PCSO games: no betting links, no operator '
        "recommendations, no invented numbers.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n'
        '    <div class="prose">{}</div>\n'
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>What we publish</h2><ul class="fact-list">'
        "<li><span>Games</span><span>9 PCSO games</span></li>"
        "<li><span>Draw dates</span><span>{:,}</span></li>"
        "<li><span>Draw records</span><span>{:,}</span></li>"
        "<li><span>Time zone</span><span>PHT (UTC+8)</span></li>"
        "<li><span>Currency</span><span>Philippine peso</span></li>"
        "      </ul></div>\n"
        '      <div class="side-box"><h2>Corrections</h2>\n'
        "        <p>If a number on this site disagrees with the official PCSO release, the PCSO release "
        "is correct and the page will be fixed. Every result links back to the draw date it came "
        "from.</p>\n"
        "      </div>\n"
        "    </aside>\n"
        "  </div>\n</section>"
    ).format(paras, len(ALL_DATES), len(ROWS))
    write_page(
        path,
        shell(
            path,
            "About Luminavale: Independent PCSO Results",
            "Who runs Luminavale, where the PCSO results come from, and how corrections are handled. No betting links, no operator recommendations. Updated daily.",
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.3",
    )


def build_methodology():
    path = "/methodology/"
    crumbs = [("Home", "/"), ("Methodology", path)]
    sections = [
        ("Where the numbers come from",
         ["Every winning combination on this site comes from the official PCSO result pages "
          "(pcso.gov.ph). The daily pipeline reads the machine-readable mirror of those "
          "releases, the lottotayo/pcso-lotto-results dataset on Hugging Face, and every draw "
          "row in that dataset carries a source link back to the PCSO result page it came from.",
          "No number on this site is typed in by hand from memory, estimated, or carried over "
          "from another draw. If a draw has not been released, the page says it is pending."]),
        ("How a draw gets onto this site",
         ["The pipeline checks the dataset every 30 minutes during draw hours, plus a sweep "
          "after midnight Philippine time. Each batch is validated before anything is merged: "
          "the batch must hold at least 9,000 rows, every date must be valid, every combination "
          "must have exactly the number of picks that game uses, and the newest date must not be "
          "older than the newest date already published.",
          "New draws are added; a later fetch that actually carries a prize or winner count fills "
          "a gap in an earlier row. A good row is never replaced by an empty one. After the merge "
          "the whole site is rebuilt and the self-checks run: no missing pages, no dead internal "
          "links, no characters outside the site's language, every page with a canonical address. "
          "Only then is the build deployed."]),
        ("What is never published",
         ["Hearing numbers are not results: the two hearing pages are labelled unofficial at the "
          "top, in the body and in their tables. This site makes no predictions and publishes no "
          "forecast numbers. A combination appears here only after PCSO has released it."]),
        ("Prize figures",
         ["Prize tiers follow the PCSO prize matrix in force since February 2026, checked against "
          "real post-February payouts. Match 5 and Match 4 pay from fixed pools shared equally "
          "among the winners at that level; Match 3 pays a fixed amount per ticket; the jackpot "
          "is pari-mutuel and shared equally among all jackpot tickets. PCSO reviews the matrix "
          "from time to time, so the ticket is the authority when figures differ."]),
        ("Corrections",
         ["If a number on this site disagrees with the official PCSO release, the PCSO release is "
          "correct and the page is fixed. Every result links back to the draw date it came from, "
          "so a correction can be traced to the draw it belongs to."]),
        ("Who maintains this",
         ["The results archive is maintained by Luminavale."]),
    ]
    prose_html = "".join(
        '<div class="prose-block"><h2>{}</h2>{}</div>'.format(
            esc(heading), "".join("<p>{}</p>".format(p) for p in paras)
        )
        for heading, paras in sections
    )
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>Methodology: How Luminavale Publishes PCSO Results</h1>\n"
        '    <p class="lede">Where the numbers for 9 PCSO games come from, how each of the 3 daily draw slots is checked before it '
        "is published, and what this site never publishes.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        + prose_html
        + '    <p class="muted">Maintained by Luminavale &middot; '
        'Sources: <a href="/data-sources/">data sources</a> &middot; '
        '<a href="/about/">About Luminavale</a></p>\n'
        "  </div>\n</section>"
    )
    write_page(
        path,
        shell(
            path,
            "Methodology: How Luminavale Publishes PCSO Results",
            "How Luminavale collects PCSO results, validates every draw, and publishes in Philippine time. No estimated numbers, no betting links.",
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.3",
    )


def build_data_sources():
    path = "/data-sources/"
    crumbs = [("Home", "/"), ("Data sources", path)]
    figure_rows = [
        ("Winning numbers", "The draw row for that date and game, from the PCSO release"),
        ("Announced jackpot / prize", "The draw row for that date and game, from the PCSO release"),
        ("Winner count", "The draw row for that date and game, from the PCSO release"),
        ("Prize tiers", "The PCSO prize matrix in force since February 2026"),
        ("Draw days and times", "The PCSO draw calendar for each game"),
        ("Hearing numbers", "Unofficial hearing releases, labelled unofficial on the page"),
    ]
    figure_table = table(
        ["Figure on this site", "Where it comes from"],
        figure_rows,
        caption="Source of every figure published on Luminavale",
    )
    sections = [
        ("Primary source: the PCSO official result pages",
         ["The Philippine Charity Sweepstakes Office publishes every draw on its official result "
          "pages (pcso.gov.ph, SearchLottoResult.aspx). Those pages are the authority for every "
          "number, prize and winner count on this site. When this site and PCSO disagree, PCSO "
          "is right."]),
        ("Machine-readable mirror: the lottotayo dataset",
         ["The daily pipeline reads draws.csv from the lottotayo/pcso-lotto-results dataset on "
          "Hugging Face, a machine-readable mirror of the PCSO releases. Each row carries the "
          "game, the draw date and time, the winning combination, the announced jackpot, the "
          "winner count, and a source link back to the PCSO result page. The pipeline validates "
          "every batch before merging it; a batch that fails validation is discarded and the "
          "previous data stays live."]),
        ("What this site does not use",
         ["No betting-site feed, no user submissions, no scraped social-media posts and no "
          "predictions. Nothing is published from a source that cannot be traced back to a PCSO "
          "release."]),
    ]
    prose_html = "".join(
        '<div class="prose-block"><h2>{}</h2>{}</div>'.format(
            esc(heading), "".join("<p>{}</p>".format(p) for p in paras)
        )
        for heading, paras in sections
    )
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>PCSO Results Data Sources</h1>\n"
        '    <p class="lede">Where every number for the 9 PCSO games on Luminavale comes from, and what each source '
        "provides.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        + prose_html
        + '    <h2 class="sub-head">What each figure comes from</h2>\n'
        + figure_table
        + '    <p class="muted">How the data is checked: <a href="/methodology/">methodology</a> &middot; '
        '<a href="/about/">About Luminavale</a></p>\n'
        "  </div>\n</section>"
    )
    write_page(
        path,
        shell(
            path,
            "PCSO Results Data Sources - Luminavale",
            "Where Luminavale's PCSO numbers come from: the official PCSO result pages and the machine-readable draw dataset behind the daily update.",
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.3",
    )


def build_static_files():
    # Root-level static files (IndexNow key, etc.): dist/ is wiped on every
    # build (main() rmtree), so anything that must survive a rebuild lives in
    # static/ and is copied back here. Never place the key file in dist/ by
    # hand, the next workflow deploy would wipe it again (this is how the
    # key file went 200 -> 404 after the 2026-11-28 batch-4 deploy).
    static_dir = ROOT / "static"
    if static_dir.is_dir():
        for src in sorted(static_dir.iterdir()):
            if src.is_file():
                shutil.copyfile(src, OUT / src.name)
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    for name in ("styles.css", "app.js", "og-image.png"):
        shutil.copyfile(ROOT / "assets" / name, OUT / "assets" / name)
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + C.BASE_URL + "/sitemap.xml\n", encoding="utf-8"
    )
    # CSP inline-script hashes are computed from the built pages (GA4 gtag
    # bootstrap on every page + the ticket-checker script in hubs.py), so an
    # edit to either inline script can never silently break under the CSP.
    inline_hashes = []
    for rel in ("index.html", "lotto-ticket-checker/index.html"):
        page_text = (OUT / rel).read_text(encoding="utf-8")
        for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", page_text, re.S):
            if "src=" in attrs or "application/ld+json" in attrs:
                continue
            digest = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()
            token = "'sha256-" + digest + "'"
            if token not in inline_hashes:
                inline_hashes.append(token)
    csp = (
        "default-src 'self'; "
        "script-src 'self' https://www.googletagmanager.com " + " ".join(inline_hashes) + "; "
        "style-src 'self' https://fonts.googleapis.com 'unsafe-inline'; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: https://www.googletagmanager.com https://www.google-analytics.com; "
        "connect-src 'self' https://www.googletagmanager.com https://www.google-analytics.com "
        "https://*.google-analytics.com https://*.analytics.google.com; "
        "frame-src https://www.googletagmanager.com; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'"
    )
    headers = (
        "/*\n"
        "  Content-Security-Policy: " + csp + "\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  X-Frame-Options: SAMEORIGIN\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Cross-Origin-Opener-Policy: same-origin\n\n"
        "/assets/*\n"
        "  Cache-Control: public, max-age=31536000, immutable\n\n"
        "/*.html\n"
        "  Cache-Control: public, max-age=300, must-revalidate\n"
    )
    (OUT / "_headers").write_text(headers, encoding="utf-8")
    (OUT / "_redirects").write_text(
        "/author/katrina-reyes/ /about/ 301\n"
        "/author/katrina-reyes /about/ 301\n"
        "/result/results-today/ /pcso-lotto-results-today/ 301\n"
        "/3d-lotto-result/ /swertres-result/ 301\n"
        "/3d-lotto-result /swertres-result/ 301\n",
        encoding="utf-8",
    )
    meta = {
        "generated_at_pht": NOW.isoformat(),
        "latest_draw_date": LATEST_DATE.isoformat(),
        "draw_records": len(ROWS),
        "draw_dates": len(ALL_DATES),
        "pages": len(PAGES) + 1,
    }
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data" / "site-meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def build_404():
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>That page has moved</h1>\n"
        '    <p class="lede">This site was rebuilt as a PCSO lotto results board, so older pages no longer '
        "exist. The results are all still here.</p>\n"
        '    <div class="actions"><a class="btn" href="/">Latest results</a>'
        '<a class="btn btn--ghost" href="/result/">Daily archive</a></div>\n'
        "  </div>\n</section>"
    )
    (OUT / "404.html").write_text(
        shell("/404.html", "Page Not Found: Luminavale", "This page does not exist. The latest PCSO lotto results are on the homepage, and the daily archive holds every draw date since January 2024.", body),
        encoding="utf-8",
    )


HUB_PATHS = {"/winners/", "/jackpot/", "/lotto-statistics/", "/hot-cold-numbers/",
             "/lotto-ticket-checker/", "/pcso-lotto-results-today/",
             "/2pm-lotto-result-today/", "/5pm-lotto-result-today/",
             "/9pm-lotto-result-today/", "/stl-result-today/"}


def sitemap_priority(path, fallback):
    # Hub-weighted sitemap (2026-12-18): the pages that aggregate the archive
    # carry the weight; the bulk date/month/winner matrix is demoted so crawl
    # budget lands on hubs first. Hubs are also listed first.
    if path == "/":
        return "1.0"
    if path in HUB_PATHS:
        return "0.9"
    if re.match(r"/\d+-winner-", path):
        return "0.5"
    if re.match(r"/result/\d{4}/\d{2}/\d{2}/$", path):
        return "0.3"
    if re.match(r"/result/\d{4}/\d{2}/$", path) or re.search(r"-result/\d{4}/\d{2}/$", path):
        return "0.4"
    if re.search(r"-(result|schedule|prize|faq)/$|hearing|how-to|history", path):
        return "0.8"
    return fallback


def sitemap_keep(path):
    # 2026-12-22 shrink: hub/static/game pages + recent 90 days of archive.
    # Older date/month/winner pages stay live at the same URLs, just out of
    # the sitemap, so crawl budget lands on hubs and fresh results first
    # (GSC: 1,667 discovered-not-indexed vs 30 valid).
    cutoff = TODAY - dt.timedelta(days=90)
    m = re.match(r"/result/(\d{4})/(\d{2})/(\d{2})/$", path)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) >= cutoff
    m = re.search(r"/(\d{4})/(\d{2})/$", path)
    if m and ("/result/" in path or "-result/" in path):
        return dt.date(int(m.group(1)), int(m.group(2)), 1) >= cutoff.replace(day=1)
    # winner stories are unique computed pages, kept in full
    return True


def build_sitemap():
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    weighted = [(p, lm, sitemap_priority(p, pr)) for p, lm, pr in PAGES if sitemap_keep(p)]
    for path, lastmod, priority in sorted(weighted, key=lambda p: (-float(p[2]), p[0])):
        parts.append(
            "  <url><loc>{}{}</loc><lastmod>{}</lastmod><changefreq>daily</changefreq><priority>{}</priority></url>".format(
                C.BASE_URL, path, lastmod, priority
            )
        )
    parts.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(parts), encoding="utf-8")


# ---------------------------------------------------------------------------
# Batch 3: long-tail landing pages
# ---------------------------------------------------------------------------

DRAW_INDEX = {(r["game"], r["time"], r["date"]): r for r in ROWS}

SLOT_GAMES = {
    slug: [g for g in C.GAMES if C.SLOT_BY_SLUG[slug]["time"] in g["times"]]
    for slug in C.SLOT_AGG
}


def pending_panel(g, slot, last):
    """A card for a draw that has not been released. Never borrows another slot."""
    return (
        '<article class="panel panel--pending">'
        '<header class="panel-head"><div>'
        '<p class="panel-game">{game}</p>'
        '<p class="panel-date">{label} draw &middot; not released yet</p></div>'
        '<span class="slot slot--pending">Pending</span></header>'
        '<p class="pending-note">PCSO has not released the {label} {game} result yet. '
        'Last released {label} draw: <strong>{date}</strong>, {numbers}</p>'
        "</article>"
    ).format(
        game=esc(g["name"]),
        label=slot["label"],
        date=short_date(last["date"]),
        numbers=" ".join(last["numbers"]),
    )


def build_slot_aggregate(slug):
    copy = C.SLOT_AGG[slug]
    slot = C.SLOT_BY_SLUG[slug]
    t = slot["time"]
    path = copy["path"]
    games = SLOT_GAMES[slug]
    if not games:
        return

    tonight = [g for g in games if g["days"] is None or TODAY.weekday() in g["days"]]
    cards, released = [], 0
    for g in tonight:
        row = DRAW_INDEX.get((g["key"], t, TODAY))
        if row:
            released += 1
            cards.append(result_panel(g, row, big=False))
        else:
            last = next((r for r in reversed(BY_GAME.get(g["key"], [])) if r["time"] == t), None)
            if last is not None:
                cards.append(pending_panel(g, slot, last))

    schedule_rows = [
        (
            '<a href="/{}-result/">{}</a>'.format(g["base"], esc(g["name"])),
            esc(draw_days_text(g)),
            esc(fmt_time(t)) + " PHT",
            esc(g["prize_label"]),
        )
        for g in games
    ]
    schedule_table = table(
        ["Game", "Draw days", "Draw time", "Prize type"],
        schedule_rows,
        caption="Games drawn in the {} slot".format(slot["full"]),
    )

    slot_dates = sorted({r["date"] for r in ROWS if r["time"] == t}, reverse=True)[:14]
    history_rows = []
    for day in slot_dates:
        for g in games:
            row = DRAW_INDEX.get((g["key"], t, day))
            if not row:
                continue
            history_rows.append(
                (
                    '<a href="{}">{}</a>'.format(date_href(day), short_date(day)),
                    esc(g["short"]),
                    balls(row["numbers"], gold=(g["kind"] == "lotto"), small=True),
                    peso(row["jackpot"], short=True) if row["jackpot"] is not None else "Fixed prize",
                    "{:,}".format(row["winners"]) if row["winners"] is not None else "n/a",
                )
            )
    history_table = table(
        ["Draw date", "Game", "Winning numbers", "Prize", "Winners"],
        history_rows,
        caption="Every {} result from the last {} draw days".format(slot["label"], len(slot_dates)),
    )

    slot_pages = "".join(
        '<a class="chip" href="/{}-result-{}/">{} {} result</a>'.format(g["base"], slug, esc(g["short"]), slot["label"])
        for g in games
        if g["key"] in ("swertres", "ez2")
    )
    game_pages = "".join(
        '<a class="chip chip--ghost" href="/{}-result/">{} result</a>'.format(g["base"], esc(g["short"]))
        for g in games
    )
    other_slots = "".join(
        '<a class="chip chip--ghost" href="{}">{} all-game results</a>'.format(C.SLOT_AGG[s]["path"], C.SLOT_BY_SLUG[s]["label"])
        for s in C.SLOT_AGG
        if s != slug
    )

    tonight_games = "".join(
        '<a class="chip" href="/{}-result/">{}, {}</a>'.format(g["base"], esc(g["short"]), esc(draw_days_text(g)))
        for g in games
    )

    faq_html = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
        for q, a in copy["faq"]
    )
    intro_html = "".join("<p>{}</p>".format(esc(p)) for p in copy["intro"])
    status = (
        "All {} {} results are released.".format(len(cards), slot["label"])
        if released == len(cards) and cards
        else "{} of {} {} results released so far today.".format(released, len(cards), slot["label"])
    )

    crumbs = [("Home", "/"), ("{} results".format(slot["label"]), path)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{}</h1>\n"
        '    <p class="lede">{}</p>\n'
        '    <div class="meta-strip">'
        '<div class="stat"><span class="stat-label">Today</span><span class="stat-value">{}</span></div>'
        '<div class="stat"><span class="stat-label">Games tonight</span><span class="stat-value">{}</span></div>'
        '<div class="stat"><span class="stat-label">Slot status</span><span class="stat-value">{}</span></div>'
        "</div>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{} results today</h2>\n"
        '    <p class="section-sub">{}</p>\n'
        '    <div class="panel-grid">{}</div>\n'
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Game by game in the {} slot</h2>\n"
        "    {}\n"
        '    <div class="chips">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{} results, last {} draw days</h2>\n"
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>How the {} draw works</h2>\n"
        '      <div class="prose-block">{}</div>\n'
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>Slot pages</h2><div class="chips">{}</div></div>\n'
        '      <div class="side-box"><h2>Individual games</h2><div class="chips">{}</div></div>\n'
        '      <div class="side-box"><h2>Other slots</h2><div class="chips">{}</div></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{} lotto result questions</h2>\n"
        '    <div class="faq">{}</div>\n'
        "  </div>\n</section>"
    ).format(
        esc(copy["h1"]),
        esc(copy["lede"]),
        long_date(TODAY),
        len(tonight),
        esc(status),
        slot["label"],
        "Numbers appear here as PCSO releases them. Cards without a released result stay pending and show the last released draw for that slot only.",
        "".join(cards),
        share_bar(C.BASE_URL + path, "{} lotto results: {}".format(slot["label"], short_date(TODAY))),
        slot["full"],
        schedule_table,
        tonight_games,
        slot["label"], len(slot_dates),
        history_table,
        slot["label"],
        intro_html,
        slot_pages,
        game_pages,
        other_slots,
        slot["label"],
        faq_html,
    )

    title = copy["title"]
    desc = copy["desc"]
    if len(desc) > 158:
        desc = desc[:155].rsplit(" ", 1)[0] + "..."
    write_page(
        path,
        shell(
            path,
            title,
            desc,
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                dataset_schema(
                    "PCSO {} lotto results".format(slot["label"]),
                    "Every game drawn in the {} PHT slot with winning numbers, announced prize and winner count, plus fourteen days of history.".format(slot["full"]),
                    path,
                    "2024-01-02/" + LATEST_DATE.isoformat(),
                ),
                faq_schema(copy["faq"]),
            ],
            crumbs=crumbs,
            dates=dates_for([r for r in ROWS if r["time"] == t]),
        ),
        LATEST_DATE.isoformat(),
        "0.9" if slug == "9pm" else "0.8",
    )


def build_by_date_hub():
    copy = C.BY_DATE_COPY
    path = copy["path"]
    latest_dates = sorted(ALL_DATES, reverse=True)[:5]
    latest_blocks = []
    for day in latest_dates:
        items = "".join(
            "<li><span>{}</span><span>{}</span></li>".format(
                esc(C.GAME_BY_KEY[r["game"]]["short"]),
                balls(r["numbers"], gold=(C.GAME_BY_KEY[r["game"]]["kind"] == "lotto"), small=True),
            )
            for r in BY_DATE[day]
        )
        latest_blocks.append(
            '<article class="next-box">'
            '<h3><a href="{}">{}</a></h3>'
            '<p class="muted">{} results &middot; {}</p>'
            '<ul class="fact-list">{}</ul>'
            "</article>".format(
                date_href(day), long_date(day), len(BY_DATE[day]), day.strftime("%A"), items
            )
        )

    years = sorted({d.year for d in ALL_DATES}, reverse=True)
    year_blocks = []
    for year in years:
        year_days = [d for d in ALL_DATES if d.year == year]
        months = sorted({d.month for d in year_days}, reverse=True)
        month_blocks = []
        for month in months:
            days = sorted([d for d in year_days if d.month == month], reverse=True)
            chips = "".join(
                '<a class="chip" href="{}">{}</a>'.format(date_href(d), d.day) for d in days
            )
            month_blocks.append(
                '<div class="archive-month"><h3><a href="/result/{}/{:02d}/">{}</a>'
                '<span class="muted"> &middot; {} dates</span></h3>'
                '<div class="chips day-chips">{}</div></div>'.format(
                    year, month, dt.date(year, month, 1).strftime("%B %Y"), len(days), chips
                )
            )
        year_blocks.append(
            '<div class="archive-year"><h2 id="y{}">{}<span class="muted"> &middot; {} dates</span></h2>{}</div>'.format(
                year, year, len(year_days), "".join(month_blocks)
            )
        )

    intro_html = "".join("<p>{}</p>".format(esc(p)) for p in copy["intro"])
    faq_html = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
        for q, a in copy["faq"]
    )
    month_total = len({(d.year, d.month) for d in ALL_DATES})
    year_chips = "".join(
        '<a class="chip" href="#y{}">{}</a>'.format(y, y) for y in years
    )
    crumbs = [("Home", "/"), ("Results by date", path)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{}</h1>\n"
        '    <p class="lede">{}</p>\n'
        '    <div class="meta-strip">'
        '<div class="stat"><span class="stat-label">Draw dates</span><span class="stat-value">{:,}</span></div>'
        '<div class="stat"><span class="stat-label">Months</span><span class="stat-value">{}</span></div>'
        '<div class="stat"><span class="stat-label">Results on file</span><span class="stat-value">{:,}</span></div>'
        "</div>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>The five most recent draw dates</h2>\n"
        '    <p class="section-sub">Every game drawn that day, newest first. Open a date for prizes, '
        "winner counts and the draw times.</p>\n"
        '    <div class="card-grid">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Every date in the archive</h2>\n"
        '    <p class="section-sub">Grouped by year and month, newest first. The number on each chip '
        "is the day of the month.</p>\n"
        '    <div class="chips">{}</div>\n'
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>How this archive is built</h2>\n"
        '      <div class="prose-block">{}</div>\n'
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>Other archive views</h2>'
        '<div class="chips"><a class="chip" href="/result/">Compact month index</a>'
        '<a class="chip chip--ghost" href="/pcso-lotto-results-today/">Today</a>'
        '<a class="chip chip--ghost" href="/9pm-lotto-result-today/">9PM results</a></div></div>\n'
        '      <div class="side-box"><h2>Latest released draw</h2>'
        "<p><strong>{}</strong>: {} results on file that day.</p>"
        '<a class="btn" href="{}">Open {}</a></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Questions about the date archive</h2>\n"
        '    <div class="faq">{}</div>\n'
        "  </div>\n</section>"
    ).format(
        esc(copy["h1"]),
        esc(copy["lede"]),
        len(ALL_DATES), month_total, len(ROWS),
        "".join(latest_blocks),
        year_chips,
        "".join(year_blocks),
        intro_html,
        long_date(ALL_DATES[-1]), len(BY_DATE[ALL_DATES[-1]]),
        date_href(ALL_DATES[-1]), short_date(ALL_DATES[-1]),
        faq_html,
    )

    desc = copy["desc"]
    if len(desc) > 158:
        desc = desc[:155].rsplit(" ", 1)[0] + "..."
    write_page(
        path,
        shell(
            path,
            copy["title"],
            desc,
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                dataset_schema(
                    "PCSO lotto results by date",
                    "Complete archive of PCSO lotto results by draw date, covering every game drawn on each date.",
                    path,
                    "2024-01-02/" + LATEST_DATE.isoformat(),
                ),
                faq_schema(copy["faq"]),
            ],
            crumbs=crumbs,
            dates=dates_for(ROWS),
        ),
        LATEST_DATE.isoformat(),
        "0.8",
    )


def build_game_history(key):
    copy = C.GAME_HISTORY_COPY[key]
    g = C.GAME_BY_KEY[key]
    rows = BY_GAME.get(key, [])
    if not rows:
        return
    path = copy["path"]
    days = sorted({r["date"] for r in rows})
    first, last = rows[0], rows[-1]

    per_year = {}
    for r in rows:
        per_year[r["date"].year] = per_year.get(r["date"].year, 0) + 1
    year_table = table(
        ["Year", "Draws", "First draw", "Last draw"],
        [
            (
                str(y),
                "{:,}".format(n),
                short_date(min(d for d in days if d.year == y)),
                short_date(max(d for d in days if d.year == y)),
            )
            for y, n in sorted(per_year.items(), reverse=True)
        ],
        caption="{} draws per year".format(esc(g["short"])),
    )

    months = sorted({(d.year, d.month) for d in days}, reverse=True)
    month_chips = "".join(
        '<a class="chip" href="#m{}-{:02d}">{}</a>'.format(y, m, dt.date(y, m, 1).strftime("%b %Y"))
        for y, m in months
    )

    multi_slot = len(g["times"]) > 1
    if multi_slot:
        day_rows = []
        for day in sorted(days, reverse=True):
            cells = []
            for slot in C.SLOTS:
                row = DRAW_INDEX.get((key, slot["time"], day))
                cells.append(balls(row["numbers"], small=True) if row else "n/a")
            day_rows.append(
                (
                    '<a href="{}">{}</a>'.format(date_href(day), short_date(day)),
                    cells[0], cells[1], cells[2],
                )
            )
        history_table = table(
            ["Draw date", "2:00 PM", "5:00 PM", "9:00 PM"],
            day_rows[:20],
            caption="Latest {} draw days".format(min(20, len(day_rows))),
        )
        lo, hi = (int(x) for x in g["rng"].split("-"))
        digit_counts = {str(d): 0 for d in range(lo, hi + 1)}
        for r in rows:
            for n in r["numbers"]:
                digit_counts[n] = digit_counts.get(n, 0) + 1
        total_numbers = sum(digit_counts.values())
        label = "Digit" if lo == 0 else "Number"
        freq_table = table(
            [label, "Times drawn", "Share"],
            [
                (
                    '<span class="ball ball--small">{}</span>'.format(d),
                    "{:,}".format(c),
                    "{:.2f}%".format(100.0 * c / max(1, total_numbers)),
                )
                for d, c in sorted(digit_counts.items(), key=lambda kv: (-kv[1], int(kv[0])))
            ],
            caption="{} counts across all {} {} draws on file".format(
                label, "{:,}".format(len(rows)), esc(g["short"])),
        )
        extra_note = (
            "Repeated values are normal: each position is drawn independently, so a result with "
            "the same value twice is as ordinary as any other combination."
        )
    else:
        history_rows = []
        for r in sorted(rows, key=lambda r: r["date"], reverse=True):
            history_rows.append(
                (
                    '<a href="{}">{}</a>'.format(date_href(r["date"]), short_date(r["date"])),
                    balls(r["numbers"], gold=True, small=True),
                    peso(r["jackpot"]) if r["jackpot"] is not None else "Not announced",
                    "{:,}".format(r["winners"]) if r["winners"] is not None else "n/a",
                )
            )
        history_table = table(
            ["Draw date", "Winning numbers", esc(g["prize_label"]), "Winners"],
            history_rows[:20],
            caption="Latest {} {} draws".format(min(20, len(history_rows)), esc(g["short"])),
        )
        jackpots = [r for r in rows if r["jackpot"] is not None]
        biggest = max(jackpots, key=lambda r: r["jackpot"]) if jackpots else None
        won = [r for r in rows if (r["winners"] or 0) > 0]
        _lo, _hi = (int(x) for x in g["rng"].split("-"))
        freq_counts = {str(n): 0 for n in range(_lo, _hi + 1)}
        for r in rows:
            for n in r["numbers"]:
                freq_counts[n] = freq_counts.get(n, 0) + 1
        top_numbers = sorted(freq_counts.items(), key=lambda kv: (-kv[1], int(kv[0])))[:10]
        freq_table = table(
            ["Number", "Times drawn", "Share of draws"],
            [
                (
                    '<span class="ball ball--small">{}</span>'.format(n),
                    str(c),
                    "{:.1f}%".format(100.0 * c / max(1, len(rows))),
                )
                for n, c in top_numbers
            ],
            caption="Ten most drawn numbers across all {} draws on file".format(len(rows)),
        )
        extra_note = (
            ("Winners are the tickets that matched the full combination in exact order."
             if g["kind"] == "digit" else
             "Winners are the tickets that matched all six numbers. A zero means the jackpot rolled "
             "over into the next scheduled draw instead of being paid out.")
            + (
                " The largest announced jackpot in this archive is {} on {}.".format(
                    peso(biggest["jackpot"]), short_date(biggest["date"])
                )
                if biggest
                else ""
            )
            + " {} draws in the archive had at least one winner.".format(len(won))
        )

    month_blocks = []
    for y, m in months:
        month_days = sorted([d for d in days if d.year == y and d.month == m], reverse=True)
        if multi_slot:
            mrows = []
            for day in month_days:
                cells = []
                for slot in C.SLOTS:
                    row = DRAW_INDEX.get((key, slot["time"], day))
                    cells.append(balls(row["numbers"], small=True) if row else "n/a")
                mrows.append(
                    (
                        '<a href="{}">{}</a>'.format(date_href(day), short_date(day)),
                        cells[0], cells[1], cells[2],
                    )
                )
            mtable = table(["Draw date", "2:00 PM", "5:00 PM", "9:00 PM"], mrows)
        else:
            mrows = []
            for day in month_days:
                row = DRAW_INDEX.get((key, "21:00", day))
                if not row:
                    row = next((r for r in rows if r["date"] == day), None)
                if not row:
                    continue
                mrows.append(
                    (
                        '<a href="{}">{}</a>'.format(date_href(day), short_date(day)),
                        balls(row["numbers"], gold=True, small=True),
                        peso(row["jackpot"]) if row["jackpot"] is not None else "Not announced",
                        "{:,}".format(row["winners"]) if row["winners"] is not None else "n/a",
                    )
                )
            mtable = table(["Draw date", "Winning numbers", esc(g["prize_label"]), "Winners"], mrows)
        opened = " open" if len(month_blocks) < 2 else ""
        month_blocks.append(
            '<details class="archive-month" id="m{}-{:02d}"{}><summary>{}'
            '<span class="muted"> &middot; {} draws</span></summary>{}</details>'.format(
                y, m, opened, dt.date(y, m, 1).strftime("%B %Y"), len(month_days), mtable
            )
        )

    intro_html = "".join("<p>{}</p>".format(esc(p)) for p in copy["intro"])
    faq_html = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
        for q, a in copy["faq"]
    )
    crumbs = [("Home", "/"), (g["short"] + " result", "/{}-result/".format(g["base"])), ("History", path)]
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{}</h1>\n"
        '    <p class="lede">{}</p>\n'
        '    <div class="meta-strip">'
        '<div class="stat"><span class="stat-label">Draws on file</span><span class="stat-value">{:,}</span></div>'
        '<div class="stat"><span class="stat-label">Draw days</span><span class="stat-value">{:,}</span></div>'
        '<div class="stat"><span class="stat-label">Coverage</span><span class="stat-value">{} &rarr; {}</span></div>'
        "</div>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{} draw history</h2>\n"
        '    <p class="section-sub">{}</p>\n'
        '    <div class="chips">{}</div>\n'
        "    {}\n"
        '    <p class="section-sub">Pick a month to jump to the full list. Every row links to that '
        "day's complete result page.</p>\n"
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>Year by year</h2>\n"
        "      {}\n"
        '      <p class="muted">{}</p>\n'
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>Draw schedule</h2><ul class="fact-list">'
        '<li><span>Draw days</span><span>{}</span></li>'
        '<li><span>Draw time</span><span>{}</span></li>'
        '<li><span>Prize</span><span>{}</span></li></ul></div>\n'
        '      <div class="side-box"><h2>Latest result</h2>'
        "<p><strong>{}</strong>: {}</p>"
        '<a class="btn" href="/{}-result/">{} result today</a></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Frequency across the archive</h2>\n"
        "    {}\n"
        '    <p class="muted">Past counts only. Each draw is independent, so no value here is more '
        "likely to appear in the next draw than any other.</p>\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>About this history</h2>\n"
        '    <div class="prose-block">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>{} history questions</h2>\n"
        '    <div class="faq">{}</div>\n'
        "  </div>\n</section>"
    ).format(
        esc(copy["h1"]),
        esc(copy["lede"]),
        len(rows), len(days),
        short_date(first["date"]), short_date(last["date"]),
        esc(g["short"]),
        "Latest 20 releases first, then the complete archive grouped by month, newest first.",
        month_chips,
        history_table,
        "".join(month_blocks),
        year_table,
        extra_note,
        esc(draw_days_text(g)),
        ", ".join(fmt_time(t) for t in g["times"]) + " PHT",
        esc(g["prize_label"]),
        short_date(last["date"]), " ".join(last["numbers"]),
        g["base"], esc(g["short"]),
        freq_table,
        intro_html,
        esc(g["short"]),
        faq_html,
    )
    # month sections replace the single long table for readability
    body = body.replace(
        '<div class="archive-month"',
        '<div class="archive-month"',
    )
    desc = copy["desc"]
    if len(desc) > 158:
        desc = desc[:155].rsplit(" ", 1)[0] + "..."
    write_page(
        path,
        shell(
            path,
            copy["title"],
            desc,
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                dataset_schema(
                    "{} full result history".format(g["name"]),
                    "Every {} draw on file from {} to {}, with winning combinations, prizes and winner counts.".format(
                        g["name"], first["date"].isoformat(), last["date"].isoformat()
                    ),
                    path,
                    "2024-01-02/" + LATEST_DATE.isoformat(),
                ),
                faq_schema(copy["faq"]),
            ],
            crumbs=crumbs,
            dates=dates_for(rows),
        ),
        last["date"].isoformat(),
        "0.7",
    )


def build_hearing_hub():
    copy = C.HEARING_HUB
    path = copy["path"]
    cards = (
        '<article class="next-box"><h2>Swertres hearing today</h2>'
        "<p>Three-digit frequency from recent Swertres draws, plus two sample combinations built from "
        "the most and least frequent digits. Labeled unofficial throughout.</p>"
        '<a class="btn" href="/swertres-hearing-today/">Swertres hearing today</a></article>'
        '<article class="next-box"><h3>EZ2 hearing today</h3>'
        "<p>Two-number frequency from recent EZ2 draws, with two sample pairs. EZ2 uses numbers 1 to "
        "31, and the same number can appear twice in one result.</p>"
        '<a class="btn" href="/ez2-hearing-today/">EZ2 hearing today</a></article>'
    )
    method_table = table(
        ["Page", "Game", "What it shows", "Status"],
        [
            ('<a href="/swertres-hearing-today/">Swertres hearing today</a>', "Swertres (3D Lotto)",
             "Digit frequency from the last 120 draws, two sample combinations", "Unofficial"),
            ('<a href="/ez2-hearing-today/">EZ2 hearing today</a>', "EZ2 (2D Lotto)",
             "Number frequency from the last 120 draws, two sample pairs", "Unofficial"),
            ('<a href="/swertres-result/">Swertres result</a>', "Swertres (3D Lotto)",
             "Released 2PM, 5PM and 9PM combinations with prizes", "Official result"),
            ('<a href="/ez2-result/">EZ2 result</a>', "EZ2 (2D Lotto)",
             "Released 2PM, 5PM and 9PM combinations with prizes", "Official result"),
        ],
        caption="Hearing pages next to the pages that carry official results",
    )
    intro_html = "".join("<p>{}</p>".format(esc(p)) for p in copy["intro"])
    faq_html = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(esc(q), esc(a))
        for q, a in copy["faq"]
    )
    crumbs = [("Home", "/"), ("Hearing", path)]
    body = (
        '<section class="page-head page-head--warn">\n  <div class="wrap">\n'
        "    <h1>{}</h1>\n"
        '    <p class="lede">{}</p>\n'
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap">\n'
        '    <div class="warn-box"><strong>What this page is not.</strong> Nothing here is an official '
        "result and nothing here forecasts a draw. Hearing numbers are unofficial, player-generated "
        "combinations. Official results appear only after PCSO releases them.</div>\n"
        '    <div class="panel-grid">{}</div>\n'
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Hearing pages versus result pages</h2>\n"
        "    {}\n"
        "  </div>\n</section>\n"
        '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>What hearing means, and what it does not</h2>\n"
        '      <div class="prose-block">{}</div>\n'
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h2>Draw times</h2><ul class="fact-list">'
        "<li><span>Swertres</span><span>2PM, 5PM, 9PM daily</span></li>"
        "<li><span>EZ2</span><span>2PM, 5PM, 9PM daily</span></li>"
        "<li><span>Lotto games</span><span>9PM on scheduled days</span></li></ul></div>\n"
        '      <div class="side-box"><h2>Official results</h2>'
        '<div class="chips"><a class="chip" href="/pcso-lotto-results-today/">Today</a>'
        '<a class="chip" href="/9pm-lotto-result-today/">9PM</a>'
        '<a class="chip chip--ghost" href="/result/">Archive</a></div></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>Lotto hearing questions</h2>\n"
        '    <div class="faq">{}</div>\n'
        "  </div>\n</section>"
    ).format(
        esc(copy["h1"]),
        esc(copy["lede"]),
        cards,
        method_table,
        intro_html,
        faq_html,
    )
    desc = copy["desc"]
    if len(desc) > 158:
        desc = desc[:155].rsplit(" ", 1)[0] + "..."
    write_page(
        path,
        shell(
            path,
            copy["title"],
            desc,
            body,
            schemas=[
                breadcrumb_schema(crumbs),
                faq_schema(copy["faq"]),
            ],
            crumbs=crumbs,
        ),
        LATEST_DATE.isoformat(),
        "0.6",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true", help="do not wipe dist/ first")
    args = ap.parse_args()

    if OUT.exists() and not args.keep:
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    build_home()
    for g in C.GAMES:
        build_game_result(g)
        build_game_yesterday(g)
        build_game_schedule(g)
        build_game_prize(g)
        build_game_howto(g)
        build_game_faq(g)
    build_today_page()
    build_yesterday_page()

    for day in ALL_DATES:
        build_date_page(day)
    for year, month in sorted({(d.year, d.month) for d in ALL_DATES}):
        build_month_page(year, month)
    build_archive_index()

    # Per-game monthly boards: /<base>-result/YYYY/MM/. One page per game per
    # month that actually holds draws, so the archive grows on its own when a
    # new month (or a December rollover) lands in the data.
    month_pages.build_all(globals())

    build_session_pages()
    for slug in C.SLOT_AGG:
        build_slot_aggregate(slug)
    build_by_date_hub()
    for key in C.GAME_HISTORY_COPY:
        build_game_history(key)
    build_hearing_hub()
    build_winner_pages()
    build_hearing_page()
    build_ez2_hearing()
    build_claim_page()
    build_about()
    build_methodology()
    build_data_sources()
    hubs.build_all(globals())
    stl.build_all(globals())
    build_static_files()
    build_404()
    build_sitemap()

    print("Built {} pages into {}".format(len(PAGES) + 1, OUT))
    print("Latest draw date: {} | records: {} | dates: {}".format(LATEST_DATE, len(ROWS), len(ALL_DATES)))


if __name__ == "__main__":
    main()
