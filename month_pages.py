"""Per-game monthly archives for luminavale.com: /<base>-result/YYYY/MM/.

The result pages under /<base>-result/ answer "what did the last draw do", and
/result/YYYY/MM/ mixes every game into one board. The per-game month page is
the layer in between: it answers "what did Swertres draw in October" long after
the month is gone, and it is the only archive level that keeps a single game's
whole month on one page.

Everything here is derived from data/draws.csv alone:

  * a page exists only for a game/month pair with at least one published draw,
    so a month with no draw never produces an empty page and no figure is ever
    borrowed from another game or another month;
  * the month list is recomputed from the data on every build, so a new month
    (including a rollover into December) shows up on its own the first time a
    draw of that month lands in the data;
  * draw counts, busiest/quietest draw, jackpot range and number frequency are
    all computed from that game's rows for that month.

The module is called from build.py and receives the build module's globals as
`ctx` so it can use the shared shell, table and formatting helpers without a
circular import.
"""

from __future__ import annotations

from collections import Counter

MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def month_label(year: int, month: int) -> str:
    return "{} {}".format(MONTHS[month - 1], year)


def game_month_path(g, year: int, month: int) -> str:
    return "/{}-result/{}/{:02d}/".format(g["base"], year, month)


def months_for(rows):
    """Sorted list of (year, month) that actually hold draws. No guesses."""
    return sorted({(r["date"].year, r["date"].month) for r in rows})


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rsplit(" ", 1)[0] + "..."


def _plural(n: int, word: str) -> str:
    return "{} {}{}".format(n, word, "" if n == 1 else "s")


def _family(name: str) -> str:
    """'Ultra Lotto 6/58' -> 'Ultra Lotto', '6D Lotto' -> '6D Lotto'."""
    parts = [p for p in name.split() if "/" not in p]
    return " ".join(parts) or name


# Games with jackpot-winner story pages (/{n}-winner-{date}-{key}/, built by
# build_winner_pages in build.py). Only these games get a winner link on the
# month board; digit games have winner counts but no winner pages.
WINNER_PAGE_GAMES = ("6-58", "6-55", "6-49", "6-45", "6-42")


def winner_path(g, r):
    """Winner-story URL for a draw row, or None when no such page exists.

    Mirrors the path build_winner_pages() writes, so the link always resolves:
    a row gets a link exactly when its draw produced a jackpot winner in one
    of the five lotto games.
    """
    n = r.get("winners")
    if not n or g["key"] not in WINNER_PAGE_GAMES:
        return None
    return "/{}-winner-{}-{}/".format(n, r["date"].isoformat(), g["key"])


def page_title(g, label: str) -> str:
    key = g["key"]
    if key == "swertres":
        raw = "Swertres Results {}: 3D Lotto Draws".format(label)
    elif key == "ez2":
        raw = "EZ2 Results {}: 2D Lotto Draws".format(label)
    elif g["kind"] == "lotto":
        raw = "{} Lotto Results {}: {} Draws".format(g["short"], label, _family(g["name"]))
    else:
        raw = "{} Results {}: Monthly Draws".format(g["short"], label)
    return _clip(raw, 60)


def page_description(g, label: str, draws: int) -> str:
    if g["kind"] == "digit":
        raw = (
            "All {n} {name} draws in {label}: winning numbers for every draw with prize and "
            "winner count, each linked to its full result page, in Philippine time."
        )
    else:
        raw = (
            "All {n} {name} draws in {label}: winning numbers, jackpot and winner count for "
            "every draw, each linked to its PCSO result date, in Philippine time."
        )
    return _clip(raw.format(n=draws, name=g["name"], label=label), 158)


# ---------------------------------------------------------------------------
# Shared "results by month" block (used on the game result page and on every
# month page, so the archive is reachable from both directions)
# ---------------------------------------------------------------------------


