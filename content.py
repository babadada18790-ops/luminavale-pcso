"""Editorial content for luminavale.com (English only).

All copy is written for a Philippine audience. Lottery terminology keeps the
local words people actually search for: Swertres, EZ2, hearing, Lotto.
"""

BRAND = "Luminavale"
SITE_NAME = "Luminavale"
DOMAIN = "luminavale.com"
BASE_URL = "https://luminavale.com"
TAGLINE = "PCSO Lotto Results, Every Draw"
SITE_DESC = (
    "Daily PCSO lotto results in Philippine time: Swertres (3D), EZ2 (2D), "
    "6/58, 6/55, 6/49, 6/45, 6/42, 6D and 4D."
)

# ---------------------------------------------------------------------------
# Game definitions
#   key        : value used in the source CSV
#   base       : URL slug root (e.g. /swertres-result/, /6-58-lotto-result/)
#   name       : full official display name
#   short      : short label used in nav and cards
#   kw         : the phrase people actually search for
#   kind       : "digit" (fixed prize per play) or "lotto" (pari-mutuel jackpot)
#   picks/rng  : how many numbers and the number range
#   days       : list of weekday numbers (Mon=0) or None for daily
#   times      : draw times in PHT, "HH:MM"
#   minjackpot : advertised minimum jackpot in pesos, or None
# ---------------------------------------------------------------------------

