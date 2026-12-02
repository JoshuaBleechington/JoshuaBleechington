"""nbawar.py -- The Super Model's war machine: the NBA game replayed man by man (28 Nov 2026).

The user: "I'm wondering if the simulation can be more like a war machine in regards to 'this battle has been replayed 10k
times' and here is what's left after the dust settles", and then: "Go bro, build the player-level war machine".

nbasim.py plays a game possession by possession and knows the two clubs. This module plays the same game on the same
physics and gives every event to a man: who scored the possession and whether it was a three, who passed it to him, who
took the rebound of a miss, who was on the floor when it happened. One replay is one whole box score for both clubs, so
  * every prop of every man is read off the SAME replays: a prop's chance is the share of the replays he went over in,
    counted, on the stat's own shape (whole numbers, a floor at nothing, a long tail upward), not off a bell curve;
  * points + rebounds + assists is his own three numbers added in each replay, with the ties between them left in;
  * two props in one game are true or false together in each replay, so a pair or a ticket is the share of the replays
    in which all its legs landed, with what ties the legs together already in it (two starters share one ball; a passer's
    assists are his mates' makes; a blowout sits both clubs' starters; overtime lifts every man who is still out there).

What it does NOT do is move a man's projection. Each man's mean is the props engine's own (its measured levers), and
the replays are tuned to average it stat by stat. The war machine adds the spread around that mean and the ties between
men, which is what a replay knows and a projection does not.

A replay
  * The game is nbasim's (engine 3): the pace, a possession's turnover, trip to the line or shot, the offensive rebound
    and the second try, who is on the floor by quarter, score effects, garbage time, the fouling at the end, overtime.
    Each club's scoring is set so its mean is the sum of its men's projected points and its threes the sum of theirs.
  * Minutes: each man's read with his own night's luck on it (wider for a bench man, and now and then a short night),
    the club made to add to its 240; the fourth quarter by role, and emptied of starters when the game is gone by then
    (the play-by-play: starters 0.48 of a fourth that begins 16 to 20 apart, 0.28 at 21 and more); overtime to the men
    who finish games.
  * A scoring possession goes to a man on the floor in proportion to his rate for that kind of score and his minutes
    in that stretch, with his form on the night; a made field goal is assisted at the club's rate and the pass goes to
    another man the same way; a miss is rebounded by a man of the side that got it.

Measured (lab, 28 Nov 2026): the structure it is tuned to and how the replays compare is in CALLSHEET3.md, "The war
machine". Standard library only; it wants nbasim.py (engine 3 or later) beside it."""
import bisect
import itertools
import math
import operator
import random

import nbasim

VERSION = 1
NEEDS_SIM = 3                 # the nbasim.py engine this file is written on

STATS = ("pts", "reb", "ast", "tpm")
COMBOS = {"pra": ("pts", "reb", "ast"), "pr": ("pts", "reb"), "pa": ("pts", "ast"), "ra": ("reb", "ast")}