def archive_section(ctx, g, months, heading_level: str = "h2") -> str:
    """The month index for one game, grouped by year, linked top to bottom."""
    esc = ctx["esc"]
    if not months:
        return ""

    counts = {}
    for y, m in months:
        rows = [
            r
            for r in ctx["BY_GAME"].get(g["key"], [])
            if r["date"].year == y and r["date"].month == m
        ]
        counts[(y, m)] = len(rows)

    years = sorted({y for y, _ in months}, reverse=True)
    jump = "".join(
        '<a class="chip" href="#y{}">{}</a>'.format(y, y) for y in years
    )
    blocks = []
    for y in years:
        rows_html = "".join(
            '<div class="archive-month"><h3><a href="{}">{}</a>'
            '<span class="muted"> &middot; {}</span></h3></div>'.format(
                game_month_path(g, yy, mm),
                esc(month_label(yy, mm)),
                _plural(counts[(yy, mm)], "draw"),
            )
            for yy, mm in months
            if yy == y
        )
        blocks.append(
            '<div class="archive-year"><h2 id="y{}">{}<span class="muted"> &middot; {}</span></h2>{}</div>'.format(
                y, y, _plural(len([1 for yy, _ in months if yy == y]), "month"), rows_html
            )
        )

    return (
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>{} results by month</h2>\n"
        '    <p class="section-sub">Pick a month to open every {} draw it holds, with winning '
        "numbers, prize and winner count for each draw.</p>\n"
        '    <div class="chips">{}</div>\n'
        "    {}\n"
        "  </div>\n</section>"
    ).format(esc(g["short"]), esc(g["short"]), jump, "".join(blocks))


# ---------------------------------------------------------------------------
# One month page
# ---------------------------------------------------------------------------