GAMES = [
    {
        "key": "swertres",
        "base": "swertres",
        "name": "Swertres (3D Lotto)",
        "short": "Swertres",
        "kw": "Swertres Result",
        "kind": "digit",
        "picks": 3,
        "rng": "0-9",
        "days": None,
        "times": ["14:00", "17:00", "21:00"],
        "minjackpot": None,
        "prize_label": "Prize per P10 play",
        "about": [
            "Swertres is PCSO's three-digit game, and most players in the Philippines know it "
            "simply as 3D Lotto. You choose three digits, each from 0 to 9, and the winning "
            "combination is drawn three times a day: 2:00 PM, 5:00 PM and 9:00 PM Philippine time.",
            "Because a draw happens every few hours, Swertres is the fastest-moving game PCSO runs. "
            "The 9:00 PM draw is the one most people check at the end of the day, which is why "
            "searches for the Swertres 9PM result spike every night.",
        ],
        "how_steps": [
            "Pick three digits. Each digit is separate and can repeat, so 1-1-1 and 9-0-9 are both valid plays.",
            "Choose a play type. In Straight play your three digits must match the winning combination in exact order. Rambolito play wins if your digits come out in any order.",
            "The minimum play is P10. A single ticket can cover more than one combination.",
            "Keep the ticket. It is the only proof of your play, and PCSO will not pay out on a lost or damaged ticket.",
        ],
        "prize_paras": [
            "Swertres pays a fixed amount per P10 play instead of a shared jackpot. A Straight hit on the "
            "standard P10 play pays P4,500. Rambolito pays P750 per P10 play when your three digits are "
            "all different, or P1,500 per P10 play when one digit repeats, because one ticket covers "
            "every order of the same three digits.",
            "Prize rates are set by PCSO and printed on the back of every ticket. If the rates ever change, "
            "the ticket is what counts, not this page.",
        ],
        "faq": [
            ("What time is the Swertres draw?",
             "Swertres is drawn three times a day, every day, at 2:00 PM, 5:00 PM and 9:00 PM Philippine "
             "time. Results usually appear online within minutes of the draw."),
            ("Is Swertres the same as 3D Lotto?",
             "Yes. Swertres and 3D Lotto are the same PCSO game. The official name on the ticket is 3D "
             "Lotto; Swertres is the name everyone uses in conversation and in search."),
            ("How much does a Swertres ticket cost?",
             "The minimum play is P10 per combination. You can play the same three digits in more than one "
             "play type or across multiple draws."),
            ("What is Rambolito in Swertres?",
             "Rambolito is an any-order play. You win if the winning combination contains your three "
             "digits in any arrangement. It pays P750 per P10 play when the three digits are all "
             "different, or P1,500 per P10 play when one digit repeats, less than a Straight hit "
             "because it covers every order."),
            ("Does a Swertres number repeat more often after it has not come out for a while?",
             "No. Each draw is independent. Numbers that have not appeared for a long time are not "
             "statistically more likely to appear next, which is why the numbers on our hearing page are "
             "labelled as unofficial predictions and not as forecasts."),
        ],
    },
    {
        "key": "ez2",
        "base": "ez2",
        "name": "EZ2 (2D Lotto)",
        "short": "EZ2",
        "kw": "EZ2 Result",
        "kind": "digit",
        "picks": 2,
        "rng": "1-31",
        "days": None,
        "times": ["14:00", "17:00", "21:00"],
        "minjackpot": None,
        "prize_label": "Prize per P10 play",
        "about": [
            "EZ2, officially 2D Lotto, is PCSO's two-number game. You choose two numbers from 1 to 31, "
            "which is why the draw looks like a pair of calendar dates rather than a string of digits.",
            "Like Swertres, EZ2 runs three times every day at 2:00 PM, 5:00 PM and 9:00 PM Philippine "
            "time. It is the cheapest game to follow closely, and the 9PM result is the most searched "
            "of the three.",
        ],
        "how_steps": [
            "Pick two numbers, each between 1 and 31. The two numbers can be the same.",
            "Choose Straight play to require the exact order, or Rambol to win if the two numbers come out in either order.",
            "The minimum play is P10 per combination.",
            "Check the result for the exact draw time printed on your ticket. A 2:00 PM ticket is settled against the 2:00 PM draw only.",
        ],
        "prize_paras": [
            "EZ2 pays a fixed amount per P10 play. A Straight hit on the standard P10 play pays P4,000, "
            "and Rambol pays P2,000 because it covers both orders of your two numbers.",
            "PCSO sets these rates and prints them on the ticket. Treat the ticket as the authority if the "
            "two ever disagree.",
        ],
        "faq": [
            ("What time is the EZ2 draw?",
             "EZ2 is drawn daily at 2:00 PM, 5:00 PM and 9:00 PM Philippine time."),
            ("Why does EZ2 only use numbers 1 to 31?",
             "The range mirrors the days of a month. PCSO has run 2D Lotto with a 1 to 31 range since the "
             "game was introduced, and the format has not changed."),
            ("How much is an EZ2 ticket?",
             "The minimum play is P10 per combination."),
            ("Is the 9PM EZ2 result different from the 2PM and 5PM results?",
             "Yes. Each draw time is a separate draw with its own winning pair. Results are never carried "
             "over between slots."),
            ("Can the same 2 numbers come out twice in one day?",
             "Yes. Slot results are independent, so a pair can repeat across the 2PM, 5PM and 9PM draws."),
        ],
    },
    {
        "key": "6-58",
        "base": "6-58-lotto",
        "name": "Ultra Lotto 6/58",
        "short": "6/58",
        "kw": "Ultra Lotto 6/58 Result",
        "kind": "lotto",
        "picks": 6,
        "rng": "1-58",
        "days": [1, 4, 6],
        "times": ["21:00"],
        "minjackpot": 75000000,
        "prize_label": "Jackpot",
        "about": [
            "Ultra Lotto 6/58 is the biggest jackpot game PCSO runs. You choose six numbers from 1 to 58, "
            "and a single ticket has to match all six to take the top prize. Draws are held every Tuesday, "
            "Friday and Sunday at 9:00 PM Philippine time.",
            "The jackpot starts at P75 million and rolls over every draw that produces no top-prize winner. "
            "That rollover mechanic is why 6/58 regularly climbs past several hundred million pesos and "
            "why its result page is the busiest on draw nights.",
        ],
        "how_steps": [
            "Choose six different numbers from 1 to 58, or mark Lucky Pick and let the terminal choose for you.",
            "A standard play costs P25 per combination. You can play the same combination for up to six consecutive draws.",
            "All six numbers must match to win the jackpot. Matching five, four or three numbers wins a consolation prize.",
            "Claim the prize at a PCSO branch or authorised outlet within one year of the draw date.",
        ],
        "prize_paras": [
            "The 6/58 jackpot is pari-mutuel, meaning the announced prize is shared equally by every "
            "ticket that matches all six numbers. If nobody matches, the whole amount rolls into the next "
            "draw and the jackpot grows.",
            "Matching five or four numbers shares a fixed prize pool with the other winners at that level: "
            "P1,500,000 for five matches and P1,400,000 for four, so each winner's share depends on how "
            "many tickets matched. Matching three numbers pays a fixed P100 per ticket. The figures are "
            "printed on the back of your ticket and published in the official PCSO prize matrix.",
        ],
        "faq": [
            ("What time is the 6/58 draw?",
             "Ultra Lotto 6/58 is drawn every Tuesday, Friday and Sunday at 9:00 PM Philippine time."),
            ("What is the minimum 6/58 jackpot?",
             "The jackpot starts at P75 million and rolls over to the next draw whenever there is no "
             "jackpot winner."),
            ("How much does a 6/58 ticket cost?",
             "A standard play costs P25 per six-number combination."),
            ("Can the jackpot be split between winners?",
             "Yes. The jackpot is pari-mutuel, so two winning tickets split the announced amount equally."),
            ("How long do I have to claim a 6/58 prize?",
             "Prizes must be claimed within one year from the draw date, at a PCSO branch or authorised "
             "outlet. Check the PCSO site for the current claiming procedure."),
        ],
    },
    {
        "key": "6-55",
        "base": "6-55-lotto",
        "name": "Grand Lotto 6/55",
        "short": "6/55",
        "kw": "Grand Lotto 6/55 Result",
        "kind": "lotto",
        "picks": 6,
        "rng": "1-55",
        "days": [0, 2, 5],
        "times": ["21:00"],
        "minjackpot": 45000000,
        "prize_label": "Jackpot",
        "about": [
            "Grand Lotto 6/55 asks you to pick six numbers from 1 to 55. It is drawn every Monday, "
            "Wednesday and Saturday at 9:00 PM Philippine time, with a jackpot that starts at P45 million.",
            "6/55 sits right below 6/58 in prize size, and the slightly smaller number pool means it "
            "produces jackpot winners a little more often. When the jackpot rolls for several weeks it "
            "regularly passes P100 million.",
        ],
        "how_steps": [
            "Pick six numbers from 1 to 55, or use Lucky Pick for a randomly generated combination.",
            "A standard play costs P25. The same combination can be played for several consecutive draws.",
            "Matching all six numbers wins the jackpot. Matching five or four numbers shares a fixed prize "
            "pool with the other winners at that level; matching three pays a fixed amount.",
            "Prizes are claimed at PCSO branches or authorised outlets within one year of the draw.",
        ],
        "prize_paras": [
            "The 6/55 jackpot is shared equally among all tickets that match all six numbers in a single "
            "draw. When there is no winner the prize carries over and the next draw starts from the higher "
            "amount.",
            "Matching five or four numbers shares a fixed prize pool with the other winners at that level: "
            "P1,400,000 for five matches and P1,300,000 for four, so each winner's share depends on how "
            "many tickets matched. Matching three numbers pays a fixed P60 per ticket. PCSO publishes the "
            "current matrix on its official site.",
        ],
        "faq": [
            ("What days is 6/55 drawn?",
             "Grand Lotto 6/55 is drawn on Monday, Wednesday and Saturday at 9:00 PM Philippine time."),
            ("What is the minimum 6/55 jackpot?",
             "The jackpot starts at P45 million and rolls over when there is no winner."),
            ("How many numbers do I need to win 6/55?",
             "All six numbers must match to win the jackpot. Five, four and three matched numbers win "
             "consolation prizes."),
            ("How much is a 6/55 ticket?",
             "P25 per standard six-number combination."),
            ("Can I play the same numbers for several draws?",
             "Yes. A single ticket can cover up to six consecutive draws for the same combination."),
        ],
    },
    {
        "key": "6-49",
        "base": "6-49-lotto",
        "name": "Super Lotto 6/49",
        "short": "6/49",
        "kw": "Super Lotto 6/49 Result",
        "kind": "lotto",
        "picks": 6,
        "rng": "1-49",
        "days": [1, 3, 6],
        "times": ["21:00"],
        "minjackpot": 25000000,
        "prize_label": "Jackpot",
        "about": [
            "Super Lotto 6/49 is one of the oldest lotto games in the Philippines and still one of the "
            "most played. You choose six numbers from 1 to 49, and draws run every Tuesday, Thursday and "
            "Sunday at 9:00 PM Philippine time.",
            "The advertised starting jackpot is P25 million. With a smaller number pool than 6/55 and "
            "6/58, the odds of a jackpot hit are better, which keeps the rollover shorter and the game "
            "moving.",
        ],
        "how_steps": [
            "Choose six numbers from 1 to 49, or let the terminal generate them with Lucky Pick.",
            "A standard play costs P25 per combination.",
            "All six numbers must match to win the jackpot. Five or four matches share a fixed prize pool "
            "with the other winners at that level; three matches pay a fixed amount.",
            "Validate and claim the ticket at a PCSO branch or authorised outlet within one year.",
        ],
        "prize_paras": [
            "The 6/49 jackpot is pari-mutuel: the announced amount is divided equally among all jackpot "
            "tickets for that draw. With no jackpot winner, the amount rolls over.",
            "Matching five or four numbers shares a fixed prize pool with the other winners at that level: "
            "P1,300,000 for five matches and P1,200,000 for four. Matching three numbers pays a fixed P50 "
            "per ticket. The amounts are on the back of the ticket.",
        ],
        "faq": [
            ("When is the 6/49 draw?",
             "Super Lotto 6/49 is drawn every Tuesday, Thursday and Sunday at 9:00 PM Philippine time."),
            ("What is the starting jackpot for 6/49?",
             "P25 million, rolling over on draws without a jackpot winner."),
            ("Is 6/49 easier to win than 6/58?",
             "Yes, in the sense that there are fewer possible combinations because the number range is "
             "smaller. Every combination still has an equal chance in a given draw."),
            ("How much does one 6/49 play cost?",
             "P25 per six-number combination."),
            ("Where are 6/49 prizes claimed?",
             "At PCSO branches or authorised outlets, within one year from the draw date."),
        ],
    },
    {
        "key": "6-45",
        "base": "6-45-lotto",
        "name": "Mega Lotto 6/45",
        "short": "6/45",
        "kw": "Mega Lotto 6/45 Result",
        "kind": "lotto",
        "picks": 6,
        "rng": "1-45",
        "days": [0, 2, 4],
        "times": ["21:00"],
        "minjackpot": 15000000,
        "prize_label": "Jackpot",
        "about": [
            "Mega Lotto 6/45 uses six numbers from 1 to 45 and is drawn every Monday, Wednesday and "
            "Friday at 9:00 PM Philippine time. The jackpot starts at P15 million.",
            "With 45 numbers it is the second-smallest of the six-number lotto games, which makes it a "
            "frequent source of mid-week jackpot winners and the usual pick for players who want better "
            "odds than 6/58 offers.",
        ],
        "how_steps": [
            "Choose six numbers from 1 to 45, or mark Lucky Pick.",
            "A standard play costs P25 per combination.",
            "Matching all six numbers wins the jackpot. Five or four matches share a fixed prize pool with "
            "the other winners at that level; three matches pay a fixed amount.",
            "Claim within one year at a PCSO branch or authorised outlet.",
        ],
        "prize_paras": [
            "The 6/45 jackpot is pari-mutuel and is split equally between all jackpot tickets in the same "
            "draw. Without a winner it rolls over.",
            "Matching five or four numbers shares a fixed prize pool with the other winners at that level: "
            "P1,200,000 for five matches and P1,100,000 for four. Matching three numbers pays a fixed P30 "
            "per ticket, published by PCSO and printed on every ticket.",
        ],
        "faq": [
            ("What days is 6/45 drawn?",
             "Mega Lotto 6/45 is drawn on Monday, Wednesday and Friday at 9:00 PM Philippine time."),
            ("What is the minimum 6/45 jackpot?",
             "P15 million, growing with every rollover."),
            ("How much is a 6/45 ticket?",
             "P25 per standard six-number combination."),
            ("Do I need all six numbers to win anything?",
             "No. Matching five or four numbers shares a fixed prize pool with the other winners at that "
             "level, and matching three pays a fixed amount. Only the jackpot requires all six."),
            ("Can I buy a 6/45 ticket after the cut-off?",
             "Sales close before the draw. The cut-off time is posted by PCSO and at outlets, and tickets "
             "bought after it are entered into the next draw."),
        ],
    },
    {
        "key": "6-42",
        "base": "6-42-lotto",
        "name": "Lotto 6/42",
        "short": "6/42",
        "kw": "6/42 Lotto Result",
        "kind": "lotto",
        "picks": 6,
        "rng": "1-42",
        "days": [1, 3, 5],
        "times": ["21:00"],
        "minjackpot": 10000000,
        "prize_label": "Jackpot",
        "about": [
            "Lotto 6/42 is the original Philippine lotto game and still the cheapest of the six-number "
            "games to follow. You pick six numbers from 1 to 42, and draws are held every Tuesday, "
            "Thursday and Saturday at 9:00 PM Philippine time.",
            "The jackpot starts at P10 million. Because the number pool is the smallest of the lotto "
            "games, 6/42 produces jackpot winners more often than any of the others, and the prize "
            "usually resets quickly.",
        ],
        "how_steps": [
            "Choose six numbers from 1 to 42, or use Lucky Pick.",
            "A standard play costs P25 per combination.",
            "All six numbers must match for the jackpot. Five or four matches share a fixed prize pool with "
            "the other winners at that level; three matches pay a fixed amount.",
            "Claim the prize within one year at a PCSO branch or authorised outlet.",
        ],
        "prize_paras": [
            "The 6/42 jackpot is pari-mutuel and shared equally among all jackpot tickets for the draw. "
            "No jackpot winner means the amount rolls into the next draw.",
            "Matching five or four numbers shares a fixed prize pool with the other winners at that level: "
            "P1,100,000 for five matches and P1,000,000 for four. Matching three numbers pays a fixed P20 "
            "per ticket, printed on the back of the ticket.",
        ],
        "faq": [
            ("When is 6/42 drawn?",
             "Lotto 6/42 is drawn every Tuesday, Thursday and Saturday at 9:00 PM Philippine time."),
            ("What is the minimum 6/42 jackpot?",
             "P10 million. It rolls over when there is no jackpot winner."),
            ("How much does a 6/42 ticket cost?",
             "P25 per standard six-number combination."),
            ("Is 6/42 the easiest lotto game to win?",
             "It has the smallest number pool of the six-number games, so it has fewer possible "
             "combinations than 6/45, 6/49, 6/55 or 6/58."),
            ("Where can I claim a 6/42 prize?",
             "At PCSO branches or authorised outlets, within one year from the draw date."),
        ],
    },
    {
        "key": "6d",
        "base": "6d-lotto",
        "name": "6D Lotto",
        "short": "6D",
        "kw": "6D Lotto Result",
        "kind": "lotto",
        "picks": 6,
        "rng": "0-9",
        "days": [1, 3, 5],
        "times": ["21:00"],
        "minjackpot": None,
        "prize_label": "Prize",
        "about": [
            "6D Lotto is a digit game rather than a number game. You pick six digits from 0 to 9 and they "
            "have to match the winning six-digit combination in exact order. Draws run every Tuesday, "
            "Thursday and Saturday at 9:00 PM Philippine time.",
            "Because order matters, 6D is a different puzzle from the six-number lotto games even though "
            "both use six characters. The prize is pari-mutuel and is divided among the winning tickets, "
            "so a popular combination pays less per winner.",
        ],
        "how_steps": [
            "Choose six digits from 0 to 9, in the order you want them to come out.",
            "The play is per six-digit combination at the minimum play amount.",
            "The winning ticket must match all six digits in exact order for the top prize.",
            "Claim at a PCSO branch or authorised outlet within one year of the draw.",
        ],
        "prize_paras": [
            "The 6D prize is pari-mutuel: the prize amount for the draw is divided among all tickets that "
            "match the six digits in exact order.",
            "That is why the published 6D prize changes from draw to draw while the rules stay the same.",
        ],
        "faq": [
            ("When is the 6D Lotto draw?",
             "Every Tuesday, Thursday and Saturday at 9:00 PM Philippine time."),
            ("Does order matter in 6D?",
             "Yes. The six digits must match the winning combination in exact order."),
            ("How is the 6D prize computed?",
             "It is pari-mutuel, meaning the draw's prize is shared among the winning tickets, so the "
             "amount varies per draw."),
            ("Can a 6D digit repeat?",
             "Yes. Each of the six positions is drawn independently from 0 to 9, so repeats are normal."),
            ("How long do I have to claim a 6D prize?",
             "One year from the draw date, at a PCSO branch or authorised outlet."),
        ],
    },
    {
        "key": "4d",
        "base": "4d-lotto",
        "name": "4D Lotto",
        "short": "4D",
        "kw": "4D Lotto Result",
        "kind": "lotto",
        "picks": 4,
        "rng": "0-9",
        "days": [0, 2, 4],
        "times": ["21:00"],
        "minjackpot": None,
        "prize_label": "Prize",
        "about": [
            "4D Lotto is PCSO's four-digit game, drawn every Monday, Wednesday and Friday at 9:00 PM "
            "Philippine time. You choose four digits from 0 to 9 and they must come out in exact order.",
            "It is the shortest of the digit games, which keeps the prize pool smaller than 6D but also "
            "means fewer people split it. The prize is pari-mutuel and is shared among all exact-order "
            "winners in the draw.",
        ],
        "how_steps": [
            "Choose four digits from 0 to 9 in the order you want them drawn.",
            "Play costs the minimum amount per four-digit combination.",
            "The ticket must match all four digits in exact order to win the top prize.",
            "Claim within one year at a PCSO branch or authorised outlet.",
        ],
        "prize_paras": [
            "The 4D prize is pari-mutuel and divided among all winning tickets for that draw, which is why "
            "the published amount changes from draw to draw.",
            "Winning numbers are drawn from four separate machines or drums, one digit per position.",
        ],
        "faq": [
            ("What days is 4D Lotto drawn?",
             "Monday, Wednesday and Friday at 9:00 PM Philippine time."),
            ("Does the order of the four digits matter?",
             "Yes, 4D is an exact-order game. 1-2-3-4 and 4-3-2-1 are different combinations."),
            ("How is the 4D prize paid?",
             "The draw's prize is pari-mutuel and shared among the winning tickets."),
            ("Can digits repeat in 4D?",
             "Yes, each position is drawn independently, so repeated digits are possible."),
            ("How long is a 4D ticket valid for claiming?",
             "One year from the draw date."),
        ],
    },
]