# ---- the constants (each set on the box scores of 2024-25 to 2026-27, 2,743 games; lab war_measure.py, war_fit.py) ---------
WAR = {
    # a man's minutes on the night around his read, in minutes (the box scores: a bench man read at 19 sat under 60% of
    # it 10.8% of the time and went past 130% of it 17.1%, which is a bell 6.1 wide to the percent, and not a skewed one),
    # by role, and for a starter a short night now and then (foul trouble, a knock) that takes most of them. A starter
    # read under 24 minutes varies like a bench man; a bench man read at 24 or more sits between the two
    "min_sd": {"starter": 4.3, "sixth": 5.5, "bench": 5.8, "deep": 6.6},
    "min_sd_cap": 0.75,                                                 # ... and never more than this share of a small read
    "min_short": {"starter": 0.022, "sixth": 0.015, "bench": 0.0, "deep": 0.0},     # the chance of a short night
    "min_short_keep": (0.1, 0.6),                                       # what is left of his minutes on one
    "starter_from": 24.0,                                               # a starter read under this varies like a bench man
    "deep_under": 14.0,                                                 # a bench man read under this many minutes is a deep one
    # the box scores, played on the book's game (1,238 games, six replays each; lab war_minties.py): two starters of a club
    # miss their reads together at +0.20 (replays +0.16), a starter and a starter of the other club at +0.13 (+0.12), a
    # starter and his club's bench man read 6 to 12 at -0.32 (-0.30), 12 to 18 at -0.26 (-0.25), 18 to 22 at -0.19 (-0.19),
    # 26 and more at -0.02 (+0.02)
    "min_club": 3.6,                                                    # the club's night: the minutes of the men its coach rides up or down together, in minutes
    "min_game": 2.0,                                                    # the game's own: both clubs' regulars together (a game played tight to the horn), in minutes
    # who a coach rides: a starter (1), and a bench man read at core_to minutes or more (core_top of one; at core_from or
    # fewer, none of one). The box scores: a bench man read at 26 or more does not trade minutes with his starters (their
    # misses of their reads tie at -0.005), one read at 6 to 12 does more than any (-0.31)
    "core_from": 22.0, "core_to": 28.0, "core_top": 0.5,
    # who gives: the 240 is made up at the end of the bench. A bench man read at slack_from minutes or fewer gives or takes
    # a full share of what the club is over or short, one read at slack_to or more next to none (slack_floor), a starter
    # min_give of a share; and a club always has slack_rest shares of give: what the men given do not carry, the unnamed
    # rest of its bench does (the men a run cannot know will play: garbage time is theirs)
    "slack_from": 8.0, "slack_to": 24.0, "slack_floor": 0.05, "min_give": 0.2, "slack_rest": 3.0,
    "rest_min": 3.0,              # ... and those unnamed reserves are read to play this many minutes between them (the men with no projection of their own make the room)
    # a man with a projection of his own (the book posts a line on him, the props engine has read his minutes with the
    # injury report and the expected five in hand) against a man with none: his minutes miss the read by less (own_sd of
    # the spread: the graded nights' starters 5.1 against the box scores' 5.8), and on the bench he is a regular, who
    # gives own_slack of what an unposted bench man of his minutes gives (the graded nights: a posted bench man read 18
    # to 22 ties with his starters at -0.07, where every bench man of that read in the box scores ties at -0.19)
    # ... and he is ridden like a regular from own_core fewer minutes (a posted bench man read 22 to 26 ties with his
    # starters at +0.04 and with the other club's at +0.12). With these the graded nights' replays give: two starters of
    # a club +0.24 (real +0.24), a posted bench man read 18 to 22 and his starters -0.04 (-0.07), 22 to 26 +0.05 (+0.04),
    # 26 and more +0.07 (+0.10); the spread of a starter's miss 5.2 (5.1), of a bench man's read 18 to 26 5.7 (5.6)
    "own_sd": 0.80, "own_sd_bench": 0.97, "own_slack": 0.15, "own_core": 4.0,
    "slack_luck": 0.7,            # who gives is not the same men every night: a bench man's share is drawn about its size (a gamma's shape; 0 is every man his full share every night). Two low bench men of a club tie at 0.00 in the box scores, not the +0.13 that sharing every night gives
    # the fourth quarter's share of a man's regulation minutes by role (the league's starters' share by quarter)
    "q4_starter": 0.217, "q4_bench": 0.303,
    # garbage time: what is left of a starter's fourth when it begins this far apart
    # (a starter's miss of his read by the final margin, in minutes: 0 to 5 apart +0.5, 16 to 20 -0.5, 21 to 25 -1.3, 26 and
    # more -2.8, overtime +4.0; the replays +0.7, -0.6, -1.0, -2.3, +4.2)
    "garbage": ((21, 0.20), (16, 0.66), (11, 0.95)),
    # overtime: the five who finish get most of it
    "ot_starter": 1.0,
    # form on the night, beyond the luck of the draw: the spread of a man's share of his club's scores, threes, rebounds
    # and passes is s / mean ** e (a role player's night swings more than a star's: the extra spread is nearly the same
    # count whatever the man's level), held under form_cap; form_own is the part his whole line shares (an active night),
    # wider for a man who plays less, and form_min how much of his minutes' luck his rates share (the man who plays over
    # his read is the man going well)
    # (set on the graded prop nights, 20,061 props against the props engine's projections: what a man did less his
    # projection over the replays' spread for him has a spread of 1.03 in points, 0.99 rebounds, 1.02 assists, 1.04
    # threes, 1.02 the three together, where 1.00 is a spread the right size)
    "form_score": (0.28, 0.5), "form_three": (0.50, 0.9), "form_reb": (0.40, 1.0), "form_ast": (0.36, 0.3), "form_cap": 0.45,
    "form_own": 0.125, "form_min": 0.30, "form_mix": 0.35,
    # the club's night: its scoring level against what its men's projections add to (what no projection knows: the other
    # side's defence on the night, the whistle, a cold gym), its passing, and the boards that go with a good night
    # (the level and the pace are set on the game itself, played on the book's numbers: three seasons' finals missed the
    # book's margin by 13.6 (sd) and its total by 18.2, the two clubs' misses tied at +0.28, 10.9% decided by 26 or more;
    # with the level at 0.03 and nbasim's own pace the replays give 13.5, 18.5 and +0.30)
    "club_level": 0.03, "club_ast": 0.04, "club_reb": 0.6, "club_bench": 0.08,       # (the passing night at 0.04: two teammates' assists tie at -0.05 against the lines, and at 0.12 the replays had them at 0.00)
    "pace_sd": 1.0,               # the game's pace around its expectation, both clubs sharing it (nbasim's own)
    "club_tilt": 0.6,             # a club's good night is its second unit's more than its stars': the bench's share of the scoring moves this much with the level
    # an assisted make: a three is passed to more often than a two
    "ast3_over_2": 1.55,
    # men with no projection (the end of the bench): what a minute of one is worth
    "filler": {"pts": 0.40, "reb": 0.17, "ast": 0.085, "tpm": 0.045},
    # the market's game: when the book's team points are given, the men with no projection of their own are scaled (inside
    # these bounds) so the club's men add to the book's number, and the replays play the book's game: its blowouts, its
    # overtime. The graded nights: the men's sums sat 7.3 points of margin (sd) from the book's spread, and the final
    # margin missed the book's by 13.7 and the sums' by 15.3
    "fill_k": (0.5, 1.6),
}
GRID_N = 45                   # the war tables reach further than nbasim's: a club's night moves its level

K_TOV, K_FT, K_TWO, K_THREE, K_MISS = 0, 1, 2, 3, 4


# ---- a possession as events ------------------------------------------------------------------------------------------------
def event_table(prof, target_ppp):
    """One possession as nbasim plays it, with what happened kept: (cum, events), events as (points, kind, offensive
    rebounds on the way, 1 if it ended on a miss the defence took). The points are nbasim.possession_table's exactly."""
    lo, hi = 0.5, 1.8
    for _ in range(28):
        mid = (lo + hi) / 2.0
        if nbasim._mean(nbasim.possession_dist(prof, mid)) < target_ppp:
            lo = mid
        else:
            hi = mid
    scale = (lo + hi) / 2.0
    tov, trip, ft, a3, oreb = prof["tov"], prof["trip"], prof["ft"], prof["a3"], prof["oreb"]
    p3, p2 = min(0.95, prof["p3"] * scale), min(0.95, prof["p2"] * scale)
    ev = [(tov, (0, K_TOV, 0, 0))]
    live = 1.0 - tov
    ev.append((live * trip * (1 - ft) ** 2, (0, K_FT, 0, 0)))
    ev.append((live * trip * 2 * ft * (1 - ft), (1, K_FT, 0, 0)))
    ev.append((live * trip * ft * ft, (2, K_FT, 0, 0)))
    shot = live * (1.0 - trip)
    for j in range(3):
        m3, m2 = shot * a3 * p3, shot * (1 - a3) * p2
        ev.append((m3, (3, K_THREE, j, 0)))
        ev.append((m2, (2, K_TWO, j, 0)))
        missed = shot - m3 - m2
        again = missed * oreb if j < 2 else 0.0          # a third miss ends it
        ev.append((missed - again, (0, K_MISS, j, 1)))
        shot = again
    ev.sort(key=lambda x: -x[0])
    cum, acc = [], 0.0
    for p, _e in ev:
        acc += p
        cum.append(acc)
    cum[-1] = 1.0
    return cum, [e for _p, e in ev]


def table_points(table):
    """{points: chance} of an event table: nbasim.possession_dist's own figure at the same scale."""
    cum, evs = table
    out = {}
    for i, e in enumerate(evs):
        out[e[0]] = out.get(e[0], 0.0) + cum[i] - (cum[i - 1] if i else 0.0)
    return out


class WarSide(object):
    """One club in one game: its profile, its base and its event tables by the shift."""

    def __init__(self, prof, base):
        self.prof, self.base, self.tables = prof, base, {}

    def table(self, shift):
        k = max(-GRID_N, min(GRID_N, int(round(shift / nbasim.GRID))))
        t = self.tables.get(k)
        if t is None:
            t = self.tables[k] = event_table(self.prof, self.base + k * nbasim.GRID)
        return t