def build_game_month(ctx, g, year: int, month: int, months) -> bool:
    esc = ctx["esc"]
    table = ctx["table"]
    balls = ctx["balls"]
    peso = ctx["peso"]
    peso_plain = ctx["peso_plain"]
    short_date = ctx["short_date"]
    fmt_time = ctx["fmt_time"]
    date_href = ctx["date_href"]
    breadcrumb_schema = ctx["breadcrumb_schema"]
    source_note = ctx["source_note"]
    shell = ctx["shell"]
    write_page = ctx["write_page"]

    rows = [
        r
        for r in ctx["BY_GAME"].get(g["key"], [])
        if r["date"].year == year and r["date"].month == month
    ]
    if not rows:
        # Red line: never build a month page without a real draw behind it.
        return False

    rows.sort(key=lambda r: (r["date"], r["time"]), reverse=True)
    n = len(rows)
    days = sorted({r["date"] for r in rows})
    first, last = days[0], days[-1]
    label = month_label(year, month)
    path = game_month_path(g, year, month)
    is_digit = g["kind"] == "digit"

    winners = [r for r in rows if r.get("winners") is not None]
    # `rows` is newest-first for display, so max()/min() used to resolve ties to
    # the latest draw. The live boards use the earliest draw of the month when
    # two draws share the same winner count, so resolve on a chronological copy.
    winners_chrono = sorted(winners, key=lambda r: (r["date"], r["time"]))
    busiest = max(winners_chrono, key=lambda r: r["winners"]) if winners_chrono else None
    quietest = min(winners_chrono, key=lambda r: r["winners"]) if winners_chrono else None
    jacks = [r["jackpot"] for r in rows if r.get("jackpot") is not None]

    # ---- at a glance -----------------------------------------------------
    facts = [("Draws in the month", "{:,}".format(n)), ("Draw days", str(len(days)))]
    if is_digit:
        common = Counter(round(r["jackpot"]) for r in rows if r.get("jackpot") is not None).most_common(1)
        if common:
            facts.append(("Slot prize", "{:,} per P10 play".format(common[0][0])))
    elif jacks:
        facts.append(
            ("Jackpot range", "{} to {}".format(peso(min(jacks)), peso(max(jacks))))
        )
        # Same tie rule: earliest draw wins, as on the live pages.
        biggest = max(
            sorted(rows, key=lambda r: (r["date"], r["time"])), key=lambda r: r["jackpot"] or 0
        )
        facts.append(
            (
                "Biggest jackpot",
                "{} &middot; {}".format(short_date(biggest["date"]), peso(biggest["jackpot"])),
            )
        )
        hit = sum(1 for r in rows if (r.get("winners") or 0) > 0)
        facts.append(("Draws with a jackpot winner", "{} of {}".format(hit, n)))
    if busiest is not None:
        facts.append(
            (
                "Busiest draw",
                "{} {} &middot; {} winners".format(
                    short_date(busiest["date"]), fmt_time(busiest["time"]), "{:,}".format(busiest["winners"])
                ),
            )
        )
    if quietest is not None:
        facts.append(
            (
                "Quietest draw",
                "{} {} &middot; {} winners".format(
                    short_date(quietest["date"]), fmt_time(quietest["time"]), "{:,}".format(quietest["winners"])
                ),
            )
        )
    fact_html = "".join(
        "<li><span>{}</span><span>{}</span></li>".format(esc(k), v) for k, v in facts
    )

    # ---- draw schedule + month jump --------------------------------------
    times = [fmt_time(t) for t in g["times"]]
    if is_digit:
        if len(times) > 1:
            schedule_text = "{} a day, {} PHT".format(
                _word_num(len(times)), _join_words(times)
            )
        else:
            schedule_text = "{} PHT".format(times[0])
    else:
        schedule_text = "every {} at {} PHT".format(esc(ctx["draw_days_text"](g)), times[0])
    idx = months.index((year, month))
    jumps = ""
    if idx > 0:
        py, pm = months[idx - 1]
        jumps += '<a class="btn btn--ghost" href="{}">&larr; {}</a>'.format(
            game_month_path(g, py, pm), esc(month_label(py, pm))
        )
    if idx + 1 < len(months):
        ny, nm = months[idx + 1]
        jumps += '<a class="btn btn--ghost" href="{}">{} &rarr;</a>'.format(
            game_month_path(g, ny, nm), esc(month_label(ny, nm))
        )

    # ---- the table -------------------------------------------------------
    prize_head = "Prize per P10 play" if is_digit else "Jackpot"
    body_rows = []
    for r in rows:
        prize_cell = peso(r["jackpot"]) if r.get("jackpot") is not None else "n/a"
        if r.get("winners") is not None:
            winners_cell = "{:,}".format(r["winners"])
            wpath = winner_path(g, r)
            if wpath is not None:
                winners_cell = '<a href="{}">{}</a>'.format(wpath, winners_cell)
        else:
            winners_cell = "n/a"
        body_rows.append(
            (
                '<a href="{}">{}</a>'.format(date_href(r["date"]), short_date(r["date"])),
                esc(fmt_time(r["time"])),
                balls(r["numbers"], gold=(g["kind"] == "lotto"), small=True),
                prize_cell,
                winners_cell,
            )
        )
    table_html = table(
        ["Draw date", "Draw time", "Winning numbers", prize_head, "Winners"],
        body_rows,
        caption="Every {} draw in {}: {} on {}".format(
            g["short"], label, _plural(n, "draw"), _plural(len(days), "draw day")
        ),
    )

    # ---- number frequency (computed, never guessed) ----------------------
    counter = Counter()
    for r in rows:
        for num in r["numbers"]:
            counter[num] += 1
    total_picks = sum(counter.values())
    top = sorted(counter.items(), key=lambda kv: (-kv[1], int(kv[0])))[:6]
    odd = sum(c for num, c in counter.items() if int(num) % 2 == 1)
    odd_pct = round(100.0 * odd / total_picks) if total_picks else 0
    freq_rows = [
        (
            '<span class="balls"><span class="ball ball--small">{}</span></span>'.format(esc(num)),
            "{:,}".format(count),
            "{:.0f}%".format(100.0 * count / n) if n else "n/a",
        )
        for num, count in top
    ]
    freq_html = table(
        ["Number", "Times drawn", "Share of draws"],
        freq_rows,
        caption="Most frequent {} numbers in {}".format(g["short"], label),
    )

    # ---- reading the board ----------------------------------------------
    if is_digit:
        if len(times) > 1:
            slot_sentence = (
                "{} settles {} every day, so each draw date in the table holds its own {} result.".format(
                    esc(g["short"]), _word_num(len(times)), _join_words(times)
                )
            )
        else:
            slot_sentence = "{} settles once a day, so each draw date carries a single result.".format(esc(g["short"]))
    else:
        slot_sentence = (
            "{} draws only on {}, so the month holds {} rather than a full calendar of results.".format(
                esc(g["short"]), esc(ctx["draw_days_text"](g)), _plural(n, "draw")
            )
        )

    opening = (
        "{} carried {} across {}, opening on {} and closing with the {} draw on {}.".format(
            esc(label),
            _plural(n, "{} draw".format(g["name"])),
            _plural(len(days), "draw day"),
            short_date(first),
            esc(fmt_time(rows[0]["time"])),
            short_date(last),
        )
    )

    if top:
        number_sentence = (
            "Across the month the numbers drawn most often were {} ({}), {} ({}) and {} ({}), "
            "while {} closed the group with {}. Odd numbers accounted for {:.0f}% of the {:,} digits and numbers drawn here.".format(
                esc(top[0][0]),
                _plural(top[0][1], "time"),
                esc(top[1][0]),
                _plural(top[1][1], "time"),
                esc(top[2][0]),
                _plural(top[2][1], "time"),
                esc(top[-1][0]),
                _plural(top[-1][1], "time"),
                odd_pct,
                total_picks,
            )
        )
    else:
        number_sentence = ""

    if is_digit:
        prize_note = ""
        if jacks:
            prize_note = (
                "The rate is fixed at {} per P10 play, so this board has no rollover and no shared pool to track.".format(
                    peso_plain(Counter(round(j) for j in jacks).most_common(1)[0][0])
                )
            )
        winners_note = ""
        if busiest is not None and quietest is not None:
            winners_note = (
                "Winner counts are where the month moves: the largest single payout came on {} at {} with {}, "
                "while {} at {} paid out on {}.".format(
                    short_date(busiest["date"]),
                    esc(fmt_time(busiest["time"])),
                    _plural(busiest["winners"], "winning ticket"),
                    short_date(quietest["date"]),
                    esc(fmt_time(quietest["time"])),
                    _plural(quietest["winners"], "winner"),
                )
            )
        payout_paragraph = " ".join(p for p in (prize_note, winners_note) if p)
    else:
        if jacks:
            hit = sum(1 for r in rows if (r.get("winners") or 0) > 0)
            payout_paragraph = (
                "The jackpot moved between {} and {} across the month, and {} produced a jackpot winner. "
                "The biggest announced prize was {} on {}.".format(
                    peso(min(jacks)),
                    peso(max(jacks)),
                    "{} {}".format(hit, "draw" if hit == 1 else "draws") if hit else "no draw",
                    peso(max(jacks)),
                    short_date(max(rows, key=lambda r: r["jackpot"] or 0)["date"]),
                )
            )
        else:
            payout_paragraph = ""

    closing = (
        "Numbers are listed in the order PCSO released them, including a leading zero where the draw had one. "
        "Figures on this page come from the published PCSO results for {} and are republished for reference only. "
        "Always confirm against the official PCSO release before claiming a prize.".format(esc(label))
    )

    prose = "".join(
        "<p>{}</p>".format(p)
        for p in (opening + " " + slot_sentence, number_sentence, payout_paragraph, closing)
        if p
    )

    # ---- body ------------------------------------------------------------
    body = (
        '<section class="page-head">\n  <div class="wrap">\n'
        "    <h1>{} Results: {}</h1>\n"
        '    <p class="lede">Every {} draw released in {}: {} on {}, with winning numbers, prize '
        "and winner count. Philippine time.</p>\n"
        "    {}\n"
        '    <div class="actions"><a class="btn btn--ghost" href="/{}-result/">{} latest result</a>'
        '<a class="btn btn--ghost" href="/result/{}/{:02d}/">All games in {}</a></div>\n'
        "  </div>\n</section>\n\n"
        '<section class="section">\n  <div class="wrap two-col">\n    <div>\n'
        "      <h2>{} at a glance</h2>\n"
        '      <ul class="fact-list">{}</ul>\n'
        '      <p class="muted">Figures on this page come from the published PCSO draw results for {}. '
        "Each row links to the full result page for that draw date.</p>\n"
        "    </div>\n"
        '    <aside class="side">\n'
        '      <div class="side-box"><h3>Draw schedule</h3><ul class="schedule-list">'
        "<li><span>{}</span><span>{}</span></li></ul></div>\n"
        '      <div class="side-box"><h3>Jump to a month</h3><div class="chips">{}</div></div>\n'
        "    </aside>\n"
        "  </div>\n</section>\n\n"
        '<section class="section section--tint">\n  <div class="wrap">\n'
        "    <h2>All {} results for {}</h2>\n"
        '    <p class="section-sub">Newest first. The draw date on each row opens that day&rsquo;s board '
        "with all nine PCSO games.</p>\n"
        "    {}\n"
        "  </div>\n</section>\n\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>How the {} numbers fell</h2>\n"
        "    {}\n"
        "  </div>\n</section>\n\n"
        '<section class="section">\n  <div class="wrap">\n'
        "    <h2>Reading the {} board</h2>\n"
        '    <div class="prose">{}</div>\n'
        '    <div class="chips"><a class="chip" href="/{}-result/">{} result today</a>'
        '<a class="chip" href="/result/{}/{:02d}/">{}, all games</a>'
        '<a class="chip" href="/pcso-lotto-results-by-date/">Results by date</a></div>\n'
        "  </div>\n</section>\n\n"
        "{}"
    ).format(
        esc(g["short"]),
        esc(label),
        esc(g["short"]),
        esc(label),
        _plural(n, "result"),
        _plural(len(days), "draw day"),
        ctx["updated_line"](rows[0]["stamp"]),
        g["base"],
        esc(g["short"]),
        year,
        month,
        esc(label),
        esc(label),
        fact_html,
        esc(label),
        esc(g["short"]),
        schedule_text,
        jumps,
        esc(g["short"]),
        esc(label),
        table_html,
        esc(g["short"]),
        freq_html,
        esc(label),
        prose,
        g["base"],
        esc(g["short"]),
        year,
        month,
        esc(label),
        archive_section(ctx, g, months),
    )

    crumbs = [
        ("Home", "/"),
        ("{} result".format(g["short"]), "/{}-result/".format(g["base"])),
        (label, path),
    ]
    lastmod = last.isoformat()
    write_page(
        path,
        shell(
            path,
            page_title(g, label),
            page_description(g, label, n),
            body,
            schemas=[breadcrumb_schema(crumbs)],
            crumbs=crumbs,
            dates=ctx["dates_for"](rows),
        ),
        lastmod,
        "0.5",
    )
    return True


# ---------------------------------------------------------------------------
# Helpers used by the copy above
# ---------------------------------------------------------------------------


def _join_times(times):
    if len(times) == 1:
        return times[0]
    return ", ".join(times[:-1]) + " and " + times[-1]


def _join_words(items):
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _word_num(n: int) -> str:
    return {1: "once", 2: "twice", 3: "three times", 4: "four times"}.get(n, "{} times".format(n))


# ---------------------------------------------------------------------------
# Entry point used by build.py
# ---------------------------------------------------------------------------


def build_all(ctx) -> int:
    """Build every game/month page. Returns the number of pages written."""
    written = 0
    for g in ctx["C"].GAMES:
        rows = ctx["BY_GAME"].get(g["key"], [])
        months = months_for(rows)
        for year, month in months:
            if build_game_month(ctx, g, year, month, months):
                written += 1
    return written
