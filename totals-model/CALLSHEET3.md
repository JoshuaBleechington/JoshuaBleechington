# Call Sheet 3.0 — MLB, NHL and WNBA on one page

`web/callsheet3.html`, published as its own artifact. Built 1 October 2026
for the start of the NHL season, as MLB and NHL only; the WNBA button was
switched on the same day when the user asked for all three books on one
page, to keep one log. The hockey book is priced from **BetMGM**.

- Engine, Python: `totals/nhl.py` (35 tests in `tests/test_nhl.py`)
- Engine, browser: `web/nhl.engine.js`, ported line for line
- Page: derived at build time by `tools_build_callsheet3.py`
- Fixtures: `tools_gen_callsheet3_cases.py` → `web/callsheet3-cases.json`
- Browser harness: `tools_check_callsheet3_page.js` (889 checks)

## How the page is built

3.0 is **derived from 2.0's sources, not copied**. The build reads
`web/callsheet2.head.html` and `web/callsheet2.tail.js`, applies a fixed
list of edits — each anchor must match exactly once, or the build stops and
names the one that did not — inserts the NHL form sections from
`web/callsheet3.nhl-fields.html`, and places the NHL block after Call Sheet
#1's engine block. So a fix to 2.0 reaches 3.0 on the next build, and a
change to 2.0 that would silently break 3.0 breaks the build loudly instead.
The page is head + ENGINE BLOCK (verbatim from `fullgame.html`, byte-checked
by the harness) + NHL BLOCK (verbatim from `nhl.engine.js`, byte-checked)
+ tail.

The NHL block changes nothing inside the engine block. The goal
distribution is registered by reassigning `splitFor` (a function declaration
is a mutable binding in the same scope), the plausibility windows are added
to the engine's `PLAUSIBLE` object, and the team table gets an NHL page the
same way. The Python does the equivalent through `fullgame.register_split`.

The MLB and WNBA pages are Call Sheet 2.0 to the digit: their fixtures in
`callsheet3-cases.json` are 2.0's, unchanged. **Load a backup** takes a 3.0
backup as a restore (it replaces the card) and a 2.0 backup as a move: its
rows, baseball and basketball alike, join the card, a matchup already here
(same sport, teams and date) is left as it is, and incoming rows take fresh
ids. So the 2.0 log can be brought over more than once without doubling.

## The hockey book

Same architecture as baseball. The market total, de-vigged, is the anchor
and carries the dominant weight (4.0). Everything else is a differential.

**Goalies** are the starting pitcher. A save percentage is shrunk toward the
league (.898) by the shots behind it, exactly as an ERA is shrunk by its
innings, and the constant is derived the same way: goalie talent is spread
about .008 of save percentage, a proportion's noise over n shots is
p(1−p)/n, so a goalie's own number is worth half the league prior at about
1,430 shots. The league figure was .905 a priori until 5 Oct 2026, when the
slate's first 62 goalie lines (37,931 shots, this season blended with half
of last) averaged .898 shots-weighted; against .905 every goalie read cold,
every total leaned over, and #1 called BET on the over in 8 of the first 31
games (3-5). It is measured on the card's starters, so it is the prior for
a named starter; re-measure at the end of the month. Each goalie is read
against the league's shot rate — the opponent's shot rate was removed on
7 Oct 2026 (see the backtest below). A league-average goalie moves the
number by exactly zero. Weight 1.6, measured on 7 Oct 2026: the detail
pass named every starter of two seasons, each line built the way the
sheet builds it (this season to date plus half of the season before,
shrunk, from the user's MoneyPuck goalie files for 2023-24 and 2024-25).
Over every game the lean was near null (slope +0.31 in 2025-26, −0.25 in
2024-25; pooled +0.07), and the backup flag explained it. With **two
regular starters** the lean ran the right way both seasons (+0.07 and
+0.92; pooled +0.55 on 1,744 games, 561-496 betting a tenth of a goal of
lean, 53.1%). With **a backup in net** it ran against, both seasons,
whichever goalie's line was asked (767 games). So goalies are scored at
1.6 with two regular starters and **not scored with a backup in net**,
where the backup delta carries what the backtest found. One goalie alone
is scored against a league-average partner, with a note.

**The pick** (12 Oct 2026, at the user's request). "This matchup, ranked"
is replaced by one side per matchup: **the likeliest side of any market on
the board**, chance to hit the only key (a tie inside a point breaks toward
the better price), with the kind of game it is (an OVER game, an UNDER
game, first five or first period; a RUN LINE or PUCK LINE game; a
MONEYLINE game; an UPSET game when the pick is a plus-money winner) and a
why in one paragraph: for a total, the projection against the line and the
lean behind it (`totalLean`, the same list the call's why used); for a
period, the projection and the period's own notes; for a side, the sheet's
split and, in baseball and hockey, the plain statement that **the sides
carry no team information on this sheet**, so the number is the book's own
read back. The user asked for it in those words after a Dodgers-Brewers
card ranked a 56% first-five under above a 63.5% run line by edge: "I
don't like how it's so focused on the edge instead of the possible outcome
... pick the best, most likely ... this is the pick because of xyz and this
is an overs, unders, spread, moneyline or upset type of game ... no need to
show the other options." So the other markets fold under the pick, still
scored, graded and on the board, a click away. Below 50.5% the block says
nothing separates the sides rather than naming a coin flip. The consequence
is stated plainly and measured, not assumed: by chance alone the run line
at +1.5 and the big favourite's moneyline will be the pick most nights,
and in baseball and hockey those are the market's own numbers; the record
tile keeps **The pick** as its own line per sport, over every row on the
card, so the approach reads against the whole book from day one.

Later that night, after the sides measure below, the user drew the line:
"I don't want it to pick solely because it looks the best. We have plenty
of data ... make sure this is the focus, no cap." So **the pick is the
likeliest side among the markets the sheet's inputs inform** (`pickable`:
the total and the period in baseball and hockey, the sides in the WNBA
with the ratings on the card), **and only where those inputs move its
chance off the book's own number by a point or more toward that side**
(`PICK_INFO`; the book's number is the two prices de-vigged). A side the
sheet has no information on is never the pick, however likely it looks.
With a line and two prices alone the block says nothing on the card moves
a number; when the inputs lean against the side the book favours without
reaching the other side it says that too. The why now opens with the
book's number, the sheet's, and the lean between them, so "this is the pick
because of xyz" is a sentence with three numbers in it. **The favourite,
by price**: the same night the user asked for the backtest's favourite
table on the sheet ("near the 'is it working' section that I love"), so
the record section carries it per sport over the card's graded games with
both moneyline prices typed, favourite won against implied, the dog +1.5,
the favourite −1.5, the favourite's return, with the two-season close
baseline in grey beside the hockey block. Nothing in it moves a number; it
is the base rate the pick is read against.

**The odds history, measured** (13 Oct 2026, the night the 2025-26 pull
came in: 334 snapshots at noon and 7:30 pm Eastern, 1,319 games, every
retail book and Pinnacle; `tools_backtest_nhl_odds.py` and
`tools_backtest_nhl_sharp.py`, joined to the season ledger and the
KillerSports closes). Five findings, in the order they mattered.

1. **The move is information, and only before it happens.** The line
   moved half a goal or more in 271 of 1,275 games. Where it rose, the over
   at the opener's number went 100-68-1 (59.5%) and at the close 82-87
   (48.5%); where it fell, the under at the opener went 60-42 (58.8%) and
   at the close 48-54. The close prices the move away. Nothing on the sheet
   says which way a line will move: the goalie lean agreed with 73 moves
   and disagreed with 51, and betting it at the opener went 314-292 at an
   assumed −110 (−1.1% a bet); the last ten 46-42, nothing; a backup in net
   moved the line UP 52 times to 20 down, so the backup rule's edge is
   against the bumped close, not the opener, which is where it was measured.

2. **The engine's distribution ignored parity, and the pull caught it.**
   Priced off Pinnacle's mean, a retail number half a goal from Pinnacle's
   looked two points cheap 193 times and went 79-107. The cause: a game
   tied after sixty has an even regulation total and ends with exactly one
   more goal, so overtime lands on the odd numbers. Against 2,616 finals the
   old mixture put 16.3% on six goals where 10.9% landed, 15.8% on five
   where 22.6% did, 14.3% on seven where 19.8% did, and 16.5% on a push at a
   whole-number line where 11.4% pushed. `total_pmf` (and `nhlTotalPmf`)
   now put the tie share on the even regulation counts, the even split of a
   coin scaled to the measured tie rate, and the empty-net goal on the games
   that were not tied: log-likelihood per game −2.247 to −2.186, pushes at
   whole lines 13.2% against 11.4%, and those phantom edges go to ten bets.
   The alternates chips were inheriting the old step; they are right now.
   Every main-line probability at a half-goal line is anchored by the prices
   and barely moves; a whole-number line's push and both sides do.

3. **Pinnacle's shade is the one signal in the pull.** The shade is the
   gap between Pinnacle's two prices in POINTS of implied chance (−125/+105
   is 6.8 points; cents mislead across even, and a first cut in cents put
   every pair with a plus price in the wide bucket). The side Pinnacle
   prices shorter, taken at the best retail price at the same number, went
   650-534-59 (54.9%, +2.5% a bet) over 1,243 closes: flat under two points
   (52.6% on 368), 55.9% at 2-4 points (+4.4% on 435), 54.4% at 4-6, 62.0%
   at 6+ (80 games), and 372-289-32 (56.3%, +3.8% a bet) over the 693 with
   a shade of three points or more; at the opener a shade of 2+ went 54.9%
   on 172 and the rest nothing. Pinnacle's shaded side beat its own
   de-vigged chance by about three points in every bucket, which the retail
   book's own shade did not (its 55%+ bucket did 52%: the public's money,
   not information). So the sheet now chips **"Pinnacle shades OVER by 6.8
   points"** on the total when the sharp box's prices sit three points
   apart, says so in the why list with the measure, and keeps the side's
   record on the total tile ("Pinnacle's shade, 3+ points"): a rule with a
   record line, not a weight, until the record here agrees. Its mean is not the point: Pinnacle's mean and the
   carded book's differ by 0.06 on average and blending them adds nothing
   to the log-loss at any weight. An amplifier on the market's lean
   (p' = σ(k·logit p)) was tried and is noise: a few ten-thousandths of
   log-loss, non-monotone, and losing money at every k.

4. **The best price** at the carded book's number beat the carded price on
   1,506 of 2,624 sides, by 0.6 points of implied chance on average and 1.05
   when it did. The shop chip is worth about a point a bet.

5. **The sheet's inputs against Pinnacle's own mean** read as they did
   against the KillerSports close: the goalies +0.32 a goal of lean (t 0.8,
   implied weight 1.9, beside 1.6 scored), the last ten +0.08, head to head
   nothing, and **season scoring rates −0.51 (t −2.5)**, the same sign and
   size as 2024-25 against the close (−0.42, t −2.1): the market over-moves
   with a club's goals-for and goals-against rates, by about half a goal of
   final per goal of rate lean, two seasons running. The sheet carries no
   season scoring-rate boxes, so this is a candidate input to build, with a
   negative sign, and the first one in a week that two seasons agree on.
   Pinnacle's mean error against the final was 1.835; the close's 1.841.

**The goalie on consecutive nights, measured null and rare** (13 Oct 2026,
`tools_backtest_nhl_goalie_b2b.py`, at the user's word). Two seasons of
starters: a goalie started the day after starting in **63 of 2,616 games
(2.4%)**, never both goalies in one game; a club on a back to back sent a
different goalie out 658 times and the same one 63. The clubs already
manage it. In those 63 the tired goalie's save percentage sat 0.003 ABOVE
the everyone-else baseline against his own season rate (t 0.8 either way;
the baseline itself carries a leave-one-out bias of −.009 from the
shots-to-save-percentage correlation, so groups are read against each
other, not against zero); the total ran −0.13 on a close the market had
already raised to 6.13 against 6.02 elsewhere (t −0.4), the over 29-30-4;
the sides, 40 and 23 games, noise; the first period +0.13 on 63, noise.
Nothing goes on the sheet. The one thing the split confirmed: a club on a
back to back with a DIFFERENT goalie (658 games) ran −0.14 on the close,
the over 47.4%, which is the backup-in-net rule already carried.

**Season scoring rates, faded and tagged** (13 Oct 2026, built the same
night at the user's word: "build the scoring rates input"). The slate now
writes each club's goals for and against per game over its finals this
season and the games behind them into six new boxes (`agf aga hgf hga angp
hngp`; a seventh, `lgg`, is a league override left blank). Both engines
read them as the two offences against the two defences, a projected total
against the league's fixed 6.17, and put the lean on the line with the
OPPOSITE sign at `SCORING_FADE`, −0.25 a goal, tagged. **The measure was
corrected the same night.** The figures quoted when it was built (−0.42,
−0.49, −0.51) were residuals on the OLD distribution's anchor; the parity
fix moved the anchor +0.12 at a 5.5 line and −0.10 at a 6.5, and every
slope on the sheet had to be re-read. Under the current engine the lean
runs −0.29 a goal in 2024-25 (t −1.5), −0.33 in 2025-26 (t −1.6), −0.38
against Pinnacle's own mean (t −1.8), −0.29 pooled (t −2.0); against the
ledger's running league mean instead of the constant it is weaker (−0.21,
−0.27), so the constant is the reference and the slate leaves the league
box blank; by games played it shows no structure (no shrink earns its
place). Same sign two seasons and against the sharp line, a plain
mechanism, and not strong enough alone: scored at the pooled slope less a
shrink, tagged, so it moves the forecast and cannot buy a band by itself.
The same re-read left the goalies and the backup rule standing (two
regular starters +0.26 and +1.04 a goal of lean; one backup 0.19 and 0.16
under the close, the under 55.3% and 52.1%; a cold backup 0.51 and 0.33
under). Typical size: two clubs averaging 3.5 for and 3.2 against project
6.7 against 6.17, a lean of +0.53, so −0.13 on the line toward the under.
Tested in `tests/test_nhl.py`, two engine cases, and the slate's selftest
(the Rangers' fake season reads 4.00 for, 2.00 against over eleven finals).

**Empty-net habits, tagged** (13 Oct 2026, `tools_backtest_nhl_en.py`, at
the user's word: "run the empty-net habits test too"). Three measures
from two seasons of ledger empty-netters. The PULL HABIT, a club's share
of close regulation losses in which it conceded an empty-netter, does not
persist within a season (r +0.11 and −0.08 between halves of 32 clubs) and
moved nothing (slope −0.33 on the total, t −0.7). The per-game RATES do:
both clubs' empty-netters conceded per game ran +0.91 and +1.05 a goal of
final per goal of lean (t 1.5, 1.6), scored per game −1.34 and −0.47, and
the NET, conceded minus scored (trailing late minus leading late), +1.03
(t 2.7) and +0.56 (t 1.4), +0.81 pooled (t 2.9), independent of the
scoring-rates lean (r 0.02 between them; in a two-variable fit the net
keeps +0.81 at t 2.9). Mechanism: a club that trails late pulls the
goalie and concedes, and the market prices the trailing, not the pulling.
One strong season and one weak one: tagged, at half the pooled slope,
`EN_PULL` +0.40 a goal, ten games a side, all four figures or nothing. The
slate fills each club's conceded and scored per game from the ledger
(`aenc aens henc hens`); the games-played boxes gate it. Typical size: two
clubs that trail late, conceding 0.55 and 0.50 and scoring 0.25 and 0.30,
net +0.50, +0.20 on the line toward the over.

**The sides, calibrated: the moneyline was right, the puck line was not**
(13 Oct 2026, at the user's word: "I care more about the accuracy of the
matchup predictions"). The favourite-by-price table says favourites won
three to four points less than their price implied; the sheet never used
the vigged price. Against the de-vigged chance, two seasons fit a
calibration curve of slope 1.07 (se 0.16) and intercept zero: at −150 the
sheet says 57.4% and favourites at −150 won 56.6%; at −200, 63.8% against
63.5%; at −250, 68.4% against 68.4%. Calibrating on one season makes the
other season's log-loss worse (0.6828 against 0.6816). **The sheet's
moneyline chance is the historical rate**, and nothing on the sheet
improves it. The dog +1.5 was another matter: the sheet said 61.0% at −150
where 65.8% covered, 55.1% at −200 where 60.0% did, 50.7% at −250 where
60.6% did. The margin model had too few one-goal games for two measurable
reasons: two independent counts tie 16-18% of the time at these means and
hockey ties 22.7% (flat across the favourite's price), and a two-goal lead
took an empty-netter 69.9% of the time in 509 regulation wins against the
engine's a-priori 0.30 (a one-goal lead 48.6% in 877 against 0.45). Both
are now measured: `final_margin_dist` scales its tie mass to OT_RATE the
way the total's parity fix does, and ENG_GIVEN_TWO_GOAL_LEAD is 0.70. The
shares of one-, two- and three-plus-goal finals go from 35 / 30 / 35% to
38 / 21 / 41% against 41 / 20 / 39% measured, and the dog +1.5 reads 68.0%
at −115 (68.7% covered), 62.9% at −150 (65.8%), 57.6% at −200 (60.0%),
and matches the pooled −200-or-more bucket (55.5%). Two to three points
short in the middle prices remain, on a thousand games each, for another
night (the regulation margin's dispersion is the next thing to measure).
The moneyline does not move: it is anchored on the market's own chance
through `solve_split`. Pinned in `TestTheMarginShape`.

**Travel spots, measured null; the backup rule's anatomy found** (13 Oct
2026, `tools_backtest_nhl_travel.py`, at the user's word: "run the travel
spots test too"). From the schedule alone, 2,577 games with both clubs'
spots: the away club crossing two or more time zones since its last game
(282 games, residual −0.05, west and east split 72-58 and 68-73 over), two
or more zones off its own clock (851, −0.05), 1,500 miles flown (237,
−0.10), the fourth game or more of a road trip (408, −0.07; the home side
won 58.1% against 54.4% priced, a point and a half of standard error), the
first game home after three on the road (417, −0.11), the away club's third
game in four nights (576, −0.05), both rested two days (234, −0.21, t −1.4),
and every continuous measure (miles, zones, trip length) under one and a
half standard errors on the total and on the sides. Null, all of it. One
line stood out, the HOME club's third game in four nights (446, −0.28, t
−2.6, the over 43.6%), and the split explained it: with a day off it is
−0.13 and the second season +0.06; on a back to back it is −0.52 (t −2.9).
And the home back to back itself is the backup goalie: the home club on a
back to back with a regular starter in net ran −0.06 (139 games, the under
51.1%), with a backup in either net −0.53 (115, the under 65.2%, t −2.5).
The backup rule's whole edge sits there: a backup with the home club on a
back to back 65.2% under on 115, a backup with the away club on one 52.7%
on 154, a backup with nobody tired 51.4% on 498. Cut finer it is 61 games
for the home club's own backup (50.0% in 2024-25 on 26, 73.5% in 2025-26
on 35; a cold one 16-3), which is too few and too split to re-size the
rule on. So the rule stays as scored (−0.15 one backup, −0.25 cold), and
the total tile keeps a new watched line, **"home back to back with a
backup, the under"**, so the cell builds its own record before it can
size anything. The pooled rule is where the two seasons agree; this is
where the mechanism probably lives.

**The hockey sides, measured** (12 Oct 2026, `tools_backtest_nhl_sides.py`,
run the night the pick went in, at the user's word: "run the hockey sides
backtest on the ledgers"). Two seasons, 2,616 games, each with the actual
starters and the closing home moneyline (KillerSports; one price kept, a
4.5% hold assumed and the market then calibrated by a logistic fit on
2024-25: slope 0.966, intercept +0.12, a priced market). Every input the
sheet holds, signed home minus away, was read against the market two ways:
the slope of (home won − market chance) on the input, and a logistic model
of market plus input fitted on 2024-25 and scored on 2025-26 out of sample.

| input (home − away) | residual t | coef/SD beside the market (t) | out-of-sample log-loss vs the market | bets at 3+ points, 2025-26 |
| --- | --- | --- | --- | --- |
| goal difference to date | −0.9 | −0.07 (−0.8) | +0.0017 | 9-10, −2.9u |
| shot difference to date | +0.1 | +0.01 (+0.1) | +0.0015 | none |
| expected-goal difference to date (NST) | −0.5 | −0.09 (−1.0) | +0.0026 | 25-20, −0.5u |
| expected-goal difference, last season | −1.6 | −0.11 (−1.2) | +0.0009 | 50-53, −11.7u |
| last-ten goal difference | −1.4 | −0.14 (−1.9) | +0.0034 | 179-196, −35.4u |
| the goalies (starters, blended, shrunk) | 0.0 | +0.08 (+1.2) | +0.0016 | 82-70, +2.8u |
| rest days (capped at 3) | +2.3 | +0.12 (+2.1) | −0.0003 | 158-153, −3.1u |
| back to back, the other side tired | +1.8 | +0.11 (+1.8) | +0.0002 | 159-122, −0.6u |
| a backup in the other net | +2.2 | +0.09 (+1.6) | −0.0011 | 195-166, +14.1u |
| all together (shots out) | | market's own slope stays 1.25 | +0.0046 | 366-318, +20.3u on 684 (±26u) |

Reading: **nothing the sheet holds picks a winner better than the
moneyline.** Team quality to date, expected goals this season and last,
and recent form all carry a negative sign beside the price, which is the
market slightly over-rating the strong and the hot side, and none of them
lowers the out-of-sample log-loss. The goalies, the one input that moves
the total, do nothing to the side. Rest, a tired opponent and a backup in
the other net are the only inputs with a lean in the right direction, each
about two standard errors on the residual and none of them money except
the backup line (+3.9% a bet on 361, one standard error), which joins the
watched list and scores nothing. The all-inputs model's +20 units come on
684 bets with a standard error near 26 and a worse log-loss: noise with a
dog tilt. So the pick's why says, in hockey, that the sides are the book's
own number read back, and now says it as a measured fact.

The base rates the pick leans on, both seasons: home ice 54.2% won against
53.5% priced. By the favourite's price, the favourite won / the dog +1.5
covered / the favourite's moneyline returned: −200 or more 68.2% / 55.5%
/ −4.8% a bet; −199 to −150 58.2% / 62.9% / −7.1%; −149 to −120 54.0% /
68.6% / −5.5%; −119 to −101 50.2% / 70.5% / −4.0%. Every dog at the close
returned −2.7% a bet. **The likeliest side of a hockey moneyline lost four
to seven cents on the dollar at the closing price over two seasons**: it
hit, as a favourite does, and the price was more than that. The pick tile
will show whether tonight's board is any different; the puck line's price
is not in the KillerSports pull, so the +1.5 dog's return waits on the odds
history.

**11 and 12 Oct 2026: the full-game total only, and every total gets a
side.** At the user's request, for a week with the night before as the
first test, the hockey book picked nothing but the full-game total. Cut
short the same day the odds feed went in ("scratch the week trial ... go
back to the other markets"): the window is the two days whose calls were
already made, so those rows keep grading as calls. For games dated 11 and
12 Oct the first period is listed and graded, never a straight bet or a
parlay leg (`NHL_TOTAL_ONLY` in the card script); the moneyline and puck
line were already shown, not picked. Nothing scored changes: the period
engine still runs and shows its number, and games dated 13 Oct onward show
the pick like every other sport. The two days are a clean read of the total
on its own after the October delta was retired and the goalie picker went
in. And that week **every hockey total gets a side**, over or under, no NO
BET (`callOf`): the side the sheet thinks likelier, whatever the price
says. It is named on the total's row ("the call"), listed in the straight
bets under its own CALL tier after the verdicts with a note saying whether
the price agrees, and the total tile keeps the calls' own record line
("the call, 11-12 Oct"). A call whose price is steeper than its chance is a
call, not a bet, and the note says so. **The one it likes most**: among
the night's hockey totals (verdicts and calls) the strongest lean, highest
chance then edge, gets its own colour on the straight-bets card, a "★
LIKES MOST" label, and a why (`callWhy`) built by re-scoring the row from
its inputs: the market's own fair number against the line and which side
is juiced, each scored input's lean against it with its weight, every
delta on the line, and whether the price agrees. Asked for 12 Oct: "the
one it really likes, have it put a colour and why". Later the same day,
for the week: a hockey matchup's ranked list is the **full-game total
alone**, over or under (the other three markets stay scored, on the row
and on the board); **every** call carries the why, not only the
favourite; the **last five** from the form panel are read against
tonight's line as a trend in the why list (shown, not scored; the last
ten carries the scored form); and the other markets feed the total's call
through the **first-period market read as a second estimate of the game**
(`p1mkt`, weight 0.5, tagged, both engines): the period line's de-vigged
mean over the measured 31.4% share, plus the empty-net and overtime lumps,
is what the period price implies for sixty minutes. A big road favourite
(home +140 or longer) gets the watched note (unders 55.5% on 277 games).

**The forecast, betting aside** (11 Oct 2026). The rail's top line says
what the sheet expects to happen apart from any price: each side's
expected score where the sides are modelled, the projected total, the
period projection (first five, first period) and the winner's chance from
the moneyline market. Each row stores it as `proj` (t total, h/a sides, q
period, ph the home side's chance) when it is added, and the record block
for each sport keeps the forecast's own scorecard: how far the projected
total lands from the final on average against how far the market's line
does, how often it is closer than the line, its bias and the line's, the
winner called against the favourite, and the period projection against
its line. Rows logged before the line are re-scored from their inputs
with today's engine and say so. This is the honest frame for "is the
machine accurate": the market is the best public forecast, the sheet is
the market plus what the backtest let through, and the scorecard says
whether that addition is worth anything as a prediction. The ranked list
below it is a different question: it is ordered by **edge**, the gap
between the sheet's chance and the price, so the #1 market is the best
bet, not the likeliest outcome; the day board's toggle orders that table
by chance to hit instead.

**The odds feed** (12 Oct 2026, The Odds API, at the user's request). The
sheet's rule that the slate never carries a line or a price is retired:
`slate.py odds` writes `odds-DATE.json` with, for every game of the day,
the main total and both prices, both moneylines, the run or puck line and
its prices and the period total and its prices, from the first of the
user's books that prices it (Fanatics, then BetMGM, then the shops), plus
every book's price on every side as JSON in the hidden `odds` box. The
loader fills blank boxes and never a typed one; a second file for the same
game merges into the pending entry instead of replacing it, so the slate's
goalies and the odds file's lines meet on one Fill form. The **opener** is
the first number the script saw for the game (`odds-log.json`), the
**close** the last, attached by the grade run and filled into the CLOSE
box if blank, so the "beat the close" line grades itself. The rail names
the **best price** on the listed side at the same number across the books
and the edge there. Nothing scores differently; the line box is still the
book's main market, typed by a script instead of a hand.

**The rest of the subscription** (13 Oct 2026, "make sure we aren't
leaving anything on the table"). Four more things the feed carries, all
shown and none scored. **The sharp line**: Pinnacle rides in the book list
and is never carded; its total and prices sit in the hidden `sharp` box,
the rail chips the gap in green when its number differs from the card, and
the odds log keeps the gap every night so it can be measured before it
moves anything. **The alternates**: every number the books post on the
total, with the best price at each, priced by the sheet's own projection
(`splitFor` on the row's projected total); the rail shows the two nearest
numbers on the listed side with the sheet's chance there and the edge, so
the under at 6.5 is seen with its price while the Line box stays on the
book's 5.5 (the thing the user did by hand on Senators at Devils, 12 Oct,
and got an alternate-line band for). The row still ranks the main number.
**The book's split**: each side's own total at the carded book, beside the
sheet's own split bar. **The credits**: the run prints what it cost and what
is left, from the response headers, against the 20,000 a month plan. The
**history mode** (`slate.py odds-history --season`) pulls a past season's
totals at noon and 7:30 pm Eastern, every book, ten credits a snapshot,
about 3,700 a season, asking first and keeping 3,000 for the nights;
`tools_backtest_nhl_odds.py` joins the file to the season ledger and
measures the opener against the close, the move's direction against the
final, and Pinnacle's gap and lean against the final. Not run yet: the
user pulls the file and the table goes here.

**Whose line is on the card.** On 11 Oct 2026 the season ledger's detail
pass (every game's actual starters) was matched against the card's first
150 goalie boxes, each box's number rebuilt for every goalie on the club:
101 boxes held the goalie who played, 42 held the **other** goalie's line,
7 could not be matched, and many of the 42 had Confirmed ticked. The
record did not hinge on it (totals went 13-20 with both lines right and
16-19 with one wrong; the over bias was the loss), but a quarter of the
scored input was the wrong man. So: the slate writes every goalie on each
club into the row (`ngoalies`, with his line, starts and the club's
starts) and the named starter's name (`agname`, `hgname`); the Goalies
card shows **Who is in net** for each side, and a pick fills the line,
writes the name and sets the Backup box by the rule; the morning grade
file carries **who actually started** from the box score (`starters`),
the row keeps him (`agstart`, `hgstart`) and whether he matched the
carded name by last name (`agok`, `hgok`), the row's total is chipped
"goalies right" or "goalie line wrong", and the total tile keeps both
records. The engines do not read the names; nothing scores differently.

**The one input a hockey market prices imperfectly is a late change in
net.** The sheet says out loud when a goalie is not confirmed, and the
slate names the likely starter; the user confirms on the daily sites.

**Special teams** (both power plays, both kills) are shown, not scored,
since the detail pass of 7 Oct 2026: each side's power play and kill to
date, through the gap the sheet used to score, ran the wrong way against
2,445 closing totals (slopes −0.20 and −0.51 by season; the power-play half
−0.06/−0.47, the kill half −0.43/−0.54). The market has them. **Last ten**
is tagged as in MLB; **head to head** is shown, not scored. **Back to
back** is shown, not scored: its usual consequence, the backup, already
arrives through the goalie line, and its effect on the total has a
disputed sign.

**A backup in net** is the one flag the detail pass found. A starter with
under 30% of his club's starts, ten starts in, is a backup; with ONE
backup in a game the total landed 0.18 under the close (737 games, the
under 396-341, 53.7%; −0.19 and −0.18 by season, at every threshold tried;
the mean close in those games 6.21 against 6.02 otherwise). The market
bumps the total for a backup and bumps it too far. One backup puts a
tagged −0.15 on the line (sized under the measurement; it cannot buy a
band) and the total tile keeps the under's record on these games. When
the backup's own line reads **cold** (his shrunk save percentage costs
more than 0.05 goals against a league goalie) the market over-bumped
harder: 182 games landed 0.44 under the close, the under 100-74 (57.5%;
−0.53 and −0.39 by season), against 0.10 under and 52.6% for a warm or
even backup. A cold backup takes −0.25. With a backup in both nets (105
games) the sign flipped on no sample, so nothing moves. The slate ticks
the box from the club's starts; the user fixes it from Daily Faceoff.

**Two corrections the 13 Oct 2026 card asked for.** The user's card that
night carried ten Backup ticks on sixteen games, three of them on the
club's starter (the rule needs ten starts, the clubs sat at five to seven,
so every tick was by hand), and the odds run had written one book's
alternate first-period number (2.5 at +240/−325) onto all sixteen rows
because the carded book posted no period total. So (1) the why list now
calls out a Backup tick on a goalie who holds half or more of his club's
starts, with the instruction to untick it unless Daily Faceoff names
someone else; (2) a period line whose two prices sit 25 or more points of
implied chance apart (`P1_ALT_GAP`; a main period line sits within 15 on
1,000 carded periods, an alternate at 40 or more) is named an alternate
number in the why list and is NOT read into the projection: a proportional
de-vig of a +220/−300 pair leaves too much chance on the long side, and on
the card the sixty-minute read off an alternate sat +0.24 above the
full-game anchor (16 games) against +0.08 off a main line (81 games, where
the read's lean has predicted nothing yet, 18-23 over when it sat high);
and (3) the odds run takes the period line most books post both sides of
(`odds_main_line`), priced at the carded book when it posts that number
and at the first listed book that does otherwise, with a note naming the
book.

**The context card** (14 Oct 2026, at the user's word: "little bits of
info like Bruins have the 4th worst defense in the league... with the
tag, it tells you what the sheet already did with the fact"). The slate
ranks each club against the other 31 on the numbers it already holds,
from one table each: scoring rates, the last ten and empty-net habits
from the league ledger (`nhl_ledger_tables`), shots and special teams
from the team summary, expected goals from MoneyPuck's table, and the
named goalie among the goalies with 100 shots or more from the league's
goalie report (`nhl_goalie_summary`, one call). A club gets a line when
it sits in the top or bottom eight of the league (`CTX_NOTABLE`, with
`CTX_MIN_CLUBS` 16 ranked before anything shows); the goalie always; a
back to back as a label. Each line carries a status and a tag
(`CTX_TAGS`): **scored** at its weight (the goalie line at 1.6, the last
ten at 0.6, the empty-net habit at +0.40), **faded** (scoring rates: the
market over-moves with them), **shown** (expected goals, special teams,
shot rates: null or the wrong way against the close), or a **label**.
The lines ride in the hidden `nhlctx` box as JSON like the form panel,
and the sheet's Context card renders them scored first with a badge and
the tag under each. The engine never reads them: "4th worst defence" is
what the public bets and the book shades to, and the card's job is to
say so beside the fact.

**Goals saved above expected, measured 14 Oct 2026** (at the user's word:
"run the GSAx goalie test tonight"; `tools_backtest_nhl_gsax.py`). The
platforms rate a goalie by goals saved above EXPECTED, crediting the shots
he faced for how hard they were; the sheet blends half of last season's
raw save percentage into each starter's line to date. MoneyPuck's goalie
files for 2023-24 and 2024-25 (xGoals, goals, shots, all situations) were
joined to the two ledgers by player id, 1,683 games with two regular
starters and both goalies in the prior file. The GSAx prior is the weaker
one: last season's raw line alone had a slope of +0.72 on the close's
residual (t 2.3), last season's GSAx +0.52 (t 1.6), and with both in one
regression the raw line carries it (+0.89, t 1.7) and GSAx goes negative
(−0.22). Swapping GSAx into the sheet's blend took the slope from +0.71 to
+0.61. The two priors agree at r 0.80 and differ by a tenth of a goal on
an average night. Both read right in 2025-26 (+1.06 and +1.08) and both
read nothing in 2024-25 (+0.07 and +0.24). Shot quality does not improve
the goalie prior against a market that already prices the goalie; the
raw line stays. The same run put the sheet's goalie lean to the honest
test, bet AT THE LINE rather than signed against the anchor (which had
counted the 82 games that landed on the number, all of them on the
anchor's side): a tenth of a goal of lean went 549-537 at the close, −38
units; three tenths 143-120 on 263 games, +10. The goalie line is a weight
in the blend at 1.6, not a bet on its own, which is how it is scored.

**Time-decayed form, measured 14 Oct 2026** (at the user's word: "run the
time-decayed form test too"; `tools_backtest_nhl_form.py`). The pro
models weight every game by how long ago it was, a half-life in games or
days, where the sheet takes a flat average of each club's last ten totals
at weight 0.6. On 2,445 games with five or more played by both clubs:
flat windows of 5, 10, 15, 20 and the season, exponential decays with
half-lives of 3, 5, 10, 20 and 40 games and of 7, 14, 30 and 60 days.
Every variant's slope on the close's residual sits between +0.06 and
+0.17 with a t of about one; the flat ten reads +0.06 (t 0.6) under the
parity anchor. The longer windows read +0.3 in 2024-25 and zero in
2025-26; the short ones read nothing both seasons. The flat ten and a
five-game decay correlate at 0.89 and split the same information between
them. With twenty-one variants tried, the best bet record (a fourteen-day
half-life, +20 units at a quarter of a goal) is what one of twenty-one
coins looks like. No decay beats the flat ten; the input stays as it is.
The same run measured RESIDUAL form, each club's totals against its own
closes, flat and decayed, which is the form a market-aware model would
use and the product the trend platforms sell: null to negative at every
window (season to date −0.20, −0.41 in 2025-26). A club that has been
going over its number does not keep going over it.

The same pass tested the schedule and found nothing to score: three games
in four nights ran 0.13 under (849 games, 52.1%, both seasons, near the
back-to-back label); a road trip's fifth game and later, divisional
games, two-plus time zones of travel, the stretch after the All-Star
break and April all flipped sign between seasons or sat at a coin.

**The goal total is a mixture**: a regulation count (negative binomial at
the Poisson floor, index 1.01) plus the empty-net lump (0.39 expected goals
a game) plus the overtime goal with probability 0.23. The mean of the
mixture is the projection exactly. A total of 6 pushes about 16% of the
time, which is what hockey does. The constants were a priori until 7 Oct
2026, when the league ledger measured them on 2,624 games (2024-25 and
2025-26): 6.17 goals a game (October runs 6.4 both years, the highest
month), 0.39 empty-net goals a game, 22.8% tied after sixty, 28.1 shots a
team, a .898 league save percentage, a first-period share of 0.314 (1.74 a
period, Poisson to the decimal), and a raw spread of totals of 2.31 —
narrower than a Poisson, which this family cannot be, so Poisson is the
floor and the probabilities lean a touch toward 50%, the conservative side.
Each constant's line in `totals/nhl.py` says what it was and what it
measured.

**The moneyline and the puck line** are read off the book's own moneyline
through a two-team regulation distribution, with the empty net on the
margin — a one-goal lead becomes a two-goal win 45% of the time, a two-goal
lead a three-goal one 30% — and overtime decided by the regulation win share
compressed halfway toward even. An overtime win is by one and never covers
−1.5. Both markets are **shown, not picked** from the first game, on the run
line's record. **The first period** is the first five: its own market, its
own anchor, the goalie gap scaled by the 30% of regulation goals a first
period carries, a plain Poisson with no empty net and no overtime. Its
anchor reads the two prices **straight, without the wide-hold regression**
(`p1_anchor`): a first-period market carries a seven-cent hold as a matter
of course, and regressing it had the sheet a point or two under the book on
every period, the under always the better price, 25 of the first 26 picks
under (10-15). Never a bet — a regressed lean never clears its price — but
the tile bled for a reason that was not hockey. Off since 4 Oct 2026 at the
user's call; one price or none still goes through `fair_total`. The
pickable markets are per sport in one table (`PICKABLE` in 2.0's tail,
carried here): MLB the total and the first five, NHL the total and the first
period, WNBA the spread and the moneyline.

One known seam: the total's mixture uses the league overtime rate (0.23)
while the two-team distribution ties after sixty about 16% of the time —
real teams protect a tie late, which no independent-count model knows. Both
are a priori; the log will say which is nearer.

## The backtest, 7 Oct 2026

Two seasons of closing totals (KillerSports, 2,616 regular-season games
with a close) joined to the two season ledgers. `tools_backtest_nhl.py`
reproduces it. The market at the close went 1,242-1,257-117, residual mean
−0.02, spread 2.31. Each input was asked the question the baseball weights
were earned on: when it said over, did the game land over the close?

| Input, against the close | Games | Slope | Implied weight | Verdict |
| --- | --- | --- | --- | --- |
| Last-ten total average | 2,445 | +0.14 | 0.6 | kept, weight 0.8 → 0.6 |
| Season shot rates (the shots in the goalie gap) | 2,445 | −0.72 | negative | **removed from scoring**; betting with it 49.1% |
| Season goal rates | 2,445 | −0.43 | negative | never an input; stays out |
| Prior-season expected goals, 2025-26 (MoneyPuck 2024-25) | 1,308 | +0.45 | ~3 | one season read right... |
| Prior-season expected goals, 2024-25 (NST 2023-24) | 1,226 | −0.46 | negative | ...the other read wrong: a coin |
| This season's expected goals to date, the slate's input (NST, 2024-25) | 1,223 | −0.31 | negative | **shown, not scored**; a half-goal of lean 19-34 |
| This season's expected goals to date (NST, 2025-26) | 1,222 | −0.08 | none | confirms it: null the second season; a half-goal of lean 22-23 |
| Scratch counts (the officials pass; injuries by proxy) | 1,308 | | | no pattern by how many were out; one season |
| Referee crews: penalty rate to date (shrunk) | 2,343 | −0.45 / +0.46 (pooled −0.08) | none | crews DO predict tonight's penalties (slope 0.8); the total does not follow. Not an input |
| Referee crews: own over/under history | 2,343 | −0.67 / −0.80 | negative | a crew's past overs mean nothing; not an input |
| High-danger chances to date / last-ten xG / PDO to date | 1,223 | −0.03 / −0.20 / null | none | never inputs; stay out |
| First-period last ten (vs the period) | 2,445 | −0.003 | none | **shown, not scored** |
| Head to head, earlier meetings this season | 814 | +0.02 | 0.08 | **shown, not scored** |
| Back to back, the under | 696 | | | 52.6%, a label only |
| October over, blind | 324 | | | 54.9% both seasons (54.7, 55.2); +0.25 tagged delta from 7 Oct... |
| ...October 2026 on the card (closed 6.11, scored 6.08) | 75 | | | **retired 11 Oct**: the market carried it; blind over 33-39-3 |
| Goalie form, last five starts against his own season | 1,764 | −0.02 | none | a cold stretch does not predict over (both cold: 44.7% / 49.1% over); not an input |
| Starter relieved in his previous start | 241 | | | next game 47.6% over, −0.13; no bounce; not an input |
| Rest matrix beyond back to back (both 2+ days, etc.) | 2,616 | | | signs flip between seasons; nothing beyond the back-to-back label |
| Closing total level (5.5 / 6 / 6.5) | 2,616 | | | 5.5s run over the number on average but 50-53% over; 6.5s 46-51%; not an input |
| Favourite size (home moneyline) | 2,616 | | | home +140 or longer: under 55.5% both seasons (277 games); watched, not scored |
| First period by rest, backup, month, close | 2,616 | | | 2+ rate 52.5 / 53.7%; nothing beats the close's own share; the P1 market is priced to the decimal |
| Goalies, the starters' blended lines, every game | 2,616 | +0.31 / −0.25 (pooled +0.07) | ~0.3 | near null until split by who is in net |
| Goalies, two regular starters | 1,744 | +0.07 / +0.92 (pooled +0.55) | ~5 | **kept at 1.6**; a tenth of a goal of lean 561-496 (53.1%) |
| Goalies, a backup in net | 767 | −0.84 / −0.94 | negative | **not scored**; the backup delta carries it |
| Special teams, power play and kill to date | 2,445 | −0.20 / −0.51 | negative | **shown, not scored**; both halves negative both seasons |
| One backup in net, the under | 737 | | | **53.7% (−0.18 under the close both seasons); −0.15 tagged delta** |
| ...the backup's own line cold | 182 | | | **57.5% (−0.44 under; −0.53, −0.39 by season); −0.25 tagged delta** |
| Three in four nights, the under | 849 | | | 52.1%, −0.13; not scored |
| Backups in both nets | 105 | | | sign flipped, no sample; nothing moves |
| Goals saved above expected as the goalie prior (MoneyPuck, last season), two regular starters | 1,683 | +0.07 / +1.06 (pooled +0.52, t 1.6) | | **not an input**: the raw prior measured +0.24 / +1.08 (pooled +0.72, t 2.3) on the same games; raw and GSAx together, raw +0.89 (t 1.7), GSAx −0.22; the two priors agree at r 0.80 |
| ...the sheet's goalie lean bet AT THE LINE, two regular starters | 1,683 | | | a tenth of a goal 549-537 (50.6%), −38u; three tenths 143-120 (54.4%, 263 games), +10u: a weight in the blend, not a bet |
| Time-decayed form (half-lives of 3 to 40 games and 7 to 60 days) against the flat last ten | 2,445 | +0.08 to +0.17, every t about 1 | 0.3 to 0.8 | **nothing beats the flat ten beyond noise** (flat ten +0.06, t 0.6 under the parity anchor); the longer windows read +0.3 in 2024-25 and zero in 2025-26 |
| Residual form: each club's totals against its own closes, flat and decayed | 2,444 | −0.01 to −0.20 (season to date −0.11 / −0.41) | negative | a club's recent over/under record against the market does NOT persist; the trend platforms' product, and it reads the wrong way |

The first period's share model is dead on: 1.747 predicted from the close
against 1.744 scored, and the 2+ rate climbs with the line as it should.

**In-game structure, measured 11 Oct 2026 for the live project** (not
pregame inputs). A starter faces every shot in about 89% of games; a relief
goalie appears in 10.6%, after the starter has allowed 3.6 on average, and
those games score 7.6-8.0, which is selection, not a signal. The goalie
comes out of the net late for the extra attacker, not for a bullpen: by the
margin after two periods, a tied game scores 2.04 in the third with 0.35
empty-net goals and goes to overtime 35-42% of the time; a one-goal game
2.15 and 0.41; a two-goal game 2.3-2.4 and 0.48; three or more 2.0 and 0.25.
After the first period the rest of the game averages 4.2-4.6 goals whatever
the first period scored, so the first period's goals carry straight to the
final: with 0 in the first the game finishes over the close 15% of the
time, with 1 about 27-39%, with 2 about 54%, with 3+ about 80%. Home teams
score 0.91 of the first period's 1.74 to the road side's 0.83.
The detail pass (`slate.py nhl-ledger --season X --detail`, run by the
user the same night: 2,624 games, every one with both starters, their
lines, power-play goals and penalties) settled the last two scored inputs
and found the backup flag.

**The league constants are measured; the weights are partly measured.** The ledger
fixed the level, the lumps, the period share and the spread on 2,624
games. What it cannot fix without closing lines is how much each input
should move the number off the market. Form (0.6) and goalies (1.6, one
season) are measured; shots, special teams, expected goals, the
first-period form and head to head were measured out. Every weight left
on the hockey card has a measurement behind it, and `tools_audit_nhl.py`
keeps judging them against the record as it accumulates.

## What the user types, from BetMGM

Total and both prices; both moneylines; the home puck line and both prices;
the first-period total and both prices. The slate fills the rest: goalies
(likely starters, save percentage, shots faced), shots for per game, power
play and kill, last ten, head to head, rest days. Closes the next morning
as on 2.0.

**Recent form** (5 Oct 2026, at the user's request) is a panel on the
hockey card, shown, not scored: each side's last five finals with the
score, the score after one period, shots for and against, who started in
net, and how the game ended, read from the box scores and game pages the
slate already fetches. The slate writes both sides as one JSON input
(`nhlform`), so it rides through the form, the draft and the row like any
other box, and the panel adds a summary line per side with flags for 35+
shots against a night, 25 or fewer for, and two goalies used. Nothing in it
moves a number: three games of scores is noise dressed as a trend, and
form measured null over a baseball season. It exists to catch what the
season line hides, and to let the record split on it later — the first
period line is the hockey first-five, and whether a team's recent first
periods say anything about tonight's is a question the log can answer.

**The league ledger** (5 Oct 2026, at the user's request: "build the
league ledger and have the data align to help the model... a path to a
correct total or first period totals like MLB"). `slate.py nhl-ledger`
keeps every regular-season final in the league — period scores, shots,
empty-net goals, overtime or shootout — in `nhl-ledger-SEASON.json`, one
landing page per new game, and prints the league's measured figures against
the hockey book's a-priori constants: goals per game, overtime rate,
empty-net rate, first-period share, first-period goals per game and its
0/1/2+ split against the Poisson, shots per team, league save percentage,
and the raw spread of totals. The constants change by hand when the sample
is there (100 games), with a note, so Python and JS stay one model. The
ledger also feeds the sheet directly: each club's **first-period last ten**
(for plus against) goes on the slate once a club has five finals, and the
first period scores it as an absolute at the form weight (0.8 against the
market's 4.0), both sides or neither — the hockey counterpart of the F5
starters, and the first non-market input the period has. Unmeasured; on
the log to earn or lose it.

**Expected goals** (6 Oct 2026, from the user's download of MoneyPuck's
team file). Every shot attempt weighted by where it came from and how, so
a backdoor tap-in is not a sixty-foot wrister: the best-supported team
input in hockey analytics. The slate fetches the season's team file
(`moneypuck.com/moneypuck/playerData/seasonSummary/<year>/regular/teams.csv`,
or a `teams.csv` saved in the folder when the site cannot be reached), takes
each club's `all`-situations xG for and against per game once it has five
games, and writes the **league mean of the same table** beside them, which
is what the sheet shows it against — the WNBA pace lesson, that a league
constant must come from the table the inputs come from (3.05 is the
fallback). Each side's offence into the other's defence, the gap shown.
All four figures or none.

**Shown, not scored since 7 Oct 2026.** The user saved Natural Stat
Trick's game table (every game of 2023-24 and 2024-25, each side's xG for
and against, all situations), which let the input be built the way the
slate builds it: each club's per-game xG to date, five games in, against
the table's own league mean to date. Against 1,223 closing totals of
2024-25 it ran the wrong way (slope −0.31; betting a half-goal of lean
19-34), in every third of the season but the last. Last season's xG,
which the first backtest had read at +0.45 on 2025-26, read −0.46 on
2024-25 with the 2023-24 table: a coin across two seasons. High-danger
chances to date were null (−0.03), last-ten xG null (−0.20), and PDO to
date said nothing. The market has it; the weight 1.2 is gone, and the
boxes stay on the card with the gap in the why list.

**The crowd** (5 Oct 2026, at the user's request: "add the over/under %
for tickets... can we test this?") is two boxes on the hockey card, over %
tickets and over % money, from the book's splits. With 65% or more of the
money on one side, the total's pick is chipped *with the crowd* or
*against the crowd* and the hockey total tile keeps each line. Shown, not
scored: in baseball no threshold beat a coin, and a ticket/money gap of 20
points or more is only ever a note. The hockey record decides whether
hockey is different.

## The board, for hockey

Same two lists as 2.0, with one rule of its own. On the straight bets a
verdict whose price is steeper than its chance stays on the list in MLB,
on the strength of the MLB record (12-7 on #1's bands). A hockey verdict
has no record behind it — its bands were 3-5 on the first 31 games, every
one a thin over on a league save percentage that read every goalie cold —
so a hockey verdict lists only when it also clears its price. Asked for on
5 Oct 2026: "it gives a bet signal at 53% but doesn't cover". The band
itself is unchanged (BET at 53% on the resolved probability, as in MLB), so
the hockey record stays comparable to baseball's; what changed is that the
band alone no longer puts a hockey row on the list.

## Grading

The final score includes overtime and the shootout — a shootout win is a
one-goal margin, as the league records it — which is what the moneyline and
the puck line settle on. The first period grades from the period score,
typed in the P1 boxes (stored as `f5a`/`f5h`, the period score fields the
card already had), and a period that exceeds the final is `invalid`. The
record keeps an NHL block in goals with tiles for the total, the first
period, the moneyline and the puck line, plus the two fours and beat the
close.

## The upset signal, 16 Oct 2026

The user: "I want the model to also look for potential upsets too between
matchups based on certain trends or patterns." The question was put to the
sides backtest's rows (`tools_backtest_nhl_sides.py`, 2,616 games over two
seasons with a closing moneyline): when did the dog win outright more often
than the market priced, and on what signal? The dog's wins against the
market's expectation, by signal (`scratchpad/nba/dig5.py`):

| Signal | Games | Dog wins vs priced | By season | Dog ML at the close |
| --- | --- | --- | --- | --- |
| **The dog's goalie a backup** | 327 | 158 vs 134.0, **+7.4 points (z 2.7)** | +6.3 / +8.3 | **+39.3u** |
| The dog on a back to back | 173 | 83 vs 73.1, +5.7 (z 1.5) | +5.1 / +6.6 | +18.1u |
| The favourite on the road | 931 | 414 vs 390.2, +2.6 (z 1.6) | +2.8 / +2.3 | +11.2u |
| The dog's xG difference better by 0.3+ | 252 | +4.1 (z 1.3) | −7.1 / +12.7 | +8.1u |
| The favourite's goalie a backup | 440 | 168 vs 173.9, −1.3 (z −0.6) | −2.6 / 0.0 | −41.8u |
| The favourite on a back to back | 390 | 138 vs 149.7, −3.0 (z −1.2) | −7.2 / +0.8 | −54.4u |
| The favourite rested 3+ days more | 196 | −4.6 (z −1.3) | −6.3 / −2.7 | −31.7u |
| Two or more against the favourite | 489 | +0.3 (z 0.2) | −3.8 / +4.2 | −24.4u |

The pattern is the one the total showed: the market moves for the
publicised disadvantage and moves too far. A backup in the DOG's net is
priced as if the dog cannot win, and the dog wins 7 points more often than
that, both seasons, +39 units at the closing price. A backup in the
favourite's net, or a favourite on tired legs, has the opposite shape: the
market over-bumps the dog and the dog wins less than priced. Stacking the
signals adds nothing.

**On the sheet.** The dog's backup is scored: `DOG_BACKUP_LIFT` puts +5
points (two-thirds of the measurement) on the dog's win chance, tagged, and
the moneyline becomes pickable on that row, so the dog reaches the straight
bets and the parlay legs when its price agrees. The ML tile on the record
keeps the dog's line on those rows ("the dog with a backup in net W-L"). The
dog on a back to back and the favourite on the road are named on the card's
**Upset watch** note and on the board's **Upset watch** section, not scored.
The favourite's backup and the favourite's back to back are named as NOT
upset signals, so the Backup tick is read the right way round: it is the
dog's tick that matters. The NBA has its own watch with nothing scored
(NBA.md).

## The alternate totals with a verdict, and the likelier parlay four, 19 Oct 2026

The user, testing by typing an alternate number into the Line box: "for the
NHL model add the strong bets, max bets to the cards as well... the Sharks vs
Maple Leafs shows max bet over the 5.5 total." Then: "do the same thing for
the parlay four as well, with the likelier on this game showing the likelier
instead of the edge."

**The alternate total.** The hockey engine now prices every alternate number
the odds file carries on the sheet's side with the same projection split, and
the one that reads STRONG BET or MAX BET with an edge becomes a market of its
own, `alt`: on the rail as a row and as a card under the pick, on the board in
its own section and in the table, and graded as the full game at its own
number on its own record tile, "Alternate totals". It is never the pick and
never a value leg. The band is the chance, as on the main number, and the
card says what that means: at −215 the book already asks for 68%, so a MAX
BET at 72% is four points of edge, and the edge is the figure to read. The
Line box stays on the main number.

**The parlay four.** From today each game's leg is the likeliest priced side
on the game at any price, the alternate included, ranked by chance; the card
says whether the price agrees and names the value side it passed over. Up to
today the four were the best value legs with #1's verdicts first, and under
that rule they went 17-14-2 in MLB and 13-16 in the NHL. The tile is now "The
parlay four, likelier legs" and grades the four as the board builds them. The
honest expectation, from the likeliest-at-any-price record (160-83, −3.9u)
and the two-leg parlays (57-82, −27.6u): four favourites at the book's
prices will hit often and pay less than they should. The record decides.

## The starting five on the NBA card, 20 Oct 2026

The user: "Would it be possible for the NBA model to show the starting
lineup for that matchup as well, maybe next to the who's out section?"

The slate's NBA run now reads RotoWire's NBA lineups page beside the injury
page (`slate.py`: `parse_rotowire_nba`, `nba_lineups`, the row's `nbalineup`
box) and the Who is out card renders it under the injury list: a **Starting
five** block, two columns, each side's five with the position, a badge that
says **expected** or **confirmed**, and the may-not-play men with their
status under it. A side RotoWire has not posted says so. The box rides in
the row with the rest of the slate's fields, so a reopened row shows the
lineup as it stood when the row was added, and the NBA example carries one
(the 76ers expected without Embiid, the Knicks confirmed without Robinson).
Shown, not scored: `nba.engine.js` renders the box in `nbaLineupPanel` and
reads nothing from it. The page's build stamp is 2026-10-20.

The same day, on the Props tab (the user: "for last games for the players,
could you highlight their scored numbers so it's easy to see?"): the why
list's last-games line marks each game's stat in its own box, green when it
beat the prop's line, red when it fell short, grey on the number, a missing
one plain, and ends with a tally, "7 of 10 over 24.5" (`props.engine.js`,
`propsLogGame` and `propsLogTally`). The line is the prop's own, so the
marks read the same way whichever side the sheet took.

**The form's clubs on a card row, 21 Oct 2026.** The user's backup of the
21st had "Islanders ML" and "Islanders +1.5" on Celtics @ Pistons, and
"Celtics ML" on Thunder @ Spurs. The NBA engine's `readNba` took the two
clubs from the form (`$("away").value`) rather than through `txt()`, so when
a slate or odds file merged into a card row and the row was re-scored
(`scoreMatchup`, which points `txt()` at the row's inputs) the moneyline and
the spread were named after whatever game sat in the form at the time. The
sides (HOME, AWAY) and so the grades were right; only the labels were wrong.
Fixed at the source (`txt("away")`), the form's panels no longer redraw
during a row's re-score (`if (!SRC)`), and the page relabels any such row by
side from its own clubs once on load (the build tool's "relabel" patch). The
harness re-scores a basketball row with a hockey game in the form and reloads
a mislabelled one.

## The prop's own panel, and what moves it, 21 Oct 2026

The user: "leave the best bet cards the way they are but when I click one,
could you have it open a page or something with the details of the prop
instead of in the list below... it's a little difficult to read the prop
details." Then: "highlight the areas of the prop bet that are helping with
the prediction the most."

**The panel.** A best-prop card opens the prop over the page
(`#propDetail`, `props.engine.js`: `propsDetailHtml`, `openPropDetail`): the
band, the player with his position and club, the pick in large type with
the result chip when graded, the game and the book's line; six tiles
(chance with the model's and the book's over, price and what it needs, edge,
projection with one sigma, minutes, per 36); the why as a list; the last
games as a table with the marks and the tally; every book's line with the
carded one flagged. Escape, Close, a click outside or a sport button puts it
away. On the 22nd (the user: "the same for the entries on the list so they
are easy to review as well") a row of the Every-prop table opens the same
panel, the inline why row under the table is gone, and **Previous / Next**
(or the arrow keys) walk the table's order from whichever prop is open, the
position shown as "3 of 42"; a panel opened from a best-prop card knows its
place in the table too.

**What moves it.** The slate's `props_project` now writes `base` (his own
rate at his own minutes) and `parts` beside the why: each factor's push on
the projection in the stat's units, the others held, pointing at its why
line. The regulars out, pace and the defence sum from the base to the
projection exactly; last season's prior and the minutes trend (his last
five against the season) say what sits inside the base. The panel ranks
them with a bar, green when the push is toward the pick's side and red when
it is away, names the biggest lever, bolds the two biggest levers' why
lines, and the card carries the top two in a fifth line. On the example,
Maxey over 25.5 with Embiid out: the regulars out +1.8 is the lever, the
Knicks' defence −0.7 and the pace −0.3 lean against, the prior +0.4 and the
minutes trend −0.4 sit inside the start. A props file from before the 21st
has no parts, so its panel shows the why without the ranking.

**The Why's bold lines are the reasons for the pick (26 Oct 2026).** The
user, on a panel whose two bold lines were a regular out (+0.49 per 36,
toward the over) and the pace (×0.954, against it): "are those the two
biggest reasons for the potential over?" They were the two biggest by size
in either direction, which read wrong. Now the two biggest levers toward
the pick's side are bold and green, each with a green tag ("the biggest for
the OVER", "the second biggest for the OVER"; then "colour the ones that
are the biggest for the over too, like green"), the biggest against it
carries a red tag ("the biggest against the OVER") and a red marker, a push
under 0.05 in the stat's units counts as neither, and the Why heading says
so. The bars above are unchanged, and the card's fifth line still names
the top two by size with their signs.

## The blowout test, and the props' centre, 22 Oct 2026

The second night of props (21 Oct) went 321-326 with the BET band 38-53:
seven of eleven games were decided by fifteen or more and the overs went
105-162 in them against 87-65 in the close games. The user: "go ahead and
build the blowout test and let's see if it matters."

**It does not matter as an input.** `tools_backtest_nba_blowout.py` joins a
season's ledger to the closing moneylines (the expected margin through the
engine's 12.5-point normal). Regulars do lose minutes with the expected
margin, 0.08 a point over two seasons (t −9; 1.4 minutes at twelve or more,
the favourite's regulars 1.9), and the bench gains 0.09, in both halves of
both seasons. But the stat projection's miss is flat across the expected
margin, the over rate 46-47% in every bucket of both seasons, and shading
the minutes by the fitted slope made the second half worse (points at 12+:
+0.17 to +0.82). The blowouts hurt after the fact, regulars −2.1 minutes
and −0.8 points in games decided by 15+, but the spread does not say which
games those will be: the 12+ bucket blows out 53% of the time against 31%
for a pick-em, and on the 21st two of the seven blowouts were favoured by
nine or more. Measured, not an input.

**What the test found instead.** The over rate at the projection's own
mean was 46-47% in every bucket, so the problem was never the blowout: a
box-score stat skews right, the mean sits above the median, and a normal
centred on the mean says 50% for a number the man clears 46% of the time,
41% on threes. The books post the median. `tools_backtest_nba_props_median.py`
measures the shift of the centre that puts the over rate at 50%: 0.08
sigmas on points (0.09 and 0.07 by season), 0.11 rebounds, 0.14 assists,
0.23 threes, 0.05 combined; a shift fitted on the first half of 2025-26 put
the second half's over rate at 50 ± 3 on every market. The slate now reads
the chance around the median (`PROPS_MEDIAN_SHIFT`; the projection shown is
still the mean, the why line names the median). Re-scoring the first two
nights' 829 props with the shift, their own lines and prices: 452-377
against 423-406 as shipped, the BET band 44-47 against 51-57, the sheet's
say-so 55.5% against 54.5% done where it had said 55.7% and done 51.0%. The
overs in the BET band fall from 88 of 108 to 62 of 91.

**The tab's own Is it working block**, the same day (the user: "a section at
the top similar to the 'is this working' on the other models... jazz that
up with some colors"). `propsRecordHtml(true)` renders at the top of the
Props tab: every prop with a side, then the BET band, the LEAN band and the
no-edge side as their own tiles; by market; by the edge the sheet claimed
(ten points and up, six to ten, three to six, under three, none); by the
centre the chance was read around (the mean to 21 Oct, the median from the
22nd, told apart by the why line, so the fix gets its own record from day
one); night by night as a table with the BET band beside; and says against
does by the chance claimed. In colour: a tile's record and units green when
the units are up and red when down, with a bar on its left edge, and does
marked green or red against says in the tiles and the tables. The card's
own block below the record stays as it was.

## The referees as a watch, 22 Oct 2026

The user, asked when the referee data would be scored: "add the tile so I
can see it build. I want to see what impact the refs have on the game,
even if small but can be measured." Under the NBA record, three tiles by
the crew's lean in the frozen two-season table (`nbaRefsWatchHtml` in
`nba.engine.js`, patched into `renderCalib` after the NBA verdict): crews
leaning over, crews with no lean, crews leaning under. An official leans
at 1.5 sigma over or under the close across 2024-25 and 2025-26 (the z of
his record in the row's referee table), a crew by the sum of its three.
Each tile: the season's over-under count against the close, the past
table's pooled over rate for those crews against this season's, the points
over the close a game, and a flat bet on the lean's side at −110. Rows
count once they carry a crew, finals and a close; the verdict names the
graded games missing either. Shown, never scored: the decision stays the
season's end, and the harness grades an over crew and a no-lean crew.

Reworked the same evening (the user: "add some color to the refs section...
a little more organized... have the ref section on the matchup be
highlighted, and if those particular refs are a signal or alert"). The
block is two tables now: one by the crew's lean (games, over-under, what
the past table says, this season's over rate in the over or under colour,
the standard error, points against the close, a flat bet on the lean), and
one by official for everyone who has worked a graded game on the card, the
leaning ones first, with his past record and z, this season's record, over
rate and points. On the matchup the crew gets its own card, **Referee
stats**, above Context (the user, later the same evening: "change the name
from context to Referee stats... make sure that's set up for all NBA games
moving forward"): the crew line highlighted in the lean's colour with a
badge ("Crew leans OVER · z +4.4", or "Crew even"), each official a chip
with his past record, his own lean and this season's record, the Crew box
and the league's link under it (`nbaCrewPanel`, `nbaCrewDetails`,
`nbaRefLookup`; the sentence itself is unchanged so the record's text is).
The Context card keeps the clubs' ranks alone. Every NBA row with a crew in
its box renders the card; a crew of three officials inside 1.5 sigma reads
"Crew even" in grey, which is the usual case. Under the chips, a **crew
call for tonight** (the user: "maybe a little prediction too"): the crew's
free throws against the league's (the one thing a crew predicts, t 7.3),
their points a game against the league's by history (the total did not
follow, t −1.0), and the past table's pooled over rate with these three as
a soft lean. Never scored; the referee watch on the record is the test.

## The team totals and the gap rule, 26 Oct 2026

The user's period-line pulls measured the simulation's derivative calls
(NBA.md, "The period lines"): the first half a coin, the quarters a watch
at best, and the team totals the one inefficiency, over two seasons. The
Simulation card's table gained two rows, the away and the home team total,
with the book's main line from the row's odds JSON (`nbaTeamTotalLine`:
the carded book first, the point whose two prices sit closest together),
the chance from each view, and under the line the number the game's own
total and spread imply with the gap (`nbaTeamTotalGap`). A gap of a point
or more is a call by the **gap rule**, chipped on the row; inside a point,
no call. The record block grades the sim's team-total calls like the
others and keeps the gap rule's own tally by side, with what two seasons
said beside it. The rule needs the team totals on the row, which the odds
run brings (`team` in the odds JSON), so a game added by hand shows "no
line on the row".

Withdrawn 11 Nov 2026: the two seasons read one book's alternate points
kept with another point's prices. The gap is a watch and the anchored home
team total carries no weight of its own; see "The team-total gap becomes a
watch" at the end of this file.

## The Simulation card, 25 Oct 2026

The user: "a simulation model for the super model... run the matchup 500
to 10,000 times to best determine how the game will likely end, tied in as
a scored metric, with confidence levels." The engine is `slate/nbasim.py`
(NBA.md, "The simulation"); the slate run plays each game NBA_SIM_RUNS
times, twice, and the row carries the results as histograms in the hidden
`nbasim` box: the total, the halves, the quarters, the margin and the team
totals, for the sim's own view and for the market-anchored one, plus the
anchor, the profiles, the shrink and the bands.

The card reads the chance of any line off the histograms, so nothing is
re-run in the page and the calls follow the line on the row as it is
typed. `nbaSimPanel` draws the head line (the runs, each side's mean, the
median total with its middle half, the margin, the home win chance,
overtime, the anchor), a table of every market with the own view's chance
and the anchored one for the row's line, each a chip with its side and
its band (LEAN 60, BET 65, STRONG 70) and the "worth" beside it (the chance
shrunk by what the replay found), then the medians by quarter and half,
the team totals and the fourth's share, and the two profiles.

`nbaSimRecordHtml` is the record: every graded NBA row's calls at LEAN or
better, from the stored histograms against the lines the row carried,
graded off the finals (the half from f5a and f5h, the spread and the
moneyline from the margin), tallied by view, market and band with says,
does and units at the row's own prices. It sits under the NBA verdict and
the referee watch in Is it working, and it is what the user asked for: a
scored metric from the first night, honest about what 70% means. The
example row carries a seeded block built by nbasim at build time
(`nba_example_sim`), so the Example button shows the card and the harness
can check it.

## The graded night joins the last games, 25 Oct 2026

The user, on a graded prop from the 24th whose panel listed the 21st and
the 23rd: "they only show the last date of 10/23 and not 10/24 for the
props that were on yesterday." The last games are the history the call
was made from, as the props file carried them, and the page never
rewrites a call; so the graded night goes under them instead, as its own
row: the date, the opponent with a "this game" tag, his minutes from the
grade file's box line (kept on the row as `amin` from today; older graded
props show a dash) and the stat marked against the line like the rest,
or DNP for a void. The tally in the heading stays the history's.

The user: "could the older graded props get their minutes filled in
too?" Loading a night's grade file again now fills the minutes in on
props already graded that have none, from the same box lines, and leaves
every result and actual as it was; the message says how many. The grade
files for the 20th to the 24th were rebuilt from ESPN in the container
and sent to him for that (they carry no close, which does not matter: a
grade file fills only blank closes, and those rows have theirs).

## A run without last season says so, 25 Oct 2026

The user's props file of the 24th: 403 props, 140 with a side and 135 of
those "no last season to blend", 263 with no side at all. The run had
read no 2025-26 ledger (the file's date in his OneDrive folder is the
next morning), and because a few dozen players already had sixty minutes
this season, enough projected that nothing looked wrong. The 23rd and the
25th blended normally. The load message now says when a file's run read
no last-season ledger: by the file's own `ledgers` block when it has one
(last season with zero games), or, for an older file, when more than half
the projections carry "no last season to blend". It counts the thin
projections and the props with no history, names the file and says to
run the props again before tip. A rookie's "no last season" is normal and
does not trip it; the test is the run, not the player.

## The page's memory moves to IndexedDB, 25 Oct 2026

The user's 10/25 backup: 298 card rows (1.9 million characters) and 2,171
props (3.8 million). Browsers count localStorage in two-byte characters and
stop at 10 MB in Chrome, 5 MB in Safari; the page was at 11.5 MB. The
props save, wrapped in a try/catch, had been failing quietly for about a
day, and the morning the page "showed nothing from 10/24 and would not
change the date" was that wall (he found his way back; the backup he sent
is the in-memory state, not what the browser had kept). A season of props
at 400 to 750 a night was never going to fit, so the storage moved rather
than the data shrinking.

`web/store.js` is `smStore`: the card, the props and the slate live in
IndexedDB, which holds hundreds of megabytes, behind a cache filled before
the page's own code runs, so every read stays synchronous and the page's
code changed only in name (the build turns its 14 `localStorage.` calls
into `smStore.` and wraps the page's one closure in `smStore.ready.then`).
A write updates the cache and goes to the database behind it; a failure
shows on the Saving tag instead of vanishing. The draft and the table
view stay in localStorage. On the first load, whatever the old keys hold
in localStorage moves over and is cleared from there, which also frees
the quota the small keys share. A browser without IndexedDB keeps using
localStorage as before. The harness goes through the store too, and
checks the move, a 6 MB props list through a reload, and that nothing is
left in localStorage.

## A game under way is left alone, 23 Oct 2026

The user, with the Bulls at the Bucks in the second half: "the Bulls game
keeps showing props when I run it for the other games... would that be a
reason when I pulled the odds and slate it shows them again?" It was, and
it mattered: The Odds API lists a game in play with in-play lines, so a
late odds run overwrote the log's close with a live number and a late
props run replaced the pre-tip calls with live ones. `odds_started` now
skips any event whose start is at or before the run (the odds run does
not even spend the credit), the log keeps the last pre-tip snapshot as the
close, and the props run says which games it skipped. The page guards a
file from an older run the same way: a game whose tip is at or before the
file's `generated` stamp has its props left out, and the message says how
many. The slate itself still lists a game in play (ESPN marks it not
final), which is harmless: the loader only fills blanks and refreshes the
five.

## A later slate refreshes the starting five, 23 Oct 2026

The loader fills blanks and never overwrites a filled box, so a slate
loaded an hour before tip could not bring the confirmed lineup onto a row
carded in the morning. The starting five is display only and changes
through the day, so from today a newer slate's `nbalineup` replaces the
row's (the build tool's "lineup refresh" patch beside the goalie-confirm
rule); every other box keeps the rule, and the record stays of the row as
logged. The user's question of the 23rd, "run the slate and the props before
the games again and then add them, then run the odds?", is answered in
`slate/README.md` step 5: the close comes from the odds log, not the page,
so the one thing a game day needs is an odds run after the games are
listed. The harness loads two slates onto a carded row and reads the five
from the second and the rest days from the first.

## The Every-prop table's view, 22 Oct 2026

The user: "is there a way for me to rearrange the rows? For example, all
the rebound props, or the points for a player, by chance percentage and
band." Every column header sorts (`propsTableRows`, `propsSortValue`): a
first click sorts numbers high to low and words A to Z, a second flips it,
a third goes back to the default, by game then by edge; the header shows
the arrow and the count line says what the sort is. Above the table, filters
by market, band, side and a player's or game's name, with the count as "12
of 111 shown". The view is kept in this browser (`callsheet3.props.view.v1`)
until Reset view clears it; the panel's Previous and Next walk the table as
shown. The harness filters the example to the rebounds, sorts it by chance
both ways, narrows it to Maxey's LEANs and resets.

## The sport buttons, 22 Oct 2026

The user: "rearrange the models to have Player props 1st, NBA 2nd and then
the rest." The buttons read NBA PROPS, NBA, MLB, NHL, WNBA now (the build
tool's "sport buttons" patch). The page still opens on MLB by default and
the MLB button still starts pressed; only the order changed.

## Recent form on the NBA card, 22 Oct 2026

The user: "add in the last 5 games for the teams like you do for NHL, with
the scores like first half, total and spread covered or no, and with a
little color." A Recent form card under Who is out (`nbaFormPanel` in
`nba.engine.js`, the hidden `nbaform` box the slate fills): each side's
last five with a W or L chip and the score, the half with an over or under
chip against the half's close, the total with its chip against the close,
and the spread from the side's view with COVERED or NO, the five summed
above the table. The closes come from the odds log by date and nicknames;
the spread rides in the log from today (the odds run's snapshots now keep
`sp`, `pl` and `rl` with their prices), and a past game without one borrows
the close from the sheet's own card row when the game is on it
(`nbaCardCloseFor`). A game with no close shows its score alone. The NBA
example carries five a side. Shown, not scored.

## The simulation on the prop, 26 Oct 2026

The user: "for the player props, I want to confirm the simulation is being
run for those as well, and I want the results attached to the player props
when I select them to see what the simulation did in regards to how it was
scored for the player prop for that player." The props run plays each game
the same 10,000 times as the slate (NBA.md, "The runs on every prop") and
the file carries a `sim` block on the game row and on every projected prop.
The prop's panel renders it as a **Simulation** section under What moves
it (`propsSimHtml`): six tiles, his club's points in the runs with the
middle half against its points a game by the ratings alone, the sim's
full-weight read of his number against the model's projection, the
**matchup lever** in colour as the one part the score takes (green toward
the pick, red against; none on rebounds), the blowout chance, overtime and
the game's possessions, then a paragraph that says in words what was
scored and what is shown. A prop from a file made before the runs says so
and asks for a props run with the current slate.py. The Example's props
carry a seeded run and the matchup lever, so the panel shows the section
and the harness checks it.

**A later slate on a carded game** (the user: "will the simulation update
when I re-run the games closer to start and determine the final starting
lineups?"). A game already on the card used to keep its first run's
`nbasim` and who-is-out boxes, as it keeps every filled box; now the
injury report (`nbaout`) and the simulation (`nbasim`) follow the newest
slate the way the starting five does, so the Simulation card and its
record carry the run nearest tip. Neither is read by the engine, so the
row's picks do not move; the line, the prices, the ratings and the rest
days stay as logged. The simulation reads ESPN's injury report (Out and
Doubtful), not RotoWire's five: a man benched but active is not an
absence to it. Props reload the same way they always did: an ungraded prop
is replaced by the newer file, its `sim` with it.

## The bets you take, 26 Oct 2026

The user: "add a select or picked option for the props or bets I take,
that way I can see on the page the ones I will place." And: "don't break
anything." So the mark is extra state that nothing scores or grades from.

A **Take** button sits on every priced market row of the day board, on
every pick card (the parlay four, the straight bets, the likeliest side,
the alternate totals) and on every projected prop (the best cards, the
Every-prop table's last column, the prop's own panel). Clicking it marks
the bet and lights the row or card green; clicking again unmarks it. The
button is caught before the row or card underneath opens anything
(`web/take.engine.js`, a capture-phase click handler).

On a card row the mark is the market's `take`: the side, the pick, the
price and the chance **as shown when it was marked**, because the board
can show either side of a market (the likelier side or the value side)
and the mark has to say which one was taken. On a prop it is a flag. Both
are kept with the card and the props in IndexedDB; the market's mark rides
through a rescore, a second Add of the same game and a slate that fills a
blank box (`carryTakes`, by market and, for an alternate, by its number),
and a prop's mark rides through a reload of the night's props file.

**Taking tonight** sits at the top of the day board, above the parlay
four: one card per marked bet on the board's date (the pick, the chance,
the price and what it needs, the matchup, the result once the game
grades) and the marked props for the same date, with a summary card
(how many, graded W-L-P, units at one unit each) and a copy button. The
Props tab has its own **Taking** section above the best props, with a
count and a copy button; Copy props as text prefixes a marked prop with
TAKING.

**What you took** is a block in Is it working: every marked bet that has
graded, game bets and props on two tiles, says against does and units at
the price shown when the bet was marked. The props record also carries a
"taken" line and a tile. A graded row or prop cannot be marked after the
fact (the button becomes a TAKEN chip once the game grades, and a mark on
a graded row is refused with a note), so the taken record is of bets
marked before the game.

**The simulation's calls** (the user, with the Simulation card on the
screen: "let's say I decide to go with the Thunder team total under 119.5
at 72%; I would like to be able to select from this field too, for
tracking purposes, and to show on the take for the home screen"). A Take
button sits under every chip on the NBA Simulation card, both views, and
beside the gap rule's call. The mark lives on the card row as
`simTakes`, one per view, market and side, and keeps the call as the card
showed it when marked: the line, the book's price on that side (from the
row's boxes, or the team total's own line), the sim's chance, its worth,
its band and the pick in words (`toggleSimTake`, nba.engine.js). The game
has to be on the card first, since the row is where the mark and the
finals live: until it is, the button is greyed with that hint. Taking
tonight lists a simulation call as "TAKING · NBA · SIMULATION" with the
view it came from; the copy text names it; What you took grades it on
its own tile, "Simulation calls taken", the way the sim record grades (the
half from the half-time score, team totals from each side's final).

## The Simulation card's band comes from the worth, 26 Oct 2026

After a 71% own-view team total read STRONG and lost by seventeen, both
seasons were replayed with the own view's team totals added (NBA.md, "The
own view's team totals, replayed"): null. `nbasim.SHRINK` now carries the
team totals by view and side (anchored home 1.5, anchored away 0.3, the
own view 0.3), `nbaSimWorth` falls back to those for a row stored before
the split, and `nbaSimCalls` reads each call's **band off its worth**
instead of its raw chance. The chip still shows the sim's chance; the band
and the colour under it say what the replay found that chance to be
worth. The sim record and the phone sheet follow, since both read the
band from the same calls.

## The levers' tally, 26 Oct 2026

The user, with a Ziaire Williams over on the screen whose What moves it
showed every bar green: "if I wanted to find props like this one, with
multiple green bars pointing toward the implied result." `propsLeverTally`
counts a prop's factors pushing toward the pick's side and against it (a
push under 0.05 in the stat's units counts as neither), and the count is
put where it can be found: a **Levers** column in the Every-prop table
(▲ toward, ▼ against; green when every lever leans the pick's way, red
when more lean against), sortable like the rest with the most agreement
first; a **levers** filter beside the others, "every lever toward the
pick" or "more toward than against", remembered with the view and
cleared by Reset view; a tag on each best card; and the words on the
panel's What moves it heading. The tally is shown, not scored: it says how
many of the measured pushes agree, not how big they are, and the chance
beside it already carries their sizes.

## Tonight on your phone, 26 Oct 2026

The user: "a QR code or something I can scan with my phone camera that has
the model picks that I can view on my mobile, even if view only." The
picks live in this browser's storage, so the phone has to be handed them.
The **Phone QR** button on the day board makes a code that carries the
night's picks themselves: `phonePayload` gathers, for the board's date,
the bets marked Taking (card, simulation and props), the parlay four, the
best straight bets, the likeliest sides, the best twelve props and the
NBA simulation's calls at BET or better with the gap rule's; `phoneEncode`
deflates the JSON and base64url's it into the hash of a link to `m.html`,
a small read-only sheet published beside the page; the QR encoder is
Kazuhiko Arase's qrcode-generator 1.4.4 (MIT, vendored in `web/vendor`,
no network). A code holds about 2,900 characters, so `phoneFit` trims from
the least important end when a night runs long (the likeliest list, then
the simulation's calls, then the props) and the sheet says what stayed
off. Nothing is uploaded and nothing is stored: the code is the data, made
fresh on each press; the page is private, so the phone opens the link
signed in to claude.ai. `web/m.html` decodes the hash (DecompressionStream
on the phone; a browser without it is told) and renders the sections as
cards with the result chips, in the page's light and dark looks. The
harness makes a code on the example board, decodes it with an independent
decoder (jsQR) off the rendered modules, and renders the sheet.

On claude.ai the code's link never reached the phone with its picks; from
11 Nov 2026 the sheet goes through the page's own store there. See "The
phone sheet through the page's store" at the end of this file. The code
in the link is still how it works off claude.ai.

## The props reviewed: usage, the role, the floors and the same-game pairs, 26 Oct 2026

The user, with a night of props behind him, asked about four things he
reads on a prop: a usage rate of 24% or more; the alternate lines a man
clears 95% of the time (Sengun 10+ points, 5+ rebounds, 3+ assists); the
matchup against a bottom-ten defence by position; and a true probability
with positive edge. Then the pattern in the ones that landed first, two
props from one game as a parlay, and two Lakers starters, Ziaire Williams
over 8.5 points and Matisse Thybulle over 5.5, both cleared early. Each was
measured on 2025-26 before anything was built (`tools_nba_usage_floors.py`,
NBA.md), nothing that scored was touched, and what measured went in:

**Usage.** It was not on the page. The slate reads it now (`props_usage`:
the share of his club's possessions he ended on the floor, this season at
three games, else last season's) and the panel shows it as a tile, "29.5%
of his club's possessions, this season". What it measured is not what the
user expected: the over rate at the projection's median is 50% in every
usage bucket, so a star's usage says nothing about which side lands. What
it says is how far the projection misses: a man at 24% and up misses by
0.93 sigmas, a man under 18% by 1.13, and the split holds from the first
half of the season to the second. That factor is in the sigma now
(`props_sd_factor`, the side unchanged): a star's chance reads sharper
either way, a role player's wider, and the why says so. A **usage** filter
in the Every-prop table (24% and up, 18 to 24%, under 18%) finds the ones
he asked for.

**The Usage column** (later the same day, the user: "on Every prop on the date, a section for usage rate too?"): his share with S for a starter or B off the bench, green at 24% and up, sortable highest first, beside Levers and Sim.

**The role.** The Williams and Thybulle pattern is a real one: a starter's
miss runs about one sigma at every usage, a bench man's 1.15 to 1.25 at low
usage, because the starter's minutes are the steady part. The role comes
from RotoWire's five when the run has it (`props_role`, "RotoWire's
confirmed five"), else whether he started his last game; it picks the
starter's or the bench's sigma table, and it is a tag on the panel's heading
and a **role** filter beside the others.

**The floors.** `propFloor` is the whole number the median less z sigmas
rounds down to, at 95, 90 and 80% (z 1.645, 1.282, 0.842). The panel's
Floors section says "95% of nights: 10+ · 90%: 13+ · 80%: 15+ points", and
when he has two or more markets on the night, his 95% floors across them
as a ladder, "10+ points, 5+ rebounds, 3+ assists". Measured: the 95%
floors cleared 97.5% of nights, the 90% 93%, the 80% 82%; posted as a
book's whole number the 95% line cleared 98%; and one man's three 95%
floors all cleared 96.5% of nights against the 85.7% independence would
say, his minutes carrying all three. Honest to conservative. The books'
alternate-line prices are not pulled (a second market a game on the feed,
about twice the credits), so the floors are shown, not priced.

**The matchup.** Already scored: the defence's lean by position per stat,
from the ledger's own table, at the weight that held from one half of the
season to the other (0.75; 0.4 on threes), with HashtagBasketball's rank
beside it. A fantasy-points-allowed rank is the same levers added up, so
nothing new was built for it.

**A true probability with positive edge.** That is the Chance column
against what the price needs, and the BET band at three points of edge and
55%; the Is it working block is the test of it.

**Same-game pairs.** `propsPairs` makes tickets from the date's projected
props at 52% or better: the likeliest four legs a game, every pair of them
a ticket, likeliest first, eight at most. The chance both land is the
product of the two chances times what the season measured for the pair's
kind, capped at the lesser leg: two players' props land almost as
independence says (23.7% of pairs on one club both over the median, 25.2%
on opposite clubs, against 25.0%), so two overs on one club carry 0.95 and
two players 1.0; one man's two markets land together more often (28 to
29% against 25%), 1.15, and his points with his threes 38.2%, 1.5. The
ticket's price is the two legs' prices multiplied, what it needs is one
over that, and the card says whether the price agrees. The tickets are
rebuilt from the rows every time, so a graded night's tickets are the
night's as it stood and the record grades them on their own tile,
"Same-game pairs, at the parlay price", a pushed leg dropping out of the
ticket as the books do it. The phone sheet carries them.

## The simulation's stats on the Props page, 26 Oct 2026

The user: "add the simulation stats to the Prop page as well." The game's
simulation had lived only inside a prop's panel. Now the props run's block
for each game (`row.sim` in the file: each club's points with the middle
half against the ratings' points a game, the total, the margin, the home
win, the blowout and overtime chances, the pace and the regulars out) rides
on each of the game's rows, compact (`gsim`, `propsGameSim`), and the tab
shows it three ways:

- **The simulation on the games**, a strip above the pairs and the picks
  with one card a game (`propsSimStripHtml`): "PHI 103 · NYK 116 total
  219", the favourite by the mean margin, the home win, the total against
  the book's with the gap, each club's middle half against its ratings'
  points, the blowout, overtime, the possessions, each club's regulars out
  in points per 100, and how many of the game's props the sim's read sides
  with. A file loaded before the strip existed carries no game block, so
  the strip rebuilds most of it from the props' own sim blocks
  (`propsGameSimFromRows`, the total marked "about"); a file from a run
  without the simulation says so in a dim card.
- **The Sim column** of the Every-prop table: the sim's own read of the
  stat (his per 36 at his minutes scaled by his club's runs), green on the
  pick's side of the line, red against it, plain on the line; sortable by
  the gap toward the pick; a **simulation** filter beside the others keeps
  the props the read sides with, or against; Reset view clears both.
- **The best cards' last line**: "Sim reads 27.7 v the 25.5 line, on the
  OVER's side · PHI 103 (94–111) · blowout 52%", green or red. The phone
  sheet's props carry the read too, and Copy props as text.

Shown, not scored, as before: the scored part of the simulation is the
matchup lever at half weight, the weight that measured.

## The pair's own panel, and the pairs you take, 26 Oct 2026

The user: "when I click on the same-game pairs they don't open to show
any details; I'd like something similar to how the props are for the
singles." A ticket card opens the same panel the props use
(`propsPairDetailHtml`, `openPairDetail`): the band ("Same-game pair · the
price agrees"), both legs in the title, the chance both land with the
parlay price and what it needs, five tiles (both land, the parlay price,
the edge over it, each leg's chance at its price and band), then **How the
chance is made**: each leg's blended chance, the measured sentence for the
pair's kind (two players almost independent, two overs on one club ×0.95,
one man's two markets ×1.15, his points with his threes ×1.5), the product
written out and the cap at the lesser leg when it bites, the two decimal
prices multiplied into the ticket's price and what that needs, and by how
many points the price agrees or asks more. Under it each leg in a box of
its own: its chance, price, edge and band, projection and line, minutes,
usage, the Moves it line with the levers' tally, the sim's read in green or
red, the last-games tally, a button to the leg's own panel and the leg's
own Take. Previous / Next and the arrow keys walk the night's tickets
(`pairsOrder`), and a leg's panel opened from a pair walks the table as
before.

**A pair you take.** Take this pair on the panel, or Take on the card,
marks the ticket on both legs as the other leg's key (`pairs`), so it rides
through the file loaded again like a prop's own mark and the ticket is
rebuilt from the two rows as the night stood (`propsPairTicket`,
`pairTakesOn`). The marked tickets list under Taking on the tab and under
Taking tonight on the board (counted in the summary as same-game pairs),
copy as text, go on the phone sheet, and grade as the Same-game pairs tile
grades every ticket: a pushed leg drops out, a lost leg loses it. The tab's
record says "pairs taken" beside "same-game pairs", and What you took
carries a **Same-game pairs taken** tile at the parlay price. A graded
ticket cannot be marked after the fact. Found by the harness while
checking this: a slate load graded the props after the board had been
drawn, so Taking tonight showed the props' and the pairs' results only on
the next render; the board is drawn again once the props grade.

## What happened on each of his last games, 26 Oct 2026

The user, on P.J. Washington's panel with three of his last games marked
red: "on the last games, the ones that didn't cover, is there a way to put
next to those losses what may have been the factor that led to the loss?"
Then, on the first file: "I want them all to look like the Embiid one; I
want all the last games to have that info." The box has most of the answer,
and the slate writes it beside every game now (`props_game_factors`, the
sixth element of each `log` entry), five items at most, in this order:

- **The night's causes.** A regular of his club back or out that night,
  with the measured direction on the markets the pooled rule moves ("out
  (26 mpg, a lift for him)", "back (26 mpg, the lift gone)"; nothing on
  rebounds and threes, where the rule measured null), after the user read a
  green "back" as a help; a blowout of fifteen or more; a start when he
  usually comes off the bench, or the bench when he usually starts.
- **What stood out**, ranked by its size in the stat's units: his minutes
  three or more off his usual (or 12% of it), his shots (FGA + 0.44 FTA)
  two or more off his usual at those minutes (or a quarter of it), his
  shooting twelve points of field-goal share off his season's on four
  attempts or more, "cold" or "hot".
- **The plain box** for what did not stand out: his minutes against his
  usual, his shots against his usual at those minutes, his makes of his
  attempts, and the margin, won or lost by.
- **For a rebounds or assists prop, who had them** (27 Oct 2026, the user on
  Cameron Boozer's seven: "did he get less rebounds because of the defence,
  or was someone else on his team getting them?"): his share of the club's
  rebounds (or assists) that night against his usual share, standing out at
  five points off, and the teammate who took three or more over his own
  usual, named: "4 of the club's 42 rebounds, 10% (his usual 27%) · Cedric
  Coward took 11 (his usual 5)". The game logs keep the club's totals and the
  taker for it (`treb`, `tast`, `grab`, `dish`); a PRA prop names the taker
  without the share lines.
- **Overtime**, and a game five possessions or more off his club's own pace.
- **On a PRA prop, the three behind the total** lead the line (27 Oct 2026,
  the user: "how many pts, reb and ast each for the total"): "17 pts + 9 reb
  + 6 ast = 32", with the rest as it is and one more item allowed.

"His usual" minutes, shots and shares are this season's once he has three
games (a man in a new role reads as he is now: Ty Jerome's 30 minutes read
against his 32 as a Memphis starter, not his 25 off Cleveland's bench), else
with last season's thirty behind them; his shooting share needs ten games
before this season stands alone. With nothing to compare against the plain
box still reads.

**The graded night's own row** (27 Oct 2026, the user: "how come there is no
info for their game yesterday?"): the grade file carried only his minutes
and the stat. `nba-grade` now writes the same line for every man on every
box line, per market (`nba_grade_what`: the ledgers beside the slate, the
night's own games added when the ledger has not caught up), and the page
keeps it on the graded prop (`awhat`) and shows it on the "this game" row;
a second load of the night's grade file fills it in on rows graded before.
A rebounds or assists prop reads no shots or shooting. The regulars come
from `nba_club_regulars`: a man on 24 minutes a game over five games with
the club this season, or, until he has five, over ten games last season
(`nba_prior_mpg`); he is out when the game's own injury list names him and
he did not play, or when he is missing from the box between his first and
last game with the club, so a man traded in is not "out" before he arrived,
and a man out since opening night is. Back is a regular who sat the club's
previous game and played this one. Measured on this season's first
fourteen games with last season behind them: every one of 322 player-games
reads a line. The panel's **Last games** table carries it as a **What
happened** column, the first item bold in the colour of the game's mark,
red under the line and green over it, and the graded night's own row gets
his minutes against the games above it. A file from before carries none
and the column stays away. The game logs now keep his shots and makes, the
club's final margin, overtime, the game's pace and the club's regulars out
or back, for this. Shown, never scored.

## The regulars-out lever, re-examined, and a thin history's sigma, 27 Oct 2026

The user, after a week of props: "for the cards with the red for the
regulars out the unders tend to go over; should the regulars being out be
weighted more? Flagg played 40 minutes and got 11 assists against the under
5.5." His week agreed with him on the face of it: the props with a
regulars-out lever of 1.5 or more went 118-153 at a 55% say-so, on BOTH
sides, which is not a lift too small (the unders would have lost alone) nor
too large (the overs alone) but a chance too sure of itself on those nights
and a lift landing on the wrong men. `tools_nba_out_targeting.py` asked
2025-26 (NBA.md has the numbers): the minutes lift lands on the bench and
the low-minute men, not the starters the props are mostly about; the points
lift lands on starters and high-usage men; an absent creator lifts his
teammates' assists where an absent scorer does not; but a rule re-targeted
by role, fitted on the first half of the season, beat the pooled rule on the
second half by a hair (points rmse 6.200 against 6.211 with a regular out),
and the chance's spread with regulars out is 0.96 to 0.99 sigmas, the same
as without. So the scored rule stays as it is, and Flagg's night reads as
what it was: 40 minutes against a 28-minute projection dragged down by one
17-minute game, and an eleven-assist night two sigmas out.

What did measure is the thin history. A rate resting on three to nine games
misses by 1.09 to 1.10 sigmas on points (1.06 rebounds, 1.01 assists)
against 1.02 at twenty games and up, the rate's own sampling error. The
sigma now carries it (`PROPS_THIN_SD`): ×1.06 under 360 minutes of evidence
(ten games, last season's prior weight counted), ×1.03 under 720, the side
untouched, and the why says so. On a rookie like Cameron Boozer, whose 12.5
rebounds per 36 rest on three games and no last season, the chance reads
wider; the market's 8.5 had the better of a projection at 12.

## The fives and the matchup on the prop, 27 Oct 2026

The user: "a button to take me to the matchup for that game, or show the
lineup for that team in the prop?" Both. The props run already read
RotoWire's lineups page for the roles; each game in the props file now
carries both clubs' starting fives with the status and the men who may not
play (`fives`), and the panel shows them under the tiles, the prop's man
marked, expected or confirmed badged, shown and never scored. And a
**Matchup** button on the panel and on each best card opens the game on the
NBA card into the form (`openRow`), the props view folding away; the button
is greyed with the reason while the NBA card has no row for the game on the
date, and a click on it then says what to load. The row is found by the
date and both clubs' names (`propsCardRow`), the way the grade matches them.

## The combination markets, 27 Oct 2026

The user: "every prop on the date doesn't have a points + rebounds market."
The books post three the run was not asking for, and it asks for them now
in the same call: **points + rebounds**, **points + assists** and
**rebounds + assists**, three more credits a game. Each got what every
market has, measured on 2025-26 first (`tools_nba_combo_markets.py`, and
the props backtest with the combos added): one sigma k × √projection at
1.90, 1.86 and 1.32 (the method reproduces the shipped 1.86 / 1.21 / 1.16 /
1.10 / 1.92 on the first five); the median shift 0.06, 0.05 and 0.08
sigmas (the over rate at the mean 47.6%, 47.7%, 46.7%); the usage and role
sigma factors in the same shape as the first five; the regulars-out lift as
the sum of the parts' (0.56, 0.65 and 0.09 per 36 per 30 mpg); the defence
read on the points for the two with points in them and on the man's
position for rebounds + assists; the matchup lever at half weight on the
two with points, and on rebounds + assists at half weight scaled by his
assists' share of the stat, rebounds having measured nothing; the 95% floor
cleared 99% on all three. On the page the three list with their labels,
filter by market, grade by the sum of the box line, take their own tiles
in the record, and their last games open each line with the parts behind
the total ("28 pts + 9 ast = 37"); the floors ladder leaves the combos out
as it leaves out PRA. The grade file carries the what-happened line for all
eight markets.

## The opponent's absences on the prop, 28 Oct 2026

The user, after a rough night on the props: "when players are out that's
going to help the next man go over, not under, yet it seems to think the
same for the defence even when certain main players are out." He was right
about what the score read. The props carried his own club's absences (the
pooled regulars-out rule) and the simulation's strip took two fifths of an
absence off the club's defence, but the scored matchup lever read the
opponent's full-strength rating: `club_match` zeroes both clubs' absence
adjustments so his own club's lever is not counted twice, and the
opponent's went with it. Nothing in the projection said the defence was
short-handed.

Measured first (`tools_nba_opp_out.py` on 2025-26, the opponent short a
regular in 70% of 21,651 player-games): the opponent's absences lift points
+0.17 per 36 per 30 mpg against his own club's +0.42, and the lift did not
hold from one half of the season to the other (−0.02, then +0.30), so
points stay as they were. The piece that held is a missing **centre** on
the other side's bigs' rebounds: +0.56 per 36 per 30 mpg in the first half,
+0.78 in the second, the bigs' rebounds landing over the number 48.9% of the
time against 45.1% on other nights. Sized where the miss on those nights
closes (0.30 per 36 per 30 mpg; the per-36 regression's 0.69 overshoots),
it is scored for forwards and centres on rebounds, PRA, points + rebounds
and rebounds + assists.

On the page: every prop's why names the opponent's regulars out and what
the sheet does with them (shown, not scored on points, with the measured
reason); a big man's rebounds prop with their centre sitting carries "Their
centre out" as a lever of its own under What moves it, summing into the
projection with the rest, marked green or red like any other, and the
What moves it paragraph names it. The example's Towns and Bridges props
read it with Embiid out for the 76ers. The simulation's strip is unchanged:
its defensive share of an absence is near the pooled points lift that did
not persist, shown, not scored.

## The three voices on the total, 28 Oct 2026

The user: "if the simulation, the refs and the super model are all thinking
over or under for the total, that should get a green BET signal; two out of
three should be enough. Look at the Lakers and Spurs games: the simulation
and the refs were pointing to the over." Measured first
(`tools_nba_total_agree.py`, NBA.md): the sim's own view at 55%+ and the
crew's lean on the same side of the game total, the sheet not against it,
landed 157-108 (59.2%) over two seasons of closes, 134-98 with the sheet
silent and 23-10 with the sheet on it too, where the sheet's own BET band
lands 56.3%; a sheet BET the other way ran 15-20, so it blocks the rule.

On the page, scored: the Simulation card opens with **The three voices on
the total**, one line naming what the sheet, the sim and the crew each say
(the sheet silent under 53%, the sim short under 55%, the crew even inside
z 1.5) and the verdict; when the rule fires the block turns green with a
BET · 2 of 3 (or 3 of 3) badge and a Take button of its own. The board gets
an **Agreement on the total** section under the upset watch, one green card
a game where the rule fires, with the three voices, the row's price, the
result once graded and the same Take. A take marks the row like a
simulation call ("the agreement rule, the sim and the crew"), lists under
Taking tonight and on the phone sheet, and grades on the simulation
record's new line, The agreement rule on the total, 2 of 3 and 3 of 3
apart, with what the two seasons said beside it. The slate's log prints
the three voices on every game it simulates. The example (the sim under,
the crew over) reads "split … no rule".

Two gates, the same day, from the user's Spurs row (an alternate 225.5 at
−208 in the form, the market's number 232): the sheet's voice is its
likelier side (that row's pick by edge was the under at 36.6%, the over
at 63.4% behind it); a row line 1.5 or more off the market's main number
reads "an alternate … the rule was measured on the main line, no bet";
and a price on the rule's side asking more than the rule's 59.2% reads
"the book's price, not a bet". Both show the voices with a "2 of 3 · no
bet" badge, no Take, and no card on the board.

## Middles on the total, 28 Oct 2026

The user: "I use four apps, FanDuel, BetMGM, DraftKings and Fanatics; how
could we use the model to capitalize on middle betting? Build that tool and
see how it scores." Measured first (`tools_nba_middles.py`, NBA.md): the
apps sit within a point of each other at tip in 99% of games and a
one-point gap loses 3% of the stake; a number that has moved 3.5 points or
more from a leg already held pays (+3% of the stake, +12 to 14% at five or
more), the sheet's normal at 18 points sizing the both-win chance within a
point of what landed; the rule the page uses, the second leg whenever the
normal says the pair pays with a gap of three or more, ran +3.4% and +2.9%
of the stake over the two seasons.

On the page: a **Middles** card on the NBA rail, under the Simulation card,
with the apps' numbers as the newest odds run left them (an odds file
loaded later now refreshes a carded row's shop as `oddsNow`, the logged
line and prices staying as the markets were scored), the full-game totals
you hold on the row (the sheet's pick taken, a sim call, the agreement
rule) each with the best number the apps post on the other side, the
pair's both-win chance, what it needs at the two prices, what the leg
alone is worth now, and a Take when the pair pays; every over/under pair
across the apps' main and alternate numbers, the best six, with "none
pays at these prices" on an ordinary night; and a calculator for any two
numbers and prices, kept as you type. On the board, **Middles on the
totals you hold** lists a green card and a Take for each open window on
the date, or says how many legs are held with no window yet. The second
leg marks the row like a simulation call with the app and the leg it
pairs with, lists under Taking tonight and the phone sheet, and grades as
a pair on the simulation record's new Middles line (both won, one pushed,
split, the pair's units, and the first leg alone beside it).

The pairs table was wider than the card (29 Oct 2026, the user: "the table
for middles is off", the last column cut off on a laptop and the whole
card wider than a phone): it is five columns on fixed widths now, the app
on its own line over the number and price, the break-even under the
both-win chance and the verdict under the pair's figure, and the harness
measures that the table sits inside the card.

## The hockey simulation decides the totals, 29 Oct 2026

The user, with the NHL card on rest: "a simulation for the NHL model too,
same set up as the NBA one, focused on total goals, first period totals and
full game totals", and then "the NHL simulation will be the final decision
for the recommendation on the totals; taking in consideration all elements,
the simulation will hold the heaviest weight."

The engine (`slate/nhlsim.py`) plays a hockey game shot by shot. The clock
runs in game seconds; the next event, a shot by either side or a minor on
either side, arrives at an exponential wait from the sum of the four rates,
cut short by whatever is scheduled first: a penalty expiring, the period
ending, the goalie coming out. A shot becomes a goal at its expected-goal
quality: the league's goals per unblocked shot in that strength state, times
the shooting club's quality for, times the defending club's quality against,
times the goalie's goals allowed against expected, with the score effects,
the period and home ice on top; the rates work the same way from the
league's shots per 60 of the state's time and the two clubs' rate factors.
The strength state comes from the penalty box (a minor two minutes, a double
four, ended by a power-play goal; two minors a two-man advantage; a minor
each side four on four), the minors arriving at the club's rate of taking
them times the opponent's rate of drawing them times the crew's whistle. In
the third the trailing side within three pulls its goalie at the measured
clock for its deficit (drawn from the measured spread), keeps it out while
it trails, puts it back when level or four down; the leader shoots at the
empty net at the measured rate and quality, the trailer six on five.
Overtime at three on three, the first goal wins; still level, a shootout,
and the winner's official score takes one more goal, which the full-game
total carries and the periods do not.

Every constant is measured (`tools_nhl_tendencies.py`, 2,624 games of
MoneyPuck's shot files joined to ESPN's play-by-play through the ledger;
the strength timeline rebuilt from the penalties agrees with the shot file's
skaters at 97.6% of shots): five on five 40.3 unblocked shots per 60 a side
at 0.0605 goals a shot over 50.2 minutes of a game, the power play 76 per
60 at 0.098 over 530 seconds, the kill 12.5 at 0.073, 3.2 minors a side a
game (fights and misconducts put no one in the box) with the second period
15% heavier, the trailing side's shot rate +2 to +5% and the leader's −8
to −14% by the margin, the leader's quality +1.5 to +4%, the first period's
shots going in at 0.967 of their quality and the second's at 1.022, home
ice +1.5% on the rate and +0.9% on the quality, the pull with 93 seconds
left down one (82 down two, 246 down three; the 10th to 90th percentiles
carried), the leader's 28.9 shots per 60 of empty time at 0.52 a shot and
the trailer's 76 at 0.072, three on three 24.8 per 60 a side at 0.137.
ESPN typed the penalties by their infraction from the spring of 2026 and
the first pull missed them (477 games with no penalties); the pull now
reads either shape and carries the minutes and kind beside the text.

The club profiles: each figure relative to the league, this season's
blended with last season's whole by games/(games + K) where K is set by
the half-season reliability measured across 64 club-seasons (shots for
r 0.78 so K 12 games; against 0.61, K 26; quality for and against 0.51
and 0.53, K 39 and 36; finishing 0.29, K 101; the power play's rate 0.49,
K 42, its quality 0.18, K 185; the kill's rate 0.39, K 63, its quality
nil, K 400; minors taken 0.56, K 31, drawn 0.53, K 37). A goalie's goals
against expected is shrunk toward the league at 450 expected goals faced,
about 7,000 shots, because that is what the reliability says (half to half
r 0.11 to 0.20 at 60 to 100 xG a half, season to season 0.16): a goalie's
figure barely moves a game, and the card says so beside his name.

On the slate: `python slate.py nhl` refreshes this season's play-by-play
from ESPN (the days since the last game), downloads MoneyPuck's shot file
for the season (or reads `shots_YEAR.zip` beside slate.py) and compacts it
to per-game tallies, fetches last season's once as the prior, builds every
club's profile before the date, and plays each game 10,000 times twice:
the sim's own view with the named goalies, tonight's referees when the
league has posted them, and rest; and the market view anchored to the
carded book's number and price from the day's `odds-DATE.json` (and its
de-vigged moneyline for the split), so the first period and the team
totals read off the market's game. `nhl-tend.json` ships with the slate:
the league block, 44 referees' minors a game (from 5.7 to 7.7 against the
league's 6.4), every club's taken and drawn.

On the page: a **Simulation** card at the top of the hockey rail, the NBA
card's shape (four tiles, the view line, a three-column table of the
markets with a chip, its worth and a Take in each view's column, the
period means, the profiles and the goalies in words), and **the sim
decides the full-game and first-period totals**: the row's pick on each
is the deciding view's side at the worth (the raw chance shrunk by what
the replay found it worth), the band reads the worth, the sheet's own
projection rides along as a note and in the market's `sheet`, and the
record keeps both so it can say which was right. The take buttons mark a
call on the row like the NBA's, list under Taking tonight and the phone
sheet, and grade off the row's finals (the first period from the P1
boxes). The record's hockey block gets the simulation's tables: the
totals the sim decided (record, says, does, units, the sheet alone, how
often they agreed) and every call at LEAN or better from either view.

What the replay says (`tools_backtest_nhl_sim.py`, 1,312 games of 2025-26
at 1,500 runs a game, the profiles built from the games before each date
with 2024-25 as the prior, the goalies who actually started, the referees'
minors to date): the sim reproduces the game's level and shape (the first
period 1.76 goals a game against 1.76 landed; the total 6.00 against the
market's 6.10 and a hot season's 6.25; overtime 19% against 25% landed,
which is the one shape it under-draws) and its own view's lean on the
full-game total is worth a quarter of itself against Pinnacle's close
(logistic slope 0.25, so the shrink is 0.75): the leans at 58% and up went
207-174 and at 60% and up 131-108, 51.8% in the first half of the season and
49.6% in the second, and with the market's own price in the same model the
sim's weight was nil; the landed total regressed on the sim's mean and the
market's fair number gives the sim 10% of the weight. On the first period
the sim's own mean is as calibrated as the market's share but carries less
of the period (r 0.044 against the naive share's 0.080); against DraftKings'
1.5 at its price the own view's chance kept 61% of its lean (slope 0.61,
shrink 0.39), the anchored view's 78%, and the book's price itself read
sharper (slope 1.52): betting the own view where it beat the price by three
points went 49-56. The first half of 2024-25 (631 games with a DraftKings
1.5, no 2023-24 behind the profiles, no full-game closes to anchor to) kept
none of it (slope −0.15; against the price by three points 17-20), so the
first period's shrink is the pooled 0.64 (slope 0.36 over 1,942 games).
The team totals, the moneyline, the puck line and the other periods had
no closes to measure against and keep a priori halves.

So the sim decides, as asked, and the decision is honest about itself: a raw
70% on the full-game total is a LEAN (worth 55%), the first period needs a
raw 64% for one, and most nights the decision reads NO BET with the sheet's
own number beside it; the record's new block keeps the two side by side and
will say, after a month of hockey, whether the sim's side or the sheet's
side was the one to follow.

## The window on the total, one ticket, 29 Oct 2026

The user, looking at the Simulation card's middle half (221–246 on a
233): "is there a way for me to select the middle half ... over 221 and
under 246 as a same game parlay?" The apps take an over and an under on
the same total as one ticket, paid when the total lands between the two
numbers: a window, and the sim's histogram gives the chance of landing
inside any window directly.

On the Simulation card, under the medians: **The window**, three boxes
(the over number, the under number, the app's parlay price) that start at
the market-anchored view's middle half on half-point numbers, and a line
that reads the chance of landing inside from the anchored view (the own
view's beside it; the replay found the own view's centre carries nothing
the close does not, so the anchored shape prices the ticket), the fair
price, the width, a note when a number is an integer (the sim's mass on
it, since that leg voids on most apps; the half-point numbers are the
ones to type), and with a price typed, what the ticket needs and the
edge: PAYS or the app's price. A Take marks the ticket on the row like a
sim call (the two numbers, the price, the chance), it lists under Taking
tonight and the phone sheet, grades inside or out (a push on a number),
and the simulation record gets a Windows line: tickets, record, says,
does, units. Nothing here moves a call or a band. The hockey card can
take the same block when the user wants it; a hockey window is coarse
(five to seven goals) and the apps' alternate numbers on a total are few.

## The hockey book retired, 30 Oct 2026

The user: "after careful consideration ... remove the NHL model completely
from the super model. Stats and all. Give me a pdf of the stats but lets
remove that sport completely. Keeping NBA, NBA props, MLB and WNBA."

The record first: the latest backup (29 Oct 2026, 143 graded hockey games
from 1 to 20 Oct) loaded into the page as it stood, and what the page
rendered written to a PDF, "The Super Model - the NHL record": the record
tiles as shown (the pick 28-36-1, −13.6 units; the full-game total 60-79-4,
−24.8 units, with its splits by side, band, crowd, rest, backup and
goalie; the first period 62-79-1, −18.2; the moneyline 53-90, −25.5; the
puck line 57-86; the alternate totals 1-1; the parlay four 39-23, −7.7;
the best straight bets 20-37, −18.5), the forecast line (the projected
total 1.65 goals from the final against the line's 1.63), the favourite
table by price, a tally by market from the rows, and every graded game
with its picks and results. The record said what the user concluded.

Then the sport off the page: the NHL button, the hockey fields and board
boxes (the puck line, the first period), the hockey engine block, the
hockey rows of the record, the Simulation card and its takes, the hockey
example, the slate's hockey boxes, the BetMGM hockey link (the basketball
board takes its place) and every line of help copy that named hockey. A
hockey row leaves the card on load, a backup's hockey rows stay out of a
restore or a move, and a slate, odds or grade file with hockey games skips
them and says so. The harness drops its hockey cases and sections and
checks the block, the button and the fields are gone. The sources stay in
the repository with their measurements (web/nhl.engine.js, the hockey
fields, the slate's hockey modes, nhlsim.py, the backtests), so the book
can be read, and brought back if ever wanted.

## The simulation's second engine, 30 Oct 2026

The user, with the morning's backup: "Looking at the 20th and the 25th on the
night by night, what is the pattern there and what could enhance my
simulation to the max? You have full access to all domains, find the missing
link in the simulation's DNA and have it run all sorts of scenarios. Scour
the internet with your absolute best effort to make sure there is nothing
missing that we could consider."

**The pattern.** The Props tab's night-by-night table shows the 20th
(102-80, the BET band 13-5) and the 25th (200-160, BET 16-8) as the two
nights where *does* beat *says* and the BET band paid. Across all ten nights
the real pattern is a side: the sheet's chance ran about three points high
on overs and three low on unders at every band and in every scoring market
(rebounds alone balanced), overs 1,162-1,183 at prices saying 56% and unders
1,113-863; the 20th and the 25th were simply the two nights the overs did not
bleed. Behind it, on the 4,321 graded props, the model's own lean fit the
outcomes worse than the book's devigged price at any weight above nothing
(Brier 0.2505 at the old third against 0.2468 at none; where the model stood
ten points from Pinnacle the outcome followed Pinnacle 48% to the model's
68%), and the books' own prices lean the public's way: the under landed 53.2%
at the best price where the prices said 50.7%, the over 46.8% against 49.3%
(at Pinnacle's prices 54.3 against 51.1 on 1,946). The first night's 182
props ran on last season's rates alone and the 25th was the first night with
the simulation's matchup lever; neither made the difference, the overs did.

**The simulation's DNA, measured** (the scenario lab: `tools_backtest_nba_sim.py`,
the lab scripts, two seasons of closes joined to the ledgers and 2,469 games
of play-by-play):

| What | Found | Done |
| --- | --- | --- |
| The margin's shape | independent possessions spread the margin 16.7 points around the spread; the market's games spread 13.7. A side's first-half surplus comes back 10% in the second half (r −0.11 / −0.08), the margin's 21%; the possession-level read of the effect is hidden by team quality (the leader is the better side) | **score effects**: the side in front eases, the side behind presses, 0.0025 points per possession per point of margin; set on the second moments: margin 13.4, a side's variance 129 against the market's 128, the sides' covariance 39 against 34, the half-to-half reversion −0.09 / −0.22 against −0.10 / −0.21, overtime 4.5% against 4.7% |
| The total's shape | the anchored total spread 19.1 against the market's 18.0, inside its middle half 52.1% of the time; the pace noise and a quarter-count noise both sides shared carried covariance the score effects now carry | pace noise 2.0 → 1.0 a game, the quarter noise off, the last possession of a level game a held shot (−0.3 a possession). The replay after: the total's spread 18.3 against 18.2, the margin's 13.4 against 13.9, inside the middle half 50.1%, overtime 4.3% against 4.2%, the deciles flat |
| The level | absolute blending with last season's profile lagged the league's scoring by months: October 2025 the sim sat 4.1 under the close, January 4.6 over; the market followed the league within weeks | the ratings and the pace blend as deviations from their own season's league level and ride the league's level of the last fortnight (half-life 10 days, 150 team-lines of the season kept beside it): the sim's gap to the close 5.3 → 4.9 points, the monthly wander 8.7 → 2.3 points |
| The engine's lift | the last-30-seconds branch played a round on two seconds of clock, a possession a side over the ratings' total; with the fouling and garbage time the engine scored 0.6% over the ratings' implied total, which the ratings already contain | the branch fixed; the measured lift (1.0063 on 286 real matchups) divided out of the bases, with a selftest guard |
| Overtime, twice | the box keeps 240 team minutes whatever the overtime (every one of 114 overtime games in two ledgers), so an overtime game's pace read as 48 minutes of play, the league's level carried the overtime scoring, and the engine's own overtime counted it again, about a point a game | the minutes come from the periods played; the sim's total now sits on the close (−0.01 in 2025-26, −0.8 in 2024-25, on a third of each season's games) |
| The own view's worth | the replay with the second engine: the own total's slope of does on says −0.17 and −0.14, the spread −0.07 and −0.01, the moneyline +0.91 and +1.53, the anchored home team total +1.01 (355-233, 60.4%) | `SHRINK["total"]` 0.05 → 0.0; the rest hold |
| Absences | within the club, the close docks a newly absent 18+ ppg scorer 1.5 points of margin and 1.8 of total (0.62 and 0.77 per 10 ppg, 188 cases); the sim's cost for a 25-point man was 4.7 points of margin and 0.9 of total, three fifths offence two fifths defence | the cost 0.075 per 100 a point of his scoring, all on his club's offence, nothing on the other side (`slate.py nba_sim_out_adj`) |
| Rest | the close docks a back-to-back 0.7 more than the sim did (t 2.6), a third game in four nights 0.35 (t 2.0); the market's own miss on either is null | `rest_b2b` −1.7, `rest_3in4` −0.35 per 100 |
| The crew | an official's over/under residual did not carry from 2024-25 to 2025-26 (r −0.09 over 60 officials with 25+ games both seasons), nor his free throws a game (r 0.13), nor pace (r −0.01); crews the first season leaned under by 1.5+ ran +0.95 the next | nothing scored; the agreement rule's crew voice is **on watch**, its tag says so, the live record (1-5 as of the 30th) decides |
| Altitude, travel, the stage of the season | Denver's and Utah's games ran over the close home and away (a club label, as the 15 Oct table said); an away side two zones east saw the home side cover by +2.2, two zones west −2.8 (both seasons, 257 games, a watch); March and April ran over the close 56.9% and 54.3% (+2.2, +3.2); the early season did not run under (October 2025 ran over) | labels and watches, not scored |
| Player ratings | the 26 Oct lineup test stands: ridge ratings from the stints at the projected rotation did not beat the club model or add to the close | nothing |
| The props | the model's lean worth nothing against the book's price (above); a starter's minutes land 0.187 a game under his last-ten mean per point the final margin runs above the league's 13.5 (20,729 starter-games; +1.7 inside five, −3.6 at 25 and up), the bench's do not move | the market the spine (`PROPS_MODEL_W` 2.0 → 0.5), the over read 2.5 points lower (`PROPS_SIDE_SHADE`), **the game script** lever on starters' minutes from the sim's expected margin, each prop's why saying so. Its base is the engine's own season-average expected margin, 12.6, so the lever averages to nothing (2 Nov 2026: at the actual mean of 13.5 it had added 0.4 minutes to every starter, the first three nights' games expecting 11.2) |

Measured and found nothing new on the price: the early-season under of the
literature (the first month ran under 46% of the time both seasons), line
shopping at the same number across the eight books (the best price beat the
consensus fair by 4+ points on 64 props, 36-28, too few to read), the
officials, rest and travel as edges on the close.

**What the internet added.** The possession-based Markov models (Shirley
2007; Štrumbelj and Vračar 2012; the shot-clock MDP of 2018) are the
engine's lineage; the random-walk papers (Gabel and Redner 2012; Clauset,
Kogan and Redner 2015) describe scoring as an anti-persistent walk, which is
the score effect measured here in points per possession; the early-season
totals bias paper and the player-absence paper say what the two seasons
said, the market prices absences by the close and the early-season under has
gone; the eastward-travel paper (Journal of Sports Economics, 2023) points
the same way as the two-zone watch above; the vendor data on a million
graded props (unders lose less than overs in every sport) matches the shade.
Nothing found that the ledgers could not measure better.

**On the page.** The Simulation card's meta line names the level the
ratings ride and the engine's version; the Props tab's verdict says what
changed on the 30th and that earlier nights carry the old weights; the
agreement rule's tag carries the watch. The replay tables are in NBA.md.

## The save trimmed, and the over's shade by market, 2 Nov 2026

The user, with the backup of 1 Nov: "The save files are getting larger too
lol", then "lets do the trim bro, keep the last 7 nights whole. And for the
unders on the props and the bet bands and can we enhance or find more
winning props based on that data?"

**The trim.** The file of 1 Nov came to 44.6 MB: 6,858 props on thirteen
nights, 21.4 MB of them compact (the why lines 9.9 MB, the last games 3.1,
the fives 1.9, the levers 1.7, every book's line 1.0, the simulation 0.8,
what happened 0.7, the game's block 0.6), the pretty print doubling it, a
night adding about 4 MB. From today a prop on a night older than the last
seven on the Props tab keeps what the record, the tickets, the table and the
phone sheet read (the call, the price, the chance, the band, the result, his
minutes, the median, the centre the chance was read around) and drops the
panel's detail: the why, the last games, the levers, every book's line, the
simulation, the fives, what happened; `trim` carries the day it went
(`propsTrim` in props.engine.js). It runs on load and before every save, so
a restored backup trims on its way in and a night's file loaded again is
whole until its night falls off the seven. The panel says the detail was
trimmed and when, and keeps the floors and the graded game's own line; a
trimmed night's simulation strip says so too; the record tile reads the
centre off the row. The backup writes the props a row a line
(pretty-printed, a prop's last games had run a number a line; the card stays
pretty, its bulk the simulation runs' histograms, which are one line
already). The file of 1 Nov written this way: 24 MB, the seven whole
nights' props 19 MB of it, the card 3.6, the 2,555 trimmed rows 1.4 at 540
bytes each; zipped 2.5 MB against 3.6. The harness seeds ten nights and
checks the three oldest trimmed, the seven whole, the record, the panel,
the strip and the file.

**The unders and the bands, measured.** Every graded prop of the thirteen
nights (6,216 with a projection and a price), regime-free: the under's
landing rate against the carded book's own devigged price, whatever side
the sheet took (`scratchpad/lab2/unders.py`, `rules.py`, `shade_cv.py`,
`bands.py`).

| The shade | n | under | the book said | shade | first 7 / last 6 nights | nights up |
| --- | --- | --- | --- | --- | --- | --- |
| every prop | 6,216 | 54.4% | 50.6% | +3.9 | +2.9 / +4.6 | 10 of 13 |
| against Pinnacle's price | 2,321 | 55.1 | 51.5 | +3.6 | +5.3 / +1.9 | 8 of 13 |
| points | 1,108 | 53.4 | 49.9 | +3.5 | +2.1 / +5.2 | 9 of 13 |
| rebounds | 1,062 | 51.8 | 50.5 | +1.3 | +0.9 / +1.7 | 9 of 13 |
| assists | 910 | 55.2 | 50.9 | +4.3 | +4.1 / +4.6 | 8 of 13 |
| threes | 942 | 55.9 | 52.3 | +3.7 | +4.0 / +3.3 | 9 of 13 |
| PRA | 929 | 56.0 | 50.0 | +5.9 | +4.2 / +7.9 | 10 of 13 |
| points + rebounds (six nights) | 488 | 55.7 | 49.8 | +6.0 | | 5 of 6 |
| points + assists (six nights) | 400 | 56.5 | 50.0 | +6.5 | | 5 of 6 |
| rebounds + assists (six nights) | 377 | 51.7 | 50.2 | +1.5 | | 4 of 6 |

The public's over money sits on the points-bearing markets; rebounds carry
almost none of it. And the shade lives at the coin-flip prices, in the line
rather than the price (where the book has moved the price, it has moved it
enough):

| The book's own under chance | n | shade | first 7 / last 6 |
| --- | --- | --- | --- |
| 40 to 43% | 214 | +0.3 | −2.5 / +4.0 |
| 43 to 46 | 444 | +2.0 | +1.6 / +2.4 |
| 46 to 49 | 1,526 | +3.5 | +3.1 / +3.8 |
| 49 to 52 | 1,744 | +4.6 | +3.7 / +5.2 |
| 52 to 55 | 1,226 | +5.9 | +4.5 / +6.8 |
| 55 to 58 | 491 | +2.2 | +2.5 / +1.9 |
| 58 to 61 | 246 | +2.4 | +2.4 / +2.5 |
| 61 to 64 | 121 | −3.4 | −7.6 / +2.0 |

The same read as bets at the carded book's price, every prop's under taken
whatever the sheet said: −110 to −145 1,907-1,515 (55.7%, +60 units, +1.7%
a bet; not rebounds 1,531-1,197, +80, +2.9%), −146 to −175 367-255 (59.0%
but −23 units), heavier than −175 177-87 (67.0%, −2), −109 or cheaper
933-975 (+2). Every under 3,384-2,832 (+37, −33 in the first seven nights
and +69 in the last six); every over 2,832-3,384 (−875 units, −14.1% a bet,
one night of thirteen up). The bands as the file carried them: BET UNDER
104-97 (−13.5), BET OVER 127-141 (−32), LEAN OVER 331-368 (−82), LEAN UNDER
440-355 (+17), no edge UNDER 1,443-1,018 (+55), no edge OVER 904-888
(−221): the BET band was the model's lean, and the money sat in no edge.

The model's lean, again: a logistic fit of the under on the book's logit
price and the model's z gives z +0.005 ± 0.071; Pinnacle's price beside the
carded book's carries nothing of its own (−0.07 ± 0.48 against +1.07 ±
0.52). Cross-validated by night (odd against even nights, the halves) the
out-of-sample log-likelihood per prop: the book alone −0.6861, a flat 2.5
−0.6835, a flat 3.9 −0.6831, by market group −0.6831 (the best fold −0.6807),
the coin-flip rung −0.6833; taking every under whose shaded chance clears
the price by a point, the market grouping made +62 units on the two folds
where the flat fit lost 32.

**The bands replayed** with the sheet's own blend (the model at a ninth,
BET at three points of edge and 55%):

| The shade | BET | LEAN | BET + LEAN | the halves | no edge UNDER |
| --- | --- | --- | --- | --- | --- |
| flat 2.5, as it stood | 41-27 +5.3 | 436-387 −14.7 | 477-414 −9.4 | −2.8 / −6.6 | 2,128-1,547 +96.4 |
| flat 3.9 | 95-77 +1.0 | 1,175-951 +35.5 | 1,270-1,028 +36.5 | +39.9 / −3.4 | 1,618-1,198 +54.5 |
| by market group (1.5 / 4 / 5.5) | 162-130 +6.0 | 1,264-1,003 +71.3 | 1,426-1,133 +77.3 | +34.3 / +43.0 | 1,422-1,063 +4.4 |
| **market group × the tent** | **160-123 +11.9** | **1,185-949 +79.0** | **1,345-1,072 +90.9** | **+42.1 / +48.8** | **1,498-1,118 −8.8** |
| the same, the model at nothing | | 1,981-1,600 +113.6 | | +12.2 / +101.4 | 938-680 −51.8 |
| the same, BET at two points and 53% | 387-339 −4.8 | 958-733 +95.7 | | | |

So the shade is now by market, 1.5 points on rebounds and rebounds +
assists, 4 on points, assists and threes, 5.5 on PRA, points + rebounds and
points + assists (`PROPS_SIDE_SHADE`), in full where the book's own under
chance sits between 46 and 55% and fading straight to nothing at 40 and 63%
(`PROPS_SHADE_TENT`, `props_shade`); the model stays at a ninth (it sorts
the halves: +42 / +49 against +12 / +101 without it) and the BET band keeps
its three points and 55% (two points made BET worse than LEAN). The "no
edge" band now holds the losers (−8.8 on the unders, −108 on the overs),
which is what a band is for.

Measured and not scored: the spread on his club (favoured 4-8 +7.8, dog 8+
+6.6, dog 4-8 −0.9, favoured 8+ +3.4: no shape a mechanism gives, the linear
term nothing), the game's total (under 222 +5.9, but −2.7 in the first seven
nights and +9.1 in the last six), a teammate out lifting him (+2.4 against
+5.1 without, two sigma: a watch), the role and the usage (nothing beyond the
shade), the line against his base (the book's price carries it), the model's
lean at plus money (93 props). Thirteen nights is thirteen nights: the
record tile stays the test, and the verdict on the Props tab says what
changed from 2 Nov.

**Found on the way: the page's encoding.** The harness stalled twice on a
reload with `smStore` undefined and one page error: "Invalid regular
expression: /[Ì€-Í¯]/g: Range out of order in character class". The built
page declared no charset (it opened with `<title>`), so a browser reading
it off the disk guessed the encoding from the first chunk of bytes; when
that chunk was pure ASCII it fell back to Windows-1252, and the one regex
written with literal combining marks (`callsheet2.tail.js`, the name key's
`normalize("NFD")`) became an out-of-order range, which killed the whole
script. That was the 30 Oct "smStore is not defined" flake too. The head
now opens with `<meta charset="utf-8">` (both builds) and the marks are
written as `̀-ͯ`.

## Your picks, 3 Nov 2026

The user, with the backup of 2 Nov: "is there a way to have the props that
I select taken be graded or tracked so I can see how I'm picking the bets?"

They already were, in two places: the **Taken** tile on the Props tab's
record and **What you took** in Is it working (26 Oct 2026), four tiles for
the game bets, the simulation's calls, the props and the same-game pairs
you marked, each graded at the price shown when it was marked. What was
missing was the view that answers *how am I picking*: night by night, by
what, against what the sheet itself would have done. So:

- **What you took** goes on to **Your picks, night by night**: every
  marked bet that has graded, by night, with the record, says (the sheet's
  chance on what you took), does and the units, and beside each night what
  the sheet's own BET and LEAN props did that night, the comparison that
  says whether choosing from the list beat taking the list.
- **Your props, by side, band, market and price**: the breakdown the sheet
  keeps of its own calls, on the props you took.
- **Every pick you marked, newest night first**, folded under a summary:
  the bet, its kind, the chance, the price, the result and the units.
- The Props tab's night-by-night table carries a **You took** column, and
  the Every-prop table a **taken** filter ("the props I took"), kept with
  the view like the other filters and cleared by Reset view.

The verdict under it says what the numbers mean: the sheet's own tiles say
whether its chances are honest; a gap between says and does here that is
not there is selection, the picks chosen from the list landing less (or
more) often than their chances say. On the 91 props marked to 2 Nov the
sheet said 60.0% and 53.9% landed (48-41, −3.1 units): the heaviest
favourites among its calls (−120 to −150 went 16-17), with the BET band
chosen most (31-24). Nothing reads under a hundred picks, and the line is
there to read it from.

## The crowd on Kalshi, 4 Nov 2026

The user: "If I wanted to use some metrics from Kalshi such as public
percentages on who may win the game for NBA or the totals or spreads, what
could I get for you or something we can add to help the model or give me
more info at a glance on the matchups or props?" Then, asked for one, the
exchange's own listing of its open NBA game-winner markets (64 markets, 32
games from 4 to 7 Nov).

**What the exchange is.** A Kalshi game-winner market is one binary
contract a side ("Atlanta wins", "Washington wins") that pays a dollar and
trades in cents, so its price is the crowd's probability with no vig and
the bid-ask spread is the only juice. The fee is taken on the win: 7% of
the expected profit a contract, so a yes at 57 cents costs 57 + 0.07 × 57 ×
43 = 58.7 and needs 58.7% to break even. The listing carries each side's
bid, ask, last price, volume and open interest; the event ticker reads
`KXNBAGAME-26NOV04ATLWAS`, the date and then the two clubs' codes (the
away club first, as far as the schedule says, though the slate matches the
codes in either order). The night's games trade at a cent of spread on
10,000 to 860,000 contracts; games two or three days out trade at five to
thirteen cents of spread on a few dozen, so the bid and the ask are shown,
never the last trade alone. The market endpoint needs no key, and the
exchange is blocked from this environment, so the slate reads it from the
user's machine.

**What a crowd percentage is worth.** It is a market price. The sheet's
own measurement said the market price is the best single predictor it has
(the model's lean on props fit worse than the book's devigged price at any
weight above none; the simulation's own total is anchored to the close),
and fading the crowd on NBA sides has never cleared a coin flip in the
literature, so the exchange's number is not a lean and goes nowhere near
the chance. It earns its place three ways: as a second price (a no-vig
price at a cent of spread often beats −110 even after the fee), as a
cross-check at a glance (the crowd, the book and Pinnacle on one line), and
as the crowd against the sharp book, the moneyline cousin of the Pinnacle
shade on totals (56.3% at a shade of three points over two seasons), which
goes on the record as a watch until the data says what it is worth.

**On the slate.** `kalshi_fetch` reads the open game-winner markets
(paged), `kalshi_parse` keys them by date and the two clubs, and
`kalshi_game` matches a game by code in either order on the date; the slate
run and the odds run both attach each side's bid, ask, last, volume and
open interest to the NBA row as `nbakalshi`, log a line ("Hawks 57.5 cents
(57/58, 150k contracts) · Wizards 42.5 cents (42/43, 140k contracts)") and
note a game the exchange has not listed. The loader carries the field and
a newer slate or odds file replaces it, as the lineup and the simulation
do.

**On the page.** The NBA form has a card, *The crowd on Kalshi*: each side
read three ways (the crowd's mid, the book's devigged moneyline, Pinnacle's
when the odds run brought it), the bid, the ask and the contracts, which
price is better after the fee, and, when the crowd sits three points or
more from Pinnacle, the sharp side named as a watch. The board's moneyline
cards carry a chip with the exchange's price for their side against the
book's after the fee ("better on Kalshi: 58¢ needs 59.7% after the fee v
−165 needing 62.3%"). The moneyline tile keeps the sharp side's record
("the sharp side against Kalshi's crowd, 3+ points W-L"), graded at the
carded book's price.

**The ladders, the same day.** The user then sent the exchange's spread
and total listings (`KXNBASPREAD`, `KXNBATOTAL`). A spread market is one
contract a rung a club ("Memphis wins by over 6.5 points", the floor in
`floor_strike`, a point apart near the number and two apart further out,
the favourite's ladder finer than the dog's); a total market is one
contract a rung ("Full Game: Over 228.5 points scored", two points apart).
Each rung's price is the crowd's chance of more than the floor, so a
club's ladder and the game's total ladder are the crowd's whole
distribution of the margin and the total, the thing the simulation also
has. The slate reads all three series (paged), keeps the ladders on the
row beside the game-winner prices (`sp.a`, `sp.h`, `tot`, each rung as
floor, bid, ask, last and contracts), and the log line names the crowd's
spread and total at even money. On the page the card goes on: **the
spread**, the crowd's number at even money (the home margin's curve built
from both ladders, the away side's rungs read as the home side falling
short) beside the book's, and at the book's number the home cover's
chance by the crowd, by the sheet and by the simulation's own view; **the
total** the same way, with Pinnacle's number and the simulation's own
median beside it. When the book's number is a rung of the ladder, each
side's price on the exchange (the yes ask for the side the ladder names,
one less the yes bid for the other) is read against the book's after the
fee, as the moneyline is; between rungs the chance is read straight and
there is no price to compare. The board's spread and total cards carry the
same chip as the moneyline's. The record keeps only the moneyline watch;
the ladders are shown, not scored. Player markets wait on a listing.

**On the prop's panel.** The user, having loaded the runs: "how can I see
the Kalshi on the props cards I open?" The prop's panel and the game's
strip on the Props tab now read the crowd off the matchup's row on the NBA
card (the same `nbakalshi` block): the crowd's spread and total at even
money beside the numbers the props file carried, and the winner's chance
("The crowd on Kalshi: Knicks by 5.3 (the book's spread Knicks −5.5) ·
total 229.3 (the book's 231.5) · Knicks to win 69.5%"). It needs the game
on the NBA card with the slate or the odds file loaded on it, which the
routine already does; the Matchup button still opens the full card.

**The player ladders, the same evening.** The user, asked whether the
exchange runs player markets, found them on the game page and sent the
points listing and the series names off the market addresses: points
`KXNBAPTS`, rebounds `KXNBAREB`, assists `KXNBAAST` and the combo
`KXNBAPRA`, and a few minutes later, off a second address, threes
`KXNBA3PT`; no two-stat combo market has turned up. A player market is one
contract a rung ("Luka Dončić: 25+ points"), the rungs five apart on
points and a make apart on threes ("1+" a floor of 0.5), and the
exchange stores "25+" as a floor of 24.5 with the same greater-than rule as
the totals, so the book's 24.5 line is an exact rung and any other line
reads straight between two. The name sits in the title with its accents
(the props' own name key strips them), the club in the ticker's player
key (`LALLDONCIC77`). The props run reads the five series (paged), matches
each prop's player by name within its game, and keeps his ladder on the
prop (`kal.r`, each rung as floor, bid, ask, last and contracts), with a
log line a game ("31 of 48 props carry the crowd's ladder"). On the page
the prop's best card carries a line and its panel a tile, *Kalshi's
crowd*: the crowd's chance of the pick's side at the book's line, the
crowd's own number for the player (the ladder's even-money crossing), and
on a rung each side's price after the fee against the book's (the under
is the no side, one less the yes bid). The ladder rides through the save
(not trimmed) so the measurement to come has both prices on every graded
prop: whether the crowd's price or the book's predicts the outcome better,
and whether the crowd shades the over as the books do. Until then, shown,
not scored.

**The team totals, later that evening.** The user: "Can we also have team
totals too?" with the address of a market off the game page's Game Props
tab, `KXNBATEAMTOTAL-26NOV04PHIDET-PHI109`: a series the run had not been
reading, a ladder a club like the spread's, the club's code then the
number in the ticker's tail and the floor on the market like the rest.
The slate and odds runs read it with the other three and keep each club's
ladder on the row (`tt.a`, `tt.h`); the log's summary adds "the crowd's
team totals Wizards 114.1 · Hawks 117.5". On the card the Kalshi section
gets a paragraph a club: the crowd's team total at even money, the book's
team-total line with its prices (the odds run's), the number the book's
own total and spread imply, and the simulation's mean when the row
carries the sim; at the book's line, the crowd's chance of the over, the
simulation's, and on a rung each side's price after the fee against the
book's. The simulation's table carries the same read under its two
team-total rows, beside the gap rule, so the crowd sits next to the one
scored call on those markets. Shown, not scored, like the rest of the
exchange. Asked again later that night ("what about the team totals for
each matchup?"), the Props tab's matchup line, on each game's strip and
on the prop's panel, carries them too, between the total and the winner
("team totals 76ers 108.3 · Knicks 118.9"). And on the matchup rail,
at the user's word ("can I have the team totals predictions from Kalshi
be on the matchup section with a color like you have the other
signals"), each club's team total is a purple chip of its own in
tonight's signals: the crowd's number at even money, the book's
team-total line, the side the crowd leans to when it sits a point or more
off that line (or "sits with the book"), and the crowd's chance of the
over at the book's number; without a book line, the number the book's
total and spread imply. A row shows any of this only once the slate or
odds run that read the series has been loaded on it.

## Easier on the eyes, 4 Nov 2026

The user: "Could you add a little color and since the to the KALSHI so it
stands out on the props and game matchups? and i dont know why but for
the 'this matchup' section, its seems a little too wordy or much on the
eye and it never gives a green bet signal anymore and not sure if we can
condense that section and make the other sections, like the simulation,
refs, lineups, Kalshi, the board, the middles, the context be a little
more of the forefront and just easier on the eyes to navigate since we
have made many changes lol".

**Why the pick card is grey on most NBA rows.** The sheet's pick is the
likeliest side among the markets its inputs inform, and only where those
inputs move the chance a point off the book's own number. On the NBA the
close already carries the ratings, the rest and the announced absences
(measured against two seasons of closes, and faded or shown accordingly),
so the inputs rarely move a point and the card reads "No pick yet". The
green that does fire on the NBA lives in the engines down the card: the
agreement rule (the three voices), the simulation's bands by worth, the
gap rule on the team totals, a middle that pays, the upset signal, and
the watches (Pinnacle's shade, the crew's lean, the crowd against
Pinnacle). None of that was visible from the rail.

**Tonight's signals.** The matchup rail now opens with a strip of chips,
one for every engine's call on the row: the pick and #1's verdict, the
upset signal, Pinnacle's shade, the three voices, the simulation's calls
with their worth, the gap rule, the middles, the crew's lean, the crowd on
Kalshi (the sharp side, and its winner, spread, total and team totals at
even money) and who is out. Green when a scored rule fires, gold for a
watch, the exchange's purple for the crowd, grey for information; each
chip is a link to its section. When nothing fires the strip says so in one
line. `signalList()` builds the list off the same functions the panels
use (`nbaVoices`, `nbaSimCalls`, the gap rule on `nbaSimLinesFromForm`,
`nbaMiddleWatch` and `nbaMiddlePairs`, `nbaCrewLean`, `kalshiOf` and
`kalshiSharpOf`, `nbaOutList`), and `signalStrip()` renders it at the end
of every render of the rail. Shown: it adds no number and takes nothing.

**The jump bar and the live lines.** The NBA card starts with a sticky bar
of links to its sections (who is out, form, simulation, middles,
referees, Kalshi, context) and on to the board, the card and the record;
each section's dot lights in the colour of its strongest signal, and the
section heading carries a live line with the same words ("gap rule:
Lakers team total UNDER 119.5 · gap +1.5"), so a scroll down the card
reads like a list. The explanations under every section fold under
"about this section", the rail's long how-to folds under "how to read
this card", each market row's reasoning folds under "the reasoning" with
the numbers and chips left in view, and the why list's alternates line
keeps the four nearest numbers and counts the rest. The harness reads the
strip, the dots, the live lines and the folds on the Hawks @ Wizards row.

**Kalshi in its own colour.** A `--crowd` token (purple, with a dark-mode
shade) marks the exchange wherever it shows: the word on every line, the
prop card's line and the props strip, the prop panel's tile, the board's
chips (a solid purple chip when the exchange's price is better after the
fee), the simulation table's line under the team totals, the Kalshi
section's heading and its panel's bold figures. Green stays what it was:
a scored rule that fires.

## The simulation off the props, 5 Nov 2026

The user: "I'd like to see what the results would show without any input
from the simulation at all for the props. Can you test the last log I gave
you? I'm not seeing any benefits of the simulation whatsoever." Then:
"Just turn the simulation off for the props and use all the other great
metrics and statistics to help with player props... What do you recommend
we replace the simulation spot with now that have more games in the
season plus a plethora of odds and matchups stuff."

**The test.** The simulation reached a prop through two scored levers,
the matchup factor (the club's efficiency into tonight's defence from the
profiles, to the half power) and the game script (a starter's minutes
against the runs' expected margin). Both are stored on every prop of the
last seven nights, so the 4,800 graded props of 27 Oct to 2 Nov were
replayed with the levers backed out of the projection, the model's chance
recomputed, re-blended with the book at the same weight, the side and the
band re-read, and graded on the actual stat (every stored chance
reproduced first). The record did not move: BET 110-126 (−33.1u) with the
simulation, 108-126 (−35.2u) without; LEAN 738-631 against 746-637; 24
props changed side, the simulation's side 10-14 on them. Where the
simulation moved a projection a quarter point or more the actual landed
on its side 39% of the time, at half a point 27% (r −0.12, t −8); when it
pushed a number up the over landed at its market's normal rate, no lift.
Its own read on the cards split nothing (picks it agreed with 54.0%,
disagreed with 54.9%). The game script was miscalibrated besides: the
runs' expected margins ran 10.9 to 12.1 on every game against a base of
12.6, so the lever only ever added minutes, while the real margins
averaged 13.3.

**The candidates, measured the same way.** The market's own team points
(the book's total and spread against the club's average) as a matchup
lever: null, r −0.03, the pushed-up overs 5 points under their market's
rate at a quarter point. A prop's line already carries the game, so any
club-level multiplier on top counts it twice. The spread's expected
margin against a starter's minutes: real, r −0.12 (t −7.2), −0.32
minutes a point on 3,801 starter props, the mechanism the two-season rule
was built on. The books' consensus against the carded line: the carded
line sat half a point or more off the median across the books on 872
props, and there the truth sat about half way toward the consensus (the
over +6.7 points above its market's rate when the others sat above the
carded line, the under +3.8 when below; r +0.06, t 4.0; Pinnacle's line
alone +4.1 and +3.6). Projected minutes miss by 4.2 a game on average and
run 0.6 high.

**What changed.** The matchup lever is shown at no weight (its why line
says so) and the game's 10,000 runs no longer play for the props, which
also takes minutes off the props run. The game script reads the spread's
expected margin (a normal at 12.5 around the number) against a base of
11.8, the mean over the season's graded games, at the measured 0.187
minutes a point. The books' consensus is the scored lever in the
simulation's place: the median line across the books posting one (three
or more), its gap to the carded line read on the book's chance at 0.11 of
a point a sigma of gap (half the measured 0.22), capped at six points,
with a part on the levers list ("The books' consensus, on the market's
number"), a why line, and the block on the prop (`cons`: the line, the
count, Pinnacle's, the gap, the shift). The market on the game rides on
each prop (`mkt`: the club's implied points against its average, the
expected margin, the blowout chance). On the page the market takes the
simulation's spots: the strip above the picks (each club's implied points,
the margin, the blowout, how many carded lines sit off the consensus, the
crowd on Kalshi), the panel's tiles (the books, the consensus lever, the
club's points, the expected margin, the blowout), the best cards' last
line (green when the consensus sits the pick's way), the table's column
and its filter, and the record's own line for the consensus (with the pick
and against it, half a point or more). A file from before the change
still shows its simulation. The selftest covers the spread's script, the
consensus and the market block; the harness reads the strip, the card,
the panel, the column and the filter on a seeded night.

**One app a ticket, the same evening.** The user: "when you put together
the same game pairs or the best 2 leg parlays, can you pair them up with
the same bet app?... that way its easier to put the pairs in the correct
apps." From 5 November each same-game pair is built at one of the four
apps (Fanatics, DraftKings, FanDuel, BetMGM): both legs read at that app's
line and price off the books the props run keeps on every prop, the
chance re-read at the app's line by the slate's own blend on the page
(`propChanceAt`: the model's chance from the centre and the sigma, the
book's from the prices less the shade, the consensus shift at that line,
blended at the anchor's weight) when it differs from the carded one, the
app with the best edge chosen. The card says "at DraftKings", the panel
says it and lists the same ticket at each app with the chosen one marked;
a pair no single app posts is listed last, its legs split across apps.
A ticket's legs grade on the app's lines against the actual, and its
units at the app's prices. Nights before the 5th keep the carded legs, so
the record stands as it was, and the books stay on a prop through the
trim so the pairs can always be rebuilt.

**The levers that count.** The user: "for the levers, I want to keep the
ones that matter and only have levers for measurable movement that helps
make the prop bet more accurate." The levers list, the tally on the card
and in the table, the bold why lines and the Levers filter now read the
measured levers only: the regulars out, their centre out, the game
script, pace, the defence by position and the books' consensus. Last
season's prior and the minutes trend are what sits inside the start, not
pushes on it, and the matchup from the profiles measured null; they read
as a line of their own under What moves it ("Inside the start, not a
lever") and stay in the why.

## The props realigned, 5 Nov 2026

The user, with the 5 Nov backup: "Last night the props were terrible. I
think I did too much by adding the simulation and the Kalshi to the
props. The model said under on most and all but one actually went under.
I want to remove the Kalshi completely from the props... 10/20 was 13-5,
10/25 was 8-1. You have to find what the misalignment is and fix it
immediately." Then: "do thorough testing to make sure it's aligned...
measure a thousand times to make one cut."

**What the backup said.** Fifteen graded nights, 8,676 props with a
projection. Through 29 Oct the sheet called the under on 43 to 56% of the
props a night; from 30 Oct on 79, 78, 75, 83 and 82%. On 4 Nov every BET
and every LEAN was an under (257-272, −50 units), and the seven props the
user took went 1-6, all unders, five of them PRA or points + assists. The
nights he remembers were the old blend (the model at 2.0, no shade):
13-5 on 20 Oct and 16-8 on 25 Oct, inside a span that read 217-229 on
the BET band over its ten nights.

**The misalignment.** The over's shade. It went in on 30 Oct (2.5 points
off the book's over chance, the same day the model's weight fell from 2.0
to a ninth) and was widened by market on 2 Nov (4 points on points,
assists and threes, 5.5 on the combinations, 1.5 on rebounds, in full at
a coin-flip price). With the model at a ninth the book's price *is* the
pick, so the price less the shade turned every coin-flip prop into an
under. The shade had been fitted on the thirteen nights to 1 Nov, where
the under had run 54.4%; out of that fit it read +10.5 on 2 Nov and −49.9
on 4 Nov, and over its whole life its BET band read 83-85 (−14 units).
The under's lean at the books' coin-flip prices is real in the aggregate
(the over landed 44% where the book's chance said 45-50) and the under's
own price eats it (−120 to −135 at those lines, 55 to 57% needed). A
blanket lean to one side at the book's prices is not an edge, and it
stopped the sheet choosing. Kalshi had nothing to do with the record: it
was shown on the props and never scored. The simulation had come off the
props the day before.

**The measurements before the cut** (`lab/props_variants.py`,
`props_grid.py`, `props_pick.py`, `props_deep.py`, `props_bias.py`,
`props_recentre.py` in the session's scratchpad, all off the stored
rows: the book's devigged chance from the two prices, the model's chance
from the projection, the sigma and the median shift, the consensus from
the books kept on each prop, the blend re-run and the picks regraded).

- *The model's lean on its own* is noise in the middle and reads only at
  its extremes: its side landed 51% of the time over both halves of the
  nights (r +0.04 and +0.025 against the book's +0.12 and +0.08); where it
  stood 20 points or more from the book, 51-53%; 30 or more, 55% then 53%.
  Alone it reads 2,447-2,439 (−352 units) at the BET floor.
- *The blend's fit* (Brier over every prop) is best with the model at
  nothing (0.2470) and a hair worse at a fifth (0.2478) than at a ninth
  (0.2473): the bands are what the sheet is for, so the bands were the
  test.
- *The grid* (weight ½, 1, 2 × shade off, half, full × consensus off, 0.11,
  0.22), both halves of the nights apart. With the shade off, a ninth
  leaves two BETs a night (20-14 in all); the old 2.0 fifty to a hundred
  and fifty a night at 53.3% (562-492, −28 units); a fifth 15 to 20 a
  night at 57.9% (146-106, +10.6 units; 52-34 then 94-72; eight nights
  of fifteen up). The consensus lever helps at every weight (at a fifth,
  122-95 without it).
- *A walk-forward over the grid* (the cell with the best record on the
  nights before, applied to the next night) read 152-153 (−29 units):
  chasing the best recent setting does not work, so the cut is not "the
  grid's winner"; it is the measured middle between a weight that gives
  nothing to bet and one measured bad.
- *A bootstrap by night* (1,000 draws of the fifteen nights whole): at a
  fifth with no shade the BET band's units sit above water 71% of the
  time (median +11, 5th to 95th −20 to +47; the win rate's 5th percentile
  51.2%); the sheet as it stood 35%; the old 2.0 12%.
- *Says against does* at a fifth: the BET band says 60.8% and does 57.9%;
  the unders 62.1 against 60.0, the overs 57.8 against 53.2. The LEAN band
  says 55.5% and does 51.6% (679-636): not an edge.
- *The model's bias.* The points projection runs high this season: the
  per-36 rate at the minutes he actually played is 5.6% high on points
  (7.2% in the first eight nights, 4.4% in the last seven; 3-4% on
  assists, PRA and the two-stat combinations; rebounds and threes on the
  money), the minutes 0.85 high (starters 0.5, the bench 1.2), and the
  median miss on points sits 0.23 sigmas under the centre in both halves
  (0.24 then 0.21) against the shipped 0.08 shift. Last season's prior
  carries about half of it where it applies (the 143 points props with a
  prior at four games or fewer: 0.90 at half share, 0.95 at none, 0.97
  for men with no last season). But re-centring the model on the
  season's own misses, walk-forward (each market's shift the median miss
  on the nights before), read 171-139 against 133-97 with the shipped
  shifts, and in sample 162-121 against 144-104: the book carries the
  same bias (the over landed 46% against its lines), so moving the model
  toward the actuals moves it away from the book without moving the
  picks the right way. The shifts stand, the bias is on record.
- *The BET floor.* Edges of 5 points and more read 65-37 at a fifth,
  3 to 5 points 101-88; raising the floor would be the same chasing the
  walk-forward just failed, so the bands stand and the record tile keeps
  the edge buckets.

**What changed.** `PROPS_SIDE_SHADE` stands at nothing on every market
(the machinery stays, with its history); `PROPS_MODEL_W` is 1.0 (the
model a fifth of the say); the consensus lever, the median shifts, the
game script and the bands are as they were. The why line on a prop reads
"blended at 4 to 1.0, the market the spine and the model 20% of the say
(5 Nov 2026: the over's shade is off...)"; the method block records the
shade off and Kalshi off. On the page the slate's blend mirror
(`propChanceAt`, the pairs re-read at an app's line) follows the night:
to 4 Nov the shade by market and the model at a ninth, from 5 Nov the
shade off and a fifth (`PROPS_BLEND_FROM`), so earlier nights' tickets
stand as they were. The record tile's verdict says what moved and why.

**Kalshi off the props.** The player series (`KXNBAPTS`, `KXNBAREB`,
`KXNBAAST`, `KXNBA3PT`, `KXNBAPRA`), their parser, the fetch and the
ladder on the prop are out of the slate; the props run reads no exchange
market. On the page the crowd's line on the best cards, the panel's tile,
the matchup line on the panel and on the strip are gone, a `kal` field a
4 Nov file still carries is ignored, and the Kalshi styles on the Props
tab are gone with them. The crowd stays where the user liked it: the NBA
card's matchup (the winner, the spread, the total, the team totals), the
signals strip, the board's chips and the simulation's table.

**Tests.** The selftest reads the blend at a fifth (50/50 against 63.5%
blends to 52.8%), the projection test's prop at 52.1% and no edge with
the shade at nothing on every market and the why line's new wording, and
that the slate has no player series left. The harness reads a prop that
still carries a ladder with no crowd line and no crowd tile, the panel
and the strip without the crowd's matchup line while the NBA card's row
carries it, and the example's best list at the new blend.

## Recent form shown, three levers measured and left off, 5 Nov 2026

The user, after the realignment: "What would have helped the model be
able to see those picks as likely to go over instead of under and would
have been wins?" Then: "Go ahead and make the adjustment and triple the
results to make sure everything is aligned correctly and no issues."

**What the box said afterwards** on the 35 losing unders of 4 Nov: minutes
over his usual on 16, hot shooting on 10, shots over his usual on 8, a
blowout on 1. Bam Adebayo played 41 minutes against his usual 33, took 24
shots against his usual 19 and hit 14 of 20. In-game variance, unreadable
before tip.

**The signals on the sheet before tip** (`lab/props_signals.py`): the
book's own price lean, the books' consensus, his last 3 and last 5
against the line, the share of his last 10 over it, the minutes trend,
the opponent's and his own club's regulars out, the total, the spread, home
or road, the simulation's read, the model's own chance, Kalshi's crowd.
On the 64 BET unders of 4 Nov (29-35) one separated the losers from the
winners: his last three games averaging over the line, on 14 of the 35
losers against 4 of the 29 winners. Across every graded prop with a log
(5,647, 28 Oct to 4 Nov) it moves the outcome beyond the book's price:
the over landed 6.7 points under the book's chance where his last three
had averaged half a sigma or more under the line, 3.7 a little under, 4.1
about on it, 3.3 a little over, and 0.2 under it where they had averaged
half a sigma or more over. Two more turned up pointing under: a club
favoured by 5 to 10 lands over 43% against the book's 49% (both halves of
the nights; starters on favourites of 7 or more play 1.5 minutes under
their projection), and when his last five games' minutes run above his
season the projection takes the spike at face value and he plays 1.7
minutes under it (1.6 to 3.1 over it when they run below).

**The three levers, measured twice walk-forward** (`lab/props_levers3.py`,
`lab/props_bookside.py`): each lever's size fitted by least squares on
the nights before each night and applied to that night, from the fourth
night on, first as a push on the projection in the stat's units (form:
the gap between his last three games' per-36 and his rate, at his
minutes; the favourite: his club's spread on the projection; the minutes
shrink: a share of the minutes part taken off), then as a correction on
the book's chance where the consensus lever lives (capped at six points).
The BET band at the shipped blend, 12 nights:

| Lever | As a push on the projection | As a correction on the book's chance |
|---|---|---|
| none | 133-97, +8.0 units | 132-97, +7.4 |
| recent form | 160-120, +4.7 | 166-125, +6.6 |
| the favourite's script | 128-95, +6.0 | 139-106, +5.3 |
| the minutes shrink | 136-101, +6.1 | 136-111, −3.9 |
| all three | 164-123, +4.9 | 201-165, −5.9 |

Says against does did not improve on any of them (61.0 against 57.8
without, 57.1 to 54.9 with); the model's side where it stands 20 points
from the book landed 52.1% without the levers and 52.4% with all three;
the model's own Brier moved from 0.2632 to 0.2628 with the minutes
shrink and nowhere with the others. In sample the form push over-corrects
(the hot bucket's say-so goes from 47.6% to 54.5% against a landed
46.5%): the model's projection already carries most of his form, and what
the bucket table had found was the book's line lagging it, which the blend
inherits at four parts in five. Seven nights of logs are too few to size
that correction, and the walk-forward says the first attempt loses money.
The minutes slope came out at −1.95, full reversion and beyond, which is
not a model, and the favourite's at a tenth of what the bucket table
shows, so the residual regression is swamped by the big-stat markets. None
of the three goes on the sheet. The shade is the lesson: a measured lean
bolted on in sample lost out of sample.

**What changed.** Recent form rides on the props as a line of its own,
shown, not scored: `props_form` on the slate (his last three games with
the stat, how many over the line, on it, their mean; `form` on every
prop, kept through the trim), a why line that says it is shown and why,
and on the page `propForm` (the slate's block, or the log a file from
before carries), `propFormAgrees` (with the pick when two of the three
landed its side, against it when two landed the other, split otherwise),
the line on the best card and the panel in green or red, and the record
tile's own line, "his last three with the pick W-L · against it W-L
(shown, not scored)", with two tiles on the Props tab. The selftest reads
the form block and the why line; the harness reads the line on George's
card and panel with its colour and the why line. Nothing scored changed.

## The close, the best app, the BET band in front, the prior capped, 6 Nov 2026

The user, on the suggestions: "Ok let make the suggested changes with
thorough testing first. And for the bet band cards, make that more visible
and why. The shrink you are referring to, let do that as well but really
make sure its tested because i dont want to run into any of the recent
issues we fixed."

**The prior, tested before it was touched** (`lab/props_prior.py`). The
test opened with a finding: last season's prior has been read on one night
this season. On 28 Oct 995 of the 1,054 projected props said "blended
with last season's"; from the 29th none have (8 on the 29th, Dejounte
Murray; 0 of the 5,000 since), because the props run found no
last-season ledger beside slate.py. The slate's log says so at the top of
every run ("LAST SEASON'S LEDGER NOT FOUND") and the page when a file is
loaded. Every projection since the 29th rests on this season's games
alone. On the one night the prior was in play, the why line carries this
season's rate and games, last season's rate and minutes, so the blend can
be re-read at other rules and the projection rescaled: 965 graded men,
three or four games each.

| Rule for last season's weight | Rate at his minutes (1.00 on the money) | Model's fit on those men (Brier) | BET band on those men |
|---|---|---|---|
| half of its minutes (as shipped) | 0.924 | 0.2625 | 2-10 |
| a quarter | 0.931 | 0.2619 | 2-5 |
| a quarter, capped at this season's minutes | 0.942 | 0.2639 | 3-4 |
| none | 0.971 | 0.2778 | 36-26 |

Half runs 7.6% high and loses. None calibrates the level but fits worst:
three games alone is too thin, and 56 of the 965 men would lose their
projection to the sixty-minute floor. A quarter capped at this season's
minutes is the middle, better calibrated and a better band than half with
the fit within 0.002 of the best, and 11 men lose a projection. That is
what ships: `PROPS_PRIOR_SHARE` 0.25 and `w = min(last season's minutes
capped at 1,000 × 0.25, this season's minutes)` in `props_rate`, the why
line saying the weight and whether the cap bound. One night of evidence,
honestly labelled; it matters only once the ledger is back, and the record
judges it then.

**Closing line value.** `python slate.py nba-props --close` (Close NBA
props.bat), a few minutes before the first tip: the same run, written as
`nba-props-close-DATE.json` in the close format (`PROPS_CLOSE_FORMAT`).
Loaded on the Props tab after the morning's file, `applyPropsClose`
attaches each prop's closing line and prices to the row already loaded
(`close`: line, op, up, book, at) and adds none; a prop in the close file
with no morning row is counted and ignored. A pick's value against the
close (`propClv`) is the edge it was bought at less the edge at the close:
the chance re-read at the closing line by the sheet's own blend
(`propChanceAt`) and the need from the closing price, so a pick beats the
close when the market moved its way, in line or in price. The card and the
panel carry the line ("The close: 24.5 at −110 · the line moved the pick's
way · beat the close by 2.1 points of edge", green or red); the record
keeps how many picks beat the close and the points a pick, by band, on the
card's tile and as a tile on the tab. A sheet that keeps beating the close
has an edge the market agrees with, read in weeks where results at 55 to
60% take months.

**The best app for a single pick** (`propBestApp`): the pick's side read at
each of the four apps' line and price off the books on the prop, the
chance re-read at the app's line, the app named on the card and the panel
when it beats the carded book ("Best app: DraftKings 5.5 at −112 · 56.1%
there, edge +4.9 against +2.0 at fanatics"). On 185 BET picks of ten
nights the best app had a better line or price on 64, 0.3 points of edge a
pick. The call and the grade stay at the carded book.

**The BET band in front.** A BET card carries a badge, its edge tier ("3
to 5 points of edge", "5 to 8", "8 and up") and a why line in words from
its own numbers (`propBetWhy`): "Why a BET: 56.4% clears the 52.4% that
−110 needs by 4.0 points · the model says 58% at a fifth of the say, the
book 50% · the books' consensus with it (−1.5 on the over) · the top
lever Pace +0.3, against it." The panel carries the same line above the
tiles. The LEANs sit quieter under a divider that says what the record
says of them (the band says 55% and does 52% over 1,300 graded picks).

**Two more lines that measure themselves** on the record: a man on a club
favoured by five or more, and a man whose last five games' minutes ran
above his season, each by the side the sheet took, shown, not scored, so
the favourite's script and the minutes spike keep counting without a
script.

**Tests.** The selftest reads the prior's weight at a quarter and the cap
(70 minutes last season weigh 17.5; 2,000 would weigh 250 and are capped at
his 50), the why line's new wording, and the close file's name and format.
The harness, on a seeded night: the BET card's badge, tier and why line
against the panel's, the LEANs' class and the divider's place and words,
the best app on Brunson's over and none on Maxey's under, the close file
attached to two props with one ignored, the card and panel lines with
their colour, the stored close, the record's close line and tile, and the
favourite's and the spike's lines on the tile and as tiles.

## The form block kept, and what the first graded night of the close said, 7 Nov 2026

The 6 Nov backup carried the slate's "his last 3 games" why line on every
projected prop and no form block on any row: the page copies a fixed list
of fields off a props file and the block was not on it. The card and the
panel read the log instead, so nothing showed; but the log is trimmed
with the night after seven, and the form line and the record's two form
tiles would have gone with it where the block, small and not trimmed,
stays. The row keeps the block now. The harness seeds a props file whose
Trae Young prop carries a block with three games and a log with two games
with the stat, so his form line can only come off the block, and reads it
on the card and in the stored row.

The first night with the close loaded read 4 of 817 picks beating it, with
one line and five prices moved of 825: the close file was written at
20:11 UTC, nearly four hours before the first tip, and the morning's file
close to it. The close run belongs within minutes of the first tip.

The record tiles, read for what they cover: the BET, LEAN, no-edge, taken
and pairs tiles are life to date and carry each night's band as carded,
so they mix three models (the model at a third of the say to 29 Oct, the
shade from 30 Oct to 4 Nov, the realigned blend from 5 Nov); the
favourite's tiles are life to date too, off the spread, which stays on
the row; the form and the minutes-spike tiles read the log and the
levers, which the trim drops after seven nights, so they cover the last
seven nights on the tab; the consensus tiles cover the nights with a
consensus on the row, 5 Nov on; the close tile the nights with a close
loaded.

## The tells on the cards, 7 Nov 2026

The user, reading the Is it working block: "add to the cards that have
the minutes spikes some sort of color indicator on the level that would
stand out so i can see if that is a bet worth taking", and "have it
provide the props that fit in the green categories".

Measured first, walk-forward on the 17 nights to 6 Nov, each night
reading the record of the nights before it and nothing of its own: a
slice (a minutes spike on the pick's side, a favourite's man on the
pick's side, the books' consensus with or against the pick, his last
three with or against it) is green when it has done at least what it
claimed on 50 graded picks or more, red when less. A BET or LEAN pick
with a green tell and no red one:

    BET+LEAN, every pick        1682-1576  says 56.2  does 51.6  -142u
    a green tell, no red         740-674   says 55.6  does 52.3   -38u
    a red tell                   275-265   says 56.2  does 50.9   -31u
    BET, every pick              306-316   says 60.2  does 49.2   -59u
    BET, a green tell, no red     80-94    says 58.4  does 46.0   -26u
    BET, a red tell               56-48    says 60.1  does 53.8    -1u

A blanket rule of the green categories does not beat the band, and in
the BET band it does worse, because the most common tells are the form
ones and they flip from week to week (his last three against the pick,
read green on the nights before, went 255-270 after; read red, 22-12).
Slice by slice, two held:

    the favourite's over, read red     98-134   does 42.2 against 55.6 claimed
    the favourite's under, read green  208-162  does 56.2 against 55.8
    the minutes spike's under, green   107-73   does 59.4 against 54.7
    the minutes spike's over, green    23-10    does 69.7 against 56.1

So the page carries two tells, not a green-category rule: on a best card
and the prop's panel, a chip for a minutes spike (the lever "Minutes,
his last 5 against the season" at +0.3 or more) and a chip for a
favourite's man (his club favoured by five or more), each coloured live
off the Is it working line on the pick's side, green where that line has
done at least what it claimed on 50 graded picks or more, red where
less, grey under that, with the line's does, claimed and count in the
chip. The record and the chips read the same predicates, so a tile and
a chip never disagree. A filter above the best list keeps the picks with
a green tell and no red one, or with a red one. His last three stays a
line of its own, coloured by with or against the pick, with no colour
for its record. Shown, not scored: the chance does not move.

The harness seeds a pool of graded picks on an earlier night so the
spike's over reads green (41-20), the favourite's over red (20-41) and
the spike's under too few (6-4), and reads the chips on Embiid's,
Towns' and Brunson's cards and none on Maxey's, the filter both ways,
and the panel's chip and note.

## The tries beside what the box says, 7 Nov 2026

The user, on De'Aaron Fox's panel: "are we able to track how many
attempts the player made at the 3's for example, or assists, things like
that", "in the same section as what the box says happened area",
"highlight in yellow or purple or some separate from the data already
there".

The ledger's player line had never kept the three-point attempts, only
the makes, so this is a slate change first. The line keeps the tries
last, as an 18th item (NBA_PLAYER_KEYS, nba_player_line), read from
ESPN's 3PT made-attempted column and the league's box scores'
threePointersAttempted; a line from before is 17 long and reads them as
None, and the daily ledger run, which already read older games' summaries
again to fill the six-item lines, now reads any game whose lines are
short of 18, so one run fills the season. The player logs carry the
tries, and props_game_tries words them beside the box: his shots from
the floor, from three and from the line, the market's own kind first
with his usual number at those minutes ("tries: 2 of 6 from three (his
usual 8.4 at those minutes) · 20 from the floor · 7 of 8 from the line"
on a threes prop; the floor first on a points one). A game whose line
predates the tries says so in the same place. The props run writes the
line as each game's seventh element on the row's log; the grade writes
it as the eighth item on the night's box line, per market.

The page reads both: the what-happened cell ends with the tries in
their own colour, the crowd's purple with its wash, after the factors
in green, red and plain; the heading says the tries are in their own
colour; the graded night's own line keeps them on the row (atries,
trimmed with the rest after seven nights). A file from before carries
none and the cell reads as it did.

The selftest reads the line's length and last item, a 17-long line's
None, the log's tries, the wording on a threes prop and a points prop,
the no-tries wording and the empty cases; the harness seeds a game with
the factors and the tries and a grade file with the eighth item, and
reads the cells, the heading and the stored row.

## The Spike column and the tells filter on the table, 9 Nov 2026

The user: "is there a way to have a filter on the every props on the
date section to be able to find the players with minute spikes?"

The table of every prop on the date gains a Spike column: the minutes
lever's push, his last five games' minutes against his season in the
stat's units, the same number the chip reads, green at +0.3 and up and
red at −0.3 and under, blank where a prop has no minutes lever, and
sortable like the rest so the spikes come first. The filter row gains a
tells select: a minutes spike, a favourite's man (his club favoured by
five or more), a green tell with no red, or a red tell, the last two the
chips' own colour read live off Is it working. The view is kept with the
rest of the table's view. Shown, not scored.

The harness, on the seeded night: the column's header, Embiid's green
+0.5 with its title and Maxey's blank, the four filters' lists, and the
sort with Embiid first.

## One bet a man a night, and the favourite's over measured as a rule, 10 Nov 2026

On 9 Nov the BET band was five overs in one game, four of them Stephen
Curry's. The Warriors won 138-87, Curry played 21 minutes of a projected
36 and all four lost; the record counted 1-4. The night before, Darius
Acuff's five overs had counted as five wins. The user took both
suggestions made in the grade and asked for thorough testing.

### One bet a man

A man's BETs on a date land or miss together. The best list opens with a
note when the date's BETs sit on fewer men than cards, or on several men
in one game ("The 4 BETs on this date sit on 2 men in 1 game: a man's
BETs land or miss together, so that is 2 bets, not 4; and one game
carries them all, so a blowout or a slow night hits every one."). The
card with the most edge among a man's BETs says it is the one; his
others say they are the same bet as that one; the panel carries the same
line. The record keeps a tile beside the BET band, one bet a man a
night, the man's BET with the most edge standing for the night, with the
over on a favourite's man counted on its own line, and the card's tile
carries the same count. Counted that way the band since 5 Nov was 11-5
on 16 man-nights where the cards said 21-11.

### The favourite's over, measured two ways and not scored

The grade had said the leak sat with clubs favoured by five to eight.
Measured on the 11,528 graded props of the twenty nights to 9 Nov, each
replayed under the current blend (the market the spine, the model a
fifth, no shade; the replay reproduces the bands as carded since 5 Nov
on 2,850 of 2,852):

The market's own fact, whatever side the sheet took. The over lands
under the book's devigged chance nearly everywhere, and by more on a
favourite's man:

    favoured by 5 to 8    1,397 props  42.7% against 49.5%  -6.8 (5.1 SE)
    favoured by 8 to 11   1,064 props  45.9% against 49.4%  -3.5 (2.3 SE)
    favoured by 11+         762 props  44.0% against 49.6%  -5.6 (3.1 SE)
    favoured by 5+        3,223 props                       -5.4, both halves
    within 2              1,321 props  46.8% against 49.6%  -2.8
    dog by 5 to 8         1,229 props  50.9% against 49.6%  +1.4

One point of spread at a time the gap runs -1.1, -6.4, -10.2, -10.5,
-0.7, +1.9, +2.5, -3.7, -7.7, -11.0 from five to fourteen: the bucket of
five to eight was noise. The effect is the favourite, not a size of
favourite.

As a hold on the BET band (an OVER on a man favoured by five or more is
kept out). A hold only removes picks, so it helps by what the held picks
lose:

    held, by cards              11-16  -6.5u  lose in 88% of 2,000 draws
    held, one a man a night      8-7   -0.0u
    held, 5 to 11, by cards      5-11  -6.6u  91%; one a man a night 4-6
    holds chosen from the nights before alone (the market's gap at
    2 SE or 1 SE, or the sheet's own overs): 5-4, 6-8, 6-7 by cards,
    3-2, 4-3, 4-2 one a man a night

By cards the held picks lose; counted as independent bets they break
even, on fifteen man-nights; and the rules that choose what to hold out
of sample do not help.

As a correction on the book's chance (a share of the gap measured on the
nights before comes off the book's over chance for a favourite's man,
the sheet re-read):

    half the gap, 5+     BET +1.2u by cards (55% of 4,000 draws),
                         +2.2u one a man a night (60%); 89 unders
                         added at 47-42, 20 overs removed at 7-13
    the whole gap, 5+    BET +21.6u by cards (81%), +9.4u one a man
                         a night (77%), all of it in the second half;
                         the BET band 593 cards from 284, 87% unders,
                         the under on three favourites' men in four
    half the gap, 8+     nothing; 2+ worse (25%, 8%)

The whole gap is the over's shade again on a quarter of the board, with
a gain inside the noise. Neither rule is scored. The red chip stays a
tell on the card, read live off the record; the one-a-man tile carries
the over on a favourite's man on its own line, so the question keeps an
honest sample; and the under on a favourite's man, 943-691 at 57.7% on
every band replayed, stays the green chip it was.

The harness seeds a graded night with Curry's three BETs, the one with
the most edge a loss, and a Pelican's under, and a night on the tab with
his three again and Podziemski's, and reads the note, the four cards'
lines, the panel's, the tile and the card's line.

## The spike's chip split by the favourite, 10 Nov 2026

The user, after the one-bet change: "which would be more impactful, the
minutes spike for the over or the spread chip towards the under?" On
Curry's cards the two chips had pulled against each other, a green spike
beside a red favourite.

Head to head on the ten nights that keep the levers, 30 Oct to 9 Nov,
7,207 graded props, each replayed under the current blend (the nights
before 2 Nov from an earlier backup, where their levers were whole).

The market's own fact, the over's landing rate less the book's chance:

    a spike, on a favourite          -6.3 on   402   (-6.8, -6.2 by half)
    no spike, on a favourite         -5.9 on 1,768   (-6.6, -4.8)
    a spike, not on a favourite      -1.5 on 1,051   (-6.6, +2.4)
    no spike, not on a favourite     -2.8 on 3,986   (-2.5, -3.3)

The books price a man's rising minutes; they do not price the favourite.
The favourite is the larger of the two by four points, in both halves.

The split as first promised to the user, a spike on a favourite's man
reading red and a spike elsewhere reading green, was tested before it
was built and did not hold as stated. Read off every graded prop, as the
chips did, the spike's over is red on both sides of the split (43.1% and
49.1% against claims of 53), because the sheet's chance on a no-edge
over runs high everywhere; and read from the nights before, neither the
pooled colour nor the split one called the night: the BET and LEAN picks
under a red chip went 116-85, under a green one 9-9.

Read off the BET and LEAN picks, the picks a card is drawn for, one side
is steady:

    the over on a spike man, not on a favourite   71-41   63.4%
        by night 1-2, 13-8, 10-8, 10-3, 13-3, 9-5, 11-8, 4-4
        one a man a night 31-20; after its own record read green 47-23
    the over on a spike man, on a favourite       24-38   38.7%
        by night 2-6, 6-6, 0-3, 0-11, 9-0, 7-12
        after its own record read red 16-12
    no spike, on a favourite                      72-54   57.1%
    no spike, not on a favourite                 100-105  48.8%

So the chip is built on what held. A spike on a man not on a favourite
reads its own pool, the BET and LEAN picks on such men by side, and
takes their colour at 50 picks or more. A spike on a favourite's man
carries no colour and says so, with its count, naming the favourite's
chip as the read: its record swings by the game and has no steady
colour to show. The favourite's chip is unchanged, read off every graded
pick, which is where its evidence lies. The spike's two tiles keep every
band's count and carry under them what the chip reads, off a favourite
and on one, and the card's line the same, so a tile and a chip still
read the same numbers. Shown, not scored.

Corrected with it: the day's advice that an over under the red chip is a
pass "with or without a spike". In the bet bands the favourite's over
without a spike went 72-54 on these nights; the market's fact stands,
and the chip is a caution on the price, not a rule on the pick.

The harness seeds forty wins in sixty on spike men off a favourite,
twenty in sixty on a favourite's spike men, and thirty no-edge losses
that must stay out of the chip's pool, and reads the three cards' chips,
the filter both ways, the tile's line and the card's.

## Three-leg tickets under the BETs, 11 Nov 2026

The user, the morning after 10 Nov, with Aday Mara, Bennett Stirtz and
Collin Gillespie as his examples: "you see how they all have some edge,
and the last 5-10 hit rates looked really good too, along with the
levers and no red chips towards the over. I'd like for you to put
together and replace in the leans section of the 'Leans Below' with 3
leg props cards, in the same betting apps that have great last 5-10 hit
rates, no reds chips, levers towards the over that i can use to test for
3 leg parlays." Then: "Or what about for unders too", "basically 3 guys
on a card that have really recent history towards that outcome", and
"make it awesome".

### What a leg is, and a ticket

A leg is a pick with an edge on its card and at the app's own line and
price, whose last five games went the pick's way four times or more and
whose last ten (eight or more played) at least half the time, with more
measured levers toward the pick than against, and no red chip. The over
on a man whose club is favoured by five or more stays out unless its own
record reads green, so a page with little graded yet does not list the
measured leak for want of a colour.

A ticket is three legs on three men at one app (Fanatics, DraftKings,
FanDuel, BetMGM), each leg read at that app's line and price, the chance
re-read at the app's line by the slate's own blend when it differs from
the carded one. Three different games come before a shared one, because
the apps price same-game legs their own way; then the most expected
value. A man sits in one ticket a date, six tickets at most. The chance
is the product of the three legs' chances (two players' props land
almost independently, measured for the pairs), never more than the
weakest leg's, and two overs on one club carry the pairs' measured 0.95.

Under the BETs the choice is "3-leg tickets, either side" (the default),
"overs", "unders", or "the LEANs one by one", which is the list as it
was. The choice is kept.

### Measured before it was built

First by the carded lines (lab `props_trebles.py`), then exactly as the
page builds them (lab `props_t3_apps.py`): each leg at each app's own
line and price, the chips read from the nights before, nothing known
after the tip, on the eleven nights that keep the game logs and the
levers, 30 Oct to 10 Nov, replayed under the current blend (the replayed
call matches the stored one on 99.9% of the 3,600 props from 5 Nov).

What each test does to a BET or LEAN pick taken alone, by the carded
line:

    every BET and LEAN pick              751-595   55.8%   says 56.4%
    last 5: four or five his way         322-247   56.6%
    last 5: three                        230-179   56.2%
    last 5: two or fewer                  98-84    53.8%
    last 10: seven or more                64-44    59.3%
    last 10: five or six                 105-69    60.3%
    last 10: under half                   35-28    55.6%
    more levers toward than against      437-346   55.8%
    levers level or against              314-249   55.8%
    a red chip                           105-104   50.2%
    no red chip                          646-491   56.8%

No one of them is an edge by itself: the recent hit rate moves the
landing rate by a point or three, the levers by nothing, and the red
chip is the largest, five to six points, which is the favourite's over
again.

Together, as the page asks them of a leg:

    the qualifying legs, one at a time    45-28   61.6%   (a sample of 73: plus or minus 5.9)
        the overs                         20-7
        the unders                        25-21
    the tickets, either side              2 of 12, the sheet said 21.1%, +0.7 units
        by night  4 Nov 0 of 1 · 6 Nov 1 of 3 · 7 Nov 0 of 1 · 8 Nov 0 of 4 · 9 Nov 0 of 2 · 10 Nov 1 of 1
    the overs alone                       1 of 4, +2.9 units
    the unders alone                      2 of 8, +1.0 units
    held to three different games         1 of 9, -3.1 units

The nights before 4 Nov list nothing: nobody had eight games in his log.
On 10 Nov the page's ticket was Stirtz's points, Mara's points and
rebounds and De'Andre Hunter's points and assists at FanDuel, two of
them on one club, and it won at +587. Of the user's three examples Mara
(four of his last five, five of ten) and Stirtz (five of five, seven of
ten) are legs; Gillespie's assists over 2.5, which won, is not: two of
his last five and four of nine had cleared it.

Twelve tickets say nothing yet. Three legs at 62% land together 23% of
the time and the usual price asks 18 to 19, so the tickets pay if the
legs' rate is real, and the legs' rate sits one sigma above the band's.
A test with a record of its own, not a measured edge, and the divider
above the tickets says so with these numbers.

### The record is kept honest

A date's list is written to its rows when the date is graded, before any
result lands: each ticket as a spec on its first leg's row (`t3`), the
app, the three legs' keys and what each read there (line, price, chance,
side). A date with a result already on it is never listed after the
fact. The record carries "Three-leg tickets as listed, to test" from
those specs alone, at the product of the three prices, a void or pushed
leg dropping out as the apps settle it. A list asked for on a graded
date that kept none (an older night, or another choice of sides) is
rebuilt from the rows for study, says so, and stays out of the record.

Take marks a ticket as one being placed. The spec keeps the legs as they
read when it was taken, so a reload of the props file that moves a line
or turns a pick to the other side leaves the ticket as placed, and it is
graded on its own lines and sides. Taken tickets sit in the Taking strip
on the Props tab and on the day board, in the copied text, on "Three-leg
tickets you took" on the Props record and under What you took. Copy
ticket puts one ticket in words, to key into the app.

### The same three at another app

The user, on seeing the cards: "it's important that each card for the 3
legs it comes up with is all for the same betting app. Or if the same
guy can cover his line in two or more betting apps along with 2 other
guys as well, that way I can have a mix?"

A card is one app throughout, as built. Where the same three men each
pass the leg's test at another app's own line and price, the card
carries a tab for that app under the band, with what the ticket pays and
the chance all three land there; the tab shows the ticket at that app,
each leg re-read at its line and price, and Take and Copy act on the
version shown, so the same three can go in one app or two. Where an app
posts all three and one does not pass, the app is crossed and the card
says which man and why: his line there and how many of his last five or
ten cleared it, or no edge at its price. An app that does not post all
three is left off.

The list, the list kept at grading and the record stay on the app with
the most expected value, so a ticket is counted once. A bigger price on
a tab is a harder line: on 8 Nov the first ticket read +465 at BetMGM
with 23.5% to land and +724 at FanDuel with 15.2%. On the thirteen
tickets of 4 to 10 Nov in the user's backup, seven could go in a second
app and five named an app where one leg failed.

### Two legs or three

The user, the same day: "what about instead of the 3, we do 2 legs?
would those be better?", "the absolute best 2 men pairs based on the way
we are setting up the 3 legs but for two? Maybe the hit chances for the
parlay will be better percentages", and "thoroughly test multiple times
to make sure the algorithm is finding the best pairs."

The legs are the same either way, so the question is the parlay's own.
Replayed by the same rule on the same eleven nights (`props_t3_apps.py`
with the legs a ticket as an argument):

                          two legs, on two games     three legs
    either side           7 of 20   +2.8 units       2 of 12   +0.7
        the sheet said    34.9%, the price 31.4%     21.1%, the price 18.2%
    the overs alone       5 of 6    +10.0            1 of 4    +2.9
    the unders alone      5 of 11   +3.9             2 of 8    +1.0

Two legs land about one ticket in three against one in five, so a record
reads sooner and the losing runs are shorter; three pay more a ticket if
the legs' rate is real, and lose faster if it is not. Twenty tickets
settle nothing between them. So two legs are the default, three a choice
away (the "legs" box beside "under the BETs", kept), and the list kept
at grading keeps both, the two-leg list and the three-leg one whichever
the tab showed, each with its own record line, so the page answers the
question on the nights to come.

A two-leg ticket is the best pair first: two men on two games at one
app, by the same leg rule, the most expected value, a man in one ticket,
six at most. Two legs never share a game: a same-game two is priced the
app's own way and has the Same-game pairs section. The pair search reads
every qualifying leg at every app (the three-leg search the first sixty
by expected value, beyond any night's count), and since a ticket's value
is the product of its legs' values the best pair is exact.

**Is it the best pair.** Checked three ways, each apart from the page's
own code:

- `tools_check_tickets.js`, an oracle with the leg's rule written a
  second time from the words above: a random night of props (games, men,
  markets, lines, chances, each app's prices, logs, levers, spreads),
  every valid ticket enumerated by brute force at every app, and at each
  step the page's ticket must be valid and worth exactly what the best
  one left is worth, two legs and three, either side, the overs, the
  unders, the list ending only when nothing valid is left or at six.
  750 ordinary nights on three seeds and 150 busy ones (a thousand valid
  tickets on the median list, 143,838 on the largest): 4,977 two-leg
  tickets and 3,697 three-leg tickets, no failure.
- The checker checked: four wrong builds of the page (the least value
  first, only the first three legs read, two of the four apps searched,
  a same-game two let through) are each caught, the last on the ordinary
  nights, which is why the harness runs both kinds.
- The six real nights of 5 to 10 Nov in the user's backup: every list
  the page builds, two legs and three, the three choices of sides, 55
  tickets, against an exhaustive replay in Python on the rows' own
  numbers: identical. Under the replay's unrounded chances one list
  differed, 8 Nov's unders, where two pairs sat within 0.0001 of each
  other (0.13756 against 0.13750): a photo finish decided by the fourth
  decimal the row stores, not a different rule.

The harness runs a seeded sample of the checker on every build, fourteen
ordinary nights and six busy ones.

### The card

A ticket: the app and the price in a band, each leg a line that opens
his panel, with the pick and the market in the side's colour, the price
and the chance, his last ten as pips (filled where the game went the
pick's way, a ring where it did not, the last five set apart, each pip
naming its game), the counts, his last five's average and the levers; a
perforation, then the chance all three land, what the price needs, the
edge and what a unit wins, or the result once graded. Green or red in
the band when it has graded.

Shown, not scored: no chance on any prop moves, and slate.py is
untouched.

The harness loads a props file of ten men on four games and reads the
two tickets either side (three games first, then two legs sharing a game
with the 0.95), the four men who make no leg (a cold hand, the levers
against him, another app alone, the over on a favourite's man with no
record), the overs alone, the unders alone saying there are none, the
LEANs back; a leg's panel, the copied text, the take and its spec; the
file loaded again with a pick turned and a line moved, the taken ticket
unchanged and the list rebuilt; the day board; then the grade, the list
kept before the results, the taken ticket winning on the side it was
taken on where the card's row lost, the three record lines, and a
rebuilt list that stays out of the record. For the tabs it posts one man
a point lower at DraftKings at a price with an edge, and reads the two
cards' tabs, the crossed app and its reason, the first ticket shown at
DraftKings, the copy and the take there with the tick on its tab, the
take undone, and the card back at FanDuel. For two legs it reads the
default on a first visit and the kept choice, the two pairs on two games
(the two men left on one game make no ticket), the tabs, the overs and
the unders alone, the copy, and after the grade the two-leg list kept
beside the three-leg one with its own record line.

## The team-total gap becomes a watch, 11 Nov 2026

The re-test's file came back the same day (NBA.md, "The team-total edge
was the season pull's fault"). The two seasons behind the gap rule and
behind the simulation's weight on the anchored home team total read one
book's line, and the season pull had kept that book's alternate points
with another point's prices. On the books' own lines the gap reads a coin
less the price. Both come off the score; nothing is hidden.

**The gap.** `nbaTeamTotalGap` is unchanged: the implied number, the gap
and the side a point or more off it. What it is called changed.

- On the rail, `signalList` pushes it as a watch: gold, the badge "gap
  watch", the words ending "not scored". The Simulation section's dot on
  the jump bar is gold with it, green only when a scored call is live.
- On the Simulation card the chip is `simchip simwatch gaprule`, a dashed
  outline where the green BET fill was, reading "UNDER by the gap", with
  "a watch, not scored" beside it. Inside a point the row says so and no
  more. The Take button stays; a take marked from here carries the band
  "gap watch", and one marked before keeps "gap rule" as it was marked.
- In the record the table is "The team-total gap, a watch", the same
  tally by side, with what the re-test read at the apps over the two
  seasons in the column where the old figures were: 212-210 at home for
  −22.3 units against the book's own number and 176-190 against the other
  books', 222-210 and 194-179 away. (The column first carried 2025-26
  alone, 136-117 at home; 2024-25 was read the same day and went 76-93.)
- The phone sheet's list of the simulation's calls at BET or better no
  longer carries the gap (`phonePayload`); `m.html` still reads an old
  code's entries.

**The anchored home team total.** Its shrink was 1.5, written by the slate
into every row's simulation block. `NBA_SIM_SHRINK_RULES` now rules that
key from the page, 0.3, whatever the row stored, so a slate written before
this day reads the same as one written after; the away side and the own
view were 0.3 already. A 67% is worth 55% and reads no band. What the 1.5
would have called and the page no longer does is tallied as a watch of
its own under the gap's table, "The anchored home team total at its old
weight": calls, record, says, does, units. On the 160 games so far that
is seven calls, 6-1. The note under the record says the team totals were
scored on lines that were not the book's.

The harness stores 1.5 on a graded row and reads the home team total at
no band with no anchored table opened for it, the watch row with its one
call, the gap's heading and column, the dashed chip and its class, the
gold signal with no green one beside it, the jump bar's dot, and a block
built today carrying 0.3. The page was then loaded with the backup of 10
Nov: the gap 7-6 at home and 4-8 away as before, the seven calls of the
old weight on their own row, no script errors.

## The phone sheet through the page's store, 11 Nov 2026

The user: "I saved the log for today for what I am betting and then took
the picture with my phone and it brings up the model but nothing in it."
The code's link went to `m.html` on the page's own host with the night in
its hash. On claude.ai the page is private and is shown framed by the
viewer; a phone that follows that link is sent to the viewer and the main
page, with a phone's empty storage, and the hash never arrives. The sheet
also had no place for a ticket marked Taking, since the tickets came
after it.

**The store.** Where the viewer gives the page its store (`claude.use("db")`),
the Phone QR button saves the night's sheet there, whole: one document,
`phone/latest`, `{v: 2, d, at, sheet}`, the sheet being `phonePayload` with
nothing trimmed. One write a press; a store that answers `unavailable`
gets one more try. The dialog says it is saved and how many lines, and
the code it draws is the page's own address on claude.ai, read from
`phone/config` beside the sheet (written through the database at the
publish, so no address sits in the source). With no address there the
words stand in for the code: open the page in the Claude app. A write the
store refuses, or a viewer that gives no store, is said in the dialog and
no code is drawn, since the old link would land on an empty page.

**The phone.** `phoneWatch` runs once after the first draw. A view the
width of a phone (760 pixels or less), or one with no card and no props
of its own, subscribes to `phone/latest` and opens the sheet over the
page (`phoneSheetShow`): the same sections and lines `m.html` draws, the
date with its weekday, when it was made, and a note when it is not
today's. A button opens the model behind it; a sheet shut by hand stays
shut until a newer one is saved, and a newer one opens on the same
subscription. A view with a card of its own asks the viewer nothing at
load, so the computer sees no prompt it did not ask for.

When a phone's view has no sheet to open, a line across the top says why
and what to do (`phoneHint`), since the page behind it is an empty model
on a phone, which is what the user met: nothing saved yet (press Phone QR
on the computer, and the sheet opens there by itself when it is saved);
for a guest, the owner has not saved one; and where the view gives the
page no store, open it in the phone's browser signed in to claude.ai.

**Shared, view only.** The user, the same hour: "what if I want to share
the QR or have someone else see it too without changing" anything. The
store's rule, declared at the publish, lets everyone the page is shared
with read `phone` and only the page's owner write it:

    capabilities: { downloads: true, db: { rules: [ { path: "phone", read: "view", write: "owner" } ] } }

Someone the owner shares the page with from the Share menu (Viewer is
enough, signed in to Claude) scans the same code and gets the sheet marked
"shared with you" with nothing to press and no way past it
(`user.isOwner()` false; the Escape key leaves it up). The card, the props
and the record live in the owner's browser and never reach the store, so
there is nothing of his for them to change. For someone with no account
the dialog copies the sheet as plain text (`phoneSheetText`).

**The detail behind a pick.** The user, once it worked: "I'd like to be
able to see the prop cards when I select it so I can see the graphs and
info too", and then: "if I want to share my picks for the day with
someone, and have them see the details behind the pick without them
changing" anything "but able to see from their phone." The phone has no
props of its own to draw a panel from, and a panel reads more than its
row (the tells off the record, his other markets' floors, the one bet a
man). So on the save the computer draws each prop's own panel as it
stands there (`propsDetailHtml`) for every prop on the sheet: the ones
marked Taking, the best props, the legs of the tickets and the pairs.
`phoneClean` parses each in a template, where nothing loads or runs, and
takes out the buttons, links, fields, images and every attribute but
class, title and a plain style. `phonePanels` packs the lot as
`{id: markup}` through `phoneEncode` (deflate, base64) and the document
carries it beside the sheet: `{v: 3, d, at, sheet, panels}`. Thirty
panels of about 16,000 characters pack to 49,000; the document was
56,000 on the night of 10 Nov against the store's 256 KiB. Over 190,000
packed characters the queue is cut from its least important end (the
pairs, then the night's tickets, then the best props; what is marked
Taking goes last) and the dialog says how many of how many fit. A prop
met first in a pair and then among the takes counts as a take.

A line of the sheet that stands on props keeps their ids, and on the
phone its card carries a mark and opens the detail over the sheet
(`phonePanelOpen`): one panel for a prop, the legs one under the other
for a ticket or a pair, each cleaned again before it is shown. Escape
shuts the detail, then the sheet, then the dialog. Someone the page is
shared with opens the detail the same way; nothing in it can be pressed
but Close. The last-games table's what-happened column asked for 220
pixels and ran the panel off a phone's side; under 640 pixels it now
wraps and the table scrolls inside itself if it must.

**The file to send.** For someone with no Claude account the dialog saves
the sheet as one file (`phoneFileHtml`, through the viewer's own save,
`downloads`): `super-model-DATE.html`, the page's own style with the
picks and, folded under each one in a `details`, its detail. It is a
still copy: no script, button, link, field, handler or outside address,
so it opens in any phone's browser or preview and there is nothing in it
to change. About 770,000 characters on the night of 10 Nov, the panels
repeated under each card that shows them.

**The tickets.** `phonePayload` now carries a ticket marked Taking among
the takes (its legs, the app, the games, the chance all land, the parlay
price) and the night's tickets as the tab shows them, up to six, under
the best props. `m.html` draws both, so the code off claude.ai has them
too; a long night drops the tickets from the code after the likeliest
list.

**A game line opens its game's card.** The user, with the props opening:
"can you have it so the game lines open as well like the props? I really
like this to view on the go or show someone on the fly." On the computer
a game line opens its game in the form: tonight's signals, the forecast,
the pick and its why, every market with its chance, price, edge and fair,
the split, and under them the NBA card (the simulation, who is out and
the starting five, recent form, the middles, the referees, the crowd on
Kalshi, the context) and the why list. All of it is drawn off the form,
so the phone's copy is made the way the page makes its own: at the save
`phoneGamesDraw` keeps the form's sport, every box, the row it had open
and the window's boxes, puts each game of the sheet in, lets `render()`
draw it, reads the containers off (`phoneGameCompose`), and puts the form
back and draws it again before it returns. It is one step with nothing
saved and no draft written; the folds that stood open in the rail stand
open after. A window ticket marked Taking is read at its own numbers.

`phoneGameTidy` makes the card fit a phone that only reads: a signal is
a link to its section on the computer and a chip here; a call marked
Taking keeps a TAKING chip and every other button goes; the two
calculators go, the window keeping its reading; the markets stand open;
the sentences that tell the reader to press something on the computer go
(Press Clear, Type the inputs, type the app's price); the hover notes go.
A section with nothing on the row is left out. The simulation stands
open; the rest fold under their headings, each with its live line. Then
`phoneClean`, as for a prop's panel (it now keeps a fold's open mark).
At a phone's width a market's row sets its numbers on a line under the
pick, where the rail sets them in a column at the right.

A game's card is bigger than a prop's panel: about 33,000 characters, a
little under 10,000 packed. So the games ride in a document of their own,
`phone/games`, `{v: 1, d, at, panels}`, under the same rule as the rest
of `phone`, with its own 190,000 characters (the six games of 10 Nov
were 57,000; a full night of fifteen would be about 145,000). It is
written first and stamped with the sheet's time, then the sheet,
`{v: 4, d, at, sheet, panels, games}`, `games` the count that ride. Every
game line of the sheet keeps its card row's id (`gid`): a bet marked
Taking and a simulation call marked Taking first, then the parlay four
and the straight bets, then the likeliest sides and the simulation's
calls, which is the order the queue is cut in when a night is too big. A
line whose game has no card in the save is a plain line. If the store
refuses the games' document the sheet is saved all the same, its game
lines plain, and the dialog says the games' cards did not save and why.

On the phone a sheet that says games ride beside it reads `phone/games`
once as it opens (`phoneGamesMap`), so a press opens a card without
waiting on the store. A document stamped with another save's time is not
this sheet's and is not used; a read that failed is tried again on the
next press. Every line of a game opens the same card, under the line
that was pressed (`phonePanelOpen({gid, line})`). The file to send folds
the card under each of its lines: 1.4 million characters on the night of
10 Nov, fifty-two folds, nineteen of them a game's card. The legacy code
off claude.ai carries no `gid` and `m.html` is unchanged.

**The Kalshi card read the game before.** Drawing six games one after the
other showed it: the crowd's card sets the sheet's chance at the book's
spread and total beside the crowd's, and it read that chance off the
page's last result, while the card is drawn before the forecast it sits
in has finished. A game opened from the board therefore carried the "by
the sheet" figures of the game drawn before it until something redrew the
form: Bucks @ Knicks on 10 Nov read 50.0% at the spread and the total
where its own were 48.9%. `forecastMatchupNba` now draws the card first
without the sheet's figures and again with its own markets once it has
them. Shown figures only; no chance, band or pick reads them.

**Checked.** The harness stands in for the viewer (`window.claude.use` for
`db` and `user` over an in-memory store, every call logged, `set` refusing
on demand with the store's own codes) and reads: the save with one retry
and the document's shape, the code decoded off its modules to the page's
address, the dialog's lines, the preview over the dialog and the order
Escape shuts them, the text copy; a refused write, no store, an empty
date, a store with no address; the owner's phone opening the sheet line
for line what `m.html` draws from the code, shut and reopened by a newer
sheet on one subscription; a guest on a phone and at a desk with no
control in the sheet; a view with a card asking nothing at load; the
three lines a phone shows when there is no sheet, and the sheet arriving
under the first; the detail opened from the preview, from the owner's
phone and from a guest's (the ticket's two legs, the tiles, the levers,
the last games, every book, no control in it, inside the screen's
width); and the file, saved through the stand-in, opened with scripts
off and nothing fetched, a tap opening a pick's detail. With the backup
of 10 Nov and the limit cut to 20,000 characters, nine of thirty panels
were kept, the takes among them, and a card without one says so. On the
published page the database took `phone/config`, gave it back at the
Viewer's level, and refused a write at the Editor's level with the code
the page words as "only the page's owner saves the sheet". What only the
owner can confirm is the page inside claude.ai's viewer on his own
computer and phone.

For the games the harness puts two games on the board, a bet marked
Taking on one and a simulation call on the other, and a draft of a third
in the form with a fold open, and reads: the two documents, their order,
their shape and the stamp they share; each line's own game; the page
after the save against the page before it, every box and tick, the rail,
the NBA card's sections, the board, the card table, what is disabled,
which sport is pressed, the open fold, and the page's storage with the
draft in it; the card opened from the preview under the line that was
pressed (the signals as chips, the forecast, the pick, four markets
standing open, the split, the simulation open with its table, the rest
folded, the TAKING chip on its own game and not on the other, no
control, id, hover note or handler); the owner's phone and a guest's
reading the games' document once and each of eight lines opening its own
game inside the screen's width; games stamped with another save's time
and a games' document that is gone, both said under the line; a full
store on the games' document and a store unavailable once; and the file
opened with scripts off, a line folding its game's card open and a
heading inside it its section. With the backup of 10 Nov: six games,
nineteen game lines and thirty-three prop lines all opening, the page
identical after the save, nothing off the side at 390 pixels with every
fold open, the save done in half a second. A baseball game, a WNBA game
and an NBA game on one sheet each opened its own card, the form left on
baseball as it stood. With the limit cut so one game would not fit, two
of three were kept, the one marked Taking first, and the third game's
lines were plain. The Kalshi card's check opens two games priced apart
in turn and reads each one's own figures; the same check fails on the
page as it was published before. The harness's scenario was also run
by hand against copies of the page broken on purpose (the boxes not put
back, the sport not put back, the open row not put back, the last draw
left out, the hidden NBA card left as the last game drew it, every line
given the first game's mark, the two documents written in the other
order) and each one was caught; two of them were not at first, which is
why the scenario presses the button with a graded game open and again
with the form on baseball.
On the published page (version 157) the database took `phone/games` as
an empty document with no stamp, which the page does not use, gave it
back at the Viewer's level and refused a write at the Editor's level, as
it does for the sheet.


## A mark keeps the bet, 12 Nov 2026

The backup of 12 Nov was graded against the sheet the user's phone had
saved the evening before, and three of his bets on 11 Nov read wrong on
the page. He had marked Caleb Wilson UNDER 6.5 rebounds at -155; Wilson
took five, a win, and the page listed OVER 5.5 at a loss. A pair on
De'Aaron Fox (OVER 0.5 threes with UNDER 6.5 assists, nine assists, a
loss) read as a win, and a pair on Horford and Smart that won read as a
loss.

**The cause.** A bet on a game keeps its side, price and chance at the
mark, and so does a simulation call and a ticket. A prop's mark was a
flag on its row (`take: true`) and a pair's was the other leg's key
(`pairs: [key]`). A props file loaded later replaces a date's ungraded
rows and carries the flags over, so a mark made at four o'clock was read
from six o'clock's row: the newer line, the newer price, and the other
side where the pick had turned. The pair was built again from the two
newer rows by `propsPairBest`.

**The mark.** Marking a prop writes `took` on the row:
`{side, line, price, chance, band, book, proj, at}`. Marking a pair
writes a spec on one of its two rows, `pairsAt: [{ks, app, kind, f,
chance, at, at0}]`, where `at` is one entry a leg, `[the app's line, its
price, the chance there, the side, the card's line]`. Unmarking takes
them off with the mark. `applyProps` carries both to the row that
replaces theirs.

**Reading it.** `propTook(row)` gives a marked prop as it was marked: a
view over the row (`Object.create(row)`, the row itself at `_row`) with
the side, line, price, chance, band, book and projection of the mark,
the need and the edge worked from them, and the result read from what
the player did against the marked line by `propResOn`. A row with no
`took` reads as itself. `propsPairKept(a, b)` builds the ticket from its
spec the same way, each leg a view on its marked side and line, the
payout from the prices kept. Everything that lists a bet you are taking
reads through these two: the Taking cards on the Props tab and the
board, the copy, the sheet for the phone, What you took and the list of
every pick, and the props record's own line for the props and pairs
taken. A panel opened from a Taking line is the player's panel as the
card stands now, with a line on it saying what was marked.

**Saying it.** A marked prop's card carries the time of the mark. Where
the row has moved from it the card says so and to what ("The card has
moved since you marked it: OVER 5.5 at -135 now (no edge). Your bet
stays as marked."), and the pair's card names the legs that read
differently at its app.

**Marks made before.** A mark that kept nothing cannot be given back
what it read: the row it was made on is gone. `propsFreezeMarks` runs in
`applyProps` on a date's rows just before a file replaces them and keeps
every such mark as the rows stand then, with no time, so a mark is never
re-read a second time. A graded night is left as it was recorded.

**The props made without last season's ledger.** All 982 projections on
11 Nov read "no last season to blend", as on 5 to 8 Nov; on 9 and 10 Nov
one in twelve did. The run had been started in a folder without
`nba-ledger-202526.json`. The page had said so in the line under the
buttons when the file was loaded, and the line is gone at the next
press. `#propsWarn` now stands above the lists for as long as such a
date is shown: where twenty or more projections carry a why and more
than half of them read no last season, it gives the count, the file's
name (the season before the date's own, as `slate.py` names it) and
what to do: copy the file into the folder the props are run from, which
costs nothing and pulls nothing, and run them again. On a graded date it
says the night is graded as it was made. The load's own line names the
folder the run was started in when the file carries it.

**Why the ledger was not read, and the run that now brings it.** The
user: "How do we fix it so it runs last seasons numbers? I have the
ledgers but not sure why it's not pulling them". A run reads its ledgers
from the folder its bat sits in. His props of 9 Nov were run in
`...\OneDrive\My files\The Super Model v139`: at 16:26 UTC that folder
gave the closing-line run 0 games of 2025-26, and at 17:07, with the file
in it, 1,235. On 11 Nov the gap re-test of 11:11 UTC read 2025-26 in a
folder that had it, and the one of 16:03, run with the `slate.py` sent
that day, was in a folder that held `nba-ledger-202425.json` and no
`nba-ledger-202526.json`; the evening's props were run there. A new
folder for a new version had left last season's ledger behind, as it had
on 29 Oct. `slate.py` now looks for a ledger that is not in its folder in
the folders around it and under the home folder and copies the fullest
copy in (`nba_ledger_for`, `ledger_scan`, `ledger_best_copy`; the README's
"The folder"), and a slate or a props file made without last season ends
its window with a block that says so. The selftest has twelve checks on
it, a slate run from a new folder beside the old one among them, and was
run against twelve copies broken on purpose, each caught; on a copy of
his layout with a real 1,234-game ledger a run started beside the old
folder, in Downloads, on the Desktop, outside the home folder, with the
only copy a second download named `(1)`, and with OneDrive on another
drive each found it and copied it whole in under half a second, and a
home folder of 6,700 folders, where the look is cut short at its limit,
still found it.

**Checked.** The harness marks a prop and a pair, unmarks and marks them
again, plants a flag and a pair of keys with nothing kept, loads the
page again, loads a later file for the date in which every one of them
has moved and three have turned, and grades the night: the cards, the
panels, the board, the copy, the phone's sheet, the tiles, the list and
the record's line read the bets as marked, and the rows themselves
grade on the later lines. The same file, made without last season,
raises the bar where the morning's did not. The block was run against
eleven copies of the page broken on purpose (the mark not read, not
kept at the reload for a prop or for a pair, not carried for either, the
pair built again, the unmark leaving what was kept for either, the bar
never shown or always shown, the result taken from the row) and each
was caught; the pair marked the old way was added to the scenario
because one of them was not at first. With the backup of 12 Nov the
graded night of 11 Nov read the same on this build as on the published
one, every card, list, sheet and tile, and the bar showed on 5 to 8 and
11 Nov and on no other date.

## Tickets by best chance, and what separates a leg that lands, 12 Nov 2026

The user, the night after the tickets' first night (his nine went 0-9;
the page's own two-leg list 3-3): "What if we go away from the parlay 2
leg and 3 legs for the props based on the last 5 and instead put
together the best two and three guys that a good chance to each hit to
complete the parlay", then "or we can still keep them as we have but add
the new option as well for the props. i guess its still early to go away
from it", and, with the night's six two-leg cards on the screen (the
unders in them 5-1, the overs 1-4), "Find how we were able to get the
one that hit vs the ones that didnt?"

### What separates a leg that lands

Measured on the fourteen nights that still keep the game logs and the
levers, 28 Oct to 11 Nov, merged from the four backups that hold them in
full (the page keeps a night's logs for seven dates): 10,014 graded
picks, each replayed under the current blend as the page reads it,
nothing known after the tip used (lab `props_hits.py`,
`props_halves.py`). Every split below was read in both halves of the
nights, seven and seven, and is quoted where it held in each.

The picks with an edge on the card (BET and LEAN), 1,566 of them:

    every pick with an edge                 851-715   54.3%   says 55.8%   +0.1% a pick
    the unders                              509-380   57.3%                +4.6%
    the overs                               342-335   50.5%                -5.7%
    an over, a spread of 5+ either way      187-210   47.1%   47.0% then 47.3% by half
    an over, a close game                   155-125   55.4%   53.9% then 57.1%
    an under, a spread of 5+ either way     285-194   59.5%   59.0% then 60.3%
    an over, his minutes swing              22-52     29.7%   11-26 in each half
    an over, his minutes steady            305-257    54.3%
    an under, his minutes down              83-49     62.9%   61.1% then 63.5%
    the sheet says 58% or more             212-131    61.8%   60.3% then 63.8%
    a plus-money side the sheet takes       83-58     58.9%   59.0% then 58.5%

The spread is the game's, read from his club's side: five or more
either way is a game the book expects to be decided early, and the
starters' minutes go with it. The existing red chip is the favourite's
over (124-138 here); the dog's over is as poor (63-72). A man's minutes
swing when the spread (sd) of the minutes of his last ten games played
is six or more: a man moving between the bench and the five, or back
from an absence, whose last five flatter the over.

The sheet's chance is honest all the way up. On every pick with a side,
edge or none: picks it gives 50 to 55% land 50.8%, 55 to 58% land
55.0%, 58 to 62% land 58.4%, 62 to 66% land 65.6%, 66 to 72% land 68.1%.
Across every prop the books posted the under won 53.9% (5,400 of
10,014), fifty or more on each of the fourteen nights.

So the night's six cards were the season in small: the legs that landed
were unders and an over in a close game; the four that missed were
overs, three of them on men whose minutes had just jumped. On the
last-five rule's own legs (91 on these nights, 57-34) no split is large
enough to read.

### The rule

A leg, by best chance, is a pick with an edge on its card and at the
app's own line and price which the sheet gives 58% or more at that line
(`PROPS_T3C.chance`); an over in a game with a spread of five or more
is left out (`lop`), and an over on a man whose minutes swing (`swing`,
`propMinSwing`). The last five, the last ten and the levers are not
asked. A ticket is the two or three legs likeliest to land together at
one app, each on its own game, so its price is the plain product of the
legs'; then the most expected value. A man sits in one ticket a date,
six tickets at most. With a leg a game the likeliest ticket never needs
a game's second leg, so the search keeps each game's likeliest leg and
is exact.

Under the BETs the choice gains "tickets, best chance" beside "either
side", "overs", "unders" and "the LEANs one by one"; two legs or three
as before. The card is the tickets' card: the same pips, the same tabs
for the same legs at another app (each leg must pass the best-chance
test there, and an app where one does not says why), Take, Copy.

### Replayed

Lab `props_chance.py`, the same fourteen nights, each leg at each app's
own line and price, six tickets a night at most:

    two legs, by best chance      31 of 71   43.7%   the sheet said 41.3%, the prices asked 37.8%   +11.0 units
        by half                   16 of 38, then 15 of 33
        the first ticket a night   8 of 14;  the first three 21 of 42
    two legs, the last-five rule   8 of 25   32.0%   said 33.8%   +1.6 units
    three legs, by best chance    10 of 55   18.2%   said 25.7%   -12.7 units
    three legs, the last-five rule 2 of 12

The legs in the best-chance pools landed 208-128 one at a time. Asking
no edge of a leg landed more tickets (42 of 84 at two legs, 26 of 78 at
three) at prices that asked as much as the sheet gave them; ranked by
expected value in place of the chance, 30 of 70. The rule keeps the
edge and the chance. Three legs have not paid under it, and the note
above them says so. On the page the lists of 10 and 11 Nov, rebuilt
from the backup, are the replay's own, ticket for ticket and in order
(two of three, then one of six).

### The record

At grading both rules' lists are kept on the rows before any result
lands, two legs and three: the last-five list as before (`listed`, `m`,
`n` on the spec) and the best-chance list by its own rank (`c`), so a
ticket both rules list is kept once and counted on each rule's line.
The record carries "Two-leg tickets by best chance, as listed, to test"
and the three-leg tile beside the last-five tiles, and the card's line
names both. A ticket taken from the best-chance list keeps the rule
that built it (`m: "t3c"`).

Checked: the harness lists the two- and three-leg tickets on a date
where nobody passes the last-five test, with an over on the dog's man
in a lopsided game, an over on swinging minutes, a pick under 58% and
one with no edge all left out and an under in each of those places a
leg; takes one and unmarks it; reads the same two at another app and
the reason at a third; grades the night and reads the kept lists, the
cards and the tiles. The block was run against six copies broken on
purpose (no floor, the lopsided over let in, on the favourite's side
only, the swinging over let in, ranked by value, the list not kept);
two were not caught at first, which is why the scenario has a leg left
alone on its game and puts the lopsided over on the dog.

## A call on every game, 12 Nov 2026

The user, with the 12 Nov backup: "For the gamelines im not sure the
Kalshi is helping or hurting. I noticed the model wont give 'green bet'
and thats not cool. I know the model is not going to be 100% perfect
but it still need to be able to provide a bet on something because an
outcome is going to happen. game goes over or it goes under, team A
covers the spread or Team B covers the + points, or upset likely to
happen and take this team. Something bro"

### Why there was no green

A game line goes green on the card when the sheet's chance beats the
price. The NBA sheet reads the book's own number for the total and the
spread, so its chance sits at the price and nothing clears it; what
went green this season were the two rules built on top, and both have
lost here: the agreement rule 3-10 (-7.3 units; 157-108 over the two
seasons it was measured on) and the sheet's own calls 12-21 (-8.1
units). A night with neither left the board with no call at all.

### Kalshi

It moves no pick: the crowd's price is shown on the card, on the board
chips and beside the simulation, and one watch reads it (the sharp side
against the crowd). So it has neither helped nor hurt a pick. What it
has been worth as a number and as a price, on the 63 graded games that
carry it (4 to 11 Nov), read against the books in the same odds run
(lab `kalshi_check2.py`; the crowd's quote on a row is from the newest
run, so it is not read against the price the row was logged with):

    Brier, the crowd's chance of the home win           0.1609
    Brier, the middle of the books' no-vig chances      0.1619
    the crowd against the books' middle                 0.85 points apart on average; 2 or more on 2 games
    a point or more apart (25 games)                    the crowd further on the favourite all 25; they won 22
    the favourite won                                   49 of 63
    the favourite, Kalshi after the fee against the
    best of the four apps' prices                       cheaper on 20 (by 0.6 points), dearer on 36 (by 1.0), level on 7
    the watch, the sharp side against the crowd         2-5

As a number it is the books' number: the same to within a point on
nearly every game and no better on the score. Where it differs it sits
a little higher on the heavy favourite (the books' two prices carry
more of the margin on the dog), and favourites have won 49 of 63, which
is all that the crowd's side winning 22 of 25 says. As a price it is a
fifth app: the best of the five on about one favourite in three. A
first reading against the price the row was logged with had it cheaper
on 41 of 63 and better on the score by 0.004; that compared a later
quote with an earlier price and is withdrawn.

It stays shown. The chip on a call card for the likelier winner reads
the crowd's price against the price on that card, the best of the four
apps', so "better on Kalshi" there means better than the best app.

### What a forced pick costs

Measured on his 2024-25 lines file (1,231 games read, every book at
one moment, the opener and the last snapshot before tip) and on this
season's 170 graded rows (the first odds run on the row and the
newest), lab `board_value.py`, `sharp_value.py`, `sharp_now2.py`,
`sharp_dir.py`. No model in any of it: what the board alone gives.

    the best number at the four apps on every game           pays the book's margin:
        the total -2.6% a bet at the last snapshot and -4.9% at the opener, the spread -5.9% and
        -4.0%, the favourite's moneyline -5.3% and -6.2%
    a total at one of the four apps a point or more off
    the middle of every book's number, the app's side        105-84   55.6%   +5.0% a bet   (the last snapshot)
        the same at the opener                                78-70
        this season's rows, the first run and the newest      41-35, 18-16
    the same on spreads                                       600-615 on every game; a point or more off 10-8 and 11-9
                                                              last season, 19-20 and 8-14 here: nothing
    the favourite at the best of the four apps' prices
        80% or more by the books' middle                      231-31   -0.3% a bet
        70 to 80%                                             216-81   -5.8%
        60 to 70%                                             230-134  -6.0%
        50 to 60%                                             162-146  -8.2%
    the dog at the best of the four prices                    -1.7% a bet at the last snapshot, +4.0% at the opener,
                                                              -24.2% here (favourites 119-51): nothing steady
    the sharp book's total against the apps' middle,
    as a guide to the side                                    227-234 last season, 46-41 here: nothing
    the sharp book's price shade on an NBA total              30-27 and 34-51 last season, 8-22 here

Two things on the board carry something: a total left a point or more
off the market at one of his apps (better than even at the last
snapshot, even at the opener and even on this season's rows), and a
heavy favourite at the best of four prices close to tip, which was
about a fair price (-0.3% a bet; -3.7% at the opener) and no more.
Everything else is the book's margin, and a pick on every game pays
it. The sharp book's shade is a hockey measure; on NBA totals it has
pointed the wrong way, and its chip came off the NBA card the same day
(the next section).

### The call

`nba.engine.js`, `nbaCallKinds`: every game carries the kinds that
speak to it, in this order, and the board gives it the first one.

    BET     the agreement rule            the simulation and the crew on a side of the total, the sheet not against it
    BET     the sheet's own call          a market the sheet prices below its chance, or one a verdict sits on (the most edge)
    VALUE   the best number on the board  a total at Fanatics, DraftKings, FanDuel or BetMGM a point or more off the
                                          middle of every book's total (four books or more), the side the number favours,
                                          at that app's line and price; of two as far off, the cheaper
    LEAN    the likelier winner           the side the middle of the books' no-vig moneylines makes the favourite
                                          (four books or more, else the carded book's), at the best of the four apps'
                                          prices, with what that price needs and what it costs or pays a bet

A BET kind that has lost money here over ten or more graded calls is
cold (`NBA_CALL_COLD`): it is left out of the order, named under the
card ("Also on this game: ... cold, and left out of the order until its
record turns") and still counted on its own line of the record, so it
comes back by itself when its record is above water. On the rows to 11
Nov both BET kinds are cold. The number and the winner are never cold:
the first is arithmetic on the board and the second is the fallback.

A card shows the kind, the pick with its result once the game is
final, the numbers behind it (the voices, or the sheet's chance and
what the price needs, or the app, the price and the middle, or the
chance by the books' middle, the best price, what it needs and what it
costs a bet, with the crowd's chip), the matchup, what the kind did
when it was measured and its record here. The section sits above the
parlay four and opens the game on a click.

Take marks the call. The rule's and the sheet's go through their own
buttons. The number and the winner are kept on the row beside the
simulation's calls (`row.simTakes`, view `call`) with what the card
showed at the mark: the app, the line, the price and the chance by the
books' middle ("Total UNDER 227 at FanDuel", "Jazz ML at DraftKings"),
so a later odds run that moves the best price to another app moves the
card and not the bet, and the number is graded at the app's line, not
the row's. They list under Taking tonight as calls on the game, ride to
the phone's sheet under that name, are counted apart from the
simulation's in the night's line, and once graded sit on their own
tile of What you took ("Calls on the game taken") and in the list of
every pick as game calls.

### The record

`nbaCallsRecord` replays every kind on every graded game it speaks to,
from the row's last odds run before tip (the odds run skips a game that
has started), each call graded on its own line and side at its own
price, and then the call as the board gives it, one a game. On the NBA
record under the simulation's table. On the 170 graded rows of the 12
Nov backup:

    BET · the agreement rule                    3-10     -7.3u   cold here
    BET · the sheet's own call                  12-21    -8.1u   cold here
    VALUE · the best number on the board        34-30-1  +0.0u
    LEAN · the likelier winner, 80% or more     23-0     +3.2u
    LEAN · the likelier winner, 70 to 80%       36-8     +2.4u
    LEAN · the likelier winner, 60 to 70%       32-18    -1.6u
    LEAN · the likelier winner, near a coin     27-26    -5.7u
    The call as given, one a game               107-62-1 63.3%   +0.1u

Shown, not scored: no chance, band or pick on the sheet moves, and
slate.py is untouched.

Checked: the harness builds five games on a date (a sheet call on a
short dog; a total a point and a half off the middle at FanDuel; a
heavy favourite priced at five books, the sharp book alone two points
off the middle of its total, the crowd's price dearer than the best app
and cheaper than the row's own; a favourite read from the carded book
alone; a game the agreement rule fires on), reads each card, takes the
number and the winner and reads the marks, the Taking cards and the
night's line, grades the night and reads each call graded on its own
line with the record's table, the tile and the list; then ten short
dogs lose, the sheet's own call goes cold, and a new short dog is given
the likelier winner with the cold call named under it, until the ten
are wiped and it is the sheet's call again; and a later odds run moves
the favourite's best price to another app, the card following it and
the mark not. Five checks, run against fifteen copies broken on purpose
(the gap at two points, the worst of the four prices, no cold rule,
graded at the row's line, the rule left out, the number read at any
book, cold without the ten, the mark at the row's price, the chip
against the row's price, the mark at the row's line, a call counted as
the simulation's, the app left off the pick, the night's line, the
Taking card's words, no Take on the number): two of the first seven
were not caught at first, which is why the scenario has the sharp book
alone off the middle and a rule that has lost once and is still given.

## Three loose ends closed, 12 Nov 2026

The report on the calls ended with three things found and not
changed, and the user answered: "Take care of these bro".

### The sharp book's shade comes off the NBA card

Pinnacle's shade is the side the sharp book prices shorter, by three
points of implied chance or more. It was measured on hockey (13 Oct
2026: 372-289-32 on 693 closes), where the sharp book moves its price
before its number, and the chip, the line in tonight's signals and the
sentence in the why were drawn for every sport. On an NBA total the
book moves the number, so the shade is rare and says nothing (lab
`shade_nba.py`, his 2024-25 lines file and this season's rows):

    2024-25, the last snapshot, 3+ points     29-27   at Pinnacle's own number and price   (56 of 1,219 closes)
        at the best of the four apps there    23-17
    2024-25, the opener                       15-26
    this season, the first odds run           8-22    the over 3-10, the under 5-12
    this season, the newest odds run          8-16-1
    2+ points                                 113-111, 54-61, 25-32, 16-21-1
    the page's own record line                8-22

`sharpShadeShown` returns nothing on basketball and the three places
read it; the other sports keep the shade as it was. The record keeps
counting it on the NBA total tile's own line, marked "off the card
here: a hockey measure", so the line says if it ever turns. The sharp
book's line and prices stay on the card: they are the number, not a
call.

### The pick at even money or better, a list of its own

The sheet's blend is four parts book to one part model, so it only
sides against the book's favourite when its own model sits far from
the book (the model alone near 70%, the book at 45%). Replayed under
the blend as it stands on the fourteen nights that keep the logs, 28
Oct to 11 Nov, 1,566 picks with an edge (lab `plus_money.py`,
`plus_money2.py`, `plus_money3.py`, `plus_final.py`, `plus_carded.py`):

    the pick at +100 or longer            83-58    58.9%   says 51.5%   the prices ask 49.2%   +27.5 units
        by half                           59-41, then 24-17
        the unders, the overs             49-34, 34-24
        at +100 itself, longer            45-33, 38-25
        one a man a night                 68-55    +14.9 units
        by night                          eleven of fourteen up, two down, one level
        the nights drawn again 5,000 times   above zero in 99.6%; a bet returns +8.4% to +30.8% in the middle 90%
        walk-forward                      75-53, each night's picks taken only once the nights before were above water
    every other pick with an edge         768-657  53.9%   -25.2 units
        the over at -110 to -101          87-127   40.7%   (the under there 111-92)

It is the sheet's choice and not the price: every plus-money side on
the board went 1,222-1,637 (42.7%) for -7.1% a bet, the ones the sheet
sided against 1,184-1,612. And it is not one side: both land near 59%.
What the picks share is the model's distance from the book (74% alone
against the book's 45% on the strictly plus-money ones).

As the page carded them the picture is narrower, which is why this is
a test and not a rule. From 5 Nov, the blend as it stands, 24-17
(unders 14-8, overs 10-9). To 4 Nov, under the older blends that gave
the model more say and sided with the dog far more readily (281 such
picks in fifteen nights against six a night now), 147-134 with the
unders 101-73 and the overs 46-61. The replay says the current blend's
choices are better than those; a hundred and forty-one picks cannot
say how much.

On the page (`props.engine.js`, `propIsPlus`, `PROPS_PLUS`):

- under the BETs, a choice "even money or better" beside the tickets
  and the LEANs: the BETs as always, then every other pick with an
  edge at +100 or longer, the most edge first, under a line that says
  what was measured; a date with none says so;
- a chip on each such pick, on its card and its panel, "Pays even
  money or better", coloured by its own record like the other tells:
  the BET and LEAN picks at +100 or longer graded since the blend
  changed (`PROPS_BLEND_FROM`), one pool for both sides with each
  side's count in its words, grey under fifty graded picks. A red
  chip here keeps no leg out of a last-five ticket: it is a test of
  its own;
- a tile on the props record, "The pick at even money or better, to
  test", from the same pool, by side, and a part on the short line.

Shown, not scored: no chance, band or ticket moves.

The same replay answered the user's question of the evening, Duncan
Robinson OVER 1.5 assists at -190 with ten of his last ten over and
his club favoured by 10.5 (lab `fav_over.py`, `fav_over2.py`). The
over that has landed in every one of a man's last five landed 105-83
where the book said 52.3%, about what its price asks; the hit rate of
his last ten shows no relation to landing (the overs that hit 70 to
89% of them landed 48.0%). The heavy over, one the book gives 60% or
more, went 25-26 on a man favoured by five or more where the price
said 63.1% (6-8 favoured by ten or more), 27-24 on a dog by five or
more, and 59-36 in a close game, on the price. The red chip and the
best-chance rule's bar on an over in a lopsided game stay as they
are.

### A marks file: three bets of 11 Nov put back as they were marked

The grading of 11 Nov found three of his bets recorded wrong, because
a mark made that night was a flag and a later props run had moved the
cards (the section "A mark keeps the bet"). From v158 a mark keeps the
bet, and a night already graded was left as recorded. The sheet his
phone had saved at 19:35 UTC that evening kept each bet as it was made,
with the detail panels of every leg, so the night can be put right
exactly.

`applyMarks` reads a file of format `callsheet3.marks` through the
same box as a slate or a props file: `props: [{key, name, took}]` and
`pairs: [{ks, names, app, kind, f, chance, at}]`, the shapes a mark
made today writes (`took`, `pairsAt`). It corrects a mark that is on
the page and makes none: a prop not marked Taking, or a pair whose two
legs do not name each other, is left alone; a key the page does not
hold is passed over; an entry it cannot read is refused; what the page
had kept of a pair gives way to the file's ticket, so loading the file
twice changes nothing. It opens the props at the file's date and says
what it did.

`nba-marks-2026-11-11.json`, made from his backup's keys and the
phone's saved panels (lab `make_marks.py`, `phone_panels.py`):

    Caleb Wilson UNDER 6.5 rebounds, -155, 62.2%, LEAN, BetMGM      five rebounds: a WIN     (read OVER 5.5, a loss)
    Jakob Poeltl UNDER 8.5 rebounds, -140, 63.7%, BET, BetMGM       nine: a loss either way  (read UNDER 7.5 at -110)
    De'Aaron Fox OVER 0.5 threes + UNDER 6.5 assists, BetMGM,
        -210 and -200, +121, 50.8%                                  nine assists: a LOSS     (read with the over at 5.5, a win)
    Al Horford UNDER 1.5 threes + Marcus Smart OVER 0.5 threes,
        DraftKings, -224 and -232, +107, 48.9%                      none and two: a WIN      (read with both legs turned, a loss)
    Ajay Mitchell UNDER 1.5 + Shai Gilgeous-Alexander UNDER 2.5
        threes, BetMGM, -220 and -200, +118, 44.5%                  Mitchell did not play: no result, as before

Loaded on a copy of his 12 Nov backup (lab `marks_probe.js`): the
night reads 2-14 for -12.3 units where it read 1-15 for -13.3, the
props he took 79-66 where 78-67, the pairs 15-10 for +11.00 where
+11.58, and a second load changes nothing.

Checked: nine harness checks in three blocks. The shade: a basketball
game whose sharp book prices the over 6.8 points shorter carries the
sharp line's chip and no shade chip, signal or sentence; the same
prices on a baseball game carry all three; a graded NBA game counts
on the record's line with its note. The even-money list: two BETs,
one at plus money, an under at +105, an over at +100, a lean at -110
and a plus-money side with no edge; the list, the divider, the chip
grey and then green after a night of 52 such picks, a night under the
older blend left out of the pool, the tile, a date with none. The
marks file: a flagged prop and a keyed pair read at the moved rows,
then as marked after the file, with an unmarked prop, an unmarked
pair, a key not held and two unreadable entries left as the message
says, and a second load. Run against twenty-nine copies broken on
purpose (seven, twelve and ten); one was not caught at first, a
plus-money side with no edge given the chip, which is why the check
opens three panels.

## The night of 12 Nov, and minutes on the way back, 13 Nov 2026

The 13 Nov backup, saved 15:21 UTC with the night graded (four games,
394 props) and the marks file of 11 Nov loaded (five bets put back;
that night reads 2-14).

### The night

His fifteen bets went 6-9 for -5.49 units: the four moneylines 4-0
(+1.38), seven props 1-6, four same-game pairs 1-3. Every one reads on
the page as the sheet his phone saved at 22:51 UTC had it, the first
full night of "a mark keeps the bet": ten of the eleven props and
pairs had their cards moved by a later run and each is graded as it
was marked (Duncan Robinson OVER 1.5 assists at -190, one assist in 41
minutes of an overtime game, a loss, where the row now reads UNDER 2.5
and a win).

Four of the seven props were BETs of the day's first props run that
the second run took down to no edge or a bare lean (Coby White's
points projected 8.85, then 12.78; Cade Cunningham's points, rebounds
and assists 31.56, then 36.23): the shape of a run made without last
season's ledger, which the day's later run had. They went 0-4, and the
Taking cards had said the card had moved to no edge.

The sheet's own night: no BET at the last run; the LEAN band 35-18 for
+11.4 units by cards and 12-11 one a man (five men 22-0 across their
markets), the overs 30-12 and the unders 5-6. A call on every game
4-0, two of them totals a point off the market by the last odds run
(the call as given 111-62-1, +2.9 units). The best-chance tickets as
kept 1-1 at two legs (+0.32) and 0-1 at three; the last-five tickets
0-2 and 0-1; the pick at even money or better 2-1 (26-18 from 5 Nov).

### Minutes on the way back

Seven BETs on 13 Nov sat on two men, five of them unders on Ivica
Zubac, projected 16.9 points, rebounds and assists against the books'
25.5. The run reads a man's minutes off the mean of his last five
games, and his were 7, 19, 19, 28, 31: 20.8 a game, 22.3 with a
team-mate out, where he had just played 28 and 31. On 11 Nov the same
read (21.2 minutes projected, 31 played) lost six unders on him.

Measured on the fourteen nights that keep the logs, 29 Oct to 12 Nov,
one row a man a night with five games behind him (1,208 men-nights;
lab `ramp.py`). The profile: a short game in his last five (under half
the median of the five) and his last two games 3 minutes or more a
game above the five.

    what he played less what the sheet projected
        every man                                    -1.02 minutes   (1,208)
        his last two 6+ above his five               +1.57           (23; starters +3.61 on 16)
        his last two 3+ below his five               -2.1            (152)
        the profile                                  +4.84           (17; se 1.15; 4+ over on ten, never 4+ under)
    every prop on a man of the profile               the over landed 57.9% where the book said 48.7%   (107 props)
    the sheet's under on him, BET or LEAN            14-32   30.4%   says 57.8%   -21.3 units   (the BET band 1-4)
        by man and night                             four up, nine down of thirteen
    the sheet's over on him                          none carded

A rise alone is not the signal: the sheet's unders on every man whose
last two ran 3 or more above his five went 160-148, and its BET-band
unders among them 25-14. It is the short game inside the five that
pulls the mean under his real minutes. The other direction is worth a
look of its own: where his last two ran 3 or more below his five the
over landed 41.4% against the book's 49.7% (1,042 props) and the
sheet's unders went 118-76.

On the page (`props.engine.js`, `propRamp`, `propRampUnder`,
`PROPS_RAMP`), shown, not scored:

- the sheet's under on such a man carries a caution in red on its
  card and its panel, with his five, what they average and what his
  last two ran;
- the BETs' note above the cards says how many of the date's BETs are
  such unders and on whom;
- such an under makes no leg of a ticket, by the best-chance rule or
  the last-five rule (on 13 Nov both best-chance two-leg tickets
  carried one: Zubac's rebounds and Jarrett Allen's rebounds and
  assists);
- the record has a tile, "The under on a man whose minutes are on the
  way back", counted from the nights whose logs the page holds (0-8 on
  the 13 Nov backup: Zubac's six and Poeltl's two of 11 Nov), and a row
  keeps the mark (`rmp`) when its log is trimmed.

The chance on the card is slate.py's and is not changed: the cure is
in the run's minutes (the median of the five, or the five without the
short game), which wants its own measurement on the minutes of every
man before it is scored.

Checked: three harness checks on a date of nine men (his two unders,
an over on a man with the same five, an under on steady minutes, one
whose short game is his last, one whose minutes rose with no short
game, one with four games, one short against the median and not the
mean): the cards, the panel and the BETs' note; the tickets by both
rules; the record's tile, and the mark kept through a trim by seven
later dates. Run against fourteen copies broken on purpose; one was
not caught at first, the short game read against the mean, which is
why the ninth man is there.

## The minutes after a short game, measured on four seasons, 13 Nov 2026

The page's caution said the read was low and left the chance alone,
"the cure is in the run's minutes". The user, the same evening: "Do
it".

### What was measured on

The props run projects a man's minutes as the mean of his last five
games played this season. Every game a man played with five behind him
that season, in four seasons of box scores: his own 2024-25 ledger
(1,234 games) and 2023-24, 2025-26 and 2026-27 to 12 Nov built here
with the ledger run from ESPN's open pages (1,232, 1,235 and 174
games; no odds call, nothing spent). 72,645 such games, 57,141 of them
by a rotation man (the median of his five 15 minutes or more). For each
one, what he played against what each way of reading the five would
have said (lab `minutes_rule.py` to `minutes_rule6.py`, `minrules.py`).
A short game is one under half the median of the five. Everything
below is read from history alone: nothing about that night's lineup.

    where the five stand                              games    he played less the mean of five   the mean miss
    every rotation game                              57,141    -0.29                             4.89
    a short game, one of the first three, his last
    two not short                                     3,889    +2.21                             6.29
        a starter in all five                           693    +4.39  (3.49, 4.94, 4.60 by season)  6.32
        his last two 3+ above the five (the caution)  2,448    +3.01  (2.58, 3.32, 3.01, 4.42)   6.53
    a short game his second last                      1,198    +0.32                             6.02
        a starter in all five                           247    +2.18                             5.00
    a short game his last                             1,668    -2.88                             7.21
    no short game, his last two 3+ above the five     7,248    +0.68                             4.99
    no short game, his last two 3+ below              6,985    -1.53                             5.11

The caution's profile is real on four seasons: three minutes low, a
starter four and a half. And a short game that was his LAST points the
other way: he plays less.

### The rule

How much of an old short game to keep was fitted cell by cell (read =
the other four + k × (the five - the other four); k 1 is as it was, 0
leaves it out):

    a starter in all five                     k 0.04    left out: +4.39 -> -0.15, the miss 6.32 -> 4.55
        whatever his last two did             +0.02, -0.86, +0.81 (3+ above, 0 to 3 above, below the five)
        the short game the oldest, second,
        third of the five                     +0.77, -0.33, -0.87 left out
        two short games among the first three +9.95 -> -0.42 (37 games)
    a starter in all five, the short game
    his second last, the last a full game     half way: +2.18 -> +0.33, the miss 5.00 -> 4.63 (left out: -1.99)
    another man, his last two 3+ above        k 0.38 to 0.49    half a game: +2.56 -> +0.87, the miss 6.50 -> 6.14
                                              (2.36, 2.74, 2.47 -> 0.69, 1.03, 0.76 by season; left out: 1.5 over)
    another man, his last two under 3 above   k 0.65 to 1.4     as it was: +0.9 and -0.9; left out it reads 2.0 and 3.7 over

A starter's short game is an accident (hurt, thrown out, a blowout sat
out) and says nothing of tonight. Another man's is partly his role, and
only counts for less when he has plainly climbed since.

`slate.py`, `props_short_game` (`PROPS_SHORT_SHARE` 0.5,
`PROPS_SHORT_RISE` 3.0, `PROPS_SHORT_HALF` 0.5), read by
`props_minutes`:

- a man who started all five: a short game among the first three, with
  neither of his last two short, is left out (`out`); a short game his
  second last with a full game after it counts as half a game (`half2`);
- any other man: a short game among the first three counts as half a
  game when his last two run 3 or more above the mean of the five
  (`half`);
- a short game that was his last, and anything under five games: as it
  was.

On the four seasons the rule moves 2,915 of the 57,141 rotation games
(one in twenty): the read 2.96 under what he played before and 0.58
under after, the miss on them down 0.70 (0.60 to 0.79 with the men
drawn again 1,000 times), closer on 1,813 and further on 1,099; on a
deep-bench man (the median under 15) it helps too (+3.72 -> +2.55).
Over every rotation game the miss falls 0.036, below zero in every one
of 1,000 draws of the men.

The why line names the game, how it was read and what the five say
untouched ("30.0 minutes projected: his last 5 games without the
7-minute one (season 25.4), 5 of them starts; the mean of the five says
25.4; he started all five and a game cut short three or more back says
nothing of tonight: ... (693 games), scored"), and the row carries
`mshort` {how, min, mean, read}. The minutes lever on the card ("his
last 5 against the season") reads the new minutes.

### Measured the same day and left off

- **His games in tonight's role.** The largest miss in the minutes is a
  changed role: a man who starts tonight having started none of his
  last five played 9.4 minutes more than the mean of five said (1,697
  games), one of five 6.5 more, a starter sent to the bench 2 to 6.5
  fewer. Read from his last five games in the role he had THAT NIGHT
  the miss on the 15,913 changed-role games fell from 6.37 to 5.12, on
  every season. But that reads who really started. The run knows
  RotoWire's expected five, and on the sixteen graded nights it was
  right on 93.9% of 1,536 men-nights and on 211 of the 272 where the
  flag's role was not the role of all his last five (77.6%; of the 93
  wrong, 50 started who were not in the expected five and 42 were in it
  and did not; no spelling fault among them). Read from the flag the
  miss on those 272 was no better (4.90, then 5.00), even where the
  flag and his last game agreed (4.48 -> 5.04 for a starter). A read to
  come back to with confirmed lineups, not with expected ones.
- **The first game back.** From three or more of his club's games
  missed he played 0.86 of the read (1,079 games; 0.90 after three
  missed down to 0.76 after thirteen; 0.85, 0.89 and 0.84 by season).
  Five such men-nights in 1,536 on the props: too few to score.
- **A short last game off the bench.** He played 3.4 fewer than the
  five say (1,254 games). Seven men-nights with a short last game of
  any kind on the props.
- **The last ten games weighted to the recent** (0.75 a game back):
  the miss over every game 4.89 -> 4.76, the best single read. It would
  move every projection and the levers measured on top of the mean of
  five, and has not been through the props: on record.
- **The median of the five** misses more than the mean (4.99).

### The graded nights replayed

Sixteen nights, 27 Oct to 12 Nov, 10,629 graded rows from eleven
backups joined to the box scores as they stood before each night (the
ledger agreed with what the run had read on all but 15 of 1,747
men-nights). Each row re-read with slate.py's own functions under
today's blend, the projection scaled by the new minutes over the old
(lab `minutes_replay_build.py`, `minutes_replay_picks.py`); replayed
as it is, the chance matched the cards of 5 to 12 Nov to 0.0001.

    the rule moves                        28 men-nights, 189 rows, on 10 nights
    the sheet's minutes on them           he played 3.73 more as it was, 1.25 more under the rule; the miss 5.76 -> 4.85
    the over on the moved rows            landed 51.9%; the sheet said 46.9%, the rule 48.4%, the book 49.1%
    picks on the moved rows, as it was    19-29 (unders 19-28), the BET band 5-6
        under the rule                    12-25 (unders 9-16, overs 3-9), the BET band 4-2
    every pick with an edge               887-733 +13.9u as it was, 880-729 +12.1u under the rule
    the BET band                          99-76 +6.3u as it was, 98-72 +9.7u under the rule

Twenty-eight men-nights cannot say whether the picks are better (22
lean unders drop out that had gone 10-12; 11 slim lean overs come in
and went 3-8, seven of them on one man); they say the minutes are
closer and the chance nearer the book's and the result. The four
seasons carry the decision.

On 13 Nov's sheet, re-read the same way without a run: four men move
(Ivica Zubac 20.8 -> 24.2, Jarrett Allen 22.0 -> 25.8, Jalen Smith
24.4 -> 28.8, Isaiah Collier 13.6 -> 14.8). Zubac's five BET unders
become leans (55.0% to 60.9%), Allen's lean under loses its edge, Smith
gains three leans on the over by under a point.

### The page

`props.engine.js`: a row with `mshort` is no longer a row the caution
warns of (`propRamp` returns nothing), so the red line, the BETs'
note's sentence and the ticket guard stand down on it and stay on a row
of the same shape from the old run. `propShortLine` says on the card
and the panel what was set aside, how, the read and what the five say
untouched. The record has a tile, "A short game set aside in his
minutes (scored from 13 Nov 2026)", the BET and LEAN picks on such
rows by side, and a part on the short line; the mark stays on a
trimmed row.

Checked: slate.py's selftest 288 (three new: the shapes, the rise at
2.98 and 3.04 minutes, the why line and the mark through
`props_project`); `props_minutes` against the lab's rule on 83,158
reads over the four seasons, none different (lab `xcheck_minutes.py`).
The page: three harness checks on a date of seven men (left out, half a
game, half a game two back, two games left out, the same five from the
old run, a man with no pick, a plain man): the cards, the panels and
the note; the best-chance ticket and the rows; the two tiles and the
marks through a trim by seven later dates. Run against sixteen copies
broken on purpose, all caught.

## The levers' audit, and the levers corrected, 13 Nov 2026

The user, the same evening as the short game: "Please make sure the
levers are accurate", and of the role read left off that afternoon,
"Do it, explore the confirmed lineups".

### What was measured on

Every game a rotation man played with five behind him that season, in
2024-25, 2025-26 and 2026-27 to 12 Nov, each with the season before it
as the run's prior: 39,523 games (the minutes also on 2023-24). For
each, what the run would have had before the tip, through slate.py's
own functions: his rate with the prior, his minutes read, who of his
club's regulars sat and how new that was, the pace and defence factors,
the expected margin; and what he then did (lab `audit_build.py`,
`audit_levers.py`, `audit_levers2.py`, `audit_dvp.py`,
`dvp_byseason.py`, `audit_outrate.py`, `audit_drift.py`,
`shape_checks.py`, `shape_minutes.py`, `fit_final.py`, `fit_role.py`,
`role_few.py`). Then the corrected code end to end: both versions of
`props_project` itself run over the same 39,523 games (lab
`audit_e2e.py`), and over the sixteen graded nights of props with the
row's own line, prices and report (lab `replay_levers.py`).

Who is out is read off who played, not off the box scores' inactive
lists (they name about a third of the regulars who sat). A regular is a
man on 24 minutes a game whose last game was for the club and inside
its last fifteen.

### Lever by lever

    lever                        as the run stood                 what the seasons say                           now
    regulars out, the minutes    +1.42 a 30 mpg out TONIGHT       the level carries +0.17 once the CHANGE from   the change, by his starts
                                                                  his five is read; newly out +1.9 a 30 mpg     and his own minutes
                                                                  (t 43), back -1.8 (t -39)
    regulars out, the rate       +0.56 points, +0.09 assists      the slope is right, the centre is not: the     the level over the league's
                                 per 36 a 30 mpg, on every man    average man was lifted 0.6 per 36; and the     of the day; points 3.5% of
                                                                  points lift is a share of his own rate         his rate, assists 0.11
    pace                         in full                          0.62 of it beside the defence's table          0.65
    defence v position           (n x this + 20 x last)/(n+20)    right as built: 0.57 to 0.83 of the blend      as it was; a combo by its
                                 at 0.75                          shows early, 1.0 late; no fitted shape beats   parts; no raw young table
                                                                  it on a left-out season
    last season's prior          a quarter of last season's       the weight is right (0.38 to 0.48 fitted,      the prior at this season's
                                 minutes, its level as it was     0.42 run); this season runs 0.92 of last       level (the drift)
                                                                  season's points rates
    the game script              -0.187 a point over 11.8         -0.183 (t -6) on the books' spreads            as it was
    their centre out             +0.30 rebounds per 36            +0.25 (t 4) for a forward or centre            as it was
    one sigma                    K 1.85 points ...                0.95 to 1.00 of the run's sigma for men who    as it was
                                                                  started all five
    the median's shift           0.08 sigma points ...            the median is beaten 50 to 51% (threes 54%)    as it was

**The minutes.** The old lever's slope was measured against a man's
season mean; on top of his last five it counts an absence twice
whenever the man was already out through those five. Left-out-season
miss in minutes: no lever 4.955, the old lever 5.111 (2.3 minutes over
where 30 mpg were out, 2.9 over where regulars were back), one pair of
constants 4.785, by his starts in five 4.752, by his starts and
straight in his own minutes 4.714. The more he already plays the less
he gains when others sit and the more he gives up when they return
(`PROPS_OUT_CHANGE`, minutes a 30 mpg newly out and off a 30 mpg back,
each at a read of 26 minutes and per ten minutes more):

    started all five    +0.99 -1.29    0.84 +1.59      a 36-minute starter gains nothing and gives up 2.43
    some of five        +1.68 -1.63    2.59 +1.21
    none of five        +1.04 -2.37    2.48 +0.65      a 16-minute bench man gains 3.41 and gives up 1.83

A man with one to four games behind him (2,936 games) is helped too:
4.70 to 4.59.

**Who plays.** On the sixteen graded nights: a man listed Out sat 131
times in 135; a regular listed day-to-day or questionable played 48 in
91, the same whether he had played his club's last game or not (0.55
in, 0.45 out); a regular the report did not name played 1,099 in 1,112
when he had played his club's last game, 27 in 31 after missing it, 8
in 12 after missing two or three, none in 3 after four or more
(`PROPS_UNLISTED_PLAYS`: 1.0, 0.9, 0.65, then taken as still out).

**The rate.** By quarter of his own points rate the lift is 3.45, 3.53,
3.65 and 3.28% a 30 mpg: a share, 3.5% (t 18; left-out-season miss
5.8466 against 5.8505 flat and 5.8716 with none). Assists run flat by
quarter, 0.11 per 36 (t 10). Rebounds and threes null. Centred on the
league's level the miss is level across how many are out (+0.07,
-0.07, +0.07, +0.28 per 36).

**Pace.** Alone the pace factor shows at 1.25: a fast opponent is also
a defence that allows more a minute, so the defence's table already
holds part of it. Beside the table 0.62 of it shows on points, 0.61
rebounds, 0.62 assists, 0.64 threes.

**The defence.** The afternoon's note said the lever "leans too hard on
last season's early". That reading came from the graded nights and does
not stand: 7,784 of their 10,715 rows were carded on nights the run had
no last season's ledger (29 Oct to 8 Nov and 11 Nov), where
`props_dvp_blend` passed this season's table RAW (x0.342 on four
games; the push's sigma 9 to 13% of the projection against 4.5% on a
night with the ledger), and none of that showed up in what the men did.
With the ledger in place the blend shows this season as in the others
(0.71 of its points lean in a defence's first twelve games; 0.71 and
0.25 the two seasons before). Corrected: a young table with no last
season behind it is pulled to the league's 1.00 by the same twenty
games. And a combination reads each part off its own table by his own
split of the stat (0.84 to 0.90 of the lean shows, against 0.66 to 0.81
off the points lean alone; the miss a hair lower on all four).

**The prior's level.** The men with both seasons are scoring 0.92 of
what last season's rates make of their minutes (0.98 to 1.04 in the two
seasons before). The early-season bias on points, as it was and with
the prior scaled: -0.23 to -0.19, +0.09 to -0.11, -0.93 to -0.24: the
three seasons agree once it is in (`props_prior_drift`, from 10,000
minutes of such men, held inside 0.85 to 1.15).

### The role, when the five is confirmed

With the real starters, his games in tonight's role read a new role far
better than his last five (11,314 games where the role was not that of
all his last five: the miss 6.26 from his last five, 5.50 with the
corrected lever on who is out, 5.03 from his role games, 4.86 with the
lever fitted to that read). Where the role is the one he has had all
along the two reads are one; and under five games the pull to the flat
number only added a bias (+0.8 to +1.5 minutes on a starter), so the
role read is for a NEW role only. It is used when RotoWire's five is
CONFIRMED: an expected five named the role wrongly on 61 of the 272
role changes of the graded nights, and a wrong role costs ten minutes.
Lineups confirm about half an hour before each tip, so a morning run
reads none; a run made then does (each props run spends credits).

### End to end, three seasons

Both versions of the code over the 39,523 games, who sat known:

                                     as the run stood    corrected    corrected, the real role
    minutes: he played less it       -1.96               -0.12        -0.17
    minutes: the mean miss           5.11                4.74         4.55
    points: bias / rms               -9.1% / 6.69        +1.2% / 6.58   +1.0% / 6.53
    rebounds                         -7.6% / 2.67        -1.1% / 2.61
    assists                          -7.3% / 2.02        +1.8% / 2.01
    threes                           -6.4% / 1.51        -0.4% / 1.51
    points + rebounds + assists      -8.5% / 8.52        +0.7% / 8.18
    he beat the median (points)      42.5%               51.3%
    (rebounds, assists, the combos)  41 to 46%           50 to 51%

Every season and every month the same way (points by season: -8.7 to
+1.8%, -9.4 to +0.7%, -10.3 to -1.5%). The run's projections were 7 to
9% high and its "median" was beaten four times in ten: it called the
over about eight points too often.

### The sixteen graded nights, replayed

10,715 graded rows, each projected again by the code as it stood and as
corrected, both with the ledgers in place (on 12 Nov, a night the run
had them, the replay matched the card within 0.01 on 357 rows of 362).

                                     as carded     as it stood, ledgers in    corrected
    minutes, bias / miss             -0.93 / 4.35  -0.91 / 4.33               +0.01 / 4.21
    the projection, bias / rms       -5.3% / 5.92  -6.3% / 5.76               +1.2% / 5.62
    the model alone on the over      49.4%         50.6%                      45.5%   (it landed 46.4%)
    Brier, the blend (book 0.2479)                 0.2481                     0.2475
    the model's earned share                       0.04                       0.21    (the blend gives it 0.20)
    every pick with an edge                        465-383 (54.8%) -8.6u      523-402 (56.5%) +17.0u
    the leans                                      433-370 -19.9u             493-373 +24.7u
    the BET band                                   32-13 +11.3u               30-29 -7.7u

The corrected blend's chance matched what happened at every level
(said 51.0, 52.9, 54.9, 56.9, 59.6, 65.1; won 50.7, 52.6, 55.9, 57.4,
57.8, 63.9). The BET band is the model's furthest disagreements with
the book: 59 picks on 40 man-nights (22 winning nights to 18) against
45 on 30 (20 to 10), fifty of the 59 in the season's first week. Too
few to tell apart; the record tile below keeps the count from here.

### On record, not built

- **The season's ramp.** Corrected, points run -3.3% in October, level
  November to January, +1.7% February, +3.1% March, +6.7% April; the
  assists drift climbs from 0.93 to above 1.0 through every season. A
  lever on the league's recent level against its season to date, to
  measure before February.
- **The first fortnight.** Where regulars are still named by last
  season's minutes the lever's "back" ran 0.8 minutes heavy (228
  man-nights of the replay; 130 thin-history starters of three
  seasons). To measure before next October.
- **Sigma off the bench.** For men who started none of their five the
  miss runs 0.81 to 0.93 of the run's sigma (threes 1.00): the sigma
  is wide there, the chance read toward 50%. Few of them carry a line.

### The code

`slate.py`: `props_club_dates`, `props_club_night`, `props_out_level`,
`props_out_change`, `props_out_change_minutes`, `props_unlisted_plays`,
`props_maybe_plays`, `props_minutes_role`, `props_prior_drift`,
`props_dvp_lean`; `props_rate(..., drift)`; `props_dvp_blend` (the
young table); every log entry carries its club (`tm`). A row carries
`lv` 2, `chg` {new, back, dmin, lvl, lg, drate36}, `mrole` and `drift`;
the game row the regulars listed short of Out and each club's level.
The part "Regulars out" is "Who is out". With no injury report read,
who is out is not read at all.

The page: the row keeps `lv`, `chg` and `mrole`; `propRoleLine` says on
the card and the panel how the minutes were read by the role; the
record has a tile, "Picks under the levers as corrected (from 13 Nov
2026)", by band and side with the sixteen replayed nights beside it.

Checked: slate.py's selftest 294 (six new: the club's night, the change
and the unlisted man, the corrected projection by its own arithmetic on
four markets, the role read, a combo by its parts, the drift). The
page: three harness checks on a date of six men, run against 23 copies
broken on purpose, all caught; the Example reads through the corrected
levers (Embiid newly out, a regular back, Hart day-to-day) and five of
its checks were re-set by hand; 1,339 checks in all. And the whole
props run as the bat file starts it, the odds calls stubbed out, on the
day's real report, lineups and rosters: 144 made-up props on three
games written, every projected row marked, and the page read the file.

## The second pass on the levers, 13 Nov 2026

The user, the same evening as the levers' audit: "Perfect. Make sure
those levers are as perfect as they can be". What the first pass had
left on record was measured, built where it held, and three things
turned up on the way that mattered more than the list.

### What was measured on

Every game a rotation man played with a game or more behind him in
2023-24, 2024-25, 2025-26 and 2026-27 to 12 Nov: 63,083 games, 57,908
of them with five behind him (lab `audit3_build.py`, the `m2_*.py` and
`m3_*.py` scripts). Each piece was fitted on three seasons and read on
the fourth. Then both files end to end through `props_project` itself,
the one sent with v164 and this one, over the same games (lab
`e2e2.py`, `e2e2_read.py`), the chance at half-point lines (lab
`calib.py`, `calib2.py`, `calib3.py`) and the sixteen graded nights
(lab `replay2.py`, `replay_share.py`).

### Found on the way

**The All-Star games were in the ledgers.** ESPN's scoreboard lists
them as regular-season finals (West @ East in 2024, three games of four
made-up teams in 2025, four of three in 2026) and `slate.py nba-ledger`
took them. An All-Star's last games after the break then read as 8 to
28 minutes for a club that is not his: two 9-minute games take a
35-minute man's read to 23, and every regular of his own club counts as
back from a game missed. `nba_club_game` keeps a game between two of
the thirty clubs; the builder skips the rest, `load_nba_ledger` reads
them out of a ledger that holds them (the file is left as it is), and
the logs and the defence's table skip them too. Everything below is on
the ledgers without them; the first pass's constants were not.

**A man traded inside the games read.** The lever on who is out counted
each of his new club's regulars as having missed his games for the old
one: on the 1,176 games inside ten of a trade it took 43 minutes a game
of "returns" and docked him 2.5 minutes (the miss 5.50). The shares are
read over his games for THIS club alone now (4.97). His first game for
a new club (118 games: 0.88 of the read, 1.11 where he started and 0.78
off the bench) is said on the prop and not scored.

**With the levers corrected the sigma was too wide.** See the chance,
below.

### The minutes, step by step

The mean miss with a season left out, 57,908 games:

    the mean of his last five, the short game set aside, the lever (the first pass)     4.690
    his last TEN, each game back three quarters of the one after it                     4.595
    the lever's shares over his games for this club, its constants on clean ledgers     4.575
    his first games back, the game script, the top of the minutes                       4.542
    his season's minutes                                                                4.520

**The read.** Ten games at 0.75 (0.70: 4.601, 0.80: 4.599, twelve at
0.80 the same). It runs on about four games' worth, which is what the
two pieces below answer.

**The short game.** Kept in part it counts three tenths of a game where
it counted half: at half a starter's second-last short game left +0.8
minutes and another man's old one +0.5; at three tenths +0.1 and +0.2.
A starter's short LAST game is a class of its own (302 games): with it
in full he played 2.5 minutes more than the read, at three tenths 0.4
less.

**Who is out** (`PROPS_OUT_CHANGE`, minutes a 30 mpg newly out and off
a 30 mpg back, each at a read of 26 minutes and per ten more):

    started all five    +1.18 -1.53    0.66 +0.76      a 36-minute starter gains nothing and gives up 1.42 (2.43 in the first pass)
    some of five        +2.11 -1.62    2.79 -0.10
    none of five        +1.52 -2.22    2.49 -0.06      a 16-minute bench man gains 3.74 and gives up 2.55

The All-Star games had tilted the first line: after the break a star's
read sat low and his club's regulars all read as back.

**His first games back** (`PROPS_BACK_GAMES`). After his own games
missed he plays less than the read: by his club's games since his last
for it (1, 2, 3 to 5, 6 to 10, 11 to 20, more), 0.98, 0.96, 0.93, 0.85,
0.81, 0.74 of it for a man who started all of his last five and 0.94,
0.89, 0.89, 0.89, 0.80, 0.70 for another (4,328 games: he played 1.6
minutes less than the read, the miss 5.32; with the factors level,
5.11). On the role read 0.94 after one and 0.90 after more (1,420
games, 5.28 to 5.14; a column by tonight's role or by his last five did
no better).

**His season's minutes** (`PROPS_SEASON_PULL`). What is left follows
the gap between his season's mean and the read: a read 1 to 3 minutes
under his season and he played 0.7 more, 3 to 6 under 1.1 more, 6 and
more 1.4; a read over his season and he played 0.6 less whatever the
gap. The read takes back half the gap for a man who started all of his
last five, 0.11 some, 0.21 none (0.49 to 0.51, 0.08 to 0.14, 0.20 to
0.22 by the season left out), the gap held to 2 down and 6 up. Not on
the role read; not where an old short game is set aside (the season's
mean holds that game).

**The top of the minutes** (`PROPS_TOP_AT` 36, `PROPS_TOP_SHARE` 0.5).
A man projected past 36 played 1.4 minutes less (2,722 games, every
season: 36 to 37 -1.2, 37 to 38 -1.3, 38 and up -2.2) and did less with
it (1,542 games with a season behind the rate: points -2.4%, rebounds
-5.9%, the three together -2.8%; 37 and up -4.0% and -3.7% in both full
seasons). Every minute over 36 is read at half: points -0.8%, the three
together -1.2%, the median beaten 50.5% and 50.3% where it was 49.0%
and 47.7%. A plain hinge from 34.5 fixed the minutes and put the stat
2 points over its median: under 36 the stat was level already.

**The five confirmed.** His games in tonight's role: his last ten in
the role weighted as the read is, the flat number (27.5 a starter, 20.5
a bench man) standing as the game before his first while he has fewer
than ten, a starter's short role game set aside (451 games: +2.1 with
it in, +0.5 so). With its own lever (`PROPS_OUT_CHANGE_ROLE`: a starter
1.07 -1.77, 0.80 +1.48; a bench man 0.55 -2.00, 1.45 +0.55) the miss on
a new role is 4.79 where his games of any kind miss by 5.29 (15,671
games). And a bench man confirmed on the bench (`PROPS_BENCH_STAYS`):
the lever reads a man who started none of his five as he is on the
average night, and on one night in ten he starts (10.5%, then 4.8
minutes over the read); with the five confirmed without him he played
0.96 of the projection (14,290 games; -0.83, -0.73, -0.78, -0.98 by
season).

### The rate

**Home and road** (`PROPS_HOME_RATE`). The league's own gap, over and
above his rate: points 0.7% (t 3.1; +0.7, +0.6, +1.2 by season),
assists 1.1% (t 4.0), threes 1.6% (t 4.2), rebounds 0.35% (t 1.5, left
off); his minutes do not move. A combination by his own split. His OWN
split stays shown and unscored.

Measured and left: the league's recent level against its season to
date (slope 1 on a 1% gap: nothing to gain); the opponent's absences
(points +1.1% a 30 mpg, t 6.1, all of it from March on: on record for
the All-Star break); the men-out centre, pace and the defence's shares
on the corrected rate (level).

### The chance

At half-point lines set 0, 0.3 and 0.6 sigmas either side of the
model's own median (the books' lines sat inside 0.4 of it on the graded
nights), 39,410 games with a season behind the rate, a probit of the
outcome on what the model said:

- **The sigma** was 6 to 16% too wide on every market in each season
  (points 10%, rebounds 11, assists 10, threes 6, the combinations 9 to
  16), most off the bench: k was sized on 2025-26 with the projection
  as it then stood. `PROPS_ROLE_SD` and `PROPS_USAGE_SD` hold what the
  lines say on the plain k x sqrt(projection), by role and usage (0.83
  to 1.02); fitted on one full season and read on the other, the
  Brier score and the log loss are better on all eight markets both
  ways. A thin history widens it by 1.04 under 360 minutes and by
  nothing over them (`PROPS_THIN_SD`).
- **The median's shift**: assists 0.14 to 0.10 and threes 0.23 to 0.14
  (the over had landed 51.5% and 53.6% at the line nearest the median,
  every season and both halves of the season). The others stand.
- **The role's lean** (`PROPS_MEDIAN_LEAN`, 0.04 sigmas on six markets,
  none on rebounds and threes): at the model's median the over landed
  more than said for a man who started all of his last five and less
  for another, October to January in each of three seasons (points
  +0.07, +0.06, +0.02 against -0.02, -0.06, -0.07). A bench man starts
  one night in ten: a long upper tail that lifts his mean over his
  median. Not read where the bench man's minutes are already taken
  down.

With all of it in, every season: b 0.98 to 1.01 on every market, said
against landed level in every band (points 39/40, 44/45, 50/51, 56/57,
61/61). What is left is the season's ramp: the over lands 0.01 of a
sigma more than said from October to January and 0.06 to 0.09 more from
February.

### End to end, four seasons

The file sent with v164 and this one, 57,879 games with five behind
him, who sat known:

                                         v164              now               now, the real role
    minutes: he played less it           -0.10             -0.01             +0.10
    minutes: the mean miss / rms         4.694 / 6.10      4.518 / 5.88      4.377 / 5.69   (v164, the real role: 4.523)
    by season, the mean miss             4.78 4.69 4.64 4.36   4.60 4.51 4.48 4.24
    after his own games missed (4,318)   -0.9 to -5.4      -0.0 to -0.3
    points: rms (three seasons)          6.487             6.458
    rebounds / assists / threes          2.588 1.991 1.509   2.571 1.986 1.507
    points + rebounds + assists          8.032             7.947
    the miss in his own sigmas           0.89 to 0.99      1.00 to 1.05
    over the median, threes / assists    53.6% / 51.4%     48.9% / 49.2%

Home and road are level now (points +1.3% at home and +1.5% on the
road where they were +1.9 and +0.7).

### The sixteen graded nights, replayed

10,715 rows, each projected by the file as it stood on 12 Nov, by the
first pass and by this one, all with the ledgers in place:

                                     as it stood      the first pass     now
    minutes, bias / miss             -0.91 / 4.33     +0.01 / 4.21       -0.00 / 4.11
    the projection, bias / rms       -6.3% / 5.763    +1.2% / 5.622      +1.1% / 5.605
    the miss in his own sigmas       0.895            0.912              1.003
    the model alone on the over      50.7%            45.5%              46.6%   (it landed 46.4%)
    Brier, the blend (book 0.2479)   0.2481           0.2475             0.2475
    the model's earned share         0.04             0.21               0.22    (the blend gives it 0.20)
    every pick with an edge          464-384          522-400            518-445
    the BET band                     32-13            30-28              38-33

The picks do not tell the two passes apart: the same Brier score, the
same earned share, and the 963 and 922 picks differ by 220 new ones
that went 113-107 and 179 dropped ones that went 117-62, inside sixteen
nights whose results move together. Taken apart piece by piece (lab
`replay2.py` with `VARIANT`), every variant of the new file sits between
53.2 and 55.6% on every edge (the first pass 56.6%) and inside 0.0001 on
the blend's Brier score. So on these sixteen nights the second pass is
better on the minutes, the projection and the sigma, and no better on
the picks' record; the record tile is the measure from here.

### On record, not built

- **The season's ramp.** The over lands more than said from February
  (points +2.1% in February, +3.5% in March, +6.8% in April), most of it
  where the opponent's regulars sit. To measure before the All-Star
  break.
- **RotoWire's expected five.** With the five CONFIRMED a bench man
  plays 0.96 of the read; an expected five might say most of that in
  the morning, and there are sixteen nights of them, not four seasons.
- **A starter with a low read** (a man who started all five projected
  under 28: +0.4 minutes after his season's pull).

### The code

`slate.py`: `nba_club_game`; `props_short_weights`, `props_read_weights`,
`props_minutes` (the weights `w`, the starts over his last five `n5`);
`props_out_change` (the read's window, this club's games); `props_games_missed`,
`props_back_factor`; `props_minutes_role`; in `props_project` the steps
in order: the read, his season's pull, who is out, his first games back,
the bench confirmed, the script, the top of the minutes; the rate's
home and road; the sigma's factors, the median's shift with the role's
lean. A row carries `lv` 3 and, where read, `pull`, `ret` {missed, f,
dmin}, `stay`, `top`, `lean`; the parts `pull`, `ret`, `stay`, `top`
and `home` sum with the rest from the base to the projection. The props
file's method block carries every constant.

The page: the lever list knows the five new parts; `propShortLine` and
`propRoleLine` word a row of the second pass as it was read (three
tenths of a game, the same games untouched, his games of any kind),
`propBackLine` says a first game back on the card and the panel; the
short game's tile says "counted only in part" for both passes; the
picks of both passes count on the one tile for the levers as corrected;
the Example reads through the new file (George in his first game back,
the window of ten).

Checked: slate.py's selftest 300 (six new, a dozen rewritten, every
expected number by hand); a full props run on the day's real report
with the odds stubbed out (144 props, every projected row's parts
summing to its projection, four exhibition games read out of last
season's ledger). The page: three harness checks on a date of fifteen
men, run against 47 copies broken on purpose; five of the Example's
checks re-set by hand; 1,342 checks in all.

## The nights of 13 and 14 Nov, the expected five measured, and no leg priced -200 or shorter, 15 Nov 2026

The user sent the 15 Nov backup (13 and 14 Nov graded, the day's sheet
on it), and an hour in: "And lets see what can be done regarding the 2
legs and 3 legs pairs we recent built. I dont like that they are not
hitting. Find the issue and lets win today".

### The two nights

His own: 13 Nov 4-5 for +0.1 units (four props 2-2, three pairs 1-2 and
one no action, two two-leg tickets 1-1); 14 Nov four pairs, 0-3 and one
with a leg that did not play. The sheet: no BET and the LEANs 33-20 on
13 Nov (16-11 one a man; six of them unders on Zubac, 2-4, his minutes
read 26.7 and played 26), one BET and the LEANs 6-8 on 14 Nov; a call
on every game 6-3 and 3-2.

Both nights were carded by the second pass (`lv` 3), its first out of
sample. From the rows as carded (lab `night19_levers.py`,
`night19_share.py`), beside the four nights before as they were carded:

                                       9 to 12 Nov (as it stood)   13 and 14 Nov
    minutes, he played less the read   -1.19 / 4.68 (362 men)      +0.89 / 4.75 (167 men)
    points, actual against projected   -5.9%                       +5.4%
    the miss in his own sigmas         0.85 to 0.92                0.99 to 1.09
    the over landed / the blend said   47.0% / 50.0%               50.6% / 49.2%
    Brier, the blend less the book     -0.0008                     +0.0006
    the model's earned share           0.28                        -0.13
    the model against the book, apart  0.08 of chance              0.06

Two nights say nothing either way: night by night under the old levers
the earned share ran -0.34 to +0.54, two neighbours at a time -0.23 to
+0.41 (four of 22 pairs at or under -0.13), and with the men of the two
nights drawn again 2,000 times the share runs -0.69 to +0.40. What is
plain is that the sheet now sits nearer the books and picks less: 72
picks with an edge in two nights and one BET.

### RotoWire's expected five as a role: measured, and left

All nine BETs of 15 Nov were unders on two men who had come off the
bench and whom the expected five had starting (a regular out in front
of each), read at 22 and 24 minutes. The role read fires on a CONFIRMED
five only; the second pass left the expected five on record.

The record of the expected five, on the 19 nights whose rows keep it
(26 Oct to 14 Nov, 1,886 men-nights against who started, from the
ledger; lab `exp_role.py`, `exp_role_read.py`):

    the role of all his last five expected      right 98.0% (a starter), 95.3% (a bench man)
    a new role expected                          320, right 78.1%
       to start                                  166, right 82.5%   (started none 78%, one or two 82%, three or four 82%)
       to the bench                              154, right 73.4%   (started all five: 0 of 7)

A man expected to start in a new role played 3.3 minutes more than his
games of any kind say (the raw reads), and 1.87 more than the run as it
stands, whose lever on who is out already reads part of it (139 men,
through `props_project` on the sixteen nights that keep the logs; lab
`replay_exp.py`, `exp_mix_read.py`). The two paths of the run mixed at
w (the five as expected; the five taken as confirmed):

                               w = 0          0.5            0.8            1.0
    minutes, bias / miss       +1.87 / 4.51   +0.56 / 4.49   -0.22 / 4.70   -0.75 / 4.92
    actual against projected   +7.5%                         -0.1%
    Brier, the blend (book 0.2466)   0.2446                  0.2457
    the sheet's unders on them  88-59                        28-26

So the mix levels the projection and makes the chance worse; on every
row of the nights the blend's Brier goes 0.24750 to 0.24760 and the
earned share 0.219 to 0.195. Not built. By his starts (lab
`exp_mix_groups.py`): for a man who started none or one or two of his
last five (53 men, 341 rows) the over landed 50.7% where the book said
49.4%, and the sheet's unders went 40-22 by cards and 12-12 one a man:
the sheet's 58 to 60% on such an under is not earned, and it is not a
loser either. (A figure of 65% on 101 rows of six nights, given to the
user first, was corrected the same hour.)

To the bench (132 men, 747 rows; lab `exp_mix_bench.py`) the mix does
lower the minutes' miss, -0.71 / 4.62 as the run stands and +0.32 / 4.39
at a half, and the chance reads better the further it goes (Brier
0.2484, 0.2475 at a half, 0.2465 with the five taken as confirmed; the
book 0.2480). But on these sixteen nights the over landed 46 to 47% of
the time on every kind of man where the books' prices say 49.5%, so
whatever lowers a projection reads better and whatever raises one reads
worse: that is the market's lean to the over, not the role. The minutes
are the evidence, and they are 132 men. On record: the expected five to
the bench, to measure again when there are more nights of it.

### Why the tickets were not hitting

As listed since they went up: by best chance 2-8 at two legs and 0-5 at
three (said 42% and 29%), by the last-five rule 4-6 and 1-5; his own
1-6 and 0-4. The eighteen legs of the best-chance lists of 12 to 14 Nov
went 8-10 where the sheet said about 65%: unders on threes and assists
at -165 to -235, most with under two points of edge.

The best-chance list ranks by the sheet's chance, so it leads with the
heaviest prices. With no model, every graded prop of the 25 nights to
14 Nov with both prices (14,573; lab `tix_market.py`), the side its
price favours:

    priced             props   landed   plain no-vig   the price asks   a bet
    -250 or shorter       38   81.6%    70.4%          75.3%            +8.5%
    -249 to -200         338   62.7%    63.7%          68.3%            -8.3%
    -199 to -160       1,433   59.0%    59.1%          63.2%            -6.6%   (the under 60.7%, the over 56.6%)
    -159 to -130       4,325   54.8%    54.5%          58.5%            -6.2%   (57.4%, 52.0%)
    -129 to -111       8,439   51.8%    51.2%          54.7%            -5.2%   (54.4% and -0.3% a bet, 48.2%)

At -200 or shorter together: 376 props, the price asks 69.0% and they
landed 64.6% (69.2%, 68.7% and 56.0% by thirds of the nights). For the
sheet to show an edge at such a price its model must sit far over the
book, and those are its worst reads: under the levers as they stand
(sixteen nights replayed through slate.py and 13 and 14 Nov as carded;
lab `tix_legs.py`) its picks with an edge by price:

    -200 or shorter       43   landed 53.5%   said 69.4%   the price asked 68.4%
    -199 to -160         102   65.7%          64.7%        63.3%      (the under 51 of 73, the over 16 of 29)
    -159 to -130         146   56.2%          60.2%        58.9%
    -129 to -111         486   54.7%          55.6%        54.5%
    -110 to -101         210   44.8%          52.9%        51.7%
    +100 and longer       39   53.8%          51.1%        49.7%

And the tickets, each leg at one app's own line and price as the page
builds them, six a night at most (lab `tix_replay.py`):

                                                     two legs                     three legs
    as first built (an edge, 58%+, by chance)        26 of 77, said 42.3%         11 of 53, said 27.1%
    legs priced -200 or shorter alone                 3 of 16                      0 of 6
    with those legs left out                         27 of 69, said 40.1%,        13 of 46, said 25.1%,
                                                     the prices asked 37.6%       asked 22.9%
       by half of the nights                         18 of 40, then 9 of 29        8 of 32, then 5 of 14
       the first ticket of a night                    8 of 17                      7 of 17
    left out at -180 or shorter                      18 of 62                      7 of 40
    left out at -160 or shorter                      15 of 45                      5 of 27
    and a point of edge or more                      23 of 51                      7 of 29
    and the unders alone                             26 of 63                     10 of 43
    55% or more in place of 58%                      37 of 92                     20 of 72

Only the first cut is the same at two legs and at three, and it is the
market's fact, not a fit: a leg priced -200 or shorter is left out. The
rest moved one way at two legs and the other at three and is left as it
was. With the cut the tickets land about what the sheet says: a small
plus on the replay, weaker on its second half; no more is claimed.

### The rule and the page

`PROPS_T3_HEAVY` -200: `propT3Heavy(price)` keeps a leg out of either
rule's ticket at an app where it is priced -200 or shorter
(`propT3Leg`); the tab for that app says so (`propT3CWhy`,
`propT3LegWhy`: "X is priced -210 there, and a leg at -200 or shorter
is left out"). The pick stays on its card and in the same-game pairs,
whose record is level (99-101 at the parlay price, +31.4 units). The
note above each list says the rule, and the best-chance note the replay
under the levers as they stand. A list kept at grading is not touched;
each list's tile says what it did before 15 Nov and since
(`PROPS_T3_HEAVY_FROM`, `t3CapNote`).

On the day's sheet the best-chance list had opened on six legs at -190
to -220; with the rule it reads Gilgeous-Alexander UNDER 2.5 threes +
Wiggins UNDER 2.5 threes (+140), Burries UNDER 3.5 assists + Green OVER
2.5 rebounds (+167), and at three legs the first two with Green (+295).

Checked: three harness checks on a date of five men (the likeliest pick
at -250, a man at -200 at one app, -210 at another and -190 at the
third, one at -199), graded with the night before it, run against 28
copies broken on purpose, all caught; two earlier ticket blocks re-set
for the note and the tiles. slate.py is untouched.

## The over priced -110 to -101, left off the lists, 15 Nov 2026

The user, told the picks priced -110 to -101 were the sheet's weak spot
under the levers as they stand (94-116): "Measure and let me know right
away please".

### Four readings of one price

The price asks 51.6%. Lab `px_bucket.py` and `px_over.py`, on the 15 Nov
backup (25 graded nights, 14,573 props) and the replays of 12 and 15 Nov.

| Reading | The over | The under |
|---|---|---|
| No model: both sides of every graded prop, 25 nights | 1,271-1,679 (43.1%, -16.5% a bet, 3 nights of 25 up) | 1,591-1,498 (51.5%, -0.3%) |
| The sheet's BET and LEAN picks as carded, 25 nights | 149-221 (40.3%) | 345-324 (51.6%) |
| The levers as they stood, the blend as it is, 14 nights replayed | 87-127 | 111-92 |
| The levers as they stand, 18 nights | 11-12 | 83-104 (44.4%) |

As carded the over's 149-221 is the BET band 31-45 and the LEANs
118-176, so the band does not save it; it is 105-171 to 4 Nov under the
older blends (no night of ten up) and 44-49 from the 5th. The page's
picks at this price landed 47.5%, the sides it did not pick 47.4%: at
this price the sheet has not been choosing.

Is the cut in the right place? The sheet's overs as carded, finer:

| The over's price | As carded | A pick |
|---|---|---|
| -159 to -130 | 91-52 | +9.3% |
| -129 to -121 | 90-88 | -8.8% |
| -120 to -116 | 113-97 | -1.1% |
| -115 to -111 | 124-122 | -5.3% |
| -110 to -106 | 72-90 | -14.7% |
| -105 to -101 | 77-131 | -27.6% |
| +100 to +119 | 56-68 | -8.0% |

The two halves of the range are the two worst rows, and the rows either
side are a third as bad or better. With no model the over loses at every
price on the board: 9 to 17% a bet at the carded book, 9 to 14% at each
app's own line and price on the 17 nights that keep the books (the over
at -110 to -101 there 44.7%, BetMGM's 41.9%). So an over has to be
chosen well to be worth a bet, and at this price the sheet's have not
been. Under the levers as they stand it makes few of them (23 in 18
nights, two on 15 Nov), so the rule costs little and the old record is
the evidence; a tile keeps the count from here.

The under at this price is another matter: level with no model, level as
carded, ahead under the old levers and 83-104 under the levers as they
stand (54-73 on the first nine nights, 29-31 on the last). That is one
reading of four against it. It stays on the lists and has a tile of its
own.

### The rule and the page

`PROPS_COIN` `{ lo: -110, hi: -101, from: "2026-11-15" }`.
`propCoinOver(r, price)` is an over at such a price on a date from 15
Nov; `propHeld(r)` is a pick (a side, an edge) that is one at the carded
book. From 15 Nov such a pick:

- makes no card on the best list (`renderProps`), whatever sits under
  the BETs, and is not counted among the date's BETs or a man's BETs
  (`propsBetsNote`, `propsBetsOfMan`), so a man's other BET is not
  called one of two;
- makes no ticket leg at any app, under either rule (`propT3Leg`): the
  carded book is the first of the apps that posts the prop, not the best
  price, so the same over is often shorter elsewhere and no better;
- stays off the phone sheet's best props (`phonePayload`).

An over priced so at an app makes no leg at that app though its card is
priced otherwise (`propT3Leg`), and the tab for the app says so
(`propT3CWhy`, `propT3LegWhy`: "X's is an over priced -105 there, and an
over at -110 to -101 is left out").

What stays: the band the slate gave it (the page scores nothing here),
its row in the table with a tag, its panel (the band reads "BET · left
off the lists", a line says why with the price and the app, the BET's
own why stands down), the Take button, the copied text (marked), and
the same-game pairs. A note above the cards names the date's overs left
off, the most edge first, and stands above an empty list too. The
ticket notes and the ticket tiles name both prices left out from 15 Nov.

Two tiles in Is it working, both from 15 Nov: "The over priced -110 to
-101, left off the lists" counts the BET and LEAN overs at that price as
the slate carded them, by band, so the rule measures itself; "The under
priced -110 to -101, a watch" counts the unders, which stay.

Replayed on the eighteen nights (lab `tix_coin.py`) the tickets do not
change: the best-chance pools hold no such over (58% at that price is
rare) and the last-five pools held two, in no ticket. 27 of 69 at two
legs and 13 of 46 at three stand. The same-game pairs used such an over
twice in 200 tickets (lab `pairs_coin.py`), so they are left as they
are.

On the day's sheet two picks are left off, both Obi Toppin's (OVER 15.5
pts + reb + ast and OVER 5.5 reb + ast, -105 at BetMGM, edges of 1.3
and 0.3 points); the first twelve cards, the tickets, the even-money
list and the pairs read as they did.

### Found on the way: the same-game pairs since 10 Nov

Rebuilt as the page builds them, each pair at the one app with the most
edge (lab `pairs_replay.py`; the page's own tile reads 99-101, this
rebuild 101-99):

| Same-game pairs | To 9 Nov | 10 to 14 Nov |
|---|---|---|
| As carded, 25 nights | 95-65 (+67.1u) | 6-34 (-25.7u) |
| The levers as they stand, 18 nights | 61-43 (+30.5u) | 7-33 (-23.8u) |
| As carded, one leg priced -200 or shorter | 43-27 | 0-15 |
| As carded, both legs so priced | 20-9 | 1-11 |
| As carded, no such leg | 32-29 | 5-8 |

It is the nights and not the levers: the drop is the same with the
levers as they stand replayed on those nights. With no model (lab
`heavy_nights.py`) every favourite priced -200 or shorter at the carded
book landed 213-95 to 9 Nov (69.2% where the prices ask 69.1%) and
30-38 on 10 to 14 Nov: 5-14 on 11 Nov and 4-7 on 12 Nov, 21-17 on the
other three nights; the threes' unders 13-23. The grades are right:
every graded prop's actual was checked against the same man's game log
as a later night's file carries it (lab `grade_xcheck.py`), and 799 of
799 on 11 Nov and 317 of 317 on 12 Nov agree (89 of 12,827 differ, by
one or two, on older nights: the league's stat corrections after the
grade).

No rule tried turns the pairs into a steady winner under the levers as
they stand (18 nights): as built 68-76 (+6.7u; 40-32 then 28-44); with
no leg priced -200 or shorter 50-92 (-12.4u); every leg a pick with an
edge 47-95; the ticket's chance clearing its price 54-80; two different
men 66-78. Leaving the heavy legs out, which helped the tickets, makes
the pairs worse: the pairs are the four likeliest props of a game, and
those are the heavy prices. So the pairs are left as they are. Over the
whole stretch they landed about what they said (as carded 50.5% where
they said 47.6% and the prices asked 42.4%; as the levers stand 47.2%,
said 45.4%, asked 44.7%): a hot run and then a cold one, on legs the
book prices fairly. The page's units are at the product of the two
legs' prices, and an app prices a same-game parlay under that, so the
record flatters them. The user was told to pass the pairs on 15 Nov. On
record: a pair is not a measured edge.

### On record, not built

- The under priced -110 to -101: the tile watches it.
- Every over, with no model: 9 to 17% a bet under water at the carded
  book on 25 nights. The sheet's overs as carded are 497-446 without
  this range (-3.3% a pick) and its unders 1,343-1,142 (level).

### Checked

Four harness checks on the rule's first day (eleven props of ten men:
overs carded at -105, -110 and -101, one of them the likeliest pick on
the date and -120 at another app; overs at -111 and +100; an over at
-105 with no edge; an over carded at -115 that is -105 at another app;
unders at -105 and -108), a day whose only pick is such an over, and
the day before the rule graded first: the list, the notes, the BETs'
count, the table, the panel, the copied text, the phone sheet, both
rules' tickets and their tabs, the two tiles and the ticket tiles' own
note. Run against 42 copies broken on purpose, all caught. The ticket
blocks before it were re-set for the notes, and the independent ticket
checker (`tools_check_tickets.js`), which tests the page's lists
against every valid ticket on random nights dated after the rule, was
told the two prices in its own words. slate.py is untouched.

## The over behind a tired favourite, a call on the game, 17 Nov 2026

The user: "Can you test the back to back games this season to see if
there is anything there? The celtics were on a back to back and played
at home with full starters and lost by 10."

The measurement is in NBA.md ("The back to back, against three seasons
of lines"): 2,409 games with a line near the tip. The side is priced: a
club on the second night won 408 of 875 where the moneylines priced 411
and covered 425-441. The total is not, where the club on the second
night is a favourite of 70% or more and the other club is rested: the
game went over 66-33 on 99 games (32-16, 28-15 and 6-2 by season, 7.4
points over the total, t 3.6), and the same favourites rested went
360-367. It was found by taking the back to back apart, so it is a
strong lean and not a proof, and the page treats it so.

### What the page does

- A fifth kind of call on the game (12 Nov's four: the agreement rule,
  the sheet's own call, the best number on the board, the likelier
  winner), third in the order. `nbaCallRest` fires where the likelier
  winner by the middle of the books (`nbaCallWinner`: four books or
  more, else the carded book) is at `NBA_REST.fav` 0.70 or more, the
  row's rest days say that club played the day before and the other
  club did not. A row with either rest blank gets nothing.
- The call is the over at the lowest total one of the four apps posts
  (`nbaCallBestOver`): the better over price on a tie, and the carded
  total and price where the row has no shop. The sharp book's number is
  not one of the four.
- The card reads "REST · the over behind a tired favourite", the pick,
  the price and the app, who is tired and at what chance by the books,
  how long the other club rested, what three seasons measured, and the
  kind's record here.
- Take marks the kind whose card is shown, at its app, line and price
  (`call: "rest"`, band "rest"), and the Taking list words it "rest ·
  the over behind a tired favourite". Where the rest call is cold and
  the best number says the over too, the card is the best number's and
  so is the mark.
- The NBA record's table of calls carries its line between the sheet's
  own call and the best number. Each kind is still counted on every
  game it speaks to; "the call as given" counts the rest call where it
  is the one given.
- Cold like the two BET kinds: with ten or more graded calls and under
  water here it steps out of the order, and is named with its record on
  the card of the kind given in its place.
- The card's note on a back to back (the label) now says what three
  seasons measured on the side, and where the total is not priced.

On this season's rows to 16 Nov it speaks to eight games and went 6-2
(+3.4 units); the call as given moves from +7.4 to +10.6 units on the
same 133-71-1. No game on 17 Nov is one: the Trail Blazers and the
Timberwolves are both on the second night, which reads level (over
70-73 on 144 games). Shown, not scored: no chance, band or pick on the
card moves, and slate.py is untouched (the rest days were on the row
already).

### Checked

Four harness checks. A day of seven games: three that are the spot (at
home with a shop; at home where the best number on the board is the
under at another app and the lowest total is at three apps; on the road
with no shop) and four that are not (a favourite at 69.5%, both clubs
on the second night, the favourite with a day of rest, a row with a
rest blank). The Take on one of them. The grades, the cards' results
and the record's table. Ten losing games on the days before for the
cold kind, and a day after with one game given the likelier winner and
one given the best number, whose Take marks the best number. Run
against 30 copies of the page broken on purpose, all caught. The calls
block of 12 Nov was re-set for the table's new line.

## What the men out carried, and two ideas tested and left, 18 Nov 2026

Reading the 18 Nov sheet. The day's first BET was Jeremiah Fears UNDER
6.5 assists (56.4% at -111, projected 4.65) with his club's lead guard
out: in his five games without Dejounte Murray he had 7, 7, 7, 7 and 10,
and every book but the carded one priced the over the favourite. The
user was told to pass it. Three things were then measured, one was
built, and the advice was taken back the same day.

### 1. What the men out carried (built)

The lever on who is out read the absent regulars by their minutes alone
(the minutes by the change against his last ten; the rate by the level
over the league's night: 3.5% of his points rate and 0.11 assists per 36
for every 30 minutes out).

The data (lab `vac_build.py`): every game a rotation man played in
2024-25, 2025-26 and 2026-27 to 16 Nov with five games behind him
(39,912 man-games), his rate that night against the run's own blended
rate (`props_rate`), and beside the minutes of his club's regulars out
what those men average a game in the stat, each counted by how new the
absence is to him: the share of his games this season the man played in
too (for a man back, the share he missed).

As a share of his own rate, per 30 minutes a game and per 5 assists, 8
rebounds or 15 points a game of the men concerned, on top of the lever
as it stood, the errors clustered by the club's game (`vac_fit3.py`,
36,502 man-games of the two full seasons):

| | Minutes newly out | What left with them | Minutes back | What is back |
| --- | --- | --- | --- | --- |
| Assists | -0.097 (t -9.2) | +0.149 (t 10.5) | +0.080 (t 6.1) | -0.118 (t -7.0) |
| Rebounds | -0.039 (t -4.6) | +0.063 (t 5.1) | +0.029 (t 2.3) | -0.052 (t -2.8) |
| Points | -0.077 (t -7.2) | +0.079 (t 8.2) | +0.132 (t 9.8) | -0.129 (t -10.6) |
| Threes | nothing (t 0.7) | nothing (t -0.2) | +0.046 (t 2.7) | -0.069 (t -3.8) |

The same sign in each season on every cell of the first three rows
(assists 2024-25 -0.087 +0.139 +0.070 -0.117; 2025-26 -0.107 +0.158
+0.095 -0.123). Minutes out with nothing in the stat leaving LOWER a
teammate's rate (the man who finished the passes is gone); what the man
carried raises it. So a 31-minute guard with 7 assists a game newly out
is +11% on a teammate's assists, a 30-minute big with 1.5 is -5%, and a
34-minute, 27-point scorer back after missing a man's games is -8% on
his points beyond the lever as it stood.

Fitted on one season and read on the other (`vac_fit3.py`): the bias
where five assists a game or more had newly left fell from +0.21 per 36
to +0.00 and +0.04; on points from +0.35 and +0.23 to +0.02 and -0.12;
on rebounds from +0.13 and +0.15 to +0.05; the miss a hair better both
ways. On 2026-27 to 16 Nov (1,951 man-games) the signs hold and nothing
is significant; on points this season's new side runs the other way as
it stands (-0.50 per 36 where fifteen points or more had newly left, 458
man-games).

Replayed on this season's graded props under the blend as it stands:

| | Picks as carded | Picks with it | Dropped | Added | The nights drawn again |
| --- | --- | --- | --- | --- | --- |
| With the measurement's own table (`vac_replay.py`, 7,538 props, 18 nights) | 491-383, +21.4u | 514-391, +33.2u | 53: 23-30 | 84: 46-38 | +11.8u; ahead in 88% (95% -8 to +31) |
| As built, through `props_out_carry` with the men who sat read as Out (`carry_real.py`, 7,930 props, 21 nights) | 502-406, +6.6u | 522-415, +14.6u | 54: 23-31 | 83: 43-40 | +7.9u; ahead in 78% (95% -13 to +27); better on 10 nights, worse on 5 |

By part, on the first replay: points alone +7.8 units, assists alone
+1.3, rebounds alone -2.0; the back side alone +9.7, the new side alone
+2.6. A man's night counted once, the over's rate against the book's own
chance was +3.0 points where the lever lifts a projection 3 to 5% (95%
-3.5 to +9.1) and -5.0 where it cuts one 3% or more (-13.4 to +3.4).

It is a modest lever. It moves a projection 2% or more on one prop in
five and 5% or more on one in thirty; four props of 7,930 reach the
hold. On the day's three BETs it reads +2.0% on Fears's assists (4.65 to
4.74, still a BET: Murray averages 4.4 assists, and was out of six of
Fears's fifteen games already), nothing on Turner and nothing on
Embiid's threes.

What was built:

- `slate.py`: `PROPS_OUT_CARRY` (the table above, three stats),
  `PROPS_OUT_CARRY_CAP` 0.15, `props_out_carry` (the minutes and the
  stat newly out and back, off his games for the club this season; a man
  listed short of Out by the chance he sits, a regular the report does
  not name by the chance after the games he has missed, as
  `props_out_change` counts them), `props_out_carry_share`. In
  `props_project` the share is taken on each part of the market's rate
  after the lever on the level, the whole held inside 15% of the part;
  threes are not read; the "Who is out" part carries it; the why line
  names the men, what each averages and the share; the row keeps
  `carry`. `PROPS_LEVERS` is 4.
- The page: the importer keeps `carry` as `{d36, mnew, mback}` (it is
  not trimmed); `propCarryMove` reads the share of his rate the lever
  moved (what it added per 36 over the rate without it); a tile, "What
  the men out carried, 2% or more on the read (scored from 18 Nov
  2026)", counts the BET and LEAN picks so moved: lifted and cut, the
  pick on the lever's side (an over on a lift, an under on a cut) and
  against it.

### 2. The middle of the books' prices at the carded number (not built)

The run anchors a prop's chance on the carded book's own two prices (the
first of Fanatics, BetMGM, DraftKings, FanDuel to post both); the
consensus lever reads the other books' LINES, not their prices. On
Fears the carded book had the over -120 and the under -111 where the
rest had the over -130 to -141.

With no model, on the 9,868 graded props with the carded number at two
or more other books (`px_cons.py`): the truth sat 1.01 of the way from
the carded book's devigged chance to the other books' middle (the nights
drawn again, 0.34 to 1.66; the first half of the nights 1.43, the second
0.54; near 1 on points, rebounds, assists and threes).

Replayed on the 8,556 graded props under the blend as it stands
(`px_cons2.py`): as carded the picks went 519-421 (+5.4 units); with the
book's chance read all the way to the middle of every book at the number
673-566 (-1.2); the 388 picks it adds went 203-185 and the 89 it drops
49-40; the nights drawn again, -6.6 units at the median (95% -46 to
+32), better on 10 nights of 28. At half the way to the others' middle
+17.0 units, at three quarters +11.3, all the way -0.6, at one and a
quarter -1.7: no steady reading. Not built. The page's "Best app" line
already names the app with the better price for the pick (DraftKings
+107 against the card's -111 on Fears).

### 3. His own games without tonight's absent men (not built; the advice taken back)

On the 2,956 graded BET and LEAN picks of 21 nights that still carry
their log, gathered across the backups (`full_rows.py`,
`without_him.py`): 1,300 name a man out. Where the man had three or more
logged games without the first man named, the picks his own such games
agreed with (two thirds or more on the pick's side of tonight's number)
went 25-17 and the picks they went against 19-8; with two or more games,
34-25 and 28-12 (unders alone 10-13 and 7-2). The nights drawn again,
"with" less "against" ran -11 points at the median (95% -43 to +9).
Several of the forty are one man's markets on one night. It is no reason
to pass a pick, and the user was told so the same afternoon: the Fears
BET stands as the page gives it, at the best app's price. The same was
said of the note on Turner's last ten games: the page's own record on a
man's last three (52.4% with the pick, 53.5% against) reads nothing.

### On record

- Points this season run the other way on the new side so far, and the
  rebounds' part replays a hair under water alone. The lever is to be
  measured again at the All-Star break with this season's games in.
- The lead guard's own teammates, by role (the next ball handler against
  the rest), were not cut finer: the share form reads the same across a
  man's own thirds (per five assists newly out +0.85 per 36 for the top
  third of passers, +0.25 for the bottom: the same share of the rate).

### Checked

`slate.py --selftest`: 301 checks (one new: the sums and the names off a
six-game fixture with a man Out, one Questionable and one back; the
shares; the projection on points, assists, rebounds and a combo; threes
untouched; the hold; nothing where no man is named). The page: two
harness checks (the rows keep what the lever read, through the trim; the
tile's count, its four cuts and the 2% line to the dot), run against 26
copies of the page broken on purpose, all caught.

## The decision on every game, 18 Nov 2026

The user, on the night's sheet: "the 'this matchup' setup for the NBA
games, it would be nice if it actually made a decision and not a no bet.
Check out the Bulls vs the Nets game, where it says the pick is an over
game. I like that and it should also put the green bet, same with the
Lakers game and same with the 76ers vs the Magic. If the model is going to
make a decision, and it needs to for every game, then it needs to say bet.
If it believes the Magic are going to win ... then stand by that
especially if it highlights it. And it doesn't need to be all about the
price, let it be about exploitable patterns that the model sees ... let
the explanation for the pick be detailed in sense of some math but trends
for the teams, players, travel, usage increase for certain players ... If
it's an over/under game then make that choice. I still like seeing the
additional info in tonight's signals."

What stood there: the matchup's pick card was `thePick`, the likeliest
side among the markets the sheet's inputs inform where they move its
chance a point or more off the book's own number. It named a side on 23
of this season's 210 graded games and wore NO BET on nearly all of them;
the other 187 games had "no pick yet". The board's calls strip gave a
call on every game, but the matchup did not say it.

### 1. What it is now

On a basketball matchup the pick card is **the decision**: the game's
call (`nbaCallOf`, the first kind in the order whose record here is not
cold), named with a green BET on every game. `nbaDecisionBlock` in
`web/nba.engine.js`; the build swaps it in for `pickBlock` on the NBA.

The order of the kinds, with one added:

| Kind | Tier | What it is |
| --- | --- | --- |
| rule | BET | the three voices on the total, two of three and none against |
| sheet | BET | the sheet's own call with an edge at the price |
| rest | REST | the over behind a favourite of 70% on the second night |
| number | VALUE | a total a point or more off the middle at one of the four apps |
| **read** | **READ** | **new: the sheet's own read (`thePick`) as a call** |
| winner | LEAN | the likelier winner at the best of the four prices |

`nbaCallRead` gives the read as a kind, after the measured kinds and
ahead of the likelier winner, so a game the sheet reads as an over game
is given the over where nothing measured speaks, and a game it reads for
the short dog is given the dog. It is not held to the measured kinds'
cold rule (any loss over ten calls): it stood 11-12 on the day and the
user asked for it to stand. It steps out in two cases only:

- under four wins in ten over ten calls or more (`NBA_READ_COLD`), so a
  read that is clearly losing here does not go on being given;
- on a game where it names the very pick of a kind that is cold there
  (`nbaCallLive`). The first run of the harness showed why: the sheet's
  own call on a short dog, cold at 1-10, came straight back as "the
  sheet's read" on the next short dog.

The calls strip (the READ cards sit between the value and the leans, in
green with a dashed border), the record table and "the call as given"
follow the same order, so the board and the matchup name the same bet.

The card:

- the label "The decision · an OVER game" (an UNDER, an UPSET, a
  MONEYLINE game), the pick, the green BET, and the chance where the kind
  has one (else the price);
- where to place it and what the price needs;
- the kind, its record here, and how strong a read it is in plain words
  ("measured on three seasons of lines: the strongest read on the board"
  down to "no measured edge at the price: a small bet" and "the book's
  favourite at the book's price: a small bet or a parlay leg");
- **Why**, the call itself by its kind, then a list:
  - **The numbers**: the sheet's projection a club and the total against
    the card's line and the opener, the middle of the books, the spread,
    the winner by the books and by the sheet, the simulation's side, the
    crowd on Kalshi.
  - **Form**: each club's last five off the row: the record, points for
    and against, its totals against their closes, its games against the
    spread, the streak, a third game in four nights, a run on the road or
    at home; then the slate's own sentences (road and home records, the
    last ten's scoring).
  - **Pace and the matchup**: possessions a game and each offence into
    the defence it meets, with the league's, then the slate's rankings.
  - **Rest and the schedule**: each club's rest; what the lines say of a
    back to back (the side priced, 408 of 875 where 411 was priced; both
    on the second night level, 70-73; the total moving only behind a
    favourite of 70% or more); the line's move since the open. Where a
    club is on a third game in four nights or a long trip, that the
    schedule read nothing against two seasons of closes.
  - **Who is out, who steps up**: section 2.
  - **The crew**: the three officials and their lean; a voice, not a
    call.
  - **Also on this game**: every other kind that speaks on the game, with
    its record, the cold ones named as cold. Where the sheet's read at
    the card's number and a call at another app's number are opposite
    sides with the projection between them (228.0 against 227.5 and
    228.5), it says so.
- the record of the decision as given, one a game, and when a kind
  steps out.

The "likeliest at any price" card stays under it where the likeliest
side is another market, worded "not the decision". The markets stand
open under it, titled "the markets on the card". Tonight's signals stay:
the first chip is "the decision · BET"; where the sheet's own read is
another side it has its own chip, "the sheet's read"; and the three
voices' chip is gold and says "cold here" with the rule's record where
the rule is cold, in place of a green BET that the decision does not
follow.

### 2. Who steps up

`slate.py` `props_step_up` (shown, never scored): for each of the two
highest scorers of a club listed Out (ten points a game or more), every
teammate's own games for the club this season split by whether that man
played: his points, minutes and usage a game either way. It rides on the
teammate's points row as `step` (`[{n, ppg, gw, gwo, pw, pwo, mw, mwo,
uw, uwo}]`), the page keeps it until the row is trimmed, and the card
reads the club's leading absent scorer:

- games both ways: "Stepping up without Markkanen: George 22.2 points in
  34.5 minutes on 30.1% usage over the 6 without him, 17.5 in 31.8 on
  26.0% over the 4 with him", the three largest lifts of a point a game
  or more;
- no game without him: "newly out", with what the props run lifts
  tonight (the "who is out" part on points, and the minutes);
- hardly a game with him: "has hardly played with them this season: the
  scoring already runs through ...", the club's three highest
  projections and their usage.

A props file from before this run has no `step`. For those rows the card
falls back on the notes of each man's game log (his last ten), which
name at most two men out a game: it reads them only for a man whose
minutes are first or second among his club's absences, never says
"nobody's scoring moved" on them, and says of a man whose numbers are
last season's that he has hardly played this season, whatever the notes
name. Where the run did read such a man, its own split is the reading.

On the user's own ledgers to 16 Nov (lab `step_real.py`, the function as
shipped): the Jazz without Markkanen, Peterson 22.7 points on 30.8% usage
in his six games without him against 13.0 on 19.8% in the eight with
him, and George level (20.6 against 20.1) where his last ten by the
notes had said 22.2 against 17.5, so the season's split is the steadier
reading; the Magic without Banchero, who has played two games, Wagner
24.9 in 37.9 minutes over eleven against 20.0 over the two, Bane 20.2
against 11.5; the Pacers without Haliburton, nobody up a point; the
76ers with Brown newly out, one game without him.

Why shown and not scored: the same day's measurement on props (picks
against a man's games without an absent teammate went 28-12, with them
34-25), and a club's absences are in the game's line by the tip (NBA.md,
"A scorer out, against three seasons of lines": the side level at 298-281
with a scorer out five games or more). One thing in that measurement did
hold, the total: 207-157 over (56.9%) with a scorer of 18 a game out
three to fifteen games and nobody of 15 a game newly out, 110-70 of it
from February on. The card names it as a watch on a game that qualifies
by the run's own count of games missed; it is on record to test again
and build before the trade deadline.

### 3. What the past says, and why the card says it too

The user asked for a BET on every game. The card says BET; its second
line says what kind of BET, because the kinds are not equal. On this
season's 210 graded games to 17 Nov, replayed through the page's own
functions (lab `decide_probe.js`, `decide_read.py`):

| A way of deciding | Record | Units at the price |
| --- | --- | --- |
| The over behind a tired favourite (rest) | 6-2 | +3.4 |
| The best number on the board (number) | 47-36-1 | +5.7 |
| The likelier winner at the best price | 145-65 | -3.7 |
| The sheet's own read where it had one (23 games) | 11-12 | -1.8 |
| ... the total 7-6, the moneyline 4-6 | | |
| The sheet's side of the total on every game | 97-107-6 | -15.4 |
| ... its overs 80-89 | | |
| The short dog | 26-35 | -7.5 |
| The simulation's side of the total | 73-91-5 | |
| The crew's lean (z 1 or more) | 56-59 | |
| ... (z 3 or more) | 5-14 | |
| The three voices' rule | 5-10 | cold |
| The sheet's own call with an edge | 14-26 | cold |

And on last season's closes at the four apps (lab `board_value.py`): a
total a point or more off the middle 105-84 (+5.0% a bet); half a point
off 353-344 (-3.6%); with the middle -4.7%; nothing on spreads; the
favourite at the best of four prices -0.3% a bet at 80% and up and -5.8%
to -8.2% below; every dog -1.7%.

So where a measured kind speaks, the decision is that kind. Where none
does, the decision is the sheet's read if it has one and the likelier
winner if not, and the card says so in words: no measured edge, a small
bet. Putting the read into the order costs the replayed "call as given"
two games on those 23 (135-74-1, +9.2u before; 133-76-1, +7.6u with it):
that is the price of the sheet standing by its read, and the READ line on
the record will show whether it earns it.

### 4. The dog by the two prices

Found on the 76ers at Magic card: the book had Magic -105 and 76ers
-115, the sheet's read was Magic (48.9% by the book, 50.8% with the short
dog's four points), and the upset card under it named the 76ers as the
dog. `upsetSignals` took the dog as the side with a plus sign; with two
minus prices neither has one. It now takes the side with the longer
price. The decision's label does the same ("an UPSET game" for Magic at
-105 against -115).

### 5. Checked

`slate.py --selftest`: 302 checks, one new ("props: who steps up": the
split by each of the two highest scorers out, a man under ten points a
game not read, nor the third scorer, nor the player himself).

The page's harness: 1,365 checks. Ten new ones in the block "18 Nov
2026: the decision on every game":

- who steps up from the run's split, the row keeping it off the file and
  dropping it at the trim;
- newly out, hardly a game with him, nobody up a point, no props;
- the watch's edges (two games missed out, three in, fifteen in, sixteen
  out, a 16-point man newly out taking it off);
- the fallback on the log's notes, where it is not read, and a man
  whose numbers are last season's with the run's split and without it;
- the sheet's read as the decision, the likeliest card under it, the
  signals, the open markets, a baseball card untouched;
- the upset read at -105 against -115 and the upset card naming the
  same club; the sheet's own call ahead of its read;
- the winner, the rest call and the agreement rule as decisions;
- the best number against the sheet's read with the projection between
  the two numbers;
- form and the schedule, checked against a count by hand;
- the record: the read's own line, a read left out with the cold call it
  repeats, a read standing beside a cold kind that names another pick,
  the three voices' chip gone cold, the board's cards, the call as
  given, a graded game's result on the card.

Each was run against 63 copies of the page broken in one place (lab
`mk_dec_mutants.py`, `run_mut12.sh`). On the first run of 59, 56 were
caught and three were not (a read left out whenever any kind is cold, a read of a total not
graded on its own line, the watch asking four games in place of three),
and each got a fixture that catches it; the 63 as they stand are all
caught.

Eight older checks were brought up to the card: the example's likeliest
card (the decision is that side now, so no second card), the example's
pick label, the phone sheet's game card, and the calls and rest blocks'
record tables, which gained the READ line. One of them, the short dog
gone cold, is where the returning pick was found: its expectation (the
next short dog is given the likelier winner) stayed as written and the
page was changed to meet it.

### 6. The first night, 18 Nov

Graded from the backup of 19 Nov (twelve games; the props run under the
new slate.py, 1,042 of 1,070 rows at levers 4, 81 points rows with the
split).

The decision on every game:

| | As listed that morning | As the board gave it at the last odds run |
| --- | --- | --- |
| The best number on the board | 1-5 | 1-6 |
| The sheet's own read | 1-1 | 3-0 |
| The likelier winner | 3-1 | 0-2 |
| The night | 5-7 | 4-8 |

The record after it: rest 6-2, the best number 48-42-1 (+0.5u), the read
14-13 (-0.1u), the likelier winner 150-72, the call as given 137-84-1
(+3.2u). The agreement rule 6-10 and the sheet's own call 16-27 stay
cold; the sheet's own call won two of three on the night, both short
dogs (Bulls and Nuggets).

The three games the user had named: Bulls at Nets, the read's over 240
won (244). 76ers at Magic, the read's Magic lost 116-121. Jazz at
Lakers went 206: the sheet's read at the card's number, the under 228.5,
won by 22, and the morning's decision, the over 227.5 at FanDuel that
the order put ahead of it, lost; by the last odds run the apps had
closed up, the best number was gone and the board's decision was the
read's under. One game is not a reason to change the order, and it is
the case the user raised, so it is written down.

The props: the BET band 3-1 (Embiid's threes, Fears' assists and his
rebounds and assists; Turner's assists lost), the leans 34-17 (+9.2u),
unders 34-15. The tile of the picks the new lever moved 2% or more
opened 0-4 with three void (Okoro and Buzelis under 2.5 assists, cut
2.7% each and four apiece; Wells over 14.5 points, rebounds and assists,
lifted 3.3%; Embiid under 23.5 points, lifted 2.0%): four picks, nothing
to read yet. The picks it moved less than that went 28-13 and the ones it
did not touch 9-1. Its label said "scored from 19 Nov"; the user ran the
new slate.py before the games of the 18th, so the count starts there and
the label now says 18 Nov.

The user took five same-game pairs: 2-3, -0.65u.

### 7. What a point of number is worth, 19 Nov

The user, the morning after: "the Bucks vs the Heat went over by 30
points". The page's decision on that game was the best number on the
board, the under 237.5 at one app against a middle of 236.5; the sheet
projected 236.7, the simulation leaned under, the crowd on Kalshi had
236.3, and DraftKings opened 236.5 and closed 235.5. It ended 137-130
in regulation: 74-48 at the half, 145 points after it (the Bucks, the
league's second-lowest scorers at 106 a game, scored 82 of them 26
down), 83 free throws on 60 fouls, 22 threes by the Heat.

How often: on 979 games of 2025-26 the final was 30 or more over
DraftKings' close on 52 (5.3%) and 30 or more under on 52; the miss has
a standard deviation of 18.5 points. A twelve-game night expects one
such game.

What it showed about the kind (lab `board_side.py`; the call replayed on
the 2024-25 lines at the last snapshot and on this season's rows at the
newest odds run):

| | 2024-25 | 2026-27 to 18 Nov |
| --- | --- | --- |
| The call | 105-84 | 48-42-1 |
| ... the over | 49-32 | 24-22-1 |
| ... the under | 56-52 | 24-20 |
| ... the favourite 80% or more | 19-24 | 7-6 |
| ... the favourite 65 to 80% | 46-26 | 25-15 |
| ... the favourite under 65% | 40-34 | 16-21-1 |
| ... the middle 232 or higher | 37-34 | 13-13-1 |
| The final within a point of the app's number | 8 of 189 | 2 of 91 |

The better number decides only the games that land inside it, 10 of 280
(3.6%): about two wins in a hundred over a coin, which at -110 to -115 is
close to the book's cut. Last season's 55.6% is one standard error above
that and this season's 53.3% sits on it. No split holds across the two
seasons but the favourite of 65 to 80% (71-41 together), found after the
fact among three: on record, not a rule.

So the kind stays where it is in the order (a point of number is still
worth more than nothing) and the card stops calling it a measured read.
Its strength line was "measured on last season's closes" with no word on
size, where the read and the likelier winner said "a small bet"; it now
reads "a point better than the market's number: a small edge, so a small
bet", and the why says that the final landed inside the point on 10 of
280 such calls. The one game read on the board that has earned more than
that is the over behind a tired favourite.

## Where the money is, on the game card, 19 Nov 2026

The user, after the day's tests of the sharp-money ideas (NBA.md, "Three
in-play ideas and where the money goes"): "I'm thinking sharp money
information from pros might help us", and then: "Is there an example I
may be able to see in regards to the sharp bettor info? Regarding the
model."

The morning's work had begun keeping DraftKings' own count of the bets
and the money (`splits-log.json`) and printing it in the odds run. Nothing
on the page read it. Now the page shows it on every basketball game that
has one. Page v172.

### 1. From the odds run to the row

`slate.py`, `make_odds`: the read of DraftKings' betting-splits page
(`make_splits`) moves ahead of the odds file, and `splits_onto_rows` puts
each basketball game's newest count on its row as the hidden box
`nbasplits`:

    {"at": "2026-11-19T20:08:44Z", "upd": "3:08 PM ET", "n": 2,
     "ml":  {"a": [odds, money, bets], "h": [...]},
     "sp":  {"a": [number, odds, money, bets], "h": [...]},
     "tot": {"o": [number, odds, money, bets], "u": [...]}}

`n` is how many counts the log holds for the game; `pre: false` rides
only where the count was taken after the tip. A game the log does not
have, a hockey row, and a log that is missing or does not read take
nothing. The guard is the morning's: whatever the read does, the odds
file is written, and the run still ends on its credits line and its
"Wrote" line.

On the page the box is one of the basketball ids (kept on the row and in
the backup), one of the slate's fields (a game's line in the slate list
fills the form with it) and one of the boxes a later file replaces on a
game already carded (with the starting five, who is out, the simulation
and the crowd), so the count follows the newest odds run while the typed
line stays.

### 2. What the card says

`web/nba.engine.js`:

- `nbaSplitsOf` reads the box and keeps a market only where both sides
  are there in the right shape with shares between 0 and 100 (and a
  number, on the spread and the total). A box that is not a count draws
  nothing; one market that does not read leaves the others.
- `nbaSplitsSides` lists every side: the market, the side, its label
  ("Knicks -1.5", "the under 216.5", "Knicks to win"), its share of the
  money, of the bets, and the gap between them.
- `nbaSplitsTop`: the sides with twenty points or more of the money than
  of the bets (`NBA_SPLITS_GAP`), the widest first.
- `nbaMoneyPanel` is the money's own box on the card, **Where the money
  is**, between the decision's why and its list (first shipped as a line
  in that list; section 7 says why it moved):
  - a row a market (spread, total, moneyline) with one side each: the
    side with ten points or more of the money than of the bets, else the
    side with most of the money; its share of the bets, of the money, and
    the gap ("level" where they are the same);
  - the rows twenty or more apart in bold;
  - the decision's own side in the count, where the count has its market:
    "the larger bets are with it" at twenty or more over, "the larger
    bets are on the other side" at twenty or more under, "no gap of 20
    points either way" between;
  - that it is shown and not scored, why (one book's customers, thin
    early in the day, kept from 19 Nov to be measured), and what backing
    a line's move has been worth (752-698 on spreads, 933-930 on totals,
    at the closing number).
- `signalList`: a chip, **the money**, right after the decision's, that
  goes to the box. Gold with the widest gap ("and" the next, "N more"
  beyond that); plain where the count has no side twenty apart; plain
  where a game not yet played has no count. Never green.

The phone's game card is the computer's own markup, so the chip and the
line go with it.

### 3. Why it is shown and not scored

Nothing measured supports a call on it yet, and the day's tests point the
other way on its nearest relatives: the sharp book's numbers are no
nearer the final than any of the four apps' (the winner's log loss 0.5761
against 0.5759 to 0.5770; NBA.md section 9), betting an app where it pays
more than the sharp book's fair price lost on the moneyline (38-160) and
the spread (23-38-1), and backing the side a line had moved to was a coin
at the close. The count itself has never been tested, because it could
not be had for a past game; the log began this day. The measure, at about
150 games: a gap of 10, 20 and 30 points at the morning count and the
last one before the tip, against the line's move to the close and against
the result. Until then the card says where the money is and how the
decision stands in it, and no more.

### 4. The example sent

A free slate run for the night (no key) and DraftKings' own numbers from
the count as the lines gave four cards. Knicks at Timberwolves at 3:08 pm
Eastern: the spread, Knicks -1.5 63% of the money on 51% of the bets; the
under 216.5 87% on 55% (+32) and the Knicks' moneyline 98% on 73% (+25),
both in bold, the under on the chip; the decision on that example sheet
was Timberwolves ML, "2% of the money on 28% of the bets: the larger bets
are on the other side". Warriors at Grizzlies: the under 224.5 94% on 65%
and the decision, the under, "the larger bets are with it". Clippers at
Spurs: no side twenty apart, no chip. The user's own sheet may decide
those games differently once the odds run has the four apps' numbers.

### 5. Checked

Six harness checks (1,371 in all, passing): the three markets with the
decision on the other side and the chip in gold after the decision's; the
three ways a decision stands in the count, one market alone, no time, a
count after the tip; a decision on the total with three sides named and
the chip counting the third; the edges at 19, 20, 9 and 10 points and the
decision's side exactly twenty either way; eight boxes that are not a
count and one with a single bad market; the box kept on a carded row,
filled and then replaced by odds files with the typed line staying, and
filled from the slate list. 38 copies of the page broken on purpose, each
failing a check, beside an untouched control; two survived the first pass
(a moneyline in the shape of a spread, and the slate list's fill) and
each got a check. `slate.py` selftest 320 (three on the rows). The odds
run driven with stand-ins five ways (lab `odds_hook_test.py`): the read
failing, the count read and on the row, a page with nothing, no game on
the feed, and the order of the run's last lines.

### 6. The evening it shipped: "I dont see the money section"

The user loaded a slate of three days before (16 Nov) and wrote: "I dont
see the money section or sharp better". Two things were true. A slate
from before the count has none, and DraftKings counts the day's games
only, so no past game can get one; and a game that is graded is left
exactly as logged by any file. But the card gave no sign of either: where
there was no count it showed nothing, so there was nothing to tell a game
with no count from a page that had not changed.

- **The card says so** (page v173). On a game with no count and no final
  the same place reads "no count on this game yet", says where it comes
  from (the odds run of the slate.py of 19 Nov or later) and how to get
  one at any time for nothing, and that a game already played cannot get
  one. A graded game with no count shows nothing, as before; a graded
  game that has a count keeps it.
- **A free way onto the sheet.** `python slate.py splits` now also writes
  `splits-DATE.json` (`splits_sheet`): the day's basketball games, the
  count the only box of each. Load slate takes it: a carded game takes
  the count as it takes a newer starting five, a game still in the slate
  list keeps every box it had, and no line or price is touched. It
  refreshes the count through the day without an odds pull. Tried on the
  page three ways with the night's real count (lab `money_states.js`):
  the night's games carded with their lines (four rows filled, the lines
  as they were, the line and the chip drawn), the slate loaded and not
  carded (the same from Fill form), and nothing of the night on the sheet
  (no decision to hang it on, so nothing: the night's slate and odds go
  on first).

The night's count at 4:59 pm against 3:08 pm showed how thin the early
one is: the under in Trail Blazers at Bucks went from 99% of the money on
77% of the bets to 76% on 67%, and only Knicks at Timberwolves still had
a side twenty apart (the under 216.5, 91% on 52%).

### 7. A box of its own: "I dont see it on the knicks game"

With v173 live and the night's count file sent, the user opened the
Knicks game and still wrote: "I dont see it on the knicks game". His
sheet could not be seen from here (the page's saved copy for the phone
was five days old), so the page was made to answer for itself in every
state it could be in (page v174):

- **A box, not a sentence.** The line in the why's list was one item
  among eight long ones. The money now has a boxed section of its own
  right under the decision's why paragraph (`nbaMoneyPanel`, `.dmoney`,
  id `secMoney`): the title on a gold tag, the count's time, a table of
  market, side, bets, money and gap with the wide rows in bold, the
  sentence on the decision's side, and the caution in small print. The
  why's own list is as it was before the day.
- **The same box when there is nothing in it.** A game not yet played
  with no count has the box, dashed and plain, saying there is no count
  yet and how to get one. So a card with no box at all on a game not yet
  played is a page that has not been refreshed, and that can be told at
  a glance.
- **A chip on every game.** Tonight's signals carry "the money" on every
  game not yet played: gold with the widest gap, standing by the
  decision's chip; plain and last in the row with "no side 20 points
  apart" or "no count on this game yet". The chip goes to the box. (The
  plain chip first sat by the decision too, and three older checks that
  read the row's first chips said so.)
- **Before the lines.** A game in the form with a count and no lines
  yet (the count file loaded before the night's odds) had no decision to
  hang the money on and showed nothing. It now shows the count's box
  alone under the empty card (`nbaMoneyLoose`).

Checked again: the six harness checks rewritten for the box (the three
states of a decision in the count, the edges at 9, 10, 19 and 20 points
and at level, eight boxes that are not a count, the row and the files,
a graded game with and without a count, and a game with a count and no
lines), against 52 copies broken on purpose and an untouched control;
the two older checks that had taken the line into their lists went back
to what they were; 1,371 in all, passing.

### 8. The first night, 19 Nov

From the user's backup of 20 Nov (lab `money_night.py`). The count
reached his sheet: the four games of the 19th carry it from his last odds
run (5:53 pm Eastern, four counts kept in his log), and the nine games of
the 20th carried the morning's by 10:38 am.

The count on the row against the finals, at DraftKings' own number:

| Game (final) | Spread | Total | Moneyline |
| --- | --- | --- | --- |
| Warriors 98, Grizzlies 126 | Grizzlies -5.5, 65% on 63%: won | under 225.5, 78% on 61%: won | Grizzlies, 90% on 79%: won |
| Clippers 112, Spurs 124 | Spurs -15.5, 73% on 60%: lost | over 224.5, 56% on 49%: won | Spurs, 89% on 88%: won |
| Trail Blazers 124, Bucks 114 | **Trail Blazers -11.5, 87% on 65%: lost** | under 230.5, 73% on 61%: lost | Trail Blazers, 92% on 95%: won |
| Knicks 102, Timberwolves 99 | **Knicks -1.5, 89% on 58%: won** | **under 216.5, 79% on 50%: won** | Knicks, 85% on 70%: won |

The sides twenty or more apart went 2-1 (+0.9u); every market's named
side 9-3. Earlier counts of the same night held here: at 3:08 pm the
sides twenty apart went 3-2 (the under in Trail Blazers at Bucks, 99% of
the money then, lost by seven and a half) and at 4:59 pm 2-0. One night:
a note, not a reading.

One game had the decision against the money. Knicks at Timberwolves: the
decision was the over 215.5 at FanDuel (the best number on the board) and
the box said the under had 79% of the money on 50% of the bets; it ended
201. On Warriors at Grizzlies the decision, the under 225.5 at DraftKings,
had no gap of twenty either way and won by a point and a half.

The night otherwise: the decision as given 3-1 (140-85-1, +3.4u on the
season); no prop BET and the leans 11-8 (+0.2u); the user's 16 marked
bets 9-6 with one pair void (+1.0u): four game bets 4-0, two calls on the
game 1-1, two props 1-1, the same-game pairs 3-4.

The morning count of the 20th showed a side twenty apart on all nine
games (Nets +5.5 with 79% of the money on 22% of the bets), which is what
a count of a few early bets looks like; the count worth reading is the
last one before the tip.

### 9. The second night, 20 Nov

From the user's backup of 21 Nov (lab `money_night.py`). All nine games
carried the count of 5:44 pm Eastern, the second kept that day.

| Game (final) | Spread | Total | Moneyline |
| --- | --- | --- | --- |
| Hornets 97, Hawks 111 | Hawks -7.5, 70% on 66%: won | **under 219.5, 89% on 16%: won** | Hawks, 88% on 91%: won |
| Magic 113, Nets 111 | **Nets +6.5, 52% on 24%: won** | **under 224.5, 82% on 34%: won** | Magic, 91% on 93%: won |
| Pacers 119, Cavaliers 128 | Cavaliers -5.5, 74% on 71%: won | **over 234.5, 96% on 46%: won** | Pacers, 19% on 9%: lost |
| Raptors 105, Pistons 102 | Pistons -6.5, 94% on 78%: lost | **under 216.5, 91% on 38%: won** | Pistons, 92% on 91%: lost |
| Wizards 98, Bulls 94 | Bulls -2.5, 62% on 46%: lost | **over 238.5, 77% on 48%: lost** | **Wizards, 75% on 49%: won** |
| Pelicans 120, Thunder 126 | **Thunder -11.5, 96% on 65%: lost** | over 227.5, 92% on 74%: won | **Pelicans, 24% on 4%: lost** |
| Suns 111, Jazz 101 | Suns -4.5, 50% on 57%: won | **under 225.5, 63% on 23%: won** | Suns, 82% on 78%: won |
| Rockets 124, Nuggets 133 | **Rockets +1.5, 76% on 48%: lost** | **under 226.5, 74% on 24%: lost** | Rockets, 53% on 56%: lost |
| Kings 104, Lakers 106 | **Kings +14.5, 80% on 54%: won** | **over 229.5, 98% on 66%: lost** | **Kings, 68% on 8%: lost** |

The sides twenty or more apart went 8-7 (+0.4u): spreads 2-2, totals 5-3
(the unders 4-1, the overs 1-2), moneylines 1-2. Every market's named
side 15-12 (+0.2u). Two of the three moneyline sides in bold were long
dogs (Pelicans, Kings): a dog's share of the money runs past its share of
the bets whenever a few larger bets land on a long price, so a gap there
says less than the same gap on a spread or a total.

Two nights together: the sides twenty apart 10-8 (+1.3u), every named
side 24-15. Thirteen games; still a note.

The decision against the count, by the card's own sentence. The larger
bets with it, 2-1: the under 224.5 in Magic at Nets (won by half a point)
and the under 216 in Raptors at Pistons won, the under 227.5 in Rockets at
Nuggets lost by 29½. The larger bets on the other side, 1-2: the over
218.5 in Hornets at Hawks (89% of the money on the under; 208) and the
Bulls to win (75% of the money on the Wizards) lost, the Thunder to win
at -598 (76% of the money on 96% of the bets) won. No gap of twenty: the
Cavaliers and the Suns to win, both won. The first-half under in Kings at
Lakers won where the game's count had 98% of the money on the over 229.5;
the game ended 210. Over the two nights a full-game decision with the
larger bets on the other side is 1-3 and with them 2-1.

### 10. The third night, 21 Nov

From the user's backup of 22 Nov (lab `money_night.py`). Six games; the
early one (Bucks at 76ers) carried the count of 11:50 am Eastern, the
other five that of 3:20 pm.

| Game (final) | Spread | Total | Moneyline |
| --- | --- | --- | --- |
| Bucks 129, 76ers 132 | 76ers -10.5, 86% on 76%: lost | **over 228.5, 87% on 29%: won** | **Bucks, 76% on 9%: lost** |
| Trail Blazers 96, Knicks 97 | Knicks -3.5, 66% on 66%: lost | over 215.5, 79% on 72%: lost | Knicks, 95% on 79%: won |
| Clippers 100, Mavericks 110 | Mavericks -4.5, 93% on 81%: won | under 230.5, 52% on 36%: won | Mavericks, 99% on 89%: won |
| Grizzlies 95, Timberwolves 104 | Grizzlies +6.5, 65% on 58%: lost | **over 228.5, 97% on 69%: lost** | Timberwolves, 78% on 82%: won |
| Pelicans 91, Spurs 114 | Pelicans +18.5, 51% on 48%: lost | under 228.5, 50% on 33%: won | **Pelicans, 70% on 18%: lost** |
| Celtics 96, Kings 97 | Celtics -13.5, 90% on 83%: lost | over 217.5, 99% on 82%: lost | **Kings, 48% on 10%: won** |

The sides twenty or more apart went 2-3 (+3.4u, the Kings' price carrying
it): totals 1-1, moneylines 1-2 (three long dogs: the Kings won as a dog
of 13.5). Every market's named side 8-10 (+0.7u).

Three nights together: the sides twenty apart 12-11 (+4.7u), every named
side 32-25. Nineteen games; still a note.

The decision against the count. The larger bets with it, 0-1: the over
228.5 in Grizzlies at Timberwolves (97% of the money on 69% of the bets;
199), which the user took. The larger bets on the other side, 0-1: the
under 229.5 in Bucks at 76ers (87% of the money on the over on 29% of the
bets; 261). No gap of twenty, 4-0: the unders in Pelicans at Spurs and
Celtics at Kings, the Mavericks and the Knicks to win. Over the three
nights a full-game decision with the larger bets on the other side is 1-4
and with them 2-2.

## The night of 20 Nov: four stat lines, and where the picks leak

The user's backup of 21 Nov, graded (lab `grade_night.py`,
`night_page5.js` on the published page, `leans_night.py`,
`leans_season.py`, `leans_men.py`, `mins_gap.py`, `gap_picks.py`,
`mins_out.py`). Nothing in the model was changed.

### 1. The night

The decision as given went 6-3 (146-88-1, +4.2u on the season): the best
number 1-2 (the under 224.5 in Magic at Nets won at 224; the over 218.5
in Hornets at Hawks and the under 227.5 in Rockets at Nuggets lost), the
sheet's read 2-0, the likelier winner 3-1 (the Bulls lost at home).

The props had their worst night under the blend as it stands (from
5 Nov): the BET band 0-2, the leans 19-32, together 19-34, -20.4u; the
overs 4-14 (-11.5u), the unders 15-20 (-8.9u). The sixteen nights from
5 Nov now read 532-425 (+4.8u): the BET band 38-26 (+4.6u), the leans
494-399 (+0.3u). The picks under the levers as corrected on 13 Nov went
from 151-118 (-0.3u) to 170-152 (-20.7u).

The user's ten marked bets went 3-7 (-4.6u): the first-half under in
Kings at Lakers won; the calls on the game 1-3 (the under in Magic at
Nets won; the over in Hornets at Hawks, the Bulls to win and the under in
Rockets at Nuggets lost); the simulation's Pistons -7 lost; the props 1-2
(Michael Porter Jr. under 7.5 rebounds won with 4; Jakob Poeltl under 8.5
rebounds lost with 9 and Matas Buzelis over 1.5 assists lost with 1); a
three-leg ticket lost.

### 2. Four men

53 picks sat on 30 men. Four of them took 17 of the 34 losses:

| Man | Picks | What happened |
| --- | --- | --- |
| Alperen Sengun | unders 0-5 | 28 points, 11 rebounds, 10 assists in 36 minutes; the read 31.7, with a 14-minute game set aside (27.8 with it) |
| Sam Merrill | overs 0-5 | 25 minutes as read (23.6); 6 points |
| Alex Sarr | overs 0-3 | 20 minutes against a read of 27.9; three shots |
| Jakob Poeltl | unders 2-4, both BETs | 32 minutes against a read of 24.3 with Barrett, Leonard and Murray-Boyles out; 9 rebounds on 8.5, 12 rebounds and assists on 10.5 |

The other 26 men went 17-17. One pick a man (the one the page was surest
of) went 14-16 on the night, but that is no rule: from 5 Nov one a man by
that measure is 248-202 for -22.1u against +4.8u for every pick, because
the surest pick is the one at the shortest price.

Four of the fourteen losing overs were priced -110 to -101 and so were
already off the lists and out of the tickets by the rule of 15 Nov; that
watch reads 0-6. A man's picks are one stat line. The page's own chances
put par at 30.4 wins of the 53; nineteen is eleven under, close to two
standard deviations even if every man's picks landed or missed together
(the kindest reading), so a night due no more than once in thirty: worth
the look that follows.

### 3. Where the picks leak: the minutes

On the night the unders that lost were on men who played 5.0 minutes over
the read on average (20 picks); the unders that won, 0.7 over (15). Thirteen
picks sat on a man who played six or more minutes off the read: 3-10.

The same cut on every BET and LEAN from 5 Nov (957 picks), in hindsight:

| The man played | Unders | Overs | Together |
| --- | --- | --- | --- |
| within 4 minutes of the read | 177-111 (+27.1u) | 117-80 (+16.8u) | 294-191, 60.6% (+43.9u) |
| 4 or more against the pick | 62-114 (-64.2u) | 58-99 (-49.6u) | 120-213 (-113.8u) |
| 4 or more with the pick | 82-14 (+52.6u) | 36-7 (+22.0u) | 118-21 (+74.6u) |

When the minutes read holds, both sides win. And the miss is not even:
the man behind an over played 2.88 minutes under his read on average (397
picks; four or more under on 40% of them, four or more over on 11%), the
man behind an under 1.14 over his (560 picks; 31% against 17%), where
every man with a prop this season ran 0.64 under (2,882 man-nights, mean
absolute miss 4.37, as measured before). The page picks the over where
its minutes read is too high and the under where it is too low, more often
than chance: part of every disagreement with the book is the book knowing
the minutes better.

### 4. A pointer before the tip (first pass, not built)

Is the miss visible before the game? Two first looks on the backup.

The projection against the book's points line, a man once a night (2,873
man-nights): r -0.225 (t -12.4) between how far the projection sits over
the line and how far the man played over the read.

| Points projection against the line | Men | Played against the read | 4+ under · 4+ over |
| --- | --- | --- | --- |
| 20% or more under | 140 | +1.88 | 16% · 36% |
| 10 to 20% under | 259 | +0.70 | 19% · 26% |
| 0 to 10% under | 646 | +0.39 | 19% · 24% |
| 0 to 10% over | 706 | -0.44 | 23% · 20% |
| 10 to 20% over | 507 | -1.52 | 30% · 13% |
| 20 to 35% over | 404 | -2.33 | 33% · 10% |
| 35% or more over | 211 | -2.56 | 39% · 14% |

It is not a filter on the picks: from 5 Nov the unders whose projection
sat 15% or more under their own line still went 234-153, and the overs
ran 52 to 54% whatever the gap (lab `gap_picks.py`). What it could be is
a pull on the minutes read itself, toward the minutes the book's line
implies at his own rate.

Teammates newly out, on the three nights the row has kept the count
(18 to 20 Nov, 254 men): a starter with 25 or more minutes of teammates
newly out played 1.53 over his read (se 0.63, 79 men); with none newly
out, 0.10 under (44). Poeltl (38 minutes newly out, played 7.7 over),
Keegan Murray (30; 40 minutes against 27.6) and Daniss Jenkins (45; 39
against 33.8) were three of them on the night. Three nights and the same
men as the losses: a hint only.

### 5. On record, not built

- A starter's minutes when 25 or more minutes of teammates are newly out:
  to be measured on the four seasons of box scores (the minutes read as
  the rule gives it against the minutes played), then replayed on the
  graded nights, before anything is scored.
- The book's implied minutes as a pull on the read: the weight fitted
  walk-forward on this season's man-nights with a points line, then the
  replay. The past seasons hold no prop lines, so this one rests on the
  season in hand.
- The money read at about 150 games, as before.

## The expected five as a role, 21 Nov 2026

The user, told the morning's two pointers: "Yes start with the first one
bro", and while it ran: "You're awesome bro. find anything and everything
and let me know if you need anything from me to help". The first was a
starter's minutes when teammates are newly out.

### 1. The first one, measured: nothing there

Every game a rotation man played in four seasons with five behind him,
through `props_project` as the file stood, who sat read off who played
(lab `e2e7.py`, `e2e7_read.py`; 58,755 games). A man who started all of
his last five and starts tonight, by the regulars newly out against the
games his minutes are read from:

| Newly out | Games | Played against the read |
| --- | --- | --- |
| none | 11,746 | +0.08 |
| up to 15 mpg | 5,758 | +0.41 |
| 15 to 30 | 5,765 | +0.33 |
| 30 to 45 | 3,168 | +0.41 |
| 45 to 60 | 1,304 | +0.26 |
| 60 and more | 632 | -1.06 |
| 25 and more | 7,122 | +0.23 (t 3.4) |

By season at 25 and more: +0.49, +0.27, -0.11, +0.54. Guards +0.51,
forwards +0.21, centres 0.46 under the read. The lever on who is out
(13 Nov) already carries it; a third of a minute is left, and nothing to
build. The three nights of the morning's note (1.53 over on 79 men) were
the tail.

A correction to that note. It said the book's line had Poeltl near 30
minutes. That was BetMGM's 8.5 rebounds, the carded line; the middle of
the seven books was 7.5, about 27 minutes at his rate, and the consensus
lever had already taken 3.7 points off that under.

### 2. What the same games showed: the role

Poeltl had started three of his last five and RotoWire's expected five
had him starting. The run reads a man's games in tonight's role only when
the five is CONFIRMED; under an expected five it reads his games of any
kind. That was measured on 15 Nov with 139 men and left, the mix reading
the chance worse on the nights then in hand. With 25 nights:

The expected five's record (2,489 men-nights under an expected five, 26
Oct to 20 Nov, against who started; lab `exp_role.py`):

| It said | His starts in his last five | Men | Right |
| --- | --- | --- | --- |
| starts | all five | 1,217 | 98.4% |
| starts | three or four | 103 | 80.6% |
| starts | one or two | 69 | 76.8% |
| starts | none | 21 | 71.4% |
| bench | none | 329 | 94.2% |
| bench | one or two | 142 | 81.7% |
| bench | three or four | 39 | 61.5% |
| bench | all five | 10 | 10.0% |

A new role named: 441, right on 340 (77.1%); to start 231 (79.7%), to
the bench 210 (74.3%).

The minutes of a man told he starts in a role he has not had in all his
last five, mixed at w between the read as it stood and the path the run
takes when the five is confirmed (his games as a starter, the role's own
lever on who is out, the script and the top). Four seasons, each game
counted by how often the expected five names such a man a starter (of
those who then started 44, 67 and 85% by none, one or two and three or
four starts; of those who did not 2, 12 and 45%); and the 24 graded
nights through the run itself. He played less the read / the mean miss:

| | w = 0 | 0.3 | 0.5 | 0.7 | 1.0 |
| --- | --- | --- | --- | --- | --- |
| Four seasons, started none | +3.32 / 6.14 | +1.68 / 5.64 | +0.60 / 5.55 | -0.49 / 5.66 | -2.13 / 6.16 |
| started one or two | +2.09 / 5.53 | +0.89 / 5.31 | +0.09 / 5.31 | -0.72 / 5.42 | -1.92 / 5.77 |
| three or four, his last game a start | +0.90 / 5.02 | +0.36 / 4.92 | -0.01 / 4.89 | -0.37 / 4.90 | -0.92 / 4.97 |
| three or four, his last game off the bench | -0.74 / 5.05 | -1.65 / 5.26 | -2.26 / 5.50 | -2.86 / 5.80 | -3.77 / 6.34 |
| Graded nights, started none (21 men) | +3.50 / 5.06 | +1.98 / 4.66 | +0.96 / 4.81 | -0.05 / 5.07 | -1.57 / 5.78 |
| started one or two (69) | +4.67 / 5.92 | +3.49 / 5.10 | +2.69 / 4.71 | +1.90 / 4.41 | +0.71 / 4.32 |
| three or four, last game a start (89) | +1.24 / 4.80 | +0.63 / 4.72 | +0.22 / 4.70 | -0.19 / 4.72 | -0.81 / 4.78 |
| three or four, last game off the bench (14) | +2.02 / 4.71 | +1.59 / 4.63 | +1.30 / 4.65 | +1.01 / 4.73 | +0.57 / 4.84 |

The four seasons take the expected five's misses as falling at random
among such men, which is hard on the mix (a man it names wrongly is
nearer a starter than the average bench man: on the nights the role read
ran 4.0 over what such a man played, not the six or seven of the
seasons). The nights are 193 men. Both are better at a half than as it
stood, in the bias and in the miss; past a half the seasons turn.

To the bench the same mix measured nothing: a man who started none of
his last five and is not in the expected five played 0.02 under the read
(329 men; the seasons 0.44 under, which half the confirmed five's 0.96
would level and leave the miss at 4.62). One who started one or two and
came off the bench in his last game played 0.85 under (104 men; on the
seasons every man told the bench after one or two starts, 0.77): small,
the miss unmoved, on record.

### 3. The rule

`PROPS_EXPECTED_START = 0.5`, `PROPS_EXPECTED_FEW = 2` (slate.py,
`props_project`, after the top of the minutes). RotoWire's EXPECTED five
has him starting; five games or more behind him this season; he has not
started all of his last five; and either he started two or fewer of
them, or three or four with his last game a start. Then his minutes are
read half way from the read above (his games of any kind through every
lever) to the minutes of the same call with the five taken as confirmed.
The row keeps `mix` {w, any, role, dmin, games, how}, a part `mix` ("The
expected five: his games as a starter") and a why line; the levers' mark
is 5. A confirmed five, a man told he is on the bench, a starter all
along, under five games, and a run with no five named read as before.

### 4. Before and after, row for row

Four seasons through the file before and after (lab `e2e8_read.py`;
64,108 games, five reads of each): only the read "told he starts by an
expected five" moves, and only for the two kinds (24,809 of 25,008 games
of the first, 3,002 of 3,090 of the second; the rest by under a twentieth
of a minute). Counted as the expected five names them:

| | Before | After | By season, the miss |
| --- | --- | --- | --- |
| Started two or fewer | +2.45 / 5.72 | +0.23 / 5.39 | 5.97 5.76 5.52 5.19 to 5.67 5.38 5.21 5.04 |
| Three or four, last game a start | +0.89 / 5.03 | -0.03 / 4.90 | 5.12 4.99 5.01 4.91 to 5.03 4.86 4.85 4.84 |
| Every man told he starts | +0.38 / 4.38 | +0.10 / 4.34 | |

The 24 graded nights, every row re-projected by the file before and
after with the row's own line, prices, books, spread, role and report
(lab `replay_role22.py`, `replay22_read.py`; 16,052 rows): 586 of 587
rows of the first kind and 602 of 610 of the second change, two rows of a
man with both an expected and a confirmed run, and nothing else (0 of
2,877 told the bench, 0 of 9,291 starters all along, 0 of 2,347 under
five games, 0 of 87 with the last game off the bench).

| | Before | After |
| --- | --- | --- |
| Minutes, started two or fewer (90 men) | +4.40 / 5.72 | +2.28 / 4.73 |
| first 12 nights (36) | +2.49 / 4.33 | +0.54 / 4.47 |
| last 12 nights (54) | +5.67 / 6.64 | +3.44 / 4.90 |
| Minutes, three or four, last game a start (89) | +1.24 / 4.80 | +0.22 / 4.70 |
| Minutes, every man with a prop (2,308) | +0.32 / 4.213 | +0.20 / 4.171 |
| What they did against the projection, the first kind | 19.4% over it | 10.3% over |
| the second kind | 2.9% over | 0.7% under |
| The over's chance by the model, the first kind (it landed 49.2%) | 39.0% | 44.7% |
| Brier, the blend, the first kind (the book 0.24388) | 0.24415 | 0.24284 |
| Brier, the blend, the second kind (the book 0.24928) | 0.24883 | 0.24906 |
| Brier, the blend, every row (the book 0.24797) | 0.24785 | 0.24781 |
| The model's earned share, every row | 0.142 | 0.156 |
| from 5 Nov | 0.148 | 0.181 |
| The BET and LEAN picks, every night | 783-674, -53.3u | 730-623, -46.8u |
| one a man a night | 373-310, -34.0u | 363-295, -26.9u |
| from 5 Nov | 465-381, -13.3u | 434-336, +5.9u |

### 5. What it does not do

It does not win back 20 Nov: that night replays two units worse with the
mix (30-41 to 25-39). Night by night the picks are better on nine nights
and worse on nine; six and a half units over 24 nights is no measure.
What is measured is the minutes and the projection on a tenth of the
men, who carry a fifth of the picks: the read was low on them every
season and on both halves of the nights, and their unders came from it
(on the first kind the model said the over 39% of the time where it
landed 49%). On the first twelve nights the miss on the first kind is a
tenth of a minute worse with the mix and the bias two minutes better.

### 6. Checked

- slate.py's self-test: 323 checks, one new ("the expected five as a
  role": the half way, the part and the mark, the why line, the two
  kinds, and the six cases read as before), three marks moved to 5, the
  role check's expected-five clause moved to the new check.
- 16 broken copies of slate.py (the weight, the two-or-fewer line, five
  games, the bench, any source, the sign, the part, the mark, the last
  game either way, the base read for the role path, the rounded minutes,
  the levers' mark, the threshold, the part's rate, the minutes not
  added): each fails the self-test, the control passes (lab
  `mk_mix_mutants.py`). One change is no change and is off the list: the
  role read's own guard, since a confirmed path with no role read is the
  same path.
- The row-for-row replays above: nothing outside the rule moves.
- The page (v175): `mix` kept off the file and through the trim; a line
  of its own on the card and the panel ("Minutes: RotoWire's expected
  five has him starting ... the read sits half way between: +4.6
  minutes"); the mix a lever in the tally and among those that take the
  start to the projection, not inside the start; a record tile, "The
  expected five as a role (scored from 21 Nov 2026)", drawn from the
  first such man graded: the BET and LEAN picks on such men by side, and
  what the men played against the read and against the read without the
  mix. Harness 1,374 checks (80 cases), three new; 22 broken copies of
  the page each fail the new block, the control passes (lab
  `mk_mixpage_mutants.py`).

### 7. On record

- Told he is on the bench having started one or two, his last game off
  the bench: 0.85 under the read on 104 men, 0.77 on the seasons; small.
- A starter all along with any regular newly out: a third of a minute
  over the read (t 4 to 6 in each bucket); 60 mpg and more newly out, a
  minute under. Too small to score.
- The weight: the nights lean past a half (0.7: 1.45 over and 4.57 on
  the first kind), the seasons turn there. To read again at fifty nights.

## The sweep: "find anything and everything", 21 Nov 2026

With the lever built, the rest of the props were swept for what else
leaks: the book's own price against what happened, what the model's lean
earns, and where the picks pay. Errors here are by resampling whole
nights (2,000 to 3,000 draws): a man's eight markets and a night's games
move together, and read row by row the same figures looked three times
as sure (lab `sweep1.py` to `sweep4.py`, `shade_wf.py`, `homefav_min.py`,
`home_gap.py`). Nothing in this section is built.

### 1. The book's own price, no model in it

Every graded prop on the backup, 31 nights (20 Oct to 20 Nov; 18,742
with pushes and voids out), the carded book's two prices with the hold
(7.0% on average) taken out:

| | Props | Over landed | The price says | Gap | Every under | Every over |
| --- | --- | --- | --- | --- | --- | --- |
| Every prop | 18,742 | 47.4% | 49.6% | -2.2 (±0.6) | -2.4% a bet (±1.1) | -10.8% |
| At home | 9,303 | 46.0% | 49.7% | -3.7 (±0.8) | +0.3% (±1.5) | -13.5% |
| On the road | 9,439 | 48.7% | 49.5% | -0.8 (±1.0) | -5.0% (±1.9) | -8.2% |
| At home, favoured by 3.5 or more | 4,395 | 44.8% | 49.7% | -4.8 (±0.8) | +2.5% (±1.6) | -15.7% |
| At home, a dog of 3.5 or more | 2,789 | 47.5% | 49.7% | -2.2 (±1.9) | -2.3% (±3.5) | -10.6% |
| On the road, favoured by 3.5 or more | 3,191 | 47.8% | 49.4% | -1.6 (±1.8) | -3.6% (±3.3) | -9.6% |
| On the road, a dog of 3.5 or more | 4,107 | 50.2% | 49.6% | +0.6 (±1.8) | -7.8% (±3.3) | -5.6% |

By thirds of the nights the gap at home is -3.5, -4.8 and -2.5 and on
the road -1.6, -2.2 and +0.9: home under road each time. By the spread
alone: a favourite of 7.5 or more -4.0 (±1.2), a dog of 3.5 to 7.5 +0.1.
By market: points + rebounds -4.0 (±0.9), the three together -3.4,
points + assists -2.9, points -2.4, rebounds -1.8, assists -1.1 (±1.0),
threes -0.7 (±0.8). By the under's own price the gap is level, -1.3 to
-2.7 from -200 to plus money. A man read under 22 minutes -4.4 (±1.7),
off the bench -5.2; read 22 to 26, +0.3.

So the over is the public's side and the books lean every line to it by
two points, as measured on 5 Nov; what is new is where. On a home
favourite's man the under has paid with no model at all, and on a road
dog's man the price is fair and the under gives the whole hold back.

### 2. Why home and road

Each man his own control (three games or more each way, ten minutes or
more), what he does a minute at home against on the road:

| Season | Points | Rebounds | Assists | Threes |
| --- | --- | --- | --- | --- |
| 2023-24 | +1.8% | +2.0% | +3.8% | +2.3% |
| 2024-25 | +1.6% | +0.7% | +3.1% | +4.0% |
| 2025-26 | +1.2% | +0.1% | +1.7% | +2.9% |
| 2026-27, 235 games | 0.0% (±1.4) | -1.6% (±2.3) | +2.3% (±2.9) | -1.8% (±4.1) |

The home side has won 50.2% of this season's games by 1.1 points. The
home edge has been falling for three seasons and has not shown this one;
the books' lines and the run's own home and road lever (+0.7% points,
+1.1% assists, +1.6% threes at home, measured on the three seasons
before) both still carry it. On the 24 graded nights as the file stands,
at home men did what was projected to the tenth of a percent and on the
road 2.9% more; a road dog's starters 4.7% more, the model saying the
over 45.9% of the time where it landed 51.4% (±2.1).

One more piece from the four seasons, the role known (lab
`homefav_min.py`): the game script cuts a starter's minutes by the
expected margin whichever side he is on, and a big dog's starters played
over the read, 0.93 minutes at home and 0.54 on the road for a dog of 8
or more (t 6.1 and 5.6), 0.33 and 0.24 for a dog of 3.5 to 7.5; a
favourite of 7.5 or more 0.15 under at home and 0.26 over on the road.

### 3. A shade by class, walk-forward: not built

The gap of each class (home or road, favoured by 3.5 or more or not)
measured on the nights before each night, shrunk to the pooled figure,
read onto the book's chance; the blend, the side and the band drawn as
the run draws them; 19 nights from 1 Nov:

| | BET band | LEAN band |
| --- | --- | --- |
| As it stands | 35-24, +2.5u | 500-399, -6.7u |
| One shade for every prop | 257-209, -14.0u | 2,131-1,818, -31.8u |
| A shade for each class | 297-250, -21.0u | 2,113-1,793, -21.4u |
| Home favourites' men only, their gap over the rest's | 59-41, +2.9u | 663-511, +22.7u |

The blanket shade is what came off on 5 Nov, and for the same reason:
the under's price eats it. Read on home favourites' men alone it took
their picks from 125-105 (-6.0u) to 312-234 (+23.7u; the leans +4.2% a
pick, ±3.1). Not built: nineteen nights, a class drawn after the look,
and a season whose home edge may come back. It is the first thing to
read again at fifty nights.

### 4. What the model's lean earns

The share of the model's gap from the book's chance that the results
bear out (the blend gives it a fifth), the 24 nights as the file stands:
every row +0.156 (±0.079). Where the model leans under +0.215 (±0.092),
where it leans over -0.031 (±0.132), and by 0 to 5 points over -0.97
(±0.39), which is the books' own lean and not the model's. Rebounds
+0.401 (±0.088), threes +0.018 (±0.164), the rest +0.09 to +0.16. Under
five games behind him -0.109 (±0.195), nearly all of it the season's
first fortnight. By
thirds of the nights +0.12, +0.41 and +0.02. A fifth stands; nothing
here is three errors from it.

### 5. The picks by class

The BET and LEAN picks of the 24 nights as the file stands, a unit a
pick: 730-623, -46.8u, -3.5% a pick (±3.7).

| | Record | A pick |
| --- | --- | --- |
| The BET band | 57-35, +7.4u | +8.0% (±12.7) |
| The LEAN band | 673-588, -54.1u | -4.3% (±4.0) |
| A man with under five games behind him | 153-184, -59.9u | -17.8% (±7.2) |
| Five or more | 577-439, +13.1u | +1.3% (±4.1) |
| Unders, rebounds | 65-39, +7.2u | +6.9% (±6.5) |
| Unders, points and the points combinations | 387-337, -5.5u | -0.8% (±4.9) |
| Unders, assists | 59-50, -9.3u | -8.5% (±6.6) |
| Unders, threes | 45-36, -11.8u | -14.5% (±8.6) |
| Unders priced -140 or shorter | 144-101, -14.7u | -6.0% (±4.4) |
| Unders priced -139 to -111 | 354-269, +24.1u | +3.9% (±4.2) |
| Unders priced -110 or longer | 116-145, -35.2u | -13.5% (±8.1) |
| The sheet says 62% or more | 126-85, -15.5u | -7.4% (±4.7) |

The whole replayed loss is the season's first fortnight, on men it had
barely shown. The leans are not bets: the band is everything with an edge above
nought and it has paid the hold back and no more. The picks the sheet is
surest of are the heaviest prices, on threes and assists, and they have
landed 59.7% where it said 66.1%: that is why the tickets by best chance
stand 8-27 at two legs and 2-19 at three, and they should not be played.

### 6. On record, in the order worth doing

1. The tell on a prop by home and road beside the favourite's (shown,
   not scored): a home favourite's man, a road dog's man.
2. The game script by side: a dog's starter is cut as a favourite's is,
   and on four seasons he played over the read. To be measured with the
   real spreads and replayed.
3. The home and road lever against this season: half the 2.9% the road
   men ran over the projection is that lever if the season stays level.
4. No pick on a man with under five games this season behind him: the
   first fortnight's picks on such men lost 18% a pick. Late in a season it is the
   man back from a long absence and the call-up.
5. Threes and assists unders at the heaviest prices, and the under
   priced -110 or longer: both on the watch tiles already.
6. The shade for home favourites' men, at fifty nights.

## The home and road chip, 21 Nov 2026

The user, told where the book's price had been off (the sweep, section 2):
"Go bro, start with the chip". Page v176. Nothing in the model changed.

### 1. What it is

Each prop's card and panel now carries a chip that says where the man
stands tonight and what the sheet's side has done there with no model in
it:

> On the road, a dog by 6.5 · with no model the under on a road dog's man
> has landed 49.8% against a fair price of 50.4% (-0.7, the error 1.8,
> 4255 props on 31 nights): -7.9% a bet, the over -5.4%

Six classes: at home or on the road, and his club favoured by 3.5 or
more, a dog by as much, or in a game inside 3.5 (a club favoured by 3.5 to
the dot is a favourite and its opponent a dog). The pool is every graded
prop on the page with both prices, a spread and a result off the line. The
fair chance is the two prices with the hold taken out. The error is by
night: a night's props move together, so each night's sum of (landed less
fair) is one draw and the spread of those sums across nights gives the
error.

The colour:

- **green** where the price has leaned against the other side by two
  errors or more AND this side has paid at its prices;
- **red** where it has leaned against this side by two errors or more;
- no colour between, which is also where a side has the lean and has not
  paid (the under on a home dog's man at -130 a side in the test).

Nothing is drawn under 300 graded props of the class or under five
nights, or where the game has no spread. Shown, not scored: it moves no
chance and no band. It reads in the tells filter as a tell (the green and
the red views), and it keeps no leg out of a ticket: the red-tell rule of
the tickets excepts it, because it is the book's price by class and not a
verdict on the leg.

### 2. What it reads on the backup of 21 Nov

| His club | Props | The over against its fair price | Every under | Every over |
| --- | --- | --- | --- | --- |
| At home, favoured by 3.5+ | 4,531 | 45.0% v 49.7%: -4.7 (the error 0.9) | +2.1% a bet | -15.4% |
| At home, inside 3.5 | 2,172 | -3.0 (1.5) | -1.1% | -12.2% |
| At home, a dog by 3.5+ | 2,867 | -1.9 (1.9) | -2.9% | -9.9% |
| On the road, favoured by 3.5+ | 3,256 | -1.7 (1.8) | -3.4% | -9.7% |
| On the road, inside 3.5 | 2,156 | -2.3 (2.0) | -2.3% | -10.8% |
| On the road, a dog by 3.5+ | 4,255 | +0.7 (1.8) | -7.9% | -5.4% |

So the chip is green on the under of a home favourite's man and red on
his over (2,491-2,040 and +97.4u on every under there); red on the over of
a home man in a game inside 3.5 (two errors under, and it lost 12%); and
plain everywhere else. On a road dog's man the price is fair and the
under has lost its hold and more (2,117-2,138, -337.9u).

The twelve best cards of 20 Nov under it: nine unders with no colour,
one green (Okongwu under 3.5 assists, at home favoured by 7.5: won) and
two red overs (Buzelis over 1.5 assists, lost; Mara over 1.5 assists,
won). Both BETs that lost that night were Poeltl's unders, "on the road, a
dog by 6.5": the class where every under has lost 7.9% a bet. The chip
would not have coloured them; it would have said in words that nothing
was on that side.

### 3. Where it shows

- The best cards and the panel, with the other tells.
- The tells filter on the table: a green chip and no red, or a red chip.
- The record: "A home favourite's man (3.5+), every under with no model
  (shown, not scored)" with every class at the minimum in its note, and
  "A road dog's man (3.5+), every under with no model". They read off the
  same pool as the chip and move as nights are graded.

### 4. What it is not

It is the season to date, read live. The season has shown no home edge
(a man has done no more a minute at home than on the road; the home side
has won half the games) while the books' lines still carry one, and that
is the whole of the home favourite's under. If the edge comes back, or the
books take it out, the gap closes and the chip loses its colour by
itself. The class was drawn after the look, and a home favourite's under
at +2.1% a bet is thin against its own error. It is a reason to prefer one
side of a prop the sheet already likes, not a bet by itself.

### 5. Tests

Three checks in the harness (1,377 in all, every one passing): the chip's
words and colour by class off a built record of six nights (green, red,
plain on a fair price, plain on a side that has the lean and has not
paid; nothing under 300 props, under five nights or with no spread; 3.5
to the dot); the tells filter and the ticket that keeps a red-chipped leg;
the record's two tiles and their note, and the same reading after the
early nights are trimmed. 38 broken copies of the page (one change each:
the minimum, the nights, the line, home for road, the sign of the gap, the
units, the error's two halves, the ticket's exception and so on) each fail
a check; the untouched copy passes all three.

## The game script by side, and the scripts already in his read: measured, built, replayed, left (21 Nov 2026)

The sweep's second item: "a dog's starter is cut as a favourite's is,
and on four seasons he played over the read". It was measured, a second
and larger effect was found beside it, both were built into slate.py and
tested, and the replay of the graded nights said the picks get worse. It
is **not in the file**: slate.py stands as it stood after the expected
five. This section is the record, so the work need not be done twice.

Lab: `script_side.py`, `script_side2.py`, `script_side3.py`,
`script_real.py`, `script_win.py`, `script_win2.py`, `script_win3.py`,
`script_final.py`, `e2e9.py`, `e2e9_read.py`, `e2e9_med.py`, `e2e10.py`,
`e2e10_read.py`, `replay_role23.py`, `replay23_read.py`,
`replay23_var.py`, `replay23_follow.py`, `replay23_dropped.py`,
`sweep_read.py`.

### 1. What was measured: the minutes

Every game started by a man who had started all of his last five, the
minutes he played against the run's read with its script taken out, the
errors by club-night.

**Tonight's script by side.** 17,461 starter-games against the closing
spread (2024-25 to 2026-27). The run reads one slope for every starter:
0.187 minutes off a point of the spread's expected margin over the
season's 11.8. Fitted as one level at a pick'em and a slope a side:

| | Fitted | The error |
| --- | --- | --- |
| At a pick'em | +0.58 minutes (the run: +0.34) | 0.07 |
| A favourite's starter, a point of expected margin over a pick'em's | -0.313 | 0.03 |
| A dog's starter | -0.143 | 0.03 |
| The gap between the two | 0.170 | 95% of 300 draws 0.095 to 0.244 |

The same way in each of the three seasons, and on the ratings' own
spread in each of four. As the run reads it:

| His club | Starter-games | Played against the read |
| --- | --- | --- |
| Favoured by 12.5 or more | 1,460 | -0.67 (±0.20) |
| Favoured by 8.5 to 12 | 2,017 | -0.01 (±0.16) |
| Favoured by 4 to 8 | 3,276 | +0.20 (±0.12) |
| Inside 3.5 | 4,292 | +0.20 (±0.11) |
| A dog of 3.5 to 7.5 | 3,569 | +0.40 (±0.12) |
| A dog of 8 to 11.5 | 1,685 | +0.30 (±0.17) |
| A dog of 12 or more | 1,168 | +0.50 (±0.21) |

By how the game ends the sitting is even (won by 25 or more -4.2 minutes,
lost by 25 or more -3.9), so the gap is not a coach's habit; it stays
when the club's own recent margins are put beside it. On the 24 graded
nights a dog's starter (3.5+) played 0.58 over the read (±0.24) and a
favourite's 0.17 (±0.25): the gap 0.41, over nought in 96% of 3,000
draws of the nights.

**The scripts already in his read.** His minutes are read from his last
ten games, the recent ones counting most, so the scripts of those games
sit in the read. Over the games of the read, with the read's own weights,
the size of his club's final margin averages 12.75 (sd 3.9). A point over
that is **+0.153 minutes tonight** (the error 0.010; 28,378 starter-games
of four seasons; by season +0.186, +0.164, +0.120, +0.166; on the graded
nights +0.156, the error 0.055 by night).

| The size of the final margin in his read | Starter-games | Played against the read with no script |
| --- | --- | --- |
| Under 8 | 2,691 | -0.81 (±0.14) |
| 8 to 10 | 4,590 | -0.37 (±0.10) |
| 10 to 12 | 5,975 | -0.05 (±0.09) |
| 12 to 14 | 5,505 | +0.28 (±0.09) |
| 14 to 16 | 4,052 | +0.50 (±0.10) |
| 16 to 19 | 3,602 | +0.73 (±0.12) |
| 19 and up | 1,963 | +1.61 (±0.14) |

A man coming off close games has minutes in his read he will not see
again; a man coming off routs has given minutes up. It is the games he
started that carry it (0.154 a point on them, nothing on his games off
the bench; 0.117 ±0.028 on the starts of a man who started one to four
of five). The bench runs 0.04 a point the other way (0.11 for a man read
under 18 minutes, nothing for one read 24 or more).

Each form fitted on the other seasons and read on the one left out
(17,461 games): the run's script 4.034 minutes of mean miss, a slope a
side 4.019, a slope a side with the read's games 3.998. The season with
no closing spreads, held out whole: 4.231 to 4.167.

### 2. What was built

In slate.py, and taken out again:

    minutes = +0.6 - k x (expected margin - 10.0) + 0.15 x R
    k = 0.33 for a favourite's starter, 0.18 for a dog's
    R = the sum over the STARTS in his read of
        weight x (size of the final margin - 12.75), over the read's whole weight;
        nothing with under five games carrying a margin

The expected margin at a pick'em is 10.0; the read's weights are the
minutes read's own (a game set aside counts nothing; a role read brings
its own games and the flat number's weight). The spread helper carried
the number itself so the lever could read the side. Selftest 324 checks.
The change is kept as `slate/unbuilt/props-script-second-pass.patch`
(it applies to slate.py as committed on 21 Nov: `git apply
slate/unbuilt/props-script-second-pass.patch` from `totals-model`), so
the replay at fifty nights starts from it.

### 3. Through the file: the minutes got better

Four seasons, row for row, the closing spread where held (lab `e2e9`):
38,192 man-games of men who start, the read changed on 35,382; the
bench's 24,688 rows not at all.

| | Before (bias / mean miss / rms) | After | The mean miss |
| --- | --- | --- | --- |
| Every starter | +0.53 / 4.306 / 5.645 | +0.40 / 4.258 / 5.601 | -0.048 (±0.004) |
| 2023-24 | 4.436 | 4.387 | -0.049 |
| 2024-25 | 4.274 | 4.221 | -0.053 |
| 2025-26 | 4.220 | 4.179 | -0.041 |
| 2026-27 | 4.232 | 4.187 | -0.045 |
| Favoured by 12.5 or more | -0.37 / 4.220 | +0.16 / 4.201 | -0.019 |
| A dog of 12 or more | +1.21 / 4.755 | +0.71 / 4.671 | -0.084 |
| His read made of lopsided games | +1.22 / 4.372 | +0.29 / 4.166 | -0.205 |
| His read made of close games | -0.41 / 4.079 | +0.12 / 4.116 | +0.037 |

The root mean square is better in every class. The last row's mean miss
is worse because the misses are lopsided (a man leaves hurt, a rout);
what the chance needs of the read is the same middle miss in every class,
since one shift serves every man, and the classes' middle misses stood
0.50 minutes apart before and 0.18 after. The read moves a minute or
more on 11% of starters.

The graded nights' starters: +0.29 / 4.085 to +0.07 / 4.040; better on
17 nights of 24.

### 4. The stat: it follows one piece and not the other

Four seasons, points, rebounds and assists projected for every starter
before and after (lab `e2e10`; that replay has no defence or pace lever
in it). What he did less the old projection, on how far the projection
moved: one says the stat follows the change in full, nought not at all.

| | Points | Rebounds | Assists |
| --- | --- | --- | --- |
| The whole change | +0.85 (±0.12) | +0.63 (±0.14) | +0.43 (±0.17) |
| The games of his read | +1.46 (±0.13) | +1.22 (±0.16) | +1.07 (±0.19) |
| Tonight's side | -1.49 (±0.23) | -1.52 (±0.29) | -2.22 (±0.35) |

The read's games carry into the stat in full and more, every season.
The side goes the other way: the starter of a club favoured by 8 or more
plays fewer minutes and scores 4.8% MORE than projected, because his club
is scoring on a weak opponent; with no defence lever in that replay the
side stands in for the opponent. The minutes are right and the stat does
not follow them.

### 5. The graded nights: the picks got worse

24 nights, 16,052 graded props, every row projected again by the file
before and after (lab `replay_role23.py`).

| | Before | After |
| --- | --- | --- |
| Starters' minutes (bias / mean miss) | +0.29 / 4.085 | +0.07 / 4.040 |
| Actual over projection | +1.43% | +0.83% |
| The blend's Brier (the book 0.24797) | 0.24781 | 0.24786 |
| The model's lean earns | 0.156 | 0.141 |
| BET and LEAN picks | 730-623, -46.8u | 670-612, -87.7u |
| From 5 Nov | 434-336, +5.9u | 395-340, -31.4u |
| The BET band | 57-35, +7.4u | 49-35, +1.6u |

A pick's return 3.4 points worse (nights resampled 3,000 times: 95% -7.7
to +0.3; better in 3% of draws). Better on 11 nights, worse on 12.

Taken apart (the first row a check that the old numbers come back):

| | Minutes | Brier | Earned | Picks |
| --- | --- | --- | --- | --- |
| The old script through the new code | 4.085 | 0.24781 | 0.156 | 730-623, -46.8u |
| A slope a side, +0.6 at a pick'em | 4.071 | 0.24780 | 0.161 | 699-611, -62.3u |
| A slope a side, the old +0.34 | 4.101 | 0.24777 | 0.167 | 769-654, -44.9u |
| The read's games alone | 4.051 | 0.24787 | 0.137 | 687-617, -77.6u |
| Both, the old +0.34 | 4.069 | 0.24783 | 0.150 | 734-640, -61.2u |
| Both, +0.6 (as built) | 4.040 | 0.24786 | 0.141 | 670-612, -87.7u |

No form helps the picks and the minutes together. The one that holds the
picks (the side's slopes at the old level) makes the minutes worse: it is
a lean toward the under, not a better read.

What the change gives up and takes on:

| | Rows | Record | The men played |
| --- | --- | --- | --- |
| Unders given up | 161, on 117 men | 105-56, +33.0u | 1.09 over the old read, 0.19 over the new |
| Overs taken on | 53 | 20-33, -17.3u | 1.10 UNDER the old read |
| Unders taken on | 46 | 28-18, +5.8u | 0.22 under the old read |
| Overs given up | 9 | 3-6 | |

The unders given up are men coming off lopsided games (81-38 of them).
The fix was right about their minutes: they played a minute more than
the old read. They went under all the same. Five nights carry it (53-4
on 30 Oct, 31 Oct, 11 Nov, 18 Nov and 19 Nov; 52-52 on the other
eighteen), so on 24 nights this is a strong hint and not a proof.

### 6. Why: the book's price leans the same way the old read errs

With no model, every graded prop on a starter with both prices (lab
`sweep_read.py`; 21 nights that have five games behind the man; the
errors by night):

| A starter whose read's games ran | Props | The over against its fair price | Every under | Every over |
| --- | --- | --- | --- | --- |
| Over the league's size (lopsided) | 5,527 | 46.2% v 49.7%: -3.5 (±0.9) | +0.0% a bet | -13.2% |
| Under it (close) | 5,210 | 50.1% v 49.7%: +0.4 (±1.5) | -7.2% (±2.8) | -5.8% |
| Lopsided, his club not favoured by 3.5 | 3,378 | -4.4 (±1.3) | +1.7% | -14.9% |
| Close, his club not favoured by 3.5 | 2,809 | 53.2% v 49.8%: +3.4 (±1.9) | -12.8% (±3.5) | +0.1% |
| Lopsided, favoured by 3.5 or more | 2,149 | -2.1 (±1.3) | -2.6% | -10.5% |
| Close, favoured by 3.5 or more | 2,401 | -3.2 (±1.7) | -0.6% | -12.7% |

The book's line on a starter coming off routs has been too high: his
over lands 3.5 points under its fair price. The run's read of his
minutes is too LOW (he plays a minute more than it says), so the run sat
under the book's number and called the under, and the under was right
for a reason the run did not know. Mend the read and the run agrees with
the book, the under is not called, and what is called in its place is an
over at a price that loses 13% a bet. On a starter of a club that is not
favoured the two classes stand 7.8 points of chance apart (the error
2.3): coming off close games his over has landed 53.2% and every under
has lost 12.8% a bet.

So the run's unders have been earning partly from a read that is wrong
in the book's direction. That is worth knowing by itself: an accurate
projection does not earn at these prices, because the over is priced two
points over its chance on every prop (5 Nov, and the sweep), and what
earns is disagreeing with the book where the book leans.

### 7. The decision, and what is on record

Not built. The rule of this sheet is that a lever goes in when the
replay of the graded nights does not get worse, and here it gets worse
on the picks (3.4 points a pick, 97% of draws) while the Brier does not
move. The minutes finding is sound and it stays measured; the file
stands as it did.

On record:

1. The game script's second pass (section 2, the constants as fitted),
   to be replayed again at fifty graded nights. It can go in when the
   over's standing shortfall is in the chance the picks are read
   against, so that a truer read is not turned into overs that lose.
2. A tell beside the home and road chip (shown, not scored): what a
   starter's recent games were, with the over's rate against its fair
   price in his class read live. The under on a starter of a club not
   favoured who comes off close games has lost 12.8% a bet with no
   model; four cells drawn after the look, 21 nights.
3. The side's slope against the stat with the defence and pace levers
   in the replay: on four seasons the starter of a club favoured by 8 or
   more scores 4.8% more than projected, which may be a lever the
   defence table does not carry in full.
4. The level: a man told he starts plays 0.29 minutes over the read on
   the graded nights (±0.21) and 0.25 on four seasons.

## The night of 21 Nov: the chip's first night

The user's backup of 22 Nov, graded (lab `grade_night.py`,
`night_page5.js` on the published page, `money_night.py`,
`chip_night.py`, `picks_men.py`, `why_men.py`; the six finals checked
against ESPN's scoreboard, two of them 96-97 by coincidence). Nothing in
the model was changed.

### 1. The night

The decision as given went 4-2 (150-90-1, +5.2u on the season): the best
number 0-2 (the under 229.5 in Bucks at 76ers lost at 261, the over 228.5
in Grizzlies at Timberwolves at 199: both by thirty points, where the
number was a point better than the middle of the books), the sheet's read
2-0 (the unders in Pelicans at Spurs, 205, and Celtics at Kings, 193),
the likelier winner 2-0 (the Mavericks and the Knicks). The likeliest
side on each game went 5-1; the Celtics lost at -800.

The user marked one bet, the over 228.5 in Grizzlies at Timberwolves at
-115: lost. The calls on the game taken stand 8-6 (+1.2u).

The props: no BET. The leans 16-17, -2.8u; from 5 Nov the BET band 38-26
(+4.6u) and the leans 510-416 (-2.6u). The four overs priced -110 to -101
that are left off the lists went 2-2. The pairs listed went 1-7 and the
two-leg ticket lost; none was taken.

The rows carry the mark 4: the night's props were run with the slate.py
from before the expected five's change (sent at 12:36 pm Eastern on the
day), so no row has the mix.

### 2. The picks, man by man

33 picks on 12 men.

| | Record | Who |
| --- | --- | --- |
| Unders on a favourite's man | 10-1 | Paul George 4-1 (Celtics by 13.5), Cooper Flagg 3-0 and Naji Marshall 3-0 (Mavericks by 5.5) |
| Unders on a dog's starter | 3-10 | Tyler Herro 0-3, Jeremiah Fears 0-2, Rui Hachimura 0-2, Keegan Murray 1-2, Deni Avdija 1-1, Darius Garland 1-0 |
| Overs | 3-6 | Cam Spencer 3-4, Jaylen Wells 0-1, Zach Edey 0-1 |

The dogs' starters played well over their reads: Herro 40 minutes
against 28.7 (50 points; the Bucks, dogs of 10.5, lost by three), Murray
40 against 29.0 (the Kings won as dogs of 13.5), Fears 34 against 29.6 in
a 23-point loss, Avdija 36 against 31.6. George played 37 against 29.1
and his unders won all the same.

### 3. The home and road chip, as it stood before the games

| The chip on the pick | Picks | Who |
| --- | --- | --- |
| Green (the under on a home favourite's man) | 6-0, +5.3u | Flagg and Marshall |
| No colour | 10-17, -8.2u | a road dog's man 5-14, a home dog's (Murray) 1-2, a road favourite's (George) 4-1 |
| Red | none | |

On every prop with a side on the night the sheet's side went 65-52 where
the chip was green, 102-127 where it had no colour and 44-42 where it was
red. With no model, on a home favourite's man the over landed 47.3% where
the prices said 50.0% (203 props); on a road dog's man 45.5% against
49.3% (202 props), so the under there had the better of the night as a
whole and the sheet's own unders on six starters did not.

One night, and the green picks are two men's stat lines. It is the first
count, kept because the chip was built the day before.

## The first half's best bets, 23 Nov 2026

The user: "since I'm seeing some positive trend with the first half
totals, I'd like the model to focus a little more on that and for first
half team totals. Help me get a lot of money by winning first half
totals bro. Ideally and no push back bro please, I want to be able to put
a $100 on a 3-4 best bet for either the first half totals for both teams
combined or the best team total."

Built as asked: the day board gives up to four first-half bets a night,
each with its app, its price and what $100 wins, a Take button, a record
of its own and a place on the phone. What follows is what was measured
first, the rule, what the rule did on the games it was drawn on, and the
part of the list that has no measured edge.

Lab: `h1_data.py` (the file of games), `h1_lib.py`, `h1_study1.py` to
`h1_rule4.py` (the measurements), `h1_page_ref.py` (the rule in Python,
the reference the page is checked against), `h1_split_check.py`,
`h1_cheap_cut.py`, `h1_list_check.py`, `h1_diff.py`, `h1_cross.js`.

### 1. The data

Four seasons of quarter scores (ESPN). The books' own first-half total,
with both prices at each book, on 789 games: 554 of 2024-25 (the period
lines pulled a quarter of an hour before each tip: DraftKings, FanDuel,
BetMGM, BetRivers, ESPN BET) and 235 of this season (the card's rows as
their last odds run before the tip stood, Fanatics among them; the
page's own replay reads all 241 rows that carry the market). Closing
totals and spreads for three seasons. No book's first-half TEAM totals
were held anywhere, for any season.

The half itself: 50.3% of regulation scoring, a standard deviation of
11.4 points about the books' line, the over 49.7% of the time. The
books' own line is close to 6.44 + 0.4716 × the total + 0.036 × the size
of the spread, which is the stand-in used where a game has no real
first-half line.

### 2. The trend on the card

The sheet's first-half side had gone 131-110 this season (+4.8% a bet,
the error 6.4). Taken apart, that side is mostly the cheaper of the
carded book's two first-half prices: the page's own lean on the half
averages 0.23 points, so the price decides the side nearly every time.
So the question became whether the cheaper side is a real edge, and
where.

### 3. What reads level

Against the books' line, at the books' prices, none of these picked a
side: the two clubs' own first halves so far; the size of the spread;
the gap between the book's first-half line and its own fit on the total;
the first-quarter line against the half's; the tip time; rest by itself;
the total's move from open to close (1.5 errors on the real lines,
nothing on the stand-in). Shopping the number against the middle of the
books, the best side on the board went 403-379 at prices asking 52.4%:
-1.3% a bet.

A side a book leans its OWN two prices to has lost: 1,474-1,481 where
the prices said 52.5% and asked 55.6%, -10.4% a bet (the error 1.8).

### 4. What does not read level

**The cheaper side, where every app is on one number.** Take the apps
that post the first-half total (DraftKings, FanDuel, BetMGM, ESPN BET,
Fanatics, Caesars). Where three or more post it, all on the same number,
and the best over price and the best under price among them differ, the
cheaper side at the best price among the user's four apps:

| | Record | A bet returns |
| --- | --- | --- |
| Both seasons, as the page reads it | 125-82 (60.4%) | +17.3% (the error 6.9) |
| 2024-25 | 63-44 (58.9%) | +14.0% (9.2) |
| This season, to 21 Nov | 62-38 (62.0%) | +20.8% (10.5) |
| The cheaper side the under | 70-45 | +18.2% |
| The cheaper side the over | 55-37 | +16.2% |
| Four apps on the number | 116-76 | +17.3% |
| Three apps on the number | 9-6 | |
| The two best prices under 1.2 points of chance apart | 103-67 | +17.4% |
| 1.2 to 3 points apart | 22-15 | +16.7% |

With a tired favourite's games left in, as first measured, it was
133-85 (68-47 and 65-38), and on 211 of those 218 bets the best price
among his four apps was the best among all the apps; on the other seven
a better price stood at an app that is not one of his. Where the apps
split on the number, or only two post it, the same
side at the number most of them post was level: 210-205, -1.6% a bet
(the error 4.9). On full-game team totals the same rule was level
(94-85 with four apps on the number). On the first-quarter total, a
market the rule was not drawn on, it read the same way with four apps on
the number (103-69) and not with three (77-88).

Why it might be real: when every app agrees on the number, the number is
settled and the only thing a book can lean is its price; the side the
books make dearer is the side the public takes, and the half has landed
on the other. Why it might not be: two seasons, about two hundred bets,
and a rule found by looking.

**The over behind a tired favourite, in the half.** The full game's
over in that spot was measured on 17 Nov. In the first half, a favourite
on the second night of a back to back with the other club rested:

| The favourite | Games | The half over | The rested club's own half over |
| --- | --- | --- | --- |
| Any | 255 | 155-100 (60.8%), +1.7 points | 156-99, +1.7 points |
| By 4 or more | 178 | 112-66 (62.9%), +2.1 | 114-64 (64.0%), +1.9 |
| By under 4 | 77 | 43-34, +0.7 | 42-35, +1.2 |

Three seasons of closes; the half against the books' own line where held
and the stand-in elsewhere. At the lowest number among the user's four
apps, on the games with real lines, as the page reads it: 32-19 (23-13
in 2024-25, 9-6 this season). The points are the rested club's: the
favourite's own half was level. The rested club's own first-half total
is therefore the second bet in such a game, and it has never been tested
at a price, because no first-half team line was held: its record starts
on the page.

The spread is read as it stands in the newest odds on the row, the
middle of the books' home handicaps (of the middle two, the one nearer
nought), and the logged spread only where the row has none. The rule was
measured on closes and a logged spread goes stale: Lakers at Clippers on
28 Oct was logged with the Lakers by 4 on no rest and tipped with the
Clippers by 1.5.

### 5. The rule on the page

`NBA_H1` in `web/nba.engine.js`; one unit is the $100 he stakes.

1. In a game with a favourite of 4 or more that played yesterday and an
   opponent that did not: the first half OVER at the lowest number among
   his four apps (the better price on a tie), then the rested club's own
   first-half OVER at the lowest number among his four. Where none of
   his four posts the market, the lowest number among the apps that do,
   and the card says so. The favourite's own half gets nothing.
2. In any other game: where three or more apps post the first-half
   total, all on one number, priced apart, the cheaper side at the best
   price among his four apps.
3. A night's list is every bet of kinds 1 and 2, the tired favourite's
   first, then by price, up to four.
4. Where that leaves fewer than three, the list is filled to three from
   games not on it yet: first the cheaper side of a club's own first
   half where three or more apps are on one number (untested: no lines
   were held), then the cheaper side of a half the apps split on or only
   two post (level, 210-205). A fill's card is dashed, headed "to make
   three", and says no edge was measured.

Shown, not scored: no chance, band, pick or ticket anywhere else on the
page moves.

### 6. What the list did on the games it was drawn on

The page's own list, night by night (`h1_list_check.py`: 2024-25 off the
period lines, this season off the card's rows as the page replays them):

| | Record | A bet returns | At $100 a bet | Nights |
| --- | --- | --- | --- | --- |
| The list as given | 189-142 (57.1%) | +10.8% (the error 5.7) | +$3,589 | 108: 53 up, 55 down |
| 2024-25 | 123-100 (55.2%) | +6.9% (7.0) | +$1,530 | 76 |
| This season to 21 Nov | 66-42 (61.1%) | +19.1% (10.1) | +$2,059 | 32 |
| Of the list, the measured kinds | 145-89 (62.0%) | +20.0% (6.8) | +$4,683 | |
| Of the list, the fills to make three | 44-53 (45.4%) | -11.3% (9.9) | -$1,094 | |

A night's list had four bets on 28 nights, three on 65, two on 9, one
on 6. The measured kinds gave four on 28 nights, three on 20, two on 21,
one on 20 and none on 19: on most nights there are fewer than three
measured bets, and the fills make up the count. The fills lost. Whole
nights resampled, a bet on the list returned between -0.1% and +22.1%
(95%), above nought in 97.3% of draws; the measured kinds alone +6.7% to
+33.3%, above nought in 99.8%. The longest run of losing bets was 5, of
losing nights 8; the deepest fall from a high was 8.1 units ($811); the
worst night -3.0 units and the best +3.8.

**Where in the season the cheaper side won** (`h1_when.py`, every game
the kind speaks to):

| Stretch | The cheaper side |
| --- | --- |
| 2024-25: 22 Oct to 4 Nov | 14-11 |
| 5 to 18 Nov | 15-6 |
| 19 Nov to 2 Dec | 7-11 |
| 3 to 16 Dec | 9-6 |
| 17 to 31 Dec | 11-7 |
| 1 to 9 Jan | 7-3 |
| This season: 20 Oct to 2 Nov | 35-9 |
| 3 to 12 Nov | 14-10 |
| 13 to 21 Nov | 13-19 |

This season's 62-38 is 35-9 in the first fortnight and 27-29 since. The
list as given went 34-14 (+$1,826) to 2 Nov and 32-28 (+$233) from 4
Nov; over the last ten nights, 12 to 21 Nov, it went 16-18 (-$277).
Last season the kind won in five stretches of six and lost the second
half of November as well. The trend the user saw is that first
fortnight. A hot fortnight is what a rule found by looking is usually
built on, and that is the reason for the two records.

All of it is in-sample: the kinds, the cut at 4 points and the order
were chosen on these games. An edge found this way is larger on the
games it was found on than afterwards. So the page keeps two records for
every line, the nights before 23 Nov 2026 and the nights from it, and
only the second is a test.

### 7. On the page

- **Day board**, under Taking tonight: "The first half's best bets", up
  to four cards. A card: the pick ("First half UNDER 112.5", "Clippers
  first half OVER 54.5"), the price and the app, what $100 wins, what
  the price needs, why (who is tired and by how much, or how many apps
  are on the number and the two prices), what was measured, and the
  kind's record here from 23 Nov with the nights before it in brackets.
  A measured kind is a solid green card; a fill is dashed. A press loads
  the game; Take marks the bet at the card's number, app and price.
- **Taking tonight** lists a marked bet as a first-half best bet with
  what $100 wins, counted apart from the simulation's calls and the
  calls on the game; it grades off the half-time score once the game is
  final (a club's own half off that club's half-time points).
- **The NBA record**: a table of eight lines. Each of the five kinds on
  every game it speaks to (whether or not it made the list), then the
  list as given, then the list's two parts: the measured kinds on it
  and the fills on it. Columns: from 23 Nov (record, rate, units,
  dollars at $100 a bet), the nights before, and what was measured.
- **What you took**: a tile for the first-half best bets taken, read
  against what their prices need (the sheet gives these no chance of its
  own).
- **The phone**: the night's list rides in the code under the bets being
  taken.

### 8. slate.py

The odds run's per-game pull asks for one more market on basketball,
`team_totals_h1` (each side's own first-half total), and carries it on
the row as `period_team`: `{"HOME": {"OVER": [[book, price, number], ...],
"UNDER": [...]}, "AWAY": ...}`. One more credit a game a run where a book
prices it. Hockey and baseball ask for what they asked for before. Until
he runs the new slate.py the list is first-half totals only; the two
kinds on a club's own half appear once an odds file carries the market.

The feed fails a whole call over one market it will not serve, and the
first-half total, the alternates and the team totals ride in the same
call. The key is listed in the feed's own documentation (Team Totals 1st
Half) and could not be tried here: the feed answers only with his key,
and a call spends his credits. So the per-game pull is made in two steps
(`odds_event_pull`): the full list, and where that call fails, once more
without basketball's own market, with a line in the log saying which
game went without. The new market can therefore never cost a game its
first-half total. Selftest 325.

### 9. Tests

- The page against the Python reference on the backup of 22 Nov: 108
  picks on 32 nights, none different (pick, app, price, kind, result),
  and the record table the same (the cheaper side 62-38, the tired
  favourite 9-6, the split half 44-51, the list 66-42).
- The harness block of 23 Nov, eight checks on fixture nights: the
  order and the cut at four, the four apps against the others, a
  book's alternate and one-sided numbers, the spread from the newest
  odds over the logged one, a favourite of 3.5, both clubs on no rest,
  a road favourite, a market none of the four posts, the fills and
  their order, a tie between two numbers, a night with nothing, a push,
  the two eras, Take and its grade for the half and for a club's own
  half, a later odds file, the record's eight lines, the phone.
- Mutation, two runs, each beside an untouched control that passes
  every check. The first: 94 broken copies of the page and of the
  phone's page, one line of the rule, the grade, the record, the card,
  the mark or the phone changed in each. 92 failed a check. One is the
  same page in effect (the list's own guard against a press on Take
  repeats what the page's button handler already does first). One got
  through and showed a hole in the fixtures: a club's own first half
  with the apps on two numbers was never drawn, so a rule that read it
  anyway passed. The fixture was added. The second run: that copy again
  and twelve more on the lines written after the first run (the
  measured kinds as one function, the list's two parts in the record,
  the record's memo). All thirteen failed a check.
- slate.py: nine broken copies (the market's key, the sport it is asked
  for, the name it rides under, which side is which, and five of the
  two-step pull), each failing the selftest beside a control that passes
  all 325.
- The full harness: 1,385 checks pass, eight more than before. Its
  first run failed one check of the block that follows this one: the new
  block loads grade files and had left its slate in the page's store,
  and the next block read it. The block now keeps the slate and puts it
  back; nothing in the page changed between the two runs.

### 10. What is not known

- Whether the cheaper side holds out of sample. The record from 23 Nov
  is the test; at 60% it takes about 100 bets to stand two errors clear
  of what the prices need.
- Whether a club's own first-half total can be bet at a fair number at
  all: no line has been seen yet. The first odds run with the new
  slate.py will show which apps post it and how.
- The fills. They are on the list because the list was asked to carry
  three; on the games looked at they lost.

## The night of 22 Nov: the first-half list's first night out of sample

The user's backup of 23 Nov, graded (lab `grade_night.py`, the night's
page scripts on the published page, `money_night.py`, `chip_night.py`,
`h1_page_ref.py`; the seven finals checked against ESPN's scoreboard:
Pistons 97 at Hawks 107, Thunder 113 at Heat 123, Nuggets 151 at Bulls
145 in overtime, Magic 96 at Wizards 116, Mavericks 116 at Jazz 114,
Pacers 106 at Knicks 113, Celtics 87 at Warriors 88). Nothing in the
model was changed by the grading.

### 1. The night

The decision as given went 3-4 (153-94-1, +3.6u on the season): the over
behind a tired favourite 1-1 (the over 213 in Pacers at Knicks won at
219; the over 210.5 in Celtics at Warriors lost at 175; the kind 7-3,
+3.3u), the best number 1-2 (the under 220.5 in Magic at Wizards won;
the under 225.5 in Mavericks at Jazz lost at 230; the under 236.5 in
Nuggets at Bulls lost at 296 after overtime; the kind 51-49-1), the
likelier winner 1-1 (the Heat won, the Pistons lost). The sheet's own
call on the Hawks at +105 won; that kind is cold here (18-28) and was
left out of the order. The likeliest side on each game went 5-2, and the
parlay four lost on the Celtics and the Magic. The user marked no bet.

### 2. The props

No BET. The leans 15-11 (-0.1u), one a man 9-5; from 5 Nov the BET band
38-26 (+4.6u) and the leans 525-427 (-2.7u). By man: Scheierman 5-0,
Tatum 2-2, Flagg 2-0, Dort 0-3 (read at 23.7 minutes, he played 31),
Zubac 0-2, Hart 0-1. The pairs listed went 2-6; the best-chance two-leg
ticket won at the top of its list (+1.35u) and lost second, the
best-chance three-leg ticket won (+2.82u), the last-five two-leg ticket
lost. None was taken.

### 3. The expected five as a role: its first night

The rows carry the mark 5. Nine men carried the mix (Mara did not play).
The eight who played went 0.6 minutes under the read with the mix in it
and 0.0 against the read without it (Hayes 12 against 25.1, Suggs 22
against 29.8). One pick among them: Bassey over 13.5 points and rebounds
at -128, won at 22.

### 4. The home and road chip

Green 0-1 (the under on Hart's rebounds), no colour 15-10 (+0.9u); over
two nights the green picks are 6-1. With no model, a home favourite's
man's over landed 54.8% on the night where the prices said 49.7%.

### 5. The money

The sides twenty apart went 3-6 (-3.09u) and every named side 10-11; on
four nights 15-17 (+1.6u) and 42-36, 26 games. The decision with the
larger bets on the other side went 3-1 on the night (the over in Pacers
at Knicks, the under in Magic at Wizards, the Heat; the Pistons lost),
4-5 on four nights, and 2-2 with the larger bets on it. The page keeps
this count itself from the 23rd (below).

### 6. The first half's list

The rule was drawn on the games to 21 Nov, so this is its first night
out of sample: 1-3, -$205 at $100 a bet. The over 104.5 in Pacers at
Knicks (the tired favourite) won at 106; the over 107.5 in Celtics at
Warriors (the same kind) lost at 86; the cheaper side lost twice, the
under 114.5 in Nuggets at Bulls at 142 and the over 115.5 in Pistons at
Hawks at 103. Off the list, the cheaper side's under 112.5 in Thunder at
Heat and the split's under 115.5 in Mavericks at Jazz lost too: every
candidate 1-5, the cheaper side 0-3. The cheaper side stands 62-41 on
this season's games before the 23rd and 13-22 since 13 Nov; the list
67-45 on 33 nights. The sheet's own first-half side won on Mavericks at
Jazz and Pistons at Hawks, opposite the cheaper side both times.

## The simulation realigned: engine 3, 23 Nov 2026

The user: "And i'd like to remove the Kalshi from the NBA model as well
and see if the simulation needs to be realligned"; "Make it perfect bro.
We have your brillance and can play the game outcomes thousands of times
to find the likely outcome."; and, of a professional bettor, "its not to
ask who will win, but can they cover the spread".

### 1. The audit

The 207 graded rows of this season that carry the simulation's block
(lab `sim_audit.py`, the backup of 23 Nov):

| | Read |
| --- | --- |
| The spread of the runs | right: the final falls evenly across the runs, and the anchored view's spread against the games' is 1.01 |
| The own view's total | 2.94 points under the row's line (the error 0.30); the finals 1.85 over the own view and 1.09 under the line |
| The own view's chance on a total or a spread | worth nothing: the shrink that fits is -0.23 and -0.22 |
| The own view's win chance | says 64.3%, does 68.1%; log loss 0.6203 where the book's price reads 0.5641, and the best mix gives the runs no weight |
| The moneyline calls as banded | STRONG 38-15 for -6.0u, BET 21-8 for +0.2u, LEAN 28-9 for +2.7u |
| The agreement rule | 8-12 |

### 2. Where the three points went

The league's level under the ratings matched the line (0.42 under). Two
things took points off the total that the close does not take off.

The men out. Each listed-Out regular's points a game times 0.075 came
off his club's own scoring per 100 possessions, in full. That charge
averaged 2.52 points a game on the rows (3.69 in the latest week), and
with it taken back out the own view sat 0.04 under the line. The level
the ratings ride was earned with men out, so the mean charge was being
taken twice.

Rest. A club on the second night of a back-to-back lost 1.7 per 100 of
its own scoring, which took 1.7 off the game's total. The close takes
0.3: a tired club scores a point less and gives up most of a point more.

### 3. Measured on three seasons, with who played

The ledger's did-not-play lists could not carry the test: they are the
injury page as it stood when a game was fetched, and 2,344 of 13,301
entries of 2024-25 are men who played that night. So a man is out when he
is the club's man and is not in that night's box (his last game before
was for the club and his next is too; lab `sim_avail2.py`). 2,444 games
with a closing total and spread: 1,231 of 2024-25, 978 of 2025-26 from 24
Nov, 235 of this season.

What the close does with it (lab `sim_avail2_read.py`,
`sim_avail2_loso.py`):

| | The closing spread moves | The closing total moves |
| --- | --- | --- |
| A club's charge for its men out | 0.89 of it (the error 0.03) | 0.64 of it (0.03) |
| A club on no rest | 1.58 points (0.17) | 0.32 (0.17) |
| A third game in four nights | 0.29 (0.14) | 0.05 (0.15) |

The mean club carries 1.71 per 100 of charge on any night (1.54, 2.00 and
1.43 by season).

Five ways of pricing the men out were fitted on two seasons and read on
the third: nothing, the charge sized freely, each man by his share of the
club's rating with the men back credited, by share alone, and the charge
with the men back. The last four came out within 0.02 points of each
other on the held-out season, so the simplest stands. A first attempt,
built on the did-not-play lists before they were found out, was thrown
away unsent.

### 4. Engine 3

| | Engine 2 | Engine 3 |
| --- | --- | --- |
| The men out | the whole charge off the club's own scoring | the mean charge of the clubs on the slate comes off first; of what is left 0.77 comes off its own scoring and 0.13 goes on the other side's |
| A club on no rest | 1.7 per 100 off its own scoring | 0.95 off its own, 0.63 on the other side's |
| A third game in four nights | 0.35 off its own | 0.17 off its own, 0.12 on the other side's |

The sum of the two shares is the margin's 0.90 and their difference the
total's 0.64. A club with fewer out than the slate's mean scores a little
more and gives up a little less. `nbasim.py` is version 3 (the rest
split in `_target`); `slate.py` prices the men out
(`nba_sim_out_charge`, `nba_sim_out_mean`, `nba_sim_out_adj`) and the
slate run takes the mean over the clubs on tonight's slate from the same
injury report. The row's block carries the mean, each club's charge and
what it does to both sides, and whether a club is on its third game in
four nights.

The mean of the day against the season's mean to date or a blend of the
two: the same to the third decimal at every size of slate (lab
`sim_avail2_mean.py`), so the day's own mean stands. On a one-game night
that leaves the total where the ratings put it.

### 5. What it does, the same 2,444 games

The centre the runs are built on (lab `sim_avail2_final.py`):

| | Engine 2 | Engine 3 | The close itself |
| --- | --- | --- | --- |
| The total less the closing total | -4.08 (-3.85, -4.42, -3.87 by season) | +0.05 (-0.09, +0.31, -0.32) | |
| Its mean miss to the close | 5.02 | 3.43 | |
| Its mean miss to the final | 15.33 | 14.86 | 14.40 |
| The margin's mean miss to the book | 2.79 | 2.79 | |
| The margin's mean miss to the final | 11.21 | 11.21 | 10.83 |
| The winner's log loss | 0.5962 | 0.5970 | 0.5805 |

The total is 0.47 points a game nearer the final (days resampled: 0.30
to 0.65, above nought every time; nearer in 12 months of 15). The margin
does not move.

The production code against the lab (lab `sim_engine3_prod.py`): every
centre rebuilt with `slate.py`'s and `nbasim.py`'s own functions, the
largest gap to the lab's on any of the 2,444 games 0.0000, both engines'
rows of the table above reproduced to the last digit.

### 6. The play-out, and what the simulation can and cannot say

Every one of the 2,444 games set up with the production code and played
2,000 times (lab `sim_engine3_mc.py`, `sim_engine3_mc_read.py`):

| | The runs | What happened |
| --- | --- | --- |
| The total less the close | -0.06 (-0.31, +0.31, -0.29) | mean miss to the final 14.88, the close 14.40 |
| The spread of the total | 18.2 | 18.7 about the runs' centre, 18.1 about the close |
| The spread of the margin | 13.3 | 14.4 about the runs' centre, 13.9 about the book |
| Its favourite to win | 65.7% | 68.5%; log loss 0.5984, the book's spread as a chance 0.5805; the best mix gives the runs no weight |
| Its side at the closing spread, at 55% and up | | 701-691 (by season 349-321, 287-298, 65-72) |
| Its side at the closing total, at 55% and up | | 737-751 (388-396, 290-290, 59-65) |
| Its side at the closing first-half total, 789 games | 0.79 over the line | 275-291 at 55% and up |

Of the runs' margin less the book's the games kept -0.07 (the error
0.08), of the total less the close -0.08 (0.08), of the win chance less
the book's +0.02 (0.11). So: the realigned simulation puts the game where
the market puts it, and at the closing number its own side is a coin. It
is a fair picture of the game and of the markets that hang off it (the
halves, the quarters, each club's points, a window on the total), not a
reason to bet a side of the main number. The page says so on the card.

### 7. The margin is a little flat: measured, and left

The runs' margin is flatter than the book's: the closing margin on the
runs' mean margin has a slope of 1.087 (the error 0.010; 1.055, 1.166
and 0.963 by season) and the final margin 1.122 (0.043), which is why the
favourite at 65.7% wins 68.5%. Two things pull against each other: the
ratings' centre is too steep (the book's margin is 0.87 of it, 0.76 this
season with the season young) and the play-out's score effects flatten
it by a fifth (0.796, the same in every season). A stretch fitted on two
seasons helped the third twice (log loss 0.5983 to 0.5966, 0.5991 to
0.5977) and hurt it this season (0.5938 to 0.5947), and the best of it
leaves the runs 0.016 of log loss behind the book. Not built: a number
that changes sign by season is not a lever (lab `sim_engine3_stretch.py`).

### 8. The agreement rule, re-measured

The one scored rule that reads the simulation's own total: the own view
at 55% and the crew's lean on one side, the sheet not against it. It was
measured on 28 Oct with a simulation that charged nothing for the men
out (157-108). The slate's runs did charge them and sat low, so the rule
had been firing on unders four times in five. Re-measured with engine
3's own play-out, the tool's own definitions and the crew's record built
in date order (lab `sim_agree3.py`, the same 2,444 games):

| | The rule | 2 of 3, the sheet silent | 3 of 3 | The sheet a BET the other way |
| --- | --- | --- | --- | --- |
| Engine 3 | 149-113 (56.9%), +22.5u; by season 80-62, 56-37, 13-14 | 130-104 | 19-9 | 11-21 |
| Engine 2's centre | 124-97 (56.1%), +15.7u; 61-43, 51-40, 12-14 | 115-96 | 9-1 | 13-23 |
| Nothing charged, as first measured | 150-119 (55.8%), +17.4u | 131-108 | 19-11 | 12-17 |

Both engines fire on 131 games (77-54), engine 3 alone on 131 (72-59),
engine 2 alone on 90 (47-43). The rule is not hurt and fires on overs
and unders alike (99-71 and 50-42). The page quotes the re-measured
record, and the rate that gates the price is 56.9% (it was 59.2%). This
season the rule is cold here under either engine and stays out of the
decision's order until its record turns.

### 9. The moneyline against the price

The professional's rule in the sheet's own numbers (lab
`sim_ml_price.py`, the 206 rows of this season with both prices): the
simulation's moneyline call was banded by its chance alone and went
87-32 for -3.1u. The 88 of those calls whose price asked more than the
chance went 66-22, right about the winner three times in four, and lost
5.5 units; the 31 the price allowed went 21-10 for +2.3u. Either side
wherever the runs beat the price: the favourites 33-16 (+3.5u), the dogs
27-94 (-45.5u), the flat margin flattering every dog.

So with a price on the row the simulation's moneyline is a call only
where its worth beats what the price needs. The card prints the price
and what it needs beside the chance, the record keeps the calls the
price did not allow on a line of their own, and the card says how to
read the table: can they cover; who wins is not the bet.

### 10. On the page

- The Simulation card names the engine and what changed, and the
  profiles carry each club's charge against the slate's mean and what it
  does to its own scoring and to the other side's, with a third game in
  four nights beside a back-to-back. A row of engine 2 reads as it did.
- The moneyline row: the chance, its worth, the price and what it
  needs; no call where the price asks more; the same gate on tonight's
  signals, the phone's list and the record.
- The record: the calls the price did not allow, and the agreement
  rule's three-season line.
- The props are not moved: the matchup lever that reads the simulation's
  target carries no weight on any market.

### 11. Tests

`slate.py --selftest` 329 checks, four new: the charge, the slate's mean
and the split; the split and the rest through `nbasim`'s target (0.90 of
the charge on the margin and 0.64 on the total, 1.58 and 0.32 for a club
on no rest); the block playing both views with both numbers, the
simulation watched as `nba_sim_block` calls it; the slate run taking the
mean of its six clubs and saying so in its log. The page harness, four
new checks (engine 3 on the card, the moneyline against the price, the
record's line for the calls the price did not allow, the money's record)
and two for Kalshi's removal: 1,384 checks, passed on the page as
published (v178).

Broken copies, one change each. Of `slate.py` and `nbasim.py`, 20 (the
sizes, the signs, the mean and which clubs it is taken over, the block's
wiring of both numbers into both views, the rest split, the version):
all caught by the self-test. Of the page, 21 (the price's gate and which
side's price it reads, the card's words, the money's sides, signs,
prices and buckets): 20 caught at first, and the last (a market's named
side taken by its money alone) once the fixture gave it a market where
the larger gap and the larger share of the money sit on different sides.

### 12. On record, not built

- The margin's stretch (7 above): look again at 600 games of this
  season, when its sign by season can be read.
- Each man priced by his share of the club's rating, and the men back
  credited: no better than the plain charge on a held-out season.
- The first half from the own view: 275-291 at the closing line, so it
  stays shown and unscored; the first half's list reads the books.

## Kalshi off the NBA model, 23 Nov 2026

The user: "And i'd like to remove the Kalshi from the NBA model as well".
It had been off the props since 5 Nov.

`slate.py`: the fetch, the parser and the row's `nbakalshi` block are
gone from the slate run and the odds run, with their self-tests; one
check says no name in the file carries the exchange. The page: the
card's section and its hidden box, the jump bar's link, the chips among
tonight's signals (the sharp side, the crowd's numbers, each club's team
total), the chip on the board's moneyline cards, the line under the
simulation's team-total rows, the number in the decision's why, the
watch on the moneyline tile, the fold on the phone's sheet and the
purple of the signals. The page's lists of a row's boxes no longer name
the block, so a slate written before the 23rd that still carries one
fills a row's other boxes and leaves it off. A row logged between 4 and
22 Nov keeps its block in the user's backup; nothing reads it.

Nothing scored is touched: the exchange was shown and never scored (the
audit of 12 Nov had it the books' number to within a point).

## The money's own record, 23 Nov 2026

The user: "Is there a way to tell me how the Sharp better info we added
is doing too". The count had been graded by hand each night since the
19th; the NBA record now keeps it (`nbaMoneyRecord`, under the first
half's best bets): every graded game whose row kept a count taken before
the tip, graded at DraftKings' own number and price in that count.

| Line | What it counts |
| --- | --- |
| The side with the larger bets | a side with 20 points or more of the money than of the bets, by market |
| Every market's named side | the side the card's box prints for each market: ten points or more, else the side with most of the money |
| The decision, by where the larger bets stood | the game's decision as it was given, at its own price: the larger bets with it, on the other side, or no gap of 20 either way |

On the backup of 23 Nov the page reads what the hand count read (lab
`money_ref.py`): 26 games on four nights; the larger bets' side 15-17
for +1.6u (the spread 4-6, the total 8-6, the moneyline 3-5); every
named side 42-36 for +2.4u (the spread 10-16, the total and the
moneyline 16-10 each); the decision 2-2 with the larger bets on it, 4-5
with them on the other side, 9-3 with no gap. Shown, not scored: one
book's customers and 26 games, where a side that wins 55% needs about
400 to show it.

## The sweep, and what came off: 27 Nov 2026

The user, with the backup of 26 Nov: "I noticed the 'Decision as given'
is 165-104-1 and that looks pretty good. Im wondering if the where money
is is working or worth it and instead would some other metric we could
consider to replace it with to help with the accuracy? ... I honestly
think you're not using your full potential and we could really be
finding gaps or patterns to have this super model a lot more pinpoint.
If something needs to go then lets remove it or lets enhance or
optimize."

The short of it: nothing that reads a game at its late number beats that
number, on three seasons or on nineteen; two things on the page that
looked measured were three seasons deep and are level on the long
record; and the one edge that held is not a pattern in a game but the
hour the bet is made.

### 1. The nights of 23 to 25 Nov

| Night | Games | The decision as given | Props, BET | Props, LEAN | First-half list |
| --- | --- | --- | --- | --- | --- |
| 23 Nov | 10 | 4-6 | 1-1 (-0.4u) | 14-20 (-10.7u) | 1-3 |
| 24 Nov | 3 | 2-1 | none | 4-3 (-0.4u) | 0-3 |
| 25 Nov | 9 | 6-3 | none | 26-20 (+0.8u) | 1-3 |

The decisions by kind on the three nights: the best number 4-4, the
sheet's own read 4-2, the likelier winner 4-4. The user marked four bets
on the 23rd and none after: the first half under 118.5 at the 76ers
(lost, the half 138), the first half under 108.5 at Toronto (won, 102),
the first half over 115.5 at Sacramento (lost, 111), and the total under
241.5 at Chicago at -108 (won, 230). No prop was marked.

The rows of all three nights carry `out_mean` and each club's `charge`
under `"v": 2`: the slate.py of 23 Nov was copied into the folder and
the old nbasim.py left beside it, so their rest is engine 2's and the
other side's 0.13 of the men out was never played (section 9).

### 2. "The decision as given is 165-104-1"

It is 61.3% and it is +2.8 units, because most of the calls are the
likelier winner at the book's price, where six wins in ten at -150 is
level money. The record now says which part of the order gave the calls
(`rec.by` in `nbaCallsRecord`, the line `.callsplit` under the table):

| What gave the call | Record | Units |
| --- | --- | --- |
| a kind with a measurement behind it (the agreement rule, the sheet's own call, the rest over, the best number) | 61-55-1 | -0.7 |
| the sheet's own read | 15-6 | +7.6 |
| the likelier winner at the book's price | 89-43 | -4.1 |

Each kind on every game it speaks to, the same 270 games: the agreement
rule 11-14 (-4.0u, cold), the sheet's own call 22-33 (-9.6u, cold), the
rest over 7-3 (+3.3u), the best number 55-53-1 (-4.2u), the sheet's read
26-19 (+4.8u), the likelier winner 38-2, 55-19, 47-28 and 42-39 by band
(+3.3, -3.0, -4.3 and -7.7u).

### 3. The sharp-money read: 30-35, and off the card

48 games on seven nights (19 to 25 Nov) kept DraftKings' count before
the tip. The side with the larger bets (20 points more of the money than
of the bets) went 30-35 for -2.7u: the spread 9-13, the moneyline 4-9,
the total 17-13. Every market's named side went 80-64 (+7.4u), nearly
all of it favourites on the moneyline and unders. Taken apart (lab
`money_deep.py`): the spread side with most of the MONEY where most of
the BETS were on the other side, which is the "sharp against public"
read itself, went 3-10 (-7.3u); the spread side with most of the bets
29-19; the total side with most of the bets 18-30. By night the larger
bets' side went 2-1, 8-7, 2-3, 3-6, 9-6, 3-1 and 3-11. The decision went
4-3 with the larger bets on it, 7-8 against them, 16-9 with no gap.

It is not working and there is no history of the count to test it on (a
side that wins 55% needs about 400 games to show it). The box, its chips
in tonight's signals and the box of a game with no lines yet are off the
page (`nbaMoneyPanel`, `nbaMoneyLoose`, `nbaSplitsTop`, `NBA_SPLITS_NONE`
and the `.dmoney` styles are gone). A count that is loaded is still kept
on the row (`nbasplits`) and still counted on the NBA record
(`nbaMoneyRecordHtml`), so `python slate.py splits` is optional now.
What replaces it is section 8.

### 4. The sweep: three seasons against the late number

2,479 games with a line (lab `sweep_data.py` builds `sweep/rows.json`):
2024-25, 1,231 games at the middle of eight books from the user's odds
history; 2025-26, 978 from late November at DraftKings' open and close
as ESPN's game page keeps them; 2026-27, the card's 270. For every game:
rest, back to backs, three in four, four in six, five in seven, the run
of road or home games, the first game back from a trip, miles and time
zones since the last game, whether the last game went to overtime and
by how much it was won, ratings, pace, the three-point rate, luck from
three (a club's and its opponents'), the last five against the spread
and the total, streaks, the last meeting.

274 pairs of a feature and a result (lab `sweep_scan.py`): against the
LATE number nothing reaches t 3. The best: the men-out differential in
hindsight +2.8, the favourite on no rest with the dog rested and the
over +2.7, a club off an overtime game and the under -2.6, the month
+2.5, the three-point rate -2.4. Line MOVES are predictable (the rest
differential t 5.9, recent overs 7.2, the last ten's margin 3.6) and
betting them at the late number wins nothing.

As bets at the late number (lab `sweep_spots.py`): the over behind a
tired favourite laying 5.5 or more 88-52; the under after a club's
overtime game 124-90 (61-50, 44-33, 19-7); the over at Denver and Utah
96-69; the home side against a visitor two time zones west of its last
game 49-32; against the home club's first game back from four on the
road 109-90. Two of those looked worth building, so they were put to
seasons they were not found on first.

### 5. Sixteen seasons nobody here had looked at

`sportsbookreviewsonline.com` keeps an NBA archive, a page a season,
2007-08 to January 2023: quarter scores, an opener and a close for the
total and the spread, the moneylines (lab `sbr_parse.py`: 19,821 games,
18,546 of them regular season, overtime read off the quarters, rest off
the schedule itself). `covers.com` keeps each club's results with the
closing spread and total, which gave all of 2022-23 and 2023-24 (lab
`covers_fetch2.sh`, `covers_parse.py`: 2,458 games; the two sources
agree on the games they share). All free, a request at a time.

| Spot | Found on (three seasons) | Not found on |
| --- | --- | --- |
| the under after a club's overtime game | 124-90 | 1,037-990 (51.2%) on sixteen, ten of them the right side of even |
| the over behind a tired favourite laying 5.5 or more | 88-52 | 419-436 (49.0%) on seventeen; 48-40 on the two nearest |
| ... the page's own rule, 70% or more on the moneylines | 66-33 | 270-298 (47.5%) on sixteen |
| the first half of those games (a favourite of 4 or more) | 112-66 | 553 over its share of the closing lines, 539 under, on sixteen |
| ... the rested club's own first half | 114-64 | 543 over its share, 549 under |
| the over at Denver and Utah | 96-69 | 598-611 |
| against the home club's first game back from four on the road | 109-90 | 666-612 (52.1%) |

The tired favourite by season, laying 5.5 or more (lab `rest_all.py`):
27-36, 16-29, 29-23, 30-27, 27-25, 24-31, 15-28, 30-33, 32-26, 20-23,
27-29, 17-21, 22-18, 23-28 from 2007-08 to 2020-21 (339-377); 32-19 in
2021-22; 17-14 and 31-26 on the two seasons nobody had looked at; then
45-25, 34-24 and 9-3 on the three it was found on. Fourteen seasons at
47%, six at 60% (168-111), and the two clean ones 54.5%. It may be the
game changing or it may be a run; the long record does not back it.

The under after an overtime game was not built. The check on box scores
that seemed to support it (lab `sweep_ot.py`: a club off overtime scores
1.66 fewer in regulation than its scoring to date expects, t -2.4) was
drawn on the same three seasons; the one season outside them, 2023-24,
read -0.22.

### 6. The over behind a tired favourite, re-worded

It stays a call (every game is given one, and the kinds under it are the
book's own price) but it says what the long record says, and it is a
small bet: the kind's note, the decision's strength line
(`NBA_DEC_STRENGTH.rest`: "66-33 on the three seasons it was found on
and 419-436 on the seventeen before them: not proven, a small bet"), the
decision's why, the rest line of the why's list, and the back-to-back
label in the matchup's notes. The cold rule still takes it out of the
order when it loses here over ten calls.

### 7. The first half's best bets come off

As $100 best bets from 23 to 25 Nov the list went 2-9 (-$710). The
cheaper side, which it led with on every one of those nights, went 2-8
from the build and 13-22 in the ten days before it, after 62-41 on the
weeks the rule was drawn on. The other lead, the over behind a tired
favourite in the half, is section 5's level record. Nothing in the first
half is proven, so from the night of 27 Nov (`NBA_H1.off`,
`nbaH1Watch`) the board shows the three lead kinds as a WATCH list
("The first half, watched"): each card says WATCH, is drawn as a lean
and names no stake; no fill is added to make three; a Take is still
there for a bet he chooses to make; the list is off the phone's sheet.
The nights of 23 to 26 Nov replay as they were given, the record keeps
"The list as given, $100 best bets, 23 to 26 Nov" and a new line "The
watch list from 27 Nov", and each kind goes on counting on every game it
speaks to, so a kind that turns will show.

This reverses an ask of 23 Nov ("I want to be able to put a $100 on a
3-4 best bet"). It follows the ask of 27 Nov. Turning the bets back on
is `NBA_H1.off`.

### 8. The early total: the one thing that held

The simulation's plain total (the two clubs' ratings into each other at
the game's pace, rest in it, nobody out: `rat0_t` of lab
`sim_avail2.py`, plus rest and a point for overtime) against the number
a DAY AHEAD of the tip (lab `sweep_open.py`, `sweep_early.py`,
`sweep_decay.py`). The day-ahead number: for 2024-25 the middle of the
books at 22:30 UTC the day before; for 2025-26 and 2026-27 DraftKings'
opener as ESPN keeps it. 1,880 games:

| The plain total against the early number | Games | The line then moved its way | Its side at the early number | The same side at the close |
| --- | --- | --- | --- | --- |
| 4 or more apart | 565 | 321 times to 188, +1.20 points | 280-283 | 273-292 |
| 6 or more | 256 | 148 to 81, +1.59 | 134-120 | 123-133 |
| 7 or more | 156 | 97 to 42, +2.07 | 86-68 | 78-78 |
| 8 or more | 93 | 68 to 18, +2.83 | 54-38 (22-17, 24-16, 8-5) | 48-45 |
| 10 or more | 38 | 30 to 6, +3.68 | 26-12 | 25-13 |

Of the gap, the line's own move kept +0.207 (the error 0.015; 0.19,
0.18, 0.31 by season), and +0.198 where neither club had played the
night before, so it is not one day's news. 58.7% is what 2.8 points of
a total are worth; the win and the move say the same thing. At 8 or
more the unders went 21-10 and the overs 33-28.

It does not last. 2024-25, the day before to eleven in the morning: the
line kept +0.146 of the gap; from eleven in the morning to the late
number, +0.007. This season, DraftKings' opener to the user's own slate
run +0.334; his run to the close +0.019, and the same side at his
morning line went 24-41. Nothing is left by the time the slate is run.

It is new. On the sixteen archived seasons a cruder centre (each club's
regulation points for and against to date, the season's mean gap taken
off; lab `sbr_early.py`, 14,802 games) the opener kept nothing of the
gap to 2014-15 and more every season since: 0.03, 0.04, 0.05, 0.06,
0.08, 0.08, 0.10, and 0.21 in 2022-23. From 2017-18 that crude centre's
side at the opener went 505-405 (55.5%) at 6 or more apart and 78-49 at
10 or more. The books post tomorrow's totals earlier and softer than
they did, and they are right by the morning.

So slate.py has an evening run, `python slate.py nba-early` (Run NBA
early.bat), for TOMORROW's games by default, free. It brings the ledger
up to date, reads tomorrow's scoreboard for the number its book shows
that evening and its opener, reads TONIGHT's scoreboard for the clubs
that play (their game is not in the ledger yet and they are on the
second night tomorrow: `nba_early_rest`), works out the plain total
(`nba_early_centre`) and writes `nba-early-DATE.json`
(`callsheet2.early`): each game's centre, number, gap, side, whether it
is a call (`NBA_EARLY_GAP`, 8) and the last number the call stands at
(`nba_early_to`). The window ends on a starred block with the calls,
the widest first, and the games that have no number yet.

What it is worth, said plainly: about one game in twenty is a call,
sixty or so a season; at 58% and -110 that is about six units a season
at a unit a bet, and the page will say within a few weeks whether his
own bets are getting the number (the line "What the number did
afterwards").

### 9. The two files go together

`NBA_SIM_NEEDS = 3` in slate.py. Where the nbasim.py beside it is an
older engine, the slate run and the early run say so in a starred block
where the profiles are built and again as their last word
(`nba_sim_engine_note`, `nba_sim_engine_shout`), and every game's notes
carry the line onto the page's slate list. On the page a simulation
block with `out_mean` under an engine number below 3 gets a line in red
on the Simulation card and a chip in tonight's signals
(`nbaSimMixed`): "Old nbasim.py ... Copy the nbasim.py that came with
slate.py into the folder and run the slate again".

### 10. The early total on the page

The file loads through Saving, Load slate like any other (the loader
reads `format: "callsheet2.early"`), and the page keeps it in a store of
its own (`callsheet3.early.v1`, `nbaEarly`, by date and clubs):

- **a call stands at the number it was made at.** A later run's file
  the same evening only notes where the number went (`last`); a game
  that was not a call takes the newer read, and one that had no number
  becomes a call at the number the later run found. The file's own flag
  makes a call, and only with a side, a number and a centre.
- **the board** moves to the file's date and lists the calls, the widest
  first (`nbaEarlyOn`, `nbaEarlyCard`, under "The early total"): the
  book and the hour it was read, the plain total, how far the number
  stands from it, the number the call is good to, a club on the second
  night, the number since and how far it moved the call's way, and a
  Take (`data-etake`, the mark kept on the call). The heading counts the
  games read, the calls, the widest game that is not one and the games
  with no number yet.
- **the decision** on a game carded the next day carries a line in its
  why, "The early total": what was called, at what number, where the
  number is now, and that it was a bet for the evening it was read.
- **the NBA record** (`nbaEarlyRecordHtml`, ahead of the first half)
  grades every call at its own number once its game is on the card and
  graded, at -110 a side since no price is held: every call, the overs,
  the unders, the ones marked, and "What the number did afterwards" (the
  row's close where it has one, else the line the row carries). That
  last line is the one that says whether the bets are being placed in
  time: the measurement had 68 of 86 move the call's way, +2.83 points.
- **the backup** carries the store (`"early"`) and a restore brings it
  back.

Shown, never scored: no chance, band or pick on a card moves.

When to run it: the measurement read the numbers at about 5:30 in the
evening, Eastern, the day before. Run after midnight and before five in
the morning the mode reads the games of the day that has just begun. A live run at two in the morning of 27
Nov for that night's eleven games found no game 8 apart (the widest 7.5)
and several numbers already five to ten points off their openers.

### 11. Tests

slate.py's selftest, 338 checks (329 before): the engine's note by
engine number and a whole slate run with an engine 2 beside it; the
plain centre, tonight's clubs counted once and left out when the ledger
is already past that night, the number a call is good to, the early
file's every field, the run's window, a night with no call, a folder
with no ledger, the mode's default date (tomorrow; run after midnight
and before five in the morning, the games of the day that has just
begun: `nba_early_date`), and the command line itself handing the run
its date, folder and top-up.

The harness: the first half's block now runs on the nights of 23 to 26
Nov and has three checks of a watch night; the money's block checks the
box and its chips are gone and the count is still kept; a check of the
calls record's split; a check of the old-nbasim line and chip; five
checks of the early total (the file loaded, a call held through a later
run, the next day's card and decision, the grades and the record, the
backup and a reload).

The harness stands at 1,390 checks on 80 cases.

Broken on purpose, one string each, against the blocks that cover the
change (lab `mk_27a_page_mutants.py`, `mk_27b_mutants.py`): 26 copies of
the page for the corrections, 37 for the early total, and 31 copies of
slate.py for the early run, its date and the engine's guard. Four got
through at first and each named a hole: a watch night's record taking
fills (a night of fills alone is now graded in the block), the early
heading on a night with no call and a board showing another night's
calls (another night's file is now loaded), and the command line's date
(the selftest now runs `main`). A fifth was a second asking of a call's
own flag, and that line was taken out. All the rest were caught.

### 12. On record, not built

- The under after a club's overtime game: level on sixteen seasons.
- The over at Denver and Utah, the home side against a visitor from the
  west, the first game back from a trip: level or thin on sixteen.
- The early SPREAD: of the plain margin's gap to the early spread the
  line kept +0.077 and the game nothing. Totals only.
- The early total at 6 or 7 apart (134-120, 86-68): the line moves its
  way and the bet is about level. If the record's own line shows him
  beating the close by more than the measurement did, the cut can come
  down.
- A read of the hour: the store keeps when each call was read, so in a
  month the record can say how the number's move falls off with the
  hour the run is made.

### 13. Head to head, asked the same day

The user: "Does the model take into account head to head data for the
teams?" The basketball sheet and the simulation do not (the baseball
sheet carries the season series' mean total as an input; basketball
never had one). Measured before answering (lab `h2h_all.py`): every
season with a closing total and spread, 22,821 games on twenty seasons,
14,356 of them with an earlier meeting of the two clubs that season.

| Head to head | Against the closing line |
| --- | --- |
| the last meeting's points less its own total, on tonight's total | slope -0.011 (t -1.3) |
| the last meeting went over by 10 or more: the over again | 1,981-2,049 |
| the last meeting went under by 10 or more: the under again | 1,979-2,096 |
| the season's meetings average 8 or more over tonight's total: the over | 1,805-1,804 |
| ... 8 or more under it: the under | 2,355-2,443 |
| the last meeting's margin for tonight's home club, on tonight's spread | slope -0.018 (t -2.5): a club beaten by 20 gets a third of a point |
| the home club lost the last meeting: the home side | 3,863-3,861 |
| the road club lost the last meeting: the road side | 3,263-3,137 (51.0%) |
| a club beaten by 15 or more last time: that club | 2,076-1,955 (51.5%); by 20 or more 1,114-1,142 |
| a club that covered by 10 or more last time: that club again | 2,840-2,954 |

It is in the number. The one thing with a sign is the side leaning a
shade to the club that lost the last meeting, and at its best cut it
wins 51.5% where -110 needs 52.4%. Nothing was built. Not looked at:
head to head against the EARLY number.

## The night of 27 Nov, and why the props lists went flat: 28 Nov 2026

The user sent the backup of 27 Nov with no word. It had been saved at
4:55 pm Eastern, before the games, so the night was graded from ESPN's
finals through the page itself (`slate.py nba-grade --date 2026-11-27`,
lab `grade_to_backup.js`: the backup restored, the grade file loaded,
the page's own backup caught). What the grade showed in the props then
took the day (lab `night32.py`, `lean32.py`, `earned32.py`,
`common32.py` to `common32e.py`, `book_verify.py`, `book_e2e.py`,
`book_designs.py`, `against32.py`, `gap_profile.py`, `gap_picks32.py`,
`homefav32.py`). Nothing in the model, the page or `slate.py` was
changed: a lever was measured, built, tested end to end and left out,
and why is section 5.

### 1. The night

Eleven games, nine of them under, the finals 15.0 points under the
lines on average.

The decision as given went 6-5 (171-109-1, +1.8u on the season): the
best number 2-3 (all five were overs), the sheet's read 1-0 (the under
222 in Heat at Knicks, 213), the likelier winner 3-2 (1-0 at 70 to 80%,
2-0 at 60 to 70%, 0-2 near a coin). By what gave the decision, to date:
the measured kinds 63-58-1 (-1.9u), the sheet's read 16-6 (+8.5u), the
likelier winner 92-45 (-4.8u).

Both files are in his folder now: all eleven rows ran engine 3 and none
carries the old-file line. Its first night: its side of the total
5-5-1, its middle 0.40 over the row's line on average (spread 3.0), as
it was built to sit.

The first half's watch list, its first night as a watch: 2-2 (the
cheaper side from 23 Nov 6-11). The side with the larger bets went 1-8
on the night and is 31-43 (-9.7u) to date. The early total's store was
empty: the backup was saved before the evening.

The props: 1,133 rows, 1,091 graded. The BET band 1-0, the leans 20-28
(-13.6u): overs 7-5, unders 14-23, on a night the over landed on 47.2%
of the decided lines. His two marked props went 1-1.

### 2. The flat fortnight

The props as carded from 5 Nov (the blend as it stands): the BET band
40-27 (+4.8u), the leans 589-498 (-26.5u). The leans the lists show
(the overs priced -110 to -101 held off):

| | The leans on the lists | The BET band |
| --- | --- | --- |
| 5 to 13 Nov | 323-229, 58.5%, +32.7u | 29-15 |
| 14 to 27 Nov | 218-205, 51.5%, -40.3u (the sheet said 57.7%) | 11-12 |

Night by night from 14 Nov: 6-8, 19-24, 22-16, 18-14, 34-17, 11-8,
19-28, 14-15, 15-11, 13-19, 4-3, 24-16, 19-26. By the lever mark on the
row the leans read 333-258 with none, then 97-84, 80-74 and 79-82 under
marks 3, 4 and 5, which looks as if each lever pass cost the picks. It
is not that. The engine as it stands, replayed on the nights before the
passes, earned as much there as the old one had (section 4); what
changed on 14 Nov was the books.

### 3. The books' own lines squared up on 14 Nov

Every graded prop with both prices, the sheet's opinion nowhere in it
(23,333 props on 37 nights; the fair chance is the two prices with the
hold out; the error by resampling nights):

| | The over landed | The prices said | A unit on every under | on every over |
| --- | --- | --- | --- | --- |
| 20 Oct to 4 Nov (9,163 props) | 46.6% | 49.5% (-2.9, the error 1.0) | -1.2% a bet | -12.1% |
| 5 to 13 Nov (5,597) | 47.1% | 49.7% (-2.6, the error 0.7) | -1.7% | -11.3% |
| 14 to 20 Nov (4,534) | 49.8% | 49.6% (+0.1, the error 0.6) | -6.8% | -6.3% |
| 21 to 27 Nov (4,039) | 49.7% | 49.8% (-0.1, the error 1.1) | -6.3% | -6.7% |

Through 13 Nov the books hung their prop lines high across the league:
the over landed 46.8% of the time where its price said 49.6%, and a man
who took every under blind lost 1.4% a bet, most of the juice paid for
him. From 14 Nov the over lands 49.7% where the price says 49.7%, and
both sides lose the whole juice. The change is 2.8 points (95% 1.1 to
4.6, above nothing in every one of 3,000 draws of the nights).

The sheet leaned under while that lasted and its leans rode it. When
the lines came square a pick had to beat the juice on what the sheet
itself knows, and section 4 is how much that is.

### 4. What the sheet's own view earns

The share of the model's gap from the book's chance that the results
bear out (the blend gives it a fifth; the book's chance is its own
no-vig price with the consensus read in):

| | As carded | The engine as it stands |
| --- | --- | --- |
| 27 Oct to 4 Nov | | +0.121 |
| 5 to 12 Nov (13 Nov as carded) | +0.185 (95% +0.05 to +0.32) | +0.414 |
| 13 to 20 Nov (14 to 20 as carded) | +0.041 (-0.15 to +0.24) | -0.003 |
| 21 to 27 Nov | +0.045 (-0.10 to +0.26) | +0.045 |
| Every night | +0.125 (+0.02 to +0.23) | +0.145 (+0.01 to +0.29) |

"The engine as it stands" is 20,059 graded lines on thirty nights: the
replay of 21 Nov to 12 Nov (`replay22_after.pkl`, mark 5) and the card
from 13 Nov. The same engine earned 0.41 on 5 to 12 Nov and nothing on
13 to 20 Nov, so the fall is in the nights and not in the lever passes.
The blend's Brier over the thirty nights is 0.24782 against the book's
0.24793: the sheet knows a little the price does not, and it is a
little.

Where it knows it, by how far the model's chance sits from the book's
(the model's side, 20,061 lines):

| The model from the book | The model's side | What the gap earns |
| --- | --- | --- |
| under 5 points | 4,901-4,893, 50.0% | |
| 5 to 10 | 3,129-3,028, 50.8% | |
| 10 to 15 | 1,454-1,267, 53.4% (52.9, 55.8, 54.4, 50.0 by stretch) | under 15: +0.212 (95% +0.02 to +0.39), each stretch above nothing |
| 15 to 20 | 528-483, 52.2% (54.9, 59.6, 47.0, 39.5) | |
| 20 to 25 | 124-143, 46.4% | 15 and up: +0.040 (-0.20 to +0.31) |
| 25 and up | 53-58, 47.7% | |

The sheet's disagreement is worth its fifth up to about fifteen points
of chance and nothing past it. A lean needs the model about eleven
points from the book to clear the juice and a BET about twenty-six, so
the bands reach for the part of the gap that carries nothing. The picks
as the engine stands, the thirty nights: 722-649, -88.0u, -6.4% a pick.
By the gap: under 10 (the consensus made the pick) 193-140, -24.5u and
under water in each of the four stretches; 10 to 15, 121-88, +7.9u;
15 to 20, 252-244, -26.9u; 20 and up, 154-177, -45.7u, of which 80-114
in the first stretch and 74-63 in the other three. A pick under 15
against a pick at 15 and up is 5.7 points better, 95% -10.0 to +19.5:
the split is the right way round and not proven.

### 5. The book's level on the man: measured, built, tested, left out

The idea on record since 21 Nov. When every line the book hangs on a
man sits above the sheet's numbers, or every one below, the book
expects more or less of his whole night, and it reads minutes better
than the sheet. The level: each of his lines moved to the book's centre
by its own no-vig price in the sheet's sigmas, the log gap from the
sheet's median, averaged over his lines by (median / sigma) squared.

It is real. A man the book had 15% or more above the sheet played 2.13
minutes over the read (176 men) and one it had 15% or more under played
1.88 under (105), r 0.167 over 2,859 man-nights (t 9.0), the minutes
running 0.41 of the level. Fitted together on the thirty nights, the
three parts of the sheet's gap from the book's own price earned: the
consensus shift 0.55 of itself (95% -0.24 to +1.32), the level 0.107
(-0.03 to +0.28), what is left on the one market 0.196 (+0.09 to
+0.31). Chosen walk-forward by the blend's Brier on the nights before,
half of the level read in was the pick on 15 nights of 22 (a quarter on
five, three quarters on two).

So it was built: `props_book_level` (a market reads the man's OTHER
lines, a combination the bases outside it), half of it read into the
projection after the levers and before the sigma, a second pass in the
run, the row's own block and part, lever mark 6, three new self-test
checks (341 passing). Verified two ways. The engine's level matched the
lab's on all 20,059 lines to the last place. And the props command
itself was run offline on the night of 27 Nov as the user's run had
pulled it (1,133 props, every book's line and price put back into the
API's shape, the ledgers of that morning, the feeds stood in for): the
file before the change and the new file with the pull at 0 wrote the
same props file but for the mark, and with the pull on 1,108 of 1,126
projections were read again, each by the formula.

On the thirty nights it read:

| | As it stands | With the book's level half in |
| --- | --- | --- |
| Every pick | 722-649, -88.0u, -6.4% a pick | 552-438, -19.4u, -2.0% |
| From 13 Nov (the card) | 265-252, -49.0u | 197-149, -4.2u |
| The model's earned share | 0.145 | 0.196 |
| The blend's Brier (the book 0.24793) | 0.24782 | 0.24773 |
| The picks that go / stay / come in | | 342-366, -79.7u / 380-283, -8.4u / 172-155, -11.0u |

A pick 4.5 points better (95% -1.3 to +9.7, better in 94.0% of 3,000
draws of the nights), better on 17 nights and worse on 13.

It was left out, for three reasons.

- The gain is not where the idea says it should be. The four base
  markets, each read off the other three, went from 356-286 (-34.9u) to
  269-221 (-42.3u). The whole gain is the combinations, 366-363
  (-53.1u) to 283-217 (+23.0u), and the largest piece of that is points
  + rebounds + assists, 94-97 to 124-91, whose only line outside itself
  is the man's threes.
- The threes line alone is the weakest sensor there is (r 0.106, the
  minutes running 0.095 of it, its spread 0.235 against 0.093 for all
  four). In the offline run it cut Giannis Antetokounmpo's points +
  rebounds + assists from 43.6 to 33.95 against a line of 44.5 because
  his threes line was 0.5: the book's own line on the very stat said the
  book and the sheet agreed.
- Without the threes line as a sensor the picks read 588-496 (-47.5u),
  2.0 points a pick better and better in 79 draws of 100; with every
  base line but the market's own (a combination reading its own parts)
  333-271 (-39.8u), no better than now. The result rests on the choice
  of sensor, and the choice that wins is the one that makes least
  sense.

The picks against the book's level by 15% or more had gone 232-253
(-59.9u) and lost in each of four stretches, which is what started it;
taken apart the same way that is 79-76 on the base markets and 153-177
on the combinations, the same shape.

The patch, the built file and its checks are kept (lab
`patch_book_slate.py`, `patch_book_selftest.py`, `slate_book_built.py`).
`slate.py` is the file of 27 Nov, byte for byte.

### 6. A tent on the model's gap: measured, not built

The plainer reading of section 4: let the model's gap count in full to
fifteen points and fade to nothing by twenty-five. The picks then read
385-281, -11.9u, -1.8% a pick (by stretch -0.9u, +6.6u, -7.7u, -9.9u),
22 a night where there are 46, and 4.7 points a pick better than now
(95% -2.2 to +10.5, better in 91 draws of 100). The other shapes tried
(15 to 20, 12 to 20, 15 to 30, a cut at 15, at 20, a cap at 15) land
between -1.8% and -4.3% a pick. Not built: it is short of the bar, the
loss past twenty points sits in one stretch of four, and no shape turns
the lists into a winner. It halves the list and most of the loss.

### 7. The page's own record, and the home favourite's under

The Props record on the page, every night it holds: the BET band
340-341 (-57.6u), the leans 1,878-1,691 (-113.6u), the props he marked
88-80 (-14.1u), the two-leg tickets as listed 10-20 and by best chance
15-34, the three-leg 1-14 and 5-24, the tickets he took 1-7 and 1-6.

The one spot with no model in it that had measured (the chip of
21 Nov): the under on a home favourite's man. To 20 Nov the over landed
45.0% where the price said 49.7% (-4.7, the error 0.9) and every under
made 2.1% a bet. On the six nights since, which it had not seen: 47.7%
against 49.7% (-2.0, the error 1.3), every under 563-514 for -3.1% a
bet, money made on one night of six. It was the books' high lines
again, at their highest on the men the public bets over, and it has
gone the way of section 3.

### 8. What stands

- From 14 Nov no props band has beaten its prices and none is shown to:
  the lists are a read of the board, not a bet with a measured edge.
  The tickets multiply the same picks.
- What the sheet knows beside the price is real and small (0.145 of its
  gap, the Brier a hair under the book's), it sits in the moderate
  disagreements, and the juice is larger than it.
- On record, not built: the tent on the model's gap (read again at
  fifty nights of the engine as it stands); the book's level with a
  sensor that makes sense (the points line for the markets with no
  points in them, the man's own combination line for his bases), which
  wants more nights than thirty; the consensus shift at about half its
  size (it earns 0.55 of itself and its own picks are 193-140 for
  -24.5u); whether the page should hold the leans and the tickets as a
  watch, which is the user's to say.

## The war machine: 28 Nov 2026

The user, on the simulation: "I'm wondering if the simulation can be
more like a war machine in regards to 'this battle has been replayed
10k times' and here is what's left after the dust settles", and then:
"Go bro, build the player-level war machine". The simulation that
existed replayed a game club against club. This one replays it man by
man, so one replay is one whole box score for both clubs and every
line in the game comes out of the same replays together.

What it changed, in one paragraph. A prop's own chance is NOT changed:
at the line the replays do no better than the bell curve the card
already uses (section 4). What the replays add is how two lines of one
game move together, and that IS scored: a same-game pair is priced at
the tie between its two lines in the replays, where it was the two
chances multiplied by one of four fixed factors (section 5). The
replays' chance of a prop and the man's odds shape are shown on his
panel and counted on a record tile, not scored.

Files: `slate/nbawar.py` (new, standard library only, on `nbasim.py`'s
game), `slate/slate.py` (the props run calls it), `web/props.engine.js`
(the page), `tools_war_fixture.py` and `web/callsheet3-war-fixture.json`
(the harness's fixture). Lab: `war_replay.py`, `war_nights.py`,
`war_singles.py`, `war_pairs.py`, `war_pairs2.py`, `war_ties.py`,
`war_ties2.py`, `war_minties.py`, `war_gamelvl.py`, `war_script.py`,
`war_ot.py`, `war_minown.py`, `war_overs.py`, `war_cardcheck.py`,
`war_e2e.py`, `war_e2e_nights.py`, `mk_war_mutants.py`,
`mk_war_page_mutants.py`, `phi2_check.py`.

### 1. What a replay is

`nbasim.py` already plays a game possession by possession: who has the
ball, a shot or a turnover or a foul, the make or the miss, the
rebound, the clock, the fouls to give, the end game. `nbawar.py` keeps
that game and gives every event to a man:

- every score to the man who took the shot (by his share of his club's
  points while he is on the floor, his threes by his own threes);
- every made basket's pass to a man or to nobody (twos carry what the
  threes cannot, so the club's assists come out right);
- every miss to the man who took the rebound;
- the minutes: who is on the floor each stretch, garbage time when the
  game is gone by the fourth, and five more minutes for the finishers
  in overtime.

A man's MEAN is not the war machine's to choose. For a man with a line
it is the props engine's own projection (minutes, points, rebounds,
assists, threes), and the engine is tuned in three passes until the
replays' means sit on those numbers (an extreme-usage man was 5% short
after one pass, 2% after two). The replays add the shape around the
mean and the ties between men. Nothing else.

### 2. The minutes, which is where the ties come from

Measured first on three seasons of box scores (1,238 games read
against plain reads of who plays how much; `war_minties.py`). Two
starters of one club play more or less together (the tie between their
minutes' misses +0.204); a starter and a deep bench man trade (-0.317
for a man read under 12 minutes, -0.258 at 12 to 18, -0.192 at 18 to
22, -0.117 at 22 to 26, -0.020 above); starters of the two clubs share
the game (+0.126). A starter's miss runs with the final margin: +0.48
minutes in a game decided by five or fewer, -1.25 at 21 to 25, -2.82
at 26 or more, +4.00 in overtime.

The first engine had every bench man trading with every starter alike
and overstated the teammates' ties (the share of its move that was
real: 0.59). So the minutes were rebuilt on what the cells showed:

- each man has a `core` (how much the coach rides him: a starter 1, a
  bench man read at 22 to 28 minutes climbing to a half) and a `slack`
  (how much of the club's give he carries: the low bench the most, a
  starter a fifth);
- a club night and a game night ride on the core (a starter's own
  spread 4.3 minutes, a sixth man 5.5, the bench 5.8, the deep bench
  6.6), and what the core men do not play is handed to the men who
  give, by a draw;
- garbage time cuts the core men by the margin entering the fourth (21
  or more: to a fifth; 16: to two thirds; 11: nearly all kept) and
  hands their minutes to the men who give;
- an unnamed man, "the rest of the bench", holds the minutes no named
  man is read to play, so a club always adds to 240 (265 in overtime);
- a man's rates share his OWN minutes luck only, not the club's night.

The replays against the same box scores, the engine's constants as set
before the wiring (the self-test's two fixes in section 7 came after):
starter with starter +0.192 (real +0.204), with a bench man under 12
-0.311 (-0.317), 12 to 18 -0.275 (-0.258), 18 to 22 -0.188 (-0.192),
22 to 26 -0.058 (-0.117), above 26 +0.050 (-0.020); the two clubs'
starters +0.117 (+0.126). A starter's miss by margin: +0.58, +0.43,
+0.16, -0.32, -1.35, -2.27, overtime +4.81 (real +0.48, +0.45, +0.14,
-0.48, -1.25, -2.82, +4.00). The spread of a starter's miss 5.80
minutes (real 5.84), a man at 18 to 22 6.34 (6.01), under 12 7.02
(6.76).

### 3. The market's game

The first replays played the men's summed projections, and those sums
sat 7.3 points of margin (sd) from the book's spread: 21% of replays
ended 26 or more apart where 11.5% of real games do. So the replay
plays the BOOK'S game. The props run hands it the book's two team
totals (from the spread and the total), and the men with no line of
their own are scaled, inside bounds, until each club's men add to the
book's number (the gap after: 1.35 points). The men with a line keep
their projections.

Against the three seasons, replays and real: a club's points less the
expected sd 11.41 (real 11.45), the margin 13.57 (13.65), the total
18.34 (18.37), the tie between the two clubs' misses +0.292 (+0.288);
games ending 26 or more apart 10.7% (11.2%), by five or fewer 24.0%
(23.0%). Overtime is short: 2.9% of replays against 4.8% real on the
three seasons, 4.2% against 5.2% on the graded nights. That is
`nbasim.py`'s own end game and it was left as it is.

### 4. One prop: the replays against the bell curve

The 30 graded prop nights, 27 Oct to 27 Nov: 20,061 graded props in
229 games, 6,000 replays a game, the engine as built
(`war_nights.py`, `war_singles.py`).

The spread. What he did less the projection, over the spread each
gives him (1.00 is right): the replays 1.023 points, 0.982 rebounds,
1.016 assists, 1.036 threes, 1.013 points + rebounds + assists; all
1.014. The curve: 1.010.

The shape. Where what he did fell in each one's range for him, ten
bins that should each hold a tenth: the curve is 650 off even (5.3% in
the lowest tenth, 12.0% in the top: it is a symmetric bell on a count
that is not), the replays 55 (threes 78, assists 28, the rest 5 to
12).

The chance at the line, which is what a card is. Brier, lower is
better: the book 0.2479, the curve 0.2526, the replays 0.2531. The
replays are worse than the curve by 4.6 in the fourth place (se 2.3),
two standard errors. Inside the card's blend with the book (4 to 1)
the two come out the same: 0.2478 each, the difference 0.08 (se
0.45). What each earns of its gap from the book's price: 0.145 both.

So the card's chance, side and band stay as they were. The replays'
chance is shown beside it, with his odds shape (the chance of 10+,
15+, 20+ and so on, which is where the truer shape counts), and the
record counts the two side by side on every graded prop.

### 5. Two lines of one game: the tie, and this is scored

The first try counted, in the replays, how often both legs landed. At
6,000 replays that count is noise for two different men: pairs sorted
by the counted lift ran straight back to the product. What works is
the correlation of the two lines' VALUES across the replays (stable at
6,000; a combination is its parts added, so its spread and its ties
come from the parts'), and then two bells tied at that correlation and
cut at the two legs' own chances. With no tie that is the product;
with a full one, the lesser leg. An over with an under reads the tie
turned over.

Of what the tie moves a pair off the plain product, the share that
showed up in the results (1.00 is all of it), every pair of graded
props in a game on all four pairs of sides, 3.5 million pairs
(`war_pairs2.py`):

| the two lines | pairs | share real (se) |
|---|---|---|
| one man, separate stats | 117,788 | 1.02 (0.03) |
| one man, lines that share a stat | 141,340 | 1.01 (0.01) |
| teammates | 1,527,524 | 0.93 (0.13) |
| men of the two clubs | 1,761,832 | 1.22 (0.32) |

The pairs the page could list (both legs 52% or better on the sheet's
side, 339,872 of them): the product said 30.9% and 30.9% landed, Brier
0.21295; the page's four factors 0.21296; the tie 0.21215, its share
real 1.00 (0.06). Where the page was wrong was one man's two lines:

| one man, the two legs 52%+ | pairs | product | the page said | the tie says | landed |
|---|---|---|---|---|---|
| separate stats | 13,575 | 31.6% | 37.2% | 32.2% | 32.1% |
| lines that share a stat | 11,368 | 29.9% | 34.4% | 35.4% | 34.7% |

The fixed factors (x1.15, and x1.5 for a man's points with his threes)
were right on average for lines that share a stat and five points too
high for the rest. They lift every such pair, an over with an under
the same as two overs; a man's points and rebounds rise together, so
his points over with his rebounds under lands LESS often than the
product, and that is what the tie reads. The Brier on the first row:
0.21748 the product, 0.22079 the page, 0.21337 the tie; on the second
0.22838, 0.22618, 0.21148.

On the pairs the page actually listed (the four likeliest legs a game,
1,374 pairs in 30 nights) nothing separates: Brier 0.23362 the
product, 0.23388 the page, 0.23406 the tie. Too few pairs, nearly all
of two different men, where the tie moves a pair by a tenth of a
point. The case for the tie rests on the large sets above and on the
one man's pairs, which the page lists whenever a man has two of a
game's four likeliest legs.

Two overs on one club keep their x0.95 ON TOP of the tie
(`war_overs.py`). Among the listable pairs two overs land under the
product for teammates (2.65 points) and for men of the two clubs too
(1.4), and two unders above it: that is the overs' own lean, not
something between the two men, and no tie can carry it. With the tie
in, the factor still earned its place: Brier 0.20095 with it, 0.20151
without, 26,135 pairs. It was not extended to the two clubs (1.7
standard errors).

### 6. Through the props run itself

The same nights again through `make_nba_props` offline, exactly as the
user's machine runs it but with nobody told who would play: no injury
report, no lineups, the rotation built from the ledger before the
game, every book's line off the graded backup, no credits
(`war_e2e_nights.py`; 29 nights, 19,860 props, 926 seconds). The share
of the tie's move that was real: one man 1.02 (0.03) and 1.01 (0.01),
teammates 0.79 (0.16), the two clubs 0.70 (0.33). Listable pairs,
360,273: Brier 0.21090 the product, 0.21093 the page, 0.21018 the tie
(share real 0.94, se 0.06). The listed pairs, 1,350: 0.23243, 0.23179,
0.23134. One prop at the line: the curve 0.2545, the replays 0.2548,
the book 0.2480 (the projections are worse than the real nights' for
want of the injury report, which is why both are).

Teammates read a little weaker through the run than on the engine
alone (0.79 against 0.93, inside each other's noise). It is on record
and the tie is used as it stands, with no shrink: the one man's pairs,
where the money was, hold at 1.02 both ways.

### 7. In the props run

`slate.py` imports `nbawar.py` if it is beside it. After the props are
projected, each game is replayed 6,000 times: the posted men at the
engine's own minutes and means (a part with no line of its own read
off his combination, else off his rate), the nine most-played men with
no line as fill, scaled so the club adds to 240, the book's two team
totals as the game. The seed is the date and the two clubs, so the
same file comes out of the same inputs. It writes:

- on a projected prop, `war` {`p` the chance of the over on the
  replays' shape with the mean set on his projection, `raw` the same
  with the replays' own mean, `mean`, `sd`} and `wlad`, his odds
  shape;
- on a game, `war`: the men with a prop, each man's four spreads, and
  the ties between every two of their base lines (points, rebounds,
  assists, threes), two characters a value, with the share of replays
  that went to overtime and that began the fourth 16 or more apart;
- on the file, `war`: on or off, the count, the seconds, and why not.

It is a reading BESIDE the props and can never cost the run: any fault
in a game's replays is caught, the game carries `{"off": why}`, and
its props are written as they were. A club with too few men is not
played. With `nbawar.py` away, or an old one, or an old `nbasim.py`,
the run says so in a box and goes on without it. The close run skips
it. About four seconds a game (1.4 the setup and the tuning, 2 the
replays, a quarter the card): 44 seconds on eleven games, and the file
grows from 11.50 to 11.96 MB.

Proved offline three ways on one night (`war_e2e.py`): the old
`slate.py`, the new one with `nbawar.py` away, and the new one with
it. The props come out the same in all three (the files differ in the
folder's name and, in the third, by the blocks above and nothing
else). Two runs of the third are the same file.

The self-test's new checks (17, 355 in all) caught two real faults in
the engine before it shipped: a club's minutes summed to 238.4 on rare
replays (a man capped at twelve minutes a quarter with nowhere for the
rest to go), and the unnamed reserves had no read of their own. Both
fixed; a club now adds to 240 exactly on every replay.

### 8. On the page

- **A prop's panel**: a block under the tiles, "The war machine", with
  the replays' chance of the card's side beside the bell curve's, his
  spread across the replays beside the curve's, the game's overtime
  and gone-by-the-fourth shares, and his odds shape. Its heading says
  shown, not scored.
- **A same-game pair**: where the game's file carries the table, both
  land is the two chances joined at the tie, two overs on one club
  x0.95 on top. The card says "joined at the replays' tie: x0.91 of
  the product" where it said "measured x1.15"; the panel says the tie
  in words (his two lines rose and fell together, which hurts an over
  with an under) and shows the plain product beside it. A game with
  no table keeps the four fixed factors, and says so.
- **A three-leg ticket** with two legs in one game: those two are
  joined the same way, the third multiplied in.
- **A pair you marked** keeps the tie and the chance it was marked at
  through a later file, like the rest of a mark.
- **The record**: "Same-game pairs joined at the war machine's tie
  (scored)", beside the pairs' own tile, and "The war machine: the
  replays' chance beside the bell curve's (shown, not scored)", with
  each one's Brier and the replays' side where the two sit on opposite
  sides of even money.
- **Storage**: a game's table rides on ONE of its rows (`wg`), so it
  is saved, backed up, restored and kept through the trim with the
  rows it prices; the odds shape goes with the rest of a panel's
  detail after seven nights. Two runs on one night: the newest file's
  table is the one read, also when the row that carried the older one
  is no longer posted (a man ruled out between the runs).

Published as version 181 of the artifact. The props tab's own note and
the pairs' heading say what changed and from which night.

### 9. Tests

- `slate.py --selftest`: 355 ok.
- Broken on purpose, the Python: 52 copies of `slate.py` and
  `nbawar.py`, one fault each (a man's minutes not adding up, garbage
  time cutting everyone, one tuning pass, the tie's sign, the packing,
  the guard, the seed). 47 were caught at first; the checks were
  sharpened (exact minutes arithmetic on a fixed draw, the three
  passes, the constants) and then 52 of 52, the control passing.
- The page: seven new checks in the harness (1,397 in all, 80 cases),
  the numbers held to the tenth of a point against Python's own
  arithmetic on a toy game (`tools_war_fixture.py`): nineteen pair
  readings under two tables, a three-leg ticket, the panel, the fall
  back, a marked pair and a marks file, the record, the newest table,
  the trim. The night is dated 20 Nov so the rules of the day apply.
- Broken on purpose, the page: 48 copies of the built page, one fault
  each in the war machine's code (the table's size and which is the
  newest, the unpacking, a combination's spreads, the tie turned over,
  the two bells' integral, the overs' factor, the ticket's join, what
  rides on a row and through the trim, the cache, the panel's side,
  the record's counts, a mark's tie). 46 were caught at first; two
  checks were added (a big man's combination weighed by his own
  spreads, a marks file that carries a tie) and then 48 of 48, the
  control passing (`mk_war_page_mutants.py`).
- A real file through the page (`war_real.js`, `war_real_check.py`):
  the props run's own file for 27 Nov from the offline rig (1,133
  props, 11 games, 11.96 MB) loaded into the built page. 1,126 rows
  carry the replays' read and each game's table rides on one row (38.6
  KB for the night). Loaded a game at a time so every pair of a game's
  four likeliest legs is listed: 66 pairs (28 of teammates, 36 of the
  two clubs, 2 of one man; legs on threes, assists and rebounds +
  assists), every one read on the page as Python's own arithmetic on
  the same file makes it, the tie and the chance to the page's
  rounding. No page errors, and a real man's panel carries the block.

### 10. On record

- Overtime is short in the replays (section 3). It costs the starters
  a little spread in the tail and nothing measurable at the line.
- Starters of the two clubs: the minutes' tie is +0.138 in the replays
  against +0.213 real on the graded nights (+0.117 against +0.126 on
  the three seasons, where the reads are plain).
- Teammates' scoring ties are a little weak: points with a teammate's
  threes -0.034 in the replays against -0.051 real, points with points
  -0.055 against -0.065.
- The replays' spread on threes is 4% narrow (1.036) and their shape
  is the worst of the markets (78 off even, where points are 5).
- Not built: the replays' chance in the card's blend (a tie with the
  curve, so nothing to gain); a counted chance for a whole ticket
  (noise at 6,000 replays); the alternate lines priced against the
  book (the file carries no alternate prices, and pulling them costs
  credits).
- The record tile on the page is the test from here: the pairs joined
  at the tie, said against landed, night by night.

## The upset watch on nineteen seasons: 29 Nov 2026

The user, with the backup of the 29th: "Props didnt do to well. And can you
look at the patterns for the upsets on the upset watch for the game lines?
They all hit and id like to explore what we can exploit there to help with
more wins."

The answer in one line: the upset watch went 3-0 on the 28th and is level
on the season; on nineteen seasons of closing moneylines the short dog the
sheet had been scoring is priced right, and one spot holds, the favourite
coming off an overtime game. The short dog came off the score and that
spot went on it, small.

### 1. The night of 28 Nov

Four games. The moneyline favourites the user marked went 1-2 (Hornets
-260 lost, Thunder -650 lost, Rockets -600 won; -1.83u). The upset watch
named three dogs and all three won: the Bulls at +100 (a short dog, the
Pacers missing 76 minutes of regulars), the Nets at +210 (the Hornets
missing 62) and the Bucks at +460 (the Thunder missing 84).

Props, on three of the four games (283 props, every one with the war
machine's read): the LEANs 2-10, all unders; the listed pairs 0-8 where
41.9% was said; the three-leg ticket lost. The replays against the curve
on 275 graded props: Brier 0.2631 against 0.2640, and where the two took
different sides the replays' side went 13-9.

### 2. The watch's own record, 38 nights

Every card the page drew this season (`upset_page.js` through the
published page on the backup, `upset_season.py`): 146 cards on 38 nights.

| | Cards | Won v asked | Units |
| --- | --- | --- | --- |
| Every card | 60-86 | 41.1% v 39.9% | +0.54u |
| The scored ones (a short dog, +4 points) | 39-45 | 46.4% v 47.2% | -2.41u |
| Watched only | 21-41 | | +2.95u |
| The favourite missing 80+ minutes | 10-6 | | +10.16u |
| ... 60 to 79 | 13-25 | | |
| ... 40 to 59 | 11-23 | | |
| A short dog, the favourite missing 20+ | 21-27 | | -3.73u |
| A short dog, the favourite missing under 20 | 18-18 | | |
| Priced +150 to +249 | 14-17 | | +9.40u |

Level, and the scored signal the worse half of it. Three in a night is
what a list of dogs does now and then.

Those are the cards as the page of the 28th drew them. Six of the scored
ones sat at level prices (-110 a side), where the board named the home
club and the engine had lifted the road club; counted by the side the
sheet lifted, as the page counts them from the 29th, **the scored short
dogs are 37-47 (44.0% where the prices asked 47.2%), -6.22u**, and the
record's own line, which also holds a row with no card, reads 38-47. The
new page on the same backup draws 129 cards (the forty-to-fifty-nine
minute and back-to-back cards are gone): 55-74, +6.23u; the 45 watched
ones 18-27, +12.45u; the 13 that name a favourite off overtime 5-8 where
29.5% was asked, +3.45u; the 48 that name a favourite missing 60 or more
20-28, +8.15u.

### 3. Nineteen seasons of closing moneylines

20,735 games with a dog by the closing prices: sixteen seasons from
sportsbookreviewsonline's archive (2007-08 to January 2023, 18,265 games)
and the three recent ones from the season files (2,470). Each line is the
dog's side: won against its fair chance (the two prices with the vig taken
out), the gap in points with its standard error, and a unit a bet at the
closing price (`upset_sbr.py`).

| The dog's fair chance | Games | Won v priced | Gap (se) | A bet |
| --- | --- | --- | --- | --- |
| Every dog | 20,735 | 31.4% v 31.1% | +0.3 (1.0) | -3.7% |
| 0 to 10% | 861 | 6.3% v 7.5% | -1.2 (1.4) | -22.3% |
| 10 to 20% | 3,366 | 15.7% v 15.5% | +0.2 (0.4) | -3.0% |
| 20 to 30% | 4,821 | 24.9% v 25.3% | -0.4 (0.7) | -5.4% |
| 30 to 35% | 2,916 | 33.1% v 32.6% | +0.5 (0.6) | -2.2% |
| 35 to 40% | 3,169 | 38.2% v 37.5% | +0.7 (0.8) | -1.6% |
| 40 to 45% | 3,127 | 43.8% v 42.6% | +1.2 (1.4) | -0.7% |
| 45 to 51% | 2,475 | 47.4% v 47.1% | +0.3 (0.3) | -3.4% |
| **40% or better, the sheet's short dog** | **5,602** | **45.4% v 44.6%** | **+0.8 (1.3)** | **-1.9%** |

The short dog by era: +0.4 on 2007-15 (2,482 games), +1.0 on 2015-23
(2,460), +1.9 on the three recent seasons (660, one standard error). At
home -0.2 (2,593), on the road +1.7 (3,009; +0.2% a bet). Season by season
it beat its price in 12 of 19 and paid in 5; single seasons run from -2.6
to +5.7, so two seasons at +5.6 is what two seasons can say by themselves.

**Against the measurement of 16 Oct.** That one read +5.6 points on 626
games of two seasons, the same in each, and the +4 on the sheet was
two-thirds of it. It used the 6:30 pm snapshot. The 2024-25 file read
again, the books' middle of each book's own de-vig
(`short_dog_recon.py`):

| 2024-25, the short dog | Games | Won v priced | Gap (se) |
| --- | --- | --- | --- |
| The noon snapshot, retail books | 305 | 44.3% v 44.6% | -0.4 (0.1) |
| The 6:30 pm snapshot, retail books | 288 | 47.9% v 44.6% | +3.3 (1.1) |
| The last snapshot before the tip, retail books | 312 | 46.8% v 44.5% | +2.3 (0.8) |
| The 6:30 pm snapshot, Pinnacle's own de-vig | 277 | 50.9% v 44.6% | +6.3 (2.1) |
| The close (the sweep's rows) | 306 | 47.1% v 44.5% | +2.5 |

So the same season says -0.4, +2.3, +3.3 or +6.3 by the hour and the
book that defines the dog; 2025-26 at DraftKings' close says +2.0, this
season -1.2 on 80, and the sheet's own scored cards 37-47. The long
record's +0.8 is the read. A dog at 40% or better is priced about right,
and a dog priced right loses the vig.

Also read there and nothing: the favourite on no rest laying ten or more
(452 games, 13.1% v 13.6%, -12.0% a bet), which the watch had been naming;
the favourite on no rest with the dog rested (2,012 games, +0.1); the
months (April +0.1 on 1,926 games, where the page's stage-of-season watch
says fewer upsets: to be re-read before March).

### 4. A scan of 59 spots, found on one half and tested on the other

`upset_scan.py`: 59 spots (rest, travel, streaks, last game, last
meeting, records, form) found on 2007-08 to 2014-15 (9,524 games) and
tested on 2015-16 to 2022-23 (8,741). **None** holds two standard errors
on both halves. The nearest:

| Spot | Found on (se) | Tested on (se) |
| --- | --- | --- |
| The favourite off an overtime game | +3.6 (1.9), 563 games | +4.5 (2.1), 471 |
| The favourite on a run of 5+ wins | +3.1 (2.1), 814 | +2.4 (1.5), 718 |
| The dog on its 4th+ straight road game | +2.5 (1.6), 749 | +2.7 (1.7), 766 |
| A losing favourite (under .450) | +1.4 (1.2), 1,688 | +4.0 (3.1), 1,382 |

Things that looked like something on one half and were nothing on the
other: the favourite having scored 125+ last time (+5.7 then +0.6), a road
dog getting ten or more (-2.1 then +1.6), the dog having lost the last
meeting by one to five (-2.5 then +3.6).

### 5. The favourite off an overtime game

The one spot that is the same on every set of seasons (`upset_ot.py`):

| The favourite's last game went to overtime | Games | The dog won v priced | Gap (se) | A bet |
| --- | --- | --- | --- | --- |
| All | 1,136 | 36.3% v 32.2% | +4.1 (3.0) | +6.6% |
| 2007-08 to 2014-15 | 564 | 36.2% v 32.4% | +3.7 (2.0) | +6.3% |
| 2015-16 to 2022-23 | 471 | 36.9% v 32.4% | +4.5 (2.1) | +8.2% |
| The three recent seasons | 101 | | +3.9 (0.9) | |
| The favourite at home | 742 | 35.7% v 30.3% | +5.4 (3.3) | +10.7% |
| The favourite on the road | 394 | 37.3% v 35.7% | +1.6 (0.7) | -1.2% |
| The dog priced 35 to 51% | 519 | 48.9% v 42.0% | +6.9 (3.2) | +12.4% |
| The dog priced 20 to 35% | 420 | 29.8% v 28.4% | +1.3 (0.6) | +0.1% |
| The dog priced under 20% | 197 | 16.8% v 14.4% | +2.4 (1.0) | +5.1% |
| No rest since the overtime | 191 | 40.8% v 34.6% | +6.3 (1.9) | +17.0% |
| One day | 716 | 34.9% v 31.8% | +3.1 (1.9) | +2.0% |
| Two days | 173 | 37.6% v 31.9% | +5.7 (1.7) | +15.3% |

The favourite's own side in those games loses 10.2% a bet. The DOG off
overtime (the favourite not) is nothing: 1,106 games, 29.8% v 31.3%.
5.5% of games have the favourite off overtime, 59 a season.

Against the spread (`upset_ot2.py`, 22,722 games with a closing number,
the home side's usual margin taken out): a club off overtime whose
opponent is not runs 0.62 points under its number (t -2.4, covers
1017-1122); **as the favourite 1.32 under (1,053 games, t -3.4; -1.47,
-0.81 and -2.75 on the three sets of seasons)**, as the dog level
(+0.03). The favourite at home 1.48 under (t -3.1, covers 299-368).

What speaks against it, and why it is scored small:

- It came out of a scan of 59 spots. The largest of 59 empty spots runs
  to about two and a half standard errors by itself; this one is 3.0.
- On the scan's own two halves it is 1.9 and 2.1, just under the bar.
- Season by season it is lumpy: the dog beat its price in 10 seasons of
  18, and five big seasons (+19.4, +13.6, +19.2, +15.6, +10.3 points)
  carry the mean.
- A unit a bet reads +6.6% with a standard error near four.
- 2023-24, a season no scan here had read for it (covers.com's closing
  spread with the ledger's overtime flags): the favourite off overtime
  ran 0.56 under its number on 56 games (27-28 against the spread), the
  same way and no more than that.
- This season on the page's rows at the slate's prices: the dogs 5-8,
  38.5% where 28.2% was priced, +3.45u.

### 6. Who did not play: four seasons of box scores

`upset_out.py` on 3,707 games of four seasons, 2,471 with both
moneylines. A regular is a man of 20 or more minutes a game over his
last ten; this is hindsight, who in fact did not play, where the page
reads the injury list at slate time.

| The favourite's regulars missing | ATS (the dog) | The dog won v priced | Gap (se) |
| --- | --- | --- | --- |
| 0 to 19 minutes | 532-539 | 27.5% v 29.3% | -1.8 (1.0) |
| 20 to 39 | 615-601 | 30.7% v 30.6% | +0.1 |
| 40 to 59 | 274-277 | 31.0% v 31.5% | -0.5 |
| 60 to 79 | 173-176 | 35.9% v 31.0% | +4.9 (1.8) |
| 80 or more | 254-231 | 34.6% v 33.4% | +1.2 (0.5) |
| **60 or more** | **427-407** | **35.1% v 32.4% (646 games)** | **+2.7 (1.5)** |

Forty to fifty-nine minutes, where the watch had been naming it, is
nothing. From 60 the dog runs +2.7 points (1.5 standard errors, +2.3% a
bet): the books price most of it. By season the 60+ line reads +2.5,
+3.9, then -0.8 this season; the 80+ line covered 56.0%, 52.5% and 53.8%
and then 15-25 this season. Sharper cuts, each on a hundred or two
games: the favourite's missing minutes less the dog's at +60 or more,
ATS 91-68 and the dog 52-65 outright where 37.2% was priced (+7.3, 1.7
se); sixty minutes NEWLY missing (they played its last game), ATS 70-50
and +7.2 (1.5 se); a favourite laying three or less and missing 60+, the
dog 85-71 where 45.8% was priced (+8.6, 2.2 se). The dog's margin on the
favourite's minutes missing less the dog's: +0.116 of a point per ten
minutes (t 2.9), by season +0.04, +0.14, +0.30 and -0.23.

**The short dog against a favourite missing 60 or more** (`upset_short.py`,
three seasons): 105-97, 52.0% where 44.9% was priced (+7.1, 2.0 se; 48-42
in 2024-25, 45-40 in 2025-26, 12-15 this season). Two standard errors on
202 games and level in the season at hand: named on the card, not scored.
Last night's Bulls were this spot.

### 7. What changed on the sheet

`totals/nba.py` and `web/nba.engine.js` (the same arithmetic; 83 shared
cases):

- **The short dog is off the score.** `SHORT_DOG_LIFT` is gone. A dog the
  book makes 40% or better is named on the watch with its long record
  and its moneyline is the book's own number, shown and not picked.
- **The favourite off an overtime game is the scored signal.**
  `OT_FAV_MARGIN` 1.0: a point of margin to the dog on the moneyline
  only (about three points of chance at a pick'em, two and a half on a
  +240 dog, where +4.1 was measured). The moneyline is tagged
  (`informed`, `sig: "ot"`, and the side lifted, `dog`), so the side is
  pickable where the price is below its chance, and the record keeps the
  spot on a line of its own. The spread and the total are not touched.
- Whether a club's last game went to overtime is read off the slate's
  own form (`nbaform`, each club's last games with how each ended), so
  slate.py is unchanged and no file changes hands. The engine reads it
  through `txt("nbaform")`, which is the row's own inputs when a stored
  row is scored (Rescore card, a slate filling a row) and the form's box
  otherwise. The first build read the form's box outright, so a row
  re-scored from the card would have missed the signal: the Rescore
  check in the harness found it before it was published.
- **A row already on the card** when the page is reloaded keeps what it
  was made with. Rescore card re-makes every ungraded row by the rules
  of the day (the four points off, the point of margin on where the
  favourite is off overtime); graded rows are a record and stay.
- The favourite's missing minutes are named from 60 (`UPSET_FAV_OUT_MIN`,
  was 40). The favourite of ten or more on a back to back is off the
  watch (`UPSET_BIG_FAV` gone).

The page (`web/callsheet2.tail.js`):

- The board's upset cards and the matchup's upset card say which signal
  is scored and which are watched, each with its record in a phrase.
- **Who the dog is.** `dogIsListed`: the side the engine lifted where it
  named one; else the longer price; at level prices the road club, as
  the engine has it (the home club is the favourite at 50%).
- **Rows made before the change** keep the chance they were made with. A
  short dog scored between 16 Oct and 28 Nov stays a scored card and
  says so ("scored +4 points when this row was made; watched from 29 Nov
  2026"); a favourite off overtime on an older row is named as not
  scored then.
- **The record.** "The short dog, scored to 28 Nov 2026 and watched
  since" keeps the old rows; "the dog against a favourite off overtime"
  is the new line. Both now count the dog by the board's rule. The old
  line read the plus sign, so a dog priced -105 against -115 that won
  was counted as a loss.

### 8. The props of the 28th, and the pairs' legs

Not a new leak (`props_short.py`, 22,751 graded props on 37 nights
joined to the box scores): the sheet's unders on a club missing 60 or
more minutes are 552-475 (53.7%, -1.7% a bet) against 702-609 (53.5%) on
clubs missing under 40. Every under 1521-1308 (-1.4% a bet), every over
697-724 (-9.3%). A 2-10 night is inside that.

The pairs are a different matter and it is in the legs, not the tie
(`pairs_legs.py`, `pairs_legs2.py`): a game's four likeliest legs (1,132
legs) were said at 64.5% by the sheet, 62.3% by the book's own prices,
and landed 60.5% (-4.0, 2.2 se by night). The pairs made of them
(1,698): said 41.6%, both landed 37.9% (-3.8, 1.7 se). With each leg at
the book's own chance the pairs say 38.9% (-1.1). The sheet's edge over
the book is real at about a sixth of its size across every pick at 52%
or better (15,639 picks: +0.15, 0.17 se), so the legs the sheet likes
most are the ones it overstates most. Measured here and built the same
day on the user's word ("make it awesome"): see "The apps' own numbers"
below, which also corrects "the book's own prices" above (the file's
`pb` carries the consensus shift; the carded book's two prices with the
vig out say 61.2% on these legs, not 62.3%).

### 9. Testing

- Python: 558 tests (`tests/test_nba.py`: the short dog watched and
  moving nothing, the favourite off overtime scored a point of margin,
  the watch naming its signals).
- The shared cases: 83 (45 MLB, 21 NBA, 17 WNBA), three new (the
  favourite off overtime; the DOG off overtime and an overtime two
  games back, both nothing; a road favourite off overtime).
- The page's harness, 1,448 checks: the form (the short dog watched, the
  dog off overtime, an overtime two games back, the favourite off
  overtime scored); who the dog is at level prices and at a minus price;
  the missing minutes from 60; no back-to-back watch; rows made before
  the change; the record's two lines; Rescore card; and the decision's
  examples moved to the new spot (a moneyline the sheet lifts is now a
  dog against a favourite off overtime; the read's example is -110
  against -120 at a spread of a half, since a point of margin reads the
  old one at a level 50.0%).
- Mutants (`mk_upset_mutants.py`): 45 copies of the built page, one line
  broken in each (the margin's size and sign, whose last game is read,
  the first game for the last, the tag and the side it names, the
  thresholds, the dog at level prices and by the shorter price, the old
  rows' flags, the record's split, its plus sign and its two lines
  swapped, the form's box for the row's inputs): 45 of 45 caught, the
  untouched copy passing.
- The season's backup through the built page (`upset_page.js`,
  `upset_record_real.js`, `upset_new_read.py`): 285 NBA rows on 38
  nights, no page errors, the cards and the record's lines as section 2
  has them.

### 10. On record

- The page's minutes missing are the injury list at slate time,
  long-term absentees included; the measurement's are who did not play,
  by last-ten minutes. The two are not the same thing.
- The stage-of-season watch ("fewer upsets" after the deadline and in
  the last two weeks) was not re-read; nineteen seasons show nothing in
  April. Before March.
- Built the same day, in the next section: the pairs' legs at the apps'
  own number. Not built: a
  lift for the short dog against a favourite missing 60 or more (two
  standard errors on 202 games, level this season); the favourite on a
  run of five or more wins (+2.4 on 1,765 games, 2.4 se, a bet +1.5%).
- The record's two lines are the test from here.

## The apps' own numbers: 29 Nov 2026

The user, told that the pairs were listed about three points high and
that no props list had a measured edge: "make it awesome". From the
night of 29 Nov a ticket's leg is priced at what the apps' own prices
say, the pairs and the tickets say what their price takes, and the
lists are headed as what the record makes them: a watch list. The sheet
still chooses the legs. Nothing new is scored. Lab scripts are in the
session's scratchpad under `lab/` (`hp_*.py`, `hp_dump.js`,
`mk_lab_page.py`); the fixture's generator is in the repo
(`tools_hp_fixture.py`).

### 1. What a leg is worth

The 29 Nov backup: 38 nights of props, 30 of them (28 Oct on) keeping
every app's line and two prices on each row. 216,240 quotes, a quote
being one side of one line at one app (`hp_quotes.py`,
`hp_quotes2.py`).

- A side lands as often as its own two prices say with the vig out:
  inside a point from 40% to 60%.
- The heavy side runs short: said 60 to 64%, landed 59.9% where 61.6%
  was said (-1.8, 2.2 se by night); 64 to 70%, -1.9 (2.3 se). By price:
  -249 to -200, -2.1 (2.1 se), -9.5% a bet; -299 to -250, -2.8 (3.4 se),
  -10.0% a bet; 9,144 quotes at -200 or shorter. The long side: +150 to
  +199, -0.8% a bet; +200 or longer, +2.0% (1,716 quotes).
- That shortfall is mostly one stretch. To 13 Nov overs landed about
  three points under their prices at every level (the over-shade
  weeks); from 14 Nov overs at 60% or better are -0.4 and unders -1.4.
  A shrink toward a coin fits at 0.896 (se 0.033 by night; 0.851 to 13
  Nov, 0.952 from 14 Nov) and buys nothing walk-forward (Brier 0.23305
  against 0.23306). **Not built.**
- Every pick the apps' middle makes 60% or better: 1,276 picks, 62.5%
  said, 62.5% landed (from 14 Nov: 490, 62.3% against 62.7%).
- The pairs' legs themselves (`hp_top.py`, `hp_legs.py`: a game's four
  likeliest by the sheet at 52% or better, 912 legs from 28 Oct): the
  sheet said 64.2%, the file's `pb` (the consensus shift in it) 63.1%,
  the carded book's two prices with the vig out 61.2%, and 60.1%
  landed. Brier: 0.2390 for the middle of the apps on the line, 0.2393
  for the carded book's de-vig, 0.2408 for the sheet. Where the sheet
  sat four or more points above the apps' number the leg landed with the
  apps (from 14 Nov: 6.0 under the sheet's reading on 142 picks). Over
  every pick the sheet's gap from the book is real at +0.14 of its size
  (se 0.15).

So the number a leg is priced at is **the apps' own**: the middle
(median) of every app the row keeps on the leg's line, each with the vig
out.

### 2. A longer price than the other apps' is not a bet

`hp_shop.py`: at the four apps the user bets (Fanatics, DraftKings,
FanDuel, BetMGM), 2,138 quotes whose price beat the middle of the other
apps on the same line. The others said 50.7%, 49.3% landed, the price
asked 49.9%: -1.2% a bet (se 1.8). The best of the four prices on a
prop and side each night, 2,106 of them: -1.2% a bet (se 1.7), +1.0%
from 14 Nov (se 3.1). There is no shopping edge in this file, only vig
to save.

### 3. The lists as they were listed

- The same-game pairs, 304 on 38 nights: 130-174 (42.8%). The sheet
  said 47.0%; the same legs at the apps' numbers say 39.5%. By stretch:
  to 4 Nov 65-55, 5 to 13 Nov 33-39, 14 to 20 Nov 16-40, 21 to 28 Nov
  16-40.
- The tickets kept at grading, 116 graded: 27-89 (23.3%). The sheet
  said 32.8%, the apps' numbers 27.0%. The ones marked taken: 1-9.
- The singles, for the record: the BET band 340-341; the LEANs about
  1,880-1,701 at the price posted for about -122 units.

No list has a measured edge. The apps' number explains most of the
pairs' miss and all of the tickets'.

### 4. Rules replayed

`hp_replay.py`, `hp_replay2.py`, `hp_mk.py`: 240 pairs from 28 Oct,
every one priced at the apps' numbers, eight a night.

- As the page chose them: between 81-159 and 93-147 by how they are
  ranked.
- The sheet's four likeliest a game, no leg priced -200 or shorter: 88-152
  (36.7%) where the apps' number said 35.9% and the prices asked 38.6%
  (-4.7% a pair, se 10.1).
- The apps' four likeliest a game, the same price rule: 86-154, said
  38.0%, -10.7% a pair.

No rule is a winner (the standard error of a pair's return is 10 to 15%
on 240). The sheet's choice with the heavy legs out was the least bad
and the best calibrated, and is the rule built.

The page's own code with the rule switched on from 28 Oct in a lab copy
(`mk_lab_page.py`, `hp_dump.js`, `hp_verify.py`): 240 pairs, every
chance and every price equal to arithmetic done apart from the page (0
differ), 94-146 (39.2%), said 36.1%, asked 38.9%, +2.7 units. Its eight
a night are the lab's on all 22 nights from 5 Nov; the seven nights
before it differ because the page built those pairs from the carded
legs, an app each, which is why this count and the 88-152 above are not
the same number.

### 5. The pairs the price did not take from

`hp_gives.py`. With the rule replayed, 45 of the 240 pairs paid more by
the two prices multiplied than the fair price for their chance. Every
one of the 45 was **one man's two markets** (44 at the measured 1.15,
one at 1.5): the factor lifts the chance and the product of two prices
knows nothing of it.

- They landed 24-21 (53.3%) where the page's number said 40.4%; every
  one-man pair, 29-25 (53.7%) where 39.6% was said. About two standard
  errors on 54 pairs: tied tighter than 1.15 on legs this far from the
  median, or luck.
- The +18.2 units at the two prices multiplied are not money. An app
  prices one man's two markets as tied and quotes well under the
  product, and the odds feed carries no same-game quotes, so whether an
  app's own quote is ever long enough cannot be measured here.
- On singles nothing of the kind: of 12,671 picks the sheet read 52% or
  better, 97 had a price at one of the four apps that beat the apps'
  number; 53.6% landed where 54.1% was said (+0.9% a bet, se 9.9).

So a card never says a price gives. Where the two prices multiplied are
no shorter than fair it says **the app's own price decides** and names
the fair price to hold that quote against. The record's tile says the
one-man pairs apart, since their units at the two prices multiplied
flatter them.

### 6. What was built (the page only; no file to copy)

`web/props.engine.js`:

- `PROPS_HONEST_FROM = "2026-11-29"`, `propsHonestOn(date)`.
- `propHonestAt(row, line, side)`: the middle of every app in the row's
  `books` that posts that line, each with the vig out; the carded
  book's two prices where the row keeps no app on it. An app that posts
  another line is no part of it, and a leg read at that app is read at
  that app's line.
- The sheet still chooses: a game's four likeliest by the sheet at 52%
  or better make the pairs, and the tickets are ranked by the sheet's
  chance and expected value (`sch`, `sev`), as the lists were tested.
- From that night no leg of a pair is priced -200 or shorter: not on
  its card, and not at the ticket's app (an app where a leg is so priced
  is chosen only when every app is, and such a pair is left off).
- A pair's card: "both land X% by the apps' own prices, fair at +N ·
  pays ... needs ...", each leg at the apps' number with the sheet's
  beside it, the sheet's reading of both, and a verdict: "the price
  takes N%" (one less the chance times what the two prices multiplied
  pay) or "the app's own price decides". No card priced at the apps'
  number is drawn as agreed (`propsAgreed`), on the page or the phone
  sheet.
- A pair's panel: six tiles (both land, the two prices multiplied, what
  the price takes or the fair price, the sheet's reading, the two
  legs), the arithmetic in words with how many apps made each middle,
  and the same ticket at each app, the one with a leg at -200 or shorter
  marked; that table's last column is headed "lands less needs", not
  "edge", and is never green.
- The two-leg and three-leg tickets: each leg at the apps' number (the
  sheet's beside it), "the price takes N%" where "edge" stood, and a
  line that the ticket is a watch and not a measured edge.
- What is kept keeps it: a marked pair (`pairsAt`: `hon`, `sheet`, each
  leg's number sixth on its line) and a ticket kept at grading (fifth on
  its leg), to six places so the kept ticket prints the tenth the card
  printed.
- The heads: the pairs, both ticket lists and the LEANs are headed as a
  watch list from 29 Nov with the record behind them (`PROPS_WATCH`,
  and the LEANs' own record as the rows stand).
- The record: "Same-game pairs at the apps' own numbers, from 29 Nov
  2026 (a watch list)", with the one-man pairs said apart, and "Two-leg
  / Three-leg tickets at the apps' own numbers". Says against does on
  those tiles is the test from here.
- A night before the 29th reads as it was listed: the sheet's chances,
  every leg, "the price agrees", the edge.

### 7. Testing

- `tools_hp_fixture.py` writes `web/callsheet3-hp-fixture.json`: three
  toy games with every app's line and prices, and Python's own
  arithmetic for both rules. In it: a man posted by five apps, one of
  them not among the four bet at, and a point higher at another; a man
  priced -210 at one app where the pair's two prices multiplied are
  longest; a man priced -200 or shorter everywhere; a man carded under
  that at a fifth app and over it at all four; one man's two markets; a
  ninth pair to be cut; a ticket the apps' number would rank first and
  the sheet does not.
- The harness's case, ten checks held to that file to the tenth of a
  point: the night's eight pairs; the same rows on a night before the
  rule; the first night (the 29th priced at the apps' numbers, the 28th
  as it was); a pair's panel; a one-man pair's panel and a leg at an
  app's other line; the old panel; the tickets; the old tickets; a
  marked pair through a later run that moves a price; the record with
  both nights graded.
- The Example's three older pair checks take the new look, with the
  arithmetic held (what the price takes, the fair price).
  `tools_check_tickets.js`, the brute-force ticket checker, holds a
  card's chance to the apps' numbers from the 29th and still reads "the
  best one left" on the sheet's.
- 1,458 checks pass, 83 cases.
- Mutants (`mk_hp_mutants.py`): 52 copies of the built page with one
  line broken in each (the middle taken as a mean, a minimum, the lower
  of two, unsorted; the side turned; the vig left in; an app on another
  line counted; only the four apps; the carded book always added; the
  date a day either way and the comparison strict; what the price takes
  as points, rounded down, always a number; the fair price from the
  wrong chance; a card drawn as agreed; the heavy legs and tickets let
  in; the heavy app chosen; a leg at an app's other line read at the
  card's; the sheet's chance said for the apps'; the ranking by the
  apps' number; what a kept ticket and a marked pair store, to four
  places and not at all; the record's splits; the heads on every night;
  the list sorted by the sheet; nine listed; the apps table called an
  edge and drawn green). 51 caught by the case, the other (the last-five
  list ranked by the apps' number) by the brute-force checker; the
  untouched copy passes both.
- Found by the case before anything was published: a kept ticket stored
  the apps' number to four places and printed 52.8% where its card had
  said 52.9%. Six places.
- The season's backup through the built page (`hp_dump.js`,
  `hp_verify.py`): no page errors; every pair and kept ticket of the 38
  nights before the rule reads as it did.

### 8. On record

- The pairs listed from 14 Nov landed 32-80 where even the apps' number
  said 39.8% (-11.3, 2.2 se). Not explained by the price.
- Threes are 221 of the 404 pair legs from 14 Nov, and heavy threes
  unders ran three to five points under their prices (1.1 to 1.5 se).
- The consensus shift reads overdone on the likeliest legs (63.1% with
  it, 61.2% without, 60.1% landed).
- One man's two markets landed far more often than 1.15 says on 54
  pairs. The replays' tie has priced them from 28 Nov where the file
  carries it; the watch tile's line is the test.
- An app's same-game quote is the one number the page cannot see. The
  fair price on a card is what to hold it against, and on the evidence
  a longer price than fair is break-even at best.
- Two level legs of a ticket are ordered by their row ids compared as
  text, as they always were; a night's order can differ from another's.
- Not built: the favourite's shrink (section 1); any rule that bets a
  longer price (section 2); a change to which legs the sheet chooses
  (section 4).

## The night of 29 Nov, and the singles against the apps' own number: 30 Nov 2026

The 30 Nov backup (the page and `slate.py` unchanged; lab scripts in the
session's scratchpad: `night_page6.js`, `espn_finals_xcheck.py`,
`night35_verify.py`, `singles_apps.py`, `singles_plus.py`,
`out_lever_check.py`).

### 1. The night

- Ten games, the finals and the halves the same as ESPN's board on all
  ten; none went to overtime.
- The call as given, one a game: 7-3 (the best number 3-2, the sheet's
  own read 3-0, the likelier winner 1-1). The season: 179-115-1, +1.6
  units.
- The favourites went 5-5. The upset watch carded six dogs, all watched
  and none scored (no favourite was off an overtime game, and none is on
  30 Nov): 3-3, the three short dogs 2-1.
- The props: the one BET won, the LEANs 10-7 (+0.7 units). The five the
  user marked, priced -143 to -200: 3-2, -0.27 units.

### 2. The first night at the apps' own numbers

- The same-game pairs: 3-5 where the apps' numbers said 37.8% (-0.57
  units at the two prices multiplied; one man's two markets 1-1). The
  eight re-made from the backup's own rows apart from the page: 0
  differ; no leg priced -200 or shorter; every leg among its game's four
  likeliest by the sheet.
- The first card of the night was one man's rebounds with his rebounds +
  assists, joined at the replays' tie at 1.57 of the product: 41.4% to
  land, fair at +142, the two prices multiplied +247. The card said the
  app's own price decides. It lost.
- The tickets kept at grading: the last-five rule 3-0 (+4.42 units), the
  best-chance rule 0-3; said 34.6% (two legs) and 19.7% (three). The
  four whose legs all played re-make exactly.
- The 38 earlier nights read as they did the day before; no page
  errors.

### 3. The singles against the apps' own number

What section 1 of "The apps' own numbers" found for the pairs' legs,
read on the picks themselves: every graded BET and LEAN on the 31 nights
that keep every app's prices, 3,214 picks, the apps' own number being
the middle of every app on the carded line with the vig out.

- The sheet said 56.1%, the apps 51.2%, the carded price asked 54.5%,
  and 52.5% landed: +1.3 on the apps' number (1.0 se by night), -3.6 on
  the sheet's (2.6 se), **-3.6% a bet** (se 2.4). By the apps' number
  the price takes 6.0% of a unit on the average pick.
- What the sheet adds does not grow with what it claims: +0.8 on the
  apps' number where the sheet sits under 2 points above it, +1.5 at 2
  to 4, +1.3 at 4 to 6, +0.7 at 6 or more (747 picks: 58.4% said, 51.5%
  landed).
- By the carded price: -200 or shorter 35-31 where the price asked 68.4%
  (-22.7% a bet, se 9.8); -199 to -150, 159-102 (-1.8%); -149 to -120,
  622-523 (-2.7%); -119 to -100, 754-777 (-6.0%, se 3.0); even money or
  longer 118-93 (+13.0%, se 6.2). Of those 211, 152 are from 28 Oct to 4
  Nov, under the blend before the one that stands; from 5 Nov they are
  32-27 (+9.5%, se 13.2), the page's own tile, and 13 picks from 14 Nov.
  A list to test, as it is headed.
- By stretch: 28 Oct to 4 Nov -4.2% a bet; 5 to 13 Nov +4.6% (+5.8 on
  the apps' number, 3.5 se); 14 to 20 Nov -9.9%; 21 to 29 Nov -15.4%
  (se 6.8). From 14 Nov the picks are 250-253 where the apps said 53.6%
  and the price asked 56.8%: under the apps' number, as the pairs have
  been since the same night.
- The picks the user marked (112 on those nights): the sheet 60.7%, the
  apps 53.8%, asked 57.1%, landed 56.2%. Last night's five: the price
  took 1.3 to 7.8% on each by the apps' number.

So the singles are where the pairs were: the apps' own number is the
honest one, and a pick the sheet makes at a minus price has cost about
what the vig is. **Measured, not built**: the apps' own number and what
the price takes on a single's card, on the user's word. Built on 30 Nov 2026: see the price-first section below.

### 4. The "who is out" lever

Its tile reads 31-46 on the picks it moved 2% or more, the worst live
line on the props. Read on every graded row from 18 Nov, 7,403 of them:
the projections it lifted 2% or more (1,271 rows) ran +0.9% under what
the man did (0.3 se) and the over landed 48.4% where the model said
49.6%. The lever is not the leak. The picks it left alone are 116-105
where the sheet said 57.9%; the miss is the same everywhere.

On the rows the lever did not touch (3,316) the man did 3.4% more than
the projection (6.6 se by night) and the over landed 49.4% where the
model said 48.1% and the book 49.6%. The model's over chance sits about
a point low on these eleven nights; the book's own is level. On record,
not acted on.

## The price first: what made the props worse, and the list in the picks' place: 30 Nov 2026

The user, told the BETs and LEANs had gone 250-253 from 14 Nov: "Whatever is making it worse needs to be fixed and optimized".

### 1. What made it worse (the 31 nights that keep every app's prices)

- **The market, not the run.** With no model the over landed 3.8 points under the apps' own number from 28 Oct to 4 Nov and 2.9 under it from 5 to 12 Nov: every under at the price posted about broke even (+0.7% and -0.5% a bet, vig and all) and the overs lost 12 to 13%. From 13 Nov the board is level (+0.1, +0.3) and both sides lose 5 to 8%. The sheet called four unders in five and rode the tilt (lab `fix_decomp.py`).
- **Not the engine.** 21,243 graded rows projected again by the run of the morning of 13 Nov, by the first pass and by `slate.py` as it stands (lab `fix_replay.py`, `fix_replay_read.py`). The slope of the over less the apps' number on the run's own chance less it: +0.22, +0.26, +0.34 from 5 to 12 Nov; -0.10, -0.07, -0.01 from 13 to 29 Nov. No lever alone holds (`fix_levers.py`); an app's line a point off the others pays nothing (`fix_offline.py`: -4.5% a bet on 7,509 quotes). The BET band on these nights: 358 picks, 49.4% landed, -9.4% a bet.

### 2. What tracks results: the sharp book's number

- At the four apps, on a line Pinnacle posts, 41,772 quotes: a price's return = +0.04% (se 1.72) + 1.00 (se 0.28) x its edge by Pinnacle's two prices with the vig out (lab `fix_sharp.py`). As the anchor: Pinnacle 0.91, FanDuel 0.74, ESPN Bet 0.76, BetRivers 0.61; DraftKings 0.24, BetMGM 0.22, Bovada 0.14 (`fix_anchor.py`, `fix_anchor2.py`). The middle of the other books where Pinnacle does not post: nothing (a price 3% or more over it, 48-66).
- **The rule of record** (`fix_rule3.py`): a price at one of the four apps on Pinnacle's line, edge = fair x decimal - 1 of 1% or more, longer than -200, the prop projected, one a man a night (his best, the first met on a tie). 751 picks; 715 graded 389-326 (54.4%) where Pinnacle said 51.8% and the price asked 50.5%; +7.8% a bet (se 3.9), +56.0 units, in front 20 nights of 31; the edge alone says +2.6%. By stretch +4.1, +7.1, +10.8, +11.8%; DraftKings +5.0%, FanDuel +5.5%, BetMGM +9.8%; overs +15.6%, unders +2.9%; other bars 0% +1.8, 0.5% +2.6, 1.5% +5.7, 2% +1.1, 3% +4.8; the twelve largest edges a night 181-174 (+3.0%). Two standard errors: a test, not a proof. Pinnacle posts 42% of the props.

### 3. What was built (the page only; `slate.py` unchanged)

- `PROPS_PRICE = { from: "2026-11-30", sharp: "pinnacle", bar: 0.01, show: 12, since: "2026-11-14" }` in `web/props.engine.js`. `propsPriceList` makes the list; its cards sit in `#propsPrice` at the head of the Props tab, twelve shown and the rest folded; Take (`data-pxtake`, `togglePriceTake`) keeps the side, the line, the app and the price (`took.px`), and "moved" for such a mark is its app's price; the prop's panel leads with each app against Pinnacle's number (`propPxPanelHtml`); the record (`propsPriceRecord`) is a live tile from 30 Nov, a tile for the same rule replayed before it and a "Sharp prices" column night by night; the phone sheet carries the list (`P.px`, `m.html` in step). A night before 30 Nov shows the list replayed, for study.
- The sheet's own picks from 30 Nov are a watch list, BETs and LEANs alike: a note at their head with the count from 14 Nov live, a BET card drawn as a LEAN's, a line on each card (`n7 fairl`) with what its price takes by the apps' own prices and by Pinnacle's number, and they are off the phone sheet.
- Found and fixed on the way: the phone sheet's twelve-prop cut had slipped into a comment on 15 Nov, so every pick went to the phone.

### 4. Tested, and not yet

- The 30 Nov backup through the built page (lab `px_dump.js`, `px_compare.py`): the page's own list is the lab's 751 picks with no mismatch, 389-326, +56.02 units on 31 nights, and the sheet from 14 Nov 250-253. Two scenes on real rows (29 Nov moved to 30 Nov, `px_redate.py`, `px_scene.js`): the live list and its record, Take and untake, the panel, the phone sheet, no page errors. The full harness: 1,458 checks pass. Published as v184.
- **Not yet written** (the user was at the end of the session's allowance): the harness case on `web/callsheet3-px-fixture.json` (`tools_px_fixture.py` writes it: seven listed prices by Python's arithmetic, a push, a void, a price at -200 and one at -199, a tie between two apps, a second and a third run that move a marked price), the mutation tests, and the enhancements entry with its PDF.

## The nights of 30 Nov and 1 Dec, the price list's first two: 2 Dec 2026

From the backup of 2 Dec (41 nights of props, 27,227 rows). Finals match ESPN's board 7 of 7 and 8 of 8, no overtime; both nights through the published page (v184) with no page error.

### 1. The price list, live

- **30 Nov**: 18 listed, 10-8, +2.0 units (the twelve shown 7-5, +2.4). **1 Dec**: 26 listed, 16-9, +7.1 units, one man did not play (the twelve shown 8-3, +5.0). **Live: 26-17, +9.1 units**, 60.5% landed where Pinnacle said 52.0%. Its edge alone says about +1 unit on 43 bets: the rest is the run of two nights, and 43 bets settle nothing.
- The page's own list on the new backup is the lab's (`fix_rule3.py`, `px_compare.py`): 795 picks, no mismatch. The rule on all 33 nights: 758 graded, 415-343, +65.1 units, +8.6% a bet (se 3.8).
- The sheet's own BETs and LEANs on the two nights: 17-27, -14.9 units (30 Nov the LEANs 10-13; 1 Dec the BET 1-0 and the LEANs 6-14); from 14 Nov 267-280, -14.2% a bet.
- **The sheet's side tells nothing about a listed price** (all 33 nights): where the sheet's own side was the same 178-152, +0.9% a bet; where it was the other side 237-191, +14.5% a bet (the gap is under two standard errors). The card rightly leaves the sheet's read off.
- Live by app: BetMGM 12-8, DraftKings 9-9, FanDuel 4-0, Fanatics 1-0. Plus money 9-7, minus 17-10.
- The user marked no price on either night. The seven props marked on 1 Dec were the sheet's own (six LEANs and one with no edge, all at BetMGM, -140 to -190): 3-4, -2.2 units. One of the seven men was on the price list on another line (VJ Edgecombe OVER 4.5 at FanDuel +120, which won).

### 2. The games

- **30 Nov**: the calls 7-0 (REST 1-0, the over behind the Spurs at the Bucks, 257 on 227.5; VALUE 1-0; READ 2-0; LEAN 3-0). Favourites 6-1 (the Bucks at +500 over the Spurs at -700). The upset watch: six dogs 1-5, none scored. The user's six marks (five from the simulation, one first-half best bet) 4-2, +1.57 units. The simulation's side of the total 2-5. 112 props void, fifteen men who did not play (the Nuggets at the Pistons 46, the Pelicans at the Kings 34, the Spurs at the Bucks 24).
- **1 Dec**: the calls 3-5 (VALUE 0-2, READ 1-2, LEAN 2-1). Favourites 3-5: the Cavaliers, the Knicks, the Suns, the Warriors and the Trail Blazers lost. The upset watch: four dogs 3-1, none scored. The user's fifteen marks 6-9, -5.37 units: six moneylines on favourites 2-4, the simulation's Cavaliers lost, the first-half best bet won, the seven props 3-4. The simulation's side of the total 6-2.
- The season's calls, one a game: 189-120-1, +3.9 units; REST 8-3; READ 37-28.

### 3. The watch lists and the early total

- Same-game pairs at the apps' own numbers: 1-15 on the two nights, 4-20 since 29 Nov where 36.0% was said. A watch list, and none was marked.
- The early total: eight entries on 1 Dec, thirteen in all on two evenings. One call (a gap of 8 or more): the over on the Jazz at the Warriors at 215.5, which landed 224. Every early side 6-6. Too few to read.

### 4. Still open from 30 Nov

The harness case on `web/callsheet3-px-fixture.json`, the mutation tests, and the enhancements entry with its PDF.

## The human element, and the sheet against the odds: 2 Dec 2026

The user, after the night of 1 Dec (favourites 3-5, his fifteen marks 6-9): "Was yesterday just one of those red days or is there a pattern we can recognize and align? I still think my simulation or the model itself is still relying on ODDS instead of what the actual outcome will most likely be ... even the underdog has a real chance on any given night ... I'd like to see what the human element may be that is missing or hurting the model/simulation. Also, i do like how its starting to show first half team totals and i love those." And, the same day, with a card of the price list that said the under on a man's assists and a panel that said the over: "How come ... when i open the card it says over 6.5 assists?"

### 1. The night of 1 Dec was the prices' own bad night

By the morning prices 5.0 of the eight favourites were expected to win and three did: three or fewer comes 13.4% of the time, one night in seven. His six moneylines on favourites: 3.9 wins expected, two won (two or fewer 11.3% of the time). One loss had news in it: the Cavaliers at -165, 59.4% that morning with James Harden listed questionable, 54.7% by 5:40 pm once he sat. The Knicks (73.4%), the Suns (68.1%), the Warriors (62.6%, four regulars out and named on the upset watch) and the Trail Blazers (56.6%) were priced the same in the evening as in the morning and lost.

### 2. The sheet against the odds (lab `human1.py`, the season's 309 games with a final and both moneylines)

- **The price is right about winners.** Favourites 205-99, 67.4% where the morning prices said 67.0%. By band 57.3% v 55.4%, 63.4% v 64.5%, 71.2% v 74.4%, 92.1% v 84.9%. On nineteen seasons the same (the upset study of 29 Nov).
- **Where the simulation leaves the price it loses** (268 games with the runs' own margin). Brier: the price 0.2046, the runs' own 0.2243. The home win on the two together, in logits: the price 1.75 (se 0.35), the runs -0.82 (se 0.38). Where they stand 5 points or more apart the runs' side won 46 of 146 where the runs said 48.9% and the price 37.2% (-37.6 units); 10 or more apart 17 of 74. The runs flatten every game toward a coin (favourites the price makes 80% or more: the runs said 74.7%, 92.1% won), so the side they like is nearly always the dog. So the dog already has more chance in the sheet's own view than in the odds, and that is the view that has lost.
- **The moneyline calls the rule of 23 Nov let stand** (the runs' chance at LEAN or better and over what the price needs): 27-17, 61.4% where the runs said 69.6% and the price's own chance was 61.3%, -1.3 units; the STRONG ones 10-8 at 76.7% said; on the third engine 1-5. They win at the price's rate. The market view's 14-4.
- **The price's move** (215 games with a later pull): the favourite's chance moved -0.16 points on average (sd 2.2); two or more against it in 25 games, where it went 16-9 at 61.5% by the later price. No drift to bet, and the user's own moneylines (49: 31-18, -3.46 units, 68.8% asked) moved -0.25 on average.
- **A regular in doubt at slate time** (304 games whose row keeps the injury list, a man of 24 minutes or more listed day to day): the favourite with one in doubt 55-28 where 66.9% was priced; where he then sat (his props void) 19-14 where 65.2% was priced, where he played 36-14 where 68.0% was. The morning price is the two together. The dog with one in doubt and the favourite none: the favourite 31-24 where 67.3% was priced (-11.0, 1.7 standard errors, one cut of six: watched, not built).

### 3. The human element on the long record

Already measured and standing: 59 spots on sixteen seasons of moneylines (rest, travel, streaks, the last game, the last meeting, records, form: none holds on both halves; the favourite off overtime is the one that is the same on every set, scored small), 274 pairs of a feature and a result on three seasons against the late number (nothing reaches t 3), who did not play on four seasons (a favourite missing 60 minutes or more, +2.7 points for the dog, named and not scored), the referees, the money's count. New on 2 Dec:

- **A club's own first half** (`h1team.py`, sixteen seasons, 18,449 games; found on 2007-15, read on 2015-23). Against a made line (last season's share of the club's implied points, 0.50 to 0.51, with what the spread adds: a tenth of a point a three-point favourite): the second night +0.00 and +0.12 (t 0.0, 0.7), the opponent's second night +0.13 and -0.00, off overtime -0.14 and -0.42, the last game's margin, the third road game running: nothing. What carries is the club's own habit in first halves to date, +0.22 and +0.17 of a point a point (t 5.6 and 4.1), and what its opponents have allowed, +0.14 and +0.17 (t 3.2 and 4.0). It is small: the fit expects a point or more in one club-game in fifty, and on the read half those went 64-49 over where it expected over and 118-103 over where it expected under.
- **This season's real lines for a club's first half** (the 124 the rows keep, eight nights from 23 Nov): the books post 0.503 of the club's implied points (sd 0.014); over 50, under 74; the favourites of four or more 14-24; the list's own kind (the rested club behind a tired favourite) 2-2. The first half's total on 309 games: over 144, under 165, 1.44 under its line. Eight nights say nothing yet.
- **The price-first rule on the game lines** (`px_games.py`, 12,258 quotes at the four apps this season): the apps' spreads, totals and first-half totals do not leave Pinnacle's number (no price 1% over it on a spread or a total, one on a first half). Moneylines 1% over it are long dogs and went 4-24 (the two-way de-vig flatters a long dog). A club's full-game total: a quote's return on its edge slope 2.82 (se 0.87, quotes of one game counted apart), and the eleven prices 1% over it went 9-2: one every four nights, watched.

### 4. What changed on the page (v185, v186; `slate.py` unchanged)

- **The list's bet at the head of the prop's panel** (`propPxOf`, `propPxBannerHtml` in `web/props.engine.js`): a prop the price list carries says so first, with the side, the line, the app, the price, what it gives, its level price and the list's own Take; what is under the box is named as the sheet's read, and the panel's own button reads "Take the sheet's SIDE instead".
- **The simulation's own moneyline is no call from 2 Dec 2026 where a price is on the row** (`NBA_SIM_ML_OFF` in `web/nba.engine.js`; `ml.off`): shown with what the price needs, off tonight's signals, and counted on a line of its own in the simulation's record ("The moneyline calls off from 2 Dec 2026"). A row before that night reads as it was given.
- **A regular in doubt** (`NBA_DOUBT`, `nbaDoubtList`, `nbaDoubtLine`): a man of 24 minutes or more listed day to day is named in the matchup's notes and beside any call on that club to win, with the season's count and the word to wait for the report. Shown, not scored.
- Tested: the harness case of 23 Nov now holds both rules (a game before 2 Dec and one from it) and the note; real rows moved to 2 Dec through the built page (`doubt_check.js`: the Heat's card names two men in doubt, the record's new line reads 1-1); 1,458 checks pass; 558 engine tests pass.

### 5. Not built, and why

- No call or score on a favourite or a dog from rest, travel, streaks or the last game: the long record says the price has them.
- No first-half club bet from habit: a fifth of a point a point, a point or more in one club-game in fifty, and no archive of the books' own first-half club lines to test it at a price. The first-half watch list stays as it is with its Take (his own marks there 3-2).
- The dog with a regular in doubt, and a club's total a price over Pinnacle's number: both watched for more games.

## The box, first piece: the sheet with nobody clicking: 2 Dec 2026

The user is setting up an old laptop to run the slate on a timer and keep tonight's sheet a tap away on his phone ("an option for me to send for a updated odds and picks whenever i need them"). The page works its verdicts out in the browser, so the first piece is a builder that does the clicks: `box/build_sheet.js` (Node and Playwright; `box/README.md`). It restores the state (the page's own backup), loads the runs' files through the page's own file box, puts the night's pending games on the card by Fill form and Add to card, asks the page for the sheet, and saves the backup again as the new state. The page's side is one hook, `window.superModelSheet(date)` in `web/phone.engine.js`, which hands back the file the Phone button saves and stores nothing (published as v187; 1,458 harness checks pass, no check of the hook itself yet).

Tested on the user's data: the pre-game backup of 2 Dec gives a sheet of 38 lines, 25 prop panels and 11 game cards in 14 seconds, opening at phone width with no script and no error, and the state round-trips unchanged; the morning's backup with a fresh `slate.py nba` file and the night's lines puts eleven games on the card with the same 44 picks the user's own page logged. Found on the way: loading a slate or an odds file never puts a game on the card, the user adds each one, so the builder does.

To build next: the runner (a cheap refresh, odds only, and a full one), the server with the button over Tailscale, the timer, the pings. The marks made on another machine reach the box only through a backup.