def nbasim_phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


REST = "(the rest of the bench)"


def _ramp(x, lo, hi):
    """0 at lo and below, 1 at hi and above, a straight line between."""
    return max(0.0, min(1.0, (x - lo) / (hi - lo))) if hi > lo else (1.0 if x >= hi else 0.0)


def _role(man):
    mn = float(man.get("min") or 0.0)
    if mn >= WAR["starter_from"]:
        return "starter" if man.get("st") else "sixth"
    return "deep" if mn < WAR["deep_under"] else "bench"


def _threes_share(prof, base, want, poss):
    """The club's share of shots from three that makes `want` threes a game on `poss` possessions at this base."""
    lo, hi = 0.05, 0.75
    for _ in range(20):
        mid = (lo + hi) / 2.0
        cum, evs = event_table(dict(prof, a3=mid), base)
        p3 = sum((cum[i] - (cum[i - 1] if i else 0.0)) for i, e in enumerate(evs) if e[1] == K_THREE)
        if p3 * poss < want:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def war_setup(setup, away_men, home_men, anchor=True, seed=7, anchor_n=1500, lines=None):
    """The game ready to tune and replay. `setup` is nbasim's (league, away, home); each man is {id, n, st, min, pts, reb,
    ast, tpm}: his read minutes, his projected line and whether he starts (a stat left None is filled at a bench man's
    rate, and a man marked `fill` is one with no projection of his own). `lines` is the book's team points (away, home):
    the fill men's scoring is scaled so each club's men add to it. The clubs' scoring is anchored on the sum of their
    men's points (nbasim.anchor_to_lines, the way the book's number is anchored for the game's own markets) and their
    threes on the sum of theirs. With anchor False the setup's own bases stand (it must be prepared, or anchored
    already)."""
    men = [[dict(m) for m in away_men if not m.get("rest")], [dict(m) for m in home_men if not m.get("rest")]]
    for side in men:
        give = 0.0
        for m in side:
            m["min"] = max(0.5, float(m.get("min") or 0.5))
            m["st"] = bool(m.get("st"))
            if m.get("pts") is None:
                m["fill"] = True
            early = 0.0 if m.get("fill") else WAR["own_core"]       # a posted bench man is ridden like a regular from fewer minutes
            m["core"] = 1.0 if m["st"] else WAR["core_top"] * _ramp(m["min"], WAR["core_from"] - early, WAR["core_to"] - early)
            m["slack"] = WAR["min_give"] if m["st"] else max(WAR["slack_floor"], (1.0 - _ramp(m["min"], WAR["slack_from"], WAR["slack_to"])) * (1.0 if m.get("fill") else WAR["own_slack"]))
            give += 0.0 if m["st"] else m["slack"]
        if give < WAR["slack_rest"] - 0.01:             # the end of the bench the run was not given: it holds the rest of the club's give
            named = sum(m["min"] for m in side)
            fil = sum(m["min"] for m in side if m.get("fill"))
            room = 240.0 - WAR["rest_min"]
            if fil > 0 and named > room:                 # the men with no projection of their own make the room for it
                k = max(0.5, (room - (named - fil)) / fil)
                for m in side:
                    if m.get("fill"):
                        m["min"] *= k
                        for key in STATS:
                            if m.get(key) is not None:
                                m[key] = float(m[key]) * k
            side.append({"id": None, "n": REST, "st": False, "rest": True, "fill": True, "min": WAR["rest_min"], "core": 0.0, "slack": WAR["slack_rest"] - give,
                         "pts": None, "reb": None, "ast": None, "tpm": None})
    scale = [1.0, 1.0]
    for i, side in enumerate(men):
        for m in side:
            for k in STATS:
                if m.get(k) is None:
                    m[k] = WAR["filler"][k] * m["min"]
                    m.setdefault("filled", []).append(k)
                m[k] = max(0.02, float(m[k]))
            if "pts" in m.get("filled", ()):
                m["fill"] = True
        if lines and lines[i]:
            own = sum(m["pts"] for m in side if not m.get("fill"))
            fil = sum(m["pts"] for m in side if m.get("fill"))
            if fil > 0:
                scale[i] = max(WAR["fill_k"][0], min(WAR["fill_k"][1], (float(lines[i]) - own) / fil))
                for m in side:
                    if m.get("fill"):
                        m["pts"] *= scale[i]
                        m["tpm"] *= scale[i]
    for side in men:
        for m in side:
            m["pts"] = max(m["pts"], 3.0 * m["tpm"] + 0.05)          # a line's points hold its threes
            m["role"] = _role(m)
            m["k3"], m["k2"], m["kr"], m["ka"] = m["tpm"] / m["min"], (m["pts"] - 3.0 * m["tpm"]) / m["min"], m["reb"] / m["min"], m["ast"] / m["min"]
            cap = WAR["form_cap"]
            m["f2"], m["f3"], m["fr"], m["fa"] = (min(cap, WAR[key][0] / max(0.3, m[k]) ** WAR[key][1]) for key, k in (("form_score", "pts"), ("form_three", "tpm"), ("form_reb", "reb"), ("form_ast", "ast")))
            m["fo"] = min(0.3, WAR["form_own"] * math.sqrt(10.0 / max(3.0, m["pts"])))         # a role player's night swings more than a star's
            # his minutes' luck: its spread held under most of a small read, and the middle moved so the floor at nothing
            # leaves his mean where his read is
            m["msd"] = min(WAR["min_sd"][m["role"]] * (1.0 if m.get("fill") else WAR["own_sd"] if m["st"] else WAR["own_sd_bench"]), WAR["min_sd_cap"] * m["min"] + 0.5)
            z = (m["min"] - 0.5) / m["msd"]
            lift = m["msd"] * (math.exp(-z * z / 2.0) / math.sqrt(2.0 * math.pi) - z * (1.0 - nbasim_phi(z)))      # what a floor adds to a bell's mean
            m["mid"] = m["min"] - lift
    lg = setup["league"]
    tot = [sum(m["pts"] for m in side) for side in men]
    if anchor:
        nbasim.anchor_to_lines(setup, tot[0] + tot[1], tot[0] - tot[1], n=anchor_n, seed=seed)      # the home side's number: away less home
    elif "_sides" not in setup:
        nbasim.prepare(setup)
    poss = nbasim._pace_game(setup["away"], setup["home"], lg) * 1.012                    # the fouling at the end adds a possession or so
    sides = []
    for i in (0, 1):
        s = setup["_sides"][i]
        prof = dict(s.prof)
        prof["a3"] = _threes_share(prof, s.base, sum(m["tpm"] for m in men[i]), poss)
        sides.append(WarSide(prof, s.base))
    quick = []
    for i in (0, 1):
        q = dict(sides[i].prof)
        q["a3"], q["trip"] = lg["quick_a3"], 0.02
        quick.append(event_table(q, sides[i].base - 0.05))
    return {"setup": setup, "league": lg, "sides": sides, "quick": quick, "men": men, "tot": tot, "lines": (list(lines) if lines else None), "scale": scale,
            "ast0": (0.5, 0.5 * WAR["ast3_over_2"]), "ast1": (0.5, 0.5 * WAR["ast3_over_2"]), "rebk0": 1.0, "rebk1": 1.0, "tuned": 0}