GAME_BY_KEY = {g["key"]: g for g in GAMES}

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Homepage / editorial copy -------------------------------------------------

HOME_FAQ = [
    ("What time are the PCSO lotto draws?",
     "Swertres and EZ2 are drawn three times a day at 2:00 PM, 5:00 PM and 9:00 PM Philippine time. "
     "The six-number lotto games (6/58, 6/55, 6/49, 6/45, 6/42) as well as 6D and 4D are drawn at "
     "9:00 PM on their scheduled days."),
    ("Where do these results come from?",
     "Every result on this site is taken from the official PCSO result pages. We publish the winning "
     "combination, the announced prize and the number of winners exactly as released, and we do not "
     "estimate or fill in missing draws."),
    ("How soon after the draw are results posted?",
     "Results are usually available within minutes of the 9:00 PM draw and are refreshed automatically "
     "throughout the day. If a draw has not been released yet, the page says so instead of showing an "
     "older result as if it were new."),
    ("Is this the official PCSO website?",
     "No. Luminavale is an independent results page. For official announcements, prize claiming "
     "procedures and the current prize matrix, always check pcso.gov.ph."),
    ("What are hearing numbers?",
     "Hearing is the local term for predicted numbers that players exchange before a draw. Hearing "
     "numbers are not official results and they are not forecasts of what will be drawn. Our hearing "
     "page shows a statistical summary of past draws and is clearly labelled as unofficial."),
]

ABOUT_PARAS = [
    "Luminavale is an independent PCSO lotto results page. We publish the winning combinations for "
    "Swertres (3D), EZ2 (2D), Ultra Lotto 6/58, Grand Lotto 6/55, Super Lotto 6/49, Mega Lotto 6/45, "
    "Lotto 6/42, 6D and 4D, together with the announced prize and the number of winners for each draw.",
    "The site exists for one reason: to make yesterday's and today's results easy to read on a phone. "
    "There are no betting links, no operator recommendations and no paid placements. Everything on the "
    "page is the draw data itself.",
    "Results are collected from the official PCSO result pages and republished in Philippine time "
    "(UTC+8). Prize amounts are shown in Philippine pesos. We do not invent numbers: if a draw has not "
    "been released, the page says so.",
    "Luminavale is not affiliated with the Philippine Charity Sweepstakes Office. For official "
    "announcements, claiming procedures and the current prize matrix, visit pcso.gov.ph.",
]

DISCLAIMER = (
    "Luminavale is an independent results page and is not affiliated with the Philippine Charity "
    "Sweepstakes Office (PCSO). Results are republished from the official PCSO result pages for "
    "reference only. Always verify with PCSO before claiming a prize. This site does not offer, "
    "promote or link to any betting service."
)


# ---------------------------------------------------------------------------
# Draw slots: Swertres and EZ2 are drawn three times a day
# ---------------------------------------------------------------------------

SLOTS = [
    {"slug": "2pm", "time": "14:00", "label": "2PM", "full": "2:00 PM", "part": "midday"},
    {"slug": "5pm", "time": "17:00", "label": "5PM", "full": "5:00 PM", "part": "late afternoon"},
    {"slug": "9pm", "time": "21:00", "label": "9PM", "full": "9:00 PM", "part": "evening"},
]

SLOT_BY_SLUG = {s["slug"]: s for s in SLOTS}

# Copy for the six per-slot result pages. Each page gets its own wording, its
# own FAQ and its own slot-specific notes so the six pages are not clones.
SESSION_COPY = {
    ("swertres", "2pm"): {
        "title": "PCSO Swertres 2PM Result Today: 3D Lotto Midday Draw",
        "h1": "Swertres 2PM Result Today",
        "lede": "The winning three digits for the 2:00 PM Swertres (3D Lotto) draw, plus every "
                "midday draw we hold on file.",
        "paras": [
            "The 2:00 PM draw is the first of Swertres&rsquo;s three daily draws and the one that "
            "settles tickets bought in the morning. PCSO releases the combination shortly after the "
            "draw, and the result below is republished exactly as announced, with the prize per "
            "P10 play and the number of winners for that specific draw.",
            "Midday results are the quietest of the three in search volume, but they matter if you "
            "play before lunch: a 2:00 PM ticket is settled against this draw only, not against the "
            "5:00 PM or 9:00 PM draws later in the day. If you bought a ticket in the morning and it "
            "carries the 2:00 PM draw time, this is the page you need.",
        ],
        "faq": [
            ("What time is the Swertres 2PM draw?",
             "The draw is held at 2:00 PM Philippine time, every day of the year. Results are "
             "published within minutes of the draw."),
            ("Can I use a 2PM result for a 9PM ticket?",
             "No. Each draw settles separately. A ticket printed with the 2:00 PM draw time is valid "
             "for the 2:00 PM combination only."),
            ("Why is the 2PM result sometimes missing?",
             "If PCSO has not released the draw yet, the page says so and shows the previous midday "
             "draw with its own date. We never put an older combination in the current slot."),
        ],
    },
    ("swertres", "5pm"): {
        "title": "PCSO Swertres 5PM Result Today: 3D Lotto Afternoon",
        "h1": "Swertres 5PM Result Today",
        "lede": "Winning digits for the 5:00 PM Swertres (3D Lotto) draw, with the full afternoon "
                "history on one page.",
        "paras": [
            "The 5:00 PM draw lands at the end of the working day, which makes it the busiest of the "
            "two daytime draws for outlets. The combination is drawn live, and the announced prize "
            "per P10 play and winner count are published with it.",
            "Because the afternoon draw sits between two others, it is easy to mix up with the 2:00 PM "
            "result on a phone. Every row in the table below carries its own date, and the panel at the "
            "top names the draw time, so you can check the ticket against the right combination "
            "without scrolling through the whole day.",
        ],
        "faq": [
            ("What time is the Swertres 5PM draw?",
             "5:00 PM Philippine time, daily. It is the middle of the three Swertres draws."),
            ("Is the 5PM draw different from the 2PM and 9PM draws?",
             "Yes, each draw produces a new three-digit combination. The three results in a day are "
             "independent of each other."),
            ("How much does a Straight hit pay?",
             "A Straight hit on the standard P10 play pays P4,500, the same fixed rate in every slot. "
             "Rambolito pays P750 per P10 play with three different digits, or P1,500 when one digit repeats, because it covers every order of the same digits."),
        ],
    },
    ("swertres", "9pm"): {
        "title": "PCSO Swertres 9PM Result Today: 3D Lotto Evening Draw",
        "h1": "Swertres 9PM Result Today",
        "lede": "The 9:00 PM Swertres (3D Lotto) result, the last draw of the day and the one most "
                "players check before midnight.",
        "paras": [
            "The 9:00 PM draw closes the Swertres day. It runs at the same hour as the six-number "
            "lotto games, 6D and 4D, so the evening is when most of the day&rsquo;s results land at "
            "once. The combination below is the 9:00 PM draw only, with its own prize and winner "
            "count.",
            "Search interest in the 9PM result is the highest of the three slots, which is also why "
            "screenshots of the wrong draw circulate on social media every night. The date on every "
            "row here comes from the draw record itself: if the top panel says Pending, PCSO has not "
            "released the evening draw yet, and the most recent 9:00 PM result we hold is shown below "
            "it with its own date attached.",
        ],
        "faq": [
            ("What time is the Swertres 9PM draw?",
             "9:00 PM Philippine time, every day. It is the final Swertres draw of the day."),
            ("Where can I see the 9PM result the fastest?",
             "PCSO publishes the draw on its official pages and live stream immediately after the "
             "draw. We republish it here as soon as it is released; if this page still says Pending, "
             "the draw has not been published yet."),
            ("Are the 6/58 and other lotto results drawn at the same time?",
             "Yes. The six-number games, 6D and 4D are drawn at 9:00 PM on their scheduled days, so "
             "they appear around the same time as the 9PM Swertres result."),
        ],
    },
    ("ez2", "2pm"): {
        "title": "EZ2 2PM Result Today: 2D Lotto Midday Draw",
        "h1": "EZ2 2PM Result Today",
        "lede": "The 2 numbers for the 2:00 PM EZ2 (2D Lotto) draw, with the midday history "
                "behind it.",
        "paras": [
            "EZ2 draws two numbers from 1 to 31, three times a day. The 2:00 PM draw is the first of "
            "the three and settles tickets bought in the morning. The pair below is the 2:00 PM "
            "combination only; the prize per P10 play and the winner count are the figures announced "
            "for that draw.",
            "Because EZ2 numbers look like calendar dates, midday results are easy to confuse with the "
            "afternoon and evening draws at a glance. Check the draw time on the ticket against the "
            "time printed on the panel before comparing numbers.",
        ],
        "faq": [
            ("What time is the EZ2 2PM draw?",
             "2:00 PM Philippine time, daily. EZ2 then draws again at 5:00 PM and 9:00 PM."),
            ("What numbers can come out in EZ2?",
             "The 2 numbers are each between 1 and 31. The two numbers can be identical, so 7-7 is a valid "
             "result."),
            ("How much is a Straight hit worth?",
             "P4,000 per P10 Straight play, a fixed rate set by PCSO. Rambol pays P2,000 because it "
             "covers both orders of the same pair."),
        ],
    },
    ("ez2", "5pm"): {
        "title": "EZ2 5PM Result Today: 2D Lotto Afternoon Draw",
        "h1": "EZ2 5PM Result Today",
        "lede": "The 2 numbers from the 5:00 PM EZ2 (2D Lotto) draw, with every afternoon draw we hold on file.",
        "paras": [
            "The 5:00 PM draw is the middle EZ2 draw of the day. It settles afternoon tickets and is "
            "usually the first result players see on the way home. The pair and the announced prize "
            "below belong to this draw alone.",
            "Every row in the table carries the draw date, so a result from an earlier afternoon can "
            "never be mistaken for today&rsquo;s. If the top panel is marked Pending, the 5:00 PM draw "
            "has not been released yet.",
        ],
        "faq": [
            ("What time is the EZ2 5PM draw?",
             "5:00 PM Philippine time, daily, between the 2:00 PM and 9:00 PM draws."),
            ("Do the three EZ2 draws share a prize pool?",
             "No. EZ2 pays a fixed amount per play for its 2 numbers, so each draw pays the same published rate "
             "regardless of how many players win."),
            ("Can I see the whole day at once?",
             "Yes. The EZ2 result page lists all three draws for the current day, and the daily "
             "archive page for any date lists every PCSO game drawn that day."),
        ],
    },
    ("ez2", "9pm"): {
        "title": "EZ2 9PM Result Today: 2D Lotto Evening Draw",
        "h1": "EZ2 9PM Result Today",
        "lede": "The 2 numbers from the 9:00 PM EZ2 (2D Lotto) result, the last pair drawn each day.",
        "paras": [
            "The 9:00 PM draw is the final EZ2 draw of the day and the one with the heaviest search "
            "traffic. It settles the evening tickets and is released at the same hour as Swertres and "
            "the six-number games.",
            "The pair below is the 9:00 PM combination with its own prize and winner count. If PCSO "
            "has not published the evening draw yet, the panel says Pending and the latest available "
            "9:00 PM pair is listed with its own date. No daytime result is ever moved into this "
            "slot.",
        ],
        "faq": [
            ("What time is the EZ2 9PM draw?",
             "9:00 PM Philippine time, daily. It is the last EZ2 draw of the day."),
            ("Why does the 9PM result matter more than the others?",
             "It settles evening tickets and lands at the same time as the lotto draws, so more people "
             "are checking results at that hour."),
            ("Is the 9PM pair the same as the Swertres 9PM result?",
             "No. EZ2 draws its 2 numbers from 1 to 31, Swertres draws three digits from 0 to 9. They are "
             "separate games drawn in the same hour."),
        ],
    },
}

