# Luminavale — PCSO lotto results (static site)

An English-language PCSO results board for the Philippine market: Swertres (3D), EZ2 (2D),
Ultra Lotto 6/58, Grand Lotto 6/55, Super Lotto 6/49, Mega Lotto 6/45, Lotto 6/42, 6D and 4D.

Pure static HTML. No database, no backend, no client-side framework, no build tooling beyond
the Python standard library. The package you are reading is already built: the HTML files in the
root of this folder are the deployable site.

- Domain: `luminavale.com` (Cloudflare Pages project `luminavale`)
- Language: English, `hreflang="en-PH"`, all times in PHT (UTC+8), all prizes in PHP
- Pages: 1,339 (9 game hubs × 6 pages, 1,050 dated archive pages, 36 month pages, 179 jackpot
  winner pages, 6 per-slot result pages, 3 slot aggregate pages, 2 history pages, hearing hub,
  2 hearing pages, by-date hub, claim guide, aggregate today/yesterday pages, about page, 404)
- Coverage: 9,452 draw records from 2024-01-02 to 2026-11-26

---

## Third build (2026-11-27) — long-tail pages

Built from the confirmed keyword map (`keyword-map.csv`, 3,347 words). **No existing URL was
changed or removed**: the 1,332 URLs from the second build are still there, and the sitemap diff
against the second package shows 0 removals and exactly 7 additions.

New pages (7):

| URL | What is on it |
| --- | --- |
| `/9pm-lotto-result-today/` | Every game in the 9:00 PM slot for tonight, the 9PM schedule table (all nine games with their draw days), and the last 14 slot draw days with numbers, prize and winner count. Only games actually scheduled tonight appear as cards — a Friday shows Swertres, EZ2, 6/58, 6/45 and 4D, not the four games that do not draw that night. |
| `/pcso-lotto-results-by-date/` | Date-first hub: the five newest draw dates with every result of the day, then every date in the archive grouped by year and month (35 month groups, 1,050 date links). Distinct from `/result/`, which stays the compact month index. |
| `/swertres-result-history/` | All 1,050 Swertres draw days, newest first. Latest 20 days as a full table, then the complete archive grouped by month in collapsible month blocks (the two newest open by default). Every date links to its archive page. Adds per-year counts and an all-time digit frequency table labelled as past counts, not a forecast. |
| `/lotto-hearing-today/` | Hearing hub: what a hearing is, how it differs from an official result, what the two hearing pages actually show, and a comparison table pairing each hearing page with the result page for the same game. Marked unofficial at the top, in the body and in the table. |
| `/5pm-lotto-result-today/` | 5:00 PM slot: Swertres and EZ2 results, the slot schedule table, 14 days of 5PM history, and an explanation of why no Lotto game appears in this slot. |
| `/2pm-lotto-result-today/` | Same template for 2:00 PM: midday results, prizes, 14 days of history, and the per-slot settlement rule. |
| `/6-49-lotto-result-history/` | All 451 Super Lotto 6/49 draws, newest first, grouped by month, each link going to the draw date. Adds per-year counts, the ten most drawn numbers (past counts only) and the largest announced jackpot in the archive. |

Alias paragraphs (4 pages, URLs unchanged):

| Page | Sentence added |
| --- | --- |
| `/6-58-lotto-result/` | "Also known as Ultra Lotto 6/58" |
| `/6-55-lotto-result/` | "Also known as Grand Lotto 6/55" |
| `/6-49-lotto-result/` | "Also known as Super Lotto 6/49" |
| `/6-45-lotto-result/` | "Also known as Mega Lotto 6/45" |

Each alias appears in three places on its page — the subtitle under the H1, the first paragraph
of the "About this board" block, and the prize note under the result panels — and nowhere else.
No other copy on those pages changed.

Interlinking:

- The three slot aggregates, the six per-slot pages (`/swertres-result-9pm/` etc.), the nine game
  result pages and both history pages link to each other in both directions.