# ---- the minutes -----------------------------------------------------------------------------------------------------------
def _appetite(side, rng, game=0.0):
    """One replay's regulation minutes for a club, by man: each read with his own night's luck on it, the club's night
    (and the game's, `game`, which the other club shares) on the men its coach rides, then the club made to add to its
    240 by the men who give: the end of the bench first, the regulars hardly at all. Returns (the minutes, each man's
    OWN luck in logs, held inside half and double): his rates share his own luck (the man who plays over his read is the
    man going well), not the club's night or the game's (five starters kept out there by a close game are not five
    men going well)."""
    short, keep = WAR["min_short"], WAR["min_short_keep"]
    luck = WAR["slack_luck"]
    give = [m["slack"] * (1.0 if m["st"] else rng.gammavariate(luck, 1.0 / luck)) for m in side] if luck else [m["slack"] for m in side]
    club = (rng.gauss(0.0, WAR["min_club"]) if WAR["min_club"] else 0.0) + game
    a, own = [], []
    for m in side:
        x = m["mid"] + rng.gauss(0.0, m["msd"])
        ps = short[m["role"]]
        if ps and rng.random() < ps:
            x *= rng.uniform(keep[0], keep[1])
        r = x / m["min"]
        own.append(math.log(0.5 if r < 0.5 else 2.0 if r > 2.0 else r))
        x += club * m["core"]
        a.append(x if x > 0.5 else 0.5)
    for _ in range(4):
        gap = 240.0 - sum(a)
        if abs(gap) < 0.05:
            return a, own
        w = [g if (x < 46.0 if gap > 0 else x > 0.3) else 0.0 for g, x in zip(give, a)]
        tw = sum(w)
        if tw <= 0:
            break
        k = gap / tw
        a = [min(46.0, max(0.3, x + k * y)) for x, y in zip(a, w)]
    k = 240.0 / sum(a)                                   # what the men who give could not carry, every man shares
    return [x * k for x in a], own


def _fill(q, total, cap):
    """A stretch's minutes made to add to `total` with no man over `cap`: what a man at the cap cannot take, the others
    share in proportion to their own."""
    for _ in range(4):
        q = [x if x < cap else cap for x in q]
        gap = total - sum(q)
        if abs(gap) < 1e-9:
            break
        room = [x if x < cap else 0.0 for x in q]
        tr = sum(room)
        if tr <= 0:
            break
        q = [x + gap * r / tr for x, r in zip(q, room)]
    return q


def _split(t, side, garbage_cut):
    """Quarters one to three and the fourth from a club's regulation minutes: the fourth by role, and when the game is
    gone the men the coach rides cut and their minutes handed to the men who give (the end of the bench). The first
    three quarters do not know how the fourth will go."""
    qs, qb = WAR["q4_starter"], WAR["q4_bench"]
    sh = [qb + (qs - qb) * m["core"] for m in side]
    q13 = [x * (1.0 - s) for x, s in zip(t, sh)]
    k = 180.0 / sum(q13)
    q13 = _fill([x * k for x in q13], 180.0, 36.0)
    q4 = [x * s for x, s in zip(t, sh)]
    k = 60.0 / sum(q4)
    q4 = _fill([x * k for x in q4], 60.0, 12.0)
    if garbage_cut < 1.0:
        q4 = [x * (1.0 - m["core"] * (1.0 - garbage_cut)) for x, m in zip(q4, side)]
        for _ in range(3):
            gap = 60.0 - sum(q4)
            if gap < 0.05:
                break
            w = [m["slack"] if x < 12.0 else 0.0 for m, x in zip(side, q4)]
            tw = sum(w)
            if tw <= 0:
                break
            q4 = [min(12.0, x + gap * y / tw) for x, y in zip(q4, w)]
        q4 = _fill(q4, 60.0, 12.0)
    return q13, q4


def _overtime(t, side, periods):
    """Overtime's minutes: the men who finish games take most of them."""
    w = [x * (1.0 + (WAR["ot_starter"] - 1.0) * m["core"]) for x, m in zip(t, side)]
    k = 25.0 * periods / sum(w)
    return _fill([x * k for x in w], 25.0 * periods, 5.0 * periods)


# ---- a club inside one replay ------------------------------------------------------------------------------------------------
class _Club(object):
    """Its men's rates with tonight's form, who is on the floor in the stretch being played, and the box so far."""
    __slots__ = ("n", "r3", "r2", "rr", "ra", "c3", "c2", "cr", "ca", "pts", "reb", "ast", "tpm", "a2", "a3", "rebk", "n2", "n3")

    def __init__(self, side, rng, ast, rebk, luck, level):
        self.n = len(side)
        self.n2 = self.n3 = 0
        fm, mix = WAR["form_min"], WAR["form_mix"]
        g, ex = rng.gauss, math.exp
        bench = (g(0.0, WAR["club_bench"]) if WAR["club_bench"] else 0.0) + WAR["club_tilt"] * level     # the second unit's night, shared by the men off the bench, and more of the club's own
        self.r3, self.r2, self.rr, self.ra = [], [], [], []
        for m, lk in zip(side, luck):
            own = 1.0 + g(0.0, m["fo"]) + fm * lk + (0.0 if m["st"] else bench)      # his night: every part of his line shares it, and it goes with his minutes
            n3 = g(0.0, m["f3"])                                # his threes have a night of their own,
            f3 = own + n3
            f = own + g(0.0, m["f2"]) - mix * n3                # and the shots he takes from out there he does not take inside
            self.r3.append(m["k3"] * (f3 if f3 > 0.1 else 0.1))
            self.r2.append(m["k2"] * (f if f > 0.15 else 0.15))
            f = own + g(0.0, m["fr"])
            self.rr.append(m["kr"] * (f if f > 0.15 else 0.15))
            f = own + g(0.0, m["fa"])
            self.ra.append(m["ka"] * (f if f > 0.15 else 0.15))
        z = [0] * self.n
        self.pts, self.reb, self.ast, self.tpm = z[:], z[:], z[:], z[:]
        pa = ex(g(0.0, WAR["club_ast"])) if WAR["club_ast"] else 1.0      # the club's passing on the night
        self.a2, self.a3 = min(0.98, ast[0] * pa), min(0.99, ast[1] * pa)
        self.rebk = rebk * ex(WAR["club_reb"] * level)                   # a club having its night takes more of the boards
        self.c3 = self.c2 = self.cr = self.ca = None

    def floor(self, mins):
        acc = itertools.accumulate
        self.c3 = list(acc([r * t for r, t in zip(self.r3, mins)]))
        self.c2 = list(acc([r * t for r, t in zip(self.r2, mins)]))
        self.cr = list(acc([r * t for r, t in zip(self.rr, mins)]))
        self.ca = list(acc([r * t for r, t in zip(self.ra, mins)]))


