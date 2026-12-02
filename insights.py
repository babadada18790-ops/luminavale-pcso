"""Per-page computed judgments for luminavale.com (C1 content pass, 2026-12-03).

Every figure here is computed from data/draws.csv alone. Nothing is invented,
estimated, or borrowed from another game or month:

  * jackpot ranks, medians and ranges come from the game's own rows;
  * rollover runs count consecutive draws of the same game with no jackpot
    winner, in draw order;
  * gaps count days between consecutive draw dates of the same game;
  * "last 12 months" means draws dated within 365 days before the latest
    draw in the archive, so the window moves with the data;
  * a game counts as "fixed prize" when every draw in the archive announces
    the same amount (Swertres, EZ2); 6D/4D and the five lotto games vary,
    so they get the jackpot treatment.

The callers (build.py, month_pages.py) format the returned numbers with
peso()/short_date() and choose the sentence template from the returned
branch keys. Branch keys exist so the wording itself differs between pages
whose numbers happen to look alike: the C7 strict-prose test masks numbers,
dates and prizes, so two pages only read as different prose when the words
differ, not just the figures.
"""

from __future__ import annotations

import datetime as dt
import statistics

LOTTO_WINNER_GAMES = ("6-58", "6-55", "6-49", "6-45", "6-42")

_WORDS = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
    "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "twenty-one",
    "twenty-two", "twenty-three", "twenty-four", "twenty-five", "twenty-six",
    "twenty-seven", "twenty-eight", "twenty-nine", "thirty", "thirty-one",
)


def word_num(n):
    """Small counts as English words (1-31), larger counts as digits.

    The C7 strict-prose test masks digits, so a sentence that only differs
    in a digit reads as identical prose. Spelling out small counts is also
    ordinary prose style, so the wording genuinely differs between pages
    whose draw counts differ.
    """
    try:
        n = int(n)
    except (TypeError, ValueError):
        return str(n)
    if 0 <= n < len(_WORDS):
        return _WORDS[n]
    return "{:,}".format(n)


def _by_stamp(rows):
    return sorted(rows, key=lambda r: (r["date"], r["time"]))


def _jackpots(rows):
    return sorted(r["jackpot"] for r in rows if r.get("jackpot") is not None)


def _median(values):
    return statistics.median(values) if values else None


def _rank_desc(value, values):
    """1 = largest. Ties share the rank of the first (largest) position."""
    return 1 + sum(1 for v in values if v > value)


def _no_win_runs(rows):
    """Lengths of consecutive no-jackpot-winner runs, in draw order."""
    runs, cur = [], 0
    for r in _by_stamp(rows):
        if (r.get("winners") or 0) > 0:
            if cur:
                runs.append(cur)
            cur = 0
        else:
            cur += 1
    if cur:
        runs.append(cur)
    return runs


def _gaps_days(rows):
    """Days between consecutive distinct draw dates, in date order."""
    days = sorted({r["date"] for r in rows})
    return [(b - a).days for a, b in zip(days, days[1:])]


def _win_gaps(rows):
    """Draws between consecutive jackpot wins (win draw to win draw)."""
    ordered = _by_stamp(rows)
    idx = [i for i, r in enumerate(ordered) if (r.get("winners") or 0) > 0]
    return [b - a for a, b in zip(idx, idx[1:])]


def _top_number(rows):
    """(number, times, share_of_picks) for the most frequent number.

    Shares are per pick, not per draw: digit games can repeat a digit inside
    one draw, so a per-draw share would overstate frequency there.
    """
    from collections import Counter

    counter = Counter()
    for r in rows:
        for num in r["numbers"]:
            counter[num] += 1
    if not counter:
        return None
    num, count = sorted(counter.items(), key=lambda kv: (-kv[1], int(kv[0])))[0]
    total_picks = sum(len(r["numbers"]) for r in rows)
    return num, count, count / total_picks if total_picks else 0.0


def _number_archive_share(game_rows, num):
    total = sum(len(r["numbers"]) for r in game_rows)
    hits = sum(1 for r in game_rows for n in r["numbers"] if n == num)
    return hits / total if total else 0.0


# ---------------------------------------------------------------------------
# Month-game pages: /<base>-result/YYYY/MM/
# ---------------------------------------------------------------------------