# ---------------------------------------------------------------------------
# Prize tiers: five six-number games.
#   Post-1 Feb 2026 PCSO prize matrix (ticket P25; GMA/PCSO announcement).
#   Match 5 and Match 4 are FIXED SHARED POOLS, divided equally among all
#   winners at that level; Match 3 is a fixed amount per winning ticket.
#   Pools (Match 5 / Match 4): 6/42 1.1M/1.0M, 6/45 1.2M/1.1M,
#   6/49 1.3M/1.2M, 6/55 1.4M/1.3M, 6/58 1.5M/1.4M.
#   Match 3: 6/42 P20, 6/45 P30, 6/49 P50, 6/55 P60, 6/58 P100.
#   Verified against real post-Feb payouts, e.g. 6/42 3 Feb 2026: 28 x
#   P39,285.71 = P1.1M pool, 1,729 x P578.36 = P1.0M pool, 27,190 x P20;
#   6/55 4 Feb 2026: 7 x P200,000 = P1.4M pool, 242 x P5,371.90 = P1.3M
#   pool, 5,802 x P60; 6/58 3 Feb 2026: 7 x P214,285.71 = P1.5M pool.
# ---------------------------------------------------------------------------

PRIZE_TIERS = {
    "6-58": [
        ("Match 6", "Jackpot", "Shared equally between all jackpot tickets; minimum advertised jackpot 75,000,000"),
        ("Match 5", "1,500,000", "Shared prize pool, divided equally among all Match 5 winners"),
        ("Match 4", "1,400,000", "Shared prize pool, divided equally among all Match 4 winners"),
        ("Match 3", "100", "Fixed prize per winning ticket"),
    ],
    "6-55": [
        ("Match 6", "Jackpot", "Shared equally between all jackpot tickets; minimum advertised jackpot 45,000,000"),
        ("Match 5", "1,400,000", "Shared prize pool, divided equally among all Match 5 winners"),
        ("Match 4", "1,300,000", "Shared prize pool, divided equally among all Match 4 winners"),
        ("Match 3", "60", "Fixed prize per winning ticket"),
    ],
    "6-49": [
        ("Match 6", "Jackpot", "Shared equally between all jackpot tickets; minimum advertised jackpot 25,000,000"),
        ("Match 5", "1,300,000", "Shared prize pool, divided equally among all Match 5 winners"),
        ("Match 4", "1,200,000", "Shared prize pool, divided equally among all Match 4 winners"),
        ("Match 3", "50", "Fixed prize per winning ticket"),
    ],
    "6-45": [
        ("Match 6", "Jackpot", "Shared equally between all jackpot tickets; minimum advertised jackpot 15,000,000"),
        ("Match 5", "1,200,000", "Shared prize pool, divided equally among all Match 5 winners"),
        ("Match 4", "1,100,000", "Shared prize pool, divided equally among all Match 4 winners"),
        ("Match 3", "30", "Fixed prize per winning ticket"),
    ],
    "6-42": [
        ("Match 6", "Jackpot", "Shared equally between all jackpot tickets; minimum advertised jackpot 10,000,000"),
        ("Match 5", "1,100,000", "Shared prize pool, divided equally among all Match 5 winners"),
        ("Match 4", "1,000,000", "Shared prize pool, divided equally among all Match 4 winners"),
        ("Match 3", "20", "Fixed prize per winning ticket"),
    ],
}

PRIZE_TABLE_NOTE = (
    "Match 5 and Match 4 pay from fixed prize pools shared equally among all winners at that level, "
    "so what each winner takes home depends on how many tickets matched. Match 3 pays a fixed amount "
    "per winning ticket. PCSO reviews the matrix from time to time and the ticket is the authority, so "
    "confirm the current figures on pcso.gov.ph before relying on any number here. The jackpot is "
    "pari-mutuel: it is shared equally among all winning tickets and is never a fixed amount."
)

# ---------------------------------------------------------------------------
# How to claim a prize
# ---------------------------------------------------------------------------

CLAIM_INTRO = (
    "If a ticket matches the winning combination, the claim itself is a paperwork job: small prizes are claimed at outlets, bigger ones at PCSO branches within 1 year. The rules below "
    "are the ones PCSO publishes; where a threshold or a fee can change, this page says so instead of "
    "guessing a number."
)

CLAIM_STEPS = [
    ("Check the draw time on the ticket first",
     "Every PCSO ticket is printed with a game, a draw date and a draw time. A Swertres or EZ2 ticket "
     "is settled only against the draw time printed on it, so a 5:00 PM ticket is not a winner in the "
     "9:00 PM draw even if the digits match. Compare the combination, the date and the draw time "
     "before anything else."),
    ("Sign the back of the ticket",
     "PCSO asks winners to write their name and signature on the back of the ticket. An unsigned "
     "ticket is still valid, but a signed ticket is the ordinary proof that the person presenting it "
     "is the person who bought it."),
    ("Keep the ticket intact",
     "Do not fold, laminate, tear, wash or photograph-and-discard the ticket. A ticket that is torn, "
     "faded or unreadable can be refused because the barcode and the printed combination can no "
     "longer be validated. There is no way to claim a lost ticket."),
    ("Claim within one year of the draw date",
     "Prizes must be claimed within one year from the draw date printed on the ticket. After that the "
     "prize is treated as unclaimed and goes to the PCSO charity fund. Do not wait until the last "
     "week."),
    ("Go to the right office",
     "Small prizes are paid at authorised lotto outlets and PCSO branches. Larger amounts are "
     "processed at a PCSO branch, and the largest prizes, jackpots in particular, are processed at "
     "the PCSO main office. The threshold for each step is set by PCSO and does change, so ask at the "
     "branch or check pcso.gov.ph before travelling."),
    ("Bring valid identification",
     "A valid government-issued ID is required. For a prize claimed on behalf of someone else, PCSO "
     "requires an authorisation and the ID of both people. Bring the winning ticket itself. A photo "
     "or a screenshot is not a ticket."),
    ("Expect validation time for a jackpot",
     "A jackpot claim is verified before it is paid: the ticket is validated against the draw record "
     "and the winner completes PCSO paperwork. Consolation prizes are settled much faster. PCSO "
     "announces the actual payout schedule for each jackpot case."),
    ("Tax is withheld on larger prizes",
     "Under the TRAIN tax reform, lotto winnings above the threshold set in law carry a 20% final "
     "tax, which is withheld before the prize is released. Smaller prizes are paid without "
     "withholding. The exact threshold and treatment are set by law and applied by PCSO, so treat the "
     "amount on the PCSO advice as the authoritative figure."),
]

CLAIM_PUBLICITY = (
    "PCSO publishes jackpot winners with their identity concealed, and the agency has said it will "
    "disclose a winner&rsquo;s name only when legally compelled. If you win, you are not required to "
    "speak to the press, and there is no obligation to post the ticket or the cheque on social media. "
    "Photographs of tickets are the most common way a claim is compromised before it is paid."
)

CLAIM_WARN = (
    "No legitimate PCSO process asks a winner to pay an advance fee, a processing fee or a tax deposit "
    "before a prize is released, and no legitimate process asks for the ticket to be handed to a "
    "private individual. If someone claims you have won a prize you never played for, it is not a "
    "PCSO prize."
)

CLAIM_FAQ = [
    ("How long do I have to claim a PCSO prize?",
     "One year from the draw date printed on the ticket. Unclaimed prizes after that period go to the "
     "PCSO charity fund."),
    ("Where do I claim a PCSO prize?",
     "Small prizes at authorised lotto outlets and PCSO branches; larger prizes at a PCSO branch; the "
     "largest prizes and jackpots at the PCSO main office. The thresholds are set by PCSO, so confirm "
     "the current rule at the branch or on pcso.gov.ph before you travel."),
    ("What do I need to bring?",
     "The winning ticket itself and a valid government-issued ID. PCSO also asks winners to sign the "
     "back of the ticket."),
    ("Is a PCSO prize taxed?",
     "Prizes above the threshold set in law carry a 20% final tax, withheld before payout. The "
     "threshold and the treatment are set by law and applied by PCSO."),
    ("What happens if I lose the ticket?",
     "A lost ticket cannot be claimed. The ticket is the only proof of the play, which is why PCSO "
     "advises winners to sign it and keep it safe."),
    ("Can someone else claim my prize?",
     "Yes, with a written authorisation and the identification of both the winner and the "
     "representative. PCSO decides what it accepts for a specific claim."),
]