def _pick(cum, rng, top):
    i = bisect.bisect_right(cum, rng.random() * cum[-1])
    return i if i <= top else top


def _score(club, e, rng):
    """A possession's events for the side with the ball: its own rebounds on the way, the scorer, the pass."""
    pts, kind, orb, _dr = e
    top = club.n - 1
    while orb:
        orb -= 1
        _board(club, rng)
    if not pts:
        return
    if kind == K_THREE:
        i = _pick(club.c3, rng, top)
        club.pts[i] += 3
        club.tpm[i] += 1
        club.n3 += 1
        if rng.random() < club.a3:
            j = _pick(club.ca, rng, top)
            if j == i:
                j = _pick(club.ca, rng, top)
            if j != i:
                club.ast[j] += 1
        return
    i = _pick(club.c2, rng, top)
    club.pts[i] += pts
    if kind != K_TWO:
        return
    club.n2 += 1
    if rng.random() < club.a2:
        j = _pick(club.ca, rng, top)
        if j == i:
            j = _pick(club.ca, rng, top)
        if j != i:
            club.ast[j] += 1


def _board(club, rng):
    """A rebound chance for a club: one of its men takes it at the club's share (the rest go out of bounds or to no man);
    a share over 1 is a club whose men are projected to more boards than the misses give, and the odd extra one makes it up."""
    k = club.rebk
    if k >= 1.0:
        club.reb[_pick(club.cr, rng, club.n - 1)] += 1
        if k > 1.0 and rng.random() < k - 1.0:
            club.reb[_pick(club.cr, rng, club.n - 1)] += 1
    elif rng.random() < k:
        club.reb[_pick(club.cr, rng, club.n - 1)] += 1


# ---- the game ----------------------------------------------------------------------------------------------------------------
def war_game(ws, rng):
    """One replay: {fa, fh, ot (periods), garbage, men: [away, home], each a list of (minutes, points, rebounds, assists,
    threes) in the order the men were given, fg: each club's made twos and threes}. The game's own course (the pace, each
    possession's points, the score effects, garbage time, the last seconds, overtime) is nbasim.sim_game's, line for line."""
    setup, lg = ws["setup"], ws["league"]
    a, h = setup["away"], setup["home"]
    sides = ws["sides"]
    men = ws["men"]
    cl = WAR["club_level"]
    za, zh = (rng.gauss(0.0, cl), rng.gauss(0.0, cl)) if cl else (0.0, 0.0)      # each club's night: its level against its men's sum
    gm = rng.gauss(0.0, WAR["min_game"]) if WAR["min_game"] else 0.0
    (t_a, lk_a), (t_h, lk_h) = _appetite(men[0], rng, gm), _appetite(men[1], rng, gm)
    A = _Club(men[0], rng, ws["ast0"], ws["rebk0"], lk_a, za)
    H = _Club(men[1], rng, ws["ast1"], ws["rebk1"], lk_h, zh)
    qa13, qa4 = _split(t_a, men[0], 1.0)
    qh13, qh4 = _split(t_h, men[1], 1.0)
    A.floor(qa13)
    H.floor(qh13)
    pace = max(80.0, rng.gauss(nbasim._pace_game(a, h, lg), WAR["pace_sd"] or lg["pace_sd"]))
    q_share = lg["q_share"]
    sa = sh = 0
    lvl_a, lvl_h = sides[0].base * za, sides[1].base * zh
    gap = lg["bench_gap"] / 100.0
    mean_st = sum(lg["starters"]) / 4.0
    q_noise = lg.get("q_noise", 1.0)
    k_score = lg.get("score_k") or 0.0
    garbage_cut = 1.0
    rnd = rng.random
    br = bisect.bisect_right
    ta = th = None
    for q in range(4):
        n = pace * q_share[q] + (rng.gauss(0.0, q_noise) if q_noise else 0.0)
        margin = sh - sa
        garbage = q == 3 and abs(margin) >= lg["garbage"]
        if q == 3:
            for cut_at, cut in WAR["garbage"]:
                if abs(margin) >= cut_at:
                    garbage_cut = cut
                    break
            if garbage_cut < 1.0:        # the same men with the same luck on their minutes, the fourth emptied of starters
                qa4 = _split(t_a, men[0], garbage_cut)[1]
                qh4 = _split(t_h, men[1], garbage_cut)[1]
            A.floor(qa4)
            H.floor(qh4)
        if garbage:
            n *= lg["garbage_pace"]
        n = max(12, int(round(n)))
        sh_a = (0.2 if garbage else nbasim._starters_share(a, lg, q)) - mean_st
        sh_h = (0.2 if garbage else nbasim._starters_share(h, lg, q)) - mean_st
        shift_a = sh_a * gap + (lg["garbage_ppp"] if garbage else 0.0) + lvl_a
        shift_h = sh_h * gap + (lg["garbage_ppp"] if garbage else 0.0) + lvl_h
        ta, th = sides[0].table(shift_a), sides[1].table(shift_h)
        ks = k_score[q] if isinstance(k_score, (list, tuple)) else k_score
        secs = 720.0 / n
        clock = 720.0
        i = 0
        while i < n:
            if ks:
                m = (sh - sa) * ks
                ta, th = sides[0].table(shift_a + m), sides[1].table(shift_h - m)
            e = ta[1][br(ta[0], rnd())]
            if e[0] or e[2]:
                _score(A, e, rng)
                sa += e[0]
            if e[3]:
                _board(H, rng)
            e = th[1][br(th[0], rnd())]
            if e[0] or e[2]:
                _score(H, e, rng)
                sh += e[0]
            if e[3]:
                _board(A, rng)
            clock -= secs
            i += 1
            if q == 3 and clock <= lg["foul_window"]:
                break
        if q == 3 and clock > 0:
            sa, sh = _endgame(ws, rng, clock, sa, sh, ta, th, A, H)
    periods = 0
    while sa == sh and periods < 4:
        periods += 1
        if periods == 1:
            A.floor(_overtime(t_a, men[0], 1))
            H.floor(_overtime(t_h, men[1], 1))
        n = max(6, int(round(rng.gauss(lg["ot_poss"], 1.2))))
        ta, th = sides[0].table(lvl_a), sides[1].table(lvl_h)
        clock, secs = 300.0, 300.0 / n
        i = 0
        while i < n:
            e = ta[1][br(ta[0], rnd())]
            if e[0] or e[2]:
                _score(A, e, rng)
                sa += e[0]
            if e[3]:
                _board(H, rng)
            e = th[1][br(th[0], rnd())]
            if e[0] or e[2]:
                _score(H, e, rng)
                sh += e[0]
            if e[3]:
                _board(A, rng)
            clock -= secs
            i += 1
            if clock <= lg["foul_window"]:
                break
        if clock > 0:
            sa, sh = _endgame(ws, rng, clock, sa, sh, ta, th, A, H)
    out = []
    for club, q13, q4, side, t in ((A, qa13, qa4, men[0], t_a), (H, qh13, qh4, men[1], t_h)):
        ot = _overtime(t, side, periods) if periods else None
        out.append([(q13[i] + q4[i] + (ot[i] if ot else 0.0), club.pts[i], club.reb[i], club.ast[i], club.tpm[i]) for i in range(club.n)])
    return {"fa": sa, "fh": sh, "ot": periods, "garbage": garbage_cut < 0.9, "men": out, "fg": ((A.n2, A.n3), (H.n2, H.n3))}