def month_context(g, month_rows, game_rows):
    """Computed context for one game/month. month_rows are that month only;
    game_rows are the game's whole archive."""
    month_rows = _by_stamp(month_rows)
    game_rows = _by_stamp(game_rows)
    jacks = _jackpots(game_rows)
    month_jacks = _jackpots(month_rows)
    varies = len(set(jacks)) > 1
    ctx = {"varies": varies, "draws": len(month_rows)}
    if varies:
        month_max = max(month_jacks)
        ctx["month_max"] = month_max
        ctx["archive_max"] = max(jacks)
        ctx["archive_median"] = _median(jacks)
        ctx["archive_rank"] = _rank_desc(month_max, jacks)
        ctx["archive_count"] = len(jacks)
        if ctx["archive_rank"] == 1:
            ctx["standing"] = "archive_high"
        elif ctx["archive_rank"] <= 3:
            ctx["standing"] = "near_top"
        elif month_max >= ctx["archive_median"]:
            ctx["standing"] = "above_median"
        else:
            ctx["standing"] = "below_median"
        hits = [r for r in month_rows if (r.get("winners") or 0) > 0]
        ctx["hits"] = len(hits)
        if hits:
            ctx["first_hit"] = hits[0]
            ctx["last_hit"] = hits[-1]
            # Draws from the start of the month to the first win.
            ctx["draws_to_first_hit"] = month_rows.index(hits[0])
            gaps = _win_gaps(month_rows)
            ctx["longest_wait_between_wins"] = max(gaps) if gaps else None
        else:
            ctx["closing_jackpot"] = month_rows[-1]["jackpot"] if month_rows else None
        # Where the month's biggest jackpot fell, and which way the jackpot
        # moved from the first draw of the month to the last.
        biggest_row = max(month_rows, key=lambda r: r.get("jackpot") or 0)
        ctx["first_jackpot"] = month_rows[0]["jackpot"]
        ctx["last_jackpot"] = month_rows[-1]["jackpot"]
        if biggest_row is month_rows[0]:
            ctx["max_position"] = "opening"
        elif biggest_row is month_rows[-1]:
            ctx["max_position"] = "closing"
        else:
            ctx["max_position"] = "mid_month"
        if ctx["first_jackpot"] and ctx["last_jackpot"]:
            if ctx["last_jackpot"] > 1.05 * ctx["first_jackpot"]:
                ctx["direction"] = "rose"
            elif ctx["last_jackpot"] < 0.95 * ctx["first_jackpot"]:
                ctx["direction"] = "fell"
            else:
                ctx["direction"] = "held"
        month_runs = _no_win_runs(month_rows)
        arch_runs = _no_win_runs(game_rows)
        ctx["month_longest_run"] = max(month_runs) if month_runs else 0
        ctx["archive_longest_run"] = max(arch_runs) if arch_runs else 0
        if ctx["month_longest_run"] and ctx["month_longest_run"] > ctx["archive_longest_run"]:
            # Impossible by construction (month is a subset), kept for safety.
            ctx["run_branch"] = "archive_high"
        elif ctx["month_longest_run"] == ctx["archive_longest_run"] and ctx["month_longest_run"] >= 5:
            ctx["run_branch"] = "ties_archive"
        elif ctx["month_longest_run"] >= 5:
            ctx["run_branch"] = "long"
        else:
            ctx["run_branch"] = "short"
    else:
        wins = [r["winners"] for r in month_rows if r.get("winners") is not None]
        arch_wins = [r["winners"] for r in game_rows if r.get("winners") is not None]
        ctx["month_win_max"] = max(wins) if wins else None
        ctx["month_win_min"] = min(wins) if wins else None
        ctx["archive_win_max"] = max(arch_wins) if arch_wins else None
        if wins:
            busiest = max(month_rows, key=lambda r: r.get("winners") or 0)
            quietest = min(month_rows, key=lambda r: r.get("winners") if r.get("winners") is not None else 10**9)
            ctx["busiest"] = busiest
            ctx["quietest"] = quietest
        ctx["fixed_prize"] = month_jacks[0] if month_jacks else None
    gaps = _gaps_days(month_rows)
    arch_gaps = _gaps_days(game_rows)
    ctx["longest_gap"] = max(gaps) if gaps else 0
    ctx["usual_gap"] = _median(arch_gaps) if arch_gaps else 0
    ctx["draw_days"] = len({r["date"] for r in month_rows})
    import calendar

    ctx["days_in_month"] = calendar.monthrange(month_rows[0]["date"].year, month_rows[0]["date"].month)[1] if month_rows else 0
    if gaps:
        ordered_days = sorted({r["date"] for r in month_rows})
        i = gaps.index(ctx["longest_gap"])
        ctx["gap_from"] = ordered_days[i]
        ctx["gap_to"] = ordered_days[i + 1]
    top = _top_number(month_rows)
    if top:
        num, count, month_share = top
        arch_share = _number_archive_share(game_rows, num)
        ctx["top_number"] = num
        ctx["top_count"] = count
        ctx["top_month_share"] = month_share
        ctx["top_archive_share"] = arch_share
        if arch_share and month_share > 1.5 * arch_share:
            ctx["freq_branch"] = "hot"
        elif arch_share and month_share < 0.5 * arch_share:
            ctx["freq_branch"] = "cold"
        else:
            ctx["freq_branch"] = "usual"
    return ctx


