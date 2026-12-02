# The slate script

`slate.py` runs on your own computer, pulls the day's MLB inputs, and writes
one file that Call Sheet 2.0's **Load slate** button reads. Nothing on the
sheet changes; the file just saves the typing. It needs Python 3 and nothing
else: no packages, no account, no key.

## What it fetches, per game

| On the sheet | Where it comes from |
| --- | --- |
| Starters, their ERA and innings | MLB's stats feed, probable pitchers and season pitching line |
| Each starter's last five starts, ERA and innings | The pitcher's game log. **Shown on the sheet, not scored**: recorded so recent form can be tested against the record |
| Runs per game, both teams | MLB's stats feed, season team hitting |
| Bullpen ERA, both teams | Built from the active roster: every pitcher whose starts are fewer than half his appearances, minus today's starters, earned runs over innings. Both numbers are printed: the whole roster and the **top five by appearances**. In the regular season the roster number goes on the sheet; in the **postseason the top five** does, because the mop-up arms do not pitch in October |
| Last-10 average total, both teams | The team's last ten finished games on the feed |
| Head-to-head average and meetings | Every finished meeting this season |
| Wind mph, direction, temp | Open-Meteo's forecast at the park for first pitch and the two hours after, resolved to out / quarter-out / cross / quarter-in / in against the park's centre-field bearing in `parks.json`. If MLB has posted its own stadium wind, that wins. |
| Roof | `dome: true` for a fixed roof. A retractable roof gets a note; tick **Roof shut** yourself if it is closed. |
| Lineups | Listed when posted, and anyone who started the team's last game but is not in today's order is named in a note |

It never carries a **line, a price, tickets or money**. Those come from the
book and are typed. The **park factor** fills from `parks.json`, which
carries Statcast's 3-year figure for every park (read 6 Oct 2026; re-read
once a season). The **WNBA** is not covered: pace, ratings,
rest and last five still come from a stats site by hand.

## Hockey (Call Sheet 3.0)

**The hockey book was retired from The Super Model on 30 Oct 2026** at the user's request: the page no longer takes hockey (a slate, odds or grade file with hockey games skips them and says so). The hockey modes below still run and write their files, for the record and in case the book is ever wanted back.

Two more double-click files: **Run NHL slate.bat** before the games and
**Grade NHL yesterday.bat** the morning after, or `python3 slate.py nhl` and
`python3 slate.py nhl-grade`. They write `nhl-slate-DATE.json` and
`nhl-grade-DATE.json`, which load into Call Sheet 3.0 the same way.

The slate reads **RotoWire's NHL lineups** and **CBS's goalie depth chart**
for the goalies (19 Oct 2026). RotoWire marks most starts *Expected* in the
morning and *Confirmed* after the morning skate, so run the slate in the
afternoon when you can, or run it twice: a game already on the card takes
the Confirmed tick from the second run but keeps the goalie it has, so if
RotoWire has changed its mind by then, pick the new goalie in the sheet's
**Who is in net** list by hand.