- `/pcso-lotto-results-by-date/` and `/result/` link to each other.
- `/lotto-hearing-today/` links to both hearing pages and both hearing pages link back, while the
  hearing pages keep their separate links to the official result pages.

Not built in this batch (per the confirmed map): the 183 "needs verification" words, the 347
skipped words, STL (no data source), and the 324 per-game month pages (still optional).

Verification for this build:

- `python3 check.py` → ALL CHECKS PASSED, 1,339 pages, 1,339 sitemap URLs, 0 warnings
- sitemap diff vs the second package: 0 URLs removed, 7 added
- new checks added to `check.py`: the seven pages exist and are not thin (< 250 words fails),
  every game in each slot aggregate matches the newest CSV row for that game and slot, the by-date
  hub links all 1,050 dates and both archive directions, the Swertres history links all 1,050
  dates and the 6/49 history links all 451 draw dates, both history pages match the CSV on their
  newest entries, each alias appears at least three times, and the bidirectional link pairs
- mobile 390 px audit on all seven new pages plus the four alias pages: no horizontal scroll,
  0 overflowing elements, 16 px minimum side padding

---

## Second build (2026-11-27)

Everything below was added on top of the first delivery. **No existing URL was changed or
removed** — the 1,324 URLs from the first build are byte-for-byte the same paths, and sitemap
parity was verified against the first package.

New pages (8):

| URL | What it is |
| --- | --- |
| `/swertres-result-2pm/` | Swertres 2:00 PM slot: latest draw, 30-draw table, digit frequency for that slot |
| `/swertres-result-5pm/` | Swertres 5:00 PM slot |
| `/swertres-result-9pm/` | Swertres 9:00 PM slot (highest search volume of the three) |
| `/ez2-result-2pm/` | EZ2 2:00 PM slot |
| `/ez2-result-5pm/` | EZ2 5:00 PM slot |
| `/ez2-result-9pm/` | EZ2 9:00 PM slot |
| `/ez2-hearing-today/` | EZ2 hearing page, same format and same "unofficial" labelling as the Swertres one |
| `/how-to-claim-prize/` | Claiming guide: deadline, where to claim, what to bring, tax, scam check |

Changed pages:

- Game result pages now carry a `Last N draws` table (45 rows for digit games, 30 for lotto)
  where every date links to that date's archive page, plus the three slot links for Swertres
  and EZ2, plus a share row.
- Date pages: `Results around <date>` block (previous draw day, next draw day, same weekday last
  week, six nearby dates), `Games drawn on this date` links, share row, and NewsArticle JSON-LD.
- Winner pages: NewsArticle JSON-LD with the draw date as `datePublished`.
- Home: latest-result table for all nine games, full draw schedule table, current-month draw
  calendar table, six long-form sections (2,200 words total, up from 938), extended FAQ, and a
  quick-jump link block (103 internal links, up from 44).
- Today page: full draw schedule table with per-slot status (Released / Pending), share row.
- Prize pages for 6/58, 6/55, 6/49, 6/45, 6/42: match 6/5/4/3 tier table with the fixed
  consolation amounts from the PCSO prize matrix, plus a note that the ticket and the official
  matrix prevail.
- Swertres hearing page: cross-links to the 9PM/2PM/5PM pages and to the EZ2 hearing page.

Social and sharing:

- `assets/og-image.png` — 1200×630, brand palette, 47 KB. Referenced from every page as
  `og:image` and `twitter:image`; Twitter card is now `summary_large_image`.
- Share row on the nine game result pages, the today page and every date page: WhatsApp,
  Facebook, Viber, Telegram. Plain links, no SDK, no third-party script.
- `styles.css` and `app.js` are versioned with a content hash (`?v=…`), because `/assets/*` is
  cached as immutable for a year. **If you edit the CSS, the hash changes automatically on the
  next build — do not hard-code the old file name into a CDN rule.**

Mobile: tables collapse into stacked label/value rows below 640 px instead of scrolling
sideways. Verified at 390 px on home, both hearing pages, the today page, a slot page, a lotto
result page, a prize page, a date page and the claim page: no horizontal scroll, no overflowing
element, 16 px minimum text margin, 16 px body text.