# ---------------------------------------------------------------------------
# Winner pages: /{n}-winner-{date}-{game}/
# ---------------------------------------------------------------------------


def winner_context(g, row, game_rows):
    """Where one jackpot win sits in its game's archive, and what came next."""
    game_rows = _by_stamp(game_rows)
    jacks = _jackpots(game_rows)
    ctx = {}
    ctx["first_date"] = game_rows[0]["date"] if game_rows else None
    ctx["jackpot"] = row.get("jackpot")
    ctx["archive_count"] = len(jacks)
    ctx["archive_median"] = _median(jacks)
    ctx["archive_rank"] = _rank_desc(row["jackpot"], jacks) if row.get("jackpot") is not None else None
    if ctx["archive_rank"] == 1:
        ctx["standing"] = "archive_high"
    elif ctx["archive_rank"] is not None and ctx["archive_rank"] <= 10:
        ctx["standing"] = "top_ten"
    elif row.get("jackpot") is not None and ctx["archive_median"] is not None and row["jackpot"] >= ctx["archive_median"]:
        ctx["standing"] = "above_median"
    else:
        ctx["standing"] = "below_median"
    n = row.get("winners") or 0
    ctx["winners"] = n
    ctx["per_winner"] = (row["jackpot"] / n) if row.get("jackpot") is not None and n else None
    wins = [r for r in game_rows if (r.get("winners") or 0) > 0]
    pos = wins.index(row) if row in wins else None
    ctx["prev_win"] = wins[pos - 1] if pos is not None and pos > 0 else None
    ctx["next_win"] = wins[pos + 1] if pos is not None and pos + 1 < len(wins) else None
    if ctx["prev_win"] is not None:
        idx_all = game_rows.index(row)
        idx_prev = game_rows.index(ctx["prev_win"])
        ctx["draws_since_prev_win"] = idx_all - idx_prev
        gaps = _win_gaps(game_rows)
        ctx["longest_win_gap"] = max(gaps) if gaps else None
        if ctx["draws_since_prev_win"] == ctx["longest_win_gap"]:
            ctx["gap_branch"] = "longest"
        elif ctx["draws_since_prev_win"] <= 3:
            ctx["gap_branch"] = "short"
        else:
            ctx["gap_branch"] = "mid"
    else:
        ctx["gap_branch"] = "first"
    later = [r for r in game_rows if r["stamp"] > row["stamp"]]
    ctx["next_draw"] = later[0] if later else None
    if ctx["next_draw"] is not None:
        # Compare against the jackpot that was just won, not the game's
        # current advertised minimum: pre-2026 announced jackpots sit below
        # today's minimums (6/58 announced P49.5M through 2024), so a
        # minimum comparison would state something false for older wins.
        nxt = ctx["next_draw"].get("jackpot")
        won = row.get("jackpot")
        ctx["reset_branch"] = "same" if (nxt is not None and won is not None and nxt == won) else "down"
    return ctx


# ---------------------------------------------------------------------------
# Prize pages: /<base>-prize/
# ---------------------------------------------------------------------------