# ---------------------------------------------------------------------------
# Homepage long-form sections (added in the second build)
# ---------------------------------------------------------------------------

HOME_SECTIONS = [
    ("What is actually drawn each day", [
        "Nine PCSO games appear on this board. Two of them are drawn three times a day and seven are "
        "drawn once. Swertres, also called 3D Lotto, draws three digits from 0 to 9 at 2:00 PM, "
        "5:00 PM and 9:00 PM. EZ2, also called 2D Lotto, draws two numbers from 1 to 31 at the same "
        "three times. Between them that is six digit-game results every day, seven days a week.",
        "The six-number games (Ultra Lotto 6/58, Grand Lotto 6/55, Super Lotto 6/49, Mega Lotto 6/45 "
        "and Lotto 6/42) each draw once, at 9:00 PM, on three days a week. 6D Lotto and 4D Lotto also "
        "draw once a day, at 9:00 PM, on their own three days. Because the evening hour carries most "
        "of the board, the 9:00 PM block is the single busiest moment for results traffic in the "
        "Philippines, and it is the moment this page is rebuilt most often.",
    ]),
    ("Fixed prizes and shared jackpots are not the same thing", [
        "Digit games pay a fixed amount per play. A Swertres Straight hit on a P10 play pays P4,500, "
        "and EZ2 Straight pays P4,000, whatever the draw and however many other players win. Those "
        "rates are printed on the ticket and do not move with ticket sales. That is why the digit-game "
        "panels on this site show a prize and a winner count but never a &ldquo;jackpot&rdquo;.",
        "The six-number games work the other way around. The jackpot is pari-mutuel: the pool is "
        "divided equally between all tickets that match all six numbers. If two tickets win, each gets "
        "half. If nobody wins, the pool rolls over and the next draw advertises a larger amount. The "
        "figure we publish is the amount PCSO announced for that specific draw, not a projection of "
        "what it might reach.",
    ]),
    ("What the winner count tells you", [
        "The winner count next to each result is the number of tickets PCSO paid for that draw, not the "
        "number of people who checked the result. For digit games a single player can hold several "
        "winning tickets, and for the lotto games a winner count above one means the jackpot was "
        "shared. A count of zero on a lotto draw means the jackpot rolled over.",
        "We republish the announced figure as it stands. If PCSO later revises a count, the correction "
        "appears on the draw-date page for that day, which is the permanent record for the result.",
    ]),
    ("How quickly a result reaches this page", [
        "Digit-game results are published by PCSO within minutes of the draw, and the six-number "
        "results follow once the draw is validated. Our update job runs through the drawing window and "
        "pulls the official pages repeatedly, so a result usually appears here within half an hour of "
        "release, and the 9:00 PM block is refreshed most often.",
        "When a draw has not been released, the page says Pending and shows the most recent result we "
        "hold with its own date attached. We never move an older combination into today&rsquo;s slot "
        "to make the board look complete. A result that looks current but is a day old is worse than "
        "no result at all.",
    ]),
    ("Reading the archive", [
        "Every draw since January 2024 has its own date page under /result/, one page per day, listing "
        "all nine games drawn that day with their combinations, prizes and winner counts. Month pages "
        "list the draw dates in that month, and each date page links to the days around it, so a "
        "specific date is three clicks from anywhere on the site.",
        "Date pages are the permanent record: the numbers do not change once published, so a link to a "
        "date is a link to the result itself. That is also why the same draw can be cited from a "
        "game page, a month page and the archive without any of them disagreeing.",
    ]),
    ("Hearing numbers are not results", [
        "Hearing is the local word for combinations players pass around before a draw. They spread "
        "through group chats and social posts, and by the evening the same three digits look like a "
        "consensus. They have no statistical standing: every draw is independent, so a digit that has "
        "been missing for a week is not &ldquo;due&rdquo;, and a digit that has appeared often is not "
        "&ldquo;hot&rdquo; in any predictive sense.",
        "We keep a separate hearing page that shows a plain frequency count of recent draws and two "
        "sample combinations built from it, labelled as unofficial at the top and at the panel. "
        "Hearing numbers never appear on a result page, and a hearing number is never presented as an "
        "official combination.",
    ]),
]

HOME_FAQ_EXTRA = [
    ("Which PCSO game has the biggest jackpot?",
     "Ultra Lotto 6/58 carries the largest advertised minimum jackpot of the six-number games, "
     "followed by Grand Lotto 6/55, Super Lotto 6/49, Mega Lotto 6/45 and Lotto 6/42. The actual "
     "amount for a given draw is the figure PCSO announces for that draw."),
    ("How many PCSO draws happen in one day?",
     "Six digit-game draws (Swertres and EZ2 at 2:00 PM, 5:00 PM and 9:00 PM), plus the 9:00 PM "
     "lotto, 6D and 4D draws on the days those games are scheduled."),
    ("Do you post results on holidays?",
     "Draws run daily for Swertres and EZ2, and on their scheduled days for the other games. If PCSO "
     "suspends a draw, the date page for that day simply has no result for the affected game."),
    ("Can I see only the 9PM result?",
     "Yes. Swertres and EZ2 each have a dedicated 9PM page that lists only the evening draws, so you "
     "do not have to sort through the 2:00 PM and 5:00 PM results."),
]

# ---------------------------------------------------------------------------
# EZ2 hearing page
# ---------------------------------------------------------------------------

EZ2_HEARING_PARAS = [
    "EZ2 hearing works the same way as Swertres hearing: two numbers from 1 to 31 get passed around "
    "before the draw, and by the evening they look like a prediction. They are not. The table below is "
    "a count of what has actually been drawn in recent EZ2 draws, nothing more.",
    "Two things make EZ2 pairs feel more predictable than they are. The range is small, 31 numbers "
    "against Swertres&rsquo;s ten digits, so repeats look frequent, and the same number can appear "
    "twice in one draw. Neither changes the odds of the next draw: each of the 31 numbers is drawn "
    "independently every time.",
    "If you follow hearing numbers, treat them as entertainment. The official pair for today is on the "
    "EZ2 result page, and it appears only after PCSO releases the draw.",
]

EZ2_HEARING_FAQ = [
    ("Is EZ2 hearing the same as a prediction?",
     "No. Hearing is a set of numbers players exchange before a draw. It is not computed from the "
     "draw mechanism and it has no predictive power."),
    ("Does a number that has not come out for a while become due in EZ2?",
     "No. Each draw is independent. The frequency table on this page is a record of past draws, not a "
     "forecast."),
    ("How many EZ2 draws are counted on this page?",
     "The last 120 EZ2 draws, which is 40 days of 2:00 PM, 5:00 PM and 9:00 PM results."),
]


# ---------------------------------------------------------------------------
# Extra copy for each game result page (keeps the nine pages distinct)
# ---------------------------------------------------------------------------

RESULT_NOTES = {
    "swertres": [
        "This page carries every Swertres draw we hold for the current day, newest first, plus the "
        "last forty-five draws in a table so a number can be traced back without opening the archive. "
        "Each draw keeps its own prize and winner count, because the three daily draws settle "
        "independently.",
        "Swertres pays fixed rates rather than a shared pool: a Straight hit on a P10 play pays P4,500 "
        "in every slot, which is why the table shows the same prize column for most draws. The winner "
        "count moves a lot between slots. An afternoon draw and an evening draw rarely pay the same "
        "number of tickets.",
    ],
    "ez2": [
        "EZ2 results are pairs drawn from 1 to 31, three times a day. The table below lists the most "
        "recent draws with their date, prize and winner count, so the same pair appearing twice in a "
        "week is visible at a glance rather than buried in the archive.",
        "A Straight hit pays P4,000 per P10 play and Rambol pays P2,000, both fixed by PCSO. Because "
        "the pool is fixed, a draw with many winners pays exactly the same rate as a draw with one, "
        "unlike the six-number games, where the jackpot is divided between winning tickets.",
    ],
    "6-58": [
        "Ultra Lotto 6/58 is drawn on Tuesday, Friday and Sunday at 9:00 PM. It carries the largest "
        "advertised minimum jackpot of the PCSO games, and the amount shown here is the figure PCSO "
        "announced for the draw, not a projection of what the next one might reach.",
        "The jackpot is pari-mutuel: every ticket matching all six numbers shares the pool equally. "
        "Matching five or four numbers shares a fixed prize pool with the other winners at that level, "
        "and matching three pays a fixed amount, and that is why a draw with no jackpot winner still "
        "has a winner count on this page.",
    ],
    "6-55": [
        "Grand Lotto 6/55 runs on Monday, Wednesday and Saturday at 9:00 PM. The draw is the second "
        "largest of the six-number games by advertised minimum jackpot, and the table below keeps the "
        "recent results together with the announced prize for each one.",
        "If nobody matches all six numbers the jackpot rolls over into the next scheduled draw, so the "
        "advertised amount climbs across several draws before it is won. A winner count of zero in the "
        "table is that rollover, not a missing result.",
    ],
    "6-49": [
        "Super Lotto 6/49 is drawn on Tuesday, Thursday and Sunday at 9:00 PM. Six numbers are drawn "
        "from 1 to 49, and the jackpot is shared between every ticket that matches all six.",
        "The recent results below show the announced jackpot and the number of jackpot winners for "
        "each draw. Where the winner count is above one, the announced amount was divided between "
        "them rather than paid in full to each ticket.",
    ],
    "6-45": [
        "Mega Lotto 6/45 is drawn on Monday, Wednesday and Friday at 9:00 PM. It is one of the two "
        "mid-range six-number games, and its jackpot behaves the same way as the others: pari-mutuel, "
        "shared among all six-number tickets, and rolled over when nobody wins.",
        "The table lists the recent draws in date order with the prize and winner count PCSO "
        "announced. Consolation prizes for matching five or four numbers come from fixed prize pools "
        "shared between winners, and matching three pays a fixed amount; the figures are listed on "
        "the prizes page for this game.",
    ],
    "6-42": [
        "Lotto 6/42 is the oldest of the six-number games and draws on Tuesday, Thursday and Saturday "
        "at 9:00 PM. It has the lowest advertised minimum jackpot of the five and, in exchange, the "
        "smallest number pool.",
        "Jackpot amounts shown here are the announced figures for each draw. When the jackpot is won "
        "by more than one ticket, the amount is split and the winner count on this page records how "
        "many tickets shared it.",
    ],
    "6d": [
        "6D Lotto draws six digits from 0 to 9 on Tuesday, Thursday and Saturday at 9:00 PM. Because "
        "each position is drawn independently, repeated digits such as 3-3-8-1-3-0 are ordinary "
        "results, not irregularities.",
        "6D pays fixed prizes per play rather than a shared jackpot, so the prize column on this page "
        "stays the same from draw to draw while the winner count changes with ticket sales.",
    ],
    "4d": [
        "4D Lotto draws four digits from 0 to 9 on Monday, Wednesday and Friday at 9:00 PM. It is the "
        "shortest of the digit games and settles on the exact order of the four digits.",
        "Prizes are fixed per play, which is why this page shows a prize figure with every result "
        "rather than a jackpot that moves. The winner count is the number of tickets PCSO paid for "
        "that draw.",
    ],
}