`check.py` was extended. It now also fails on: missing `og:image`, a Twitter card that is not
`summary_large_image`, an Article schema on an evergreen page (or a missing one on a dated page),
missing share buttons on a result/date page, missing second-build pages, and slot-page numbers
that disagree with `data/draws.csv`.

Still outstanding: the long-tail keyword mapping for the 1,032-word Keyword Planner export.
That CSV was not attached with the second brief, so only the clusters named inside the brief are
mapped (see `keyword-map.txt`). Send the CSV and the remaining words can be bucketed and mapped
before any pages are generated.

---

## 1. Requirements

- Python 3.8 or newer (developed and tested on 3.12)
- No pip packages. Everything uses the standard library.
- For deployment: a Cloudflare account with access to the `luminavale` Pages project, plus
  Node.js if you use the Wrangler CLI.

---

## 2. Build it

```bash
python3 update.py      # pull the latest draws into data/draws.csv (optional)
python3 build.py       # render the whole site into dist/
python3 check.py       # self-checks; exit code 0 = pass
```

`build.py` wipes and recreates `dist/` every run. A full build takes under a second; the output
is about 24 MB of HTML (roughly 600 KB compressed).

To preview locally before deploying:

```bash
python3 -m http.server 8080 --directory dist
```

---

## 3. Deploy to Cloudflare Pages

Three options. Pick one and stay with it, otherwise two pipelines will fight over the same
deployment.

### Option A — GitHub Actions + Wrangler (recommended, keeps the site updating itself)

`.github/workflows/update.yml` is included and does: fetch new draws → validate → merge →
rebuild → run the self-checks → commit the data file back to the repo → deploy `dist/` to the
Pages project.

Setup:

1. Push this folder to a GitHub repository.
2. Create an API token in Cloudflare with **Account → Cloudflare Pages → Edit** permission.
3. Add two repository secrets:
   - `CLOUDFLARE_API_TOKEN` — the token from step 2
   - `CLOUDFLARE_ACCOUNT_ID` — the account ID shown in the Cloudflare dashboard URL
4. The cron in the workflow fires every 30 minutes between 06:05 and 15:35 UTC (14:05–23:35
   PHT) plus one sweep at 16:10 UTC (00:10 PHT). Adjust to taste.

`workflow_dispatch` is enabled, so you can trigger a run manually from the Actions tab.

### Option B — Cloudflare Pages Git integration

Connect the repository in the Pages project and use:

- Build command: `python3 update.py && python3 build.py`
- Build output directory: `dist`

This rebuilds on every push. It does **not** run on a schedule, so pair it with either the
Actions workflow above or a scheduled call to a Deploy Hook (Pages → Settings → Builds & deployments
→ Deploy hooks).

### Option C — one-off upload

```bash
npx wrangler pages deploy . --project-name luminavale
```

Run it from the root of the unzipped folder. Use this for the first cut-over, or when you want to
ship a manual change. Remember that a manual upload will not refresh itself — the schedules above
are what keep the results current.

---

## 4. How the data works

`data/draws.csv` is the single source of truth. Columns:
`game, game_name, draw_date, draw_time, numbers, n1..n6, jackpot_php, winners, source`.

**Primary source.** The HuggingFace dataset `lottotayo/pcso-lotto-results` (`draws.csv`), which
mirrors the official PCSO result pages. `update.py` pulls it with a three-attempt retry, then a
mirror (`hf-mirror.com`) if the first host fails.

**Validation before merge** (any failure means the batch is thrown away, the old file is kept):

- fewer than 9,000 rows in the payload
- the newest draw date in the payload is older than the newest date we already have
- more than 2% of rows have the wrong number count for their game
- unparsable dates or draw times
- duplicate `(game, date, time)` keys

New rows are appended; existing rows are only replaced when the incoming row actually carries a
prize or winner count that the local row lacks. The file is rewritten atomically, so an
interrupted run cannot corrupt it.