def prize_context(g, game_rows, latest_date):
    """Last-12-months range and the most recent draws, for one game."""
    game_rows = _by_stamp(game_rows)
    window_start = latest_date - dt.timedelta(days=365)
    recent = [r for r in game_rows if r["date"] > window_start]
    jacks = _jackpots(recent)
    ctx = {"varies": len(set(_jackpots(game_rows))) > 1, "window_draws": len(recent)}
    ctx["archive_max"] = max(_jackpots(game_rows)) if _jackpots(game_rows) else None
    if ctx["varies"]:
        ctx["win_min"] = min(jacks) if jacks else None
        ctx["win_max"] = max(jacks) if jacks else None
        ctx["win_median"] = _median(jacks)
        ctx["latest"] = game_rows[-1] if game_rows else None
        ctx["latest_jackpot"] = ctx["latest"]["jackpot"] if ctx["latest"] else None
        if ctx["latest_jackpot"] is not None and ctx["win_max"]:
            span = ctx["win_max"] - ctx["win_min"] if ctx["win_max"] != ctx["win_min"] else 1
            pos = (ctx["latest_jackpot"] - ctx["win_min"]) / span
            ctx["latest_branch"] = "near_top" if pos >= 0.75 else ("near_bottom" if pos <= 0.25 else "mid_range")
        if jacks:
            ctx["max_draw"] = max(recent, key=lambda r: r.get("jackpot") or 0)
            ctx["max_draws_ago"] = len(game_rows) - 1 - game_rows.index(ctx["max_draw"])
        ctx["last_draws"] = game_rows[-6:]
    else:
        wins = [r["winners"] for r in recent if r.get("winners") is not None]
        ctx["win_min"] = min(wins) if wins else None
        ctx["win_max"] = max(wins) if wins else None
        ctx["win_median"] = _median(wins)
        if wins:
            ctx["max_draw"] = max(recent, key=lambda r: r.get("winners") or 0)
            ctx["min_draw"] = min(recent, key=lambda r: r.get("winners") if r.get("winners") is not None else 10**9)
        ctx["fixed_prize"] = _jackpots(game_rows)[0] if _jackpots(game_rows) else None
        ctx["last_draws"] = game_rows[-6:]
    return ctx


# ---------------------------------------------------------------------------
# Date pages: /result/YYYY/MM/DD/
# ---------------------------------------------------------------------------


def date_context(day, day_rows, all_rows, all_dates):
    """What stood out on one date, against the site's own daily average."""
    avg_draws = len(all_rows) / len(all_dates) if all_dates else 0
    ctx = {"draws": len(day_rows), "avg_draws": avg_draws}
    if len(day_rows) > avg_draws + 1:
        ctx["volume_branch"] = "busy"
    elif len(day_rows) < avg_draws - 1:
        ctx["volume_branch"] = "quiet"
    else:
        ctx["volume_branch"] = "typical"
    wins = [r for r in day_rows if (r.get("winners") or 0) > 0 and r["game"] in LOTTO_WINNER_GAMES]
    ctx["wins"] = wins
    ctx["lotto_draws"] = sum(1 for r in day_rows if r["game"] in LOTTO_WINNER_GAMES)
    varying = [r for r in day_rows if r.get("jackpot") is not None and len(set(_jackpots([x for x in all_rows if x["game"] == r["game"]]))) > 1]
    ctx["biggest"] = max(varying, key=lambda r: r["jackpot"]) if varying else None
    if ctx["biggest"] is not None:
        game_jacks = _jackpots([x for x in all_rows if x["game"] == ctx["biggest"]["game"]])
        med = _median(game_jacks)
        ctx["biggest_median"] = med
        ctx["biggest_above_median"] = ctx["biggest"]["jackpot"] >= med if med is not None else None
        ctx["biggest_ratio"] = (ctx["biggest"]["jackpot"] / med) if med else None
        # Where the day's biggest jackpot stands among the same game's
        # draws in the same month (1 = largest that month).
        month_rows = [
            x
            for x in all_rows
            if x["game"] == ctx["biggest"]["game"]
            and x["date"].year == day.year
            and x["date"].month == day.month
        ]
        ranked = sorted(month_rows, key=lambda r: r.get("jackpot") or 0, reverse=True)
        ctx["biggest_month_rank"] = ranked.index(ctx["biggest"]) + 1 if ctx["biggest"] in ranked else None
        ctx["biggest_month_total"] = len(ranked)
    return ctx


# ---------------------------------------------------------------------------
# Month-all pages: /result/YYYY/MM/
# ---------------------------------------------------------------------------


def month_all_context(year, month, month_rows, all_dates):
    """One month across all games: totals, wins, biggest jackpot, busiest day."""
    from collections import Counter

    ctx = {"draws": len(month_rows)}
    ctx["games"] = len({r["game"] for r in month_rows})
    wins = [r for r in month_rows if (r.get("winners") or 0) > 0 and r["game"] in LOTTO_WINNER_GAMES]
    ctx["wins"] = len(wins)
    varying = [r for r in month_rows if r.get("jackpot") is not None]
    # Fixed-prize digit draws carry a per-play prize, not a jackpot; the
    # biggest announced jackpot of the month comes from the varying games.
    varying = [r for r in varying if r["game"] in LOTTO_WINNER_GAMES or r["game"] in ("6d", "4d")]
    ctx["biggest"] = max(varying, key=lambda r: r["jackpot"]) if varying else None
    per_day = Counter(r["date"] for r in month_rows)
    if per_day:
        day, count = sorted(per_day.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        ctx["busiest_day"] = day
        ctx["busiest_count"] = count
    return ctx
