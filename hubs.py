"""Hub pages for luminavale.com: /winners/, /jackpot/, /lotto-statistics/,
/hot-cold-numbers/ and /lotto-ticket-checker/.

These are the five aggregation pages the archive was missing: every figure
is computed from data/draws.csv at build time (the same validated archive
the date pages publish), so the hubs refresh on every pipeline run and can
never disagree with the draw pages they link to. Coverage is stated on
every page as the actual archive range; nothing outside it is used.

Called from build.py with the build module's globals as `ctx`, same pattern
as month_pages, so the shared shell/table/formatting helpers are reused
without a circular import.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import statistics

import month_pages

LOTTO_KEYS = ("6-58", "6-55", "6-49", "6-45", "6-42")
DIGIT_KEYS = {"swertres": 3, "ez2": 2, "4d": 4, "6d": 6}
SLOT_LABEL = {"14:00": "2:00 PM", "17:00": "5:00 PM", "21:00": "9:00 PM"}

HUB_LINKS = [
    ("/winners/", "Jackpot winners"),
    ("/jackpot/", "Jackpot history"),
    ("/lotto-statistics/", "Lotto statistics"),
    ("/hot-cold-numbers/", "Hot and cold numbers"),
    ("/lotto-ticket-checker/", "Ticket checker"),
    ("/pcso-lotto-schedule/", "PCSO lotto schedule"),
]


def _ints(row):
    return [int(n) for n in row["numbers"]]


def _universe(g):
    lo, hi = (int(x) for x in g["rng"].split("-"))
    return range(lo, hi + 1)


def _scope(ctx):
    rows = ctx["ROWS"]
    return (
        '<p class="muted">Coverage: {:,} draws, {} to {}. Every figure on this '
        "page is computed from the same published archive as the daily result "
        "pages and refreshes after each draw. Past draws do not change the "
        "odds of the next draw.</p>"
    ).format(len(rows), ctx["short_date"](rows[0]["date"]), ctx["short_date"](rows[-1]["date"]))


def _fresh(ctx):
    """GEO (2026-12-20): visible freshness line at the top of every hub,
    from the latest draw stamp in the archive (never build time)."""
    stamp = ctx["ROWS"][-1]["stamp"]
    return (
        '<p class="updated-line">Updated {} at {} PHT, after the latest '
        "draw in the archive.</p>"
    ).format(ctx["short_date"](stamp.date()), ctx["fmt_time"](stamp.strftime("%H:%M")))


def _top(ctx):
    """Freshness + Coverage, moved up directly under the hub head (GEO
    2026-12-20) instead of after the first table."""
    return _section(_fresh(ctx) + _scope(ctx))


def _faq(ctx, pairs):
    items = "".join(
        '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(
            ctx["esc"](q), ctx["esc"](a)
        )
        for q, a in pairs
    )
    return _section("<h2>Frequently asked questions</h2>" + '<div class="faq">' + items + "</div>", tint=True)


def _head(h1, lede):
    return (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{}</h1>\n"
        '    <p class="lede">{}</p>\n'
        "  </div>\n</section>\n"
    ).format(h1, lede)


def _section(inner, tint=False):
    cls = "section section--tint" if tint else "section"
    return '<section class="{}">\n  <div class="wrap">\n{}\n  </div>\n</section>\n'.format(cls, inner)


def _write(ctx, path, title, desc, body, schemas=None):
    crumbs = [("Home", "/"), (title.split(":")[0], path)]
    ctx["write_page"](
        path,
        ctx["shell"](
            path,
            title,
            desc,
            body,
            schemas=[ctx["breadcrumb_schema"](crumbs)] + (schemas or []),
            crumbs=crumbs,
            dates=ctx["dates_for"](ctx["ROWS"]),
        ),
        ctx["LATEST_DATE"].isoformat(),
        "0.9",
    )


def build_winners(ctx):
    C = ctx["C"]
    wins = [
        r
        for r in ctx["ROWS"]
        if r["game"] in LOTTO_KEYS and r["winners"]
    ]
    wins.sort(key=lambda r: r["stamp"], reverse=True)
    by_year = collections.defaultdict(list)
    for r in wins:
        by_year[r["date"].year].append(r)
    parts = [
        _head(
            "PCSO Jackpot Winners",
            "Every jackpot-winning draw in the archive, newest first: {:,} winning "
            "draws across the five six-number games. Each row links to the full "
            "story of that draw. PCSO does not publish winners' names, so neither "
            "do we.".format(len(wins)),
        ),
        _top(ctx),
    ]
    for i, year in enumerate(sorted(by_year, reverse=True)):
        rows = []
        for r in by_year[year]:
            g = C.GAME_BY_KEY[r["game"]]
            story = month_pages.winner_path(g, r)
            rows.append(
                [
                    '<a href="{}">{}</a>'.format(ctx["date_href"](r["date"]), ctx["short_date"](r["date"])),
                    '<a href="/{}-result/">{}</a>'.format(g["base"], ctx["esc"](g["name"])),
                    ctx["balls"](r["numbers"], small=True),
                    ctx["peso"](r["jackpot"]),
                    "{:,}".format(r["winners"]),
                    '<a href="{}">Draw story</a>'.format(story) if story else "",
                ]
            )
        inner = "<h2>{}: {:,} jackpot-winning draws</h2>".format(year, len(by_year[year]))
        inner += ctx["table"](
            ["Date", "Game", "Winning combination", "Announced jackpot", "Winners", ""],
            rows,
            caption="PCSO jackpot-winning draws in {}".format(year),
        )
        parts.append(_section(inner, tint=bool(i % 2)))
    latest_win = wins[0] if wins else None
    faq_pairs = [
        (
            "How many PCSO jackpot-winning draws are listed here?",
            "{:,} jackpot-winning draws across the five six-number games "
            "(6/58, 6/55, 6/49, 6/45 and 6/42), newest first, computed from "
            "the published archive of {:,} draws.".format(len(wins), len(ctx["ROWS"])),
        ),
    ]
    if latest_win:
        faq_pairs.append((
            "What is the most recent PCSO jackpot win?",
            "{} on {}: {} won {} with {:,} winning ticket(s).".format(
                C.GAME_BY_KEY[latest_win["game"]]["name"],
                ctx["short_date"](latest_win["date"]),
                "-".join(latest_win["numbers"]),
                ctx["peso_plain"](latest_win["jackpot"]),
                latest_win["winners"],
            ),
        ))
    faq_pairs.append((
        "Does PCSO publish jackpot winners' names?",
        "No. PCSO does not publish winners' names, so this page lists the "
        "draw date, game, winning combination, announced jackpot and "
        "winner count only.",
    ))
    parts.append(_faq(ctx, faq_pairs))
    _write(
        ctx,
        "/winners/",
        "PCSO Jackpot Winners: Every Winning Draw",
        "Index of {:,} PCSO jackpot-winning draws with date, game, winning "
        "combination, announced jackpot and winner count, newest first.".format(len(wins)),
        "".join(parts),
        schemas=[ctx["faq_schema"](faq_pairs)],
    )


def build_jackpot(ctx):
    C = ctx["C"]
    parts = [
        _head(
            "PCSO Jackpot History and Trend",
            "The latest announced jackpot for each of the 5 six-number games (6/58, 6/55, 6/49, 6/45, 6/42), how long it "
            "has been rolling over, and the recent jackpot path. Amounts are the "
            "announced figures carried in the official draw record.",
        ),
        _top(ctx),
    ]
    if ctx["christmas_658_active"]():
        parts.append(_section(ctx["christmas_658_notice"](link=True)))
    faq_stats = []
    for i, key in enumerate(LOTTO_KEYS):
        g = C.GAME_BY_KEY[key]
        rows = ctx["BY_GAME"].get(key, [])
        if not rows:
            continue
        latest = rows[-1]
        win_dates = [r["date"] for r in rows if r["winners"]]
        last_win = max(win_dates) if win_dates else None
        since = sum(1 for r in rows if last_win and r["date"] > last_win)
        amounts = [r["jackpot"] for r in rows if r["jackpot"]]
        biggest = max(rows, key=lambda r: r["jackpot"] or 0)
        summary = ctx["table"](
            [
                "Latest draw",
                "Combination",
                "Announced jackpot",
                "Draws since last jackpot win",
                "Biggest in archive",
                "Median jackpot (n={:,})".format(len(amounts)),
            ],
            [
                [
                    '<a href="{}">{}</a>'.format(ctx["date_href"](latest["date"]), ctx["short_date"](latest["date"])),
                    ctx["balls"](latest["numbers"], small=True),
                    ctx["peso"](latest["jackpot"]),
                    "{} (last win {})".format(since, ctx["short_date"](last_win)) if last_win else "n/a",
                    "{} on {}".format(ctx["peso"](biggest["jackpot"]), ctx["short_date"](biggest["date"])),
                    ctx["peso"](statistics.median(amounts)) if amounts else "n/a",
                ]
            ],
            caption="{} jackpot summary".format(g["name"]),
        )
        history = ctx["table"](
            ["Date", "Combination", "Announced jackpot", "Winners"],
            [
                [
                    '<a href="{}">{}</a>'.format(ctx["date_href"](r["date"]), ctx["short_date"](r["date"])),
                    ctx["balls"](r["numbers"], small=True),
                    ctx["peso"](r["jackpot"]),
                    "{:,}".format(r["winners"]) if r["winners"] is not None else "n/a",
                ]
                for r in reversed(rows[-20:])
            ],
            caption="{}: last 20 announced jackpots".format(g["name"]),
        )
        faq_stats.append((g, latest, since, last_win, biggest))
        inner = '<h2><a href="/{}-result/">{}</a></h2>'.format(g["base"], ctx["esc"](g["name"]))
        inner += summary + "<h3>{}: last 20 announced jackpots</h3>".format(ctx["esc"](g["short"]))
        inner += history
        parts.append(_section(inner, tint=bool(i % 2)))
    faq_pairs = []
    if faq_stats:
        g_top, latest_top, since_top, last_win_top, _b = max(
            faq_stats, key=lambda x: x[1]["jackpot"] or 0)
        faq_pairs.append((
            "Which PCSO game has the biggest jackpot right now?",
            "{} has the largest latest announced jackpot: {} from the {} "
            "draw ({}).".format(
                g_top["name"], ctx["peso_plain"](latest_top["jackpot"]),
                ctx["short_date"](latest_top["date"]),
                "-".join(latest_top["numbers"])),
        ))
        g_big, _l, _s, _lw, biggest = max(faq_stats, key=lambda x: x[4]["jackpot"] or 0)
        faq_pairs.append((
            "What is the biggest PCSO jackpot in this archive?",
            "The biggest announced jackpot in the archive is {} for {} on "
            "{}.".format(ctx["peso_plain"](biggest["jackpot"]), g_big["name"],
                         ctx["short_date"](biggest["date"])),
        ))
        rolling = [(g, since, lw) for g, _l, since, lw, _b in faq_stats if lw]
        if rolling:
            g_r, since_r, lw_r = max(rolling, key=lambda x: x[1])
            faq_pairs.append((
                "Which PCSO jackpot has rolled over the longest?",
                "{} has gone {} draws since its last jackpot win on {}.".format(
                    g_r["name"], since_r, ctx["short_date"](lw_r)),
            ))
    if ctx["christmas_658_active"]():
        faq_pairs = [ctx["CHRISTMAS_658_FAQ"]] + faq_pairs
    parts.append(_faq(ctx, faq_pairs))
    _write(
        ctx,
        "/jackpot/",
        "PCSO Jackpot Today and Rollover History",
        "Current PCSO jackpots for 6/58, 6/55, 6/49, 6/45 and 6/42, rollover "
        "counts since the last win and the last 20 announced jackpots per game.",
        "".join(parts),
        schemas=[ctx["faq_schema"](faq_pairs)],
    )


def _freq(rows, g):
    cnt = collections.Counter()
    last_seen = {}
    for r in rows:
        nums = _ints(r)
        for n in set(nums) if g["key"] in LOTTO_KEYS else nums:
            cnt[n] += 1
            last_seen[n] = r["date"]
    ranked = sorted(_universe(g), key=lambda n: (-cnt.get(n, 0), n))
    return cnt, last_seen, ranked


def _slots(ctx, g):
    rows = ctx["BY_GAME"].get(g["key"], [])
    if len(g["times"]) == 1:
        return [("", rows)]
    return [(t, [r for r in rows if r["time"] == t]) for t in g["times"]]


def build_stats(ctx):
    C = ctx["C"]
    parts = [
        _head(
            "PCSO Lotto Statistics",
            "How often each number has been drawn, split by draw time for "
            "Swertres and EZ2: the 2PM, 5PM and 9PM draws are counted "
            "separately, with the sample size on every table. These are past "
            "counts, not predictions: every draw is independent.",
        ),
        _top(ctx),
    ]
    for i, g in enumerate(C.GAMES):
        inner = '<h2><a href="/{}-result/">{}</a></h2>'.format(g["base"], ctx["esc"](g["name"]))
        for slot, rows in _slots(ctx, g):
            if not rows:
                continue
            cnt, last_seen, ranked = _freq(rows, g)
            label = " {} draw".format(SLOT_LABEL[slot]) if slot else ""
            table_rows = []
            for tag, group in (("Most drawn", ranked[:5]), ("Least drawn", ranked[-5:][::-1])):
                for n in group:
                    table_rows.append(
                        [
                            tag,
                            str(n),
                            "{:,}".format(cnt.get(n, 0)),
                            ctx["short_date"](last_seen[n]) if n in last_seen else "never in archive",
                        ]
                    )
            inner += "<h3>{}{}: sample n={:,} draws ({} to {})</h3>".format(
                ctx["esc"](g["short"]),
                label,
                len(rows),
                ctx["short_date"](rows[0]["date"]),
                ctx["short_date"](rows[-1]["date"]),
            )
            inner += ctx["table"](
                ["", "Number", "Times drawn", "Last drawn"],
                table_rows,
                caption="{} number frequency{}".format(g["name"], label),
            )
        parts.append(_section(inner, tint=bool(i % 2)))
    schema = ctx["dataset_schema"](
        "PCSO draw statistics",
        "Number frequency by game and draw time from the published PCSO draw archive.",
        "/lotto-statistics/",
        "2024-01-02/" + ctx["LATEST_DATE"].isoformat(),
    )
    _write(
        ctx,
        "/lotto-statistics/",
        "PCSO Lotto Statistics by Game and Draw Time",
        "Swertres, EZ2 and six-number lotto number frequency split by 2PM, 5PM "
        "and 9PM draw, with the sample size and date range on every table.",
        "".join(parts),
        schemas=[schema],
    )


def build_hotcold(ctx):
    C = ctx["C"]
    parts = [
        _head(
            "PCSO Hot and Cold Numbers",
            "Most and least drawn numbers over the last 30 and last 90 draws of "
            "each game and draw slot, side by side. A 30-draw window is thin: "
            "the counts are shown so you can see how thin.",
        ),
        _top(ctx),
    ]
    for i, g in enumerate(C.GAMES):
        inner = '<h2><a href="/{}-result/">{}</a></h2>'.format(g["base"], ctx["esc"](g["name"]))
        for slot, rows in _slots(ctx, g):
            if not rows:
                continue
            label = " {}".format(SLOT_LABEL[slot]) if slot else ""
            table_rows = []
            for window in (30, 90):
                win = rows[-window:]
                cnt, _last, ranked = _freq(win, g)
                hot = ", ".join("{} ({:,}x)".format(n, cnt.get(n, 0)) for n in ranked[:5])
                cold = ", ".join("{} ({:,}x)".format(n, cnt.get(n, 0)) for n in ranked[-5:][::-1])
                table_rows.append(
                    [
                        "Last {:,} draws<br>{} to {}".format(
                            len(win), ctx["short_date"](win[0]["date"]), ctx["short_date"](win[-1]["date"])
                        ),
                        hot,
                        cold,
                    ]
                )
            inner += "<h3>{}{}</h3>".format(ctx["esc"](g["short"]), label)
            inner += ctx["table"](
                ["Window", "Hot (most drawn)", "Cold (least drawn)"],
                table_rows,
                caption="{} hot and cold numbers{}".format(g["name"], label),
            )
        parts.append(_section(inner, tint=bool(i % 2)))
    _write(
        ctx,
        "/hot-cold-numbers/",
        "PCSO Hot and Cold Numbers: Last 30 and 90 Draws",
        "Hot and cold PCSO numbers per game and draw slot over the last 30 and "
        "90 draws, with counts and the exact date range of each window.",
        "".join(parts),
    )


def build_checker(ctx):
    C = ctx["C"]
    rows = ctx["ROWS"]
    data = [[r["date"].isoformat(), r["game"], r["time"], _ints(r)] for r in rows]
    # 2026-12-22: archive externalised (was ~400KB inline in the HTML);
    # fetched once on first click, page itself stays light.
    assets = ctx["OUT"] / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "checker-data.json").write_text(
        json.dumps(data, separators=(",", ":")), encoding="utf-8")
    opts = "".join(
        '<option value="{}">{}</option>'.format(g["key"], ctx["esc"](g["name"])) for g in C.GAMES
    )
    body = _head(
        "PCSO Lotto Ticket Checker",
        "Enter your numbers and check them against every draw in the archive "
        "({:,} draws, {} to {}). The check runs entirely in your browser; "
        "nothing you type leaves this page.".format(
            len(rows), ctx["short_date"](rows[0]["date"]), ctx["short_date"](rows[-1]["date"])
        ),
    )
    inner = _fresh(ctx) + _scope(ctx) + (
        "<p>Digit games (Swertres, EZ2, 4D, 6D) match in exact order. "
        "Six-number games match in any order, and partial matches of 3 or "
        "more numbers are shown. A match here is a record of a past draw, "
        "not a prize claim: the ticket and the official PCSO release decide.</p>"
        '<p><label>Game <select id="checker-game">{}</select></label></p>'
        '<p><label>Your numbers <input id="checker-nums" inputmode="numeric" '
        'placeholder="e.g. 3 9 4 or 03 15 45 37 07 13" size="28"></label></p>'
        '<p><button class="btn" id="checker-go" type="button">Check ticket</button></p>'
        '<div id="checker-out" aria-live="polite"></div>'
    ).format(opts)
    faq_pairs = [
        (
            "How do I check my PCSO ticket against past draws?",
            "Pick the game, enter your numbers, and press Check ticket. "
            "The checker searches all {:,} draws in the archive ({} to {}) "
            "and lists every matching draw, newest first.".format(
                len(rows), ctx["short_date"](rows[0]["date"]),
                ctx["short_date"](rows[-1]["date"])),
        ),
        (
            "Does number order matter in the checker?",
            "For digit games (Swertres, EZ2, 4D and 6D) the numbers must "
            "match in exact order. For the six-number games any order "
            "counts, and partial matches of 3 or more numbers are shown.",
        ),
        (
            "Are my ticket numbers sent anywhere?",
            "No. The check runs entirely in your browser; nothing you "
            "type leaves this page. A match is a record of a past draw, "
            "not a prize claim: the ticket and the official PCSO release "
            "decide.",
        ),
    ]
    inner += (
        "<h2>Frequently asked questions</h2>"
        + '<div class="faq">'
        + "".join(
            '<details class="faq-item"><summary>{}</summary><p>{}</p></details>'.format(
                ctx["esc"](q), ctx["esc"](a)) for q, a in faq_pairs)
        + "</div>"
    )
    inner += (
        "<script>\n"
        "let DRAWS=null;\n"
        "const DIGIT=" + json.dumps(DIGIT_KEYS) + ";\n"
        "document.getElementById('checker-go').onclick=async function(){\n"
        " if(!DRAWS){document.getElementById('checker-out').innerHTML='<p>Loading archive...</p>';"
        " try{DRAWS=await (await fetch('/assets/checker-data.json')).json();}"
        "catch(e){document.getElementById('checker-out').innerHTML='<p>Archive failed to load; please retry.</p>';return;}}\n"
        " var g=document.getElementById('checker-game').value;\n"
        " var raw=document.getElementById('checker-nums').value.trim().split(/[^0-9]+/).filter(Boolean).map(Number);\n"
        " var out=document.getElementById('checker-out');\n"
        " var need=DIGIT[g]||6;\n"
        " if(raw.length!==need){out.innerHTML='<p>Enter exactly '+need+' numbers for this game.</p>';return;}\n"
        " var hits=[];\n"
        " for(var i=0;i<DRAWS.length;i++){\n"
        "  var d=DRAWS[i]; if(d[1]!==g)continue;\n"
        "  if(DIGIT[g]){ if(d[3].join(',')===raw.join(','))hits.push([d[0],d[2],d[3],'exact order match']); }\n"
        "  else{ var m=0; for(var j=0;j<raw.length;j++){ if(d[3].indexOf(raw[j])>=0)m++; }"
        " if(m>=3)hits.push([d[0],d[2],d[3],m+' of 6 matched']); }\n"
        " }\n"
        " hits.reverse();\n"
        " if(!hits.length){out.innerHTML='<p>No matching draw in the archive range stated above.</p>';return;}\n"
        " var html='<p><strong>'+hits.length+' matching draw(s)</strong>, newest first:</p>'"
        "+'<div class=\"table-scroll\"><table class=\"data-table\"><thead><tr><th>Date</th><th>Draw</th>"
        "<th>Winning numbers</th><th>Match</th></tr></thead><tbody>';\n"
        " hits.slice(0,100).forEach(function(h){html+='<tr><td>'+h[0]+'</td><td>'+h[1]+'</td><td>'"
        "+h[2].join(' - ')+'</td><td>'+h[3]+'</td></tr>';});\n"
        " out.innerHTML=html+'</tbody></table></div>';\n"
        "};\n"
        "</script>"
    )
    body += _section(inner)
    schema = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "PCSO Lotto Ticket Checker",
        "applicationCategory": "UtilitiesApplication",
        "url": C.BASE_URL + "/lotto-ticket-checker/",
    }
    _write(
        ctx,
        "/lotto-ticket-checker/",
        "PCSO Lotto Ticket Checker",
        "Check your PCSO ticket numbers against the full Swertres, EZ2, 4D, 6D "
        "and six-number lotto draw archive, entirely in your browser.",
        body,
        schemas=[schema, ctx["faq_schema"](faq_pairs)],
    )


def build_schedule(ctx):
    """PCSO lotto schedule hub (2026-12-26): pcso lotto schedule 1,900/mo
    DFS PH/en. One table for all 9 games: draw days, times (PHT), next
    scheduled draw computed from the build date, and links to each game
    result/history/schedule page. Competitor page type: philnews/pcso
    schedule hubs; per-game schedule pages already exist, this is the
    missing all-games aggregator."""
    C = ctx["C"]
    today = ctx["TODAY"]
    rows = []
    for g in C.GAMES:
        if g["days"] is None:
            days_text = "Daily"
            next_day = today
        else:
            days_text = ", ".join(C.WEEKDAY_NAMES[d] for d in g["days"])
            next_day = today
            while next_day.weekday() not in g["days"]:
                next_day += dt.timedelta(days=1)
        times_text = ", ".join(ctx["fmt_time"](t) for t in g["times"]) + " PHT"
        hist = C.GAME_HISTORY_COPY.get(g["key"], {}).get("path")
        links = '<a href="/{}-result/">Result</a> &middot; <a href="/{}-schedule/">Schedule</a>'.format(
            g["base"], g["base"])
        if hist:
            links += ' &middot; <a href="{}">History</a>'.format(hist)
        rows.append([
            '<a href="/{}-result/"><strong>{}</strong></a>'.format(g["base"], ctx["esc"](g["name"])),
            days_text,
            times_text,
            "{} ({})".format(ctx["short_date"](next_day), C.WEEKDAY_NAMES[next_day.weekday()]),
            links,
        ])
    table_html = ctx["table"](
        ["Game", "Draw days", "Draw time (PHT)", "Next scheduled draw", "Pages"],
        rows,
        caption="PCSO draw schedule for all 9 games, Philippine time",
    )
    faq_pairs = [
        ("What time are PCSO lotto draws?",
         "Swertres and EZ2 are drawn three times a day, at 2:00 PM, 5:00 PM and 9:00 PM Philippine "
         "time. The six-number lotto games, 6D and 4D are drawn at 9:00 PM on their scheduled days."),
        ("Which PCSO games are drawn today?",
         "Swertres and EZ2 run every day. The 9:00 PM games rotate by weekday: the table on this page "
         "shows each game's draw days and its next scheduled draw date."),
        ("Is there a PCSO draw on Sunday?",
         "Yes. Swertres and EZ2 run daily, and Ultra Lotto 6/58 and Super Lotto 6/49 are drawn on "
         "Sunday at 9:00 PM."),
        ("Where do I see the results after the draw?",
         "Each game result page linked in the table is updated after PCSO releases the result, and "
         "the history pages list every past draw in the archive."),
    ]
    body = "".join([
        _head(
            "PCSO Lotto Schedule: Draw Days and Times",
            "The full PCSO lotto schedule in one table: draw days and draw times (Philippine time) "
            "for Swertres, EZ2, 6/58, 6/55, 6/49, 6/45, 6/42, 6D and 4D, with the next scheduled "
            "draw for each game.",
        ),
        _top(ctx),
        _section("<h2>PCSO draw schedule by game</h2>" + table_html +
                 '<p class="muted">Swertres and EZ2 are the only games drawn three times a day. '
                 "Every other game runs once, at 9:00 PM, on three scheduled days a week. "
                 "Next-draw dates are computed from the regular weekly schedule; PCSO can move a "
                 "draw for holidays or special draws, and the result pages show what was actually "
                 "released.</p>"),
        _section(
            "<h2>Tools and history</h2>"
            '<div class="chips">'
            '<a class="chip" href="/ez2-result-history/">EZ2 result history</a>'
            '<a class="chip" href="/swertres-result-history/">Swertres result history</a>'
            '<a class="chip" href="/lotto-statistics/">Lotto statistics</a>'
            '<a class="chip" href="/hot-cold-numbers/">Hot and cold numbers</a>'
            '<a class="chip" href="/lotto-ticket-checker/">Ticket checker</a>'
            '<a class="chip" href="/jackpot/">Jackpot history</a>'
            '<a class="chip" href="/winners/">Jackpot winners</a>'
            "</div>", tint=True),
        _faq(ctx, faq_pairs),
    ])
    _write(
        ctx,
        "/pcso-lotto-schedule/",
        "PCSO Lotto Schedule: Draw Days and Times (PHT)",
        "PCSO lotto schedule for all 9 games: Swertres and EZ2 at 2PM, 5PM and 9PM daily, plus "
        "6/58, 6/55, 6/49, 6/45, 6/42, 6D and 4D draw days at 9PM PHT.",
        body,
        schemas=[ctx["faq_schema"](faq_pairs)],
    )


def build_all(ctx):
    build_winners(ctx)
    build_jackpot(ctx)
    build_stats(ctx)
    build_hotcold(ctx)
    build_checker(ctx)
    build_schedule(ctx)
    return len(HUB_LINKS)