def _endgame(ws, rng, clock, sa, sh, ta, th, A, H):
    """nbasim's last seconds, with the events given to men: the trailer's quick tries, the leader at the line."""
    lg = ws["league"]
    a, h = ws["setup"]["away"], ws["setup"]["home"]
    quick, sides = ws["quick"], ws["sides"]
    br, rnd = bisect.bisect_right, rng.random

    def play(table, club, other):
        e = table[1][br(table[0], rnd())]
        if e[0] or e[2]:
            _score(club, e, rng)
        if e[3]:
            _board(other, rng)
        return e[0]
    while clock > 0:
        margin = sh - sa
        if clock <= 24.0 and abs(margin) <= 3:
            if margin == 0:
                trailer_home = rnd() < 0.5
                last = lg.get("last_shot") or 0.0
                tq = sides[1 if trailer_home else 0].table(last) if last else (th if trailer_home else ta)
            else:
                trailer_home = margin < 0
                tq = quick[1] if trailer_home else quick[0]
            if trailer_home:
                sh += play(tq, H, A)
            else:
                sa += play(tq, A, H)
            break
        if margin == 0 or abs(margin) > lg["foul_reach"]:
            if clock < 28.0:
                if clock >= 7.0:
                    if rnd() < 0.5:
                        sh += play(th, H, A)
                    else:
                        sa += play(ta, A, H)
                break
            sa += play(ta, A, H)
            sh += play(th, H, A)
            clock -= 28.0
            continue
        trailer_home = margin < 0
        if trailer_home:
            sh += play(quick[1], H, A)
        else:
            sa += play(quick[0], A, H)
        clock -= lg["quick_secs"]
        if clock <= 0:
            break
        margin = sh - sa
        if margin == 0 or abs(margin) > lg["foul_reach"]:
            continue
        ft = (a if trailer_home else h)["ft"]
        made = (1 if rnd() < ft else 0) + (1 if rnd() < ft else 0)
        lead = A if trailer_home else H
        if made:
            lead.pts[_pick(lead.c2, rng, lead.n - 1)] += made
        if trailer_home:
            sa += made
        else:
            sh += made
        clock -= 3.0
    return sa, sh


# ---- the tuning run and the run ------------------------------------------------------------------------------------------------
def _pilot(ws, n, rng):
    """n replays counted: each man's totals (points, rebounds, assists, threes, minutes) and each club's made twos and threes."""
    men = ws["men"]
    tot = [[[0.0, 0.0, 0.0, 0.0, 0.0] for _m in side] for side in men]
    fg = [[0.0, 0.0], [0.0, 0.0]]
    for _ in range(n):
        r = war_game(ws, rng)
        for i in (0, 1):
            fg[i][0] += r["fg"][i][0]
            fg[i][1] += r["fg"][i][1]
            for t, x in zip(tot[i], r["men"][i]):
                t[0] += x[1]
                t[1] += x[2]
                t[2] += x[3]
                t[3] += x[4]
                t[4] += x[0]
    return tot, fg


def _assist_chances(want, n2, n3, kept):
    """The chance a made two and a made three are assisted, for a club to pass `want` a game on n2 and n3 makes when
    `kept` of the passes drawn count (the rest came back to the scorer). A three is assisted more often than a two; when
    that would pass what a three can be, the twos carry the rest."""
    k32 = WAR["ast3_over_2"]
    need = want / max(0.05, kept)
    a2 = need / max(1.0, n2 + k32 * n3)
    a3 = a2 * k32
    if a3 > 0.985:
        a3 = 0.985
        a2 = (need - a3 * n3) / max(1.0, n2)
    return (max(0.02, min(0.97, a2)), max(0.02, a3))


def _fit(ws, tot, fg, fn, levels):
    """What a short run counted, read back into the game: each club's share of its rebound chances and the chance a make
    is assisted, and, with `levels`, each man's rates and the middle of his minutes, so the next run sits on the
    projections."""
    men = ws["men"]
    for i in (0, 1):
        side = men[i]
        got_reb, got_ast = sum(t[1] for t in tot[i]) / fn, sum(t[2] for t in tot[i]) / fn
        want_reb, want_ast = sum(m["reb"] for m in side), sum(m["ast"] for m in side)
        if got_reb > 0:
            ws["rebk%d" % i] = min(1.6, ws["rebk%d" % i] * want_reb / got_reb)
        n2, n3 = fg[i][0] / fn, fg[i][1] / fn
        tried = ws["ast%d" % i][0] * n2 + ws["ast%d" % i][1] * n3
        if got_ast > 0 and tried > 0:
            ws["ast%d" % i] = _assist_chances(want_ast, n2, n3, got_ast / tried)
        if not levels:
            continue
        for m, t in zip(side, tot[i]):
            p, rb, a, t3 = t[0] / fn, t[1] / fn, t[2] / fn, t[3] / fn
            played = t[4] / fn
            m["mid"] += m["min"] - played                    # his minutes over the replays sit on his read (the read is an average over how games go)
            back = max(0.7, min(1.4, played / m["min"])) if played > 0 else 1.0     # ... and what the short run did, it did on the minutes it played
            for key in ("k3", "k2", "kr", "ka"):
                m[key] *= back
            if t3 > 0:
                m["k3"] *= max(0.6, min(1.6, m["tpm"] / t3))
            rest = p - 3.0 * t3
            if rest > 0:
                m["k2"] *= max(0.6, min(1.6, (m["pts"] - 3.0 * m["tpm"]) / rest))
            if rb > 0 and got_reb > 0 and want_reb > 0:
                m["kr"] *= max(0.6, min(1.6, (m["reb"] / want_reb) / (rb / got_reb)))
            if a > 0 and got_ast > 0 and want_ast > 0:
                m["ka"] *= max(0.6, min(1.6, (m["ast"] / want_ast) / (a / got_ast)))