# ---------------------------------------------------------------------------
# Batch 3: long-tail landing pages (built from the confirmed keyword map)
# ---------------------------------------------------------------------------

# Names searchers use instead of the official game name. Kept short on purpose:
# the point is to match the alias without duplicating the result page.
GAME_ALIASES = {
    "6-58": "Ultra Lotto 6/58",
    "6-55": "Grand Lotto 6/55",
    "6-49": "Super Lotto 6/49",
    "6-45": "Mega Lotto 6/45",
}

# Aggregated pages for the three daily draw slots. Swertres and EZ2 are drawn at
# all three; the six-number Lotto games, 6D and 4D only run at 9:00 PM.
SLOT_AGG = {
    "9pm": {
        "desc": "All PCSO 9PM results in one place: Swertres, EZ2 and tonight's Lotto games with numbers, prize and winner count. Updated every night after the draws.",
        "path": "/9pm-lotto-result-today/",
        "title": "9PM Lotto Result Today: All PCSO 9PM Draws",
        "h1": "9PM Lotto Result Today",
        "lede": "Every PCSO game drawn at 9:00 PM in one place: Swertres and EZ2 every night, plus "
                "whichever Lotto games are scheduled for the evening. Winning numbers, announced "
                "prize and winner count, published in Philippine time.",
        "intro": [
            "The 9:00 PM slot is the busiest draw of the Philippine day. Swertres and EZ2 run in it "
            "every single night, and the six-number Lotto games are staggered across the week on top of "
            "them, so on most evenings between five and seven separate results come out within a few "
            "minutes of each other. This page collects all of them instead of sending you from one "
            "game page to the next.",
            "Which Lotto games appear here depends on the weekday. Ultra Lotto 6/58 runs Tuesday, "
            "Friday and Sunday; Grand Lotto 6/55 runs Monday, Wednesday and Saturday; Super Lotto "
            "6/49 runs Tuesday, Thursday and Sunday; Mega Lotto 6/45 runs Monday, Wednesday and "
            "Friday; Lotto 6/42 runs Tuesday, Thursday and Saturday; 6D runs Tuesday, Thursday and "
            "Saturday; and 4D runs Monday, Wednesday and Friday. If a game is not on tonight's list, "
            "it is not drawn tonight, so the numbers are not missing.",
            "Results are published as PCSO releases them. A game that has not been drawn yet is shown "
            "as pending with the date of its last released draw underneath, so an old result never "
            "sits where tonight's numbers should be. Prize amounts are the announced figures for that "
            "draw, and a winner count of zero on a jackpot game means the prize rolled over rather "
            "than that the draw was void.",
        ],
        "faq": [
            ("What time is the 9PM PCSO draw?",
             "The 9:00 PM draw is held nightly in Philippine time (UTC+8). Swertres and EZ2 are drawn "
             "every night at that slot, and the Lotto games scheduled for that weekday are drawn in "
             "the same window. Results usually reach this page within minutes of the draw."),
            ("Which games are drawn at 9PM tonight?",
             "Swertres and EZ2 every night. On top of those: 6/58 on Tuesday, Friday and Sunday; 6/55 "
             "on Monday, Wednesday and Saturday; 6/49 on Tuesday, Thursday and Sunday; 6/45 on Monday, "
             "Wednesday and Friday; 6/42 and 6D on Tuesday, Thursday and Saturday; 4D on Monday, "
             "Wednesday and Friday."),
            ("Why is a game I expected missing from this page?",
             "Two reasons only: it is not scheduled to draw tonight, or PCSO has not released the "
             "result yet. In both cases the page never substitutes last week's numbers. A pending "
             "game stays pending and shows when it was last drawn."),
            ("Are the 9PM results on this page official?",
             "The winning combinations, prizes and winner counts are republished from the official "
             "PCSO result pages. Luminavale is an independent site and is not affiliated with PCSO, so "
             "confirm with PCSO before claiming a prize."),
            ("Can I see just one game's 9PM result?",
             "Yes. Swertres and EZ2 each have their own 9PM page, and every Lotto game has a result "
             "page that carries its latest draw plus recent history. This page links to all of them."),
        ],
    },
    "5pm": {
        "desc": "5PM lotto draw results today: Swertres and EZ2 with prizes and winner counts, plus two weeks of afternoon draws in Philippine time.",
        "path": "/5pm-lotto-result-today/",
        "title": "5PM Lotto Results Today: Swertres 3D & EZ2 2D",
        "h1": "5PM Lotto Result Today",
        "lede": "The 5:00 PM Swertres and EZ2 results, with the announced prize and winner count for "
                "each draw and the last two weeks of late-afternoon results underneath.",
        "intro": [
            "The 5:00 PM draw is the middle of the three daily digit draws. Only two games run in it, "
            "Swertres (3D Lotto) and EZ2 (2D Lotto), because the six-number Lotto games, 6D and 4D "
            "are all settled in the evening slot. That makes this the shortest results page of the "
            "day: two combinations, two prize figures, two winner counts.",
            "Because a 5:00 PM ticket is settled against the 5:00 PM draw and nothing else, the draw "
            "time printed on the ticket matters more than the date. A Swertres play bought for the "
            "late-afternoon draw does not win on the 9:00 PM numbers, even though both are drawn on "
            "the same day. This page keeps the slot separate for exactly that reason.",
            "Both games pay fixed amounts per ten-peso play rather than a shared jackpot, so the "
            "prize column changes only when PCSO changes the prize matrix. The winner count is the "
            "number of tickets paid for that specific draw. If a draw has not been released yet, the "
            "card says pending and shows the last released result instead of guessing.",
        ],
        "faq": [
            ("What time is the 5PM PCSO draw?",
             "5:00 PM Philippine time, every day. Swertres and EZ2 are the only games drawn in this "
             "slot; the Lotto games and 6D/4D are drawn at 9:00 PM on their scheduled days."),
            ("Does a 5PM ticket win on the 9PM result?",
             "No. Each draw settles separately. A ticket printed for the 5:00 PM draw is checked "
             "against the 5:00 PM numbers only, even though the same game is drawn again later "
             "that evening."),
            ("How much does a 5PM Swertres or EZ2 win pay?",
             "Both are fixed-prize games on a ten-peso play. A straight Swertres hit pays P4,500 and a "
             "straight EZ2 hit pays P4,000 at the standard rate; Rambolito and Rambol pay less because "
             "they cover more than one order. The ticket and the PCSO prize matrix prevail."),
            ("Why are there no Lotto results on this page?",
             "Because no six-number game is drawn at 5:00 PM. Lotto games, 6D and 4D all run in the "
             "9:00 PM slot, and their results are collected on the 9PM page."),
        ],
    },
    "2pm": {
        "desc": "PCSO midday result today: the 2PM Swertres and EZ2 results with prizes and winner counts, plus recent midday draws in Philippine time.",
        "path": "/2pm-lotto-result-today/",
        "title": "PCSO Midday Result Today: 2PM Swertres 3D & EZ2 2D",
        "h1": "PCSO Midday Result Today (2PM)",
        "lede": "The 2:00 PM Swertres and EZ2 results for today, with prizes, winner counts and recent "
                "midday draws in Philippine time.",
        "intro": [
            "The 2:00 PM draw opens the PCSO day. Swertres and EZ2 are drawn in it every afternoon, and "
            "nothing else is: the six-number Lotto games, 6D and 4D all wait for the 9:00 PM slot. If "
            "you are checking a ticket bought over lunch, these are the only two results that apply.",
            "Midday results are the ones most often checked in a hurry, so this page keeps the essentials "
            "at the top: the winning combination for each game, the announced prize for a standard "
            "ten-peso play and the number of tickets paid. The history table below covers the recent "
            "2:00 PM draws so you can compare a number against its own slot instead of against the "
            "evening draw.",
            "One detail worth repeating: Swertres and EZ2 settle per slot. A 2:00 PM play is checked "
            "against the 2:00 PM numbers only. The fact that the same three digits or two numbers may "
            "come out again at 5:00 PM or 9:00 PM has no effect on a midday ticket, and each draw is "
            "independent of the ones before it.",
        ],
        "faq": [
            ("What time is the 2PM PCSO draw?",
             "2:00 PM Philippine time, daily. Swertres (3D Lotto) and EZ2 (2D Lotto) are drawn in this "
             "slot; no other PCSO game runs at midday."),
            ("When do the 2PM results appear?",
             "Usually within minutes of the draw. If PCSO has not released them yet, this page marks "
             "the game as pending and keeps the last released 2:00 PM result below it rather than "
             "showing an older number as if it were today's."),
            ("Is the 2PM result the same as the 9PM result?",
             "No. They are separate draws with separate winning combinations, even for the same game on "
             "the same day. Only the 2:00 PM numbers settle a 2:00 PM ticket."),
            ("Where can I see the other slots?",
             "The 5PM and 9PM pages cover the later draws, and each game has its own result page with "
             "the full day, the prize table and the draw schedule."),
        ],
    },
}