| On the sheet | Where it comes from |
| --- | --- |
| **Simulation** (29 Oct 2026): the game played 10,000 times shot by shot, the sim's own view and a view anchored to the carded book's number and price, as histograms the page reads any line off; **it decides the full-game and first-period totals** | `slate/nhlsim.py` beside slate.py. The profiles: each club's unblocked shots per 60 and expected-goal quality by strength state (five on five, the power play, the kill), for and against, from **MoneyPuck's shot file** (`nhl-shots-SEASON.json`, built from `shots_YEAR.zip` the slate downloads from moneypuck.com each night, or a `shots_YEAR.zip` dropped beside slate.py when the site cannot be reached), the minors taken and drawn and the time in each state from **ESPN's play-by-play** (`nhl-pbp-SEASON.json`, refreshed by the slate for the days since the last game; `Run NHL play-by-play.bat` for a past season), last season's whole as the prior (fetched once), each figure shrunk toward the league by the half-season reliability measured (`K` in nhlsim.py); the named goalies' goals against expected, shrunk hard (a goalie's figure barely moves a game, and that is the measurement: half to half r 0.11 to 0.20); tonight's referees from the game page's side panel when posted, their minors a game from `nhl-tend.json` (tools_nhl_tendencies.py, the league's measured constants, shipped with the slate); rest. The market view takes the day's `odds-DATE.json`, so **run the odds first**. The slate logs each game's own total, first period, margin, win chance, overtime share and empty-netters, the call at the book's number, and the anchored first period. The replay of 2025-26 (`tools_backtest_nhl_sim.py`): the own view's full-game lean is worth a quarter of itself against Pinnacle's close and nothing beyond the market's price; its first-period lean 61% against DraftKings' 1.5 in 2025-26 and nothing in the first half of 2024-25 (36% pooled), the book's price the sharper read; the page shrinks every chance by that before it decides |
| Goalies: the likely starter, save %, shots faced | The club's goalie page, each line blended with **half of last season's** from the player's page, so a first start of .739 on 23 shots reads as the man's own prior and not the league's. On a back to back the slate names the goalie who did **not** start yesterday; otherwise the one with the most starts. Then **RotoWire's NHL lineups page** (19 Oct 2026; today's page, or tomorrow's, the only two it shows) names tonight's goalie for each club and the slate takes him over the guess, his line with him: a start RotoWire marks **Confirmed** ticks the sheet's Confirmed box, one marked **Expected** is said to be expected and left for you to tick when it turns green. A goalie RotoWire names who is not on the club's page (a call-up) is noted and the guess stands. **CBS's goalie depth chart** adds its news blurb on the named goalie and names any goalie of the club on its reserve list with the injury. Either page can fail alone; the slate still writes and says what it could not read |
| Backup in net | Ticked when the named starter has under 30% of his club's starts, ten starts in. One backup in a game and the total landed 0.18 under the close over two seasons, so the sheet puts a tagged −0.15 on the line and keeps the under's record. Before the club has ten starts, the starts rule cannot speak, so **CBS's depth chart** decides: the box is ticked when CBS lists the named goalie as the club's backup, and the note says so. Ten starts in, the starts rule decides and a disagreement with CBS is only noted. Untick the box if you know better |
| The goalie picker: every goalie on each club, with his line, starts and the club's starts | The club page, written into the sheet's hidden `ngoalies` box with the named starter's name. On the sheet, **Who is in net** lists them; picking the goalie RotoWire or CBS names fills his line and sets the Backup box. The morning grade run adds **who actually started** from the box score, and the sheet keeps the total's record split by whether the carded goalie played (11 Oct 2026: 42 of the first 150 boxes had the other goalie's line) |
| Shots for per game, power play %, penalty kill % | The league's team summary report |
| Last-10 average total, rest days, head to head | The club's season schedule |
| Recent form: each side's last five, with the score, the score after one, shots for and against, and who started in net | The box scores and game pages of those games. Shown on the sheet's Recent form card, not scored |
| Context: each club's rank in the league on the numbers above (scoring rates, the last ten, empty-net habits, shots, special teams, expected goals) and the named goalie among the goalies with 100+ shots | The league ledger, the team summary, MoneyPuck's table and the league's goalie report (one call). A club shows when it sits in the top or bottom eight; the goalie always. Each line carries the **tag** that says what the sheet did with the fact: scored, faded, shown or a label (14 Oct 2026). Rendered on the sheet's Context card, never read by the engine |
| Expected goals for and against per game, each side, and the table's league mean | MoneyPuck's team file for the season (fetched; or a `teams.csv` you download from moneypuck.com/data.htm into this folder when the site is blocked). Blank until a club has five games. **Shown on the sheet, not scored** since the 7 Oct backtest |
| (backtest only) each game's starters and their lines, power-play goals, penalties | `python slate.py nhl-ledger --season 20252026 --detail`: a second pass over a season's ledger, two calls a game, about 40 minutes, written every 100 games so it can be stopped and resumed. Feeds `tools_backtest_nhl.py`'s goalie and special-teams tests |
| (backtest only) each game's referees, linesmen and scratch counts | `python slate.py nhl-ledger --season 20252026 --refs`: a third pass, one call a game to the game page's side panel, about 20 minutes, resumable the same way. Run on both seasons 7 Oct 2026 (`tools_backtest_nhl_refs.py`): crews do call penalties at persistently different rates, and the total against the close does not follow them. Referees are not an input; the pass stays for re-tests |
| (the simulation's history) every game's events: the shots, misses and blocks, the goals with the strength state, the penalties with their clocks and kinds, the officials with their positions | `Run NHL play-by-play.bat` (29 Oct 2026), or `python slate.py nhl-pbp [--season 20252026]`: ESPN's hockey play-by-play, one call a game, into `nhl-pbp-SEASON.json` beside the ledger, written every 100 games and resumable; the nightly slate refreshes this season's file itself (the days since the last game). `python slate.py nhl-shots [--season 20252026]` rebuilds a season's shot tallies from MoneyPuck by hand; the slate does it nightly for this season |
| First-period last ten, each side | The **league ledger** (`Run NHL ledger.bat`, or `python slate.py nhl-ledger`): every regular-season final in the league with period scores, shots, empty-net goals and overtime, in `nhl-ledger-SEASON.json` in this folder. Run it before the slate; it adds only the new finals each time, prints the league's measured figures against the sheet's assumptions, and the slate reads each club's last ten first periods from it once a club has five |
| Finals and the first-period score | The game page the next morning. A shootout win is a one-goal margin, as the league records it |
| The alternate total with a verdict (19 Oct 2026) | The odds file's alternate numbers on the sheet's side, priced by the same projection; the one that reads STRONG BET or MAX BET with an edge becomes its own market on the rail, the board and its own record tile, never the pick. The band is the chance and the price already asks for most of it, so read the edge. From the same day the parlay four takes the likeliest side on each game, the alternate included |

The two goalies' lines are both printed, with both halves (this season and
last season at half), so if RotoWire or CBS names the other one you can type
his save % and shots over the slate's. A team that has not played yet gets
last season's goalie lines, shots halved, with a note — the same half by
another route.
Shots per game, special teams and the last ten wait until a team has five
games; before that the boxes stay blank and the sheet is the market plus
the goalies.

## Basketball (The Super Model, 15 Oct 2026)

**The war machine (28 Nov 2026, `slate/nbawar.py`, a new file; the user: "Go
bro, build the player-level war machine").** The props run now replays each
game man by man, 6,000 times, on `nbasim.py`'s game: every score, pass and
rebound goes to a man, each man's mean is the props engine's own projection,
and the game played is the book's (its spread and total). One replay is one
whole box score for both clubs, so every line in a game comes out of the same
replays. The props file carries, on each projected prop, the chance of the
over by those replays and the man's odds shape (`war`, `wlad`), and on each
game how every two of its lines moved together (`war`). Measured on the 30
graded prop nights before it scored anything: a prop's own chance is no
better by the replays than by the bell curve at the line, so **no prop's
chance, side or band changes**; two props of one game land together as the
replays' tie between their lines says, so the page prices the **same-game
pairs** at that tie (one man's two lines had been listed at 37.2% where 32.1%
landed). CALLSHEET3.md, "The war machine".

What to do: put **`nbawar.py`** in the folder beside `slate.py` and
`nbasim.py`, and replace `slate.py` with the one that came with it. **Three
files go together now: `slate.py`, `nbasim.py`, `nbawar.py`.** There is
nothing new to run: **Run NBA props.bat** does it, and takes about four
seconds a game longer (under a minute on a full night). It costs no credits.
The closing-line run skips it. If `nbawar.py` is missing or old the run says
so in a box and writes the props as before, and the page prices the pairs the
old way; a game whose replays fail is left out the same way and never costs
the run.

**The engine's third version (23 Nov 2026, `slate/nbasim.py` VERSION 3; the
user: "see if the simulation needs to be realligned").** Engine 2's own total
sat 4.1 points under the closing total on 2,444 games of three seasons (2.9
under on this season's rows) with the margin right. Two things took points
off the total that the close does not: a club on the second night of a
back-to-back had 1.7 per 100 taken off its own scoring (the close docks it
1.6 of margin and 0.3 of total), and a listed-out regular's whole charge
came off his club's own scoring with nothing taken off for the men every
club has out (the ratings' level was earned with men out). Now a tired club
loses 0.95 per 100 of its own scoring and gives the other side 0.63 (a third
game in four nights 0.17 and 0.12); the mean charge of the clubs on tonight's
slate comes off each club's first, and of what is left 0.77 comes off its own
scoring and 0.13 goes on the other side's. Measured with who played each
night (the ledger's did-not-play lists are the injury page at fetch time).
The total's centre sits 0.05 over the close, its mean miss to the close 3.43
against 5.02 and to the final 14.86 against 15.33; the margin and the
winner do not move. Played out 2,000 times a game, the runs' own side at the
closing spread and total is a coin (701-691 and 737-751 at 55% and up): the
simulation is a fair picture of the game, and the page says so. Both files
changed: **replace `slate.py` and `nbasim.py` together.**

**The engine's second version (30 Oct 2026, `slate/nbasim.py` VERSION 2):**
the game's two sides now play with score effects (the side in front eases,
the side behind presses, 0.0025 points per possession per point of margin,
set on two seasons of closes: the margin's spread around the spread 13.4
against the market's 13.7 where independent possessions gave 16.7), the
ratings ride the league's scoring level of the last fortnight instead of
lagging it by months, the engine's own lift over the ratings' total is
divided out, a back-to-back costs 1.7 per 100 and a third game in four
nights 0.35 (the close's prices), and a listed-out regular costs his club's
offence 0.075 per 100 a point of his scoring and the other side nothing
(the market's price for a newly absent man, measured within the club). The
props run leans on the market (the model a fifth of the say from 5 Nov 2026,
a ninth from 30 Oct to 4 Nov, measured on the 8,676 graded props of the
season's first fifteen nights: BET 146-106 at a fifth with the shade off,
both halves of the nights up), reads the book's over chance as the book
posts it (the over's shade of 30 Oct to 4 Nov is OFF from 5 Nov 2026: with
the model at a ninth the price less the shade was the pick and the sheet
called the under on four props in five; on 4 Nov every BET and LEAN was an
under, 257-272), moves a starter's minutes with the spread's expected
margin (the game script), and reads the books' consensus against the
carded line (5 Nov
2026: the simulation came off the props, measured null on 4,800 graded
props; where the other books sit half a point or more off the carded
line the truth sat about half way toward them, scored at half that on
the book's chance). The slate run and the odds run read Kalshi's open NBA
markets from 4 Nov to 22 Nov 2026 and put them on the row, shown and never
scored. That came off on 23 Nov 2026 at the user's word ("remove the Kalshi
from the NBA model as well"): neither run reads the exchange, no row carries
its block, and the page has no Kalshi section, chip or record line. Nothing
to run differently.

**The folder (12 Nov 2026).** A run reads and writes in the folder its
bat sits in, and nowhere else: the ledgers, `odds_key.txt`, the odds log
the grade reads the close from, the day's files. The simplest way to work
is one folder kept for good, with a new `slate.py` saved over the old one.
A new folder for a new version leaves the ledgers behind, and a props run
with no `nba-ledger-202526.json` beside it projects every player from
this season's games alone: that happened from 29 Oct to 8 Nov and again
on 11 Nov, and the one line that said so scrolled past in the window.

So a run now brings a ledger it needs and does not find. When
`nba-ledger-SEASON.json` is not in the run's folder it looks for it,
names only, in the folder and the folders in it, the folders beside it
and one level further out, then OneDrive, Documents, Desktop and
Downloads under the home folder three levels down (folders named for the
model first; hidden and system folders never; at most 4,000 folders or
twelve seconds). The fullest file that reads as that season's ledger is
copied in, whatever follows the season in its name (`(1)`, ` - Copy`),
and the window says where it came from:

```
nba-ledger-202526.json is not in this folder (C:\...\The Super Model v158). Looking for it in the folders around this one and under your home folder.
  Found in C:\...\The Super Model v139: 1235 games. Copied into this folder; it is read from here from now on.
```

The slate, the props, the grade and the ledger run all do it, for this
season, last season and (the slate, for the referees) the one before; a
new folder's first run carries this season's ledger on from the copy it
finds and fetches only the days since. A file that is already in the
folder is read as it is and never written over. Where no copy is found,
the props and the slate are written without last season and the last
lines of the window say so in a block of stars, with the folder to copy
the file into and the free way to build it (`Run NBA ledger.bat`, the
season at the prompt). The page says it too: a red bar on the Props tab
for as long as that date is shown. The files bought with credits (the
period lines, the lines history) are not looked for or moved: copy those
by hand.

Three double-click files, in this order on a game day:

1. **Run NBA ledger.bat** is no longer a daily step (25 Oct 2026): the
   slate and props runs bring this season's `nba-ledger-202627.json` up to
   date themselves before they read it, a scoreboard call and a summary a
   game, seconds for a night's finals (`--no-ledger` skips it). The bat
   stays for the first run of a past season (`2025-26` at the prompt), which
   the props need for last season's history, and for a rebuild. Every
   rating on the slate and every player's last games come from this file.
2. **Run NBA slate.bat**, or `python slate.py nba`: writes
   `nba-slate-DATE.json` with every game on the league's scoreboard that
   has not been played, each simulated 10,000 times (the section below).
   In The Super Model: **Saving → Load slate**, pick it, press **Fill form**
   on each game.
3. **Run odds.bat**: the NBA is in the default sports now, so the total,
   its prices, the first-half total, the spread and the moneylines fill
   from the carded book. Run it early for the opener and again before tip
   for the close. On basketball it also brings each side's own first-half
   total where a book posts one (23 Nov 2026; one more credit a game a
   run; where the feed will not serve it for a game the run asks again
   without it and says so, and the game keeps its first-half total): the
   day board's first-half list reads it (best bets from 23 to 26 Nov, a
   watch list from 27 Nov 2026, when the bets came off), and it reads
   the spread and the first-half numbers of the newest run, so the run
   before the tip is the one that counts.
3b. **Run money.bat**, or `python slate.py splits --sports NBA` (19 Nov
   2026), any time and as often as wanted: DraftKings' own count of the
   bets and the money on the day's games, free. The odds run reads it too
   and its file carries the count onto each game; this refreshes it
   between odds runs. It writes `splits-DATE.json`: **Saving → Load
   slate**, pick it, and each game keeps the count with no line or price
   touched. From 27 Nov 2026 the count is off the game's card (the side
   with the larger bets had gone 30-35) and only counted on the NBA
   record, so this run is optional.
4b. **Close NBA props.bat**, or `python slate.py nba-props --close` (6 Nov
   2026), a few minutes before the first tip: the same props as the books
   post them then, written as `nba-props-close-DATE.json`. Load it on the
   Props tab after the morning's file: it attaches the closing line to each
   prop already loaded and adds none, and the record reads every pick
   against the close.
4. **Run NBA props.bat**, or `python slate.py nba-props` (19 Oct 2026):
   writes `nba-props-DATE.json`, every player prop the books post on the
   day's games with the slate's projection beside each, about eight credits
   a game. In The Super Model: **NBA PROPS → Load props**. Run it late
   enough that the books have posted the props, usually by the early
   afternoon; it brings the game logs up to date itself first, reads ESPN's
   injury report together with RotoWire's lineups page (a RotoWire Out
   counts, a confirmed starter ESPN still has Out does not), and plays each
   game **10,000 times** (the slate's own simulation, from the same profiles
   and that report) and attaches the runs to every prop, read on the prop's
   panel (26 Oct 2026).
5. **An hour before tip**, run the slate, the odds and the props again and
   load each. What a second load does to a game already on the card (23 Oct
   2026): it fills boxes that were blank (the crew the league posted after
   the morning run, a line the odds had not listed), **replaces the starting
   five, the who-is-out list and the simulation** with the newer ones
   (expected to confirmed, a scratch, the runs from the later injury
   report; 26 Oct 2026), ticks a confirmed goalie, and replaces ungraded
   props; it never overwrites any other filled box, so the line, the prices
   and the ratings stay as they stood when the row was added, and the
   record is of the row as logged.
   Tick a doubtful player out on the card if he is ruled out late. The
   **close** for the record does not come from the page at all: every odds
   run writes what it saw to `odds-log.json`, the last run before tip is the
   close, and the morning grade attaches it. So the one thing that must
   happen on a game day is an odds run after the day's games are listed; a
   day without one grades with no close. A game that has already tipped is
   **left alone** by the odds and props runs (23 Oct 2026): its lines are
   in play, so the log keeps the last pre-tip snapshot as the close and the
   props called before tip stand; on a night with an early game, running
   for the late games is safe. The grade also checks (24 Oct 2026): a
   snapshot taken at or after tip is an in-play line and is passed over for
   the opener, with a note on the row saying so; the Bulls at the Bucks on
   23 Oct had graded with a 257.5 close against a 257 final that way.
6. **Grade NBA yesterday.bat** the next morning, or `python slate.py
   nba-grade`: `nba-grade-DATE.json` with each final, the half-time score,
   the close the odds run last saw, and every player's box line. Load it
   the same way: it grades the card and the Props tab together.
7. **In the evening, Run NBA early.bat**, or `python slate.py nba-early`
   (27 Nov 2026), free: TOMORROW's totals. For each of tomorrow's games it
   works out the simulation's plain total (the two clubs' ratings at the
   game's pace, rest in it, nobody out; a club that plays tonight is on
   the second night tomorrow) and sets it against the number DraftKings
   shows that evening on ESPN's scoreboard. Where they stand 8 points or
   more apart the window names the side, the number and the number the
   call is good to, and `nba-early-DATE.json` carries every game:
   **Saving → Load slate**, pick it, and the board lists the calls. A
   call is a bet for that evening: on three seasons the line then moved
   the plain total's way 68 times to 18, by 2.8 points, and its side won
   54-38 at the early number, and by the morning of the game the number
   had caught up. The measurement read the numbers at about 5:30 in the
   evening, Eastern. A game with no number yet is named: run it again
   later. Run after midnight and before five in the morning it reads the
   games of the day that has just begun; `--date` reads any other day's.

| On the sheet | Where it comes from |
| --- | --- |
| Offensive and defensive rating, pace, games played, each side; the league's rating and pace | The ledger, this season only: points per 100 possessions scored and allowed (possessions = FGA − OREB + TOV + 0.44 FTA), possessions per 48 minutes, every final before the slate's date. Blank until a club has **five** games (the sheet's fade waits for ten); the league line fills at twenty finals. Last season's numbers are never used for a club: the rosters moved too much |
| Rest days, each side | The ledger: days since the club's last final, 0 on a back to back. A label on the sheet |
| **Who is out**: each side's injury report with the status, the reason, the page's one-line comment and expected return date, and the man's minutes, points and plus-minus a game | ESPN's league injury page, every club, the club taken from the player's own entry, **brought together with RotoWire's lineups page** (26 Oct 2026, the user: "can it be replaced with RotoWire, or together?"): a man RotoWire marks Out or Doubtful joins the list (with his ESPN id from the ledgers) when ESPN has him absent or milder; a man ESPN has Out but RotoWire shows in a *confirmed* five is counted in, his status "Starting per RotoWire"; an expected five only adds a note. The same merge runs in the props run, so the regulars-out lever and the game's simulation read it (`nba_injuries_rotowire`). Each man is keyed by his **player id** (read off his player-card link: the page carries no id field, found 15 Oct 2026), so his line comes from his own games: this season's once he has three, otherwise last season's from `nba-ledger-202526.json` with his old club named when he has moved (a traded or signed player is never read against the wrong team). A rookie with no line is listed with his status alone. A return date before the game is flagged as likely stale. The sheet's card sums the regulars' minutes (20+ a game) that are OUT, and a tick counts a doubtful man out. **Shown, not scored**: announced absences are in the close |
| **The starting five**, each side, expected or confirmed, with the men who may not play under it (20 Oct 2026) | **RotoWire's NBA lineups page**, today's or tomorrow's (the two it shows; any other date gets a note and no lineup). Each club's five with the position and the full name, the status RotoWire gives the lineup (*expected* in the morning, *confirmed* once the club says so), and the MAY NOT PLAY men with their status; a man hidden as out for the season is left out. The club is found by its nickname, else by its code. Written into the row's hidden `nbalineup` box and rendered beside the who-is-out list on the matchup's card. **Shown, not scored**: the engine never reads it. Run the slate again late and the newer file carries the newer lineup; a club RotoWire has not posted yet gets a note on the row |
| **Recent form**: each side's last five finals with the score, the half-time score, and against each the close the odds run last saw: the total, the first-half total and the spread, covered or not (22 Oct 2026) | The ledger for the games and the quarters (the half is the first two), `odds-log.json` for the closes by date and nicknames: the total and the first-half total the odds run has always kept, the spread from 22 Oct on (a past game without one borrows the spread from the sheet's own card row when the game is on it). Rendered on the matchup's Recent form card in colour, the hockey card's shape; the printout sums each side. **Shown, not scored**: a club's own over/under run measured null within a season |
| **The crew**: the three referees, each one's free throws and points a game over the ledger seasons against the league's, and his record against the closing total: the last two seasons and this one | The league's assignments feed on official.nba.com, posted about 9 am Eastern (read live 15 Oct 2026 once the domain was opened; a game not yet posted gets a note). The referee table comes from this season's ledger and the two before it when they are in the folder, and rides in the row, so names typed into the **Crew** box by hand from the league's page get the same line. The two past seasons' over/under record ships inside the script (`NBA_REF_OU`, the ledgers joined to KillerSports' closes, 2,442 games, generated by `tools_nba_ref_table.py`); this season's comes from `odds-log.json`, graded game by game as the ledger and the odds runs fill. **Shown, not scored**: crews predict the night's free throws (t 7.3) and the total does not follow (NBA.md); a referee's tilt is a watch until this season repeats it |
| **The scoreboard's book**: DraftKings' total, spread and moneylines at the run, and where the total and spread **opened** | ESPN's scoreboard carries one book's numbers with their openers. The slate writes them in the row's notes and fills the **Opened** box from the opening total; a move of a point or more is a Context line. The carded lines still come from the odds run (the first book in its list), so the record stays on one book |
| **Context** lines, with the tag | The ledger's tables, each club against the league once sixteen clubs have five games: offensive and defensive rating (faded under fifty games, shown after), pace, points for and against, the last ten, free-throw rate, a lopsided home or road record; the stage of the season (scored, tagged); the two watched clubs (a label); a back to back (a label); the regulars out (shown). Each line says what the sheet did with the fact. Rendered on the matchup's Context card, never read by the engine |
| The stage of the season | The date on the row against the 2026-27 calendar in `slate.py` (the deadline 4 Feb, the last two weeks from 29 Mar; a priori until the league publishes). The engine reads the date itself; the slate's line only says so |
| A preseason game | Flagged in the notes. Thin lines and the wrong rotations; the record keeps it apart if you log it |
| Finals and the half-time score | The scoreboard's line scores the next morning, or the game summary when the scoreboard has none |

### The player props (19 Oct 2026)

`python slate.py nba-props` writes `nba-props-DATE.json` for The Super
Model's **NBA PROPS** tab. The lines come from The Odds API, one call a game
for the eight markets (points, rebounds, assists, threes, points + rebounds +
assists, and from 27 Oct 2026 points + rebounds, points + assists and rebounds
+ assists), the carded book the first in the odds run's list that posts both
prices on one number, every book's line kept beside it. Each player is
placed on his club by ESPN's team roster, then by the ledgers; the game's
spread, total and pace ride along. Beside each line, the slate's own
projection, built from the ledgers' box lines and measured on 2025-26
(`tools_backtest_nba_props.py`):

| Step | What | Measured |
| --- | --- | --- |
| Rate × minutes | His per-minute rate this season, last season's as a prior at half its minutes (1,000 at most), times the minutes of his last five games; before he has played this season, last season's whole-season mean (not its last five: April's minutes are rest) | Unbiased on every market; points +0.10 over 14,370 player-games |
| Regulars out | For every 30 minutes a game of teammates listed Out or Doubtful on ESPN who play 24 or more: +1.42 minutes, +0.56 points per 36, +0.09 assists per 36; rebounds and threes get nothing | t 36, t 11, t 6; rebounds t 0.6 and threes t 1.8, null |
| Pace | The game's possessions (the two clubs' paces less the league's, this season at five games, else last season's) against the club's **own** pace, in full: his rate per 36 is earned at his club's pace already. Before 25 Oct 2026 it was the two clubs' mean against the league's; the new form misses less on every market | Mechanical; measured 25 Oct 2026 (points 6.589 against 6.592) |
| The matchup, from the profiles (shown at no weight from 5 Nov 2026: measured null on 4,800 graded props, its pushes landing on the wrong side) | The club's expected points per possession in the simulation's own view (its offence into the opponent's defence, league-relative, home court, a back to back) against its own rating, to the half power on points, assists, threes and PRA; none on rebounds. The market's implied team points carried nothing beyond pace | `tools_backtest_nba_props_sim.py`, 2025-26, 17,700 player-games, beyond the pace and defence levers: the miss followed it (points t 5.2, PRA 6.2, assists 4.8, threes 3.2, rebounds 1.6) and half weight cut it; full weight overshot with the defence lever in |
| The books' consensus (5 Nov 2026) | The median line across the books posting one (three or more) against the carded line, read on the book's chance at 0.11 of a point a sigma of gap, capped at six points: where the other books sat half a point or more off the carded line (872 of 4,800 graded props, 27 Oct to 2 Nov) the over landed +6.7 points above its market's rate when they sat above it, the under +3.8 when below (r +0.06, t 4.0; Pinnacle's line alone +4.1 and +3.6), the truth about half way toward the consensus; scored at half that, with its own record line | the backup of 3 Nov 2026 replayed (`props_market_levers.py`); the game script reads the spread's expected margin from the same date (r -0.12, t -7.2 on a starter's minutes) |
| The game's runs (26 Oct 2026) | Each game played 10,000 times by `nbasim.py` from the same profiles, with the listed-out regulars' cost taken off their club as the slate's sim does (`props_out_sim_list`, `nba_props_game_sim`); on every prop, his club's median points with the middle half against its points a game by the ratings alone, the ratio applied in full to his rate at his minutes (the sim's own read), the blowout chance (fifteen or more either way), overtime and the game's possessions. A run nearer tip carries the later injury report, and a second load replaces the ungraded prop. The game's block (`sim` on the game) is the tab's strip, one card a game, and the sim's read on each prop is the table's Sim column and the best cards' last line (26 Oct 2026) | **Shown, not scored**: the scored part is the matchup lever above, at the weight that measured; the full-weight read overshot, and trimming minutes for a rout made the projection worse out of sample |
| Defence v position | The ledger's own table: what each defence allowed per minute to guards, forwards and centres (ESPN's three positions) against the league, this season shrunk toward last season's by its games (twenty games to even). Carried at 0.75 for points, rebounds and assists, 0.4 for threes | A defence's lean over the first half of 2025-26 carried into the second at 0.77, 0.74, 0.73, 0.41 (t 8, 8, 7, 4) |
| HashtagBasketball's rank | The website's defence-v-position table, the club's rank of 150 against the five positions that fold into his | Shown, never scored |
| Home and road | His own per-36 at home and on the road, this season with last behind it | Shown, never scored: a player's own split over the first half of 2025-26 predicted the second half's at r 0.08 |
| The chance | A normal around the projection's **median**, one sigma k × √projection (k 1.85 points, 1.2 rebounds, 1.15 assists, 1.1 threes, 1.9 combined), blended with the book's own chance at 4 to 1.0 on the logit scale (the market the spine, the model a fifth of the say from 5 Nov 2026; a ninth from 30 Oct to 4 Nov, 2.0 before), **the over's shade off from 5 Nov 2026** (`props_shade` stands at nothing a market; from 30 Oct to 4 Nov it had read the book's over chance 1.5 to 5.5 points lower at coin-flip prices, and with the model at a ninth the price less the shade was the pick: the sheet called the under on four props in five, on 4 Nov every BET and LEAN). The median is the mean shifted down 0.08 sigmas on points, 0.11 rebounds, 0.14 assists, 0.23 threes and 0.05 combined (22 Oct 2026): a box-score stat skews right, and at the mean the over landed 46% of the time, 41% on threes, while the books post the median | The normal held 69% within one sigma on every market; a shift fitted on the first half of 2025-26 put the second half's over rate at 50 ± 3 on every market, and points on 2024-25 the same (`tools_backtest_nba_props_median.py`). Re-scoring the first two nights' 829 props with it: 452-377 against 423-406 as shipped, the sheet's say-so 55.5% against 54.5% done. The blend's weight on the model: on 4,321 graded props the model's lean fit the outcomes worse than the book's price at any weight above none. The shade: on the 6,216 graded props of the thirteen nights to 1 Nov the under landed 54.4% against the carded book's 50.6%, +1.3 on rebounds to +6.5 on points + assists, +3.5 to +5.9 at coin-flip prices and about +2 or nothing beyond them, the same in both halves of the nights; the sheet's bands replayed with it 1,345-1,072 (+91 units) against 477-414 (−9) as it stood (CALLSHEET3.md, 2 Nov 2026). Off 5 Nov 2026: over its life the BET band read 83-85 (−14 units), 2 Nov +10.5 and 4 Nov −49.9 out of the fit, and the under's own price (−120 to −135 at the coin-flip lines) ate the lean. The weight: on the 8,676 graded props of 20 Oct to 4 Nov with the shade off, a ninth left two BETs a night (20-14), 2.0 read 562-492 (−28 units; 1,000 bootstrap draws of the nights above water 12% of the time), a fifth 146-106 (+10.6, both halves up, above water 71%); the model's lean reads only at its extremes (its side 51% in the middle, 53-55% twenty points or more from the book). Re-centring the model's median on the season's own misses (the points centre runs 0.23 sigmas high this season, the rate 4-6% high, the minutes 0.9 high) did NOT help the picks walk-forward (171-139 against 133-97 with the shipped shifts): the book carries the same bias, so the shifts stand (CALLSHEET3.md, 5 Nov 2026) |
| Usage and the role (26 Oct 2026) | His **usage rate**, the share of his club's possessions he ended while on the floor (attempts + 0.44 free throws + turnovers against the club's possessions in his minutes; `u` and `tu` on each log line), this season at three games, else last season's; and whether he **starts** tonight, RotoWire's five when the run has it (confirmed or expected), else whether he started his last game. Neither moves the projection or the side: they set the sigma. Usage alone: 1.12 / 1.07 / 0.93 of k on points under 18%, 18 to 24%, 24% and up (`PROPS_USAGE_SD`); with the role known, a starter's 1.03 / 1.01 / 0.91 against the bench's 1.17 / 1.15 / 1.04 (`PROPS_ROLE_SD`; rebounds and assists their own, threes untouched). A high-usage starter's chance reads sharper on either side, a low-usage bench man's wider. Each prop carries `usg`, `sdf`, `starter`, `start_src` and the `med` the chance is read around | 2025-26, 21,467 points rows (`tools_nba_usage_floors.py`): the over rate at the median sat at 50% in every usage bucket (49.9 / 50.8 / 49.4), so usage says nothing about the side; the miss in sigmas ran 1.13 / 1.08 / 0.93 and held from the first half of the season to the second (1.10 → 1.14, 1.05 → 1.10, 0.92 → 0.94). Starters against the bench at low usage: 1.03 against 1.17 on points, 1.02 against 1.25 on PRA |
| The expected five as a role (21 Nov 2026) | RotoWire's **expected** five has him starting and he has not started all of his last five (five games or more behind him; two or fewer starts in the five, or three or four with his last game a start): his minutes are read **half way** from his games of any kind to the path the run takes when the five is confirmed (his games as a starter, the role's own lever on who is out). The row keeps `mix`, a part and a why line; a confirmed five, a man told he is on the bench, a starter all along and a run with no five named read as before (`PROPS_EXPECTED_START`, `PROPS_EXPECTED_FEW`) | Four seasons through `props_project`, each game counted by how often the expected five names such a man a starter: he played 2.45 minutes over the read and 0.23 with the mix, the miss 5.72 to 5.39, every season; three or four starts with the last a start 0.89 to -0.03, 5.03 to 4.90. The 24 graded nights row for row: 4.40 to 2.28 and 5.72 to 4.73 on 90 men, 1.24 to 0.22 and 4.80 to 4.70 on 89; every man 4.213 to 4.171; the blend's Brier 0.24785 to 0.24781; nothing else on a row moves |
| A thin history (27 Oct 2026) | The rate's own sampling error: under 360 minutes of evidence (ten games, last season's prior weight counted) the sigma is ×1.06, under 720 ×1.03; the side untouched | 2025-26, this season's rate alone: the miss spreads 1.09 to 1.10 sigmas on points from three to nine games against 1.02 at twenty and up (`tools_nba_out_targeting.py`) |
| Last season's prior (6 Nov 2026) | His rate this season blended with last season's per-minute rate at a quarter of last season's minutes (1,000 at most), and never more than this season's own minutes (`props_rate`; to 5 Nov half, uncapped). The why line says the weight and whether the cap bound | Tested on the one night the prior was in play, 28 Oct (965 graded men with three or four games): the rate at his minutes ran 7.6% high at half (0.924), 6.9% at a quarter, 5.8% at a quarter capped at this season's minutes (0.942), 2.9% with no prior (0.971); the model's own fit on those men was best at a quarter (Brier 0.2619; half 0.2625, capped 0.2639) and worst with none (0.2778, three games alone too thin); the BET band on those men 2-10 at half, 2-5 at a quarter, 3-4 capped, 36-26 with none; 11 of 965 lose a projection to the sixty-minute floor where none would cost 56. One night of evidence, because from 29 Oct the props run found no last-season ledger (0 of 5,000 props since carry a prior; 995 of 1,054 did on the 28th): the slate's log says so at the top of every run, and the page when a file is loaded |
| The closing line (6 Nov 2026) | `python slate.py nba-props --close` (Close NBA props.bat), a few minutes before the first tip: the same run written as `nba-props-close-DATE.json` in the close format. Loaded on the Props tab after the morning's file it attaches each prop's closing line and prices to the row (`close`: line, op, up, book, at) and adds none; the card, the panel and the record read every pick against the close: the edge it was bought at less the edge at the close, the chance re-read at the closing line by the sheet's own blend and the need from the closing price, so a pick beats the close when the market moved its way in line or in price | The market's last word, the standard test of a props model: a sheet that keeps beating the close has an edge the market agrees with, read in weeks where results at 55 to 60% take months. Its record line keeps how many picks beat the close and the points a pick, by band |
| The best app for a pick (6 Nov 2026) | The pick's side read at each of the four apps' line and price off the books on the prop, the chance re-read at the app's line by the sheet's own blend, the app named on the card and the panel when it beats the carded book | On 185 BET picks of ten nights the best app had a better line or price on 64, worth 0.3 points of edge a pick and +1.3 units over the same results. The call and the grade stay at the carded book |
| Recent form (5 Nov 2026) | His last three games with the stat against the line (`props_form`, on the prop as `form`: the numbers, how many over, on it, their mean), on the best card and the panel in green with the pick and red against it, with its own line on the record tile | **Shown, not scored.** On the 5,647 graded props with a log (28 Oct to 4 Nov) the over landed 6.7 points under the book's chance where his last three had averaged half a sigma or more under the line and on the book's number where they had averaged over it; on 4 Nov it had pointed over on 14 of the 35 losing unders against 4 of the 29 that won. Read as a lever walk-forward (fitted on the nights before, scored on the next) it did not help the BET band, as a push on the projection (160-120 against 133-97 without it) or as a correction on the book's chance (166-125 against 132-97). The favourite's script (a club favoured by 5 to 10 lands over 43% against the book's 49%, starters on favourites of 7 or more 1.5 minutes under their projection) and a shrink of the last five games' minutes toward the season (a spike reverses: he plays 1.7 minutes under a projection that took it at face value) were measured the same two ways and did not help the bet either (128-95 and 136-101 as pushes, 139-106 and 136-111 on the book's chance; all three together 164-123 and 201-165): on record, not on the sheet (CALLSHEET3.md, 5 Nov 2026) |
| The crowd on Kalshi (4 Nov 2026; off the props 5 Nov, off the game's row 23 Nov 2026) | The exchange's player ladders (points, rebounds, assists, threes, PRA) rode on the props for one night and came off at the user's word ("remove the kalshi completely from the props"): the props run reads no player series and keeps no ladder on a prop, and the Props tab shows no crowd line or tile. The crowd stayed on the NBA card's matchup (the game winner, the spread, the total and the team totals, against the book, Pinnacle and the simulation) until 23 Nov 2026, when the user took it off there too | Off the props, and off the game's row from 23 Nov 2026: neither run reads the exchange |
| The opponent's absences, and their centre out (28 Oct 2026) | Every prop names the opponent's regulars out (Out or Doubtful at 24+ mpg) and what the sheet does with them. Scored on one thing: the opponent's listed-out **centres'** minutes a game (`props_out_centres`, the position by the ledgers, else ESPN's roster) lift a **forward's or centre's rebounds** +0.30 per 36 per 30 mpg (`PROPS_OPP_C_REB_PER30`) on rebounds, PRA, points + rebounds and rebounds + assists, a lever of its own ("Their centre out"); a guard's rebounds and every other market read the absences as shown, not scored. The scored matchup lever still reads the opponent's full-strength rating (`club_match` zeroes both clubs' absence adjustments so his own club's lever is not counted twice) | 2025-26 (`tools_nba_opp_out.py`): the opponent's absences lift points +0.17 per 36 per 30 mpg (t 2.7) against his own club's +0.42, −0.02 in the first half and +0.30 in the second, so not scored; forwards' and centres' rebounds with an opposing centre out +0.56 / +0.78 by half (t 2.8 / 4.6), the over landing 48.9% against 45.1% on other nights (bias +0.067 sigmas, t 2.4); 0.30 closes that gap (bias +0.001), 0.69 overshoots it (−0.081, t −3.0) |
| Who steps up (18 Nov 2026) | For each of his club's two highest scorers listed Out (ten points a game or more), his own games for the club this season split by whether that man played: his points, minutes and usage a game either way (`props_step_up`, on his points row as `step`: `[{n, ppg, gw, gwo, pw, pwo, mw, mwo, uw, uwo}]`). The page's decision card on the game reads it: who has scored more without the man, who is newly out, who has hardly played with them | Shown, never scored: picks against a man's games without an absent teammate went 28-12 and with them 34-25 the same day, a club's absences are in the game's line by the tip, and the levers on who is out already read his minutes and rates |
| (measured, not an input) The blowout | Whether the market's expected margin, read off the closing moneyline, predicts the shortfall in a regular's minutes against his last five and so the projection's miss | Regulars do lose minutes with the expected margin, 0.08 a point over two seasons (t −9; 1.4 minutes at twelve or more, the favourite's regulars most) and the bench gains 0.09, but the stat projection's miss is flat across the expected margin in both seasons (the over rate 46-47% in every bucket) and shading the minutes by the margin made the projection worse out of sample. The blowouts that cost the night of 21 Oct 2026 (seven of eleven games by fifteen or more, the overs 105-162 in them) were not in the spreads: two of the seven were favoured by nine or more. `tools_backtest_nba_blowout.py` |

A prop is the slate's call as made: the page does not rescore it, the BET
band (three points of edge and 55%) and LEAN (any edge) are a priori, and
the Props record tile is the test. The tab's own **Is it working** block
(22 Oct 2026) reads the record by band, by market, by the edge claimed, by
the centre the chance was read around (the mean to 21 Oct, the median from
the 22nd), night by night, and says against does by the chance claimed, in
colour. A click on a best-prop card or on a row
of the Every-prop table opens the prop on its own panel (21 and 22 Oct
2026; Previous / Next or the arrow keys walk the table from there): the
numbers as tiles, **what moves it** (each factor's push on the projection in
the stat's units, written by the slate as `parts` beside the why: the
regulars out, pace, the defence, last season's prior and the minutes trend,
ranked with a bar, green toward the pick and red away from it, the biggest
named on the card too), the why with the two biggest levers toward the
pick in bold green and the biggest against it tagged red (26 Oct 2026), the
last games as a table (each game's stat marked, green over the prop's line, and from 26 Oct 2026 what the box says happened on each, a regular back or out, a blowout, his minutes, shots and shooting against his season's, the biggest first, and from 7 Nov 2026 the tries in purple after them: his shots from the floor, from three and from the line, the market's own kind first with his usual at those minutes; the ledger keeps the three-point tries from that date and the daily ledger run reads older games again to fill them
and red under it, with a tally of how many cleared the number) and every
book's line. Under the BETs on the Props tab (11 Nov 2026) sit tickets
to test, in the LEANs' place: two men on two games at one app, the best
pair first (the default), or three men at one app, each a pick
with an edge whose last five games went his way four times or more and
his last ten at least half, more levers toward the pick than against and
no red chip, from either side, the overs or the unders, with the LEANs
one by one a choice away; the page builds them from the props file as it
is, the list is kept when the date is graded and has a record line of
its own (CALLSHEET3.md, "Three-leg tickets under the BETs": the legs
45-28 one at a time on eleven nights, two-leg tickets 7 of 20 for +2.8
units and three-leg 2 of 12 for +0.7, a test and not a measured edge;
`node tools_check_tickets.js` checks by brute force that the page lists
the best pair). Props cannot be backtested against lines
(ten credits a market a game on the history endpoint). A player listed Out
or Doubtful gets no projection; a name the rosters and ledgers cannot place
is listed under the game as unmatched.

The ledger, in full: `python slate.py nba-ledger --season 2024-25` writes
`nba-ledger-SEASON.json`, every regular-season final of the season with the
quarter scores, overtime, each team's box line and the game's pace, every
player who dressed with his full box line (minutes, points, plus-minus,
rebounds, assists, threes, field-goal and free-throw attempts and makes,
turnovers, steals, blocks, his position; the six-item line before 19 Oct
2026 is refilled from the summaries the next time the ledger runs for that
season, about fifteen minutes for a past one), whether he started, and
every player who sat with the reason the feed gave. A past
season is read from ESPN's open site API, the scoreboard a day a call and
the summary page a game (the league's own CDN keeps box scores for the
running season only, and its stats site will not answer a script; both stay
as fallbacks; this season reads the CDN first). The file is written every
100 games, so a run can be stopped and started again. Beside the two
ledgers the backtest needs KillerSports' closing lines for the same seasons,
saved as pages like the hockey ones (`tools_backtest_nba.py`, NBA.md):

```
date, team, o:team, points, o:points, line, total, site, rest @ season=2024 and site=home and playoffs=0
date, team, o:team, points, o:points, line, total, site, rest @ season=2025 and site=home and playoffs=0
```

The build container reaches ESPN, HashtagBasketball and the league's
feeds, so the slate, the ledger and the props pipeline were run live from
it; The Odds API answers only from your machine, so the first props run
there is the live test of the lines. If a game is missing, the injury list
is empty, a rating looks wrong or a prop is unmatched, send the printout
and the file.

### The simulation (25 Oct 2026)

The NBA slate run plays each game possession by possession, 10,000 times,
and writes the results on the row for The Super Model's Simulation card.
It needs two files beside `slate.py`: **`nbasim.py`** (the engine, pure
Python) and **`nba-tend.json`** (the tendencies: each club's shot mix and
rotations, measured from three seasons of play-by-play; without it the
league's figures stand in and the run says so). The props run uses a third,
**`nbawar.py`** (28 Nov 2026), which replays each game man by man on the
same engine. `--runs 10000` plays more,
`--runs 0` turns it off; 10,000 runs take about two seconds a game. The engine
and what it found are in NBA.md, "The simulation". Two more modes feed it,
neither a daily step:

| What | How |
| --- | --- |
| The play-by-play, a season at a time | `python slate.py nba-pbp --season 2025-26` (blank season: this season up to today): every game's plays from ESPN, one call a game, compact, in `nba-pbp-SEASON.json`, about twenty minutes a season, written every 100 games so it can be stopped and resumed. The three seasons were pulled in the build container 25 Oct 2026 |
| The tendencies file | `python tools_nba_tendencies.py nba-pbp-202425.json nba-ledger-202425.json nba-pbp-202526.json nba-ledger-202526.json nba-pbp-202627.json nba-ledger-202627.json --out nba-tend.json`: possessions and points by quarter, the fourth by the margin at its start, the points in the last minute by the margin then, the shot mix, the starters' share of each quarter for the league and each club, timeouts, each player's fouls and how often two in the first quarter. Rebuilt once a month or so as this season's play-by-play grows |
| The replay against the closes | `python tools_backtest_nba_sim.py FOLDER --runs 400 --season 2025-26 --tend nba-tend.json [--periods odds-periods-NBA-2025-26.json]`: the folder with the two ledgers and the KillerSports pages, as `tools_backtest_nba.py` reads them. Prints the sim's total and margin against the close, the quarter shares and the first half against the ledger, and says against does by band for the total, the spread and the moneyline, with the shrink each market earns; with the period lines, the same for the first half, the first and third quarters and the team totals, at the lines' own prices |
| The three voices on the total, replayed (28 Oct 2026) | `python tools_nba_total_agree.py FOLDER --runs 400 --cache rows.json`: the same folder; game by game, the sheet's total as the page builds it, the sim's own view and the crew's lean from each official's record to date, then the record against the close for each alone and for every agreement. What it found (NBA.md, "The three voices"): the sim at 55%+ and the crew on the same side, the sheet not against it, 157-108 (59.2%) over two seasons, which the page scores as BET on the Simulation card and the board's Agreement section. The slate's log prints the three voices on every game it simulates (`NBA_AGREE_SIM_P`, `NBA_REF_LEAN_Z`) |
| Middles on the total, measured (28 Oct 2026) | `python tools_nba_middles.py odds-history-NBA-2025-26.json nba-ledger-202526.json [more pairs]`: the lines history against the finals, the four apps only; the gap between the apps at tip and what the pair did, the move from two days out to tip by its size, the page's rule (the second leg whenever the sheet's normal says the pair pays), the windows the two days offered, and the normal's sizing against what landed. What it found (NBA.md, "Middles on the total"): the apps agree too closely to middle at the same moment, the move pays from 3.5 points, the rule ran +3.4% and +2.9% of the stake. The page's Middles card and watch price every pair from the same normal, off the apps' numbers in the row's odds block, which the odds run refreshes |

**The period lines, and the spend (25 Oct 2026).** The sim's first-half,
quarter and team-total calls can only be measured against the lines the
books posted, and those are not in any file yet. The user moved to the
100,000-credit plan for it. The Odds API answers only from his machine, so
two bats do the pulling, each printing the cost and asking first, each
resumable, each stopping at 3,000 credits left:

| Bat | What it pulls | Credits |
| --- | --- | --- |
| **Run NHL period lines.bat** (29 Oct 2026) | `python slate.py odds-periods --sport NHL --season 20252026`: the first-period total and the team totals at the close for every game of a hockey season, from the same endpoint, into `odds-periods-NHL-SEASON.json` beside the hockey ledger (the eight-digit season the ledger uses); the dates come from `nhl-ledger-SEASON.json`. The hockey simulation's first-period calls are measured against it. Type `totals_p1` at the markets prompt for the first period alone | 2025-26, the first period alone: about 13,300; with the team totals about 26,500 |
| **Run NBA period lines.bat** | `python slate.py odds-periods --season 2025-26`: the first-half, first-quarter and third-quarter totals and the team totals at the close (fifteen minutes before each tip; `--minutes`) for every game of the season from the historical event endpoint, into `odds-periods-NBA-SEASON.json`. A credit a game day to list the games, ten a market a game. The US books only: Pinnacle sits in another region and would double the bill. Type `totals_h1` at the markets prompt for the first half alone. From 11 Nov 2026 the line kept for a book is its main one, the pair priced nearest even with that point's own prices, and the game is marked `main`; a file pulled before kept the first point a book listed with the last prices, which is an alternate for a book that lists several (BetRivers, ESPN BET) | 2025-26, four markets: about 49,000. 2024-25, the first half alone: about 12,300 |
| **Run NBA lines history.bat** | `python slate.py odds-history --sports NBA --season 2025-26 --markets totals,spreads,h2h --times 16:00,22:30`: every book's total, spread and moneyline at noon and 6:30 pm Eastern for every game day, into the same `odds-history-NBA-SEASON.json` the moneyline pull wrote (it adds the opener snapshot and the markets; the spread now rides after the moneylines). Pinnacle included, for the sharp line | about 10,000 a season |
| **Run NBA gap retest.bat** | `python slate.py nba-gap-retest`: the team-total gap rule held against three numbers on the two seasons (11 Nov 2026), from three files already in the folder (the ledger, the period lines, the lines history; no site is called, no credit spent). Every team-total line with both prices against the number as the backtest had it, the same book's own total and spread, and the middle of the other books', by book and for the three apps, with the price pairs that cannot be one line's marked | `nba-gap-retest.txt`: send it back. Read on 11 Nov 2026 for both seasons (2024-25 run on the user's files the same day): the edge sat on BetRivers' line alone and that line was an alternate kept with another point's prices, so the rule is a watch (NBA.md, "The team-total edge was the season pull's fault"). The report now says how its lines were kept and which books to read, and names the folder it read. All six files have to sit in that one folder: a file that is missing is named, the period lines and the lines history to be copied from the folder that has them and never pulled again (they were bought with credits), the ledger alone free to build |

The pulls (26 Oct 2026) ran to late January of each season and measured
(NBA.md, "The period lines"): the first half is a coin from either view
over two seasons, the quarters a watch at best, and the **team totals** the
one inefficiency, two seasons the same way. The book's team-total line
sits off the number the game's own total and spread imply; a home line a
point or more above it went under 62% and 63% of the time, a point or more
below went over 68% and 63%. The Simulation card shows the implied number
and the gap under each team total and calls the side by the gap rule; the
record keeps the rule's tally. The odds run brings the team totals, so
the rule is live on every game the odds run has seen.

Withdrawn 11 Nov 2026. The re-test (`Run NBA gap retest.bat`, the table
above) found the edge on one book's line alone, BetRivers', and that line
was not the book's: the period-lines pull kept the first point a book
listed with the last over and under prices, and BetRivers lists four or
five team-total points a side. On the books that list one point the call
is a coin less the price (212-210 at home, 222-210 away at the apps over
the two seasons). The gap is a watch on the page, the simulation's weight on the
anchored home team total is 0.3 with the others (`nbasim.SHRINK`), and
the pull keeps a book's main line from here: the pair priced nearest
even, with that point's own prices (`odds_periods_main`). The files
pulled before this day keep the old lines; read them on DraftKings,
FanDuel and BetMGM, which list one point. NBA.md has the tables.

## The odds feed (The Odds API)

`python slate.py odds`, or **Run odds.bat**, after the slate. It needs a key
from <https://the-odds-api.com> in `odds_key.txt` beside `slate.py` (one
line, nothing else), or in the `ODDS_API_KEY` environment variable. One call
a sport for the main markets (three credits) and one call a game for the
period total, the alternate totals and the team totals, and on basketball
each side's own first-half total (a credit a market the books price), so a
night of twelve hockey games and two baseball games is about fifty credits
a run and a night of ten basketball games about forty-three. The last line printed is the credits the run
used and what is left this month.

| On the sheet | Where it comes from |
| --- | --- |
| The main total and both prices, both moneylines, the run or puck line and its prices, the period total (first five, first period) and its prices | The first book in `--books` that prices the game (default order: Fanatics, BetMGM, DraftKings, FanDuel, Caesars, ESPN BET, BetRivers, Bovada). Blank boxes fill; anything you typed stays |
| **Opened** | The first number this script saw for the game, kept in `odds-log.json`. Run the odds early in the day and again before the games and the opener is the morning number |
| The best price on each side, on the rail | Every book's price on every side rides on the row (the hidden `odds` box); the rail names the best price at the same number and the edge there |
| **The sharp line**, on the rail and in the why list | Pinnacle's total and prices, beside the carded line (the hidden `sharp` box). Pinnacle is read, never carded. When its number differs from the card the chip says so in green. Shown, not scored: the odds log keeps the gap nightly and it is measured before it can move a number |
| **The alternates**, on the rail and in the why list | Every number the books post on the total, priced by the sheet's own projection: the two nearest numbers on the listed side show with the best price, the sheet's chance there and the edge. Shown, not picked: the row still ranks the main number, and the Line box stays on it |
| **The book's split**, on the rail | Each side's own total at the carded book (team totals), shown, not scored, beside the sheet's own split bar |
| **The first half's best bets**, on the day board (basketball, 23 Nov 2026) | Every app's first-half total with both prices (`period` on the row's odds) and each side's own first-half total (`period_team`: the market `team_totals_h1`, asked for on basketball only), with the books' spreads and the row's days of rest. Up to four a night at the user's four apps: the over behind a favourite of 4 or more on no rest (the half, then the rested club's own), then the cheaper side where every app that posts the half is on one number; a club's own half and a split half only to make three. Shown, not scored; CALLSHEET3.md, "The first half's best bets" |
| **Close** | The morning grade run attaches the last number the odds run saw before the game to each final, and the sheet's CLOSE box fills if it is blank, so "beat the close" grades itself |

The sheet's own number never moves: the line boxes are the book's main
market, exactly as before, just typed by the script. Shop alternates on the
sheet, not in the Line box.

**The betting splits** (19 Nov 2026). DraftKings prints the share of the
bets and the share of the money on every game's moneyline, spread and
total on an open page of its own (no key, no credit). The page shows
today only, so every odds run now keeps what it showed for the sports
that had a game, in `splits-log.json` beside `odds-log.json` and keyed
the same way, and prints each game with the side of a market that has
twenty points more of the money than of the bets. `python slate.py
splits` does the same alone (`--sports NBA,NHL`), as often as wanted, and
also writes the day's basketball counts as `splits-DATE.json`, a file
the sheet's Load slate takes: a game a row with the count its only box,
so loading it puts the newest count on tonight's games and changes no
line or price (the count moves through the day, and this refreshes it
without an odds pull). A
snapshot is added only when a share or a number has moved, and says
whether it was taken before the tip. If the page is down, empty or
changed the odds run prints one line and is otherwise untouched; a log
that does not read is set aside, never written over. Logged to be
measured against the close and the finals (NBA.md, "Three in-play ideas
and where the money goes"). The read comes before the odds file is
written, so each basketball row of the file carries its game's newest
count (the hidden box `nbasplits`: `{at, upd, n, ml, sp, tot}`), and the
page shows it on the game's card: a boxed section of its own, "Where
the money is", under the decision's why (a row a market: the side, its
share of the bets and of the money, the gap), and a chip in tonight's
signals on every game not yet played (CALLSHEET3.md, "Where the money
is, on the game card"). Shown, never scored. The run still ends on its credits line and its "Wrote" line.

**The history mode**, for the backtest. `python slate.py odds-history
--season 20252026`, or **Run odds history.bat**, pulls a past season's
hockey totals at two moments a day (noon and 7:30 pm Eastern) from every
book in the list, into `odds-history-NHL-SEASON.json`. **Run NBA odds
history.bat** (`--sports NBA --season 2024-25`) pulls a past NBA season's
closing moneylines instead, one snapshot a game day at 6:30 pm Eastern on
the ledger's dates, into `odds-history-NBA-SEASON.json`, about 1,650
credits a season: the dog's price for the upset test (NBA.md), which
KillerSports cannot give. The dates come from
the season ledger when it is in the folder, so no off day is spent on. Ten
credits a snapshot: a season is about 3,700. It prints the cost and asks
before it spends, stops when 3,000 credits are left for the nightly runs,
and carries on where it stopped when run again (the month resets on the
1st). `tools_backtest_nhl_odds.py` reads the file beside the ledger and
measures the opener, the move to the close and Pinnacle's gap against the
finals; what it finds goes in CALLSHEET3.md before anything scores.

## Setup, once

**Mac.** Open Terminal and type `python3 --version`. If it prints a version,
you are done. If it offers to install the command line tools, say yes and try
again. If nothing works, install from <https://www.python.org/downloads/>.

**Windows.** Install from <https://www.python.org/downloads/>. On the first
screen of the installer tick **Add python.exe to PATH** before clicking
Install. Then open a new Command Prompt or PowerShell window.

Put this folder (`slate.py`, `parks.json`) anywhere. In Terminal or
PowerShell, go to it (`cd` followed by the folder's path) and run the offline
check once:

```
python3 slate.py --selftest
```

On Windows the command is `python` rather than `python3`. It should end with
`all checks passed`.

## The short cut (Windows)

Two batch files sit beside the script. **Run slate.bat** does the pre-game
run and **Grade yesterday.bat** does the morning one. Double-click, read the
window, press any key to close it. They run the same commands as below from
their own folder, so nothing needs typing. Right-click either one and choose
*Send to → Desktop (create shortcut)* to have it on the desktop.

## Every day, twice

**Before the games**, ideally within a couple of hours of first pitch so the
lineups are up:

```
python3 slate.py
```

It prints every game as it goes (starters, runs, pens, last ten, the raw
wind and what it resolved to, the lineups, any notes) and writes
`slate-2026-09-28.json` (today's date) in the folder. Then in the sheet:
**Saving → Load slate**, pick that file. Games already on the card get their
blank fields filled in and are rescored; new games appear under **Today's
slate** with a **Fill form** button. Press it, type the total, the prices and
the side lines, press **Add to card**. Anything you had typed already is never
overwritten.

Run it again later if the lineups were not posted the first time; loading
the newer file fills only what is still blank.

**The next morning**, for the finals:

```
python3 slate.py grade
```

That writes `grade-2026-09-27.json` (yesterday's date) with each final and
the first-five score from the linescore. Load it the same way. Rows with no
finals get graded; rows already graded are left exactly as logged.

Other days: `python3 slate.py --date 2026-09-27` or
`python3 slate.py grade --date 2026-09-25`. Add `--out ~/Desktop` (or any
folder) to write the file somewhere else.

## Check the wind once per park

The centre-field bearings in `parks.json` are approximate. For every game the
script prints a line like

```
wind: 12 mph from SW (225 deg) at a park whose CF lies at 35 deg -> out
```

There are two ways to check it, and the first needs nothing from you. When
MLB's own stadium read is on the feed ("12 mph, Out To CF") the script
compares it with what the forecast resolved to at the bearing on file and
prints a **bearing check** line, agree or DISAGREE; a disagreement also goes
on the game's notes. The stadium read is used either way, so a wrong bearing
only ever costs you on a night the feed has no read. A park that keeps
agreeing is verified by its own record. The second way is a satellite map:
open the park on Google Maps with north up and read which way home plate
points toward centre field, clockwise from north. If the bearing is wrong,
open `parks.json`, change `cf_bearing`, and set `verified` to `true` so the
reminder stops printing.

## When something fails

Each piece of each game is fetched on its own. If one fails, that field is
left blank, the game still lands in the file, and the reason is printed and
kept in the game's notes. If the whole run stops with a name that could not
be resolved, the computer is offline or the site is blocked.

A doubleheader appears twice in the file. The sheet keeps one row per
matchup per date, so it fills and grades the first game; the second is
typed by hand.

Team names come out exactly as the sheet spells them (Diamondbacks, Red Sox,
Blue Jays), so a game matches its row without any renaming.