def war_tune(ws, n=1500, seed=3, levels=True, first=(250, 500)):
    """Short runs that set what only a run can: the share of its rebound chances each club's men take, the chance a make
    is assisted, and, with `levels`, each man's own rates and the middle of his minutes, so that his replays average his
    projection. The `first` runs take the large corrections out (a man who scores a third of his club's points cannot
    pass for his own baskets, and no rate knows that until a run has shown it: one pass leaves him about a twentieth
    short, two a fiftieth, three on his number); the last (`n` replays) sets the rest. Then the game is ready for
    war_run."""
    rng = random.Random(seed)
    for k in [max(50, int(x)) for x in first] + [int(n)]:
        tot, fg = _pilot(ws, k, rng)
        _fit(ws, tot, fg, float(k), levels)
    ws["tuned"] = int(n)
    return ws


def war_run(ws, n=10000, seed=None):
    """n replays: {n, fa, fh, ot, garbage, men: [away, home], each man {id, n, st, min, pts, reb, ast, tpm: his n values}}."""
    if not ws.get("tuned"):
        war_tune(ws)
    rng = random.Random(seed)
    men = ws["men"]
    cols = [[{"id": m.get("id"), "n": m.get("n"), "st": m["st"], "min": [], "pts": [], "reb": [], "ast": [], "tpm": []} for m in side] for side in men]
    fa, fh, ot, gb = [], [], 0, 0
    for _ in range(n):
        r = war_game(ws, rng)
        fa.append(r["fa"])
        fh.append(r["fh"])
        ot += 1 if r["ot"] else 0
        gb += 1 if r["garbage"] else 0
        for i in (0, 1):
            for c, x in zip(cols[i], r["men"][i]):
                c["min"].append(x[0])
                c["pts"].append(x[1])
                c["reb"].append(x[2])
                c["ast"].append(x[3])
                c["tpm"].append(x[4])
    return {"n": n, "fa": fa, "fh": fh, "ot": ot / float(n), "garbage": gb / float(n), "men": cols}


# ---- what a run hands the page ---------------------------------------------------------------------------------------------
def plain_setup(away_ab, home_ab):
    """Two league-average clubs, for a game the ledgers cannot profile: war_setup anchors the scoring on the men all the same."""
    lg = dict(nbasim.LEAGUE)

    def club(ab):
        return {"ab": ab, "ortg": lg["ortg"], "drtg": lg["ortg"], "pace": lg["pace"], "tov": lg["tov"], "trip": lg["trip"], "ft": lg["ft"],
                "a3": lg["a3"], "p3": lg["p3"], "p2": lg["p2"], "oreb": lg["oreb"], "b2b": False, "out_adj": 0.0}
    return {"league": lg, "away": club(away_ab), "home": club(home_ab), "ft_factor": 1.0}


_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def pack_ties(rs):
    """Correlations as text, two characters each: 4,096 steps from -1 to 1 (a step is 0.0005)."""
    out = []
    for r in rs:
        v = int(round((max(-1.0, min(1.0, r)) + 1.0) * 2047.5))
        out.append(_B64[v >> 6] + _B64[v & 63])
    return "".join(out)


def unpack_ties(text):
    """pack_ties, read back."""
    at = dict((c, i) for i, c in enumerate(_B64))
    return [((at[text[i]] << 6) + at[text[i + 1]]) / 2047.5 - 1.0 for i in range(0, len(text) - 1, 2)]


def over_share(hist, n, line, shift=0.0):
    """The share of the replays over a line, pushes out, with the replays' mean moved by `shift` first (the line is moved the
    other way, and a count's width is spread evenly over the whole number it sits on, so a move of a tenth of a point
    takes a tenth of the replays that landed on the next number). `hist` is {value: replays}. With no shift it is the
    plain count: the replays over the line out of those not on it."""
    cut = line + shift
    over = 0.0
    for k, c in hist.items():
        d = k + 0.5 - cut
        if d >= 1.0:
            over += c
        elif d > 0.0:
            over += c * d
    over /= float(n)
    if abs(line - round(line)) < 1e-9:                      # a whole line pushes on the number itself
        at = hist.get(int(round(line)), 0) / float(n)
        return min(1.0, max(0.0, (over - 0.5 * at) / (1.0 - at))) if at < 1.0 else 0.5
    return min(1.0, max(0.0, over))