BY_DATE_COPY = {
    "desc": "Pick any draw date and see every PCSO result released that day. Complete archive from January 2024 to today. Every date lists all nine games.",
    "path": "/pcso-lotto-results-by-date/",
    "title": "PCSO Lotto Results by Date: Full Archive",
    "h1": "PCSO Lotto Results by Date",
    "lede": "Pick any draw date and see every PCSO result released that day: Swertres, EZ2, and the "
            "Lotto games scheduled for it. The full archive runs from January 2024 to today.",
    "intro": [
        "Results are easier to find by date than by game when you are holding an old ticket or checking "
        "what came out on a particular evening. This page is the date-first way into the archive: every "
        "date we hold is listed below, newest first, and each one opens a page with all the games drawn "
        "that day in one place.",
        "The archive starts on 2 January 2024, the first date covered by our source data, and runs to "
        "the most recent released draw. Fridays and weekends carry more results than midweek days "
        "because the six-number Lotto games are staggered across the week, while Swertres and EZ2 are "
        "drawn three times every single day, so no date in the archive has fewer than six results.",
        "Each date page lists the winning combination, the announced prize and the number of winners "
        "for every game drawn that day, grouped by draw time. The page also links to the day before, "
        "the day after and the same weekday in the previous week, which is the fastest way to walk "
        "backwards through a week of results. If a game did not draw on a date, its card is absent "
        "rather than filled with an older number.",
    ],
    "faq": [
        ("How far back do the results go?",
         "The archive begins on 2 January 2024 and runs to the latest released draw. Every date in "
         "that range has its own page, including dates when only the daily digit games were drawn."),
        ("How do I find the result for a specific date?",
         "Open the year, then the month, then the date. Each month page lists its draw dates newest "
         "first, and each date page shows every game drawn that day with prizes and winner counts."),
        ("Why does a date show fewer games than another date?",
         "The six-number Lotto games, 6D and 4D do not draw every day. They run on fixed weekdays, so a "
         "Tuesday carries a different set of games than a Wednesday. Swertres and EZ2 are the only "
         "games present on every single date."),
        ("Can I see results for a date before 2024?",
         "Not on this site. The archive is limited to the dates our source data covers, and we do not "
         "fill earlier dates with reconstructed or estimated numbers."),
    ],
}

GAME_HISTORY_COPY = {
    "swertres": {
        "desc": "Every Swertres draw in the archive, newest first: 2PM, 5PM and 9PM combinations for each draw day since January 2024. Updated daily after each draw.",
        "path": "/swertres-result-history/",
        "title": "Swertres (3D) Result History: Every Draw Since 2024",
        "h1": "Swertres Result History",
        "lede": "Every Swertres (3D Lotto) draw we hold, newest first, one row per day with the 2:00 PM, "
                "5:00 PM and 9:00 PM combinations side by side.",
        "intro": [
            "Swertres is drawn three times a day, every day, which makes it the fastest-moving game PCSO "
            "runs. That is also why its history is long: the archive below covers more than a thousand "
            "draw days and three thousand separate draws, and it is arranged by day rather than by draw "
            "so a single line shows what came out at midday, in the late afternoon and in the evening.",
            "The table is ordered newest first. Each date links to the day's full result page, where "
            "every game drawn that day appears together with prizes and winner counts. The month index "
            "above the table jumps straight to a given month, which is quicker than scrolling when you "
            "are looking for a date from a year ago.",
            "A note on reading the numbers: repeated digits such as 7-7-7 are ordinary Swertres results, "
            "not anomalies. Each of the three positions is drawn independently from 0 to 9. Past "
            "frequency says nothing about the next draw, so the counts in the summary above describe "
            "what already happened and are not a forecast.",
        ],
        "faq": [
            ("How many Swertres draws are in this archive?",
             "Every draw from 2 January 2024 to the latest released result: three draws for each draw "
             "day, at 2:00 PM, 5:00 PM and 9:00 PM Philippine time. The exact totals are printed above "
             "the table and update with each build."),
            ("How is this history page organized?",
             "One row per draw day, newest first, with the three daily slots in separate columns. Each "
             "date links to that day's page, which lists Swertres alongside EZ2 and any Lotto games "
             "drawn the same evening."),
            ("Can I use this history to predict the next Swertres result?",
             "No. Each draw is independent, and a digit that has appeared often is not more likely to "
             "appear again. The history is a record of released results, not a forecasting tool."),
            ("Where is today's Swertres result?",
             "On the Swertres result page, which also carries the latest draw, the prize table and the "
             "draw schedule. Today's numbers appear there as soon as PCSO releases them."),
        ],
    },
    "6-49": {
        "desc": "Every Super Lotto 6/49 draw on file since January 2024, newest first, with winning numbers, announced jackpot and winner count. Updated after each draw.",
        "path": "/6-49-lotto-result-history/",
        "title": "6/49 Lotto Result History: Super Lotto Archive",
        "h1": "6/49 Lotto Result History",
        "lede": "Every Super Lotto 6/49 draw in the archive, newest first, with the announced jackpot and "
                "the number of winners for each draw.",
        "intro": [
            "Super Lotto 6/49 is drawn on Tuesday, Thursday and Sunday at 9:00 PM, which works out to "
            "roughly three draws a week. The archive below lists every one of them from January 2024 to "
            "the latest released result, newest first, with the jackpot as announced and the number of "
            "tickets that matched all six numbers.",
            "The winner count is the column worth watching on this game. A zero means nobody matched all "
            "six, so the jackpot rolled over into the next scheduled draw and the advertised amount grew. "
            "A number above zero means the prize was won and shared between that many tickets, and the "
            "next draw restarted from the game's minimum jackpot.",
            "Search engines and social posts often refer to this game as Super Lotto, 6/49 Lotto or "
            "simply 649. They are the same game and the same draw. The month index above jumps to a "
            "given month, and every date links to the full page for that day, where the result sits "
            "alongside whatever else was drawn that evening.",
        ],
        "faq": [
            ("How often is 6/49 drawn?",
             "Three times a week: Tuesday, Thursday and Sunday at 9:00 PM Philippine time. There is no "
             "Monday, Wednesday, Friday or Saturday 6/49 draw."),
            ("What happens when nobody wins 6/49?",
             "The jackpot rolls over into the next scheduled draw, so the advertised amount climbs across "
             "consecutive draws until it is won. In the history table those draws show a winner count of "
             "zero."),
            ("Is 6/49 the same as Super Lotto?",
             "Yes. Super Lotto 6/49 is the official name and 6/49 Lotto is how most players and search "
             "engines refer to it. The draw and the prize structure are identical."),
            ("How many 6/49 draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result. The exact count is printed "
             "above the table and is recalculated on every build, so it never drifts from the data."),
        ],
    },
    "ez2": {
        "desc": "Every EZ2 (2D Lotto) draw in the archive, newest first: 2PM, 5PM and 9PM pairs for each draw day since January 2024. Updated daily after each draw.",
        "path": "/ez2-result-history/",
        "title": "EZ2 Result History: Every 2D Draw Since 2024",
        "h1": "EZ2 Result History",
        "lede": "Every EZ2 (2D Lotto) draw we hold, newest first, one row per day with the 2:00 PM, "
                "5:00 PM and 9:00 PM pairs side by side.",
        "intro": [
            "EZ2 is drawn three times a day, every day, alongside Swertres, so its archive grows by "
            "three results a day. Each EZ2 result is a pair of numbers from 1 to 31, and the same "
            "number can appear twice in one pair. The table below is arranged by day rather than by "
            "draw, so one line shows the midday, late-afternoon and evening pairs together.",
            "The month index above the table jumps straight to a given month, and every date links to "
            "that day's full result page, where EZ2 appears with Swertres and any Lotto games drawn "
            "the same evening. The frequency summary counts how often each number from 1 to 31 has "
            "appeared across the whole archive.",
            "Past frequency says nothing about the next draw: each pair is drawn independently, and a "
            "number that has appeared often is not more likely to appear again. This page is a record "
            "of released results, not a forecast.",
        ],
        "faq": [
            ("How many EZ2 draws are in this archive?",
             "Every draw from 2 January 2024 to the latest released result: three draws for each draw "
             "day, at 2:00 PM, 5:00 PM and 9:00 PM Philippine time. The exact totals are printed above "
             "the table and update with each build."),
            ("Can the same number appear twice in an EZ2 result?",
             "Yes. The two EZ2 numbers are drawn from 1 to 31 and can repeat, so a pair such as 7-7 is "
             "an ordinary result."),
            ("How is this EZ2 history page organized?",
             "One row per draw day, newest first, with the three daily slots in separate columns. Each "
             "date links to that day's page with the full set of PCSO results."),
            ("Where is today's EZ2 result?",
             "On the EZ2 result page, which carries the latest 2PM, 5PM and 9PM pairs as soon as PCSO "
             "releases them, plus the prize table and draw schedule."),
        ],
    },
    "6-58": {
        "desc": "Every Ultra Lotto 6/58 draw on file since January 2024, newest first, with winning numbers, announced jackpot and winner count. Updated after each draw.",
        "path": "/6-58-lotto-result-history/",
        "title": "6/58 Lotto Result History: Ultra Lotto Archive",
        "h1": "6/58 Lotto Result History",
        "lede": "Every Ultra Lotto 6/58 draw in the archive, newest first, with the announced jackpot "
                "and the number of winners for each draw.",
        "intro": [
            "Ultra Lotto 6/58 is drawn on Tuesday, Friday and Sunday at 9:00 PM and carries the largest "
            "jackpot of any PCSO game. The archive below lists every draw from January 2024 to the "
            "latest released result, newest first, with the jackpot as announced and the number of "
            "tickets that matched all six numbers from 1 to 58.",
            "A winner count of zero means the jackpot rolled over into the next scheduled draw, which "
            "is how the 6/58 prize climbs into the hundreds of millions of pesos. When the count is "
            "above zero the jackpot was won and shared, and the next draw restarted from the minimum.",
            "Ultra Lotto, 6/58 Lotto and 658 are the same game and the same draw. The month index "
            "above jumps to a given month, and every date links to the full page for that day.",
        ],
        "faq": [
            ("How often is 6/58 drawn?",
             "Three times a week: Tuesday, Friday and Sunday at 9:00 PM Philippine time."),
            ("What is the biggest 6/58 jackpot in this archive?",
             "The largest announced jackpot in the archive is printed in the summary on this page, with "
             "the date it was offered. Amounts are the announced figures in the official draw record."),
            ("Is 6/58 the same as Ultra Lotto?",
             "Yes. Ultra Lotto 6/58 is the official name and 6/58 Lotto is how most players refer to it."),
            ("How many 6/58 draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result. The exact count is printed "
             "above the table and is recalculated on every build."),
        ],
    },
    "6-55": {
        "desc": "Every Grand Lotto 6/55 draw on file since January 2024, newest first, with winning numbers, announced jackpot and winner count. Updated after each draw.",
        "path": "/6-55-lotto-result-history/",
        "title": "6/55 Lotto Result History: Grand Lotto Archive",
        "h1": "6/55 Lotto Result History",
        "lede": "Every Grand Lotto 6/55 draw in the archive, newest first, with the announced jackpot "
                "and the number of winners for each draw.",
        "intro": [
            "Grand Lotto 6/55 is drawn on Monday, Wednesday and Saturday at 9:00 PM. Six numbers are "
            "drawn from 1 to 55, and the archive below lists every draw from January 2024 to the "
            "latest released result, newest first, with the announced jackpot and winner count.",
            "The winner column shows whether the jackpot was paid out or rolled over: zero means "
            "nobody matched all six numbers, so the prize carried into the next scheduled draw. A "
            "number above zero means the jackpot was won and shared between that many tickets.",
            "Grand Lotto, 6/55 Lotto and 655 are the same game. Use the month index above the table to "
            "jump to a given month; every date links to that day's complete result page.",
        ],
        "faq": [
            ("How often is 6/55 drawn?",
             "Three times a week: Monday, Wednesday and Saturday at 9:00 PM Philippine time."),
            ("What happens when nobody wins 6/55?",
             "The jackpot rolls over into the next scheduled draw. In the history table those draws "
             "show a winner count of zero."),
            ("Is 6/55 the same as Grand Lotto?",
             "Yes. Grand Lotto 6/55 is the official name; the draw and prize structure are identical."),
            ("How many 6/55 draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result, counted exactly above the "
             "table on every build."),
        ],
    },
    "6-45": {
        "desc": "Every Mega Lotto 6/45 draw on file since January 2024, newest first, with winning numbers, announced jackpot and winner count. Updated after each draw.",
        "path": "/6-45-lotto-result-history/",
        "title": "6/45 Lotto Result History: Mega Lotto Archive",
        "h1": "6/45 Lotto Result History",
        "lede": "Every Mega Lotto 6/45 draw in the archive, newest first, with the announced jackpot "
                "and the number of winners for each draw.",
        "intro": [
            "Mega Lotto 6/45 is drawn on Monday, Wednesday and Friday at 9:00 PM, with six numbers "
            "drawn from 1 to 45. The archive below lists every draw from January 2024 to the latest "
            "released result, newest first, together with the announced jackpot and the number of "
            "tickets that matched all six numbers.",
            "Because the number pool is smaller than the other six-number games, the 6/45 jackpot is "
            "won more often, and the winner column shows that pattern clearly: zero for a rollover, "
            "one or more when the prize was paid out and the next draw restarted from the minimum.",
            "Mega Lotto, 6/45 Lotto and 645 are the same game and the same draw. The month index above "
            "jumps to a given month, and every date links to the full page for that day.",
        ],
        "faq": [
            ("How often is 6/45 drawn?",
             "Three times a week: Monday, Wednesday and Friday at 9:00 PM Philippine time."),
            ("What happens when nobody wins 6/45?",
             "The jackpot rolls over into the next scheduled draw, so the advertised amount grows until "
             "a ticket matches all six numbers."),
            ("Is 6/45 the same as Mega Lotto?",
             "Yes. Mega Lotto 6/45 is the official name and 6/45 Lotto is the common short form."),
            ("How many 6/45 draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result. The exact count is printed "
             "above the table."),
        ],
    },
    "6-42": {
        "desc": "Every Lotto 6/42 draw on file since January 2024, newest first, with winning numbers, announced jackpot and winner count. Updated after each draw.",
        "path": "/6-42-lotto-result-history/",
        "title": "6/42 Lotto Result History: Full Draw Archive",
        "h1": "6/42 Lotto Result History",
        "lede": "Every Lotto 6/42 draw in the archive, newest first, with the announced jackpot and "
                "the number of winners for each draw.",
        "intro": [
            "Lotto 6/42 is drawn on Tuesday, Thursday and Saturday at 9:00 PM, with six numbers drawn "
            "from 1 to 42: the smallest pool of the six-number PCSO games. The archive below lists "
            "every draw from January 2024 to the latest released result, newest first, with the "
            "announced jackpot and winner count for each draw.",
            "A winner count of zero means the jackpot rolled over into the next scheduled draw. With "
            "the smaller pool, 6/42 jackpots are hit comparatively often, so the table shows regular "
            "resets back to the minimum jackpot after a win.",
            "The month index above the table jumps to a given month, and every date links to that "
            "day's full result page, where 6/42 sits alongside the other games drawn that evening.",
        ],
        "faq": [
            ("How often is 6/42 drawn?",
             "Three times a week: Tuesday, Thursday and Saturday at 9:00 PM Philippine time."),
            ("What happens when nobody wins 6/42?",
             "The jackpot rolls over into the next scheduled draw. Those draws show a winner count of "
             "zero in the history table."),
            ("How many 6/42 draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result, counted exactly above the "
             "table on every build."),
            ("Where is today's 6/42 result?",
             "On the 6/42 result page, updated after the 9:00 PM draw on scheduled days."),
        ],
    },
    "6d": {
        "desc": "Every 6D Lotto draw on file since January 2024, newest first, with the winning six-digit combination, prize and winner count. Updated after each draw.",
        "path": "/6d-lotto-result-history/",
        "title": "6D Lotto Result History: Full Draw Archive",
        "h1": "6D Lotto Result History",
        "lede": "Every 6D Lotto draw in the archive, newest first, with the winning six-digit "
                "combination, the announced prize and the winner count.",
        "intro": [
            "6D Lotto is drawn on Tuesday, Thursday and Saturday at 9:00 PM. The winning combination "
            "is six digits, each from 0 to 9, and digits can repeat. The archive below lists every "
            "draw from January 2024 to the latest released result, newest first.",
            "Unlike the six-number lotto games, 6D pays from a fixed prize structure rather than a "
            "rolling jackpot, so the prize column changes far less from draw to draw. The winner count "
            "shows how many tickets matched the full combination in exact order.",
            "The frequency summary counts each digit across every position of every draw on file. Past "
            "counts describe what already happened; each draw is independent and no digit is due.",
        ],
        "faq": [
            ("How often is 6D Lotto drawn?",
             "Three times a week: Tuesday, Thursday and Saturday at 9:00 PM Philippine time."),
            ("Can digits repeat in a 6D result?",
             "Yes. Each of the six positions is drawn from 0 to 9 independently, so combinations with "
             "repeated digits are ordinary results."),
            ("How many 6D draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result. The exact count is printed "
             "above the table."),
            ("Where is today's 6D result?",
             "On the 6D result page, updated after the 9:00 PM draw on scheduled days."),
        ],
    },
    "4d": {
        "desc": "Every 4D Lotto draw on file since January 2024, newest first, with the winning four-digit combination, prize and winner count. Updated after each draw.",
        "path": "/4d-lotto-result-history/",
        "title": "4D Lotto Result History: Full Draw Archive",
        "h1": "4D Lotto Result History",
        "lede": "Every 4D Lotto draw in the archive, newest first, with the winning four-digit "
                "combination, the announced prize and the winner count.",
        "intro": [
            "4D Lotto is drawn on Monday, Wednesday and Friday at 9:00 PM. The winning combination is "
            "four digits, each from 0 to 9, and digits can repeat. The archive below lists every draw "
            "from January 2024 to the latest released result, newest first.",
            "4D pays from a fixed prize structure rather than a rolling jackpot. The winner count in "
            "the table shows how many tickets matched all four digits in exact order for each draw.",
            "The frequency summary counts each digit across every position of every draw on file. It "
            "is a record of past draws only: each new draw is independent, so no digit is more likely "
            "than another next time.",
        ],
        "faq": [
            ("How often is 4D Lotto drawn?",
             "Three times a week: Monday, Wednesday and Friday at 9:00 PM Philippine time."),
            ("Can digits repeat in a 4D result?",
             "Yes. Each of the four positions is drawn from 0 to 9 independently."),
            ("How many 4D draws are in the archive?",
             "Every draw from 2 January 2024 to the latest released result, counted exactly above the "
             "table."),
            ("Where is today's 4D result?",
             "On the 4D result page, updated after the 9:00 PM draw on scheduled days."),
        ],
    },
}