**Official cross-check.** `python3 update.py --verify` tries to read `pcso.gov.ph` directly and log
what it finds. PCSO serves a 403 to many data-centre IP ranges, in which case the check is skipped
and the run continues. It never blocks an update.

**Failure behaviour.** If every source fails, `update.py` exits 0, writes
`data/update-status.json` with `"status": "kept_previous"`, and leaves the CSV untouched. The build
then re-renders the same data, so the live site keeps serving the last good results instead of
breaking. Nothing is ever deleted to "clean up" a failed fetch.

---

## 5. Where the update latency comes from

Draw times are 14:00, 17:00 and 21:00 PHT. A run every 30 minutes means a fresh result is
typically live within 30–40 minutes of the draw, inside the one-hour target. GitHub's scheduler
can drift under load; if you want tighter latency, shorten the cron interval (the job is light:
one CSV download plus a sub-second build).

---

## 6. Self-checks (`check.py`)

`check.py` runs against `dist/` by default and fails loudly. If you want to check the
pre-built files in the root of this package, pass the directory explicitly: `python3 check.py .`

It verifies:

1. Zero CJK characters anywhere in the output
2. Every internal link and asset reference resolves to a real file
3. `sitemap.xml` URL count equals the HTML page count, every sitemap URL has a page, no duplicates
4. Every page has exactly one canonical, one `hreflang="en-PH"`, title ≤ 60 characters,
   description ≤ 160 characters
5. Every JSON-LD block parses
6. The nine game result pages render the same numbers as the newest row in the CSV
7. No template leftovers (`{}`, `&amp;mdash;`, unresolved currency)
8. Every slot aggregate, history page and hub carries real numbers for the newest entries it
   shows, checked against `data/draws.csv`
9. The seven long-tail pages exist and are not thin (fewer than 250 words fails)
10. Alias sentences appear on the four six-number result pages, and the new pages' links resolve
    in both directions

Mobile layout was validated at a 390 px viewport: no horizontal scroll, 0 overflowing elements,
minimum 16 px side padding, 16 px body type, content width utilisation above 90%.

---

## 7. Layout of this package

```
index.html                  the deployable site (all pages, already built)
assets/styles.css           design tokens + layout (CSS variables, mobile first)
assets/app.js               nav toggle + draw countdown (site works without JS)
sitemap.xml  robots.txt  404.html  _headers  _redirects
data/draws.csv              the result data (9,452 rows)
data/games.csv              game metadata as published by the dataset
build.py                    static generator
update.py                   fetch + validate + merge
check.py                    pre-delivery checks
content.py                  all editorial copy and per-game configuration
.github/workflows/update.yml  scheduled refresh + deploy
dist/                       created by build.py (not included; the root already holds a build)
```

`build.py` writes `dist/`; the HTML in the root of this package is the same build, so you can
upload the root directly without running anything.

---

## 8. Editorial rules baked into the templates

- No betting links, no operator recommendations, no "where to play" copy anywhere.
- No invented numbers. A draw that has not been released renders as "Not released yet" or an
  empty state — never as an older result.
- Every result page states the draw date and draw time next to the numbers, so a stale page can
  never be mistaken for a fresh one.
- Hearing numbers are labelled "Unofficial · not a PCSO result" at the top of the page, and the
  copy explains that draws are independent events.
- Sources are attributed to the PCSO official result pages, and the footer states that the site is
  independent of PCSO.

---

## 9. Changing things

- **Copy for a game** (intro, how-to-play steps, prize text, FAQ): `content.py`, the `GAMES` list.
- **Colours, spacing, type**: `assets/styles.css`, `:root` block at the top. Every colour and
  size in the site comes from those variables.
- **Add a game**: append an entry to `GAMES` in `content.py` (it drives pages, nav, cards and
  sitemap), make sure `data/draws.csv` contains that `game` key, then rebuild.
- **Change the schedule widget**: `upcoming()` and `next_draw_for()` in `build.py` read draw days
  and times straight from `content.py`.

After any change: `python3 build.py && python3 check.py`.

To check the files in the package root without rebuilding: `python3 check.py .`.