def _ladder(hist, n, shift, sd):
    """His odds shape: [[k, the share of the replays at k or more], ...] at round numbers about his line, eight at most."""
    step = 1 if sd < 2.2 else 2 if sd < 4.4 else 5
    ks = sorted(hist)
    out = []
    k = (ks[0] // step + 1) * step
    while k <= ks[-1] and len(out) < 60:
        p = over_share(hist, n, k - 0.5, shift)
        if 0.02 <= p <= 0.98:
            out.append([int(k), round(p, 3)])
        k += step
    while len(out) > 8:                                     # the ends go first: the rungs nearest even money say the most
        out.pop(0 if abs(out[0][1] - 0.5) >= abs(out[-1][1] - 0.5) else -1)
    return out


def _values(col, mk):
    parts = COMBOS.get(mk)
    if not parts:
        return col[mk]
    return [sum(t) for t in zip(*[col[p] for p in parts])]


def war_card(ws, run, want):
    """A run read for the page. `want` is the props to read: [{pid, mk, line, proj}, ...] (proj his projected mean, None to
    leave the replays' own). Returns {"rows": [...], "game": {...}}:
      a row, in `want`'s order (None for a man the run did not play): {p, raw, mean, sd, lad}: the chance of the over on
        the replays' shape with their mean set on his projection (pushes out), the plain share of the replays over the
        line, the replays' own mean and spread, and his odds shape;
      the game: {v, n, men: [pid, ...], sd: [[points, rebounds, assists, threes], ...], ties, ot, gone, tot, lines, scale}:
        the men with a prop, each one's four spreads, and `ties`, the correlation of every two of their 4 x men columns
        across the same replays (the upper triangle row by row, pack_ties): from it the page reads how any two lines of
        the game move together (tie, below), a combination being its parts added."""
    n = run["n"]
    fn = float(n)
    cols = {}
    for side in run["men"]:
        for c in side:
            if c.get("id") is not None:
                cols[str(c["id"])] = c
    rows, men = [], []
    for w in want:
        c = cols.get(str(w.get("pid")))
        if c is None or (w["mk"] not in STATS and w["mk"] not in COMBOS):
            rows.append(None)
            continue
        if str(w["pid"]) not in men:
            men.append(str(w["pid"]))
        vals = _values(c, w["mk"])
        hist = {}
        for x in vals:
            hist[x] = hist.get(x, 0) + 1
        mean = sum(vals) / fn
        sd = math.sqrt(max(0.0, sum(x * x for x in vals) / fn - mean * mean))
        line = float(w["line"])
        shift = (mean - float(w["proj"])) if w.get("proj") is not None else 0.0
        rows.append({"p": round(over_share(hist, n, line, shift), 4), "raw": round(over_share(hist, n, line), 4),
                     "mean": round(mean, 2), "sd": round(sd, 2), "lad": _ladder(hist, n, shift, sd)})
    zs, sds = [], []
    for pid in men:
        c = cols[pid]
        four = []
        for k in STATS:
            v = c[k]
            mean = sum(v) / fn
            sd = math.sqrt(max(0.0, sum(x * x for x in v) / fn - mean * mean))
            four.append(round(sd, 3))
            zs.append([(x - mean) / sd for x in v] if sd > 0 else [0.0] * n)
        sds.append(four)
    mul = operator.mul
    ties = []
    for i in range(len(zs)):
        zi = zs[i]
        for j in range(i + 1, len(zs)):
            ties.append(sum(map(mul, zi, zs[j])) / fn)
    fa, fh = run["fa"], run["fh"]
    game = {"v": VERSION, "n": n, "men": men, "sd": sds, "ties": pack_ties(ties), "ot": round(run["ot"], 4), "gone": round(run["garbage"], 4),
            "tot": [round(sum(fa) / fn, 1), round(sum(fh) / fn, 1)], "lines": ([round(float(x), 1) for x in ws["lines"]] if ws.get("lines") else None),
            "scale": [round(x, 3) for x in ws.get("scale") or (1.0, 1.0)]}
    return {"rows": rows, "game": game}


def tie(game, pid_a, mk_a, pid_b, mk_b, ties=None):
    """How two lines of a game move together across its replays: the correlation of the two lines' values, read off a
    card's `game` (a combination is its parts added: its spread and its ties come from the parts'). None where a man is
    not on the card. `ties` is unpack_ties(game["ties"]) when the caller has it already."""
    men = game["men"]
    if str(pid_a) not in men or str(pid_b) not in men:
        return None
    t = ties if ties is not None else unpack_ties(game["ties"])
    size = 4 * len(men)

    def rho(i, j):
        if i == j:
            return 1.0
        if i > j:
            i, j = j, i
        return t[i * size - i * (i + 1) // 2 + (j - i - 1)]

    def cols_of(pid, mk):
        m = men.index(str(pid))
        return [(4 * m + STATS.index(k), game["sd"][m][STATS.index(k)]) for k in COMBOS.get(mk, (mk,))]
    a, b = cols_of(pid_a, mk_a), cols_of(pid_b, mk_b)
    cov = sum(rho(i, j) * si * sj for i, si in a for j, sj in b)
    va = sum(rho(i, j) * si * sj for i, si in a for j, sj in a)
    vb = sum(rho(i, j) * si * sj for i, si in b for j, sj in b)
    if va <= 0 or vb <= 0:
        return 0.0
    return max(-1.0, min(1.0, cov / math.sqrt(va * vb)))


def _phi2(h, k, r):
    """P(Z1 < h and Z2 < k) for two standard bells tied at r (the integral over the tie, 24 points)."""
    if r > 0.9999:
        return nbasim_phi(min(h, k))
    if r < -0.9999:
        return max(0.0, nbasim_phi(h) + nbasim_phi(k) - 1.0)
    a = math.asin(r)
    s = 0.0
    for x, w in _GL24:
        t = 0.5 * a * (x + 1.0)
        c = math.cos(t)
        s += w * math.exp(-(h * h + k * k - 2.0 * h * k * math.sin(t)) / (2.0 * c * c))
    return min(1.0, max(0.0, nbasim_phi(h) * nbasim_phi(k) + s * 0.5 * a / (2.0 * math.pi)))


def _gauss_legendre(n):
    out = []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        dp = 1.0
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            dp = n * (x * p1 - p0) / (x * x - 1.0)
            dx = p1 / dp
            x -= dx
            if abs(dx) < 1e-15:
                break
        out.append((x, 2.0 / ((1.0 - x * x) * dp * dp)))
    return out


_GL24 = _gauss_legendre(24)


def _inv_phi(p):
    """The bell's value at a chance (Acklam's fit, good to 1e-9), held inside 1e-6 of the ends."""
    p = min(1.0 - 1e-6, max(1e-6, p))
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)
    if p < 0.02425:
        q = math.sqrt(-2.0 * math.log(p))
        x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    elif p > 1.0 - 0.02425:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    else:
        q = p - 0.5
        r = q * q
        x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    e = nbasim_phi(x) - p                                   # one step of Halley's on the fit
    u = e * math.sqrt(2.0 * math.pi) * math.exp(x * x / 2.0)
    return x - u / (1.0 + x * u / 2.0)


def both(chance_a, chance_b, rho, same=True):
    """The chance two legs both land: each leg's own chance (of ITS side), joined at the tie between the two lines. `same`
    is whether the legs are on the same side (two overs or two unders: the tie as it is) or opposite sides (an over and
    an under: the tie turned over). Two bells tied at that correlation and cut at each leg's own chance: with no tie it
    is the product, with a full one the lesser leg. The graded prop nights (229 games, 3.5 million pairs of sides): of
    what this moves a pair off the product, the share that showed up in the results was 1.02 for two lines on one man
    (se 0.03), 1.00 for teammates (0.14), 0.98 for men of the two clubs (0.30)."""
    r = rho if same else -rho
    return _phi2(_inv_phi(chance_a), _inv_phi(chance_b), max(-0.999, min(0.999, r)))