HEARING_HUB = {
    "desc": "What lotto hearing means, the Swertres and EZ2 hearing pages, and why hearing numbers are unofficial and not a forecast. Read it as entertainment.",
    "path": "/lotto-hearing-today/",
    "title": "Lotto Hearing Today: Swertres 3D and EZ2 2D Guide",
    "h1": "Lotto Hearing Today",
    "lede": "What a hearing is, where the Swertres and EZ2 hearing pages sit, and why hearing numbers "
            "are not official results. Clearly labelled as unofficial throughout.",
    "intro": [
        "Hearing is the Filipino term for the numbers players pass around before a draw. Someone posts "
        "three digits or a pair, other players repeat them, and by the evening the same combination "
        "looks like a consensus. The word describes a conversation among players, not a PCSO product, "
        "and no hearing number is ever an official result.",
        "There are two hearing pages on this site. The Swertres hearing page covers the three-digit "
        "game drawn at 2:00 PM, 5:00 PM and 9:00 PM, and the EZ2 hearing page covers the two-number "
        "game drawn at the same times. Both are marked unofficial at the top, in the page badge and in "
        "the body text, because mixing them into a results page would make it impossible to tell what "
        "PCSO actually drew.",
        "What those pages contain is a plain count of how often each digit or number appeared in recent "
        "released draws, plus two sample combinations built from the most frequent and the least "
        "frequent values. It is a summary of the past. Every draw is independent, so a digit that has "
        "come out often is not due to come out again and a digit that has been missing is not more "
        "likely to appear. Nothing on those pages forecasts the next result.",
        "If you came here looking for tonight's winning numbers, the official results are on the "
        "Swertres result page, the EZ2 result page and the 9PM aggregate page. Those pages only ever "
        "show combinations PCSO has released, and a draw that has not happened yet is marked pending.",
    ],
    "faq": [
        ("Is lotto hearing the same as the official result?",
         "No. Hearing is unofficial and player-generated. Official results are the combinations PCSO "
         "releases after the draw, and only those settle a ticket."),
        ("Can hearing numbers predict the next draw?",
         "No. Each draw is independent. A statistical summary of past draws does not change the "
         "probability of any combination in the next one, and our hearing pages say so on the page."),
        ("What is on the hearing pages here?",
         "Digit or number frequency from recent released draws, plus two sample combinations built from "
         "the most and least frequent values. Both pages are labelled unofficial and carry no "
         "predictive claim."),
        ("Where are the real Swertres and EZ2 results?",
         "On the Swertres result page and the EZ2 result page. The 9PM, 5PM and 2PM aggregate pages "
         "collect each slot's results in one place, with prizes and winner counts."),
        ("Why do people still follow hearing numbers?",
         "Because it is a social habit as much as anything else. Numbers get shared in group chats and "
         "gain weight through repetition. It is fine as entertainment; it is not a method, and it should "
         "never be a reason to spend more than you planned."),
    ],
}
