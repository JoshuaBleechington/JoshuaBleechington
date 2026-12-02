#!/usr/bin/env python3
"""Write the day's slate for Call Sheet 2.0.

Runs on your own computer, needs nothing but Python 3, and writes one JSON
file that the sheet's **Load slate** button reads.

    python3 slate.py                    today's MLB games  -> slate-YYYY-MM-DD.json
    python3 slate.py --date 2026-09-28  another day's games
    python3 slate.py grade              yesterday's finals -> grade-YYYY-MM-DD.json
    python3 slate.py grade --date 2026-09-27
    python3 slate.py --selftest         offline checks, touches no network

Per MLB game the slate carries: the probable starters with ERA and innings,
each team's runs per game, a bullpen ERA built from the active roster's
relievers, each team's last-ten average total, the season head-to-head, and
the wind at first pitch resolved to the sheet's out / quarter-out / cross /
quarter-in / in relative to centre field, plus the temperature. When the
lineups are posted it lists them and names anyone who started the team's
last game but is not in today's order. It never carries a line or a price:
those come from the book and are typed.

Sources: MLB's public stats feed (statsapi.mlb.com) and Open-Meteo's free
forecast (api.open-meteo.com). Both are unauthenticated. Park positions and
centre-field bearings come from parks.json beside this file.

The WNBA is not covered. Its inputs (pace, ratings, rest, last five) still
come from a stats site by hand.
"""

import argparse
import csv
import datetime as dt
import gzip
import html
import io
import json
import math
import os
import re
import shutil
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

FORMAT = "callsheet2.slate"
VERSION = 1
EN_MIN_GAMES = 10     # empty-net habits wait for ten finals a club (totals/nhl.py EN_MIN_GAMES)
HERE = os.path.dirname(os.path.abspath(__file__))
STATS = "https://statsapi.mlb.com/api/v1"
METEO = "https://api.open-meteo.com/v1/forecast"
UA = "callsheet2-slate/1 (personal betting sheet; python-urllib)"

# MLB's team ids never change; the nickname is what the sheet's team table
# canonicalises to, so emitting it exactly avoids any fuzzy matching.
NICK = {
    108: "Angels", 109: "Diamondbacks", 110: "Orioles", 111: "Red Sox", 112: "Cubs",
    113: "Reds", 114: "Guardians", 115: "Rockies", 116: "Tigers", 117: "Astros",
    118: "Royals", 119: "Dodgers", 120: "Nationals", 121: "Mets", 133: "Athletics",
    134: "Pirates", 135: "Padres", 136: "Mariners", 137: "Giants", 138: "Cardinals",
    139: "Rays", 140: "Rangers", 141: "Blue Jays", 142: "Twins", 143: "Phillies",
    144: "Braves", 145: "White Sox", 146: "Marlins", 147: "Yankees", 158: "Brewers",
}

COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


# ---- fetching --------------------------------------------------------------

_cache = {}
_last_headers = {}   # the headers of the last document fetched (The Odds API counts credits in them)


def fetch_json(url, tries=3, headers=None, timeout=25, cache=True):
    """GET a JSON document. Retries twice on a network error, caches by URL.
    `headers` replaces the default pair (the NBA stats site wants a browser's
    and answers gzipped); `cache=False` for the thousand box scores of a
    ledger pull, which would otherwise sit in memory for the whole run."""
    if url in _cache:
        return _cache[url]
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if (r.headers.get("Content-Encoding") or "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                data = json.loads(raw.decode("utf-8"))
                _last_headers.clear()
                _last_headers.update({k.lower(): v for k, v in r.headers.items()})
            if cache:
                _cache[url] = data
            return data
        except (OSError, ValueError) as e:  # URLError and HTTPError are OSErrors; so is a socket timeout
            last = e
            if i + 1 < tries:
                time.sleep(1.5 * (i + 1))
    raise RuntimeError("%s -> %s" % (url.split("?")[0], last))


def fetch_text(url, tries=3):
    """GET a text document (a CSV). Same retries and cache as fetch_json."""
    if url in _cache:
        return _cache[url]
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv,text/plain,*/*"})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read().decode("utf-8", "replace")
            _cache[url] = data
            return data
        except (OSError, ValueError) as e:
            last = e
            if i + 1 < tries:
                time.sleep(1.5 * (i + 1))
    raise RuntimeError("%s -> %s" % (url.split("?")[0], last))


def api(path, **params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    return fetch_json(STATS + path + ("?" + q if q else ""))


# ---- small pure helpers (all covered by --selftest) ------------------------

def ip_decimal(ip):
    """Baseball innings '111.1' (111 and a third) -> 111.333. Blank -> None."""
    if ip is None or ip == "":
        return None
    s = str(ip)
    if "." not in s:
        return float(s)
    whole, frac = s.split(".", 1)
    thirds = {"0": 0.0, "1": 1.0 / 3, "2": 2.0 / 3}.get(frac[:1])
    if thirds is None:
        return float(s)
    return float(whole) + thirds


def fmt(v, dp):
    """Number -> the string the sheet stores. None -> '' (a blank field)."""
    if v is None:
        return ""
    if dp == 0:
        return str(int(round(v)))
    return ("%." + str(dp) + "f") % v


def compass(deg):
    return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


def resolve_dir(wind_from_deg, cf_bearing):
    """Wind FROM a compass bearing, at a park whose centre field lies at
    cf_bearing from home plate -> the sheet's five directions. 'Out' is wind
    blowing toward centre field, 'in' toward the plate."""
    to = (wind_from_deg + 180.0) % 360.0
    d = abs((to - cf_bearing + 180.0) % 360.0 - 180.0)
    if d <= 22.5:
        return "out"
    if d <= 67.5:
        return "quarter-out"
    if d <= 112.5:
        return "cross"
    if d <= 157.5:
        return "quarter-in"
    return "in"


def vector_mean_dir(degs, weights=None):
    if not degs:
        return None
    ws = weights or [1.0] * len(degs)
    x = sum(w * math.cos(math.radians(a)) for a, w in zip(degs, ws))
    y = sum(w * math.sin(math.radians(a)) for a, w in zip(degs, ws))
    if abs(x) < 1e-9 and abs(y) < 1e-9:
        return degs[0]
    return math.degrees(math.atan2(y, x)) % 360.0


MLB_WIND = [
    ("out to cf", "out"), ("out to lf", "quarter-out"), ("out to rf", "quarter-out"),
    ("l to r", "cross"), ("r to l", "cross"),
    ("in from lf", "quarter-in"), ("in from rf", "quarter-in"), ("in from cf", "in"),
]


def parse_mlb_wind(s):
    """MLB's own wind string, e.g. '12 mph, Out To CF' -> (12, 'out').
    'Calm' or 'None' -> (0, ''). Unknown wording -> None."""
    if not s:
        return None
    low = str(s).lower().strip()
    if "calm" in low or low in ("none", "0 mph, none"):
        return (0, "")
    mph = None
    for tok in low.replace(",", " ").split():
        if tok.isdigit():
            mph = int(tok)
            break
    if mph is None:
        return None
    for key, val in MLB_WIND:
        if key in low:
            return (mph, val)
    if "varies" in low:
        return (mph, "")
    return None


def bullpen_era(people, exclude_ids=(), top=None):
    """Aggregate ER and IP over the roster's relievers: pitchers whose starts
    are fewer than half their appearances, minus today's probable starters.
    With top=N, only the N most-used relievers (by appearances, then innings)
    count: the October pen, where the mop-up arms never pitch.
    Returns (era, arms, innings) or (None, 0, 0.0) when nothing qualifies."""
    arms = []
    for p in people:
        if p.get("id") in exclude_ids:
            continue
        st = season_split(p)
        if not st:
            continue
        gp = int(st.get("gamesPlayed") or 0)
        gs = int(st.get("gamesStarted") or 0)
        innings = ip_decimal(st.get("inningsPitched")) or 0.0
        if gp == 0 or innings <= 0 or gs * 2 >= gp:
            continue
        arms.append((gp, innings, float(st.get("earnedRuns") or 0)))
    if top:
        arms.sort(key=lambda a: (-a[0], -a[1]))
        arms = arms[:top]
    ip = sum(a[1] for a in arms)
    er = sum(a[2] for a in arms)
    if ip <= 0:
        return (None, 0, 0.0)
    return (9.0 * er / ip, len(arms), ip)


def last_starts(splits, n=5):
    """A pitcher's game log -> (era, innings, starts) over his last n starts.
    Relief appearances are skipped. (None, 0.0, 0) with no starts at all."""
    starts = []
    for sp in splits or []:
        st = sp.get("stat") or {}
        if int(st.get("gamesStarted") or 0) < 1:
            continue
        starts.append((sp.get("date") or "", ip_decimal(st.get("inningsPitched")) or 0.0, float(st.get("earnedRuns") or 0)))
    starts.sort(key=lambda s: s[0])
    tail = starts[-n:]
    ip = sum(s[1] for s in tail)
    er = sum(s[2] for s in tail)
    if not tail or ip <= 0:
        return (None, 0.0, len(tail))
    return (9.0 * er / ip, ip, len(tail))


def season_split(person):
    for block in person.get("stats") or []:
        if (block.get("group") or {}).get("displayName") not in (None, "pitching"):
            continue
        for sp in block.get("splits") or []:
            if sp.get("stat"):
                return sp["stat"]
    return None


def is_final(game):
    st = game.get("status") or {}
    code = st.get("codedGameState") or ""
    det = (st.get("detailedState") or "").lower()
    return code == "F" or det.startswith("final") or det.startswith("completed") or det == "game over"


def game_total(game):
    a = (game.get("teams") or {}).get("away") or {}
    h = (game.get("teams") or {}).get("home") or {}
    if a.get("score") is None or h.get("score") is None:
        return None
    return int(a["score"]) + int(h["score"])


def last_n_avg_total(games, n=10):
    """Finished games, newest last -> average of the last n totals and n."""
    totals = [game_total(g) for g in games if is_final(g) and game_total(g) is not None]
    tail = totals[-n:]
    if not tail:
        return (None, 0)
    return (sum(tail) / float(len(tail)), len(tail))


def f5_from_linescore(linescore):
    """Runs after five for each side from a linescore, or (None, None) when
    fewer than five innings are on it."""
    innings = (linescore or {}).get("innings") or []
    if len(innings) < 5:
        return (None, None)
    a = 0
    h = 0
    for inn in innings[:5]:
        ra = (inn.get("away") or {}).get("runs")
        rh = (inn.get("home") or {}).get("runs")
        if ra is None or rh is None:
            # A fifth inning with no home half is a home team that led and
            # never batted; that is still a complete five for the total.
            if inn is innings[4] and ra is not None and rh is None:
                a += int(ra)
                continue
            return (None, None)
        a += int(ra)
        h += int(rh)
    return (a, h)


def nickname(team):
    tid = team.get("id")
    if tid in NICK:
        return NICK[tid]
    return team.get("teamName") or (team.get("name") or "").split(" ")[-1]


def load_parks():
    with open(os.path.join(HERE, "parks.json"), "r", encoding="utf-8") as f:
        return json.load(f)["parks"]


def find_park(parks, venue):
    """By venue name first; by MLB's venue id second. Returns (name, park, how)."""
    name = (venue or {}).get("name") or ""
    if name in parks:
        return (name, parks[name], "name")
    vid = (venue or {}).get("id")
    if vid is not None:
        for k, p in parks.items():
            if p.get("venue_id") == vid:
                return (k, p, "id")
    return (name, None, None)


def missing_from_lineup(today_ids, last_ids, names):
    out = []
    for pid in last_ids:
        if pid not in today_ids:
            out.append(names.get(pid, str(pid)))
    return out


# ---- the fetch side, one game at a time ------------------------------------

def schedule(date_iso, hydrate="probablePitcher,team,venue,weather,linescore"):
    d = api("/schedule", sportId=1, date=date_iso, hydrate=hydrate)
    games = []
    for day in d.get("dates") or []:
        games.extend(day.get("games") or [])
    return games


def team_games(team_id, start, end):
    d = api("/schedule", sportId=1, teamId=team_id, startDate=start, endDate=end, hydrate="linescore")
    games = []
    for day in d.get("dates") or []:
        games.extend(day.get("games") or [])
    games.sort(key=lambda g: g.get("gameDate") or "")
    return games


def h2h_games(team_id, opp_id, start, end):
    d = api("/schedule", sportId=1, teamId=team_id, opponentId=opp_id, startDate=start, endDate=end)
    games = []
    for day in d.get("dates") or []:
        games.extend(day.get("games") or [])
    return games


def pitcher_season(pid, season):
    d = api("/people/%d/stats" % pid, stats="season", group="pitching", season=season)
    for block in d.get("stats") or []:
        for sp in block.get("splits") or []:
            if sp.get("stat"):
                return sp["stat"]
    return None


def pitcher_gamelog(pid, season):
    d = api("/people/%d/stats" % pid, stats="gameLog", group="pitching", season=season)
    out = []
    for block in d.get("stats") or []:
        out.extend(block.get("splits") or [])
    return out


def team_hitting(team_id, season):
    d = api("/teams/%d/stats" % team_id, stats="season", group="hitting", season=season)
    for block in d.get("stats") or []:
        for sp in block.get("splits") or []:
            if sp.get("stat"):
                return sp["stat"]
    return None


def roster_pitchers(team_id, season):
    r = api("/teams/%d/roster" % team_id, rosterType="active", season=season)
    ids = []
    for row in r.get("roster") or []:
        pos = ((row.get("position") or {}).get("abbreviation") or "").upper()
        pid = (row.get("person") or {}).get("id")
        if pid and pos in ("P", "TWP", "RP", "SP"):
            ids.append(int(pid))
    if not ids:
        return []
    d = api("/people", personIds=",".join(str(i) for i in ids),
            hydrate="stats(group=[pitching],type=[season],season=%s)" % season)
    return d.get("people") or []


def boxscore(game_pk):
    return api("/game/%d/boxscore" % game_pk)


def lineup_of(box, side):
    t = ((box or {}).get("teams") or {}).get(side) or {}
    order = [int(x) for x in (t.get("battingOrder") or [])]
    names = {}
    for key, p in (t.get("players") or {}).items():
        person = p.get("person") or {}
        if person.get("id") is not None:
            names[int(person["id"])] = person.get("fullName") or key
    return (order, names)


def weather_at(park, first_pitch_utc):
    """Open-Meteo hourly at the park, averaged over first pitch and the two
    hours after it. Returns dict(mph, from_deg, temp, hours) or None."""
    day = first_pitch_utc.date().isoformat()
    day2 = (first_pitch_utc + dt.timedelta(days=1)).date().isoformat()
    q = urllib.parse.urlencode({
        "latitude": park["lat"], "longitude": park["lon"],
        "hourly": "temperature_2m,wind_speed_10m,wind_direction_10m",
        "temperature_unit": "fahrenheit", "wind_speed_unit": "mph",
        "timezone": "UTC", "start_date": day, "end_date": day2,
    })
    d = fetch_json(METEO + "?" + q)
    h = d.get("hourly") or {}
    times = h.get("time") or []
    want = []
    for k in range(3):
        t = (first_pitch_utc + dt.timedelta(hours=k)).replace(minute=0, second=0, microsecond=0)
        want.append(t.strftime("%Y-%m-%dT%H:%M"))
    rows = []
    for i, ts in enumerate(times):
        if ts in want:
            try:
                rows.append((ts, float(h["temperature_2m"][i]), float(h["wind_speed_10m"][i]), float(h["wind_direction_10m"][i])))
            except (KeyError, IndexError, TypeError, ValueError):
                pass
    if not rows:
        return None
    mph = sum(r[2] for r in rows) / len(rows)
    temp = sum(r[1] for r in rows) / len(rows)
    frm = vector_mean_dir([r[3] for r in rows], [max(r[2], 0.1) for r in rows])
    return {"mph": mph, "from_deg": frm, "temp": temp, "hours": rows}


def parse_utc(s):
    return dt.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_game(g, parks, date_iso, season, log):
    """One schedule entry -> one slate game. Every fetch is guarded: a failed
    piece becomes a blank field and a note, never a lost game."""
    away_t = g["teams"]["away"]["team"]
    home_t = g["teams"]["home"]["team"]
    away = nickname(away_t)
    home = nickname(home_t)
    aid = int(away_t["id"])
    hid = int(home_t["id"])
    gpk = int(g.get("gamePk") or 0)
    status = ((g.get("status") or {}).get("detailedState")) or ""
    first = parse_utc(g.get("gameDate") or (date_iso + "T00:00:00Z"))
    venue = g.get("venue") or {}
    inputs = {k: "" for k in ("aera", "hera", "aip", "hip", "al5era", "hl5era", "al5ip", "hl5ip", "arpg", "hrpg", "abp", "hbp",
                              "al10", "hl10", "h2h", "h2hn", "pf", "mph", "dir", "temp")}
    inputs["dome"] = False
    notes = []
    starters = {"away": "", "home": ""}
    lineups = {"away": [], "home": []}
    pens = {"away": {}, "home": {}}
    playoff = (g.get("gameType") or "R") != "R"
    out = {"sport": "MLB", "gdate": date_iso, "away": away, "home": home, "gamePk": gpk, "playoff": playoff,
           "first_pitch_utc": first.strftime("%Y-%m-%dT%H:%M:%SZ"), "venue": venue.get("name") or "",
           "status": status, "starters": starters, "inputs": inputs, "pens": pens, "lineups": lineups, "notes": notes}
    log("%s @ %s  (%s, first pitch %s UTC, %s%s)" % (away, home, venue.get("name") or "venue ?", first.strftime("%H:%M"), status or "scheduled", ", postseason" if playoff else ""))
    if status.lower().startswith(("postponed", "cancelled", "canceled", "suspended")):
        notes.append("Game is %s." % status.lower())

    # starters
    pids = []
    for side, key in (("away", "aera"), ("home", "hera")):
        pp = (g["teams"][side].get("probablePitcher")) or {}
        if not pp.get("id"):
            notes.append("%s probable starter not announced yet." % ("Away" if side == "away" else "Home"))
            log("  %s starter: TBD" % side)
            continue
        pid = int(pp["id"])
        pids.append(pid)
        starters[side] = pp.get("fullName") or str(pid)
        try:
            st = pitcher_season(pid, season) or {}
            era = st.get("era")
            ip = ip_decimal(st.get("inningsPitched"))
            if era not in (None, "", "-.--"):
                inputs[key] = fmt(float(era), 2)
            if ip is not None:
                inputs["aip" if side == "away" else "hip"] = fmt(ip, 1)
            if not inputs[key]:
                notes.append("%s has no %s pitching line yet (ERA left blank)." % (starters[side], season))
            log("  %s starter: %s  ERA %s in %s IP" % (side, starters[side], inputs[key] or "?", inputs["aip" if side == "away" else "hip"] or "?"))
        except Exception as e:  # noqa: BLE001 - every piece is best-effort
            notes.append("Could not fetch %s's season line: %s" % (starters[side], e))
            log("  %s starter: %s  (stats failed: %s)" % (side, starters[side], e))
        # the last five starts: shown on the sheet, not scored, recorded for the test
        p = "a" if side == "away" else "h"
        try:
            era5, ip5, n5 = last_starts(pitcher_gamelog(pid, season), 5)
            if era5 is not None:
                inputs[p + "l5era"] = fmt(era5, 2)
                inputs[p + "l5ip"] = fmt(ip5, 1)
                log("  %s starter, last %d start%s: %s ERA in %s IP" % (side, n5, "" if n5 == 1 else "s", inputs[p + "l5era"], inputs[p + "l5ip"]))
                if n5 < 5:
                    notes.append("%s has only %d start%s this season; the last-five line is over those." % (starters[side], n5, "" if n5 == 1 else "s"))
            else:
                log("  %s starter, last 5 starts: none on the log" % side)
        except Exception as e:  # noqa: BLE001
            notes.append("Could not fetch %s's game log: %s" % (starters[side], e))

    # runs per game, bullpen, last ten, head to head
    season_start = "%s-03-01" % season
    yesterday = (dt.date.fromisoformat(date_iso) - dt.timedelta(days=1)).isoformat()
    month_ago = (dt.date.fromisoformat(date_iso) - dt.timedelta(days=45)).isoformat()
    for side, tid in (("away", aid), ("home", hid)):
        p = "a" if side == "away" else "h"
        try:
            st = team_hitting(tid, season) or {}
            gp = int(st.get("gamesPlayed") or 0)
            runs = float(st.get("runs") or 0)
            if gp > 0:
                inputs[p + "rpg"] = fmt(runs / gp, 2)
            log("  %s runs/game: %s (%s runs in %d games)" % (side, inputs[p + "rpg"] or "?", int(runs), gp))
        except Exception as e:  # noqa: BLE001
            notes.append("Could not fetch %s team hitting: %s" % (side, e))
        try:
            people = roster_pitchers(tid, season)
            era, arms, ip = bullpen_era(people, exclude_ids=set(pids))
            era5, arms5, ip5 = bullpen_era(people, exclude_ids=set(pids), top=5)
            pens[side] = {"roster": fmt(era, 2), "roster_arms": arms, "top5": fmt(era5, 2), "top5_arms": arms5}
            # The October pen is the top five by appearances; the whole roster
            # averages in arms who will not pitch a leveraged inning.
            use = era5 if (playoff and era5 is not None) else era
            if use is not None:
                inputs[p + "bp"] = fmt(use, 2)
            log("  %s bullpen ERA: %s over the roster (%d relievers, %.1f IP); top five by appearances %s (%.1f IP)%s" %
                (side, fmt(era, 2) or "?", arms, ip, fmt(era5, 2) or "?", ip5, "  -> using the top five: postseason" if playoff else ""))
            if playoff and era5 is not None:
                notes.append("%s pen is the top five relievers by appearances, %s (whole roster %s): postseason." % (away if side == "away" else home, fmt(era5, 2), fmt(era, 2)))
        except Exception as e:  # noqa: BLE001
            notes.append("Could not build %s bullpen ERA: %s" % (side, e))
        try:
            games = team_games(tid, month_ago, yesterday)
            avg, n = last_n_avg_total(games, 10)
            if avg is not None:
                inputs[p + "l10"] = fmt(avg, 1)
            if n < 10:
                notes.append("%s last-ten average is over %d game%s only." % (away if side == "away" else home, n, "" if n == 1 else "s"))
            log("  %s last-10 avg total: %s (%d games)" % (side, inputs[p + "l10"] or "?", n))
            out["_last_games_" + side] = games
        except Exception as e:  # noqa: BLE001
            notes.append("Could not fetch %s recent games: %s" % (side, e))
    try:
        hh = h2h_games(aid, hid, season_start, yesterday)
        totals = [game_total(x) for x in hh if is_final(x) and game_total(x) is not None]
        if totals:
            inputs["h2h"] = fmt(sum(totals) / float(len(totals)), 1)
            inputs["h2hn"] = str(len(totals))
        log("  head-to-head: %s over %s meeting%s" % (inputs["h2h"] or "none yet", inputs["h2hn"] or "0", "" if inputs["h2hn"] == "1" else "s"))
    except Exception as e:  # noqa: BLE001
        notes.append("Could not fetch the season series: %s" % e)

    # park and weather
    pname, park, how = find_park(parks, venue)
    if park is None:
        notes.append("Park '%s' is not in parks.json; wind and temp left blank. Add it to parks.json." % (venue.get("name") or "?"))
        log("  park: %s not in parks.json (wind skipped)" % (venue.get("name") or "?"))
    else:
        if how == "id":
            log("  park: matched %s by MLB venue id (the name '%s' is not in parks.json)" % (pname, venue.get("name")))
        # the park factor: Statcast's figure, kept in parks.json (read once a season)
        if park.get("pf") is not None:
            inputs["pf"] = str(park["pf"])
            log("  park factor: %s (Statcast, from parks.json)" % inputs["pf"])
        else:
            notes.append("%s has no park factor in parks.json: type it from Statcast." % pname)
        roof = park.get("roof") or "open"
        if roof == "fixed":
            inputs["dome"] = True
            log("  park: %s, fixed roof -> dome" % pname)
        else:
            if roof == "retractable":
                notes.append("%s has a retractable roof: tick Roof shut on the sheet if it is closed." % pname)
            mlbw = parse_mlb_wind(((g.get("weather") or {}).get("wind")))
            mlbt = (g.get("weather") or {}).get("temp")
            try:
                w = weather_at(park, first)
            except Exception as e:  # noqa: BLE001
                w = None
                notes.append("Could not fetch the forecast: %s" % e)
            if w:
                d = resolve_dir(w["from_deg"], float(park["cf_bearing"]))
                inputs["mph"] = fmt(w["mph"], 0)
                inputs["dir"] = d
                inputs["temp"] = fmt(w["temp"], 0)
                out["weather_raw"] = {"from_deg": round(w["from_deg"]), "compass": compass(w["from_deg"]),
                                      "cf_bearing": park["cf_bearing"], "hours_utc": [r[0][11:] for r in w["hours"]]}
                log("  wind: %s mph from %s (%d deg) at a park whose CF lies at %d deg -> %s; %s F  [Open-Meteo, %s]" %
                    (inputs["mph"], compass(w["from_deg"]), round(w["from_deg"]), park["cf_bearing"], d, inputs["temp"],
                     ", ".join(r[0][11:] for r in w["hours"]) + " UTC"))
                if not park.get("verified"):
                    log("  (parks.json marks %s's centre-field bearing as unverified; check the direction once against the park diagram)" % pname)
            if mlbw:
                mph2, dir2 = mlbw
                log("  MLB's own read: %s mph, %s%s" % (mph2, dir2 or "calm/varies", (", %s F" % mlbt) if mlbt else ""))
                # The bearing check: when the stadium's own read and the forecast
                # both exist, they verify the centre-field bearing on file without
                # a park diagram. "Out" from a wind blowing toward X degrees says
                # the bearing is near X; the file's bearing either agrees or not.
                if w and dir2 and mph2 >= 5:
                    toward = (w["from_deg"] + 180.0) % 360.0
                    agree = (dir2 == d)
                    out["bearing_check"] = {"mlb": dir2, "forecast": d, "wind_toward_deg": round(toward), "cf_bearing": park["cf_bearing"], "agree": agree}
                    log("  bearing check: the stadium says %s, the forecast wind blows toward %d deg and the %d deg bearing on file calls that %s -> %s"
                        % (dir2, round(toward), park["cf_bearing"], d, "agree" if agree else "DISAGREE: check %s's bearing" % pname))
                    if not agree:
                        notes.append("Bearing check: MLB's stadium read says %s where the forecast at the %d-degree bearing says %s. The file's bearing for %s may be wrong; the stadium read was used." % (dir2, park["cf_bearing"], d, pname))
                if not w or dir2 != inputs["dir"]:
                    # MLB's stadium read, when present, beats a forecast grid.
                    inputs["mph"] = str(mph2)
                    inputs["dir"] = dir2
                    if mlbt not in (None, ""):
                        inputs["temp"] = str(mlbt)
                    if w:
                        notes.append("Used MLB's stadium wind (%s mph %s) over the forecast (%s)." % (mph2, dir2 or "calm", d))

    # lineups: today's order, and who from the last game is missing
    try:
        box = boxscore(gpk) if gpk else None
        for side in ("away", "home"):
            order, names = lineup_of(box, side)
            lineups[side] = [names.get(i, str(i)) for i in order]
            if not order:
                notes.append("%s lineup not posted yet: run again nearer first pitch." % (away if side == "away" else home))
                log("  %s lineup: not posted yet" % side)
                continue
            log("  %s lineup: %s" % (side, ", ".join(lineups[side])))
            lastg = [x for x in (out.get("_last_games_" + side) or []) if is_final(x)]
            if lastg:
                try:
                    lb = boxscore(int(lastg[-1]["gamePk"]))
                    lside = "away" if int(lastg[-1]["teams"]["away"]["team"]["id"]) == (aid if side == "away" else hid) else "home"
                    lorder, lnames = lineup_of(lb, lside)
                    gone = missing_from_lineup(set(order), lorder, lnames)
                    if gone:
                        notes.append("%s: not in today's lineup but started last game: %s." % (away if side == "away" else home, ", ".join(gone)))
                        log("  %s: out vs last game: %s" % (side, ", ".join(gone)))
                except Exception as e:  # noqa: BLE001
                    log("  %s: could not compare with last game's lineup (%s)" % (side, e))
    except Exception as e:  # noqa: BLE001
        notes.append("Could not fetch the lineups: %s" % e)
    out.pop("_last_games_away", None)
    out.pop("_last_games_home", None)
    for n in notes:
        log("  note: " + n)
    return out


def grade_game(g, log):
    away = nickname(g["teams"]["away"]["team"])
    home = nickname(g["teams"]["home"]["team"])
    status = ((g.get("status") or {}).get("detailedState")) or ""
    if not is_final(g):
        log("%s @ %s: %s, not final; skipped" % (away, home, status or "not started"))
        return None
    fa = g["teams"]["away"].get("score")
    fh = g["teams"]["home"].get("score")
    f5a, f5h = f5_from_linescore(g.get("linescore"))
    fin = {"fa": str(int(fa)), "fh": str(int(fh))}
    notes = []
    if f5a is not None:
        fin["f5a"] = str(f5a)
        fin["f5h"] = str(f5h)
    else:
        notes.append("No five-inning linescore on the feed; type the first five by hand.")
    log("%s @ %s: final %s-%s, after five %s-%s%s" % (away, home, fin["fa"], fin["fh"], fin.get("f5a", "?"), fin.get("f5h", "?"),
                                                      "  (%s)" % status if "final" not in status.lower() else ""))
    return {"sport": "MLB", "gdate": g.get("officialDate") or "", "away": away, "home": home,
            "gamePk": int(g.get("gamePk") or 0), "finals": fin, "notes": notes}


# ---- NHL -------------------------------------------------------------------
# The league's public feed (api-web.nhle.com, api.nhle.com/stats/rest), no
# login. Per game: the two goalies with season save percentage and shots
# faced and a LIKELY starter (the slate cannot see the confirmed one; the
# sheet asks you to confirm), shots for per game, power play and kill, the
# last ten totals, the season series, rest days. The grade file carries the
# final (overtime and shootout included, as the league records it) and the
# first-period score in the sheet's period boxes.

#: Team rates (shots, special teams, last ten) go on the sheet at face value,
#: so they wait for this many games. The goalies do not: the sheet shrinks a
#: save percentage by its shots, so a goalie can go in from the first start.
MIN_TEAM_GAMES = 5
NHL_WEB = "https://api-web.nhle.com/v1"
NHL_STATS = "https://api.nhle.com/stats/rest/en"
NHL_NICK = {
    "ANA": "Ducks", "BOS": "Bruins", "BUF": "Sabres", "CGY": "Flames", "CAR": "Hurricanes",
    "CHI": "Blackhawks", "COL": "Avalanche", "CBJ": "Blue Jackets", "DAL": "Stars", "DET": "Red Wings",
    "EDM": "Oilers", "FLA": "Panthers", "LAK": "Kings", "MIN": "Wild", "MTL": "Canadiens",
    "NSH": "Predators", "NJD": "Devils", "NYI": "Islanders", "NYR": "Rangers", "OTT": "Senators",
    "PHI": "Flyers", "PIT": "Penguins", "SJS": "Sharks", "SEA": "Kraken", "STL": "Blues",
    "TBL": "Lightning", "TOR": "Maple Leafs", "UTA": "Mammoth", "VAN": "Canucks", "VGK": "Golden Knights",
    "WSH": "Capitals", "WPG": "Jets",
}


def nhl_api(path):
    return fetch_json(NHL_WEB + path)


def nhl_name(team):
    """The nickname the sheet's NHL table canonicalises to."""
    ab = (team or {}).get("abbrev") or ""
    if ab in NHL_NICK:
        return NHL_NICK[ab]
    cn = (team or {}).get("commonName") or {}
    if isinstance(cn, dict) and cn.get("default"):
        return cn["default"]
    return ab or "?"


def nhl_schedule(date_iso):
    d = nhl_api("/schedule/%s" % date_iso)
    out = []
    for day in d.get("gameWeek") or []:
        if day.get("date") == date_iso:
            out.extend(day.get("games") or [])
    return out


def nhl_final(game):
    st = str(game.get("gameState") or "").upper()
    return st in ("OFF", "FINAL")


def nhl_season_id(games, date_iso):
    for g in games:
        if g.get("season"):
            return str(g["season"])
    y = int(date_iso[:4])
    return "%d%d" % (y, y + 1) if int(date_iso[5:7]) >= 8 else "%d%d" % (y - 1, y)


def nhl_team_summary(season_id):
    """One row per team from the stats REST summary report, keyed by team id."""
    q = urllib.parse.urlencode({"cayenneExp": "seasonId=%s and gameTypeId=2" % season_id, "limit": -1})
    d = fetch_json(NHL_STATS + "/team/summary?" + q)
    return {int(r["teamId"]): r for r in (d.get("data") or []) if r.get("teamId") is not None}


def nhl_prev_season(season_id):
    y = int(str(season_id)[:4])
    return "%d%d" % (y - 1, y)


def nhl_roster_goalie_ids(abbrev):
    d = nhl_api("/roster/%s/current" % abbrev)
    return set(int(g["id"]) for g in (d.get("goalies") or []) if g.get("id") is not None)


#: How much of last season a goalie carries into this one: half his shots.
#: The sheet shrinks a save percentage toward the league by the shots behind
#: it (stable near 1,340), so without this a goalie's first start of the year
#: -- .739 on 23 shots, 1 Oct 2026 -- went on the sheet as his line, and his
#: prior was the league's, not his own. A year-old season is evidence about
#: the man; it just is not as good as this year's will be.
GOALIE_PRIOR_SHARE = 0.5
#: A backup in net (Call Sheet 3.0's Backup box): the named starter has
#: under this share of his club's starts this season, once the club has
#: BACKUP_MIN_STARTS to share. Same figures as totals/nhl.py, measured 7
#: Oct 2026: one backup in a game, the total landed 0.18 under the close.
BACKUP_SHARE = 0.30
BACKUP_MIN_STARTS = 10


def nhl_is_backup(pick, goalies):
    """True when the likely starter is his club's backup: under BACKUP_SHARE
    of the club's starts this season, ten starts in. Last season's lines (a
    club that has not played) never qualify: the flag is about this season."""
    if not pick or pick.get("season"):
        return False
    starts = sum(int(g.get("gs") or 0) for g in goalies if not g.get("season"))
    if starts < BACKUP_MIN_STARTS:
        return False
    return int(pick.get("gs") or 0) < BACKUP_SHARE * starts


# ---- the goalie lineups: RotoWire and CBS (19 Oct 2026) ---------------------
# The slate's likely starter is a guess from the club's starts. RotoWire's
# lineup page names tonight's goalie for each club and marks him CONFIRMED
# (green) or EXPECTED (yellow); CBS's goalie depth chart lists each club's
# starter, backup and reserves with its news blurbs. On 17 Oct 2026 the user
# ticked Confirmed on 21 goalies and 6 of them did not play, so the slate now
# reads both: a goalie RotoWire names replaces the guess (his line follows), a
# confirmed start ticks the sheet's Confirmed box, an expected one is said to
# be expected, and the Backup box follows CBS's depth chart until the club has
# the ten starts the starts rule needs. RotoWire shows today and tomorrow only
# (?date=tomorrow; a date in the query is ignored), so any other day gets no
# lineups and says so. Either page may fail alone; the slate still writes.
ROTOWIRE_NHL = "https://www.rotowire.com/hockey/nhl-lineups.php"
CBS_NHL_GOALIES = "https://www.cbssports.com/fantasy/hockey/depth-chart/G/"
CBS_NHL_CODES = {"CLB": "CBJ", "MON": "MTL", "NJ": "NJD", "TB": "TBL", "WAS": "WSH", "LA": "LAK", "LV": "VGK", "SJ": "SJS"}


def _name_key(name):
    """'A. Vasilevskiy' / 'Andrei Vasilevskiy' -> ('a', 'vasilevskiy'): the first
    initial (blank when the name is one word) and the surname, accents and
    punctuation dropped, so the three sites' spellings meet."""
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    parts = [p for p in re.split(r"[^a-z]+", s) if p]
    if not parts:
        return ("", "")
    return (parts[0][0] if len(parts) > 1 else "", parts[-1])


def nhl_goalie_match(name, goalies):
    """The club-page goalie a lineup name refers to: the same surname, and the
    same first initial when two goalies share one. None when nobody matches."""
    ini, sur = _name_key(name)
    if not sur:
        return None
    found = [g for g in goalies if _name_key(g.get("name"))[1] == sur]
    if len(found) > 1 and ini:
        found = [g for g in found if _name_key(g.get("name"))[0] == ini]
    return found[0] if len(found) == 1 else None


def nhl_backup_source(pick, goalies, cb):
    """Why the Backup box is ticked: 'starts' by the starts rule (nhl_is_backup),
    'cbs' when the club has under BACKUP_MIN_STARTS and CBS's depth chart lists
    the named goalie as the backup, else None. The starts rule is the measured
    one; CBS only speaks in the weeks before it can."""
    if nhl_is_backup(pick, goalies):
        return "starts"
    if not pick or pick.get("season") or not cb:
        return None
    starts = sum(int(g.get("gs") or 0) for g in goalies if not g.get("season"))
    if starts >= BACKUP_MIN_STARTS:
        return None
    sur = _name_key(cb.get("backup"))[1]
    return "cbs" if sur and sur == _name_key(pick.get("name"))[1] else None


def _rw_date_iso(line):
    """'October 19, 2026' -> '2026-10-19', or None."""
    try:
        return dt.datetime.strptime(str(line or "").strip(), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None


def parse_rotowire_goalies(text):
    """RotoWire's NHL lineups page -> (the page's date line, {nickname: {name,
    status, opp, home}}). Each game is a `lineup is-nhl` box: two `lineup__mteam`
    names, and two `lineup__list`s whose `lineup__player-highlight` is the
    goalie, with a status row under his name whose class says confirmed or
    expected (the word beside the dot is kept when the class is something new)."""
    m = re.search(r"Starting NHL lineups for ([A-Za-z]+ \d{1,2}, \d{4})", text)
    page_date = m.group(1) if m else ""
    out = {}
    for box in text.split('<div class="lineup is-nhl">')[1:]:
        names = {}
        for side, nm in re.findall(r'lineup__mteam is-(visit|home)[^"]*">\s*([^<]+?)\s*<', box):
            names[side] = re.sub(r"\s+", " ", nm).strip()
        if len(names) != 2:
            continue
        for side in ("visit", "home"):
            lst = re.search(r'<ul class="lineup__list is-%s">(.*?)</ul>' % side, box, re.S)
            li = re.search(r'<li class="lineup__player-highlight">(.*?)</li>', lst.group(1), re.S) if lst else None
            nm = re.search(r'highlight-name">\s*<a[^>]*>([^<]+)</a>', li.group(1)) if li else None
            if not nm:
                continue
            st = re.search(r'align-center is-([a-z]+)"', li.group(1))
            word = re.search(r"</div>\s*([A-Za-z][A-Za-z ]*?)\s*</div>\s*$", li.group(1).strip())
            status = st.group(1) if st else (word.group(1).strip().lower() if word else "")
            out[names[side]] = {"name": re.sub(r"\s+", " ", nm.group(1)).strip(), "status": status,
                                "opp": names["home" if side == "visit" else "visit"], "home": side == "home"}
    return page_date, out


def parse_cbs_goalies(text):
    """CBS's goalie depth chart -> {tricode: {starter, backup, reserves, news}}:
    one table row a club (CBS's own codes mapped to the league's), the long
    name of each goalie in the Starter, Backup and Reserves cells, and the
    tooltip beside a name (an injury, or the day's blurb) under `news` by name."""
    out = {}
    cell_names = re.compile(r'CellPlayerName--long">\s*<span[^>]*>\s*<a [^>]*>([^<]+)</a>')
    tips = re.compile(r'CellPlayerName--long">\s*<span[^>]*>\s*<a [^>]*>([^<]+)</a>\s*<span class="CellPlayerName-icon[^"]*">.*?Tablebase-tooltipInner">\s*(.*?)\s*</div>', re.S)
    for row in re.findall(r'<tr class="TableBase-bodyTr">(.*?)</tr>', text, re.S):
        cells = re.findall(r'<td class="TableBase-bodyTd[^"]*">(.*?)</td>', row, re.S)
        if len(cells) < 3:
            continue
        m = re.search(r"/nhl/teams/([A-Z]+)/", cells[0])
        if not m:
            continue
        ab = CBS_NHL_CODES.get(m.group(1), m.group(1))
        news = {}
        for c in cells[1:]:
            for nm, tip in tips.findall(c):
                news[nm.strip()] = re.sub(r"\s+", " ", html.unescape(tip)).strip()
        out[ab] = {"starter": (cell_names.findall(cells[1]) or [""])[0].strip(),
                   "backup": (cell_names.findall(cells[2]) or [""])[0].strip(),
                   "reserves": [x.strip() for x in cell_names.findall(cells[3])] if len(cells) > 3 else [],
                   "news": news}
    return out


def nhl_lineups(date_iso, log):
    """Tonight's goalies from RotoWire (today's page, or tomorrow's) and the
    depth chart from CBS: {"rw": {nickname: ...}, "rw_date": the page's date
    line, "cbs": {tricode: ...}}, with whatever came back. A page that fails,
    or a RotoWire page for another day, leaves its part empty and is logged."""
    out = {"rw": {}, "rw_date": "", "cbs": {}}
    today = dt.date.today()
    try:
        want = dt.date.fromisoformat(date_iso)
    except ValueError:
        want = None
    url = None
    if want == today:
        url = ROTOWIRE_NHL
    elif want == today + dt.timedelta(days=1):
        url = ROTOWIRE_NHL + "?date=tomorrow"
    else:
        log("RotoWire lineups: the page shows today and tomorrow only, and %s is neither; the goalies are the slate's guess." % date_iso)
    if url:
        try:
            page_date, rw = parse_rotowire_goalies(fetch_text(url))
            shown = _rw_date_iso(page_date)
            if shown and shown != date_iso:
                log("RotoWire lineups: the page is for %s, not %s; not used." % (page_date, date_iso))
            elif not rw:
                log("RotoWire lineups: no goalies on the page yet (%s)." % (page_date or "no date on it"))
            else:
                out["rw"], out["rw_date"] = rw, page_date
                log("RotoWire lineups for %s: %d goalies named, %d confirmed." % (page_date or date_iso, len(rw), sum(1 for v in rw.values() if v["status"] == "confirmed")))
        except Exception as e:  # noqa: BLE001
            log("RotoWire lineups: not read (%s); the goalies are the slate's guess." % e)
    try:
        out["cbs"] = parse_cbs_goalies(fetch_text(CBS_NHL_GOALIES))
        log("CBS goalie depth chart: %d clubs." % len(out["cbs"]))
    except Exception as e:  # noqa: BLE001
        log("CBS goalie depth chart: not read (%s)." % e)
    return out


# ---- NBA starting lineups (20 Oct 2026) ---------------------------------------
# RotoWire's NBA lineups page names each club's starting five with the position,
# expected or confirmed, and under it the men who may not play with their
# status (the user, 20 Oct 2026: "show the starting lineup for that matchup
# next to the who's out section"). The slate writes it into the row and the
# matchup's card shows it beside the who-is-out list; nothing is scored on it.
# Today's page and tomorrow's only, like the hockey page; tomorrow's carries
# today's date in its subtitle before the lineups are posted, so only today's
# page is checked against its date.
ROTOWIRE_NBA = "https://www.rotowire.com/basketball/nba-lineups.php"
RW_NBA_CODES = {"PHO": "PHX", "NOR": "NOP", "BRK": "BKN", "GS": "GSW", "NY": "NYK", "SA": "SAS", "UTAH": "UTA", "WSH": "WAS"}   # RotoWire's codes where they differ from the league's


def parse_rotowire_nba(text):
    """RotoWire's NBA lineups page -> (the page's date line, {nickname: {status,
    five: [[position, name], ...], maybe: [[position, name, status], ...],
    abbr, opp, home}}). Each game is a `lineup is-nba` box (the tools boxes
    carry no club and are skipped): two `lineup__mteam` names and codes, and
    two `lineup__list`s whose first row's class says expected or confirmed,
    whose players before the MAY NOT PLAY title are the five, each with his
    position and his full name in the link's title (the link text is often
    'M. Robinson'), and whose players after it carry a status (Out, Ques,
    GTD...). A row hidden as `is-ofs` (out for the season) is left out."""
    m = re.search(r"Starting (?:[A-Z]+ )?lineups for ([A-Za-z]+ \d{1,2}, \d{4})", text)
    page_date = m.group(1) if m else ""
    out = {}
    player = re.compile(r'<li class="lineup__player([^"]*)"[^>]*>(.*?)</li>', re.S)

    def entry(inner):
        nm = re.search(r'<a title="([^"]+)"', inner)
        if not nm:
            return None
        pos = re.search(r'lineup__pos"[^>]*>\s*([^<]*?)\s*<', inner)
        inj = re.search(r'lineup__inj">\s*([^<]*?)\s*<', inner)
        return [pos.group(1).strip() if pos else "", re.sub(r"\s+", " ", html.unescape(nm.group(1))).strip(), (inj.group(1).strip() if inj else "")]

    for box in text.split('<div class="lineup is-nba')[1:]:
        names, codes = {}, {}
        for side, nm in re.findall(r'lineup__mteam is-(visit|home)[^"]*">\s*([^<]+?)\s*<', box):
            names[side] = re.sub(r"\s+", " ", html.unescape(nm)).strip()
        for side, ab in re.findall(r'lineup__team is-(visit|home)[^>]*>.*?lineup__abbr[^>]*>\s*([^<]+?)\s*<', box, re.S):
            codes[side] = ab.strip().upper()
        if len(names) != 2:
            continue
        for side in ("visit", "home"):
            lst = re.search(r'<ul class="lineup__list is-%s">(.*?)</ul>' % side, box, re.S)
            if not lst:
                continue
            st = re.search(r'lineup__status is-([a-z]+)', lst.group(1))
            head, _, tail = lst.group(1).partition("MAY NOT PLAY")
            five = [e[:2] for e in (entry(inner) for cls, inner in player.findall(head)) if e]
            maybe = [e for e in (entry(inner) for cls, inner in player.findall(tail) if "is-ofs" not in cls) if e]
            out[names[side]] = {"status": st.group(1) if st else "", "five": five, "maybe": maybe, "abbr": codes.get(side, ""),
                                "opp": names["home" if side == "visit" else "visit"], "home": side == "home"}
    return page_date, out


def nba_lineup_for(lineups, nick, ab):
    """The RotoWire entry for a club: by the nickname the scoreboard gives, else
    by the tricode (RotoWire's own codes mapped). None when the page has none."""
    rw = (lineups or {}).get("rw") or {}
    if nick in rw:
        return rw[nick]
    for v in rw.values():
        code = str(v.get("abbr") or "").upper()
        if code and RW_NBA_CODES.get(code, code) == ab:
            return v
    return None


def nba_lineups(date_iso, log):
    """Tonight's starting fives from RotoWire (today's page, or tomorrow's):
    {"rw": {nickname: ...}, "rw_date": the page's date line}. A page that
    fails, today's page showing another day, or a page with no lineups yet
    leaves it empty and is logged; the card then says there is no lineup."""
    out = {"rw": {}, "rw_date": "", "why": ""}   # why: the reason there are none, carried onto each row as a note
    today = dt.date.today()
    try:
        want = dt.date.fromisoformat(date_iso)
    except ValueError:
        want = None
    if want == today:
        url = ROTOWIRE_NBA
    elif want == today + dt.timedelta(days=1):
        url = ROTOWIRE_NBA + "?date=tomorrow"
    else:
        out["why"] = "RotoWire's page shows today and tomorrow only, and %s is neither" % date_iso
        log("RotoWire NBA lineups: %s; no starting fives on the slate." % out["why"])
        return out
    try:
        page_date, rw = parse_rotowire_nba(fetch_text(url))
        shown = _rw_date_iso(page_date)
        if want == today and shown and shown != date_iso:
            out["why"] = "RotoWire's page is for %s, not %s" % (page_date, date_iso)
            log("RotoWire NBA lineups: %s; not used." % out["why"])
        elif not rw:
            out["why"] = "no lineups on RotoWire's page yet%s" % ((" (%s)" % page_date) if want == today and page_date else "")
            log("RotoWire NBA lineups: %s." % out["why"])
        else:
            out["rw"], out["rw_date"] = rw, (page_date if want == today else date_iso)
            log("RotoWire NBA lineups for %s: %d clubs' starting fives, %d confirmed." % (out["rw_date"], len(rw), sum(1 for v in rw.values() if v["status"] == "confirmed")))
    except Exception as e:  # noqa: BLE001
        out["why"] = "RotoWire's page was not read (%s)" % e
        log("RotoWire NBA lineups: %s; no starting fives on the slate." % out["why"])
    return out


def nhl_goalie_prior(player_id, prev_season):
    """Last regular season's line for one goalie, from his player page,
    summed across clubs if he moved: (save %, shots) or None."""
    d = nhl_api("/player/%s/landing" % player_id)
    shots = saves = 0.0
    for row in d.get("seasonTotals") or []:
        if str(row.get("season")) != str(prev_season) or str(row.get("gameTypeId", 2)) != "2":
            continue
        if row.get("leagueAbbrev") not in (None, "NHL"):
            continue
        sa = row.get("shotsAgainst")
        if sa in (None, "") or int(sa) <= 0:
            continue
        sa = int(sa)
        ga = row.get("goalsAgainst")
        if ga not in (None, ""):
            sv = sa - int(ga)
        elif row.get("savePctg") not in (None, ""):
            sv = float(row["savePctg"]) * sa
        else:
            continue
        shots += sa
        saves += sv
    if shots <= 0:
        return None
    return (saves / shots, int(shots))


def nhl_blend_prior(g, prior, prev):
    """This season's line plus half of last season's, as one line. The entry
    keeps both halves so the printout can show them."""
    psv, pshots = prior
    w = int(round(pshots * GOALIE_PRIOR_SHARE))
    now_sv, now_shots = g.get("sv"), int(g.get("shots") or 0)
    g["this"] = {"sv": now_sv, "shots": now_shots}
    g["prior"] = {"sv": psv, "shots": pshots, "season": prev}
    tot = now_shots + w
    if tot <= 0:
        return g
    g["sv"] = ((now_sv or 0.0) * now_shots + psv * w) / float(tot)
    g["shots"] = tot
    return g


def nhl_club_goalies(abbrev, season_id=None):
    """This season's goalies from the club page, each blended with half of
    his last season (nhl_blend_prior). When nobody has a shot yet (a team
    that has not played), LAST season's page for the goalies still on the
    roster, with the shots halved -- the same half, by another route. Each
    entry says which."""
    out = _club_goalies(nhl_api("/club-stats/%s/now" % abbrev))
    if not season_id:
        return out
    prev = nhl_prev_season(season_id)
    if any(g["shots"] > 0 for g in out):
        for g in out:
            if g.get("id") is None:
                continue
            try:
                prior = nhl_goalie_prior(g["id"], prev)
            except Exception:  # noqa: BLE001
                prior = None
            if prior:
                nhl_blend_prior(g, prior, prev)
        return out
    try:
        roster = nhl_roster_goalie_ids(abbrev)
    except Exception:  # noqa: BLE001
        roster = set()
    last = _club_goalies(nhl_api("/club-stats/%s/%s/2" % (abbrev, prev)))
    kept = []
    for g in last:
        if roster and g["id"] not in roster:
            continue
        g = dict(g)
        g["shots"] = g["shots"] // 2
        g["season"] = prev
        kept.append(g)
    return kept or out


def _club_goalies(d):
    out = []
    for g in d.get("goalies") or []:
        name = " ".join(x for x in [(g.get("firstName") or {}).get("default") if isinstance(g.get("firstName"), dict) else g.get("firstName"),
                                    (g.get("lastName") or {}).get("default") if isinstance(g.get("lastName"), dict) else g.get("lastName")] if x)
        sv = g.get("savePercentage", g.get("savePctg"))
        out.append({"id": g.get("playerId"), "name": name or str(g.get("playerId")),
                    "sv": None if sv in (None, "") else float(sv),
                    "shots": int(g.get("shotsAgainst") or 0), "gp": int(g.get("gamesPlayed") or 0),
                    "gs": int(g.get("gamesStarted") or 0), "season": None})
    return out


def nhl_club_games(abbrev):
    d = nhl_api("/club-schedule-season/%s/now" % abbrev)
    games = [g for g in (d.get("games") or []) if str(g.get("gameType", 2)) in ("2", "3")]
    games.sort(key=lambda g: g.get("gameDate") or "")
    return games


def nhl_game_total(g):
    a = (g.get("awayTeam") or {}).get("score")
    h = (g.get("homeTeam") or {}).get("score")
    if a is None or h is None:
        return None
    return int(a) + int(h)


def nhl_last_n_avg(games, before_iso, n=10):
    fin = [g for g in games if nhl_final(g) and (g.get("gameDate") or "") < before_iso and nhl_game_total(g) is not None]
    tail = fin[-n:]
    if not tail:
        return (None, 0, fin)
    return (sum(nhl_game_total(g) for g in tail) / float(len(tail)), len(tail), fin)


def nhl_rest_days(fin_games, date_iso):
    if not fin_games:
        return None
    last = fin_games[-1].get("gameDate") or ""
    try:
        return (dt.date.fromisoformat(date_iso) - dt.date.fromisoformat(last)).days - 1
    except ValueError:
        return None


def nhl_season_rates(fin_games, abbrev):
    """The club's goals for and against per game over its finals this season,
    and how many finals: (gf, ga, n). The sheet scores them FADED (13 Oct
    2026): the market over-moves with a club's scoring rates, two seasons
    running, so the lean goes on the line with the opposite sign."""
    gf = ga = n = 0
    for g in fin_games:
        a, h = g.get("awayTeam") or {}, g.get("homeTeam") or {}
        if a.get("score") is None or h.get("score") is None:
            continue
        us, them = (h, a) if h.get("abbrev") == abbrev else (a, h)
        gf += int(us["score"])
        ga += int(them["score"])
        n += 1
    return (gf / float(n), ga / float(n), n) if n else (None, None, 0)


def nhl_league_gpg(ledger_games, date_iso, min_games=20):
    """The league's goals a game this season to date, from the ledger: the
    number a club's scoring rates are read against. None under min_games."""
    tots = [g["fa"] + g["fh"] for g in (ledger_games or [])
            if g.get("fa") is not None and g.get("fh") is not None and (g.get("date") or "") < date_iso]
    return sum(tots) / float(len(tots)) if len(tots) >= min_games else None


def nhl_ledger_tables(ledger_games, date_iso):
    """Every club's season to date from the league ledger, before a date:
    {abbrev: {gf, ga, n, l10, enc, ens}} with goals for and against per game,
    the last-ten average total and empty-netters conceded and scored per
    game. The context card ranks a club against the other 31 from this one
    table (14 Oct 2026)."""
    per = {}
    for g in sorted(ledger_games or [], key=lambda g: (g.get("date") or "", g.get("id") or 0)):
        if g.get("fa") is None or g.get("fh") is None or (g.get("date") or "") >= date_iso:
            continue
        tot = g["fa"] + g["fh"]
        for ab, us, them, enc, ens in ((g.get("home"), g["fh"], g["fa"], g.get("ena"), g.get("enh")),
                                        (g.get("away"), g["fa"], g["fh"], g.get("enh"), g.get("ena"))):
            if not ab:
                continue
            d = per.setdefault(ab, {"gf": 0, "ga": 0, "n": 0, "tots": [], "enc": 0, "ens": 0, "en_n": 0})
            d["gf"] += us
            d["ga"] += them
            d["n"] += 1
            d["tots"].append(tot)
            if enc is not None and ens is not None:
                d["enc"] += enc
                d["ens"] += ens
                d["en_n"] += 1
    out = {}
    for ab, d in per.items():
        n = d["n"]
        out[ab] = {"gf": d["gf"] / float(n), "ga": d["ga"] / float(n), "n": n,
                   "l10": sum(d["tots"][-10:]) / float(len(d["tots"][-10:])),
                   "enc": (d["enc"] / float(d["en_n"])) if d["en_n"] else None,
                   "ens": (d["ens"] / float(d["en_n"])) if d["en_n"] else None, "en_n": d["en_n"]}
    return out


def nhl_goalie_summary(season_id):
    """Every goalie's season line from the stats REST goalie report, keyed by
    player id: {name, team, sv, shots, gs}. One call for the league; the
    context card ranks the named starter among the goalies with CTX_GOALIE_SHOTS."""
    q = urllib.parse.urlencode({"cayenneExp": "seasonId=%s and gameTypeId=2" % season_id, "limit": -1})
    d = fetch_json(NHL_STATS + "/goalie/summary?" + q)
    out = {}
    for r in d.get("data") or []:
        pid = r.get("playerId")
        if pid is None or r.get("savePct") in (None, "") or not r.get("shotsAgainst"):
            continue
        try:
            out[int(pid)] = {"name": r.get("goalieFullName") or r.get("lastName") or str(pid), "team": r.get("teamAbbrevs") or "",
                             "sv": float(r["savePct"]), "shots": int(r["shotsAgainst"]), "gs": int(r.get("gamesStarted") or 0)}
        except (TypeError, ValueError):
            continue
    return out


# ---- the context card (14 Oct 2026, at the user's word: "little bits of info like
# Bruins have the 4th worst defense in the league") -------------------------
# Each line is a club's rank against the other 31 on a number the slate
# already holds, with a TAG that says what the sheet did with the fact:
# scored (at its weight), faded (the market over-moves with it), shown (it
# measured null or the wrong way against the close) or a label. The tag is
# the point: "4th worst defence" is what the public bets and the book
# shades to, and the card says so next to it. Lines appear when a club sits
# in the top or bottom CTX_NOTABLE of the league; the named goalie always.
CTX_NOTABLE = 8
CTX_MIN_CLUBS = 16
CTX_GOALIE_SHOTS = 100
CTX_TAGS = {
    "rates": ("faded", "scored, faded: the market over-moves with scoring reputations, so the lean goes on the line at −0.25 a goal, tagged"),
    "goalie": ("scored", "scored: the goalie line at weight 1.6, shrunk by his shots"),
    "goalie_backup": ("scored", "the backup rule: a tagged −0.15 on the line, −0.25 if his line reads cold; the line itself is not scored"),
    "form": ("scored", "scored: the last ten at weight 0.6"),
    "en": ("scored", "scored, tagged: both clubs' net empty-netters at +0.40 a goal"),
    "xg": ("shown", "shown, not scored: expected goals measured null against the close"),
    "special": ("shown", "shown, not scored: special teams measured the wrong way against the close"),
    "shots": ("shown", "shown, not scored: shot rates measured the wrong way against the close"),
    "rest": ("label", "a label: the goalie line carries a back to back"),
}


def ordinal(k):
    k = int(k)
    suf = "th" if 10 <= k % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
    return "%d%s" % (k, suf)


def ctx_rank(value, values, high_first=True):
    """(rank, n) of a value among values, 1 = the highest (or lowest)."""
    vals = [v for v in values if v is not None]
    if value is None or not vals:
        return None, 0
    ahead = sum(1 for v in vals if ((v > value) if high_first else (v < value)))
    return ahead + 1, len(vals)


def ctx_phrase(rank, n, hi_word, lo_word):
    """'4th most' from the top, '4th fewest' from the bottom."""
    if rank <= n / 2.0:
        return "%s %s" % (ordinal(rank), hi_word)
    return "%s %s" % (ordinal(n - rank + 1), lo_word)


def ctx_notable(rank, n):
    return n >= CTX_MIN_CLUBS and (rank <= CTX_NOTABLE or rank > n - CTX_NOTABLE)


def ctx_line(kind, side, text):
    s, tag = CTX_TAGS[kind]
    return {"side": side, "k": kind, "s": s, "t": text, "tag": tag}


def nhl_context(sides, summary, xg, tables, gsum):
    """The context lines for one game. `sides` is a list of two dicts with
    nick, ab, side, row (the team summary row), pick (the goalie, with id),
    backup (bool) and rest; `summary` every club's summary row, `xg` the
    MoneyPuck table, `tables` nhl_ledger_tables, `gsum` nhl_goalie_summary."""
    out = []
    rows = list((summary or {}).values())
    xrates = (xg[0] if xg else None) or {}
    xall = [r for r in xrates.values() if r.get("gp", 0) >= MIN_TEAM_GAMES]
    tall = [t for t in (tables or {}).values() if t["n"] >= MIN_TEAM_GAMES]
    goalies = [g for g in (gsum or {}).values() if g["shots"] >= CTX_GOALIE_SHOTS]
    for s in sides:
        nick, side = s["nick"], s["side"]
        t = (tables or {}).get(s["ab"])
        if t and t["n"] >= MIN_TEAM_GAMES:
            r, n = ctx_rank(t["gf"], [x["gf"] for x in tall])
            if r and ctx_notable(r, n):
                out.append(ctx_line("rates", side, "%s score %.2f a game, %s in the league (%d games)." % (nick, t["gf"], ctx_phrase(r, n, "most", "fewest"), t["n"])))
            r, n = ctx_rank(t["ga"], [x["ga"] for x in tall])
            if r and ctx_notable(r, n):
                out.append(ctx_line("rates", side, "%s allow %.2f a game, %s in the league (%d games)." % (nick, t["ga"], ctx_phrase(r, n, "most", "fewest"), t["n"])))
            r, n = ctx_rank(t["l10"], [x["l10"] for x in tall])
            if r and ctx_notable(r, n):
                out.append(ctx_line("form", side, "%s games have averaged %.1f goals over the last ten, %s in the league." % (nick, t["l10"], ctx_phrase(r, n, "highest", "lowest"))))
            if t["enc"] is not None and t["en_n"] >= EN_MIN_GAMES:
                eall = [x for x in tall if x["enc"] is not None and x["en_n"] >= EN_MIN_GAMES]
                r, n = ctx_rank(t["enc"], [x["enc"] for x in eall])
                if r and ctx_notable(r, n) and r <= n / 2.0:
                    out.append(ctx_line("en", side, "%s concede %.2f empty-netters a game, %s in the league: they trail late." % (nick, t["enc"], ctx_phrase(r, n, "most", "fewest"))))
                r, n = ctx_rank(t["ens"], [x["ens"] for x in eall])
                if r and ctx_notable(r, n) and r <= n / 2.0:
                    out.append(ctx_line("en", side, "%s score %.2f empty-netters a game, %s in the league: they lead late." % (nick, t["ens"], ctx_phrase(r, n, "most", "fewest"))))
        row = s.get("row")
        if row and int(row.get("gamesPlayed") or 0) >= MIN_TEAM_GAMES:
            full = [x for x in rows if int(x.get("gamesPlayed") or 0) >= MIN_TEAM_GAMES]
            for key, kind, verb, hi, lo, scale in (("shotsForPerGame", "shots", "take %.1f shots a game", "most", "fewest", 1.0),
                                                   ("powerPlayPct", "special", "power play at %.1f%%", "best", "worst", 100.0),
                                                   ("penaltyKillPct", "special", "kill at %.1f%%", "best", "worst", 100.0)):
                try:
                    v = float(row[key]) if row.get(key) is not None else None
                    vals = [float(x[key]) for x in full if x.get(key) is not None]
                except (TypeError, ValueError):
                    continue
                r, n = ctx_rank(v, vals)
                if r and ctx_notable(r, n):
                    out.append(ctx_line(kind, side, ("%s " + verb + ", %s in the league.") % (nick, v * scale, ctx_phrase(r, n, hi, lo))))
        xr = xrates.get(s["ab"])
        if xr and xr.get("gp", 0) >= MIN_TEAM_GAMES:
            r, n = ctx_rank(xr["xgf"], [x["xgf"] for x in xall])
            if r and ctx_notable(r, n):
                out.append(ctx_line("xg", side, "%s create %.2f expected goals a game, %s in the league." % (nick, xr["xgf"], ctx_phrase(r, n, "most", "fewest"))))
            r, n = ctx_rank(xr["xga"], [x["xga"] for x in xall])
            if r and ctx_notable(r, n):
                out.append(ctx_line("xg", side, "%s give up %.2f expected goals a game, %s in the league." % (nick, xr["xga"], ctx_phrase(r, n, "most", "fewest"))))
        pick = s.get("pick")
        g = (gsum or {}).get((pick or {}).get("id")) if pick else None
        if g and g["shots"] >= CTX_GOALIE_SHOTS and goalies:
            r, n = ctx_rank(g["sv"], [x["sv"] for x in goalies])
            out.append(ctx_line("goalie_backup" if s.get("backup") else "goalie", side,
                                "%s .%03d on %d shots, %s of %d goalies with %d+ shots." % (g["name"], round(g["sv"] * 1000), g["shots"], ordinal(r), n, CTX_GOALIE_SHOTS)))
        if s.get("rest") == "0":
            out.append(ctx_line("rest", side, "%s on a back to back." % nick))
    return out


def nhl_en_rates(ledger_games, abbrev, date_iso):
    """The club's empty-net goals conceded and scored per game to date, from
    the league ledger, and the games behind them: (conceded, scored, n). The
    sheet reads both clubs' net (conceded minus scored) as a tagged lean on
    the total (13 Oct 2026): a club that trails late pulls the goalie."""
    conceded = scored = n = 0
    for g in ledger_games or []:
        if g.get("ena") is None or g.get("enh") is None or (g.get("date") or "") >= date_iso:
            continue
        if g.get("home") == abbrev:
            conceded += g["ena"]
            scored += g["enh"]
        elif g.get("away") == abbrev:
            conceded += g["enh"]
            scored += g["ena"]
        else:
            continue
        n += 1
    return (conceded / float(n), scored / float(n), n) if n else (None, None, 0)


def nhl_last_starter(game_id, abbrev):
    """Who started the team's last game, from its boxscore."""
    box = nhl_api("/gamecenter/%s/boxscore" % game_id)
    pbg = box.get("playerByGameStats") or {}
    side = "awayTeam" if ((box.get("awayTeam") or {}).get("abbrev") == abbrev) else "homeTeam"
    for g in (pbg.get(side) or {}).get("goalies") or []:
        if g.get("starter"):
            return g.get("playerId")
    return None


_BOX_CACHE = {}


def nhl_boxscore(game_id):
    """One box score per game per run; the two clubs in it share the call."""
    if game_id not in _BOX_CACHE:
        _BOX_CACHE[game_id] = nhl_api("/gamecenter/%s/boxscore" % game_id)
    return _BOX_CACHE[game_id]


_LANDING_CACHE = {}


def nhl_landing(game_id):
    if game_id not in _LANDING_CACHE:
        _LANDING_CACHE[game_id] = nhl_api("/gamecenter/%s/landing" % game_id)
    return _LANDING_CACHE[game_id]


def nhl_recent_form(fin_games, abbrev, n=5):
    """The club's last n finals, oldest first: score, shots for and against,
    who started in net, how the game ended. Shown on the sheet, not scored:
    three games of scores is noise dressed as a trend, and this exists to
    catch what the season line hides (a goalie who has stopped starting, a
    team suddenly giving up 40 shots a night). Added 5 Oct 2026."""
    out = []
    for g in fin_games[-n:]:
        is_home = (g.get("homeTeam") or {}).get("abbrev") == abbrev
        us, them = ("homeTeam", "awayTeam") if is_home else ("awayTeam", "homeTeam")
        try:
            box = nhl_boxscore(g.get("id")) or {}
        except Exception:  # noqa: BLE001
            box = {}
        goalie = ""
        for x in ((box.get("playerByGameStats") or {}).get(us) or {}).get("goalies") or []:
            if x.get("starter"):
                nm = x.get("name")
                goalie = (nm.get("default") if isinstance(nm, dict) else nm) or ""
        end = str((g.get("gameOutcome") or {}).get("lastPeriodType") or "REG")
        # the first period, from the landing page's linescore: the first-five
        # of hockey, asked for on 5 Oct ("just like the MLB setup")
        p1f = p1a = None
        try:
            pa, ph = p1_from_landing(nhl_landing(g.get("id")) or {})
            if pa is not None and ph is not None:
                p1f, p1a = (ph, pa) if is_home else (pa, ph)
        except Exception:  # noqa: BLE001
            pass
        out.append({"date": g.get("gameDate"), "opp": nhl_name(g.get(them) or {}), "home": is_home,
                    "gf": (g.get(us) or {}).get("score"), "ga": (g.get(them) or {}).get("score"),
                    "sf": (box.get(us) or {}).get("sog"), "sa": (box.get(them) or {}).get("sog"),
                    "p1f": p1f, "p1a": p1a, "goalie": goalie, "end": end})
    return out


def nhl_form_line(form):
    bits = []
    for g in form:
        res = "W" if (g["gf"] is not None and g["ga"] is not None and g["gf"] > g["ga"]) else ("OTL" if g["end"] != "REG" else "L")
        b = "%s %s%s %s-%s" % (res, "v " if g["home"] else "@ ", g["opp"], g["gf"], g["ga"])
        if g["sf"] is not None:
            b += " (%s-%s)" % (g["sf"], g["sa"])
        if g.get("p1f") is not None:
            b += " P1 %s-%s" % (g["p1f"], g["p1a"])
        if g["goalie"]:
            b += " " + g["goalie"]
        bits.append(b)
    return ", ".join(bits) or "none yet"


def nhl_likely_starter(goalies, rest_days, last_starter_id):
    """The slate's guess at tonight's goalie: on a back to back, the one who
    did NOT start yesterday; otherwise the one with the most starts. Never
    confirmed -- the sheet says so and the user confirms."""
    if not goalies:
        return None, "no goalies on the club page"
    pool = list(goalies)
    why = "most starts this season"
    if rest_days is not None and rest_days <= 0 and last_starter_id is not None and len(pool) > 1:
        rested = [g for g in pool if g["id"] != last_starter_id]
        if rested:
            pool = rested
            why = "back to back: the goalie who did not start yesterday"
    pool.sort(key=lambda g: (-g["gs"], -g["gp"], -g["shots"]))
    if pool[0]["gs"] == 0 and pool[0]["gp"] == 0:
        why = "no starts logged yet this season; a guess"
    return pool[0], why


def p1_from_landing(landing):
    """First-period goals (away, home) from a game's landing page linescore."""
    ls = ((landing or {}).get("summary") or {}).get("linescore") or {}
    for p in ls.get("byPeriod") or []:
        num = (p.get("periodDescriptor") or {}).get("number", p.get("period"))
        if num == 1 and p.get("away") is not None and p.get("home") is not None:
            return int(p["away"]), int(p["home"])
    goals = ((landing or {}).get("summary") or {}).get("scoring") or []
    for per in goals:
        if (per.get("periodDescriptor") or {}).get("number") == 1:
            a = h = 0
            for g in per.get("goals") or []:
                if g.get("teamAbbrev") and (landing.get("awayTeam") or {}).get("abbrev") == (g.get("teamAbbrev") or {}).get("default", g.get("teamAbbrev")):
                    a += 1
                else:
                    h += 1
            return a, h
    return None, None


def build_nhl_game(g, date_iso, season_id, summary, log, ledger=None, xg=None, goalie_summary=None, tables=None, lineups=None, sim=None, odds_by=None):
    away_t, home_t = g.get("awayTeam") or {}, g.get("homeTeam") or {}
    away, home = nhl_name(away_t), nhl_name(home_t)
    aab, hab = away_t.get("abbrev") or "", home_t.get("abbrev") or ""
    gid = g.get("id")
    start = str(g.get("startTimeUTC") or "")
    state = str(g.get("gameState") or "")
    inputs = {k: "" for k in ("agsv", "hgsv", "agsh", "hgsh", "asf", "hsf", "app", "hpp", "apk", "hpk",
                              "al10", "hl10", "h2h", "h2hn", "arest", "hrest", "nhlform", "nhlctx", "ap1l10", "hp1l10",
                              "axgf", "axga", "hxgf", "hxga", "xglg", "ngoalies", "agname", "hgname",
                              "agf", "aga", "hgf", "hga", "lgg", "angp", "hngp", "aenc", "aens", "henc", "hens")}
    inputs["agbk"] = inputs["hgbk"] = False   # the sheet's Backup in net boxes; True when the named starter is one
    inputs["agconf"] = inputs["hgconf"] = False   # the sheet's Confirmed boxes; True when RotoWire marks the start confirmed
    lineups = lineups or {}
    notes, starters, form = [], {"away": "", "home": ""}, {"away": [], "home": []}
    ctx_sides = []   # what the context card needs from each side (nhl_context)
    out = {"sport": "NHL", "gdate": date_iso, "away": away, "home": home, "gameId": gid, "first_puck_utc": start,
           "venue": ((g.get("venue") or {}).get("default") if isinstance(g.get("venue"), dict) else g.get("venue")) or "",
           "status": state, "starters": starters, "goalies": {"away": [], "home": []}, "inputs": inputs, "notes": notes}
    log("%s @ %s  (%s, %s UTC, %s)" % (away, home, out["venue"] or "venue ?", start[11:16] if len(start) >= 16 else "?", state or "scheduled"))

    for side, t, ab in (("away", away_t, aab), ("home", home_t, hab)):
        p = "a" if side == "away" else "h"
        nick = away if side == "away" else home
        # team rates from the summary report
        row = summary.get(int(t.get("id") or -1)) if summary else None
        cs = {"nick": nick, "ab": ab, "side": side, "row": row, "pick": None, "backup": False, "rest": None}
        ctx_sides.append(cs)
        if row:
            try:
                gp = int(row.get("gamesPlayed") or 0)
                # A one-game season is not a sample. Shots per game, the power
                # play and the kill go on the sheet at face value, so they wait
                # for MIN_TEAM_GAMES; the goalies are shrunk by the sheet and
                # can go in from the first shot.
                if gp >= MIN_TEAM_GAMES:
                    if row.get("shotsForPerGame") is not None:
                        inputs[p + "sf"] = fmt(float(row["shotsForPerGame"]), 1)
                    if row.get("powerPlayPct") is not None:
                        inputs[p + "pp"] = fmt(float(row["powerPlayPct"]) * 100.0, 1)
                    if row.get("penaltyKillPct") is not None:
                        inputs[p + "pk"] = fmt(float(row["penaltyKillPct"]) * 100.0, 1)
                    log("  %s shots for %s/g, PP %s%%, PK %s%% (%d games)" % (side, inputs[p + "sf"] or "?", inputs[p + "pp"] or "?", inputs[p + "pk"] or "?", gp))
                else:
                    notes.append("%s has %d game%s this season: shots, power play and kill left blank until %d." % (nick, gp, "" if gp == 1 else "s", MIN_TEAM_GAMES))
                    log("  %s shots %s/g, PP %s%%, PK %s%% on %d game%s: left blank until %d" % (side, row.get("shotsForPerGame", "?"), row.get("powerPlayPct", "?"), row.get("penaltyKillPct", "?"), gp, "" if gp == 1 else "s", MIN_TEAM_GAMES))
            except (TypeError, ValueError) as e:
                notes.append("Could not read %s team rates: %s" % (nick, e))
        else:
            notes.append("%s has no row on the season summary yet (first games of the year)." % nick)
        # expected goals, from MoneyPuck, once the club has MIN_TEAM_GAMES
        if xg:
            xr = xg[0].get(ab)
            if xr and xr["gp"] >= MIN_TEAM_GAMES:
                inputs[p + "xgf"], inputs[p + "xga"] = fmt(xr["xgf"], 2), fmt(xr["xga"], 2)
                if xg[1] is not None:
                    inputs["xglg"] = fmt(xg[1], 2)
                log("  %s expected goals %s for / %s against per game (%d games)" % (side, inputs[p + "xgf"], inputs[p + "xga"], xr["gp"]))
            elif xr:
                notes.append("%s has %d game%s in the MoneyPuck table: expected goals left blank until %d." % (nick, xr["gp"], "" if xr["gp"] == 1 else "s", MIN_TEAM_GAMES))
            else:
                notes.append("%s is not in the MoneyPuck table under %s." % (nick, ab))
        # recent games, rest, head to head
        fin = []
        try:
            games = nhl_club_games(ab)
            avg, n, fin = nhl_last_n_avg(games, date_iso, 10)
            if avg is not None and n >= MIN_TEAM_GAMES:
                inputs[p + "l10"] = fmt(avg, 1)
            if n < MIN_TEAM_GAMES:
                notes.append("%s has %d final%s this season: the last-ten box is left blank until %d." % (nick, n, "" if n == 1 else "s", MIN_TEAM_GAMES))
            elif n < 10:
                notes.append("%s last-ten average is over %d games only." % (nick, n))
            rest = nhl_rest_days(fin, date_iso)
            if rest is not None:
                inputs[p + "rest"] = str(max(0, rest))
                cs["rest"] = inputs[p + "rest"]
            log("  %s last-10 avg total: %s (%d games); rest %s day(s)" % (side, inputs[p + "l10"] or "?", n, inputs[p + "rest"] or "?"))
            # season scoring rates, faded on the sheet (13 Oct 2026): goals for and
            # against per game over the club's finals, with the games behind them
            gfp, gap_, ng = nhl_season_rates(fin, ab)
            inputs[p + "ngp"] = str(ng)
            if gfp is not None and ng >= MIN_TEAM_GAMES:
                inputs[p + "gf"], inputs[p + "ga"] = fmt(gfp, 2), fmt(gap_, 2)
                log("  %s scoring rates: %s for, %s against per game (%d games)" % (side, inputs[p + "gf"], inputs[p + "ga"], ng))
            else:
                notes.append("%s has %d final%s this season: the scoring rates are left blank until %d." % (nick, ng, "" if ng == 1 else "s", MIN_TEAM_GAMES))
            # the league box stays blank: the sheet's fixed 6.17 measured stronger than the season's running mean
            form[side] = nhl_recent_form(fin, ab, 5)
            log("  %s last five: %s" % (side, nhl_form_line(form[side])))
            # the first-period last ten, from the league ledger
            if ledger is not None:
                avg1, k1 = team_p1_last10(ledger, ab, date_iso)
                if avg1 is not None and k1 >= MIN_TEAM_GAMES:
                    inputs[p + "p1l10"] = fmt(avg1, 2)
                    log("  %s first-period last ten: %s over %d game%s" % (side, inputs[p + "p1l10"], k1, "" if k1 == 1 else "s"))
                else:
                    notes.append("%s has %d final%s in the league ledger: the first-period last ten is left blank until %d." % (nick, k1, "" if k1 == 1 else "s", MIN_TEAM_GAMES))
                # empty-net habits, tagged on the sheet (13 Oct 2026): conceded and scored per game, ten games in
                enc, ens, ken = nhl_en_rates(ledger, ab, date_iso)
                if enc is not None and ken >= EN_MIN_GAMES:
                    inputs[p + "enc"], inputs[p + "ens"] = fmt(enc, 2), fmt(ens, 2)
                    log("  %s empty-netters: %s conceded, %s scored per game (%d games)" % (side, inputs[p + "enc"], inputs[p + "ens"], ken))
                else:
                    notes.append("%s has %d final%s in the league ledger: the empty-net habits are left blank until %d." % (nick, ken, "" if ken == 1 else "s", EN_MIN_GAMES))
            elif side == "away":
                notes.append("No league ledger in this folder: run the NHL ledger first and the first-period last ten fills.")
            if side == "away":
                opp = hab
                h2h = [x for x in fin if (x.get("awayTeam") or {}).get("abbrev") == opp or (x.get("homeTeam") or {}).get("abbrev") == opp]
                if h2h:
                    inputs["h2h"] = fmt(sum(nhl_game_total(x) for x in h2h) / float(len(h2h)), 1)
                    inputs["h2hn"] = str(len(h2h))
                log("  head-to-head: %s over %s meeting%s" % (inputs["h2h"] or "none yet", inputs["h2hn"] or "0", "" if inputs["h2hn"] == "1" else "s"))
        except Exception as e:  # noqa: BLE001
            notes.append("Could not fetch %s recent games: %s" % (nick, e))
        # goalies
        try:
            goalies = nhl_club_goalies(ab, season_id)
            out["goalies"][side] = [{"name": x["name"], "sv": x["sv"], "shots": x["shots"], "gs": x["gs"], "season": x.get("season"),
                                     "this": x.get("this"), "prior": x.get("prior")} for x in goalies]
            # the sheet's goalie picker (11 Oct 2026): every goalie on the club with
            # the line the sheet would score, so the right starter is a click, not
            # a retype. 42 of the first 150 goalie boxes on the card carried the
            # other goalie's line. Compact keys: n name, sv, sh shots, gs starts,
            # cs the club's starts this season (the backup rule's denominator),
            # ls true when the line is last season's (a club that has not played).
            club_starts = sum(int(x.get("gs") or 0) for x in goalies if not x.get("season"))
            picker = [{"n": x["name"], "sv": (round(x["sv"], 3) if x["sv"] is not None else None), "sh": int(x["shots"] or 0),
                       "gs": int(x.get("gs") or 0), "cs": club_starts, "ls": bool(x.get("season"))} for x in goalies]
            ngo = json.loads(inputs["ngoalies"]) if inputs.get("ngoalies") else {}
            ngo[side] = picker
            inputs["ngoalies"] = json.dumps(ngo, separators=(",", ":"))
            if goalies and goalies[0].get("season"):
                notes.append("%s has not played yet: the goalie lines are LAST season's (%s), shots halved." % (nick, goalies[0]["season"]))
            elif any(x.get("prior") for x in goalies):
                notes.append("%s goalie lines blend this season with half of last season's shots, so an early-season number is the man's own prior, not the league's." % nick)
            last_id = None
            if fin and inputs[p + "rest"] == "0":
                try:
                    last_id = nhl_last_starter(fin[-1].get("id"), ab)
                except Exception as e:  # noqa: BLE001
                    log("  %s: could not read yesterday's starter (%s)" % (side, e))
            pick, why = nhl_likely_starter(goalies, int(inputs[p + "rest"]) if inputs[p + "rest"] != "" else None, last_id)
            # the lineups (19 Oct 2026): the goalie RotoWire names replaces the guess,
            # with his status; CBS's depth chart speaks on the backup and carries the news
            rw = (lineups.get("rw") or {}).get(nick)
            rw_status = ""
            if rw:
                named = nhl_goalie_match(rw["name"], goalies)
                if named is not None:
                    pick, why, rw_status = named, "RotoWire: %s" % rw["status"], rw["status"]
                else:
                    notes.append("RotoWire names %s in net for the %s (%s), who is not on the club's goalie page; the slate's guess stands. Pick him by hand if he is a call-up." % (rw["name"], nick, rw["status"] or "no status"))
            cb = (lineups.get("cbs") or {}).get(ab)
            if pick:
                cs["pick"] = pick
                starters[side] = pick["name"]
                inputs[p + "gname"] = pick["name"]   # whose line is on the card; the grade run checks it against who played
                if pick["sv"] is not None and pick["shots"] > 0:
                    inputs[p + "gsv"] = "%.3f" % pick["sv"]
                    inputs[p + "gsh"] = str(pick["shots"])
                else:
                    notes.append("%s's likely starter %s has no shots this season; save percentage left blank." % (nick, pick["name"]))
                if rw_status == "confirmed":
                    inputs[p + "gconf"] = True
                    notes.append("%s starter: %s, CONFIRMED on RotoWire. The Confirmed box is ticked." % (nick, pick["name"]))
                elif rw_status:
                    notes.append("%s likely starter: %s, %s on RotoWire, not yet confirmed: tick the box when it turns green." % (nick, pick["name"], rw_status.upper()))
                else:
                    notes.append("%s likely starter: %s (%s). NOT confirmed: check RotoWire or CBS and tick the box." % (nick, pick["name"], why))
                club_starts = sum(int(x.get("gs") or 0) for x in goalies if not x.get("season"))
                bsrc = nhl_backup_source(pick, goalies, cb)
                if bsrc:
                    inputs[p + "gbk"] = True
                    cs["backup"] = True
                    if bsrc == "cbs":
                        notes.append("%s: %s is the BACKUP on CBS's depth chart (the club has %d start%s, under the %d the starts rule needs). The Backup box is ticked." % (nick, pick["name"], club_starts, "" if club_starts == 1 else "s", BACKUP_MIN_STARTS))
                        log("  %s: %s is the backup on CBS's depth chart (%d club starts) -> Backup in net ticked" % (side, pick["name"], club_starts))
                    else:
                        notes.append("%s: %s is the BACKUP (%d of the club's %d starts). The Backup box is ticked%s" % (nick, pick["name"], int(pick.get("gs") or 0), club_starts, "." if rw_status else "; untick it if RotoWire or CBS names the starter."))
                        log("  %s: %s is the backup (%d of %d starts) -> Backup in net ticked" % (side, pick["name"], int(pick.get("gs") or 0), club_starts))
                elif cb and _name_key(cb.get("backup"))[1] and _name_key(cb.get("backup"))[1] == _name_key(pick["name"])[1]:
                    notes.append("CBS's depth chart lists %s as the %s backup; by starts he is not (%d of the club's %d), so the Backup box is left alone." % (pick["name"], nick, int(pick.get("gs") or 0), club_starts))
                if cb:
                    blurb = next((v for k, v in (cb.get("news") or {}).items() if _name_key(k)[1] == _name_key(pick["name"])[1]), None)
                    if blurb:
                        notes.append("CBS on %s: %s" % (pick["name"], blurb))
                    for nm in cb.get("reserves") or []:
                        tip = (cb.get("news") or {}).get(nm)
                        if tip and nhl_goalie_match(nm, goalies) is not None:
                            notes.append("%s: %s is on CBS's reserve list (%s)." % (nick, nm, tip))
                others = ", ".join("%s %s/%d" % (x["name"], "%.3f" % x["sv"] if x["sv"] is not None else "?", x["shots"]) for x in goalies if x is not pick)
                halves = ""
                if pick.get("prior"):
                    t, pr = pick["this"], pick["prior"]
                    halves = " (this season %s on %d; last season %.3f on %d, at half)" % ("%.3f" % t["sv"] if t["sv"] is not None else "?", t["shots"], pr["sv"], pr["shots"])
                log("  %s goalie: %s  SV %s on %s shots%s  [%s]%s" % (side, pick["name"], inputs[p + "gsv"] or "?", inputs[p + "gsh"] or "?", halves, why, ("; others: " + others) if others else ""))
            else:
                notes.append("%s: %s." % (nick, why))
        except Exception as e:  # noqa: BLE001
            notes.append("Could not fetch %s goalies: %s" % (nick, e))
    # the form panel: both sides' last five, as one JSON input so the sheet
    # carries it through the form, the draft and the row like any other box
    if form["away"] or form["home"]:
        inputs["nhlform"] = json.dumps(form, separators=(",", ":"))
    out["form"] = form
    # the context card: each club's rank in the league on the numbers above, with the
    # tag that says what the sheet did with each (nhl_context); one JSON input
    try:
        ctx = nhl_context(ctx_sides, summary, xg, tables, goalie_summary)
    except Exception as e:  # noqa: BLE001
        ctx = []
        notes.append("Could not build the context lines: %s" % e)
    if ctx:
        inputs["nhlctx"] = json.dumps(ctx, separators=(",", ":"))
        for c in ctx:
            log("  context: %s  [%s]" % (c["t"], c["s"]))
    out["context"] = ctx
    # the simulation (29 Oct 2026): the game played NHL_SIM_RUNS times with the named goalies, tonight's referees when the
    # league has posted them, and the day's odds run for the market view; the page lets it decide the totals
    if sim:
        refs = []
        try:
            gi = (nhl_right_rail(gid) or {}).get("gameInfo") or {}
            refs = _names(gi.get("referees"))
        except Exception as e:  # noqa: BLE001
            log("  sim: the officials are not up yet (%s)" % e)
        picks = {s["side"]: ((s.get("pick") or {}).get("id")) for s in ctx_sides}
        try:
            block = nhl_sim_block(sim, aab, hab, away, home, date_iso, picks, refs, (odds_by or {}).get((away, home)), log)
        except Exception as e:  # noqa: BLE001
            block = None
            notes.append("The simulation failed for this game: %s" % e)
        if block:
            inputs["nhlsim"] = json.dumps(block, separators=(",", ":"))
            out["sim"] = {"total": nhlsim.hist_mean(block["own"]["total"]), "p1": nhlsim.hist_mean(block["own"]["p"][0]), "anchor": block["anchor"]}
    for n in notes:
        log("  note: " + n)
    return out


def grade_nhl_game(g, log):
    away, home = nhl_name(g.get("awayTeam")), nhl_name(g.get("homeTeam"))
    if not nhl_final(g):
        log("%s @ %s: %s, not final; skipped" % (away, home, g.get("gameState") or "not started"))
        return None
    fa, fh = (g.get("awayTeam") or {}).get("score"), (g.get("homeTeam") or {}).get("score")
    fin = {"fa": str(int(fa)), "fh": str(int(fh))}
    notes = []
    try:
        p1a, p1h = p1_from_landing(nhl_api("/gamecenter/%s/landing" % g.get("id")))
        if p1a is not None:
            fin["f5a"], fin["f5h"] = str(p1a), str(p1h)
        else:
            notes.append("No first-period linescore on the feed; type the period score by hand.")
    except Exception as e:  # noqa: BLE001
        notes.append("Could not fetch the period score: %s" % e)
    how = ((g.get("gameOutcome") or {}).get("lastPeriodType") or "").upper()
    # who actually started in net, from the box score: the sheet compares it
    # with the goalie whose line was on the card and keeps the record of
    # rows where they differed (11 Oct 2026: 42 of the first 150 boxes did)
    starters = {}
    try:
        det = nhl_detail({}, nhl_boxscore(g.get("id")), {})
        if det.get("ga_name"):
            starters["away"] = det["ga_name"]
        if det.get("gh_name"):
            starters["home"] = det["gh_name"]
    except Exception as e:  # noqa: BLE001
        notes.append("Could not read the starters from the box score: %s" % e)
    log("%s @ %s: final %s-%s%s, after one %s-%s%s" % (away, home, fin["fa"], fin["fh"], " (%s)" % how if how in ("OT", "SO") else "", fin.get("f5a", "?"), fin.get("f5h", "?"),
                                                      ("; in net %s / %s" % (starters.get("away", "?"), starters.get("home", "?"))) if starters else ""))
    out = {"sport": "NHL", "gdate": "", "away": away, "home": home, "gameId": g.get("id"), "finals": fin, "notes": notes}
    if starters:
        out["starters"] = starters
    return out


# ---- the league ledger -------------------------------------------------------
# Every regular-season final in the league, with period scores, shots,
# empty-net goals and how the game ended, in one growing file per season.
# The sheet learns from the user's eight rows a night; the league plays
# thirty-two teams a night. From the ledger the hockey book's a-priori
# constants are MEASURED (nhl_measure) and each club's first-period last ten
# is filled on the slate (team_p1_last10). Added 5 Oct 2026.
LEDGER_FORMAT = "callsheet3.nhl-ledger"
# the engine's figures as of 7 Oct 2026, measured on the 2024-25 and 2025-26 ledgers
A_PRIORI = {"goals_per_game": 6.17, "ot_rate": 0.23, "empty_net_rate": 0.357, "p1_share": 0.314,
            "p1_per_game": 0.314 * (6.17 - 0.39 - 0.23), "shots_per_team": 28.1, "save_pct": 0.898}


def ledger_path(out_dir, season_id):
    return os.path.join(out_dir, "nhl-ledger-%s.json" % season_id)


def season_start_iso(season_id):
    return "%s-09-20" % str(season_id)[:4]


def load_ledger(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    if d.get("format") != LEDGER_FORMAT or not isinstance(d.get("games"), list):
        return None
    return d


def periods_from_landing(landing):
    """Per-period scores {1: (away, home), 2: ..., 3: ..., "OT": ...}, shots
    (away, home), empty-net goals (away, home) and how it ended."""
    summ = (landing or {}).get("summary") or {}
    ls = summ.get("linescore") or {}
    per = {}
    for pdesc in ls.get("byPeriod") or []:
        d = pdesc.get("periodDescriptor") or {}
        num, typ = d.get("number", pdesc.get("period")), str(d.get("periodType") or "")
        if pdesc.get("away") is None or pdesc.get("home") is None:
            continue
        key = "SO" if typ == "SO" else ("OT" if (typ == "OT" or (num is not None and num > 3)) else num)
        a, h = int(pdesc["away"]), int(pdesc["home"])
        if key in per and key in ("OT",):
            per[key] = (per[key][0] + a, per[key][1] + h)
        else:
            per[key] = (a, h)
    away_ab = ((landing or {}).get("awayTeam") or {}).get("abbrev")
    scoring = summ.get("scoring") or []
    # A finished season's page has no linescore (checked against a saved
    # 2024-25 page, 7 Oct 2026): the periods come from the goal list instead,
    # one entry per period with each goal's team. A period with no goals is
    # still listed, so three regulation periods always resolve.
    if 1 not in per and scoring:
        for sc in scoring:
            d = sc.get("periodDescriptor") or {}
            num, typ = d.get("number"), str(d.get("periodType") or "")
            key = "SO" if typ == "SO" else ("OT" if (typ == "OT" or (num is not None and num > 3)) else num)
            if key is None:
                continue
            a = h = 0
            for g in sc.get("goals") or []:
                ab = g.get("teamAbbrev")
                ab = ab.get("default") if isinstance(ab, dict) else ab
                if ab == away_ab:
                    a += 1
                else:
                    h += 1
            if key == "OT" and key in per:
                per[key] = (per[key][0] + a, per[key][1] + h)
            else:
                per[key] = (a, h)
        for k in (1, 2, 3):
            per.setdefault(k, (0, 0))
    sa = sh = None
    sbp = summ.get("shotsByPeriod") or []
    if sbp:
        sa = sum(int(x.get("away") or 0) for x in sbp)
        sh = sum(int(x.get("home") or 0) for x in sbp)
    else:
        # the finished-season page keeps the game's shots on the two teams
        ta, th = (landing or {}).get("awayTeam") or {}, (landing or {}).get("homeTeam") or {}
        if ta.get("sog") is not None and th.get("sog") is not None:
            sa, sh = int(ta["sog"]), int(th["sog"])
    ena = enh = 0
    for sc in scoring:
        for g in sc.get("goals") or []:
            if str(g.get("goalModifier") or "").lower().startswith("empty"):
                ab = g.get("teamAbbrev")
                ab = ab.get("default") if isinstance(ab, dict) else ab
                if ab == away_ab:
                    ena += 1
                else:
                    enh += 1
    end = str(((landing or {}).get("gameOutcome") or {}).get("lastPeriodType") or "")
    if not end:
        # the page's own last period descriptor: REG, OT or SO
        pt = str(((landing or {}).get("periodDescriptor") or {}).get("periodType") or "")
        end = pt if pt in ("REG", "OT", "SO") else ("SO" if "SO" in per else ("OT" if "OT" in per else "REG"))
    return per, (sa, sh), (ena, enh), end


def ledger_entry(g, landing, day_date=None):
    per, shots, en, end = periods_from_landing(landing)
    at, ht = g.get("awayTeam") or {}, g.get("homeTeam") or {}
    fa, fh = at.get("score"), ht.get("score")
    if (fa is None or fh is None) and landing:
        fa = ((landing.get("awayTeam") or {}).get("score"))
        fh = ((landing.get("homeTeam") or {}).get("score"))
    # the schedule page keeps the date on the day, not the game (checked
    # against a saved page, 6 Oct 2026); startTimeUTC is the last resort
    date = g.get("gameDate") or day_date or str(g.get("startTimeUTC") or "")[:10] or None
    e = {"id": g.get("id"), "date": date, "away": at.get("abbrev"), "home": ht.get("abbrev"),
         "fa": None if fa is None else int(fa), "fh": None if fh is None else int(fh), "end": end,
         "sa": shots[0], "sh": shots[1], "ena": en[0], "enh": en[1]}
    for k, name in ((1, "p1"), (2, "p2"), (3, "p3"), ("OT", "ot")):
        if k in per:
            e[name + "a"], e[name + "h"] = per[k]
    return e


def nhl_ledger_scan(start_iso, end_iso, have_ids, log):
    """Every regular-season final from start to end, one schedule week per
    call and one landing page per new game."""
    out = []
    d = dt.date.fromisoformat(start_iso)
    end = dt.date.fromisoformat(end_iso)
    while d <= end:
        try:
            sched = nhl_api("/schedule/%s" % d.isoformat())
        except Exception as e:  # noqa: BLE001
            log("  week of %s: could not fetch the schedule (%s)" % (d.isoformat(), e))
            d += dt.timedelta(days=7)
            continue
        week_new = 0
        for day in sched.get("gameWeek") or []:
            if (day.get("date") or "") > end_iso:
                continue
            for g in day.get("games") or []:
                if str(g.get("gameType", 2)) != "2" or not nhl_final(g) or g.get("id") in have_ids:
                    continue
                try:
                    landing = nhl_landing(g.get("id"))
                except Exception as e:  # noqa: BLE001
                    log("  game %s: no landing page (%s); scores only" % (g.get("id"), e))
                    landing = {}
                out.append(ledger_entry(g, landing, day.get("date")))
                have_ids.add(g.get("id"))
                week_new += 1
        if week_new:
            log("  week of %s: %d final%s added (%d so far)" % (d.isoformat(), week_new, "" if week_new == 1 else "s", len(out)))
        d += dt.timedelta(days=7)
    return out


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return (sum(xs) / float(len(xs))) if xs else None


def _sd(xs):
    xs = [x for x in xs if x is not None]
    if len(xs) < 2:
        return None
    m = sum(xs) / float(len(xs))
    return (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5


def nhl_measure(games):
    """The hockey book's constants, measured on the ledger. Each figure is
    the thing the engine assumes, computed the way the engine means it."""
    fin = [g for g in games if g.get("fa") is not None and g.get("fh") is not None]
    n = len(fin)
    m = {"games": n}
    if not n:
        return m
    totals = [g["fa"] + g["fh"] for g in fin]
    m["goals_per_game"] = _mean(totals)
    m["total_sd"] = _sd(totals)
    m["ot_rate"] = sum(1 for g in fin if g.get("end") in ("OT", "SO")) / float(n)
    m["so_rate"] = sum(1 for g in fin if g.get("end") == "SO") / float(n)
    en = [g for g in fin if g.get("ena") is not None]
    if en:
        m["empty_net_rate"] = sum(1 for g in en if (g["ena"] or 0) + (g["enh"] or 0) > 0) / float(len(en))
        m["empty_net_goals_per_game"] = _mean([(g["ena"] or 0) + (g["enh"] or 0) for g in en])
    withp = [g for g in fin if g.get("p1a") is not None and g.get("p3a") is not None]
    if withp:
        p1 = [g["p1a"] + g["p1h"] for g in withp]
        reg = [g["p1a"] + g["p1h"] + g["p2a"] + g["p2h"] + g["p3a"] + g["p3h"] for g in withp]
        regnoen = [r - ((g.get("ena") or 0) + (g.get("enh") or 0)) for r, g in zip(reg, withp)]
        m["p1_per_game"] = _mean(p1)
        m["p1_share"] = (sum(p1) / float(sum(regnoen))) if sum(regnoen) > 0 else None
        m["p1_dist"] = {"0": sum(1 for x in p1 if x == 0) / float(len(p1)), "1": sum(1 for x in p1 if x == 1) / float(len(p1)),
                        "2+": sum(1 for x in p1 if x >= 2) / float(len(p1))}
        lam = m["p1_per_game"]
        m["p1_poisson_2plus"] = 1.0 - math.exp(-lam) * (1.0 + lam)
        m["regulation_goals_per_game"] = _mean(reg)
        m["p2_per_game"] = _mean([g["p2a"] + g["p2h"] for g in withp])
        m["p3_per_game"] = _mean([g["p3a"] + g["p3h"] for g in withp])
    shots = [g for g in fin if g.get("sa") is not None and g.get("sh") is not None and (g["sa"] + g["sh"]) > 0]
    if shots:
        m["shots_per_team"] = _mean([g["sa"] for g in shots] + [g["sh"] for g in shots])
        goals_on_goalie = sum(g["fa"] + g["fh"] - ((g.get("ena") or 0) + (g.get("enh") or 0)) - (1 if g.get("end") == "SO" else 0) for g in shots)
        tot_shots = sum(g["sa"] + g["sh"] for g in shots)
        m["save_pct"] = 1.0 - goals_on_goalie / float(tot_shots) if tot_shots else None
    return m


def ledger_report(m, log):
    n = m.get("games", 0)
    log("League ledger: %d regular-season final%s." % (n, "" if n == 1 else "s"))
    if not n:
        return
    rows = [("goals per game", "goals_per_game", "%.2f"), ("overtime or shootout", "ot_rate", "%.3f"),
            ("game with an empty-net goal", "empty_net_rate", "%.3f"), ("first-period share of regulation goals", "p1_share", "%.3f"),
            ("first-period goals per game", "p1_per_game", "%.2f"), ("shots per team per game", "shots_per_team", "%.1f"),
            ("league save percentage", "save_pct", "%.3f")]
    log("  %-40s %10s %10s" % ("", "engine", "measured"))
    for label, key, f in rows:
        if m.get(key) is None:
            continue
        log("  %-40s %10s %10s" % (label, f % A_PRIORI[key], f % m[key]))
    if m.get("total_sd") is not None:
        log("  %-40s %10s %10s" % ("spread of the total (raw, not residual)", "~2.55+", "%.2f" % m["total_sd"]))
    if m.get("p1_dist"):
        d = m["p1_dist"]
        log("  first period 0 / 1 / 2+ goals: %.1f%% / %.1f%% / %.1f%%  (Poisson at the measured mean says 2+ in %.1f%%)"
            % (d["0"] * 100, d["1"] * 100, d["2+"] * 100, m["p1_poisson_2plus"] * 100))
    if n < 100:
        log("  Under 100 games: read these as noise until the sample is there; the engine's constants change by hand, with a note.")


def team_p1_last10(games, abbrev, before_iso, n=10):
    """A club's last n first-period totals (for plus against) before a date,
    from the ledger: (average, count)."""
    mine = [g for g in games if (g.get("away") == abbrev or g.get("home") == abbrev) and (g.get("date") or "") < before_iso
            and g.get("p1a") is not None and g.get("p1h") is not None]
    mine.sort(key=lambda g: g.get("date") or "")
    tail = mine[-n:]
    if not tail:
        return None, 0
    return sum(g["p1a"] + g["p1h"] for g in tail) / float(len(tail)), len(tail)


def _frac(sv):
    """'28/31' -> (28, 31); anything else -> (None, None)."""
    try:
        a, b = str(sv).split("/")
        return int(a), int(b)
    except (ValueError, AttributeError):
        return None, None


def nhl_detail(entry, box, landing):
    """The second pass over a ledger game, for the backtest of the inputs the
    first pass could not test: who started in net and his line that night
    (from the box score), power-play goals and penalties by side (from the
    game page). Fills the entry in place and returns it."""
    pbg = (box or {}).get("playerByGameStats") or {}
    for side, key in (("awayTeam", "a"), ("homeTeam", "h")):
        starter = None
        for g in (pbg.get(side) or {}).get("goalies") or []:
            if g.get("starter"):
                starter = g
                break
        if starter is None:
            # no starter flag: the goalie with the most time on ice
            gs = [g for g in (pbg.get(side) or {}).get("goalies") or [] if g.get("toi")]
            if gs:
                starter = max(gs, key=lambda g: int(str(g.get("toi", "0:0")).split(":")[0]))
        if starter is not None:
            saves, shots = _frac(starter.get("saveShotsAgainst"))
            nm = starter.get("name")
            entry["g" + key + "_id"] = starter.get("playerId")
            entry["g" + key + "_name"] = (nm.get("default") if isinstance(nm, dict) else nm) or ""
            entry["g" + key + "_sa"] = shots
            entry["g" + key + "_sv"] = saves
            entry["g" + key + "_ga"] = int(starter.get("goalsAgainst") or 0) if starter.get("goalsAgainst") not in (None, "") else (shots - saves if shots is not None else None)
    summ = (landing or {}).get("summary") or {}
    away_ab = ((landing or {}).get("awayTeam") or {}).get("abbrev") or entry.get("away")
    ppa = pph = 0
    for sc in summ.get("scoring") or []:
        for g in sc.get("goals") or []:
            if str(g.get("strength") or "").lower() == "pp":
                ab = g.get("teamAbbrev")
                ab = ab.get("default") if isinstance(ab, dict) else ab
                if ab == away_ab:
                    ppa += 1
                else:
                    pph += 1
    pena = penh = 0
    for per in summ.get("penalties") or []:
        for pn in per.get("penalties") or []:
            if str(pn.get("type") or "").upper() not in ("MIN", "MAJ"):
                continue
            ab = pn.get("teamAbbrev")
            ab = ab.get("default") if isinstance(ab, dict) else ab
            if ab == away_ab:
                pena += 1
            else:
                penh += 1
    entry["ppga"], entry["ppgh"] = ppa, pph       # power-play goals FOR each side
    entry["pena"], entry["penh"] = pena, penh     # minors and majors committed by each side
    entry["detail"] = True
    return entry


def nhl_right_rail(game_id):
    """The game page's side panel: officials, head coaches, scratches."""
    return nhl_api("/gamecenter/%s/right-rail" % game_id)


def _names(xs):
    out = []
    for x in xs or []:
        # the side panel writes an official as {"fullName": {"default": "Garrett Rank"}, "sweaterNumber": 7}
        nm = (x.get("fullName", x.get("default")) if isinstance(x, dict) else x)
        if isinstance(nm, dict):
            nm = nm.get("default")
        if nm:
            out.append(str(nm))
    return out


def nhl_refs(entry, rail, landing=None):
    """The third pass over a ledger game: the two referees and the two
    linesmen, and how many skaters each side scratched, from the game
    page's side panel (falling back to the game page itself). Fills the
    entry in place; `rail` is set either way so the game is not refetched."""
    gi = ((rail or {}).get("gameInfo") or {}) or (((landing or {}).get("summary") or {}).get("gameInfo") or {})
    refs = _names(gi.get("referees"))
    lines = _names(gi.get("linesmen"))
    if refs:
        entry["refs"] = refs
    if lines:
        entry["linesmen"] = lines
    for side, key in (("awayTeam", "a"), ("homeTeam", "h")):
        sc = (gi.get(side) or {}).get("scratches")
        if isinstance(sc, list):
            entry["scr" + key] = len(sc)
    entry["rail"] = True
    return entry


def nhl_ledger_refs(led, path, log):
    """Fetch the side panel for every ledger game without it, for the
    referees and scratches. One call a game; a season is about 20 minutes.
    Written every 100 games so a stopped run keeps what it fetched."""
    # a game fetched without its referees (the first run of 7 Oct 2026 read
    # the names at the wrong depth) is fetched again; one with them is kept
    todo = [g for g in led["games"] if not g.get("refs") and g.get("id") is not None]
    log("Officials pass: %d game%s to fetch (one call each)..." % (len(todo), "" if len(todo) == 1 else "s"))
    done = found = 0
    for g in todo:
        try:
            rail = nhl_right_rail(g["id"])
        except Exception as e:  # noqa: BLE001
            log("  game %s: no side panel (%s)" % (g["id"], e))
            rail = {}
        nhl_refs(g, rail)
        done += 1
        if g.get("refs"):
            found += 1
        if done == 1 and not g.get("refs"):
            log("  the first game came back without referees; the panel's keys were: %s" % ", ".join(sorted((rail or {}).keys())) or "none")
        if done % 100 == 0 or done == len(todo):
            led["generated"] = now_utc()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(led, f, indent=1)
            log("  %d of %d fetched, %d with referees; written" % (done, len(todo), found))
    return done


def nhl_ledger_detail(led, path, log):
    """Fetch the box score and game page for every ledger game without its
    detail, writing the file every 100 games so a stopped run keeps what it
    fetched. Two calls a game; a season is about 40 minutes."""
    todo = [g for g in led["games"] if not g.get("detail") and g.get("id") is not None]
    log("Detail pass: %d game%s to fetch (box score and game page each)..." % (len(todo), "" if len(todo) == 1 else "s"))
    done = 0
    for g in todo:
        try:
            box = nhl_boxscore(g["id"])
        except Exception as e:  # noqa: BLE001
            log("  game %s: no box score (%s)" % (g["id"], e))
            box = {}
        try:
            landing = nhl_landing(g["id"])
        except Exception as e:  # noqa: BLE001
            log("  game %s: no game page (%s)" % (g["id"], e))
            landing = {}
        nhl_detail(g, box, landing)
        done += 1
        if done % 100 == 0 or done == len(todo):
            led["generated"] = now_utc()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(led, f, indent=1)
            log("  %d of %d detailed; written" % (done, len(todo)))
        # the two caches would hold a whole season's pages; keep them small
        if len(_BOX_CACHE) > 50:
            _BOX_CACHE.clear()
        if len(_LANDING_CACHE) > 50:
            _LANDING_CACHE.clear()
    return done


def make_nhl_ledger(date_iso, out_dir, log, season=None, detail=False, refs=False):
    """This season's ledger up to date_iso, or -- with a season id such as
    20252026 -- a PAST season in full, for the backtest. A past season's
    file is complete once written and never rescanned."""
    past = season is not None and str(season) != nhl_season_id([], date_iso)
    season = str(season) if season else nhl_season_id([], date_iso)
    if past:
        date_iso = "%s-05-05" % str(season)[4:]   # the regular season is long over by May
    path = ledger_path(out_dir, season)
    led = load_ledger(path) or {"format": LEDGER_FORMAT, "version": 1, "season": season, "games": [], "through": None}
    # a game that came through without its periods (the first two season
    # pulls, before the finished-season page was read right) is fetched again
    have = set(g.get("id") for g in led["games"] if g.get("p1a") is not None)
    redo = len(led["games"]) - len(have)
    if redo:
        log("%d game%s in the ledger lack period scores and will be fetched again." % (redo, "" if redo == 1 else "s"))
    if led.get("through") and not redo:
        start = (dt.date.fromisoformat(led["through"]) - dt.timedelta(days=7)).isoformat()
    else:
        start = season_start_iso(season)
    log("Scanning the league from %s to %s (%d game%s already in the ledger); a line prints per week with games..." % (start, date_iso, len(have), "" if len(have) == 1 else "s"))
    new = nhl_ledger_scan(start, date_iso, have, log)
    byid = {g.get("id"): g for g in led["games"]}
    for e in new:
        byid[e.get("id")] = e
    led["games"] = sorted(byid.values(), key=lambda g: ((g.get("date") or ""), g.get("id") or 0))
    led["through"] = date_iso
    led["generated"] = now_utc()
    led["measure"] = nhl_measure(led["games"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(led, f, indent=1)
    log("Added %d final%s. Wrote %s." % (len(new), "" if len(new) == 1 else "s", path))
    ledger_report(led["measure"], log)
    if detail:
        n = nhl_ledger_detail(led, path, log)
        log("Detail pass done: %d game%s fetched; %d of %d in the ledger carry starters and special teams." % (n, "" if n == 1 else "s", sum(1 for g in led["games"] if g.get("detail")), len(led["games"])))
    if refs:
        n = nhl_ledger_refs(led, path, log)
        log("Officials pass done: %d game%s fetched; %d of %d in the ledger name their referees." % (n, "" if n == 1 else "s", sum(1 for g in led["games"] if g.get("refs")), len(led["games"])))
    return path


# ---- the NBA ledger ----------------------------------------------------------
# Every regular-season final of a season from the league's public feeds, with
# quarter scores, the two teams' box lines (for pace), and every player who
# dressed with his minutes, plus who sat and why. The basketball book is
# built the hockey way (15 Oct 2026, at the user's word on 8 Oct: "I want
# everything you mentioned"): the ledger first, the backtest against the
# KillerSports closes second, the engine third with only what the backtest
# supports. The feeds cannot be reached from the build container, so the
# shapes below are the feed's documented ones, checked offline (--selftest)
# and proven on the user's own machine on the first run.
#
#   python slate.py nba-ledger --season 2024-25     (a past season in full)
#   python slate.py nba-ledger                      (this season, up to today)
#
# Games are listed from stats.nba.com's league game log (one call a season,
# two rows a game) or, for the current season when that fails, the CDN's
# schedule file. Each game's detail comes from the CDN's live-data box score
# (one call a game); when a game's box score is not on the CDN the stats site's
# traditional box score and summary are read instead (two calls). The file is
# written every NBA_LEDGER_FLUSH games so a run can be stopped and resumed.
NBA_LEDGER_FORMAT = "callsheet3.nba-ledger"
NBA_LEDGER_FLUSH = 100
NBA_CDN = "https://cdn.nba.com/static/json"
NBA_STATS = "https://stats.nba.com/stats"
NBA_STATS_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip",
    "Referer": "https://www.nba.com/", "Origin": "https://www.nba.com", "Host": "stats.nba.com", "Connection": "keep-alive",
    "x-nba-stats-origin": "stats", "x-nba-stats-token": "true",
}
NBA_STATS_TIMEOUT = 60   # the stats site answers a season's log slowly or not at all; one try, then the CDN
NBA_CDN_TIMEOUT = 20
NBA_PACE_FT = 0.44   # free-throw possessions: the standard estimate, FGA - OREB + TOV + 0.44 FTA
# Regular-season game ids are sequential: 002 + the season's two digits + 00001
# upward, 1,230 a season (30 clubs, 82 games). When the stats site will not
# answer, the ledger walks the ids on the CDN directly and stops after
# NBA_ID_GAP misses past NBA_ID_FLOOR; a postponed game leaves a hole, a
# rescheduled one takes a later id.
NBA_ID_FLOOR = 1230
NBA_ID_GAP = 15
NBA_ID_LIMIT = 1320
# A player's line in a ledger game, as a list (the file is 2 MB a season and
# keys would double it). The first six are the 15 Oct 2026 entry (id, name,
# starter, minutes, points, plus-minus); the rest were added 19 Oct 2026 for
# the player props: rebounds, assists, threes made, field-goal and free-throw
# attempts, turnovers, steals, blocks, field goals and free throws made, the
# position ESPN lists. An older entry is six long; nba_player_dict reads
# either and the ledger run refills the short ones from the summaries.
NBA_PLAYER_KEYS = ("id", "n", "st", "min", "pts", "pm", "reb", "ast", "tpm", "fga", "fta", "tov", "stl", "blk", "fgm", "ftm", "pos", "tpa")   # the three-point tries last (7 Nov 2026); a line from before is 17 long and reads them as None


def nba_player_line(pid, name, starter, mins, pts, pm, reb=0, ast=0, tpm=0, fga=0, fta=0, tov=0, stl=0, blk=0, fgm=0, ftm=0, pos="", tpa=None):
    return [pid, name, int(starter or 0), round(float(mins or 0), 1), int(pts or 0), int(pm or 0),
            int(reb or 0), int(ast or 0), int(tpm or 0), int(fga or 0), int(fta or 0), int(tov or 0), int(stl or 0), int(blk or 0), int(fgm or 0), int(ftm or 0), str(pos or ""),
            (int(float(tpa)) if tpa is not None and str(tpa) != "" else None)]


def nba_player_dict(entry):
    """A ledger player entry as a dict; a six-long entry (before 19 Oct 2026)
    reads with `full` False and the box stats None."""
    d = dict(zip(NBA_PLAYER_KEYS, entry))
    d["full"] = len(entry) >= 16
    for k in NBA_PLAYER_KEYS[6:]:
        d.setdefault(k, None)
    d["id"] = str(d.get("id") or "")
    return d


def nba_season_id(date_iso):
    """'2024-25' for any date in that season: October to June."""
    d = dt.date.fromisoformat(date_iso)
    y = d.year if d.month >= 8 else d.year - 1
    return "%d-%02d" % (y, (y + 1) % 100)


def nba_norm_season(season):
    """'2024-25', '2024', '202425' or '20242025' -> '2024-25'."""
    s = str(season).strip()
    if re.fullmatch(r"\d{4}-\d{2}", s):
        return s
    if re.fullmatch(r"\d{4}", s):
        return "%s-%02d" % (s, (int(s) + 1) % 100)
    if re.fullmatch(r"\d{8}", s) or re.fullmatch(r"\d{6}", s):
        return "%s-%s" % (s[:4], s[-2:])
    raise ValueError("a season looks like 2024-25")


def nba_ledger_path(out_dir, season):
    return os.path.join(out_dir, "nba-ledger-%s.json" % season.replace("-", ""))


# ---- a ledger that is not in the run's folder (12 Nov 2026) ----
# A run reads its ledgers from the folder it is started in. The user keeps a folder a version of the files ("The Super
# Model v139") and starts the next version from a new one, and last season's ledger stayed behind each time: from 29 Oct to
# 8 Nov and again on 11 Nov every projection rested on this season's games alone, and the one line that said so scrolled
# past in the window (9 Nov, the same folder forty minutes apart: 0 games of 2025-26 read, then 1,235 once the file was
# in it). A ledger that is not in the run's folder is now looked for in the folders around it and in the usual places
# under the home folder (OneDrive, Documents, Desktop, Downloads), nearest first and bounded, and the fullest copy that
# reads as that season's ledger is copied in, so the folder is whole from then on. Only names are listed, and nothing but
# a file called nba-ledger-SEASON*.json is opened. A file that IS in the folder is read as before, whatever it holds.
# The selftest turns the look off and names its own folders.
LEDGER_FIND = {"on": True, "dirs": 4000, "secs": 12.0, "read": 8, "roots": None}   # folders listed at most, seconds spent, copies opened; roots None = ledger_find_roots
LEDGER_FIND_SKIP = ("appdata", "application data", "node_modules", "__pycache__", "windows", "program files", "program files (x86)", "programdata",
                    "site-packages", "library", "system volume information")
LEDGER_FIND_LIKELY = ("super model", "supermodel", "call sheet", "callsheet", "slate", "ledger", "totals", "betting", "bets", "nba")   # a folder so named, and what is in it, is opened first at its level
_LEDGER_SCANS = {}   # one look a run a folder
_LEDGER_FROM = {}    # (folder, season) -> the folder a ledger was brought from


def ledger_find_roots(out_dir):
    """Where a ledger that is not in the run's folder is looked for, nearest
    first: (folder, how many levels below it are opened). The run's folder and
    the folders in it; where slate.py sits; the folders beside each, one level
    further out and their folders; then OneDrive, Documents, Desktop and
    Downloads under the home folder, three levels down."""
    out = []

    def add(p, depth):
        if not p:
            return
        p = os.path.abspath(p)
        if not os.path.isdir(p):
            return
        for i, (q, d) in enumerate(out):
            if os.path.normcase(p) == os.path.normcase(q):
                out[i] = (q, max(d, depth))   # named twice: once, at the deeper of the two
                return
        out.append((p, depth))
    here = os.path.abspath(out_dir)
    add(here, 1)
    add(HERE, 1)
    for base in (here, HERE):
        parent = os.path.dirname(base)
        add(parent, 2)
        add(os.path.dirname(parent), 2)
    home = os.path.expanduser("~")
    for k in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        add(os.environ.get(k), 3)
    try:
        names = sorted(os.listdir(home))
    except OSError:
        names = []
    for n in names:
        if n.lower().startswith("onedrive"):
            add(os.path.join(home, n), 3)
    for n in ("Documents", "Desktop", "Downloads"):
        add(os.path.join(home, n), 3)
    return out


def ledger_scan(out_dir):
    """Every file named nba-ledger-*.json in the folders around a run's
    folder, nearest first: {"files": [...], "dirs": folders listed, "cut":
    whether a limit stopped it}. One look a run; names only, nothing opened.
    A folder that cannot be listed is passed over; hidden and system folders
    are not opened."""
    key = os.path.normcase(os.path.abspath(out_dir))
    if key in _LEDGER_SCANS:
        return _LEDGER_SCANS[key]
    roots = LEDGER_FIND["roots"] if LEDGER_FIND["roots"] is not None else ledger_find_roots(out_dir)
    files, got, seen, n_dirs, cut, t0 = [], set(), {}, 0, False, time.time()
    for root, depth in roots:
        level = [(os.path.abspath(root), False)]
        for left in range(depth, -1, -1):   # left: the levels that may still be opened below this one
            nxt = []
            for folder, likely in level:
                k = os.path.normcase(folder)
                if seen.get(k, -1) >= left:
                    continue
                if n_dirs >= LEDGER_FIND["dirs"] or time.time() - t0 > LEDGER_FIND["secs"]:
                    cut = True
                    break
                seen[k] = left
                n_dirs += 1
                try:
                    with os.scandir(folder) as it:
                        entries = sorted(it, key=lambda e: e.name.lower())
                except OSError:
                    continue
                for e in entries:
                    low = e.name.lower()
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if left > 0 and not low.startswith((".", "$", "~")) and low not in LEDGER_FIND_SKIP:
                                nxt.append((e.path, likely or any(w in low for w in LEDGER_FIND_LIKELY)))
                        elif low.startswith("nba-ledger-") and low.endswith(".json") and os.path.normcase(e.path) not in got:
                            got.add(os.path.normcase(e.path))
                            files.append(e.path)
                    except OSError:
                        continue
            if cut:
                break
            level = sorted(nxt, key=lambda x: not x[1])   # the likely folders first, the rest in the order they were met: a big home folder does not hide the model's own
        if cut:
            break
    res = {"files": files, "dirs": n_dirs, "cut": cut}
    _LEDGER_SCANS[key] = res
    return res


def ledger_best_copy(season, files, log=None):
    """Of the files a look found, the fullest that reads as that season's
    ledger: (ledger, path), or (None, None). A name that starts
    nba-ledger-SEASON counts (a second download's "(1)", a copy's " - Copy");
    a file that is not JSON, not a ledger, empty, or another season's inside
    is passed over. The nearest LEDGER_FIND["read"] are opened; of two as
    full, the nearer."""
    want = "nba-ledger-%s" % season.replace("-", "")
    best = (None, None)
    for path in [f for f in files if os.path.basename(f).lower().startswith(want)][:LEDGER_FIND["read"]]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError) as e:
            if log:
                log("  %s could not be read (%s); passed over." % (path, str(e)[:80]))
            continue
        if not isinstance(d, dict) or d.get("format") != NBA_LEDGER_FORMAT or not isinstance(d.get("games"), list) or not d["games"]:
            continue
        if d.get("season") and nba_norm_season(d["season"]) != season:
            continue
        if best[0] is None or len(d["games"]) > len(best[0]["games"]):
            best = (d, path)
    return best


def nba_ledger_for(out_dir, season, log):
    """A season's ledger for a run: the file in the run's folder, read as
    load_nba_ledger reads it; when no such file is there, the fullest copy
    found around the folder, copied in (12 Nov 2026). None when there is
    none. A look that fails never stops a run."""
    path = nba_ledger_path(out_dir, season)
    if os.path.exists(path):
        return load_nba_ledger(path)
    if not LEDGER_FIND["on"]:
        return None
    name, here = os.path.basename(path), os.path.abspath(out_dir)
    log("%s is not in this folder (%s). Looking for it in the folders around this one and under your home folder." % (name, here))
    try:
        scan = ledger_scan(out_dir)
        led, src = ledger_best_copy(season, scan["files"], log)
    except Exception as e:  # noqa: BLE001
        log("  The look failed (%s); the run goes on without that ledger." % e)
        return None
    if led is None:
        log("  No copy found: %d folder%s looked in%s." % (scan["dirs"], "" if scan["dirs"] == 1 else "s", ", and the look was cut short at its limit" if scan["cut"] else ""))
        return None
    src_dir = os.path.dirname(os.path.abspath(src))
    part = path + ".part"
    try:
        shutil.copyfile(src, part)
        os.replace(part, path)
        log("  Found in %s: %d games%s. Copied into this folder; it is read from here from now on." % (
            src_dir, len(led["games"]), "" if os.path.basename(src).lower() == name.lower() else " (the file there is named %s)" % os.path.basename(src)))
    except OSError as e:
        try:
            if os.path.exists(part):
                os.remove(part)
        except OSError:
            pass
        log("  Found in %s: %d games. It could not be copied into this folder (%s), so this run reads it where it is." % (src_dir, len(led["games"]), e))
    _LEDGER_FROM[(os.path.normcase(here), season)] = src_dir
    return led


def ledger_shout(log, out_dir, season, what):
    """The last word of a run made without last season's ledger: a block just
    above the line that names the file written, where the window stops."""
    name = os.path.basename(nba_ledger_path(out_dir, season))
    for s in ("",
              "  " + "*" * 78,
              "  LAST SEASON'S LEDGER WAS NOT READ: %s" % name,
              "  " + what,
              "  It is not in this folder, the folders around it, or OneDrive, Documents,",
              "  Desktop and Downloads. Either copy it into",
              "      %s" % os.path.abspath(out_dir),
              "  or build it here: Run NBA ledger.bat and type %s (free, about ten minutes)." % season,
              "  Then run this again.",
              "  " + "*" * 78,
              ""):
        log(s)


def nba_stats_json(path, params, tries=1):
    url = NBA_STATS + path + "?" + urllib.parse.urlencode(params)
    return fetch_json(url, tries=tries, headers=NBA_STATS_HEADERS, timeout=NBA_STATS_TIMEOUT)


def nba_box_url(gid):
    return NBA_CDN + "/liveData/boxscore/boxscore_%s.json" % gid


def nba_box_date(game):
    """The game's US date from the CDN box score: gameEt carries the Eastern
    clock; failing that, the UTC time less five hours."""
    et = str(game.get("gameEt") or "")
    if re.match(r"\d{4}-\d{2}-\d{2}", et):
        return et[:10]
    utc = str(game.get("gameTimeUTC") or "")
    m = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})", utc)
    if m:
        d = dt.datetime(int(m.group(1)[:4]), int(m.group(1)[5:7]), int(m.group(1)[8:10]), int(m.group(2)), int(m.group(3))) - dt.timedelta(hours=5)
        return d.date().isoformat()
    return None


# ESPN's open site API: no headers, no key, every season back to the 2000s,
# the regular season marked on each event. The league's own CDN keeps box
# scores for the running season only (the 2024-25 walk found none, 15 Oct
# 2026) and the stats site will not answer a script, so a PAST season is
# read here: the scoreboard a week at a time for the games, the summary
# page per game for quarters, the box lines, every player's minutes and
# who sat, the crew.
ESPN_NBA = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
ESPN_TRICODE = {"GS": "GSW", "NY": "NYK", "NO": "NOP", "SA": "SAS", "UTAH": "UTA", "WSH": "WAS", "PHX": "PHX", "BKN": "BKN"}


def espn_tricode(ab):
    ab = str(ab or "").upper()
    return ESPN_TRICODE.get(ab, ab)


def nba_us_date(iso):
    """A US date from an ESPN or NBA UTC stamp: five hours back, so a late
    West Coast tip stays on its own night (the date KillerSports uses)."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", str(iso or ""))
    if not m:
        return None
    d = dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))) - dt.timedelta(hours=5)
    return d.date().isoformat()


def nba_games_from_espn(season, through_iso=None, log=None, since_iso=None):
    """Every regular-season final of a season from ESPN's scoreboard, a day
    a call: {id, date, away, home, an, hn, fa, fh} with ESPN's event id, NBA
    tricodes and the nicknames KillerSports uses. `since_iso` starts the walk
    there (the daily run picks up from the ledger's last date)."""
    y = int(season[:4])
    start, end = dt.date(y, 10, 1), dt.date(y + 1, 6, 30)
    if through_iso:
        end = min(end, dt.date.fromisoformat(through_iso))
    if since_iso:
        try:
            start = max(start, dt.date.fromisoformat(since_iso))
        except ValueError:
            pass
    out, d, failed = {}, start, []
    # one day a call: ESPN answers 400 to a date range (seen 15 Oct 2026)
    while d <= end:
        e = d
        try:
            doc = fetch_json(ESPN_NBA + "/scoreboard?dates=%s&limit=100" % d.strftime("%Y%m%d"), cache=False)
        except Exception as ex:  # noqa: BLE001
            failed.append(d.isoformat())
            if log and len(failed) <= 3:
                log("  %s: no scoreboard (%s)" % (d.isoformat(), ex))
            d = e + dt.timedelta(days=1)
            continue
        for ev in doc.get("events") or []:
            if int(((ev.get("season") or {}).get("type") or 0)) != 2:
                continue   # preseason, play-in, playoffs
            comp = ((ev.get("competitions") or [{}])[0]) or {}
            st = ((comp.get("status") or {}).get("type") or {})
            if not st.get("completed"):
                continue
            g = {"id": str(ev.get("id")), "date": nba_us_date(comp.get("date") or ev.get("date")), "t": comp.get("date") or ev.get("date"),
                 "away": None, "home": None, "an": None, "hn": None, "fa": None, "fh": None}
            for c in comp.get("competitors") or []:
                t = c.get("team") or {}
                side = "home" if c.get("homeAway") == "home" else "away"
                g[side] = espn_tricode(t.get("abbreviation"))
                g[("hn" if side == "home" else "an")] = t.get("name") or t.get("shortDisplayName")
                try:
                    g["fh" if side == "home" else "fa"] = int(c.get("score")) if c.get("score") not in (None, "") else None
                except (TypeError, ValueError):
                    pass
            if g["away"] and g["home"] and nba_club_game(g):   # two of the thirty clubs: the All-Star games are listed as regular-season finals (13 Nov 2026)
                out[g["id"]] = g
        d = e + dt.timedelta(days=1)
    if failed and log:
        log("  %d day%s with no scoreboard answer (first %s, last %s)." % (len(failed), "" if len(failed) == 1 else "s", failed[0], failed[-1]))
    return sorted(out.values(), key=lambda g: (g["date"] or "", g["id"]))


def _espn_stat(stats, *names):
    for s in stats or []:
        if s.get("name") in names:
            v = str(s.get("displayValue") or s.get("value") or "")
            return v
    return ""


def _espn_attempts(v):
    """'40-88' -> 88; '12' -> 12."""
    try:
        return int(float(v.split("-")[-1])) if v else 0
    except ValueError:
        return 0


def nba_entry_from_espn(g, summ):
    """A ledger entry from ESPN's game summary: quarters from the header's
    line scores, the box lines from the team statistics, every player from
    the box with his minutes, points and plus-minus, the DNPs and the
    injury list as who sat, the officials."""
    box = (summ or {}).get("boxscore") or {}
    hdr = ((((summ or {}).get("header") or {}).get("competitions") or [{}])[0]) or {}
    sides = {"away": {}, "home": {}}
    for c in hdr.get("competitors") or []:
        side = "home" if c.get("homeAway") == "home" else "away"
        ls = []
        for q in c.get("linescores") or []:
            try:
                ls.append(int(float(q.get("displayValue") if q.get("displayValue") not in (None, "") else q.get("value") or 0)))
            except (TypeError, ValueError):
                ls.append(0)
        sides[side]["q"], sides[side]["ot"] = ls[:4], ls[4:]
        sides[side]["ab"] = espn_tricode((c.get("team") or {}).get("abbreviation"))
        try:
            sides[side]["score"] = int(c.get("score")) if c.get("score") not in (None, "") else None
        except (TypeError, ValueError):
            sides[side]["score"] = None
    for t in box.get("teams") or []:
        side = "home" if t.get("homeAway") == "home" else "away"
        st = t.get("statistics") or []
        sides[side]["line"] = {"fga": _espn_attempts(_espn_stat(st, "fieldGoalsMade-fieldGoalsAttempted", "fieldGoalsAttempted")),
                               "fta": _espn_attempts(_espn_stat(st, "freeThrowsMade-freeThrowsAttempted", "freeThrowsAttempted")),
                               "oreb": _espn_attempts(_espn_stat(st, "offensiveRebounds")), "tov": _espn_attempts(_espn_stat(st, "turnovers", "totalTurnovers")),
                               "min": 240.0}
        sides[side]["ab"] = sides[side].get("ab") or espn_tricode((t.get("team") or {}).get("abbreviation"))
    for p in box.get("players") or []:
        ab = espn_tricode((p.get("team") or {}).get("abbreviation"))
        side = "home" if ab == sides["home"].get("ab") else "away"
        played, out = sides[side].setdefault("pa", []), sides[side].setdefault("oa", [])
        for grp in p.get("statistics") or []:
            names = [str(x) for x in (grp.get("names") or grp.get("labels") or [])]
            ix = {k: (names.index(k) if k in names else None) for k in ("MIN", "+/-", "PTS", "REB", "AST", "3PT", "FG", "FT", "TO", "STL", "BLK")}
            iM = ix["MIN"]
            for a in grp.get("athletes") or []:
                ath = a.get("athlete") or {}
                pid, name = ath.get("id"), ath.get("displayName") or ath.get("shortName") or str(ath.get("id"))
                stats = a.get("stats") or []
                mins = nba_minutes(stats[iM]) if iM is not None and iM < len(stats) else 0.0
                if a.get("didNotPlay") or mins <= 0:
                    out.append([pid, name, str(a.get("reason") or "DNP")])
                    continue
                def _i(k):
                    try:
                        return int(float(str(stats[k]).replace("+", ""))) if k is not None and k < len(stats) else 0
                    except ValueError:
                        return 0
                def _made_att(k):
                    """'9-18' -> (9, 18)."""
                    v = str(stats[k]) if k is not None and k < len(stats) else ""
                    try:
                        made, att = v.split("-", 1)
                        return int(float(made)), int(float(att))
                    except ValueError:
                        return 0, 0
                fgm, fga = _made_att(ix["FG"])
                ftm, fta = _made_att(ix["FT"])
                tpm, tpa = _made_att(ix["3PT"])
                pos = str(((ath.get("position") or {}).get("abbreviation") if isinstance(ath.get("position"), dict) else ath.get("position")) or "")
                played.append(nba_player_line(pid, name, 1 if a.get("starter") else 0, mins, _i(ix["PTS"]), _i(ix["+/-"]),
                                              _i(ix["REB"]), _i(ix["AST"]), tpm, fga, fta, _i(ix["TO"]), _i(ix["STL"]), _i(ix["BLK"]), fgm, ftm, pos, tpa))
    # the injury list on the page: who was out before the game, with the status
    for team in (summ or {}).get("injuries") or []:
        ab = espn_tricode((team.get("team") or {}).get("abbreviation"))
        side = "home" if ab == sides["home"].get("ab") else "away"
        out = sides[side].setdefault("oa", [])
        seen = {x[0] for x in out}
        for inj in team.get("injuries") or []:
            ath = inj.get("athlete") or {}
            if ath.get("id") in seen:
                continue
            det = inj.get("details") or {}
            out.append([ath.get("id"), ath.get("displayName") or str(ath.get("id")), "%s - %s" % (inj.get("status") or "Out", det.get("type") or det.get("detail") or "injury")])
    offs = [o.get("displayName") or o.get("fullName") for o in (((summ or {}).get("gameInfo") or {}).get("officials") or []) if isinstance(o, dict)]
    a, h = sides["away"], sides["home"]
    e = {"id": g["id"], "date": g.get("date"), "away": a.get("ab") or g.get("away"), "home": h.get("ab") or g.get("home"), "an": g.get("an"), "hn": g.get("hn"),
         "fa": a.get("score") if a.get("score") is not None else g.get("fa"), "fh": h.get("score") if h.get("score") is not None else g.get("fh"),
         "qa": a.get("q") or [], "qh": h.get("q") or [], "ota": a.get("ot") or [], "oth": h.get("ot") or [],
         "sa": a.get("line"), "sh": h.get("line"), "pa": a.get("pa") or [], "ph": h.get("pa") or [], "oa": a.get("oa") or [], "oh": h.get("oa") or [],
         "t": g.get("t"), "off": [o for o in offs if o], "detail": bool(a.get("line") and h.get("line"))}
    e["end"] = "OT" if (e["ota"] or e["oth"]) else "REG"
    e["pace"] = nba_pace(a.get("line"), h.get("line")) if e["detail"] else None
    return e


def nba_scan_ids(season, have, log, on_entry):
    """Walk a season's regular-season game ids on the CDN, building an entry
    from each box score found (no stats site at all). Calls on_entry(entry)
    for each; skips ids in `have`. Returns (fetched, misses)."""
    yy = season[2:4]
    fetched = misses = 0
    streak = 0
    for k in range(1, NBA_ID_LIMIT + 1):
        gid = "002%s%05d" % (yy, k)
        if gid in have:
            streak = 0
            continue
        try:
            box = fetch_json(nba_box_url(gid), tries=1, timeout=NBA_CDN_TIMEOUT, cache=False)
            game = box.get("game") or {}
            if not game.get("homeTeam"):
                raise ValueError("no game in the document")
        except Exception:  # noqa: BLE001
            misses += 1
            streak += 1
            if k > NBA_ID_FLOOR and streak >= NBA_ID_GAP:
                break
            continue
        streak = 0
        if int(game.get("gameStatus") or 0) != 3:
            continue   # not final yet (this season)
        g = {"id": gid, "date": nba_box_date(game), "away": None, "home": None, "fa": None, "fh": None}
        on_entry(nba_entry_from_cdn(g, box))
        fetched += 1
    return fetched, misses


def nba_result_set(doc, name=None):
    """stats.nba.com documents carry tables as headers + rowSet; this returns
    a list of dicts for the named (or first) table."""
    sets = (doc or {}).get("resultSets") or ([doc["resultSet"]] if (doc or {}).get("resultSet") else [])
    for rs in sets:
        if name is None or rs.get("name") == name:
            heads = rs.get("headers") or []
            return [dict(zip(heads, row)) for row in rs.get("rowSet") or []]
    return []


def nba_minutes(s):
    """'PT34M12.00S', '34:12', '34' or '' -> minutes as a float."""
    if s in (None, ""):
        return 0.0
    s = str(s)
    m = re.fullmatch(r"PT(?:(\d+)M)?(?:([\d.]+)S)?", s)
    if m:
        return float(m.group(1) or 0) + float(m.group(2) or 0) / 60.0
    if ":" in s:
        a, b = s.split(":", 1)
        try:
            return float(a) + float(b) / 60.0
        except ValueError:
            return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def nba_games_from_log(season):
    """Every regular-season game of a season from the league game log, one
    entry per game: {id, date, away, home, fa, fh}. Two rows a game in the
    log (one per team); the MATCHUP column says who was home."""
    rows = nba_result_set(nba_stats_json("/leaguegamelog", {"Counter": 0, "DateFrom": "", "DateTo": "", "Direction": "ASC", "LeagueID": "00",
                                                             "PlayerOrTeam": "T", "Season": season, "SeasonType": "Regular Season", "Sorter": "DATE"}),
                          "LeagueGameLog")
    games = {}
    for r in rows:
        gid = str(r.get("GAME_ID") or "")
        if not gid.startswith("002"):
            continue
        g = games.setdefault(gid, {"id": gid, "date": str(r.get("GAME_DATE") or "")[:10], "away": None, "home": None, "fa": None, "fh": None})
        ab, pts, m = r.get("TEAM_ABBREVIATION"), r.get("PTS"), str(r.get("MATCHUP") or "")
        if " @ " in m:
            g["away"], g["fa"] = ab, (int(pts) if pts is not None else None)
        else:
            g["home"], g["fh"] = ab, (int(pts) if pts is not None else None)
    return [g for g in games.values() if g["away"] and g["home"]]


def nba_games_from_schedule(season_iso_through):
    """This season's finals from the CDN schedule file (the current season
    only): {id, date, away, home, fa, fh} for games marked final up to a date."""
    doc = fetch_json(NBA_CDN + "/staticData/scheduleLeagueV2.json")
    out = []
    for day in ((doc.get("leagueSchedule") or {}).get("gameDates") or []):
        for g in day.get("games") or []:
            gid = str(g.get("gameId") or "")
            if not gid.startswith("002") or int(g.get("gameStatus") or 0) != 3:
                continue
            date = str(g.get("gameDateEst") or day.get("gameDate") or "")[:10]
            if "/" in date:   # the schedule writes 10/22/2024 00:00:00 on the day; the game carries ISO
                mth, dy, yr = date.split("/")[:3]
                date = "%s-%s-%s" % (yr[:4], mth.zfill(2), dy.zfill(2))
            if date > season_iso_through:
                continue
            at, ht = g.get("awayTeam") or {}, g.get("homeTeam") or {}
            out.append({"id": gid, "date": date, "away": at.get("teamTricode"), "home": ht.get("teamTricode"),
                        "fa": int(at["score"]) if at.get("score") is not None else None, "fh": int(ht["score"]) if ht.get("score") is not None else None})
    return out


def _nba_team_from_cdn(t):
    """One side of the CDN box score: quarters, the team line, the players."""
    reg, ot = [], []
    for p in t.get("periods") or []:
        (ot if str(p.get("periodType") or "").upper().startswith("OT") or int(p.get("period") or 0) > 4 else reg).append(int(p.get("score") or 0))
    st = t.get("statistics") or {}
    line = {"fga": int(st.get("fieldGoalsAttempted") or 0), "fta": int(st.get("freeThrowsAttempted") or 0),
            "oreb": int(st.get("reboundsOffensive") or 0), "tov": int(st.get("turnovers") or st.get("turnoversTotal") or 0),
            "min": nba_minutes(st.get("minutes")) or 240.0}
    played, out = [], []
    for p in t.get("players") or []:
        s = p.get("statistics") or {}
        mins = nba_minutes(s.get("minutes"))
        name = p.get("name") or ("%s %s" % (p.get("firstName") or "", p.get("familyName") or "")).strip()
        status = str(p.get("status") or "").upper()
        if status == "INACTIVE" or (status != "ACTIVE" and mins == 0 and p.get("notPlayingReason")):
            out.append([p.get("personId"), name, str(p.get("notPlayingReason") or p.get("notPlayingDescription") or "inactive")])
        elif mins > 0:
            played.append(nba_player_line(p.get("personId"), name, 1 if str(p.get("starter") or "0") == "1" else 0, mins,
                                          s.get("points"), s.get("plusMinusPoints"), s.get("reboundsTotal"), s.get("assists"), s.get("threePointersMade"),
                                          s.get("fieldGoalsAttempted"), s.get("freeThrowsAttempted"), s.get("turnovers"), s.get("steals"), s.get("blocks"),
                                          s.get("fieldGoalsMade"), s.get("freeThrowsMade"), p.get("position"), s.get("threePointersAttempted")))
        else:
            out.append([p.get("personId"), name, str(p.get("notPlayingReason") or "DNP")])
    return reg, ot, line, played, out


def nba_entry_from_cdn(g, box):
    """A ledger entry from the CDN live-data box score."""
    game = (box or {}).get("game") or {}
    at, ht = game.get("awayTeam") or {}, game.get("homeTeam") or {}
    qa, ota, la, pa, oa = _nba_team_from_cdn(at)
    qh, oth, lh, ph, oh = _nba_team_from_cdn(ht)
    e = {"id": g["id"], "date": g["date"], "away": at.get("teamTricode") or g.get("away"), "home": ht.get("teamTricode") or g.get("home"),
         "fa": int(at["score"]) if at.get("score") is not None else g.get("fa"), "fh": int(ht["score"]) if ht.get("score") is not None else g.get("fh"),
         "qa": qa, "qh": qh, "ota": ota, "oth": oth, "end": "OT" if ota or oth else "REG",
         "sa": la, "sh": lh, "pa": pa, "ph": ph, "oa": oa, "oh": oh, "detail": True,
         # tip-off (UTC) for the rest, travel and time-zone tests; the crew for the referee test
         "t": game.get("gameTimeUTC") or None,
         "off": [o.get("name") or ("%s %s" % (o.get("firstName") or "", o.get("familyName") or "")).strip() for o in (game.get("officials") or []) if isinstance(o, dict)]}
    e["pace"] = nba_pace(la, lh)
    return e


def nba_pace(la, lh):
    """Possessions per 48 minutes, the average of the two teams' estimates."""
    if not la or not lh:
        return None
    pa = la["fga"] - la["oreb"] + la["tov"] + NBA_PACE_FT * la["fta"]
    ph = lh["fga"] - lh["oreb"] + lh["tov"] + NBA_PACE_FT * lh["fta"]
    mins = ((la.get("min") or 240.0) + (lh.get("min") or 240.0)) / 2.0 / 5.0   # team minutes are five men's
    if mins <= 0:
        return None
    return round((pa + ph) / 2.0 * 48.0 / mins, 1)


def nba_entry_from_stats(g, trad, summary):
    """A ledger entry from the stats site's traditional box score (players,
    team lines) and summary (the line score by quarter)."""
    bs = (trad or {}).get("boxScoreTraditional") or {}
    sides = {}
    for key in ("awayTeam", "homeTeam"):
        t = bs.get(key) or {}
        st = t.get("statistics") or {}
        line = {"fga": int(st.get("fieldGoalsAttempted") or 0), "fta": int(st.get("freeThrowsAttempted") or 0),
                "oreb": int(st.get("reboundsOffensive") or 0), "tov": int(st.get("turnovers") or 0), "min": nba_minutes(st.get("minutes")) or 240.0}
        played, out = [], []
        for p in t.get("players") or []:
            s = p.get("statistics") or {}
            mins = nba_minutes(s.get("minutes"))
            name = p.get("name") or ("%s %s" % (p.get("firstName") or "", p.get("familyName") or "")).strip()
            if mins > 0:
                played.append(nba_player_line(p.get("personId"), name, 1 if (p.get("position") or "") else 0, mins, s.get("points"), s.get("plusMinusPoints"),
                                              s.get("reboundsTotal"), s.get("assists"), s.get("threePointersMade"), s.get("fieldGoalsAttempted"), s.get("freeThrowsAttempted"),
                                              s.get("turnovers"), s.get("steals"), s.get("blocks"), s.get("fieldGoalsMade"), s.get("freeThrowsMade"), p.get("position"), s.get("threePointersAttempted")))
            else:
                out.append([p.get("personId"), name, str(p.get("comment") or "DNP")])
        sides[key] = (t.get("teamTricode"), line, played, out)
    qa = qh = ota = oth = None
    for r in nba_result_set(summary, "LineScore"):
        q = [int(r.get("PTS_QTR%d" % k) or 0) for k in (1, 2, 3, 4)]
        o = [int(r.get("PTS_OT%d" % k) or 0) for k in range(1, 11) if r.get("PTS_OT%d" % k)]
        if r.get("TEAM_ABBREVIATION") == sides["awayTeam"][0]:
            qa, ota = q, o
        elif r.get("TEAM_ABBREVIATION") == sides["homeTeam"][0]:
            qh, oth = q, o
    a, h = sides["awayTeam"], sides["homeTeam"]
    offs = [("%s %s" % (r.get("FIRST_NAME") or "", r.get("LAST_NAME") or "")).strip() for r in nba_result_set(summary, "Officials")]
    e = {"id": g["id"], "date": g["date"], "away": a[0] or g.get("away"), "home": h[0] or g.get("home"), "fa": g.get("fa"), "fh": g.get("fh"),
         "qa": qa or [], "qh": qh or [], "ota": ota or [], "oth": oth or [], "end": "OT" if (ota or oth) else "REG",
         "sa": a[1], "sh": h[1], "pa": a[2], "ph": h[2], "oa": a[3], "oh": h[3], "detail": True, "t": None, "off": [o for o in offs if o]}
    e["pace"] = nba_pace(a[1], h[1])
    return e


def nba_game_entry(g, log):
    """The CDN box score first; the stats site's two documents when the CDN
    has none; scores only when neither can be read."""
    try:
        box = fetch_json(nba_box_url(g["id"]), timeout=NBA_CDN_TIMEOUT, cache=False)
        if (box.get("game") or {}).get("homeTeam"):
            return nba_entry_from_cdn(g, box)
    except Exception as e:  # noqa: BLE001
        log("  game %s: no CDN box score (%s); trying the stats site" % (g["id"], e))
    try:
        trad = nba_stats_json("/boxscoretraditionalv3", {"GameID": g["id"], "LeagueID": "00", "endPeriod": 0, "endRange": 0, "rangeType": 0, "startPeriod": 0, "startRange": 0})
        summ = nba_stats_json("/boxscoresummaryv2", {"GameID": g["id"]})
        return nba_entry_from_stats(g, trad, summ)
    except Exception as e:  # noqa: BLE001
        log("  game %s: no box score anywhere (%s); scores only" % (g["id"], e))
    return {"id": g["id"], "date": g["date"], "away": g.get("away"), "home": g.get("home"), "fa": g.get("fa"), "fh": g.get("fh"), "detail": False}


def nba_measure(games):
    """The basketball book's constants as the ledger measures them: points a
    game, the spread of the total and the margin, home court, overtime, the
    first half's share, pace. The engine's a-priori figures are set against
    these once two seasons are in."""
    fin = [g for g in games if g.get("fa") is not None and g.get("fh") is not None]
    n = len(fin)
    m = {"games": n}
    if not n:
        return m
    tots = [g["fa"] + g["fh"] for g in fin]
    margins = [g["fh"] - g["fa"] for g in fin]
    m["points_per_game"] = _mean(tots)
    m["total_sd"] = _sd(tots)
    m["home_margin"] = _mean(margins)
    m["margin_sd"] = _sd(margins)
    m["home_win_pct"] = sum(1 for x in margins if x > 0) / float(n)
    m["ot_rate"] = sum(1 for g in fin if g.get("end") == "OT") / float(n)
    withq = [g for g in fin if len(g.get("qa") or []) == 4 and len(g.get("qh") or []) == 4]
    if withq:
        reg = [sum(g["qa"]) + sum(g["qh"]) for g in withq]
        half = [g["qa"][0] + g["qa"][1] + g["qh"][0] + g["qh"][1] for g in withq]
        m["first_half_share"] = sum(half) / float(sum(reg)) if sum(reg) else None
        m["first_half_points"] = _mean(half)
        m["first_half_sd"] = _sd(half)
        m["quarter_shares"] = [sum(g["qa"][k] + g["qh"][k] for g in withq) / float(sum(reg)) for k in range(4)]
    paced = [g["pace"] for g in fin if g.get("pace")]
    if paced:
        m["pace"] = _mean(paced)
        m["pace_sd"] = _sd(paced)
    return m


def nba_ledger_report(m, log):
    n = m.get("games", 0)
    log("NBA ledger: %d regular-season final%s." % (n, "" if n == 1 else "s"))
    if not n:
        return
    for label, key, f in (("points per game, both teams", "points_per_game", "%.1f"), ("spread of the total (raw)", "total_sd", "%.1f"),
                          ("home margin", "home_margin", "%+.2f"), ("spread of the margin (raw)", "margin_sd", "%.1f"),
                          ("home wins", "home_win_pct", "%.3f"), ("overtime", "ot_rate", "%.3f"),
                          ("first-half share of regulation points", "first_half_share", "%.3f"), ("first-half points", "first_half_points", "%.1f"),
                          ("pace, possessions per 48", "pace", "%.1f")):
        if m.get(key) is not None:
            log("  %-42s %8s" % (label, f % m[key]))
    if m.get("quarter_shares"):
        log("  quarters' share of regulation points: " + " / ".join("%.3f" % x for x in m["quarter_shares"]))
    if n < 200:
        log("  Under 200 games: read these as noise until the sample is there.")


def make_nba_ledger(date_iso, out_dir, log, season=None):
    """A season's NBA ledger: this season up to date_iso, or a past season
    in full with --season. Resumable: written every NBA_LEDGER_FLUSH games."""
    current = nba_season_id(date_iso)
    season = nba_norm_season(season) if season else current
    past = season != current
    path = nba_ledger_path(out_dir, season)
    if not os.path.exists(path):
        nba_ledger_for(out_dir, season, log)   # a new folder carries on from the fullest copy around it (12 Nov 2026), not from nothing
    led = None
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            led = json.load(f)
        if led.get("format") != NBA_LEDGER_FORMAT:
            led = None
    led = led or {"format": NBA_LEDGER_FORMAT, "version": 1, "season": season, "games": [], "through": None}
    have = {g.get("id") for g in led["games"] if g.get("detail")}
    log("NBA %s: %d game%s already in the ledger with detail." % (season, len(have), "" if len(have) == 1 else "s"))
    byid = {g.get("id"): g for g in led["games"]}

    def flush():
        led["games"] = sorted(byid.values(), key=lambda g: ((g.get("date") or ""), g.get("id") or ""))
        led["through"] = date_iso if not past else "%d-06-30" % (int(season[:4]) + 1)
        led["generated"] = now_utc()
        led["measure"] = nba_measure(led["games"])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(led, f, separators=(",", ":"))
    done = [0]

    def took(e):
        byid[e["id"]] = e
        done[0] += 1
        if done[0] % NBA_LEDGER_FLUSH == 0:
            flush()
            log("  %d fetched (%s); written." % (done[0], e.get("date")))
    # the games and their detail: ESPN's open API first for every season, the
    # scoreboard a day a call and the summary page per game (the user's machine
    # and the build container both read it; the league's CDN answered 403 on
    # his first run of the season, 15 Oct 2026, and its stats site will not
    # answer a script). The daily run walks the scoreboard from two days
    # before the ledger's last game. THIS season falls back to the CDN
    # schedule and box scores when ESPN lists nothing; a PAST season to the
    # stats site's game log and then the id walk.
    games, source = None, ""
    since = None
    if not past and led["games"]:
        last = max((g.get("date") or "") for g in led["games"])
        if last:
            since = (dt.date.fromisoformat(last) - dt.timedelta(days=2)).isoformat()
    try:
        games = nba_games_from_espn(season, None if past else date_iso, log, since_iso=since)
        source = "espn"
        log("ESPN scoreboard: %d regular-season finals listed%s." % (len(games), (" from %s" % since) if since else ""))
    except Exception as e:  # noqa: BLE001
        log("Could not read ESPN's scoreboard (%s)." % e)
        games = None
    if not past and games is None:   # ESPN did not answer at all; an empty answer is the truth before opening night
        try:
            games = nba_games_from_schedule(date_iso)
            source = "cdn"
            log("CDN schedule: %d finals listed up to %s." % (len(games), date_iso))
        except Exception as e:  # noqa: BLE001
            log("Could not read the CDN schedule either (%s)." % e)
    if (games is None or not games) and past:
        try:
            games = nba_games_from_log(season)
            source = "stats"
            log("League game log: %d regular-season games listed." % len(games))
        except Exception as e:  # noqa: BLE001
            games = None
            log("The stats site did not answer for the game log (%s): walking the season's game ids on the CDN instead." % e)
    if games is None and past:
        log("Walking ids 002%s00001 upward; a line prints every %d, and the file is written every %d so a run can be stopped and resumed." % (season[2:4], NBA_LEDGER_FLUSH, NBA_LEDGER_FLUSH))
        fetched, misses = nba_scan_ids(season, have, log, took)
        log("Walked the ids: %d box score%s read, %d id%s with none." % (fetched, "" if fetched == 1 else "s", misses, "" if misses == 1 else "s"))
    elif games is None:
        log("No games listed for %s yet." % season)
    else:
        todo = [g for g in sorted(games, key=lambda g: (g["date"] or "", g["id"])) if g["id"] not in have and (past or (g["date"] or "") <= date_iso)]
        log("%d game%s to fetch; a line prints every %d, and the file is written every %d so a run can be stopped and resumed." % (len(todo), "" if len(todo) == 1 else "s", NBA_LEDGER_FLUSH, NBA_LEDGER_FLUSH))
        for g in todo:
            if source == "espn":
                try:
                    took(nba_entry_from_espn(g, fetch_json(ESPN_NBA + "/summary?event=%s" % g["id"], timeout=NBA_CDN_TIMEOUT, cache=False)))
                except Exception as e:  # noqa: BLE001
                    log("  game %s (%s, %s @ %s): no summary (%s); scores only" % (g["id"], g.get("date"), g.get("away"), g.get("home"), e))
                    took({"id": g["id"], "date": g.get("date"), "away": g.get("away"), "home": g.get("home"), "an": g.get("an"), "hn": g.get("hn"),
                          "fa": g.get("fa"), "fh": g.get("fh"), "t": g.get("t"), "detail": False})
            else:
                took(nba_game_entry(g, log))
    # the box lines (19 Oct 2026): a game whose player entries predate them is
    # read again from its ESPN summary, so an older ledger fills in place;
    # written every NBA_LEDGER_FLUSH like the rest, so this too can be resumed
    short = [g for g in byid.values() if g.get("detail") and any(len(p) < 18 for p in (g.get("pa") or []) + (g.get("ph") or []))]   # 18 from 7 Nov 2026: the three-point tries
    if short and source == "espn":
        log("%d game%s in the ledger carry player lines from before the three-point tries (7 Nov 2026) or the old six items: reading their summaries again to fill them." % (len(short), "" if len(short) == 1 else "s"))
        filled = 0
        for g in sorted(short, key=lambda g: (g.get("date") or "", g.get("id") or "")):
            try:
                e = nba_entry_from_espn(g, fetch_json(ESPN_NBA + "/summary?event=%s" % g["id"], timeout=NBA_CDN_TIMEOUT, cache=False))
            except Exception as e:  # noqa: BLE001
                log("  game %s (%s): no summary (%s); its lines stay short" % (g["id"], g.get("date"), e))
                continue
            # a re-read never costs the ledger a man (7 Nov 2026): a summary that lists fewer players than the entry holds,
            # or none, leaves the entry as it was, so the logs and the projections behind them do not move
            was, now = len((g.get("pa") or []) + (g.get("ph") or [])), len((e.get("pa") or []) + (e.get("ph") or []))
            if now < was or not now:
                log("  game %s (%s): the summary lists %d player%s against the %d the ledger holds; its lines stay as they are" % (g["id"], g.get("date"), now, "" if now == 1 else "s", was))
                continue
            took(e)
            filled += 1
        log("Filled the box lines on %d game%s." % (filled, "" if filled == 1 else "s"))
    elif short:
        log("%d game%s carry player lines from before the three-point tries or the old six items, and this ledger did not come from ESPN; they stay as they are." % (len(short), "" if len(short) == 1 else "s"))
    flush()
    log("Added %d game%s. Wrote %s." % (done[0], "" if done[0] == 1 else "s", path))
    nba_ledger_report(led["measure"], log)
    return path


# ---- the NBA play-by-play (25 Oct 2026, for the simulation) --------------------
# ESPN's game page carries every play with the period, the clock, the type, the
# team, the players and the score: substitutions with the man in and the man
# out, every foul by type, timeouts, free throws, shots, rebounds, turnovers.
# One call a game, kept compact: a play is [period, seconds left, code, side
# (0 away, 1 home, -1 neither), [player ids], away score, home score, points].
# The simulation's tendencies (rotations, foul trouble, timeouts, the end of a
# game) are measured from this file, never from the box score alone.
NBA_PBP_FORMAT = "callsheet3.nba-pbp"
NBA_PBP_CODES = {"S": "substitution (in, out)", "PF": "personal foul", "SF": "shooting foul", "OF": "offensive foul", "LF": "loose-ball foul",
                 "TF": "technical foul", "FF": "flagrant foul", "TK": "take foul", "XF": "other foul", "T": "team timeout", "TX": "official timeout",
                 "FT": "free throw (points 1 when made)", "M": "field goal made (points 2 or 3)", "X": "field goal missed", "OR": "offensive rebound",
                 "DR": "defensive rebound", "TV": "turnover", "E": "end of period", "J": "jump ball", "R": "replay or challenge", "V": "violation or ejection", "O": "other"}


def nba_pbp_code(ptype, scoring, points):
    t = str(ptype or "").lower()
    if "substitution" in t:
        return "S"
    if "timeout" in t:
        return "TX" if "official" in t else "T"
    if "free throw" in t:
        return "FT"
    if "charge" in t and "foul" not in t:
        return "OF"   # ESPN's "Offensive Charge"
    if "foul" in t:
        if "shooting" in t:
            return "SF"
        if "offensive" in t or "charge" in t:
            return "OF"
        if "loose" in t:
            return "LF"
        if "technical" in t:
            return "TF"
        if "flagrant" in t:
            return "FF"
        if "take" in t or "transition" in t or "clear path" in t:
            return "TK"
        if "personal" in t:
            return "PF"
        return "XF"
    if "rebound" in t:
        return "OR" if "offensive" in t else "DR"
    if "turnover" in t or "traveling" in t or "out of bounds" in t or "bad pass" in t or "lost ball" in t:
        return "TV"
    if "end " in t or t.startswith("end") or "end of" in t:
        return "E"
    if "jump ball" in t or "jumpball" in t:
        return "J"
    if "replay" in t or "challenge" in t or "review" in t:
        return "R"
    if "violation" in t or "ejection" in t or "kicked" in t or "delay" in t:
        return "V"
    if scoring or (points or 0) > 0:
        return "M"
    if "shot" in t or "jumper" in t or "layup" in t or "dunk" in t or "hook" in t or "tip" in t or "fadeaway" in t or "floater" in t or "jump" in t or "finger roll" in t:
        return "X"
    return "O"


def nba_clock_seconds(disp):
    """'7:49' -> 469.0; '0:02.3' -> 2.3; blank -> None."""
    s = str(disp or "").strip()
    m = re.match(r"^(\d+):(\d+(?:\.\d+)?)$", s)
    if m:
        return int(m.group(1)) * 60 + float(m.group(2))
    try:
        return float(s)
    except ValueError:
        return None


def nba_pbp_compact(g, summ):
    """A game's plays, compact, from its ESPN summary; `g` carries the id, the
    date and the tricodes from the scoreboard walk."""
    teams = {}
    for t in ((summ or {}).get("boxscore") or {}).get("teams") or []:
        tm = t.get("team") or {}
        teams[str(tm.get("id"))] = "home" if t.get("homeAway") == "home" else "away"
    hdr = ((((summ or {}).get("header") or {}).get("competitions") or [{}])[0]) or {}
    for c in hdr.get("competitors") or []:
        tm = c.get("team") or {}
        teams.setdefault(str(tm.get("id")), "home" if c.get("homeAway") == "home" else "away")
    plays, kinds = [], {}
    for p in (summ or {}).get("plays") or []:
        ptype = ((p.get("type") or {}).get("text")) or ""
        pts = int(p.get("scoreValue") or 0)
        code = nba_pbp_code(ptype, bool(p.get("scoringPlay")), pts)
        text = str(p.get("text") or "").lower()
        if code == "X":
            # a miss carries the attempt's value, so the three-point share is in the file: ESPN's pointsAttempted, else the text
            try:
                pts = int(p.get("pointsAttempted") or 0)
            except (TypeError, ValueError):
                pts = 0
            if pts not in (2, 3):
                pts = 3 if ("three point" in text or "3-pt" in text or "3pt" in text) else 2
        elif code == "M" and pts <= 0:
            pts = 3 if ("three point" in text or "3-pt" in text) else 2
        kinds[ptype] = kinds.get(ptype, 0) + 1
        side = teams.get(str((p.get("team") or {}).get("id")), None)
        pids = [str((a.get("athlete") or {}).get("id")) for a in (p.get("participants") or []) if (a.get("athlete") or {}).get("id")]
        try:
            aw, hm = int(p.get("awayScore") or 0), int(p.get("homeScore") or 0)
        except (TypeError, ValueError):
            aw, hm = 0, 0
        plays.append([int(((p.get("period") or {}).get("number")) or 0), nba_clock_seconds((p.get("clock") or {}).get("displayValue")), code,
                      1 if side == "home" else (0 if side == "away" else -1), pids, aw, hm, pts if code in ("M", "FT", "X") else 0])
    ot = max([pl[0] for pl in plays] + [4]) - 4
    return {"id": g["id"], "date": g.get("date"), "away": g.get("away"), "home": g.get("home"), "fa": g.get("fa"), "fh": g.get("fh"), "ot": ot, "n": len(plays), "plays": plays, "kinds": kinds}


def make_nba_pbp(date_iso, out_dir, log, season=None):
    """nba-pbp-SEASON.json: every regular-season game's plays from ESPN, one
    call a game, written every NBA_LEDGER_FLUSH so a run can be stopped and
    resumed. This season up to date_iso, or a past season with --season."""
    current = nba_season_id(date_iso)
    season = nba_norm_season(season) if season else current
    past = season != current
    path = os.path.join(out_dir, "nba-pbp-%s.json" % season.replace("-", ""))
    doc = None
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        if doc.get("format") != NBA_PBP_FORMAT:
            doc = None
    doc = doc or {"format": NBA_PBP_FORMAT, "version": 1, "season": season, "codes": NBA_PBP_CODES, "games": []}
    byid = {g["id"]: g for g in doc["games"]}
    log("NBA play-by-play %s: %d game%s already in the file." % (season, len(byid), "" if len(byid) == 1 else "s"))
    games = nba_games_from_espn(season, None if past else date_iso, log)
    todo = [g for g in games if g["id"] not in byid]
    log("%d final%s listed, %d to fetch; the file is written every %d." % (len(games), "" if len(games) == 1 else "s", len(todo), NBA_LEDGER_FLUSH))

    def flush():
        doc["games"] = sorted(byid.values(), key=lambda g: ((g.get("date") or ""), g.get("id") or ""))
        doc["through"] = date_iso if not past else "%d-06-30" % (int(season[:4]) + 1)
        doc["generated"] = now_utc()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, separators=(",", ":"))
    done, empty = 0, 0
    for g in todo:
        try:
            summ = fetch_json(ESPN_NBA + "/summary?event=%s" % g["id"], timeout=NBA_CDN_TIMEOUT, cache=False)
            e = nba_pbp_compact(g, summ)
        except Exception as ex:  # noqa: BLE001
            log("  game %s (%s, %s @ %s): no summary (%s)" % (g["id"], g.get("date"), g.get("away"), g.get("home"), ex))
            continue
        if not e["n"]:
            empty += 1
        byid[g["id"]] = e
        done += 1
        if done % NBA_LEDGER_FLUSH == 0:
            flush()
            log("  %d fetched (%s); written." % (done, g.get("date")))
    flush()
    log("Added %d game%s (%d with no plays). Wrote %s with %d games." % (done, "" if done == 1 else "s", empty, path, len(byid)))
    return path


# ---- the hockey play-by-play (29 Oct 2026): every game's events from ESPN, for the hockey simulation ----
# The user wants a goal-level simulation of the NHL (first-period and full-game totals). MoneyPuck's shot
# files carry every unblocked shot with its expected-goal value, but not the penalties, the power-play
# time or the goalie pulls with their clocks; ESPN's hockey summary carries those (the shots, misses and
# blocks too, the goals with the strength state, the officials), one call a game. nhl-pbp-SEASON.json,
# the hockey ledger's eight-digit season, regular season only, resumable.
ESPN_NHL = "https://site.api.espn.com/apis/site/v2/sports/hockey/nhl"
ESPN_NHL_TRICODE = {"NJ": "NJD", "TB": "TBL", "LA": "LAK", "SJ": "SJS", "UTAH": "UTA", "WSH": "WSH"}
NHL_PBP_FORMAT = "callsheet3.nhl-pbp"
NHL_PBP_VERSION = 3   # 2: the officials carry their positions ([name, R/L]); 3: penalties typed by their infraction, with the minutes; older games are fetched again
NHL_PBP_INFRACTIONS = ("Tripping", "Roughing", "Hooking", "Slashing", "Holding", "Interference", "Fighting", "High-sticking", "High sticking", "Cross checking",
                       "Crosschecking", "Delaying Game - Puck over Glass", "Too Many Men on the Ice", "Misconduct", "Holding the Stick", "Unsportsmanlike Conduct",
                       "Goalkeeper Interference", "Boarding", "Delay Game - Unsucc chlg", "Instigator", "Embellishment", "Elbowing", "Game Misconduct",
                       "Penalty Shot Infraction", "Closing Hand on Puck", "Kneeing", "Leaving Crease", "Abuse of Official", "Removing opponent's helmet",
                       "Illegal check to the head", "Hooking on Breakaway", "Broken Stick", "Thowing Object at Puck", "Delaying Game-Face-off Violation",
                       "Tripping on Breakaway", "Aggressor", "Charging", "Slashing on Breakaway", "Delay of Game", "Holding on Breakaway", "Abusive Language",
                       "Interference on the goalkeeper", "Delaying Game - Smothering Puck", "Throwing the Stick", "Illegal Stick", "Delaying Game - Illegal play by Goaltender",
                       "Game Misconduct - Head Coach", "Match Penalty", "Spearing", "Butt-ending", "Head-butting", "Clipping", "Diving")
NHL_PBP_CODES = {"G": "goal", "S": "shot on goal", "M": "missed shot", "B": "blocked shot", "P": "penalty (the text kept)", "F": "faceoff", "GC": "goalie change (the text kept)",
                 "PS": "period start", "PE": "period end", "X": "shootout attempt", "E": "end of game"}
NHL_PBP_SKIP = ("Hit", "Giveaway", "Takeaway", "Stoppage", "Timeout", "Delayed Penalty")
NHL_STRENGTH = {"even strength": "E", "power play": "P", "short handed": "S", "shorthanded": "S"}


def nhl_espn_code(ab, name):
    """ESPN's hockey club to the ledger's code: by nickname first, then the abbreviation."""
    by_name = {v: k for k, v in NHL_NICK.items()}
    if name and by_name.get(name):
        return by_name[name]
    a = str(ab or "").upper()
    return ESPN_NHL_TRICODE.get(a, a)


def nhl_games_from_espn(season8, through_iso=None, log=None, from_iso=None):
    """Every regular-season final of a hockey season from ESPN's scoreboard, a day a call: {id, date, away, home, an, hn, fa, fh}.
    `from_iso` starts the scan there (the nightly run lists only the days since the file's last game)."""
    y = int(str(season8)[:4])
    start, end = dt.date(y, 10, 1), dt.date(y + 1, 6, 30)
    if through_iso:
        end = min(end, dt.date.fromisoformat(through_iso))
    if from_iso:
        start = max(start, dt.date.fromisoformat(from_iso))
    out, d, failed = {}, start, []
    while d <= end:
        try:
            doc = fetch_json(ESPN_NHL + "/scoreboard?dates=%s&limit=100" % d.strftime("%Y%m%d"), cache=False)
        except Exception as ex:  # noqa: BLE001
            failed.append(d.isoformat())
            if log and len(failed) <= 3:
                log("  %s: no scoreboard (%s)" % (d.isoformat(), ex))
            d += dt.timedelta(days=1)
            continue
        for ev in doc.get("events") or []:
            if int(((ev.get("season") or {}).get("type") or 0)) != 2:
                continue
            comp = ((ev.get("competitions") or [{}])[0]) or {}
            if not (((comp.get("status") or {}).get("type") or {}).get("completed")):
                continue
            g = {"id": str(ev.get("id")), "date": nba_us_date(comp.get("date") or ev.get("date")), "t": comp.get("date") or ev.get("date"), "away": None, "home": None, "an": None, "hn": None, "fa": None, "fh": None}
            for c in comp.get("competitors") or []:
                t = c.get("team") or {}
                side = "home" if c.get("homeAway") == "home" else "away"
                g[side] = nhl_espn_code(t.get("abbreviation"), t.get("name"))
                g["hn" if side == "home" else "an"] = t.get("name") or t.get("shortDisplayName")
                try:
                    g["fh" if side == "home" else "fa"] = int(c.get("score")) if c.get("score") not in (None, "") else None
                except (TypeError, ValueError):
                    pass
            if g["away"] and g["home"]:
                out[g["id"]] = g
        d += dt.timedelta(days=1)
    if failed and log:
        log("  %d day%s with no scoreboard answer (first %s, last %s)." % (len(failed), "" if len(failed) == 1 else "s", failed[0], failed[-1]))
    return sorted(out.values(), key=lambda g: (g["date"] or "", g["id"]))


def nhl_pbp_compact(g, summ):
    """A hockey game's events, compact, from its ESPN summary: [period, seconds into the period, code, side (1 home, 0 away,
    -1 neither), strength (E/P/S/-), away score, home score, text (penalties and goalie changes only)]."""
    teams = {}
    for t in ((summ or {}).get("boxscore") or {}).get("teams") or []:
        tm = t.get("team") or {}
        teams[str(tm.get("id"))] = "home" if t.get("homeAway") == "home" else "away"
    hdr = ((((summ or {}).get("header") or {}).get("competitions") or [{}])[0]) or {}
    for c in hdr.get("competitors") or []:
        tm = c.get("team") or {}
        teams.setdefault(str(tm.get("id")), "home" if c.get("homeAway") == "home" else "away")
    plays, kinds = [], {}
    for p in (summ or {}).get("plays") or []:
        tp = p.get("type") or {}
        ptype = tp.get("text") or ""
        kinds[ptype] = kinds.get(ptype, 0) + 1
        if ptype in NHL_PBP_SKIP:
            continue
        text = str(p.get("text") or "")
        low = text.lower()
        period = int(((p.get("period") or {}).get("number")) or 0)
        # a penalty: the older feed types every one "Penalty"; from the spring of 2026 the type is the infraction itself
        # ("Holding", "Fighting", "Delaying Game - Puck over Glass") with the minutes and the kind beside it (version 3)
        pen_type = tp.get("penaltyType") or ""
        is_pen = ptype == "Penalty" or bool(pen_type) or tp.get("penaltyMinutes") not in (None, "") or ptype in NHL_PBP_INFRACTIONS
        if ptype == "Goal":
            code = "X" if period >= 5 else "G"
        elif ptype == "Shot":
            code = "X" if period >= 5 else "S"
        elif ptype == "Missed":
            code = "X" if period >= 5 else "M"
        elif ptype == "Blocked":
            code = "B"
        elif is_pen:
            code = "P"
            if pen_type or tp.get("penaltyMinutes") not in (None, ""):
                text = "%s [%s %s]" % (text[:84], pen_type or "?", tp.get("penaltyMinutes") or "?")
        elif ptype == "Face Off":
            code = "F"
        elif ptype == "Period Start":
            code = "PS"
        elif ptype == "Period End":
            code = "PE"
        elif ptype == "End of Game":
            code = "E"
        elif "goalie" in low or "goaltender" in low:
            code = "GC"
        elif ptype == "Shootout":
            code = "X"
        else:
            continue
        side = teams.get(str((p.get("team") or {}).get("id")), None)
        strength = NHL_STRENGTH.get(str(((p.get("strength") or {}).get("text")) or "").lower(), "-")
        try:
            aw, hm = int(p.get("awayScore") or 0), int(p.get("homeScore") or 0)
        except (TypeError, ValueError):
            aw, hm = 0, 0
        plays.append([period, nba_clock_seconds((p.get("clock") or {}).get("displayValue")), code, 1 if side == "home" else (0 if side == "away" else -1), strength, aw, hm,
                      text[:104] if code in ("P", "GC") else ""])
    # the officials with their positions (version 2): ESPN lists the two referees and the two linesmen in one list, in no fixed
    # order; the crew's whistle the simulation scores is the referees', so each name carries R, L or ? beside it
    offs = []
    for o in (((summ or {}).get("gameInfo") or {}).get("officials") or []):
        if not o.get("displayName"):
            continue
        pos = str(((o.get("position") or {}).get("name")) or "").lower()
        offs.append([o["displayName"], "R" if pos.startswith("ref") else ("L" if pos.startswith("lines") else "?")])
    last = max([pl[0] for pl in plays] + [3])
    return {"id": g["id"], "v": NHL_PBP_VERSION, "date": g.get("date"), "away": g.get("away"), "home": g.get("home"), "fa": g.get("fa"), "fh": g.get("fh"),
            "end": "SO" if last >= 5 else ("OT" if last == 4 else "REG"), "off": offs, "n": len(plays), "plays": plays, "kinds": kinds}


def nhl_pbp_stale(e):
    """A game stored by an earlier version of the pull (1: the officials without positions; 2: the penalties typed by
    their infraction missed): fetched again."""
    return int(e.get("v") or 1) < NHL_PBP_VERSION or any(isinstance(o, str) for o in (e.get("off") or []))


def make_nhl_pbp(date_iso, out_dir, log, season=None):
    """nhl-pbp-SEASON.json: every regular-season game's events from ESPN, one call a game, written every NBA_LEDGER_FLUSH
    so a run can be stopped and resumed. This season up to date_iso, or a past season with --season."""
    d0 = dt.date.fromisoformat(date_iso)
    current = "%d%d" % ((d0.year if d0.month >= 8 else d0.year - 1), (d0.year if d0.month >= 8 else d0.year - 1) + 1)
    season = nhl_season8(season) if season else current
    past = season != current
    path = os.path.join(out_dir, "nhl-pbp-%s.json" % season)
    doc = None
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        if doc.get("format") != NHL_PBP_FORMAT:
            doc = None
    doc = doc or {"format": NHL_PBP_FORMAT, "version": NHL_PBP_VERSION, "season": season, "codes": NHL_PBP_CODES, "games": []}
    doc["version"] = NHL_PBP_VERSION
    byid = {g["id"]: g for g in doc["games"]}
    stale = sum(1 for e in byid.values() if nhl_pbp_stale(e))
    log("NHL play-by-play %s: %d game%s already in the file%s." % (season, len(byid), "" if len(byid) == 1 else "s",
                                                                   (", %d from the first version (fetched again for the officials' positions)" % stale) if stale else ""))
    # the nightly run lists only the days since the file's last game (a day a call); a past season, or a file with stale games, lists the season
    last_date = max([e.get("date") or "" for e in byid.values()] + [""]) if byid and not stale else ""
    from_iso = (dt.date.fromisoformat(last_date) - dt.timedelta(days=1)).isoformat() if last_date and not past else None
    games = nhl_games_from_espn(season, None if past else date_iso, log, from_iso=from_iso)
    todo = [g for g in games if g["id"] not in byid or nhl_pbp_stale(byid[g["id"]])]
    log("%d final%s listed%s, %d to fetch; the file is written every %d." % (len(games), "" if len(games) == 1 else "s", (" from %s" % from_iso) if from_iso else "", len(todo), NBA_LEDGER_FLUSH))

    def flush():
        doc["games"] = sorted(byid.values(), key=lambda g: ((g.get("date") or ""), g.get("id") or ""))
        doc["through"] = date_iso if not past else "%d-06-30" % (int(season[:4]) + 1)
        doc["generated"] = now_utc()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, separators=(",", ":"))
    done, empty = 0, 0
    for g in todo:
        try:
            summ = fetch_json(ESPN_NHL + "/summary?event=%s" % g["id"], timeout=NBA_CDN_TIMEOUT, cache=False)
            e = nhl_pbp_compact(g, summ)
        except Exception as ex:  # noqa: BLE001
            log("  game %s (%s, %s @ %s): no summary (%s)" % (g["id"], g.get("date"), g.get("away"), g.get("home"), ex))
            continue
        if not e["n"]:
            empty += 1
        byid[g["id"]] = e
        done += 1
        if done % NBA_LEDGER_FLUSH == 0:
            flush()
            log("  %d fetched (%s); written." % (done, g.get("date")))
    flush()
    log("Added %d game%s (%d with no plays). Wrote %s with %d games." % (done, "" if done == 1 else "s", empty, path, len(byid)))
    return path


# ---- the hockey simulation (29 Oct 2026): nhlsim.py beside this file ------------
# The user: "a simulation for the NHL model too, same set up as the NBA one,
# focused on total goals, first period totals and full game totals", and "the
# NHL simulation will be the final decision for the recommendation on the
# totals". The slate run plays each game NHL_SIM_RUNS times, twice: the sim's
# own view (each club's shot rates and quality by strength state from
# MoneyPuck's shot file, the minors from ESPN's play-by-play, the named
# goalies' goals against expected, the crew's whistle, home ice, rest) and the
# market-anchored view (the same game at the carded book's total and
# moneyline from the day's odds run, for the first period and the team
# totals). The row carries both as histograms; the page reads the chance of
# any line without re-running, and lets the sim decide the totals.
try:
    import nhlsim
except ImportError:   # the file is not beside slate.py: the slate runs without the sim
    nhlsim = None
NHL_SIM_RUNS = 10000
NHL_SHOTS_URL = "https://peter-tanner.com/moneypuck/downloads/shots_%s.zip"   # MoneyPuck's shot file for a season, by the year it starts (moneypuck.com/data.htm)
NHL_SHOTS_FORMAT = "callsheet3.nhl-shots"
NHL_SHOTS_MAX_AGE = 10 * 3600     # the current season's tallies are rebuilt from a fresh download after this many seconds
NHL_TEND_FILE = "nhl-tend.json"   # tools_nhl_tendencies.py: the league's measured constants, the referees' and clubs' minors a game
NHL_SIM_CREW_K = 25.0             # a referee's minors a game is worth half the league's at this many games


def nhl_shots_path(out_dir, season8):
    return os.path.join(out_dir, "nhl-shots-%s.json" % season8)


def nhl_prior_season8(season8):
    y = int(str(season8)[:4])
    return "%d%d" % (y - 1, y)


def make_nhl_shots(date_iso, out_dir, log, season=None, force=False):
    """nhl-shots-SEASON.json: MoneyPuck's shot file for the season (every unblocked shot with its strength state, its expected
    goals, the goalie), downloaded as the zip and compacted to per-game tallies (nhlsim.shots_tallies). When the site cannot
    be reached, shots_YEAR.zip or shots_YEAR.csv beside slate.py is read instead. A past season's file is kept once built;
    the current season's is rebuilt when older than NHL_SHOTS_MAX_AGE."""
    if not nhlsim:
        raise RuntimeError("nhlsim.py is not beside slate.py")
    d0 = dt.date.fromisoformat(date_iso)
    current = "%d%d" % ((d0.year if d0.month >= 8 else d0.year - 1), (d0.year if d0.month >= 8 else d0.year - 1) + 1)
    season8 = nhl_season8(season) if season else current
    year = season8[:4]
    path = nhl_shots_path(out_dir, season8)
    if os.path.exists(path) and not force:
        age = time.time() - os.path.getmtime(path)
        if season8 != current or age < NHL_SHOTS_MAX_AGE:
            with open(path, "r", encoding="utf-8") as f:
                doc = json.load(f)
            if doc.get("format") == NHL_SHOTS_FORMAT:
                log("Shots %s: %d games in %s (%s), kept." % (season8, len(doc.get("games") or {}), os.path.basename(path), "a past season" if season8 != current else "%.0f minutes old" % (age / 60)))
                return path
    csv_path, src = os.path.join(out_dir, "shots_%s.csv" % year), ""
    try:
        import zipfile
        req = urllib.request.Request(NHL_SHOTS_URL % year, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=180) as r:
            raw = r.read()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            member = next((n for n in z.namelist() if n.lower().endswith(".csv")), None)
            if not member:
                raise RuntimeError("no csv in the zip")
            with z.open(member) as fin, open(csv_path, "wb") as fout:
                fout.write(fin.read())
        src = "moneypuck.com (%s, %.1f MB)" % (NHL_SHOTS_URL % year, len(raw) / 1e6)
    except Exception as e:  # noqa: BLE001
        local_zip = os.path.join(out_dir, "shots_%s.zip" % year)
        if os.path.exists(local_zip):
            import zipfile
            with zipfile.ZipFile(local_zip) as z:
                member = next((n for n in z.namelist() if n.lower().endswith(".csv")), None)
                with z.open(member) as fin, open(csv_path, "wb") as fout:
                    fout.write(fin.read())
            src = "shots_%s.zip beside slate.py (the site could not be reached: %s)" % (year, e)
        elif os.path.exists(csv_path):
            src = "shots_%s.csv beside slate.py (the site could not be reached: %s)" % (year, e)
        else:
            raise RuntimeError("could not download MoneyPuck's shots_%s.zip (%s) and there is no shots_%s.zip or .csv beside slate.py; download it from moneypuck.com/data.htm" % (year, e, year))
    tal = nhlsim.shots_tallies(csv_path)
    doc = {"format": NHL_SHOTS_FORMAT, "version": 1, "season": season8, "year": year, "generated": now_utc(), "source": src, "credit": "MoneyPuck.com", "games": tal["games"]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"))
    log("Shots %s: %d games from %s -> %s." % (season8, len(tal["games"]), src, os.path.basename(path)))
    return path


def nhl_load_shots(out_dir, season8):
    p = nhl_shots_path(out_dir, season8)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as f:
        d = json.load(f)
    return d if d.get("format") == NHL_SHOTS_FORMAT else None


def nhl_load_pbp(out_dir, season8):
    p = os.path.join(out_dir, "nhl-pbp-%s.json" % season8)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as f:
        d = json.load(f)
    return d if d.get("format") == NHL_PBP_FORMAT else None


def nhl_load_tend(out_dir):
    p = os.path.join(out_dir, NHL_TEND_FILE)
    if not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def nhl_sim_league(tend):
    """nhlsim.LEAGUE with the tendencies file's measured block on top (the keys with integer maps restored)."""
    lg = dict(nhlsim.LEAGUE)
    for k, v in ((tend or {}).get("league") or {}).items():
        if k in ("score_rate", "score_q", "pull") and isinstance(v, dict):
            lg[k] = {int(m): x for m, x in v.items()}
        else:
            lg[k] = v
    return lg


def nhl_pbp_by_gid(pbp_doc, ledger_games):
    """{gid5: plays} from a play-by-play file, matched to the ledger's games by date and clubs (the shot file keys games by
    the NHL id's last five digits; ESPN keys them its own way)."""
    if not pbp_doc or not ledger_games:
        return {}
    by_key = {(g.get("date"), g.get("away"), g.get("home")): str(g["id"])[-5:] for g in ledger_games if g.get("id")}
    out = {}
    for e in pbp_doc.get("games") or []:
        gid = by_key.get((e.get("date"), e.get("away"), e.get("home")))
        if gid:
            out[gid] = e["plays"]
    return out


def nhl_sim_setup(date_iso, out_dir, season8, ledger_games, log):
    """What the slate's simulation needs, refreshed and loaded: this season's play-by-play (ESPN, the days since the last
    game), this season's and last season's shot tallies (MoneyPuck), the tendencies file, and every club's profile before
    date_iso. Returns {"prof", "tend", "league", "runs"} or None, with the reasons logged."""
    if not nhlsim:
        log("Simulation: nhlsim.py is not beside slate.py; the rows carry no sim.")
        return None
    season8 = str(season8)
    prior8 = nhl_prior_season8(season8)
    try:
        make_nhl_pbp(date_iso, out_dir, log, season8)
    except Exception as e:  # noqa: BLE001
        log("Simulation: the play-by-play could not be refreshed (%s); the file in the folder stands." % e)
    try:
        make_nhl_shots(date_iso, out_dir, log, season8)
    except Exception as e:  # noqa: BLE001
        log("Simulation: %s" % e)
    this_doc = nhl_load_shots(out_dir, season8)
    prior_doc = nhl_load_shots(out_dir, prior8)
    if not prior_doc:
        try:
            make_nhl_shots(date_iso, out_dir, log, prior8)
            prior_doc = nhl_load_shots(out_dir, prior8)
        except Exception as e:  # noqa: BLE001
            log("Simulation: last season's shots are not in the folder (%s); the profiles start from the league." % e)
    if not this_doc and not prior_doc:
        log("Simulation: no shot tallies for %s or %s; the rows carry no sim." % (season8, prior8))
        return None
    tend = nhl_load_tend(out_dir)
    if not tend:
        log("Simulation: no %s in the folder; the league's a-priori constants stand and the crews are not scored." % NHL_TEND_FILE)
    league = nhl_sim_league(tend)
    for k, v in ((tend or {}).get("K") or {}).items():
        if k in nhlsim.K:
            nhlsim.K[k] = v
    dates = {str(g["id"])[-5:]: g.get("date") for g in (ledger_games or []) if g.get("id")}
    pbp_this = nhl_pbp_by_gid(nhl_load_pbp(out_dir, season8), ledger_games)
    prior_led = load_ledger(ledger_path(out_dir, prior8))
    prior_games = prior_led["games"] if prior_led else []
    pbp_prior = nhl_pbp_by_gid(nhl_load_pbp(out_dir, prior8), prior_games)
    tal_this = {"season": season8, "games": (this_doc or {}).get("games") or {}}
    tal_prior = {"season": prior8, "games": (prior_doc or {}).get("games") or {}} if prior_doc else None
    prof = nhlsim.profiles(tal_this, dates, date_iso, pbp=pbp_this, prior_tallies=tal_prior, prior_pbp=pbp_prior, league=league)
    n_this = sum(1 for gid in tal_this["games"] if dates.get(gid) and dates[gid] < date_iso)
    log("Simulation: profiles for %d clubs from %d games of %s (%d with play-by-play)%s, %d goalies; %s." % (
        len(prof["teams"]), n_this, season8, sum(1 for gid in pbp_this if dates.get(gid) and dates[gid] < date_iso),
        (" and %d of %s" % (len(tal_prior["games"]), prior8)) if tal_prior else "", len(prof["goalies"]),
        "the league's constants measured (%s, %s games)" % (NHL_TEND_FILE, tend.get("games")) if tend else "a-priori constants"))
    return {"prof": prof, "tend": tend, "league": league, "runs": NHL_SIM_RUNS}


def nhl_sim_crew(refs, tend):
    """The crew's whistle: the referees' minors a game (both sides) against the league's, each shrunk toward the league by
    games/(games + K) and averaged; 1.0 without the file or the names."""
    if not refs or not tend or not tend.get("refs") or not tend.get("league_minors"):
        return 1.0, []
    lg = float(tend["league_minors"])
    fs, used = [], []
    for name in refs:
        r = tend["refs"].get(name)
        if not r:
            continue
        g = float(r.get("games") or 0)
        f = ((r["minors"] * g + NHL_SIM_CREW_K * lg) / (g + NHL_SIM_CREW_K)) / lg
        fs.append(f)
        used.append([name, int(g), round(r["minors"], 2)])
    if not fs:
        return 1.0, []
    return sum(fs) / len(fs), used


def nhl_day_odds(out_dir, date_iso):
    """The day's odds run (odds-DATE.json) by matchup: {(away nick, home nick): inputs}."""
    p = os.path.join(out_dir, "odds-%s.json" % date_iso)
    if not os.path.exists(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    for g in d.get("games") or []:
        if g.get("sport") == "NHL":
            out[(g.get("away"), g.get("home"))] = dict(g.get("inputs") or {}, book=g.get("book") or "")
    return out


def _devig(po, pu):
    try:
        a, b = implied_prob(float(po)), implied_prob(float(pu))
    except (TypeError, ValueError):
        return None
    return a / (a + b) if a + b > 0 else None


def implied_prob(price):
    p = float(price)
    return 100.0 / (p + 100.0) if p > 0 else -p / (-p + 100.0)


def nhl_sim_block(sim, aab, hab, away, home, date_iso, picks, refs, odds, log):
    """The row's nhlsim block: both views' histograms, the anchor, the profiles and the goalies as the sim saw them."""
    prof = sim["prof"]
    crew, crew_used = nhl_sim_crew(refs, sim.get("tend"))
    gk = {"away": str(picks.get("away")) if picks.get("away") is not None else None, "home": str(picks.get("home")) if picks.get("home") is not None else None}
    setup = nhlsim.setup_from_profiles(prof, aab, hab, date_iso, goalies=gk, crew=crew)
    if not setup:
        log("  sim: no profile for %s (%s / %s); the row carries no sim." % ("both clubs" if not prof["teams"].get(aab) and not prof["teams"].get(hab) else (aab if not prof["teams"].get(aab) else hab), aab, hab))
        return None
    runs = sim.get("runs") or NHL_SIM_RUNS
    seed = int(re.sub(r"\D", "", date_iso + aab + hab) or "0") % 1000003 if False else abs(hash((date_iso, aab, hab))) % 1000003
    own = nhlsim.simulate(setup, n=runs, seed=seed)
    H = nhlsim.histograms(own)
    o = odds or {}
    line = float(o["line"]) if o.get("line") not in (None, "") else None
    p_over = _devig(o.get("op"), o.get("up")) if line is not None and o.get("op") not in (None, "") and o.get("up") not in (None, "") else None
    p_home = _devig(o.get("hml"), o.get("aml")) if o.get("hml") not in (None, "") and o.get("aml") not in (None, "") else None
    p1line = float(o["p1line"]) if o.get("p1line") not in (None, "") else None
    sm = nhlsim.summarize(own, {"total": line, "p1": p1line})
    block = {"v": nhlsim.VERSION, "runs": runs, "own": H, "mkt": None, "anchor": None, "shrink": nhlsim.SHRINK, "bands": nhlsim.BANDS, "crew": round(crew, 3), "refs": crew_used,
             "prof": {}, "credit": "MoneyPuck.com shot data; ESPN play-by-play"}
    for s, ab in (("away", aab), ("home", hab)):
        p = setup[s]
        block["prof"][s] = {"ab": ab, "n": p.get("n", 0), "rf": round(p["rf"], 3), "ra": round(p["ra"], 3), "qf": round(p["qf"], 3), "qa": round(p["qa"], 3), "fin": round(p.get("fin", 1.0), 3),
                            "ppr": round(p["ppr"], 3), "pkr": round(p["pkr"], 3), "pen": round(p["pen"], 3), "drawn": round(p["drawn"], 3), "b2b": bool(p.get("b2b")),
                            "gk": round(p.get("gk", 1.0), 3), "gk_shots": p.get("gk_shots", 0), "gk_name": p.get("gk_name") or ""}
    if line is not None and p_over is not None:
        setup2 = nhlsim.setup_from_profiles(prof, aab, hab, date_iso, goalies=gk, crew=crew)
        mkt = nhlsim.simulate_anchored(setup2, n=runs, seed=seed + 1, line=line, p_over=p_over, p_home=p_home)
        block["mkt"] = nhlsim.histograms(mkt)
        block["anchor"] = {"line": line, "op": o.get("op"), "up": o.get("up"), "p_over": round(p_over, 4), "p_home": round(p_home, 4) if p_home is not None else None,
                           "book": o.get("book") or "the book", "p1line": p1line, "p1op": o.get("p1op"), "p1up": o.get("p1up")}
    t, m, p1 = sm["total"], sm["margin"], sm["periods"][0]
    line_txt = "  sim, %s runs: total %.2f (median %d), first period %.2f, %s by %.2f, home win %.0f%%, overtime %.0f%%, empty-netters %.2f" % (
        "{:,}".format(runs), t["mean"], t["median"], p1["mean"], (home if m["mean"] >= 0 else away), abs(m["mean"]), 100 * sm["home_win"], 100 * sm["ot"], sm["en"])
    if line is not None and sm["markets"].get("total"):
        mt = sm["markets"]["total"]
        line_txt += "; at %s's %g the sim's own view says %s %.0f%% (%s)" % (block["anchor"]["book"] if block["anchor"] else "the book", line, mt["side"], 100 * mt["p_raw"], mt["band"])
    if p1line is not None and sm["markets"].get("p1"):
        mp = sm["markets"]["p1"]
        line_txt += "; first period at %g: %s %.0f%%" % (p1line, mp["side"], 100 * mp["p_raw"])
    log(line_txt)
    gl = []
    for s, nick in (("away", away), ("home", home)):
        p = block["prof"][s]
        gl.append("%s %s (goals against expected %.3f on %d shots)" % (nick, p["gk_name"] or "no goalie named", p["gk"], p["gk_shots"]) if p["gk_shots"] else "%s: no goalie line, a league goalie" % nick)
    log("  sim goalies: %s%s" % ("; ".join(gl), ("; crew x%.3f (%s)" % (crew, ", ".join("%s %.2f" % (u[0], u[2]) for u in crew_used))) if crew_used else "; no crew named"))
    if block["mkt"]:
        HM = block["mkt"]
        log("  sim, anchored to %s's %g (%s/%s): first period median %s (mean %.2f), the %s %.0f%% to win%s" % (
            block["anchor"]["book"], line, o.get("op"), o.get("up"), nhlsim.hist_quantile(HM["p"][0], 0.5), nhlsim.hist_mean(HM["p"][0]),
            home, 100 * (sum(c for i, c in enumerate(HM["margin"]["c"]) if HM["margin"]["lo"] + i > 0) / float(sum(HM["margin"]["c"]))),
            ("; first period at %g: OVER %.0f%%" % (p1line, 100 * nhlsim.hist_over(HM["p"][0], p1line)[0] / max(1e-9, 1 - nhlsim.hist_over(HM["p"][0], p1line)[1]))) if p1line is not None else ""))
    elif line is None:
        log("  sim: no odds-%s.json with this game in the folder, so no market view; run the odds first and the slate again for the anchored view." % date_iso)
    return block


# ---- the NBA slate ------------------------------------------------------------
# Today's games with the boxes the basketball book scores or shows (totals/nba.py):
# each club's ratings, pace and games to date from the running ledger, the
# league's own figures beside them, rest, the who-is-out list from the injury
# report with each player's own line (this season after NBA_PLAYER_MIN_GAMES
# games, LAST season's before that, by player id, so a traded man carries his
# own numbers to his new club), and the context lines with the tag that says
# what the sheet did with each fact. Built 15 Oct 2026, five days before the
# season. The lines and prices come from the odds run, never from here.
NBA_MIN_TEAM_GAMES = 5
NBA_PLAYER_MIN_GAMES = 3
NBA_REGULAR_MPG = 20.0
NBA_CTX_NOTABLE = 6
NBA_CTX_MIN_CLUBS = 16
NBA_FADE_UNTIL = 50
NBA_WATCHED = {"DEN": "Nuggets", "UTA": "Jazz"}
NBA_SEASON_DATES = {"deadline": "2027-02-04", "last_two_weeks": "2027-03-29", "end": "2027-04-11"}   # a priori for 2026-27 (totals/nba.py SEASON_DATES)
NBA_NICK = {"ATL": "Hawks", "BOS": "Celtics", "BKN": "Nets", "CHA": "Hornets", "CHI": "Bulls", "CLE": "Cavaliers", "DAL": "Mavericks", "DEN": "Nuggets",
            "DET": "Pistons", "GSW": "Warriors", "HOU": "Rockets", "IND": "Pacers", "LAC": "Clippers", "LAL": "Lakers", "MEM": "Grizzlies", "MIA": "Heat",
            "MIL": "Bucks", "MIN": "Timberwolves", "NOP": "Pelicans", "NYK": "Knicks", "OKC": "Thunder", "ORL": "Magic", "PHI": "76ers", "PHX": "Suns",
            "POR": "Trail Blazers", "SAC": "Kings", "SAS": "Spurs", "TOR": "Raptors", "UTA": "Jazz", "WAS": "Wizards"}
NBA_TRICODE = {v: k for k, v in NBA_NICK.items()}


def nba_club_game(g):
    """A game between two of the league's thirty clubs (13 Nov 2026). ESPN's
    scoreboard lists the All-Star games as regular-season finals (West @ East
    in 2024, three games of four made-up teams in 2025, four of three in
    2026), and the ledgers hold them: an All-Star's last games after the break
    then read as 8 to 28 minutes for a club that is not his (two 9-minute
    games take a 35-minute man's read to 23), and every regular of his own
    club counts as back from a game missed. Kept out of the ledger from here,
    and read out of the ledgers that hold them."""
    return bool(g) and g.get("away") in NBA_NICK and g.get("home") in NBA_NICK
NBA_CTX_TAGS = {
    "ratings_faded": ("faded", "faded: the market over-moves with early-season ratings, so the projection's lean goes on the line at −0.25 a point until fifty games, tagged"),
    "ratings_shown": ("shown", "shown, not scored: past fifty games a side the market has the ratings priced"),
    "pace": ("shown", "shown, not scored: pace alone measured null against the close; it feeds the projection"),
    "points": ("shown", "shown, not scored: season points per game measured null against the close"),
    "form": ("shown", "shown, not scored: the last ten ran the wrong way against the close both seasons"),
    "ft": ("shown", "shown, not scored: the crews predict the free throws and the total does not follow"),
    "record": ("shown", "shown, not scored: the spread is priced against the box score"),
    "stage": ("scored", "scored, tagged: the stage of the season goes on the line (+1.0 after the deadline, +2.0 in the last two weeks)"),
    "watched": ("label", "watched, not scored: a club the close has run under two seasons running, home and away"),
    "rest": ("label", "a label: rest measured inside the number against two seasons of closes"),
    "out": ("shown", "shown, not scored: announced absences are in the close; the card measures the late ones"),
    "move": ("shown", "shown, not scored: the current line is the anchor and the move is already inside it"),
}


def espn_json(path):
    return fetch_json(ESPN_NBA + path, timeout=NBA_CDN_TIMEOUT, cache=False)


def nba_nick_tricode(name):
    """'Boston Celtics' / 'Celtics' / 'Portland Trail Blazers' -> the tricode, or None."""
    s = str(name or "").strip()
    if not s:
        return None
    for nick, tri in NBA_TRICODE.items():
        if s == nick or s.endswith(" " + nick):
            return tri
    return None


def _ls_value(x):
    v = x.get("value") if x.get("value") is not None else x.get("displayValue")
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def nba_day_games(date_iso):
    """ESPN's scoreboard for a day: every game, scheduled or final, with its id,
    tricodes, nicknames, scores, the half-time score, the tip-off and the state."""
    doc = espn_json("/scoreboard?dates=%s&limit=100" % date_iso.replace("-", ""))
    out = []
    for ev in doc.get("events") or []:
        comp = ((ev.get("competitions") or [{}])[0]) or {}
        st = ((comp.get("status") or {}).get("type") or {})
        g = {"id": str(ev.get("id")), "date": nba_us_date(comp.get("date") or ev.get("date")) or date_iso, "t": comp.get("date") or ev.get("date"),
             "type": int(((ev.get("season") or {}).get("type") or 0)), "final": bool(st.get("completed")), "state": str(st.get("description") or st.get("name") or ""),
             "away": None, "home": None, "an": None, "hn": None, "fa": None, "fh": None, "ha": None, "hh": None,
             "venue": ((comp.get("venue") or {}).get("fullName")) or "", "odds": nba_espn_odds(comp)}
        for c in comp.get("competitors") or []:
            t = c.get("team") or {}
            side = "home" if c.get("homeAway") == "home" else "away"
            g[side] = espn_tricode(t.get("abbreviation"))
            g["hn" if side == "home" else "an"] = t.get("name") or t.get("shortDisplayName") or NBA_NICK.get(g[side])
            try:
                g["fh" if side == "home" else "fa"] = int(c.get("score")) if c.get("score") not in (None, "") else None
            except (TypeError, ValueError):
                pass
            ls = [_ls_value(x) for x in (c.get("linescores") or [])]
            if len(ls) >= 2 and ls[0] is not None and ls[1] is not None:
                g["hh" if side == "home" else "ha"] = ls[0] + ls[1]
        if g["away"] and g["home"]:
            out.append(g)
    return out


def nba_team_tables(ledger_games, date_iso):
    """Every club's season to date from the ledger, before a date: ratings per
    100, pace, points for and against, the last ten, free-throw rate, home and
    road records, the last game's date; and the league's rating and pace."""
    per, lg = {}, {"pts": 0, "poss": 0.0, "mins": 0.0, "tots": []}
    for g in sorted(ledger_games or [], key=lambda g: (g.get("date") or "", g.get("id") or "")):
        if not g.get("detail") or not g.get("sa") or not g.get("sh") or g.get("fa") is None or (g.get("date") or "") >= date_iso:
            continue
        pa = g["sa"]["fga"] - g["sa"]["oreb"] + g["sa"]["tov"] + NBA_PACE_FT * g["sa"]["fta"]
        ph = g["sh"]["fga"] - g["sh"]["oreb"] + g["sh"]["tov"] + NBA_PACE_FT * g["sh"]["fta"]
        tot = g["fa"] + g["fh"]
        for ab, pts, opts, p, op, line, home in ((g["away"], g["fa"], g["fh"], pa, ph, g["sa"], False), (g["home"], g["fh"], g["fa"], ph, pa, g["sh"], True)):
            d = per.setdefault(ab, {"pts": 0, "opts": 0, "poss": 0.0, "oposs": 0.0, "mins": 0.0, "n": 0, "tots": [], "fta": 0, "fga": 0, "hw": 0, "hl": 0, "rw": 0, "rl": 0, "last": None})
            d["pts"] += pts; d["opts"] += opts; d["poss"] += p; d["oposs"] += op; d["mins"] += line.get("min") or 240.0; d["n"] += 1
            d["tots"].append(tot); d["fta"] += line.get("fta") or 0; d["fga"] += line.get("fga") or 0; d["last"] = g["date"]
            won = pts > opts
            if home:
                d["hw" if won else "hl"] += 1
            else:
                d["rw" if won else "rl"] += 1
            lg["pts"] += pts; lg["poss"] += p; lg["mins"] += line.get("min") or 240.0
        lg["tots"].append(tot)
    out = {}
    for ab, d in per.items():
        out[ab] = {"ortg": 100.0 * d["pts"] / d["poss"], "drtg": 100.0 * d["opts"] / d["oposs"], "pace": d["poss"] * 48.0 / (d["mins"] / 5.0),
                   "n": d["n"], "ppg": d["pts"] / float(d["n"]), "oppg": d["opts"] / float(d["n"]), "l10": sum(d["tots"][-10:]) / float(len(d["tots"][-10:])),
                   "ftr": (d["fta"] / float(d["fga"])) if d["fga"] else None, "hw": d["hw"], "hl": d["hl"], "rw": d["rw"], "rl": d["rl"], "last": d["last"]}
    league = None
    if lg["poss"] > 0 and len(lg["tots"]) >= 20:
        league = {"ortg": 100.0 * lg["pts"] / lg["poss"], "pace": lg["poss"] * 48.0 / (lg["mins"] / 5.0), "n": len(lg["tots"]), "ppg": sum(lg["tots"]) / float(len(lg["tots"]))}
    return out, league


def nba_player_tables(ledger_games):
    """Every player's season line from the ledger, by id: games, minutes, points
    and plus-minus a game, starts, the club he last dressed for."""
    per = {}
    for g in sorted(ledger_games or [], key=lambda g: (g.get("date") or "", g.get("id") or "")):
        for key, ab in (("pa", g.get("away")), ("ph", g.get("home"))):
            for p in g.get(key) or []:
                d = per.setdefault(str(p[0]), {"n": p[1], "team": ab, "g": 0, "mins": 0.0, "pts": 0, "pm": 0, "starts": 0})
                d["n"], d["team"] = p[1], ab
                d["g"] += 1; d["mins"] += float(p[3] or 0); d["pts"] += int(p[4] or 0); d["pm"] += int(p[5] or 0); d["starts"] += int(p[2] or 0)
    return {pid: {"n": d["n"], "team": d["team"], "g": d["g"], "mpg": d["mins"] / d["g"], "ppg": d["pts"] / float(d["g"]), "pm": d["pm"] / float(d["g"]), "starts": d["starts"]}
            for pid, d in per.items() if d["g"]}


def espn_athlete_id(ath):
    """The player's ESPN id: the injury page's athlete carries none as a field
    (the user's page of 15 Oct 2026), only in his player-card link and his
    headshot; the box scores key him by the same number."""
    pid = str((ath or {}).get("id") or "")
    if pid:
        return pid
    for l in (ath or {}).get("links") or []:
        m = re.search(r"/id/(\d+)", str(l.get("href") or ""))
        if m:
            return m.group(1)
    m = re.search(r"/(\d+)\.png", str(((ath or {}).get("headshot") or {}).get("href") or ""))
    return m.group(1) if m else ""


def nba_injuries():
    """ESPN's injury page: {tricode: [{id, n, st, note, pos, c, ret}]} for every
    club listed. The club is the athlete's own on his entry, else the page's
    heading; the id is read off his links when the page gives none."""
    doc = espn_json("/injuries")
    out = {}
    for team in doc.get("injuries") or []:
        t = team.get("team") or {}
        ab_team = espn_tricode(t.get("abbreviation") or team.get("abbreviation") or "") or nba_nick_tricode(t.get("displayName") or team.get("displayName") or team.get("name"))
        for inj in team.get("injuries") or []:
            ath = inj.get("athlete") or {}
            det = inj.get("details") or {}
            ab = espn_tricode(((ath.get("team") or {}).get("abbreviation")) or "") or ab_team
            if not ab:
                continue
            fs = det.get("fantasyStatus") if isinstance(det.get("fantasyStatus"), dict) else {}
            name = ath.get("displayName") or ath.get("shortName") or "?"
            e = {"id": espn_athlete_id(ath) or name, "n": name, "st": str(inj.get("status") or fs.get("description") or ""),
                 "note": str(det.get("type") or det.get("detail") or "")[:60], "pos": str(((ath.get("position") or {}).get("abbreviation")) or "")}
            if inj.get("shortComment"):
                e["c"] = str(inj["shortComment"])[:200]
            if det.get("returnDate"):
                e["ret"] = str(det["returnDate"])[:10]
            out.setdefault(ab, []).append(e)
    return out


def _odds_num(s):
    """'o221.5' / 'u221.5' / '-1.5' / '+105' / 'EVEN' -> a number, or None."""
    t = str(s if s is not None else "").strip().lower().lstrip("ou")
    if t in ("even", "ev", "pk", "pick"):
        return 0.0 if t in ("pk", "pick") else 100.0
    try:
        return float(t.replace("+", ""))
    except ValueError:
        return None


def nba_espn_odds(comp):
    """DraftKings' numbers on ESPN's scoreboard, when the event carries them:
    the total with its prices, the home spread with its prices, the two
    moneylines, and the OPENING total and spread. Shown on the row and the
    opener filled; the carded lines still come from the odds run."""
    for o in comp.get("odds") or []:
        tot, ps, ml = o.get("total") or {}, o.get("pointSpread") or {}, o.get("moneyline") or {}
        c = lambda d, k: ((d.get(k) or {}).get("close") or {})   # noqa: E731
        op_ = lambda d, k: ((d.get(k) or {}).get("open") or {})  # noqa: E731
        d = {"book": (o.get("provider") or {}).get("name") or "the book", "total": _odds_num(o.get("overUnder")) if o.get("overUnder") is not None else _odds_num(c(tot, "over").get("line")),
             "op": _odds_num(c(tot, "over").get("odds")), "up": _odds_num(c(tot, "under").get("odds")),
             "sp": _odds_num(o.get("spread")) if o.get("spread") is not None else _odds_num(c(ps, "home").get("line")),
             "sph": _odds_num(c(ps, "home").get("odds")), "spa": _odds_num(c(ps, "away").get("odds")),
             "hml": _odds_num(c(ml, "home").get("odds")), "aml": _odds_num(c(ml, "away").get("odds")),
             "o_total": _odds_num(op_(tot, "over").get("line")), "o_sp": _odds_num(op_(ps, "home").get("line"))}
        if d["total"] is not None or d["sp"] is not None:
            return d
    return None


def nba_injuries_rotowire(injuries, lineups, lookups, log):
    """ESPN's injury report brought together with RotoWire's lineups page (26 Oct
    2026, the user: "can it be replaced with RotoWire, or together?"): together.
    ESPN is the broad list; RotoWire's page is the fresher one near tip, each
    club's five with the men who may not play under it. A man RotoWire marks
    Out or Doubtful joins his club's list when ESPN has him absent or milder;
    a man ESPN has Out or Doubtful but RotoWire shows in a CONFIRMED five is
    counted in, his status 'Starting per RotoWire'; an expected five only adds
    a note, since it is RotoWire's projection. `lookups` are player tables by
    id (each entry with a name `n`, and `team` when known) that give a RotoWire
    name its ESPN id. Returns the merged report and the notes made."""
    rw = (lineups or {}).get("rw") or {}
    merged = {ab: [dict(e) for e in lst] for ab, lst in (injuries or {}).items()}
    if not rw:
        return merged, []

    def find_id(name, ab):
        key = props_name_key(name)
        for same_club in (True, False):
            for tbl in lookups or []:
                for pid, e in (tbl or {}).items():
                    if props_name_key(e.get("n")) == key and (not same_club or e.get("team") == ab):
                        return pid
        return None
    notes = []
    for nick, v in rw.items():
        code = str(v.get("abbr") or "").upper()
        ab = nba_nick_tricode(nick) or RW_NBA_CODES.get(code, code)
        if not ab:
            continue
        lst = merged.setdefault(ab, [])
        by_key = {props_name_key(e["n"]): e for e in lst}
        club = NBA_NICK.get(ab, ab)
        for pos, name, st in v.get("maybe") or []:
            s = str(st or "").strip().lower()
            if not (s.startswith("out") or s.startswith("dou")):
                continue
            new_st = "Out" if s.startswith("out") else "Doubtful"
            e = by_key.get(props_name_key(name))
            if e is None:
                pid = find_id(name, ab)
                e = {"id": pid or name, "n": name, "st": new_st, "note": "per RotoWire", "pos": pos, "src": "rotowire"}
                lst.append(e)
                by_key[props_name_key(name)] = e
                notes.append("%s (%s) %s per RotoWire, not on ESPN's report" % (name, club, new_st.lower()))
            elif str(e.get("st") or "").lower() not in PROPS_OUT_STATUSES:
                notes.append("%s (%s) %s per RotoWire, %s on ESPN's report: counted out" % (name, club, new_st.lower(), e.get("st") or "listed"))
                e["note"] = ((e.get("note") + "; ") if e.get("note") else "") + "ESPN had him " + str(e.get("st") or "listed").lower() + ", RotoWire " + new_st.lower()
                e["st"] = new_st
        five = set(props_name_key(n) for _p, n in v.get("five") or [])
        for e in lst:
            if props_name_key(e["n"]) not in five or str(e.get("st") or "").lower() not in PROPS_OUT_STATUSES:
                continue
            if v.get("status") == "confirmed":
                notes.append("%s (%s) %s on ESPN's report but in RotoWire's confirmed five: counted in" % (e["n"], club, e["st"]))
                e["note"] = ((e.get("note") + "; ") if e.get("note") else "") + "ESPN had him " + str(e["st"]).lower()
                e["st"] = "Starting per RotoWire"
            else:
                notes.append("%s (%s) %s on ESPN's report, in RotoWire's expected five: counted out until the five is confirmed" % (e["n"], club, e["st"]))
                e["note"] = ((e.get("note") + "; ") if e.get("note") else "") + "RotoWire expects him to start"
    if notes:
        log("RotoWire's lineups page against ESPN's report: %d change%s." % (len(notes), "" if len(notes) == 1 else "s"))
        for n in notes:
            log("  " + n)
    else:
        log("RotoWire's lineups page agrees with ESPN's report: nothing to change.")
    return merged, notes


def nba_out_list(ab, injuries, players, prior_players):
    """The who-is-out list for one club: each listed player with his status and his
    own line, this season's after NBA_PLAYER_MIN_GAMES games, last season's before."""
    out = []
    for inj in injuries.get(ab, []):
        p, q = players.get(inj["id"]), prior_players.get(inj["id"])
        src = None
        if p and p["g"] >= NBA_PLAYER_MIN_GAMES:
            src, where = p, "this season"
        elif q:
            src, where = q, "last season"
        elif p:
            src, where = p, "this season"
        e = {"id": inj["id"], "n": inj["n"], "st": inj["st"], "note": inj["note"]}
        for k in ("c", "ret", "pos"):
            if inj.get(k):
                e[k] = inj[k]
        if src:
            e.update({"mpg": round(src["mpg"], 1), "ppg": round(src["ppg"], 1), "pm": round(src["pm"], 1), "src": where, "g": src["g"]})
            if where == "last season" and src.get("team") and src["team"] != ab:
                e["note"] = (e["note"] + "; " if e["note"] else "") + "with %s last season" % NBA_NICK.get(src["team"], src["team"])
        out.append(e)
    out.sort(key=lambda e: (-(e.get("mpg") or 0), e["n"]))
    return out


def nba_rest_days(table_entry, date_iso):
    if not table_entry or not table_entry.get("last"):
        return None
    try:
        return (dt.date.fromisoformat(date_iso) - dt.date.fromisoformat(table_entry["last"])).days - 1
    except ValueError:
        return None


def nba_stage(date_iso):
    s = NBA_SEASON_DATES
    if date_iso > s["end"]:
        return None
    if date_iso >= s["last_two_weeks"]:
        return "the last two weeks of the season: +2.0 on the line"
    if date_iso > s["deadline"]:
        return "after the trade deadline: +1.0 on the line"
    return None


def nba_context(sides, tables, date_iso):
    """The context lines for one game (the hockey card's shape, nhl_context)."""
    out = []
    allt = [t for t in (tables or {}).values() if t["n"] >= NBA_MIN_TEAM_GAMES]
    st = nba_stage(date_iso)
    if st:
        out.append(ctx_line_nba("stage", "game", st[0].upper() + st[1:] + "."))
    for s in sides:
        nick, side, ab = s["nick"], s["side"], s["ab"]
        t = (tables or {}).get(ab)
        if ab in NBA_WATCHED:
            out.append(ctx_line_nba("watched", side, "%s games ran over the close both seasons, home and away (Nuggets +5.1 / +4.3, Jazz +3.0 / +5.7)." % nick))
        if t and t["n"] >= NBA_MIN_TEAM_GAMES and len(allt) >= NBA_CTX_MIN_CLUBS:
            rk = "ratings_faded" if t["n"] < NBA_FADE_UNTIL else "ratings_shown"
            r, n = ctx_rank(t["ortg"], [x["ortg"] for x in allt])
            if nba_notable(r, n):
                out.append(ctx_line_nba(rk, side, "%s score %.1f per 100 possessions, %s in the league (%d games)." % (nick, t["ortg"], ctx_phrase(r, n, "best", "worst"), t["n"])))
            r, n = ctx_rank(t["drtg"], [x["drtg"] for x in allt], high_first=False)
            if nba_notable(r, n):
                out.append(ctx_line_nba(rk, side, "%s allow %.1f per 100 possessions, %s in the league (%d games)." % (nick, t["drtg"], ctx_phrase(r, n, "best", "worst"), t["n"])))
            r, n = ctx_rank(t["pace"], [x["pace"] for x in allt])
            if nba_notable(r, n):
                out.append(ctx_line_nba("pace", side, "%s play at %.1f possessions a game, %s in the league." % (nick, t["pace"], ctx_phrase(r, n, "fastest", "slowest"))))
            r, n = ctx_rank(t["ppg"], [x["ppg"] for x in allt])
            if nba_notable(r, n):
                out.append(ctx_line_nba("points", side, "%s score %.1f a game, %s in the league." % (nick, t["ppg"], ctx_phrase(r, n, "most", "fewest"))))
            r, n = ctx_rank(t["oppg"], [x["oppg"] for x in allt])
            if nba_notable(r, n):
                out.append(ctx_line_nba("points", side, "%s allow %.1f a game, %s in the league." % (nick, t["oppg"], ctx_phrase(r, n, "most", "fewest"))))
            r, n = ctx_rank(t["l10"], [x["l10"] for x in allt])
            if nba_notable(r, n):
                out.append(ctx_line_nba("form", side, "%s games have averaged %.1f points over the last ten, %s in the league." % (nick, t["l10"], ctx_phrase(r, n, "highest", "lowest"))))
            if t.get("ftr") is not None:
                fr = [x["ftr"] for x in allt if x.get("ftr") is not None]
                r, n = ctx_rank(t["ftr"], fr)
                if nba_notable(r, n):
                    out.append(ctx_line_nba("ft", side, "%s take %.2f free throws per field-goal attempt, %s in the league." % (nick, t["ftr"], ctx_phrase(r, n, "most", "fewest"))))
            hw, hl, rw, rl = t["hw"], t["hl"], t["rw"], t["rl"]
            if side == "home" and hw + hl >= 5 and (hw / float(hw + hl) >= 0.75 or hw / float(hw + hl) <= 0.25):
                out.append(ctx_line_nba("record", side, "%s are %d-%d at home." % (nick, hw, hl)))
            if side == "away" and rw + rl >= 5 and (rw / float(rw + rl) >= 0.65 or rw / float(rw + rl) <= 0.25):
                out.append(ctx_line_nba("record", side, "%s are %d-%d on the road." % (nick, rw, rl)))
        if s.get("rest") == 0:
            out.append(ctx_line_nba("rest", side, "%s on a back to back." % nick))
        mins = sum(e.get("mpg") or 0 for e in (s.get("out") or []) if str(e.get("st", "")).lower().startswith("out") and (e.get("mpg") or 0) >= NBA_REGULAR_MPG)
        names = [e["n"] for e in (s.get("out") or []) if str(e.get("st", "")).lower().startswith("out") and (e.get("mpg") or 0) >= NBA_REGULAR_MPG]
        if names:
            out.append(ctx_line_nba("out", side, "%s without %s: %.0f minutes a game of regulars." % (nick, ", ".join(names[:4]) + (" and more" if len(names) > 4 else ""), mins)))
    return out


def nba_notable(rank, n):
    return rank is not None and n >= NBA_CTX_MIN_CLUBS and (rank <= NBA_CTX_NOTABLE or rank > n - NBA_CTX_NOTABLE)


def ctx_line_nba(kind, side, text):
    s, tag = NBA_CTX_TAGS[kind]
    return {"side": side, "k": kind, "s": s, "t": text, "tag": tag}


NBA_INPUT_IDS = ("naort", "nhort", "nadrt", "nhdrt", "napace", "nhpace", "nagp", "nhgp", "nlrtg", "nlpace", "narest", "nhrest", "nbaout", "nbactx", "opened", "ncrew", "nbarefs", "nbalineup", "nbaform", "nbasim")

# ---- the simulation (25 Oct 2026): nbasim.py beside this file ------------------
# The slate run plays each game NBA_SIM_RUNS times, twice: the sim's own view
# (the ledger's ratings, pace and shot mix, who is out, rest, the crew) and the
# market-anchored view (the same game centred on the scoreboard book's total
# and spread, for the derivative markets). The row carries the distributions
# as histograms, so the page reads the chance of any line without re-running.
try:
    import nbasim
except ImportError:   # the file is not beside slate.py: the slate runs without the sim
    nbasim = None
NBA_SIM_RUNS = 10000       # the user, 25 Oct 2026: "make sure the simulation runs 10k times per matchup"; about two seconds a game
NBA_REF_LEAN_Z = 1.5       # an official, and a crew (the sum of its three), leans over or under at this z of its over/under record against the close
NBA_AGREE_SIM_P = 0.55     # the agreement rule (28 Oct 2026, tools_nba_total_agree.py): the sim's own view at this chance and the crew's lean on the same side
NBA_SIM_OUT_PPG = 0.075     # an OUT regular's cost, points per 100 possessions off his club's offence: his points a game times this (30 Oct 2026, measured within the club over two seasons of closes, 188 cases: a newly absent scorer costs 0.62 points of margin and 0.77 of total per 10 ppg at the close, nothing on the other side's scoring; the old 0.15 plus 0.03 a minute, split three fifths offence and two fifths defence, cost a 25-point man 4.7 points of margin, three times the market's)
NBA_SIM_OUT_MPG = 0.0       # his minutes a game add nothing beyond his points (the same measurement)
# Engine 3 (23 Nov 2026, the user: "see if the simulation needs to be realligned"; "Make it perfect bro"). Who PLAYED each night of
# three seasons, in date order, against 2,444 closing totals and spreads (lab sim_avail2*.py; the ledger's did-not-play lists are the
# injury page as it stood when a game was fetched and could not be used: 2,344 of 13,301 entries of 2024-25 played that night).
# A club's charge for its men out moves the closing spread by 0.89 of itself (the error 0.03) and the closing total by 0.64 (0.03),
# and the mean club carries 1.7 per 100 of charge on any night, which the level the ratings ride was earned with. Engine 2 took the
# whole charge off the club's own scoring and nothing for the mean: the margin right, the total 4.1 points under the close on those
# games and 2.9 under on this season's 207 logged rows. So the mean charge of the clubs on tonight's slate comes off each club's
# first; of what is left NBA_SIM_OUT_OWN comes off its own scoring and NBA_SIM_OUT_OPP goes on the other side's (their sum the
# margin's 0.90, their difference the total's 0.64). Held out a season at a time this carried as well as pricing each man by his
# share of the club's rating or crediting the men back (models B to E within 0.02 points of each other), so the simplest stands.
# The same games, engine 2 against engine 3: the total's centre 4.08 under the close against 0.05 over (by season -0.09, +0.31,
# -0.32); its mean miss to the close 5.02 against 3.43 and to the final 15.33 against 14.86 (the close itself 14.40; the gain 0.47
# a game, days resampled 0.30 to 0.65, nearer the final in 12 months of 15); the margin's miss and the winner's log loss unmoved
# (2.79 to the book, 11.21 to the final, 0.5962 against 0.5970). The day's mean against the season's to date or a shrunk blend:
# the same to the third decimal at every size of slate (sim_avail2_mean.py), so the day's own mean stands
NBA_SIM_OUT_OWN = 0.77      # of a club's charge against the slate's mean: off its own scoring, points per 100
NBA_SIM_OUT_OPP = 0.13      # of the same: on the other side's scoring
# The two files go together (27 Nov 2026). On 23 Nov the user copied the new slate.py into the folder and left the old nbasim.py
# beside it: the rows of 23, 24 and 25 Nov carry engine 3's mean and charge with "v": 2, so the rest in them is engine 2's (1.7 off
# the tired club, nothing on the other side) and the other side's 0.13 of the men out was never played. Nothing in the run said so.
# Now the run says so where the profiles are built and again as its last word, and every game's notes carry the line onto the page
NBA_SIM_NEEDS = 3           # the nbasim.py engine this slate.py is written for


def nba_sim_engine_note(mod=None):
    """None where the nbasim.py beside this file is the engine this slate.py is written for (or a later one); else the line the
    run shouts and every game's notes carry. `mod` stands in for the module in the selftest."""
    mod = nbasim if mod is None else mod
    if mod is None:
        return None
    try:
        v = int(getattr(mod, "VERSION", 0) or 0)
    except (TypeError, ValueError):
        v = 0
    if v >= NBA_SIM_NEEDS:
        return None
    return ("OLD nbasim.py: the nbasim.py in this folder is engine %d and this slate.py is written for engine %d. The two files go together: "
            "copy the nbasim.py that came with this slate.py over the old one and run the slate again (it is free). "
            "Until then the simulation's rest is engine %d's and the other side's share of the men out is not played." % (v, NBA_SIM_NEEDS, v))


def nba_sim_engine_shout(log, note):
    """The engine's mismatch as a block in the run's window."""
    for line in ("", "  " + "*" * 78, "  " + note, "  " + "*" * 78, ""):
        log(line)


# ---- the war machine (28 Nov 2026): nbawar.py beside this file -------------------
# The user: "I'm wondering if the simulation can be more like a war machine in regards to 'this battle has been replayed 10k
# times' and here is what's left after the dust settles", then "Go bro, build the player-level war machine". The props run
# replays each game man by man (nbawar.py, on nbasim's physics; each man's mean stays the props engine's own projection) and
# hands the page, for every projected prop, the chance of the over on the replays' shape and his odds shape, and for every
# game how any two of its lines move together across the same replays.
# Read on the 30 graded prop nights before it scored anything (20,061 props, 229 games; lab war_nights.py, war_singles.py,
# war_pairs2.py):
#   one prop: at the line the bell curve's chance is a hair the better of the two alone (Brier 0.2526 against the
#     replays' 0.2531, two standard errors; the book 0.2479) and inside the blend with the book the two come out the same
#     (0.2478 each), so the prop's own chance is NOT changed and the replays' is shown beside it. Away from the line the
#     replays' shape is the true one (where what he did fell in each one's range for him, ten bins that should each hold
#     a tenth: the curve 650 off even, the replays 55).
#   two lines in one game: of what the replays' tie moves a pair off the plain product, the share that showed up in the
#     results was 1.02 for two lines on one man (se 0.03), 0.93 for teammates (0.13), 1.22 for men of the two clubs (0.32);
#     through this run itself on 29 nights, with nobody told who would play: 1.02, 0.79 (0.16) and 0.70 (0.33).
#     The page's four fixed factors put one man's two lines at 37.2% where 32.1% landed; the tie puts them at 32.2%.
try:
    import nbawar
except ImportError:   # the file (or the nbasim.py it stands on) is not beside slate.py: the props run goes on without the replays
    nbawar = None
NBA_WAR_RUNS = 6000             # the replays a game: the count the graded nights were read at, about four seconds a game
NBA_WAR_NEEDS = 1               # the nbawar.py this slate.py is written for
PROPS_WAR_FILL = 9              # the men with no line posted who are played: the nine read to play the most
PROPS_WAR_FILL_K = (0.3, 1.6)   # their minutes are scaled inside these bounds so the club adds to its 240
PROPS_WAR_MIN_MEN, PROPS_WAR_MIN_MINUTES = 5, 150.0   # a club with fewer men or minutes than this in hand is not replayed
_WAR_HERE = object()


def nba_war_note(mod=_WAR_HERE, sim=_WAR_HERE):
    """None where the props run can replay its games: nbawar.py beside this file, the one this slate.py is written for, on
    an nbasim.py it can stand on. Else the line the run shouts and the file carries. `mod` and `sim` stand in for the two
    modules in the selftest (None for a file that is not there)."""
    mod = nbawar if mod is _WAR_HERE else mod
    sim = nbasim if sim is _WAR_HERE else sim

    def num(m, name):
        try:
            return int(getattr(m, name, 0) or 0)
        except (TypeError, ValueError):
            return 0
    if mod is None:
        return ("NO nbawar.py: the war machine's file is not in this folder (or the nbasim.py it stands on is not). The props run goes on "
                "without the replays: no replay chance or odds shape on a prop, and the same-game pairs keep their four fixed factors. "
                "Put the nbawar.py that came with this slate.py beside it; the next props run picks it up.")
    if num(mod, "VERSION") < NBA_WAR_NEEDS:
        return ("OLD nbawar.py: the nbawar.py in this folder is version %d and this slate.py is written for version %d. The files go together: "
                "copy the nbawar.py that came with this slate.py over the old one; the next props run picks it up. Until then the props run "
                "goes on without the replays." % (num(mod, "VERSION"), NBA_WAR_NEEDS))
    if sim is None or num(sim, "VERSION") < num(mod, "NEEDS_SIM"):
        return ("OLD nbasim.py for the war machine: nbawar.py stands on nbasim.py engine %d and the one in this folder is engine %d. "
                "Copy the nbasim.py that came with this slate.py over the old one; the next props run picks it up. Until then the props run "
                "goes on without the replays." % (num(mod, "NEEDS_SIM"), num(sim, "VERSION") if sim is not None else 0))
    return None
NBA_TEND_FILE = "nba-tend.json"


def nba_load_tend(out_dir):
    """nba-tend.json beside slate.py, or None."""
    tp = os.path.join(out_dir, NBA_TEND_FILE)
    if not os.path.exists(tp):
        return None
    try:
        with open(tp, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def nba_sim_out_charge(out_list):
    """A club's charge for its men out, points per 100 possessions: each listed-Out regular's points a game times
    NBA_SIM_OUT_PPG (30 Oct 2026). A doubtful or questionable man and a man under NBA_REGULAR_MPG minutes cost nothing."""
    cost = 0.0
    for e in out_list or []:
        if str(e.get("st", "")).lower().startswith("out") and (e.get("mpg") or 0) >= NBA_REGULAR_MPG:
            cost += NBA_SIM_OUT_PPG * (e.get("ppg") or 0) + NBA_SIM_OUT_MPG * (e.get("mpg") or 0)
    return cost


def nba_sim_out_mean(out_lists):
    """The mean charge of the clubs on tonight's slate (engine 3, 23 Nov 2026): what the level the ratings ride already
    carries for men out. None with no club."""
    costs = [nba_sim_out_charge(o) for o in out_lists or []]
    return (sum(costs) / len(costs)) if costs else None


def nba_sim_out_adj(out_list, mean=None):
    """(own scoring, defence) adjustments per 100 possessions from a club's who-is-out list. With the slate's mean charge
    (engine 3, 23 Nov 2026): the club's charge less the mean, NBA_SIM_OUT_OWN of it off its own scoring and NBA_SIM_OUT_OPP
    of it on the other side's (nbasim takes the second number off what the other side scores, so it is negative when the
    club has more out than the mean). A club with fewer out than the mean scores a little more and gives up a little less.
    With no mean (a caller with no slate around the game) the whole charge comes off the club's own scoring and the other
    side's does not move: engine 2's rule (30 Oct 2026), right for the margin and low for the total."""
    cost = nba_sim_out_charge(out_list)
    if mean is None:
        return -cost, 0.0
    c = cost - mean
    return -NBA_SIM_OUT_OWN * c, -NBA_SIM_OUT_OPP * c


def nba_sim_ft_factor(crew, refs):
    """The crew's free throws a game against the league's, 1.0 without a crew."""
    if not crew or not refs or not refs.get("lg") or not refs["lg"][1]:
        return 1.0
    rates = [refs["r"][n][1] for n in crew if refs["r"].get(n) and refs["r"][n][0] >= 20]
    if not rates:
        return 1.0
    return max(0.85, min(1.15, (sum(rates) / len(rates)) / refs["lg"][1]))


def nba_props_game_sim(prof, aab, hab, date_iso, runs, seed=None, out=None):
    """The simulation's own view of a game for the props run (26 Oct 2026, the
    user: "confirm the simulation is being run for the props as well, and
    attach the results to each prop"): each club's points with its middle
    half against its points a game by the ratings, the blowout chance, the
    pace, overtime. The scored part is the matchup lever in props_project;
    this is what the panel shows beside it. `out` is {"away": [...], "home":
    [...]} of listed-out men ({st, mpg, ppg}), the slate's absence cost taken
    off each club, so a run nearer tip carries the final injury report."""
    if not nbasim or not prof:
        return None
    adj_a, adj_h = nba_sim_out_adj((out or {}).get("away")), nba_sim_out_adj((out or {}).get("home"))
    setup = nbasim.setup_from_profiles(prof, aab, hab, date_iso, out_adj={"away": adj_a[0], "home": adj_h[0]})
    if not setup:
        return None
    setup["away"]["out_dadj"], setup["home"]["out_dadj"] = adj_a[1], adj_h[1]
    if seed is None:
        seed = sum(ord(c) for c in (date_iso + aab + hab)) % 100000
    own = nbasim.simulate(setup, n=runs, seed=seed)
    H = nbasim.histograms(own)
    mh = H["margin"]
    n = float(sum(mh["c"]))
    blowout = sum(c for i, c in enumerate(mh["c"]) if abs(mh["lo"] + i) >= 15) / n
    home_win = sum(c for i, c in enumerate(mh["c"]) if mh["lo"] + i > 0) / n
    emargin = sum(abs(mh["lo"] + i) * c for i, c in enumerate(mh["c"])) / n    # the expected size of the final margin, the game script (30 Oct 2026)

    def side(key, ab):
        h, t = H[key], prof["teams"].get(ab) or {}
        tot = float(sum(h["c"]))
        mean = sum((h["lo"] + i) * c for i, c in enumerate(h["c"])) / tot
        return {"median": nbasim.hist_quantile(h, 0.5), "p25": nbasim.hist_quantile(h, 0.25), "p75": nbasim.hist_quantile(h, 0.75), "mean": round(mean, 1),
                "ppg": round(t["ortg"] * t["pace"] / 100.0, 1) if t.get("ortg") and t.get("pace") else None}
    return {"runs": runs, "away": side("away", aab), "home": side("home", hab), "total": nbasim.hist_quantile(H["total"], 0.5),
            "margin": round(sum((mh["lo"] + i) * c for i, c in enumerate(mh["c"])) / n, 1), "home_win": round(home_win, 3), "ot": H["ot"],
            "blowout": round(blowout, 3), "emargin": round(emargin, 1), "poss": round(nbasim._pace_game(setup["away"], setup["home"], setup["league"]), 1),
            "level": (setup["league"].get("level") or {}).get("ortg"), "out": {"away": round(adj_a[0], 2), "home": round(adj_h[0], 2)}}


def nba_prop_sim_read(gs, home_side, proj):
    """What the game's simulation says for one prop: the club's points against
    its ratings' points a game, and his rate at his minutes scaled by that
    ratio in full (shown, not scored; the matchup lever carries it at half
    weight on the markets that measured)."""
    if not gs or not proj:
        return None
    s = gs["home" if home_side else "away"]
    ratio = (s["median"] / s["ppg"]) if s.get("ppg") else None
    read = round(proj["rate36"] / 36.0 * proj["mins"] * ratio, 1) if ratio else None
    return {"runs": gs["runs"], "team_pts": s["median"], "team_lo": s["p25"], "team_hi": s["p75"], "team_ppg": s["ppg"], "ratio": round(ratio, 3) if ratio else None,
            "read": read, "blowout": gs["blowout"], "ot": gs["ot"], "poss": gs["poss"], "home_win": gs["home_win"], "out": (gs.get("out") or {}).get("home" if home_side else "away", 0.0)}


def nba_sim_block(g, sides, prof, refs, crew, runs, log, out_mean=None):
    """The row's nbasim block: both views' histograms, the anchor, the profiles. `out_mean` is the slate's mean charge
    for men out (nba_sim_out_mean), which engine 3 takes off each club's before it prices it."""
    if not nbasim or not prof:
        return None
    adj_a, adj_h = nba_sim_out_adj(sides[0]["out"], out_mean), nba_sim_out_adj(sides[1]["out"], out_mean)
    out_adj = {"away": adj_a[0], "home": adj_h[0]}
    out_dadj = {"away": adj_a[1], "home": adj_h[1]}
    charge = {"away": nba_sim_out_charge(sides[0]["out"]), "home": nba_sim_out_charge(sides[1]["out"])}
    ftf = nba_sim_ft_factor(crew, refs)
    setup = nbasim.setup_from_profiles(prof, g["away"], g["home"], g.get("date") or "", ft_factor=ftf, out_adj=out_adj)
    if not setup:
        return None
    setup["away"]["out_dadj"], setup["home"]["out_dadj"] = out_dadj["away"], out_dadj["home"]
    seed = int(str(g.get("id") or "0")[-6:] or 0)
    own = nbasim.simulate(setup, n=runs, seed=seed)
    block = {"v": nbasim.VERSION, "runs": runs, "own": nbasim.histograms(own), "mkt": None, "anchor": None, "ft_factor": round(ftf, 3),
             "shrink": nbasim.SHRINK, "bands": nbasim.BANDS, "level": setup["league"].get("level"),   # the league's level the ratings ride (30 Oct 2026)
             "prof": {s: {"ortg": round(setup[s]["ortg"], 1), "drtg": round(setup[s]["drtg"], 1), "pace": round(setup[s]["pace"], 1), "n": setup[s].get("n", 0),
                          "b2b": bool(setup[s].get("b2b")), "r3in4": bool(setup[s].get("r3in4")), "out": round(out_adj[s], 2), "outo": round(-out_dadj[s], 2),
                          "charge": round(charge[s], 2), "a3": round(setup[s]["a3"], 3)} for s in ("away", "home")}}
    if out_mean is not None:
        block["out_mean"] = round(out_mean, 2)   # the slate's mean charge, off each club's before it is priced (engine 3)
    o = g.get("odds") or {}
    if o.get("total") is not None:
        setup2 = nbasim.setup_from_profiles(prof, g["away"], g["home"], g.get("date") or "", ft_factor=ftf, out_adj=out_adj)
        setup2["away"]["out_dadj"], setup2["home"]["out_dadj"] = out_dadj["away"], out_dadj["home"]
        mkt = nbasim.simulate_anchored(setup2, o["total"], o.get("sp"), n=runs, seed=seed + 1)
        block["mkt"] = nbasim.histograms(mkt)
        block["anchor"] = {"total": o["total"], "sp": o.get("sp"), "book": o.get("book") or "the book"}
    sm = nbasim.summarize(own, {"total": o.get("total"), "spread": o.get("sp")} if o else {})
    t, m = sm["total"], sm["margin"]
    line = "  sim, %s runs: total %.1f (middle half %g-%g), %s by %.1f, home win %.0f%%, overtime %.1f%%" % (
        "{:,}".format(runs), t["mean"], t["p25"], t["p75"], (sides[1]["nick"] if m["mean"] >= 0 else sides[0]["nick"]), abs(m["mean"]), 100 * sm["home_win"], 100 * sm["ot"])
    if o.get("total") is not None and sm["markets"].get("total"):
        mt = sm["markets"]["total"]
        line += "; at %s's %g the sim's own view says %s %.0f%% (%s)" % (block["anchor"]["book"], o["total"], mt["side"], 100 * mt["p_raw"], mt["band"])
    log(line)
    # the three voices on the total (28 Oct 2026): the sim's own view and the crew's lean on the scoreboard total, the
    # agreement rule the page scores (BET when they agree and the sheet is not against it; 59.2% on two seasons of closes)
    if o.get("total") is not None and sm["markets"].get("total") and refs and crew:
        z = 0.0
        for n in crew:
            d = refs["r"].get(n)
            if d and len(d) > 4 and (d[3] + d[4]):
                z += (d[3] - d[4]) / math.sqrt(d[3] + d[4])
        lean = "OVER" if z >= NBA_REF_LEAN_Z else "UNDER" if z <= -NBA_REF_LEAN_Z else None
        mt = sm["markets"]["total"]
        sim_side = mt["side"] if mt["p_raw"] >= NBA_AGREE_SIM_P else None
        if sim_side and lean == sim_side:
            log("  the three voices: the sim %s %.0f%% and the crew's lean %s (z %+.1f) agree: the agreement rule fires unless the sheet is BET the other way (59%% on two seasons of closes; the page reads the sheet)" % (
                sim_side, 100 * mt["p_raw"], lean, z))
        else:
            log("  the three voices: the sim %s %.0f%%%s, the crew %s (z %+.1f): no agreement rule" % (
                mt["side"], 100 * mt["p_raw"], "" if sim_side else " (short of 55%)", ("leans " + lean) if lean else "even", z))
    if block["mkt"]:
        h1, q4, tot = block["mkt"]["h1"], block["mkt"]["q"][3], block["mkt"]["total"]
        log("  sim, anchored to %g / %s: first half median %s (middle half %s-%s), fourth quarter median %s of %s" % (
            o["total"], ("%+g" % o["sp"]) if o.get("sp") is not None else "no spread", nbasim.hist_quantile(h1, 0.5), nbasim.hist_quantile(h1, 0.25), nbasim.hist_quantile(h1, 0.75),
            nbasim.hist_quantile(q4, 0.5), nbasim.hist_quantile(tot, 0.5)))
    return block

# ---- the crew: the day's assignments and each referee's line from the ledger ----
# The league posts the crews about 9 am Eastern on official.nba.com; the page
# reads a JSON feed by date (read against the user's download of 15 Oct 2026
# and live the same day: nba.Table.rows, one row a game, the tricodes in
# home_team_abbr / away_team_abbr and the game code, the officials as
# official1..3 with a usually-null fourth; the G League and the WNBA ride
# beside it). Shown on the Context card, never scored: against two seasons
# of closes crews predict the night's free throws (slope 0.60, t 7.3) and the
# total does not follow them (t -1.0), NBA.md. When the feed is not up the
# Crew box on the sheet takes the names by hand and the card composes the
# same line.
NBA_OFFICIALS_URL = "https://official.nba.com/wp-json/api/v1/get-game-officials?date=%s"
NBA_OFFICIALS_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
                         "Referer": "https://official.nba.com/referee-assignments/", "Accept": "application/json, text/plain, */*"}


# Each referee's games against the closing total over the backtest's two seasons,
# 2024-25 and 2025-26: the ledgers joined to KillerSports' closes, generated 15 Oct
# 2026 by tools_nba_ref_table.py (86 officials over 2442 joined games with a crew; [games, over, under, push] against the closing total). SHOWN on the
# Context card beside each official's free throws and points; not scored: the
# crew's own over/under residual to date measured +0.17 (t 1.0) against the
# close. With 86 officials a few sit two sigma from even by chance alone, so a
# tilt here is a watch until this season's record (from the odds log, beside
# it) says the same thing out of sample.
NBA_REF_OU = {
    "Aaron Smith": [38, 20, 18, 0], "Agon Abazi": [4, 1, 3, 0], "Andy Nagy": [126, 76, 50, 0],
    "Ashley Moyer-Gleich": [50, 26, 24, 0], "Ben Taylor": [80, 43, 36, 1], "Bill Kennedy": [77, 39, 38, 0],
    "Biniam Maru": [40, 21, 19, 0], "Brandon Adair": [80, 32, 48, 0], "Brandon Schwab": [103, 51, 51, 1],
    "Brent Barnaky": [122, 60, 62, 0], "Brent Haskill": [13, 6, 6, 1], "Brett Nansel": [69, 35, 33, 1],
    "Brian Forte": [117, 48, 69, 0], "CJ Washington": [103, 63, 39, 1], "Che Flores": [78, 46, 31, 1],
    "Chelisa Painter": [3, 0, 3, 0], "Courtney Kirkland": [120, 63, 57, 0], "Curtis Blair": [116, 47, 68, 1],
    "Danielle Scott": [92, 49, 43, 0], "Dannica Baroody": [38, 17, 21, 0], "David Guthrie": [48, 18, 29, 1],
    "Dedric Taylor": [75, 33, 42, 0], "Derek Richardson": [40, 19, 21, 0], "Derrick Collins": [81, 39, 42, 0],
    "Ed Malloy": [100, 44, 56, 0], "Eric Dalen": [107, 49, 58, 0], "Eric Lewis": [14, 10, 4, 0],
    "Evan Scott": [100, 51, 49, 0], "Gediminas Petraitis": [130, 61, 68, 1], "Gina Catanzariti": [3, 2, 1, 0],
    "Intae Hwang": [57, 27, 30, 0], "J.B. DeRosa": [101, 53, 47, 1], "J.D. Ralls": [37, 21, 15, 1],
    "J.T. Orr": [99, 44, 54, 1], "JD Ralls": [43, 15, 28, 0], "Jacyn Goble": [133, 68, 65, 0],
    "James Capers": [89, 56, 33, 0], "James Williams": [127, 60, 66, 1], "Jason Goldenberg": [116, 66, 50, 0],
    "Jenna Reneau": [44, 18, 26, 0], "Jenna Schroeder": [102, 45, 55, 2], "John Butler": [121, 57, 64, 0],
    "John Conley": [79, 44, 35, 0], "John Goble": [116, 63, 53, 0], "Jonathan Sterling": [92, 48, 44, 0],
    "Josh Tiven": [128, 67, 61, 0], "Justin Van Duyne": [129, 60, 68, 1], "Karl Lane": [113, 62, 49, 2],
    "Kevin Cutler": [123, 55, 67, 1], "Kevin Scott": [119, 56, 63, 0], "Klajdi Mulla": [3, 2, 1, 0],
    "Leon Wood": [40, 22, 18, 0], "Marat Kogut": [118, 61, 57, 0], "Marc Davis": [122, 71, 51, 0],
    "Marcy Williams": [2, 1, 1, 0], "Mark Lindsay": [125, 64, 61, 0], "Matt Boland": [36, 19, 17, 0],
    "Matt Kallio": [82, 47, 35, 0], "Matt Myers": [101, 56, 45, 0], "Michael Smith": [77, 39, 38, 0],
    "Mitchell Ervin": [127, 67, 59, 1], "Mousa Dagher": [113, 57, 55, 1], "Natalie Sago": [127, 57, 68, 2],
    "Nate Cearley": [8, 4, 4, 0], "Nate Green": [113, 58, 54, 1], "Nick Buchert": [127, 68, 59, 0],
    "Pat Fraher": [127, 71, 56, 0], "Pat O'Connell": [48, 20, 28, 0], "Phenizee Ransom": [119, 63, 54, 2],
    "Ray Acosta": [132, 66, 65, 1], "Robert Hussey": [93, 48, 45, 0], "Rodney Mott": [91, 43, 48, 0],
    "Scott Foster": [109, 66, 41, 2], "Scott Twardoski": [106, 54, 52, 0], "Sean Corbin": [120, 58, 62, 0],
    "Sean Wright": [105, 57, 48, 0], "Sha'Rae Mitchell": [76, 41, 35, 0], "Simone Jelks": [87, 50, 37, 0],
    "Suyash Mehta": [92, 49, 43, 0], "Tom Washington": [41, 15, 25, 1], "Tony Brothers": [112, 56, 54, 2],
    "Tre Maddox": [99, 62, 37, 0], "Tyler Ford": [124, 68, 56, 0], "Tyler Mirkovich": [4, 1, 3, 0],
    "Tyler Ricks": [67, 33, 33, 1], "Zach Zarba": [118, 58, 60, 0],
}


def _official_rows(doc):
    """Every dict in the feed that names a first official, wherever it sits."""
    out = []
    def walk(x):
        if isinstance(x, dict):
            if any(k in x for k in ("official1", "OFFICIAL1", "crew_chief", "referee1")):
                out.append(x)
            else:
                for v in x.values():
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(doc)
    return out


def nba_officials(date_iso):
    """{(away tricode, home tricode): [names]} for a date from the league's feed."""
    doc = fetch_json(NBA_OFFICIALS_URL % date_iso, headers=NBA_OFFICIALS_HEADERS, timeout=NBA_CDN_TIMEOUT, cache=False)
    if isinstance(doc, dict) and isinstance(doc.get("nba"), (dict, list)):
        doc = doc["nba"]   # the feed carries the G League and the WNBA beside the NBA
    out = {}
    for r in _official_rows(doc):
        low = {str(k).lower(): v for k, v in r.items()}
        names = []
        for k in ("official1", "official2", "official3", "crew_chief", "referee1", "referee2", "referee3", "umpire1", "umpire2"):
            v = low.get(k)
            if v and str(v).strip() and str(v).strip() not in names:
                names.append(str(v).strip())
        # the feed (the user's download of 15 Oct 2026): home_team_abbr / away_team_abbr are the league's tricodes, home_team / away_team the cities
        away = str(low.get("away_team_abbr") or low.get("away_team_abbreviation") or "").strip().upper()
        home = str(low.get("home_team_abbr") or low.get("home_team_abbreviation") or "").strip().upper()
        code = str(low.get("game_code") or "")
        if (len(away) != 3 or len(home) != 3) and "/" in code and len(code.split("/")[-1]) == 6:
            away, home = code.split("/")[-1][:3].upper(), code.split("/")[-1][3:].upper()
        if len(away) == 3 and len(home) == 3 and names:
            out[(espn_tricode(away), espn_tricode(home))] = names
    return out


def nba_season_ref_ou(this_season, odds_log):
    """{name: [over, under]} for this season: each ledger game with a crew graded
    against the close the odds run last saw (odds-log.json, by date and nicknames)."""
    out = {}
    if not this_season or not odds_log:
        return out
    try:
        with open(odds_log, encoding="utf-8") as f:
            logd = json.load(f)
    except (OSError, ValueError):
        return out
    for g in this_season:
        if not g.get("off") or g.get("fa") is None or g.get("fh") is None:
            continue
        an, hn = g.get("an") or NBA_NICK.get(g.get("away"), g.get("away")), g.get("hn") or NBA_NICK.get(g.get("home"), g.get("home"))
        last = (logd.get(odds_log_key("NBA", g.get("date") or "", an, hn)) or {}).get("last") or {}
        try:
            close = float(last.get("line"))
        except (TypeError, ValueError):
            continue
        tot = g["fa"] + g["fh"]
        if abs(tot - close) < 1e-9:
            continue
        for name in g["off"]:
            d = out.setdefault(str(name), [0, 0])
            d[0 if tot > close else 1] += 1
    return out


def _log_num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def nba_recent_form(games, ab, date_iso, logd, n=5):
    """The club's last n finals before the date, oldest first, from the ledger:
    the score, the half-time score (the first two quarters), and the close the
    odds run last saw for the game in odds-log.json (the total, the first-half
    total and the home spread), so the sheet can show the result against each.
    Shown, not scored (22 Oct 2026, the user: "the last 5 games for the teams
    like you do for NHL, with the first half, total and spread covered or no")."""
    mine = [g for g in (games or []) if g.get("fa") is not None and g.get("fh") is not None and (g.get("date") or "") < date_iso and ab in (g.get("away"), g.get("home"))]
    mine.sort(key=lambda g: (g.get("date") or "", str(g.get("id"))))
    out = []
    for g in mine[-n:]:
        home = g.get("home") == ab
        them = g.get("away") if home else g.get("home")
        qa, qh = g.get("qa") or [], g.get("qh") or []
        h1a = sum(qa[:2]) if len(qa) >= 2 else None
        h1h = sum(qh[:2]) if len(qh) >= 2 else None
        an, hn = g.get("an") or NBA_NICK.get(g.get("away"), g.get("away")), g.get("hn") or NBA_NICK.get(g.get("home"), g.get("home"))
        last = ((logd or {}).get(odds_log_key("NBA", g.get("date") or "", an, hn)) or {}).get("last") or {}
        out.append({"date": g.get("date"), "opp": NBA_NICK.get(them, them), "home": home,
                    "pf": g["fh"] if home else g["fa"], "pa": g["fa"] if home else g["fh"],
                    "h1f": h1h if home else h1a, "h1a": h1a if home else h1h, "end": g.get("end") or "REG",
                    "ctot": _log_num(last.get("line")), "ch1": _log_num(last.get("h1line")), "csp": _log_num(last.get("sp"))})
    return out


def nba_referee_tables(ledger_games, this_season=None, odds_log=None):
    """Each official's games, free throws and points a game over the ledgers, the
    league's over the same games, and his record against the close: the past two
    seasons' from NBA_REF_OU, this season's from the odds log.
    {"lg": [g, fta, pts], "r": {name: [g, fta, pts, over2, under2, over1, under1]}}."""
    per, lg = {}, [0, 0, 0]
    for g in ledger_games or []:
        if not g.get("off") or not g.get("sa") or not g.get("sh") or g.get("fa") is None or g.get("fh") is None:
            continue
        fta, pts = (g["sa"].get("fta") or 0) + (g["sh"].get("fta") or 0), g["fa"] + g["fh"]
        lg[0] += 1; lg[1] += fta; lg[2] += pts
        for name in g["off"]:
            d = per.setdefault(str(name), [0, 0, 0])
            d[0] += 1; d[1] += fta; d[2] += pts
    if not lg[0]:
        return None
    now = nba_season_ref_ou(this_season, odds_log)
    out = {}
    for n, d in per.items():
        past, cur = NBA_REF_OU.get(n) or [0, 0, 0, 0], now.get(n) or [0, 0]
        out[n] = [d[0], round(d[1] / float(d[0]), 1), round(d[2] / float(d[0]), 1), past[1], past[2], cur[0], cur[1]]
    return {"lg": [lg[0], round(lg[1] / float(lg[0]), 1), round(lg[2] / float(lg[0]), 1)], "r": out}


def nba_crew_summary(names, refs):
    """One printable line for the log: each named official's line, the league's beside."""
    if not refs:
        return ", ".join(names)
    bits = []
    for n in names:
        d = refs["r"].get(n)
        if not d:
            bits.append("%s no games in the ledger" % n)
            continue
        ou = (", over the close %d-%d the last two seasons" % (d[3], d[4])) if len(d) > 4 and (d[3] or d[4]) else ""
        ou += (", %d-%d this season" % (d[5], d[6])) if len(d) > 6 and (d[5] or d[6]) else ""
        bits.append("%s %.1f FTA / %.1f pts over %d%s" % (n, d[1], d[2], d[0], ou))
    return "; ".join(bits) + " (league %.1f / %.1f)" % (refs["lg"][1], refs["lg"][2])


def nba_odds_note(o, away, home):
    """One line on the row for the scoreboard's book: the numbers at the run and
    where they opened."""
    def price(p):
        return "%+.0f" % p if p is not None else "?"
    bits = []
    if o.get("total") is not None:
        bits.append("total %s (%s/%s)%s" % (fmt(o["total"], 1), price(o.get("op")), price(o.get("up")), (", opened %s" % fmt(o["o_total"], 1)) if o.get("o_total") is not None and abs(o["o_total"] - o["total"]) > 1e-9 else ""))
    if o.get("sp") is not None:
        fav = home if o["sp"] <= 0 else away
        ln = o["sp"] if o["sp"] <= 0 else -o["sp"]
        bits.append("%s %s (%s/%s)%s" % (fav, ("%+g" % ln) if ln else "pick", price(o.get("sph")), price(o.get("spa")),
                                        (", opened %+g" % (o["o_sp"] if o["sp"] <= 0 else -o["o_sp"])) if o.get("o_sp") is not None and abs(o["o_sp"] - o["sp"]) > 1e-9 else ""))
    if o.get("hml") is not None and o.get("aml") is not None:
        bits.append("moneyline %s %s / %s %s" % (home, price(o["hml"]), away, price(o["aml"])))
    return "%s on ESPN's scoreboard at the slate run: %s. Shown for the opener and as a check on the carded book; the lines come from the odds run." % (o.get("book") or "The book", "; ".join(bits))


# ---- the crowd on Kalshi: off (23 Nov 2026) --------------------------------------------------------------------
# Kalshi's game-winner, spread, total and team-total markets rode on the NBA row from 4 Nov 2026 (shown, never scored) and
# its player ladders on the props for a night (off on 5 Nov, the user: "remove the kalshi completely from the props").
# On 23 Nov the user took the rest off: "i'd like to remove the Kalshi from the NBA model as well". The fetch, the parser
# and the row's nbakalshi block went from the slate run and the odds run, and the page's panel, chips and record line with
# them. A row logged before then keeps its block in the user's backup; nothing reads it


def build_nba_game(g, date_iso, tables, league, players, prior_players, injuries, log, have_ledger=True, officials=None, refs=None, lineups=None, form=None, sim=None):
    away, home = g.get("an") or NBA_NICK.get(g["away"], g["away"]), g.get("hn") or NBA_NICK.get(g["home"], g["home"])
    inputs = {k: "" for k in NBA_INPUT_IDS}
    notes = []
    out = {"sport": "NBA", "gdate": date_iso, "away": away, "home": home, "gameId": g["id"], "first_tip_utc": g.get("t") or "", "venue": g.get("venue") or "",
           "status": g.get("state") or "", "inputs": inputs, "notes": notes}
    log("%s @ %s  (%s, %s UTC, %s)" % (away, home, out["venue"] or "venue ?", str(g.get("t") or "")[11:16] or "?", g.get("state") or "scheduled"))
    if g.get("type") == 1:
        notes.append("PRESEASON: the lines are thin and the rotations are not the season's; the record keeps it apart if you log it.")
    sides = []
    for side, ab, nick in (("away", g["away"], away), ("home", g["home"], home)):
        p = "a" if side == "away" else "h"
        t = (tables or {}).get(ab)
        cs = {"side": side, "ab": ab, "nick": nick, "rest": None, "out": []}
        if t and t["n"] >= NBA_MIN_TEAM_GAMES:
            inputs["n%sort" % p], inputs["n%sdrt" % p], inputs["n%space" % p] = fmt(t["ortg"], 1), fmt(t["drtg"], 1), fmt(t["pace"], 1)
            log("  %s ratings to date: %s / %s per 100, pace %s (%d games)" % (side, inputs["n%sort" % p], inputs["n%sdrt" % p], inputs["n%space" % p], t["n"]))
        elif t:
            notes.append("%s has %d game%s this season: the ratings are left blank until %d (the sheet's fade waits for ten)." % (nick, t["n"], "" if t["n"] == 1 else "s", NBA_MIN_TEAM_GAMES))
        elif have_ledger:
            notes.append("%s has no game in the ledger yet." % nick)
        inputs["n%sgp" % p] = str(t["n"]) if t else "0"
        rest = nba_rest_days(t, date_iso)
        if rest is not None:
            inputs["n%srest" % p] = str(max(0, rest))
            cs["rest"] = max(0, rest)
        cs["out"] = nba_out_list(ab, injuries, players, prior_players)
        for e in cs["out"]:
            if e.get("ret") and e["ret"] < date_iso:
                e["past"] = True   # the page's return date is before this game: the listing is likely stale
        if cs["out"]:
            regs = [e for e in cs["out"] if str(e.get("st", "")).lower().startswith("out") and (e.get("mpg") or 0) >= NBA_REGULAR_MPG]
            log("  %s injury report: %d listed%s" % (side, len(cs["out"]), ("; OUT regulars: " + ", ".join("%s %.0f min" % (e["n"], e["mpg"]) for e in regs)) if regs else ""))
        sides.append(cs)
    if league:
        inputs["nlrtg"], inputs["nlpace"] = fmt(league["ortg"], 1), fmt(league["pace"], 1)
    inputs["nbaout"] = json.dumps({"away": sides[0]["out"], "home": sides[1]["out"]}, separators=(",", ":"))
    # the starting fives (20 Oct 2026): RotoWire's expected or confirmed lineup for each
    # club with the men who may not play under it, shown beside the who-is-out list, never scored
    lu = {"away": None, "home": None}
    for s in sides:
        rw = nba_lineup_for(lineups, s["nick"], s["ab"])
        if rw:
            lu[s["side"]] = {"status": rw.get("status") or "", "five": rw.get("five") or [], "maybe": rw.get("maybe") or []}
            log("  %s starting five, RotoWire (%s): %s%s" % (s["side"], (rw.get("status") or "no status").upper(), ", ".join("%s %s" % (p, n) for p, n in lu[s["side"]]["five"]) or "none named",
                ("; may not play: " + ", ".join("%s (%s)" % (n, st or "?") for _, n, st in lu[s["side"]]["maybe"])) if lu[s["side"]]["maybe"] else ""))
        elif (lineups or {}).get("rw"):
            notes.append("No starting five on RotoWire for the %s yet." % s["nick"])
    if lu["away"] or lu["home"]:
        lu["src"] = "RotoWire"
        inputs["nbalineup"] = json.dumps(lu, separators=(",", ":"))
    elif (lineups or {}).get("why"):
        notes.append("No starting fives on the row: %s. The card's Starting five block stays empty; run the slate again later." % lineups["why"])
    # recent form (22 Oct 2026): each side's last five from the ledger with the close the odds run saw; shown, not scored
    if form and (form.get("away") or form.get("home")):
        inputs["nbaform"] = json.dumps(form, separators=(",", ":"))
        for side in ("away", "home"):
            fs = form.get(side) or []
            if not fs:
                continue
            w = sum(1 for x in fs if x["pf"] > x["pa"])
            ov = sum(1 for x in fs if x["ctot"] is not None and x["pf"] + x["pa"] > x["ctot"])
            un = sum(1 for x in fs if x["ctot"] is not None and x["pf"] + x["pa"] < x["ctot"])
            log("  %s last %d: %d-%d%s, %.1f for and %.1f against" % (side, len(fs), w, len(fs) - w, (", over %d-%d against the close" % (ov, un)) if ov + un else "",
                                                                   sum(x["pf"] for x in fs) / float(len(fs)), sum(x["pa"] for x in fs) / float(len(fs))))
    for s in sides:
        if s["ab"] in NBA_WATCHED:
            notes.append("%s: a club the close has run under both seasons, home and away. Watched on the sheet, not scored." % s["nick"])
    try:
        ctx = nba_context(sides, tables, date_iso)
    except Exception as e:  # noqa: BLE001
        ctx = []
        notes.append("Could not build the context lines: %s" % e)
    o = g.get("odds")
    if o:
        notes.append(nba_odds_note(o, away, home))
        if o.get("o_total") is not None:
            inputs["opened"] = fmt(o["o_total"], 1)
        moves = []
        if o.get("o_total") is not None and o.get("total") is not None and abs(o["total"] - o["o_total"]) >= 1.0:
            moves.append("the total opened %s and sits %s, %s %g" % (fmt(o["o_total"], 1), fmt(o["total"], 1), "down" if o["total"] < o["o_total"] else "up", abs(o["total"] - o["o_total"])))
        if o.get("o_sp") is not None and o.get("sp") is not None and abs(o["sp"] - o["o_sp"]) >= 1.0:
            moves.append("%s opened %+g and sit %+g" % (home, o["o_sp"], o["sp"]))
        if moves:
            ctx.append(ctx_line_nba("move", "game", "%s: %s." % (o.get("book") or "The book", "; ".join(moves))))
    if ctx:
        inputs["nbactx"] = json.dumps(ctx, separators=(",", ":"))
        for c in ctx:
            log("  context: %s  [%s]" % (c["t"], c["s"]))
    if not injuries:
        notes.append("The injury report could not be read; the who-is-out list is empty. Check the league's report before betting.")
    if refs:
        inputs["nbarefs"] = json.dumps(refs, separators=(",", ":"))
    crew = (officials or {}).get((g["away"], g["home"]))
    if crew:
        inputs["ncrew"] = ", ".join(crew)
        log("  crew: " + nba_crew_summary(crew, refs))
    elif officials is not None:
        notes.append("No crew on the league's feed for this game yet (posted about 9 am Eastern): type the names in the Crew box when they are up.")
    # the simulation (25 Oct 2026): both views on the row as histograms
    if sim and sim.get("prof"):
        if sim.get("warn"):
            notes.append(sim["warn"])
        try:
            g2 = dict(g)
            g2["date"] = date_iso
            block = nba_sim_block(g2, sides, sim["prof"], refs, crew, sim.get("runs") or NBA_SIM_RUNS, log, out_mean=sim.get("out_mean"))
            if block:
                inputs["nbasim"] = json.dumps(block, separators=(",", ":"))
            else:
                notes.append("No simulation: a club has no profile in the ledgers yet.")
        except Exception as e:  # noqa: BLE001
            notes.append("The simulation failed for this game: %s" % e)
    for n in notes:
        log("  note: " + n)
    return out


def nba_prev_season(season):
    y = int(season[:4])
    return "%d-%02d" % (y - 1, y % 100)


def load_nba_ledger(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    if d.get("format") != NBA_LEDGER_FORMAT or not isinstance(d.get("games"), list):
        return None
    # the All-Star games a ledger holds are read out of it (13 Nov 2026): the file is left as it is, `exhibition` says how many
    club = [g for g in d["games"] if nba_club_game(g)]
    if len(club) != len(d["games"]):
        d["exhibition"] = len(d["games"]) - len(club)
        d["games"] = club
    return d


def nba_ledger_topup(date_iso, out_dir, log):
    """This season's ledger brought up to date before a slate or props run
    (25 Oct 2026, the user: "the props' last games show 10/23 and not 10/24
    for the players who were on yesterday"; the props had run before the
    ledger bat). The daily walk is a scoreboard call a day from two days
    before the ledger's last game and a summary a game, seconds for a night's
    finals, so neither run depends on the ledger having been run first. A
    failure is logged and the run goes on with what the file holds."""
    log("Bringing this season's ledger up to date first:")
    try:
        make_nba_ledger(date_iso, out_dir, log)
    except Exception as e:  # noqa: BLE001
        log("  Could not bring the ledger up to date (%s); the run goes on with the ledger as it is." % e)
    log("")


def make_nba_slate(date_iso, out_dir, log, topup=False, sim_runs=NBA_SIM_RUNS):
    if topup:
        nba_ledger_topup(date_iso, out_dir, log)
    games = [g for g in nba_day_games(date_iso) if not g["final"]]
    if not games:
        log("No NBA games on the feed for %s." % date_iso)
    season = nba_season_id(date_iso)
    led = nba_ledger_for(out_dir, season, log)                       # a ledger left in another folder is brought in (12 Nov 2026)
    prior = nba_ledger_for(out_dir, nba_prev_season(season), log)
    tables, league = nba_team_tables(led["games"] if led else [], date_iso)
    players = nba_player_tables(led["games"] if led else [])
    prior_players = nba_player_tables(prior["games"] if prior else [])
    if led:
        log("Ledger %s: %d games through %s; %d clubs with %d+ games." % (season, len(led["games"]), led.get("through"), sum(1 for t in tables.values() if t["n"] >= NBA_MIN_TEAM_GAMES), NBA_MIN_TEAM_GAMES))
    else:
        log("No ledger for %s in %s: run 'python slate.py nba-ledger' (Run NBA ledger.bat) and the ratings fill." % (season, out_dir))
    if prior:
        log("Last season's ledger: %d players' lines as the prior for the who-is-out list." % len(prior_players))
    else:
        log("No ledger for %s in the folder: a player with under %d games this season has no line on the who-is-out list." % (nba_prev_season(season), NBA_PLAYER_MIN_GAMES))
    if league:
        log("League to date: %.1f per 100 possessions, pace %.1f, %.1f points a game (%d games)." % (league["ortg"], league["pace"], league["ppg"], league["n"]))
    injuries = {}
    try:
        injuries = nba_injuries()
        log("Injury report: %d clubs, %d players listed." % (len(injuries), sum(len(v) for v in injuries.values())))
    except Exception as e:  # noqa: BLE001
        log("Could not read the injury report (%s)." % e)
    prior2 = nba_ledger_for(out_dir, nba_prev_season(nba_prev_season(season)), log)   # two seasons back, for the referees' lines only
    refs = nba_referee_tables((led["games"] if led else []) + (prior["games"] if prior else []) + (prior2["games"] if prior2 else []), led["games"] if led else [], odds_log_path(out_dir))
    if refs:
        log("Referees: %d officials' lines over %d ledger games%s (league %.1f free throws and %.1f points a game)." % (
            len(refs["r"]), refs["lg"][0], " across three seasons" if prior2 and prior else (" across two seasons" if prior else ""), refs["lg"][1], refs["lg"][2]))
    # the simulation's profiles (25 Oct 2026): every club before today, this season blended with last, the play-by-play's shot mix and rotations
    sim = None
    if sim_runs and nbasim and (led or prior):
        tend = nba_load_tend(out_dir)
        try:
            prof = nbasim.profiles_from_ledger(led["games"] if led else [], date_iso, prior_games=prior["games"] if prior else None, tend=tend)
            sim = {"prof": prof, "runs": sim_runs}
            log("Simulation: %d clubs profiled (%s), %s runs a game, %s." % (len(prof["teams"]), "this season blended with last" if prior else "this season only",
                                                                           "{:,}".format(sim_runs), ("the play-by-play's shot mix and rotations from %s" % NBA_TEND_FILE) if tend else "the league's shot mix (no %s in the folder)" % NBA_TEND_FILE))
            warn = nba_sim_engine_note()
            if warn:   # an older nbasim.py beside this slate.py (27 Nov 2026)
                sim["warn"] = warn
                nba_sim_engine_shout(log, warn)
        except Exception as e:  # noqa: BLE001
            log("Simulation: could not build the profiles (%s); the rows carry no sim." % e)
    elif sim_runs and not nbasim:
        log("Simulation: nbasim.py is not beside slate.py; the rows carry no sim.")
    officials = None
    try:
        officials = nba_officials(date_iso)
        log("Crews: %d game%s on the league's assignments feed." % (len(officials), "" if len(officials) == 1 else "s"))
    except Exception as e:  # noqa: BLE001
        log("Could not read the league's referee assignments (%s): type the crews in the Crew box from official.nba.com/referee-assignments." % e)
    lineups = nba_lineups(date_iso, log) if games else {}
    if (lineups or {}).get("rw"):   # the two reports together (26 Oct 2026): RotoWire's outs and confirmed starters into ESPN's list
        injuries, _rw_notes = nba_injuries_rotowire(injuries, lineups, [players, prior_players], log)
    if sim and games:   # engine 3 (23 Nov 2026): the mean charge for men out across the clubs on tonight's slate, off each club's before it is priced
        sim["out_mean"] = nba_sim_out_mean([nba_out_list(ab, injuries, players, prior_players) for g in games for ab in (g["away"], g["home"])])
        log("Simulation, the men out: the clubs on tonight's slate carry %.2f points per 100 of charge on average (%d clubs); each club is priced against that, %.0f%% off its own scoring and %.0f%% on the other side's." % (
            sim["out_mean"], 2 * len(games), 100 * NBA_SIM_OUT_OWN, 100 * NBA_SIM_OUT_OPP))
    try:
        with open(odds_log_path(out_dir), encoding="utf-8") as f:
            logd = json.load(f)
    except (OSError, ValueError):
        logd = {}
    rows = []
    for g in games:
        try:
            form = {"away": nba_recent_form(led["games"], g["away"], date_iso, logd), "home": nba_recent_form(led["games"], g["home"], date_iso, logd)} if led else None
            rows.append(build_nba_game(g, date_iso, tables, league, players, prior_players, injuries, log, have_ledger=bool(led and led.get("games")), officials=officials, refs=refs, lineups=lineups, form=form, sim=sim))
        except Exception as e:  # noqa: BLE001
            log("%s @ %s: FAILED (%s); left out of the slate" % (g.get("an"), g.get("hn"), e))
        log("")
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now_utc(), "source": "slate.py nba: ESPN's site API and the ledger", "games": rows}
    path = os.path.join(out_dir, "nba-slate-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    if not prior and LEDGER_FIND["on"]:
        ledger_shout(log, out_dir, nba_prev_season(season), "The who-is-out list and the simulation's club profiles in this slate rest on this season alone.")
    if sim and sim.get("warn"):
        nba_sim_engine_shout(log, sim["warn"])
    log("Wrote %s with %d game%s. Open The Super Model -> Saving -> Load slate; then run the odds for the lines." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


# ---- the early total (27 Nov 2026) ------------------------------------------------
# The user: "we could really be finding gaps or patterns to have this super model a lot more pinpoint. If something needs to go
# then lets remove it or lets enhance or optimize." Three seasons were swept for anything that beats the LATE number (lab
# sweep_*.py, 274 looks at 2,479 games) and nothing held; the two spots that looked best were then run on seasons they were not
# found on (16 from sportsbookreviewsonline.com's archive, two more from covers.com) and went level: the under after an overtime
# game 1,037-990, the over behind a tired favourite 419-436. What did hold is WHEN the bet is made. The engine's plain total
# (the two clubs' ratings into each other at the game's pace, rest in it, nobody out) against the number a day ahead of the tip,
# 1,880 games on three seasons: the line then moved the centre's way by 0.21 of the gap between them (the error 0.015); where
# they stood 8 or more apart it moved the centre's way 68 times to 18, by 2.8 points on average, and the centre's side at the
# early number won 54-38 (22-17, 24-16, 8-5 by season), which is what 2.8 points of a total are worth. By the morning of the game
# nothing is left: of 2024-25's gap at eleven in the morning the late number kept +0.007, and of this season's gap at the user's
# own slate run +0.019. On the sixteen archived seasons a cruder centre shows the same thing arriving: the opener kept nothing of
# the gap to 2014-15 and more every season since (0.03, 0.04, 0.05, 0.06, 0.08, 0.08, 0.10, 0.21 in 2022-23). The books post
# tomorrow's numbers earlier and softer than they used to, and they are right by the morning.
# So an evening run for TOMORROW's games. It reads the day's scoreboard for the number its book shows then, knows which clubs
# play TONIGHT (their game is not in the ledger yet, and they are on the second night tomorrow), and writes the plain centre,
# the number, the gap and the call (NBA_EARLY_GAP apart) for the page, which keeps the call at the number it was made at and
# measures it against the later numbers and the final.
NBA_EARLY_GAP = 8.0         # points between the plain centre and the evening's number at which the centre's side is a call
NBA_EARLY_OT = 1.0          # overtime's mean share of a game's points on top of the regulation centre, as the sweep measured it
NBA_EARLY_FORMAT = "callsheet2.early"


def nba_early_centre(setup):
    """The engine's plain total for a game's setup: nobody out, the league's whistle, rest as engine 3 prices it, and overtime's
    mean on top. The same number the sweep measured (lab sim_avail2.py's rat0_t with rest, and sweep_early.py's centre)."""
    lg = setup["league"]
    a, h = dict(setup["away"], out_adj=0.0, out_dadj=0.0), dict(setup["home"], out_adj=0.0, out_dadj=0.0)
    return nbasim._pace_game(a, h, lg) * (nbasim._target(a, h, lg, False) + nbasim._target(h, a, lg, True)) + NBA_EARLY_OT


def nba_early_rest(prof, tonight, on_iso):
    """The profiles with tonight's games counted: a club that plays on `on_iso`, the day before the early run's games, has not got
    that game in the ledger yet and would read as rested. Returns a copy of `prof` and the clubs it added a game for."""
    last, recent, added = dict(prof.get("last") or {}), dict((k, list(v)) for k, v in (prof.get("recent") or {}).items()), []
    for g in tonight or []:
        for ab in (g.get("away"), g.get("home")):
            if not ab or ab in added or (last.get(ab) or "") >= on_iso:
                continue
            last[ab] = on_iso
            recent.setdefault(ab, []).append(on_iso)
            added.append(ab)
    out = dict(prof)
    out["last"], out["recent"] = last, recent
    return out, added


def nba_early_to(centre, side):
    """The last half-point number at which the call still stands: an over up to it, an under down to it."""
    return math.floor((centre - NBA_EARLY_GAP) * 2.0 + 1e-9) / 2.0 if side == "OVER" else math.ceil((centre + NBA_EARLY_GAP) * 2.0 - 1e-9) / 2.0


def nba_early_entry(g, setup, date_iso, at):
    """One game of the early file: the plain centre, the number the scoreboard's book shows, the gap, and the call."""
    o = g.get("odds") or {}
    e = {"sport": "NBA", "gdate": date_iso, "away": g.get("an") or NBA_NICK.get(g["away"], g["away"]), "home": g.get("hn") or NBA_NICK.get(g["home"], g["home"]), "gameId": g.get("id"),
         "tip": g.get("t") or "", "at": at, "book": o.get("book") or "", "line": o.get("total"), "opened": o.get("o_total"), "centre": None, "gap": None, "side": "", "call": False, "to": None,
         "b2b": [False, False], "n": [0, 0]}
    if not setup:
        e["why"] = "a club has no profile in the ledgers yet"
        return e
    c = nba_early_centre(setup)
    e["centre"], e["b2b"], e["n"] = round(c, 1), [bool(setup["away"].get("b2b")), bool(setup["home"].get("b2b"))], [int(setup["away"].get("n") or 0), int(setup["home"].get("n") or 0)]
    if e["line"] is None:
        e["why"] = "no number on the scoreboard yet"
        return e
    gap = c - float(e["line"])
    e["gap"], e["side"] = round(gap, 1), ("OVER" if gap > 0 else "UNDER")
    e["call"] = abs(gap) >= NBA_EARLY_GAP - 1e-9
    e["to"] = nba_early_to(c, e["side"])
    return e


def make_nba_early(date_iso, out_dir, log, topup=False, day_games=None):
    """The evening run for the games of `date_iso` (tomorrow, by default): nba-early-DATE.json. `day_games` stands in for the
    scoreboard in the selftest."""
    day_games = day_games or nba_day_games
    prev_iso = (dt.date.fromisoformat(date_iso) - dt.timedelta(days=1)).isoformat()
    path = os.path.join(out_dir, "nba-early-%s.json" % date_iso)
    doc = {"format": NBA_EARLY_FORMAT, "version": 1, "date": date_iso, "generated": now_utc(), "gap": NBA_EARLY_GAP, "engine": getattr(nbasim, "VERSION", None),
           "source": "slate.py nba-early: the engine's plain total against the number the scoreboard's book shows the evening before", "games": []}
    if topup:
        nba_ledger_topup(prev_iso, out_dir, log)
    games = [g for g in day_games(date_iso) if not g.get("final") and g.get("type") != 1]
    log("The early total for %s: %d game%s on the feed." % (date_iso, len(games), "" if len(games) == 1 else "s"))
    season = nba_season_id(date_iso)
    led = nba_ledger_for(out_dir, season, log)
    prior = nba_ledger_for(out_dir, nba_prev_season(season), log)
    prof = None
    if not nbasim:
        log("nbasim.py is not beside slate.py: the early total is the simulation's own centre, so there is nothing to write.")
    elif not (led or prior):
        log("No ledger in %s: run 'python slate.py nba-ledger' (Run NBA ledger.bat) first." % out_dir)
    else:
        try:
            prof = nbasim.profiles_from_ledger(led["games"] if led else [], date_iso, prior_games=prior["games"] if prior else None, tend=nba_load_tend(out_dir))
        except Exception as e:  # noqa: BLE001
            log("Could not build the clubs' profiles (%s)." % e)
    warn = nba_sim_engine_note()
    if warn:
        nba_sim_engine_shout(log, warn)
    if prof and games:
        tonight = []
        try:
            tonight = [g for g in day_games(prev_iso) if g.get("type") != 1]
        except Exception as e:  # noqa: BLE001
            log("Could not read tonight's scoreboard (%s): a club that plays tonight will read as rested." % e)
        prof, added = nba_early_rest(prof, tonight, prev_iso)
        if added:
            log("Playing tonight (%s), so on the second night tomorrow: %s." % (prev_iso, ", ".join(sorted(NBA_NICK.get(ab, ab) for ab in added))))
        for g in games:
            doc["games"].append(nba_early_entry(g, nbasim.setup_from_profiles(prof, g["away"], g["home"], date_iso), date_iso, doc["generated"]))
    rows = doc["games"]
    for e in rows:
        if e["centre"] is None:
            log("  %s @ %s: %s." % (e["away"], e["home"], e.get("why") or "no centre"))
        elif e["line"] is None:
            log("  %s @ %s: the plain centre %s; %s." % (e["away"], e["home"], fmt(e["centre"], 1), e.get("why")))
        else:
            log("  %s @ %s: the plain centre %s against %s %s%s, %s %s%s" % (
                e["away"], e["home"], fmt(e["centre"], 1), (e["book"] + ("'" if e["book"].endswith("s") else "'s")) if e["book"] else "the book's", fmt(e["line"], 1), (" (opened %s)" % fmt(e["opened"], 1)) if e.get("opened") is not None and e["opened"] != e["line"] else "",
                fmt(abs(e["gap"]), 1), "over it" if e["gap"] > 0 else "under it", "  <== THE %s" % e["side"] if e["call"] else ""))
    calls, waiting = [e for e in rows if e["call"]], [e for e in rows if e["centre"] is not None and e["line"] is None]
    out = ["", "  " + "*" * 78]
    if calls:
        out.append("  THE EARLY TOTAL for %s: %d call%s. Bet tonight, at the number or better; by the morning it is gone." % (date_iso, len(calls), "" if len(calls) == 1 else "s"))
        for e in sorted(calls, key=lambda x: -abs(x["gap"])):
            out.append("    %s @ %s: Total %s %s (%s). Good %s %s." % (e["away"], e["home"], e["side"], fmt(e["line"], 1), e["book"] or "the book", "up to" if e["side"] == "OVER" else "down to", fmt(e["to"], 1)))
    else:
        near = sorted([e for e in rows if e["gap"] is not None], key=lambda x: -abs(x["gap"]))
        out.append("  THE EARLY TOTAL for %s: no call. %s" % (date_iso, ("No game stands %g or more from its number; the widest is %s @ %s at %s." % (NBA_EARLY_GAP, near[0]["away"], near[0]["home"], fmt(abs(near[0]["gap"]), 1))) if near else "No game has a number to read yet."))
    if waiting:
        out.append("  %d game%s no number on the scoreboard yet (%s): run this again later tonight." % (len(waiting), " has" if len(waiting) == 1 else "s have", ", ".join("%s @ %s" % (e["away"], e["home"]) for e in waiting)))
    out += ["  " + "*" * 78, ""]
    for line in out:
        log(line)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    if warn:
        nba_sim_engine_shout(log, warn)
    log("Wrote %s with %d game%s. Open The Super Model -> Saving -> Load slate and pick it: the page keeps each call at tonight's number." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


def nba_grade_what(date_iso, out_dir, entries, rows, log):
    """What happened on each man's game that night, per market, written into the
    grade file's box lines (27 Oct 2026, the user: "how come there is no info
    for their game yesterday?"): the same line the panel's last games carry,
    from the ledgers beside the slate with the night's own games added when
    the ledger has not caught up. Nothing fatal: a missing ledger logs a line."""
    season = nba_season_id(date_iso)
    led = nba_ledger_for(out_dir, season, log)
    prior = nba_ledger_for(out_dir, nba_prev_season(season), log)
    if not led and not prior:
        log("  no ledger beside the slate: the box lines carry no what-happened line (run the slate once and grade again)")
        return 0
    have = {str(g.get("id")) for g in (led or {}).get("games") or []}
    games = list((led or {}).get("games") or []) + [e for e in entries if str(e.get("id")) not in have]
    logs_last = nba_player_logs(prior["games"] if prior else [])
    logs_this = nba_player_logs(games, prior_logs=logs_last)
    paces = [g["pace"] for g in games if g.get("pace")]
    if len(paces) < 20 and prior:
        paces = [g["pace"] for g in prior["games"] if g.get("pace")]
    league_pace = (sum(paces) / len(paces)) if paces else None
    n = 0
    for row in rows:
        for pid, bl in (row.get("box") or {}).items():
            e1 = logs_this.get(pid)
            if not e1:
                continue
            night = [x for x in e1["g"] if x.get("d") == date_iso]
            if not night:
                continue
            gl, season_logs = night[-1], e1["g"]
            last_g = (logs_last.get(pid) or {}).get("g")
            what = {mk: props_game_factors(gl, season_logs, mk, league_pace, last_g) for mk, _api, _lab in PROPS_MARKETS}
            tries = {mk: props_game_tries(gl, season_logs, mk, last_g) for mk, _api, _lab in PROPS_MARKETS}   # the tries eighth (7 Nov 2026)
            while len(bl) < 6:
                bl.append(None)
            bl.append(what)
            bl.append(tries)
            n += 1
    return n


def make_nba_grade(date_iso, out_dir, log):
    games = nba_day_games(date_iso)
    rows, entries = [], []
    for g in games:
        away, home = g.get("an") or NBA_NICK.get(g["away"], g["away"]), g.get("hn") or NBA_NICK.get(g["home"], g["home"])
        if not g["final"] or g["fa"] is None or g["fh"] is None:
            log("%s @ %s: %s, not final; skipped" % (away, home, g.get("state") or "not started"))
            continue
        fin = {"fa": str(g["fa"]), "fh": str(g["fh"])}
        notes = []
        ha, hh = g.get("ha"), g.get("hh")
        # the summary page: the half-time score when the scoreboard has none, and
        # every player's box line for the Props tab (19 Oct 2026), by ESPN id
        box = None
        try:
            summ = espn_json("/summary?event=%s" % g["id"])
            e = nba_entry_from_espn({"id": g["id"], "date": date_iso}, summ)
            if (ha is None or hh is None) and len(e.get("qa") or []) >= 2 and len(e.get("qh") or []) >= 2:
                ha, hh = e["qa"][0] + e["qa"][1], e["qh"][0] + e["qh"][1]
            box = nba_props_box(e)
            entries.append(e)
        except Exception as ex:  # noqa: BLE001
            notes.append("Could not read the summary page (%s): no half-time score from it, and no box lines for the props." % ex)
        if ha is not None and hh is not None:
            fin["f5a"], fin["f5h"] = str(ha), str(hh)
        else:
            notes.append("No half-time score on the feed; type it by hand.")
        row = {"sport": "NBA", "gdate": date_iso, "away": away, "home": home, "gameId": g["id"], "finals": fin, "notes": notes}
        if box:
            row["box"] = box
        c = odds_close_for(odds_log_path(out_dir), "NBA", date_iso, away, home, tip=g.get("t"), notes=notes)
        if c:
            row["close"] = c
        log("%s @ %s: final %s-%s, at the half %s-%s%s" % (away, home, fin["fa"], fin["fh"], fin.get("f5a", "?"), fin.get("f5h", "?"), (" · close %s" % c["ctot"]) if c else ""))
        for n in notes:
            if "after tip" in n:
                log("  " + n)
        rows.append(row)
    try:
        nw = nba_grade_what(date_iso, out_dir, entries, rows, log)
        if nw:
            log("What happened on each man's game, per market, is on %d box lines for the Props tab's graded rows." % nw)
    except Exception as ex:  # noqa: BLE001
        log("  the what-happened lines failed (%s); the grade stands without them" % ex)
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now_utc(), "source": "slate.py nba-grade: ESPN's site API", "games": rows}
    path = os.path.join(out_dir, "nba-grade-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    log("Wrote %s with %d final%s. Load it into The Super Model the same way; it grades the card and the Props tab together." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


# ---- NBA player props (19 Oct 2026) ------------------------------------------
# The user: "set up another tab for player props... find the ideal scenario
# for player props". One file a day for The Super Model's Props tab: every
# player prop The Odds API lists on the day's games (points, rebounds,
# assists, threes, points + rebounds + assists), each with the book's line and
# prices, and beside it the slate's own projection from the ledgers' box lines:
#   rate x minutes      his per-minute rate this season, last season's as a
#                       prior at half its minutes (PROPS_PRIOR_CAP of them at
#                       most), times the minutes of his last PROPS_LAST_N games
#   regulars out        pooled over 2025-26 (26,628 player lines): every 30
#                       minutes a game of teammates missing who play 24+ adds
#                       1.42 minutes (t 36), 0.56 points per 36 (t 11) and
#                       0.09 assists per 36 (t 6); rebounds and threes moved
#                       nothing (t 0.6, 1.8), so they get no rate lift. SCORED
#   pace                the matchup's pace against the league's, in full
#   defence v position  the LEDGER's own table: what each defence allowed per
#                       minute to guards, forwards and centres against the
#                       league, this season shrunk toward last season's. A
#                       defence's lean over the first half of 2025-26 carried
#                       into its second half at 0.77 (points, t 8), 0.74
#                       (rebounds), 0.73 (assists) and 0.41 (threes), and
#                       those are the weights. HashtagBasketball's table is
#                       read beside it and SHOWN as a rank, never scored
#   home / road         SHOWN, not scored: a player's own split over the first
#                       half of 2025-26 predicted the second half's at r 0.08
# A projection built this way is unbiased (points +0.10 over 14,370 player-
# games; rebounds, assists and threes within 0.05) and misses by k x sqrt
# (projection) one sigma, k measured per market (PROPS_SD_K), a normal that
# held 69% within one sigma on every market. That normal gives the chance of
# the over; it is blended with the book's own chance at PROPS_ANCHOR to
# PROPS_MODEL_W, as the rest of the sheet anchors on the market, and the
# Props record tile says whether any of it earns its keep. Props cannot be
# backtested against lines (ten credits a market a game on the history
# endpoint), so the tile is the test. All measured 19 Oct 2026 on the 2025-26
# ledger with the box lines (tools_backtest_nba_props.py).
PROPS_FORMAT = "callsheet3.props"
PROPS_CLOSE_FORMAT = "callsheet3.props.close"   # the closing-line run (6 Nov 2026): the same props a few minutes before tip, attached to the morning's rows by the page
PROPS_MARKETS = (("pts", "player_points", "points"), ("reb", "player_rebounds", "rebounds"), ("ast", "player_assists", "assists"),
                 ("tpm", "player_threes", "threes"), ("pra", "player_points_rebounds_assists", "points + rebounds + assists"),
                 # the combination markets (27 Oct 2026, the user: "every prop on the date doesn't have a points + rebounds market"): three more credits a game
                 ("pr", "player_points_rebounds", "points + rebounds"), ("pa", "player_points_assists", "points + assists"), ("ra", "player_rebounds_assists", "rebounds + assists"))
PROPS_COMBOS = {"pra": ("pts", "reb", "ast"), "pr": ("pts", "reb"), "pa": ("pts", "ast"), "ra": ("reb", "ast")}
PROPS_SD_K = {"pts": 1.85, "reb": 1.2, "ast": 1.15, "tpm": 1.1, "pra": 1.9, "pr": 1.9, "pa": 1.86, "ra": 1.32}      # one sigma = k x sqrt(projection), measured per market (the combos 27 Oct 2026)
# the centre (22 Oct 2026): the mean sits above the median on a right-skewed stat, so the chance is read
# around the mean shifted down by this fraction of a sigma (tools_backtest_nba_props_median.py: 2025-26
# all five markets, 2024-25 points; a shift fitted on a season's first half put the second half's over
# rate at 50 +/- 3 on every market). PROPS_MEDIAN_OVER is the over rate at the mean, for the why line.
# (13 Nov 2026, the second pass, the chance against 39,410 games of three seasons at half-point lines set around the model's own
# median: assists 0.14 to 0.10 and threes 0.23 to 0.14; the over had landed 51.5% and 53.6% at the line nearest the median, every
# season and both halves of the season, and lands 50% and 50% so. The others stand: level from October to January.)
PROPS_MEDIAN_SHIFT = {"pts": 0.08, "reb": 0.11, "ast": 0.10, "tpm": 0.14, "pra": 0.05, "pr": 0.06, "pa": 0.05, "ra": 0.08}
# THE ROLE'S LEAN on the median (13 Nov 2026, the second pass): at the model's median the over landed MORE than said for a man who
# started all of his last five and LESS for another, in each of three seasons from October to January (points +0.07, +0.06, +0.02
# of a sigma against -0.02, -0.06, -0.07; assists +0.08, +0.07, +0.04 against -0.05, -0.06, -0.04; the combinations alike;
# rebounds and threes level). A bench man's night has a long upper tail (he starts one night in ten and then plays five minutes
# over his read), so his median sits further under his mean; a starter's the other way. The shift is this much smaller for a man
# who started all five and this much larger for another; a season left out, the chance's fit is better on six markets and level
# on rebounds and threes, which take none. None either where the bench man's minutes are already taken down (PROPS_BENCH_STAYS).
PROPS_MEDIAN_LEAN = {"pts": 0.04, "reb": 0.0, "ast": 0.04, "tpm": 0.0, "pra": 0.04, "pr": 0.04, "pa": 0.04, "ra": 0.04}
# THE SIGMA, re-measured (13 Nov 2026, the second pass). k x sqrt(projection) was sized on 2025-26 with the projection as it then
# stood; with the levers corrected the miss runs narrower. Measured where it is used, at half-point lines 0, 0.3 and 0.6 sigmas
# either side of the model's median (the books' lines sat inside 0.4 of it on the graded nights): the sigma was 6 to 16% too wide
# on every market in each season (points 8 and 12%, the three together 12 and 15%), most off the bench. The factors below are
# what the lines say on the plain k x sqrt(projection), by role (his last game's as the stand-in, as before) and usage (under 18%,
# 18 to 24%, 24% and up); fitted on one full season and read on the other, the chance's Brier score and log loss are better on
# all eight markets both ways. Used when the role is known, the usage table alone when it is not.
PROPS_USAGE_SD = {"pts": (0.98, 0.98, 0.89), "pra": (0.99, 0.96, 0.86), "reb": (0.97, 0.94, 0.91), "ast": (0.94, 0.94, 0.92), "tpm": (0.96, 0.96, 0.92),
                  "pr": (0.96, 0.95, 0.88), "pa": (0.98, 0.97, 0.87), "ra": (0.97, 0.94, 0.89)}
PROPS_ROLE_SD = {"starter": {"pts": (0.96, 0.94, 0.87), "pra": (0.93, 0.91, 0.83), "reb": (0.95, 0.93, 0.90), "ast": (0.93, 0.93, 0.92), "tpm": (0.97, 0.94, 0.91),
                             "pr": (0.92, 0.91, 0.86), "pa": (0.94, 0.92, 0.85), "ra": (0.94, 0.94, 0.87)},
                 "bench": {"pts": (1.00, 1.02, 0.96), "pra": (1.02, 1.02, 0.97), "reb": (0.98, 0.95, 0.95), "ast": (0.94, 0.96, 0.93), "tpm": (0.95, 1.01, 1.00),
                           "pr": (0.99, 1.00, 0.96), "pa": (1.00, 1.02, 0.95), "ra": (0.99, 0.94, 0.97)}}
PROPS_USAGE_CUTS = (18.0, 24.0)
# a thin history: under ten games of evidence (360 minutes, last season's prior weight counted) the sigma is x1.04 (x1.06 to 13 Nov
# 2026, and x1.03 under twenty games: with the factors above the lines say 1.04 under 360 minutes and nothing over them)
PROPS_THIN_SD = ((360.0, 1.04),)
# THE BENCH CONFIRMED (13 Nov 2026, the second pass): the lever on who is out reads a man who started none of his last five as he
# is on the average night, and on one night in ten he starts (10.5%, then 4.8 minutes over the read). With RotoWire's five
# CONFIRMED and him not in it he played 0.96 of the projection (14,290 games over four seasons: -0.8 minutes, -0.83, -0.73, -0.78
# and -0.98 by season, 0.96 at every level of the read from 14 minutes up). An expected five is not read this way.
PROPS_BENCH_STAYS = 0.96
# THE EXPECTED FIVE AS A ROLE (21 Nov 2026, the user, after the BET band's 0-2 on a centre read at 24 minutes who played 32: "Yes
# start with the first one bro", the first being a starter's minutes when teammates are newly out). That one measured nothing: a man
# who started all of his last five and starts tonight, with 25 mpg or more of regulars newly out, played 0.23 over the read (7,122
# games over four seasons; centres 0.46 UNDER it), the lever on who is out already carrying it. What the same games showed is the
# ROLE: a man RotoWire's expected five has STARTING who has not started all of his last five is read from his games of any kind,
# and he plays more. On four seasons through props_project (lab e2e7, e2e8), each game counted by how often the expected five
# names such a man a starter (its record on 25 graded nights: 44 to 85% of those who then started, 2 to 45% of those who did not):
#   started two or fewer of his last five        2.45 minutes over the read, the miss 5.72; with the mix 0.23 over and 5.39,
#                                                every season (5.97 5.76 5.52 5.19 to 5.67 5.38 5.21 5.04)
#   three or four, his last game a start         0.89 over and 5.03; with the mix 0.03 under and 4.90 (5.12 4.99 5.01 4.91 to
#                                                5.03 4.86 4.85 4.84)
#   three or four, his last game off the bench   0.75 UNDER the read as it stands: left (the expected five right 6 times in 14)
# The mix: half way from the read to the path the run takes when the five is CONFIRMED (his games as a starter, the role's own
# lever on who is out, the script and the top). Half, not the 0.8 the expected five is right: when it is wrong the role read
# runs four minutes over what he plays (47 men on the graded nights; his games of any kind half a minute over), and at 0.7 the
# four seasons read 0.65 under and 5.50. On the 24 graded
# nights, the same rows through the file before and after (lab replay_role22, replay22_read): the 90 men of the first kind played
# 4.40 over the read and 2.28 with the mix, the miss 5.72 and 4.73; the 89 of the second 1.24 and 0.22, 4.80 and 4.70; every man
# with a prop 4.213 to 4.171. On their rows the projection ran 19.4% and 2.9% under what they did, 10.3% under and 0.7% over
# with the mix. Every row of the nights: the blend's Brier 0.24785 to 0.24781 (the book's 0.24797), the model's earned share
# 0.142 to 0.156; from 5 Nov 0.24807 to 0.24798 and 0.148 to 0.181. The picks, for the record and too few to weigh: 783-674
# (-53.3u) before and 730-623 (-46.8u) after, nine nights better and nine worse, the night of 20 Nov two units worse. Left on
# 15 Nov 2026 with 139 men, when the mix read the chance worse. To the BENCH the same mix measured nothing (a bench man in an
# expected five played 0.1 under the read on 520 men) and is not read.
PROPS_EXPECTED_START = 0.5   # the share of the way from his games of any kind to the confirmed five's path
PROPS_EXPECTED_FEW = 2       # started this many of his last five or fewer: read whatever his last game; three or four: only when he started his last game


def props_usage_bucket(usage):
    return 0 if usage < PROPS_USAGE_CUTS[0] else 1 if usage < PROPS_USAGE_CUTS[1] else 2


def props_sd_factor(mk, usage, starter):
    """The sigma's factor from his usage and his role: the role table when the role is known, the usage table alone otherwise."""
    if usage is None:
        return 1.0
    b = props_usage_bucket(float(usage))
    if starter is True:
        return PROPS_ROLE_SD["starter"][mk][b]
    if starter is False:
        return PROPS_ROLE_SD["bench"][mk][b]
    return PROPS_USAGE_SD[mk][b]
PROPS_MEDIAN_OVER = {"pts": 0.47, "reb": 0.46, "ast": 0.46, "tpm": 0.44, "pra": 0.48, "pr": 0.48, "pa": 0.48, "ra": 0.47}   # at the shift alone; the why line says it with the role's lean in
PROPS_OUT_MIN_PER30 = 1.42                                                    # to 13 Nov 2026: minutes added per 30 mpg of regulars out (t 36), measured against his SEASON's mean; off the projection since (below)
# THE LEVERS' AUDIT (13 Nov 2026, the user: "Please make sure the levers are accurate"). Every scored lever as the run applies it,
# against every game a rotation man played with five behind him in 2024-25, 2025-26 and 2026-27 to 12 Nov, each with the season
# before as its prior (39,523 games), through this file's own functions, nothing known after the tip used but who played; then
# the file as it stood and as corrected run end to end over the same games and over the sixteen graded nights of props. As it
# stood the projections ran 7 to 9% over what the men did (points -9.1%, rebounds -7.6, assists -7.3, threes -6.4, the combos
# -7.5 to -8.7) and a "median" was beaten 41 to 46 times in a hundred. Lever by lever:
#   REGULARS OUT, the minutes. The run added 1.42 minutes per 30 mpg of regulars out TONIGHT, a slope measured against a man's
#     season mean. On top of his last five that counts an absence twice whenever the man was already out through those five: the
#     level tonight carries +0.17 a 30 mpg (t 4) once the CHANGE from his five is read, and the change carries it all: +1.9 a
#     30 mpg newly out (each out man's mpg times the share of the five he played in, t 43), -1.8 a 30 mpg BACK (each playing
#     regular's mpg times the share of the five he missed, t -39). And the more he already plays the less he gains and the more
#     he gives up: the constants are drawn by his starts in the five and straight in his own minutes. The minutes missed by 5.11
#     with the run's lever, 4.96 with none at all, 4.75 with the change by his starts, 4.71 drawn at his minutes (each fitted on
#     the other seasons). A man listed day-to-day played 48 nights in 91 on the graded nights, the same whether he had played
#     his club's last game or not (0.55 in, 0.45 out); a man listed Out played 4 in 135; a regular the report did not name
#     played 1,099 in 1,112 after playing his club's last game, 27 in 31 after missing it, 8 in 12 after missing two or three,
#     none in 3 after four or more.
#   REGULARS OUT, the rates. The slope is right (points +0.59 per 36 per 30 mpg against the run's 0.56, t 19; assists +0.11
#     against 0.09), but it was added to every man with nothing taken off the average night, lifting the average man's points
#     where the seasons say the average man does his rate (the run 0.61 per 36 over). Centred on the league's mean level it is
#     level across how many are out (+0.07, -0.07, +0.07, +0.28). And on points it is a share of his own rate: 3.45, 3.53, 3.65
#     and 3.28% a 30 mpg by quarter of his rate (t 18), where assists run flat by quarter (0.11, t 10). The run reads the level
#     against the mean over every club's report of the day.
#   PACE. Carried in full by the run. Alone the factor shows at 1.25, because a fast opponent is also a defence that allows
#     more a minute; beside the defence's table the seasons bear out 0.62 of it on points, 0.61 rebounds, 0.62 assists, 0.64
#     threes. Now 0.65.
#   THE DEFENCE v POSITION. Right as built: in a defence's first twelve games 0.57 of the blend's points lean shows up (0.71,
#     0.25 and 0.71 by season; rebounds 0.83, assists 0.60), 0.47 from 13 to 40 games and 1.09 after, about the 0.75 carried
#     over a season, and no fitted shape reads a left-out season better (the miss 5.8451 against the run's 5.8443). What failed
#     on the graded nights was not the weights: on the nights the run had no last season's ledger (29 Oct to 8 Nov, 11 Nov;
#     7,784 of the 10,715 graded rows) props_dvp_blend passed this season's young table RAW, pushes of x0.34 on four games,
#     and none of it showed up. A young table with no last season behind it is now pulled to the league's 1.00 by the same
#     twenty games. A combo reads each part off its own table by his own split of the stat (0.84 to 0.90 of the lean shows up,
#     against 0.66 to 0.81 off the points lean alone, the miss a hair lower on all four).
#   LAST SEASON'S PRIOR. Its weight is right (0.38 to 0.48 fitted under twenty games against the run's 0.42). Its LEVEL is not
#     this season's: the men with both seasons are scoring 0.92 of what last season's rates make of their minutes (0.98 to 1.04
#     in the two seasons before), so the run's points rate ran 0.93 per 36 over. The prior is scaled by that drift as the
#     ledger has it on the day; the early-season bias on points, as it was and scaled: -0.23 to -0.19, +0.09 to -0.11, -0.93 to
#     -0.24 by season, the three alike once it is in.
#   HIS GAMES IN TONIGHT'S ROLE (the user: "explore the confirmed lineups"). With the real starters, on the 11,314 games where
#     the role was not that of all his last five: the miss 6.26 from his last five, 5.50 with the corrected lever on who is
#     out, 5.03 from his games in the role, 4.86 with the lever fitted to that read. Read for a CONFIRMED five and a new role
#     only: an expected five named the role wrongly on 61 of the 272 role changes of the graded nights (a wrong role costs ten
#     minutes), and where the role is the one he has had all along the pull to the flat number only added a bias.
#   FOUND RIGHT AND LEFT AS THEY ARE: the game script (-0.183 minutes per point of expected margin on a man who started all five
#     by the books' spread of 2024-25, t -6, against the run's -0.187; nothing off the bench); their centre out (+0.25 rebounds
#     per 36 per 30 mpg for a forward or centre, t 4, against 0.30); one sigma (the miss 0.95 to 1.00 of the run's sigma for a
#     man who started all five once the projection is level; wide off the bench, 0.81 to 0.93); the median's shift (the median
#     beaten 50 to 51%; threes 54%); the short game set aside the same day.
# END TO END, the file as it stood and as corrected over the 39,523 games (who sat known): the minutes -1.96 / 5.11 (bias, miss)
# to -0.12 / 4.74, and 4.55 with the real role; points -9.1% to +1.2% (rms 6.69 to 6.58), rebounds -7.6 to -1.1, assists -7.3
# to +1.8, threes -6.4 to -0.4, the combos -7.5..-8.7 to +0.1..+1.3; the median beaten 50 to 51% (threes 53.5), every season
# and month the same way. On the sixteen graded nights (10,715 rows, each projected again both ways with the ledgers in place):
# the minutes -0.91 / 4.33 to +0.01 / 4.21, the projection -6.3% to +1.2% (rms 5.76 to 5.62), the model alone on the over 50.6%
# to 45.5% where it landed 46.4%, the blend's Brier score 0.2481 to 0.2475 (the book's prices 0.2479), the weight the model
# earns beside the book 0.04 to 0.21 (the blend gives it 0.20), every pick with an edge 465-383 to 523-402; the BET band 32-13
# to 30-29, 45 and 59 picks on 30 and 40 man-nights, too few to tell apart: the page keeps the count from here (the row's `lv`).
# ON RECORD, not built: the season's ramp (corrected, points run -3.3% in October, level November to January, +3.1% March,
# +6.7% April); the first fortnight, where regulars are named by last season's minutes and the lever's "back" ran 0.8 heavy.
# minutes per 30 mpg NEWLY out and off per 30 mpg BACK, each as (at a read of PROPS_OUT_CHANGE_AT minutes, per ten minutes of read more),
# by his starts in his last five: the more he already plays the less he gains when others sit and the more he gives up when they return
# (the constants of the first pass, on the plain mean of five: all 0.99 -1.29 0.84 1.59, some 1.68 -1.63 2.59 1.21, none 1.04 -2.37 2.48 0.65)
PROPS_OUT_CHANGE = {"all": (1.18, -1.53, 0.66, 0.76), "some": (2.11, -1.62, 2.79, -0.10), "none": (1.52, -2.22, 2.49, -0.06)}
PROPS_OUT_CHANGE_ROLE = {True: (1.07, -1.77, 0.80, 1.48), False: (0.55, -2.00, 1.45, 0.55)}   # the same on the role read (a confirmed five and a new role): a starter, a bench man (the first pass: 0.94 -1.85 0.55 1.60 and -0.06 -2.53 1.72 0.80)
# THE SECOND PASS (13 Nov 2026, the user: "Make sure those levers are as perfect as they can be"), on 57,908 games of four seasons
# (2023-24 to 2026-27, the All-Star games out of the ledgers: nba_club_game), each piece fitted on the other seasons and read on the
# one left out; the minutes' mean miss, step by step:
#   the mean of his last five, the short game set aside, the lever on who is out (the first pass)            4.690
#   his last TEN, each game back counting three quarters of the one after it (0.70: 4.601, 0.80: 4.599)        4.595
#   the lever's shares over his games for THIS club alone, its constants on the clean ledgers                  4.575
#   THE FIRST GAMES BACK: after his own games missed he plays less than the read (those 4,328 games:
#     he played 1.6 minutes less, the miss 5.32; with the factors level, 5.11)                                 4.542   (with the script and the top)
#   HIS SEASON'S MINUTES: the read takes back a share of the gap to his season's mean                          4.520
# End to end through props_project, the file sent with v164 against this one on the same 57,879 games: 4.694 to 4.518 (the root
# mean square 6.10 to 5.88), every season (4.78, 4.69, 4.64, 4.36 to 4.60, 4.51, 4.48, 4.24), and 4.523 to 4.377 with the real role.
# A short game kept in part counts three tenths of a game where it counted half (what was left at half: +0.8 minutes for a starter's
# second-last, +0.5 for another man's old one). Tried and left: a regular named by last season's minutes counts as one named by this
# season's (1.6 sigmas apart); another man's short last game (he plays 1.4 less, 1,005 games; counting it double gains 0.001); the
# level out tonight after the lever (-0.2 to +0.2 across it); a factor by tonight's role or by his last five on the role read's
# first games back (no better a season left out); a man's first game for a new club (0.88 of the read on 118 games, 1.11 where he
# started and 0.78 off the bench: said on the prop, not scored).
PROPS_READ_N = 10                                                             # the games his minutes are read from
PROPS_READ_DECAY = 0.75                                                       # each game back counts this share of the one after it
PROPS_SHORT_LAST = 0.3                                                        # a starter's short LAST game: three tenths of a game (with it in full he played 2.5 minutes more than the read, at 0.3 0.4 less; 302 games)
# the first games back: what he plays of the read, by his club's games since his last for it (up to), for a man who started all of his
# last five, for any other, and on the role read (a confirmed five and a new role; 1,420 such games: a season left out the miss 5.28
# with no factor and 5.14 with one column; a column by tonight's role or by his last five did no better, 5.14 to 5.15)
PROPS_BACK_GAMES = ((1, 0.98, 0.94, 0.94), (2, 0.96, 0.89, 0.90), (5, 0.93, 0.89, 0.90), (10, 0.85, 0.89, 0.90), (20, 0.81, 0.80, 0.90), (None, 0.74, 0.70, 0.90))
# the league's own home and road (13 Nov 2026): a man does this much more a minute at home and less on the road, over and above his
# rate (points t 3.1, assists 4.0, threes 4.2 on three seasons, the same sign in each; rebounds 0.35%, t 1.5, left off; his minutes do
# not move). His OWN split stays shown and unscored: it does not persist.
PROPS_HOME_RATE = {"pts": 0.007, "reb": 0.0, "ast": 0.011, "tpm": 0.016}
# THE TOP OF THE MINUTES (13 Nov 2026, the second pass): a man projected past 36 minutes played 1.4 less than the projection (2,722
# games over four seasons, every season: 36 to 37 -1.2, 37 to 38 -1.3, 38 and up -2.2; a long night is cut short by a blowout, fouls
# or a knock far more often than it runs longer) and did less than projected with it (1,542 games with a season behind the rate:
# points -2.4%, rebounds -5.9%, the three together -2.8%; 37 and up -4.0% and -3.7%, both full seasons). Every minute over 36 read
# at half leaves points -0.8%, the three together -1.2%, and the median beaten 50.5% and 50.3% where it was 49.0% and 47.7%. A cap
# at 37 and a hinge from 35 measured about the same; under 36 the projection is level (35 to 36: the stat on its number).
PROPS_TOP_AT = 36.0
PROPS_TOP_SHARE = 0.5
# HIS SEASON'S MINUTES (13 Nov 2026, the second pass): the read is his last ten games with the recent counting most, so it runs on
# about four games' worth; what is left of the miss follows the gap to his season's mean. A man whose read sat 1 to 3 minutes under
# his season played 0.7 more than projected, 3 to 6 under 1.1 more, 6 and more 1.4 more; one whose read sat over his season played
# 0.6 less whatever the gap (57,908 games). So the read takes back a share of the gap, the gap held to 2 minutes down and 6 up,
# by his starts in his last five: half of it for a man who started all five, 0.11 some, 0.21 none (fitted on three seasons and
# read on the fourth: 0.49 to 0.51, 0.08 to 0.14, 0.20 to 0.22; the miss 4.542 to 4.520, every season; by the gap what is left is
# level, -0.1 to +0.2). Not on the role read, and not where an old short game is set aside (the season's mean holds that game:
# pulled, such a man's read fell 0.4 and he played 0.6 over it).
PROPS_SEASON_PULL = {"all": 0.50, "some": 0.11, "none": 0.21}
PROPS_SEASON_HOLD = (-2.0, 6.0)
PROPS_OUT_CHANGE_AT = 26.0
PROPS_OUT_CHANGE_READ = (8.0, 38.0)                                           # the read is held inside this before the constants are drawn
PROPS_MAYBE_PLAYS = 0.55                                                      # a man listed day-to-day or questionable: the share of nights he played
# a regular the report does not name: the chance he plays, by how many of his club's latest games he has missed in a row (none, one, two or
# three); four or more and he is taken as still out. On the sixteen graded nights: 1,099 of 1,112, 27 of 31, 8 of 12, none of 3
PROPS_UNLISTED_PLAYS = ((0, 1.0), (1, 0.9), (3, 0.65))
PROPS_OUT_PTS_SHARE = 0.035                                                   # points: the share of his own rate added per 30 mpg of regulars out OVER the league's level of the day
PROPS_OUT_AST_PER30 = 0.11                                                    # assists: per 36, per 30 mpg over the league's level
PROPS_PACE_SHARE = 0.65                                                       # how much of the pace factor's gap from 1 is carried beside the defence's table
PROPS_DRIFT_MIN = 10000.0                                                     # minutes this season by men with a last season before the prior's drift is read
PROPS_DRIFT_CLAMP = (0.85, 1.15)
PROPS_DRIFT_LAST_MIN = 300.0                                                  # a man's minutes last season before he counts toward the drift
PROPS_ROLE_FLAT = {True: 27.5, False: 20.5}                                   # what a rotation man with no game in the role plays: a starter, a bench man (four seasons)
PROPS_CLUB_RECENT = 15   # a regular counts with his club while his last game for it is inside its last fifteen (the audit's measure)
PROPS_LEVERS = 5                                                              # 2: the levers as corrected on 13 Nov 2026; 3: the second pass the same day (the weighted read, the first games back, home and road); 4: what the men out carried (18 Nov 2026); 5: the expected five as a role (21 Nov 2026)
# WHAT THE MEN OUT CARRIED (18 Nov 2026). The day's first BET was the under on a second-year guard's assists with his club's lead
# guard out; in his five games without that man he had gone over the number five times, and every book but the carded one leaned over.
# The lever on who is out read the absent men by their MINUTES alone. Measured on every game a rotation man played in 2024-25 and
# 2025-26 (36,502 man-games, his rate that night against the run's own blended rate, the errors clustered by the club's game), with
# the lever as it stood taken off first: beside the minutes of the regulars out, what those men AVERAGE in the stat says more.
# As a share of his own rate, per 30 minutes a game and per 5 assists / 8 rebounds / 15 points a game of the men concerned, each
# man counted by how new his absence is to him (the share of his games for the club this season that the man played in too; for a
# man back, the share he missed):
#                 minutes newly out   what left with them    minutes back      what is back
#     assists      -0.097 (t -9.2)     +0.149 (t 10.5)       +0.080 (t 6.1)    -0.118 (t -7.0)
#     rebounds     -0.039 (t -4.6)     +0.063 (t 5.1)        +0.029 (t 2.3)    -0.052 (t -2.8)
#     points       -0.077 (t -7.2)     +0.079 (t 8.2)        +0.132 (t 9.8)    -0.129 (t -10.6)
#     threes       nothing on the new side (t 0.7, -0.2); left alone
# the same sign in each season on every cell (assists 2024-25 -0.087 +0.139 +0.070 -0.117, 2025-26 -0.107 +0.158 +0.095 -0.123).
# So a 31-minute guard with 7 assists a game newly out is +11% on a teammate's assists; a 30-minute big with 1.5 is -5% (the man who
# finished the passes is gone); a 34-minute, 27-point scorer back after missing his games is -8% on a teammate's points beyond the
# lever as it stood. Fitted on one season and read on the other the bias where 5 assists or more had newly left fell from +0.21 a
# 36 to +0.00 and +0.04, on points from +0.35 and +0.23 to +0.02 and -0.12, the miss a hair better both ways; on 2026-27 to 16 Nov
# (1,951 man-games) the signs hold and nothing is significant. Replayed on this season's 7,930 graded props under the blend as it
# stands, through props_out_carry itself with the men who sat read as Out (lab carry_real.py): the picks 502-406 (+6.6 units) as
# carded and 522-415 (+14.6) with it; the 54 picks it drops went 23-31, the 83 it adds 43-40; the nights drawn again, ahead in 78%
# of draws (95% -13 to +27 units), better on 10 nights of 21 and worse on 5. A modest lever: it moves a projection 2% or more on
# one prop in five and 5% or more on one in thirty, and would not have moved the three BETs of the day it was built (the guard's
# assists +2.0%). Scored on top of the lever as it stands, the whole of it held inside 15% of his rate.
# Tried the same day and NOT built: the book's chance read from the middle of the books' prices at the carded number (model-free the
# truth sat 1.0 of the way to the others' middle on 9,868 graded props, the nights drawn again 0.3 to 1.7; replayed, the 388 picks
# it adds went 203-185 and the picks' units did not improve), and a man's own games without tonight's absent men as a reason to
# pass a pick (picks against those games went 28-12 on 21 nights, with them 34-25)
PROPS_OUT_CARRY = {"pts": (-0.077, 0.079, 0.132, -0.129, 15.0), "reb": (-0.039, 0.063, 0.029, -0.052, 8.0), "ast": (-0.097, 0.149, 0.080, -0.118, 5.0)}   # (minutes new, the stat new, minutes back, the stat back, the stat's unit a game)
PROPS_OUT_CARRY_CAP = 0.15
PROPS_OUT_RATE_PER30 = {"pts": 0.56, "reb": 0.0, "ast": 0.09, "tpm": 0.0, "pra": 0.66, "pr": 0.56, "pa": 0.65, "ra": 0.09}   # per 36, per 30 mpg out (points t 11, assists t 6; the rest null)
# the OPPONENT'S absences (28 Oct 2026, tools_nba_opp_out.py on 2025-26): named on every prop, scored where it measured and held
# from one half of the season to the other, a missing centre on a forward's or centre's rebounds (the bigs' rebounds landed over the
# number 48.9% of the time against 45.1% on other nights; the per-36 regression says 0.69 but 0.30 is the size that closes that gap).
# The opponent's absences on points lifted a third of his own club's (+0.17 per 36 per 30 mpg) and did not persist: shown, not scored
PROPS_OPP_C_REB_PER30 = 0.30                                                  # rebounds per 36 for a forward or centre, per 30 mpg of the opponent's centres out
PROPS_OPP_C_MARKETS = ("reb", "pra", "pr", "ra")                              # the markets with rebounds in them
PROPS_PRIOR_CAP = 1000.0
# last season's prior (6 Nov 2026, the user: "the shrink... really make sure it's tested"). The prior has been read on one
# night this season, 28 Oct (995 of 1,054 projected props; from the 29th the props run found no last-season ledger, so every
# projection since rests on this season alone). On that night's 965 graded prior men the rate at his minutes ran 7.6% high at
# half of last season's minutes (0.924), 6.9% at a quarter (0.931), 5.8% with a quarter capped at this season's minutes
# (0.942) and 2.9% with no prior (0.971); the model's own fit on those men was best at a quarter (Brier 0.2619, half 0.2625,
# the cap 0.2639) and worst with none (0.2778: three or four games alone is too thin); the BET band replayed with the rule on
# those men read 2-10 at half, 2-5 at a quarter, 3-4 capped, 36-26 with none. A quarter, capped at this season's minutes,
# is the middle: better calibrated and a better band than half, the fit within 0.002 of the best, and 11 of the 965 men lose
# a projection to the sixty-minute floor where none would cost 56. One night of evidence; the record decides once the
# ledger is back (nba-ledger-202526.json beside slate.py)
PROPS_PRIOR_SHARE = 0.25   # to 5 Nov 2026: 0.5, and not capped
PROPS_LAST_N = 5
# a short game in the five (13 Nov 2026, the user, told the sheet's unders had gone 14-32 on a man with a short game in his
# last five whose last two ran above them: "do it"). The minutes are the mean of his last five games, and one game cut short
# (hurt, thrown out, a blowout sat out) pulls it under what he plays. Measured on every game a rotation man played with five
# behind him in 2023-24, 2024-25, 2025-26 and 2026-27 to 12 Nov (57,141 games; a short game is one under half the median of
# the five), on history alone, nothing about tonight's lineup:
#   a man who started all five, the short game one of the first three, neither of his last two short (693 games): he played
#     4.39 minutes more than the mean of five said (3.49, 4.94 and 4.60 by season) and 0.15 less than the other four say;
#     the mean miss 6.32, then 4.55. Set aside whatever his last two did (+0.02, -0.86 and +0.81 by how they sit on the five)
#   a man who started all five, the short game his second last, the last a full game (247): 2.18 more than the mean of five,
#     0.33 more with the short game counted as half a game; the miss 5.00, then 4.63
#   any other man, the short game one of the first three and his last two 3 or more a game above the five (1,975): 2.56 more
#     than the mean of five (2.36, 2.74 and 2.47 by season), 0.87 more at half a game, 1.5 LESS with it left out: his short
#     game is part his role; the miss 6.50, then 6.14. Without the rise the mean of five is right for him (+0.9, -0.9)
#   a short game that was his LAST: he plays less than the five say (2.9 minutes), so it is left in; every other man: as it was
# The rule moves one game in twenty (2,915): the read 2.96 under what he played before, 0.58 under after, the miss on them
# down 0.70 (0.60 to 0.79 with the men drawn again 1,000 times), closer on 1,813 and further on 1,099; and on the sixteen
# graded nights of props the sheet's minutes on the 28 men-nights it moves missed by 5.8, then 4.9. Measured the same day and
# LEFT OFF: the minutes read from his games in tonight's role (starts if he starts): with who really started it cuts the
# miss on a changed role from 6.4 to 5.1 on four seasons, but the run knows only RotoWire's expected five, which did not hold
# on 61 of the 272 role changes of those nights, and read from it the miss was no better (4.90, then 5.00); the first game
# back from three or more of his club's games missed (he plays 0.86 of the read, 1,079 games) and a short last game off the
# bench (3.4 under, 1,254 games), each on too few men the books post (5 and 7 men-nights of 1,536); the last ten weighted to the
# recent (the miss 4.89 to 4.76 on every game), which would move every projection and has not been through the props.
PROPS_SHORT_SHARE = 0.5   # a short game: under this share of the median of his last five
PROPS_SHORT_RISE = 3.0    # another man's last two this many minutes a game above the mean of the five
PROPS_SHORT_HALF = 0.3    # what a short game counts as when it is kept in part (half a game to 13 Nov 2026; on the weighted read and the ledgers without their All-Star games: +0.8 and +0.5 minutes left at half, +0.1 and +0.2 at three tenths)
# recent form (5 Nov 2026, the user: "what would have helped the model see those picks as likely to go over?"): his last
# three games against the line. On the 5,647 graded props with a log (28 Oct to 4 Nov) the over landed 6.7 points under the
# book's chance where his last three had averaged half a sigma or more under the line, and on the book's number where they had
# averaged half a sigma or more over it; on 4 Nov it had pointed over on 14 of the 35 losing unders against 4 of the 29 that
# won. SHOWN, NOT SCORED: read as a push on the projection (a slope fitted on the nights before, applied to the next) the BET
# band went 160-120 against 133-97 without it, and read as a correction on the book's chance 166-125 against 132-97; seven
# nights of logs are too few to size it, so it rides on the card, the panel and the record tile's own line until the record
# says otherwise. The favourite's script (a club favoured by 5 to 10 lands over 43% against the book's 49%) and a shrink of the
# last five games' minutes toward the season (a minutes spike reverses) were measured the same two ways the same day and did
# not help the bet either (128-95 and 136-101 as pushes; 139-106 and 136-111 on the book's chance): on record, not on the sheet
PROPS_FORM_N = 3
PROPS_MIN_MINUTES = 60.0
PROPS_REGULAR_MPG = 24.0
PROPS_PLAYER_MIN_GAMES = 3
PROPS_ANCHOR = 4.0
# the model's weight against the market's. 30 Oct 2026: on the 4,321 graded props of the first ten nights the sheet's
# chance fit the outcomes worse than the book's devigged price alone at every weight above nothing (Brier 0.2505 at the
# old 2.0 against 0.2468 at none; where the model stood 10 points from Pinnacle the outcome followed Pinnacle, 48% to the
# model's 68% said), so the weight went from 2.0 to a ninth. 5 Nov 2026 (the user, after 4 Nov's BET 29-35 and LEAN
# 229-237: "find what the misalignment is and fix it"): replayed on the 8,676 graded props of the fifteen nights to 4 Nov
# with the over's shade off, a ninth leaves two BETs a night (20-14 in all), the old 2.0 fifty to a hundred and fifty a
# night at 53.3% (562-492, -28 units), and a FIFTH 15 to 20 a night at 57.9% (BET 146-106, +10.6 units, both halves of
# the nights up, 52-34 then 94-72, eight nights of fifteen up). The model's lean is noise in the middle (its side right
# 51% of the time, r +0.03 against the book's +0.10) and reads only at its extremes (20 points or more from the book,
# 51-53%; 30 or more, 55% then 53%), which is where a fifth of the say fires the BET band and a ninth cannot. The blended
# chance's fit across every prop is a hair worse at a fifth than at a ninth (Brier 0.2478 against 0.2473): the bands are
# what the sheet is for, and the record judges them
PROPS_MODEL_W = 1.0
# the over's shade (30 Oct 2026): at the books' own devigged prices the under landed 53.2% of the time where the prices
# said 50.7% and the over 46.8% against 49.3%, on 4,017 props at the best price across the books (at Pinnacle's prices
# 54.3 against 51.1 on 1,946); the public plays overs and the books price for it. The book's over chance is read this
# much lower before the blend.
# By market (2 Nov 2026, the user: "for the unders on the props and the bet bands, can we enhance or find more winning
# props based on that data?"): on the 6,216 graded props of the thirteen nights to 1 Nov, regime-free against the carded
# book's own devigged price, the under landed 54.4% where the prices said 50.6% (+3.9; ten of thirteen nights up; +3.6
# against Pinnacle's prices on 2,321): +1.3 on rebounds and +1.5 on rebounds + assists, +3.5 points, +4.3 assists, +3.7
# threes, +5.9 PRA, +6.0 points + rebounds, +6.5 points + assists, each the same in both halves of the nights (the public's
# over money sits on the points-bearing markets). The shade lives at the coin-flip prices, in the line rather than the
# price: +3.5 where the book's under chance sat 46-49%, +4.6 at 49-52, +5.9 at 52-55, +2 at 43-46 and at 55-61, nothing
# beyond. Cross-validated night by night, the market grouping beat a flat shade on log-likelihood and on units out of
# sample; the sheet's bands replayed with it read BET 160-123 and LEAN 1,185-949 (+91 units, both halves of the nights up)
# where the flat 2.5 had read 477-414 (-9) and left the money in no edge (2,128-1,547, +96). The model's lean added nothing
# again (its coefficient 0.005 +/- 0.071 beside the book's price), the spread, the total, the role and the usage nothing
# that held in both halves. Flat 3.9 would have read 1,270-1,028 (+37, the second half -3): the hump and the markets matter
# OFF from 5 Nov 2026 (the user: "the model said under on most"). With the model at a ninth the book's price less the shade
# WAS the pick, and the sheet called the under on four props in five from 30 Oct (79, 78, 75, 83 and 82% of the props a
# night against 43 to 56% before; on 4 Nov every BET and LEAN was an under, 257-272, -50 units, and the seven taken 1-6).
# The shade was fitted on the thirteen nights to 1 Nov, where the under had run 54.4%; over its life the BET band read 83-85
# (-14 units), 2 Nov +10.5 and 4 Nov -49.9 out of the fit, and the under's own price ate the lean: the over landed 44% where
# the book's chance said 45-50, and the under there costs -120 to -135 (55 to 57% needed). A blanket lean to one side at the
# book's prices is not an edge, and it stopped the sheet choosing. The machinery stays, at nothing a market
PROPS_SIDE_SHADE = {"pts": 0.0, "ast": 0.0, "tpm": 0.0, "reb": 0.0, "ra": 0.0, "pra": 0.0, "pr": 0.0, "pa": 0.0}   # to 4 Nov 2026: pts .04, ast .04, tpm .04, reb .015, ra .015, pra .055, pr .055, pa .055
# the shade's reach over the book's own under chance: in full between the inner pair, fading straight to nothing at the outer
PROPS_SHADE_TENT = (0.40, 0.46, 0.55, 0.63)
# the game script (30 Oct 2026): two seasons, 20,729 starter-games against the closes: a starter's minutes land 0.187 a
# game under his last-ten mean per point the final margin runs above the league's 13.5, and over it in a close one
# (+1.7 minutes inside five, -3.6 at 25 and up); the bench's do not move (+0.006 a point). From 5 Nov 2026 the SPREAD sets
# the lever: the expected size of the final margin for a normal at PROPS_MARGIN_SD around the book's number. The simulation's
# own expected margin had run 10.9 to 12.1 on every game against a base of 12.6, so it only ever added minutes; on 3,801
# starter props of 27 Oct to 2 Nov the spread's expected margin carried the minutes (r -0.12, t -7.2, -0.32 minutes a point)
PROPS_SCRIPT_PER_POINT = 0.187
PROPS_MARGIN_SD = 12.5
# the base is the spread's expected margin averaged over the season's games (11.8 over the 107 graded games of 20 Oct to
# 2 Nov 2026), so the lever averages to nothing across a season
PROPS_SCRIPT_BASE = 11.8
PROPS_DVP_WEIGHT = {"pts": 0.75, "reb": 0.75, "ast": 0.75, "tpm": 0.4, "pra": 0.75, "pr": 0.75, "pa": 0.75, "ra": 0.75}   # how much of a defence's lean to carry (measured, first half to second)
# the matchup lever (25 Oct 2026, the user: "see if the simulation enhances the props"): the club's expected points per
# possession in the simulation's own view (its offence into the opponent's defence, league-relative, home court, a back to
# back) against its own rating, to a power. tools_backtest_nba_props_sim.py on 2025-26, 17,700 player-games, beyond the
# pace and the defence-by-position levers: the miss still followed it (points t 5.2, assists 4.8, threes 3.2, PRA 6.2,
# rebounds 1.6) and half weight cut the miss (points 6.583 to 6.579, PRA 8.192 to 8.186); full weight overshot with the
# defence lever in. The market's implied team points carried nothing beyond pace (t 0.8). The pace lever's form changed the
# same day: the game's possessions against the club's OWN pace, not the two clubs' mean against the league (6.589 against
# 6.592 on points, better on every market), since a player's rate per 36 is earned at his club's pace already.
# OFF from 5 Nov 2026 (the user: "turn the simulation off for the props"): replayed on the 4,800 graded props of 27 Oct to
# 2 Nov with the lever and the game script backed out, the record did not move (BET 110-126 with, 108-126 without; LEAN
# 738-631 against 746-637) and the pushes landed on the wrong side (the actual on the simulation's side 39% of the time
# at a quarter point and more, r -0.12, t -8); the market's own team points measured the same null (r -0.03). The lever is
# shown at no weight, and the game's 10,000 runs no longer play for the props
PROPS_MATCH_ALPHA = {"pts": 0.0, "reb": 0.0, "ast": 0.0, "tpm": 0.0, "pra": 0.0, "pr": 0.0, "pa": 0.0, "ra": 0.0}   # the weights to 4 Nov 2026: 0.5 on all but rebounds (0), rebounds + assists scaled by his assists' share
# the books' consensus (5 Nov 2026), in the simulation's place: the median line across the books posting one, against the
# carded line. On the same 4,800 props the carded line sat half a point or more off the consensus on 872; where the others
# sat above it the over landed +6.7 points above its market's rate, where below the under +3.8 (r +0.06, t 4.0; Pinnacle's
# line alone +4.1 / +3.6): the truth sits about half way toward the consensus. Scored at half that slope on the book's
# chance, 0.11 of a chance point a sigma of gap, capped at six points, three books or more posting a line
PROPS_CONS_K = 0.11
PROPS_CONS_CAP = 0.06
PROPS_CONS_MIN_BOOKS = 3
PROPS_DVP_SHRINK = 20                                                         # games of this season before its table outweighs last season's
PROPS_BET_EDGE = 0.03
PROPS_BET_CHANCE = 0.55
PROPS_OUT_STATUSES = ("out", "doubtful")
HASHTAG_DVP = "https://hashtagbasketball.com/nba-defense-vs-position"
HASHTAG_CODES = {"GS": "GSW", "NY": "NYK", "NO": "NOP", "SA": "SAS", "WSH": "WAS", "PHO": "PHX", "UTAH": "UTA"}
# ESPN's box scores and rosters list a man as G, F or C (26,628 lines of 2025-26: G 12,970, F 9,644, C 3,982, a
# handful finer), so the ledger's defence table is by those three; the website's five fold into them
POS3 = {"G": "G", "PG": "G", "SG": "G", "F": "F", "SF": "F", "PF": "F", "C": "C", "G-F": "F", "F-G": "G", "F-C": "F", "C-F": "C", "GF": "F", "FC": "F"}
POS_WORD = {"G": "guards", "F": "forwards", "C": "centres"}
HTB_POS = {"G": ("PG", "SG"), "F": ("SF", "PF"), "C": ("C",)}


def _phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def props_implied(price):
    """An American price as the chance it needs."""
    p = float(price)
    return 100.0 / (p + 100.0) if p > 0 else -p / (-p + 100.0)


def props_devig(over, under):
    """The book's own chance of the over, the margin taken out."""
    a, b = props_implied(over), props_implied(under)
    return a / (a + b) if a + b > 0 else 0.5


def props_shade(mk, p_over_book):
    """The over's shade on this prop: the market's, in full at a coin-flip price and fading to nothing past the tent."""
    pu = 1.0 - p_over_book
    lo, flo, fhi, hi = PROPS_SHADE_TENT
    w = 0.0 if (pu <= lo or pu >= hi) else (pu - lo) / (flo - lo) if pu < flo else (hi - pu) / (hi - fhi) if pu > fhi else 1.0
    return PROPS_SIDE_SHADE.get(mk, 0.0) * w


def props_spread_script(spread):
    """The game script off the book's spread (5 Nov 2026): the expected size of the final margin and the chance of a blowout
    of 15 or more, for a normal at PROPS_MARGIN_SD around the number; None without a spread."""
    try:
        mu = abs(float(spread))
    except (TypeError, ValueError):
        return None
    sd = PROPS_MARGIN_SD
    em = sd * math.sqrt(2.0 / math.pi) * math.exp(-mu * mu / (2.0 * sd * sd)) + mu * (1.0 - 2.0 * _phi(-mu / sd))
    blow = (1.0 - _phi((15.0 - mu) / sd)) + _phi((-15.0 - mu) / sd)
    return {"emargin": round(em, 1), "blowout": round(blow, 3), "src": "the spread"}


def props_consensus(books, line):
    """The books' consensus on a prop's line (5 Nov 2026): the median across the books posting one (PROPS_CONS_MIN_BOOKS or
    more), Pinnacle's own, and the carded line's gap to the median; None without enough books."""
    lines, pin = [], None
    for k, v in (books or {}).items():
        try:
            val = float(v[0])
        except (TypeError, ValueError, IndexError):
            continue
        lines.append(val)
        if k == "pinnacle":
            pin = val
    if len(lines) < PROPS_CONS_MIN_BOOKS:
        return None
    lines.sort()
    n = len(lines)
    med = lines[n // 2] if n % 2 else (lines[n // 2 - 1] + lines[n // 2]) / 2.0
    return {"line": med, "n": n, "gap": round(med - float(line), 2), "pin": pin}


def props_form(logs, mk, line):
    """His last PROPS_FORM_N games with the stat against the line (5 Nov 2026): the numbers, how many landed over it, on it,
    and their mean; None under three games. Shown, not scored."""
    vals = [props_stat(g, mk) for g in (logs or []) if g.get("min") and g["min"] > 0]
    vals = [float(v) for v in vals if v is not None][-PROPS_FORM_N:]
    if len(vals) < PROPS_FORM_N:
        return None
    line = float(line)
    return {"vals": [int(v) if v == int(v) else v for v in vals], "over": sum(1 for v in vals if v > line), "on": sum(1 for v in vals if v == line), "avg": round(sum(vals) / len(vals), 1)}


def props_market_block(odds, home_side, ppg):
    """The market on the game for one prop (5 Nov 2026, in the simulation's place): his club's points implied by the book's
    total and spread against its points a game by the ratings (shown, measured null as a lever), and the spread's expected
    margin and blowout chance (the game script reads the margin); None without the two numbers."""
    try:
        tot, sp = float((odds or {}).get("total")), float((odds or {}).get("sp"))
    except (TypeError, ValueError):
        return None
    tt = (tot - sp) / 2.0 if home_side else (tot + sp) / 2.0
    sc = props_spread_script(sp) or {}
    return {"tt": round(tt, 1), "ppg": ppg, "f": round(tt / ppg, 3) if ppg else None, "em": sc.get("emargin"), "blow": sc.get("blowout")}


def props_over(mu, sd, line):
    """(chance of the over, chance of a push) for a normal projection against a
    line: a .5 line cannot push; a whole line pushes on the number itself."""
    if sd <= 0:
        return (1.0 if mu > line else 0.0), 0.0
    if abs(line - round(line)) < 1e-9:
        hi, lo = _phi((line + 0.5 - mu) / sd), _phi((line - 0.5 - mu) / sd)
        return 1.0 - hi, hi - lo
    return 1.0 - _phi((line - mu) / sd), 0.0


def props_blend(pb, pm):
    """The book's chance and the model's, blended on the logit scale at the
    anchor's weight against the model's: the market stays the spine."""
    def lg(p):
        p = min(max(p, 1e-4), 1 - 1e-4)
        return math.log(p / (1 - p))
    z = (PROPS_ANCHOR * lg(pb) + PROPS_MODEL_W * lg(pm)) / (PROPS_ANCHOR + PROPS_MODEL_W)
    return 1.0 / (1.0 + math.exp(-z))


def props_name_key(name):
    """'Luka Dončić' / 'Jaren Jackson Jr.' / 'P.J. Washington' -> a key the three
    sites' spellings share: ascii, lower, no punctuation, no suffix."""
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[.'`’]", "", s)
    parts = [p for p in re.split(r"[^a-z0-9]+", s) if p and p not in ("jr", "sr", "ii", "iii", "iv", "v")]
    return " ".join(parts)


def props_stat(g, mk):
    """The market's number from one game log, or None when the log predates the box lines."""
    if mk == "pts":
        return g.get("pts")
    if not g.get("full"):
        return None
    if mk in PROPS_COMBOS:
        return sum((g.get(c) or 0) for c in PROPS_COMBOS[mk])
    return g.get(mk)


def nba_prior_mpg(prior_logs):
    """Last season's regulars for this season's early games: {(club, pid):
    (name, mpg)} for every man on PROPS_REGULAR_MPG minutes a game over ten
    games or more, with the club the ledger last saw him on."""
    out = {}
    for pid, e in (prior_logs or {}).items():
        gs = [x for x in e.get("g") or [] if (x.get("min") or 0) > 0]
        if len(gs) >= 10:
            mpg = sum(x["min"] for x in gs) / len(gs)
            if mpg >= PROPS_REGULAR_MPG:
                out[(e.get("team"), pid)] = (e.get("n"), round(mpg, 1))
    return out


def nba_club_regulars(ledger_games, prior_mpg=None):
    """Per club and game, which of the club's regulars sat and which came back
    (26 Oct 2026, for the panel's last games). A regular plays PROPS_REGULAR_MPG
    minutes a game over five games or more with the club this season; until he
    has five, last season's minutes stand in (prior_mpg) so the early weeks
    read too. He is out when the game's own injury list names him and he did
    not play, or when he is missing from the box between his first and last
    game with the club (so a man traded in is not "out" before he arrived).
    {(club, game id): {"out": [[name, mpg], ...], "back": [...]}}"""
    mins, order = {}, {}
    games = sorted(ledger_games or [], key=lambda g: (g.get("date") or "", g.get("id") or ""))
    for g in games:
        for key, okey, ab in (("pa", "oa", g.get("away")), ("ph", "oh", g.get("home"))):
            played = set()
            for p in g.get(key) or []:
                d = nba_player_dict(p)
                m = float(d["min"] or 0)
                if m <= 0:
                    continue
                played.add(d["id"])
                s = mins.setdefault((ab, d["id"]), [0.0, 0, d["n"], g.get("date"), g.get("date")])
                s[0] += m; s[1] += 1; s[4] = g.get("date")
            listed = {str(o[0]): (o[1] if len(o) > 1 else "") for o in (g.get(okey) or []) if o and o[0]}
            order.setdefault(ab, []).append((g.get("date"), g.get("id"), played, listed))
    regs = {}
    for (ab, pid), (s, n, name, first, last) in mins.items():
        if n >= 5:
            if s / n >= PROPS_REGULAR_MPG:
                regs.setdefault(ab, {})[pid] = (name, round(s / n, 1), first, last)
        elif prior_mpg and (ab, pid) in prior_mpg:
            regs.setdefault(ab, {})[pid] = (prior_mpg[(ab, pid)][0], prior_mpg[(ab, pid)][1], first, last)
    for (ab, pid), (name, mpg) in (prior_mpg or {}).items():   # last season's regular with no game yet this season: out while the injury list names him
        if (ab, pid) not in mins:
            regs.setdefault(ab, {})[pid] = (name, mpg, None, None)
    out = {}
    for ab, gl in order.items():
        r, prev = regs.get(ab, {}), set()
        for date, gid, played, listed in gl:
            absent = set()
            for pid, (_n, _m, first, last) in r.items():
                if pid in played:
                    continue
                if pid in listed or (first is not None and first <= date <= last):
                    absent.add(pid)
            back = [pid for pid in prev if pid in played]
            out[(ab, gid)] = {"out": sorted([[r[p][0], r[p][1]] for p in absent], key=lambda x: -x[1]), "back": sorted([[r[p][0], r[p][1]] for p in back], key=lambda x: -x[1])}
            prev = absent
    return out


def nba_player_logs(ledger_games, prior_logs=None):
    """Every player's game log from a ledger, by ESPN id: {pid: {n, team, pos,
    g: [{d, opp, home, min, st, pts, reb, ast, tpm, full}, ...]}}, oldest first;
    team and position are the last the ledger saw him with. A full box line
    adds his shots and makes, the club's final margin, overtime, the game's
    pace and the club's regulars out or back that night (26 Oct 2026); last
    season's logs, when given, name the regulars until this season can."""
    per = {}
    ledger_games = [g for g in (ledger_games or []) if nba_club_game(g)]   # no All-Star game in a man's log (13 Nov 2026)
    regs = nba_club_regulars(ledger_games, nba_prior_mpg(prior_logs) if prior_logs else None)
    tot = {}   # each man's rebounds and assists a game to date, for "who took them" (27 Oct 2026)
    for g in sorted(ledger_games or [], key=lambda g: (g.get("date") or "", g.get("id") or "")):
        for key, ab, opp, home in (("pa", g.get("away"), g.get("home"), False), ("ph", g.get("home"), g.get("away"), True)):
            fa, fh = g.get("fa"), g.get("fh")
            mg = None if fa is None or fh is None else (int(fh) - int(fa) if home else int(fa) - int(fh))
            club = regs.get((ab, g.get("id"))) or {}
            plist = [nba_player_dict(p) for p in g.get(key) or []]
            fulls = [d for d in plist if d["full"]]
            treb = sum((d["reb"] or 0) for d in fulls) if fulls else None
            tast = sum((d["ast"] or 0) for d in fulls) if fulls else None

            def over_usual(stat):
                best = None
                for d in fulls:
                    t = tot.get(d["id"])
                    if d.get(stat) is None or float(d["min"] or 0) <= 0 or not t or t["g"] < 3:
                        continue
                    diff = d[stat] - t[stat] / t["g"]
                    if diff >= PROPS_WHAT_TOOK and (best is None or diff > best[3]):
                        best = [d["n"], d[stat], round(t[stat] / t["g"], 1), diff]
                return best[:3] if best else None
            grab, dish = over_usual("reb"), over_usual("ast")
            for d in plist:
                e = per.setdefault(d["id"], {"n": d["n"], "team": ab, "pos": "", "g": []})
                e["n"], e["team"] = d["n"], ab
                if d.get("pos"):
                    e["pos"] = d["pos"]
                entry = {"d": g.get("date"), "tm": ab, "opp": opp, "home": home, "min": float(d["min"] or 0), "st": int(d["st"] or 0),
                         "pts": d["pts"], "reb": d["reb"], "ast": d["ast"], "tpm": d["tpm"], "full": d["full"]}
                if d["full"]:
                    entry.update({"fga": d["fga"], "fgm": d["fgm"], "fta": d["fta"], "ftm": d["ftm"], "tov": d["tov"], "tpa": d.get("tpa")})   # the three-point tries (7 Nov 2026), None on a line from before
                if mg is not None:
                    entry["mg"] = mg
                entry["ot"] = bool(g.get("ota") or g.get("oth")) or (str(g.get("end") or "REG") != "REG")
                if g.get("pace"):
                    entry["pace"] = g["pace"]
                if club.get("out") or club.get("back"):
                    entry["out"] = [x for x in club.get("out") or [] if x[0] != d["n"]]
                    entry["back"] = [x for x in club.get("back") or [] if x[0] != d["n"]]
                if treb is not None:
                    entry["treb"], entry["tast"] = treb, tast
                if grab and grab[0] != d["n"]:
                    entry["grab"] = grab
                if dish and dish[0] != d["n"]:
                    entry["dish"] = dish
                # his usage (26 Oct 2026): his shots, trips and turnovers against the club's possessions while he was on the floor
                tl = g.get("sa" if key == "pa" else "sh") or {}
                tpos = (tl.get("fga") or 0) + NBA_PACE_FT * (tl.get("fta") or 0) + (tl.get("tov") or 0)
                tm = float(tl.get("min") or 240.0)
                if d["full"] and entry["min"] > 0 and tpos > 0 and tm > 0:
                    entry["u"] = round((d["fga"] or 0) + NBA_PACE_FT * (d["fta"] or 0) + (d["tov"] or 0), 2)
                    entry["tu"] = round(tpos * entry["min"] / (tm / 5.0), 2)
                e["g"].append(entry)
            for d in fulls:   # to date, after the night
                if float(d["min"] or 0) > 0:
                    t = tot.setdefault(d["id"], {"g": 0, "reb": 0, "ast": 0})
                    t["g"] += 1; t["reb"] += d["reb"] or 0; t["ast"] += d["ast"] or 0
    return per


# what the box says about one of his last games (26 Oct 2026, the user, on P.J. Washington's panel: "on the last games, the ones
# that didn't cover, is there a way to put next to those losses what may have been the factor?", then "I want them all to look
# like the Embiid one"): every game gets the line. The night's causes first (the club's regulars back or out, a blowout, his
# role), then what stood out by its size in the stat's units (his minutes, shots and shooting against his usual), then the plain
# box (his minutes, shots and shooting as they were, the margin), then overtime and the pace. Five at most; his usual is this
# season's once he has five games, last season's games filling in before that. Shown beside the game on the panel, never scored
PROPS_WHAT_MIN = 3.0        # minutes off his usual before it stands out (or 12% of his usual, the larger)
PROPS_WHAT_SHOTS = 2.0      # shots (FGA + 0.44 FTA) off his usual at those minutes (or a quarter of his usual, the larger)
PROPS_WHAT_FG = 0.12        # field-goal share off his season's, on four attempts or more
PROPS_WHAT_BLOWOUT = 15     # a final margin of this or more either way
PROPS_WHAT_PACE = 5.0       # possessions off his club's own
PROPS_WHAT_SHARE = 0.05     # his share of the club's rebounds or assists off his usual share before it stands out
PROPS_WHAT_TOOK = 3         # a teammate this many rebounds or assists over his own usual is named
PROPS_WHAT_MAX = 5


def props_game_factors(g, logs, mk, league_pace=None, logs_last=None):
    """The line behind one of his games, worded and ordered: the night's causes
    (regulars back or out, a blowout, his role), what stood out (minutes, shots,
    shooting against his usual, by size), the plain box, then overtime and the
    pace. His usual is this season's games once there are five, else those
    games with last season's behind them; with nothing to compare against the
    plain box still reads."""
    if not g or g.get("min") is None:
        return []
    gs = [x for x in (logs or []) if (x.get("min") or 0) > 0]
    last30 = [x for x in (logs_last or []) if (x.get("min") or 0) > 0][-30:]
    norm = gs if len(gs) >= 3 else gs + last30            # his usual minutes, shots and shares: this season's once he has three games (a new role reads as his)
    fgnorm = gs if len([x for x in gs if x.get("full")]) >= 10 else gs + last30   # his shooting needs more games behind it
    mins = float(g["min"])
    root, stood, plain, tail = [], [], [], []
    if mk in PROPS_COMBOS and g.get("full") and all(g.get(c) is not None for c in PROPS_COMBOS[mk]):   # the parts behind the total (27 Oct 2026)
        root.append(" + ".join("%d %s" % (g[c], c) for c in PROPS_COMBOS[mk]) + " = %d" % sum(g[c] for c in PROPS_COMBOS[mk]))
    lift = mk in ("pts", "pra", "ast", "pr", "pa", "ra")   # the pooled rule: a regular out lifts his teammates' minutes, points and assists; rebounds and threes measured nothing
    for name, mpg in (g.get("back") or [])[:2]:
        root.append("%s back (%s mpg%s)" % (name, ("%.0f" % mpg), ", the lift gone" if lift else ""))
    for name, mpg in (g.get("out") or [])[:2]:
        root.append("%s out (%s mpg%s)" % (name, ("%.0f" % mpg), ", a lift for him" if lift else ""))
    blow = g.get("mg") is not None and abs(int(g["mg"])) >= PROPS_WHAT_BLOWOUT
    if blow:
        root.append("%s by %d, a blowout" % ("won" if g["mg"] > 0 else "lost", abs(int(g["mg"]))))
    if len(norm) >= 3:
        starts = sum(1 for x in norm if x.get("st")) / float(len(norm))
        if not g.get("st") and starts >= 0.7:
            root.append("off the bench")
        elif g.get("st") and starts <= 0.3:
            root.append("a start")
    full = [x for x in norm if x.get("full") and x.get("fga") is not None]
    fgfull = [x for x in fgnorm if x.get("full") and x.get("fga") is not None]
    has_box = bool(g.get("full") and g.get("fga") is not None)
    if len(norm) >= 3:
        m_avg = sum(x["min"] for x in norm) / len(norm)
        vals = [(props_stat(x, mk), x["min"]) for x in norm]
        rate = sum(v for v, _m in vals if v is not None) / sum(m for v, m in vals if v is not None) if any(v is not None for v, _m in vals) else 0.0
        d_min = mins - m_avg
        if abs(d_min) >= max(PROPS_WHAT_MIN, 0.12 * m_avg):
            stood.append((abs(d_min) * rate, "%d min, %d %s his usual %d" % (round(mins), round(abs(d_min)), "under" if d_min < 0 else "over", round(m_avg))))
        else:
            plain.append("%d min (his usual %d)" % (round(mins), round(m_avg)))
        if mk in ("pts", "pra", "tpm", "pr", "pa") and has_box and len(full) >= 3:
            shots36 = sum((x["fga"] or 0) + NBA_PACE_FT * (x["fta"] or 0) for x in full) / sum(x["min"] for x in full) * 36.0
            shots = (g["fga"] or 0) + NBA_PACE_FT * (g["fta"] or 0)
            usual = shots36 * mins / 36.0
            d_sh = shots - usual
            pps = sum((x["pts"] or 0) for x in full) / max(1.0, sum((x["fga"] or 0) + NBA_PACE_FT * (x["fta"] or 0) for x in full))   # his points a shot
            if abs(d_sh) >= max(PROPS_WHAT_SHOTS, 0.25 * usual):
                stood.append((abs(d_sh) * (pps if mk != "tpm" else 0.4), "%d shots, %d %s his usual at those minutes" % (round(shots), round(abs(d_sh)), "under" if d_sh < 0 else "over")))
            else:
                plain.append("%d shots (his usual %d at those minutes)" % (round(shots), round(usual)))
            if mk != "tpm" and (g["fga"] or 0) >= 4:
                fg_season = sum((x["fgm"] or 0) for x in fgfull) / max(1.0, sum((x["fga"] or 0) for x in fgfull))
                fg = (g["fgm"] or 0) / float(g["fga"])
                if abs(fg - fg_season) >= PROPS_WHAT_FG:
                    stood.append((abs(fg - fg_season) * (g["fga"] or 0) * 2.0, "%d of %d from the floor, %s (his season %d%%)" % (g["fgm"] or 0, g["fga"], "cold" if fg < fg_season else "hot", round(100 * fg_season))))
                else:
                    plain.append("%d of %d from the floor" % (g["fgm"] or 0, g["fga"]))
            elif mk != "tpm" and has_box:
                plain.append("%d of %d from the floor" % (g["fgm"] or 0, g["fga"] or 0))
        # the club's rebounds and assists, his share of them against his usual, and the teammate who took more than his own usual (27 Oct 2026)
        for stat, tkey, gkey, word, verb in (("reb", "treb", "grab", "rebounds", "took"), ("ast", "tast", "dish", "assists", "had")):
            if mk != stat and stat not in PROPS_COMBOS.get(mk, ()):
                continue
            tot_g = g.get(tkey)
            if mk == stat and tot_g and g.get(stat) is not None:
                withs = [x for x in norm if x.get(tkey) and x.get(stat) is not None]
                usual = (sum(x[stat] for x in withs) / float(sum(x[tkey] for x in withs))) if withs and sum(x[tkey] for x in withs) > 0 else None
                share = g[stat] / float(tot_g)
                if usual is not None and abs(share - usual) >= PROPS_WHAT_SHARE:
                    stood.append((abs(share - usual) * tot_g, "%d of the club's %d %s, %d%% (his usual %d%%)" % (g[stat], tot_g, word, round(100 * share), round(100 * usual))))
                else:
                    plain.append("%d of the club's %d %s%s" % (g[stat], tot_g, word, (" (his usual %d%%)" % round(100 * usual)) if usual is not None else ""))
            tk = g.get(gkey)
            if tk:
                stood.append((float(tk[1]) - float(tk[2]), "%s %s %d (his usual %s)" % (tk[0], verb, int(tk[1]), ("%g" % tk[2]))))
    else:
        plain.append("%d min" % round(mins))
        if mk in ("pts", "pra", "tpm", "pr", "pa") and has_box:
            plain.append("%d shots" % round((g["fga"] or 0) + NBA_PACE_FT * (g["fta"] or 0)))
            if mk != "tpm":
                plain.append("%d of %d from the floor" % (g["fgm"] or 0, g["fga"] or 0))
    stood.sort(key=lambda x: -x[0])
    if g.get("mg") is not None and not blow and int(g["mg"]) != 0:
        plain.append("%s by %d" % ("won" if g["mg"] > 0 else "lost", abs(int(g["mg"]))))
    if g.get("ot"):
        tail.append("overtime")
    paces = [float(x["pace"]) for x in norm if x.get("pace")]
    base_pace = sum(paces) / len(paces) if len(paces) >= 5 else (float(league_pace) if league_pace else None)   # his club's own games, else the league's
    if g.get("pace") and base_pace and abs(float(g["pace"]) - base_pace) >= PROPS_WHAT_PACE:
        tail.append("a %s game, %d possessions against their usual %d" % ("slow" if float(g["pace"]) < base_pace else "fast", round(float(g["pace"])), round(base_pace)))
    return (root + [t for _s, t in stood] + plain + tail)[:PROPS_WHAT_MAX + (1 if mk in PROPS_COMBOS else 0)]


def props_game_tries(g, logs, mk, logs_last=None):
    """The tries behind one of his games (7 Nov 2026, the user: "how many
    attempts the player made at the 3's"): his shots from the floor, from three
    and from the line, the market's own kind first with his usual number at
    those minutes; the page gives the line its own colour beside what the box
    says. A ledger line from before the three-point tries were kept says so;
    the ledger run reads those games again and fills them."""
    if not g or not g.get("full") or g.get("fga") is None or float(g.get("min") or 0) <= 0:
        return ""
    gs = [x for x in (logs or []) if (x.get("min") or 0) > 0]
    last30 = [x for x in (logs_last or []) if (x.get("min") or 0) > 0][-30:]
    norm = gs if len(gs) >= 3 else gs + last30
    mins = float(g["min"])

    def usual(key):
        full = [x for x in norm if x.get("full") and x.get(key) is not None and (x.get("min") or 0) > 0]
        if len(full) < 3:
            return None
        return sum((x[key] or 0) for x in full) / sum(float(x["min"]) for x in full) * mins
    fga, fta, ftm, tpm, tpa = g.get("fga") or 0, g.get("fta") or 0, g.get("ftm") or 0, g.get("tpm") or 0, g.get("tpa")
    u_fg, u_tp = usual("fga"), usual("tpa")
    floor = "%d from the floor" % fga + ((" (his usual %d at those minutes)" % round(u_fg)) if mk != "tpm" and u_fg is not None else "")
    three = ("%d of %d from three" % (tpm, tpa) + ((" (his usual %.1f at those minutes)" % u_tp) if mk == "tpm" and u_tp is not None else "")) if tpa is not None else ("%d from three, the tries not in the ledger for this game" % tpm)
    line = "%d of %d from the line" % (ftm, fta)
    return "tries: " + " · ".join([three, floor, line] if mk == "tpm" else [floor, three, line])


def props_role(name, ab, lineups, logs_this, logs_last):
    """Starter or bench tonight (26 Oct 2026): RotoWire's five for his club when
    the page has it (confirmed or expected), else whether he started his last
    game this season, else last season's last game. (True | False | None, the
    source in words)."""
    lu = nba_lineup_for(lineups, NBA_NICK.get(ab, ab), ab) if lineups else None
    if lu and lu.get("five"):
        key = props_name_key(name)
        return (any(props_name_key(n) == key for _p, n in lu["five"]), "RotoWire's %s five" % (lu.get("status") or "expected"))
    for logs, label in ((logs_this, "his last game this season"), (logs_last, "his last game last season")):
        gs = [g for g in (logs or []) if g.get("min", 0) > 0]
        if gs:
            return (bool(gs[-1].get("st")), label)
    return (None, None)


def props_usage(logs_this, logs_last):
    """His usage rate: the share of his club's possessions he ended while on the
    floor, this season once he has PROPS_PLAYER_MIN_GAMES games with the box
    stats, else last season's; (usage %, 'this season' | 'last season', games)
    or None."""
    for logs, label in ((logs_this, "this season"), (logs_last, "last season")):
        gs = [g for g in (logs or []) if g.get("tu")]
        if len(gs) >= PROPS_PLAYER_MIN_GAMES or (label == "last season" and gs):
            tu = sum(g["tu"] for g in gs)
            if tu > 0:
                return (round(100.0 * sum(g["u"] for g in gs) / tu, 1), label, len(gs))
    return None


def props_rate(logs_this, logs_last, mk, drift=None):
    """The player's per-minute rate on a market: this season's total over its
    minutes, with last season's rate as a prior weighted at a quarter of last
    season's minutes (PROPS_PRIOR_CAP of them at most). `drift` scales last
    season's rate to how this season is running (props_prior_drift, 13 Nov
    2026). None under PROPS_MIN_MINUTES of evidence."""
    def sums(logs):
        s = m = 0.0
        n = 0
        for g in logs or []:
            v = props_stat(g, mk)
            if v is None or g["min"] <= 0:
                continue
            s += v
            m += g["min"]
            n += 1
        return s, m, n
    s1, m1, n1 = sums(logs_this)
    s2, m2, n2 = sums(logs_last)
    prior = (s2 / m2) if m2 > 0 else None
    prior_raw = prior
    if prior is not None and drift:
        prior = prior * float(drift)
    # the prior's weight (6 Nov 2026): a quarter of last season's minutes (PROPS_PRIOR_CAP of them at most), and never more
    # than this season's own minutes, so last season can match this season's evidence but not outweigh it
    w = min(min(m2, PROPS_PRIOR_CAP) * PROPS_PRIOR_SHARE, m1) if prior is not None else 0.0
    denom = m1 + w
    if denom < PROPS_MIN_MINUTES:
        return None
    return {"rate": (s1 + (prior * w if prior is not None else 0.0)) / denom, "this": (s1 / m1) if m1 > 0 else None, "m_this": m1, "n_this": n1,
            "prior": prior, "m_last": m2, "n_last": n2, "w": w, "prior_raw": prior_raw, "drift": (float(drift) if (drift and prior is not None) else None)}


def props_short_weights(recent):
    """What each of his last five counts for, with a short game set aside (13
    Nov 2026): ([weights], None | {how, min, mean, rise}). A short game is
    one under PROPS_SHORT_SHARE of the median of the five. For a man who
    started all five it is left out when it is one of the first three and
    neither of his last two is short ('out'), counted as half a game when it
    is his second last and his last was a full game ('half2'), and as half a
    game when it is his LAST and the only short one ('last', the second
    pass). For any other man it is counted as half a game when it is one of
    the first three and his last two run PROPS_SHORT_RISE or more above the
    mean of the five ('half'). Anything under five games is left as it is.
    `min` lists the short games' minutes, `mean` what the five say untouched,
    `rise` his last two against that mean."""
    mins = [float(g["min"]) for g in recent]
    n = len(mins)
    if n < PROPS_LAST_N:
        return [1.0] * n, None
    mean5 = sum(mins) / n
    med = sorted(mins)[n // 2]
    shorts = [i for i, x in enumerate(mins) if x < PROPS_SHORT_SHARE * med]
    if not shorts:
        return [1.0] * n, None
    started_all = all(g.get("st") for g in recent)
    old = max(shorts) <= n - 3   # every short game among the first three: he has played two full games since
    if old and started_all:
        how, w = "out", 0.0
    elif started_all and shorts == [n - 2]:
        how, w = "half2", PROPS_SHORT_HALF
    elif started_all and shorts == [n - 1]:
        how, w = "last", PROPS_SHORT_LAST
    elif old and (mins[-1] + mins[-2]) / 2.0 - mean5 >= PROPS_SHORT_RISE - 1e-9:
        how, w = "half", PROPS_SHORT_HALF
    else:
        return [1.0] * n, None
    return [w if i in shorts else 1.0 for i in range(n)], {"how": how, "min": [mins[i] for i in shorts], "mean": round(mean5, 1), "rise": round((mins[-1] + mins[-2]) / 2.0 - mean5, 1)}


def props_short_game(recent):
    """His last five with a short game set aside, as a plain mean: (minutes, None | {how, min, mean, rise}); props_short_weights says how."""
    mins = [float(g["min"]) for g in recent]
    wts, short = props_short_weights(recent)
    return sum(a * b for a, b in zip(wts, mins)) / sum(wts), short


def props_read_weights(this):
    """What each of his last PROPS_READ_N games counts for in the minutes (the
    second pass, 13 Nov 2026): each game back PROPS_READ_DECAY of the one
    after it, a short game among the last five set aside
    (props_short_weights). `this` is his games played this season, oldest
    first. ([weights] for the last len(weights) of them, the short game's
    note or None, the read with nothing set aside)."""
    win = this[-PROPS_READ_N:]
    n = len(win)
    w = [PROPS_READ_DECAY ** (n - 1 - i) for i in range(n)]
    plain = sum(a * g["min"] for a, g in zip(w, win)) / sum(w)
    five = this[-PROPS_LAST_N:]
    w5, short = props_short_weights(five)
    for j in range(len(five)):
        w[n - len(five) + j] *= w5[j]
    if short:
        short = dict(short, mean=round(plain, 1))   # what the same games say untouched
    return w, short, plain


def props_minutes(logs_this, logs_last):
    """Minutes to project: his last PROPS_READ_N games played this season, the
    recent ones counting most (each game back PROPS_READ_DECAY of the one
    after it; the second pass, 13 Nov 2026: the mean of his last five to
    then), a short game among the last five set aside (props_short_weights),
    with the season mean and his starts in the last five beside it, and the
    weights (`w`, for the change in who is out). Before he has played this
    season, LAST season's mean over every game he played (not its last five:
    April's minutes are rest and garbage time; Cade Cunningham's last five
    of 2025-26 averaged 23.6)."""
    this = [g for g in (logs_this or []) if g["min"] > 0]
    if this:
        w, short, _plain = props_read_weights(this)
        win = this[-len(w):]
        five = this[-PROPS_LAST_N:]
        return {"proj": sum(a * g["min"] for a, g in zip(w, win)) / sum(w), "n": len(win), "season": sum(g["min"] for g in this) / len(this),
                "starts": sum(1 for g in five if g["st"]), "n5": len(five), "last_season": False, "short": short, "w": w}
    last = [g for g in (logs_last or []) if g["min"] > 0]
    if not last:
        return None
    return {"proj": sum(g["min"] for g in last) / len(last), "n": len(last), "season": None, "starts": sum(1 for g in last if g["st"]), "last_season": True}


def props_split(logs_this, logs_last, mk):
    """Per-36 at home and on the road, this season with last season behind it: shown, never scored."""
    out = {}
    for side in (True, False):
        s = m = 0.0
        for g in (logs_this or []) + (logs_last or []):
            v = props_stat(g, mk)
            if v is None or g["min"] <= 0 or g["home"] != side:
                continue
            s += v
            m += g["min"]
        out["home" if side else "road"] = (s / m * 36.0, m) if m > 0 else None
    return out


def parse_hashtag_dvp(text):
    """HashtagBasketball's defence-v-position page -> {(pos, tricode): {"pts":
    (allowed a game, rank), "reb": ..., "ast": ..., "tpm": ...}} from the one
    table that lists every position; the rank runs 1 (fewest allowed) to 150."""
    best = []
    for tb in re.findall(r"<table[^>]*>(.*?)</table>", text, re.S):
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tb, re.S)
        if len(rows) > len(best):
            best = rows
    out, cols = {}, None
    for r in best:
        cells = [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if not cells:
            continue
        if cells[0].lower().startswith("sort") or cells[0].lower() == "position":
            cols = [c.replace("Sort:", "").strip().upper() for c in cells]
            continue
        if cols is None or len(cells) != len(cols) or "TEAM" not in cols:
            continue
        team = cells[cols.index("TEAM")].split()
        if not team:
            continue
        code = team[0].upper()
        ab = espn_tricode(HASHTAG_CODES.get(code, code))
        e = {}
        for key, col in (("pts", "PTS"), ("reb", "REB"), ("ast", "AST"), ("tpm", "3PM")):
            if col not in cols:
                continue
            parts = cells[cols.index(col)].split()
            try:
                e[key] = (float(parts[0]), int(parts[1]) if len(parts) > 1 else None)
            except (ValueError, IndexError):
                continue
        if e:
            out[(cells[0].upper(), ab)] = e
    return out


def props_dvp_means(dvp):
    """The league's mean allowed per position per stat, from the table itself."""
    acc = {}
    for (pos, _ab), e in dvp.items():
        for k, (v, _r) in e.items():
            a = acc.setdefault((pos, k), [0.0, 0])
            a[0] += v
            a[1] += 1
    return {k: a[0] / a[1] for k, a in acc.items() if a[1]}


def nba_dvp_table(ledger_games, date_iso=None):
    """The ledger's own defence-v-position table: {(defence, pos3, mk): (factor,
    games)}, what each defence allowed per minute to guards, forwards and
    centres against the league's per-minute to that position, over its games
    before date_iso (every game when None). A factor of 1.08 is eight percent
    more than the league allowed."""
    acc, lg, gcount = {}, {}, {}
    for g in ledger_games or []:
        if not g.get("detail") or (date_iso and (g.get("date") or "") >= date_iso) or not nba_club_game(g):
            continue
        for key, opp in (("pa", g.get("home")), ("ph", g.get("away"))):
            if not opp:
                continue
            gcount[opp] = gcount.get(opp, 0) + 1
            for p in g.get(key) or []:
                d = nba_player_dict(p)
                ps = POS3.get(str(d.get("pos") or "").upper())
                if not ps or not d["full"] or (d["min"] or 0) <= 0:
                    continue
                for mk in ("pts", "reb", "ast", "tpm"):
                    v = d.get(mk) or 0
                    a = acc.setdefault((opp, ps, mk), [0.0, 0.0])
                    a[0] += v
                    a[1] += d["min"]
                    l = lg.setdefault((ps, mk), [0.0, 0.0])
                    l[0] += v
                    l[1] += d["min"]
    out = {}
    for (opp, ps, mk), (s, m) in acc.items():
        l = lg[(ps, mk)]
        if m > 0 and l[1] > 0 and l[0] > 0:
            out[(opp, ps, mk)] = ((s / m) / (l[0] / l[1]), gcount.get(opp, 0))
    return out


def props_dvp_blend(this, last):
    """This season's factor shrunk toward last season's by the games behind it
    (toward the league's 1.00 when there is no last season's): {f, f_this,
    n_this, f_last, n_last} or None. `this` and `last` are (factor, games) or
    None."""
    if not this and not last:
        return None
    if this and last:
        n = this[1]
        f = (n * this[0] + PROPS_DVP_SHRINK * last[0]) / float(n + PROPS_DVP_SHRINK)
    elif this:
        # no last season's table (13 Nov 2026): the young table is pulled to the league's 1.00 by the same games. It went in raw to
        # then, and on the graded nights the run had no last season's ledger (29 Oct to 8 Nov, 11 Nov) its pushes ran to x0.34 on
        # four games and none of them showed up in what the men did
        n = this[1]
        f = (n * this[0] + PROPS_DVP_SHRINK * 1.0) / float(n + PROPS_DVP_SHRINK)
    else:
        f = last[0]
    return {"f": f, "f_this": this[0] if this else None, "n_this": this[1] if this else 0, "f_last": last[0] if last else None, "n_last": last[1] if last else 0}


def htb_line(dvp, opp_nick, opp, pos3, mk):
    """HashtagBasketball's rank for a defence against the website's positions that fold into pos3, shown beside the ledger's table."""
    parts = []
    label = dict((m, lab) for m, _a, lab in PROPS_MARKETS).get(mk, mk)
    for ps in HTB_POS.get(pos3, ()):
        e = (dvp or {}).get((ps, opp))
        if e and mk in e:
            v, rank = e[mk]
            parts.append("%.1f %s a game to %ss%s" % (v, label, ps, (" (%s of 150, 1 the fewest)" % ordinal(rank)) if rank else ""))
    return ("HashtagBasketball: %s allow %s; shown, not scored" % (opp_nick, ", ".join(parts))) if parts else None


def fetch_odds_events(sport, key):
    """The sport's upcoming events (a free call): id, commence_time, the two clubs' full names."""
    q = urllib.parse.urlencode({"apiKey": key, "dateFormat": "iso"})
    return fetch_json("%s/sports/%s/events?%s" % (ODDS_API, ODDS_SPORTS[sport], q))


def odds_event_props(doc, books):
    """Every player prop in one event document: [{name, mk, line, op, up, book,
    books: {book: [line, over, under]}}], the carded line the first book in
    `books` that posts both prices on one number (a book's first number is
    its main line; the alternates follow it in the list and are left)."""
    keymap = {api: mk for mk, api, _ in PROPS_MARKETS}
    by = {}
    for bm in (doc or {}).get("bookmakers") or []:
        bk = bm.get("key")
        for m in bm.get("markets") or []:
            mk = keymap.get(m.get("key"))
            if not mk:
                continue
            for o in m.get("outcomes") or []:
                name = str(o.get("description") or "").strip()
                side = str(o.get("name") or "").strip().lower()
                if side not in ("over", "under") or not name or o.get("point") is None:
                    continue
                slot = by.setdefault((name, mk), {}).setdefault(bk, [None, None, None])
                try:
                    pt = float(o["point"])
                except (TypeError, ValueError):
                    continue
                if slot[0] is None:
                    slot[0] = pt
                if abs(pt - slot[0]) > 1e-9:
                    continue
                try:
                    slot[1 if side == "over" else 2] = int(float(o.get("price")))
                except (TypeError, ValueError):
                    continue
    out = []
    for (name, mk), bks in by.items():
        posted = [(bk, v) for bk, v in bks.items() if v[0] is not None and v[1] is not None and v[2] is not None]
        if not posted:
            continue
        carded = None
        for bk in books:
            for b, v in posted:
                if b == bk:
                    carded = (b, v)
                    break
            if carded:
                break
        if carded is None:
            carded = posted[0]
        out.append({"name": name, "mk": mk, "line": carded[1][0], "op": carded[1][1], "up": carded[1][2], "book": carded[0],
                    "books": {b: v for b, v in posted}})
    out.sort(key=lambda x: (x["name"], x["mk"]))
    return out


def props_match_player(name, clubs, logs_this, logs_last, rosters=None):
    """The ESPN id a prop's name refers to, looked for on the two clubs first:
    the day's rosters when the game page lists them, then the ledgers' players
    whose last club is one of the two, then anyone with the name. Returns
    (pid, team, how) or (None, None, why)."""
    key = props_name_key(name)
    if not key:
        return None, None, "no name"
    for ab in clubs:
        for pid, nm in ((rosters or {}).get(ab) or {}).items():
            if props_name_key(nm) == key:
                return str(pid), ab, "roster"
    for logs in (logs_this, logs_last):
        for pid, e in (logs or {}).items():
            if e.get("team") in clubs and props_name_key(e.get("n")) == key:
                return pid, e["team"], "ledger"
    sur = key.split()[-1]
    ini = key[0]
    for logs in (logs_this, logs_last):
        hits = [(pid, e) for pid, e in (logs or {}).items() if e.get("team") in clubs and props_name_key(e.get("n")).split()[-1:] == [sur] and props_name_key(e.get("n"))[:1] == ini]
        if len(hits) == 1:
            return hits[0][0], hits[0][1]["team"], "surname"
    for logs in (logs_this, logs_last):
        hits = [(pid, e) for pid, e in (logs or {}).items() if props_name_key(e.get("n")) == key]
        if len(hits) == 1:
            return hits[0][0], None, "name only, club unknown"
    return None, None, "not in the ledgers"


def props_out_minutes(ab, injuries, logs_this, logs_last):
    """The minutes a game of the club's listed-out players (Out or Doubtful on
    ESPN), each at his own mpg this season after PROPS_PLAYER_MIN_GAMES games,
    else last season's: (total mpg of those at PROPS_REGULAR_MPG or more,
    [(name, mpg, status)], [(name, status)] of the questionable)."""
    regular, listed, maybe = 0.0, [], []
    for inj in (injuries or {}).get(ab) or []:
        st = str(inj.get("st") or "")
        pid = str(inj.get("id") or "")
        mpg = props_player_avg((logs_this or {}).get(pid), (logs_last or {}).get(pid), "min")
        if st.lower() in PROPS_OUT_STATUSES:
            listed.append((inj.get("n"), mpg, st))
            if mpg is not None and mpg >= PROPS_REGULAR_MPG:
                regular += mpg
        elif st:
            maybe.append((inj.get("n"), st))
    return regular, listed, maybe


def props_out_centres(ab, injuries, logs_this, logs_last, roster_pos=None):
    """The club's listed-out CENTRES (28 Oct 2026): (their minutes a game
    between them, [(name, mpg)]) for the Out or Doubtful regulars whose
    position is a centre by the ledgers, else ESPN's roster. Read for the
    OPPONENT of a prop: a missing centre lifts the other side's bigs'
    rebounds, measured."""
    total, names = 0.0, []
    for inj in (injuries or {}).get(ab) or []:
        if str(inj.get("st") or "").lower() not in PROPS_OUT_STATUSES:
            continue
        pid = str(inj.get("id") or "")
        e1, e2 = (logs_this or {}).get(pid), (logs_last or {}).get(pid)
        mpg = props_player_avg(e1, e2, "min")
        if mpg is None or mpg < PROPS_REGULAR_MPG:
            continue
        pos = POS3.get(str((e1 or {}).get("pos") or (e2 or {}).get("pos") or (roster_pos or {}).get(pid) or "").upper(), "")
        if pos == "C":
            total += mpg
            names.append((inj.get("n"), round(mpg, 1)))
    return total, names


def props_player_avg(e1, e2, key):
    """A player's average of a box stat a game: this season's after
    PROPS_PLAYER_MIN_GAMES games, else last season's, else this season's few."""
    for e in ((e1 if e1 and len(e1["g"]) >= PROPS_PLAYER_MIN_GAMES else None), e2, e1):
        if e and e["g"]:
            return sum(float(g.get(key) or 0) for g in e["g"]) / len(e["g"])
    return None


def props_prior_drift(logs_this, logs_last):
    """How this season is running against last season's rates (13 Nov 2026):
    {market: this season's total so far over what last season's per-minute
    rates make of the same minutes}, over every man with
    PROPS_DRIFT_LAST_MIN minutes last season. 1.0 for a market until those men
    have PROPS_DRIFT_MIN minutes between them this season; held inside
    PROPS_DRIFT_CLAMP. Last season's rate times this is the prior a rate is
    blended with."""
    num, den, mins = {}, {}, 0.0
    marks = [m for m, _a, _l in PROPS_MARKETS]
    for pid, e in (logs_this or {}).items():
        last = (logs_last or {}).get(pid)
        if not last:
            continue
        lg = [g for g in last.get("g") or [] if g.get("min", 0) > 0]
        m2 = sum(g["min"] for g in lg)
        if m2 < PROPS_DRIFT_LAST_MIN:
            continue
        tg = [g for g in e.get("g") or [] if g.get("min", 0) > 0]
        if not tg:
            continue
        mins += sum(g["min"] for g in tg)
        for mk in marks:
            s2 = m2k = 0.0
            for g in lg:
                v = props_stat(g, mk)
                if v is not None:
                    s2 += v
                    m2k += g["min"]
            if m2k <= 0:
                continue
            for g in tg:
                v = props_stat(g, mk)
                if v is not None:
                    num[mk] = num.get(mk, 0.0) + v
                    den[mk] = den.get(mk, 0.0) + s2 / m2k * g["min"]
    out = {}
    for mk in marks:
        d = (num.get(mk, 0.0) / den[mk]) if (mins >= PROPS_DRIFT_MIN and den.get(mk, 0.0) > 0) else 1.0
        out[mk] = max(PROPS_DRIFT_CLAMP[0], min(PROPS_DRIFT_CLAMP[1], d))
    out["minutes"] = mins
    return out


def props_maybe_plays(status):
    """The chance a man listed short of Out plays: a man RotoWire's confirmed five has in it plays; any other, PROPS_MAYBE_PLAYS."""
    return 1.0 if str(status or "").lower().startswith("starting") else PROPS_MAYBE_PLAYS


def props_unlisted_plays(missed):
    """The chance a regular the report does not name plays tonight, by the club's latest games he has missed in a row."""
    for lim, q in PROPS_UNLISTED_PLAYS:
        if missed <= lim:
            return q
    return 0.0


def props_club_dates(logs_this):
    """Each club's game dates this season, read off the logs: {club: [dates, oldest first]}."""
    out = {}
    for e in (logs_this or {}).values():
        for g in e.get("g") or []:
            if g.get("tm") and g.get("d"):
                out.setdefault(g["tm"], set()).add(g["d"])
    return dict((ab, sorted(ds)) for ab, ds in out.items())


def props_club_night(ab, injuries, roster, logs_this, logs_last, club_dates=None):
    """A club's night for the levers on who is out (13 Nov 2026), as the audit
    counted it:
      regs   {id: (name, mpg)}: its regulars, PROPS_REGULAR_MPG a game or more
             (props_player_avg), the last game this season for this club and
             inside its last PROPS_CLUB_RECENT games; on ESPN's roster too
             when the run has one ({id: name}), so a man traded or waived
             since drops out;
      plays  {id: chance}: for each regular the report does NOT name, the
             chance he plays tonight by the club's latest games he has missed
             in a row (props_unlisted_plays);
      out    [(id, name, mpg, status)]: the men at PROPS_REGULAR_MPG listed Out
             or Doubtful;
      maybe  [(id, name, mpg, status, plays)]: those listed any milder way,
             with the chance each plays (props_maybe_plays)."""
    dates = ((club_dates if club_dates is not None else props_club_dates(logs_this)).get(ab)) or []
    regs, missed = {}, {}
    for pid, e in (logs_this or {}).items():
        if e.get("team") != ab or (roster and str(pid) not in roster):
            continue
        gs = [g for g in e.get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab]
        if not gs or sum(1 for d in dates if d > gs[-1]["d"]) > PROPS_CLUB_RECENT:
            continue
        mpg = props_player_avg(e, (logs_last or {}).get(pid), "min")
        if mpg is not None and mpg >= PROPS_REGULAR_MPG:
            regs[str(pid)] = (e.get("n"), mpg)
            missed[str(pid)] = sum(1 for d in dates if d > gs[-1]["d"])
    out, maybe = [], []
    for inj in (injuries or {}).get(ab) or []:
        st, pid = str(inj.get("st") or ""), str(inj.get("id") or "")
        if not st or not pid:
            continue
        mpg = props_player_avg((logs_this or {}).get(pid), (logs_last or {}).get(pid), "min")
        if mpg is None or mpg < PROPS_REGULAR_MPG:
            continue
        if st.lower() in PROPS_OUT_STATUSES:
            out.append((pid, inj.get("n"), mpg, st))
        else:
            maybe.append((pid, inj.get("n"), mpg, st, props_maybe_plays(st)))
    named = set(x[0] for x in out) | set(x[0] for x in maybe)
    return {"ab": ab, "regs": regs, "out": out, "maybe": maybe, "plays": dict((pid, props_unlisted_plays(missed[pid])) for pid in regs if pid not in named)}


def props_out_level(club, skip=None):
    """The mpg of a club's regulars expected to sit tonight, the level the
    men-out rate lever reads: its regulars (props_club_night) listed Out or
    Doubtful in full, one listed any milder way by the chance he sits, one
    the report does not name by the chance he sits after the games he has
    missed."""
    regs = (club or {}).get("regs") or {}
    lvl = 0.0
    for pid, _n, mpg, _st in (club or {}).get("out") or []:
        if pid in regs and pid != skip:
            lvl += mpg
    for pid, _n, mpg, _st, plays in (club or {}).get("maybe") or []:
        if pid in regs and pid != skip:
            lvl += (1.0 - plays) * mpg
    for pid, plays in ((club or {}).get("plays") or {}).items():
        if pid in regs and pid != skip and plays < 1.0:
            lvl += (1.0 - plays) * regs[pid][1]
    return lvl


def props_out_change(pid, logs_this, club, weights=None):
    """Who is out tonight against the games his minutes are read from (13 Nov
    2026): {new, back, new_names, back_names, n}. `new` is the mpg of the
    regulars out tonight, each times the share of those games he and the
    regular both played for this club (a man out through all of them is
    already in his minutes); `back` the mpg of the regulars playing tonight,
    each times the share of them the regular missed. Only his games for this
    club count (`n` of them): a game he played elsewhere is left out. The share is weighted as
    the read is (props_read_weights; `weights` when the caller has them). A
    man listed short of Out counts by the chance he plays, a regular the
    report does not name by the chance after the games he has missed. None
    when none of those games was for this club (a man just traded: how the
    new club uses him is not in them)."""
    pid = str(pid)
    ab = (club or {}).get("ab")
    this = [g for g in ((logs_this or {}).get(pid) or {}).get("g") or [] if g.get("min", 0) > 0]
    if not this or not club:
        return None
    w = list(weights) if weights else props_read_weights(this)[0]
    gs = this[-len(w):]
    w = w[-len(gs):]
    keys = [((g.get("d"), g.get("opp"), g.get("home")) if g.get("tm") == ab else None) for g in gs]
    # his games for THIS club alone (13 Nov 2026, the second pass): a game he played for another club says nothing of who was beside him
    # here, and counted as a game every regular of this club "missed" it docked a traded man 2.5 minutes for returns that never happened
    # (1,176 games inside ten of a trade: the miss 5.50 so read, 4.97 over his games for the club)
    w = [a if k is not None else 0.0 for a, k in zip(w, keys)]
    tot = sum(w)
    if tot <= 0:
        return None
    n = sum(1 for k in keys if k is not None)
    cache = {}

    def played(r):
        """(the weighted share of the window the regular shared with him, the games shared)"""
        if r not in cache:
            ks = set((g.get("d"), g.get("opp"), g.get("home")) for g in ((logs_this or {}).get(r) or {}).get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab)
            hit = [1.0 if (k is not None and k in ks) else 0.0 for k in keys]
            cache[r] = (sum(a * b for a, b in zip(w, hit)) / tot, int(sum(hit)))
        return cache[r]
    new = back = 0.0
    new_names, back_names, seen = [], [], set([pid])
    for rid, name, mpg, st in club.get("out") or []:
        if rid in seen:
            continue
        seen.add(rid)
        sh, k = played(rid)
        if sh > 0:
            new += mpg * sh
            new_names.append((name, round(mpg, 1), k, st))
    for rid, name, mpg, st, plays in club.get("maybe") or []:
        if rid in seen:
            continue
        seen.add(rid)
        sh, k = played(rid)
        if plays < 1.0 and sh > 0:
            new += (1.0 - plays) * mpg * sh
            new_names.append((name, round(mpg, 1), k, st))
        if plays > 0.0 and sh < 1.0:
            back += plays * mpg * (1.0 - sh)
            back_names.append((name, round(mpg, 1), n - k, st))
    unl = club.get("plays") or {}
    for rid, (name, mpg) in sorted((club.get("regs") or {}).items(), key=lambda kv: -kv[1][1]):
        if rid in seen:
            continue
        seen.add(rid)
        (sh, k), plays = played(rid), float(unl.get(rid, 1.0))   # not named on the report: he plays, unless he has missed his club's latest games
        if plays < 1.0 and sh > 0:
            new += (1.0 - plays) * mpg * sh
            new_names.append((name, round(mpg, 1), k, "not on the report, counted %.0f%% out after the games he has missed" % (100 * (1.0 - plays))))
        if plays > 0.0 and sh < 1.0:
            back += plays * mpg * (1.0 - sh)
            back_names.append((name, round(mpg, 1), n - k, ("not on the report, counted %.0f%% in" % (100 * plays)) if plays < 1.0 else ""))
    return {"new": new, "back": back, "new_names": new_names, "back_names": back_names, "n": n}


def props_out_carry(pid, logs_this, logs_last, club):
    """What the men out carried, for the lever on his rates (18 Nov 2026):
    {mnew, mback, new: {pts, reb, ast}, back: {...}, new_names, back_names, n}.
    `mnew` is the mpg of his club's regulars out tonight, each times the share
    of HIS games for this club this season that the regular played in too (a
    man out through all of them is already in his rate); `new[c]` the same sum
    over what each averages a game in the stat (props_player_avg). `mback` and
    `back[c]` are the regulars playing tonight, each times the share of his
    games the regular missed. A man listed short of Out counts by the chance
    he plays, a regular the report does not name by the chance after the
    games he has missed, as props_out_change counts them. The names carry
    (name, mpg, {stat: a game}, his games shared or missed, status). None when
    he has no game for this club this season."""
    pid = str(pid)
    ab = (club or {}).get("ab")
    mine = [g for g in ((logs_this or {}).get(pid) or {}).get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab]
    if not mine or not club:
        return None
    keys = set((g.get("d"), g.get("opp"), g.get("home")) for g in mine)
    n = len(keys)
    out = {"mnew": 0.0, "mback": 0.0, "new": dict((c, 0.0) for c in PROPS_OUT_CARRY), "back": dict((c, 0.0) for c in PROPS_OUT_CARRY), "new_names": [], "back_names": [], "n": n}
    seen = set([pid])

    def count(rid, name, mpg, sits, st):
        if rid in seen:
            return
        seen.add(rid)
        ks = set((g.get("d"), g.get("opp"), g.get("home")) for g in ((logs_this or {}).get(rid) or {}).get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab)
        k = len(keys & ks)
        sh = k / float(n)
        a = dict((c, props_player_avg((logs_this or {}).get(rid), (logs_last or {}).get(rid), c) or 0.0) for c in PROPS_OUT_CARRY)
        w_new, w_back = sits * sh, (1.0 - sits) * (1.0 - sh)
        if w_new > 0:
            out["mnew"] += w_new * mpg
            for c in PROPS_OUT_CARRY:
                out["new"][c] += w_new * a[c]
            out["new_names"].append((name, round(mpg, 1), dict((c, round(a[c], 1)) for c in PROPS_OUT_CARRY), k, st))
        if w_back > 0:
            out["mback"] += w_back * mpg
            for c in PROPS_OUT_CARRY:
                out["back"][c] += w_back * a[c]
            out["back_names"].append((name, round(mpg, 1), dict((c, round(a[c], 1)) for c in PROPS_OUT_CARRY), n - k, st))
    for rid, name, mpg, st in club.get("out") or []:
        count(rid, name, mpg, 1.0, st)
    for rid, name, mpg, st, plays in club.get("maybe") or []:
        count(rid, name, mpg, 1.0 - plays, st)
    unl = club.get("plays") or {}
    for rid, (name, mpg) in sorted((club.get("regs") or {}).items(), key=lambda kv: -kv[1][1]):
        plays = float(unl.get(rid, 1.0))
        count(rid, name, mpg, 1.0 - plays, ("not on the report, counted %.0f%% out" % (100 * (1.0 - plays))) if plays < 1.0 else "")
    return out


# Who steps up when a man is out (18 Nov 2026, the user, on the decision the page gives on every game: "other players stepping
# up ... usage increase for certain players"): each player's own games for the club this season, split by whether each of the
# club's scorers out tonight played in them, with his points, minutes and usage a game either way. For the page's decision
# card. SHOWN, NEVER SCORED: a man's own games without an absent teammate did not help a pick the same day (picks against them
# went 28-12, with them 34-25), a club's absences are in the game's line by the tip (the side 49 to 53% either way on three
# seasons with a scorer out three to fifteen games), and the levers on who is out already read his minutes and rates.
PROPS_STEP_MEN = 2          # the club's men out tonight read this way: the two who score the most
PROPS_STEP_PPG = 10.0       # ... of those averaging this many points a game


def props_step_up(pid, logs_this, logs_last, club):
    """[{n, ppg, gw, gwo, pw, pwo, mw, mwo, uw, uwo}], one for each of the
    PROPS_STEP_MEN highest scorers of his club listed Out tonight (PROPS_STEP_PPG
    points a game or more): `gw` of his games for the club this season had the
    man in them (his points `pw`, minutes `mw` and usage % `uw` a game) and `gwo`
    did not (`pwo`, `mwo`, `uwo`). A number with no game behind it is None. []
    when no such man is out or he has no game for the club this season."""
    pid = str(pid)
    ab = (club or {}).get("ab")
    mine = [g for g in ((logs_this or {}).get(pid) or {}).get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab]
    if not mine or not club:
        return []
    men = []
    for rid, name, _mpg, _st in club.get("out") or []:
        if str(rid) == pid:
            continue
        ppg = props_player_avg((logs_this or {}).get(rid), (logs_last or {}).get(rid), "pts")
        if ppg is not None and ppg >= PROPS_STEP_PPG:
            men.append((ppg, str(rid), name))
    men.sort(key=lambda x: (-x[0], x[2]))

    def avg(gs, key):
        return round(sum(float(g.get(key) or 0) for g in gs) / len(gs), 1) if gs else None

    def usage(gs):
        gs = [g for g in gs if g.get("tu")]
        tu = sum(g["tu"] for g in gs)
        return round(100.0 * sum(g.get("u") or 0 for g in gs) / tu, 1) if tu > 0 else None
    out = []
    for ppg, rid, name in men[:PROPS_STEP_MEN]:
        ks = set((g.get("d"), g.get("opp"), g.get("home")) for g in ((logs_this or {}).get(rid) or {}).get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab)
        w = [g for g in mine if (g.get("d"), g.get("opp"), g.get("home")) in ks]
        wo = [g for g in mine if (g.get("d"), g.get("opp"), g.get("home")) not in ks]
        out.append({"n": name, "ppg": round(ppg, 1), "gw": len(w), "gwo": len(wo), "pw": avg(w, "pts"), "pwo": avg(wo, "pts"),
                    "mw": avg(w, "min"), "mwo": avg(wo, "min"), "uw": usage(w), "uwo": usage(wo)})
    return out


def props_out_carry_share(carry, stat):
    """The lever's share of his rate in one stat (PROPS_OUT_CARRY), before the cap; 0.0 for a stat it does not read."""
    co = PROPS_OUT_CARRY.get(stat)
    if not carry or not co:
        return 0.0
    return (co[0] * carry["mnew"] / 30.0 + co[1] * carry["new"][stat] / co[4] + co[2] * carry["mback"] / 30.0 + co[3] * carry["back"][stat] / co[4])


def props_games_missed(pid, ab, logs_this, club_dates=None):
    """His club's games since his last for it (the first games back, 13 Nov 2026): 0 when he played its last game, None when he has no game for it this season."""
    mine = [g.get("d") for g in ((logs_this or {}).get(str(pid)) or {}).get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab]
    if not mine:
        return None
    dates = ((club_dates if club_dates is not None else props_club_dates(logs_this)).get(ab)) or []
    return sum(1 for d in dates if d > mine[-1])


def props_back_factor(missed, started_all, role=False):
    """What he plays of the read in his first game back, by his club's games
    since his last for it (PROPS_BACK_GAMES): on the standard read by whether
    he started all of his last five; on the role read (`role`) one column.
    1.0 when he missed none."""
    if not missed:
        return 1.0
    for upto, f_all, f_other, f_role in PROPS_BACK_GAMES:
        if upto is None or missed <= upto:
            return f_role if role else (f_all if started_all else f_other)
    return 1.0


def props_dvp_lean(dv, stat):
    """The defence's lean carried on one stat: PROPS_DVP_WEIGHT of the blend's gap from 1. `dv` is a props_dvp_blend entry."""
    if not dv or not dv.get("f"):
        return 0.0
    return PROPS_DVP_WEIGHT[stat] * (float(dv["f"]) - 1.0)


def props_out_change_minutes(chg, coefs, read):
    """What the change in who is out does to his minutes (13 Nov 2026):
    (minutes, per 30 mpg newly out, off per 30 mpg back). `coefs` is a row of
    PROPS_OUT_CHANGE or PROPS_OUT_CHANGE_ROLE, drawn at his read."""
    x = (max(PROPS_OUT_CHANGE_READ[0], min(PROPS_OUT_CHANGE_READ[1], float(read))) - PROPS_OUT_CHANGE_AT) / 10.0
    c_new = max(0.0, coefs[0] + coefs[1] * x)
    c_back = max(0.0, coefs[2] + coefs[3] * x)
    return (c_new * chg["new"] - c_back * chg["back"]) / 30.0, c_new, c_back


def props_minutes_role(logs_this, starter):
    """His minutes from his games in TONIGHT'S role (13 Nov 2026), for a
    confirmed five and a new role: his last PROPS_READ_N games this season as
    a starter, or off the bench, the recent ones counting most as in
    props_minutes; while he has fewer than that, PROPS_ROLE_FLAT stands as
    the game before his first in the role (the second pass: on 15,038 games
    the miss 4.87 from his last five in the role, 4.80 this way); with none,
    the flat number held to his own read (never under it for a starter,
    never over it for a bench man). A starter's short game among his last
    five in the role is set aside as in props_short_weights. The weights of
    his games of any kind ride along (`w`): the change in who is out is read
    against those. None before he has played this season."""
    this = [g for g in (logs_this or []) if g["min"] > 0]
    if not this or starter not in (True, False):
        return None
    flat = PROPS_ROLE_FLAT[starter]
    std = props_minutes(this, None)
    same = [g for g in this if bool(g["st"]) == starter][-PROPS_READ_N:]
    short = None
    if not same:
        proj, how = (max(flat, std["proj"]) if starter else min(flat, std["proj"])), "flat"
    else:
        n = len(same)
        w = [PROPS_READ_DECAY ** (n - 1 - i) for i in range(n)]
        wf = (PROPS_READ_DECAY ** n) if n < PROPS_READ_N else 0.0
        plain = (sum(a * g["min"] for a, g in zip(w, same)) + wf * flat) / (sum(w) + wf)
        if starter:   # a starter's short game among his last five in the role (451 such games: +2.1 minutes over the read with it in, +0.5 with it set aside)
            five = same[-PROPS_LAST_N:]
            w5, short = props_short_weights(five)
            for j in range(len(five)):
                w[n - len(five) + j] *= w5[j]
            if short:
                short = dict(short, mean=round(plain, 1))   # what the same games say untouched
        proj = (sum(a * g["min"] for a, g in zip(w, same)) + wf * flat) / (sum(w) + wf)
        how = "role" if n >= PROPS_LAST_N else "few"
    return {"proj": proj, "n": std["n"], "season": std["season"], "starts": std["starts"], "n5": std["n5"], "last_season": False, "short": short, "w": std["w"],
            "role": {"how": how, "games": len(same), "starter": starter, "mean": round(std["proj"], 1), "flat": flat}}


def props_out_sim_list(ab, injuries, logs_this, logs_last):
    """The club's listed-out men for the game's simulation (26 Oct 2026, the user:
    "will the simulation update when I re-run closer to start?"): each with his
    status, minutes and points a game, the shape nba_sim_out_adj reads, so the
    props run's game takes the same absence cost off the club as the slate's."""
    out = []
    for inj in (injuries or {}).get(ab) or []:
        st = str(inj.get("st") or "")
        if st.lower() not in PROPS_OUT_STATUSES:
            continue
        pid = str(inj.get("id") or "")
        e1, e2 = (logs_this or {}).get(pid), (logs_last or {}).get(pid)
        out.append({"n": inj.get("n"), "st": st, "mpg": props_player_avg(e1, e2, "min") or 0.0, "ppg": props_player_avg(e1, e2, "pts") or 0.0})
    return out


def props_project(prop, logs_this, logs_last, ctx):
    """One prop's projection: {proj, sd, pm, pb, p, push, side, chance, price,
    need, edge, band, why[]} or None with the reason. ctx carries out_mpg and
    out_names for his club, opp_out_mpg, opp_out_names, opp_out_c_mpg and
    opp_out_c_names for the opponent's (28 Oct 2026), pace and league_pace, dvp
    as (allowed, rank, league mean) for his position against tonight's defence,
    home, and his own status."""
    mk, line = prop["mk"], float(prop["line"])
    label = dict((m, lab) for m, _a, lab in PROPS_MARKETS)[mk]
    why = []
    if ctx.get("self_out"):
        return None, ["listed %s on ESPN: no projection, the book will void or pull the line" % ctx["self_out"]]
    drifts = ctx.get("drift") or {}
    r = props_rate(logs_this, logs_last, mk, drifts.get(mk))
    # his games in TONIGHT'S role when RotoWire's five is confirmed (13 Nov 2026); an expected five is not read this way: on the
    # graded nights it was wrong on 61 of the 272 role changes it named, and a wrong role costs ten minutes
    # (the role read is for a NEW role only: where tonight's role is the role of all his last five the two reads are one, and
    # with under five games the pull to the flat number only added a bias: +0.8 to +1.5 minutes on a starter, 2,404 games)
    m = props_minutes(logs_this, logs_last)
    confirmed = ctx.get("starter") in (True, False) and str(ctx.get("start_src") or "") == "RotoWire's confirmed five"
    if m and confirmed and not m["last_season"] and ((ctx["starter"] and m["starts"] < m["n5"]) or (not ctx["starter"] and m["starts"] > 0)):
        m = props_minutes_role(logs_this, ctx["starter"]) or m
    if not r or not m:
        return None, ["no history to project from (under %d minutes with the stat in the ledgers)" % int(PROPS_MIN_MINUTES)]
    rate36 = r["rate"] * 36.0
    # last season's rate at this season's level (13 Nov 2026): the drift over every man with both seasons, as the ledger has it today
    dnote = (", last season's %.1f at x%.3f, how the men with both seasons are running this season" % (r["prior_raw"] * 36, r["drift"])) if (r.get("drift") and abs(r["drift"] - 1.0) >= 0.0005) else ""
    if r["this"] is not None and r["prior"] is not None:
        capped = r["w"] + 1e-9 < min(r["m_last"], PROPS_PRIOR_CAP) * PROPS_PRIOR_SHARE
        why.append("%.1f %s per 36 this season (%d games, %d minutes), blended with last season's %.1f (%d of %d minutes at a quarter, weight %g%s%s): %.1f per 36" % (
            r["this"] * 36, label, r["n_this"], int(r["m_this"]), r["prior"] * 36, int(min(r["m_last"], PROPS_PRIOR_CAP)), int(r["m_last"]), round(r["w"], 1), ", capped at his minutes this season" if capped else "", dnote, rate36))
    elif r["this"] is not None:
        why.append("%.1f %s per 36 this season (%d games, %d minutes); no last season to blend" % (rate36, label, r["n_this"], int(r["m_this"])))
    else:
        why.append("%.1f %s per 36 LAST season (%d games, %d minutes%s): nothing this season yet" % (rate36, label, r["n_last"], int(r["m_last"]), dnote))
    # a combo's parts (13 Nov 2026): his own split of the stat, read by the men-out lever (the points in it) and the defence (each part off its own table)
    comps = PROPS_COMBOS.get(mk) or (mk,)
    part_rate = {}
    for c in comps:
        rc = r if c == mk else props_rate(logs_this, logs_last, c, drifts.get(c))
        part_rate[c] = rc["rate"] if rc else 0.0
    mins = m["proj"]
    mins0, rate0 = mins, r["rate"]   # his own rate at his own minutes: the projection's base before the scored adjustments (21 Oct 2026)
    i_mins = len(why)
    msh = m.get("short")
    mrole = m.get("role")
    ROLE_SAYS = "the five is confirmed and the role is not that of all his last five: with the real starters his games in the role miss by 4.8 minutes on such a night where his games of any kind miss by 5.3 (15,671 games over four seasons)"
    RECENT = ", the recent counting most" if not m["last_season"] else ""   # the second pass (13 Nov 2026): each game back three quarters of the one after it
    if m["last_season"]:
        why.append("%.1f minutes projected: last season's mean over %d game%s (nothing this season yet), %d of them starts" % (mins, m["n"], "" if m["n"] == 1 else "s", m["starts"]))
    elif mrole and not msh:
        as_ = "as a starter" if mrole["starter"] else "off the bench"
        if mrole["how"] in ("role", "few"):
            said = "his last %d game%s %s%s%s" % (mrole["games"], "" if mrole["games"] == 1 else "s", as_, RECENT if mrole["games"] > 1 else "",
                                              (", with %.1f (what a rotation man with no game in the role plays) standing as the game before %s" % (mrole["flat"], "it" if mrole["games"] == 1 else "them")) if mrole["games"] < PROPS_READ_N else "")
        else:
            said = "no game %s this season, so %.1f, what a rotation man with none plays, held to his own games" % (as_, mrole["flat"])
        why.append("%.1f minutes projected: %s%s; his last %d of any kind say %.1f, %d of his last %d starts; %s, scored" % (
            mins, said, (" (season %.1f)" % m["season"]) if m["season"] else "", m["n"], mrole["mean"], m["starts"], m["n5"], ROLE_SAYS))
    elif msh:
        # a short game set aside (13 Nov 2026): the line says which game, how, and what the five say untouched
        which = " and ".join("%g" % x for x in msh["min"]) + "-minute"
        PART = "three tenths"   # PROPS_SHORT_HALF and PROPS_SHORT_LAST (half a game to the first pass)
        what = {"out": " without the %s one%s" % (which, "s" if len(msh["min"]) > 1 else ""),
                "half2": ", the %s one two games back counted as %s of a game" % (which, PART),
                "last": ", his %s last game counted as %s of a game" % (which, PART),
                "half": ", the %s one%s counted as %s of a game" % (which, "s" if len(msh["min"]) > 1 else "", PART)}[msh["how"]]
        reason = {"out": "he started all five and a game cut short three or more back says nothing of tonight: on four seasons such a man played 4.4 minutes more than the mean of his five said and what the other games say to within 0.2 (618 games)",
                  "half2": "he started all five and his last was a full game: on four seasons such a man played 2.4 minutes more than the read with it in full, 0.1 more at three tenths (241 games)",
                  "last": "he started all five and only his last was short: on four seasons such a man played 2.5 minutes more than the read with it in full, 0.4 less at three tenths (302 games)",
                  "half": "his last two run %.1f above the five: on four seasons such a man played 1.2 minutes more than the read with it in full, 0.2 more at three tenths (2,081 games)" % msh["rise"]}[msh["how"]]
        why.append("%.1f minutes projected: his last %d games%s%s%s%s, %d of his last %d starts; the same games untouched say %.1f; %s, scored%s" % (
            mins, (mrole["games"] if mrole else m["n"]), " as a starter" if mrole else "", what, RECENT, (" (season %.1f)" % m["season"]) if m["season"] else "", m["starts"], m["n5"], msh["mean"], reason,
            ("; " + ROLE_SAYS) if mrole else ""))
    else:
        why.append("%.1f minutes projected: his last %d game%s%s%s, %d of his last %d starts" % (
            mins, m["n"], "" if m["n"] == 1 else "s", RECENT, (" (season %.1f)" % m["season"]) if m["season"] else "", m["starts"], m["n5"]))
    rate = r["rate"]
    # HIS SEASON'S MINUTES (the second pass, 13 Nov 2026): the read takes back a share of the gap to his season's mean
    i_pull, d_pull = len(why), 0.0
    if not m["last_season"] and not mrole and m.get("season") and not (msh and msh["how"] in ("out", "half")):
        kind_p = "all" if m["starts"] == m["n5"] else ("none" if m["starts"] == 0 else "some")
        gap_p = max(PROPS_SEASON_HOLD[0], min(PROPS_SEASON_HOLD[1], m["season"] - mins0))
        d_pull = PROPS_SEASON_PULL[kind_p] * gap_p
        if abs(d_pull) >= 0.005:
            mins += d_pull
            why.append("his season's mean is %.1f minutes against the read's %.1f: the read runs on his last few games and a man plays part of the way back to his season, %.2f of the gap for a man who started %s of his last %s (the gap held to 2 down and 6 up; 57,908 games over four seasons, the miss 4.54 without this and 4.52 with), so %+.1f minutes, scored" % (
                m["season"], mins0, PROPS_SEASON_PULL[kind_p], kind_p, "five" if m["n5"] == PROPS_LAST_N else str(m["n5"]), d_pull))
        else:
            d_pull = 0.0
    mins_p = mins   # the read with his season's pull: what the lever on who is out is added to
    i_out = len(why)
    # WHO IS OUT (13 Nov 2026, the levers' audit). The minutes: the CHANGE against his last five, not the level tonight; a man out
    # through all five is already in his minutes, and one back takes minutes away. The rate: the level over the league's of the
    # day, his rate being earned at the usual level; points as a share of his own rate, assists a flat amount.
    chg = ctx.get("out_change") if not m["last_season"] else None
    dmin = drate = 0.0
    if chg and (chg["new"] > 0 or chg["back"] > 0):
        if mrole:
            coefs, whose = PROPS_OUT_CHANGE_ROLE[bool(mrole["starter"])], ("a starter tonight" if mrole["starter"] else "a bench man tonight")
        else:
            kind = "all" if m["starts"] == m["n5"] else ("none" if m["starts"] == 0 else "some")
            coefs, whose = PROPS_OUT_CHANGE[kind], "a man who started %s of his last %s" % (kind, "five" if m["n5"] == PROPS_LAST_N else str(m["n5"]))
        dmin, c_new, c_back = props_out_change_minutes(chg, coefs, mins0)
        mins = max(mins + dmin, 0.25 * mins0)
        dmin = mins - mins_p
        said = []
        if chg["new_names"]:
            said.append("newly out: " + ", ".join("%s (%.0f mpg, with him in %d of his last %d%s)" % (n_, mpg_, k_, chg["n"], (", " + st_) if str(st_ or "").startswith("not on the report") else (", listed %s and counted %.0f%% out" % (st_, 100 * (1.0 - props_maybe_plays(st_)))) if str(st_ or "").lower() not in PROPS_OUT_STATUSES else "") for n_, mpg_, k_, st_ in chg["new_names"][:4]))
        if chg["back_names"]:
            said.append("back: " + ", ".join("%s (%.0f mpg, missed %d of his last %d%s)" % (n_, mpg_, k_, chg["n"], (", " + st_) if str(st_ or "").startswith("not on the report") else (", listed %s and counted %.0f%% in" % (st_, 100 * props_maybe_plays(st_))) if st_ else "") for n_, mpg_, k_, st_ in chg["back_names"][:4]))
        why.append("who is out against his last %d: %s: %+.1f minutes (%.2f a 30 mpg newly out and %.2f off a 30 mpg back for %s on %.1f minutes; a man out through all of them is already in his minutes; 57,908 games over four seasons, the miss 4.80 with no lever and 4.58 with this), scored" % (
            chg["n"], "; ".join(said), dmin, c_new, c_back, whose, mins0))
    if ctx.get("debut") and not m["last_season"]:
        # his first game for this club (13 Nov 2026): every game read was for another club, so who is out here is not read
        why.append("his first game for this club: his minutes are read from his games for another; on 118 such games over three seasons he played 0.88 of the read, 1.11 where he started and 0.78 off the bench: shown, not scored")
    # THE FIRST GAMES BACK (the second pass, 13 Nov 2026): after his own games missed he plays less than the read, by how many of his
    # club's games he missed and whether he started all of his last five
    mins_a, d_ret, i_ret, missed, f_back = mins, 0.0, len(why), ctx.get("missed"), 1.0
    if missed and not m["last_season"]:
        f_back = props_back_factor(int(missed), m["starts"] == m["n5"], role=bool(mrole))
        if f_back < 1.0:
            mins = mins_a * f_back
            d_ret = mins - mins_a
            if mrole:
                who_, seen_ = "a man in a new role", "1,420 such games on the role read over four seasons: 0.94 after one game missed, 0.90 after more"
            else:
                who_, seen_ = ("a man who started all of his last five" if m["starts"] == m["n5"] else "a man who did not start all of his last five"), "4,328 such games over four seasons: 0.98 to 0.74 for a man who started all five, 0.94 to 0.70 for another"
            why.append("his club has played %d game%s since his last: in his first game back from that many %s plays %.2f of the read (%s), so %+.1f minutes, scored" % (
                int(missed), "" if int(missed) == 1 else "s", who_, f_back, seen_, d_ret))
    # THE BENCH CONFIRMED (the second pass, 13 Nov 2026): RotoWire's five is confirmed, he is not in it and started none of his last five
    i_stay, d_stay = len(why), 0.0
    if confirmed and ctx["starter"] is False and not mrole and not m["last_season"] and m["starts"] == 0:
        d_stay = mins * (PROPS_BENCH_STAYS - 1.0)
        mins += d_stay
        why.append("the five is confirmed and he is on the bench, as in all of his last %s: the read holds the one night in ten such a man starts (then 4.8 minutes over it), so confirmed on the bench he plays %.2f of it (14,290 games over four seasons, every season): %+.1f minutes, scored" % (
            "five" if m["n5"] == PROPS_LAST_N else str(m["n5"]), PROPS_BENCH_STAYS, d_stay))
    lvl, lg = ctx.get("out_level"), ctx.get("out_league")
    if lvl is not None and lg is not None and abs(float(lvl) - float(lg)) > 1e-9:
        over = (float(lvl) - float(lg)) / 30.0
        d_pts = PROPS_OUT_PTS_SHARE * part_rate.get("pts", 0.0) * over
        d_ast = (PROPS_OUT_AST_PER30 / 36.0 * over) if "ast" in comps else 0.0
        drate = max(d_pts + d_ast, -0.5 * rate)
        if abs(drate) > 1e-12:
            rate += drate
            bits = []
            if "pts" in comps:
                bits.append("%+.1f%% on his points rate (%.1f%% a 30 mpg)" % (100 * PROPS_OUT_PTS_SHARE * over, 100 * PROPS_OUT_PTS_SHARE))
            if "ast" in comps:
                bits.append("%+.2f assists per 36 (%.2f a 30 mpg)" % (PROPS_OUT_AST_PER30 * over, PROPS_OUT_AST_PER30))
            why.append("his club's regulars out tonight run %.0f minutes a game against the league's %.0f on the day's report: %s, %+.2f %s per 36; his rate was earned on the usual night, so only the gap from it is read (points 3.5%% of his rate a 30 mpg, t 18, assists 0.11, t 10, on three seasons), scored" % (
                float(lvl), float(lg), " and ".join(bits), drate * 36, label))
    # WHAT THE MEN OUT CARRIED (18 Nov 2026): beside their minutes, what the regulars out (and back) average in the stat, each by how
    # new it is to him, as a share of his own rate in each part of the market; on top of the lever above, held inside PROPS_OUT_CARRY_CAP
    carry, d_carry, carry_sh = ctx.get("carry"), 0.0, {}
    if carry and (carry.get("new_names") or carry.get("back_names")):
        for c in comps:
            if c in PROPS_OUT_CARRY and part_rate.get(c):
                carry_sh[c] = max(-PROPS_OUT_CARRY_CAP, min(PROPS_OUT_CARRY_CAP, props_out_carry_share(carry, c)))
                d_carry += part_rate[c] * carry_sh[c]
        d_carry = max(d_carry, -0.5 * rate)
        if abs(d_carry) > 1e-12:
            rate += d_carry
            STATW = {"pts": "points", "reb": "rebounds", "ast": "assists"}
            shown = [c for c in comps if c in carry_sh]

            def men(names, word):
                return ", ".join("%s (%.0f mpg, %s a game, %s %d of his %d)" % (n_, mpg_, " / ".join("%.1f %s" % (a_[c], STATW[c]) for c in shown), word, k_, carry["n"]) for n_, mpg_, a_, k_, _st in names[:3])
            said = []
            if carry.get("new_names"):
                said.append("out: " + men(carry["new_names"], "with him in"))
            if carry.get("back_names"):
                said.append("back: " + men(carry["back_names"], "missed"))
            why.append("what the men out carried: %s: %s, %+.2f %s per 36; a teammate's rate follows what left with the men out more than their minutes, and falls when it comes back (36,502 man-games over two seasons, assists t 10, points t 8 and 11, rebounds t 5, the same sign in each; on this season's graded props the 54 picks it dropped went 23-31 and the 83 it added 43-40), scored" % (
                "; ".join(said), " and ".join("%+.1f%% on his %s rate" % (100 * carry_sh[c], STATW[c]) for c in shown), d_carry * 36, label))
    for ent in (ctx.get("maybes") if ctx.get("maybes") is not None else [(nm_, st_, None) for nm_, st_ in (ctx.get("maybe") or [])])[:3]:
        nm_, st_, plays_ = ent[0], ent[1], ent[2]
        if plays_ is None:
            why.append("%s is %s: not counted as out" % (nm_, st_))
        elif plays_ >= 1.0:
            why.append("%s is %s: counted as playing" % (nm_, st_))
        else:
            why.append("%s is %s: counted %.0f%% out (a regular so listed played 46 nights in 76 on the graded nights)" % (nm_, st_, 100 * (1.0 - plays_)))
    # the game script (30 Oct 2026): a starter's minutes follow how lopsided the game is expected to run
    i_script = len(why)
    dmin_script = 0.0
    sc = ctx.get("script")
    if sc and sc.get("emargin") is not None and ctx.get("starter") is True:
        dmin_script = -PROPS_SCRIPT_PER_POINT * (float(sc["emargin"]) - PROPS_SCRIPT_BASE)
        mins += dmin_script
        why.append("the game script: %s's expected margin %.1f against the season's %.1f (a blowout of 15 or more %.0f%% of the time), so a starter's minutes read %+.1f, measured on 20,729 starter-games over two seasons, scored" % (
            sc.get("src") or "the simulation", float(sc["emargin"]), PROPS_SCRIPT_BASE, 100 * float(sc.get("blowout") or 0), dmin_script))
    elif sc and sc.get("emargin") is not None and ctx.get("starter") is False:
        why.append("the game script: %s's expected margin %.1f; a bench man's minutes did not move with it over two seasons (+0.006 a point), nothing scored" % (sc.get("src") or "the simulation", float(sc["emargin"])))
    # THE TOP OF THE MINUTES (the second pass, 13 Nov 2026): every minute over PROPS_TOP_AT is read at PROPS_TOP_SHARE
    i_top, d_top = len(why), 0.0
    if mins > PROPS_TOP_AT:
        d_top = -(1.0 - PROPS_TOP_SHARE) * (mins - PROPS_TOP_AT)
        mins += d_top
        why.append("the top of the minutes: a man projected past %.0f played 1.4 minutes less than the projection and did 2.4%% fewer points than projected (2,722 games over four seasons; a long night is cut short by a blowout, fouls or a knock far more often than it runs longer), so every minute over %.0f is read at half: %+.1f minutes, scored" % (
            PROPS_TOP_AT, PROPS_TOP_AT, d_top))
    # THE EXPECTED FIVE AS A ROLE (21 Nov 2026): RotoWire's EXPECTED five has him starting and he has not started all of his last
    # five: his minutes are read PROPS_EXPECTED_START of the way from the read above to the path the run takes when the five is
    # confirmed (his games as a starter, the role's own lever on who is out, the script and the top), both ends through this function
    i_mix, d_mix, mixn = len(why), 0.0, None
    played_ = [g for g in (logs_this or []) if g["min"] > 0]
    if (not ctx.get("_minutes_only") and ctx.get("starter") is True and str(ctx.get("start_src") or "") == "RotoWire's expected five" and not mrole and not m["last_season"]
            and m.get("n5") == PROPS_LAST_N and m["starts"] < m["n5"] and (m["starts"] <= PROPS_EXPECTED_FEW or bool(played_[-1]["st"]))):
        alt, _walt = props_project(prop, logs_this, logs_last, dict(ctx, start_src="RotoWire's confirmed five", _minutes_only=True))
        if alt and alt.get("mrole"):
            d_mix = PROPS_EXPECTED_START * (alt["mins"] - mins)
            if abs(d_mix) >= 0.005:
                ar = alt["mrole"]
                mixn = {"w": PROPS_EXPECTED_START, "any": mins, "role": alt["mins"], "games": ar["games"], "how": ar["how"]}
                mins += d_mix
                few_ = m["starts"] <= PROPS_EXPECTED_FEW
                why.append("RotoWire's expected five has him starting and he started %s of his last five%s: the read above is his games of any kind, %.1f minutes; as a starter (%s, with the role's own lever on who is out) the run reads %.1f; the five is expected, not confirmed, so his minutes are read %s of the way between: %+.1f minutes (%s), scored" % (
                    ("none" if m["starts"] == 0 else "%d" % m["starts"]), "" if few_ else ", his last game among them", mixn["any"],
                    ("no game as a starter this season, so %.1f, what a rotation man with none plays" % PROPS_ROLE_FLAT[True]) if ar["how"] == "flat" else ("his last %d game%s as a starter" % (ar["games"], "" if ar["games"] == 1 else "s")),
                    mixn["role"], ("half" if abs(PROPS_EXPECTED_START - 0.5) < 1e-9 else "%.2f" % PROPS_EXPECTED_START), d_mix,
                    "such a man played 2.4 minutes more than his games of any kind said on four seasons, the miss 5.72 so read and 5.39 half way, every season; on the 24 graded nights 4.4 more, 5.72 and 4.73" if few_ else
                    "such a man played 0.9 minutes more than his games of any kind said on four seasons, the miss 5.03 so read and 4.90 half way, every season; on the 24 graded nights 1.2 more, 4.80 and 4.70"))
            else:
                d_mix = 0.0
    if ctx.get("_minutes_only"):   # the minutes alone, for the mix above: the role path asked for by the expected one
        return {"mins": mins, "mrole": mrole}, why
    # the OPPONENT'S absences (28 Oct 2026, the user: "when players are out that helps the next man go over, yet it seems to
    # think the same for the defence even when their main players are out"): named on every prop; scored where it measured and
    # held from one half of 2025-26 to the other, a missing centre on a forward's or centre's rebounds (tools_nba_opp_out.py)
    rate_out = rate
    i_oppc = len(why)
    opp_names = [n for n, _m, _s in (ctx.get("opp_out_names") or [])]
    opp_mpg = float(ctx.get("opp_out_mpg") or 0.0)
    opp_c = float(ctx.get("opp_out_c_mpg") or 0.0)
    opp_nick = ctx.get("opp_nick") or "the opponent"
    drate_c = 0.0
    if opp_c > 0 and mk in PROPS_OPP_C_MARKETS and ctx.get("pos") in ("F", "C"):
        drate_c = PROPS_OPP_C_REB_PER30 / 36.0 * opp_c / 30.0
        rate += drate_c
        c_names = [n for n, _m in (ctx.get("opp_out_c_names") or [])]
        others = [n for n in opp_names if n not in c_names]
        why.append("%s's centre out (%s): +%.2f rebounds per 36 for a %s, measured on 2025-26 (the bigs' rebounds landed over the number 48.9%% of the time against 45.1%% on other nights; the lift sized to close that gap), scored%s" % (
            opp_nick, ", ".join("%s (%.0f mpg)" % (n, m) for n, m in (ctx.get("opp_out_c_names") or [])[:3]) or "a regular", drate_c * 36, "centre" if ctx.get("pos") == "C" else "forward",
            ("; the rest of their regulars out (%s) shown, not scored" % ", ".join(others[:3])) if others else ""))
    elif opp_names:
        if opp_c > 0 and mk in PROPS_OPP_C_MARKETS:
            why.append("%s's regulars out (%s; %.0f minutes a game between them): shown, not scored; a missing centre lifts the bigs' rebounds, not a guard's (+0.03 per 36 per 30 mpg on 2025-26, null)" % (
                opp_nick, ", ".join(opp_names[:4]), opp_mpg))
        else:
            why.append("%s's regulars out (%s; %.0f minutes a game between them): shown, not scored on %s; on 2025-26 the opponent's absences lifted points a third as much as his own club's did (+0.17 per 36 per 30 mpg) and the lift did not hold from one half of the season to the other" % (
                opp_nick, ", ".join(opp_names[:4]), opp_mpg, label))
    f_pace = 1.0
    i_pace = len(why)
    if ctx.get("pace_team") and ctx.get("pace_opp") and ctx.get("league_pace"):
        # the game's possessions against the club's own (25 Oct 2026): his rate per 36 is earned at his club's pace
        game_pace = float(ctx["pace_team"]) + float(ctx["pace_opp"]) - float(ctx["league_pace"])
        f_raw = max(0.8, min(1.25, game_pace / float(ctx["pace_team"])))
        f_pace = 1.0 + PROPS_PACE_SHARE * (f_raw - 1.0)   # at its share (13 Nov 2026): beside the defence's table, which holds a fast opponent's pace already, the seasons bear out 0.62 of it
        why.append("the game's pace %.1f (their %.1f, %s's %.1f, the league's %.1f) against their own: x%.3f, carried at %.0f%% beside the defence's table (which holds part of a fast opponent already; 0.61 to 0.64 of it shows up on three seasons): x%.3f" % (
            game_pace, ctx["pace_team"], ctx.get("opp_nick") or "the opponent", ctx["pace_opp"], ctx["league_pace"], f_raw, 100 * PROPS_PACE_SHARE, f_pace))
    elif ctx.get("pace") and ctx.get("league_pace"):
        f_raw = float(ctx["pace"]) / float(ctx["league_pace"])
        f_pace = 1.0 + PROPS_PACE_SHARE * (f_raw - 1.0)
        why.append("pace %.1f against the league's %.1f: x%.3f, carried at %.0f%%: x%.3f" % (ctx["pace"], ctx["league_pace"], f_raw, 100 * PROPS_PACE_SHARE, f_pace))
    # the league's own home and road (the second pass, 13 Nov 2026): over and above his rate; a combo by its parts
    f_home, i_home = 1.0, len(why)
    tot_rate = sum(part_rate.values())
    if ctx.get("home") in (True, False) and tot_rate > 0:
        h_ = sum(part_rate[c] * PROPS_HOME_RATE.get(c, 0.0) for c in comps) / tot_rate
        if h_ > 0:
            f_home = (1.0 + h_) if ctx["home"] else (1.0 - h_)
            why.append("%s: x%.3f, the league's own gap over and above his rate (a man does 0.7%% more points a minute at home and 0.7%% fewer on the road, assists 1.1%%, threes 1.6%%, rebounds none; three seasons, the same sign in each), scored" % (
                "at home" if ctx["home"] else "on the road", f_home))
    f_match = 1.0
    i_match = len(why)
    mt = ctx.get("match")
    if mt and mt.get("f"):
        alpha = PROPS_MATCH_ALPHA.get(mk, 0.0)
        if alpha and mk == "ra":   # the lever measured on assists and nothing on rebounds: his assists' share of the stat carries it
            ra_ = props_rate(logs_this, logs_last, "ast", drifts.get("ast"))
            alpha = alpha * (ra_["rate"] / r["rate"]) if ra_ and r["rate"] > 0 else 0.0
        if alpha > 0:
            f_match = float(mt["f"]) ** alpha
            why.append("the matchup, from the simulation's profiles: %.1f per 100 into %s's %.1f defence (league %.1f%s%s): x%.3f on the efficiency, at %s weight, measured%s" % (
                mt["ortg"], ctx.get("opp_nick") or "the opponent", mt["drtg"], mt["lg"], ", at home" if mt.get("home") else ", on the road", ", on a back to back" if mt.get("b2b") else "", f_match, ("%.1f" % alpha) if mk != "ra" else ("%.2f" % alpha), " (the assists' share of the stat)" if mk == "ra" else ""))
        else:   # shown at no weight (5 Nov 2026): the lever measured null on 4,800 graded props, its pushes landing on the wrong side
            why.append("the matchup, from the profiles: %.1f per 100 into %s's %.1f defence (league %.1f%s%s): x%.3f on the efficiency, shown, not scored (5 Nov 2026: the lever measured null on 4,800 graded props, its pushes landing on the wrong side, and the market's own team points the same)" % (
                mt["ortg"], ctx.get("opp_nick") or "the opponent", mt["drtg"], mt["lg"], ", at home" if mt.get("home") else ", on the road", ", on a back to back" if mt.get("b2b") else "", float(mt["f"])))
    f_dvp = 1.0
    i_dvp = len(why)
    dv = ctx.get("dvp")
    dvs = ctx.get("dvps") or {}
    tot_parts = sum(part_rate.values())
    if mk in PROPS_COMBOS and tot_parts > 0 and any((dvs.get(c) or {}).get("f") for c in comps):
        # a combo off each part's own table (13 Nov 2026): to then the points lean stood for the whole stat (rebounds + assists off
        # the man's position); on three seasons 0.84 to 0.90 of the parts' lean shows up against 0.66 to 0.81 of the one lean
        lean = sum(part_rate[c] * props_dvp_lean(dvs.get(c), c) for c in comps) / tot_parts
        f_dvp = 1.0 + lean
        why.append("%s against %s, each part of the stat off its own table: %s; by his own split of the stat x%.3f, each at %.2f weight, measured" % (
            ctx.get("opp_nick") or "they", POS_WORD.get(ctx.get("pos"), "that position"),
            ", ".join("%s %.2fx" % (dict((m_, l_) for m_, _a, l_ in PROPS_MARKETS)[c], dvs[c]["f"]) for c in comps if (dvs.get(c) or {}).get("f")), f_dvp, PROPS_DVP_WEIGHT[mk]))
    elif dv and dv.get("f"):
        wgt = PROPS_DVP_WEIGHT[mk]
        f_dvp = 1.0 + wgt * (dv["f"] - 1.0)
        detail = []
        if dv.get("f_this") is not None:
            detail.append("this season %.2f over %d game%s" % (dv["f_this"], dv["n_this"], "" if dv["n_this"] == 1 else "s"))
        if dv.get("f_last") is not None:
            detail.append("last season %.2f" % dv["f_last"])
        why.append("%s allow %.2fx the league's %s per minute to %s (%s): x%.3f at %.2f weight, measured" % (
            ctx.get("opp_nick") or "they", dv["f"], "points" if mk in ("pra", "pr", "pa") else ("rebounds" if ctx.get("pos") in ("F", "C") else "assists") if mk == "ra" else label, POS_WORD.get(ctx.get("pos"), "that position"), ", ".join(detail), f_dvp, wgt))
    if ctx.get("htb"):
        why.append(ctx["htb"])
    sp = props_split(logs_this, logs_last, mk)
    if sp.get("home") and sp.get("road"):
        why.append("home %.1f / road %.1f per 36 over %d minutes: shown, not scored (a player's own split did not persist from one half of 2025-26 to the other, r 0.08)%s" % (
            sp["home"][0], sp["road"][0], int(sp["home"][1] + sp["road"][1]), "; tonight at home" if ctx.get("home") else "; tonight on the road"))
    mu = rate * mins * f_pace * f_home * f_dvp * f_match
    sd = PROPS_SD_K[mk] * math.sqrt(max(mu, 1.0))
    # his usage narrows or widens the miss (26 Oct 2026), measured on both halves of 2025-26; the side is untouched
    usg, starter, f_sd = ctx.get("usage"), ctx.get("starter"), 1.0
    if usg is not None:
        f_sd = props_sd_factor(mk, usg, starter)
        sd *= f_sd
        why.append("usage %.1f%% of his club's possessions (%s)%s: a %s%s man's miss runs %.2f sigmas, measured, so the chance is read %s" % (
            float(usg), ctx.get("usage_src") or "this season", (", a starter (%s)" % ctx["start_src"]) if starter is True and ctx.get("start_src") else (", off the bench (%s)" % ctx["start_src"]) if starter is False and ctx.get("start_src") else "",
            "high-usage" if float(usg) >= PROPS_USAGE_CUTS[1] else "low-usage" if float(usg) < PROPS_USAGE_CUTS[0] else "mid-usage", " starting" if starter is True else " bench" if starter is False else "", f_sd,
            "narrower" if f_sd < 1 else "wider" if f_sd > 1 else "as it is"))
    # a thin history (27 Oct 2026): the rate's own sampling error widens the miss, measured on 2025-26 (the spread in sigmas 1.09 on
    # points under ten games against 1.02 at twenty and up); the side is untouched
    evid = r["m_this"] + r["w"]
    f_thin = next((f for lim, f in PROPS_THIN_SD if evid < lim), 1.0)
    if f_thin > 1.0:
        sd *= f_thin
        why.append("his rate rests on %d minutes of evidence (%d game%s this season%s): the miss runs wider on a thin history, measured, so the sigma is ×%.2f" % (
            int(evid), r["n_this"], "" if r["n_this"] == 1 else "s", ", last season behind it" if r["w"] else ", no last season", f_thin))
    # the centre (22 Oct 2026): a box-score stat skews right, so the mean sits above the median and a
    # normal centred on the mean says 50% for a number the man clears 46% of the time (41% on threes);
    # the books post the median. The chance is read around the median, the mean shifted down by the
    # measured fraction of a sigma (tools_backtest_nba_props_median.py, both seasons)
    # the role's lean (the second pass, 13 Nov 2026): the shift smaller for a man who started all of his last five, larger for another
    lean = 0.0
    if not m["last_season"] and PROPS_MEDIAN_LEAN.get(mk) and abs(d_stay) < 1e-9:
        lean = -PROPS_MEDIAN_LEAN[mk] if m["starts"] == m["n5"] else PROPS_MEDIAN_LEAN[mk]
        why.append("the median for a man who started %s of his last %s is read %.2f sigmas %s the market's own shift: at the model's median the over landed more than said for a man who started all five and less for another in each of three seasons (a bench man starts one night in ten, a long upper tail that lifts his mean over his median), scored" % (
            "all" if lean < 0 else ("none" if m["starts"] == 0 else "some"), "five" if m["n5"] == PROPS_LAST_N else str(m["n5"]), abs(lean), "above" if lean < 0 else "below"))
    shift_c = PROPS_MEDIAN_SHIFT[mk] + lean
    centre = mu - shift_c * sd
    pm, push = props_over(centre, sd, line)
    pm_c = pm / (1.0 - push) if push < 1.0 else 0.5
    pb0 = props_devig(prop["op"], prop["up"])
    shade = props_shade(mk, pb0)   # the over's shade (30 Oct 2026): by market, in full at a coin-flip price (2 Nov 2026)
    pb = pb0 - shade
    # the books' consensus (5 Nov 2026), in the simulation's place: the carded line against the median across the books, read on the book's chance
    cs, cons_shift, i_cons = ctx.get("cons"), 0.0, len(why)
    if cs and cs.get("line") is not None and sd > 0:
        cons_shift = max(-PROPS_CONS_CAP, min(PROPS_CONS_CAP, PROPS_CONS_K * (float(cs["line"]) - line) / sd))
        pb = min(max(pb + cons_shift, 0.02), 0.98)
        why.append("the books' consensus %g across %d books%s against %s's %g: the over read %+.1f points on the book's chance (the truth sat about half way toward the consensus on the 872 carded lines off it, 27 Oct to 2 Nov 2026: the over +6.7 points above its market's rate when the others sat above the carded line, the under +3.8 when below; scored at half that, capped at six)" % (
            float(cs["line"]), int(cs["n"]), (" (Pinnacle %g)" % float(cs["pin"])) if cs.get("pin") is not None else "", prop.get("book") or "the book", line, 100 * cons_shift))
    # recent form (5 Nov 2026): his last three against the line, shown, not scored
    fm = props_form(logs_this, mk, line)
    if fm:
        why.append("his last %d games: %s against %g (%d of %d over%s): shown, not scored (5 Nov 2026: read as a push on the projection or on the book's chance it did not help the bet walk-forward on seven nights of logs; its own line on the record tile is the measure)" % (
            PROPS_FORM_N, ", ".join("%g" % v for v in fm["vals"]), line, fm["over"], PROPS_FORM_N, (", %d on it" % fm["on"]) if fm["on"] else ""))
    p = props_blend(pb, pm_c)
    side = "OVER" if p >= 0.5 else "UNDER"
    chance = p if side == "OVER" else 1.0 - p
    price = prop["op"] if side == "OVER" else prop["up"]
    need = props_implied(price)
    edge = chance - need
    band = "BET" if (edge >= PROPS_BET_EDGE and chance >= PROPS_BET_CHANCE) else ("LEAN" if edge > 0 else "no edge")
    full = PROPS_SIDE_SHADE.get(mk, 0.0)
    if full > 0:
        why.append("projected %.1f against %s %.1f, one sigma %.1f, the chance read around the median %.1f (the stat skews right: at the mean the over lands %.0f%% of the time): the over %.1f%% by the projection, %.1f%% by the book's prices less the over's %.1f-point shade (%s's %.1f %s; the public plays overs, measured on 6,216 graded props); blended %.1f%% at %.0f to %.1f, the market the spine" % (
            mu, label, line, sd, centre, _phi(-shift_c) * 100, pm * 100, pb * 100, shade * 100, label, full * 100,
            "in full at a coin-flip price" if shade >= full - 1e-9 else ("at nothing, the price this far from a coin flip" if shade <= 1e-9 else "fading, the price this far from a coin flip"),
            p * 100, PROPS_ANCHOR, PROPS_MODEL_W))
    else:
        # the shade off and the model at a fifth (5 Nov 2026): the sheet chooses a side on the prop's own evidence again
        why.append("projected %.1f against %s %.1f, one sigma %.1f, the chance read around the median %.1f (the stat skews right: at the mean the over lands %.0f%% of the time): the over %.1f%% by the projection, %.1f%% by the book's prices%s; blended %.1f%% at %.0f to %.1f, the market the spine and the model %.0f%% of the say (5 Nov 2026: the over's shade is off, it had called the under on four props in five; the model's lean reads at its extremes, which is where the BET band fires)" % (
            mu, label, line, sd, centre, _phi(-shift_c) * 100, pm * 100, pb * 100, (" with the consensus read in" if abs(cons_shift) > 1e-9 else ""),
            p * 100, PROPS_ANCHOR, PROPS_MODEL_W, 100.0 * PROPS_MODEL_W / (PROPS_ANCHOR + PROPS_MODEL_W)))
    # what moves it (21 Oct 2026, the user: "highlight the areas of the prop bet that are
    # helping with the prediction the most"): each factor's push on the projection in the
    # stat's units, the others held, each pointing at its why line. The base is his own
    # rate at his own minutes; the regulars out, pace and the defence sum from it to the
    # projection exactly; the prior's pull and the minutes trend say what sits inside the
    # base. The page ranks them and marks the biggest.
    parts = []
    if r["this"] is not None and r["prior"] is not None:
        parts.append({"k": "prior", "t": "Last season's prior on his rate", "eff": round((rate0 - r["this"]) * mins0, 2), "i": 0})
    if m["season"] and not m["last_season"]:
        parts.append({"k": "minutes", "t": ("Minutes, his games in tonight's role against the season" if mrole else "Minutes, his last %d against the season" % m["n"]), "eff": round((mins0 - m["season"]) * rate0, 2), "i": i_mins})
    if abs(d_pull) > 1e-9:
        parts.append({"k": "pull", "t": "His season's minutes", "eff": round(rate0 * d_pull, 2), "i": i_pull})
    if abs(dmin) > 1e-9 or abs(drate) > 1e-12 or abs(d_carry) > 1e-12:
        parts.append({"k": "out", "t": "Who is out", "eff": round(rate_out * mins_a - rate0 * mins_p, 2), "i": i_out})
    if abs(d_ret) > 1e-9:
        parts.append({"k": "ret", "t": "His first games back", "eff": round(rate_out * d_ret, 2), "i": i_ret})
    if abs(d_stay) > 1e-9:
        parts.append({"k": "stay", "t": "On the bench, the five confirmed", "eff": round(rate_out * d_stay, 2), "i": i_stay})
    if abs(dmin_script) > 1e-9:
        parts.append({"k": "script", "t": "The game script, from %s" % ((sc or {}).get("src") or "the simulation"), "eff": round(rate_out * dmin_script, 2), "i": i_script})
    if abs(d_top) > 1e-9:
        parts.append({"k": "top", "t": "The top of the minutes", "eff": round(rate_out * d_top, 2), "i": i_top})
    if abs(d_mix) > 1e-9:
        parts.append({"k": "mix", "t": "The expected five: his games as a starter", "eff": round(rate_out * d_mix, 2), "i": i_mix})
    if drate_c > 0:
        parts.append({"k": "oppc", "t": "Their centre out", "eff": round(drate_c * mins, 2), "i": i_oppc})
    if abs(f_pace - 1.0) > 1e-9:
        parts.append({"k": "pace", "t": "Pace", "eff": round((f_pace - 1.0) * rate * mins, 2), "i": i_pace})
    if abs(f_home - 1.0) > 1e-9:
        parts.append({"k": "home", "t": "Home and road", "eff": round((f_home - 1.0) * rate * mins * f_pace, 2), "i": i_home})
    if abs(f_dvp - 1.0) > 1e-9:
        parts.append({"k": "dvp", "t": "Defence v position", "eff": round((f_dvp - 1.0) * rate * mins * f_pace * f_home, 2), "i": i_dvp})
    if abs(f_match - 1.0) > 1e-9:
        parts.append({"k": "match", "t": "The matchup, from the simulation", "eff": round((f_match - 1.0) * rate * mins * f_pace * f_home * f_dvp, 2), "i": i_match})
    if abs(cons_shift) > 1e-9:   # on the market's number, not the projection: the shift as the centre it stands for, in the stat's units
        parts.append({"k": "cons", "t": "The books' consensus, on the market's number", "eff": round(cons_shift * sd / 0.4, 2), "i": i_cons})
    res = {"proj": round(mu, 2), "sd": round(sd, 2), "med": round(centre, 2), "usg": (round(float(usg), 1) if usg is not None else None), "sdf": round(f_sd, 2),
           "starter": starter, "start_src": ctx.get("start_src"),
           "pm": round(pm, 4), "pb": round(pb, 4), "p": round(p, 4), "push": round(push, 4), "cons": (dict(cs, shift=round(cons_shift, 4)) if cs else None), "form": fm,
           "side": side, "chance": round(chance, 4), "price": price, "need": round(need, 4), "edge": round(edge, 4), "band": band,
           "mins": round(mins, 1), "rate36": round(rate * 36.0, 2), "base": round(rate0 * mins0, 2), "parts": parts, "why": why}
    if msh:   # a short game set aside in his minutes (13 Nov 2026): how, the game's minutes, what the five say untouched; the page says so and keeps its own caution off the row
        res["mshort"] = {"how": msh["how"], "min": msh["min"], "mean": msh["mean"], "read": round(mins0, 1)}
    # the levers as corrected on 13 Nov 2026: the mark, and what each read, so a later audit has the numbers and not the words
    res["lv"] = PROPS_LEVERS
    if mrole:
        res["mrole"] = {"how": mrole["how"], "games": mrole["games"], "starter": mrole["starter"], "mean": mrole["mean"], "read": round(mins0, 1)}
    if chg or lvl is not None:
        res["chg"] = {"new": round(chg["new"], 1) if chg else None, "back": round(chg["back"], 1) if chg else None, "dmin": round(dmin, 2),
                      "lvl": round(float(lvl), 1) if lvl is not None else None, "lg": round(float(lg), 1) if lg is not None else None, "drate36": round(drate * 36.0, 3)}
    if abs(d_carry) > 1e-12:   # what the men out carried (18 Nov 2026): the minutes and the stat new and back, and the share on each part of his rate
        res["carry"] = {"mnew": round(carry["mnew"], 1), "mback": round(carry["mback"], 1), "new": dict((c, round(carry["new"][c], 2)) for c in carry_sh), "back": dict((c, round(carry["back"][c], 2)) for c in carry_sh),
                        "share": dict((c, round(v, 4)) for c, v in carry_sh.items()), "drate36": round(d_carry * 36.0, 3), "n": carry["n"]}
    if r.get("drift"):
        res["drift"] = round(r["drift"], 4)
    if abs(d_ret) > 1e-9:
        res["ret"] = {"missed": int(missed), "f": round(f_back, 2), "dmin": round(d_ret, 2)}
    if abs(d_top) > 1e-9:
        res["top"] = round(d_top, 2)
    if abs(d_pull) > 1e-9:
        res["pull"] = round(d_pull, 2)
    if abs(d_stay) > 1e-9:
        res["stay"] = round(d_stay, 2)
    if mixn:   # the expected five as a role (21 Nov 2026): the two reads, the share between them and what it moved
        res["mix"] = {"w": mixn["w"], "any": round(mixn["any"], 1), "role": round(mixn["role"], 1), "dmin": round(d_mix, 2), "games": mixn["games"], "how": mixn["how"]}
    if abs(lean) > 1e-9:
        res["lean"] = round(lean, 2)
    return res, why


def nba_props_box(entry):
    """A graded game's box for the Props tab, by ESPN id: [name, minutes, points, rebounds, assists, threes]."""
    box = {}
    for key in ("pa", "ph"):
        for p in entry.get(key) or []:
            d = nba_player_dict(p)
            if d["id"]:
                box[d["id"]] = [d["n"], d["min"], d["pts"], d["reb"], d["ast"], d["tpm"]]
    return box


ESPN_TEAM_CODE = {v: k for k, v in ESPN_TRICODE.items()}   # the league's tricode -> ESPN's own (GSW -> GS)


def espn_team_roster(ab):
    """A club's roster from ESPN's team page, {espn id: (name, position)}:
    the authority on who is on which club today, since the game page lists
    nobody before tip-off (seen 19 Oct 2026) and the ledger's last club is a
    summer trade behind."""
    doc = espn_json("/teams/%s/roster" % ESPN_TEAM_CODE.get(ab, ab))
    out = {}
    for a in (doc or {}).get("athletes") or []:
        if a.get("id"):
            out[str(a["id"])] = (a.get("displayName") or a.get("fullName") or str(a["id"]), str(((a.get("position") or {}).get("abbreviation")) or ""))
    return out


def nba_props_path(out_dir, date_iso, close=False):
    """nba-props-DATE.json, or nba-props-close-DATE.json for the closing-line run (6 Nov 2026)."""
    return os.path.join(out_dir, ("nba-props-close-%s.json" if close else "nba-props-%s.json") % date_iso)


def props_war_men(ab, items, injuries, logs_this, logs_last, roster=None, club_dates=None, lineups=None, drift=None):
    """A club's men for the war machine (28 Nov 2026): [{id, n, st, min, pts, reb, ast, tpm}, ...].
      * Every man with a projected prop tonight (`items`: the game's rows), at the props engine's own minutes and means. A
        part with no line of its own is read off a combination that holds it and the parts that have one (his rebounds from
        points + rebounds less his points), else off his own rate at tonight's minutes, made to add to a combination he does
        have; a part with nothing to read it from is left None (nbawar fills a bench man's rate).
      * The rest of its rotation, marked `fill`: the men with no line posted who are not listed Out or Doubtful, each at the
        ledger's read of his minutes times the chance he plays (a man listed short of Out by props_maybe_plays, any other
        by the club's latest games he has missed, props_unlisted_plays), the PROPS_WAR_FILL of them read to play the most,
        their minutes scaled (inside PROPS_WAR_FILL_K) so the club adds to its 240, their lines their own rates.
    Who starts is the props engine's read for a posted man and props_role's for the rest; a club with no five to speak
    of takes the five read to play the most."""
    base = ("pts", "reb", "ast", "tpm")
    combos = (("pr", ("pts", "reb")), ("pa", ("pts", "ast")), ("ra", ("reb", "ast")), ("pra", ("pts", "reb", "ast")))
    posted = {}
    for x in items or []:
        if x.get("team") == ab and x.get("p") is not None and x.get("proj") is not None and x.get("mins"):
            posted.setdefault(str(x["pid"]), {})[x["mk"]] = x
    men = []
    for pid in sorted(posted):
        M = posted[pid]
        e1, e2 = (logs_this or {}).get(pid) or {}, (logs_last or {}).get(pid) or {}
        mins = sum(float(x["mins"]) for x in M.values()) / len(M)
        first = M[sorted(M)[0]]
        st = first.get("starter")
        if st not in (True, False):
            mm = props_minutes(e1.get("g"), e2.get("g"))
            st = bool(mm and (mm.get("starts") or 0) >= 3)
        got = dict((k, float(M[k]["proj"])) for k in base if k in M)
        for _ in (0, 1):
            for combo, parts in combos:
                miss = [k for k in parts if k not in got]
                if combo in M and len(miss) == 1:
                    v = float(M[combo]["proj"]) - sum(got[k] for k in parts if k != miss[0])
                    if v > 0.05:
                        got[miss[0]] = v
        free = []
        for k in base:
            if k not in got:
                rt = props_rate(e1.get("g"), e2.get("g"), k, (drift or {}).get(k))
                if rt:
                    got[k] = rt["rate"] * mins
                    free.append(k)
        for combo, parts in reversed(combos):
            loose = [k for k in parts if k in free]
            if combo in M and loose and all(k in got for k in parts):
                room = float(M[combo]["proj"]) - sum(got[k] for k in parts if k not in loose)
                have = sum(got[k] for k in loose)
                if have > 0 and room > 0.05:
                    f = max(0.5, min(2.0, room / have))
                    for k in loose:
                        got[k] *= f
                        free.remove(k)
        m = {"id": pid, "n": first.get("name"), "st": bool(st), "min": mins}
        for k in base:
            m[k] = got.get(k)
        men.append(m)
    out_ids, maybe = set(), {}
    for inj in (injuries or {}).get(ab) or []:
        st_, pid = str(inj.get("st") or ""), str(inj.get("id") or "")
        if not st_ or not pid:
            continue
        if st_.lower() in PROPS_OUT_STATUSES:
            out_ids.add(pid)
        else:
            maybe[pid] = props_maybe_plays(st_)
    dates = ((club_dates if club_dates is not None else props_club_dates(logs_this)).get(ab)) or []
    fills = []
    for pid, e in sorted((logs_this or {}).items(), key=lambda kv: str(kv[0])):
        pid = str(pid)
        if e.get("team") != ab or pid in posted or pid in out_ids or (roster and pid not in roster):
            continue
        gs = [g for g in e.get("g") or [] if g.get("min", 0) > 0 and g.get("tm") == ab]
        if not gs:
            continue
        e2 = (logs_last or {}).get(pid) or {}
        mm = props_minutes(e.get("g"), e2.get("g"))
        if not mm:
            continue
        plays = maybe[pid] if pid in maybe else props_unlisted_plays(sum(1 for d in dates if d > gs[-1]["d"]))
        mins = mm["proj"] * plays
        if mins < 1.0:
            continue
        role = props_role(e.get("n"), ab, lineups, e.get("g"), e2.get("g"))[0]
        f = {"id": pid, "n": e.get("n"), "st": role if role in (True, False) else bool((mm.get("starts") or 0) >= 3), "min": mins, "fill": True}
        for k in base:
            rt = props_rate(e.get("g"), e2.get("g"), k, (drift or {}).get(k))
            f[k] = rt["rate"] if rt else None           # his rate a minute for now: his minutes are set below
        fills.append(f)
    fills.sort(key=lambda f: (-f["min"], f["id"]))
    fills = fills[:PROPS_WAR_FILL]
    have, tf = sum(m["min"] for m in men), sum(f["min"] for f in fills)
    if tf > 0:
        k_ = max(PROPS_WAR_FILL_K[0], min(PROPS_WAR_FILL_K[1], (240.0 - have) / tf))
        for f in fills:
            f["min"] *= k_
    fills = [f for f in fills if f["min"] >= 1.0]
    for f in fills:
        for k in base:
            f[k] = f[k] * f["min"] if f[k] is not None else None
    men.extend(fills)
    if sum(1 for m in men if m["st"]) < 3:
        for m in sorted(men, key=lambda m: (-m["min"], m["id"]))[:5]:
            m["st"] = True
    return men


def props_war(row, date_iso, sim_prof, men_a, men_h, runs=NBA_WAR_RUNS):
    """One game through the war machine (28 Nov 2026). Every projected prop of row["props"] gets
      war   {p, raw, mean, sd}: the chance of the over on the replays' shape with their mean set on his projection (pushes
            out), the plain share of the replays over the line, and the replays' own mean and spread for the line;
      wlad  [[k, the chance of k or more], ...]: his odds shape at round numbers about the line;
    and the game's block is returned for row["war"]: {v, n, men, sd, ties, ot, gone, tot, lines, scale, rows, posted, fill,
    rest, plain, secs} (nbawar.war_card; the page reads how any two lines move together off men, sd and ties). The clubs
    are the ledger's profiles (league-average ones where a club has none, `plain`); the game is the book's when the row
    carries its spread and total (the men with no line posted are scaled so each club adds to the book's points). The
    replays are seeded by the date and the two clubs, so the same inputs give the same file."""
    aab, hab = row["aab"], row["hab"]
    t0 = time.time()
    setup = None
    if sim_prof:
        try:
            setup = nbasim.setup_from_profiles(sim_prof, aab, hab, date_iso)
        except Exception:   # noqa: BLE001
            setup = None
    plain = not setup
    if plain:
        setup = nbawar.plain_setup(aab, hab)
    try:
        tot, sp = float(row.get("total")), float(row.get("spread"))
        lines = ((tot + sp) / 2.0, (tot - sp) / 2.0)        # the home side's number and the total, as each club's points (away, home)
    except (TypeError, ValueError):
        lines = None
    seed = sum((i + 1) * ord(c) for i, c in enumerate("%s %s %s" % (date_iso, aab, hab))) % 2000000011
    ws = nbawar.war_setup(setup, men_a, men_h, seed=seed, lines=lines)
    nbawar.war_tune(ws, seed=seed + 1)
    run = nbawar.war_run(ws, n=runs, seed=seed + 2)
    live = [x for x in row["props"] if x.get("p") is not None and x.get("proj") is not None]
    card = nbawar.war_card(ws, run, [{"pid": x["pid"], "mk": x["mk"], "line": x["line"], "proj": x["proj"]} for x in live])
    read = 0
    for x, r in zip(live, card["rows"]):
        if r:
            x["war"] = {"p": r["p"], "raw": r["raw"], "mean": r["mean"], "sd": r["sd"]}
            x["wlad"] = r["lad"]
            read += 1
    game = card["game"]
    game.update({"rows": read, "posted": [sum(1 for m in men if not m.get("fill")) for men in (men_a, men_h)], "fill": [sum(1 for m in men if m.get("fill")) for men in (men_a, men_h)],
                 "rest": [any(m.get("rest") for m in side) for side in ws["men"]], "plain": plain, "secs": round(time.time() - t0, 1)})
    return game


def props_war_game(row, date_iso, sim_prof, injuries, logs_this, logs_last, rosters, club_dates, lineups, drift, log, runs=NBA_WAR_RUNS):
    """The war machine on one game, as the props run calls it once the game's props are projected: the two rotations
    (props_war_men), the replays (props_war), the game's block on row["war"] and a line in the run's window. Returns
    the seconds it took (0 where the game was not played). It is a reading BESIDE the props and must never cost the run:
    a club with no rotation in hand is not played, and whatever goes wrong inside is said in the window and on the row
    ({"off": why}), the game's props left exactly as they were."""
    aab, hab = row["aab"], row["hab"]
    try:
        men_a = props_war_men(aab, row["props"], injuries, logs_this, logs_last, (rosters or {}).get(aab), club_dates, lineups, drift)
        men_h = props_war_men(hab, row["props"], injuries, logs_this, logs_last, (rosters or {}).get(hab), club_dates, lineups, drift)
        thin = [NBA_NICK.get(ab, ab) for ab, men in ((aab, men_a), (hab, men_h)) if len(men) < PROPS_WAR_MIN_MEN or sum(m["min"] for m in men) < PROPS_WAR_MIN_MINUTES]
        if thin:
            row["war"] = {"off": "no rotation in hand for %s" % " and ".join(thin)}
            log("  the war machine: not played, %s" % row["war"]["off"])
            return 0.0
        w = row["war"] = props_war(row, date_iso, sim_prof, men_a, men_h, runs)
        log("  the war machine: %d replays in %.1f s, %d props read; %s %.1f, %s %.1f a replay%s; %d and %d men with a line, %d and %d without%s; overtime %.1f%%, a fourth begun 16 or more apart %.0f%%" % (
            w["n"], w["secs"], w["rows"], row.get("away") or aab, w["tot"][0], row.get("home") or hab, w["tot"][1],
            (" (the book's %.1f and %.1f)" % tuple(w["lines"])) if w.get("lines") else " (no spread and total: the men's own sums)",
            w["posted"][0], w["posted"][1], w["fill"][0], w["fill"][1], " (league-average clubs: no profile)" if w.get("plain") else "", 100.0 * w["ot"], 100.0 * w["gone"]))
        return w["secs"]
    except Exception as e:  # noqa: BLE001
        row["war"] = {"off": "the replays failed (%s)" % e}
        for x in row["props"]:
            x.pop("war", None)
            x.pop("wlad", None)
        log("  the war machine: failed on this game (%s); its props stand as they are, without the replays" % e)
        return 0.0


def make_nba_props(date_iso, out_dir, log, topup=False, sim_runs=NBA_SIM_RUNS, close=False):
    """The day's player props with the slate's projection beside each, for The
    Super Model's Props tab: nba-props-DATE.json. The lines come from The Odds
    API (a credit a market a game), the history from the ledgers, who is out
    from ESPN, the defence table from HashtagBasketball.
    With close=True (6 Nov 2026, the closing line): the same run a few minutes
    before the first tip, written as nba-props-close-DATE.json in the close
    format; the page attaches each prop's closing line and prices to the row
    already loaded and grades every pick against the close as well as the
    box (closing line value: the market's last word, read in weeks where the
    results take months)."""
    key = odds_key(out_dir)
    if close:
        log("The closing-line run (6 Nov 2026): the lines as the books post them now, written beside the morning's file; load it on the Props tab after the morning's props and before the grade.")
    if topup:
        nba_ledger_topup(date_iso, out_dir, log)
    season = nba_season_id(date_iso)
    led = nba_ledger_for(out_dir, season, log)                       # a ledger left in another folder is brought in (12 Nov 2026)
    prior = nba_ledger_for(out_dir, nba_prev_season(season), log)
    logs_last = nba_player_logs(prior["games"] if prior else [])
    logs_this = nba_player_logs(led["games"] if led else [], prior_logs=logs_last)   # last season names the regulars until this season can (26 Oct 2026)
    full_this = sum(1 for e in logs_this.values() for g in e["g"] if g["full"])
    full_last = sum(1 for e in logs_last.values() for g in e["g"] if g["full"])
    log("Ledgers: %s %d games (%d player lines with the box stats), %s %d games (%d with)." % (
        season, len(led["games"]) if led else 0, full_this, nba_prev_season(season), len(prior["games"]) if prior else 0, full_last))
    ledgers = {"folder": os.path.abspath(out_dir), "this": {"season": season, "games": len(led["games"]) if led else 0, "lines": full_this},
               "last": {"season": nba_prev_season(season), "games": len(prior["games"]) if prior else 0, "lines": full_last}}
    brought = dict((s, _LEDGER_FROM[(os.path.normcase(os.path.abspath(out_dir)), s)]) for s in (season, nba_prev_season(season)) if (os.path.normcase(os.path.abspath(out_dir)), s) in _LEDGER_FROM)
    if brought:
        ledgers["brought"] = brought   # the folder a ledger was copied in from on this run (12 Nov 2026)
    if not led and not prior:
        log("  NO LEDGER FOUND in %s: every prop will read 'no history to project from'. The props run reads nba-ledger-%s.json and nba-ledger-%s.json from the folder it is started in; run it from the slate folder (Run NBA props.bat there), with the ledgers beside it." % (
            ledgers["folder"], season.replace("-", ""), nba_prev_season(season).replace("-", "")))
    elif not prior:
        log("  LAST SEASON'S LEDGER NOT FOUND: nba-ledger-%s.json is not in %s. With a game or two this season nobody has the %d minutes a projection needs, so every prop will read 'no history'. Put the file back beside slate.py and run this again." % (
            nba_prev_season(season).replace("-", ""), ledgers["folder"], int(PROPS_MIN_MINUTES)))
    if prior and not full_last:
        log("  Last season's ledger has no box stats yet: run the NBA ledger for %s once (Run NBA ledger.bat) and rebounds, assists and threes get a history." % nba_prev_season(season))
    tables, league = nba_team_tables(led["games"] if led else [], date_iso)
    ptables, pleague = nba_team_tables(prior["games"] if prior else [], "9999-12-31")
    league_pace = (league or {}).get("pace") or (pleague or {}).get("pace")

    def club_pace(ab):
        t = tables.get(ab)
        if t and t["n"] >= NBA_MIN_TEAM_GAMES:
            return t["pace"]
        t = ptables.get(ab)
        return t["pace"] if t else None
    # the simulation's profiles (25 Oct 2026): the matchup lever and the pace lever's base, this season blended with last
    sim_prof = None
    if nbasim and (led or prior):
        try:
            sim_prof = nbasim.profiles_from_ledger(led["games"] if led else [], date_iso, prior_games=prior["games"] if prior else None, tend=nba_load_tend(out_dir))
            log("Profiles: %d clubs; the matchup lever shown at no weight and the game's runs off the props (5 Nov 2026: both measured null on 4,800 graded props); the game script reads the spread, the books' consensus is the scored lever." % len(sim_prof["teams"]))
        except Exception as e:  # noqa: BLE001
            log("Simulation profiles could not be built (%s): no matchup lever today." % e)

    def club_match(team, opp, home_side):
        """ctx['match'] for a club: its expected points per possession in the game against its own rating."""
        if not sim_prof:
            return None
        off, dfn = sim_prof["teams"].get(team), sim_prof["teams"].get(opp)
        if not off or not dfn or not off.get("ortg"):
            return None
        o = dict(off)
        o.update(nbasim.rest_flags(sim_prof["last"], team, date_iso))
        o["out_adj"] = 0.0
        d = dict(dfn)
        d["out_dadj"] = 0.0
        ppp = nbasim._target(o, d, sim_prof["league"], home_side)
        return {"f": round(ppp * 100.0 / off["ortg"], 4), "ortg": round(off["ortg"], 1), "drtg": round(dfn["drtg"], 1), "lg": round(sim_prof["league"]["ortg"], 1), "home": bool(home_side), "b2b": bool(o.get("b2b")), "n": off.get("n", 0)}
    injuries = {}
    try:
        injuries = nba_injuries()
        log("Injury report: %d clubs, %d players listed." % (len(injuries), sum(len(v) for v in injuries.values())))
    except Exception as e:  # noqa: BLE001
        log("Could not read the injury report (%s): nobody counted as out." % e)
    # RotoWire's lineups page too (26 Oct 2026): its outs join the report and a confirmed starter ESPN still has Out is counted in
    lineups = nba_lineups(date_iso, log)
    if (lineups or {}).get("rw"):
        injuries, _rw_notes = nba_injuries_rotowire(injuries, lineups, [logs_this, logs_last], log)
    war_note = None if close else nba_war_note()
    war_on = not close and war_note is None
    war_games, war_secs = 0, 0.0
    if war_note:
        nba_sim_engine_shout(log, war_note)
    elif war_on:
        log("The war machine (28 Nov 2026): each game replayed man by man %d times once its props are projected. A prop's own chance is not changed by it; the replays' chance and his odds shape ride beside it, and the same-game pairs are joined by how the two lines moved together in the replays." % NBA_WAR_RUNS)
    dvp_this = nba_dvp_table(led["games"] if led else [], date_iso)
    dvp_last = nba_dvp_table(prior["games"] if prior else [])
    log("Defence v position from the ledgers: %d defence-position-market factors this season, %d last season (guards, forwards, centres)." % (len(dvp_this), len(dvp_last)))
    # the levers as corrected on 13 Nov 2026: last season's prior at this season's level, and who is out read as a change (the
    # minutes) and against the league's night (the rate)
    drift = props_prior_drift(logs_this, logs_last)
    if drift["minutes"] >= PROPS_DRIFT_MIN:
        log("Last season's rates against this season so far (the men with both, %d minutes): points x%.3f, rebounds x%.3f, assists x%.3f, threes x%.3f; last season's prior is read at that level." % (
            int(drift["minutes"]), drift["pts"], drift["reb"], drift["ast"], drift["tpm"]))
    elif logs_last:
        log("Last season's prior is read as it is: the men with both seasons have %d minutes this season, and its level is read from %d." % (int(drift["minutes"]), int(PROPS_DRIFT_MIN)))
    club_dates = props_club_dates(logs_this)
    report_ok = bool(injuries)
    league_out = None
    if report_ok and club_dates:
        lvls = [props_out_level(props_club_night(ab, injuries, None, logs_this, logs_last, club_dates)) for ab in sorted(club_dates)]
        league_out = sum(lvls) / len(lvls)
        log("Regulars out across the league by today's report: %.1f minutes a game a club over %d clubs; a club's own is read against it." % (league_out, len(lvls)))
    elif not report_ok:
        log("No injury report: who is out is not read on the minutes or the rates today.")
    htb = {}
    try:
        htb = parse_hashtag_dvp(fetch_text(HASHTAG_DVP))
        log("HashtagBasketball's table: %d position-club rows, shown beside the ledger's factor." % len(htb))
    except Exception as e:  # noqa: BLE001
        log("Could not read HashtagBasketball's table (%s): the ledger's factor stands alone." % e)
    day = {}
    try:
        for g in nba_day_games(date_iso):
            day[(g["away"], g["home"])] = g
        log("ESPN scoreboard: %d game%s on %s." % (len(day), "" if len(day) == 1 else "s", date_iso))
    except Exception as e:  # noqa: BLE001
        log("Could not read ESPN's scoreboard (%s): no rosters, spreads or totals beside the props." % e)
    events = [ev for ev in fetch_odds_events("NBA", key) if us_game_date(ev.get("commence_time") or "") == date_iso]
    log("The Odds API lists %d event%s on %s." % (len(events), "" if len(events) == 1 else "s", date_iso))
    started = [ev for ev in events if odds_started(ev, now_utc())]
    for ev in started:
        log("%s @ %s: started %s UTC, skipped; its props are in-play lines now, and the calls made before tip stand on the sheet" % (
            ev.get("away_team"), ev.get("home_team"), str(ev.get("commence_time") or "")[11:16]))
    events = [ev for ev in events if ev not in started]
    if not events:
        log("Nothing to project for %s. The run is for today unless told otherwise: python slate.py nba-props --date 2026-10-21 (or add --date to the bat file's click)." % date_iso)
    markets = ",".join(api for _mk, api, _lab in PROPS_MARKETS)
    games, credits_used, roster_cache = [], 0, {}
    # Kalshi is off the props from 5 Nov 2026 (the user: "remove the kalshi completely from the props") and off the game's row from 23 Nov 2026
    for ev in events:
        aab, hab = nba_nick_tricode(ev.get("away_team")), nba_nick_tricode(ev.get("home_team"))
        away, home = NBA_NICK.get(aab, ev.get("away_team")), NBA_NICK.get(hab, ev.get("home_team"))
        if not aab or not hab:
            log("%s @ %s: could not place the clubs; skipped" % (ev.get("away_team"), ev.get("home_team")))
            continue
        try:
            doc = fetch_odds_event("NBA", ev["id"], key, ODDS_BOOKS, markets=markets)
        except Exception as e:  # noqa: BLE001
            log("%s @ %s: no props from the API (%s)" % (away, home, e))
            continue
        used, left = odds_credits()
        credits_used += used or 0
        props = odds_event_props(doc, ODDS_BOOKS)
        g = day.get((aab, hab)) or {}
        rosters, roster_pos = {}, {}
        for ab in (aab, hab):
            try:
                if ab not in roster_cache:
                    roster_cache[ab] = espn_team_roster(ab)
                rosters[ab] = {pid: nm for pid, (nm, _pos) in roster_cache[ab].items()}
                roster_pos.update({pid: pos for pid, (_nm, pos) in roster_cache[ab].items()})
            except Exception as e:  # noqa: BLE001
                log("  %s: no roster from ESPN's team page (%s); the ledgers place its players" % (NBA_NICK.get(ab, ab), e))
        pace_a, pace_h = club_pace(aab), club_pace(hab)
        pace = (pace_a + pace_h) / 2.0 if pace_a and pace_h else (pace_a or pace_h)
        out, outc, night = {}, {}, {}
        for ab in (aab, hab):
            out[ab] = props_out_minutes(ab, injuries, logs_this, logs_last)
            night[ab] = props_club_night(ab, injuries, rosters.get(ab), logs_this, logs_last, club_dates) if report_ok else None   # who is out as the corrected levers read it (13 Nov 2026)
            outc[ab] = props_out_centres(ab, injuries, logs_this, logs_last, roster_pos)   # the club's centres out, read by the other side's bigs (28 Oct 2026)
        odds = g.get("odds") or {}
        row = {"gid": g.get("id"), "away": away, "home": home, "aab": aab, "hab": hab, "tip": g.get("t") or ev.get("commence_time"),
               "spread": odds.get("sp"), "total": odds.get("total"), "pace": round(pace, 1) if pace else None, "league_pace": round(league_pace, 1) if league_pace else None,
               "out": {ab: [[n, round(mpg, 1) if mpg is not None else None, st] for n, mpg, st in out[ab][1]] for ab in (aab, hab)},
               "maybe": {ab: [[n, round(mpg, 1), st, plays] for _pid, n, mpg, st, plays in (night[ab] or {}).get("maybe") or []] for ab in (aab, hab)},   # the regulars listed short of Out, with the chance each plays (13 Nov 2026)
               "lvl": {ab: (round(props_out_level(night[ab]), 1) if night[ab] else None) for ab in (aab, hab)}, "lg": (round(league_out, 1) if league_out is not None else None),
               "fives": {s_: (lambda rw: {"status": rw.get("status") or "", "five": rw.get("five") or [], "maybe": rw.get("maybe") or []} if rw else None)(nba_lineup_for(lineups, NBA_NICK.get(ab_, ab_), ab_)) for s_, ab_ in (("away", aab), ("home", hab))},   # the starting fives (27 Oct 2026), for the prop's panel
               "props": [], "unmatched": []}
        log("%s @ %s: %d props%s%s" % (away, home, len(props), (" · pace %.1f" % pace) if pace else "",
                                       "".join(" · %s out: %s" % (NBA_NICK.get(ab, ab), ", ".join("%s (%s)" % (n, ("%.0f mpg" % mpg) if mpg is not None else "no line") for n, mpg, _s in out[ab][1])) for ab in (aab, hab) if out[ab][1])))
        # the market on the game (5 Nov 2026), in the simulation's place: each club's points implied by the book's total and spread
        # against its points a game by the ratings, the spread's expected margin and blowout chance (the game script reads the margin)
        def prof_ppg(ab):
            t = (sim_prof or {}).get("teams", {}).get(ab)
            return round(t["ortg"] * t["pace"] / 100.0, 1) if t and t.get("ortg") and t.get("pace") else None
        script = props_spread_script(odds.get("sp")) if odds.get("sp") is not None else None
        mk_a, mk_h = props_market_block(odds, False, prof_ppg(aab)), props_market_block(odds, True, prof_ppg(hab))
        if mk_a and mk_h:
            log("  the market: %s %.1f and %s %.1f implied by the total %s and the spread %s%s; the expected margin %.1f, a blowout of 15 or more %.0f%% of the time" % (
                away, mk_a["tt"], home, mk_h["tt"], odds.get("total"), odds.get("sp"),
                (" (the ratings' %s and %s a game)" % (mk_a["ppg"], mk_h["ppg"])) if mk_a.get("ppg") and mk_h.get("ppg") else "", script["emargin"], 100 * script["blowout"]))
        for pr in props:
            pid, team, how = props_match_player(pr["name"], (aab, hab), logs_this, logs_last, rosters)
            if not pid or not team:
                row["unmatched"].append([pr["name"], pr["mk"], pr["line"], how])
                continue
            opp = hab if team == aab else aab
            e1, e2 = logs_this.get(pid) or {}, logs_last.get(pid) or {}
            pos = POS3.get(str(e1.get("pos") or e2.get("pos") or roster_pos.get(pid) or "").upper(), "")
            self_out = ""
            for n, mpg, st in out[team][1]:
                if props_name_key(n) == props_name_key(pr["name"]):
                    self_out = st
            dmk = "pts" if pr["mk"] in ("pra", "pr", "pa") else ("reb" if pos in ("F", "C") else "ast") if pr["mk"] == "ra" else pr["mk"]   # a combo reads the defence on its points; rebounds + assists on the man's position
            dv = props_dvp_blend(dvp_this.get((opp, pos, dmk)), dvp_last.get((opp, pos, dmk))) if pos else None
            dvs = dict((c, props_dvp_blend(dvp_this.get((opp, pos, c)), dvp_last.get((opp, pos, c)))) for c in PROPS_COMBOS.get(pr["mk"], ())) if pos else {}   # a combo's parts, each off its own table (13 Nov 2026)
            usage_ = props_usage(e1.get("g"), e2.get("g"))
            starter_, start_src = props_role(pr["name"], team, lineups, e1.get("g"), e2.get("g"))
            ctx = {"out_mpg": out[team][0], "out_names": [(n, mpg, st) for n, mpg, st in out[team][1] if mpg is not None and mpg >= PROPS_REGULAR_MPG],
                   "maybe": out[team][2], "pace": pace, "league_pace": league_pace, "home": team == hab, "pos": pos, "opp_nick": NBA_NICK.get(opp, opp),
                   "pace_team": pace_h if team == hab else pace_a, "pace_opp": pace_a if team == hab else pace_h, "match": club_match(team, opp, team == hab),
                   "usage": (usage_[0] if usage_ else None), "usage_src": (usage_[1] if usage_ else None), "starter": starter_, "start_src": start_src,
                   "script": script,   # the game script (30 Oct 2026), off the spread from 5 Nov 2026
                   "cons": props_consensus(pr.get("books"), pr["line"]),   # the books' consensus (5 Nov 2026), the scored lever in the simulation's place
                   "dvp": dv, "htb": htb_line(htb, NBA_NICK.get(opp, opp), opp, pos, dmk) if pos else None,
                   "opp_out_mpg": out[opp][0], "opp_out_names": [(n, mpg, st) for n, mpg, st in out[opp][1] if mpg is not None and mpg >= PROPS_REGULAR_MPG],
                   "opp_out_c_mpg": outc[opp][0], "opp_out_c_names": outc[opp][1], "self_out": self_out,
                   # the corrected levers (13 Nov 2026)
                   "drift": drift, "dvps": dvs, "out_change": props_out_change(pid, logs_this, night[team]) if night[team] else None,
                   "missed": props_games_missed(pid, team, logs_this, club_dates),   # his club's games since his last for it (the second pass)
                   "debut": bool(logs_this.get(pid) and logs_this[pid].get("g")) and props_games_missed(pid, team, logs_this, club_dates) is None,   # games this season, none of them for this club
                   "out_level": props_out_level(night[team], skip=str(pid)) if night[team] else None, "out_league": league_out,
                   "carry": props_out_carry(pid, logs_this, logs_last, night[team]) if night[team] else None,   # what the men out carried (18 Nov 2026)
                   "maybes": [(n, st, plays) for rid, n, _mpg, st, plays in (night[team] or {}).get("maybe") or [] if rid != str(pid)] if night[team] else None}
            proj, why = props_project(pr, e1.get("g"), e2.get("g"), ctx)
            season_logs = e1.get("g") or e2.get("g") or []
            recent = [[g_["d"], g_["opp"], 1 if g_["home"] else 0, g_["min"], props_stat(g_, pr["mk"]), props_game_factors(g_, season_logs, pr["mk"], league_pace, e2.get("g") if e1.get("g") else None),
                       props_game_tries(g_, season_logs, pr["mk"], e2.get("g") if e1.get("g") else None)] for g_ in season_logs[-10:]]   # the tries seventh (7 Nov 2026), in the page's own colour
            item = {"pid": pid, "name": e1.get("n") or e2.get("n") or pr["name"], "team": team, "opp": opp, "home": team == hab, "pos": pos,
                    "mk": pr["mk"], "line": pr["line"], "op": pr["op"], "up": pr["up"], "book": pr["book"], "books": pr["books"], "log": recent, "why": why}
            if pr["mk"] == "pts" and night[team]:   # who steps up (18 Nov 2026): on his points row, for the page's decision card; shown, never scored
                try:
                    step = props_step_up(pid, logs_this, logs_last, night[team])
                except Exception:           # a reading that is only shown must never cost the run
                    step = None
                if step:
                    item["step"] = step
            if proj:
                item.update(proj)
                mk_ = mk_h if team == hab else mk_a
                if mk_:
                    item["mkt"] = mk_
            row["props"].append(item)
        row["props"].sort(key=lambda x: (-(x.get("edge") if x.get("edge") is not None else -9), x["name"], x["mk"]))
        projected = sum(1 for x in row["props"] if x.get("p") is not None)
        log("  %d placed and projected, %d placed without a projection, %d not placed%s" % (
            projected, len(row["props"]) - projected, len(row["unmatched"]), (" (credits: %s used, %s left)" % (used, left)) if used is not None else ""))
        for x in row["props"][:3]:
            if x.get("p") is not None:
                log("    %s %s %s %s at %+d: %.1f%% (needs %.1f%%) %s · proj %.1f" % (x["name"], x["side"], x["line"], dict((m, lab) for m, _a, lab in PROPS_MARKETS)[x["mk"]], x["price"], x["chance"] * 100, x["need"] * 100, x["band"], x["proj"]))
        if war_on and projected:
            secs_ = props_war_game(row, date_iso, sim_prof, injuries, logs_this, logs_last, rosters, club_dates, lineups, drift, log)
            if (row.get("war") or {}).get("ties") is not None:
                war_games += 1
                war_secs += secs_
        games.append(row)
    war_doc = {"on": war_on, "v": (getattr(nbawar, "VERSION", None) if nbawar is not None else None), "runs": NBA_WAR_RUNS if war_on else 0, "games": war_games, "secs": round(war_secs, 1), "note": war_note,
               "what": "each game replayed man by man (nbawar.py): `war` and `wlad` on a projected prop, `war` on its game; a prop's own chance is not changed"}
    doc = {"format": PROPS_CLOSE_FORMAT if close else PROPS_FORMAT, "version": 1, "date": date_iso, "generated": now_utc(), "source": "slate.py nba-props%s: The Odds API, the ledgers, ESPN, HashtagBasketball" % (" --close" if close else ""),
           "credits": credits_used, "games": games, "ledgers": ledgers, "war": war_doc,   # what the run read (23 Oct 2026): the page says so when nothing projects
           "levers": PROPS_LEVERS, "drift": dict((k, round(v, 4)) for k, v in drift.items()), "league_out": (round(league_out, 1) if league_out is not None else None),   # the levers as corrected on 13 Nov 2026
           "method": {"anchor": PROPS_ANCHOR, "model": PROPS_MODEL_W, "side_shade": PROPS_SIDE_SHADE, "shade_tent": PROPS_SHADE_TENT, "script_per_point": PROPS_SCRIPT_PER_POINT, "script_base": PROPS_SCRIPT_BASE, "sd_k": PROPS_SD_K, "out_min_per30": PROPS_OUT_MIN_PER30, "out_rate_per30": PROPS_OUT_RATE_PER30, "dvp_weight": PROPS_DVP_WEIGHT, "dvp_shrink": PROPS_DVP_SHRINK,
                      "match_alpha": PROPS_MATCH_ALPHA, "pace": "the game's possessions against the club's own", "usage_sd": PROPS_USAGE_SD, "role_sd": PROPS_ROLE_SD, "usage_cuts": PROPS_USAGE_CUTS, "thin_sd": PROPS_THIN_SD,
                      "script_src": "the spread", "margin_sd": PROPS_MARGIN_SD, "cons_k": PROPS_CONS_K, "cons_cap": PROPS_CONS_CAP, "cons_min_books": PROPS_CONS_MIN_BOOKS, "sim": "off the props from 5 Nov 2026 (measured null)",
                      "shade": "off from 5 Nov 2026 (it had called the under on four props in five)", "kalshi": "off the props from 5 Nov 2026",
                      "form_n": PROPS_FORM_N, "form": "shown, not scored (5 Nov 2026): his last three against the line, on its own record line",
                      "short_game": {"share": PROPS_SHORT_SHARE, "rise": PROPS_SHORT_RISE, "half": PROPS_SHORT_HALF, "from": "13 Nov 2026: a short game in his last five set aside in the minutes (out for a man who started all five, half a game otherwise)"},
                      "levers": {"version": PROPS_LEVERS, "from": "13 Nov 2026, the levers' audit: who is out read as the change against his last five on the minutes and against the league's night on the rate; pace at its share; a combo's defence by its parts; last season's prior at this season's level; his games in tonight's role when the five is confirmed",
                                 "out_change": PROPS_OUT_CHANGE, "out_change_role": {"starter": PROPS_OUT_CHANGE_ROLE[True], "bench": PROPS_OUT_CHANGE_ROLE[False]}, "out_change_at": PROPS_OUT_CHANGE_AT, "maybe_plays": PROPS_MAYBE_PLAYS, "unlisted_plays": PROPS_UNLISTED_PLAYS,
                                 "out_pts_share": PROPS_OUT_PTS_SHARE, "out_ast_per30": PROPS_OUT_AST_PER30, "out_carry": dict((c, list(v)) for c, v in PROPS_OUT_CARRY.items()), "out_carry_cap": PROPS_OUT_CARRY_CAP, "out_carry_from": "18 Nov 2026: what the regulars out and back average in the stat, by how new it is to him, as a share of his rate (minutes new, the stat new, minutes back, the stat back, the stat's unit a game)", "pace_share": PROPS_PACE_SHARE, "drift_min": PROPS_DRIFT_MIN, "drift_clamp": PROPS_DRIFT_CLAMP,
                                 "role_flat": {"starter": PROPS_ROLE_FLAT[True], "bench": PROPS_ROLE_FLAT[False]}, "club_recent": PROPS_CLUB_RECENT,
                                 "second_pass": "13 Nov 2026: his minutes from his last ten games, the recent counting most; a starter's short last game at half; the first games back after his own games missed; the league's home and road on the rate",
                                 "read_n": PROPS_READ_N, "read_decay": PROPS_READ_DECAY, "short_last": PROPS_SHORT_LAST, "back_games": PROPS_BACK_GAMES, "home_rate": PROPS_HOME_RATE,
                                 "top": {"at": PROPS_TOP_AT, "share": PROPS_TOP_SHARE}, "season_pull": PROPS_SEASON_PULL, "season_hold": PROPS_SEASON_HOLD,
                                 "median_lean": PROPS_MEDIAN_LEAN, "bench_stays": PROPS_BENCH_STAYS, "chance": "13 Nov 2026: the sigma's factors re-measured at the lines (narrower on every market), assists' and threes' median shift, the role's lean on the median"}}}
    path = nba_props_path(out_dir, date_iso, close)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    n = sum(len(g["props"]) for g in games)
    if not prior and not close and LEDGER_FIND["on"]:
        ledger_shout(log, out_dir, nba_prev_season(season), "Every projection in this file rests on this season's games alone: no last season to blend.")
    if close:
        log("Wrote %s: the closing lines on %d props on %d game%s, %d credits. Open The Super Model -> NBA PROPS -> Load props and pick it: it attaches the close to the props already loaded and the record reads every pick against the close." % (path, n, len(games), "" if len(games) == 1 else "s", credits_used))
    else:
        log("Wrote %s: %d props on %d game%s, %d credits. Open The Super Model -> NBA PROPS -> Load props." % (path, n, len(games), "" if len(games) == 1 else "s", credits_used))
    return path


# ---- expected goals, from MoneyPuck's team file ------------------------------
# https://moneypuck.com/data.htm -- "Team" season summary, one row per club per
# situation. The 'all' row's xGoalsFor and xGoalsAgainst over games_played are
# the two figures the sheet scores (totals/nhl.py, "Expected goals"), against
# the league mean of the SAME table, which the slate writes beside them. Read
# against the user's download of 6 Oct 2026. A teams.csv saved in the folder
# is the fallback when the site cannot be reached.
MONEYPUCK_TEAMS = "https://moneypuck.com/moneypuck/playerData/seasonSummary/%s/regular/teams.csv"


def parse_moneypuck_teams(text):
    """{club: {gp, xgf, xga, sf, gf}} per game, and the league mean xG per
    team-game, from the 'all' rows."""
    rows = list(csv.DictReader(io.StringIO(text)))
    rates, gp_t, xgf_t, xga_t = {}, 0.0, 0.0, 0.0
    for r in rows:
        if (r.get("situation") or "").strip() != "all":
            continue
        try:
            gp = float(r.get("games_played") or 0)
            xgf, xga = float(r["xGoalsFor"]), float(r["xGoalsAgainst"])
        except (TypeError, ValueError, KeyError):
            continue
        if gp <= 0:
            continue
        name = (r.get("name") or r.get("team") or "").strip().upper()
        rates[name] = {"gp": int(gp), "xgf": xgf / gp, "xga": xga / gp,
                       "sf": (float(r.get("shotsOnGoalFor") or 0) / gp), "gf": (float(r.get("goalsFor") or 0) / gp)}
        gp_t += gp
        xgf_t += xgf
        xga_t += xga
    lg = ((xgf_t + xga_t) / (2.0 * gp_t)) if gp_t > 0 else None
    return rates, lg


def moneypuck_teams(season_id, out_dir, log):
    """(rates, league xG per team-game, where it came from) or (None, None, why)."""
    year = str(season_id)[:4]
    text, src = None, ""
    try:
        text = fetch_text(MONEYPUCK_TEAMS % year)
        src = "moneypuck.com"
    except Exception as e:  # noqa: BLE001
        local = os.path.join(out_dir, "teams.csv")
        if os.path.exists(local):
            with open(local, "r", encoding="utf-8") as f:
                text = f.read()
            src = "teams.csv in the folder (the site could not be reached: %s)" % e
        else:
            return None, None, "could not fetch MoneyPuck (%s) and there is no teams.csv in the folder" % e
    try:
        rates, lg = parse_moneypuck_teams(text)
    except Exception as e:  # noqa: BLE001
        return None, None, "could not read the MoneyPuck team file (%s)" % e
    if not rates:
        return None, None, "the MoneyPuck team file had no 'all' rows for %s" % year
    return rates, lg, src


def make_nhl_slate(date_iso, out_dir, log):
    games = nhl_schedule(date_iso)
    if not games:
        log("No NHL games on the feed for %s." % date_iso)
    season_id = nhl_season_id(games, date_iso)
    summary = {}
    try:
        summary = nhl_team_summary(season_id)
    except Exception as e:  # noqa: BLE001
        log("Could not fetch the team summary report (%s); shots and special teams will be blank." % e)
    led = load_ledger(ledger_path(out_dir, season_id))
    ledger = led["games"] if led else None
    xg_rates, xg_lg, xg_src = moneypuck_teams(season_id, out_dir, log)
    if xg_rates:
        log("Expected goals: %d clubs from %s; league %.2f xG per team-game." % (len(xg_rates), xg_src, xg_lg))
    else:
        log("Expected goals: %s. The xG boxes stay blank." % xg_src)
    if led:
        log("League ledger: %d finals through %s." % (len(ledger), led.get("through")))
    else:
        log("No league ledger in %s: run 'python slate.py nhl-ledger' (Run NHL ledger.bat) and the first-period form fills." % out_dir)
    tables = nhl_ledger_tables(ledger, date_iso) if ledger else {}
    gsum = {}
    try:
        gsum = nhl_goalie_summary(season_id)
        log("Goalie report: %d goalies, %d with %d+ shots (the context card ranks the named starter among them)." % (len(gsum), sum(1 for x in gsum.values() if x["shots"] >= CTX_GOALIE_SHOTS), CTX_GOALIE_SHOTS))
    except Exception as e:  # noqa: BLE001
        log("Could not fetch the goalie report (%s); the context card has no goalie line." % e)
    lineups = nhl_lineups(date_iso, log) if games else {}
    sim = nhl_sim_setup(date_iso, out_dir, season_id, ledger, log) if games else None
    odds_by = nhl_day_odds(out_dir, date_iso)
    if sim and not odds_by:
        log("No odds-%s.json in the folder: the simulation runs its own view only; run the odds first (Run odds.bat) and the slate again for the market view." % date_iso)
    rows = []
    for g in games:
        try:
            rows.append(build_nhl_game(g, date_iso, season_id, summary, log, ledger, (xg_rates, xg_lg) if xg_rates else None, gsum, tables, lineups, sim, odds_by))
        except Exception as e:  # noqa: BLE001
            log("%s @ %s: FAILED (%s); left out of the slate" % (nhl_name(g.get("awayTeam")), nhl_name(g.get("homeTeam")), e))
        log("")
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now_utc(),
           "source": "slate.py nhl: NHL public feed", "games": rows}
    path = os.path.join(out_dir, "nhl-slate-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    log("Wrote %s with %d game%s. Open Call Sheet 3.0 -> Saving -> Load slate. Confirm each goalie before betting." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


def make_nhl_grade(date_iso, out_dir, log):
    games = nhl_schedule(date_iso)
    rows = []
    for g in games:
        try:
            r = grade_nhl_game(g, log)
            if r:
                r["gdate"] = date_iso
                c = odds_close_for(odds_log_path(out_dir), "NHL", date_iso, r["away"], r["home"], tip=g.get("startTimeUTC"), notes=r.setdefault("notes", []))
                if c:
                    r["close"] = c     # the last number the odds run saw before the game
                rows.append(r)
        except Exception as e:  # noqa: BLE001
            log("a game failed to grade: %s" % e)
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now_utc(),
           "source": "slate.py nhl-grade: NHL public feed", "games": rows}
    path = os.path.join(out_dir, "nhl-grade-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    log("Wrote %s with %d final%s. Load it into Call Sheet 3.0 the same way; graded rows are never touched." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


# ---- the odds feed: The Odds API --------------------------------------------
# https://the-odds-api.com -- a paid key, read from odds_key.txt beside this
# script (one line) or the ODDS_API_KEY environment variable. One call a
# sport for the main markets (total, moneyline, spread) across the books the
# user shops, one call a game for the period market (first five, first
# period, first half). Fills the LINE boxes the sheet never filled before
# (12 Oct 2026, at the user's request): the main total and its prices, the
# moneyline, the run or puck line, the period total and its prices; the
# OPENER as the first number this script saw for the game (odds-log.json);
# every book's price on each side for the sheet's best-price chip; and, on
# the grade run, the CLOSE as the last number it saw before the game.
#
# The rest of the subscription, wired 13 Oct 2026 ("make sure we aren't
# leaving anything on the table"): PINNACLE, the sharp book, read beside the
# carded line and never carded itself (the sheet shows the gap; it scores
# nothing until the log has measured it); ALTERNATE TOTALS, every number the
# books post with its price, so the sheet can price the under at 6.5 and the
# over at 5.5 with the Line box left alone; TEAM TOTALS, each side's own
# number, shown as the book's split; the CREDITS the run cost and what is
# left, read from the response headers; and the HISTORY mode, snapshots of
# past seasons' lines for the backtest's openers (10 credits a market a
# snapshot, paid plans only, so it asks before it pulls and keeps a floor).
ODDS_API = "https://api.the-odds-api.com/v4"
ODDS_SPORTS = {"MLB": "baseball_mlb", "NHL": "icehockey_nhl", "NBA": "basketball_nba"}
ODDS_PERIOD = {"MLB": "totals_1st_5_innings", "NHL": "totals_p1", "NBA": "totals_h1"}
ODDS_PERIOD_KEYS = {"MLB": ("f5line", "f5op", "f5up"), "NHL": ("p1line", "p1op", "p1up"), "NBA": ("h1line", "h1op", "h1up")}
ODDS_SPREAD_KEYS = {"MLB": ("rl", "rlh", "rla"), "NHL": ("pl", "plh", "pla"), "NBA": ("sp", "sph", "spa")}
ODDS_EXTRA = ["alternate_totals", "team_totals"]     # per-game markets fetched beside the period total
# THE FIRST HALF'S TEAM TOTALS (23 Nov 2026, the user: "I'd like the model to focus a little more on that and for first half team totals ...
# I want to be able to put a $100 on a 3-4 best bet for either the first half totals for both teams combined or the best team total").
# Basketball's per-game pull asks for each side's own first-half total too: one more market, so one more credit a game a run where a book
# prices it. It rides in the shop as `period_team`, each side's Over and Under at every book, beside the first-half total (`period`); the
# page's first-half list reads both. Nothing on the sheet's own numbers moves.
ODDS_EXTRA_SPORT = {"NBA": ["team_totals_h1"]}
ODDS_PERIOD_TEAM = {"NBA": "team_totals_h1"}


def odds_event_markets(sport):
    """The markets one game's extra pull asks for: the period total, the alternates, the team totals, and what the sport adds."""
    return ",".join([ODDS_PERIOD[sport]] + ODDS_EXTRA + ODDS_EXTRA_SPORT.get(sport, []))
ODDS_BOOKS = ["fanatics", "betmgm", "draftkings", "fanduel", "caesars", "espnbet", "betrivers", "bovada", "pinnacle"]
ODDS_SHARP = "pinnacle"                               # read beside the carded line, never carded
ODDS_LOG = "odds-log.json"
ODDS_HISTORY_FORMAT = "callsheet.odds-history"
ODDS_HISTORY_TIMES = ("16:00", "23:30")              # UTC: noon Eastern (the opener) and 7:30 pm Eastern (the close for the main slate)
ODDS_HISTORY_TIMES_NBA = ("22:30",)                  # UTC: one snapshot at 6:30 pm Eastern (5:30 in winter), before the 7 pm tips; the moneylines for the upset test (16 Oct 2026)
ODDS_HISTORY_MARKETS = {"NBA": "h2h"}                # the NBA pull wants the moneyline alone: KillerSports already gave the spreads and totals at the close
ODDS_HISTORY_KEEP = 3000                             # credits a history pull leaves untouched for the nightly runs
ODDS_HISTORY_COST = 10                               # credits a market a snapshot, by the API's price list
ODDS_TWO_WORD = {"Blue Jackets", "Red Wings", "Maple Leafs", "Golden Knights", "Red Sox", "White Sox", "Blue Jays", "Trail Blazers"}


def odds_key(out_dir="."):
    k = os.environ.get("ODDS_API_KEY", "").strip()
    if k:
        return k
    for folder in (out_dir, HERE):
        p = os.path.join(folder, "odds_key.txt")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                k = f.read().strip()
            if k:
                return k
    raise RuntimeError("no Odds API key: put it in odds_key.txt beside slate.py (one line) or set ODDS_API_KEY")


def odds_nick(full):
    """'Florida Panthers' -> 'Panthers'; two-word nicknames kept whole; Utah's club -> Mammoth."""
    s = str(full or "").strip()
    if s.startswith("Utah") and "Jazz" not in s:   # the hockey club; the Jazz are the Jazz
        return "Mammoth"
    words = s.split()
    if len(words) >= 2 and " ".join(words[-2:]) in ODDS_TWO_WORD:
        return " ".join(words[-2:])
    return words[-1] if words else s


def odds_started(ev, now_iso):
    """True when the event's start is at or before now (23 Oct 2026): a game in
    play carries in-play lines, and the odds and props runs leave it alone so
    the log's last pre-tip snapshot stays the close and the morning's props
    stand. The user, with the Bulls at the Bucks in the second half: "the
    Bulls game keeps showing when I run it for the other games"."""
    try:
        start = dt.datetime.strptime(str(ev.get("commence_time") or "")[:19], "%Y-%m-%dT%H:%M:%S")
        now = dt.datetime.strptime(str(now_iso)[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return False
    return start <= now


def us_game_date(iso_utc):
    """The US game date of a UTC start time: Eastern time, daylight saving by the US rule."""
    t = dt.datetime.strptime(str(iso_utc)[:19], "%Y-%m-%dT%H:%M:%S")
    y = t.year
    mar = dt.date(y, 3, 8)
    mar += dt.timedelta(days=(6 - mar.weekday()) % 7)        # the second Sunday of March
    nov = dt.date(y, 11, 1)
    nov += dt.timedelta(days=(6 - nov.weekday()) % 7)        # the first Sunday of November
    summer = dt.datetime.combine(mar, dt.time(7)) <= t < dt.datetime.combine(nov, dt.time(6))   # 2am local, in UTC
    return (t - dt.timedelta(hours=4 if summer else 5)).date().isoformat()


def us_eastern(iso_utc):
    """A UTC moment as Eastern wall time (a naive datetime), by the same rule as us_game_date, which is its date."""
    t = dt.datetime.strptime(str(iso_utc)[:19], "%Y-%m-%dT%H:%M:%S")
    y = t.year
    mar = dt.date(y, 3, 8)
    mar += dt.timedelta(days=(6 - mar.weekday()) % 7)
    nov = dt.date(y, 11, 1)
    nov += dt.timedelta(days=(6 - nov.weekday()) % 7)
    summer = dt.datetime.combine(mar, dt.time(7)) <= t < dt.datetime.combine(nov, dt.time(6))
    return t - dt.timedelta(hours=4 if summer else 5)


def fetch_odds(sport, key, books):
    q = urllib.parse.urlencode({"apiKey": key, "markets": "h2h,spreads,totals", "oddsFormat": "american",
                                "dateFormat": "iso", "bookmakers": ",".join(books)})
    return fetch_json("%s/sports/%s/odds/?%s" % (ODDS_API, ODDS_SPORTS[sport], q))


def fetch_odds_event(sport, event_id, key, books, markets=None):
    """One game's extra markets: the period total, the alternate totals and the
    team totals, and on basketball each side's first-half total (a credit a
    market the books actually price)."""
    mk = odds_event_markets(sport) if markets is None else markets
    q = urllib.parse.urlencode({"apiKey": key, "markets": mk, "oddsFormat": "american",
                                "dateFormat": "iso", "bookmakers": ",".join(books)})
    return fetch_json("%s/sports/%s/events/%s/odds?%s" % (ODDS_API, ODDS_SPORTS[sport], event_id, q))


def odds_event_pull(sport, fetch):
    """One game's extra markets, asked for in full and, where that call fails, once more without the sport's own extra market
    (23 Nov 2026). The feed fails a whole call over one market it will not serve, and the period total, the alternates and the
    team totals ride in the same call: basketball's first-half team totals must never cost a game its first-half total.
    fetch(markets) gives the feed's answer or raises. -> (the answer or None, the calls made, the first failure's text or "")"""
    full = odds_event_markets(sport); base = ",".join([ODDS_PERIOD[sport]] + ODDS_EXTRA)
    try:
        return fetch(full), 1, ""
    except Exception as e:  # noqa: BLE001
        first = str(e)
    if full == base:
        return None, 1, first
    try:
        return fetch(base), 2, first
    except Exception as e:  # noqa: BLE001
        return None, 2, "%s; and without each side's first half: %s" % (first, e)


def fetch_odds_history(sport, key, books, at_iso, markets="totals"):
    """The books' lines as they stood at a past moment: the closest snapshot at
    or before at_iso (five-minute steps). Paid plans only; ten credits a market."""
    q = urllib.parse.urlencode({"apiKey": key, "markets": markets, "oddsFormat": "american",
                                "dateFormat": "iso", "bookmakers": ",".join(books), "date": at_iso})
    return fetch_json("%s/historical/sports/%s/odds?%s" % (ODDS_API, ODDS_SPORTS[sport], q))


def odds_credits():
    """(credits the last call cost, credits left this month), from the response headers."""
    def num(k):
        try:
            return int(float(_last_headers.get(k, "")))
        except (TypeError, ValueError):
            return None
    return num("x-requests-last"), num("x-requests-remaining")


def odds_rows(ev, market):
    """Every outcome of a list-style market (alternate totals, team totals) across
    the books: [(book, name, description, price, point), ...]."""
    out = []
    for bk in (ev or {}).get("bookmakers") or []:
        for m in bk.get("markets") or []:
            if m.get("key") != market:
                continue
            for o in m.get("outcomes") or []:
                try:
                    out.append((bk.get("key"), str(o.get("name")), str(o.get("description") or ""),
                                int(round(float(o.get("price")))), float(o["point"]) if o.get("point") is not None else None))
                except (TypeError, ValueError, KeyError):
                    continue
    return out


def _imp(price):
    price = float(price)
    return 100.0 / (price + 100.0) if price > 0 else -price / (-price + 100.0)


def odds_main_line(rows, books):
    """The MAIN number of a market from every book's postings (odds_rows): the
    point most books post both sides of, ties to the most evenly priced, and
    that point's prices at the first of `books` that posts it. A guard against
    a book listing an alternate as its line: on 13 Oct 2026 BetMGM's
    first-period total came through as 2.5 at +240/-325 while five books had
    1.5, the carded book had no period line, and the sheet's first period was
    the alternate on all sixteen games. Returns (point, over, under, book)."""
    by = {}
    for b, name, _desc, price, point in rows:
        if point is None or name not in ("Over", "Under"):
            continue
        by.setdefault(point, {}).setdefault(b, {})[name] = price
    cands = []
    for point, bb in by.items():
        full = {b: v for b, v in bb.items() if "Over" in v and "Under" in v}
        if full:
            even = min(abs(_imp(v["Over"]) - _imp(v["Under"])) for v in full.values())
            cands.append((-len(full), even, point, full))
    if not cands:
        return None
    cands.sort(key=lambda c: (c[0], c[1], c[2]))
    _n, _even, point, full = cands[0]
    for b in books:
        if b in full:
            return (point, full[b]["Over"], full[b]["Under"], b)
    b = sorted(full)[0]
    return (point, full[b]["Over"], full[b]["Under"], b)


def odds_markets(ev):
    """{book: {market key: {outcome name: (price, point)}}} for one event document."""
    out = {}
    for bk in (ev or {}).get("bookmakers") or []:
        mk = {}
        for m in bk.get("markets") or []:
            oc = {}
            for o in m.get("outcomes") or []:
                try:
                    oc[str(o.get("name"))] = (int(round(float(o.get("price")))),
                                              float(o["point"]) if o.get("point") is not None else None)
                except (TypeError, ValueError):
                    continue
            mk[m.get("key")] = oc
        out[bk.get("key")] = mk
    return out


def odds_game(ev, sport, books, extra=None):
    """One event -> the sheet's line boxes from the first of the user's books that
    prices it (the sharp book never carded), the sharp book's numbers beside it,
    and every book's price on each side (the shop) as JSON: the main total, the
    moneyline, the spread, the period total, the alternate totals, the team totals."""
    full_home, full_away = ev.get("home_team"), ev.get("away_team")
    g = {"sport": sport, "gdate": us_game_date(ev.get("commence_time") or "1970-01-01T00:00:00Z"),
         "away": odds_nick(full_away), "home": odds_nick(full_home), "eventId": ev.get("id"),
         "first_utc": ev.get("commence_time"), "book": "", "inputs": {}, "notes": []}
    seen = odds_markets(ev)
    retail = [b for b in books if b != ODDS_SHARP] or list(books)
    book = (next((b for b in retail if b in seen and "totals" in seen[b]), None) or next((b for b in retail if b in seen), None)
            or next((b for b in books if b in seen), None))
    if not book:
        g["notes"].append("No book in the list has priced this game yet.")
        return g
    g["book"] = book
    i, mk = g["inputs"], seen[book]
    t = mk.get("totals") or {}
    if "Over" in t and "Under" in t and t["Over"][1] is not None:
        i["line"] = fmt(t["Over"][1], 1)
        i["op"], i["up"] = str(t["Over"][0]), str(t["Under"][0])
    h2h = mk.get("h2h") or {}
    if full_home in h2h and full_away in h2h:
        i["hml"], i["aml"] = str(h2h[full_home][0]), str(h2h[full_away][0])
    sp = mk.get("spreads") or {}
    if full_home in sp and full_away in sp and sp[full_home][1] is not None:
        k0, k1, k2 = ODDS_SPREAD_KEYS[sport]
        i[k0], i[k1], i[k2] = fmt(sp[full_home][1], 1), str(sp[full_home][0]), str(sp[full_away][0])
    # the sharp book, beside the carded line: shown on the sheet, scored nowhere
    sh = seen.get(ODDS_SHARP) if ODDS_SHARP != book else None
    if sh:
        st, s2 = sh.get("totals") or {}, sh.get("h2h") or {}
        sharp = {"book": ODDS_SHARP}
        if "Over" in st and "Under" in st and st["Over"][1] is not None:
            sharp.update({"line": st["Over"][1], "op": st["Over"][0], "up": st["Under"][0]})
        if full_home in s2 and full_away in s2:
            sharp.update({"hml": s2[full_home][0], "aml": s2[full_away][0]})
        if len(sharp) > 1:
            i["sharp"] = json.dumps(sharp, separators=(",", ":"))
            if sharp.get("line") is not None and i.get("line") and abs(sharp["line"] - float(i["line"])) > 1e-9:
                g["notes"].append("Pinnacle has the total at %s (%s/%s) against the carded %s: the sharp line sits %s. Shown, not scored." % (
                    fmt(sharp["line"], 1), sharp["op"], sharp["up"], i["line"], "higher" if sharp["line"] > float(i["line"]) else "lower"))
    # the period total: the number most books post, at the carded book when it posts it,
    # else the first retail book that does (13 Oct 2026: never one book's alternate again)
    pkey = ODDS_PERIOD[sport]
    prow = odds_rows(extra, pkey)
    pm = odds_main_line(prow, [book] + retail)
    if pm:
        k0, k1, k2 = ODDS_PERIOD_KEYS[sport]
        i[k0], i[k1], i[k2] = fmt(pm[0], 1), str(pm[1]), str(pm[2])
        if pm[3] != book:
            g["notes"].append("The period line is %s's, the number most books post (%s at %s/%s); the carded book posts no period line." % (pm[3], fmt(pm[0], 1), pm[1], pm[2]))
    shop = {}
    for b, mks in seen.items():
        tt = mks.get("totals") or {}
        for side in ("Over", "Under"):
            if side in tt and tt[side][1] is not None:
                shop.setdefault("total", {}).setdefault(side.upper(), []).append([b, tt[side][0], tt[side][1]])
        hh = mks.get("h2h") or {}
        for side, nm in (("HOME", full_home), ("AWAY", full_away)):
            if nm in hh:
                shop.setdefault("ml", {}).setdefault(side, []).append([b, hh[nm][0], None])
        ss = mks.get("spreads") or {}
        for side, nm in (("HOME", full_home), ("AWAY", full_away)):
            if nm in ss and ss[nm][1] is not None:
                shop.setdefault("spread", {}).setdefault(side, []).append([b, ss[nm][0], ss[nm][1]])
    for b, name, _desc, price, point in prow:    # every book's period postings, every number, for the shop
        if name in ("Over", "Under") and point is not None:
            shop.setdefault("period", {}).setdefault(name.upper(), []).append([b, price, point])
    # every number the books post on the total, with its price, and each side's own total
    for b, name, _desc, price, point in odds_rows(extra, "alternate_totals"):
        if name in ("Over", "Under") and point is not None:
            shop.setdefault("alt", {}).setdefault(name.upper(), []).append([b, price, point])
    for b, name, desc, price, point in odds_rows(extra, "team_totals"):
        side = "HOME" if desc == full_home else "AWAY" if desc == full_away else None
        if side and name in ("Over", "Under") and point is not None:
            shop.setdefault("team", {}).setdefault(side, {}).setdefault(name.upper(), []).append([b, price, point])
    for b, name, desc, price, point in odds_rows(extra, ODDS_PERIOD_TEAM.get(sport) or ""):   # each side's own first half (23 Nov 2026)
        side = "HOME" if desc == full_home else "AWAY" if desc == full_away else None
        if side and name in ("Over", "Under") and point is not None:
            shop.setdefault("period_team", {}).setdefault(side, {}).setdefault(name.upper(), []).append([b, price, point])
    if shop:
        shop["book"] = book     # the carded book, so the sheet's split reads the same book
        i["odds"] = json.dumps(shop, separators=(",", ":"))
    return g


def odds_log_path(out_dir):
    return os.path.join(out_dir, ODDS_LOG)


def odds_log_key(sport, date_iso, away, home):
    return "%s|%s|%s @ %s" % (sport, date_iso, away, home)


def odds_log_update(path, g, now):
    """The first numbers this script saw for a game are kept as the OPENER; the
    latest are kept as the CLOSE candidate. Returns the game's entry."""
    try:
        with open(path, encoding="utf-8") as f:
            log = json.load(f)
    except (OSError, ValueError):
        log = {}
    k = odds_log_key(g["sport"], g["gdate"], g["away"], g["home"])
    # the side lines ride in the log from 22 Oct 2026 (sp, pl, rl with their prices), so the basketball form card can read the spread against the close
    snap = {k2: g["inputs"].get(k2) for k2 in ("line", "op", "up", "hml", "aml", "p1line", "f5line", "h1line", "sp", "sph", "spa", "pl", "plh", "pla", "rl", "rlh", "rla") if g["inputs"].get(k2)}
    snap["at"], snap["book"] = now, g["book"]
    if g.get("first_utc"):
        snap["tip"] = g["first_utc"]     # so the grade can tell a pre-tip snapshot from an in-play one (24 Oct 2026)
    if g["inputs"].get("sharp"):
        try:
            sh = json.loads(g["inputs"]["sharp"])
            if sh.get("line") is not None:
                snap["sharp"] = {"line": fmt(sh["line"], 1), "op": str(sh.get("op")), "up": str(sh.get("up"))}   # the sharp book's close rides in the log for the measure
        except (ValueError, TypeError):
            pass
    e = log.get(k) or {}
    if snap.get("line"):
        if not e.get("first"):
            e["first"] = snap
        e["last"] = snap
    log[k] = e
    with open(path, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1)
    return e


def odds_close_pick(e, tip=None):
    """(close, note) from a game's odds-log entry. The last snapshot is the
    close, unless it was taken at or after tip: that is an in-play line (a run
    from before 23 Oct 2026 could still take one; the Bulls at the Bucks graded
    with a 257.5 close against a 257 final), so the opener stands in when it
    came before tip, and nothing does otherwise. The tip rides in the snapshot
    from 24 Oct 2026; the grade passes the schedule's for older entries."""
    last, first = e.get("last") or {}, e.get("first") or {}
    tip = str(last.get("tip") or tip or "")[:16]
    note = None
    if tip and last.get("at") and str(last["at"])[:16] >= tip:
        if first.get("line") and str(first.get("at") or "")[:16] < tip:
            note = ("The odds run's last snapshot (%s at %s UTC) came after tip, an in-play line; the opener %s at %s UTC stands as the close."
                    % (last.get("line"), str(last["at"])[11:16], first["line"], str(first["at"])[11:16]))
            last = first
        else:
            return None, ("The odds run's only snapshot (%s at %s UTC) came after tip, an in-play line; no close. Type it by hand if you know it."
                          % (last.get("line"), str(last["at"])[11:16]))
    if not last.get("line"):
        return None, None
    c = {"ctot": last["line"]}
    per = last.get("p1line") or last.get("f5line") or last.get("h1line")
    if per:
        c["cf5"] = per
    return c, note


def odds_close_for(path, sport, date_iso, away, home, tip=None, notes=None):
    """The close the grade run attaches: the last total (and period total) this
    script saw before tip. A note about a snapshot taken in play goes on
    `notes` when a list is passed."""
    try:
        with open(path, encoding="utf-8") as f:
            log = json.load(f)
    except (OSError, ValueError):
        return None
    c, note = odds_close_pick(log.get(odds_log_key(sport, date_iso, away, home)) or {}, tip)
    if note and notes is not None:
        notes.append(note)
    return c


def odds_books_list(books):
    return [b.strip().lower() for b in (books or ",".join(ODDS_BOOKS)).split(",") if b.strip()]


def make_odds(date_iso, out_dir, log, books=None, sports=("MLB", "NHL", "NBA")):
    key = odds_key(out_dir)
    books = odds_books_list(books)
    rows, now, spent, left = [], now_utc(), 0, None
    for sport in sports:
        try:
            evs = fetch_odds(sport, key, books)
        except Exception as e:  # noqa: BLE001
            log("%s: the odds feed failed (%s)" % (sport, e))
            continue
        used, left = odds_credits()
        spent += used or 0
        todays = [ev for ev in evs if us_game_date(ev.get("commence_time") or "1970-01-01T00:00:00Z") == date_iso]
        log("%s: %d game%s on the feed for %s (%d listed in all)" % (sport, len(todays), "" if len(todays) == 1 else "s", date_iso, len(evs)))
        for ev in todays:
            if odds_started(ev, now):
                log("  %s @ %s: started %s UTC, skipped; its lines are in play now, so the log keeps the last run before tip as the close" % (
                    odds_nick(ev.get("away_team")), odds_nick(ev.get("home_team")), str(ev.get("commence_time") or "")[11:16]))
                continue
            extra, calls, why = odds_event_pull(sport, lambda mk, ev=ev: fetch_odds_event(sport, ev.get("id"), key, books, markets=mk))
            if extra is not None:
                used, left = odds_credits()
                spent += used or 0
                if calls > 1:   # the call with each side's first-half total in it failed and the one without it did not
                    log("  %s @ %s: the feed would not serve the call with each side's first-half total in it (%s); asked again without it, so this game has its first-half total and no club's own half" % (
                        odds_nick(ev.get("away_team")), odds_nick(ev.get("home_team")), why))
            else:
                log("  %s @ %s: no period, alternate or team totals on the feed (%s)" % (odds_nick(ev.get("away_team")), odds_nick(ev.get("home_team")), why))
            g = odds_game(ev, sport, books, extra)
            e = odds_log_update(odds_log_path(out_dir), g, now)
            opener = (e.get("first") or {}).get("line")
            if opener and not g["inputs"].get("opened"):
                g["inputs"]["opened"] = opener
            i = g["inputs"]
            k0, k1, k2 = ODDS_PERIOD_KEYS[sport]
            s0, s1, s2 = ODDS_SPREAD_KEYS[sport]
            shop = json.loads(i["odds"]) if i.get("odds") else {}
            nalt = len(set(x[2] for x in (shop.get("alt") or {}).get("OVER", [])))
            sharp = json.loads(i["sharp"]) if i.get("sharp") else {}
            log("  %s @ %s  [%s]  total %s (%s/%s) opened %s · ML %s/%s · %s %s (%s/%s) · period %s (%s/%s) · sharp %s · %d alternate number%s%s" % (
                g["away"], g["home"], g["book"] or "no book", i.get("line", "-"), i.get("op", "-"), i.get("up", "-"), i.get("opened", "-"),
                i.get("aml", "-"), i.get("hml", "-"), s0, i.get(s0, "-"), i.get(s1, "-"), i.get(s2, "-"), i.get(k0, "-"), i.get(k1, "-"), i.get(k2, "-"),
                ("%s (%s/%s)" % (fmt(sharp["line"], 1), sharp.get("op"), sharp.get("up"))) if sharp.get("line") is not None else "-",
                nalt, "" if nalt == 1 else "s", " · team totals" if shop.get("team") else ""))
            rows.append(g)
    try:   # the bets against the money (19 Nov 2026): DraftKings' own open page, no key and no credit; kept to be measured, shown on the basketball card, and never able to stop this run
        make_splits(date_iso, out_dir, log, tuple(sorted(set(g["sport"] for g in rows))))
        splits_onto_rows(rows, splits_log_path(out_dir))
    except Exception as e:  # noqa: BLE001
        log("Betting splits: not read this run (%s). Nothing else is affected." % e)
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now,
           "source": "slate.py odds: The Odds API (%s)" % ", ".join(books), "games": rows}
    path = os.path.join(out_dir, "odds-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    log("Credits: this run used %s; %s left this month." % (spent, left if left is not None else "unknown"))
    log("Wrote %s with %d game%s. Load it into the sheet with the slate: blank line boxes fill, anything typed stays, and the best price on each side shows on the rail." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


# ---- the betting splits: the share of the bets against the share of the money ----
# 19 Nov 2026, the user with a screenshot of a video ("reverse line movement,
# sharp money vs public money": the Lakers with 85% of the bets and 35% of the
# money, the Trail Blazers with 15% and 65%): "Sharp betting from pros and
# where the money is going type stuff." DraftKings prints both shares for
# every game's moneyline, spread and total on an open page of its own (no
# key, no credit; its robots file allows the read). The page shows today
# only and nothing held could test the idea, so each odds run keeps what the
# page showed, keyed as the odds log keys a game, for the measure to come:
# does the side with more of the money than of the bets beat the close, and
# does it win. Logged and printed, never scored. NBA.md has the day's tests.
SPLITS_URL = "https://dknetwork.draftkings.com/draftkings-sportsbook-betting-splits/"
SPLITS_LEAGUE = {"NBA": 42648, "NHL": 42133, "MLB": 84240}
SPLITS_LOG = "splits-log.json"
SPLITS_FORMAT = "callsheet.splits-log"
SPLITS_GAP = 20          # money less bets, in points of share, that the run's printout names (a mark for the eye, not a call)
SPLITS_PAGES = 4         # the page lists ten games a page; a full night is two
SPLITS = {"on": True}    # the self-test turns it off: no check may call a site


def splits_num(s):
    """'\u2212690' -> -690.0, '+411' -> 411.0, '87%' -> 87.0; None for anything else."""
    s = str(s or "").replace("\u2212", "-").replace("\u2013", "-").replace("+", "").replace("%", "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def splits_parse(page):
    """DraftKings' betting-splits page as {updated, pages, games: [{away, home, when, event, markets}]}.
    markets: Moneyline, Spread (hockey's puck line, baseball's run line) and Total, each two rows of {sel, odds, handle, bets}
    (shares in whole per cent).
    A market that does not read as two sides whose shares each add to about a hundred is left out, so a change
    in the page's markup yields fewer games here and never a wrong number."""
    def txt(s):
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
    upd = re.search(r"Updated\s+([0-9: ]+[AP]M\s*ET)", page)
    games = []
    for card in re.split(r'<div class="tb-se\s', page)[1:]:
        tm = re.search(r'class="tb-se-title[^"]*"[^>]*>\s*<h5[^>]*>(.*?)</h5>', card, re.S)    # the heading has a class of its own on a card with club badges only (basketball has them, hockey not)
        title = txt(tm.group(1)) if tm else ""
        if " @ " not in title:
            continue
        away, home = [x.strip() for x in title.split(" @ ", 1)]
        wm = re.search(r"</h5>\s*<span[^>]*>(.*?)</span>", card, re.S)
        ev = re.search(r"sportsbook\.draftkings\.com/event/(\d+)", card)
        g = {"away": away, "home": home, "when": txt(wm.group(1)) if wm else "", "event": ev.group(1) if ev else "", "markets": {}}
        wrap = card.split('class="tb-market-wrap', 1)
        if len(wrap) < 2:
            continue
        parts = re.split(r'<div class="[^"]*text-brand-orange[^"]*">\s*([^<]{1,40}?)\s*</div>', wrap[1])     # every label cuts, so a market not kept cannot run into its neighbour
        for k in range(1, len(parts) - 1, 2):
            name = {"moneyline": "Moneyline", "spread": "Spread", "puck line": "Spread", "run line": "Spread", "total": "Total"}.get(parts[k].strip().lower())
            if not name or name in g["markets"]:
                continue
            rows = []
            for row in re.split(r'<div class="tb-sodd\s', parts[k + 1])[1:]:
                sm = re.search(r'class="tb-slipline[^"]*">(.*?)</div>', row, re.S)
                om = re.search(r'class="tb-odd-s[^"]*"[^>]*>(.*?)</a>', row, re.S)
                pc = re.findall(r">\s*(\d{1,3})\s*%\s*<", row)
                if not sm or len(pc) != 2:
                    continue
                rows.append({"sel": txt(sm.group(1)), "odds": splits_num(txt(om.group(1))) if om else None, "handle": int(pc[0]), "bets": int(pc[1])})
            if len(rows) == 2 and all(abs(rows[0][f] + rows[1][f] - 100) <= 2 for f in ("handle", "bets")):
                g["markets"][name] = rows
        if g["markets"]:
            games.append(g)
    pages = sorted(set(int(n) for n in re.findall(r"tb_page=(\d+)", page)))
    return {"updated": upd.group(1).strip() if upd else "", "pages": pages, "games": games}


def splits_when(when, today_iso):
    """'Thu 11/19 \u00b7 8:10 PM ET' -> ('2026-11-19', '20:10'): Eastern, the year today's (the next where December has turned to January)."""
    d = re.search(r"(\d{1,2})/(\d{1,2})", when or "")
    c = re.search(r"(\d{1,2}):(\d{2})\s*([AP]M)", when or "")
    if not d:
        return None, None
    today = dt.date.fromisoformat(today_iso)
    mo, da = int(d.group(1)), int(d.group(2))
    y = today.year + (1 if (mo == 1 and today.month == 12) else -1 if (mo == 12 and today.month == 1) else 0)
    try:
        date = dt.date(y, mo, da).isoformat()
    except ValueError:
        return None, None
    if not c:
        return date, None
    h = int(c.group(1)) % 12 + (12 if c.group(3) == "PM" else 0)
    return date, "%02d:%s" % (h, c.group(2))


def splits_game(g, today_iso):
    """A parsed game as the log keeps it: (date, away nickname, home nickname, tip, markets), the markets as
    ml {a, h: [odds, money, bets]}, sp {a, h: [number, odds, money, bets]} and tot {o, u: [number, odds, money, bets]}.
    None where the date or a club cannot be read; a market whose two sides cannot be told apart is left out."""
    date, tip = splits_when(g.get("when"), today_iso)
    away, home = odds_nick(g.get("away")), odds_nick(g.get("home"))
    if not date or not away or not home or away == home:
        return None
    def side(sel):
        s = re.sub(r"\s*[-+\u2212]?\d+(?:\.\d+)?\s*$", "", sel).strip()      # 'POR Trail Blazers -11.5' -> the club
        n = odds_nick(s)
        return "a" if n == away else "h" if n == home else None
    def number(sel):
        m = re.search(r"([-+\u2212]?\d+(?:\.\d+)?)\s*$", sel)
        return splits_num(m.group(1)) if m else None
    out = {}
    mk = g.get("markets") or {}
    ml = {side(r["sel"]): [r["odds"], r["handle"], r["bets"]] for r in mk.get("Moneyline", [])}
    if set(ml) == {"a", "h"}:
        out["ml"] = ml
    sp = {side(r["sel"]): [number(r["sel"]), r["odds"], r["handle"], r["bets"]] for r in mk.get("Spread", [])}
    if set(sp) == {"a", "h"} and sp["a"][0] is not None and sp["h"][0] is not None:
        out["sp"] = sp
    tot = {("o" if r["sel"].lower().startswith("over") else "u" if r["sel"].lower().startswith("under") else None): [number(r["sel"]), r["odds"], r["handle"], r["bets"]] for r in mk.get("Total", [])}
    if set(tot) == {"o", "u"} and tot["o"][0] is not None:
        out["tot"] = tot
    return (date, away, home, tip, out) if out else None


def splits_log_path(out_dir):
    return os.path.join(out_dir, SPLITS_LOG)


def splits_log_update(path, sport, games, now, updated, today_iso):
    """Add this run's reading to the log: one snapshot a game, skipped where the shares and numbers are those of the
    game's last snapshot. A snapshot says whether it was taken before the tip (pre). Returns the games kept, as
    (key, entry, added)."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        if not isinstance(doc, dict) or not isinstance(doc.get("games"), dict):
            raise ValueError("not a splits log")
    except (OSError, ValueError):
        if os.path.exists(path):      # a log that does not read is set aside, never written over: the page shows today only, so what was kept cannot be had again
            os.replace(path, "%s.unreadable-%s.json" % (path[:-5], re.sub(r"\D", "", now)[:14]))
        doc = {"format": SPLITS_FORMAT, "version": 1, "source": "DraftKings Sportsbook betting splits (dknetwork.draftkings.com): the share of the money (handle) and of the bets", "games": {}}
    et = us_eastern(now)
    out = []
    for g in games:
        r = splits_game(g, today_iso)
        if not r:
            continue
        date, away, home, tip, mk = r
        k = odds_log_key(sport, date, away, home)
        e = doc["games"].get(k) or {"snaps": []}
        if tip:
            e["tip"] = "%s %s" % (date, tip)
        if g.get("event"):
            e["event"] = g["event"]
        snap = dict(mk)
        last = {x: v for x, v in (e["snaps"][-1] if e["snaps"] else {}).items() if x in ("ml", "sp", "tot")}
        added = snap != last
        if added:
            snap["at"], snap["updated"] = now, updated
            if tip:
                snap["pre"] = et < dt.datetime.strptime("%s %s" % (date, tip), "%Y-%m-%d %H:%M")
            e["snaps"].append(snap)
        doc["games"][k] = e
        out.append((k, e, added))
    if out:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, separators=(",", ":"))
        os.replace(tmp, path)         # whole or not at all
    return out


def splits_onto_rows(rows, path):
    """Each basketball row of an odds run takes its game's newest count from the splits log, as the hidden box nbasplits:
    {at, upd, n, ml, sp, tot} (pre: false where it was taken after the tip). The page says where the money sits on the
    game's card and never scores it. Returns how many rows took one; a log that is missing or does not read gives none."""
    try:
        with open(path, encoding="utf-8") as f:
            games = json.load(f).get("games") or {}
    except (OSError, ValueError, AttributeError):
        return 0
    n = 0
    for g in rows:
        if g.get("sport") != "NBA":
            continue
        snaps = (games.get(odds_log_key(g["sport"], g.get("gdate"), g.get("away"), g.get("home"))) or {}).get("snaps") or []
        if not snaps:
            continue
        s = snaps[-1]
        out = {"at": s.get("at"), "upd": s.get("updated") or "", "n": len(snaps)}
        if s.get("pre") is False:
            out["pre"] = False
        out.update({k: s[k] for k in ("ml", "sp", "tot") if s.get(k)})
        g["inputs"]["nbasplits"] = json.dumps(out, separators=(",", ":"))
        n += 1
    return n


def splits_sheet_path(out_dir, date_iso):
    return os.path.join(out_dir, "splits-%s.json" % date_iso)


def splits_sheet(log_path, date_iso, now):
    """The day's basketball counts as a document the sheet's Load slate takes: a game a row, the count its only box
    (nbasplits). Loaded, it puts the newest count on the day's games and touches no line, price or other box: a row
    already carded takes it as it takes a newer starting five, and a game still in the slate list keeps every box it
    had. None where the log has no basketball game of the day."""
    try:
        with open(log_path, encoding="utf-8") as f:
            games = json.load(f).get("games") or {}
    except (OSError, ValueError, AttributeError):
        return None
    rows = []
    for k in games:
        sport, date, clubs = (k.split("|") + ["", ""])[:3]
        if sport != "NBA" or date != date_iso or " @ " not in clubs:
            continue
        away, home = clubs.split(" @ ", 1)
        rows.append({"sport": "NBA", "gdate": date, "away": away, "home": home, "notes": [], "inputs": {}})
    splits_onto_rows(rows, log_path)
    rows = [r for r in rows if r["inputs"].get("nbasplits")]
    if not rows:
        return None
    return {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now,
            "source": "slate.py splits: DraftKings Sportsbook betting splits (the share of the bets and of the money; no line, no price)", "games": rows}


def splits_line(e, away, home):
    """One game's last snapshot in words: the side of each market with more of the money than of the bets, where the two are SPLITS_GAP apart."""
    s = (e.get("snaps") or [{}])[-1]
    bits = []
    for key, name, sides in (("sp", "spread", (("a", away), ("h", home))), ("tot", "total", (("o", "Over"), ("u", "Under"))), ("ml", "moneyline", (("a", away), ("h", home)))):
        m = s.get(key)
        if not m:
            continue
        for sd, lab in sides:
            v = m[sd]
            money, bets = v[-2], v[-1]
            if money - bets >= SPLITS_GAP:
                num = "" if key == "ml" else (" %s" % fmt(v[0], 1)) if key == "tot" else (" %+g" % v[0])
                bits.append("%s: %s%s has %d%% of the money on %d%% of the bets (+%d)" % (name, lab, num, money, bets, money - bets))
    return bits


def make_splits(date_iso, out_dir, log, sports=("NBA",), page_of=None, sheet=False):
    """Read DraftKings' betting-splits page for each sport and add what it shows to splits-log.json. Free: an open
    page, no key, no credit. page_of(sport, page) -> the page's text, for the self-test. sheet: also write the day's
    basketball counts as splits-DATE.json for the sheet's Load slate (the splits command alone; the odds run's own
    file carries them)."""
    if not SPLITS["on"] and page_of is None:
        return None
    def read(sport, n):
        q = {"tb_eg": SPLITS_LEAGUE[sport], "tb_edate": "today", "tb_emt": 0}
        if n > 1:
            q["tb_page"] = n
        return fetch_text(SPLITS_URL + "?" + urllib.parse.urlencode(q))
    page_of = page_of or read
    now, path, total = now_utc(), splits_log_path(out_dir), 0
    for sport in sports:
        if sport not in SPLITS_LEAGUE:
            continue
        doc = splits_parse(page_of(sport, 1))
        games = list(doc["games"])
        for n in [p for p in doc["pages"] if p > 1][:SPLITS_PAGES - 1]:
            games += splits_parse(page_of(sport, n))["games"]
        kept = splits_log_update(path, sport, games, now, doc["updated"], date_iso)
        todays = [(k, e, added) for k, e, added in kept if k.split("|")[1] == date_iso]
        if not todays:
            log("Betting splits, %s: no game of %s on DraftKings' page%s." % (sport, date_iso, "" if games else " (it listed none, or its layout has changed)"))
            continue
        total += len(todays)
        log("Betting splits, %s: %d game%s from DraftKings' own page (updated %s; free, no credit). The share of the money against the share of the bets, %d or more apart:" % (
            sport, len(todays), "" if len(todays) == 1 else "s", doc["updated"] or "time not shown", SPLITS_GAP))
        for k, e, added in todays:
            away, home = k.split("|")[2].split(" @ ")
            bits = splits_line(e, away, home)
            log("  %s @ %s  ·  %s%s" % (away, home, "  ·  ".join(bits) if bits else "nothing %d apart" % SPLITS_GAP, "" if added else "  (unchanged since the last run)"))
    if total:
        log("Kept in %s to be measured against the close and the finals. Logged, not scored: nothing on the sheet moves on these." % path)
    if sheet:
        doc = splits_sheet(path, date_iso, now)
        if doc:
            sp = splits_sheet_path(out_dir, date_iso)
            with open(sp, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=1)
            log("Wrote %s with the count on %d basketball game%s. In The Super Model: Saving, Load slate, pick it. It puts the newest count on tonight's games (the gold chip in tonight's signals, \"Where the money is\" in the decision) and changes no line or price; run it again any time, it costs nothing." % (
                sp, len(doc["games"]), "" if len(doc["games"]) == 1 else "s"))
            return sp
        log("No basketball game of %s has a count yet, so no file for the sheet was written." % date_iso)
    return path


# ---- the history mode: past seasons' lines for the backtest ------------------
# One call a snapshot returns every game then on the board, so a season of
# ~185 game dates at two snapshots is ~370 calls: 3,700 credits for the total
# alone. The backtest (tools_backtest_nhl_odds.py) takes the first snapshot
# before a game's start as its OPENER and the last as its CLOSE, for the
# retail book and the sharp one, and measures the move and the gap against
# the finals in the season ledger.

def odds_history_path(out_dir, sport, season):
    return os.path.join(out_dir, "odds-history-%s-%s.json" % (sport, season))


def odds_history_at(date_iso, hhmm):
    """'2025-10-08' + '16:00' -> that day's 16:00Z; '+02:30' -> 02:30Z the NEXT day (a late start)."""
    d = dt.date.fromisoformat(date_iso)
    if hhmm.startswith("+"):
        d += dt.timedelta(days=1)
        hhmm = hhmm[1:]
    return "%sT%s:00Z" % (d.isoformat(), hhmm)


def odds_history_dates(sport, season, out_dir, start=None, end=None):
    """The game dates to pull: a date range when given; else the season ledger's
    own dates (NHL, no off days wasted); else the season's calendar."""
    if not (start and end):
        led = None
        if sport == "NHL":
            led = load_ledger(ledger_path(out_dir, str(season)))
        elif sport == "NBA":
            led = load_nba_ledger(nba_ledger_path(out_dir, nba_norm_season(str(season))))   # the game days only: no off day, no All-Star weekend
        dates = sorted(set(g.get("date") for g in ((led or {}).get("games") or []) if g.get("date")))
        if dates:
            return dates
        y0 = int(str(season)[:4])
        y1 = int(str(season)[4:8]) if len(str(season)) >= 8 else y0 + 1
        start, end = {"NHL": ("%d-10-01" % y0, "%d-04-20" % y1), "MLB": ("%d-03-25" % y0, "%d-10-01" % y0)}.get(sport, ("%d-10-20" % y0, "%d-04-15" % y1))
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    return [(a + dt.timedelta(days=n)).isoformat() for n in range((b - a).days + 1)]


# ---- the period lines' history (25 Oct 2026): the first half, the quarters and the team totals at the close ----
# The historical event endpoint prices one game's extra markets as they stood at a moment: ten credits a market a game (a
# region counts once; Pinnacle sits in another region and would double it, so the US books alone by default). A season of
# four markets is about 49,000 credits, which the 100,000-credit plan carries; the run prints the cost and asks first.
ODDS_PERIODS_FORMAT = "callsheet.odds-periods"
ODDS_PERIODS_MARKETS = "totals_h1,totals_q1,totals_q3,team_totals"
ODDS_PERIODS_MARKETS_NHL = "totals_p1,team_totals"   # hockey (29 Oct 2026): the first-period total for the hockey simulation to come, the team totals beside it


def nhl_season8(season):
    """'2025-26', '2025' or '20252026' -> '20252026', the hockey ledger's own form."""
    s = str(season).strip()
    if re.fullmatch(r"\d{8}", s):
        return s
    if re.fullmatch(r"\d{4}-\d{2}", s) or re.fullmatch(r"\d{4}", s):
        return "%s%d" % (s[:4], int(s[:4]) + 1)
    raise ValueError("a hockey season looks like 20252026 or 2025-26")
ODDS_PERIODS_BOOKS = ["fanatics", "betmgm", "draftkings", "fanduel", "caesars", "espnbet", "betrivers"]
ODDS_PERIODS_MINUTES = 15          # the snapshot this many minutes before tip: the close
ODDS_PERIODS_EVENTS_AT = "18:00"   # UTC, the hour the day's events are listed at (2 pm Eastern: every game of the night is up)
ODDS_PERIODS_FLUSH = 20


def odds_periods_path(out_dir, sport, season):
    return os.path.join(out_dir, "odds-periods-%s-%s.json" % (sport, season))


def fetch_odds_history_events(sport, key, at_iso):
    """The events listed at a past moment (a credit): id, commence_time, the clubs."""
    q = urllib.parse.urlencode({"apiKey": key, "dateFormat": "iso", "date": at_iso})
    return fetch_json("%s/historical/sports/%s/events?%s" % (ODDS_API, ODDS_SPORTS[sport], q), cache=False)


def fetch_odds_history_event(sport, key, books, event_id, at_iso, markets):
    """One past game's extra markets as they stood at at_iso (ten credits a market)."""
    q = urllib.parse.urlencode({"apiKey": key, "markets": markets, "oddsFormat": "american", "dateFormat": "iso",
                                "bookmakers": ",".join(books), "date": at_iso})
    return fetch_json("%s/historical/sports/%s/events/%s/odds?%s" % (ODDS_API, ODDS_SPORTS[sport], event_id, q), cache=False)


def odds_periods_main(points):
    """The MAIN line of one book's postings on one market (or one club's team total). `points` is {point: [over, under]} in
    the order the book listed them. The point with both prices whose two chances sit nearest each other, the first listed
    on a tie, with ITS OWN prices; a book with no two-sided point keeps its first priced point as it stands.
    [line, over, under], or None when nothing is priced.

    11 Nov 2026. The parse kept the FIRST team-total point a book listed with the LAST over and under prices (and, for a
    period total, the last point). A book that lists one point came through right. BetRivers lists four or five team-total
    points a side and ESPN BET three, so their lines in the season files are an alternate's number beside another point's
    prices, and the backtest of 26 Oct 2026 read BetRivers on 673 of 674 games of 2025-26. Graded at those prices the
    "gap" between that number and the one the game's total and spread imply won 61% at home over two seasons; on this
    season's rows, which keep every point, the same kept point wins 59% and is worth +23.0 units at the kept prices and
    +0.9 at its own. That is where the team-total gap rule and the simulation's 1.5 on the home team total came from."""
    both = [(abs(_imp(v[0]) - _imp(v[1])), i, pt, v) for i, (pt, v) in enumerate(points.items()) if v[0] is not None and v[1] is not None]
    if both:
        _d, _i, pt, v = min(both)
        return [pt, v[0], v[1]]
    for pt, v in points.items():
        if v[0] is not None or v[1] is not None:
            return [pt, v[0], v[1]]
    return None


def odds_periods_parse(ev):
    """{market: {book: [line, over, under]}} for the period totals, and for the
    team totals {book: {"home": [line, over, under], "away": [...]}}. One line a
    book: its main one (odds_periods_main), never an alternate."""
    out = {}
    full_home, full_away = ev.get("home_team"), ev.get("away_team")

    def price_into(points, o):
        row = points.setdefault(float(o["point"]), [None, None])
        try:
            row[0 if o.get("name") == "Over" else 1] = int(round(float(o.get("price"))))
        except (TypeError, ValueError):
            pass

    for bk in (ev or {}).get("bookmakers") or []:
        b = bk.get("key")
        for m in bk.get("markets") or []:
            mk = m.get("key")
            if mk == "team_totals":
                sides = {}
                for o in m.get("outcomes") or []:
                    side = "home" if o.get("description") == full_home else ("away" if o.get("description") == full_away else None)
                    if not side or o.get("point") is None:
                        continue
                    price_into(sides.setdefault(side, {}), o)
                kept = {}
                for side, points in sides.items():
                    row = odds_periods_main(points)
                    if row:
                        kept[side] = row
                if kept:
                    out.setdefault(mk, {})[b] = kept
            else:
                points = {}
                for o in m.get("outcomes") or []:
                    if o.get("point") is None:
                        continue
                    price_into(points, o)
                row = odds_periods_main(points)
                if row:
                    out.setdefault(mk, {})[b] = row
    return out


def make_odds_periods(out_dir, log, season, markets=None, books=None, minutes=ODDS_PERIODS_MINUTES, yes=False, keep=ODDS_HISTORY_KEEP, sport="NBA"):
    """odds-periods-NBA-SEASON.json: the period lines at the close for every game of
    a season, from the historical event endpoint. Resumable; the file is written
    every ODDS_PERIODS_FLUSH games and the run stops at `keep` credits."""
    key = odds_key(out_dir)
    season = nhl_season8(season) if sport == "NHL" else nba_norm_season(str(season))   # hockey (29 Oct 2026): the ledger's eight-digit season
    markets = ",".join(m.strip() for m in (markets or (ODDS_PERIODS_MARKETS_NHL if sport == "NHL" else ODDS_PERIODS_MARKETS)).split(",") if m.strip())
    mks = markets.split(",")
    books = odds_books_list(books) if books else list(ODDS_PERIODS_BOOKS)
    dates = odds_history_dates(sport, season, out_dir)
    path = odds_periods_path(out_dir, sport, season)
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        doc = {"format": ODDS_PERIODS_FORMAT, "version": 1, "sport": sport, "season": season, "books": books, "markets": mks, "minutes_before_tip": minutes, "pulled": {}, "games": {}}
    for m in mks:
        if m not in doc["markets"]:
            doc["markets"].append(m)
    have = {k: g for k, g in doc["games"].items()}
    need_days = [d for d in dates if d not in doc["pulled"]]
    todo_games = [k for k, g in have.items() if any(m not in (g.get("mk") or {}) for m in mks)]
    # the games still to list, counted off the ledger's own dates (the first run said 12 a day and 79,846 credits; a season is about 1,230 games)
    led = load_nba_ledger(nba_ledger_path(out_dir, season)) if sport == "NBA" else (load_ledger(ledger_path(out_dir, season)) if sport == "NHL" else None)
    per_day = {}
    for g in (led or {}).get("games") or []:
        per_day[g.get("date")] = per_day.get(g.get("date"), 0) + 1
    unlisted = sum(per_day.get(d, 7) for d in need_days)
    est = len(need_days) * 1 + (len(todo_games) + unlisted) * ODDS_HISTORY_COST * len(mks)
    log("%s %s: %d game date%s, %d day%s still to list (a credit each) and about %d games to price at %d credits a market (%s): about %s credits in all." % (
        sport, season, len(dates), "" if len(dates) == 1 else "s", len(need_days), "" if len(need_days) == 1 else "s", len(todo_games) + unlisted, ODDS_HISTORY_COST, markets, "{:,}".format(est)))
    if not need_days and not todo_games:
        log("Nothing to pull: %s is complete for %s." % (path, markets))
        return path
    if not yes:
        try:
            ans = input("Pull them? Type y to go on: ")
        except EOFError:
            ans = ""
        if ans.strip().lower() not in ("y", "yes"):
            log("Stopped before pulling anything.")
            return path

    def flush():
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
    stopped = False
    n_priced = 0
    for d in dates:
        if d not in doc["pulled"]:
            at = odds_history_at(d, ODDS_PERIODS_EVENTS_AT)
            try:
                evs = fetch_odds_history_events(sport, key, at)
            except Exception as e:  # noqa: BLE001
                log("  %s: the events list failed (%s). Stopped; what is pulled is kept, run again to go on." % (d, e))
                stopped = True
                break
            data = evs.get("data") if isinstance(evs, dict) else evs
            n_day = 0
            for ev in data or []:
                start = ev.get("commence_time") or ""
                if not start or us_game_date(start) != d:
                    continue
                k = odds_log_key(sport, d, odds_nick(ev.get("away_team")), odds_nick(ev.get("home_team")))
                doc["games"].setdefault(k, {"sport": sport, "gdate": d, "away": odds_nick(ev.get("away_team")), "home": odds_nick(ev.get("home_team")), "id": ev.get("id"), "start": start, "mk": {}})
                n_day += 1
            doc["pulled"][d] = {"events": n_day, "at": (evs.get("timestamp") if isinstance(evs, dict) else None) or at}
            used, left = odds_credits()
            if left is not None and left < keep:
                log("Stopped with %s credits left, to keep %d for the nightly runs. Run again after the 1st and it carries on." % (left, keep))
                stopped = True
                break
        # price this day's games that still lack a market
        for k, g in list(doc["games"].items()):
            if g.get("gdate") != d or not g.get("id") or all(m in (g.get("mk") or {}) for m in mks):
                continue
            try:
                tip = dt.datetime.strptime(str(g["start"])[:19], "%Y-%m-%dT%H:%M:%S")
                at = (tip - dt.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
                doc_ev = fetch_odds_history_event(sport, key, books, g["id"], at, markets)
            except Exception as e:  # noqa: BLE001
                log("  %s: the event call failed (%s). Stopped; what is pulled is kept, run again to go on." % (k, e))
                stopped = True
                break
            ev = doc_ev.get("data") if isinstance(doc_ev, dict) and "data" in doc_ev else doc_ev
            parsed = odds_periods_parse(ev or {})
            g["at"] = (doc_ev.get("timestamp") if isinstance(doc_ev, dict) else None) or at
            g["main"] = 1          # 11 Nov 2026: these lines are each book's main one; a game without the mark was kept the old way
            for m in mks:
                g["mk"][m] = parsed.get(m) or {}
            n_priced += 1
            used, left = odds_credits()
            if n_priced % ODDS_PERIODS_FLUSH == 0:
                flush()
                log("  %s: %d games priced so far · %s credits the last call · %s left" % (d, n_priced, used if used is not None else "?", left if left is not None else "?"))
            if left is not None and left < keep:
                log("Stopped with %s credits left, to keep %d for the nightly runs. Run again after the 1st and it carries on." % (left, keep))
                stopped = True
                break
        if stopped:
            break
    flush()
    priced = sum(1 for g in doc["games"].values() if all(m in (g.get("mk") or {}) for m in mks))
    with_h1 = sum(1 for g in doc["games"].values() if (g.get("mk") or {}).get(mks[0]))
    log("Wrote %s: %d games listed, %d priced for %s, %d with a %s. %s" % (
        path, len(doc["games"]), priced, markets, with_h1, "first-period total" if sport == "NHL" else "first-half total",
        ("Send it to Claude: the hockey simulation's first-period and team-total calls are measured against it." if sport == "NHL" else "Send it to Claude: the simulation's first-half, quarter and team-total calls are measured against it.") if not stopped else "Run again to go on where it stopped."))
    return path


def odds_history_add(doc, sport, snap_doc, label):
    """Fold one historical snapshot into the history file: per game, per book,
    [total, over price, under price(, home ML, away ML(, home spread, its price, the away price))] under the snapshot's stamp."""
    ts = snap_doc.get("timestamp") or label
    got = 0
    for ev in snap_doc.get("data") or []:
        full_home, full_away = ev.get("home_team"), ev.get("away_team")
        start = ev.get("commence_time") or "1970-01-01T00:00:00Z"
        k = odds_log_key(sport, us_game_date(start), odds_nick(full_away), odds_nick(full_home))
        g = doc["games"].setdefault(k, {"sport": sport, "gdate": us_game_date(start), "away": odds_nick(full_away), "home": odds_nick(full_home), "start": start, "snaps": {}})
        snap = {}
        for b, mks in odds_markets(ev).items():
            tt = mks.get("totals") or {}
            row = [tt["Over"][1], tt["Over"][0], tt["Under"][0]] if ("Over" in tt and "Under" in tt and tt["Over"][1] is not None) else None
            hh = mks.get("h2h") or {}
            if full_home in hh and full_away in hh:
                row = (row or [None, None, None]) + [hh[full_home][0], hh[full_away][0]]
            sp = mks.get("spreads") or {}
            if full_home in sp and full_away in sp and sp[full_home][1] is not None:   # the spread rides from 25 Oct 2026: the home number and both prices
                row = (row or [None, None, None])
                if len(row) == 3:
                    row = row + [None, None]
                row = row + [sp[full_home][1], sp[full_home][0], sp[full_away][0]]
            if row:
                snap[b] = row
        if snap:
            g["snaps"][ts] = snap
            got += 1
    doc["pulled"][label] = {"at": ts, "games": got}
    return got, ts


def make_odds_history(out_dir, log, books=None, sports=("NHL",), season=None, start=None, end=None, times=None, markets=None, yes=False, keep=ODDS_HISTORY_KEEP):
    if not season and not (start and end):
        raise RuntimeError("odds-history needs --season (e.g. 20252026, or 2024-25 for the NBA) or --from and --to")
    key = odds_key(out_dir)
    books = odds_books_list(books)
    season_arg = str(season) if season else "%s-%s" % (start, end)
    paths = []
    for sport in sports:
        # the defaults by sport: hockey two snapshots a day on the totals (the openers test), the NBA one snapshot on the moneyline (the upset test)
        sp_times = [t.strip() for t in (times or ",".join(ODDS_HISTORY_TIMES_NBA if sport == "NBA" else ODDS_HISTORY_TIMES)).split(",") if t.strip()]
        sp_markets = markets or ODDS_HISTORY_MARKETS.get(sport, "totals")
        nmk = len([m for m in sp_markets.split(",") if m.strip()])
        season = nba_norm_season(season_arg) if (sport == "NBA" and season) else season_arg
        times, markets = sp_times, sp_markets   # the file records what was pulled
        dates = odds_history_dates(sport, season, out_dir, start, end)
        path = odds_history_path(out_dir, sport, season)
        try:
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
        except (OSError, ValueError):
            doc = {"format": ODDS_HISTORY_FORMAT, "version": 1, "sport": sport, "season": season, "books": books, "markets": markets, "times": times, "pulled": {}, "games": {}}
        todo = [(d, t) for d in dates for t in times if ("%s %s" % (d, t)) not in doc["pulled"]]
        done = len(doc["pulled"])
        log("%s %s: %d game date%s, %d snapshot%s to pull (%d pulled before), about %d credits at %d a market a snapshot." % (
            sport, season, len(dates), "" if len(dates) == 1 else "s", len(todo), "" if len(todo) == 1 else "s", done, len(todo) * ODDS_HISTORY_COST * nmk, ODDS_HISTORY_COST))
        if not todo:
            paths.append(path)
            continue
        if not yes:
            try:
                ans = input("Pull them? Type y to go on: ")
            except EOFError:
                ans = ""
            if ans.strip().lower() not in ("y", "yes"):
                log("Stopped before pulling anything.")
                continue
        for n, (d, t) in enumerate(todo, 1):
            label, at = "%s %s" % (d, t), odds_history_at(d, t)
            try:
                snap_doc = fetch_odds_history(sport, key, books, at, markets)
            except Exception as e:  # noqa: BLE001
                log("  %s: the history call failed (%s). Stopped; what is pulled is kept, run again to go on." % (label, e))
                break
            used, left = odds_credits()
            got, ts = odds_history_add(doc, sport, snap_doc, label)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=1)
            log("  %d/%d  %s -> snapshot %s: %d game%s priced · %s credits · %s left" % (n, len(todo), label, ts, got, "" if got == 1 else "s", used if used is not None else "?", left if left is not None else "?"))
            if left is not None and left < keep:
                log("Stopped with %s credits left, to keep %d for the nightly runs. The month resets on the 1st; run again then and it carries on where it stopped." % (left, keep))
                break
        log("Wrote %s: %d game%s, %d snapshot%s. %s" % (
            path, len(doc["games"]), "" if len(doc["games"]) == 1 else "s", len(doc["pulled"]), "" if len(doc["pulled"]) == 1 else "s",
            "Send it to Claude with the season ledger: the upset test reads the dog's price from it." if sport == "NBA" else "Run tools_backtest_nhl_odds.py on it beside the season ledger."))
        paths.append(path)
        times, markets = None if not times else ",".join(times), None   # the next sport takes its own defaults unless the user gave them
    return paths[-1] if paths else out_dir


# ---- the team-total gap rule, re-tested (11 Nov 2026) ------------------------
# The gap rule (26 Oct 2026) was scored on two seasons: the book's team-total line a point or more off the number the game's
# own total and spread imply, (total -/+ spread) / 2, the under landing 62 to 63% above the number at home and the over 63 to
# 68% below it. This season it did not confirm (the page's own tally 7-6 at home and 4-8 away; each of the three apps' lines
# against that app's own total and spread 21-17 and 28-27, no slope), and the backtest's own code said where to look: it held
# ONE book's team total, fifteen minutes before tip, against ANOTHER source's closing total and spread (KillerSports), where a
# gap of a point or more showed on 66% of games; a book against its own numbers shows one on about 10%.
# This mode reads the three files already in the folder (the ledger, the period lines, the full-game lines history) and
# holds every team-total line against three numbers: as it was scored (the backtest's own choice of book against the US
# books' mean total and spread at the last snapshot before tip), the same book's own total and spread, and the middle of the
# other books' (the market). It marks the price pairs that cannot be one line's, and writes nba-gap-retest.txt to send back.
# WHAT IT FOUND (the user's file, 674 games of 2025-26, read the same day). The backtest's book was BetRivers on 673 games.
# On BetRivers' line the call won 278-177 at home as it was scored, 177-107 against BetRivers' own total and spread and
# 295-183 against the other books' middle, the gap a point or more on 68 to 73% of lines (sd 1.9). On DraftKings, ESPN BET
# and FanDuel: 114-96, 164-150 and 72-62 at home against their own numbers, a gap on 20 to 47% of lines (sd 0.8 to 0.9), no
# slope above t 1.3; the three apps at one call a game 136-117 at home (+3.4 units) and 130-123 away (-7.7). So neither the
# two sources nor a book failing to reconcile itself: ONE book's line, and that line was not the book's. The season pull kept
# one line a book a side as the FIRST point listed with the LAST over and under prices (odds_periods_parse, until this
# day), BetRivers lists four or five points a side, and its pair of prices is a real pair, another point's, so the check for
# prices that cannot be one line's passed it (6 of 1,348). This season's rows keep every point, and the fault replays on
# them: the kept point is BetRivers' main line on three sides in ten, the call on it lands 111-77, worth +23.0 units at the
# prices kept and +0.9 at its own. The rule is a watch on the page, the simulation's 1.5 on the anchored home team total is
# withdrawn with it (nbasim.SHRINK), and the pull keeps a book's main line from here (odds_periods_main).
# 2024-25 (554 games, the user's ledger and two files, run here the same day): BetRivers again, on 552 games; 142-92 at
# home as it was scored, 152-106 against its own numbers, 157-105 against the other books'. DraftKings 54-66 and FanDuel 50-70
# at home against their own; the three apps 76-93 at home (-25.7 units) and 92-87 away. Two seasons at the apps: 212-210
# at home (-22.3) and 222-210 away (-13.6) against the book's own number, 176-190 and 194-179 against the other books'.
# That file shows the fault itself: BetRivers' stored point is a point or more off DraftKings' and FanDuel's line on 723 of
# 1,106 sides, its stored pair is priced like an alternate on 585 and even on 50, and where the point is off, the price
# belongs to a point on the other side of the main line on 561 of 692. Its first-half and first-quarter lines there are
# alternates too (92% and 84% a point or more off the other books), at their own prices, since the old parse kept a period
# total's last point with that point's prices; the backtest read the first half on BetMGM's main line (549 of 554 games).
GAP_RETEST_APPS = ("fanduel", "draftkings", "betmgm")
GAP_RETEST_US = ("fanatics", "betmgm", "draftkings", "fanduel", "caesars", "espnbet", "betrivers")
GAP_RETEST_MIN = 1.0
GAP_RETEST_VIG = (1.02, 1.085)     # one line's two prices sum to about 1.045 of chance; a pair outside this is two lines' prices read as one
GAP_RETEST_NEAR = 90               # minutes: a tip this close to the full-game snapshot is a like-for-like moment
GAP_RETEST_FILE = "nba-gap-retest.txt"


def gap_retest_minutes(a_iso, b_iso):
    """Minutes from a to b (both UTC ISO stamps); None when either will not parse."""
    try:
        a = dt.datetime.strptime(str(a_iso)[:19], "%Y-%m-%dT%H:%M:%S")
        b = dt.datetime.strptime(str(b_iso)[:19], "%Y-%m-%dT%H:%M:%S")
    except (TypeError, ValueError):
        return None
    return (b - a).total_seconds() / 60.0


def gap_retest_snapshot(hist_game, start=None):
    """The last full-game snapshot before tip: (stamp, {book: row}); (None, {}) when the file holds none."""
    snaps = (hist_game or {}).get("snaps") or {}
    start = start or (hist_game or {}).get("start") or ""
    pre = sorted(ts for ts in snaps if not start or str(ts) < str(start))
    return (pre[-1], snaps[pre[-1]]) if pre else (None, {})


def gap_retest_book(snap, book):
    """(total, home spread) one book posted in a snapshot row [total, over, under, home ML, away ML, home spread, ...]; None without both."""
    row = (snap or {}).get(book)
    if not row or len(row) < 6 or row[0] is None or row[5] is None:
        return None
    return float(row[0]), float(row[5])


def gap_retest_median(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0)


def gap_retest_market(snap, skip=None, least=3):
    """The middle of the other books' totals and home spreads, three or more of them; None otherwise."""
    rows = [gap_retest_book(snap, b) for b in (snap or {}) if b != skip]
    rows = [r for r in rows if r]
    if len(rows) < least:
        return None
    return gap_retest_median([r[0] for r in rows]), gap_retest_median([r[1] for r in rows])


def gap_retest_mean(snap):
    """The US books' mean total and home spread, as the lines-history tool reads the close; None without one."""
    rows = [gap_retest_book(snap, b) for b in (snap or {}) if b in GAP_RETEST_US]
    rows = [r for r in rows if r]
    if not rows:
        return None
    return sum(r[0] for r in rows) / len(rows), sum(r[1] for r in rows) / len(rows)


def gap_retest_implied(numbers, side):
    """The team total a game total and a home spread imply: (total - spread) / 2 at home, (total + spread) / 2 away."""
    if not numbers:
        return None
    return (numbers[0] - numbers[1]) / 2.0 if side == "home" else (numbers[0] + numbers[1]) / 2.0


def gap_retest_readings(ledger_games, periods_doc, history_doc):
    """Every team-total line a book posted for a game with a final, beside the score and the three numbers it is held against."""
    led = {(g.get("date"), g.get("an"), g.get("hn")): g for g in (ledger_games or []) if g.get("fa") is not None and g.get("fh") is not None}
    out = []
    for k, pg in sorted(((periods_doc or {}).get("games") or {}).items()):
        tt = (pg.get("mk") or {}).get("team_totals") or {}
        lg = led.get((pg.get("gdate"), pg.get("away"), pg.get("home")))
        if not tt or not lg:
            continue
        hg = ((history_doc or {}).get("games") or {}).get(k) or {}
        start = pg.get("start") or hg.get("start") or ""
        stamp, snap = gap_retest_snapshot(hg, start)
        lag = gap_retest_minutes(stamp, start) if stamp else None
        mean = gap_retest_mean(snap)
        for side in ("home", "away"):
            score = float(lg["fh"] if side == "home" else lg["fa"])
            first = None      # the backtest's own choice: Fanatics, else the first book by name with a line on this side
            for b in ["fanatics"] + sorted(tt):
                row = (tt.get(b) or {}).get(side)
                if row and row[0] is not None:
                    first = b
                    break
            for b in sorted(tt):
                row = (tt.get(b) or {}).get(side)
                if not row or len(row) < 3 or row[0] is None or row[1] is None or row[2] is None:
                    continue
                try:
                    line, op, up = float(row[0]), float(row[1]), float(row[2])
                    vig = implied_prob(op) + implied_prob(up)
                except (TypeError, ValueError, ZeroDivisionError):
                    continue
                out.append({"key": k, "date": pg.get("gdate"), "book": b, "side": side, "line": line, "op": op, "up": up, "score": score,
                            "clean": GAP_RETEST_VIG[0] <= vig <= GAP_RETEST_VIG[1], "first": b == first, "lag": lag, "main": bool(pg.get("main")),
                            "scored": gap_retest_implied(mean, side), "own": gap_retest_implied(gap_retest_book(snap, b), side),
                            "market": gap_retest_implied(gap_retest_market(snap, skip=b), side)})
    return out


def gap_retest_tally(rows, key, gap_min=GAP_RETEST_MIN):
    """The rule on a set of readings against one of the three numbers: how often the gap is a point or more, the call's
    record and units at the line's own prices, each direction, and the slope of the over's landing on the gap."""
    t = {"n": 0, "calls": 0, "w": 0, "l": 0, "p": 0, "units": 0.0, "under": [0, 0], "over": [0, 0], "slope": None, "t": None, "sd": None}
    pts = []
    for r in rows:
        imp = r.get(key)
        if imp is None:
            continue
        gap = r["line"] - imp
        t["n"] += 1
        if r["score"] != r["line"]:
            pts.append((gap, 1.0 if r["score"] > r["line"] else 0.0))
        if abs(gap) < gap_min - 1e-9:
            continue
        t["calls"] += 1
        call = "under" if gap > 0 else "over"
        if r["score"] == r["line"]:
            t["p"] += 1
            continue
        won = (r["score"] > r["line"]) == (call == "over")
        price = r["up"] if call == "under" else r["op"]
        t["w" if won else "l"] += 1
        t[call][0 if won else 1] += 1
        t["units"] += ((price / 100.0 if price > 0 else 100.0 / -price) if won else -1.0)
    if t["n"]:
        gaps = [r["line"] - r[key] for r in rows if r.get(key) is not None]
        m = sum(gaps) / len(gaps)
        t["sd"] = math.sqrt(sum((g - m) ** 2 for g in gaps) / len(gaps))
    if len(pts) >= 20:
        mx, my = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
        sxx = sum((x - mx) ** 2 for x, _ in pts)
        if sxx > 1e-9:
            slope = sum((x - mx) * (y - my) for x, y in pts) / sxx
            sse = sum((y - my - slope * (x - mx)) ** 2 for x, y in pts)
            se = math.sqrt(sse / (len(pts) - 2) / sxx) if sse > 0 else 0.0
            t["slope"], t["t"] = slope, (slope / se if se > 0 else None)
    return t


def gap_retest_best(rows, key, books=GAP_RETEST_APPS, gap_min=GAP_RETEST_MIN):
    """One reading a game a side: among the named books, the one whose line sits furthest from the number (a point or more)."""
    best = {}
    for r in rows:
        if r["book"] not in books or r.get(key) is None or abs(r["line"] - r[key]) < gap_min - 1e-9:
            continue
        k = (r["key"], r["side"])
        if k not in best or abs(r["line"] - r[key]) > abs(best[k]["line"] - best[k][key]):
            best[k] = r
    return list(best.values())


def gap_retest_line(label, t, what="a point or more", picked=False):
    """One line of the report. `picked` is a set chosen for its gap (one call a game): it says how many games had a call, not a share."""
    if not t["n"]:
        return "   %-58s no reading" % label
    wl = t["w"] + t["l"]
    head = ("a call on %d game%s" % (t["calls"], "" if t["calls"] == 1 else "s")) if picked else ("gap of %s on %d of %d (%.0f%%, sd %.2f)" % (what, t["calls"], t["n"], 100.0 * t["calls"] / t["n"], t["sd"] or 0.0))
    return "   %-58s %s · the call %d-%d%s%s · under above %d-%d, over below %d-%d%s" % (
        label, head, t["w"], t["l"], ("-%d" % t["p"]) if t["p"] else "",
        (" (%.1f%%) %+.1fu" % (100.0 * t["w"] / wl, t["units"])) if wl else "", t["under"][0], t["under"][1], t["over"][0], t["over"][1],
        (" · slope %+.3f a point (t %.1f)" % (t["slope"], t["t"])) if t["slope"] is not None and t["t"] is not None else "")


def gap_retest_report(readings, label):
    """The report's lines for one season (or the seasons pooled)."""
    out = []
    games = len({r["key"] for r in readings})
    snapped = len({r["key"] for r in readings if r["scored"] is not None})
    out.append("")
    out.append("=== %s · %d games with a team total and a final, %d of them with a full-game snapshot before tip ===" % (label, games, snapped))
    if not readings:
        out.append("   nothing to read: the period lines hold no team totals for games in the ledger")
        return out
    firsts = {}
    for r in readings:
        if r["first"]:
            firsts[r["book"]] = firsts.get(r["book"], 0) + 1
    out.append("   the line the backtest read (Fanatics, else the first book by name), by book: " + ", ".join("%s %d" % (b, n) for b, n in sorted(firsts.items(), key=lambda kv: -kv[1])))
    dirty = []
    for b in sorted({r["book"] for r in readings}):
        rs = [r for r in readings if r["book"] == b]
        bad = sum(1 for r in rs if not r["clean"])
        dirty.append("%s %d of %d" % (b, bad, len(rs)))
    out.append("   price pairs that cannot be one line's (the two chances sum outside %.2f to %.3f), by book: %s" % (GAP_RETEST_VIG[0], GAP_RETEST_VIG[1], ", ".join(dirty)))
    old = len({r["key"] for r in readings if not r.get("main")})
    if old:
        out.append("   kept the old way, %d of %d games: the pull before 11 Nov 2026 kept the FIRST point a book listed with the LAST prices, so a book that lists several" % (old, games))
        out.append("   team-total points (BetRivers four or five, ESPN BET three) carries an alternate's number at another point's prices here, and the check above cannot see it.")
        out.append("   Read B and C on the books that list one point: DraftKings, FanDuel, BetMGM. A book whose gap spreads twice as wide as theirs is such a book.")
    else:
        out.append("   every game's lines are the books' main ones (pulled from 11 Nov 2026).")
    for side in ("home", "away"):
        rs = [r for r in readings if r["side"] == side]
        out.append("")
        out.append(" %s TEAM TOTAL" % side.upper())
        out.append("  A. as it was scored: the backtest's own book against the number the US books' mean total and spread imply")
        first = [r for r in rs if r["first"]]
        out.append(gap_retest_line("every line it read", gap_retest_tally(first, "scored")))
        out.append(gap_retest_line("the lines whose two prices are one line's", gap_retest_tally([r for r in first if r["clean"]], "scored")))
        out.append(gap_retest_line("the lines whose prices are not", gap_retest_tally([r for r in first if not r["clean"]], "scored")))
        out.append("  B. the same book: each book's line against the number its OWN total and spread imply")
        for b in sorted({r["book"] for r in rs}):
            out.append(gap_retest_line(b, gap_retest_tally([r for r in rs if r["book"] == b and r["clean"]], "own")))
        apps = [r for r in rs if r["book"] in GAP_RETEST_APPS and r["clean"]]
        out.append(gap_retest_line("the three apps, one call a game (the biggest gap)", gap_retest_tally(gap_retest_best(apps, "own"), "own"), picked=True))
        near = [r for r in apps if r["lag"] is not None and 0 <= r["lag"] <= GAP_RETEST_NEAR]
        out.append(gap_retest_line("   the same, tips within %d minutes of the snapshot" % GAP_RETEST_NEAR, gap_retest_tally(gap_retest_best(near, "own"), "own"), picked=True))
        out.append("  C. against the market: each book's line against the number the OTHER books' middle total and spread imply")
        for b in sorted({r["book"] for r in rs}):
            out.append(gap_retest_line(b, gap_retest_tally([r for r in rs if r["book"] == b and r["clean"]], "market")))
        out.append(gap_retest_line("the three apps, one call a game (the biggest gap)", gap_retest_tally(gap_retest_best(apps, "market"), "market"), picked=True))
        out.append(gap_retest_line("   the same, tips within %d minutes of the snapshot" % GAP_RETEST_NEAR, gap_retest_tally(gap_retest_best(near, "market"), "market"), picked=True))
        out.append(gap_retest_line("   the same at a point and a half or more", gap_retest_tally(gap_retest_best(apps, "market", gap_min=1.5), "market", gap_min=1.5), picked=True))
    return out


def make_nba_gap_retest(out_dir, log, season=None):
    """nba-gap-retest.txt: the team-total gap rule held against three numbers, from the ledger, the period lines and the
    full-game lines history already in the folder. Reads files only; no call to any site and no credit spent."""
    seasons = [nba_norm_season(str(season))] if season else ["2024-25", "2025-26"]
    lines = ["THE TEAM-TOTAL GAP RULE, RE-TESTED · written %s by slate.py nba-gap-retest" % dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
             "A gap is a book's team-total line less the number a game total and a home spread imply, (total - spread) / 2 at home and (total + spread) / 2 away.",
             "A call is the UNDER a point or more above that number and the OVER a point or more below it, graded at the line's own prices.",
             "A: the number as the backtest of 26 Oct 2026 had it (another source's closing total and spread; here the US books' mean at the last snapshot before tip).",
             "B: the number the SAME book's own total and spread imply. C: the number the OTHER books' middle total and spread imply.",
             "If the rule is the book's own inconsistency, B shows it. If it is one book's line off the market, C shows it and B does not. If only A shows it, it was the two sources.",
             "Read on 11 Nov 2026, both seasons (674 games of 2025-26, 554 of 2024-25): the edge sat on BetRivers' line alone, in A, B and C alike (59 to 62% at home), and that",
             "line was an alternate's number kept with another point's prices. On the books that list one point the call went 212-210 at home and 222-210 away over the two",
             "seasons, a coin less the price (136-117 and 130-123, then 76-93 and 92-87). The rule is a watch on the page.",
             "Folder read: %s" % os.path.abspath(out_dir)]
    pooled, used = [], []
    for sn in seasons:
        paths = (nba_ledger_path(out_dir, sn), odds_periods_path(out_dir, "NBA", sn), odds_history_path(out_dir, "NBA", sn))
        missing = [os.path.basename(pth) for pth in paths if not os.path.exists(pth)]
        if missing:
            # 11 Nov 2026: the line used to name the bat that makes each file. The user ran the mode in a second folder that held none
            # of the season files, and the line told him to run the two pulls that cost about 60,000 credits a season for files he
            # already has in the first. The ledger is free to build; the lines are copied, never pulled again
            paid = [m for m in missing if not m.startswith("nba-ledger")]
            free = [m for m in missing if m.startswith("nba-ledger")]
            msg = "%s: not read, %s missing from this folder." % (sn, " and ".join(missing))
            if paid:
                msg += " %s bought with credits: copy %s here from the folder that has %s; do not pull %s again." % (
                    (paid[0] + " was") if len(paid) == 1 else (" and ".join(paid) + " were"),
                    "it" if len(paid) == 1 else "them", "it" if len(paid) == 1 else "them", "it" if len(paid) == 1 else "them")
            if free:
                msg += " %s is free to build (Run NBA ledger.bat, season %s)." % (free[0], sn)
            log(msg)
            lines += ["", msg]
            continue
        led = load_nba_ledger(paths[0])
        try:
            with open(paths[1], encoding="utf-8") as f:
                per = json.load(f)
            with open(paths[2], encoding="utf-8") as f:
                hist = json.load(f)
        except (OSError, ValueError) as e:
            msg = "%s: a file would not read (%s)." % (sn, e)
            log(msg)
            lines += ["", msg]
            continue
        rows = gap_retest_readings((led or {}).get("games") or [], per, hist)
        lines += gap_retest_report(rows, "NBA %s" % sn)
        pooled += rows
        used.append(sn)
        log("%s: %d team-total lines read on %d games." % (sn, len(rows), len({r["key"] for r in rows})))
    if len(used) > 1:
        lines += gap_retest_report(pooled, "the %d seasons together" % len(used))
    path = os.path.join(out_dir, GAP_RETEST_FILE)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    for ln in lines:
        log(ln)
    log("")
    log("Wrote %s. Send that file to Claude: it decides whether the gap rule stays scored, is rebuilt against the market, or becomes a watch." % path)
    return path


# ---- modes -----------------------------------------------------------------

def make_slate(date_iso, out_dir, log):
    parks = load_parks()
    games = schedule(date_iso)
    if not games:
        log("No MLB games on the feed for %s." % date_iso)
    season = str((games[0].get("season") if games else None) or date_iso[:4])
    rows = []
    for g in games:
        try:
            rows.append(build_game(g, parks, date_iso, season, log))
        except Exception as e:  # noqa: BLE001
            a = nickname((g.get("teams") or {}).get("away", {}).get("team", {}) or {})
            h = nickname((g.get("teams") or {}).get("home", {}).get("team", {}) or {})
            log("%s @ %s: FAILED (%s); left out of the slate" % (a, h, e))
        log("")
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now_utc(),
           "source": "slate.py: MLB Stats API + Open-Meteo", "games": rows}
    path = os.path.join(out_dir, "slate-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    log("Wrote %s with %d game%s. Open Call Sheet 2.0 -> Saving -> Load slate." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


def make_grade(date_iso, out_dir, log):
    games = schedule(date_iso, hydrate="team,linescore")
    rows = []
    for g in games:
        try:
            r = grade_game(g, log)
            if r:
                c = odds_close_for(odds_log_path(out_dir), "MLB", date_iso, r["away"], r["home"], tip=g.get("gameDate"), notes=r.setdefault("notes", []))
                if c:
                    r["close"] = c     # the last number the odds run saw before the game
                rows.append(r)
        except Exception as e:  # noqa: BLE001
            log("a game failed to grade: %s" % e)
    dbl = {}
    for r in rows:
        k = (r["away"], r["home"])
        dbl[k] = dbl.get(k, 0) + 1
    for k, n in dbl.items():
        if n > 1:
            log("Doubleheader %s @ %s: the sheet keeps one row per matchup per date and takes the first game's finals." % k)
    doc = {"format": FORMAT, "version": VERSION, "date": date_iso, "generated": now_utc(),
           "source": "slate.py grade: MLB Stats API", "games": rows}
    path = os.path.join(out_dir, "grade-%s.json" % date_iso)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    log("Wrote %s with %d final%s. Load it into the sheet the same way; graded rows are never touched." % (path, len(rows), "" if len(rows) == 1 else "s"))
    return path


# ---- self test: the pure parts and one whole game through canned payloads --

def selftest():
    fails = []
    LEDGER_FIND["on"] = False   # no check may look around the machine it runs on (12 Nov 2026); the ledger-finder's own checks name their folders
    SPLITS["on"] = False        # nor read DraftKings' page (19 Nov 2026); the splits checks hand the reader a page of their own

    def check(name, cond):
        if not cond:
            fails.append(name)
        print(("  ok   " if cond else "  FAIL ") + name)

    print("innings")
    check("111.1 -> 111.33", abs(ip_decimal("111.1") - 111.3333) < 0.001)
    check("111.2 -> 111.67", abs(ip_decimal("111.2") - 111.6667) < 0.001)
    check("5.0 -> 5", ip_decimal("5.0") == 5.0)
    check("blank -> None", ip_decimal("") is None)
    check("fmt 1dp", fmt(111.3333, 1) == "111.3")
    check("fmt 0dp rounds", fmt(11.6, 0) == "12")
    check("fmt None blank", fmt(None, 2) == "")

    print("wind")
    # Wrigley: CF at 35 deg. A south-westerly (from 215) blows toward 35: out.
    check("from 215 at CF 35 -> out", resolve_dir(215, 35) == "out")
    check("from 35 at CF 35 -> in", resolve_dir(35, 35) == "in")
    check("from 125 at CF 35 -> cross", resolve_dir(125, 35) == "cross")
    check("from 170 at CF 35 -> quarter-out", resolve_dir(170, 35) == "quarter-out")
    check("from 80 at CF 35 -> quarter-in", resolve_dir(80, 35) == "quarter-in")
    check("wraps at north", resolve_dir(180, 0) == "out" and resolve_dir(350, 0) == "in")
    check("compass names", compass(0) == "N" and compass(225) == "SW" and compass(359) == "N")
    vm = vector_mean_dir([350, 10])
    check("vector mean across north", vm is not None and (vm < 5 or vm > 355))
    check("mlb wind out", parse_mlb_wind("12 mph, Out To CF") == (12, "out"))
    check("mlb wind cross", parse_mlb_wind("8 mph, L To R") == (8, "cross"))
    check("mlb wind quarter-in", parse_mlb_wind("15 mph, In From LF") == (15, "quarter-in"))
    check("mlb wind calm", parse_mlb_wind("0 mph, Calm") == (0, ""))
    check("mlb wind unknown", parse_mlb_wind("blustery") is None)

    print("bullpen")
    people = [
        {"id": 1, "stats": [{"group": {"displayName": "pitching"}, "splits": [{"stat": {"gamesPlayed": 30, "gamesStarted": 30, "inningsPitched": "180.0", "earnedRuns": 60}}]}]},
        {"id": 2, "stats": [{"group": {"displayName": "pitching"}, "splits": [{"stat": {"gamesPlayed": 60, "gamesStarted": 0, "inningsPitched": "60.0", "earnedRuns": 20}}]}]},
        {"id": 3, "stats": [{"group": {"displayName": "pitching"}, "splits": [{"stat": {"gamesPlayed": 40, "gamesStarted": 0, "inningsPitched": "30.0", "earnedRuns": 20}}]}]},
        {"id": 4, "stats": [{"group": {"displayName": "pitching"}, "splits": [{"stat": {"gamesPlayed": 20, "gamesStarted": 12, "inningsPitched": "70.0", "earnedRuns": 10}}]}]},
        {"id": 5, "stats": []},
    ]
    era, arms, ip = bullpen_era(people)
    check("starters excluded, relievers pooled", arms == 2 and abs(ip - 90.0) < 1e-9)
    check("era = 9*40/90 = 4.00", abs(era - 4.0) < 1e-9)
    era2, arms2, _ = bullpen_era(people, exclude_ids={2})
    check("excluding an arm", arms2 == 1 and abs(era2 - 6.0) < 1e-9)
    check("empty -> None", bullpen_era([]) == (None, 0, 0.0))
    seven = _canned_people(1000)["people"]
    era7, arms7, ip7 = bullpen_era(seven)
    check("seven-arm roster pen 108 ER / 260 IP = 3.74", arms7 == 7 and abs(ip7 - 260.0) < 1e-9 and abs(era7 - 9.0 * 108 / 260) < 1e-9)
    era5, arms5, ip5 = bullpen_era(seven, top=5)
    check("top five by appearances drops the two least used: 95 ER / 225 IP = 3.80", arms5 == 5 and abs(ip5 - 225.0) < 1e-9 and abs(era5 - 3.8) < 1e-9)
    era1, arms1, _ = bullpen_era(seven, top=1)
    check("top one is the most-used arm", arms1 == 1 and abs(era1 - 3.0) < 1e-9)

    print("last five starts")
    lg = _canned_gamelog(501)["stats"][0]["splits"]
    e5, i5, n5 = last_starts(lg, 5)
    check("last five starts skip relief and older starts: 9 ER / 29 IP", n5 == 5 and abs(i5 - 29.0) < 1e-9 and abs(e5 - 9.0 * 9 / 29) < 1e-9)
    e3, i3, n3 = last_starts(_canned_gamelog(601)["stats"][0]["splits"], 5)
    check("three starts only", n3 == 3 and abs(i3 - 13.3333) < 0.001 and abs(e3 - 6.75) < 0.001)
    check("no starts -> None", last_starts([{"date": "2026-09-01", "stat": {"gamesStarted": 0, "inningsPitched": "1.0", "earnedRuns": 0}}]) == (None, 0.0, 0))

    print("recent games")
    def fin(a, h, code="F"):
        return {"status": {"codedGameState": code, "detailedState": "Final" if code == "F" else "Scheduled"},
                "teams": {"away": {"score": a}, "home": {"score": h}}}
    gs = [fin(1, 2), fin(3, 4), fin(5, 5), fin(0, 0, "S")]
    avg, n = last_n_avg_total(gs, 10)
    check("unfinished game skipped", n == 3 and abs(avg - 20.0 / 3) < 1e-9)
    avg2, n2 = last_n_avg_total([fin(i, i) for i in range(12)], 10)
    check("last ten of twelve", n2 == 10 and abs(avg2 - 13.0) < 1e-9)
    check("nothing final", last_n_avg_total([fin(0, 0, "S")]) == (None, 0))

    print("linescore")
    ls = {"innings": [{"away": {"runs": 1}, "home": {"runs": 0}}, {"away": {"runs": 0}, "home": {"runs": 2}},
                      {"away": {"runs": 0}, "home": {"runs": 0}}, {"away": {"runs": 3}, "home": {"runs": 0}},
                      {"away": {"runs": 0}, "home": {"runs": 1}}, {"away": {"runs": 4}, "home": {"runs": 4}}]}
    check("f5 sums first five only", f5_from_linescore(ls) == (4, 3))
    check("short game -> None", f5_from_linescore({"innings": ls["innings"][:4]}) == (None, None))
    ls5 = {"innings": ls["innings"][:4] + [{"away": {"runs": 2}, "home": {}}]}
    check("home did not bat in the fifth", f5_from_linescore(ls5) == (6, 2))

    print("teams and parks")
    check("nickname by id", nickname({"id": 109, "name": "Arizona Diamondbacks"}) == "Diamondbacks")
    check("nickname fallback", nickname({"id": 9999, "name": "Springfield Isotopes"}) == "Isotopes")
    parks = load_parks()
    check("thirty clubs in parks.json", len(set(p["team"] for p in parks.values())) == 30)
    check("every park has lat, lon, bearing, roof", all(all(k in p for k in ("lat", "lon", "cf_bearing", "roof")) for p in parks.values()))
    check("roof values", all(p["roof"] in ("open", "retractable", "fixed") for p in parks.values()))
    check("find by name", find_park(parks, {"name": "Wrigley Field", "id": 17})[2] == "name")
    check("find by id when renamed", find_park(parks, {"name": "Some New Name", "id": 17})[0] == "Wrigley Field")
    check("unknown park", find_park(parks, {"name": "Estadio X", "id": 999999})[1] is None)
    check("lineup diff", missing_from_lineup({1, 2}, [1, 2, 3], {3: "Third Man"}) == ["Third Man"])

    print("one game through canned payloads")
    global fetch_json, make_nba_ledger, make_nba_early
    real = fetch_json
    canned = _canned()

    def fake(url, tries=3):
        for key, payload in canned:
            if key in url:
                return payload
        raise RuntimeError("no canned payload for " + url)
    fetch_json = fake
    lines = []
    try:
        row = build_game(canned_schedule()["dates"][0]["games"][0], parks, "2026-09-28", "2026", lines.append)
    finally:
        fetch_json = real
    i = row["inputs"]
    check("teams", row["away"] == "Diamondbacks" and row["home"] == "Padres" and row["sport"] == "MLB")
    check("starters named", row["starters"] == {"away": "Away Ace", "home": "Home Ace"})
    check("era and ip", i["aera"] == "3.31" and i["aip"] == "111.3" and i["hera"] == "4.01")
    check("last five on the slate", i["al5era"] == "2.79" and i["al5ip"] == "29.0" and i["hl5era"] == "6.75" and i["hl5ip"] == "13.3")
    check("short log noted", any("Home Ace has only 3 starts" in n for n in row["notes"]))
    check("runs per game", i["arpg"] == "4.48" and i["hrpg"] == "4.20")
    check("regular season: bullpen over the whole roster", i["abp"] == "3.74" and i["hbp"] == "3.74" and row["playoff"] is False)
    check("both pens on the record", row["pens"]["away"]["top5"] == "3.80" and row["pens"]["away"]["roster"] == "3.74")
    check("last ten", i["al10"] == "9.0" and i["hl10"] == "9.0")
    check("head to head", i["h2h"] == "9.0" and i["h2hn"] == "2")
    check("wind resolved", i["mph"] == "9" and i["dir"] == "out" and i["temp"] == "72" and i["dome"] is False)
    check("park factor from parks.json (Petco 97)", i["pf"] == "97")
    check("every park factor on file is a Statcast number", all(80 <= p.get("pf", 100) <= 120 for p in parks.values()) and sum(1 for p in parks.values() if "pf" in p) >= 30)
    check("lines never in a slate", not any(k in i for k in ("total", "over", "under", "aml", "hml", "rl")))
    check("lineup listed", row["lineups"]["away"][:2] == ["Away Ace", "Leadoff Man"])
    check("missing starter noted", any("not in today's lineup" in n and "Benched Guy" in n for n in row["notes"]))
    check("home lineup not posted noted", any("Padres lineup not posted" in n for n in row["notes"]))
    doc = {"format": FORMAT, "version": VERSION, "date": "2026-09-28", "games": [row]}
    check("document round-trips as JSON", json.loads(json.dumps(doc))["games"][0]["inputs"]["dir"] == "out")

    # the same game as a postseason game: the pen becomes the top five
    fetch_json = fake
    try:
        pg = canned_schedule()["dates"][0]["games"][0]
        pg["gameType"] = "F"
        prow = build_game(pg, parks, "2026-09-28", "2026", lines.append)
    finally:
        fetch_json = real
    check("postseason: the pen is the top five by appearances", prow["playoff"] is True and prow["inputs"]["abp"] == "3.80" and prow["inputs"]["hbp"] == "3.80")
    check("postseason pen noted with the roster number", any("top five relievers by appearances, 3.80 (whole roster 3.74)" in n for n in prow["notes"]))

    gr = grade_game(canned_final(), lines.append)
    check("grade finals", gr["finals"] == {"fa": "4", "fh": "9", "f5a": "0", "f5h": "3"})
    check("grade skips live game", grade_game(canned_schedule()["dates"][0]["games"][0], lines.append) is None)

    print("nhl")
    check("nickname by abbrev", nhl_name({"abbrev": "TOR"}) == "Maple Leafs" and nhl_name({"abbrev": "UTA"}) == "Mammoth")
    check("nickname fallback", nhl_name({"abbrev": "XXX", "commonName": {"default": "Isotopes"}}) == "Isotopes")
    check("season id from the date", nhl_season_id([], "2026-10-07") == "20262027" and nhl_season_id([], "2027-03-01") == "20262027")
    gl = [{"id": 1, "name": "Starter", "sv": 0.915, "shots": 1500, "gp": 50, "gs": 50},
          {"id": 2, "name": "Backup", "sv": 0.900, "shots": 400, "gp": 15, "gs": 14}]
    check("likely starter: most starts", nhl_likely_starter(gl, 2, None)[0]["name"] == "Starter")
    check("likely starter: back to back goes to the rested goalie", nhl_likely_starter(gl, 0, 1)[0]["name"] == "Backup")
    check("likely starter: back to back, starter rested yesterday", nhl_likely_starter(gl, 0, 2)[0]["name"] == "Starter")
    check("no goalies", nhl_likely_starter([], 1, None)[0] is None)
    def ng(date, a, h, state="OFF", aab="TOR", hab="MTL", gid=1):
        return {"id": gid, "gameDate": date, "gameState": state, "awayTeam": {"abbrev": aab, "score": a}, "homeTeam": {"abbrev": hab, "score": h}}
    gs = [ng("2026-10-%02d" % d, 2, 3) for d in range(1, 13)] + [ng("2026-10-14", 1, 1, "FUT")]
    avg, n, fin = nhl_last_n_avg(gs, "2026-10-13", 10)
    check("last ten: finals before the date only", n == 10 and abs(avg - 5.0) < 1e-9 and len(fin) == 12)
    check("rest days from the last final", nhl_rest_days(fin, "2026-10-13") == 0 and nhl_rest_days(fin, "2026-10-15") == 2)
    land = {"summary": {"linescore": {"byPeriod": [{"periodDescriptor": {"number": 1}, "away": 1, "home": 0}, {"periodDescriptor": {"number": 2}, "away": 0, "home": 2}]}}}
    check("first period from the linescore", p1_from_landing(land) == (1, 0))
    per, shots, en, end = periods_from_landing(_canned_nhl_landing())
    check("ledger: periods, shots, empty net and the end from a landing page",
          per == {1: (1, 0), 2: (1, 2), 3: (0, 1)} and shots == (29, 28) and en == (0, 1) and end == "REG")
    synthetic = [
        {"fa": 2, "fh": 3, "end": "REG", "sa": 29, "sh": 28, "ena": 0, "enh": 1, "p1a": 1, "p1h": 0, "p2a": 1, "p2h": 2, "p3a": 0, "p3h": 1, "away": "NYR", "home": "BOS", "date": "2026-10-06"},
        {"fa": 4, "fh": 3, "end": "OT", "sa": 30, "sh": 32, "ena": 0, "enh": 0, "p1a": 2, "p1h": 1, "p2a": 1, "p2h": 1, "p3a": 0, "p3h": 1, "ota": 1, "oth": 0, "away": "NYR", "home": "XXX", "date": "2026-10-04"},
        {"fa": 1, "fh": 2, "end": "SO", "sa": 25, "sh": 35, "ena": 0, "enh": 0, "p1a": 0, "p1h": 0, "p2a": 1, "p2h": 1, "p3a": 0, "p3h": 0, "away": "XXX", "home": "BOS", "date": "2026-10-02"},
        {"fa": 5, "fh": 1, "end": "REG", "sa": 31, "sh": 30, "ena": 1, "enh": 0, "p1a": 2, "p1h": 0, "p2a": 1, "p2h": 1, "p3a": 2, "p3h": 0, "away": "BOS", "home": "NYR", "date": "2026-09-30"},
    ]
    m = nhl_measure(synthetic)
    # totals 5, 7, 3, 6 -> 5.25; OT or SO 2 of 4; an empty-net goal in 2 of 4; P1 goals 1+3+0+2 = 6 over
    # regulation non-EN goals (5-1)+(6)+(2)+(6-1) = 17 -> .353; P1 per game 1.5; shots 240 over 8 team-games = 30.0;
    # goals on goalies: 21 finals - 2 EN - 1 SO = 18 on 240 shots -> .925
    check("ledger: the measures", m["games"] == 4 and abs(m["goals_per_game"] - 5.25) < 1e-9 and abs(m["ot_rate"] - 0.5) < 1e-9 and abs(m["so_rate"] - 0.25) < 1e-9
          and abs(m["empty_net_rate"] - 0.5) < 1e-9 and abs(m["p1_share"] - 6 / 17.0) < 1e-9 and abs(m["p1_per_game"] - 1.5) < 1e-9
          and abs(m["shots_per_team"] - 30.0) < 1e-9 and abs(m["save_pct"] - 0.925) < 1e-9 and abs(m["p1_dist"]["2+"] - 0.5) < 1e-9)
    avg1, k1 = team_p1_last10(synthetic, "NYR", "2026-10-07")
    check("ledger: a club's first-period last ten, before the date", k1 == 3 and abs(avg1 - (1 + 3 + 2) / 3.0) < 1e-9)
    check("ledger: nothing before the season", team_p1_last10(synthetic, "NYR", "2026-09-01") == (None, 0))
    det = nhl_detail({"away": "NYR", "home": "BOS"}, dict(x for x in _canned_nhl())["/boxscore"], _canned_nhl_landing())
    check("ledger detail: starters by flag or by ice time, their lines, power-play goals and penalties",
          det["ga_id"] == 1 and det["ga_sa"] == 28 and det["ga_sv"] == 26 and det["ga_ga"] == 2 and det["gh_id"] == 9 and det["gh_name"] == "J. S" and det["gh_sa"] == 31
          and det["ppga"] == 1 and det["ppgh"] == 0 and det["pena"] == 1 and det["penh"] == 1 and det["detail"] is True)
    rail = {"gameInfo": {"referees": [{"default": "Wes McCauley"}, {"default": "Kelly Sutherland"}], "linesmen": [{"default": "A. Lines"}, {"default": "B. Lines"}],
                         "awayTeam": {"headCoach": {"default": "Coach A"}, "scratches": [{"id": 1}, {"id": 2}]}, "homeTeam": {"headCoach": {"default": "Coach B"}, "scratches": []}}}
    rf = nhl_refs({"id": 1}, rail)
    check("ledger officials: referees, linesmen and scratch counts from the side panel",
          rf["refs"] == ["Wes McCauley", "Kelly Sutherland"] and rf["linesmen"] == ["A. Lines", "B. Lines"] and rf["scra"] == 2 and rf["scrh"] == 0 and rf["rail"] is True)
    # the feed's real shape, from the user's saved side panel of game 2024020500
    real_rail = {"gameInfo": {"referees": [{"fullName": {"default": "Garrett Rank"}, "sweaterNumber": 7}, {"fullName": {"default": "Francois St-Laurent"}, "sweaterNumber": 8}],
                              "linesmen": [{"fullName": {"default": "Julien Fournier"}, "sweaterNumber": 56}], "awayTeam": {"scratches": [{"id": 1}, {"id": 2}, {"id": 3}]}, "homeTeam": {"scratches": [{"id": 4}]}}}
    rr = nhl_refs({"id": 2024020500}, real_rail)
    check("ledger officials: the feed's fullName shape", rr["refs"] == ["Garrett Rank", "Francois St-Laurent"] and rr["linesmen"] == ["Julien Fournier"] and rr["scra"] == 3 and rr["scrh"] == 1)
    rf2 = nhl_refs({"id": 2}, {}, {"summary": {"gameInfo": {"referees": [{"default": "Chris Rooney"}]}}})
    check("ledger officials: falls back to the game page, and an empty panel still marks the game fetched", rf2.get("refs") == ["Chris Rooney"] and nhl_refs({"id": 3}, {}).get("rail") is True and "refs" not in nhl_refs({"id": 3}, {}))
    past = {"id": 2024020001, "gameDate": "2024-10-04", "periodDescriptor": {"number": 4, "periodType": "OT"},
            "awayTeam": {"abbrev": "NJD", "score": 4, "sog": 23}, "homeTeam": {"abbrev": "BUF", "score": 3, "sog": 31},
            "summary": {"scoring": [
                {"periodDescriptor": {"number": 1, "periodType": "REG"}, "goals": [{"teamAbbrev": {"default": "NJD"}, "goalModifier": "none"}, {"teamAbbrev": {"default": "NJD"}, "goalModifier": "none"}]},
                {"periodDescriptor": {"number": 2, "periodType": "REG"}, "goals": []},
                {"periodDescriptor": {"number": 3, "periodType": "REG"}, "goals": [{"teamAbbrev": {"default": "BUF"}, "goalModifier": "none"}, {"teamAbbrev": {"default": "BUF"}, "goalModifier": "none"}, {"teamAbbrev": {"default": "BUF"}, "goalModifier": "none"}]},
                {"periodDescriptor": {"number": 4, "periodType": "OT"}, "goals": [{"teamAbbrev": {"default": "NJD"}, "goalModifier": "none"}]}]}}
    pper, pshots, pen, pend = periods_from_landing(past)
    check("ledger: a finished season's page (goal list, no linescore) gives periods, shots and the end",
          pper == {1: (2, 0), 2: (0, 0), 3: (0, 3), "OT": (1, 0)} and pshots == (23, 31) and pen == (0, 0) and pend == "OT")
    land0 = _canned_nhl_landing()
    e0 = ledger_entry({"id": 7, "awayTeam": {"abbrev": "NYR", "score": 2}, "homeTeam": {"abbrev": "BOS", "score": 3}}, land0, "2026-10-06")
    check("ledger: a schedule game without its own date takes the day's", e0["date"] == "2026-10-06" and e0["fa"] == 2)
    mp_csv = ("team,season,name,team,position,situation,games_played,xGoalsFor,xGoalsAgainst,shotsOnGoalFor,goalsFor\n"
              "BOS,2026,BOS,BOS,Team Level,all,4,11.72,11.64,99.0,9.0\n"
              "BOS,2026,BOS,BOS,Team Level,5on5,4,8.0,8.0,70.0,6.0\n"
              "NYR,2026,NYR,NYR,Team Level,all,6,15.0,21.0,180.0,18.0\n"
              "SJS,2026,SJS,SJS,Team Level,all,0,0,0,0,0\n")
    rates, lg = parse_moneypuck_teams(mp_csv)
    check("moneypuck: the 'all' rows per game, and the table's league mean",
          set(rates) == {"BOS", "NYR"} and abs(rates["BOS"]["xgf"] - 2.93) < 1e-9 and abs(rates["NYR"]["xga"] - 3.5) < 1e-9
          and abs(lg - (11.72 + 11.64 + 15.0 + 21.0) / 20.0) < 1e-9)
    check("no linescore -> None", p1_from_landing({}) == (None, None))
    # one hockey game through canned payloads
    nhl_canned = _canned_nhl()
    def fake_nhl(url, tries=3):
        for key, payload in nhl_canned:
            if key in url:
                return payload
        raise RuntimeError("no canned payload for " + url)
    fetch_json = fake_nhl
    try:
        lines2 = []
        gsum = nhl_goalie_summary("20262027")
        row = build_nhl_game(nhl_schedule("2026-10-07")[0], "2026-10-07", "20262027", nhl_team_summary("20262027"), lines2.append, goalie_summary=gsum)
        gr2 = grade_nhl_game(nhl_schedule("2026-10-06")[0], lines2.append)
    finally:
        fetch_json = real
    i = row["inputs"]
    # the context card (14 Oct 2026): the named goalies ranked among the goalies with 100+ shots
    # (Thin Line's 40 shots do not count), the back-to-back label, and the tag on each line
    check("goalie report: every goalie's line by id", gsum[3]["sv"] == 0.921 and gsum[3]["shots"] == 1900 and gsum[2]["name"] == "Jonathan Q")
    ctx = json.loads(i["nhlctx"])
    check("context: the named starters are ranked among the goalies with 100+ shots",
          any(c["t"] == "Jeremy S .921 on 1900 shots, 1st of 4 goalies with 100+ shots." and c["side"] == "home" and c["s"] == "scored" and c["k"] == "goalie" for c in ctx)
          and any(c["t"] == "Jonathan Q .902 on 500 shots, 3rd of 4 goalies with 100+ shots." and c["k"] == "goalie_backup" and "backup rule" in c["tag"] for c in ctx))
    check("context: the back to back is a label", any(c["t"] == "Rangers on a back to back." and c["s"] == "label" for c in ctx))
    check("context: two clubs on the summary is no league to rank in", not any(c["k"] in ("shots", "special") for c in ctx))
    check("context: the printout reads it", any("context: Rangers on a back to back." in l for l in lines2))
    # the ranks, on a synthetic league of twenty clubs: the Bruins allow the most, the Rangers the fewest
    tabs = {"C%02d" % k: {"gf": 2.5 + 0.05 * k, "ga": 2.5 + 0.05 * k, "n": 8, "l10": 5.0 + 0.1 * k, "enc": 0.3, "ens": 0.3, "en_n": 12} for k in range(18)}
    tabs["BOS"] = {"gf": 2.95, "ga": 4.1, "n": 8, "l10": 7.4, "enc": 0.75, "ens": 0.2, "en_n": 12}   # 2.95 scored is 9th of 20: the middle
    tabs["NYR"] = {"gf": 2.1, "ga": 2.2, "n": 8, "l10": 5.1, "enc": 0.3, "ens": 0.3, "en_n": 12}
    sides = [{"nick": "Rangers", "ab": "NYR", "side": "away", "row": None, "pick": None, "backup": False, "rest": "1"},
             {"nick": "Bruins", "ab": "BOS", "side": "home", "row": None, "pick": None, "backup": False, "rest": "1"}]
    cx = nhl_context(sides, {}, None, tabs, {})
    texts = [c["t"] for c in cx]
    check("context: ranks from the ledger table, most and fewest, with the faded tag on scoring rates",
          "Bruins allow 4.10 a game, 1st most in the league (8 games)." in texts and "Rangers allow 2.20 a game, 1st fewest in the league (8 games)." in texts
          and "Rangers score 2.10 a game, 1st fewest in the league (8 games)." in texts
          and all(c["s"] == "faded" and "over-moves" in c["tag"] for c in cx if c["k"] == "rates"))
    check("context: the last ten and the empty-net habit, scored", "Bruins games have averaged 7.4 goals over the last ten, 1st highest in the league." in texts
          and "Bruins concede 0.75 empty-netters a game, 1st most in the league: they trail late." in texts and all(c["s"] == "scored" for c in cx if c["k"] in ("form", "en")))
    check("context: a club in the middle of the league says nothing", not any("Bruins score" in t for t in texts))
    check("context: ordinals and phrases", ordinal(1) == "1st" and ordinal(2) == "2nd" and ordinal(3) == "3rd" and ordinal(4) == "4th" and ordinal(11) == "11th" and ordinal(12) == "12th" and ordinal(13) == "13th" and ordinal(22) == "22nd"
          and ctx_phrase(4, 32, "most", "fewest") == "4th most" and ctx_phrase(29, 32, "most", "fewest") == "4th fewest" and ctx_rank(3.0, [1.0, 2.0, 3.0, 4.0]) == (2, 4) and ctx_rank(3.0, [1.0, 2.0, 3.0, 4.0], False) == (3, 4))
    check("context: fewer than sixteen clubs ranks nothing; the top and bottom eight of 32 are notable",
          not ctx_notable(1, 10) and ctx_notable(1, 16) and ctx_notable(8, 32) and not ctx_notable(9, 32) and not ctx_notable(24, 32) and ctx_notable(25, 32))
    led_t = nhl_ledger_tables([{"date": "2026-10-01", "home": "BOS", "away": "NYR", "fa": 2, "fh": 5, "ena": 0, "enh": 1, "id": 1},
                               {"date": "2026-10-03", "home": "NYR", "away": "BOS", "fa": 1, "fh": 3, "ena": 0, "enh": 0, "id": 2},
                               {"date": "2026-10-09", "home": "NYR", "away": "BOS", "fa": 9, "fh": 9, "ena": 0, "enh": 0, "id": 3}], "2026-10-07")
    check("context: the ledger table, per club before the date", led_t["BOS"]["gf"] == 3.0 and led_t["BOS"]["ga"] == 2.5 and led_t["BOS"]["n"] == 2 and led_t["NYR"]["l10"] == 5.5
          and led_t["BOS"]["ens"] == 0.5 and led_t["NYR"]["enc"] == 0.5 and led_t["NYR"]["en_n"] == 2)
    check("nhl teams", row["away"] == "Rangers" and row["home"] == "Bruins" and row["sport"] == "NHL")
    check("nhl team rates", i["asf"] == "31.2" and i["hsf"] == "33.4" and i["app"] == "22.1" and i["hpk"] == "78.1")
    # the Rangers are on a back to back and Igor started yesterday, so the slate names the backup
    # Jonathan Q: .902 on 500 this season plus half of .910 on 1,000 last season = .906 on 1,000.
    # Jeremy S: .921 on 1,900 plus half of .915 on 2,000 (two clubs, summed) = .919 on 2,900.
    check("nhl goalies: likely starters, this season blended with half of last",
          row["starters"] == {"away": "Jonathan Q", "home": "Jeremy S"} and i["agsv"] == "0.906" and i["agsh"] == "1000" and i["hgsv"] == "0.919" and i["hgsh"] == "2900")
    check("nhl goalies: the printout shows both halves", any("this season 0.902 on 500; last season 0.910 on 1000, at half" in l for l in lines2))
    pk = json.loads(i["ngoalies"])
    check("nhl goalies: the picker lists every goalie on each club with his line, starts and the club's starts",
          [x["n"] for x in pk["away"]] == ["Igor S", "Jonathan Q"] and pk["away"][1]["sv"] == 0.906 and pk["away"][1]["sh"] == 1000 and pk["away"][1]["gs"] == 17 and pk["away"][0]["cs"] == 64 and pk["home"][0]["n"] == "Jeremy S" and pk["home"][0]["ls"] is False)
    check("nhl goalies: the named starter's name rides on the row", i["agname"] == "Jonathan Q" and i["hgname"] == "Jeremy S")
    check("nhl grade: who started in net, from the box score", gr2.get("starters") == {"away": "I. S", "home": "J. S"})
    check("nhl goalies: a goalie with no last season keeps his own line", any(x["name"] == "Igor S" and x["shots"] == 1400 and x.get("prior") is None for x in row["goalies"]["away"]))
    check("nhl goalies: the blend is noted", any("blend this season with half of last season" in n for n in row["notes"]))
    fa = row["form"]["away"]
    check("nhl form: the last five finals, oldest first, with shots and the starter",
          len(fa) == 5 and fa[-1]["date"] == "2026-10-06" and fa[0]["date"] == "2026-09-26" and fa[-1]["sf"] == 31 and fa[-1]["sa"] == 28 and fa[-1]["goalie"] == "I. S" and fa[-1]["opp"] == "Bruins")
    check("nhl form: rides in the inputs as JSON", json.loads(i["nhlform"])["home"][-1]["date"] == "2026-10-04")
    check("nhl form: the first period rides along (NYR away, 1-0 after one)", fa[-1]["p1f"] == 1 and fa[-1]["p1a"] == 0)
    check("nhl form: the printout reads it", any("last five:" in l and "I. S" in l for l in lines2))
    check("nhl rest and last ten", i["arest"] == "0" and i["hrest"] == "2" and i["al10"] == "5.9" and i["hl10"] == "6.4")
    # the Rangers scored total-2 in every fake final (44 over 11), the Bruins 48 over 11; both allowed 2 a game
    check("nhl scoring rates: goals for and against per game over the season's finals, with the games behind them",
          i["agf"] == "4.00" and i["aga"] == "2.00" and i["hgf"] == "4.36" and i["hga"] == "2.00" and i["angp"] == "11" and i["hngp"] == "11" and i["lgg"] == "")
    check("nhl scoring rates: the league's goals a game from the ledger, twenty finals in",
          nhl_league_gpg([{"fa": 2, "fh": 3, "date": "2026-10-01"}] * 25, "2026-10-07") == 5.0 and nhl_league_gpg([{"fa": 2, "fh": 3, "date": "2026-10-01"}] * 5, "2026-10-07") is None)
    # empty-net habits from the ledger: the Rangers, away in every game, conceded the home side's empty-netter each night
    en_led = [{"home": "BOS", "away": "NYR", "ena": 0, "enh": 1, "date": "2026-10-01"}] * 12 + [{"home": "BOS", "away": "NYR", "ena": 1, "enh": 0, "date": "2026-10-09"}]
    check("nhl empty-net habits: conceded and scored per game to date, games after the date left out",
          nhl_en_rates(en_led, "NYR", "2026-10-07") == (1.0, 0.0, 12) and nhl_en_rates(en_led, "BOS", "2026-10-07") == (0.0, 1.0, 12) and nhl_en_rates(en_led, "SJS", "2026-10-07") == (None, None, 0))
    check("nhl head to head", i["h2h"] == "5.5" and i["h2hn"] == "2")
    check("nhl: the back-to-back side gets the rested goalie", any("did not start yesterday" in n for n in row["notes"]))
    # Jonathan Q has 17 of the Rangers' 64 starts (27%): the backup. Jeremy S has 60 of 71: not.
    check("nhl backup: the away starter is flagged, the home one is not", i["agbk"] is True and i["hgbk"] is False)
    check("nhl backup: noted with the share", any("Jonathan Q is the BACKUP (17 of the club's 64 starts)" in n for n in row["notes"]))
    check("nhl backup: last season's lines never qualify", not nhl_is_backup({"gs": 2, "season": "20252026"}, [{"gs": 2, "season": "20252026"}, {"gs": 60, "season": "20252026"}]))
    check("nhl backup: under ten club starts, no flag", not nhl_is_backup({"gs": 1}, [{"gs": 1}, {"gs": 7}]))
    check("nhl: never confirmed", all("NOT confirmed" in n for n in row["notes"] if "likely starter" in n))
    # the goalie lineups (19 Oct 2026): RotoWire names the goalie and his status, CBS the depth chart and the news
    rw_date, rw = parse_rotowire_goalies(_canned_rotowire())
    check("rotowire: the page's date, each club's goalie with his status and opponent, the tools box skipped",
          rw_date == "October 7, 2026" and rw["Rangers"] == {"name": "I. S", "status": "confirmed", "opp": "Bruins", "home": False}
          and rw["Bruins"]["name"] == "Jeremy S" and rw["Bruins"]["status"] == "expected" and rw["Bruins"]["home"] is True and len(rw) == 2)
    check("rotowire: the date line to ISO", _rw_date_iso("October 7, 2026") == "2026-10-07" and _rw_date_iso("") is None)
    cbs = parse_cbs_goalies(_canned_cbs())
    check("cbs: starter, backup, reserves and the tooltip by name, CBS's codes mapped to the league's",
          cbs["NYR"]["starter"] == "Igor S" and cbs["NYR"]["backup"] == "Jonathan Q" and cbs["NYR"]["reserves"] == [] and cbs["CBJ"]["starter"] == "Jet G"
          and cbs["NYR"]["news"]["Igor S"] == "Rangers' Igor S: First goalie off Wednesday" and cbs["BOS"]["reserves"] == ["Joonas K"]
          and cbs["BOS"]["news"]["Joonas K"] == "Lower Body: IR. Expected to be out until at least Oct 20" and set(cbs) == {"NYR", "BOS", "CBJ"})
    check("goalie names: an initial and a surname meet the club page's full name, accents and hyphens aside",
          nhl_goalie_match("A. Vasilevskiy", [{"name": "Andrei Vasilevskiy"}, {"name": "Dennis Hildeby"}])["name"] == "Andrei Vasilevskiy"
          and nhl_goalie_match("Ukko-Pekka Luukkonen", [{"name": "Ukko-Pekka Luukkonen"}])["name"] == "Ukko-Pekka Luukkonen"
          and nhl_goalie_match("J. Smith", [{"name": "Alex Smith"}, {"name": "Jo Smith"}])["name"] == "Jo Smith"
          and nhl_goalie_match("Nobody", [{"name": "Igor S"}]) is None and _name_key("Jesper Wallstedt") == ("j", "wallstedt") and _name_key("Montembeault") == ("", "montembeault"))
    check("backup source: the starts rule first, CBS's depth chart under ten club starts, nothing otherwise",
          nhl_backup_source({"name": "Jonathan Q", "gs": 17}, [{"name": "Igor S", "gs": 47}, {"name": "Jonathan Q", "gs": 17}], None) == "starts"
          and nhl_backup_source({"name": "Jonathan Q", "gs": 1}, [{"name": "Igor S", "gs": 5}, {"name": "Jonathan Q", "gs": 1}], {"backup": "Jonathan Q"}) == "cbs"
          and nhl_backup_source({"name": "Igor S", "gs": 5}, [{"name": "Igor S", "gs": 5}, {"name": "Jonathan Q", "gs": 1}], {"backup": "Jonathan Q"}) is None
          and nhl_backup_source({"name": "Jonathan Q", "gs": 1}, [{"name": "Igor S", "gs": 5}, {"name": "Jonathan Q", "gs": 1}], None) is None
          and nhl_backup_source({"name": "Jonathan Q", "gs": 3}, [{"name": "Igor S", "gs": 20}, {"name": "Jonathan Q", "gs": 3}], {"backup": "Igor S"}) == "starts")
    fetch_json = fake_nhl
    try:
        lines3 = []
        row3 = build_nhl_game(nhl_schedule("2026-10-07")[0], "2026-10-07", "20262027", nhl_team_summary("20262027"), lines3.append, goalie_summary=gsum, lineups={"rw": rw, "cbs": cbs})
    finally:
        fetch_json = real
    i3 = row3["inputs"]
    check("lineups: RotoWire's confirmed goalie replaces the slate's back-to-back guess, his line follows and the Confirmed box is ticked",
          i3["agname"] == "Igor S" and i3["agsv"] == "0.912" and i3["agsh"] == "1400" and i3["agconf"] is True and i3["agbk"] is False and row3["starters"]["away"] == "Igor S"
          and any("Rangers starter: Igor S, CONFIRMED on RotoWire. The Confirmed box is ticked." in n for n in row3["notes"]))
    check("lineups: an expected start is said to be expected and its box stays unticked",
          i3["hgname"] == "Jeremy S" and i3["hgconf"] is False and any("Bruins likely starter: Jeremy S, EXPECTED on RotoWire, not yet confirmed" in n for n in row3["notes"]))
    check("lineups: CBS's blurb on the named goalie and the injured reserve ride in the notes",
          any(n == "CBS on Igor S: Rangers' Igor S: First goalie off Wednesday" for n in row3["notes"])
          and any("Bruins: Joonas K is on CBS's reserve list (Lower Body: IR. Expected to be out until at least Oct 20)." in n for n in row3["notes"]))
    check("lineups: the printout names the source", any("[RotoWire: confirmed]" in l for l in lines3) and any("[RotoWire: expected]" in l for l in lines3))
    fetch_json = fake_nhl
    try:
        row4 = build_nhl_game(nhl_schedule("2026-10-07")[0], "2026-10-07", "20262027", nhl_team_summary("20262027"), lambda s: None, goalie_summary=gsum,
                              lineups={"rw": {"Rangers": {"name": "Call Up", "status": "confirmed", "opp": "Bruins", "home": False}}, "cbs": {}})
    finally:
        fetch_json = real
    check("lineups: a goalie RotoWire names who is not on the club page leaves the guess and says so",
          row4["inputs"]["agname"] == "Jonathan Q" and row4["inputs"]["agconf"] is False
          and any("RotoWire names Call Up in net for the Rangers (confirmed), who is not on the club's goalie page" in n for n in row4["notes"]))
    check("lineups: the boxes start False on every row, so the sheet reads a boolean either way", i["agconf"] is False and i["hgconf"] is False)
    # the player props (19 Oct 2026): the lines in The Odds API's shape, the defence table, the logs, the projection
    ev_doc = {"id": "e1", "bookmakers": [
        {"key": "draftkings", "markets": [{"key": "player_points", "outcomes": [{"name": "Over", "description": "Luka Dončić", "price": -115, "point": 31.5}, {"name": "Under", "description": "Luka Dončić", "price": -105, "point": 31.5}]}]},
        {"key": "fanatics", "markets": [
            {"key": "player_points", "outcomes": [{"name": "Over", "description": "Luka Dončić", "price": -110, "point": 30.5}, {"name": "Under", "description": "Luka Dončić", "price": -110, "point": 30.5},
                                                  {"name": "Over", "description": "Luka Dončić", "price": 150, "point": 35.5}, {"name": "Under", "description": "Luka Dončić", "price": -190, "point": 35.5},
                                                  {"name": "Over", "description": "Bench Guy", "price": -110, "point": 8.5}]},
            {"key": "player_rebounds", "outcomes": []},
            {"key": "player_first_basket", "outcomes": [{"name": "Luka Dončić", "price": 600}]}]},
        {"key": "fanduel", "markets": [{"key": "player_rebounds", "outcomes": [{"name": "Over", "description": "Luka Dončić", "price": -120, "point": 8.5}, {"name": "Under", "description": "Luka Dončić", "price": 100, "point": 8.5}]}]}]}
    pp = odds_event_props(ev_doc, ODDS_BOOKS)
    check("props: the carded book's main line first, the alternates left, a one-sided line left, the other markets ignored",
          [(x["name"], x["mk"], x["line"], x["op"], x["up"], x["book"]) for x in pp] == [("Luka Dončić", "pts", 30.5, -110, -110, "fanatics"), ("Luka Dončić", "reb", 8.5, -120, 100, "fanduel")]
          and pp[0]["books"]["draftkings"] == [31.5, -115, -105] and "fanatics" not in pp[1]["books"])
    dvp_html = ('<table id="GridView2"><tr><th>Sort: Position</th><th>Sort: Team</th><th>Sort: PTS</th><th>Sort: REB</th></tr><tr><td>PG</td><td>OKC &nbsp;&nbsp; 3</td><td>21.6 &nbsp;&nbsp; 28</td><td>6.3 &nbsp;&nbsp; 27</td></tr></table>'
                '<table id="GridView1"><tr><th>Sort: Position</th><th>Sort: Team</th><th>Sort: PTS</th><th>Sort: FG%</th><th>Sort: 3PM</th><th>Sort: REB</th><th>Sort: AST</th></tr>'
                '<tr><td>PG</td><td><a>NY</a> &nbsp;&nbsp; 6</td><td>21.9 &nbsp;&nbsp; 34</td><td>42.8 &nbsp;&nbsp; 7</td><td>3.0 &nbsp;&nbsp; 104</td><td>5.6 &nbsp;&nbsp; 4</td><td>8.4 &nbsp;&nbsp; 135</td></tr>'
                '<tr><td>PG</td><td>GS &nbsp;&nbsp; 150</td><td>26.1 &nbsp;&nbsp; 149</td><td>47.0 &nbsp;&nbsp; 83</td><td>3.9 &nbsp;&nbsp; 150</td><td>6.5 &nbsp;&nbsp; 35</td><td>8.6 &nbsp;&nbsp; 139</td></tr>'
                '<tr><td>C</td><td>GS &nbsp;&nbsp; 10</td><td>24.0 &nbsp;&nbsp; 50</td><td>50.0 &nbsp;&nbsp; 90</td><td>0.5 &nbsp;&nbsp; 10</td><td>12.0 &nbsp;&nbsp; 100</td><td>3.0 &nbsp;&nbsp; 20</td></tr></table>')
    dv = parse_hashtag_dvp(dvp_html)
    means = props_dvp_means(dv)
    check("props: the defence table from the one table with every position, the site's codes mapped to the league's, value and rank, the league mean per position",
          dv[("PG", "NYK")]["pts"] == (21.9, 34) and dv[("PG", "GSW")]["tpm"] == (3.9, 150) and dv[("C", "GSW")]["reb"] == (12.0, 100) and ("PG", "OKC") not in dv
          and abs(means[("PG", "pts")] - 24.0) < 1e-9 and means[("C", "ast")] == 3.0)

    def pline(pid, name, st, mins, pts, reb, ast, tpm, pos="PG"):
        return nba_player_line(pid, name, st, mins, pts, 0, reb, ast, tpm, 20, 8, 3, 1, 0, 10, 7, pos)
    this_games = [{"id": "g%d" % k, "date": "2026-10-%02d" % (10 + k), "away": "DAL", "home": "LAL", "detail": True,
                   "pa": [pline("11", "Luka Doncic", 1, m_, p_, r_, a_, t_), pline("22", "Kyrie Irving", 1, 30.0, 20, 4, 5, 2)], "ph": [pline("44", "LeBron James", 1, 35.0, 25, 7, 8, 2, "SF")]}
                  for k, (m_, p_, r_, a_, t_) in enumerate([(36.0, 30, 8, 9, 4), (34.0, 28, 7, 8, 3), (38.0, 35, 9, 10, 5)])]
    last_games = [{"id": "h%d" % k, "date": "2026-01-%02d" % (10 + k), "away": "LAL", "home": "DAL", "detail": True, "ph": [pline("11", "Luka Doncic", 1, 35.0, 30, 8, 8, 4)], "pa": [pline("44", "LeBron James", 1, 35.0, 25, 7, 8, 2, "SF")]} for k in range(2)]
    lt, ll = nba_player_logs(this_games), nba_player_logs(last_games)
    check("props: the game logs by id, oldest first, with the club, the position and the stats",
          lt["11"]["team"] == "DAL" and lt["11"]["pos"] == "PG" and len(lt["11"]["g"]) == 3 and lt["11"]["g"][-1]["pts"] == 35 and lt["11"]["g"][0]["home"] is False and ll["11"]["g"][0]["home"] is True and lt["44"]["pos"] == "SF")
    # what the box says about one of his last games (26 Oct 2026): a regular back, a blowout, his shots and shooting against his season's
    wg = []
    for k in range(9):
        pa = [nba_player_line("11", "Luka Doncic", 1, 31.0 if k == 8 else 36.0, 10 if k == 8 else 30, 0, 8, 9, 4, 8 if k == 8 else 20, 2 if k == 8 else 8, 3, 1, 0, 2 if k == 8 else 10, 2 if k == 8 else 7, "PG")]
        if k != 7:
            pa.append(nba_player_line("22", "Kyrie Irving", 1, 30.0, 20, 0, 4, 5, 2, 15, 4, 2, 1, 0, 7, 3, "SG"))
        wg.append({"id": "w%d" % k, "date": "2026-11-%02d" % (1 + k), "away": "DAL", "home": "LAL", "fa": 100 if k == 8 else 115, "fh": 121 if k == 8 else 110, "pace": 93.0 if k == 8 else 100.0, "detail": True,
                   "pa": pa, "ph": [nba_player_line("44", "LeBron James", 1, 35.0, 25, 0, 7, 8, 2, 18, 6, 3, 1, 1, 9, 5, "SF")]})
    lw = nba_player_logs(wg)["11"]["g"]
    # the tries (7 Nov 2026): the ledger line keeps the three-point attempts last, the log carries them, the line beside the box reads the market's own kind first
    wt = [{"id": "t%d" % k, "date": "2026-11-%02d" % (10 + k), "away": "DAL", "home": "LAL", "fa": 110, "fh": 105, "pace": 100.0, "detail": True,
           "pa": [nba_player_line("11", "Luka Doncic", 1, 36.0, 30, 0, 8, 9, 2 if k == 4 else 4, 20, 8, 3, 1, 0, 10, 7, "PG", 6 if k == 4 else 9)],
           "ph": [nba_player_line("44", "LeBron James", 1, 35.0, 25, 0, 7, 8, 2, 18, 6, 3, 1, 1, 9, 5, "SF")]} for k in range(5)]
    lt2 = nba_player_logs(wt)["11"]["g"]
    old17 = nba_player_dict(nba_player_line("11", "Luka Doncic", 1, 36.0, 30, 0, 8, 9, 4, 20, 8, 3, 1, 0, 10, 7, "PG")[:17])
    check("props: the tries (7 Nov 2026): the ledger line is 18 long with the three-point tries last, a 17-long line from before reads them as None and still full, the log carries them, and the line beside the box reads the market's own kind first with his usual at those minutes, says when the ledger has no tries for a game, and reads nothing without a box",
          len(nba_player_line("1", "x", 1, 30, 10, 0, tpa=5)) == 18 and nba_player_line("1", "x", 1, 30, 10, 0, tpa="5")[-1] == 5 and nba_player_line("1", "x", 1, 30, 10, 0)[-1] is None and old17["tpa"] is None and old17["full"] is True
          and lt2[-1]["tpa"] == 6 and lt2[0]["tpa"] == 9 and lw[-1].get("tpa") is None
          and props_game_tries(lt2[-1], lt2, "tpm") == "tries: 2 of 6 from three (his usual 8.4 at those minutes) · 20 from the floor · 7 of 8 from the line"
          and props_game_tries(lt2[-1], lt2, "pts") == "tries: 20 from the floor (his usual 20 at those minutes) · 2 of 6 from three · 7 of 8 from the line"
          and props_game_tries(lt2[-1], lt2, "ast") == props_game_tries(lt2[-1], lt2, "pts")
          and props_game_tries(lw[-1], lw, "tpm") == "tries: 4 from three, the tries not in the ledger for this game · 8 from the floor · 2 of 2 from the line"
          and props_game_tries({"min": 30, "full": False}, lw, "pts") == "" and props_game_tries(None, lw, "pts") == "")
    check("props: the line behind one of his last games: the regulars back or out and the blowout first, then what stood out by its size, then the plain box and the margin, five at most, and a game with nothing to compare against still reads its box",
          props_game_factors(lw[-1], lw, "pts", 100.0) == ["Kyrie Irving back (30 mpg, the lift gone)", "lost by 21, a blowout", "9 shots, 10 under his usual at those minutes", "2 of 8 from the floor, cold (his season 49%)", "31 min, 4 under his usual 35"]
          and props_game_factors(lw[-2], lw, "pts", 100.0) == ["Kyrie Irving out (30 mpg, a lift for him)", "36 min (his usual 35)", "24 shots (his usual 22 at those minutes)", "10 of 20 from the floor", "won by 5"]
          and props_game_factors(lw[-1], lw[-2:], "pts") == ["Kyrie Irving back (30 mpg, the lift gone)", "lost by 21, a blowout", "31 min", "9 shots", "2 of 8 from the floor"]
          and props_game_factors(lw[-1], lw, "reb", 100.0) == ["Kyrie Irving back (30 mpg)", "lost by 21, a blowout", "31 min, 4 under his usual 35", "8 of the club's 12 rebounds (his usual 69%)", "a slow game, 93 possessions against their usual 99"]
          and lw[-1]["treb"] == 12 and lw[-1]["tast"] == 14 and lw[-2]["treb"] == 8 and lw[-1].get("grab") is None
          and lw[-1]["mg"] == -21 and lw[-1]["pace"] == 93.0 and lw[-1]["out"] == [] and lw[-1]["back"] == [["Kyrie Irving", 30.0]] and lw[-2]["out"] == [["Kyrie Irving", 30.0]] and lw[0].get("out") is None)
    # early in a season (26 Oct 2026): last season's minutes name the regulars, and the game's own injury list names who sat
    early = [{"id": "e%d" % k, "date": "2026-10-%02d" % (22 + k), "away": "DAL", "home": "LAL", "fa": 110, "fh": 105, "pace": 100.0, "detail": True,
              "pa": [nba_player_line("11", "Luka Doncic", 1, 36.0, 30, 0, 8, 9, 4, 20, 8, 3, 1, 0, 10, 7, "PG")] + ([] if k == 1 else [nba_player_line("22", "Kyrie Irving", 1, 30.0, 20, 0, 4, 5, 2, 15, 4, 2, 1, 0, 7, 3, "SG")]),
              "oa": [["22", "Kyrie Irving", "Out - Knee"]] if k == 1 else [], "ph": [nba_player_line("44", "LeBron James", 1, 35.0, 25, 0, 7, 8, 2, 18, 6, 3, 1, 1, 9, 5, "SF")]} for k in range(3)]
    # a teammate who took the rebounds (27 Oct 2026): Kyrie grabs 10 against his usual 4 in the last game, and Luka's share falls
    wg2 = [dict(x) for x in wg]
    wg2[-1] = dict(wg2[-1], pa=[nba_player_line("11", "Luka Doncic", 1, 31.0, 10, 0, 4, 9, 4, 8, 2, 3, 1, 0, 2, 2, "PG"), nba_player_line("22", "Kyrie Irving", 1, 30.0, 20, 0, 10, 5, 2, 15, 4, 2, 1, 0, 7, 3, "SG")])
    lw2 = nba_player_logs(wg2)["11"]["g"]
    check("props: the club's rebounds and who took them: his share against his usual, and the teammate three or more over his own usual, named",
          lw2[-1].get("grab") == ["Kyrie Irving", 10, 4.0] and props_game_factors(lw2[-1], lw2, "reb", 100.0)[:5] == ["Kyrie Irving back (30 mpg)", "lost by 21, a blowout", "Kyrie Irving took 10 (his usual 4)", "4 of the club's 14 rebounds, 29% (his usual 64%)", "31 min, 4 under his usual 35"]
          and "Kyrie Irving took 10 (his usual 4)" in props_game_factors(lw2[-1], lw2, "pra", 100.0) and not any("took" in t for t in props_game_factors(lw2[-1], lw2, "pts", 100.0))
          and props_game_factors(lw2[-1], lw2, "pra", 100.0)[0] == "10 pts + 4 reb + 9 ast = 23" and len(props_game_factors(lw2[-1], lw2, "pra", 100.0)) == 6 and not any("pts +" in t for t in props_game_factors(lw2[-1], lw2, "pts", 100.0))
          and props_game_factors(lw2[-1], lw2, "pr", 100.0)[0] == "10 pts + 4 reb = 14" and "Kyrie Irving took 10 (his usual 4)" in props_game_factors(lw2[-1], lw2, "pr", 100.0) and props_game_factors(lw2[-1], lw2, "ra", 100.0)[0] == "4 reb + 9 ast = 13"
          and not any("shots" in t for t in props_game_factors(lw2[-1], lw2, "ra", 100.0)) and any("shots" in t for t in props_game_factors(lw2[-1], lw2, "pa", 100.0)))
    check("props: the combination markets (27 Oct 2026): the stat from the log, and every market has its sigma, centre, usage, role, out, defence and matchup constants",
          props_stat({"full": True, "pts": 20, "reb": 8, "ast": 5}, "pr") == 28 and props_stat({"full": True, "pts": 20, "reb": 8, "ast": 5}, "pa") == 25 and props_stat({"full": True, "pts": 20, "reb": 8, "ast": 5}, "ra") == 13
          and props_stat({"full": False, "pts": 20}, "pr") is None and [m for m, _a, _l in PROPS_MARKETS] == ["pts", "reb", "ast", "tpm", "pra", "pr", "pa", "ra"]
          and all(m in d for m, _a, _l in PROPS_MARKETS for d in (PROPS_SD_K, PROPS_MEDIAN_SHIFT, PROPS_MEDIAN_OVER, PROPS_USAGE_SD, PROPS_ROLE_SD["starter"], PROPS_ROLE_SD["bench"], PROPS_OUT_RATE_PER30, PROPS_DVP_WEIGHT, PROPS_MATCH_ALPHA)))
    prior_e = nba_player_logs([{"id": "p%d" % k, "date": "2026-01-%02d" % (1 + k), "away": "DAL", "home": "LAL", "detail": True, "pa": [nba_player_line("22", "Kyrie Irving", 1, 31.0, 22, 0, 4, 5, 2, 15, 4, 2, 1, 0, 7, 3, "SG")], "ph": []} for k in range(12)])
    le = nba_player_logs(early, prior_logs=prior_e)["11"]["g"]
    check("props: early in the season last season's minutes name the regulars and the game's own injury list says who sat, so a line reads from the first week",
          nba_prior_mpg(prior_e) == {("DAL", "22"): ("Kyrie Irving", 31.0)} and le[1]["out"] == [["Kyrie Irving", 31.0]] and le[2]["back"] == [["Kyrie Irving", 31.0]] and le[0].get("out") is None
          and props_game_factors(le[1], le, "pts", 100.0, prior_e["22"]["g"])[0] == "Kyrie Irving out (31 mpg, a lift for him)" and nba_player_logs(early)["11"]["g"][1].get("out") is None)
    pr_ = props_rate(lt["11"]["g"], ll["11"]["g"], "pts")
    check("props: the rate blends this season with last season's at a quarter of its minutes, never more than this season's own (6 Nov 2026)", abs(pr_["rate"] * 36 - 30.98) < 0.01 and pr_["m_this"] == 108 and pr_["w"] == 17.5 and abs(pr_["prior"] * 36 - 30.857) < 0.01
          and PROPS_PRIOR_SHARE == 0.25 and props_rate([{"min": 50, "pts": 25}], [{"min": 500, "pts": 300}] * 4, "pts")["w"] == 50 and abs(props_rate([{"min": 50, "pts": 25}], [{"min": 500, "pts": 300}] * 4, "pts")["rate"] - 0.55) < 1e-9   # 2,000 minutes last season at a quarter would weigh 250; capped at his 50
          and props_rate([{"min": 50, "pts": 25}], [{"min": 100, "pts": 60}], "pts")["w"] == 25
          and props_rate([], [], "pts") is None and props_rate(lt["11"]["g"], ll["11"]["g"], "pra")["n_this"] == 3)
    pm_ = props_minutes(lt["11"]["g"], ll["11"]["g"])
    # the minutes read (the second pass, 13 Nov 2026): his last ten, each game back three quarters of the one after it
    read_x = (0.5625 * 36.0 + 0.75 * 34.0 + 38.0) / 2.3125   # 36.22: his 36, 34 and 38 minutes, where the mean says 36.0
    mins_p_x = read_x + 0.50 * (36.0 - read_x)               # 36.11: his season's mean 36.0, half the gap back for a man who started all of his games
    mins_x = 36.0 + 0.5 * (mins_p_x - 36.0)                  # 36.05: the top of the minutes, every minute over 36 read at half

    def sg_(mins, sts):
        return [{"min": float(a), "st": int(b)} for a, b in zip(mins, sts)]

    def sm_(mins, sts):
        m_ = props_minutes(sg_(mins, sts), None)
        return round(m_["proj"], 2), (m_["short"] or {}).get("how")

    def wm_(mins, w5=None):   # the read by hand: the minutes oldest first, what each of them counts for beside its place
        ws = [0.75 ** (len(mins) - 1 - i) * (w5[i] if w5 else 1.0) for i in range(len(mins))]
        return sum(a * b for a, b in zip(ws, mins)) / sum(ws)
    check("props: the minutes are his last ten games this season, each game back counting three quarters of the one after it (the second pass, 13 Nov 2026), else last season's whole-season mean",
          abs(pm_["proj"] - read_x) < 1e-9 and abs(read_x - 36.2162) < 1e-4 and pm_["n"] == 3 and pm_["starts"] == 3 and pm_["n5"] == 3 and pm_["last_season"] is False and pm_["season"] == 36.0 and pm_["w"] == [0.5625, 0.75, 1.0]
          and abs(props_minutes(sg_([20, 30, 40], "111"), None)["proj"] - (0.5625 * 20 + 0.75 * 30 + 40) / 2.3125) < 1e-9 and abs((0.5625 * 20 + 0.75 * 30 + 40) / 2.3125 - 31.8919) < 1e-4   # where the mean says 30
          and abs(props_minutes(sg_([40, 40] + [20] * 10, "1" * 12), None)["proj"] - 20.0) < 1e-9 and props_minutes(sg_([40, 40] + [20] * 10, "1" * 12), None)["n"] == 10   # the eleventh game back is not read
          and abs(sum(props_minutes(sg_([20] * 12, "1" * 12), None)["w"]) - (1 - 0.75 ** 10) / 0.25) < 1e-9
          and abs(props_minutes(sg_([10] * 5 + [30] * 5, "0" * 10), None)["proj"] - (10 * (0.75 ** 5 - 0.75 ** 10) + 30 * (1 - 0.75 ** 5)) / (1 - 0.75 ** 10)) < 1e-9   # 26.2: the last five carry four fifths of the say
          and abs((10 * (0.75 ** 5 - 0.75 ** 10) + 30 * (1 - 0.75 ** 5)) / (1 - 0.75 ** 10) - 26.1642) < 1e-4
          and props_minutes(sg_([10] * 5 + [30] * 5, "0000011111"), None)["starts"] == 5 and props_minutes(sg_([10] * 5 + [30] * 5, "1111100000"), None)["starts"] == 0   # his starts are counted over the last five
          and props_minutes(sg_([10] * 5 + [30] * 5, "0000011111"), None)["n5"] == 5 and abs(props_minutes(sg_([10] * 5 + [30] * 5, "0" * 10), None)["season"] - 20.0) < 1e-9
          and PROPS_READ_N == 10 and PROPS_READ_DECAY == 0.75
          and props_minutes([], ll["11"]["g"]) == {"proj": 35.0, "n": 2, "season": None, "starts": 2, "last_season": True} and props_minutes([], []) is None)
    # a short game in the five (13 Nov 2026): set aside for a starter (half a game when it was his last, the second pass), half a game for another man on the rise
    check("props: a starter's short game three or more back is left out of his minutes, counted as three tenths of a game two back, and the same when it was his last and the only one (the second pass, 13 Nov 2026)",
          sm_([30, 31, 7, 29, 30], "11111") == (29.87, "out") and abs(wm_([30, 31, 7, 29, 30], [1, 1, 0, 1, 1]) - 74.3203125 / 2.48828125) < 1e-9 and round(74.3203125 / 2.48828125, 2) == 29.87
          and sm_([30, 31, 29, 7, 30], "11111") == (27.9, "half2") and round(wm_([30, 31, 29, 7, 30], [1, 1, 1, 0.3, 1]), 2) == 27.9
          and sm_([30, 31, 29, 30, 7], "11111") == (27.0, "last") and round(wm_([30, 31, 29, 30, 7], [1, 1, 1, 1, 0.3]), 2) == 27.0 and round(wm_([30, 31, 29, 30, 7]), 2) == 22.41   # the read with it in full: 22.4
          and sm_([8, 30, 9, 31, 32], "11111") == (31.27, "out") and round(wm_([8, 30, 9, 31, 32], [0, 1, 0, 1, 1]), 2) == 31.27
          and sm_([7, 19, 19, 28, 31], "11111") == (25.86, "out") and round(wm_([7, 19, 19, 28, 31], [0, 1, 1, 1, 1]), 2) == 25.86
          and sm_([30, 16, 29, 30, 31], "11111") == (28.21, None) and round(wm_([30, 16, 29, 30, 31]), 2) == 28.21    # 16 is over half the median of the five: not a short game
          and sm_([30, 7, 29, 30], "1111") == (24.99, None) and round(wm_([30, 7, 29, 30]), 2) == 24.99              # under five games: every game as it is
          and sm_([30, 31, 7, 8, 30], "11111") == (20.49, None) and round(wm_([30, 31, 7, 8, 30]), 2) == 20.49        # two short games, one of them his second last: left alone
          and sm_([30, 31, 29, 7, 8], "11111") == (round(wm_([30, 31, 29, 7, 8]), 2), None)                           # his last two both short: left alone
          # the short game is looked for in his last five, whatever stands behind them; the games before the five count as they are
          and sm_([33, 34, 35, 36, 37, 30, 31, 7, 29, 30], "1" * 10) == (round(wm_([33, 34, 35, 36, 37, 30, 31, 7, 29, 30], [1, 1, 1, 1, 1, 1, 1, 0, 1, 1]), 2), "out")
          and sm_([33, 34, 7, 36, 37, 30, 31, 29, 29, 30], "1" * 10) == (round(wm_([33, 34, 7, 36, 37, 30, 31, 29, 29, 30]), 2), None)
          and props_minutes(sg_([30, 31, 29, 30, 7], "11111"), None)["short"] == {"how": "last", "min": [7.0], "mean": 22.4, "rise": -6.9}
          and pm_["short"] is None and PROPS_SHORT_LAST == 0.3)
    check("props: another man's old short game counts as three tenths of a game only when his last two run 3 or more above the five (13 Nov 2026; half a game to the second pass); his short last game is left in",
          sm_([7, 19, 19, 28, 31], "00011") == (25.22, "half") and round(wm_([7, 19, 19, 28, 31], [0.3, 1, 1, 1, 1]), 2) == 25.22
          and sm_([20, 8, 21, 24, 25], "00000") == (22.56, "half") and round(wm_([20, 8, 21, 24, 25], [1, 0.3, 1, 1, 1]), 2) == 22.56
          and sm_([20, 8, 21, 20, 19], "00000") == (18.2, None) and round(wm_([20, 8, 21, 20, 19]), 2) == 18.2
          and sm_([20, 21, 22, 8, 23], "00000") == (18.54, None) and sm_([20, 21, 22, 23, 8], "01111") == (17.31, None) and round(wm_([20, 21, 22, 23, 8]), 2) == 17.31
          and props_minutes(sg_([7, 19, 19, 28, 31], "00011"), None)["short"] == {"how": "half", "min": [7.0], "mean": 23.9, "rise": 8.7}   # the same games untouched say 23.9; his last two 8.7 above the plain mean of the five (20.8)
          and props_minutes(sg_([20, 8, 21, 21.3, 21.3], "00000"), None)["short"] is None            # his last two 2.98 above the five: under the rise
          and props_minutes(sg_([20, 8, 21, 21.4, 21.4], "00000"), None)["short"]["how"] == "half"   # 3.04 above: on it
          and props_short_game(sg_([30, 31, 7, 29, 30], "11111")) == (30.0, {"how": "out", "min": [7.0], "mean": 25.4, "rise": 4.1})   # the plain mean of the five with the game set aside, as the first pass read it
          and PROPS_SHORT_SHARE == 0.5 and PROPS_SHORT_RISE == 3.0 and PROPS_SHORT_HALF == 0.3)
    check("props: the chance of the over from a normal, a whole line pushing on the number", abs(props_over(34.134, 10.5165, 30.5)[0] - 0.6352) < 0.001 and props_over(34.134, 10.5165, 30.5)[1] == 0
          and abs(sum(props_over(30.0, 5.0, 30)) - (1 - _phi(-0.1))) < 1e-9 and props_over(20.0, 0.0, 19.5) == (1.0, 0.0))
    check("props: the blend leans on the market (the model a fifth of the say, 5 Nov 2026; a ninth from 30 Oct)", abs(props_blend(0.5, 0.6352) - 0.5277) < 0.001 and props_blend(0.5, 0.5) == 0.5 and abs(props_devig(-110, -110) - 0.5) < 1e-9 and abs(props_implied(150) - 0.4) < 1e-9
          and PROPS_MODEL_W == 1.0 and PROPS_ANCHOR == 4.0)
    inj_ = {"DAL": [{"id": "22", "n": "Kyrie Irving", "st": "Out", "note": "knee"}, {"id": "33", "n": "Some Body", "st": "Questionable", "note": "ankle"}]}
    out_mpg, listed, maybe = props_out_minutes("DAL", inj_, lt, ll)
    check("props: the regulars out, at their own minutes, the questionable listed apart", out_mpg == 30.0 and listed == [("Kyrie Irving", 30.0, "Out")] and maybe == [("Some Body", "Questionable")])
    # the two reports together (26 Oct 2026): RotoWire's outs join ESPN's, a confirmed starter ESPN has Out is counted in, an expected one only noted
    _pd, rw_ = parse_rotowire_nba(_canned_rotowire_nba("October 21, 2026"))
    inj_rw = {"BOS": [{"id": "44", "n": "Jayson Tatum", "st": "Out", "note": "knee"}, {"id": "55", "n": "Celtics Star", "st": "Day-To-Day", "note": ""}],
              "NYK": [{"id": "66", "n": "Jalen Brunson", "st": "Out", "note": "ankle"}, {"id": "67", "n": "Josh Hart", "st": "Questionable", "note": "wrist"}]}
    rw_lines = []
    merged, rw_notes = nba_injuries_rotowire(inj_rw, {"rw": rw_}, [{"77": {"n": "Devin Carter", "team": "BOS"}}], rw_lines.append)
    bos, nyk = {e["n"]: e for e in merged["BOS"]}, {e["n"]: e for e in merged["NYK"]}
    check("injuries: RotoWire's Out joins the report with his ESPN id, a man in an expected five stays out with a note, a man in a confirmed five is counted in, the milder statuses stand, and ESPN's own list is left as it was",
          bos["Devin Carter"]["st"] == "Out" and bos["Devin Carter"]["id"] == "77" and bos["Devin Carter"]["src"] == "rotowire"
          and bos["Jayson Tatum"]["st"] == "Out" and bos["Jayson Tatum"]["note"] == "knee; RotoWire expects him to start" and bos["Celtics Star"]["st"] == "Day-To-Day"
          and nyk["Jalen Brunson"]["st"] == "Starting per RotoWire" and nyk["Jalen Brunson"]["note"] == "ankle; ESPN had him out" and nyk["Josh Hart"]["st"] == "Questionable"
          and inj_rw["NYK"][0]["st"] == "Out" and len(rw_notes) == 3 and rw_lines[0] == "RotoWire's lineups page against ESPN's report: 3 changes."
          and props_out_minutes("NYK", merged, {}, {"66": {"g": [{"min": 35.0}]}}) == (0.0, [], [("Jalen Brunson", "Starting per RotoWire"), ("Josh Hart", "Questionable")])
          and nba_injuries_rotowire(inj_rw, {"rw": {}}, [], rw_lines.append)[0] == inj_rw)
    prop_ = {"name": "Luka Dončić", "mk": "pts", "line": 30.5, "op": -110, "up": -110, "book": "fanatics", "books": {}}
    tbl = nba_dvp_table(this_games)
    check("props: the ledger's defence table, per defence, position and market, with the games behind it; one defence of guards is the league itself",
          tbl[("LAL", "G", "pts")] == (1.0, 3) and tbl[("DAL", "F", "reb")] == (1.0, 3) and ("DAL", "G", "pts") not in tbl and nba_dvp_table(this_games, "2026-10-11")[("LAL", "G", "ast")][1] == 1)
    check("props: this season's factor shrinks toward last season's by the games behind it, and toward the league's 1.00 when there is no last season's table (13 Nov 2026: a 0.12 over four games went in raw)",
          abs(props_dvp_blend((1.10, 10), (1.00, 82))["f"] - 1.0333333) < 1e-6 and abs(props_dvp_blend((1.10, 10), None)["f"] - 1.0333333) < 1e-6 and abs(props_dvp_blend((0.12, 4), None)["f"] - (4 * 0.12 + 20) / 24.0) < 1e-9 and props_dvp_blend(None, (0.95, 82)) == {"f": 0.95, "f_this": None, "n_this": 0, "f_last": 0.95, "n_last": 82}
          and props_dvp_blend(None, None) is None)
    check("props: the website's rank shown beside the ledger's factor, the five positions folded into three",
          htb_line(dv, "Knicks", "NYK", "G", "pts") == "HashtagBasketball: Knicks allow 21.9 points a game to PGs (34th of 150, 1 the fewest); shown, not scored"
          and htb_line(dv, "Warriors", "GSW", "C", "reb") == "HashtagBasketball: Warriors allow 12.0 rebounds a game to Cs (100th of 150, 1 the fewest); shown, not scored" and htb_line(dv, "Knicks", "NYK", "F", "pts") is None)
    night_ = props_club_night("DAL", inj_, None, lt, ll)
    check("props: a club's night for the levers on who is out (13 Nov 2026): its regulars by the ledger, the regulars listed Out, the level expected to sit; a man the ledgers do not know is no regular",
          night_["regs"] == {"11": ("Luka Doncic", 36.0), "22": ("Kyrie Irving", 30.0)} and night_["out"] == [("22", "Kyrie Irving", 30.0, "Out")] and night_["maybe"] == []
          and props_out_level(night_) == 30.0 and props_out_level(night_, skip="22") == 0.0 and props_club_dates(lt) == {"DAL": ["2026-10-10", "2026-10-11", "2026-10-12"], "LAL": ["2026-10-10", "2026-10-11", "2026-10-12"]}
          and props_out_change("11", lt, night_) == {"new": 30.0, "back": 0.0, "new_names": [("Kyrie Irving", 30.0, 3, "Out")], "back_names": [], "n": 3}
          and props_club_night("DAL", inj_, {"11": "Luka Doncic"}, lt, ll)["regs"] == {"11": ("Luka Doncic", 36.0)}      # ESPN's roster drops a man no longer with the club
          and props_out_change("44", lt, night_) is None and props_out_change("99", lt, night_) is None)                  # none of his games for this club; no games at all
    # the All-Star games are no club's games (13 Nov 2026): out of a man's log, out of the defence's table, read out of a ledger that holds them
    asg_ = {"id": "asg", "date": "2026-10-13", "away": "WEST", "home": "EAST", "an": "All-Stars", "hn": "All-Stars", "detail": True, "fa": 186, "fh": 211,
            "pa": [nba_player_line("11", "Luka Doncic", 1, 9.0, 12, 0, 1, 2, 3, 8, 5, 4, 2, 0, 0, 0, "PG")], "ph": [nba_player_line("44", "LeBron James", 0, 8.0, 6, 0, 2, 1, 0, 5, 3, 2, 0, 0, 0, 0, "SF")]}
    la_ = nba_player_logs(this_games + [asg_], prior_logs=ll)
    import tempfile as _tf
    with _tf.TemporaryDirectory() as asg_dir:
        asg_path = os.path.join(asg_dir, "nba-ledger-202627.json")
        with open(asg_path, "w", encoding="utf-8") as f:
            json.dump({"format": NBA_LEDGER_FORMAT, "season": "2026-27", "games": this_games + [asg_]}, f)
        asg_led = load_nba_ledger(asg_path)
        with open(asg_path, "r", encoding="utf-8") as f:
            asg_raw = json.load(f)
    check("props: the All-Star games are no club's games (13 Nov 2026): ESPN lists them as regular-season finals and the ledgers hold them; they stay out of a man's log (two 9-minute games took a 35-minute man's read to 23), out of the defence's table and off the club's dates, and a ledger that holds them is read without them, the file left as it is",
          nba_club_game({"away": "DAL", "home": "LAL"}) and not nba_club_game({"away": "WEST", "home": "EAST"}) and not nba_club_game({"away": "STARS", "home": "LAL"}) and not nba_club_game({}) and not nba_club_game(None)
          and len(NBA_NICK) == 30 and [g_["min"] for g_ in la_["11"]["g"]] == [g_["min"] for g_ in lt["11"]["g"]] == [36.0, 34.0, 38.0] and la_["11"]["team"] == "DAL"
          and abs(props_minutes(la_["11"]["g"], None)["proj"] - read_x) < 1e-9 and set(props_club_dates(la_)) == {"DAL", "LAL"}
          and nba_dvp_table(this_games + [asg_]) == nba_dvp_table(this_games) and not any(k_[0] in ("WEST", "EAST") for k_ in nba_dvp_table(this_games + [asg_]))
          and len(asg_led["games"]) == len(this_games) == 3 and asg_led["exhibition"] == 1 and len(asg_raw["games"]) == 4 and "exhibition" not in asg_raw
          and props_out_change("11", la_, props_club_night("DAL", inj_, None, la_, ll)) == props_out_change("11", lt, night_))
    ctx_ = {"out_mpg": 30.0, "out_names": [("Kyrie Irving", 30.0, "Out")], "maybe": [("Some Body", "Questionable")], "maybes": [], "out_change": props_out_change("11", lt, night_), "out_level": props_out_level(night_, skip="11"), "out_league": 20.0,
            "pace": 100.0, "league_pace": 98.0, "home": False, "pos": "G", "opp_nick": "Lakers",
            "dvp": {"f": 25.0 / 24.0, "f_this": 25.0 / 24.0, "n_this": 10, "f_last": None, "n_last": 0}, "htb": "HashtagBasketball: Lakers allow 25.0 points a game to PGs (120th of 150, 1 the fewest); shown, not scored", "self_out": ""}
    proj_, why_ = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_)
    mu_x = pr_["rate"] * (1 + 0.035 * (30.0 - 20.0) / 30.0) * mins_x * (1 + 0.65 * (100.0 / 98.0 - 1.0)) * 0.993 * (1 + 0.75 / 24.0)   # 32.57: his rate with 3.5% a 30 mpg over the league's night, his 36.2 minutes pulled to his season's 36.0 by half (a 36-minute starter gains none for the man out) and read at 36.05 by the top of the minutes, pace at 65%, on the road (points 0.7% under), the defence at 0.75
    sd_x = 1.85 * math.sqrt(mu_x) * 1.04                      # k x the root of the projection; a thin history (125 minutes of evidence) x 1.04; no usage read, so no factor
    pm_x = props_over(mu_x - 0.04 * sd_x, sd_x, 30.5)[0]      # the median: 0.08 sigmas under the mean on points, 0.04 for a man who started all of his games (the role's lean)
    check("props: the projection is rate x minutes, who is out, pace and the defence, against the line; the chance read around the median (the mean less 0.08 sigmas on points, 0.04 of it back for a man who started all of his last five)",
          abs(mu_x - 32.57) < 0.01 and abs(proj_["proj"] - mu_x) < 0.006 and abs(proj_["sd"] - sd_x) < 0.006 and proj_["side"] == "OVER" and abs(proj_["p"] - props_blend(0.5, pm_x)) < 0.0002 and proj_["band"] == "no edge"   # the market the spine, the model a fifth (5 Nov 2026)
          and abs(proj_["edge"] - (props_blend(0.5, pm_x) - props_implied(-110))) < 0.0002 and proj_["price"] == -110 and proj_["mins"] == 36.1 and proj_["top"] == -0.05 and proj_["pull"] == -0.11 and abs(proj_["pm"] - pm_x) < 0.0002
          and proj_["lv"] == PROPS_LEVERS == 5 and proj_["chg"] == {"new": 30.0, "back": 0.0, "dmin": 0.0, "lvl": 30.0, "lg": 20.0, "drate36": round(pr_["rate"] * 36 * 0.035 / 3.0, 3)} and "mrole" not in proj_ and "drift" not in proj_ and "ret" not in proj_
          and props_shade("pts", 0.5) == 0.0 and props_shade("reb", 0.5) == 0.0 and props_shade("pra", 0.4892) == 0.0 and props_shade("tpm", 0.4038) == 0.0 and all(v == 0.0 for v in PROPS_SIDE_SHADE.values()) and set(PROPS_SIDE_SHADE) == set(PROPS_SD_K)   # the over's shade off (5 Nov 2026): it had called the under on four props in five
          and any("the over's shade is off" in w and "the model 20% of the say" in w for w in why_)
          and abs(props_over(proj_["proj"] - 0.04 * proj_["sd"], proj_["sd"], 30.5)[0] - proj_["pm"]) < 0.001   # the sigma carries the thin-history factor (27 Oct 2026; x 1.04 from 13 Nov) on 125 minutes of evidence
          and proj_["lean"] == -0.04 and abs(proj_["med"] - (mu_x - 0.04 * sd_x)) < 0.006
          and any(w == "the median for a man who started all of his last 3 is read 0.04 sigmas above the market's own shift: at the model's median the over landed more than said for a man who started all five and less for another in each of three seasons (a bench man starts one night in ten, a long upper tail that lifts his mean over his median), scored" for w in why_)
          and PROPS_THIN_SD == ((360.0, 1.04),) and PROPS_MEDIAN_SHIFT == {"pts": 0.08, "reb": 0.11, "ast": 0.10, "tpm": 0.14, "pra": 0.05, "pr": 0.06, "pa": 0.05, "ra": 0.08}
          and PROPS_MEDIAN_LEAN == {"pts": 0.04, "reb": 0.0, "ast": 0.04, "tpm": 0.0, "pra": 0.04, "pr": 0.04, "pa": 0.04, "ra": 0.04}
          and any(w == "his rate rests on 125 minutes of evidence (3 games this season, last season behind it): the miss runs wider on a thin history, measured, so the sigma is ×1.04" for w in why_))   # 108 this season and last season's 17.5 (6 Nov 2026: a quarter, capped)
    short_games = [{"id": "s%d" % k, "date": "2026-10-%02d" % (10 + k), "away": "DAL", "home": "LAL", "detail": True, "pa": [pline("11", "Luka Doncic", 1, m_, p_, 8, 9, 4)], "ph": []}
                   for k, (m_, p_) in enumerate([(30.0, 25), (31.0, 26), (7.0, 6), (29.0, 24), (30.0, 25)])]
    ls_ = nba_player_logs(short_games)["11"]["g"]
    ctx_s = {"pace": 100.0, "league_pace": 100.0, "home": False, "pos": "G", "opp_nick": "Lakers", "self_out": ""}
    proj_s, why_s = props_project(prop_, ls_, None, ctx_s)
    rate_s = 106 / 127.0
    read_s = 74.3203125 / 2.48828125    # 29.87: 30, 31, 29 and 30 at 0.316, 0.422, 0.75 and 1, the 7-minute game left out
    proj_h, why_h = props_project(prop_, [dict(g_, st=0) for g_ in ls_[:3]] + [dict(g_, min=34.0) for g_ in ls_[3:]], None, ctx_s)
    proj_l, why_l = props_project(prop_, ls_[:2] + [ls_[3], ls_[4], ls_[2]], None, ctx_s)   # the short game his last
    check("props: a short game set aside rides the projection, the why line names the game and what the same games say untouched, and the row carries the mark (13 Nov 2026; the weighted read and a starter's short last game, the second pass)",
          proj_s["mins"] == 29.9 and proj_s["mshort"] == {"how": "out", "min": [7.0], "mean": 25.7, "read": 29.9} and abs(proj_s["proj"] - rate_s * read_s * 0.993) < 0.006   # on the road: points 0.7% under
          and any(w.startswith("29.9 minutes projected: his last 5 games without the 7-minute one, the recent counting most (season 25.4), 5 of his last 5 starts; the same games untouched say 25.7; he started all five and a game cut short three or more back says nothing of tonight")
                  and w.endswith("(618 games), scored") for w in why_s)
          and dict((p_["k"], p_) for p_ in proj_s["parts"])["minutes"]["eff"] == round((read_s - 25.4) * rate_s, 2) and "mshort" not in proj_
          and proj_h["mshort"] == {"how": "half", "min": [7.0], "mean": 28.2, "read": 31.3} and proj_h["mins"] == 31.3 and abs(wm_([30, 31, 7, 34, 34], [1, 1, 0.3, 1, 1]) - 31.3325) < 1e-4   # 30, 31, 34 and 34 with three tenths of the 7
          and any(w.startswith("31.3 minutes projected: his last 5 games, the 7-minute one counted as three tenths of a game, the recent counting most (season 27.2), 2 of his last 5 starts; the same games untouched say 28.2; his last two run 6.8 above the five") for w in why_h)
          and any(w.startswith("27.9 minutes projected: his last 5 games, the 7-minute one two games back counted as three tenths of a game, the recent counting most (season 25.4), 5 of his last 5 starts; the same games untouched say 24.3; he started all five and his last was a full game")
                  for w in props_project(prop_, ls_[:2] + [ls_[3], ls_[2], ls_[4]], None, ctx_s)[1])
          # (his season's mean, the 7 in it, is 25.4: half the gap back, 27.0 to 26.2; where an OLD short game is set aside there is no pull, the season's mean holding that game)
          and proj_l["mshort"] == {"how": "last", "min": [7.0], "mean": 22.4, "read": 27.0} and proj_l["mins"] == 26.2 and abs(proj_l["proj"] - rate_s * (63.4828125 / 2.35078125 + 0.5 * (25.4 - 63.4828125 / 2.35078125)) * 0.993) < 0.006   # 30, 31, 29 and 30 with three tenths of the 7
          and "pull" not in proj_s and "pull" not in proj_h and proj_l["pull"] == -0.8
          and any(w.startswith("27.0 minutes projected: his last 5 games, his 7-minute last game counted as three tenths of a game, the recent counting most (season 25.4), 5 of his last 5 starts; the same games untouched say 22.4; he started all five and only his last was short: on four seasons such a man played 2.5 minutes more than the read with it in full, 0.4 less at three tenths (302 games), scored")
                  for w in why_l))
    # the player ladders came off the props on 5 Nov 2026 (the user: "remove the kalshi completely from the props"); the props run carries no Kalshi
    check("props: Kalshi is off the props (5 Nov 2026): no player series, no ladder on a prop, and the slate says so in its method block",
          "kalshi_prop" not in globals() and "kalshi_fetch_players" not in globals() and "KALSHI_PLAYER_SERIES" not in globals() and "kal" not in proj_)
    check("nba: Kalshi is off the game's row too (23 Nov 2026, the user: \"remove the Kalshi from the NBA model as well\"): no fetch, no parser, nothing of the exchange among the file's names",
          not [k for k in globals() if "kalshi" in k.lower()])
    parts_ = dict((p["k"], p) for p in proj_["parts"])
    check("props: what moves it: the base is his rate at his minutes, the regulars out, pace and the defence sum from it to the projection, the prior and the minutes trend say what sits inside it, each pointing at its why line",
          set(parts_) == {"prior", "minutes", "pull", "out", "top", "pace", "home", "dvp"} and abs(proj_["base"] + parts_["pull"]["eff"] + parts_["out"]["eff"] + parts_["top"]["eff"] + parts_["pace"]["eff"] + parts_["home"]["eff"] + parts_["dvp"]["eff"] - proj_["proj"]) < 0.03
          # his season's minutes (the second pass): his 36.22 against a season's 36.0, half the gap back, a part of its own
          and parts_["pull"]["eff"] == round(pr_["rate"] * (mins_p_x - read_x), 2) == -0.09 and parts_["pull"]["t"] == "His season's minutes"
          and why_[parts_["pull"]["i"]] == "his season's mean is 36.0 minutes against the read's 36.2: the read runs on his last few games and a man plays part of the way back to his season, 0.50 of the gap for a man who started all of his last 3 (the gap held to 2 down and 6 up; 57,908 games over four seasons, the miss 4.54 without this and 4.52 with), so -0.1 minutes, scored"
          # the top of the minutes (the second pass): his 36.11 read as 36.05, a part of its own
          and parts_["top"]["eff"] == round(pr_["rate"] * (1 + 0.035 / 3.0) * (mins_x - mins_p_x), 2) == -0.05 and parts_["top"]["t"] == "The top of the minutes"
          and why_[parts_["top"]["i"]] == "the top of the minutes: a man projected past 36 played 1.4 minutes less than the projection and did 2.4% fewer points than projected (2,722 games over four seasons; a long night is cut short by a blowout, fouls or a knock far more often than it runs longer), so every minute over 36 is read at half: -0.1 minutes, scored"
          and abs(parts_["out"]["eff"] - pr_["rate"] * mins_p_x * 0.035 / 3.0) < 0.006 and parts_["pace"]["eff"] > 0 and parts_["dvp"]["eff"] > 0 and parts_["minutes"]["eff"] == round((read_x - 36.0) * pr_["rate"], 2) == 0.19 and parts_["prior"]["i"] == 0
          and parts_["minutes"]["t"] == "Minutes, his last 3 against the season" and proj_["base"] == round(pr_["rate"] * read_x, 2)
          # the league's home and road (the second pass): on the road his points read 0.7% under, a part of its own after pace
          and abs(parts_["home"]["eff"] - (-0.007) * pr_["rate"] * (1 + 0.035 / 3.0) * mins_x * (1 + 0.65 * (100.0 / 98.0 - 1.0))) < 0.006 and parts_["home"]["t"] == "Home and road"
          and why_[parts_["home"]["i"]] == "on the road: x0.993, the league's own gap over and above his rate (a man does 0.7% more points a minute at home and 0.7% fewer on the road, assists 1.1%, threes 1.6%, rebounds none; three seasons, the same sign in each), scored"
          and why_[parts_["out"]["i"]].startswith("who is out against his last 3: newly out: Kyrie Irving (30 mpg, with him in 3 of his last 3): +0.0 minutes (0.00 a 30 mpg newly out and 1.44 off a 30 mpg back for a man who started all of his last 3 on 36.2 minutes")
          and why_[parts_["out"]["i"] + 1].startswith("his club's regulars out tonight run 30 minutes a game against the league's 20 on the day's report: +1.2% on his points rate (3.5% a 30 mpg), +0.36 points per 36")
          and parts_["out"]["t"] == "Who is out"
          and why_[parts_["pace"]["i"]] == "pace 100.0 against the league's 98.0: x1.020, carried at 65%: x1.013" and why_[parts_["dvp"]["i"]].startswith("Lakers allow")
          and why_[parts_["minutes"]["i"]].startswith("36.2 minutes projected"))
    # the pace lever's new form and the matchup lever (25 Oct 2026)
    ctx_m = dict(ctx_)
    ctx_m.update({"pace_team": 103.0, "pace_opp": 99.0, "league_pace": 100.0, "match": {"f": 1.04, "ortg": 116.0, "drtg": 118.0, "lg": 114.0, "home": False, "b2b": True, "n": 12}})
    proj_m, why_m = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_m)
    parts_m = dict((p["k"], p) for p in proj_m["parts"])
    check("props: the pace lever is the game's possessions against the club's own, a part that sums to the projection with its why line; the matchup lever is shown at no weight (5 Nov 2026), its why line saying so, and no part carries it",
          abs(proj_m["proj"] - mu_x / (1 + 0.65 * (100.0 / 98.0 - 1.0)) * (1 + 0.65 * (102.0 / 103.0 - 1.0))) < 0.006 and set(parts_m) == {"prior", "minutes", "pull", "out", "top", "pace", "home", "dvp"} and PROPS_PACE_SHARE == 0.65
          and abs(proj_m["base"] + sum(parts_m[k]["eff"] for k in ("pull", "out", "top", "pace", "home", "dvp")) - proj_m["proj"]) < 0.03 and parts_m["pace"]["eff"] < 0
          and why_m[parts_m["pace"]["i"]] == "the game's pace 102.0 (their 103.0, Lakers's 99.0, the league's 100.0) against their own: x0.990, carried at 65% beside the defence's table (which holds part of a fast opponent already; 0.61 to 0.64 of it shows up on three seasons): x0.994"
          and any(w.startswith("the matchup, from the profiles: 116.0 per 100 into Lakers's 118.0 defence (league 114.0, on the road, on a back to back): x1.040 on the efficiency, shown, not scored") for w in why_m)
          and all(PROPS_MATCH_ALPHA[m] == 0.0 for m in PROPS_MATCH_ALPHA))
    # the simulation off the props (5 Nov 2026): the game script off the spread, the books' consensus the scored lever in its place, the market block on the prop
    sc_s = props_spread_script(-12.5)
    check("props: the game script reads the spread: a 12.5-point number expects a 14.6 margin and a blowout 43% of the time, a pick 10.0 and 23%, and a starter's minutes read against the season's base",
          abs(sc_s["emargin"] - 14.6) < 0.06 and abs(sc_s["blowout"] - 0.435) < 0.003 and sc_s["src"] == "the spread" and abs(props_spread_script(0)["emargin"] - 10.0) < 0.06 and abs(props_spread_script("0")["blowout"] - 0.230) < 0.003
          and props_spread_script(None) is None and props_spread_script("x") is None and abs(PROPS_SCRIPT_BASE - 11.8) < 1e-9)
    ctx_s = dict(ctx_m); ctx_s.update({"starter": True, "script": sc_s})
    proj_s, why_s = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_s)
    check("props: a starter's minutes follow the spread's expected margin at the measured 0.187 a point (14.6 against 11.8: -0.5 minutes), the why line naming the spread, the part on the projection",
          abs(proj_s["mins"] - (mins_p_x - 0.187 * (14.6 - 11.8))) < 0.06 and any(w.startswith("the game script: the spread's expected margin 14.6 against the season's 11.8 (a blowout of 15 or more 44% of the time), so a starter's minutes read -0.5") for w in why_s)
          and "script" in dict((p["k"], p) for p in proj_s["parts"]) and dict((p["k"], p) for p in proj_s["parts"])["script"]["eff"] < 0
          and "top" not in dict((p["k"], p) for p in proj_s["parts"]) and "top" not in proj_s)   # the script takes his 36.1 under 36: the top of the minutes reads nothing
    cons_ = props_consensus({"fanduel": [26.5, -112, -118], "betmgm": [27.5, 105, -140], "draftkings": [26.5, -108, -118], "pinnacle": [26.5, -115, -115], "bovada": [None, None, None]}, 27.5)
    check("props: the books' consensus is the median line across the books posting one, with Pinnacle's own and the carded line's gap; fewer than three books give nothing",
          cons_ == {"line": 26.5, "n": 4, "gap": -1.0, "pin": 26.5} and props_consensus({"fanduel": [26.5, -112, -118], "betmgm": [27.5, 105, -140]}, 27.5) is None and props_consensus(None, 27.5) is None
          and props_consensus({"a": [20.5, -110, -110], "b": [21.5, -110, -110], "c": [22.5, -110, -110], "d": [23.5, -110, -110]}, 22.5) == {"line": 22.0, "n": 4, "gap": -0.5, "pin": None})
    ctx_c = dict(ctx_m); ctx_c["cons"] = {"line": 31.5, "n": 4, "gap": 1.0, "pin": 31.5}
    proj_c, why_c = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_c)
    parts_c = dict((p["k"], p) for p in proj_c["parts"])
    check("props: the consensus a point above the carded line lifts the book's over chance by 0.11 of a point a sigma (about one point here), a part on the market's number says so, the why line names the books, and the file carries the block with the shift",
          abs((proj_c["pb"] - proj_m["pb"]) - 0.11 * 1.0 / proj_m["sd"]) < 0.0015 and proj_c["proj"] == proj_m["proj"] and proj_c["p"] > proj_m["p"] and "cons" in parts_c and parts_c["cons"]["eff"] > 0
          and abs(parts_c["cons"]["eff"] - 0.11 * 1.0 / proj_m["sd"] * proj_m["sd"] / 0.4) < 0.02 and proj_c["cons"]["line"] == 31.5 and proj_c["cons"]["n"] == 4 and abs(proj_c["cons"]["shift"] - 0.11 / proj_m["sd"]) < 0.0015
          and why_c[parts_c["cons"]["i"]].startswith("the books' consensus 31.5 across 4 books (Pinnacle 31.5) against fanatics's 30.5: the over read +1.0 points on the book's chance")
          and proj_m["cons"] is None and props_market_block({"total": 222.5, "sp": -12.5}, True, 115.4) == {"tt": 117.5, "ppg": 115.4, "f": 1.018, "em": 14.6, "blow": 0.435}
          and props_market_block({"total": 222.5, "sp": -12.5}, False, None)["tt"] == 105.0 and props_market_block({"total": None, "sp": -12.5}, True, 115.4) is None)
    # his usage and his role narrow or widen the miss (26 Oct 2026): the sigma's factor, the why line, the role from RotoWire's five
    ctx_u = dict(ctx_m)
    ctx_u.update({"usage": 31.0, "usage_src": "this season", "starter": True, "start_src": "RotoWire's confirmed five"})
    proj_u, why_u = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_u)
    ctx_b = dict(ctx_u); ctx_b.update({"usage": 15.0, "starter": False, "start_src": "his last game this season"})
    proj_b, _why_b = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_b)
    ctx_n = dict(ctx_u); ctx_n.update({"usage": 20.0, "starter": None, "start_src": None})
    proj_n, _why_n = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_n)
    check("props: the sigma by his role and usage, as the lines say it (13 Nov 2026, the second pass: narrower on every market): a high-usage starter's 0.87 of k x the root of the projection, a low-usage bench man's 1.00, the role unknown the usage table's; the projection itself does not move, and the file carries the median, the usage, the factor and the role",
          abs(proj_u["sd"] - proj_m["sd"] * 0.87) < 0.02 and abs(proj_b["sd"] - proj_m["sd"] * 1.00) < 0.02 and abs(proj_n["sd"] - proj_m["sd"] * 0.98) < 0.02 and proj_u["proj"] == proj_m["proj"] and proj_u["pm"] > proj_m["pm"]
          and proj_u["usg"] == 31.0 and proj_u["sdf"] == 0.87 and proj_u["starter"] is True and proj_u["start_src"] == "RotoWire's confirmed five" and proj_m["usg"] is None and proj_m["sdf"] == 1.0
          and abs(proj_u["med"] - (proj_u["proj"] - (PROPS_MEDIAN_SHIFT["pts"] - 0.04) * proj_u["sd"])) < 0.02     # he started all of his games: the role's lean
          and any(w == "usage 31.0% of his club's possessions (this season), a starter (RotoWire's confirmed five): a high-usage starting man's miss runs 0.87 sigmas, measured, so the chance is read narrower" for w in why_u)
          and props_sd_factor("reb", 10.0, None) == 0.97 and props_sd_factor("ast", 25.0, False) == 0.93 and props_sd_factor("pts", None, True) == 1.0
          and props_sd_factor("pra", 30.0, True) == 0.83 and props_sd_factor("pra", 10.0, False) == 1.02 and props_sd_factor("tpm", 20.0, False) == 1.01 and props_sd_factor("pr", 20.0, None) == 0.95
          and all(0.8 <= f_ <= 1.05 for t_ in (PROPS_USAGE_SD, PROPS_ROLE_SD["starter"], PROPS_ROLE_SD["bench"]) for v_ in t_.values() for f_ in v_))
    check("props: the role from RotoWire's five, else his last game; the usage from his shots, trips and turnovers against the club's possessions while he was on",
          props_role("Jalen Brunson", "NYK", {"rw": rw_}, None, None) == (True, "RotoWire's confirmed five") and props_role("Devin Carter", "BOS", {"rw": rw_}, None, None) == (False, "RotoWire's expected five")
          and props_role("Nobody", "DAL", {}, [{"min": 30.0, "st": 1}], None) == (True, "his last game this season") and props_role("Nobody", "DAL", {}, [], [{"min": 12.0, "st": 0}]) == (False, "his last game last season")
          and props_role("Nobody", "DAL", {}, None, None) == (None, None)
          and props_usage([{"u": 20.0, "tu": 80.0}] * PROPS_PLAYER_MIN_GAMES, None) == (25.0, "this season", PROPS_PLAYER_MIN_GAMES) and props_usage([{"u": 20.0, "tu": 80.0}], [{"u": 10.0, "tu": 100.0}, {"u": 12.0, "tu": 100.0}]) == (11.0, "last season", 2)
          and props_usage([], []) is None)
    # the game's simulation for the props (26 Oct 2026): run once a game, read for each prop
    if nbasim:
        prof_x = {"league": dict(nbasim.LEAGUE), "last": {},
                  "teams": {"BOS": {"ab": "BOS", "ortg": 118.0, "drtg": 110.5, "pace": 100.5, "tov": 0.125, "trip": 0.10, "ft": 0.81, "a3": 0.48, "p3": 0.37, "p2": 0.56, "oreb": 0.24, "n": 12},
                            "NYK": {"ab": "NYK", "ortg": 115.5, "drtg": 112.0, "pace": 99.0, "tov": 0.13, "trip": 0.11, "ft": 0.78, "a3": 0.40, "p3": 0.36, "p2": 0.55, "oreb": 0.30, "n": 12}}}
        gs_x = nba_props_game_sim(prof_x, "BOS", "NYK", "2026-10-26", 400, seed=3)
        rd_x = nba_prop_sim_read(gs_x, True, proj_m)
        check("props sim: the game's runs give each club's points with its middle half against its ratings' points a game, the blowout chance, the pace and overtime, and a prop's full-weight read from them",
              gs_x["runs"] == 400 and 100 < gs_x["away"]["median"] < 130 and gs_x["away"]["p25"] < gs_x["away"]["median"] < gs_x["away"]["p75"] and abs(gs_x["home"]["ppg"] - 114.3) < 0.1
              and 0.1 < gs_x["blowout"] < 0.6 and 0 <= gs_x["ot"] < 0.1 and abs(gs_x["poss"] - 100.5) < 0.01 and 0.2 < gs_x["home_win"] < 0.8 and gs_x["out"] == {"away": 0.0, "home": 0.0}
              and rd_x["team_pts"] == gs_x["home"]["median"] and abs(rd_x["read"] - proj_m["rate36"] / 36.0 * proj_m["mins"] * rd_x["ratio"]) < 0.06 and rd_x["blowout"] == gs_x["blowout"] and rd_x["out"] == 0.0
              and nba_prop_sim_read(None, True, proj_m) is None)
        # the listed-out men go into the game's runs (26 Oct 2026): a regular Out costs his club, the same cost as the slate's sim, so a later run carries the final report
        out_x = props_out_sim_list("DAL", inj_, lt, ll)
        gs_o = nba_props_game_sim(prof_x, "BOS", "NYK", "2026-10-26", 400, seed=3, out={"home": [{"st": "Out", "mpg": 34.0, "ppg": 25.0}], "away": [{"st": "Questionable", "mpg": 30.0, "ppg": 20.0}]})
        check("props sim: the listed-out men, at their minutes and points a game, take the slate's absence cost off the club in the runs; a questionable man costs nothing",
              out_x == [{"n": "Kyrie Irving", "st": "Out", "mpg": 30.0, "ppg": 20.0}] and gs_o["out"] == {"away": 0.0, "home": round(-(0.075 * 25.0), 2)}
              and gs_o["home"]["median"] < gs_x["home"]["median"] and nba_prop_sim_read(gs_o, True, proj_m)["out"] == gs_o["out"]["home"])
    prop_reb = dict(prop_); prop_reb["mk"] = "reb"; prop_reb["line"] = 6.5
    proj_r, _why_r = props_project(prop_reb, lt["11"]["g"], ll["11"]["g"], ctx_m)
    check("props: rebounds take no matchup lever (measured null)", proj_r is None or "match" not in dict((p["k"], p) for p in proj_r["parts"]))
    check("props: the why says each step",
          any(w.startswith("31.0 points per 36 this season (3 games, 108 minutes), blended with last season's 30.9 (70 of 70 minutes at a quarter, weight 17.5): 31.0 per 36") for w in why_)
          and any(w == "36.2 minutes projected: his last 3 games, the recent counting most (season 36.0), 3 of his last 3 starts" for w in why_)
          and abs(0.66 + 0.76 * (read_x - 26.0) / 10.0 - 1.4364) < 1e-4 and 1.18 - 1.53 * (read_x - 26.0) / 10.0 < 0   # off a 30 mpg back at his read; a 36-minute starter gains nothing for a man newly out
          and any(w == "who is out against his last 3: newly out: Kyrie Irving (30 mpg, with him in 3 of his last 3): +0.0 minutes (0.00 a 30 mpg newly out and 1.44 off a 30 mpg back for a man who started all of his last 3 on 36.2 minutes; a man out through all of them is already in his minutes; 57,908 games over four seasons, the miss 4.80 with no lever and 4.58 with this), scored" for w in why_)
          and any(w.startswith("on the road: x0.993, the league's own gap over and above his rate") for w in why_)
          and any(w.startswith("the top of the minutes: a man projected past 36 played 1.4 minutes less") and w.endswith("so every minute over 36 is read at half: -0.1 minutes, scored") for w in why_)
          and any(w == "his club's regulars out tonight run 30 minutes a game against the league's 20 on the day's report: +1.2% on his points rate (3.5% a 30 mpg), +0.36 points per 36; his rate was earned on the usual night, so only the gap from it is read (points 3.5% of his rate a 30 mpg, t 18, assists 0.11, t 10, on three seasons), scored" for w in why_)
          and not any("not counted as out" in w or "the pooled rule" in w for w in why_) and any(w == "pace 100.0 against the league's 98.0: x1.020, carried at 65%: x1.013" for w in why_)
          and any(w == "Lakers allow 1.04x the league's points per minute to guards (this season 1.04 over 10 games): x1.031 at 0.75 weight, measured" for w in why_)
          and any(w == ctx_["htb"] for w in why_)
          and any(w.startswith("home 30.9 / road 31.0 per 36 over 178 minutes: shown, not scored") and w.endswith("; tonight on the road") for w in why_)
          and any(w == "projected %.1f against points 30.5, one sigma %.1f, the chance read around the median %.1f (the stat skews right: at the mean the over lands 48%% of the time): the over %.1f%% by the projection, 50.0%% by the book's prices; blended %.1f%% at 4 to 1.0, the market the spine and the model 20%% of the say (5 Nov 2026: the over's shade is off, it had called the under on four props in five; the model's lean reads at its extremes, which is where the BET band fires)" % (
              mu_x, sd_x, mu_x - 0.04 * sd_x, 100 * pm_x, 100 * props_blend(0.5, pm_x)) for w in why_))
    # the closing-line run (6 Nov 2026): its file name and format, apart from the morning's
    check("props: the closing-line run writes nba-props-close-DATE.json in the close format, the morning's run nba-props-DATE.json",
          nba_props_path("out", "2026-11-06", close=True) == os.path.join("out", "nba-props-close-2026-11-06.json") and nba_props_path("out", "2026-11-06") == os.path.join("out", "nba-props-2026-11-06.json")
          and PROPS_CLOSE_FORMAT == "callsheet3.props.close" and PROPS_FORMAT == "callsheet3.props")
    # recent form (5 Nov 2026): his last three against the line on the prop, shown, not scored
    fm_ = props_form(lt["11"]["g"], "pts", 30.5)
    check("props: recent form is his last three games with the stat against the line, shown on the prop and in a why line, not scored; under three games there is none",
          fm_ is not None and len(fm_["vals"]) == 3 and fm_["over"] == sum(1 for v in fm_["vals"] if v > 30.5) and fm_["on"] == sum(1 for v in fm_["vals"] if v == 30.5) and abs(fm_["avg"] - sum(fm_["vals"]) / 3.0) < 0.06
          and proj_["form"] == fm_ and fm_["vals"] == [g["pts"] for g in lt["11"]["g"]] and fm_["vals"][-1] == 35
          and props_form([], "pts", 30.5) is None and props_form(lt["11"]["g"][:2], "pts", 30.5) is None and props_form(lt["11"]["g"], "reb", 7.5)["vals"] == [g["reb"] for g in lt["11"]["g"]]
          and any(w.startswith("his last 3 games: %s against 30.5 (%d of 3 over): shown, not scored" % (", ".join("%g" % v for v in fm_["vals"]), fm_["over"])) for w in why_)
          and PROPS_FORM_N == 3)
    # the opponent's absences (28 Oct 2026): named on every prop, scored on a big man's rebounds when their centre sits
    ctx_o = dict(ctx_m)
    ctx_o.update({"opp_out_mpg": 62.0, "opp_out_names": [("Anthony Davis", 34.0, "Out"), ("Austin Reaves", 28.0, "Out")], "opp_out_c_mpg": 34.0, "opp_out_c_names": [("Anthony Davis", 34.0)]})
    proj_o, why_o = props_project(prop_, lt["11"]["g"], ll["11"]["g"], ctx_o)
    proj_og, why_og = props_project(prop_reb, lt["11"]["g"], ll["11"]["g"], ctx_o)
    proj_oc, why_oc = props_project(prop_reb, lt["11"]["g"], ll["11"]["g"], dict(ctx_o, pos="C"))
    parts_oc = dict((p["k"], p) for p in proj_oc["parts"])
    check("props: the opponent's regulars out are named on every prop and scored only on a forward's or centre's rebounds when their centre sits, a lever of its own that sums into the projection",
          proj_o["proj"] == proj_m["proj"] and "oppc" not in dict((p["k"], p) for p in proj_o["parts"])
          and any(w == "Lakers's regulars out (Anthony Davis, Austin Reaves; 62 minutes a game between them): shown, not scored on points; on 2025-26 the opponent's absences lifted points a third as much as his own club's did (+0.17 per 36 per 30 mpg) and the lift did not hold from one half of the season to the other" for w in why_o)
          and proj_og["proj"] == proj_r["proj"] and any(w.endswith("shown, not scored; a missing centre lifts the bigs' rebounds, not a guard's (+0.03 per 36 per 30 mpg on 2025-26, null)") for w in why_og)
          and abs(parts_oc["oppc"]["eff"] - 0.34 / 36.0 * proj_oc["mins"]) < 0.01 and parts_oc["oppc"]["t"] == "Their centre out" and proj_oc["proj"] > proj_r["proj"]
          and abs(proj_oc["base"] + sum(parts_oc[k]["eff"] for k in ("pull", "top", "oppc", "pace", "dvp")) - proj_oc["proj"]) < 0.03
          and "out" not in parts_oc   # rebounds read no men-out rate lever, and a 36-minute starter gains no minutes (13 Nov 2026)
          and why_oc[parts_oc["oppc"]["i"]] == "Lakers's centre out (Anthony Davis (34 mpg)): +0.34 rebounds per 36 for a centre, measured on 2025-26 (the bigs' rebounds landed over the number 48.9% of the time against 45.1% on other nights; the lift sized to close that gap), scored; the rest of their regulars out (Austin Reaves) shown, not scored"
          and props_out_centres("DAL", {"DAL": [{"id": "22", "n": "Kyrie Irving", "st": "Out"}, {"id": "99", "n": "Big Man", "st": "Doubtful"}]}, lt, {"99": {"g": [{"min": 30.0}] * 12, "pos": "C"}}) == (30.0, [("Big Man", 30.0)])
          and props_out_centres("DAL", {"DAL": [{"id": "98", "n": "Roster Man", "st": "Out"}]}, {}, {"98": {"g": [{"min": 26.0}] * 12}}, {"98": "C"}) == (26.0, [("Roster Man", 26.0)]))
    check("props: a listed-out player gets no projection, and no history is said", props_project(prop_, lt["11"]["g"], ll["11"]["g"], dict(ctx_, self_out="Out"))[0] is None
          and props_project(prop_, [], [], ctx_)[1] == ["no history to project from (under 60 minutes with the stat in the ledgers)"])
    # the levers as corrected on 13 Nov 2026 (the levers' audit): who is out as a change on the minutes and against the league's night on the
    # rate, a man listed short of Out by the chance he plays, his games in tonight's role on a confirmed five, a combo's defence by its parts,
    # last season's prior at this season's level
    cg = [{"id": "c%d" % k, "date": "2026-11-%02d" % (1 + k), "away": "DAL", "home": "LAL", "detail": True,
           "pa": [pline("11", "Luka Doncic", 1, 36.0, 30, 8, 9, 4)] + ([pline("22", "Kyrie Irving", 1, 30.0, 20, 4, 5, 2)] if k <= 3 else []) + ([pline("23", "Klay Thompson", 1, 28.0, 15, 3, 2, 3, "SG")] if k >= 2 else [])
                 + [pline("24", "PJ Washington", 1, 26.0, 12, 7, 2, 1, "PF"), pline("25", "Bench Man", 0, 16.0, 8, 3, 2, 1, "SG")],
           "ph": [pline("44", "LeBron James", 1, 35.0, 25, 7, 8, 2, "SF")]} for k in range(6)]
    lc = nba_player_logs(cg)
    inj_c = {"DAL": [{"id": "22", "n": "Kyrie Irving", "st": "Out"}, {"id": "24", "n": "PJ Washington", "st": "Questionable"}, {"id": "33", "n": "Some Body", "st": "Day-To-Day"}]}
    nc = props_club_night("DAL", inj_c, None, lc, None)
    chg_c = props_out_change("11", lc, nc)
    # the second pass: the shares are read over the games of the minutes read, weighted as the read is. His six games count 0.75^5 ... 1;
    # Kyrie shared the first four of them, Klay missed the first two
    W6_ = [0.75 ** k_ for k_ in (5, 4, 3, 2, 1, 0)]
    sh_ky, ms_kl = sum(W6_[:4]) / sum(W6_), sum(W6_[:2]) / sum(W6_)
    nr_ = props_club_night("DAL", {}, None, lc, None)   # no report read: Kyrie, two of his club's games missed and unnamed, counts 65% in and 35% out
    check("props: who is out against the games his minutes are read from (13 Nov 2026; weighted as the read is, the second pass): a regular newly out counts by the share of them he played in, one back by the share he missed, a man listed short of Out by the chance he plays (0.55), a man the ledgers do not know not at all",
          nc["regs"] == {"11": ("Luka Doncic", 36.0), "22": ("Kyrie Irving", 30.0), "23": ("Klay Thompson", 28.0), "24": ("PJ Washington", 26.0)}
          and nc["out"] == [("22", "Kyrie Irving", 30.0, "Out")] and nc["maybe"] == [("24", "PJ Washington", 26.0, "Questionable", 0.55)]
          and abs(sh_ky - 0.46778) < 1e-5 and abs(ms_kl - 0.16840) < 1e-5     # 1.538 and 0.554 of the six games' 3.288; a plain count would say 4 in 6 and 2 in 6
          and abs(chg_c["new"] - (30.0 * sh_ky + 0.45 * 26.0)) < 1e-9 and abs(chg_c["back"] - 28.0 * ms_kl) < 1e-9 and chg_c["n"] == 6
          and chg_c["new_names"] == [("Kyrie Irving", 30.0, 4, "Out"), ("PJ Washington", 26.0, 6, "Questionable")] and chg_c["back_names"] == [("Klay Thompson", 28.0, 2, "")]
          and abs(props_out_level(nc) - (30.0 + 0.45 * 26.0)) < 1e-9 and props_out_level(nc, skip="24") == 30.0
          and props_maybe_plays("Starting per RotoWire") == 1.0 and props_maybe_plays("Day-To-Day") == PROPS_MAYBE_PLAYS == 0.55
          and all(g_["tm"] == "DAL" for g_ in lc["11"]["g"]) and lc["44"]["g"][0]["tm"] == "LAL"
          # a regular the report does not name plays, unless he has missed his club's latest games
          and nc["plays"] == {"11": 1.0, "23": 1.0} and nr_["plays"] == {"11": 1.0, "22": 0.65, "23": 1.0, "24": 1.0}
          and abs(props_out_change("11", lc, nr_)["new"] - 0.35 * 30.0 * sh_ky) < 1e-9
          and abs(props_out_change("11", lc, nr_)["back"] - (0.65 * 30.0 * (1 - sh_ky) + 28.0 * ms_kl)) < 1e-9
          and abs(props_out_level(nr_) - 0.35 * 30.0) < 1e-9
          and [props_unlisted_plays(k_) for k_ in (0, 1, 2, 3, 4, 9)] == [1.0, 0.9, 0.65, 0.65, 0.0, 0.0]
          and props_out_change("11", lc, nr_)["new_names"] == [("Kyrie Irving", 30.0, 4, "not on the report, counted 35% out after the games he has missed")]
          and props_out_change("11", lc, nr_)["back_names"] == [("Kyrie Irving", 30.0, 2, "not on the report, counted 65% in"), ("Klay Thompson", 28.0, 2, "")]
          and any("newly out: Kyrie Irving (30 mpg, with him in 4 of his last 6, not on the report, counted 35% out after the games he has missed); back: Kyrie Irving (30 mpg, missed 2 of his last 6, not on the report, counted 65% in), Klay Thompson (28 mpg, missed 2 of his last 6)" in w
                  for w in props_project(dict(prop_, line=30.5), lc["11"]["g"], None, {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "out_change": props_out_change("11", lc, nr_), "out_level": 10.5, "out_league": 20.0})[1])
          # a man traded inside the games read: only his games for THIS club count. His first three of the six for Boston, the last three for
          # Dallas: Kyrie shared the first of the three (0.5625 of 2.3125), Klay all of them; with none of them for the club nothing is read
          and abs(props_out_change("11", dict(lc, **{"11": dict(lc["11"], g=[dict(g_, tm="BOS") for g_ in lc["11"]["g"][:3]] + lc["11"]["g"][3:])}), nc)["new"] - (30.0 * 0.5625 / 2.3125 + 0.45 * 26.0)) < 1e-9
          and props_out_change("11", dict(lc, **{"11": dict(lc["11"], g=[dict(g_, tm="BOS") for g_ in lc["11"]["g"][:3]] + lc["11"]["g"][3:])}), nc)["back"] == 0.0
          and props_out_change("11", dict(lc, **{"11": dict(lc["11"], g=[dict(g_, tm="BOS") for g_ in lc["11"]["g"][:3]] + lc["11"]["g"][3:])}), nc)["n"] == 3
          and props_out_change("11", dict(lc, **{"11": dict(lc["11"], g=[dict(g_, tm="BOS") for g_ in lc["11"]["g"][:3]] + lc["11"]["g"][3:])}), nc)["new_names"] == [("Kyrie Irving", 30.0, 1, "Out"), ("PJ Washington", 26.0, 3, "Questionable")]
          and props_out_change("11", dict(lc, **{"11": dict(lc["11"], g=[dict(g_, tm="BOS") for g_ in lc["11"]["g"]])}), nc) is None
          and any(w.startswith("his first game for this club: his minutes are read from his games for another; on 118 such games over three seasons he played 0.88 of the read") and w.endswith("shown, not scored")
                  for w in props_project(dict(prop_, line=30.5), lc["11"]["g"], None, {"pos": "G", "opp_nick": "Lakers", "self_out": "", "debut": True})[1])
          and props_project(dict(prop_, line=30.5), lc["11"]["g"], None, {"pos": "G", "opp_nick": "Lakers", "self_out": "", "debut": True})[0]["proj"] == 30.0
          and not any("his first game for this club" in w for w in props_project(dict(prop_, line=30.5), lc["11"]["g"], None, {"pos": "G", "opp_nick": "Lakers", "self_out": "", "debut": False})[1])
          # the caller's own weights are read where it has them: the plain last five say 3 in 5 and 1 in 5, as the first pass read it
          and abs(props_out_change("11", lc, nc, weights=[1.0] * 5)["new"] - (30.0 * 3 / 5 + 0.45 * 26.0)) < 1e-9 and abs(props_out_change("11", lc, nc, weights=[1.0] * 5)["back"] - 28.0 / 5) < 1e-9 and props_out_change("11", lc, nc, weights=[1.0] * 5)["n"] == 5
          # a man out through all of the games read is already in his minutes: nothing new; a regular out past the club's last fifteen is no longer one of its regulars
          and props_out_change("11", {"11": {"g": lc["11"]["g"][-2:]}, "22": lc["22"], "23": lc["23"], "24": lc["24"]}, dict(nc, maybe=[]))["new"] == 0.0
          and PROPS_CLUB_RECENT == 15)
    ctx_c2 = {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "out_change": chg_c, "out_level": props_out_level(nc, skip="11"), "out_league": 20.0,
              "maybes": [("PJ Washington", "Questionable", 0.55), ("Jalen Brunson", "Starting per RotoWire", 1.0)]}
    over_c = (30.0 + 0.45 * 26.0 - 20.0) / 30.0
    new_c, back_c = 30.0 * sh_ky + 0.45 * 26.0, 28.0 * ms_kl      # 25.73 mpg newly out and 4.72 back, against the six games of his read
    mins_c = 36.0 - (0.66 + 0.76) * back_c / 30.0                 # a 36-minute starter gains nothing for the men out (1.18 - 1.53 a 30 mpg) and gives up 1.42 a 30 mpg back
    pj_, wj_ = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, ctx_c2)
    pa_, _wa = props_project(dict(prop_, mk="ast", line=8.5), lc["11"]["g"], None, ctx_c2)
    pr2_, _wr = props_project(dict(prop_, mk="reb", line=7.5), lc["11"]["g"], None, ctx_c2)
    pc_, _wc = props_project(dict(prop_, mk="pra", line=46.5), lc["11"]["g"], None, ctx_c2)
    ctx_b2 = dict(ctx_c2, out_change=props_out_change("25", lc, nc), out_level=props_out_level(nc, skip="25"))
    pb_, wb_ = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, ctx_b2)
    mins_b = 16.0 + ((1.52 + 2.22) * new_c - (2.49 + 0.06) * back_c) / 30.0   # a 16-minute bench man: 3.74 a 30 mpg newly out, 2.55 off a 30 mpg back
    hr_c = (30.0 * 0.007 + 9.0 * 0.011) / 47.0                    # on the road, a combo by his own split: points 0.7% under, assists 1.1%, rebounds none
    check("props: the corrected levers on the projection (13 Nov 2026; the constants of the second pass): the change in who is out moves the minutes by his starts and his own minutes; the level over the league's night lifts points by a share of his rate and assists by a flat amount, rebounds not at all; a combo reads both parts",
          abs(pj_["proj"] - 30.0 / 36.0 * (1 + 0.035 * over_c) * mins_c * 0.993) < 0.006 and pj_["mins"] == round(mins_c, 1) and abs(mins_c - 35.7768) < 1e-4
          and abs(pa_["proj"] - (9.0 + 0.11 * over_c) / 36.0 * mins_c * 0.989) < 0.006 and abs(pr2_["proj"] - 8.0 / 36.0 * mins_c) < 0.006
          and abs(pc_["proj"] - (47.0 + 30.0 * 0.035 * over_c + 0.11 * over_c) / 36.0 * mins_c * (1 - hr_c)) < 0.006
          and abs(pb_["proj"] - 0.5 * (1 + 0.035 * over_c) * mins_b * 0.993) < 0.006 and abs(mins_b - 18.8073) < 1e-4 and pb_["mins"] == 18.8
          and pj_["chg"] == {"new": 25.7, "back": 4.7, "dmin": round(mins_c - 36.0, 2), "lvl": 41.7, "lg": 20.0, "drate36": round(30.0 * 0.035 * over_c, 3)} and pj_["lv"] == 5
          and dict((p_["k"], p_) for p_ in pj_["parts"])["out"]["eff"] == round(30.0 / 36.0 * (1 + 0.035 * over_c) * mins_c - 30.0, 2)
          and any(w == "who is out against his last 6: newly out: Kyrie Irving (30 mpg, with him in 4 of his last 6), PJ Washington (26 mpg, with him in 6 of his last 6, listed Questionable and counted 45% out); back: Klay Thompson (28 mpg, missed 2 of his last 6): -0.2 minutes (0.00 a 30 mpg newly out and 1.42 off a 30 mpg back for a man who started all of his last five on 36.0 minutes; a man out through all of them is already in his minutes; 57,908 games over four seasons, the miss 4.80 with no lever and 4.58 with this), scored" for w in wj_)
          and any(w.startswith("who is out against his last 6: newly out: Kyrie Irving (30 mpg, with him in 4 of his last 6), PJ Washington") and ": +2.8 minutes (3.74 a 30 mpg newly out and 2.55 off a 30 mpg back for a man who started none of his last five on 16.0 minutes" in w for w in wb_)
          and any(w == "PJ Washington is Questionable: counted 45% out (a regular so listed played 46 nights in 76 on the graded nights)" for w in wj_) and any(w == "Jalen Brunson is Starting per RotoWire: counted as playing" for w in wj_)
          and abs(props_out_change_minutes({"new": 30.0, "back": 30.0}, PROPS_OUT_CHANGE["some"], 26.0)[0] - (2.11 - 2.79)) < 1e-12 and props_out_change_minutes({"new": 30.0, "back": 30.0}, PROPS_OUT_CHANGE["some"], 26.0)[1:] == (2.11, 2.79)
          and props_out_change_minutes({"new": 30.0, "back": 0.0}, PROPS_OUT_CHANGE["none"], 50.0)[1] == 0.0      # the read is held to 38 minutes and a constant at nought or more
          and abs(props_out_change_minutes({"new": 30.0, "back": 0.0}, PROPS_OUT_CHANGE["none"], 2.0)[1] - (1.52 + 2.22 * 1.8)) < 1e-9
          and PROPS_OUT_CHANGE == {"all": (1.18, -1.53, 0.66, 0.76), "some": (2.11, -1.62, 2.79, -0.10), "none": (1.52, -2.22, 2.49, -0.06)}
          # no report read, or none of his games for this club: who is out is not read at all
          and abs(props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, out_change=None, out_level=None, out_league=None))[0]["proj"] - 30.0 * 0.993) < 0.006
          and "chg" not in props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, out_change=None, out_level=None, out_league=None))[0])
    # THE FIRST GAMES BACK (the second pass, 13 Nov 2026): after his own games missed he plays less than the read
    pm3_, wm3_ = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, missed=3))
    pm1_, wm1_ = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, missed=1))
    pbm_, wbm_ = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_b2, missed=1))
    parts_m3 = dict((p_["k"], p_) for p_ in pm3_["parts"])
    ctx_sc = dict(ctx_c2, missed=3, starter=True, script=props_spread_script(-12.5))
    psc_, _wsc = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, ctx_sc)
    parts_sc = dict((p_["k"], p_) for p_ in psc_["parts"])
    check("props: his first games back (the second pass, 13 Nov 2026): after his own games missed he plays a share of the read, by his club's games since his last for it and whether he started all of his last five; a part of its own, a why line, the mark on the row; a man who played his club's last game reads as he did",
          props_games_missed("22", "DAL", lc) == 2 and props_games_missed("11", "DAL", lc) == 0 and props_games_missed("23", "DAL", lc) == 0 and props_games_missed("99", "DAL", lc) is None
          and props_games_missed("44", "DAL", lc) is None and props_games_missed("22", "DAL", lc, {"DAL": ["2026-11-01", "2026-11-09", "2026-11-10"]}) == 2   # no game for this club: not read; the caller's dates
          and [props_back_factor(k_, True) for k_ in (0, 1, 2, 3, 5, 6, 10, 11, 20, 21, 60)] == [1.0, 0.98, 0.96, 0.93, 0.93, 0.85, 0.85, 0.81, 0.81, 0.74, 0.74]
          and [props_back_factor(k_, False) for k_ in (0, 1, 2, 3, 5, 6, 10, 11, 20, 21, 60)] == [1.0, 0.94, 0.89, 0.89, 0.89, 0.89, 0.89, 0.80, 0.80, 0.70, 0.70]
          and [props_back_factor(k_, False, role=True) for k_ in (0, 1, 2, 5, 6, 30)] == [1.0, 0.94, 0.90, 0.90, 0.90, 0.90] and [props_back_factor(k_, True, role=True) for k_ in (0, 1, 2, 5, 6, 30)] == [1.0, 0.94, 0.90, 0.90, 0.90, 0.90]
          and props_back_factor(None, True) == 1.0
          # Luka after three of his club's games missed: 0.93 of the read with its lever on who is out
          and abs(pm3_["proj"] - 30.0 / 36.0 * (1 + 0.035 * over_c) * mins_c * 0.93 * 0.993) < 0.006 and pm3_["mins"] == round(mins_c * 0.93, 1) == 33.3 and pm3_["ret"] == {"missed": 3, "f": 0.93, "dmin": round(-0.07 * mins_c, 2)}
          and parts_m3["ret"]["t"] == "His first games back" and parts_m3["ret"]["eff"] == round(30.0 / 36.0 * (1 + 0.035 * over_c) * (-0.07 * mins_c), 2) and parts_m3["out"]["eff"] == dict((p_["k"], p_) for p_ in pj_["parts"])["out"]["eff"]
          and abs(pm3_["base"] + sum(parts_m3[k_]["eff"] for k_ in ("out", "ret", "home")) - pm3_["proj"]) < 0.03 and set(parts_m3) == {"minutes", "out", "ret", "home"}
          and wm3_[parts_m3["ret"]["i"]] == "his club has played 3 games since his last: in his first game back from that many a man who started all of his last five plays 0.93 of the read (4,328 such games over four seasons: 0.98 to 0.74 for a man who started all five, 0.94 to 0.70 for another), so -2.5 minutes, scored"
          and pm3_["chg"] == pj_["chg"]      # the lever on who is out reads as it did: the factor comes after it
          # one game missed: a man who started all five plays 0.98 of the read, a bench man 0.94; none missed, nothing is read
          and abs(pm1_["proj"] - 30.0 / 36.0 * (1 + 0.035 * over_c) * mins_c * 0.98 * 0.993) < 0.006 and pm1_["ret"] == {"missed": 1, "f": 0.98, "dmin": round(-0.02 * mins_c, 2)} and any("so -0.7 minutes, scored" in w for w in wm1_)
          and "ret" not in pj_ and "ret" not in dict((p_["k"], p_) for p_ in pj_["parts"]) and not any("since his last" in w for w in wj_)
          and props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, missed=0))[0]["proj"] == pj_["proj"] and props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, missed=None))[0]["proj"] == pj_["proj"]
          and abs(pbm_["proj"] - 0.5 * (1 + 0.035 * over_c) * mins_b * 0.94 * 0.993) < 0.006 and pbm_["ret"] == {"missed": 1, "f": 0.94, "dmin": round(-0.06 * mins_b, 2)}
          and any(w.startswith("his club has played 1 game since his last: in his first game back from that many a man who did not start all of his last five plays 0.94 of the read") and w.endswith("so -1.1 minutes, scored") for w in wbm_)
          # the game script reads after it: a starter's minutes move with the spread on top of the share
          and abs(psc_["mins"] - (mins_c * 0.93 - 0.187 * (props_spread_script(-12.5)["emargin"] - 11.8))) < 0.06 and psc_["ret"]["f"] == 0.93
          and abs(psc_["base"] + sum(parts_sc[k_]["eff"] for k_ in ("out", "ret", "script", "home")) - psc_["proj"]) < 0.03)
    # WHAT THE MEN OUT CARRIED (18 Nov 2026): Kyrie (30 mpg; 20 points, 4 rebounds, 5 assists a game) is Out and shared four of
    # Luka's six games; PJ Washington (26; 12, 7, 2) is Questionable, counted 45% out, and shared all six; Klay (28; 15, 3, 2) plays
    # and missed two of the six
    carry_c = props_out_carry("11", lc, None, nc)
    cm_new, cm_back = 30.0 * 4 / 6.0 + 0.45 * 26.0, 28.0 * 2 / 6.0
    cn_ = {"pts": 20.0 * 4 / 6.0 + 0.45 * 12.0, "reb": 4.0 * 4 / 6.0 + 0.45 * 7.0, "ast": 5.0 * 4 / 6.0 + 0.45 * 2.0}
    cb_ = {"pts": 15.0 * 2 / 6.0, "reb": 3.0 * 2 / 6.0, "ast": 2.0 * 2 / 6.0}
    sh_p = -0.077 * cm_new / 30.0 + 0.079 * cn_["pts"] / 15.0 + 0.132 * cm_back / 30.0 - 0.129 * cb_["pts"] / 15.0
    sh_r = -0.039 * cm_new / 30.0 + 0.063 * cn_["reb"] / 8.0 + 0.029 * cm_back / 30.0 - 0.052 * cb_["reb"] / 8.0
    sh_a = -0.097 * cm_new / 30.0 + 0.149 * cn_["ast"] / 5.0 + 0.080 * cm_back / 30.0 - 0.118 * cb_["ast"] / 5.0
    ctx_k = dict(ctx_c2, carry=carry_c)
    pk_, wk_ = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, ctx_k)
    pka_, _w = props_project(dict(prop_, mk="ast", line=8.5), lc["11"]["g"], None, ctx_k)
    pkr_, _w = props_project(dict(prop_, mk="reb", line=7.5), lc["11"]["g"], None, ctx_k)
    pkc_, wkc_ = props_project(dict(prop_, mk="pra", line=46.5), lc["11"]["g"], None, ctx_k)
    pkt_, wkt_ = props_project(dict(prop_, mk="tpm", line=3.5), lc["11"]["g"], None, ctx_k)
    pt0_, _w = props_project(dict(prop_, mk="tpm", line=3.5), lc["11"]["g"], None, ctx_c2)
    pkb_, _w = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, carry=dict(carry_c, new=dict(carry_c["new"], pts=300.0))))
    pkn_, wkn_ = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, carry=dict(carry_c, new_names=[], back_names=[])))
    out_k, out_j = dict((p_["k"], p_) for p_ in pk_["parts"])["out"], dict((p_["k"], p_) for p_ in pj_["parts"])["out"]
    # WHO STEPS UP (18 Nov 2026): six Dallas games. Luka scores 24 in 34 minutes on 18 shots in the four Kyrie plays and 36 in 38 on
    # 26 in the two he misses; Klay (15 a game) plays every other game; a 12-point man and a 9-point man are out too
    def step_line(pid, name, mins, pts, fga, fta, tov):
        return nba_player_line(pid, name, 1, mins, pts, 0, 5, 5, 2, fga, fta, tov, 1, 0, fga // 2, fta, "PG")
    step_g = [{"id": "s%d" % k, "date": "2026-11-%02d" % (1 + k), "away": "DAL", "home": "LAL", "detail": True, "sa": {"fga": 90, "fta": 20, "tov": 14, "min": 240},
            "pa": [step_line("11", "Luka Doncic", 34.0, 24, 18, 5, 3) if k <= 3 else step_line("11", "Luka Doncic", 38.0, 36, 26, 10, 4)]
                  + ([step_line("22", "Kyrie Irving", 30.0, 20, 15, 4, 2)] if k <= 3 else []) + ([step_line("23", "Klay Thompson", 28.0, 15, 12, 2, 1)] if k % 2 == 0 else [])
                  + ([step_line("26", "Twelve Points", 24.0, 12, 10, 2, 1)] if k <= 4 else []) + ([step_line("27", "Nine Points", 20.0, 9, 8, 1, 1)] if k <= 1 else []),
            "ph": [step_line("44", "LeBron James", 35.0, 25, 18, 6, 3)]} for k in range(6)]
    step_l = nba_player_logs(step_g)
    step_c = {"ab": "DAL", "out": [("27", "Nine Points", 20.0, "Out"), ("26", "Twelve Points", 24.0, "Out"), ("23", "Klay Thompson", 28.0, "Out"), ("22", "Kyrie Irving", 30.0, "Out")]}
    step_a = props_step_up("11", step_l, None, step_c)
    step_tp = 90 + NBA_PACE_FT * 20 + 14
    step_uw, step_uwo = 100.0 * (18 + NBA_PACE_FT * 5 + 3) / round(step_tp * 34.0 / 48.0, 2), 100.0 * (26 + NBA_PACE_FT * 10 + 4) / round(step_tp * 38.0 / 48.0, 2)
    step_k = props_step_up("22", step_l, None, step_c)
    check("props: who steps up (18 Nov 2026, for the page's decision card; shown, never scored): his games for the club this season split by whether each of the two highest scorers out tonight played in them, with his points, minutes and usage a game either way; a man under ten points a game is not read, nor the third scorer, nor himself",
          [x_["n"] for x_ in step_a] == ["Kyrie Irving", "Klay Thompson"] and step_a[0]["ppg"] == 20.0 and step_a[1]["ppg"] == 15.0
          and (step_a[0]["gw"], step_a[0]["gwo"], step_a[0]["pw"], step_a[0]["pwo"], step_a[0]["mw"], step_a[0]["mwo"]) == (4, 2, 24.0, 36.0, 34.0, 38.0)
          and step_a[0]["uw"] == round(step_uw, 1) and step_a[0]["uwo"] == round(step_uwo, 1) and 28.5 < step_a[0]["uw"] < 29.5 and 38.0 < step_a[0]["uwo"] < 39.0
          and (step_a[1]["gw"], step_a[1]["gwo"], step_a[1]["pw"], step_a[1]["pwo"], step_a[1]["mw"], step_a[1]["mwo"]) == (3, 3, 28.0, 28.0, 35.3, 35.3) and step_a[1]["uw"] == step_a[1]["uwo"]
          and [x_["n"] for x_ in step_k] == ["Klay Thompson", "Twelve Points"] and step_k[1]["ppg"] == 12.0
          and props_step_up("99", step_l, None, step_c) == [] and props_step_up("44", step_l, None, step_c) == [] and props_step_up("11", step_l, None, None) == []
          and props_step_up("11", step_l, None, {"ab": "DAL", "out": [("27", "Nine Points", 20.0, "Out")]}) == []
          and props_step_up("23", step_l, None, {"ab": "DAL", "out": [("22", "Kyrie Irving", 30.0, "Out")]})[0]["gwo"] == 1    # Klay's three games: Kyrie in the first two, out of the third
          and PROPS_STEP_MEN == 2 and PROPS_STEP_PPG == 10.0)
    check("props: what the men out carried (18 Nov 2026): beside the minutes of the regulars out, what they average in the stat, each by the share of his games for the club the man shared (a man back by the share he missed, a man listed short of Out by the chance he sits); as a share of his rate in each part of the market on top of the lever on the level, held inside 15%, threes left alone, the 'who is out' part carrying it, the row keeping what was read",
          abs(carry_c["mnew"] - cm_new) < 1e-9 and abs(carry_c["mback"] - cm_back) < 1e-9 and carry_c["n"] == 6
          and all(abs(carry_c["new"][c_] - cn_[c_]) < 1e-9 and abs(carry_c["back"][c_] - cb_[c_]) < 1e-9 for c_ in ("pts", "reb", "ast"))
          and carry_c["new_names"] == [("Kyrie Irving", 30.0, {"pts": 20.0, "reb": 4.0, "ast": 5.0}, 4, "Out"), ("PJ Washington", 26.0, {"pts": 12.0, "reb": 7.0, "ast": 2.0}, 6, "Questionable")]
          and carry_c["back_names"] == [("Klay Thompson", 28.0, {"pts": 15.0, "reb": 3.0, "ast": 2.0}, 2, "")]
          and abs(props_out_carry_share(carry_c, "pts") - sh_p) < 1e-12 and abs(props_out_carry_share(carry_c, "ast") - sh_a) < 1e-12 and abs(props_out_carry_share(carry_c, "reb") - sh_r) < 1e-12
          and props_out_carry_share(carry_c, "tpm") == 0.0 and props_out_carry_share(None, "pts") == 0.0
          and 0.012 < sh_p < 0.019 and 0.028 < sh_a < 0.038 and 0.004 < sh_r < 0.011      # +1.5% on points, +3.3% on assists, +0.7% on rebounds
          # a man with no game for this club, a club with no night: nothing to read
          and props_out_carry("44", lc, None, nc) is None and props_out_carry("99", lc, None, nc) is None and props_out_carry("11", lc, None, None) is None
          # nobody out and nobody back who missed a game of his: the sums are nought and no name is carried
          and props_out_carry("11", lc, None, dict(nc, out=[], maybe=[], regs={"11": ("Luka Doncic", 36.0), "24": ("PJ Washington", 26.0)}, plays={})) == {"mnew": 0.0, "mback": 0.0, "new": {"pts": 0.0, "reb": 0.0, "ast": 0.0}, "back": {"pts": 0.0, "reb": 0.0, "ast": 0.0}, "new_names": [], "back_names": [], "n": 6}
          # the projection: his points rate x (1 + the lever on the level + the share), the minutes as they were
          and abs(pk_["proj"] - 30.0 / 36.0 * (1 + 0.035 * over_c + sh_p) * mins_c * 0.993) < 0.006 and pk_["mins"] == pj_["mins"] and pk_["lv"] == 5
          and abs((pka_["proj"] - pa_["proj"]) - 9.0 / 36.0 * sh_a * mins_c * 0.989) < 0.012 and abs((pkr_["proj"] - pr2_["proj"]) - 8.0 / 36.0 * sh_r * mins_c) < 0.012
          and pk_["carry"] == {"mnew": round(cm_new, 1), "mback": round(cm_back, 1), "new": {"pts": round(cn_["pts"], 2)}, "back": {"pts": round(cb_["pts"], 2)}, "share": {"pts": round(sh_p, 4)}, "drate36": round(30.0 * sh_p, 3), "n": 6}
          and pk_["chg"] == pj_["chg"]                                                    # the lever on the level and the minutes read as they did
          and abs((out_k["eff"] - out_j["eff"]) - 30.0 / 36.0 * sh_p * mins_c) < 0.011 and out_k["i"] == out_j["i"]
          and any(w.startswith("what the men out carried: out: Kyrie Irving (30 mpg, 20.0 points a game, with him in 4 of his 6), PJ Washington (26 mpg, 12.0 points a game, with him in 6 of his 6); back: Klay Thompson (28 mpg, 15.0 points a game, missed 2 of his 6): %+.1f%% on his points rate, %+.2f points per 36; a teammate's rate follows what left with the men out more than their minutes" % (100 * sh_p, 30.0 * sh_p)) and w.endswith(", scored") for w in wk_)
          and not any(w.startswith("what the men out carried") for w in wj_) and "carry" not in pj_
          # a combo by its parts, each on its own share
          and pkc_["carry"]["share"] == {"pts": round(sh_p, 4), "reb": round(sh_r, 4), "ast": round(sh_a, 4)} and pkc_["carry"]["drate36"] == round(30.0 * sh_p + 8.0 * sh_r + 9.0 * sh_a, 3)
          and abs((pkc_["proj"] - pc_["proj"]) - (30.0 * sh_p + 8.0 * sh_r + 9.0 * sh_a) / 36.0 * mins_c * (1 - hr_c)) < 0.02
          and any(w.startswith("what the men out carried: out: Kyrie Irving (30 mpg, 20.0 points / 4.0 rebounds / 5.0 assists a game, with him in 4 of his 6)") and ("%+.1f%% on his points rate and %+.1f%% on his rebounds rate and %+.1f%% on his assists rate" % (100 * sh_p, 100 * sh_r, 100 * sh_a)) in w for w in wkc_)
          # threes are not read; the share is held at 15%; no man named, nothing moves
          and pkt_["proj"] == pt0_["proj"] and "carry" not in pkt_ and not any(w.startswith("what the men out carried") for w in wkt_)
          and pkb_["carry"]["share"] == {"pts": 0.15} and abs(pkb_["proj"] - 30.0 / 36.0 * (1 + 0.035 * over_c + 0.15) * mins_c * 0.993) < 0.006
          and pkn_["proj"] == pj_["proj"] and "carry" not in pkn_ and not any(w.startswith("what the men out carried") for w in wkn_)
          and PROPS_OUT_CARRY == {"pts": (-0.077, 0.079, 0.132, -0.129, 15.0), "reb": (-0.039, 0.063, 0.029, -0.052, 8.0), "ast": (-0.097, 0.149, 0.080, -0.118, 5.0)} and PROPS_OUT_CARRY_CAP == 0.15)
    # THE LEAGUE'S HOME AND ROAD (the second pass, 13 Nov 2026): over and above his rate, a combo by its parts, rebounds none
    ctx_h0 = {"pos": "G", "opp_nick": "Lakers", "self_out": ""}
    ph_ = dict((mk_, props_project(dict(prop_, mk=mk_, line=ln_), lc["11"]["g"], None, dict(ctx_h0, home=True))) for mk_, ln_ in (("pts", 30.5), ("reb", 7.5), ("ast", 8.5), ("tpm", 3.5), ("pra", 46.5), ("ra", 16.5)))
    prd_ = dict((mk_, props_project(dict(prop_, mk=mk_, line=ln_), lc["11"]["g"], None, dict(ctx_h0, home=False))) for mk_, ln_ in (("pts", 30.5), ("tpm", 3.5), ("ra", 16.5)))
    pn_, wn_ = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, ctx_h0)
    check("props: the league's own home and road (the second pass, 13 Nov 2026): a man does 0.7% more points a minute at home and 0.7% fewer on the road, assists 1.1%, threes 1.6%, rebounds none; a combo by his own split of the stat; where the side is not known nothing is read",
          abs(ph_["pts"][0]["proj"] - 30.0 * 1.007) < 0.006 and abs(prd_["pts"][0]["proj"] - 30.0 * 0.993) < 0.006 and abs(ph_["ast"][0]["proj"] - 9.0 * 1.011) < 0.006
          and abs(ph_["tpm"][0]["proj"] - 4.0 * 1.016) < 0.006 and abs(prd_["tpm"][0]["proj"] - 4.0 * 0.984) < 0.006 and ph_["reb"][0]["proj"] == 8.0
          and abs(ph_["pra"][0]["proj"] - 47.0 * (1 + (30.0 * 0.007 + 9.0 * 0.011) / 47.0)) < 0.006 and abs(ph_["ra"][0]["proj"] - 17.0 * (1 + 9.0 * 0.011 / 17.0)) < 0.006 and abs(prd_["ra"][0]["proj"] - 17.0 * (1 - 9.0 * 0.011 / 17.0)) < 0.006
          and pn_["proj"] == 30.0 and not any("the league's own gap" in w for w in wn_) and "home" not in dict((p_["k"], p_) for p_ in pn_["parts"])
          and dict((p_["k"], p_) for p_ in ph_["pts"][0]["parts"])["home"]["eff"] == 0.21 and dict((p_["k"], p_) for p_ in prd_["pts"][0]["parts"])["home"]["eff"] == -0.21 and "home" not in dict((p_["k"], p_) for p_ in ph_["reb"][0]["parts"])
          and any(w == "at home: x1.007, the league's own gap over and above his rate (a man does 0.7% more points a minute at home and 0.7% fewer on the road, assists 1.1%, threes 1.6%, rebounds none; three seasons, the same sign in each), scored" for w in ph_["pts"][1])
          and any(w.startswith("on the road: x0.984, the league's own gap") for w in prd_["tpm"][1]) and any(w.startswith("at home: x1.007, the league's own gap") for w in ph_["pra"][1])   # 0.309 of his 47: 0.66%
          and not any("the league's own gap" in w for w in ph_["reb"][1])
          and PROPS_HOME_RATE == {"pts": 0.007, "reb": 0.0, "ast": 0.011, "tpm": 0.016})
    # HIS SEASON'S MINUTES (the second pass, 13 Nov 2026): the read takes back a share of the gap to his season's mean
    def lg_(mins, sts, per=0.75):
        return [dict(lc["11"]["g"][0], d="2026-11-%02d" % (k_ + 1), min=float(m_), st=int(s_), pts=per * m_) for k_, (m_, s_) in enumerate(zip(mins, sts))]
    w4_, w6_ = 1 + 0.75 + 0.5625 + 0.421875, (1 - 0.75 ** 10) / 0.25 - (1 + 0.75 + 0.5625 + 0.421875)      # the last four games' weight in the read, and the six before them
    rd_up = (30.0 * w6_ + 36.0 * w4_) / (w6_ + w4_)       # 34.35: eight games at 30 and his last four at 36, the season's mean 32.0
    rd_dn = (24.0 * w6_ + 16.0 * w4_) / (w6_ + w4_)       # 18.20: eight at 24 and his last four at 16, the season's mean 21.33
    psu_, wsu_ = props_project(dict(prop_, line=24.5), lg_([30] * 8 + [36] * 4, "1" * 12), None, ctx_h0)
    psd_, wsd_ = props_project(dict(prop_, line=13.5), lg_([24] * 8 + [16] * 4, "0" * 12), None, ctx_h0)
    pss_, _wss = props_project(dict(prop_, line=13.5), lg_([24] * 8 + [16] * 4, "000000001110"), None, ctx_h0)
    psb_, _wsb = props_project(dict(prop_, line=13.5), lg_([36] * 8 + [16] * 4, "0" * 12), None, ctx_h0)
    check("props: his season's minutes (the second pass, 13 Nov 2026): the read runs on his last few games, and a man plays part of the way back to his season's mean: half the gap for a man who started all of his last five, 0.11 some, 0.21 none, the gap held to 2 minutes down and 6 up; a part of its own and the mark on the row; not on the role read, not where an old short game is set aside, nothing where the two agree",
          abs(rd_up - 34.3463) < 1e-4 and abs(psu_["proj"] - 0.75 * (rd_up - 0.50 * 2.0)) < 0.006 and psu_["pull"] == -1.0 and psu_["mins"] == round(rd_up - 1.0, 1) == 33.3      # 2.35 over his season: held to 2, half of it
          and dict((p_["k"], p_) for p_ in psu_["parts"])["pull"]["eff"] == -0.75 and psu_["base"] == round(0.75 * rd_up, 2)
          and any(w == "his season's mean is 32.0 minutes against the read's 34.3: the read runs on his last few games and a man plays part of the way back to his season, 0.50 of the gap for a man who started all of his last five (the gap held to 2 down and 6 up; 57,908 games over four seasons, the miss 4.54 without this and 4.52 with), so -1.0 minutes, scored" for w in wsu_)
          and abs(rd_dn - 18.2049) < 1e-4 and abs(psd_["proj"] - 0.75 * (rd_dn + 0.21 * (256.0 / 12 - rd_dn))) < 0.006 and psd_["pull"] == round(0.21 * (256.0 / 12 - rd_dn), 2) == 0.66   # 3.13 under his season, a man who started none: 0.21 of it
          and any("0.21 of the gap for a man who started none of his last five" in w and w.endswith("so +0.7 minutes, scored") for w in wsd_)
          and abs(pss_["proj"] - 0.75 * (rd_dn + 0.11 * (256.0 / 12 - rd_dn))) < 0.006                                 # started some of his last five: 0.11
          and abs(psb_["proj"] - 0.75 * ((36.0 * w6_ + 16.0 * w4_) / (w6_ + w4_) + 0.21 * 6.0)) < 0.006 and psb_["pull"] == 1.26      # 7.8 under his season: held to 6
          and "pull" not in pn_ and "pull" not in pj_ and "pull" not in dict((p_["k"], p_) for p_ in pj_["parts"]) and not any("his season's mean is" in w for w in wj_)   # his six games at 36: the season and the read agree
          and PROPS_SEASON_PULL == {"all": 0.50, "some": 0.11, "none": 0.21} and PROPS_SEASON_HOLD == (-2.0, 6.0))
    # THE TOP OF THE MINUTES (the second pass, 13 Nov 2026): every minute over 36 read at half
    l40 = [dict(g_, min=40.0) for g_ in lc["11"]["g"]]
    pt40, wt40 = props_project(dict(prop_, line=27.5), l40, None, ctx_h0)
    pt40s, _wt40s = props_project(dict(prop_, line=27.5), l40, None, dict(ctx_h0, starter=True, script=props_spread_script(-12.5)))
    pt40m, _wt40m = props_project(dict(prop_, line=27.5), l40, None, dict(ctx_h0, missed=3))
    check("props: the top of the minutes (the second pass, 13 Nov 2026): a man projected past 36 played 1.4 minutes less than the projection, so every minute over 36 is read at half; a part of its own, the mark on the row, after the first games back and the game script; at 36 and under nothing is read",
          pt40["mins"] == 38.0 and abs(pt40["proj"] - 0.75 * 38.0) < 0.006 and pt40["top"] == -2.0 and dict((p_["k"], p_) for p_ in pt40["parts"])["top"]["eff"] == -1.5 and pt40["base"] == 30.0
          and any(w.endswith("so every minute over 36 is read at half: -2.0 minutes, scored") for w in wt40)
          and abs(pt40s["mins"] - (36.0 + 0.5 * (40.0 - 0.187 * (props_spread_script(-12.5)["emargin"] - 11.8) - 36.0))) < 0.06     # the script first (39.5), then the top (37.7)
          and abs(pt40s["base"] + sum(p_["eff"] for p_ in pt40s["parts"] if p_["k"] in ("script", "top")) - pt40s["proj"]) < 0.03
          and pt40m["mins"] == round(36.0 + 0.5 * (40.0 * 0.93 - 36.0), 1) == 36.6 and pt40m["top"] == round(-0.5 * (37.2 - 36.0), 2) and pt40m["ret"]["f"] == 0.93   # three games missed: 37.2, then the top
          and "top" not in pn_ and not any("the top of the minutes" in w for w in wn_) and "top" not in dict((p_["k"], p_) for p_ in pn_["parts"])                  # his 36.0: nothing read
          and "top" not in pj_ and PROPS_TOP_AT == 36.0 and PROPS_TOP_SHARE == 0.5)
    # THE BENCH CONFIRMED (the second pass, 13 Nov 2026): RotoWire's five confirmed without a man who started none of his last five
    pst_, wst_ = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_b2, starter=False, start_src="RotoWire's confirmed five"))
    pse_, _wse = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_b2, starter=False, start_src="RotoWire's expected five"))
    parts_st = dict((p_["k"], p_) for p_ in pst_["parts"])
    pss2_, _wss2 = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, starter=True, start_src="RotoWire's confirmed five"))   # a starter in a confirmed five
    check("props: the bench confirmed (the second pass, 13 Nov 2026): with RotoWire's five confirmed and a man who started none of his last five not in it he plays 0.96 of the read (the read holds the one night in ten he starts); a part of its own and the mark on the row, the role's lean off where it is read; an expected five, a starter and an early run read nothing",
          abs(pst_["proj"] - 0.5 * (1 + 0.035 * over_c) * mins_b * 0.96 * 0.993) < 0.006 and pst_["mins"] == round(mins_b * 0.96, 1) == 18.1 and pst_["stay"] == round(-0.04 * mins_b, 2) == -0.75
          and parts_st["stay"]["t"] == "On the bench, the five confirmed" and parts_st["stay"]["eff"] == round(0.5 * (1 + 0.035 * over_c) * (-0.04 * mins_b), 2)
          and abs(pst_["base"] + sum(parts_st[k_]["eff"] for k_ in ("out", "stay", "home")) - pst_["proj"]) < 0.03
          and wst_[parts_st["stay"]["i"]] == "the five is confirmed and he is on the bench, as in all of his last five: the read holds the one night in ten such a man starts (then 4.8 minutes over it), so confirmed on the bench he plays 0.96 of it (14,290 games over four seasons, every season): -0.8 minutes, scored"
          and "lean" not in pst_ and not any("is read 0.04 sigmas" in w for w in wst_) and abs(pst_["med"] - (pst_["proj"] - 0.08 * pst_["sd"])) < 0.006          # his minutes are taken down, so the median keeps the market's own shift
          and pse_["proj"] == pb_["proj"] and "stay" not in pse_ and pse_["lean"] == 0.04 and "stay" not in pb_ and pb_["lean"] == 0.04                                # an expected five, an early run: the lean, no factor
          and abs(pb_["med"] - (pb_["proj"] - 0.12 * pb_["sd"])) < 0.006 and any(w.startswith("the median for a man who started none of his last five is read 0.04 sigmas below the market's own shift") for w in wb_)
          and "stay" not in pss2_ and pss2_["lean"] == -0.04 and "lean" not in pr2_ and not any("sigmas above the market's own shift" in w for w in _wr)                  # a starter; rebounds take no lean
          and PROPS_BENCH_STAYS == 0.96)
    # his games in tonight's role, on a confirmed five and a new role only
    ctx_r = dict(ctx_b2, starter=True, start_src="RotoWire's confirmed five")
    prl_, wrl_ = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, ctx_r)
    mins_r = 27.5 + ((1.07 - 1.77 * 0.15) * new_c - (0.80 + 1.48 * 0.15) * back_c) / 30.0   # the role read's lever at the flat 27.5: 0.80 a 30 mpg newly out, 1.02 off a 30 mpg back
    pex_, _wex = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_r, start_src="RotoWire's expected five"))
    psm_, _wsm = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, starter=True, start_src="RotoWire's confirmed five"))
    prm_, wrm_ = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_r, missed=2))
    role_few = props_minutes_role(sg_([30, 31, 29, 30, 32, 16, 17], "1111100"), False)
    role_sh = props_minutes_role(sg_([30, 31, 7, 29, 30, 15, 16], "1111100"), True)
    w7_ = [0.75 ** k_ for k_ in (6, 5, 4, 3, 2, 1, 0)]
    # a man with five starts behind two bench games, starting tonight on a confirmed five: his starts weighted, 27.5 standing as the game before them
    lg7 = [dict(g_, st=1) for g_ in lc["25"]["g"][:5]] + [dict(lc["25"]["g"][5], st=0, d="2026-11-07"), dict(lc["25"]["g"][5], st=0, d="2026-11-08")]
    pr7_, wr7_ = props_project(dict(prop_, name="Bench Man", line=7.5), lg7, None, {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "starter": True, "start_src": "RotoWire's confirmed five"})
    # THE EXPECTED FIVE AS A ROLE (21 Nov 2026): told he starts by an EXPECTED five, not having started all of his last five
    mins_e5 = mins_b + 0.5 * (mins_r - mins_b)
    pex2_, wex_ = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_r, start_src="RotoWire's expected five"))
    parts_x = dict((p_["k"], p_) for p_ in pex_["parts"])
    ctx_x0 = {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "starter": True, "start_src": "RotoWire's expected five"}
    g25_ = lc["25"]["g"]
    lg8 = [dict(g25_[0], st=s_, d="2026-11-%02d" % (1 + i_)) for i_, s_ in enumerate((1, 1, 1, 0, 0, 1, 1, 1))]   # three starts in his last five, his last game one of them
    px8_, wx8_ = props_project(dict(prop_, name="Bench Man", line=7.5), lg8, None, ctx_x0)
    px7_, _wx7 = props_project(dict(prop_, name="Bench Man", line=7.5), lg7, None, ctx_x0)                          # three starts in his last five, his last two off the bench
    px8l_, _wx8l = props_project(dict(prop_, name="Bench Man", line=7.5), lg8, None, dict(ctx_x0, start_src="his last game this season"))   # the same man with no five named
    px8b_, _wx8b = props_project(dict(prop_, name="Bench Man", line=7.5), lg8, None, dict(ctx_x0, starter=False))                            # the same man told he is on the BENCH by the expected five
    px4_, _wx4 = props_project(dict(prop_, name="Bench Man", line=7.5), g25_[:4], None, dict(ctx_r, start_src="RotoWire's expected five"))   # four games behind him
    pxa_, _wxa = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, dict(ctx_c2, starter=True, start_src="RotoWire's expected five"))   # a starter all along
    mo_, _wmo = props_project(dict(prop_, name="Bench Man", line=7.5), lc["25"]["g"], None, dict(ctx_r, _minutes_only=True))
    role8 = (16.0 * sum(0.75 ** k_ for k_ in range(6)) + 0.75 ** 6 * 27.5) / (sum(0.75 ** k_ for k_ in range(6)) + 0.75 ** 6)   # six starts at 16, the flat 27.5 as the game before them: 16.59
    check("props: the expected five as a role (21 Nov 2026): RotoWire's EXPECTED five has him starting and he has not started all of his last five, so his minutes are read half way from his games of any kind to the path of a confirmed five (his games as a starter, the role's own lever on who is out); a part of its own and the mark on the row; whatever his last game where he started two or fewer of five, only with his last game a start where he started three or four; under five games, a starter all along, a man told he is on the bench, a confirmed five and a run with no five named are read as before",
          pex_ == pex2_ and pex_["mins"] == round(mins_e5, 1) == 23.4 and abs(pex_["proj"] - 0.5 * (1 + 0.035 * over_c) * mins_e5 * 0.993) < 0.006
          and pex_["mix"] == {"w": 0.5, "any": round(mins_b, 1), "role": round(mins_r, 1), "dmin": round(0.5 * (mins_r - mins_b), 2), "games": 0, "how": "flat"} and pex_["mix"]["any"] == 18.8 and pex_["mix"]["role"] == 28.0 and pex_["mix"]["dmin"] == 4.61
          and parts_x["mix"]["t"] == "The expected five: his games as a starter" and parts_x["mix"]["eff"] == round(0.5 * (1 + 0.035 * over_c) * 0.5 * (mins_r - mins_b), 2)
          and abs(pex_["base"] + sum(parts_x[k_]["eff"] for k_ in ("out", "mix", "home")) - pex_["proj"]) < 0.03 and "mrole" not in pex_ and "stay" not in pex_ and pex_["lv"] == 5
          and wex_[parts_x["mix"]["i"]].startswith("RotoWire's expected five has him starting and he started none of his last five: the read above is his games of any kind, 18.8 minutes; as a starter (no game as a starter this season, so 27.5, what a rotation man with none plays, with the role's own lever on who is out) the run reads 28.0; the five is expected, not confirmed, so his minutes are read half of the way between: +4.6 minutes (such a man played 2.4 minutes more than his games of any kind said")
          and wex_[parts_x["mix"]["i"]].endswith("the miss 5.72 so read and 5.39 half way, every season; on the 24 graded nights 4.4 more, 5.72 and 4.73), scored")
          # three or four starts in five: read only when his last game was a start
          and abs(role8 - 16.5905) < 1e-3 and px8_["mins"] == round(16.0 + 0.5 * (role8 - 16.0), 1) == 16.3 and px8_["mix"] == {"w": 0.5, "any": 16.0, "role": 16.6, "dmin": 0.3, "games": 6, "how": "role"}
          and any(w.startswith("RotoWire's expected five has him starting and he started 3 of his last five, his last game among them: the read above is his games of any kind, 16.0 minutes; as a starter (his last 6 games as a starter, with the role's own lever on who is out) the run reads 16.6;") and w.endswith("the miss 5.03 so read and 4.90 half way, every season; on the 24 graded nights 1.2 more, 4.80 and 4.70), scored") for w in wx8_)
          and "mix" not in px7_ and px7_["mins"] == 16.0 and "mix" not in dict((p_["k"], p_) for p_ in px7_["parts"]) and not any(w.startswith("RotoWire's expected five has him starting") for w in _wx7)
          and "mix" not in px8l_ and px8l_["mins"] == 16.0 and "mix" not in px8b_ and px8b_["mins"] == 16.0 and not any("The expected five" in p_["t"] for p_ in px8b_["parts"]) and dict((p_["k"], p_) for p_ in px8_["parts"])["mix"]["eff"] == round(0.5 * 0.5 * (role8 - 16.0), 2) == 0.15
          # under five games behind him, a starter all along, the bench, a confirmed five, no five named
          and "mix" not in px4_ and "mix" not in pxa_ and pxa_["proj"] == psm_["proj"] and "mix" not in pse_ and pse_["proj"] == pb_["proj"] and "mix" not in prl_ and "mix" not in pb_ and "mix" not in pst_
          # the minutes alone, for the mix: the role path's own, and nothing of it on a row
          and sorted(mo_) == ["mins", "mrole"] and abs(mo_["mins"] - mins_r) < 1e-9 and mo_["mrole"]["how"] == "flat" and not any(str(k_).startswith("_") for k_ in pex_)
          and PROPS_EXPECTED_START == 0.5 and PROPS_EXPECTED_FEW == 2)
    check("props: his games in tonight's role when RotoWire's five is CONFIRMED and the role is new (13 Nov 2026; his last ten in the role weighted, the flat number as the game before his first, the second pass): a bench man with no start this season reads the flat 27.5, the lever on who is out by the role; a role he has had all along reads his games of any kind (an expected five: the check before this one)",
          abs(prl_["proj"] - 0.5 * (1 + 0.035 * over_c) * mins_r * 0.993) < 0.006 and prl_["mins"] == round(mins_r, 1) == 28.0 and prl_["mrole"] == {"how": "flat", "games": 0, "starter": True, "mean": 16.0, "read": 27.5}
          and any(w.startswith("27.5 minutes projected: no game as a starter this season, so 27.5, what a rotation man with none plays, held to his own games (season 16.0); his last 6 of any kind say 16.0, 0 of his last 5 starts; the five is confirmed and the role is not that of all his last five: with the real starters his games in the role miss by 4.8 minutes on such a night where his games of any kind miss by 5.3 (15,671 games over four seasons), scored") for w in wrl_)
          and any("for a starter tonight on 27.5 minutes" in w and "(0.80 a 30 mpg newly out and 1.02 off a 30 mpg back" in w for w in wrl_)
          and dict((p_["k"], p_) for p_ in prl_["parts"])["minutes"]["t"] == "Minutes, his games in tonight's role against the season"
          and "mrole" not in pex_ and psm_["proj"] == pj_["proj"] and "mrole" not in psm_
          # two games in the role: 16 and 17 at 0.75 and 1, the flat 20.5 as the game before them at 0.5625
          and abs(role_few["proj"] - (0.75 * 16 + 17 + 0.5625 * 20.5) / 2.3125) < 1e-9 and abs((0.75 * 16 + 17 + 0.5625 * 20.5) / 2.3125 - 17.527) < 1e-3
          and role_few["role"] == {"how": "few", "games": 2, "starter": False, "mean": round(sum(a * b for a, b in zip(w7_, [30, 31, 29, 30, 32, 16, 17])) / sum(w7_), 1), "flat": 20.5} and role_few["role"]["mean"] == 23.5
          and role_few["n"] == 7 and role_few["n5"] == 5 and role_few["starts"] == 3 and len(role_few["w"]) == 7
          and props_minutes_role(sg_([34] * 6, "111111"), False)["proj"] == 20.5 and props_minutes_role(sg_([12] * 6, "000000"), False)["role"]["how"] == "role"
          and abs(props_minutes_role(sg_([12] * 6, "000000"), False)["proj"] - (12 * sum(W6_) + 0.75 ** 6 * 20.5) / (sum(W6_) + 0.75 ** 6)) < 1e-9      # six games in the role: the flat number still the game before them, at 0.18
          and abs(props_minutes_role(sg_([12] * 10, "0" * 10), False)["proj"] - 12.0) < 1e-9 and abs(props_minutes_role(sg_([40] + [12] * 10, "0" * 11), False)["proj"] - 12.0) < 1e-9   # ten games in the role: the flat number is gone, and the eleventh game back
          and abs(props_minutes_role(sg_([30] * 6, "000000"), True)["proj"] - 30.0) < 1e-9                                                           # never under his own games for a starter
          # a starter's short game among his last five in the role is set aside: 30, 31, 29 and 30 with 27.5 before them at 0.75^5
          and abs(role_sh["proj"] - (74.3203125 + 0.75 ** 5 * 27.5) / (2.48828125 + 0.75 ** 5)) < 1e-9 and round(role_sh["proj"], 2) == 29.66
          and role_sh["short"] == {"how": "out", "min": [7.0], "mean": round((78.2578125 + 0.75 ** 5 * 27.5) / (3.05078125 + 0.75 ** 5), 1), "rise": 4.1} and role_sh["short"]["mean"] == 25.8
          and props_minutes_role([], True) is None and props_minutes_role(sg_([30], "1"), None) is None
          # five starts behind two bench games: his starts' 16 a game weighted, the flat 27.5 before them at 0.75^5 (16.83), where his games of any kind say 16.0
          and pr7_["mrole"] == {"how": "role", "games": 5, "starter": True, "mean": 16.0, "read": 16.8} and abs(pr7_["proj"] - 0.5 * ((16.0 * 3.05078125 + 0.75 ** 5 * 27.5) / (3.05078125 + 0.75 ** 5)) * 0.993) < 0.006
          and any(w.startswith("16.8 minutes projected: his last 5 games as a starter, the recent counting most, with 27.5 (what a rotation man with no game in the role plays) standing as the game before them (season 16.0); his last 7 of any kind say 16.0, 3 of his last 5 starts; the five is confirmed") for w in wr7_)
          # the first games back on the role read: a man in a new role after two of his club's games missed plays 0.90 of it
          and abs(prm_["proj"] - 0.5 * (1 + 0.035 * over_c) * mins_r * 0.90 * 0.993) < 0.006 and prm_["ret"] == {"missed": 2, "f": 0.9, "dmin": round(-0.10 * mins_r, 2)}
          and any(w == "his club has played 2 games since his last: in his first game back from that many a man in a new role plays 0.90 of the read (1,420 such games on the role read over four seasons: 0.94 after one game missed, 0.90 after more), so -2.8 minutes, scored" for w in wrm_)
          and "pull" not in prl_ and "pull" not in pr7_ and not any("his season's mean is" in w for w in wr7_)     # the role read takes no pull toward his season: those minutes were in another role
          and PROPS_ROLE_FLAT == {True: 27.5, False: 20.5} and PROPS_OUT_CHANGE_ROLE == {True: (1.07, -1.77, 0.80, 1.48), False: (0.55, -2.00, 1.45, 0.55)})
    # a combo's defence by its parts; last season's prior at this season's level
    dvs_ = {"pts": {"f": 1.10, "f_this": 1.10, "n_this": 30, "f_last": None, "n_last": 0}, "reb": {"f": 0.90, "f_this": 0.90, "n_this": 30, "f_last": None, "n_last": 0}, "ast": None}
    pd_, wd_ = props_project(dict(prop_, mk="pra", line=46.5), lc["11"]["g"], None, {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "dvp": dvs_["pts"], "dvps": dvs_})
    pd1_, _wd1 = props_project(dict(prop_, line=30.5), lc["11"]["g"], None, {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "dvp": dvs_["pts"], "dvps": {}})
    check("props: a combo reads the defence off each part's own table by his own split of the stat (13 Nov 2026), where the points lean stood for the whole; a single stat as it was",
          abs(pd_["proj"] - 47.0 * (1 + 0.75 * (30 * 0.10 - 8 * 0.10) / 47.0) * (1 - hr_c)) < 0.006 and abs(pd1_["proj"] - 30.0 * 1.075 * 0.993) < 0.006   # on the road: the league's home and road beside it
          and any(w == "Lakers against guards, each part of the stat off its own table: points 1.10x, rebounds 0.90x; by his own split of the stat x1.035, each at 0.75 weight, measured" for w in wd_)
          and props_dvp_lean({"f": 1.10}, "pts") == 0.75 * (1.10 - 1.0) and props_dvp_lean(None, "pts") == 0.0 and abs(props_dvp_lean({"f": 1.10}, "tpm") - 0.04) < 1e-12)
    big_last = dict(("m%d" % k, {"n": "Man %d" % k, "g": [{"min": 36.0, "pts": 20, "reb": 8, "ast": 5, "tpm": 2, "full": True}] * 10}) for k in range(30))
    big_this = dict(("m%d" % k, {"n": "Man %d" % k, "g": [{"min": 36.0, "pts": 18, "reb": 8, "ast": 6, "tpm": 2, "full": True}] * 10}) for k in range(30))
    dr_ = props_prior_drift(big_this, big_last)
    rd_ = props_rate([{"min": 50, "pts": 25}], [{"min": 100, "pts": 60}], "pts", 0.9)
    pdr_, wdr_ = props_project(prop_, lt["11"]["g"], ll["11"]["g"], {"home": False, "pos": "G", "opp_nick": "Lakers", "self_out": "", "drift": {"pts": 0.9}})
    check("props: last season's prior at this season's level (13 Nov 2026): the drift is this season's production over what last season's rates make of the same minutes, from 10,000 minutes of men with both seasons, held inside 0.85 to 1.15, and scales the prior and nothing else",
          abs(dr_["pts"] - 0.9) < 1e-9 and dr_["reb"] == 1.0 and dr_["ast"] == 1.15 and dr_["tpm"] == 1.0 and abs(dr_["pra"] - 32.0 / 33.0) < 1e-9 and dr_["minutes"] == 10800.0
          and props_prior_drift(dict(list(big_this.items())[:20]), big_last)["pts"] == 1.0      # 7,200 minutes: not read yet
          and props_prior_drift(big_this, dict((k, {"g": v["g"][:5]}) for k, v in big_last.items()))["pts"] == 1.0   # 180 minutes a man last season: nobody counts
          and props_prior_drift({}, {})["pts"] == 1.0
          and abs(rd_["rate"] - (25 + 0.6 * 0.9 * 25) / 75.0) < 1e-12 and rd_["prior_raw"] == 0.6 and rd_["drift"] == 0.9 and abs(rd_["prior"] - 0.54) < 1e-12
          and props_rate([{"min": 50, "pts": 25}], [{"min": 100, "pts": 60}], "pts")["drift"] is None and props_rate([{"min": 70, "pts": 35}], None, "pts", 0.9)["drift"] is None
          and abs(pdr_["proj"] - (93.0 + 0.9 * pr_["prior"] * 17.5) / 125.5 * mins_x * 0.993) < 0.006 and pdr_["drift"] == 0.9   # at his 36.1 minutes, on the road
          and any(w.startswith("31.0 points per 36 this season (3 games, 108 minutes), blended with last season's 27.8 (70 of 70 minutes at a quarter, weight 17.5, last season's 30.9 at x0.900, how the men with both seasons are running this season): 30.5 per 36") for w in wdr_)
          and PROPS_DRIFT_MIN == 10000.0 and PROPS_DRIFT_CLAMP == (0.85, 1.15))
    check("props: a prop's name finds the player on one of the two clubs, by roster, by ledger, by surname, else says so",
          props_match_player("Luka Dončić", ("DAL", "LAL"), lt, ll) == ("11", "DAL", "ledger") and props_match_player("L. Doncic", ("DAL", "LAL"), lt, ll) == ("11", "DAL", "surname")
          and props_match_player("Luka Doncic", ("BOS", "MIA"), {}, {}, {"MIA": {"77": "Luka Doncic"}}) == ("77", "MIA", "roster") and props_match_player("Nobody Here", ("DAL", "LAL"), lt, ll) == (None, None, "not in the ledgers")
          and props_match_player("Luka Doncic", ("BOS", "MIA"), lt, ll) == ("11", None, "name only, club unknown") and props_name_key("Jaren Jackson Jr.") == "jaren jackson" and props_name_key("P.J. Washington") == "pj washington")
    check("props: the box for the grade file, by id", nba_props_box(this_games[0]) == {"11": ["Luka Doncic", 36.0, 30, 8, 9, 4], "22": ["Kyrie Irving", 30.0, 20, 4, 5, 2], "44": ["LeBron James", 35.0, 25, 7, 8, 2]})
    check("the date: every slate, the ledgers, the odds and the props run for today; the grades for yesterday",
          all(default_date(m, dt.date(2026, 10, 19)) == "2026-10-19" for m in ("slate", "nhl", "nhl-ledger", "nba", "nba-ledger", "nba-props", "odds"))
          and all(default_date(m, dt.date(2026, 10, 19)) == "2026-10-18" for m in ("grade", "nhl-grade", "nba-grade")))
    check("nhl grade: final with the period score", gr2["finals"] == {"fa": "2", "fh": "3", "f5a": "1", "f5h": "0"})
    check("previous season id", nhl_prev_season("20262027") == "20252026")
    # the odds feed, offline: one event document in The Odds API's shape
    ev = {"id": "abc", "commence_time": "2026-10-13T00:10:00Z", "home_team": "Milwaukee Brewers", "away_team": "Los Angeles Dodgers",
          "bookmakers": [{"key": "fanatics", "markets": [
                              {"key": "totals", "outcomes": [{"name": "Over", "price": 100, "point": 7.0}, {"name": "Under", "price": -120, "point": 7.0}]},
                              {"key": "h2h", "outcomes": [{"name": "Milwaukee Brewers", "price": 110}, {"name": "Los Angeles Dodgers", "price": -130}]},
                              {"key": "spreads", "outcomes": [{"name": "Milwaukee Brewers", "price": -165, "point": 1.5}, {"name": "Los Angeles Dodgers", "price": 135, "point": -1.5}]}]},
                         {"key": "draftkings", "markets": [
                              {"key": "totals", "outcomes": [{"name": "Over", "price": -105, "point": 7.0}, {"name": "Under", "price": -115, "point": 7.0}]}]}]}
    per = {"id": "abc", "bookmakers": [{"key": "fanatics", "markets": [{"key": "totals_1st_5_innings", "outcomes": [{"name": "Over", "price": -110, "point": 3.5}, {"name": "Under", "price": -120, "point": 3.5}]}]}]}
    og = odds_game(ev, "MLB", ["fanatics", "betmgm", "draftkings"], per)
    oi = og["inputs"]
    check("odds: the game date is the US date of a UTC start", og["gdate"] == "2026-10-12" and us_game_date("2026-12-01T01:00:00Z") == "2026-11-30" and us_game_date("2026-10-12T23:30:00Z") == "2026-10-12")
    check("odds: nicknames the sheet uses", og["away"] == "Dodgers" and og["home"] == "Brewers" and odds_nick("Columbus Blue Jackets") == "Blue Jackets" and odds_nick("Utah Mammoth") == "Mammoth" and odds_nick("Boston Red Sox") == "Red Sox" and odds_nick("Portland Trail Blazers") == "Trail Blazers")
    check("odds: the carded book's total, prices, moneyline and run line", og["book"] == "fanatics" and oi["line"] == "7.0" and oi["op"] == "100" and oi["up"] == "-120" and oi["hml"] == "110" and oi["aml"] == "-130" and oi["rl"] == "1.5" and oi["rlh"] == "-165" and oi["rla"] == "135")
    check("odds: the period market", oi["f5line"] == "3.5" and oi["f5op"] == "-110" and oi["f5up"] == "-120")
    shop = json.loads(oi["odds"])
    check("odds: every book's price on each side for the shop", [x[0] for x in shop["total"]["UNDER"]] == ["fanatics", "draftkings"] and shop["total"]["UNDER"][1][1] == -115 and shop["period"]["OVER"][0][1] == -110 and shop["ml"]["HOME"][0][1] == 110)
    import tempfile
    tmp = os.path.join(tempfile.mkdtemp(), "odds-log.json")
    e1 = odds_log_update(tmp, og, "2026-10-12T15:00:00Z")
    og2 = json.loads(json.dumps(og)); og2["inputs"]["line"] = "6.5"; og2["inputs"]["up"] = "105"
    e2 = odds_log_update(tmp, og2, "2026-10-12T22:00:00Z")
    check("odds log: the first number seen is the opener, the latest the close candidate", e1["first"]["line"] == "7.0" and e2["first"]["line"] == "7.0" and e2["last"]["line"] == "6.5" and e2["last"]["at"] == "2026-10-12T22:00:00Z")
    check("odds log: the grade run reads the close", odds_close_for(tmp, "MLB", "2026-10-12", "Dodgers", "Brewers") == {"ctot": "6.5", "cf5": "3.5"} and odds_close_for(tmp, "NHL", "2026-10-12", "Dodgers", "Brewers") is None)
    check("odds log: each snapshot carries the tip", e2["last"]["tip"] == "2026-10-13T00:10:00Z" and e2["first"]["tip"] == "2026-10-13T00:10:00Z")
    # a snapshot taken in play (24 Oct 2026): the opener stands in when it came before tip, nothing when it did not
    inplay = {"first": {"line": "239.5", "h1line": "115.5", "at": "2026-10-23T15:43:47Z"}, "last": {"line": "257.5", "at": "2026-10-23T22:35:10Z"}}
    pick, why = odds_close_pick(inplay, "2026-10-23T20:10Z")
    check("odds log: a last snapshot taken after tip is passed over for the opener, with a note",
          pick == {"ctot": "239.5", "cf5": "115.5"} and why == "The odds run's last snapshot (257.5 at 22:35 UTC) came after tip, an in-play line; the opener 239.5 at 15:43 UTC stands as the close.")
    check("odds log: the tip in the snapshot wins over the one passed, and a pre-tip last snapshot is the close with no note",
          odds_close_pick({"first": inplay["first"], "last": dict(inplay["last"], tip="2026-10-23T23:10:00Z")}, "2026-10-23T20:10Z") == ({"ctot": "257.5"}, None))
    check("odds log: an entry whose only snapshot came after tip gives no close and says so",
          odds_close_pick({"first": inplay["last"], "last": inplay["last"]}, "2026-10-23T20:10Z") == (None, "The odds run's only snapshot (257.5 at 22:35 UTC) came after tip, an in-play line; no close. Type it by hand if you know it."))
    notes_x, notes_y = [], []
    check("odds log: a tip passed by the grade does not override the one in the snapshot", odds_close_for(tmp, "MLB", "2026-10-12", "Dodgers", "Brewers", tip="2026-10-12T21:00:00Z", notes=notes_x) == {"ctot": "6.5", "cf5": "3.5"} and notes_x == [])
    tmp2 = os.path.join(os.path.dirname(tmp), "odds-log-old.json")
    with open(tmp2, "w", encoding="utf-8") as f:
        json.dump({odds_log_key("NBA", "2026-10-23", "Bulls", "Bucks"): inplay}, f)     # an entry written before the tip rode in the snapshot
    check("odds log: the grade run gets the note on its row for an older entry", odds_close_for(tmp2, "NBA", "2026-10-23", "Bulls", "Bucks", tip="2026-10-23T20:10Z", notes=notes_y) == {"ctot": "239.5", "cf5": "115.5"} and len(notes_y) == 1 and "opener 239.5 at 15:43 UTC" in notes_y[0])
    check("odds: a game no book has priced carries a note and no line", odds_game({"id": "x", "commence_time": "2026-10-13T00:00:00Z", "home_team": "A B", "away_team": "C D", "bookmakers": []}, "NHL", ["fanatics"])["notes"] == ["No book in the list has priced this game yet."])
    check("odds: a game that has tipped is left alone by the odds and props runs, one that has not is taken, a missing time is taken",
          odds_started({"commence_time": "2026-10-23T20:00:00Z"}, "2026-10-23T20:25:00Z") is True and odds_started({"commence_time": "2026-10-23T20:00:00Z"}, "2026-10-23T20:00:00Z") is True
          and odds_started({"commence_time": "2026-10-23T23:30:00Z"}, "2026-10-23T20:25:00Z") is False and odds_started({}, "2026-10-23T20:25:00Z") is False)
    # the rest of the subscription (13 Oct 2026): the sharp book, the alternates, the team totals, the credits, the history
    ev2 = json.loads(json.dumps(ev))
    ev2["bookmakers"].insert(0, {"key": "pinnacle", "markets": [
        {"key": "totals", "outcomes": [{"name": "Over", "price": -108, "point": 7.5}, {"name": "Under", "price": -112, "point": 7.5}]},
        {"key": "h2h", "outcomes": [{"name": "Milwaukee Brewers", "price": 115}, {"name": "Los Angeles Dodgers", "price": -125}]}]})
    extra = {"id": "abc", "bookmakers": [{"key": "fanatics", "markets": [
        {"key": "totals_1st_5_innings", "outcomes": [{"name": "Over", "price": -110, "point": 3.5}, {"name": "Under", "price": -120, "point": 3.5}]},
        {"key": "alternate_totals", "outcomes": [{"name": "Over", "price": -150, "point": 6.5}, {"name": "Under", "price": 125, "point": 6.5},
                                                 {"name": "Over", "price": 130, "point": 7.5}, {"name": "Under", "price": -155, "point": 7.5}]},
        {"key": "team_totals", "outcomes": [{"name": "Over", "description": "Milwaukee Brewers", "price": -115, "point": 3.5}, {"name": "Under", "description": "Milwaukee Brewers", "price": -105, "point": 3.5},
                                            {"name": "Over", "description": "Los Angeles Dodgers", "price": -120, "point": 4.5}]}]}]}
    og3 = odds_game(ev2, "MLB", ["pinnacle", "fanatics", "draftkings"], extra)
    sh3, shop3 = json.loads(og3["inputs"]["sharp"]), json.loads(og3["inputs"]["odds"])
    check("odds: the sharp book is read beside the carded line, never carded", og3["book"] == "fanatics" and shop3["book"] == "fanatics" and sh3["book"] == "pinnacle" and sh3["line"] == 7.5 and sh3["op"] == -108 and sh3["hml"] == 115)
    check("odds: a sharp line off the carded one is noted, shown not scored", any(n.startswith("Pinnacle has the total at 7.5 (-108/-112) against the carded 7.0: the sharp line sits higher.") for n in og3["notes"]))
    check("odds: the alternate totals ride in the shop with their prices", [x[2] for x in shop3["alt"]["UNDER"]] == [6.5, 7.5] and shop3["alt"]["OVER"][1][1] == 130)
    check("odds: the team totals ride as each side's own number", shop3["team"]["HOME"]["OVER"][0] == ["fanatics", -115, 3.5] and shop3["team"]["AWAY"]["OVER"][0][2] == 4.5 and "UNDER" not in shop3["team"]["AWAY"])
    check("odds: the period total still fills beside them", og3["inputs"]["f5line"] == "3.5")
    # the first half's team totals (23 Nov 2026): basketball's per-game pull asks for them, and they ride in the shop as period_team
    ev_h1 = {"id": "h1", "commence_time": "2026-11-24T00:10:00Z", "home_team": "Boston Celtics", "away_team": "New York Knicks", "bookmakers": [
        {"key": "draftkings", "markets": [{"key": "totals", "outcomes": [{"name": "Over", "price": -110, "point": 224.5}, {"name": "Under", "price": -110, "point": 224.5}]}]}]}
    extra_h1 = {"id": "h1", "bookmakers": [
        {"key": "draftkings", "markets": [{"key": "totals_h1", "outcomes": [{"name": "Over", "price": -105, "point": 112.5}, {"name": "Under", "price": -115, "point": 112.5}]},
                                          {"key": "team_totals_h1", "outcomes": [{"name": "Over", "description": "Boston Celtics", "price": -110, "point": 58.5}, {"name": "Under", "description": "Boston Celtics", "price": -110, "point": 58.5},
                                                                                 {"name": "Over", "description": "New York Knicks", "price": -102, "point": 54.5}, {"name": "Under", "description": "New York Knicks", "price": -118, "point": 54.5}]}]},
        {"key": "fanduel", "markets": [{"key": "team_totals_h1", "outcomes": [{"name": "Over", "description": "New York Knicks", "price": -112, "point": 53.5}, {"name": "Under", "description": "New York Knicks", "price": -108, "point": 53.5},
                                                                              {"name": "Over", "description": "Somebody Else", "price": -110, "point": 50.5}]}]}]}
    og_h1 = odds_game(ev_h1, "NBA", ["draftkings", "fanduel"], extra_h1)
    shop_h1 = json.loads(og_h1["inputs"]["odds"])
    check("odds: basketball's per-game pull asks for each side's first-half total beside the first-half total (one more market a game), and the shop carries them as period_team: each side's Over and Under at every book, a line for neither club dropped; the other sports ask for what they did",
          odds_event_markets("NBA") == "totals_h1,alternate_totals,team_totals,team_totals_h1" and odds_event_markets("NHL") == "totals_p1,alternate_totals,team_totals" and odds_event_markets("MLB") == "totals_1st_5_innings,alternate_totals,team_totals"
          and shop_h1["period_team"] == {"HOME": {"OVER": [["draftkings", -110, 58.5]], "UNDER": [["draftkings", -110, 58.5]]},
                                         "AWAY": {"OVER": [["draftkings", -102, 54.5], ["fanduel", -112, 53.5]], "UNDER": [["draftkings", -118, 54.5], ["fanduel", -108, 53.5]]}}
          and shop_h1["period"] == {"OVER": [["draftkings", -105, 112.5]], "UNDER": [["draftkings", -115, 112.5]]} and og_h1["inputs"]["h1line"] == "112.5"
          and "period_team" not in shop3 and "team" not in shop_h1)
    # the per-game call falls back (23 Nov 2026): the feed fails a whole call over one market it will not serve, and the first-half total rides in that call
    pulls = []
    def pull_ok(mk): pulls.append(("ok", mk)); return {"markets": mk}
    def pull_new_refused(mk):
        pulls.append(("refuse", mk))
        if "team_totals_h1" in mk: raise RuntimeError("HTTP Error 422: Unprocessable Entity")
        return {"markets": mk}
    def pull_down(mk): pulls.append(("down", mk)); raise RuntimeError("timed out")
    pull_a = odds_event_pull("NBA", pull_ok); pull_b = odds_event_pull("NBA", pull_new_refused); pull_c = odds_event_pull("NBA", pull_down); pull_d = odds_event_pull("NHL", pull_down)
    check("odds: one game's extra markets are asked for in full, and where that call fails once more without basketball's first-half team totals, so the new market can never cost a game its first-half total; a sport with no market of its own is asked once",
          pull_a == ({"markets": "totals_h1,alternate_totals,team_totals,team_totals_h1"}, 1, "")
          and pull_b == ({"markets": "totals_h1,alternate_totals,team_totals"}, 2, "HTTP Error 422: Unprocessable Entity")
          and pull_c == (None, 2, "timed out; and without each side's first half: timed out") and pull_d == (None, 1, "timed out")
          and pulls == [("ok", "totals_h1,alternate_totals,team_totals,team_totals_h1"),
                        ("refuse", "totals_h1,alternate_totals,team_totals,team_totals_h1"), ("refuse", "totals_h1,alternate_totals,team_totals"),
                        ("down", "totals_h1,alternate_totals,team_totals,team_totals_h1"), ("down", "totals_h1,alternate_totals,team_totals"),
                        ("down", "totals_p1,alternate_totals,team_totals")])
    check("odds: the main period line is the number most books post, not one book's alternate, at the first book in the list that posts it",
          odds_main_line([("betmgm", "Over", "", 240, 2.5), ("betmgm", "Under", "", -325, 2.5), ("draftkings", "Over", "", -130, 1.5), ("draftkings", "Under", "", 100, 1.5),
                          ("pinnacle", "Over", "", -122, 1.5), ("pinnacle", "Under", "", 104, 1.5)], ["fanatics", "betmgm", "draftkings"]) == (1.5, -130, 100, "draftkings")
          and odds_main_line([("betmgm", "Over", "", 240, 2.5)], ["betmgm"]) is None and odds_main_line([], ["fanatics"]) is None)
    e3 = odds_log_update(tmp, og3, "2026-10-12T23:00:00Z")
    check("odds log: the sharp book's number rides in the log", e3["last"]["sharp"] == {"line": "7.5", "op": "-108", "up": "-112"} and e3["first"]["line"] == "7.0")
    _last_headers.clear()
    _last_headers.update({"x-requests-last": "3", "x-requests-remaining": "19987"})
    check("odds: the credits come off the headers", odds_credits() == (3, 19987))
    check("odds history: the snapshot stamps", odds_history_at("2025-10-08", "16:00") == "2025-10-08T16:00:00Z" and odds_history_at("2025-10-08", "+02:30") == "2025-10-09T02:30:00Z")
    hist = {"pulled": {}, "games": {}}
    got, ts = odds_history_add(hist, "NHL", {"timestamp": "2025-10-08T15:55:00Z", "data": [{"commence_time": "2025-10-08T23:00:00Z", "home_team": "Boston Bruins", "away_team": "New York Rangers", "bookmakers": [
        {"key": "fanatics", "markets": [{"key": "totals", "outcomes": [{"name": "Over", "price": -110, "point": 6.0}, {"name": "Under", "price": -110, "point": 6.0}]}]},
        {"key": "pinnacle", "markets": [{"key": "totals", "outcomes": [{"name": "Over", "price": -105, "point": 6.5}, {"name": "Under", "price": -115, "point": 6.5}]},
                                        {"key": "h2h", "outcomes": [{"name": "Boston Bruins", "price": -130}, {"name": "New York Rangers", "price": 110}]}]}]}]}, "2025-10-08 16:00")
    hg = hist["games"]["NHL|2025-10-08|Rangers @ Bruins"]
    check("odds history: a snapshot folds in per game, per book", got == 1 and ts == "2025-10-08T15:55:00Z" and hg["snaps"][ts]["fanatics"] == [6.0, -110, -110]
          and hg["snaps"][ts]["pinnacle"] == [6.5, -105, -115, -130, 110] and hist["pulled"]["2025-10-08 16:00"]["games"] == 1)
    hist_nba = {"pulled": {}, "games": {}}
    got_n, ts_n = odds_history_add(hist_nba, "NBA", {"timestamp": "2024-10-22T22:30:00Z", "data": [{"commence_time": "2024-10-22T23:30:00Z", "home_team": "Boston Celtics", "away_team": "New York Knicks", "bookmakers": [
        {"key": "fanatics", "markets": [{"key": "h2h", "outcomes": [{"name": "Boston Celtics", "price": -320}, {"name": "New York Knicks", "price": 255}]}]},
        {"key": "pinnacle", "markets": [{"key": "h2h", "outcomes": [{"name": "Boston Celtics", "price": -300}, {"name": "New York Knicks", "price": 265}]}]}]}]}, "2024-10-22 22:30")
    hgn = hist_nba["games"].get("NBA|2024-10-22|Knicks @ Celtics") or {"snaps": {}}
    check("odds history (NBA): a moneyline-only snapshot folds in with the totals blank and the two prices, keyed like the ledger", got_n == 1 and hgn["snaps"].get(ts_n, {}).get("fanatics") == [None, None, None, -320, 255]
          and hgn["snaps"][ts_n]["pinnacle"] == [None, None, None, -300, 265] and hgn["away"] == "Knicks" and hgn["home"] == "Celtics")
    tmp_h = tempfile.mkdtemp()
    with open(nba_ledger_path(tmp_h, "2026-27"), "w", encoding="utf-8") as f:
        json.dump({"format": NBA_LEDGER_FORMAT, "season": "2026-27", "games": [{"id": str(k), "date": "2026-10-%02d" % d, "away": "BOS", "home": "NYK"} for k, d in enumerate([13, 13, 14, 15, 16, 17, 18, 19, 20])]}, f)
    nba_hist_dates = odds_history_dates("NBA", "2026-27", tmp_h)
    check("odds history (NBA): the dates come from the NBA ledger's game days (the season spelt either way), the calendar without one",
          nba_hist_dates[0] == "2026-10-13" and nba_hist_dates[-1] == "2026-10-20" and len(nba_hist_dates) == 8 and odds_history_dates("NBA", "202627", tmp_h) == nba_hist_dates
          and odds_history_dates("NBA", "2024-25", tempfile.mkdtemp())[0] == "2024-10-20" and odds_history_dates("NBA", "2024-25", tempfile.mkdtemp())[-1] == "2025-04-15"
          and odds_history_path(tempfile.mkdtemp(), "NBA", "2024-25").endswith("odds-history-NBA-2024-25.json"))
    # the spread rides in the history from 25 Oct 2026, after the moneylines
    hist_sp = {"pulled": {}, "games": {}}
    odds_history_add(hist_sp, "NBA", {"timestamp": "2026-10-22T22:30:00Z", "data": [{"commence_time": "2026-10-22T23:30:00Z", "home_team": "Boston Celtics", "away_team": "New York Knicks", "bookmakers": [
        {"key": "fanatics", "markets": [{"key": "totals", "outcomes": [{"name": "Over", "price": -110, "point": 221.5}, {"name": "Under", "price": -110, "point": 221.5}]},
                                        {"key": "spreads", "outcomes": [{"name": "Boston Celtics", "price": -108, "point": -2.5}, {"name": "New York Knicks", "price": -112, "point": 2.5}]}]}]}]}, "2026-10-22 22:30")
    check("odds history: the spread rides after the moneylines, with the moneylines blank when the call had none",
          hist_sp["games"]["NBA|2026-10-22|Knicks @ Celtics"]["snaps"]["2026-10-22T22:30:00Z"]["fanatics"] == [221.5, -110, -110, None, None, -2.5, -108, -112])
    # the period lines' history (25 Oct 2026): one event document parsed
    pp = odds_periods_parse({"home_team": "Boston Celtics", "away_team": "New York Knicks", "bookmakers": [
        {"key": "fanatics", "markets": [{"key": "totals_h1", "outcomes": [{"name": "Over", "price": -110, "point": 112.5}, {"name": "Under", "price": -110, "point": 112.5}]},
                                        {"key": "totals_q1", "outcomes": [{"name": "Over", "price": -115, "point": 56.5}, {"name": "Under", "price": -105, "point": 56.5}]},
                                        {"key": "team_totals", "outcomes": [{"name": "Over", "description": "Boston Celtics", "price": -110, "point": 114.5}, {"name": "Under", "description": "Boston Celtics", "price": -110, "point": 114.5},
                                                                             {"name": "Over", "description": "New York Knicks", "price": -105, "point": 107.5}, {"name": "Under", "description": "New York Knicks", "price": -115, "point": 107.5}]}]},
        {"key": "draftkings", "markets": [{"key": "totals_h1", "outcomes": [{"name": "Over", "price": -112, "point": 113.0}, {"name": "Under", "price": -108, "point": 113.0}]}]}]})
    check("odds periods: the first half and the quarter per book, the team totals by side",
          pp["totals_h1"] == {"fanatics": [112.5, -110, -110], "draftkings": [113.0, -112, -108]} and pp["totals_q1"] == {"fanatics": [56.5, -115, -105]}
          and pp["team_totals"] == {"fanatics": {"home": [114.5, -110, -110], "away": [107.5, -105, -115]}} and odds_periods_path(".", "NBA", "2025-26") == os.path.join(".", "odds-periods-NBA-2025-26.json"))
    # 11 Nov 2026: a book that lists several points keeps its MAIN one with that point's own prices. The parse before kept the first
    # team-total point with the last prices (here 112.5 at +104/-132) and a period total's last point (115.5 at +150/-190)
    pp2 = odds_periods_parse({"home_team": "Boston Celtics", "away_team": "New York Knicks", "bookmakers": [
        {"key": "betrivers", "markets": [
            {"key": "team_totals", "outcomes": [
                {"name": "Over", "description": "Boston Celtics", "price": -150, "point": 112.5}, {"name": "Under", "description": "Boston Celtics", "price": 118, "point": 112.5},
                {"name": "Over", "description": "Boston Celtics", "price": -128, "point": 113.5}, {"name": "Under", "description": "Boston Celtics", "price": 100, "point": 113.5},
                {"name": "Over", "description": "Boston Celtics", "price": -112, "point": 114.5}, {"name": "Under", "description": "Boston Celtics", "price": -114, "point": 114.5},
                {"name": "Over", "description": "Boston Celtics", "price": 104, "point": 115.5}, {"name": "Under", "description": "Boston Celtics", "price": -132, "point": 115.5},
                {"name": "Over", "description": "New York Knicks", "price": -105, "point": 107.5},      # one side priced: kept as it stands
                {"name": "Over", "description": "Chicago Bulls", "price": -110, "point": 99.5}]},       # a club not in the game: dropped
            {"key": "totals_h1", "outcomes": [
                {"name": "Over", "price": -110, "point": 112.5}, {"name": "Under", "price": -110, "point": 112.5},
                {"name": "Over", "price": 150, "point": 115.5}, {"name": "Under", "price": -190, "point": 115.5}]},
            {"key": "totals_q1", "outcomes": [{"name": "Over", "price": -108, "point": 56.5}, {"name": "Under", "price": -112, "point": 57.5}]},
            {"key": "totals_q3", "outcomes": [{"name": "Over", "price": "x", "point": 55.5}]}]}]})
    check("odds periods: a book that lists several points keeps its MAIN one, the pair priced nearest even, with that point's own prices, never the first point with the last prices; a period total's alternate listed last is not its line; a side with one price is kept as it stands and nothing unpriced is kept",
          pp2["team_totals"] == {"betrivers": {"home": [114.5, -112, -114], "away": [107.5, -105, None]}} and pp2["totals_h1"] == {"betrivers": [112.5, -110, -110]}
          and pp2["totals_q1"] == {"betrivers": [56.5, -108, None]} and "totals_q3" not in pp2
          and odds_periods_main({110.5: [-140, 110], 111.5: [-110, -110], 112.5: [-110, -110]}) == [111.5, -110, -110]
          and odds_periods_main({110.5: [-110, -110], 111.5: [-140, 110]}) == [110.5, -110, -110] and odds_periods_main({}) is None and odds_periods_main({1.5: [None, None]}) is None)
    # the hockey play-by-play (29 Oct 2026): ESPN's events compact, the strength state and the clock kept, penalties and goalie changes with their text
    summ_h = {"boxscore": {"teams": [{"team": {"id": "1"}, "homeAway": "home"}, {"team": {"id": "7"}, "homeAway": "away"}]},
              "gameInfo": {"officials": [{"displayName": "Steve Barton", "position": {"name": "Linesman"}}, {"displayName": "Dan O'Rourke", "position": {"name": "Referee"}}]},
              "plays": [{"type": {"text": "Period Start"}, "text": "Start of 1st Period", "period": {"number": 1}, "clock": {"displayValue": "0:00"}, "homeScore": 0, "awayScore": 0},
                        {"type": {"text": "Hit"}, "text": "A hit B", "period": {"number": 1}, "clock": {"displayValue": "0:35"}, "team": {"id": "1"}, "strength": {"text": "Even Strength"}, "homeScore": 0, "awayScore": 0},
                        {"type": {"text": "Penalty"}, "text": "Nikita Zadorov Holding against Jesperi Kotkaniemi", "period": {"number": 1}, "clock": {"displayValue": "13:31"}, "team": {"id": "1"}, "strength": {"text": "Even Strength"}, "homeScore": 0, "awayScore": 0},
                        {"type": {"text": "Shot"}, "text": "X shot saved", "period": {"number": 1}, "clock": {"displayValue": "14:02"}, "team": {"id": "7"}, "strength": {"text": "Power Play"}, "homeScore": 0, "awayScore": 0},
                        {"type": {"text": "High sticking", "penaltyMinutes": "4", "penaltyType": "Double Minor"}, "text": "Eetu Luostarinen High-sticking - double minor against Rickard Rakell", "period": {"number": 2}, "clock": {"displayValue": "2:38"}, "team": {"id": "7"}, "strength": {"text": "Even Strength"}, "homeScore": 0, "awayScore": 0},
                        {"type": {"text": "Goal"}, "text": "Casey Mittelstadt Goal (4) Wrist Shot", "period": {"number": 3}, "clock": {"displayValue": "1:27"}, "team": {"id": "1"}, "strength": {"text": "Even Strength"}, "scoringPlay": True, "homeScore": 1, "awayScore": 0},
                        {"type": {"text": "Goalie"}, "text": "Goalie pulled: Frederik Andersen for the extra attacker", "period": {"number": 3}, "clock": {"displayValue": "18:40"}, "team": {"id": "7"}, "homeScore": 1, "awayScore": 0},
                        {"type": {"text": "Shootout"}, "text": "Shootout attempt", "period": {"number": 5}, "clock": {"displayValue": "0:00"}, "team": {"id": "7"}, "homeScore": 1, "awayScore": 1},
                        {"type": {"text": "End of Game"}, "text": "End of Game", "period": {"number": 5}, "clock": {"displayValue": "0:00"}, "homeScore": 2, "awayScore": 1}]}
    ph = nhl_pbp_compact({"id": "401802532", "date": "2025-11-01", "away": "CAR", "home": "BOS", "fa": 1, "fh": 2}, summ_h)
    check("nhl play-by-play: ESPN's events compact with the strength state, the clock in seconds into the period, the penalty and goalie texts kept, hits dropped but counted, the officials and the end",
          ph["n"] == 8 and ph["kinds"]["Hit"] == 1 and ph["plays"][1] == [1, 811.0, "P", 1, "E", 0, 0, "Nikita Zadorov Holding against Jesperi Kotkaniemi"] and ph["plays"][2][2:5] == ["S", 0, "P"]
          and ph["plays"][3] == [2, 158.0, "P", 0, "E", 0, 0, "Eetu Luostarinen High-sticking - double minor against Rickard Rakell [Double Minor 4]"]
          and ph["plays"][4][:3] == [3, 87.0, "G"] and ph["plays"][5][2] == "GC" and ph["plays"][5][7].startswith("Goalie pulled") and ph["plays"][6][2] == "X" and ph["end"] == "SO" and ph["off"] == [["Steve Barton", "L"], ["Dan O'Rourke", "R"]]
          and ph["v"] == NHL_PBP_VERSION and nhl_pbp_stale({"off": ["Steve Barton"]}) and nhl_pbp_stale({"v": 2, "off": [["A", "R"]]}) and not nhl_pbp_stale(ph)
          and nhl_espn_code("NJ", "Devils") == "NJD" and nhl_espn_code("TB", None) == "TBL" and nhl_espn_code("BOS", "Bruins") == "BOS")
    check("odds-periods: hockey takes the ledger's eight-digit season and pulls the first-period total and the team totals by default (29 Oct 2026)",
          nhl_season8("2025-26") == "20252026" and nhl_season8("20252026") == "20252026" and nhl_season8("2024") == "20242025" and ODDS_PERIODS_MARKETS_NHL == "totals_p1,team_totals"
          and odds_periods_path(".", "NHL", "20252026") == os.path.join(".", "odds-periods-NHL-20252026.json") and ODDS_PERIOD["NHL"] == "totals_p1")
    check("odds history: the dates come from the calendar without a ledger, or from the range", odds_history_dates("NHL", "20252026", tempfile.mkdtemp())[0] == "2025-10-01"
          and odds_history_dates("NHL", "x", ".", "2025-10-08", "2025-10-10") == ["2025-10-08", "2025-10-09", "2025-10-10"])
    # the team-total gap rule, re-tested (11 Nov 2026): 24 canned games, the three files' own shapes, each number the mode reports worked by hand
    gr_led, gr_per, gr_hist = [], {"format": ODDS_PERIODS_FORMAT, "games": {}}, {"format": ODDS_HISTORY_FORMAT, "games": {}}
    for gi in range(24):
        gd = "2025-11-%02d" % (gi + 1)
        gk = odds_log_key("NBA", gd, "Hawks", "Magic")
        up_half = gi < 12                                   # twelve games with FanDuel's home line a point and a half ABOVE the number, twelve BELOW
        under_hits = gi < 9 or 12 <= gi < 17                # the home club lands under the line in nine of the first twelve and five of the last
        fd_home = 112.0 + (1.5 if up_half else -1.5)        # the number every book implies at home: (220 - -4) / 2 = 112
        gr_led.append({"date": gd, "away": "ATL", "home": "ORL", "an": "Hawks", "hn": "Magic", "fa": 100, "fh": int(fd_home - 4.5) if under_hits else int(fd_home + 4.5)})
        gr_per["games"][gk] = {"sport": "NBA", "gdate": gd, "away": "Hawks", "home": "Magic", "start": gd + "T23:10:00Z", "mk": {"team_totals": {
            "fanduel": {"home": [fd_home, -110, -110], "away": [108.5, -110, -110]},
            "betmgm": {"home": [112.5, -115, -105], "away": [108.0, -110, -110]},
            "betrivers": {"home": [110.5, -148, -129], "away": [108.0, None, -110]},      # an alternate's number with two lines' prices; and a side with one price
            "draftkings": {"home": [112.5, -110, -110]}}}}
        gr_hist["games"][gk] = {"sport": "NBA", "gdate": gd, "away": "Hawks", "home": "Magic", "start": gd + "T23:10:00Z", "snaps": {
            gd + "T16:00:00Z": {"fanduel": [218.0, -110, -110, -150, 130, -3.0, -110, -110]},           # the noon snapshot: not the last before tip
            gd + "T22:30:00Z": {"fanduel": [220.0, -110, -110, -150, 130, -4.0, -110, -110], "draftkings": [220.5, -110, -110, -150, 130, -3.5, -110, -110],
                                "betmgm": [220.0, -110, -110, -150, 130, -4.0, -110, -110], "pinnacle": [220.0, -105, -105, -155, 140, -4.0, -105, -105], "caesars": [221.0, -110, -110]},
            gd + "T23:30:00Z": {"fanduel": [230.0, -110, -110, -150, 130, -9.0, -110, -110]}}}           # after the tip: never read
    gr_rows = gap_retest_readings(gr_led, gr_per, gr_hist)
    gr_fd = [r for r in gr_rows if r["book"] == "fanduel" and r["side"] == "home"]
    gr_own, gr_mkt, gr_sc = gap_retest_tally(gr_fd, "own"), gap_retest_tally(gr_fd, "market"), gap_retest_tally([r for r in gr_rows if r["first"] and r["side"] == "home"], "scored")
    gr_stamp, gr_snap = gap_retest_snapshot(gr_hist["games"][odds_log_key("NBA", "2025-11-01", "Hawks", "Magic")])
    check("gap retest: the last full-game snapshot before tip is read, the noon one and the one after the tip are not, and the tip sits forty minutes on",
          gr_stamp == "2025-11-01T22:30:00Z" and gap_retest_book(gr_snap, "fanduel") == (220.0, -4.0) and gap_retest_book(gr_snap, "caesars") is None
          and gap_retest_minutes(gr_stamp, "2025-11-01T23:10:00Z") == 40.0 and gap_retest_snapshot({}) == (None, {}) and all(r["lag"] == 40.0 for r in gr_rows))
    check("gap retest: a book's own number, the market's (the middle of the OTHER books, three or more) and the US books' mean are three numbers",
          gap_retest_implied((220.0, -4.0), "home") == 112.0 and gap_retest_implied((220.0, -4.0), "away") == 108.0 and gap_retest_implied(None, "home") is None
          and gap_retest_market(gr_snap, skip="fanduel") == (220.0, -4.0) and gap_retest_market(gr_snap, skip="draftkings") == (220.0, -4.0)
          and gap_retest_market({"fanduel": [220.0, 0, 0, 0, 0, -4.0], "betmgm": [221.0, 0, 0, 0, 0, -3.0]}) is None
          and abs(gap_retest_mean(gr_snap)[0] - 220.1667) < 1e-3 and abs(gap_retest_mean(gr_snap)[1] + 3.8333) < 1e-3 and gap_retest_median([3, 1, 2]) == 2 and gap_retest_median([4, 1, 2, 3]) == 2.5 and gap_retest_median([]) is None)
    check("gap retest: every line with both prices is a reading; a pair of prices that cannot be one line's is marked, a side with one price is left out, and the backtest's own book is named",
          len(gr_rows) == 24 * 6 and len(gr_fd) == 24 and all(r["clean"] for r in gr_fd) and all(not r["clean"] for r in gr_rows if r["book"] == "betrivers")
          and not any(r["book"] == "betrivers" and r["side"] == "away" for r in gr_rows) and {r["book"] for r in gr_rows if r["first"]} == {"betmgm"}
          and all(abs(r["own"] - 112.0) < 1e-9 and abs(r["market"] - 112.0) < 1e-9 and abs(r["scored"] - 112.0) < 1e-3 for r in gr_fd)
          and all(r["own"] is None and r["market"] is not None for r in gr_rows if r["book"] == "betrivers"))
    check("gap retest: FanDuel's home line a point and a half off its own number on all 24, the call 16-8 (the under above 9-3, the over below 7-5) for +6.55 units at -110, the slope of the over on the gap -0.111 a point",
          gr_own["n"] == 24 and gr_own["calls"] == 24 and (gr_own["w"], gr_own["l"], gr_own["p"]) == (16, 8, 0) and gr_own["under"] == [9, 3] and gr_own["over"] == [7, 5]
          and abs(gr_own["units"] - (16 * 100.0 / 110 - 8)) < 1e-9 and abs(gr_own["slope"] + 0.1111) < 1e-3 and gr_own["t"] is not None and gr_own["t"] < 0 and abs(gr_own["sd"] - 1.5) < 1e-9
          and (gr_mkt["w"], gr_mkt["l"]) == (16, 8) and gr_sc["n"] == 24 and gr_sc["calls"] == 0 and (gr_sc["w"], gr_sc["l"]) == (0, 0))
    gr_best = gap_retest_best(gr_rows, "market")
    gr_rep = "\n".join(gap_retest_report(gr_rows, "NBA canned"))
    check("gap retest: one call a game a side at the three apps takes the line furthest from the number, and the report carries the three readings side by side with the books' counts",
          len(gr_best) == 24 and {r["book"] for r in gr_best} == {"fanduel"} and len(gap_retest_best(gr_rows, "market", gap_min=2.0)) == 0
          and "=== NBA canned · 24 games with a team total and a final, 24 of them with a full-game snapshot before tip ===" in gr_rep
          and "the line the backtest read (Fanatics, else the first book by name), by book: betmgm 48" in gr_rep and "betrivers 24 of 24" in gr_rep and "fanduel 0 of 48" in gr_rep
          and "gap of a point or more on 24 of 24 (100%, sd 1.50) · the call 16-8 (66.7%) +6.5u · under above 9-3, over below 7-5 · slope -0.111 a point (t -1.7)" in gr_rep
          and "a call on 24 games · the call 16-8 (66.7%) +6.5u · under above 9-3, over below 7-5" in gr_rep and gr_rep.count("a call on 24 games") == 5 and gr_rep.count("no reading") == 9
          and gr_rep.count("the three apps, one call a game (the biggest gap)") == 4 and "tips within 90 minutes of the snapshot" in gr_rep and "no reading" in gr_rep)
    gr_dir = tempfile.mkdtemp()
    gr_log = []
    gr_path0 = make_nba_gap_retest(gr_dir, gr_log.append)
    with open(nba_ledger_path(gr_dir, "2025-26"), "w", encoding="utf-8") as f:
        json.dump({"format": NBA_LEDGER_FORMAT, "season": "2025-26", "games": gr_led}, f)
    with open(odds_periods_path(gr_dir, "NBA", "2025-26"), "w", encoding="utf-8") as f:
        json.dump(gr_per, f)
    with open(odds_history_path(gr_dir, "NBA", "2025-26"), "w", encoding="utf-8") as f:
        json.dump(gr_hist, f)
    gr_log2 = []
    gr_path = make_nba_gap_retest(gr_dir, gr_log2.append)
    with open(gr_path, encoding="utf-8") as f:
        gr_txt = f.read()
    check("gap retest: the mode reads the three files of a season from the folder, writes nba-gap-retest.txt with the folder it read, names what is missing, says the lines were bought and are copied not pulled again and that the ledger alone is free to build, and spends nothing",
          os.path.basename(gr_path0) == GAP_RETEST_FILE and any("2025-26: not read, nba-ledger-202526.json and odds-periods-NBA-2025-26.json and odds-history-NBA-2025-26.json missing from this folder." in x
                                                                    and "odds-periods-NBA-2025-26.json and odds-history-NBA-2025-26.json were bought with credits: copy them here from the folder that has them; do not pull them again." in x
                                                                    and "nba-ledger-202526.json is free to build (Run NBA ledger.bat, season 2025-26)." in x
                                                                    and "Run NBA period lines.bat" not in x and "Run NBA lines history.bat" not in x for x in gr_log)
          and "2024-25: not read, nba-ledger-202425.json and odds-periods-NBA-2024-25.json and odds-history-NBA-2024-25.json missing from this folder." in gr_txt and ("Folder read: " + os.path.abspath(gr_dir)) in gr_txt
          and os.path.basename(gr_path) == GAP_RETEST_FILE and "=== NBA 2025-26 · 24 games with a team total and a final" in gr_txt and "2024-25: not read" in gr_txt and "the seasons together" not in gr_txt
          and "THE TEAM-TOTAL GAP RULE, RE-TESTED" in gr_txt and any("2025-26: 144 team-total lines read on 24 games." == x for x in gr_log2))
    gr_dir1 = tempfile.mkdtemp()
    with open(nba_ledger_path(gr_dir1, "2025-26"), "w", encoding="utf-8") as f:
        json.dump({"format": NBA_LEDGER_FORMAT, "season": "2025-26", "games": gr_led}, f)
    with open(odds_history_path(gr_dir1, "NBA", "2025-26"), "w", encoding="utf-8") as f:
        json.dump(gr_hist, f)
    gr_log1 = []
    make_nba_gap_retest(gr_dir1, gr_log1.append, "2025-26")
    check("gap retest: one bought file missing is named alone, to copy and not to pull, and no bat is named for it",
          any(x == "2025-26: not read, odds-periods-NBA-2025-26.json missing from this folder. odds-periods-NBA-2025-26.json was bought with credits: copy it here from the folder that has it; do not pull it again." for x in gr_log1)
          and not any(".bat" in x for x in gr_log1 if x.startswith("2025-26")))
    gr_per_main = json.loads(json.dumps(gr_per))
    for gr_g in gr_per_main["games"].values():
        gr_g["main"] = 1
    gr_rows_main = gap_retest_readings(gr_led, gr_per_main, gr_hist)
    gr_rep_main = "\n".join(gap_retest_report(gr_rows_main, "NBA canned"))
    check("gap retest: the report says how its lines were kept, by the mark the pull leaves on a game from 11 Nov 2026: the old way (the first point with the last prices, where a book that lists several carries an alternate, and which books to read instead) or each book's main line; and the file opens with what the first reading found",
          "kept the old way, 24 of 24 games" in gr_rep and "Read B and C on the books that list one point: DraftKings, FanDuel, BetMGM." in gr_rep and "every game's lines are the books' main ones" not in gr_rep
          and "every game's lines are the books' main ones (pulled from 11 Nov 2026)." in gr_rep_main and "kept the old way" not in gr_rep_main
          and all(not r["main"] for r in gr_rows) and all(r["main"] for r in gr_rows_main) and len(gr_rows_main) == len(gr_rows)
          and "Read on 11 Nov 2026, both seasons (674 games of 2025-26, 554 of 2024-25): the edge sat on BetRivers' line alone" in gr_txt
          and "the call went 212-210 at home and 222-210 away over the two" in gr_txt and "The rule is a watch on the page." in gr_txt)
    # the NBA ledger (15 Oct 2026), offline: the feed's shapes, canned
    check("nba: the season from a date", nba_season_id("2026-10-15") == "2026-27" and nba_season_id("2027-04-10") == "2026-27" and nba_season_id("2027-07-01") == "2026-27" and nba_season_id("2027-08-15") == "2027-28")
    check("nba: season spellings", nba_norm_season("2024-25") == "2024-25" and nba_norm_season("2024") == "2024-25" and nba_norm_season("20242025") == "2024-25" and nba_norm_season("202425") == "2024-25")
    check("nba: minutes in the feed's shapes", abs(nba_minutes("PT34M12.00S") - 34.2) < 1e-9 and abs(nba_minutes("34:30") - 34.5) < 1e-9 and nba_minutes("") == 0.0 and nba_minutes(None) == 0.0 and nba_minutes("PT00M00.00S") == 0.0 and abs(nba_minutes("PT240M") - 240.0) < 1e-9)
    # (90 - 10 + 12 + 0.44 x 25 = 103.0) and (86 - 8 + 14 + 0.44 x 20 = 100.8): 101.9 a side over 48 minutes
    check("nba: pace from the two box lines", nba_pace({"fga": 90, "fta": 25, "oreb": 10, "tov": 12, "min": 240.0}, {"fga": 86, "fta": 20, "oreb": 8, "tov": 14, "min": 240.0}) == 101.9
          and nba_pace({"fga": 90, "fta": 25, "oreb": 10, "tov": 12, "min": 265.0}, {"fga": 86, "fta": 20, "oreb": 8, "tov": 14, "min": 265.0}) == round(101.9 * 48 / 53.0, 1))
    nba_canned = _canned_nba()
    def fake_nba(url, tries=3, headers=None, timeout=25, cache=True):
        for key, payload in nba_canned:
            if key in url:
                return payload
        raise RuntimeError("no canned payload for " + url)
    check("nba: the US date from the box score's Eastern clock, or UTC less five hours",
          nba_box_date({"gameEt": "2024-10-22T19:30:00Z"}) == "2024-10-22" and nba_box_date({"gameTimeUTC": "2024-10-23T02:30:00Z"}) == "2024-10-22" and nba_box_date({}) is None)
    fetch_json = fake_nba
    try:
        gl = nba_games_from_log("2024-25")
        lines3 = []
        e1 = nba_game_entry(gl[0], lines3.append)       # the CDN box score
        e2 = nba_game_entry(gl[1], lines3.append)       # not on the CDN: the stats site's two documents
        sch = nba_games_from_schedule("2026-10-25")
    finally:
        fetch_json = real
    check("nba log: one entry a game from two rows, home and away by the matchup", len(gl) == 2 and gl[0] == {"id": "0022400001", "date": "2024-10-22", "away": "NYK", "home": "BOS", "fa": 109, "fh": 132}
          and gl[1]["home"] == "LAL" and gl[1]["away"] == "MIN" and gl[1]["fa"] == 103)
    check("nba box (CDN): quarters, overtime, the end, the team lines and pace",
          e1["qa"] == [28, 25, 30, 26] and e1["qh"] == [35, 31, 33, 33] and e1["ota"] == [] and e1["end"] == "REG" and e1["sa"]["fga"] == 90 and e1["sh"]["tov"] == 14 and e1["pace"] == 101.9 and e1["detail"] is True)
    check("nba box (CDN): every man who played with his minutes, starters flagged; the inactive and the DNPs listed with the reason",
          e1["pa"][0][:6] == [201, "Jalen B", 1, 34.2, 25, -12] and e1["pa"][1][2] == 0 and len(e1["pa"]) == 2 and e1["oa"] == [[203, "Hurt Guy", "Injury/Illness - Left Knee"], [204, "Benched Guy", "DNP - Coach's Decision"]]
          and e1["ph"][0][1] == "Jayson T" and e1["oh"] == [])
    check("nba box: the player line carries the box stats (19 Oct 2026) and reads as a dict either length",
          len(e1["pa"][0]) == 18 and nba_player_dict(e1["pa"][0])["full"] is True and nba_player_dict(e1["pa"][0])["reb"] == 0
          and nba_player_dict([201, "Jalen B", 1, 34.2, 25, -12]) == {"id": "201", "n": "Jalen B", "st": 1, "min": 34.2, "pts": 25, "pm": -12, "reb": None, "ast": None, "tpm": None, "fga": None, "fta": None, "tov": None, "stl": None, "blk": None, "fgm": None, "ftm": None, "pos": None, "tpa": None, "full": False}
          and nba_player_line("9", "X", True, 31.26, "20", None, reb="7", pos="PG") == ["9", "X", 1, 31.3, 20, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, "PG", None])
    check("nba box (stats site): quarters from the summary's line score, starters by position, the DNP comment",
          e2["qa"] == [20, 30, 25, 28] and e2["qh"] == [30, 28, 20, 25] and e2["ota"] == [5] and e2["oth"] == [10] and e2["end"] == "OT" and e2["pa"][0][:6] == [301, "Anthony E", 1, 38.5, 30, 4] and len(e2["pa"][0]) == 18 and e2["pa"][0][-1] is None
          and e2["oa"] == [[302, "Sat Out", "DNP - Injury/Illness"]] and e2["pace"] is not None and e2["detail"] is True and any("trying the stats site" in l for l in lines3))
    check("nba schedule (CDN): this season's finals only, dates normalised", sch == [{"id": "0022600003", "date": "2026-10-22", "away": "GSW", "home": "LAL", "fa": 110, "fh": 115}])
    check("nba box: tip-off and the crew ride along for the rest, travel and referee tests",
          e1["t"] == "2024-10-22T23:30:00Z" and e1["off"] == ["Scott Foster", "Tony Brothers"] and e2["off"] == ["Marc Davis"] and e2["t"] is None)
    m3 = nba_measure([e1, e2])
    check("nba measure: points, home margin, overtime, the first half's share, pace", m3["games"] == 2 and m3["points_per_game"] == (241 + 211) / 2.0 and m3["home_margin"] == (23 + 5) / 2.0 and m3["ot_rate"] == 0.5
          and abs(m3["first_half_share"] - (28 + 25 + 35 + 31 + 20 + 30 + 30 + 28) / float(241 + 206)) < 1e-9 and m3["pace"] is not None)
    tmp3 = tempfile.mkdtemp()
    # the stats site's game log as the source (ESPN's scoreboard not answering): the CDN box for one game, the stats documents for the other
    canned_no_espn = [x for x in nba_canned if not x[0].startswith("scoreboard?")]
    def fake_nba_noespn(url, tries=3, headers=None, timeout=25, cache=True):
        for key, payload in canned_no_espn:
            if key in url:
                return payload
        raise RuntimeError("no canned payload for " + url)
    fetch_json = fake_nba_noespn
    try:
        lines4 = []
        p3 = make_nba_ledger("2026-10-15", tmp3, lines4.append, "2024-25")
        with open(p3, "r", encoding="utf-8") as f:
            led3 = json.load(f)
        p4 = make_nba_ledger("2026-10-15", tmp3, lines4.append, "2024-25")   # again: nothing to fetch
        new3 = tempfile.mkdtemp()   # a new folder (12 Nov 2026): the ledger run carries on from the copy found in the old one
        LEDGER_FIND.update(on=True, roots=[(new3, 1), (tmp3, 0)])
        try:
            lines5 = []
            p5 = make_nba_ledger("2026-10-15", new3, lines5.append, "2024-25")
            with open(p5, "r", encoding="utf-8") as f:
                led5 = json.load(f)
        finally:
            LEDGER_FIND.update(on=False, roots=None)
    finally:
        fetch_json = real
    check("a ledger left in another folder: the ledger run in a new folder copies the season's file in from the old one and carries on from it, fetching nothing",
          os.path.dirname(p5) == new3 and os.path.basename(p5) == "nba-ledger-202425.json" and [g["id"] for g in led5["games"]] == [g["id"] for g in led3["games"]]
          and lines5[0].startswith("nba-ledger-202425.json is not in this folder (%s). Looking for it" % os.path.abspath(new3))
          and lines5[1] == "  Found in %s: 2 games. Copied into this folder; it is read from here from now on." % os.path.abspath(tmp3)
          and any("2 games already in the ledger with detail" in l for l in lines5) and any("0 games to fetch" in l for l in lines5) and not os.path.exists(p5 + ".part"))
    check("nba ledger (stats log): a past season's file, with detail, the measure and the through date; a second run fetches nothing",
          led3["format"] == NBA_LEDGER_FORMAT and led3["season"] == "2024-25" and len(led3["games"]) == 2 and led3["through"] == "2025-06-30" and led3["measure"]["games"] == 2
          and os.path.basename(p3) == "nba-ledger-202425.json" and p4 == p3 and any("0 games to fetch" in l for l in lines4) and any("League game log: 2" in l for l in lines4))
    # neither ESPN nor the stats site: the ids are walked on the CDN; only the first game has a box there
    canned_no_log = [x for x in nba_canned if x[0] not in ("leaguegamelog", "scoreboard?dates=20241022&")]
    def fake_nba_nolog(url, tries=3, headers=None, timeout=25, cache=True):
        for key, payload in canned_no_log:
            if key in url:
                return payload
        raise RuntimeError("no canned payload for " + url)
    fetch_json = fake_nba_nolog
    try:
        tmp4 = tempfile.mkdtemp()
        lines5 = []
        p5 = make_nba_ledger("2026-10-15", tmp4, lines5.append, "2024-25")
        with open(p5, "r", encoding="utf-8") as f:
            led5 = json.load(f)
    finally:
        fetch_json = real
    check("nba ledger: with neither ESPN nor the stats site the ids are walked on the CDN, the date read from the box, and the walk stops after the gap",
          any("walking the season's game ids" in l for l in lines5) and len(led5["games"]) == 1 and led5["games"][0]["id"] == "0022400001" and led5["games"][0]["date"] == "2024-10-22"
          and led5["games"][0]["away"] == "NYK" and led5["games"][0]["fa"] == 109 and any("1 box score read" in l for l in lines5))
    # ESPN, the way a past season is read now (15 Oct 2026, after the CDN walk found no 2024-25 box scores)
    check("nba espn: tricodes and the US date", espn_tricode("GS") == "GSW" and espn_tricode("ny") == "NYK" and espn_tricode("BOS") == "BOS" and nba_us_date("2024-10-23T02:30Z") == "2024-10-22" and nba_us_date("2024-10-22T23:30Z") == "2024-10-22")
    fetch_json = fake_nba
    try:
        eg = nba_games_from_espn("2024-25", "2024-10-28")
        es = nba_entry_from_espn(eg[0], fetch_json(ESPN_NBA + "/summary?event=401704001"))
        tmp5 = tempfile.mkdtemp()
        lines6 = []
        p6 = make_nba_ledger("2026-10-15", tmp5, lines6.append, "2024-25")
        with open(p6, "r", encoding="utf-8") as f:
            led6 = json.load(f)
    finally:
        fetch_json = real
    check("nba espn: the scoreboard lists regular-season finals only, with nicknames", len(eg) == 1 and eg[0]["id"] == "401704001" and eg[0]["date"] == "2024-10-22" and eg[0]["away"] == "NYK" and eg[0]["home"] == "BOS"
          and eg[0]["an"] == "Knicks" and eg[0]["hn"] == "Celtics" and eg[0]["fa"] == 109 and eg[0]["fh"] == 132)
    check("nba espn: quarters from the line scores, the box lines and pace", es["qa"] == [28, 25, 30, 26] and es["qh"] == [35, 31, 33, 33] and es["ota"] == [] and es["end"] == "REG"
          and es["sa"] == {"fga": 90, "fta": 25, "oreb": 10, "tov": 12, "min": 240.0} and es["sh"]["tov"] == 14 and es["pace"] == 101.9 and es["detail"] is True)
    check("nba espn: every man who played with his minutes, starters flagged; the DNPs and the injury list as who sat; the crew",
          es["pa"] == [["3934672", "Jalen Brunson", 1, 34.0, 25, -12, 3, 8, 2, 18, 5, 2, 1, 0, 9, 5, "PG", 5], ["1", "Bench Guy", 0, 12.0, 4, -3, 2, 0, 0, 4, 0, 0, 0, 0, 2, 0, "", 1]]   # the three-point tries last (7 Nov 2026)
          and es["oa"] == [["2", "Benched Guy", "COACH'S DECISION"], ["3", "Hurt Guy", "Out - Knee"]]
          and es["ph"] == [["4065648", "Jayson Tatum", 1, 36.0, 37, 20, 4, 10, 8, 18, 1, 1, 1, 0, 14, 1, "", 14]] and es["oh"] == [] and es["off"] == ["Scott Foster", "Tony Brothers"] and es["t"] == "2024-10-22T23:30Z")
    check("nba ledger: a past season reads from ESPN first", any("ESPN scoreboard: 1 regular-season finals listed" in l for l in lines6) and len(led6["games"]) == 1 and led6["games"][0]["id"] == "401704001"
          and led6["games"][0]["hn"] == "Celtics" and led6["games"][0]["detail"] is True and led6["measure"]["games"] == 1)
    # the NBA slate and the morning grade (15 Oct 2026), offline: the scoreboard, the injury page and two small ledgers
    check("nba slate: nicknames to tricodes and the stage of the season", nba_nick_tricode("Portland Trail Blazers") == "POR" and nba_nick_tricode("Jazz") == "UTA" and nba_nick_tricode("Nowhere Club") is None
          and nba_stage("2026-12-10") is None and nba_stage("2027-03-01") == "after the trade deadline: +1.0 on the line" and nba_stage("2027-04-06").startswith("the last two weeks") and nba_stage("2027-05-01") is None
          and nba_prev_season("2026-27") == "2025-26")
    slate_canned, led_now, led_prior = _canned_nba_slate()
    def fake_nba_slate(url, tries=3, headers=None, timeout=25, cache=True):
        for key, payload in slate_canned:
            if key in url:
                return payload
        raise RuntimeError("no canned payload for " + url)
    tmp7 = tempfile.mkdtemp()
    for season, games in (("2026-27", led_now), ("2025-26", led_prior)):
        with open(nba_ledger_path(tmp7, season), "w", encoding="utf-8") as f:
            json.dump({"format": NBA_LEDGER_FORMAT, "season": season, "through": games[-1]["date"], "games": games}, f)
    with open(odds_log_path(tmp7), "w", encoding="utf-8") as f:
        json.dump({odds_log_key("NBA", "2026-10-22", "Celtics", "Knicks"): {"first": {"line": "223.0"}, "last": {"line": "221.5", "op": "-110", "up": "-110", "h1line": "110.5", "at": "2026-10-21T23:00:00Z", "book": "fanatics"}},
                   # closes for two of the synthetic finals: Celtics @ Knicks 115-114 (over 225.5, Zarba's crew), Lakers @ Warriors 113-112 (under 230, Foster's crew),
                   # and one with the half and the spread for the form card: Celtics @ Knicks on the 17th, 229 under 230, the Knicks -2.5
                   odds_log_key("NBA", "2026-10-13", "Celtics", "Knicks"): {"last": {"line": "225.5"}}, odds_log_key("NBA", "2026-10-13", "Lakers", "Warriors"): {"last": {"line": "230"}},
                   odds_log_key("NBA", "2026-10-17", "Celtics", "Knicks"): {"last": {"line": "230", "h1line": "115", "sp": "-2.5"}}}, f)
    fetch_json = fake_nba_slate
    # RotoWire's NBA page sits in fetch_text's cache for the run, so the slate reads the canned
    # lineups on the two days it would fetch (the 20th and 21st) and nothing goes out on any day
    _cache[ROTOWIRE_NBA] = _canned_rotowire_nba("October 21, 2026")
    _cache[ROTOWIRE_NBA + "?date=tomorrow"] = _canned_rotowire_nba("October 20, 2026")
    try:
        day = nba_day_games("2026-10-21")
        tabs7, lg7 = nba_team_tables(led_now, "2026-10-21")
        lines7 = []
        p7 = make_nba_slate("2026-10-21", tmp7, lines7.append, sim_runs=300)
        with open(p7, "r", encoding="utf-8") as f:
            sl7 = json.load(f)
        lines8 = []
        p8 = make_nba_grade("2026-10-22", tmp7, lines8.append)
        with open(p8, "r", encoding="utf-8") as f:
            gr8 = json.load(f)
        lines9 = []
        bare = build_nba_game(day[1], "2026-10-21", {}, None, {}, {}, {}, lines9.append, have_ledger=False)
        # an old nbasim.py beside a new slate.py (27 Nov 2026): the same run with the engine's number wound back, in a folder of its own
        old27 = tempfile.mkdtemp()
        for name27 in os.listdir(tmp7):
            if name27.endswith(".json") and not name27.startswith("nba-slate-"):
                shutil.copyfile(os.path.join(tmp7, name27), os.path.join(old27, name27))
        lines27, sl27 = [], None
        if nbasim:
            v27 = nbasim.VERSION
            nbasim.VERSION = 2
            try:
                with open(make_nba_slate("2026-10-21", old27, lines27.append, sim_runs=300), "r", encoding="utf-8") as f:
                    sl27 = json.load(f)
            finally:
                nbasim.VERSION = v27
        # a ledger left in another folder (12 Nov 2026): the same slate run from a new folder beside the old one, which holds both ledgers
        base12 = tempfile.mkdtemp()
        old12, new12, bare12 = os.path.join(base12, "The Super Model v139"), os.path.join(base12, "The Super Model v158"), os.path.join(tempfile.mkdtemp(), "nothing near")
        for d12 in (old12, new12, bare12):
            os.makedirs(d12)
        for season, games in (("2026-27", led_now), ("2025-26", led_prior)):
            with open(nba_ledger_path(old12, season), "w", encoding="utf-8") as f:
                json.dump({"format": NBA_LEDGER_FORMAT, "season": season, "through": games[-1]["date"], "games": games}, f)
        with open(nba_ledger_path(bare12, "2026-27"), "w", encoding="utf-8") as f:   # a folder with this season and nothing of last season anywhere near
            json.dump({"format": NBA_LEDGER_FORMAT, "season": "2026-27", "through": led_now[-1]["date"], "games": led_now}, f)
        for d12 in (new12, bare12):
            shutil.copyfile(odds_log_path(tmp7), odds_log_path(d12))
        _LEDGER_SCANS.clear()
        _LEDGER_FROM.clear()
        try:
            LEDGER_FIND.update(on=True, roots=[(new12, 1), (base12, 2)])
            lines12 = []
            p12 = make_nba_slate("2026-10-21", new12, lines12.append, sim_runs=300)
            with open(p12, "r", encoding="utf-8") as f:
                sl12 = json.load(f)
            lines12b = []
            again12 = nba_ledger_for(new12, "2025-26", lines12b.append)
            LEDGER_FIND.update(on=True, roots=[(bare12, 1), (os.path.dirname(bare12), 2)])
            lines13 = []
            p13 = make_nba_slate("2026-10-21", bare12, lines13.append, sim_runs=0)
        finally:
            LEDGER_FIND.update(on=False, roots=None)
        # the top-up (25 Oct 2026): the slate and props runs bring the ledger up to date first, and a failure is logged, not fatal
        real_led, calls, lines10 = make_nba_ledger, [], []
        make_nba_ledger = lambda d, o, lg, season=None: calls.append((d, o, season)) or lg("  stub ran")
        try:
            make_nba_slate("2026-10-21", tmp7, lines10.append, topup=True)
            make_nba_ledger = lambda d, o, lg, season=None: (_ for _ in ()).throw(RuntimeError("ESPN down"))
            p11 = make_nba_props.__defaults__   # the props defaults: no top-up unless asked (the selftest's other calls stay offline), the same runs a game as the slate
            nba_ledger_topup("2026-10-21", tmp7, lines10.append)
        finally:
            make_nba_ledger = real_led
    finally:
        fetch_json = real
        _cache.pop(ROTOWIRE_NBA, None)
        _cache.pop(ROTOWIRE_NBA + "?date=tomorrow", None)
    # ---- a ledger left in another folder (12 Nov 2026) ----
    print("a ledger left in another folder")
    same_bytes = lambda a, b: open(a, "rb").read() == open(b, "rb").read()
    no_sim = lambda sl: [dict(g, inputs=dict((k, v) for k, v in g["inputs"].items() if k != "nbasim")) for g in sl["games"]]
    check("a ledger left in another folder: a slate run from a new folder beside the old one copies both ledgers in, says where from, and writes the slate the old folder writes",
          no_sim(sl12) == no_sim(sl7) and len(sl12["games"]) == len(sl7["games"]) > 0
          and all(same_bytes(nba_ledger_path(new12, s), nba_ledger_path(old12, s)) for s in ("2026-27", "2025-26")) and not [n for n in os.listdir(new12) if n.endswith(".part")]
          and lines12[0].startswith("nba-ledger-202627.json is not in this folder (%s). Looking for it in the folders around this one and under your home folder." % os.path.abspath(new12))
          and lines12[1] == "  Found in %s: %d games. Copied into this folder; it is read from here from now on." % (os.path.abspath(old12), len(led_now))
          and lines12[2].startswith("nba-ledger-202526.json is not in this folder (") and lines12[3] == "  Found in %s: %d games. Copied into this folder; it is read from here from now on." % (os.path.abspath(old12), len(led_prior))
          and any(l.startswith("Last season's ledger: ") for l in lines12) and not any("LAST SEASON'S LEDGER WAS NOT READ" in l for l in lines12)
          and any(l.startswith("nba-ledger-202425.json is not in this folder (") for l in lines12) and any(l.startswith("  No copy found: ") for l in lines12)
          and again12 is not None and len(again12["games"]) == len(led_prior) and lines12b == [])
    shout13 = [i for i, l in enumerate(lines13) if "LAST SEASON'S LEDGER WAS NOT READ: nba-ledger-202526.json" in l]
    check("a ledger left in another folder: where last season's is nowhere near, the slate is written without it and the last lines of the run say so, with the folder to copy it into and how to build it",
          os.path.exists(p13) and len(shout13) == 1 and lines13[-1].startswith("Wrote ") and len(lines13) - shout13[0] == 10 and lines13[shout13[0] - 1].strip() == "*" * 78
          and lines13[shout13[0] + 1] == "  The who-is-out list and the simulation's club profiles in this slate rest on this season alone."
          and lines13[shout13[0] + 4] == "      " + os.path.abspath(bare12) and "Run NBA ledger.bat and type 2025-26" in lines13[shout13[0] + 5]
          and not os.path.exists(nba_ledger_path(bare12, "2025-26")) and any(l.startswith("No ledger for 2025-26 in the folder") for l in lines13)
          and not any("LAST SEASON'S LEDGER WAS NOT READ" in l for l in lines7))
    lf = tempfile.mkdtemp()

    def lf_put(rel, body, raw=False):
        path = os.path.join(lf, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body if raw else json.dumps(body))
        return path
    lf_led = lambda season, n: {"format": NBA_LEDGER_FORMAT, "season": season, "games": [{"id": str(k), "date": "2025-11-%02d" % (k % 28 + 1), "away": "BOS", "home": "NYK"} for k in range(n)]}
    lf_a = lf_put("The Super Model v139/nba-ledger-202526.json", lf_led("2025-26", 5))
    lf_put("The Super Model v139/nba-ledger-202627.json", lf_led("2026-27", 3))
    lf_put("The Super Model v139/notes.txt", "x", raw=True)
    lf_b = lf_put("elsewhere/deep/nba-ledger-202526 (1).json", lf_led("2025-26", 7))     # the fullest, two levels down, under a second download's name
    lf_put("junk/nba-ledger-202526.json", "{not json", raw=True)
    lf_put("wrong/nba-ledger-202526.json", {"format": "something.else", "season": "2025-26", "games": [{"id": "1"}] * 40})
    lf_put("mislabelled/nba-ledger-202526.json", lf_led("2024-25", 30))                  # another season's inside
    lf_put("empty/nba-ledger-202526.json", lf_led("2025-26", 0))
    lf_put("too/deep/er/nba-ledger-202526.json", lf_led("2025-26", 99))                  # three levels down: not opened at two
    lf_put("AppData/nba-ledger-202526.json", lf_led("2025-26", 50))                      # a system folder: not opened
    lf_put(".hidden/nba-ledger-202526.json", lf_led("2025-26", 60))                      # a hidden one: not opened
    lf_new, lf_off, lf_bad, lf_cap, lf_nocopy = [os.path.join(lf, n) for n in ("new", "new off", "new bad", "new cap", "new nocopy")]
    os.makedirs(lf_new)
    _LEDGER_SCANS.clear()
    _LEDGER_FROM.clear()
    LEDGER_FIND.update(on=True, roots=[(lf_new, 1), (lf, 2)])
    real_copy = shutil.copyfile
    try:
        sc = ledger_scan(lf_new)
        best_led, best_path = ledger_best_copy("2025-26", sc["files"])
        lf1, lf2, lf3, lf4 = [], [], [], []
        got1 = nba_ledger_for(lf_new, "2025-26", lf1.append)
        got2 = nba_ledger_for(lf_new, "2025-26", lf2.append)        # again: the file is in the folder now
        got3 = nba_ledger_for(lf_new, "2026-27", lf3.append)
        got4 = nba_ledger_for(lf_new, "2023-24", lf4.append)        # a season nobody has
        from12 = dict(_LEDGER_FROM)
        # the look off: nothing is looked for and nothing is said
        os.makedirs(lf_off)
        LEDGER_FIND["on"] = False
        lf5 = []
        got5 = nba_ledger_for(lf_off, "2025-26", lf5.append)
        LEDGER_FIND["on"] = True
        # a file in the run's folder that is not a ledger is read as before and left as it is: nothing is copied over it
        os.makedirs(lf_bad)
        with open(nba_ledger_path(lf_bad, "2025-26"), "w", encoding="utf-8") as f:
            f.write('{"format": "something.else", "games": []}')
        lf6 = []
        _LEDGER_SCANS.clear()
        LEDGER_FIND["roots"] = [(lf_bad, 1), (lf, 2)]
        got6 = nba_ledger_for(lf_bad, "2025-26", lf6.append)
        bad_after = open(nba_ledger_path(lf_bad, "2025-26"), encoding="utf-8").read()
        # the copy refused: the run reads the ledger where it is
        os.makedirs(lf_nocopy)
        _LEDGER_SCANS.clear()
        LEDGER_FIND["roots"] = [(lf_nocopy, 1), (lf, 2)]

        def no_copy(src, dst):
            with open(dst, "w") as f:
                f.write("half")
            raise OSError("disk full")
        shutil.copyfile = no_copy
        lf7 = []
        got7 = nba_ledger_for(lf_nocopy, "2025-26", lf7.append)
        shutil.copyfile = real_copy
        # the limit on folders: the look stops and says it was cut short
        os.makedirs(lf_cap)
        _LEDGER_SCANS.clear()
        LEDGER_FIND.update(roots=[(lf_cap, 1), (lf, 2)], dirs=3)
        sc_cap = ledger_scan(lf_cap)
        lf8 = []
        got8 = nba_ledger_for(lf_cap, "2023-24", lf8.append)
        # a big home folder: thirty folders of three before "My files", and a limit that reaches a third of the way into their folders;
        # the folder named for the model is opened first at its level and its ledger is found all the same
        big = tempfile.mkdtemp()
        for a in range(30):
            for b in range(3):
                os.makedirs(os.path.join(big, "a%02d" % a, "b%d" % b))
        os.makedirs(os.path.join(big, "My files", "The Super Model v139"))
        with open(os.path.join(big, "My files", "The Super Model v139", "nba-ledger-202526.json"), "w", encoding="utf-8") as f:
            json.dump(lf_led("2025-26", 9), f)
        big_run = os.path.join(tempfile.mkdtemp(), "run")
        os.makedirs(big_run)
        _LEDGER_SCANS.clear()
        LEDGER_FIND.update(roots=[(big_run, 1), (big, 2)], dirs=40)
        sc_big = ledger_scan(big_run)
        lf10 = []
        got10 = nba_ledger_for(big_run, "2025-26", lf10.append)
        # a look that fails says so and the run goes on
        _LEDGER_SCANS.clear()
        LEDGER_FIND.update(roots=[(lf_cap, "not a number")], dirs=4000)
        lf9 = []
        got9 = nba_ledger_for(lf_cap, "2025-26", lf9.append)
    finally:
        shutil.copyfile = real_copy
        LEDGER_FIND.update(on=False, roots=None, dirs=4000)
    rel = sorted(os.path.relpath(f, lf).replace(os.sep, "/") for f in sc["files"])
    check("a ledger left in another folder, the look: the folders around the run's are listed to their depth, nearest first; hidden and system folders and anything deeper are not opened; only names are read",
          rel == ["The Super Model v139/nba-ledger-202526.json", "The Super Model v139/nba-ledger-202627.json", "elsewhere/deep/nba-ledger-202526 (1).json", "empty/nba-ledger-202526.json",
                  "junk/nba-ledger-202526.json", "mislabelled/nba-ledger-202526.json", "wrong/nba-ledger-202526.json"] and sc["dirs"] == 11 and sc["cut"] is False
          and sc["files"].index(lf_a) < sc["files"].index(lf_b))
    check("a ledger left in another folder, the copy chosen: the fullest file that reads as that season's ledger, whatever comes after the season in its name; not JSON, not a ledger, another season's inside and an empty one are passed over",
          best_path == lf_b and len(best_led["games"]) == 7 and ledger_best_copy("2026-27", sc["files"])[1].endswith("nba-ledger-202627.json") and ledger_best_copy("2023-24", sc["files"]) == (None, None)
          and ledger_best_copy("2025-26", [f for f in sc["files"] if f not in (lf_a, lf_b)]) == (None, None))
    check("a ledger left in another folder, brought in: the file is copied into the run's folder whole under the season's own name, the run reads it, and the log says where it came from; the next read finds it in the folder and looks nowhere",
          got1 is not None and len(got1["games"]) == 7 and same_bytes(nba_ledger_path(lf_new, "2025-26"), lf_b) and not os.path.exists(nba_ledger_path(lf_new, "2025-26") + ".part")
          and lf1[0] == "nba-ledger-202526.json is not in this folder (%s). Looking for it in the folders around this one and under your home folder." % os.path.abspath(lf_new)
          and len(lf1) == 3 and lf1[1].startswith("  " + os.path.join(lf, "junk", "nba-ledger-202526.json") + " could not be read (") and lf1[1].endswith("; passed over.")
          and lf1[2] == "  Found in %s: 7 games (the file there is named nba-ledger-202526 (1).json). Copied into this folder; it is read from here from now on." % os.path.dirname(lf_b)
          and got2 is not None and len(got2["games"]) == 7 and lf2 == [] and got3 is not None and len(got3["games"]) == 3 and len(lf3) == 2 and "Found in %s: 3 games. Copied" % os.path.dirname(lf_a) in lf3[1]
          and from12 == {(os.path.normcase(os.path.abspath(lf_new)), "2025-26"): os.path.dirname(lf_b), (os.path.normcase(os.path.abspath(lf_new)), "2026-27"): os.path.dirname(lf_a)})
    check("a ledger left in another folder, not found: a season nobody has reads as none and says how many folders were looked in; nothing is written",
          got4 is None and lf4 == ["nba-ledger-202324.json is not in this folder (%s). Looking for it in the folders around this one and under your home folder." % os.path.abspath(lf_new), "  No copy found: 11 folders looked in."]
          and not os.path.exists(nba_ledger_path(lf_new, "2023-24")) and sorted(os.listdir(lf_new)) == ["nba-ledger-202526.json", "nba-ledger-202627.json"])
    check("a ledger left in another folder, the look off: nothing is looked for, said or written; and a file in the run's folder that is not a ledger is read as before and left as it is",
          got5 is None and lf5 == [] and os.listdir(lf_off) == [] and got6 is None and lf6 == [] and bad_after == '{"format": "something.else", "games": []}')
    check("a ledger left in another folder, the copy refused: the run reads the ledger where it is and says so, and no half-written file is left; of two copies as full, the nearer is the one read",
          got7 is not None and len(got7["games"]) == 7 and os.listdir(lf_nocopy) == []
          and lf7[-1] == "  Found in %s: 7 games. It could not be copied into this folder (disk full), so this run reads it where it is." % os.path.abspath(lf_new))
    check("a ledger left in another folder, the limits: the look stops at its count of folders and says it was cut short; a look that fails says so and the run goes on without the ledger",
          sc_cap["dirs"] == 3 and sc_cap["cut"] is True and [os.path.relpath(f, lf).replace(os.sep, "/") for f in sc_cap["files"]] == ["The Super Model v139/nba-ledger-202526.json", "The Super Model v139/nba-ledger-202627.json"]
          and got8 is None and lf8[-1] == "  No copy found: 3 folders looked in, and the look was cut short at its limit."
          and got9 is None and len(lf9) == 2 and lf9[1].startswith("  The look failed (") and lf9[1].endswith("); the run goes on without that ledger."))
    check("a ledger left in another folder, a big home folder: a folder named for the model is opened first at its level, so its ledger is found though the look is cut short long before the folders beside it are done",
          sc_big["cut"] is True and sc_big["dirs"] == 40 and len(sc_big["files"]) == 1 and got10 is not None and len(got10["games"]) == 9
          and lf10[-1] == "  Found in %s: 9 games. Copied into this folder; it is read from here from now on." % os.path.join(big, "My files", "The Super Model v139"))
    # where the look goes when nobody names its folders: around the run's folder first, then the usual places under the home folder
    home12 = tempfile.mkdtemp()
    for n in ("OneDrive - Personal/My files/The Super Model v139", "Documents", "Downloads", "Music", "Elsewhere/OneDrive"):
        os.makedirs(os.path.join(home12, *n.split("/")))
    run12 = os.path.join(home12, "OneDrive - Personal", "My files", "The Super Model v158")
    os.makedirs(run12)
    env12 = dict((k, os.environ.get(k)) for k in ("HOME", "USERPROFILE", "OneDrive", "OneDriveConsumer", "OneDriveCommercial"))
    try:
        os.environ["HOME"] = os.environ["USERPROFILE"] = home12
        os.environ["OneDrive"] = os.path.join(home12, "Elsewhere", "OneDrive")
        os.environ.pop("OneDriveConsumer", None)
        os.environ["OneDriveCommercial"] = os.path.join(home12, "no such folder")
        roots12 = ledger_find_roots(run12)
    finally:
        for k, v in env12.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    in_home = [(os.path.relpath(r, home12).replace(os.sep, "/"), d) for r, d in roots12 if os.path.normcase(r).startswith(os.path.normcase(home12))]
    check("a ledger left in another folder, where it looks: the run's folder and the folders in it, the folders beside it and one level further out, where slate.py sits, then OneDrive (the system's own and any under the home folder), Documents, Desktop and Downloads three levels down; a folder that is not there is left out and none is listed twice",
          roots12[0] == (os.path.abspath(run12), 1) and (os.path.abspath(HERE), 1) in roots12
          and in_home == [("OneDrive - Personal/My files/The Super Model v158", 1), ("OneDrive - Personal/My files", 2), ("OneDrive - Personal", 3), ("Elsewhere/OneDrive", 3), ("Documents", 3), ("Downloads", 3)]
          and len(set(os.path.normcase(r) for r, _d in roots12)) == len(roots12) and all(os.path.isdir(r) for r, _d in roots12))

    # the simulation on the row (25 Oct 2026): both views as histograms, the anchor from the scoreboard's book, the calls off the runs
    sim_rows = [g for g in sl7["games"] if g["inputs"].get("nbasim")]
    sb = json.loads(sim_rows[0]["inputs"]["nbasim"]) if sim_rows else {}
    check("nba sim: every slate row carries a sim block with the own view's histograms, the runs and the profiles",
          nbasim is not None and len(sim_rows) == len(sl7["games"]) and sb.get("runs") == 300 and sb.get("own", {}).get("total", {}).get("c") and sum(sb["own"]["total"]["c"]) == 300
          and set(sb["own"].keys()) >= {"total", "h1", "h2", "q", "margin", "away", "home", "ot"} and len(sb["own"]["q"]) == 4 and sb["prof"]["home"]["ortg"] > 90)
    check("nba slate: no row carries the exchange's block and the run's log does not name it (23 Nov 2026)",
          len(sl7["games"]) == 3 and all("nbakalshi" not in g["inputs"] for g in sl7["games"]) and not any("kalshi" in l.lower() for l in lines7))
    check("nba sim: the slate log names the runs and the sim's own total",
          any(l.startswith("  sim, 300 runs: total ") and "home win" in l for l in lines7) and any(l.startswith("Simulation: ") and "runs a game" in l for l in lines7))
    check("nba sim: an OUT regular costs his club's offence 0.075 per 100 a point of his scoring and the other side nothing (30 Oct 2026), a listed doubtful man nothing, and the crew's whistle scales inside its bounds",
          nba_sim_out_adj([{"st": "Out", "mpg": 34.0, "ppg": 25.0}, {"st": "Questionable", "mpg": 30.0, "ppg": 20.0}, {"st": "Out", "mpg": 12.0, "ppg": 4.0}]) == (-(0.075 * 25.0), 0.0)
          and nba_sim_ft_factor(["A", "B"], {"r": {"A": [50, 48.0, 230.0], "B": [40, 44.0, 228.0]}, "lg": [1000, 44.0, 228.8]}) == (46.0 / 44.0) and nba_sim_ft_factor(["A"], {"r": {"A": [50, 80.0, 230.0]}, "lg": [1000, 44.0, 228.8]}) == 1.15
          and nba_sim_ft_factor(None, {"r": {}, "lg": [1000, 44.0, 228.8]}) == 1.0)
    # engine 3 (23 Nov 2026): the charge against the slate's mean, split between the club's own scoring and the other side's; rest split the same way
    o3a = [{"st": "Out", "mpg": 34.0, "ppg": 25.0}, {"st": "Questionable", "mpg": 30.0, "ppg": 20.0}, {"st": "Out", "mpg": 12.0, "ppg": 4.0}]
    o3b = [{"st": "Out", "mpg": 30.0, "ppg": 10.0}]
    m3 = nba_sim_out_mean([o3a, o3b, [], []])
    check("nba sim, engine 3: a club's charge is its Out regulars' points a game times 0.075, the slate's mean is the mean over its clubs (none with no club), and against the mean 0.77 of the difference comes off the club's own scoring and 0.13 goes on the other side's; a club with fewer out than the mean gains the same way; with no mean the whole charge comes off its own scoring",
          nba_sim_out_charge(o3a) == 1.875 and nba_sim_out_charge(o3b) == 0.75 and nba_sim_out_charge([]) == 0.0 and nba_sim_out_charge(None) == 0.0 and m3 == (1.875 + 0.75) / 4.0 and nba_sim_out_mean([]) is None
          and nba_sim_out_adj(o3a, m3) == (-0.77 * (1.875 - m3), -0.13 * (1.875 - m3)) and nba_sim_out_adj([], m3) == (0.77 * m3, 0.13 * m3) and nba_sim_out_adj(o3a, 0.0) == (-0.77 * 1.875, -0.13 * 1.875)
          and nba_sim_out_adj(o3a) == (-1.875, 0.0) and (NBA_SIM_OUT_OWN, NBA_SIM_OUT_OPP) == (0.77, 0.13))
    # the early total (27 Nov 2026): tomorrow's games off a scoreboard the test hands in, the clubs that play tonight on the second night
    if nbasim:
        def _g27(gid, away, home, odds=None, final=False, typ=2):
            return {"id": gid, "date": "2026-10-22", "t": "2026-10-23T00:00Z", "type": typ, "final": final, "state": "Scheduled", "away": away, "home": home, "an": NBA_NICK.get(away, away), "hn": NBA_NICK.get(home, home), "odds": odds}
        prof27 = nbasim.profiles_from_ledger(led_now, "2026-10-22", prior_games=led_prior, tend=None)
        s27 = nbasim.setup_from_profiles(prof27, "BOS", "NYK", "2026-10-22")
        c27 = nba_early_centre(s27)
        lg27, pace27 = s27["league"], nbasim._pace_game(s27["away"], s27["home"], s27["league"])
        ra27 = nba_early_rest(prof27, [{"away": "BOS", "home": "MIA"}, {"away": "BOS", "home": "MIA"}, {"away": None, "home": "ZZZ"}], "2026-10-21")
        sb27 = nbasim.setup_from_profiles(ra27[0], "BOS", "NYK", "2026-10-22")
        cb27 = nba_early_centre(sb27)
        check("nba early: the plain centre is the two clubs' ratings into each other at the game's pace with nobody out and the league's whistle, overtime's point on top, whatever the men out and the crew are; "
              "a club that plays tonight is counted as playing (once), is on the second night tomorrow, and the centre moves by engine 3's rest for it; the profiles handed in are left as they were",
              abs(c27 - (pace27 * (nbasim._target(dict(s27["away"], out_adj=0.0, out_dadj=0.0), dict(s27["home"], out_adj=0.0, out_dadj=0.0), lg27, False)
                                   + nbasim._target(dict(s27["home"], out_adj=0.0, out_dadj=0.0), dict(s27["away"], out_adj=0.0, out_dadj=0.0), lg27, True)) + 1.0)) < 1e-9
              and abs(nba_early_centre(dict(s27, away=dict(s27["away"], out_adj=-3.0, out_dadj=1.0), ft_factor=1.15)) - c27) < 1e-9 and 150.0 < c27 < 290.0 and NBA_EARLY_OT == 1.0 and NBA_EARLY_GAP == 8.0
              and sorted(ra27[1]) == ["BOS", "MIA", "ZZZ"] and ra27[0]["last"]["BOS"] == "2026-10-21" and ra27[0]["recent"]["BOS"].count("2026-10-21") == 1 and prof27["last"].get("BOS") != "2026-10-21"
              and "2026-10-21" not in (prof27.get("recent") or {}).get("BOS", []) and sb27["away"]["b2b"] is True and sb27["home"]["b2b"] is False and s27["away"]["b2b"] is False
              and sb27["away"]["r3in4"] is True and s27["away"]["r3in4"] is False   # Boston's games of the 20th and of tonight are two in the three days before
              and abs((cb27 - c27) - pace27 * (lg27["rest_b2b"] + lg27["rest_b2b_opp"] + lg27["rest_3in4"] + lg27["rest_3in4_opp"]) / 100.0) < 1e-9
              and nba_early_rest(prof27, [{"away": "BOS", "home": "MIA"}], "2026-10-18")[1] == ["MIA"])   # a club whose last game in the ledger is later than that night is left alone
        check("nba early: the last number a call stands at is the half point eight from the centre, an over up to it and an under down to it",
              nba_early_to(228.4, "OVER") == 220.0 and nba_early_to(228.5, "OVER") == 220.5 and nba_early_to(228.0, "OVER") == 220.0 and nba_early_to(219.8, "UNDER") == 228.0 and nba_early_to(219.5, "UNDER") == 227.5
              and nba_early_to(220.0, "UNDER") == 228.0)
        dk27 = lambda tot, op=None: {"book": "Draft Kings", "total": tot, "o_total": op}
        line9 = math.floor((cb27 - 9.0) * 2.0) / 2.0          # a number nine or so under the centre of a game with Boston on the second night: the over
        lal27 = nba_early_centre(nbasim.setup_from_profiles(ra27[0], "POR", "LAL", "2026-10-22"))
        lineU = math.ceil((lal27 + 8.0) * 2.0) / 2.0          # the first half point eight or more over the other game's centre: the under, just
        lineM = math.floor((nba_early_centre(nbasim.setup_from_profiles(ra27[0], "MIA", "CHI", "2026-10-22")) + 3.0) * 2.0) / 2.0   # about three over a third game's centre: no call
        day27 = {"2026-10-22": [_g27("1", "BOS", "NYK", dk27(line9, line9 + 2.0)), _g27("2", "POR", "LAL", dk27(lineU)), _g27("3", "MIA", "CHI", dk27(lineM)), _g27("4", "DEN", "UTA", None),
                                _g27("5", "SAS", "GSW", dk27(230.0), final=True), _g27("6", "DAL", "PHX", dk27(230.0), typ=1), _g27("7", "ZZZ", "BOS", dk27(230.0))],
                 "2026-10-21": [_g27("8", "BOS", "MIA"), _g27("9", "ORL", "ATL", typ=1)]}
        tmp27e, lines27e = tempfile.mkdtemp(), []
        for season, games in (("2026-27", led_now), ("2025-26", led_prior)):
            with open(nba_ledger_path(tmp27e, season), "w", encoding="utf-8") as f:
                json.dump({"format": NBA_LEDGER_FORMAT, "season": season, "through": games[-1]["date"], "games": games}, f)
        p27e = make_nba_early("2026-10-22", tmp27e, lines27e.append, day_games=lambda d: day27.get(d, []))
        with open(p27e, "r", encoding="utf-8") as f:
            e27 = json.load(f)
        by27 = dict(((g["away"], g["home"]), g) for g in e27["games"])
        b27, l27, m27, d27, z27 = by27.get(("Celtics", "Knicks")) or {}, by27.get(("Trail Blazers", "Lakers")) or {}, by27.get(("Heat", "Bulls")) or {}, by27.get(("Nuggets", "Jazz")) or {}, by27.get(("ZZZ", "Celtics")) or {}
        check("nba early: the evening run writes nba-early-DATE.json for the page: tomorrow's games that are not final and not preseason, each with the plain centre, the scoreboard book's number and opener, the gap, "
              "the side and whether it is a call (eight or more apart), and the last number the call stands at; Boston and Miami play tonight and are on the second night; a game with no number yet says so, a club with no profile says so",
              os.path.basename(p27e) == "nba-early-2026-10-22.json" and e27["format"] == "callsheet2.early" and e27["version"] == 1 and e27["date"] == "2026-10-22" and e27["gap"] == 8.0 and e27["engine"] == 3
              and len(e27["games"]) == 5 and b27.get("centre") == round(cb27, 1) and b27.get("line") == line9 and b27.get("opened") == line9 + 2.0 and b27.get("book") == "Draft Kings" and b27.get("side") == "OVER" and b27.get("call") is True
              and b27.get("gap") == round(cb27 - line9, 1) and b27.get("to") == nba_early_to(cb27, "OVER") and b27.get("b2b") == [True, False] and b27.get("gameId") == "1" and b27.get("gdate") == "2026-10-22" and b27.get("at") == e27["generated"]
              and l27.get("side") == "UNDER" and l27.get("call") is True and l27.get("line") == lineU and l27.get("to") == lineU and l27.get("b2b") == [False, False]
              and m27.get("side") == "UNDER" and m27.get("call") is False and m27.get("b2b") == [True, False] and -3.05 <= m27.get("gap") <= -2.45 and m27.get("line") == lineM
              and d27.get("line") is None and d27.get("call") is False and d27.get("side") == "" and d27.get("why") == "no number on the scoreboard yet" and d27.get("centre") is not None
              and z27.get("centre") is None and z27.get("call") is False and z27.get("why") == "a club has no profile in the ledgers yet")
        stars27e = "  " + "*" * 78
        k27 = [i for i, l in enumerate(lines27e) if l == stars27e]
        check("nba early: the run's window names each game's centre and number, says who plays tonight, and ends on a starred block with the calls, the widest first, each with the number it is good to, and the games still to be posted",
              len(k27) == 2 and lines27e[k27[0] + 1] == "  THE EARLY TOTAL for 2026-10-22: 2 calls. Bet tonight, at the number or better; by the morning it is gone."
              and lines27e[k27[0] + 2] == "    Celtics @ Knicks: Total OVER %s (Draft Kings). Good up to %s." % (fmt(line9, 1), fmt(nba_early_to(cb27, "OVER"), 1))
              and lines27e[k27[0] + 3] == "    Trail Blazers @ Lakers: Total UNDER %s (Draft Kings). Good down to %s." % (fmt(lineU, 1), fmt(lineU, 1))
              and lines27e[k27[0] + 4] == "  1 game has no number on the scoreboard yet (Nuggets @ Jazz): run this again later tonight." and k27[1] == k27[0] + 5
              and "Playing tonight (2026-10-21), so on the second night tomorrow: Celtics, Heat." in lines27e
              and any(l.startswith("  Celtics @ Knicks: the plain centre %s against Draft Kings' %s (opened %s), " % (fmt(cb27, 1), fmt(line9, 1), fmt(line9 + 2.0, 1))) and l.endswith("over it  <== THE OVER") for l in lines27e)
              and any(l == "  ZZZ @ Celtics: a club has no profile in the ledgers yet." for l in lines27e) and lines27e[-1].startswith("Wrote ") and "nba-early-2026-10-22.json with 5 games" in lines27e[-1]
              and not any("OLD nbasim.py" in l for l in lines27e))
        lines27n = []
        p27n = make_nba_early("2026-10-22", tmp27e, lines27n.append, day_games=lambda d: {"2026-10-22": [_g27("3", "MIA", "CHI", dk27(lineM)), _g27("4", "DEN", "UTA", None)]}.get(d, []))
        with open(p27n, "r", encoding="utf-8") as f:
            n27e = json.load(f)
        check("nba early: a night with no game eight apart says no call and names the widest; a folder with no ledger writes an empty file and says to run the ledger; the default date of the mode is tomorrow",
              [g["call"] for g in n27e["games"]] == [False, False] and any(l.startswith("  THE EARLY TOTAL for 2026-10-22: no call. No game stands 8 or more from its number; the widest is Heat @ Bulls at ") for l in lines27n)
              and (lambda L: (make_nba_early("2026-10-22", tempfile.mkdtemp(), L.append, day_games=lambda d: day27.get(d, [])), any(l.startswith("No ledger in ") for l in L), any("THE EARLY TOTAL for 2026-10-22: no call. No game has a number to read yet." in l for l in L))[1:])([]) == (True, True)
              and default_date("nba-early", dt.date(2026, 11, 27)) == "2026-11-28" and default_date("nba", dt.date(2026, 11, 27)) == "2026-11-27" and default_date("nba-grade", dt.date(2026, 11, 27)) == "2026-11-26")
        import io as _io27
        real27e, seen27e, out27e = make_nba_early, [], sys.stdout
        make_nba_early = lambda d, o, lg, topup=False, day_games=None: seen27e.append((d, o, topup)) or "stub"
        sys.stdout = _io27.StringIO()
        try:
            want27e = (nba_early_date(dt.datetime.now()), nba_early_date(dt.datetime.now() + dt.timedelta(seconds=30)))   # either, should the clock pass five or midnight in between
            rc27e = (main(["nba-early", "--out", tmp27e, "--quiet"]), main(["nba-early", "--date", "2026-12-01", "--no-ledger", "--out", tmp27e, "--quiet"]))
        finally:
            make_nba_early, sys.stdout = real27e, out27e
        check("nba early, the command line: python slate.py nba-early hands the run the early mode's own date (tomorrow, or today's games after midnight), the folder, and the ledger's top-up; --date and --no-ledger are passed on as given",
              rc27e == (0, 0) and len(seen27e) == 2 and seen27e[0][0] in want27e and seen27e[0][1:] == (tmp27e, True) and seen27e[1] == ("2026-12-01", tmp27e, False))
        check("nba early: run in the evening it reads tomorrow's games; run after midnight and before five in the morning it is that evening's run made late and reads the games of the day that has just begun",
              nba_early_date(dt.datetime(2026, 11, 27, 17, 30)) == "2026-11-28" and nba_early_date(dt.datetime(2026, 11, 27, 23, 59)) == "2026-11-28" and nba_early_date(dt.datetime(2026, 11, 28, 0, 5)) == "2026-11-28"
              and nba_early_date(dt.datetime(2026, 11, 28, 4, 59)) == "2026-11-28" and nba_early_date(dt.datetime(2026, 11, 28, 5, 0)) == "2026-11-29" and nba_early_date(dt.datetime(2026, 12, 31, 22, 0)) == "2027-01-01")
    class _Eng27(object):
        def __init__(self, v):
            if v is not None:
                self.VERSION = v
    n27 = nba_sim_engine_note(_Eng27(2))
    check("nba sim, the two files go together (27 Nov 2026): this slate.py is written for engine 3; an nbasim.py of engine 2 beside it gets a line that names both engines and says to copy the new file over and run again, "
          "one with no version reads as engine 0, engine 3 and a later one get none, and no module at all gets none (the run says the file is missing in its own words)",
          NBA_SIM_NEEDS == 3 and n27 is not None and n27.startswith("OLD nbasim.py: the nbasim.py in this folder is engine 2 and this slate.py is written for engine 3.") and "copy the nbasim.py that came with this slate.py over the old one" in n27
          and "run the slate again (it is free)" in n27 and "engine 2's" in n27 and (nba_sim_engine_note(_Eng27(None)) or "").startswith("OLD nbasim.py: the nbasim.py in this folder is engine 0")
          and (nba_sim_engine_note(_Eng27("x")) or "").startswith("OLD nbasim.py: the nbasim.py in this folder is engine 0") and nba_sim_engine_note(_Eng27(3)) is None and nba_sim_engine_note(_Eng27(4)) is None
          and (nba_sim_engine_note() is None) == (nbasim is None or nbasim.VERSION >= NBA_SIM_NEEDS))
    if nbasim:
        stars27 = "  " + "*" * 78
        at27 = [i for i, l in enumerate(lines27) if l == "  " + n27]
        sim27 = [g for g in (sl27 or {}).get("games", []) if (g.get("inputs") or {}).get("nbasim")]
        check("nba sim, the two files go together: a slate run with an engine 2 nbasim.py beside it shouts the line in a starred block where the profiles are built and again as the last word before the file is named, "
              "every game with a simulation carries the line in its notes and its block says engine 2, and the run with the right engine says nothing of it",
              len(at27) == 2 and all(lines27[i - 1] == stars27 and lines27[i + 1] == stars27 for i in at27) and lines27[-1].startswith("Wrote ") and at27[1] == len(lines27) - 4
              and at27[0] < min(i for i, l in enumerate(lines27) if " @ " in l) and len(sim27) >= 1 and all(n27 in g["notes"] for g in sim27) and all(json.loads(g["inputs"]["nbasim"])["v"] == 2 for g in sim27)
              and all(n27 not in g["notes"] for g in sl27["games"] if not (g.get("inputs") or {}).get("nbasim"))
              and not any("OLD nbasim.py" in l for l in lines7) and not any("OLD nbasim.py" in n for g in sl7["games"] for n in g["notes"]) and nbasim.VERSION == 3)
        d3 = nbasim.demo_setup()
        lg3 = d3["league"]
        a3_ = dict(d3["away"], b2b=False, r3in4=False, out_adj=0.0, out_dadj=0.0)
        h3_ = dict(d3["home"], b2b=False, r3in4=False, out_adj=0.0, out_dadj=0.0)
        t3 = lambda a, h: (nbasim._target(a, h, lg3, False) * 100.0, nbasim._target(h, a, lg3, True) * 100.0)   # (the away club's, the home club's) points per 100
        base3 = t3(a3_, h3_)
        adj3 = nba_sim_out_adj(o3a, 0.0)
        out3 = t3(a3_, dict(h3_, out_adj=adj3[0], out_dadj=adj3[1]))
        b2b3, r34_3 = t3(a3_, dict(h3_, b2b=True)), t3(a3_, dict(h3_, r3in4=True))
        check("nba sim, engine 3: through nbasim's target a home club with 1.875 of charge against a mean of nought scores 0.77 of it less per 100 and gives up 0.13 of it more (0.90 of the charge on the margin, 0.64 on the total); a home club on no rest scores 0.95 less and gives up 0.63 more (1.58 of margin, 0.32 of total), on a third game in four nights 0.17 and 0.12; the engine is version 3",
              abs(out3[1] - base3[1] + 0.77 * 1.875) < 1e-9 and abs(out3[0] - base3[0] - 0.13 * 1.875) < 1e-9
              and abs(b2b3[1] - base3[1] + 0.95) < 1e-9 and abs(b2b3[0] - base3[0] - 0.63) < 1e-9 and abs(r34_3[1] - base3[1] + 0.17) < 1e-9 and abs(r34_3[0] - base3[0] - 0.12) < 1e-9
              and nbasim.VERSION == 3 and (nbasim.LEAGUE["rest_b2b"], nbasim.LEAGUE["rest_b2b_opp"], nbasim.LEAGUE["rest_3in4"], nbasim.LEAGUE["rest_3in4_opp"]) == (-0.95, 0.63, -0.17, 0.12))
        # the block hands both numbers to the runs: the simulation is watched as nba_sim_block calls it
        seen3 = []
        _sim3, _anc3 = nbasim.simulate, nbasim.simulate_anchored

        def _spy_own(setup, *a, **k):
            seen3.append(("own", setup["away"].get("out_adj"), setup["away"].get("out_dadj"), setup["home"].get("out_adj"), setup["home"].get("out_dadj")))
            return _sim3(setup, *a, **k)

        def _spy_mkt(setup, *a, **k):
            seen3.append(("mkt", setup["away"].get("out_adj"), setup["away"].get("out_dadj"), setup["home"].get("out_adj"), setup["home"].get("out_dadj")))
            return _anc3(setup, *a, **k)
        prof3 = {"league": dict(nbasim.LEAGUE), "last": {}, "teams": {"BOS": dict(d3["away"], n=10), "NYK": dict(d3["home"], n=10)}}
        g3 = {"away": "BOS", "home": "NYK", "id": "4019000101", "date": "2026-10-26", "odds": {"total": 221.5, "sp": -1.5, "book": "Draft Kings"}}
        sides3 = [{"out": o3a, "nick": "Celtics"}, {"out": [], "nick": "Knicks"}]
        nbasim.simulate, nbasim.simulate_anchored = _spy_own, _spy_mkt
        try:
            blk3 = nba_sim_block(g3, sides3, prof3, None, None, 120, (lambda s_: None), out_mean=m3)
            blk3n = nba_sim_block(g3, sides3, prof3, None, None, 120, (lambda s_: None))
        finally:
            nbasim.simulate, nbasim.simulate_anchored = _sim3, _anc3
        want3 = (-0.77 * (1.875 - m3), -0.13 * (1.875 - m3), 0.77 * m3, 0.13 * m3)
        check("nba sim, engine 3: the row's block plays both views with the club's own number and the other side's, and carries the slate's mean, each club's charge and both effects; a block built with no mean plays engine 2's rule and says nothing of a mean",
              blk3 is not None and blk3n is not None and [x[0] for x in seen3] == ["own", "mkt", "own", "mkt"] and seen3[0][1:] == want3 and seen3[1][1:] == want3
              and seen3[2][1:] == (-1.875, 0.0, 0.0, 0.0) and seen3[3][1:] == (-1.875, 0.0, 0.0, 0.0)
              and blk3["v"] == 3 and blk3["out_mean"] == round(m3, 2) and blk3["prof"]["away"]["charge"] == 1.88 and blk3["prof"]["away"]["out"] == round(want3[0], 2) and blk3["prof"]["away"]["outo"] == round(-want3[1], 2)
              and blk3["prof"]["home"]["charge"] == 0.0 and blk3["prof"]["home"]["out"] == round(want3[2], 2) and blk3["prof"]["home"]["outo"] == round(-want3[3], 2) and blk3["prof"]["home"]["r3in4"] is False
              and "out_mean" not in blk3n and blk3n["prof"]["away"]["out"] == -1.88 and blk3n["prof"]["away"]["outo"] == 0.0 and blk3n["prof"]["away"]["charge"] == 1.88)
    check("nba play-by-play: the play codes", [nba_pbp_code(t, s, p) for t, s, p in (("Substitution", False, 0), ("Shooting Foul", False, 0), ("Offensive Charge", False, 0), ("Full Timeout", False, 0), ("Official Timeout", False, 0),
                                                                                       ("Free Throw - 1 of 2", True, 1), ("Jump Shot", True, 3), ("Jump Shot", False, 0), ("Defensive Rebound", False, 0), ("Bad Pass\nTurnover", False, 0),
                                                                                       ("End Period", False, 0), ("Ref-Initiated Review (Overturned)", False, 0), ("Traveling", False, 0))]
          == ["S", "SF", "OF", "T", "TX", "FT", "M", "X", "DR", "TV", "E", "R", "TV"] and nba_clock_seconds("7:49") == 469.0 and nba_clock_seconds("0:02.3") == 2.3 and nba_clock_seconds("") is None)
    pb = nba_pbp_compact({"id": "1", "date": "2026-10-23", "away": "CHI", "home": "MIL", "fa": 132, "fh": 125},
                         {"boxscore": {"teams": [{"team": {"id": "4"}, "homeAway": "away"}, {"team": {"id": "15"}, "homeAway": "home"}]},
                          "plays": [{"period": {"number": 1}, "clock": {"displayValue": "7:49"}, "type": {"text": "Substitution"}, "team": {"id": "4"}, "participants": [{"athlete": {"id": "11"}}, {"athlete": {"id": "12"}}], "awayScore": 6, "homeScore": 16},
                                    {"period": {"number": 1}, "clock": {"displayValue": "7:30"}, "type": {"text": "Jump Shot"}, "team": {"id": "15"}, "scoringPlay": False, "pointsAttempted": 3, "text": "X misses 26-foot three point jumper", "participants": [{"athlete": {"id": "21"}}], "awayScore": 6, "homeScore": 16},
                                    {"period": {"number": 4}, "clock": {"displayValue": "0:00.0"}, "type": {"text": "End Game"}, "awayScore": 132, "homeScore": 125}]})
    check("nba play-by-play: a compact game keeps the period, the clock, the code, the side, the players, the score and a miss's attempt value",
          pb["n"] == 3 and pb["plays"][0] == [1, 469.0, "S", 0, ["11", "12"], 6, 16, 0] and pb["plays"][1] == [1, 450.0, "X", 1, ["21"], 6, 16, 3] and pb["plays"][2][2] == "E" and pb["plays"][2][3] == -1 and pb["ot"] == 0)
    check("nba top-up: the slate run brings this season's ledger up to date first, and a failure is logged while the run goes on",
          calls == [("2026-10-21", tmp7, None)] and lines10[0] == "Bringing this season's ledger up to date first:" and lines10[1] == "  stub ran"
          and any(l == "  Could not bring the ledger up to date (ESPN down); the run goes on with the ledger as it is." for l in lines10) and p11 == (False, NBA_SIM_RUNS, False) and NBA_SIM_RUNS == 10000)   # the third default: not the closing-line run (6 Nov 2026)
    check("nba slate: the scoreboard for a day, finals and scheduled games alike, on the US date with the half-time score",
          len(day) == 4 and day[0]["final"] is True and day[0]["ha"] == 51 and day[0]["hh"] == 49 and day[0]["fa"] == 101 and day[0]["date"] == "2026-10-21"
          and day[1]["final"] is False and day[1]["state"] == "Scheduled" and day[1]["away"] == "BOS" and day[1]["home"] == "NYK" and day[1]["hn"] == "Knicks" and day[1]["venue"] == "Madison Square Garden"
          and day[3]["home"] == "UTA" and day[3]["type"] == 1)
    check("nba slate: the team tables from the ledger (Boston 120.0 per 100 on six games, the slowest; San Antonio the fastest), the league at twenty games",
          tabs7["BOS"]["n"] == 6 and round(tabs7["BOS"]["ortg"], 1) == 120.0 and tabs7["BOS"]["last"] == "2026-10-20" and tabs7["BOS"]["pace"] < tabs7["SAS"]["pace"] and tabs7["POR"]["n"] == 2
          and tabs7["SAS"]["n"] == 7 and tabs7["SAS"]["hw"] == 2 and lg7 is not None and lg7["n"] == 43 and 100 < lg7["ortg"] < 112 and lg7["ppg"] < 220)
    rows7 = {"%s @ %s" % (g["away"], g["home"]): g for g in sl7["games"]}
    bn = rows7.get("Celtics @ Knicks") or {"inputs": {}, "notes": []}
    check("nba slate: three rows (the final left out), each with the sport, the date, the id and the tip-off",
          len(sl7["games"]) == 3 and set(rows7) == {"Celtics @ Knicks", "Trail Blazers @ Lakers", "Nuggets @ Jazz"} and all(g["sport"] == "NBA" and g["gdate"] == "2026-10-21" for g in sl7["games"])
          and bn["gameId"] == "4019000101" and bn["first_tip_utc"] == "2026-10-22T00:00Z" and os.path.basename(p7) == "nba-slate-2026-10-21.json")
    check("nba slate: the ratings, pace, games and the league fill at five games; both sides on a back to back read rest 0",
          bn["inputs"]["naort"] == "120.0" and bn["inputs"]["nagp"] == "6" and bn["inputs"]["nhgp"] == "6" and bn["inputs"]["narest"] == "0" and bn["inputs"]["nhrest"] == "0"
          and bn["inputs"]["napace"] == "95.8" and bn["inputs"]["nlrtg"] != "" and bn["inputs"]["nlpace"] != "" and float(bn["inputs"]["nhdrt"]) > 100)
    out7 = json.loads(bn["inputs"]["nbaout"]) if bn["inputs"].get("nbaout") else {"away": [], "home": []}
    moved = [e for e in out7["away"] if e["id"] == "7777"]
    star = [e for e in out7["away"] if e["id"] == "9000"]
    rookie = [e for e in out7["away"] if e["id"] == "8888"]
    check("nba slate: the who-is-out list keys each man by his id, so a traded player carries LAST season's line with his old club named, a regular this season's, a rookie none",
          len(out7["away"]) == 3 and len(moved) == 1 and moved[0]["st"] == "Out" and moved[0]["mpg"] == 30.0 and moved[0]["src"] == "last season" and moved[0]["note"] == "Hamstring; with Lakers last season"
          and star[0]["st"] == "Questionable" and star[0]["mpg"] == 34.0 and star[0]["src"] == "this season" and star[0]["g"] == 6 and "mpg" not in rookie[0]
          and out7["away"][0]["id"] == "9000" and len(out7["home"]) == 2 and out7["home"][0]["n"] == "Knicks Star" and out7["home"][0]["st"] == "Day-To-Day")
    sbk = json.loads(bn["inputs"]["nbasim"]) if bn["inputs"].get("nbasim") else {}
    ch7 = NBA_SIM_OUT_PPG * moved[0]["ppg"] if moved else 0.0
    check("nba sim, engine 3: the slate takes the mean charge of its six clubs off each club's, the row's block carries the mean, each club's charge and what it does to its own scoring and the other side's, and the log says so",
          ch7 > 0 and sbk.get("v") == 3 and sbk.get("out_mean") == round(ch7 / 6.0, 2) and sbk["prof"]["away"]["charge"] == round(ch7, 2) and sbk["prof"]["home"]["charge"] == 0.0
          and sbk["prof"]["away"]["out"] == round(-0.77 * (ch7 - ch7 / 6.0), 2) and sbk["prof"]["away"]["outo"] == round(0.13 * (ch7 - ch7 / 6.0), 2)
          and sbk["prof"]["home"]["out"] == round(0.77 * (ch7 / 6.0), 2) and sbk["prof"]["home"]["outo"] == round(-0.13 * (ch7 / 6.0), 2) and sbk["prof"]["away"]["b2b"] is True and sbk["prof"]["away"]["r3in4"] in (True, False)
          and any(l.startswith("Simulation, the men out: the clubs on tonight's slate carry %.2f points per 100 of charge on average (6 clubs); each club is priced against that, 77%% off its own scoring and 13%% on the other side's." % (ch7 / 6.0)) for l in lines7))
    check("nba slate: the id is read off the player-card link or the headshot when the page gives none, the name stands in when there is neither, and the page's comment and return date ride along",
          moved[0]["c"] == "Man (hamstring) is out for Wednesday's game against the Knicks." and moved[0]["ret"] == "2026-10-28" and "past" not in moved[0] and "c" not in star[0]
          and rookie[0]["ret"] == "2026-10-19" and rookie[0]["past"] is True
          and [e["id"] for e in out7["home"]] == ["9001", "No Id Man"] and any("Injury report: 2 clubs, 5 players listed" in l for l in lines7)
          and espn_athlete_id({"links": [{"href": "https://www.espn.com/nba/player/_/id/4585618/keshon-gilbert"}]}) == "4585618" and espn_athlete_id({}) == "")
    check("nba slate: the scoreboard's book rides as a note with the opener, fills the Opened box, and a move of a point or more is a context line",
          bn["inputs"]["opened"] == "224.5" and any(n == "Draft Kings on ESPN's scoreboard at the slate run: total 221.5 (-115/-105), opened 224.5; Knicks -1.5 (-108/-112), opened -2.5; moneyline Knicks -115 / Celtics -105. Shown for the opener and as a check on the carded book; the lines come from the odds run." for n in bn["notes"])
          and any(c["k"] == "move" and c["s"] == "shown" and c["t"] == "Draft Kings: the total opened 224.5 and sits 221.5, down 3; Knicks opened -2.5 and sit -1.5." for c in (json.loads(bn["inputs"]["nbactx"]) if bn["inputs"].get("nbactx") else []))
          and _odds_num("o221.5") == 221.5 and _odds_num("u221.5") == 221.5 and _odds_num("+105") == 105.0 and _odds_num("-1.5") == -1.5 and _odds_num("EVEN") == 100.0 and _odds_num(None) is None and _odds_num("x") is None)
    ctx7 = json.loads(bn["inputs"]["nbactx"]) if bn["inputs"].get("nbactx") else []
    kinds7 = [(c["k"], c["side"], c["s"]) for c in ctx7]
    check("nba slate: the context lines carry the tag (Boston's offence faded, pace shown, the back to back a label, the regular out shown)",
          ("ratings_faded", "away", "faded") in kinds7 and ("pace", "away", "shown") in kinds7 and ("rest", "away", "label") in kinds7 and ("rest", "home", "label") in kinds7 and ("out", "away", "shown") in kinds7
          and any(c["t"] == "Celtics score 120.0 per 100 possessions, 1st best in the league (6 games)." for c in ctx7)
          and any(c["t"] == "Celtics without Moved Man: 30 minutes a game of regulars." for c in ctx7) and any(c["t"] == "Celtics on a back to back." for c in ctx7)
          and all("faded" in c["tag"] for c in ctx7 if c["k"] == "ratings_faded"))
    pl = rows7.get("Trail Blazers @ Lakers") or {"inputs": {}, "notes": []}
    dj = rows7.get("Nuggets @ Jazz") or {"inputs": {}, "notes": []}
    check("nba slate: a club with two games keeps its ratings blank with a note; its games and rest still fill, the other side's ratings too; no book on the event, no opener and no note",
          pl["inputs"]["naort"] == "" and pl["inputs"]["nagp"] == "2" and pl["inputs"]["narest"] == "1" and pl["inputs"]["nhort"] != "" and pl["inputs"]["nhgp"] == "5"
          and any(n.startswith("Trail Blazers has 2 games this season: the ratings are left blank until 5") for n in pl["notes"])
          and pl["inputs"]["opened"] == "" and not any("scoreboard" in n for n in pl["notes"]))
    check("nba slate: a preseason game is flagged, and the two watched clubs are named on the row and in the context",
          any(n.startswith("PRESEASON") for n in dj["notes"]) and any(n.startswith("Nuggets: a club the close has run under") for n in dj["notes"]) and any(n.startswith("Jazz: a club") for n in dj["notes"])
          and sum(1 for c in (json.loads(dj["inputs"]["nbactx"]) if dj["inputs"].get("nbactx") else []) if c["k"] == "watched") == 2)
    refs7 = json.loads(bn["inputs"]["nbarefs"]) if bn["inputs"].get("nbarefs") else None
    foster_games = [g for g in led_now if g.get("off") and "Scott Foster" in g["off"]]
    check("nba slate: the referee table from the ledgers rides in the row (each official's games, free throws and points a game, the league's beside), and the crew fills from the league's feed by tricode or game code",
          refs7 is not None and refs7["lg"][0] == 40 and refs7["lg"][1] == 40.0 and set(refs7["r"]) == {"Scott Foster", "Tony Brothers", "Marc Davis", "Zach Zarba", "Eric Dalen", "Jason Goldenberg"}
          and refs7["r"]["Scott Foster"][0] == len(foster_games) and refs7["r"]["Scott Foster"][2] == round(sum(g["fa"] + g["fh"] for g in foster_games) / float(len(foster_games)), 1)
          and refs7["r"]["Scott Foster"][3:] == [66, 41, 0, 1] and refs7["r"]["Zach Zarba"][3:] == [58, 60, 1, 1] and refs7["r"]["Tony Brothers"][5:] == [0, 1]
          and any("Scott Foster 40.0 FTA / " in l and "over the close 66-41 the last two seasons, 0-1 this season" in l for l in lines7)
          and nba_season_ref_ou(led_now, "/nonexistent/odds-log.json") == {} and NBA_REF_OU["Scott Foster"] == [109, 66, 41, 2]
          and bn["inputs"]["ncrew"] == "Scott Foster, Tony Brothers, Marc Davis" and pl["inputs"]["ncrew"] == "Zach Zarba, Eric Dalen, Jason Goldenberg" and dj["inputs"]["ncrew"] == ""
          and any(n.startswith("No crew on the league's feed for this game yet") for n in dj["notes"]) and not any("No crew" in n for n in bn["notes"])
          and any("Crews: 2 games on the league's assignments feed" in l for l in lines7) and any(l.startswith("  crew: Scott Foster 40.0 FTA / ") for l in lines7)
          and bare["inputs"]["ncrew"] == "" and not any("No crew" in n for n in bare["notes"]))
    check("nba slate: the printout names the ledger, the injury report and each game", any("Ledger 2026-27: 43 games" in l for l in lines7) and any("Injury report: 2 clubs, 5 players listed" in l for l in lines7)
          and any(l.startswith("Celtics @ Knicks  (Madison Square Garden") for l in lines7) and any("Wrote" in l and "3 games" in l for l in lines7))
    check("nba slate: without a ledger or the injury page the row says so and the boxes stay blank", bare["inputs"]["naort"] == "" and bare["inputs"]["nagp"] == "0" and bare["inputs"]["nbaout"] == '{"away":[],"home":[]}'
          and any("injury report could not be read" in n for n in bare["notes"]) and not any("no game in the ledger" in n for n in bare["notes"]))
    # the starting fives (20 Oct 2026): RotoWire's page parsed, found by club, carried on the row, and read only on the two days the page shows
    rwd, rwn = parse_rotowire_nba(_canned_rotowire_nba("October 21, 2026"))
    check("rotowire nba: the page's date, each club's five with the position and the full name, the status, the may-not-play men with theirs; the hidden out-for-season row and the tools box skipped",
          rwd == "October 21, 2026" and set(rwn) == {"Celtics", "Knicks"} and rwn["Celtics"]["status"] == "expected" and rwn["Knicks"]["status"] == "confirmed"
          and rwn["Celtics"]["five"] == [["PG", "Derrick White"], ["SG", "Jaylen Brown"], ["SF", "Jayson Tatum"], ["PF", "Moved Man"], ["C", "Mitchell Robinson"]]
          and rwn["Celtics"]["maybe"] == [["G", "Celtics Star", "Ques"], ["C", "Devin Carter", "Out"]] and rwn["Knicks"]["maybe"] == [] and [p for p, n in rwn["Knicks"]["five"]] == ["PG", "SG", "SF", "PF", "C"]
          and rwn["Celtics"]["abbr"] == "BOS" and rwn["Knicks"]["abbr"] == "NYK" and rwn["Celtics"]["opp"] == "Knicks" and rwn["Celtics"]["home"] is False and rwn["Knicks"]["home"] is True)
    check("rotowire nba: a club is found by its nickname, else by its code with RotoWire's own mapped, else not at all",
          nba_lineup_for({"rw": rwn}, "Celtics", "BOS") is rwn["Celtics"] and nba_lineup_for({"rw": rwn}, "New York", "NYK") is rwn["Knicks"]
          and nba_lineup_for({"rw": {"Suns": {"abbr": "PHO"}}}, "Phoenix", "PHX") == {"abbr": "PHO"} and nba_lineup_for({"rw": rwn}, "Lakers", "LAL") is None and nba_lineup_for(None, "Celtics", "BOS") is None)
    lines10 = []
    with_five = build_nba_game(day[1], "2026-10-21", {}, None, {}, {}, {}, lines10.append, have_ledger=False, lineups={"rw": rwn, "rw_date": rwd})
    lu10 = json.loads(with_five["inputs"]["nbalineup"]) if with_five["inputs"].get("nbalineup") else {}
    check("nba slate: the fives ride in the row with the status and the may-not-play men, the printout names them, and a row without the page has an empty box and no note",
          lu10.get("src") == "RotoWire" and lu10["away"]["status"] == "expected" and lu10["away"]["five"][0] == ["PG", "Derrick White"] and lu10["away"]["maybe"][1] == ["C", "Devin Carter", "Out"]
          and lu10["home"]["status"] == "confirmed" and lu10["home"]["five"][4] == ["C", "Karl-Anthony Towns"] and lu10["home"]["maybe"] == []
          and any(l == "  away starting five, RotoWire (EXPECTED): PG Derrick White, SG Jaylen Brown, SF Jayson Tatum, PF Moved Man, C Mitchell Robinson; may not play: Celtics Star (Ques), Devin Carter (Out)" for l in lines10)
          and any(l == "  home starting five, RotoWire (CONFIRMED): PG Jalen Brunson, SG Mikal Bridges, SF Josh Hart, PF OG Anunoby, C Karl-Anthony Towns" for l in lines10)
          and bare["inputs"]["nbalineup"] == "" and not any("No starting five" in n for n in bare["notes"]))
    one_side = build_nba_game(day[1], "2026-10-21", {}, None, {}, {}, {}, (lambda s: None), have_ledger=False, lineups={"rw": {"Celtics": rwn["Celtics"]}, "rw_date": rwd})
    check("nba slate: a club RotoWire has not posted is noted and its side is null; the slate's own run carried the fives on the two days it reads the page",
          json.loads(one_side["inputs"]["nbalineup"])["home"] is None and json.loads(one_side["inputs"]["nbalineup"])["away"]["status"] == "expected"
          and any(n == "No starting five on RotoWire for the Knicks yet." for n in one_side["notes"])
          and (bn["inputs"].get("nbalineup", "") != "") == ((dt.date(2026, 10, 21) - dt.date.today()).days in (0, 1)))
    # recent form (22 Oct 2026): the last five from the ledger with the close the odds run saw
    with open(odds_log_path(tmp7), encoding="utf-8") as f:
        logd7 = json.load(f)
    f5 = nba_recent_form(led_now, "BOS", "2026-10-21", logd7)
    check("nba form: the club's last five before the date, oldest first, with the half from the quarters and the close the odds run saw where it saw one",
          [x["date"] for x in f5] == ["2026-10-14", "2026-10-15", "2026-10-16", "2026-10-17", "2026-10-20"]
          and f5[-1] == {"date": "2026-10-20", "opp": "Knicks", "home": False, "pf": 115, "pa": 114, "h1f": 56, "h1a": 56, "end": "REG", "ctot": None, "ch1": None, "csp": None}
          and f5[0]["home"] is True and f5[0]["opp"] == "Spurs" and f5[0]["pf"] == 115 and f5[0]["pa"] == 100
          and f5[3] == {"date": "2026-10-17", "opp": "Knicks", "home": False, "pf": 115, "pa": 114, "h1f": 56, "h1a": 56, "end": "REG", "ctot": 230.0, "ch1": 115.0, "csp": -2.5}
          and [x["pf"] for x in nba_recent_form(led_now, "POR", "2026-10-21", logd7)] == [98, 97] and nba_recent_form(led_now, "XXX", "2026-10-21", logd7) == [] and nba_recent_form(led_now, "BOS", "2026-10-13", logd7) == [])
    form7 = json.loads(bn["inputs"]["nbaform"]) if bn["inputs"].get("nbaform") else {}
    check("nba slate: the form rides in the row for both sides and the printout sums it; a row without a ledger has none",
          len(form7.get("away") or []) == 5 and len(form7.get("home") or []) == 5 and form7["home"][-1]["opp"] == "Celtics" and form7["home"][-1]["pf"] == 114
          and any(l == "  away last 5: 5-0, over 0-1 against the close, 115.0 for and 108.4 against" for l in lines7) and bare["inputs"]["nbaform"] == "")
    today10 = dt.date.today()
    todays_line = "%s %d, %d" % (today10.strftime("%B"), today10.day, today10.year)
    _cache[ROTOWIRE_NBA] = _canned_rotowire_nba(todays_line)
    _cache[ROTOWIRE_NBA + "?date=tomorrow"] = _canned_rotowire_nba(todays_line)   # tomorrow's page carries today's date in its subtitle before the lineups are posted
    try:
        lines11, lines12, lines13 = [], [], []
        lu_today = nba_lineups(today10.isoformat(), lines11.append)
        lu_tmrw = nba_lineups((today10 + dt.timedelta(days=1)).isoformat(), lines12.append)
        lu_far = nba_lineups("2030-01-01", lines13.append)
        _cache[ROTOWIRE_NBA] = _canned_rotowire_nba("January 1, 2030")
        lines14 = []
        lu_stale = nba_lineups(today10.isoformat(), lines14.append)
    finally:
        _cache.pop(ROTOWIRE_NBA, None)
        _cache.pop(ROTOWIRE_NBA + "?date=tomorrow", None)
    check("nba lineups: today's page is read and checked against its date line, tomorrow's is read on its own say-so, another day's page is refused, any other day is not fetched",
          set(lu_today["rw"]) == {"Celtics", "Knicks"} and lu_today["rw_date"] == todays_line and lu_today["why"] == "" and any(l == "RotoWire NBA lineups for %s: 2 clubs' starting fives, 1 confirmed." % todays_line for l in lines11)
          and set(lu_tmrw["rw"]) == {"Celtics", "Knicks"} and lu_tmrw["rw_date"] == (today10 + dt.timedelta(days=1)).isoformat()
          and lu_far["rw"] == {} and lu_far["why"] == "RotoWire's page shows today and tomorrow only, and 2030-01-01 is neither" and any("today and tomorrow only" in l for l in lines13)
          and lu_stale["rw"] == {} and any(l == "RotoWire NBA lineups: RotoWire's page is for January 1, 2030, not %s; not used." % today10.isoformat() for l in lines14))
    no_five = build_nba_game(day[1], "2026-10-21", {}, None, {}, {}, {}, (lambda s: None), have_ledger=False, lineups=lu_far)
    check("nba slate: when the page gave nothing the row says why, so the reason shows on the sheet's slate list and not only in the window",
          no_five["inputs"]["nbalineup"] == "" and any(n == "No starting fives on the row: RotoWire's page shows today and tomorrow only, and 2030-01-01 is neither. The card's Starting five block stays empty; run the slate again later." for n in no_five["notes"]))
    g8 = {"%s @ %s" % (g["away"], g["home"]): g for g in gr8["games"]}
    check("nba grade: the finals with the half-time score from the line scores, or from the summary when the scoreboard has none; the close attached; a game not played skipped",
          len(gr8["games"]) == 2 and g8["Celtics @ Knicks"]["finals"] == {"fa": "110", "fh": "105", "f5a": "55", "f5h": "55"} and g8["Celtics @ Knicks"]["close"] == {"ctot": "221.5", "cf5": "110.5"}
          and g8["Warriors @ Lakers"]["finals"] == {"fa": "120", "fh": "118", "f5a": "58", "f5h": "58"} and "close" not in g8["Warriors @ Lakers"] and g8["Warriors @ Lakers"]["sport"] == "NBA"
          and any("Mavericks @ Suns: Scheduled, not final; skipped" in l for l in lines8) and os.path.basename(p8) == "nba-grade-2026-10-22.json")
    fetch_json = fake_nhl
    try:
        sjs = nhl_club_goalies("SJS", "20262027")
    finally:
        fetch_json = real
    check("a team with no games falls back to last season's goalies still on the roster, shots halved",
          len(sjs) == 1 and sjs[0]["name"] == "Yaroslav A" and sjs[0]["shots"] == 800 and sjs[0]["season"] == "20252026")
    fetch_json = fake_nhl
    try:
        _LANDING_CACHE.clear()
        scanned = nhl_ledger_scan("2026-10-06", "2026-10-06", set(), lines2.append)
    finally:
        fetch_json = real
    check("ledger: a week's scan takes the finals, with periods, shots and the empty-net goal",
          len(scanned) == 1 and scanned[0]["id"] == 2026020005 and scanned[0]["fa"] == 2 and scanned[0]["fh"] == 3
          and scanned[0]["p1a"] == 1 and scanned[0]["p3h"] == 1 and scanned[0]["sa"] == 29 and scanned[0]["enh"] == 1 and scanned[0]["end"] == "REG")
    # the slate fills the first-period last ten from a ledger with enough games
    fetch_json = fake_nhl
    try:
        led_games = [dict(synthetic[0], date="2026-09-%02d" % d, p1a=1, p1h=1) for d in range(21, 28)]
        row3 = build_nhl_game(nhl_schedule("2026-10-07")[0], "2026-10-07", "20262027", nhl_team_summary("20262027"), lines2.append, led_games)
    finally:
        fetch_json = real
    check("ledger: the slate fills each side's first-period last ten (2.00 on seven games)", row3["inputs"]["ap1l10"] == "2.00" and row3["inputs"]["hp1l10"] == "2.00")
    check("nhl empty-net habits: the slate leaves them blank under ten finals", row3["inputs"]["aenc"] == "" and any("empty-net habits are left blank until 10" in n for n in row3["notes"]))
    fetch_json = fake_nhl
    try:
        row4 = build_nhl_game(nhl_schedule("2026-10-07")[0], "2026-10-07", "20262027", nhl_team_summary("20262027"), lines2.append, None, (rates, lg))
    finally:
        fetch_json = real
    i4 = row4["inputs"]
    check("moneypuck: the slate fills the xG boxes for a club with five games and leaves a four-game club blank, with the league mean beside them",
          i4["axgf"] == "2.50" and i4["axga"] == "3.50" and i4["hxgf"] == "" and i4["hxga"] == "" and i4["xglg"] == "2.97"
          and any("expected goals left blank until 5" in n for n in row4["notes"]))
    check("ledger: without a ledger the slate says so", any("No league ledger" in n for n in row["notes"]))

    print("betting splits")
    # DraftKings' page in the shape it has (19 Nov 2026): a card a game, a label a market, a row a side with its odds, its share of the money and of the bets
    def spl_row(sel, odds, money, bets):
        return ('<div class="tb-sodd grid py-1 text-sm"> <div class="tb-slipline min-w-0 font-medium">%s</div> <div> <a target="_blank" class="tb-odd-s inline-block" href="https://sportsbook.draftkings.com/event/35038013?outcomes=0ML_1&#038;x=1"> %s </a> </div> '
                '<div>%d%% <div class="tb-progress h-2"> <div class="h-2 bg-brand-green" style="width: %d%%"></div> </div> </div> <div>%d%% <div class="tb-progress h-2"> <div class="h-2" style="width: %d%%"></div> </div> </div> </div>') % (sel, odds, money, money, bets, bets)

    def spl_card(title, when, markets, badge=True):
        head = ('<h5 class="tb-se-title-new mt-0 mb-0"> <a target="_blank" href="https://sportsbook.draftkings.com/event/35038013?a=1" class="block"> <img class=\'mr-2\' src=\'x.png\' alt=\'\'/> %s </a> </h5>' if badge else
                '<h5 class="mt-0 mb-0"> <a target="_blank" href="https://sportsbook.draftkings.com/event/35040607?a=1" class="no-underline text-brand-orange"> %s </a> </h5>') % title
        body = "".join('<div class="py-2.5"> <div class="mb-1 text-[11px] font-bold uppercase text-brand-orange"> %s </div> <div class="tb-sm space-y-0.5"> %s </div> </div>' % (lab, "".join(spl_row(*r) for r in rows)) for lab, rows in markets)
        return ('<div class="tb-se rounded-lg border p-3"> <div class="tb-se-title flex"> %s <span class="shrink-0 text-xs">%s</span> </div> <div class="tb-se-head grid"> <div>Selection</div> <div>Odds</div> <div>Handle</div> <div>Bets</div> </div> '
                '<div class="tb-market-wrap divide-y"> %s </div> </div>') % (head, when, body)
    spl_p1 = ('<html><body> <span>Updated 2:29 PM ET</span> <div class="space-y-4"> '
              + spl_card("POR Trail Blazers @ MIL Bucks", "Thu 11/19 \u00b7 8:10 PM ET", [("Moneyline", [("MIL Bucks", "+411", 13, 5), ("POR Trail Blazers", "\u2212546", 87, 95)]),
                                                                                    ("Spread", [("POR Trail Blazers -11.5", "\u2212108", 87, 66), ("MIL Bucks +11.5", "\u2212112", 13, 34)]),
                                                                                    ("Total", [("Over 230.5", "\u2212112", 1, 23), ("Under 230.5", "\u2212108", 99, 77)])])
              + spl_card("PHI 76ers @ LA Clippers", "Thu 11/19 \u00b7 10:30 PM ET", [("Moneyline", [("LA Clippers", "\u2212150", 50, 60), ("PHI 76ers", "+125", 80, 40)]),      # the money shares add to 130: not kept
                                                                                 ("Alternate Spread", [("LA Clippers -9.5", "+250", 70, 30), ("PHI 76ers +9.5", "\u2212320", 30, 70)]),   # a market the log does not keep: it must not run into the next
                                                                                 ("Total", [("Over 221", "\u2212110", 45, 61), ("Under 221", "\u2212110", 55, 39)])])
              + spl_card("No game here", "Thu 11/19 \u00b7 9:00 PM ET", [("Total", [("Over 5.5", "\u2212110", 50, 50), ("Under 5.5", "\u2212110", 50, 50)])])
              + ' </div> <a href="https://dknetwork.draftkings.com/draftkings-sportsbook-betting-splits/?tb_eg=42133&#038;itm_content=NHL&#038;tb_page=1">1</a> <a href="?tb_eg=42133&#038;tb_page=2">2</a> </body></html>')
    spl_p2 = ('<html><body> <span>Updated 2:29 PM ET</span> '
              + spl_card("MTL Canadiens @ CAR Hurricanes", "Thu 11/19 \u00b7 7:10 PM ET", [("Moneyline", [("CAR Hurricanes", "\u2212345", 85, 93), ("MTL Canadiens", "+275", 15, 7)]),
                                                                                     ("Puck Line", [("CAR Hurricanes -1.5", "\u2212130", 97, 61), ("MTL Canadiens +1.5", "+110", 3, 39)]),
                                                                                     ("Total", [("Over 6.5", "\u2212110", 90, 83), ("Under 6.5", "\u2212110", 10, 17)])], badge=False)
              + " </body></html>")
    spl_d1, spl_d2 = splits_parse(spl_p1), splits_parse(spl_p2)
    check("splits: the page reads as a game a card, three markets of two sides each with odds, the money's share and the bets' share; the time it was updated; its pages",
          spl_d1["updated"] == "2:29 PM ET" and spl_d1["pages"] == [1, 2] and [(g["away"], g["home"], g["when"], g["event"]) for g in spl_d1["games"]] == [
              ("POR Trail Blazers", "MIL Bucks", "Thu 11/19 \u00b7 8:10 PM ET", "35038013"), ("PHI 76ers", "LA Clippers", "Thu 11/19 \u00b7 10:30 PM ET", "35038013")]
          and spl_d1["games"][0]["markets"] == {"Moneyline": [{"sel": "MIL Bucks", "odds": 411.0, "handle": 13, "bets": 5}, {"sel": "POR Trail Blazers", "odds": -546.0, "handle": 87, "bets": 95}],
                                                "Spread": [{"sel": "POR Trail Blazers -11.5", "odds": -108.0, "handle": 87, "bets": 66}, {"sel": "MIL Bucks +11.5", "odds": -112.0, "handle": 13, "bets": 34}],
                                                "Total": [{"sel": "Over 230.5", "odds": -112.0, "handle": 1, "bets": 23}, {"sel": "Under 230.5", "odds": -108.0, "handle": 99, "bets": 77}]})
    check("splits: shares that do not add to a hundred are not kept, a market the log has no place for does not run into the next one, and a card with no two clubs is no game",
          list(spl_d1["games"][1]["markets"]) == ["Total"] and spl_d1["games"][1]["markets"]["Total"][0] == {"sel": "Over 221", "odds": -110.0, "handle": 45, "bets": 61} and len(spl_d1["games"]) == 2)
    check("splits: hockey's card (no badge heading, a puck line) reads the same, the puck line as the spread",
          len(spl_d2["games"]) == 1 and spl_d2["games"][0]["away"] == "MTL Canadiens" and spl_d2["games"][0]["event"] == "35040607"
          and spl_d2["games"][0]["markets"]["Spread"] == [{"sel": "CAR Hurricanes -1.5", "odds": -130.0, "handle": 97, "bets": 61}, {"sel": "MTL Canadiens +1.5", "odds": 110.0, "handle": 3, "bets": 39}])
    check("splits: a page that is not the page gives no games and no error", splits_parse("<html>Access denied</html>") == {"updated": "", "pages": [], "games": []} and splits_parse("") ["games"] == [])
    check("splits: the card's day and hour are Eastern, the year today's, January after a December run the next year's",
          splits_when("Thu 11/19 \u00b7 8:10 PM ET", "2026-11-19") == ("2026-11-19", "20:10") and splits_when("Fri 1/1 \u00b7 12:30 AM ET", "2026-12-31") == ("2027-01-01", "00:30")
          and splits_when("Sat 12/31 \u00b7 12:05 PM ET", "2027-01-01") == ("2026-12-31", "12:05") and splits_when("Thu 11/19", "2026-11-19") == ("2026-11-19", None)
          and splits_when("tonight", "2026-11-19") == (None, None) and splits_when("Thu 2/30 \u00b7 8:10 PM ET", "2026-02-27") == (None, None))
    spl_g = splits_game(spl_d1["games"][0], "2026-11-19")
    check("splits: a game as the log keeps it: the date, the nicknames the odds log uses, the tip, each side by its club whatever the order of the rows",
          spl_g == ("2026-11-19", "Trail Blazers", "Bucks", "20:10", {"ml": {"h": [411.0, 13, 5], "a": [-546.0, 87, 95]}, "sp": {"a": [-11.5, -108.0, 87, 66], "h": [11.5, -112.0, 13, 34]},
                                                                      "tot": {"o": [230.5, -112.0, 1, 23], "u": [230.5, -108.0, 99, 77]}})
          and splits_game(spl_d1["games"][1], "2026-11-19") == ("2026-11-19", "76ers", "Clippers", "22:30", {"tot": {"o": [221.0, -110.0, 45, 61], "u": [221.0, -110.0, 55, 39]}})
          and splits_game(spl_d2["games"][0], "2026-11-19")[1:3] == ("Canadiens", "Hurricanes") and splits_game(spl_d2["games"][0], "2026-11-19")[4]["sp"] == {"h": [-1.5, -130.0, 97, 61], "a": [1.5, 110.0, 3, 39]}
          and splits_game({"away": "X Foo", "home": "Y Foo", "when": "Thu 11/19 \u00b7 8:10 PM ET", "markets": spl_d1["games"][0]["markets"]}, "2026-11-19") is None
          and splits_game(dict(spl_d1["games"][0], when="soon"), "2026-11-19") is None
          and "ml" not in splits_game(dict(spl_d1["games"][0], markets=dict(spl_d1["games"][0]["markets"], Moneyline=[{"sel": "MIL Bucks", "odds": 411.0, "handle": 13, "bets": 5}, {"sel": "BOS Celtics", "odds": -546.0, "handle": 87, "bets": 95}])), "2026-11-19")[4])
    check("splits: Eastern wall time is the Eastern date's own clock, either side of both clock changes",
          all(us_eastern(x).date().isoformat() == us_game_date(x) for x in ("2026-11-20T01:10:00Z", "2026-11-20T04:59:59Z", "2026-11-20T05:00:00Z", "2026-07-04T03:59:00Z", "2026-07-04T04:00:00Z", "2026-03-08T06:59:00Z", "2026-03-08T07:00:00Z", "2026-11-01T05:59:00Z", "2026-11-01T06:00:00Z"))
          and us_eastern("2026-11-20T01:10:00Z") == dt.datetime(2026, 11, 19, 20, 10) and us_eastern("2026-07-04T03:59:00Z") == dt.datetime(2026, 7, 3, 23, 59))
    spl_dir = tempfile.mkdtemp()
    spl_path = splits_log_path(spl_dir)
    spl_k1 = splits_log_update(spl_path, "NBA", spl_d1["games"], "2026-11-19T19:30:00Z", "2:29 PM ET", "2026-11-19")
    with open(spl_path, encoding="utf-8") as f:
        spl_doc = json.load(f)
    spl_e = spl_doc["games"]["NBA|2026-11-19|Trail Blazers @ Bucks"]
    check("splits: the log keys a game as the odds log does, keeps the tip, the event and a snapshot with its moment, the page's own time and that it was before the tip",
          spl_doc["format"] == SPLITS_FORMAT and sorted(spl_doc["games"]) == ["NBA|2026-11-19|76ers @ Clippers", "NBA|2026-11-19|Trail Blazers @ Bucks"] and odds_log_key("NBA", "2026-11-19", "Trail Blazers", "Bucks") in spl_doc["games"]
          and spl_e["tip"] == "2026-11-19 20:10" and spl_e["event"] == "35038013" and len(spl_e["snaps"]) == 1 and spl_e["snaps"][0]["at"] == "2026-11-19T19:30:00Z" and spl_e["snaps"][0]["updated"] == "2:29 PM ET" and spl_e["snaps"][0]["pre"] is True
          and spl_e["snaps"][0]["sp"] == {"a": [-11.5, -108.0, 87, 66], "h": [11.5, -112.0, 13, 34]} and [x[2] for x in spl_k1] == [True, True] and not os.path.exists(spl_path + ".tmp"))
    spl_k2 = splits_log_update(spl_path, "NBA", spl_d1["games"], "2026-11-19T21:00:00Z", "4:00 PM ET", "2026-11-19")
    spl_moved = [dict(spl_d1["games"][0], markets=dict(spl_d1["games"][0]["markets"], Total=[{"sel": "Over 229.5", "odds": -110.0, "handle": 2, "bets": 24}, {"sel": "Under 229.5", "odds": -110.0, "handle": 98, "bets": 76}]))]
    spl_k3 = splits_log_update(spl_path, "NBA", spl_moved, "2026-11-20T01:15:00Z", "8:14 PM ET", "2026-11-19")
    with open(spl_path, encoding="utf-8") as f:
        spl_doc = json.load(f)
    spl_e = spl_doc["games"]["NBA|2026-11-19|Trail Blazers @ Bucks"]
    check("splits: a run that reads the same shares adds nothing; a moved share or number adds a snapshot; one taken after the tip says so; the other game is left as it was",
          [x[2] for x in spl_k2] == [False, False] and [x[2] for x in spl_k3] == [True] and len(spl_e["snaps"]) == 2 and spl_e["snaps"][1]["tot"] == {"o": [229.5, -110.0, 2, 24], "u": [229.5, -110.0, 98, 76]}
          and spl_e["snaps"][1]["pre"] is False and spl_e["snaps"][0]["pre"] is True and len(spl_doc["games"]["NBA|2026-11-19|76ers @ Clippers"]["snaps"]) == 1)
    with open(spl_path, "w", encoding="utf-8") as f:
        f.write("{ not json")
    splits_log_update(spl_path, "NBA", spl_d1["games"], "2026-11-20T15:00:00Z", "10:00 AM ET", "2026-11-19")
    with open(spl_path, encoding="utf-8") as f:
        spl_doc2 = json.load(f)
    spl_aside = [n for n in os.listdir(spl_dir) if n.startswith("splits-log.unreadable-")]
    with open(os.path.join(spl_dir, spl_aside[0]), encoding="utf-8") as f:
        spl_bad = f.read()
    check("splits: a log that does not read is set aside whole and a new one begun, never written over (the page shows today only)",
          spl_aside == ["splits-log.unreadable-20261120150000.json"] and spl_bad == "{ not json" and len(spl_doc2["games"]) == 2)
    spl_empty = splits_log_update(os.path.join(spl_dir, "none.json"), "NBA", [], "2026-11-20T15:00:00Z", "", "2026-11-19")
    check("splits: nothing read, nothing written", spl_empty == [] and not os.path.exists(os.path.join(spl_dir, "none.json")))
    check("splits: a game's line names the side with more of the money than of the bets where the two are twenty apart, by market, and nothing under that",
          splits_line(spl_e, "Trail Blazers", "Bucks") == ["spread: Trail Blazers -11.5 has 87% of the money on 66% of the bets (+21)", "total: Under 229.5 has 98% of the money on 76% of the bets (+22)"]
          and splits_line({"snaps": [{"ml": {"a": [-113.0, 98, 72], "h": [-104.0, 2, 28]}, "sp": {"a": [-1.5, -102.0, 57, 48], "h": [1.5, -119.0, 43, 52]}}]}, "Knicks", "Timberwolves") == ["moneyline: Knicks has 98% of the money on 72% of the bets (+26)"]
          and splits_line({"snaps": [{"sp": {"a": [15.5, -110.0, 59, 40], "h": [-15.5, -110.0, 41, 60]}}]}, "Clippers", "Spurs") == [] and splits_line({"snaps": []}, "A", "B") == [] and SPLITS_GAP == 20
          and splits_line({"snaps": [{"tot": {"o": [224.0, -110.0, 60, 40], "u": [224.0, -110.0, 40, 60]}}]}, "A", "B") == ["total: Over 224.0 has 60% of the money on 40% of the bets (+20)"])
    spl_dir2, spl_log, spl_asked = tempfile.mkdtemp(), [], []

    def spl_page(sport, n):
        spl_asked.append((sport, n))
        return {("NHL", 1): spl_p1.replace("POR Trail Blazers", "LA Kings").replace("MIL Bucks", "TOR Maple Leafs").replace("PHI 76ers", "NY Islanders").replace("LA Clippers", "WPG Jets"), ("NHL", 2): spl_p2}.get((sport, n), "<html></html>")
    spl_out = make_splits("2026-11-19", spl_dir2, spl_log.append, ("NHL", "NBA", "WNBA"), page_of=spl_page)
    with open(spl_out, encoding="utf-8") as f:
        spl_doc3 = json.load(f)
    check("splits: the run follows the page's second page, keeps every game under its sport, says what it kept and that it is logged and not scored; a sport with no games says so; one the page is not asked for is skipped",
          spl_asked == [("NHL", 1), ("NHL", 2), ("NBA", 1)] and sorted(spl_doc3["games"]) == ["NHL|2026-11-19|Canadiens @ Hurricanes", "NHL|2026-11-19|Islanders @ Jets", "NHL|2026-11-19|Kings @ Maple Leafs"]
          and spl_log[0] == "Betting splits, NHL: 3 games from DraftKings' own page (updated 2:29 PM ET; free, no credit). The share of the money against the share of the bets, 20 or more apart:"
          and spl_log[1] == "  Kings @ Maple Leafs  \u00b7  spread: Kings -11.5 has 87% of the money on 66% of the bets (+21)  \u00b7  total: Under 230.5 has 99% of the money on 77% of the bets (+22)"
          and spl_log[2] == "  Islanders @ Jets  \u00b7  nothing 20 apart" and spl_log[3] == "  Canadiens @ Hurricanes  \u00b7  spread: Hurricanes -1.5 has 97% of the money on 61% of the bets (+36)"
          and spl_log[4] == "Betting splits, NBA: no game of 2026-11-19 on DraftKings' page (it listed none, or its layout has changed)."
          and spl_log[5].startswith("Kept in ") and spl_log[5].endswith("to be measured against the close and the finals. Logged, not scored: nothing on the sheet moves on these.") and len(spl_log) == 6)
    spl_log2 = []
    make_splits("2026-11-19", spl_dir2, spl_log2.append, ("NHL",), page_of=spl_page)
    make_splits("2026-11-20", spl_dir2, spl_log2.append, ("NHL",), page_of=spl_page)
    check("splits: a second run with nothing moved says unchanged; a run for another day's date finds no game of that day",
          spl_log2[1].endswith("(+22)  (unchanged since the last run)") and spl_log2[-1] == "Betting splits, NHL: no game of 2026-11-20 on DraftKings' page.")
    spl_rows = [{"sport": "NBA", "gdate": "2026-11-19", "away": "Trail Blazers", "home": "Bucks", "inputs": {"line": "230.5"}},
                {"sport": "NBA", "gdate": "2026-11-19", "away": "Knicks", "home": "Timberwolves", "inputs": {}},
                {"sport": "NHL", "gdate": "2026-11-19", "away": "Kings", "home": "Maple Leafs", "inputs": {}}]
    spl_n = splits_onto_rows(spl_rows, spl_path)
    spl_box = json.loads(spl_rows[0]["inputs"]["nbasplits"])
    check("splits: a basketball row of the odds run takes its game's newest count as nbasplits, with the moment, the page's time and how many were kept; a game not in the log and a hockey row take none",
          spl_n == 1 and spl_box == {"at": "2026-11-20T15:00:00Z", "upd": "10:00 AM ET", "n": 1, "pre": False, "ml": {"h": [411.0, 13, 5], "a": [-546.0, 87, 95]}, "sp": {"a": [-11.5, -108.0, 87, 66], "h": [11.5, -112.0, 13, 34]},
                                     "tot": {"o": [230.5, -112.0, 1, 23], "u": [230.5, -108.0, 99, 77]}}
          and spl_rows[0]["inputs"]["line"] == "230.5" and "nbasplits" not in spl_rows[1]["inputs"] and "nbasplits" not in spl_rows[2]["inputs"])
    spl_rows2 = [{"sport": "NHL", "gdate": "2026-11-19", "away": "Kings", "home": "Maple Leafs", "inputs": {}}, {"sport": "NBA", "gdate": "2026-11-19", "away": "Kings", "home": "Maple Leafs", "inputs": {}}]
    with open(os.path.join(spl_dir, "bad.json"), "w", encoding="utf-8") as f:
        f.write("[1, 2")
    with open(os.path.join(spl_dir, "list.json"), "w", encoding="utf-8") as f:
        f.write("[1, 2]")
    check("splits: the newest of a game's snapshots is the one a row takes, with the count of them; a log that is missing, does not read or is not a log gives no row anything",
          splits_onto_rows(spl_rows2, os.path.join(spl_dir2, SPLITS_LOG)) == 0 and all("nbasplits" not in r["inputs"] for r in spl_rows2)
          and splits_onto_rows([dict(spl_rows[0], inputs={})], os.path.join(spl_dir, "nope.json")) == 0 and splits_onto_rows([dict(spl_rows[0], inputs={})], os.path.join(spl_dir, "bad.json")) == 0
          and splits_onto_rows([dict(spl_rows[0], inputs={})], os.path.join(spl_dir, "list.json")) == 0)
    spl_dir3 = tempfile.mkdtemp()
    splits_log_update(splits_log_path(spl_dir3), "NBA", spl_d1["games"], "2026-11-19T19:30:00Z", "2:29 PM ET", "2026-11-19")
    splits_log_update(splits_log_path(spl_dir3), "NBA", spl_moved, "2026-11-19T21:00:00Z", "4:00 PM ET", "2026-11-19")
    spl_rows3 = [{"sport": "NBA", "gdate": "2026-11-19", "away": "Trail Blazers", "home": "Bucks", "inputs": {}}, {"sport": "NBA", "gdate": "2026-11-19", "away": "76ers", "home": "Clippers", "inputs": {}}]
    spl_n3 = splits_onto_rows(spl_rows3, splits_log_path(spl_dir3))
    spl_b3, spl_b4 = json.loads(spl_rows3[0]["inputs"]["nbasplits"]), json.loads(spl_rows3[1]["inputs"]["nbasplits"])
    check("splits: after two runs the row carries the second run's count and says two were kept; a game with the total alone carries the total alone; a count taken before the tip does not say otherwise",
          spl_n3 == 2 and spl_b3["n"] == 2 and spl_b3["upd"] == "4:00 PM ET" and spl_b3["tot"] == {"o": [229.5, -110.0, 2, 24], "u": [229.5, -110.0, 98, 76]} and "pre" not in spl_b3
          and sorted(spl_b4) == ["at", "n", "tot", "upd"] and spl_b4["n"] == 1 and spl_b4["upd"] == "2:29 PM ET")
    spl_dir4, spl_log4 = tempfile.mkdtemp(), []
    spl_nba = lambda sport, n: spl_p1 if sport == "NBA" else spl_p2 if sport == "NHL" else "<html></html>"
    spl_out4 = make_splits("2026-11-19", spl_dir4, spl_log4.append, ("NBA", "NHL"), page_of=spl_nba, sheet=True)
    with open(spl_out4, encoding="utf-8") as f:
        spl_sheet4 = json.load(f)
    check("splits: the command alone also writes the day's basketball counts as a file for the sheet's Load slate: a game a row, the count its only box, no hockey, and says how to load it",
          spl_out4 == os.path.join(spl_dir4, "splits-2026-11-19.json") and spl_sheet4["format"] == FORMAT and spl_sheet4["version"] == VERSION and spl_sheet4["date"] == "2026-11-19"
          and [(g["sport"], g["gdate"], g["away"], g["home"], sorted(g["inputs"])) for g in spl_sheet4["games"]] == [("NBA", "2026-11-19", "Trail Blazers", "Bucks", ["nbasplits"]), ("NBA", "2026-11-19", "76ers", "Clippers", ["nbasplits"])]
          and json.loads(spl_sheet4["games"][0]["inputs"]["nbasplits"])["sp"] == {"a": [-11.5, -108.0, 87, 66], "h": [11.5, -112.0, 13, 34]} and json.loads(spl_sheet4["games"][0]["inputs"]["nbasplits"])["upd"] == "2:29 PM ET"
          and spl_log4[-1].startswith("Wrote %s with the count on 2 basketball games. In The Super Model: Saving, Load slate, pick it." % spl_out4) and spl_log4[-1].endswith("it costs nothing."))
    spl_dir5, spl_log5 = tempfile.mkdtemp(), []
    spl_out5 = make_splits("2026-11-19", spl_dir5, spl_log5.append, ("NHL",), page_of=spl_nba, sheet=True)
    spl_out6 = make_splits("2026-11-19", spl_dir5, spl_log5.append, ("NBA",), page_of=spl_nba)
    spl_out7 = make_splits("2026-11-20", spl_dir5, spl_log5.append, ("NBA",), page_of=spl_nba, sheet=True)
    check("splits: no basketball count of the day, no file for the sheet (hockey alone, another day's date), and the odds run's own call writes none",
          spl_out5 == splits_log_path(spl_dir5) and spl_out6 == splits_log_path(spl_dir5) and spl_out7 == splits_log_path(spl_dir5) and not any(n.startswith("splits-2026") for n in os.listdir(spl_dir5))
          and spl_log5.count("No basketball game of 2026-11-19 has a count yet, so no file for the sheet was written.") == 1 and spl_log5[-1] == "No basketball game of 2026-11-20 has a count yet, so no file for the sheet was written."
          and splits_sheet(os.path.join(spl_dir5, "nope.json"), "2026-11-19", "x") is None)
    check("splits: the self-test never reads the site, and the three leagues are DraftKings' own numbers",
          SPLITS["on"] is False and make_splits("2026-11-19", spl_dir2, spl_log2.append, ("NBA",)) is None and SPLITS_LEAGUE == {"NBA": 42648, "NHL": 42133, "MLB": 84240} and "splits" in TODAY_MODES)

    print("the war machine")
    class _WarOld:          # stand-ins for the two files at other versions
        VERSION, NEEDS_SIM = 0, 3
    class _WarNew:
        VERSION, NEEDS_SIM = 1, 4
    check("war: the props run replays its games only on the nbawar.py it is written for, on an nbasim.py that file can stand on, and says which file to copy when it cannot",
          nbawar is not None and nba_war_note() is None and NBA_WAR_NEEDS == 1 and nbawar.VERSION == 1 and nbawar.NEEDS_SIM <= nbasim.VERSION and NBA_WAR_RUNS == 6000
          and nba_war_note(mod=None).startswith("NO nbawar.py: the war machine's file is not in this folder") and "the same-game pairs keep their four fixed factors" in nba_war_note(mod=None) and "the next props run picks it up" in nba_war_note(mod=None)
          and nba_war_note(mod=_WarOld).startswith("OLD nbawar.py: the nbawar.py in this folder is version 0 and this slate.py is written for version 1.")
          and nba_war_note(mod=_WarNew).startswith("OLD nbasim.py for the war machine: nbawar.py stands on nbasim.py engine 4 and the one in this folder is engine %d." % nbasim.VERSION)
          and nba_war_note(mod=_WarNew, sim=None).startswith("OLD nbasim.py for the war machine: nbawar.py stands on nbasim.py engine 4 and the one in this folder is engine 0.")
          and nba_war_note(mod=nbawar, sim=nbasim) is None)
    def wman(tag, i, st, mn, pts, reb, ast, tpm, fill=False):
        return {"id": "%s%d" % (tag, i), "n": "%s man %d" % (tag, i), "st": st, "min": mn, "pts": pts, "reb": reb, "ast": ast, "tpm": tpm, "fill": fill}
    def wclub(tag):
        return [wman(tag, 0, True, 35, 27.0, 6.0, 7.0, 3.0), wman(tag, 1, True, 33, 19.0, 5.0, 4.0, 2.2), wman(tag, 2, True, 31, 15.0, 8.5, 2.5, 1.2), wman(tag, 3, True, 30, 12.0, 4.5, 3.0, 1.8),
                wman(tag, 4, True, 27, 10.0, 9.0, 1.5, 0.3), wman(tag, 5, False, 24, 11.0, 3.5, 3.0, 1.5), wman(tag, 6, False, 20, 8.0, 3.0, 1.5, 1.0),
                wman(tag, 7, False, 17, 6.0, 3.0, 1.2, 0.7, True), wman(tag, 8, False, 13, 4.5, 2.5, 0.8, 0.5, True), wman(tag, 9, False, 10, 3.0, 2.0, 0.6, 0.3, True)]
    w_ws = nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), wclub("A"), wclub("H"), seed=11, lines=(112.0, 118.0))
    w_a, w_h = w_ws["men"]
    w_room = (240.0 - 3.0 - 200.0) / 40.0      # the three men with no line make room for the unnamed reserves' three minutes: 40 of theirs to 37
    w_filp = 13.5 * w_room + 0.40 * 3.0        # ... and with those reserves at a bench man's rate they have this many points to scale
    check("war: the book's game: the men with no projection of their own are scaled so each club adds to the book's points (112 and 118 where the men add to 115.7: x0.731 and x1.169), a posted man's line is left alone, and the scoring is anchored there",
          abs(w_ws["scale"][0] - (112.0 - 102.0) / w_filp) < 1e-9 and abs(w_ws["scale"][1] - (118.0 - 102.0) / w_filp) < 1e-9 and abs(sum(m["pts"] for m in w_a) - 112.0) < 1e-9 and abs(w_ws["tot"][1] - 118.0) < 1e-9
          and [m["pts"] for m in w_a[:7]] == [27.0, 19.0, 15.0, 12.0, 10.0, 11.0, 8.0] and abs(w_a[7]["pts"] - 6.0 * w_room * w_ws["scale"][0]) < 1e-9 and abs(w_a[7]["tpm"] - 0.7 * w_room * w_ws["scale"][0]) < 1e-9 and abs(w_a[7]["reb"] - 3.0 * w_room) < 1e-9
          and w_ws["lines"] == [112.0, 118.0] and nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), wclub("A"), wclub("H"), seed=11, anchor_n=300)["scale"] == [1.0, 1.0]
          and nbawar.WAR["fill_k"] == (0.5, 1.6) and nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), wclub("A"), wclub("H"), seed=11, anchor_n=300, lines=(150.0, 60.0))["scale"] == [1.6, 0.5])
    check("war: who a coach rides and who gives: a starter is ridden (1) and gives a fifth of a share; a posted bench man is ridden from fewer minutes than an unposted one and gives a sixth of what that man would; the club's unnamed reserves hold the rest of its three shares of give, and are not there when the men given carry them",
          all(m["core"] == 1.0 and m["slack"] == nbawar.WAR["min_give"] == 0.2 for m in w_a[:5]) and abs(w_a[5]["core"] - 0.5) < 1e-9 and abs(w_a[6]["core"] - 0.5 * (20 - 18) / 6.0) < 1e-9 and w_a[7]["core"] == 0.0
          and w_a[5]["slack"] == w_a[6]["slack"] == nbawar.WAR["slack_floor"] == 0.05 and abs(w_a[7]["slack"] - (1.0 - 9.0 / 16.0)) < 1e-9 and abs(w_a[9]["slack"] - (1.0 - 2.0 / 16.0)) < 1e-9
          and len(w_a) == 11 and w_a[10].get("rest") is True and w_a[10]["n"] == nbawar.REST and w_a[10]["id"] is None and abs(w_a[10]["slack"] - (3.0 - (0.05 + 0.05 + 0.4375 + 0.6875 + 0.875))) < 1e-9
          and w_a[10]["min"] == nbawar.WAR["rest_min"] == 3.0 and abs(w_a[7]["min"] - 17.0 * w_room) < 1e-9 and abs(sum(m["min"] for m in w_a) - 240.0) < 1e-9 and w_a[6]["min"] == 20.0
          and len(nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), wclub("A") + [wman("A", 10, False, 6, 2.0, 1.0, 0.4, 0.2, True), wman("A", 11, False, 6, 2.0, 1.0, 0.4, 0.2, True)], wclub("H"), seed=11, anchor_n=300)["men"][0]) == 12
          and abs(w_a[0]["msd"] - 4.3 * 0.80) < 1e-9 and abs(w_a[5]["msd"] - 5.5 * 0.97) < 1e-9 and abs(w_a[7]["msd"] - 5.8) < 1e-9 and (nbawar.WAR["own_sd"], nbawar.WAR["own_sd_bench"], nbawar.WAR["own_slack"], nbawar.WAR["own_core"]) == (0.80, 0.97, 0.15, 4.0))
    nbawar.war_tune(w_ws, seed=12)
    w_run = nbawar.war_run(w_ws, n=3000, seed=13)
    w_cols = dict((c["id"], c) for side in w_run["men"] for c in side if c["id"] is not None)
    def w_mean(v):
        return sum(v) / float(len(v))
    def w_corr(a, b):
        ma, mb = w_mean(a), w_mean(b)
        va, vb = sum((x - ma) ** 2 for x in a), sum((x - mb) ** 2 for x in b)
        return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb) if va > 0 and vb > 0 else 0.0
    w_off = max(abs(w_mean(w_cols["%s%d" % (t, i)][k]) - m[k]) / max(0.35, 0.05 * m[k]) for t, side in (("A", w_a), ("H", w_h)) for i, m in enumerate(side[:10]) for k in ("pts", "reb", "ast", "tpm"))
    check("war: a replay is one whole box score: a club's points are its men's points added, in every replay; its minutes add to 240 and five more a man an overtime; a man's points hold his threes; every man's replays average his projection (three tuning passes) and his minutes his read",
          all(fa == sum(c["pts"][r] for c in w_run["men"][0]) and fh == sum(c["pts"][r] for c in w_run["men"][1]) for r, (fa, fh) in enumerate(zip(w_run["fa"], w_run["fh"])))
          and all(abs((sum(c["min"][r] for c in side) - 240.0) / 25.0 - round((sum(c["min"][r] for c in side) - 240.0) / 25.0)) < 1e-6 and sum(c["min"][r] for c in side) > 239.99 for side in w_run["men"] for r in range(0, 3000, 7))
          and all(3 * t <= p_ for c in w_cols.values() for t, p_ in zip(c["tpm"], c["pts"])) and w_off < 1.0
          and max(abs(w_mean(w_cols["A%d" % i]["min"]) - m["min"]) for i, m in enumerate(w_a[:10])) < 0.6 and abs(w_mean(w_run["fa"]) - 112.0) < 1.5 and abs(w_mean(w_run["fh"]) - 118.0) < 1.5 and 0.005 < w_run["ot"] < 0.09 and w_run["n"] == 3000)
    class _Steady(object):       # a steady hand in place of the dice: every bell at `g` spreads from its middle, no short night, every share of the give its full size
        def __init__(self, g):
            self.g = g
        def gauss(self, mu, sd):
            return mu + self.g * sd
        def random(self):
            return 0.99
        def gammavariate(self, a, b):
            return 1.0
        def uniform(self, a, b):
            return a
    w_ws0 = nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), wclub("A"), wclub("H"), seed=11, anchor_n=300)
    w_s0 = w_ws0["men"][0]
    w_sc, w_ss = sum(m["core"] for m in w_s0), sum(m["slack"] for m in w_s0)
    (w_m0, _o0), (w_m2, _o2), (_m1, w_o1) = nbawar._appetite(w_s0, _Steady(0.0), 0.0), nbawar._appetite(w_s0, _Steady(0.0), 2.0), nbawar._appetite(w_s0, _Steady(1.0), 5.0)
    w_t0 = [m["min"] for m in w_s0]
    (w_q13, w_q4), (w_q13c, w_q4c) = nbawar._split(w_t0, w_s0, 1.0), nbawar._split(w_t0, w_s0, 0.2)
    w_pre = [b_ * (1.0 - m["core"] * 0.8) for b_, m in zip(w_q4, w_s0)]
    check("war: the minutes' own arithmetic, a steady hand in place of the dice: a game played tight lifts each man by how much his coach rides him and the club makes its 240 off the men who give, each by his share; a man's rates share his OWN luck alone; a fourth begun far apart cuts the men ridden and hands their minutes to the men who give, the first three quarters untouched",
          abs(sum(w_m0) - 240.0) < 1e-9 and abs(sum(w_m2) - 240.0) < 1e-9 and max(abs((y_ - x_) - (2.0 * m["core"] - 2.0 * w_sc * m["slack"] / w_ss)) for x_, y_, m in zip(w_m0, w_m2, w_s0)) < 1e-9
          and w_m2[0] > w_m0[0] and w_m2[9] < w_m0[9] and max(abs(o_ - math.log((m["mid"] + m["msd"]) / m["min"])) for o_, m in zip(w_o1[:7], w_s0[:7])) < 1e-12
          and abs(sum(w_q4) - 60.0) < 1e-9 and abs(sum(w_q4c) - 60.0) < 1e-9 and abs(sum(w_q13) - 180.0) < 1e-9 and w_q13 == w_q13c
          and max(abs(c_ - (p_ + (60.0 - sum(w_pre)) * m["slack"] / w_ss)) for c_, p_, m in zip(w_q4c, w_pre, w_s0)) < 1e-9 and w_q4c[0] < 0.45 * w_q4[0] and w_q4c[9] > 2.0 * w_q4[9]
          and nbawar._fill([10.0, 10.0, 4.0], 30.0, 12.0) == [12.0, 12.0, 6.0] and nbawar._fill([5.0, 5.0], 10.0, 12.0) == [5.0, 5.0] and nbawar.WAR["garbage"] == ((21, 0.20), (16, 0.66), (11, 0.95)))
    w_star = wclub("A")
    w_star[0] = wman("A", 0, True, 37, 34.0, 8.0, 12.0, 4.0)
    w_ws3 = nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), w_star, wclub("H"), seed=21)
    nbawar.war_tune(w_ws3, seed=22)
    w_tot3, _fg3 = nbawar._pilot(w_ws3, 2500, nbawar.random.Random(23))
    check("war: the tuning run takes three passes: a man who scores a third of his club's points and passes for half its baskets is on his projected assists after them (one pass leaves him three quarters of an assist short of twelve)",
          abs(w_tot3[0][0][2] / 2500.0 - 12.0) < 0.4 and abs(w_tot3[0][0][0] / 2500.0 - 34.0) < 1.4 and w_ws3["tuned"] == 1500)
    w_again, w_other = nbawar.war_run(w_ws, n=40, seed=13), nbawar.war_run(w_ws, n=40, seed=14)
    check("war: the same seed gives the same replays, another seed others",
          w_again["fa"] == w_run["fa"][:40] and w_again["men"][1][0]["reb"] == w_run["men"][1][0]["reb"][:40] and w_other["fa"] != w_again["fa"])
    w_st = ["A%d" % i for i in range(5)]
    w_pp = w_mean([w_corr(w_cols[a]["pts"], w_cols[b]["pts"]) for a in w_st for b in w_st if a < b])
    w_ap = w_mean([w_corr(w_cols[a]["ast"], w_cols[b]["pts"]) for a in w_st for b in w_st if a != b])
    w_mm = w_mean([w_corr(w_cols[a]["min"], w_cols[b]["min"]) for a in w_st for b in w_st if a < b])
    w_md = w_mean([w_corr(w_cols[a]["min"], w_cols[b]["min"]) for a in w_st for b in ("A8", "A9")])
    w_mo = w_mean([w_corr(w_cols[a]["min"], w_cols["H%d" % j]["min"]) for a in w_st for j in range(5)])
    w_m5, w_m7 = (w_mean([w_corr(w_cols[a]["min"], w_cols[b]["min"]) for a in w_st]) for b in ("A5", "A7"))
    w_pra = [x + y + z for x, y, z in zip(w_cols["A0"]["pts"], w_cols["A0"]["reb"], w_cols["A0"]["ast"])]
    check("war: what ties the lines: one man's points go with his rebounds a little, with his threes a lot and with his three together nearly whole; two starters of a club share one ball (their points against each other) and a passer's assists are his mates' makes; the starters' minutes rise and fall together, the other club's with them, and against the end of their own bench; a posted sixth man's go with the starters'",
          0.05 < w_corr(w_cols["A0"]["pts"], w_cols["A0"]["reb"]) < 0.45 and w_corr(w_cols["A0"]["pts"], w_cols["A0"]["tpm"]) > 0.45 and w_corr(w_cols["A0"]["pts"], w_pra) > 0.85
          and -0.15 < w_pp < -0.015 and 0.015 < w_ap < 0.15 and 0.1 < w_mm < 0.45 and w_md < -0.08 and 0.1 < w_mo < 0.3 and nbawar.WAR["min_game"] == 2.0 and nbawar.WAR["min_club"] == 3.6
          and w_m5 > -0.03 and w_m5 - w_m7 > 0.2)      # the posted sixth man rides with the starters; the unposted man read sixteen minutes gives to them
    w_want = [{"pid": "A0", "mk": "pts", "line": 26.5, "proj": 27.0}, {"pid": "A0", "mk": "pra", "line": 39.5, "proj": 40.0}, {"pid": "A1", "mk": "reb", "line": 5.0, "proj": 5.0}, {"pid": "ZZ", "mk": "pts", "line": 1.5, "proj": 2.0},
              {"pid": "A2", "mk": "stl", "line": 1.5, "proj": 1.0}, {"pid": "H0", "mk": "tpm", "line": 2.5, "proj": None}, {"pid": "H0", "mk": "pts", "line": 26.5, "proj": 29.0}]
    w_card = nbawar.war_card(w_ws, w_run, w_want)
    w_rows, w_g = w_card["rows"], w_card["game"]
    w_t = nbawar.unpack_ties(w_g["ties"])
    w_h0 = w_cols["H0"]["pts"]
    check("war: a prop read off the replays: the plain share is a count (pushes out on a whole line), the chance is that share with the replays' mean set on his projection (a projection above their mean lifts it), his odds shape runs down in eight rungs at most; a man the run did not play and a market it does not carry get nothing",
          w_rows[3] is None and w_rows[4] is None and all(w_rows[i] for i in (0, 1, 2, 5, 6))
          and abs(w_rows[0]["raw"] - sum(1 for x in w_cols["A0"]["pts"] if x > 26.5) / 3000.0) < 6e-5 and abs(w_rows[1]["raw"] - sum(1 for x in w_pra if x > 39.5) / 3000.0) < 6e-5
          and abs(w_rows[2]["raw"] - sum(1 for x in w_cols["A1"]["reb"] if x > 5) / float(sum(1 for x in w_cols["A1"]["reb"] if x != 5))) < 6e-5 and w_rows[5]["p"] == w_rows[5]["raw"]
          and abs(w_rows[6]["mean"] - w_mean(w_h0)) < 0.006 and (w_rows[6]["p"] > w_rows[6]["raw"]) == (29.0 > w_mean(w_h0)) and abs(w_rows[6]["p"] - w_rows[6]["raw"]) > 0.01
          and all(1 <= len(r["lad"]) <= 8 and all(a[0] < b[0] and a[1] >= b[1] for a, b in zip(r["lad"], r["lad"][1:])) and all(0.02 <= a[1] <= 0.98 for a in r["lad"]) for r in w_rows if r)
          and [a[0] % 5 for a in w_rows[0]["lad"]] == [0] * len(w_rows[0]["lad"]) and abs(w_rows[0]["sd"] - math.sqrt(sum((x - w_mean(w_cols["A0"]["pts"])) ** 2 for x in w_cols["A0"]["pts"]) / 3000.0)) < 0.006
          and nbawar.over_share({0: 50, 1: 30, 2: 20}, 100, 0.5) == 0.5 and nbawar.over_share({0: 50, 1: 30, 2: 20}, 100, 1.5) == 0.2 and abs(nbawar.over_share({0: 50, 1: 30, 2: 20}, 100, 1.0) - 0.2 / 0.7) < 1e-12
          and abs(nbawar.over_share({0: 50, 1: 30, 2: 20}, 100, 0.5, 0.1) - 0.47) < 1e-12 and abs(nbawar.over_share({0: 50, 1: 30, 2: 20}, 100, 0.5, -0.1) - 0.55) < 1e-12 and nbawar.over_share({3: 10}, 10, 3.0) == 0.5)
    check("war: the game's table: the men with a prop in the order met, four spreads a man, and every two of their columns' ties packed two characters each; a tie read back off it is the plain correlation of the two lines' values (a combination its parts added), 1 for a line with itself and nothing for a man not on it",
          w_g["men"] == ["A0", "A1", "H0"] and w_g["v"] == 1 and w_g["n"] == 3000 and len(w_g["sd"]) == 3 and all(len(x) == 4 for x in w_g["sd"]) and len(w_g["ties"]) == 2 * (12 * 11 // 2) and len(w_t) == 66
          and abs(nbawar.tie(w_g, "A0", "pts", "A0", "pra", w_t) - w_corr(w_cols["A0"]["pts"], w_pra)) < 0.003 and abs(nbawar.tie(w_g, "A0", "pts", "A1", "reb") - w_corr(w_cols["A0"]["pts"], w_cols["A1"]["reb"])) < 0.003
          and abs(nbawar.tie(w_g, "H0", "tpm", "A0", "pra", w_t) - w_corr(w_cols["H0"]["tpm"], w_pra)) < 0.003 and abs(nbawar.tie(w_g, "A0", "pra", "A0", "pra", w_t) - 1.0) < 1e-9 and nbawar.tie(w_g, "A0", "pts", "ZZ", "pts") is None
          and nbawar.tie(w_g, "A0", "pts", "A0", "pra", w_t) > 0.85 and abs(w_g["tot"][0] - w_mean(w_run["fa"])) < 0.051 and w_g["lines"] == [112.0, 118.0] and w_g["ot"] == round(w_run["ot"], 4) and w_g["gone"] == round(w_run["garbage"], 4)
          and max(abs(a - b) for a, b in zip(nbawar.unpack_ties(nbawar.pack_ties([-1.0, -0.5, -0.0123, 0.0, 0.3333, 0.97, 1.0])), [-1.0, -0.5, -0.0123, 0.0, 0.3333, 0.97, 1.0])) < 0.0003 and nbawar.pack_ties([-1.0, 1.0]) == "AA__")
    check("war: two legs both landing: with no tie the product, with a full one the lesser leg, with a full one against them what is left over; an over and an under read the tie turned over; even legs tied at r land together 1/4 + asin(r)/2pi",
          abs(nbawar.both(0.55, 0.60, 0.0) - 0.33) < 1e-6 and abs(nbawar.both(0.55, 0.60, 0.9995) - 0.55) < 0.002 and abs(nbawar.both(0.55, 0.60, -0.9995) - 0.15) < 0.002 and abs(nbawar.both(0.3, 0.4, -0.9995)) < 0.002
          and abs(nbawar.both(0.55, 0.60, 0.4, same=False) - nbawar.both(0.55, 0.60, -0.4)) < 1e-12 and abs(nbawar.both(0.55, 0.60, 0.4) - nbawar.both(0.60, 0.55, 0.4)) < 1e-9
          and abs(nbawar.both(0.5, 0.5, 0.5) - (0.25 + math.asin(0.5) / (2.0 * math.pi))) < 1e-7 and nbawar.both(0.55, 0.60, 0.3) > 0.33 > nbawar.both(0.55, 0.60, -0.3)
          and abs(nbawar.both(0.55, 0.60, 0.3) + nbawar.both(0.55, 0.40, 0.3, same=False) - 0.55) < 1e-7 and abs(nbawar._inv_phi(0.975) - 1.959964) < 1e-5 and abs(nbawar._inv_phi(0.5)) < 1e-9
          and abs(nbawar._inv_phi(0.99) - 2.326348) < 1e-5 and abs(nbawar._inv_phi(0.01) + 2.326348) < 1e-5 and abs(nbawar.both(0.99, 0.6, 0.0) - 0.594) < 1e-6 and abs(nbawar.both(0.01, 0.6, 0.0) - 0.006) < 1e-6)
    # the rotation the props run hands it: a toy club of eleven on eight games
    def wlog(pid, name, mn, st, pts, reb, ast, tpm, upto=8, team="AAA"):
        return (pid, {"n": name, "team": team, "pos": "G", "g": [{"d": "2026-11-%02d" % (2 * i + 1), "tm": team, "opp": "ZZZ", "home": bool(i % 2), "min": float(mn), "st": 1 if st else 0, "pts": pts, "reb": reb, "ast": ast, "tpm": tpm, "full": True} for i in range(upto)]})
    wl = dict([wlog("1", "Star One", 36, True, 28, 7, 8, 3), wlog("2", "Star Two", 34, True, 20, 5, 4, 2), wlog("3", "Big Three", 30, True, 14, 10, 2, 0), wlog("4", "Wing Four", 30, True, 12, 4, 3, 2), wlog("5", "Guard Five", 28, True, 10, 3, 5, 1),
               wlog("6", "Sixth Man", 24, False, 11, 3, 3, 2), wlog("7", "Seventh", 20, False, 8, 4, 1, 1), wlog("8", "Eighth", 16, False, 6, 2, 2, 1), wlog("9", "Ninth Out", 14, False, 5, 2, 1, 0),
               wlog("10", "Tenth Maybe", 10, False, 3, 2, 1, 0), wlog("11", "Gone Since", 12, False, 4, 2, 1, 0, upto=4), wlog("12", "Other Club", 30, True, 15, 5, 5, 1, team="BBB")])
    def witem(pid, name, mk, line, proj, mins, starter=True, team="AAA"):
        return {"pid": pid, "name": name, "team": team, "opp": "BBB", "home": False, "mk": mk, "line": line, "proj": proj, "mins": mins, "starter": starter, "p": 0.5, "pm": 0.5, "sd": 5.0}
    w_items = [witem("1", "Star One", "pts", 27.5, 28.4, 35.5), witem("1", "Star One", "reb", 6.5, 7.1, 35.5), witem("1", "Star One", "ast", 7.5, 7.9, 35.5), witem("1", "Star One", "tpm", 2.5, 3.1, 35.5),
               witem("2", "Star Two", "pts", 19.5, 20.5, 33.0), witem("2", "Star Two", "pr", 24.5, 25.9, 33.0), witem("6", "Sixth Man", "pra", 16.5, 18.0, 25.0, starter=None),
               {"pid": "3", "name": "Big Three", "team": "AAA", "mk": "reb", "line": 9.5, "proj": None, "mins": None, "p": None}, witem("12", "Other Club", "pts", 14.5, 15.2, 31.0, team="BBB")]
    w_inj = {"AAA": [{"id": "9", "n": "Ninth Out", "st": "Out"}, {"id": "10", "n": "Tenth Maybe", "st": "Questionable"}]}
    w_dates = props_club_dates(wl)
    w_men = props_war_men("AAA", w_items, w_inj, wl, {}, None, w_dates, None, None)
    w_by = dict((m["id"], m) for m in w_men)
    w_r6 = dict((k, props_rate(wl["6"]["g"], None, k)["rate"] * 25.0) for k in ("pts", "reb", "ast", "tpm"))
    w_f6 = 18.0 / (w_r6["pts"] + w_r6["reb"] + w_r6["ast"])
    w_fill = [m for m in w_men if m.get("fill")]
    w_k = (240.0 - (35.5 + 33.0 + 25.0)) / (30.0 + 30.0 + 28.0 + 20.0 + 16.0 + 10.0 * PROPS_MAYBE_PLAYS)
    check("war: a club's men for the replays: every man with a projected prop at the props engine's own minutes and means; a part with no line of its own off a combination that holds it, else off his own rate and made to add to a combination he does have; a prop with no projection posts nobody",
          [m["id"] for m in w_men[:3]] == ["1", "2", "6"] and not any(m.get("fill") for m in w_men[:3]) and (w_by["1"]["min"], w_by["1"]["pts"], w_by["1"]["reb"], w_by["1"]["ast"], w_by["1"]["tpm"], w_by["1"]["st"]) == (35.5, 28.4, 7.1, 7.9, 3.1, True)
          and abs(w_by["2"]["reb"] - (25.9 - 20.5)) < 1e-9 and abs(w_by["2"]["ast"] - props_rate(wl["2"]["g"], None, "ast")["rate"] * 33.0) < 1e-9 and abs(w_by["2"]["tpm"] - props_rate(wl["2"]["g"], None, "tpm")["rate"] * 33.0) < 1e-9
          and abs(w_by["6"]["pts"] + w_by["6"]["reb"] + w_by["6"]["ast"] - 18.0) < 1e-9 and abs(w_by["6"]["pts"] - w_r6["pts"] * w_f6) < 1e-9 and abs(w_by["6"]["tpm"] - w_r6["tpm"]) < 1e-9 and w_by["6"]["st"] is False and w_by["6"]["min"] == 25.0
          and w_by["3"].get("fill") is True)
    check("war: ... and the rest of its rotation, marked: the men with no line posted, not the man listed Out, not a man of another club, not a man gone from its last games; a man listed short of Out at the share of nights he plays; their minutes scaled so the club adds to its 240 and their lines their own rates at those minutes",
          sorted(m["id"] for m in w_fill) == ["10", "3", "4", "5", "7", "8"] and "9" not in w_by and "11" not in w_by and "12" not in w_by and all(m.get("fill") is True for m in w_fill)
          and abs(sum(m["min"] for m in w_men) - 240.0) < 1e-9 and PROPS_WAR_FILL_K[0] < w_k < PROPS_WAR_FILL_K[1] and abs(w_by["3"]["min"] - 30.0 * w_k) < 1e-9 and abs(w_by["10"]["min"] - 10.0 * PROPS_MAYBE_PLAYS * w_k) < 1e-9
          and abs(w_by["3"]["reb"] - 10.0 / 30.0 * 30.0 * w_k) < 1e-9 and abs(w_by["7"]["pts"] - 8.0 / 20.0 * 20.0 * w_k) < 1e-9 and w_by["3"]["st"] is True and w_by["7"]["st"] is False and sum(1 for m in w_men if m["st"]) == 5
          and len(props_war_men("AAA", w_items, w_inj, wl, {}, {"1": "Star One", "2": "Star Two", "6": "Sixth Man", "3": "Big Three"}, w_dates, None, None)) == 4
          and [m["id"] for m in props_war_men("BBB", w_items, w_inj, wl, {}, None, w_dates, None, None)] == ["12"] and props_war_men("CCC", w_items, w_inj, wl, {}, None, w_dates, None, None) == []
          and (PROPS_WAR_FILL, PROPS_WAR_FILL_K, PROPS_WAR_MIN_MEN, PROPS_WAR_MIN_MINUTES) == (9, (0.3, 1.6), 5, 150.0))
    wl0 = dict((pid, dict(e, g=[dict(g_, st=0) for g_ in e["g"]])) for pid, e in wl.items())
    w_men0 = props_war_men("AAA", [dict(x, starter=None) for x in w_items], w_inj, wl0, {}, None, w_dates, None, None)
    check("war: a club with no five to speak of (nobody read as a starter) takes the five read to play the most",
          sorted(m["id"] for m in w_men0 if m["st"]) == ["1", "2", "3", "4", "5"] and sum(1 for m in w_men0 if m["st"]) == 5 and len(w_men0) == len(w_men))
    # one game through it, as the run calls it: the home club the same eleven under other names
    wl2 = dict(wl)
    for pid, e in list(wl.items()):
        if e["team"] == "AAA":
            wl2["h" + pid] = {"n": "Home " + e["n"], "team": "HHH", "pos": "G", "g": [dict(g_, tm="HHH") for g_ in e["g"]]}
    def wrow(spread=-4.5, total=226.5):
        its = [dict(x) for x in w_items if x["team"] == "AAA"] + [dict(x, pid="h" + x["pid"], name="Home " + x["name"], team="HHH", opp="AAA", home=True) for x in w_items if x["team"] == "AAA"]
        return {"aab": "AAA", "hab": "HHH", "away": "Aways", "home": "Homes", "spread": spread, "total": total, "props": its}
    w_row, w_lines = wrow(), []
    w_secs = props_war_game(w_row, "2026-11-20", None, w_inj, wl2, {}, None, props_club_dates(wl2), None, None, w_lines.append, runs=400)
    w_wg = w_row.get("war") or {}
    w_live = [x for x in w_row["props"] if x.get("p") is not None]
    check("war: one game as the run plays it: every projected prop gets the replays' chance, plain share, mean and spread and his odds shape, a prop with no projection nothing; the game's block carries the table, the book's points for each club (the home side's number and the total), the men posted and filled in, and the seconds; a line in the run's window says so",
          w_secs == w_wg.get("secs") and w_wg.get("ties") and w_wg["n"] == 400 and w_wg["rows"] == len(w_live) == 14 and all(set(x["war"]) == {"p", "raw", "mean", "sd"} and x.get("wlad") for x in w_live)
          and not any(x.get("war") or x.get("wlad") for x in w_row["props"] if x.get("p") is None) and w_wg["lines"] == [111.0, 115.5] and abs(w_wg["tot"][0] - 111.0) < 4.0 and abs(w_wg["tot"][1] - 115.5) < 4.0
          and w_wg["posted"] == [3, 3] and w_wg["fill"] == [6, 7] and w_wg["rest"] == [True, True] and w_wg["plain"] is True and w_wg["men"] == ["1", "2", "6", "h1", "h2", "h6"] and len(w_wg["ties"]) == 2 * (24 * 23 // 2)
          and len(w_lines) == 1 and w_lines[0].startswith("  the war machine: 400 replays in ") and "14 props read; Aways " in w_lines[0] and "(the book's 111.0 and 115.5); 3 and 3 men with a line, 6 and 7 without (league-average clubs: no profile)" in w_lines[0]
          and all(abs(x["war"]["mean"] - x["proj"]) < 0.3 * x["war"]["sd"] for x in w_live)
          and all((x["war"]["p"] - x["war"]["raw"]) * (x["proj"] - x["war"]["mean"]) >= 0 for x in w_live) and any(abs(x["war"]["p"] - x["war"]["raw"]) > 0.004 for x in w_live))
    w_row2, w_row3, w_row6 = wrow(), wrow(None, None), wrow()
    props_war_game(w_row2, "2026-11-20", None, w_inj, wl2, {}, None, props_club_dates(wl2), None, None, lambda l: None, runs=400)
    props_war_game(w_row6, "2026-11-21", None, w_inj, wl2, {}, None, props_club_dates(wl2), None, None, lambda l: None, runs=400)
    props_war_game(w_row3, "2026-11-21", None, w_inj, wl2, {}, None, props_club_dates(wl2), None, None, w_lines.append, runs=400)
    check("war: the replays are seeded by the date and the two clubs: the same game twice gives the same file, another date another draw; with no spread and total on the row the men's own sums are the game",
          [(x["war"], x["wlad"]) for x in w_row2["props"] if x.get("war")] == [(x["war"], x["wlad"]) for x in w_row["props"] if x.get("war")] and w_row2["war"]["ties"] == w_wg["ties"]
          and w_row6["war"]["ties"] != w_wg["ties"] and w_row6["war"]["lines"] == w_wg["lines"] and [x["war"]["raw"] for x in w_row6["props"] if x.get("war")] != [x["war"]["raw"] for x in w_row["props"] if x.get("war")]
          and w_row3["war"]["lines"] is None and w_row3["war"]["scale"] == [1.0, 1.0] and w_row3["war"]["ties"] != w_wg["ties"] and "(no spread and total: the men's own sums)" in w_lines[1])
    w_row4, w_row5, w_lines4 = wrow(), {"aab": "AAA", "hab": "CCC", "away": "Aways", "home": "Nobodies", "spread": -4.5, "total": 226.5, "props": [dict(x) for x in w_items if x["team"] == "AAA"]}, []
    w_keep = nbawar.war_setup
    try:
        nbawar.war_setup = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("a fault in the replays"))
        w_before = json.dumps(w_row4["props"], sort_keys=True)
        w_secs4 = props_war_game(w_row4, "2026-11-20", None, w_inj, wl2, {}, None, props_club_dates(wl2), None, None, w_lines4.append, runs=400)
    finally:
        nbawar.war_setup = w_keep
    w_secs5 = props_war_game(w_row5, "2026-11-20", None, w_inj, wl2, {}, None, props_club_dates(wl2), None, None, w_lines4.append, runs=400)
    check("war: a reading beside the props never costs the run: a fault inside the replays is said in the window and on the game, its props left exactly as they were; a club with no rotation in hand is not played",
          w_secs4 == 0.0 and w_row4["war"] == {"off": "the replays failed (a fault in the replays)"} and json.dumps(w_row4["props"], sort_keys=True) == w_before
          and w_lines4[0] == "  the war machine: failed on this game (a fault in the replays); its props stand as they are, without the replays"
          and w_secs5 == 0.0 and w_row5["war"] == {"off": "no rotation in hand for CCC"} and w_lines4[1] == "  the war machine: not played, no rotation in hand for CCC" and not any(x.get("war") for x in w_row5["props"]))

    print()
    if fails:
        print("%d check%s failed: %s" % (len(fails), "" if len(fails) == 1 else "s", ", ".join(fails)))
        return 1
    print("all checks passed")
    return 0


def canned_schedule():
    return {"dates": [{"date": "2026-09-28", "games": [{
        "gamePk": 777001, "gameDate": "2026-09-28T23:40:00Z", "season": "2026", "officialDate": "2026-09-28",
        "status": {"codedGameState": "S", "detailedState": "Scheduled"},
        "venue": {"id": 2680, "name": "Petco Park"},
        "teams": {"away": {"team": {"id": 109, "name": "Arizona Diamondbacks"}, "probablePitcher": {"id": 501, "fullName": "Away Ace"}},
                  "home": {"team": {"id": 135, "name": "San Diego Padres"}, "probablePitcher": {"id": 601, "fullName": "Home Ace"}}},
    }]}]}


def canned_final():
    return {"gamePk": 777000, "gameDate": "2026-09-27T23:40:00Z", "officialDate": "2026-09-27",
            "status": {"codedGameState": "F", "detailedState": "Final"},
            "teams": {"away": {"team": {"id": 109}, "score": 4}, "home": {"team": {"id": 135}, "score": 9}},
            "linescore": {"innings": [{"away": {"runs": 0}, "home": {"runs": 1}}, {"away": {"runs": 0}, "home": {"runs": 0}},
                                      {"away": {"runs": 0}, "home": {"runs": 2}}, {"away": {"runs": 0}, "home": {"runs": 0}},
                                      {"away": {"runs": 0}, "home": {"runs": 0}}, {"away": {"runs": 4}, "home": {"runs": 6}}]}}


def _canned_people(base):
    """A rotation arm plus seven relievers with distinct usage, so the top-five
    pen (by appearances) is a different number from the whole-roster pen."""
    def arm(k, gp, gs, ip, er):
        return {"id": base + k, "stats": [{"group": {"displayName": "pitching"}, "splits": [{"stat": {"gamesPlayed": gp, "gamesStarted": gs, "inningsPitched": ip, "earnedRuns": er}}]}]}
    return {"people": [
        arm(1, 30, 30, "180.0", 60),   # a starter: never in the pen
        arm(2, 60, 0, "60.0", 20),     # 3.00, most used
        arm(3, 40, 0, "30.0", 20),     # 6.00
        arm(4, 55, 0, "50.0", 10),
        arm(5, 50, 0, "45.0", 15),
        arm(6, 45, 0, "40.0", 30),
        arm(7, 20, 0, "25.0", 5),      # rarely used: out of the top five
        arm(8, 10, 0, "10.0", 8),      # rarely used: out of the top five
    ]}


def _canned_gamelog(pid):
    def game(date, gs, ip, er):
        return {"date": date, "stat": {"gamesStarted": gs, "inningsPitched": ip, "earnedRuns": er}}
    if pid == 501:
        splits = [game("2026-08-01", 1, "3.0", 5),    # sixth-last start: dropped
                  game("2026-08-07", 1, "6.0", 1), game("2026-08-13", 1, "5.0", 2), game("2026-08-19", 1, "7.0", 0),
                  game("2026-08-22", 0, "1.0", 3),    # relief appearance: skipped
                  game("2026-08-25", 1, "5.0", 4), game("2026-08-31", 1, "6.0", 2)]
    else:
        splits = [game("2026-09-05", 1, "4.0", 3), game("2026-09-12", 1, "5.0", 3), game("2026-09-19", 1, "4.1", 4)]
    return {"stats": [{"group": {"displayName": "pitching"}, "splits": splits}]}


def _canned():
    def pitcher(era, ip):
        return {"stats": [{"splits": [{"stat": {"era": era, "inningsPitched": ip}}]}]}

    def hitting(runs, gp):
        return {"stats": [{"splits": [{"stat": {"runs": runs, "gamesPlayed": gp}}]}]}

    people = _canned_people

    def roster(base):
        return {"roster": [{"person": {"id": base + k}, "position": {"abbreviation": "P"}} for k in range(1, 9)]}

    def recent(tid):
        gs = []
        for k in range(12):
            gs.append({"gamePk": 700000 + tid * 100 + k, "gameDate": "2026-09-%02dT23:00:00Z" % (10 + k),
                       "status": {"codedGameState": "F", "detailedState": "Final"},
                       "teams": {"away": {"team": {"id": tid}, "score": 4}, "home": {"team": {"id": 999}, "score": 5}}})
        return {"dates": [{"games": gs}]}

    h2h = {"dates": [{"games": [
        {"status": {"codedGameState": "F"}, "teams": {"away": {"score": 3}, "home": {"score": 5}}},
        {"status": {"codedGameState": "F"}, "teams": {"away": {"score": 6}, "home": {"score": 4}}},
        {"status": {"codedGameState": "S"}, "teams": {"away": {}, "home": {}}},
    ]}]}
    # Petco's CF bearing is 0 in parks.json; a wind FROM 180 (south) blows out.
    hours = ["2026-09-28T%02d:00" % h for h in range(24)] + ["2026-09-29T%02d:00" % h for h in range(24)]
    meteo = {"hourly": {"time": hours, "temperature_2m": [72.0] * 48, "wind_speed_10m": [9.0] * 48, "wind_direction_10m": [180.0] * 48}}
    box_today = {"teams": {
        "away": {"battingOrder": [501, 502, 503], "players": {"ID501": {"person": {"id": 501, "fullName": "Away Ace"}},
                                                             "ID502": {"person": {"id": 502, "fullName": "Leadoff Man"}},
                                                             "ID503": {"person": {"id": 503, "fullName": "Cleanup Man"}}}},
        "home": {"battingOrder": [], "players": {}}}}
    box_last = {"teams": {
        "away": {"battingOrder": [502, 503, 504], "players": {"ID502": {"person": {"id": 502, "fullName": "Leadoff Man"}},
                                                             "ID503": {"person": {"id": 503, "fullName": "Cleanup Man"}},
                                                             "ID504": {"person": {"id": 504, "fullName": "Benched Guy"}}}},
        "home": {"battingOrder": [], "players": {}}}}
    return [
        ("/people/501/stats?stats=gameLog", _canned_gamelog(501)),
        ("/people/601/stats?stats=gameLog", _canned_gamelog(601)),
        ("/people/501/stats", pitcher("3.31", "111.1")),
        ("/people/601/stats", pitcher("4.01", "134.2")),
        ("/teams/109/stats", hitting(699, 156)),
        ("/teams/135/stats", hitting(655, 156)),
        ("/teams/109/roster", roster(1000)),
        ("/teams/135/roster", roster(2000)),
        ("personIds=1001", people(1000)),
        ("personIds=2001", people(2000)),
        ("opponentId=135", h2h),
        ("teamId=109", recent(109)),
        ("teamId=135", recent(135)),
        ("open-meteo", meteo),
        ("/game/777001/boxscore", box_today),
        ("/boxscore", box_last),
    ]


def _canned_nba():
    """Two games of 2024-25 in the feeds' shapes: the league game log (two rows
    a game), a CDN box score for the first, the stats site's traditional box
    score and summary for the second, and this season's CDN schedule."""
    heads = ["SEASON_ID", "TEAM_ID", "TEAM_ABBREVIATION", "TEAM_NAME", "GAME_ID", "GAME_DATE", "MATCHUP", "WL", "MIN", "PTS", "PLUS_MINUS"]
    log = {"resultSets": [{"name": "LeagueGameLog", "headers": heads, "rowSet": [
        ["22024", 1610612752, "NYK", "New York Knicks", "0022400001", "2024-10-22", "NYK @ BOS", "L", 240, 109, -23],
        ["22024", 1610612738, "BOS", "Boston Celtics", "0022400001", "2024-10-22", "BOS vs. NYK", "W", 240, 132, 23],
        ["22024", 1610612750, "MIN", "Minnesota Timberwolves", "0022400002", "2024-10-22", "MIN @ LAL", "L", 265, 103, -5],
        ["22024", 1610612747, "LAL", "Los Angeles Lakers", "0022400002", "2024-10-22", "LAL vs. MIN", "W", 265, 108, 5],
        ["22024", 1610612747, "LAL", "Los Angeles Lakers", "0012400002", "2024-10-10", "LAL vs. PHX", "W", 240, 100, 1]]}]}   # preseason: ignored

    def player(pid, name, starter, mins, pts, pm, status="ACTIVE", reason=None):
        p = {"personId": pid, "name": name, "starter": "1" if starter else "0", "status": status,
             "statistics": {"minutes": mins, "points": pts, "plusMinusPoints": pm}}
        if reason:
            p["notPlayingReason"] = reason
        return p
    box1 = {"game": {"gameId": "0022400001", "gameStatus": 3, "gameTimeUTC": "2024-10-22T23:30:00Z", "gameEt": "2024-10-22T19:30:00Z",
                     "officials": [{"personId": 1, "name": "Scott Foster", "assignment": "OFFICIAL1"}, {"personId": 2, "name": "Tony Brothers", "assignment": "OFFICIAL2"}],
                     "awayTeam": {"teamTricode": "NYK", "score": 109, "periods": [{"period": k, "periodType": "REGULAR", "score": s} for k, s in enumerate([28, 25, 30, 26], 1)],
                                  "statistics": {"fieldGoalsAttempted": 90, "freeThrowsAttempted": 25, "reboundsOffensive": 10, "turnovers": 12, "minutes": "PT240M00.00S"},
                                  "players": [player(201, "Jalen B", True, "PT34M12.00S", 25, -12), player(202, "Bench Guy", False, "PT12M00.00S", 4, -3),
                                              player(203, "Hurt Guy", False, "PT00M00.00S", 0, 0, "INACTIVE", "Injury/Illness - Left Knee"),
                                              player(204, "Benched Guy", False, "", 0, 0, "ACTIVE", "DNP - Coach's Decision")]},
                     "homeTeam": {"teamTricode": "BOS", "score": 132, "periods": [{"period": k, "periodType": "REGULAR", "score": s} for k, s in enumerate([35, 31, 33, 33], 1)],
                                  "statistics": {"fieldGoalsAttempted": 86, "freeThrowsAttempted": 20, "reboundsOffensive": 8, "turnovers": 14, "minutes": "PT240M00.00S"},
                                  "players": [player(101, "Jayson T", True, "PT36M30.00S", 37, 20)]}}}
    trad2 = {"boxScoreTraditional": {"gameId": "0022400002",
                                     "awayTeam": {"teamTricode": "MIN", "statistics": {"fieldGoalsAttempted": 95, "freeThrowsAttempted": 22, "reboundsOffensive": 11, "turnovers": 13, "minutes": "265:00"},
                                                  "players": [{"personId": 301, "firstName": "Anthony", "familyName": "E", "position": "G", "comment": "", "statistics": {"minutes": "38:30", "points": 30, "plusMinusPoints": 4}},
                                                              {"personId": 302, "firstName": "Sat", "familyName": "Out", "position": "", "comment": "DNP - Injury/Illness", "statistics": {"minutes": "", "points": 0, "plusMinusPoints": 0}}]},
                                     "homeTeam": {"teamTricode": "LAL", "statistics": {"fieldGoalsAttempted": 92, "freeThrowsAttempted": 30, "reboundsOffensive": 9, "turnovers": 10, "minutes": "265:00"},
                                                  "players": [{"personId": 401, "firstName": "LeBron", "familyName": "J", "position": "F", "comment": "", "statistics": {"minutes": "40:00", "points": 28, "plusMinusPoints": 6}}]}}}
    lh = ["GAME_ID", "TEAM_ID", "TEAM_ABBREVIATION", "PTS_QTR1", "PTS_QTR2", "PTS_QTR3", "PTS_QTR4", "PTS_OT1", "PTS_OT2", "PTS"]
    summ2 = {"resultSets": [{"name": "GameSummary", "headers": ["GAME_ID"], "rowSet": [["0022400002"]]},
                            {"name": "LineScore", "headers": lh, "rowSet": [["0022400002", 1610612750, "MIN", 20, 30, 25, 28, 5, 0, 108], ["0022400002", 1610612747, "LAL", 30, 28, 20, 25, 10, 0, 113]]},
                            {"name": "Officials", "headers": ["OFFICIAL_ID", "FIRST_NAME", "LAST_NAME", "JERSEY_NUM"], "rowSet": [[3, "Marc", "Davis", "8"]]}]}
    sched = {"leagueSchedule": {"seasonYear": "2026-27", "gameDates": [
        {"gameDate": "10/22/2026 00:00:00", "games": [
            {"gameId": "0022600003", "gameStatus": 3, "gameDateEst": "2026-10-22T00:00:00Z", "awayTeam": {"teamTricode": "GSW", "score": 110}, "homeTeam": {"teamTricode": "LAL", "score": 115}},
            {"gameId": "0022600004", "gameStatus": 1, "gameDateEst": "2026-10-22T00:00:00Z", "awayTeam": {"teamTricode": "BOS", "score": 0}, "homeTeam": {"teamTricode": "NYK", "score": 0}}]},
        {"gameDate": "10/28/2026 00:00:00", "games": [
            {"gameId": "0022600050", "gameStatus": 3, "gameDateEst": "2026-10-28T00:00:00Z", "awayTeam": {"teamTricode": "MIA", "score": 99}, "homeTeam": {"teamTricode": "CHI", "score": 101}}]}]}}
    # ESPN: one week of the scoreboard with a regular-season final, a preseason game and a game not yet played; its summary
    def comp(ab, name, home, score, ls):
        return {"homeAway": "home" if home else "away", "team": {"abbreviation": ab, "name": name, "displayName": name}, "score": score,
                "linescores": [{"displayValue": str(x), "value": float(x)} for x in ls]}
    espn_sb = {"events": [
        {"id": "401704001", "date": "2024-10-22T23:30Z", "season": {"year": 2025, "type": 2},
         "competitions": [{"id": "401704001", "date": "2024-10-22T23:30Z", "status": {"type": {"completed": True, "name": "STATUS_FINAL"}},
                           "competitors": [comp("BOS", "Celtics", True, "132", [35, 31, 33, 33]), comp("NY", "Knicks", False, "109", [28, 25, 30, 26])]}]},
        {"id": "401700001", "date": "2024-10-10T23:00Z", "season": {"year": 2025, "type": 1},
         "competitions": [{"id": "401700001", "date": "2024-10-10T23:00Z", "status": {"type": {"completed": True}}, "competitors": [comp("LAL", "Lakers", True, "100", []), comp("PHX", "Suns", False, "99", [])]}]},
        {"id": "401704002", "date": "2024-10-23T02:30Z", "season": {"year": 2025, "type": 2},
         "competitions": [{"id": "401704002", "date": "2024-10-23T02:30Z", "status": {"type": {"completed": False}}, "competitors": [comp("LAL", "Lakers", True, "0", []), comp("MIN", "Timberwolves", False, "0", [])]}]}]}
    espn_sum = {"header": {"competitions": [{"date": "2024-10-22T23:30Z", "competitors": [comp("BOS", "Celtics", True, "132", [35, 31, 33, 33]), comp("NY", "Knicks", False, "109", [28, 25, 30, 26])]}]},
                "boxscore": {"teams": [{"homeAway": "away", "team": {"abbreviation": "NY"}, "statistics": [{"name": "fieldGoalsMade-fieldGoalsAttempted", "displayValue": "40-90"}, {"name": "freeThrowsMade-freeThrowsAttempted", "displayValue": "20-25"},
                                                                                                          {"name": "offensiveRebounds", "displayValue": "10"}, {"name": "turnovers", "displayValue": "12"}]},
                                       {"homeAway": "home", "team": {"abbreviation": "BOS"}, "statistics": [{"name": "fieldGoalsMade-fieldGoalsAttempted", "displayValue": "48-86"}, {"name": "freeThrowsMade-freeThrowsAttempted", "displayValue": "16-20"},
                                                                                                          {"name": "offensiveRebounds", "displayValue": "8"}, {"name": "totalTurnovers", "displayValue": "14"}]}],
                             "players": [{"team": {"abbreviation": "NY"}, "statistics": [{"names": ["MIN", "FG", "3PT", "FT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TO", "PF", "+/-", "PTS"],
                                                                                           "athletes": [{"athlete": {"id": "3934672", "displayName": "Jalen Brunson", "position": {"abbreviation": "PG"}}, "starter": True, "didNotPlay": False, "stats": ["34", "9-18", "2-5", "5-5", "0", "3", "3", "8", "1", "0", "2", "2", "-12", "25"]},
                                                                                                        {"athlete": {"id": "1", "displayName": "Bench Guy"}, "starter": False, "didNotPlay": False, "stats": ["12", "2-4", "0-1", "0-0", "1", "1", "2", "0", "0", "0", "0", "1", "-3", "4"]},
                                                                                                        {"athlete": {"id": "2", "displayName": "Benched Guy"}, "starter": False, "didNotPlay": True, "reason": "COACH'S DECISION", "stats": []}]}]},
                                         {"team": {"abbreviation": "BOS"}, "statistics": [{"names": ["MIN", "FG", "3PT", "FT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TO", "PF", "+/-", "PTS"],
                                                                                            "athletes": [{"athlete": {"id": "4065648", "displayName": "Jayson Tatum"}, "starter": True, "didNotPlay": False, "stats": ["36", "14-18", "8-14", "1-1", "0", "4", "4", "10", "1", "0", "1", "2", "+20", "37"]}]}]}]},
                "injuries": [{"team": {"abbreviation": "NY"}, "injuries": [{"status": "Out", "athlete": {"id": "3", "displayName": "Hurt Guy"}, "details": {"type": "Knee"}}]}, {"team": {"abbreviation": "BOS"}, "injuries": []}],
                "gameInfo": {"officials": [{"displayName": "Scott Foster"}, {"displayName": "Tony Brothers"}]}}
    return [("leaguegamelog", log), ("boxscore_0022400001.json", box1), ("boxscoretraditionalv3", trad2), ("boxscoresummaryv2", summ2), ("scheduleLeagueV2", sched),
            ("scoreboard?dates=20241022&", espn_sb), ("summary?event=401704001", espn_sum)]


def _canned_nba_slate():
    """The slate's feeds for 21 and 22 Oct 2026, canned: this season's ledger
    (sixteen clubs at five games, two of them at six on a back to back, a
    seventeenth at two), last season's with a man since traded, the scoreboard
    for the slate day and the morning after, and the league's injury page.
    Returns (payloads, this season's games, last season's games)."""
    clubs = ["BOS", "NYK", "LAL", "GSW", "MIA", "CHI", "DEN", "UTA", "PHI", "MIL", "DAL", "PHX", "CLE", "OKC", "MIN", "SAS"]

    def box(fga):
        return {"fga": fga, "fta": 20, "oreb": 10, "tov": 12, "min": 240.0}

    def roster(ab, extra=None):
        i = clubs.index(ab) if ab in clubs else 99
        return [["9%03d" % i, "%s Star" % NBA_NICK.get(ab, ab), 1, 34.0, 25, 5], ["8%03d" % i, "%s Bench" % NBA_NICK.get(ab, ab), 0, 12.0, 4, -2]] + (extra or [])

    def entry(gid, date, away, home, fa, fh, pa, ph, fga_a, fga_h):
        return {"id": gid, "date": date, "away": away, "home": home, "an": NBA_NICK.get(away, away), "hn": NBA_NICK.get(home, home), "fa": fa, "fh": fh,
                "qa": [fa // 4] * 4, "qh": [fh // 4] * 4, "ota": [], "oth": [], "end": "REG", "sa": box(fga_a), "sh": box(fga_h), "pace": None,
                "pa": pa, "ph": ph, "oa": [], "oh": [], "t": date + "T23:30Z", "off": [], "detail": True}
    now, k = [], 0
    crews = [["Scott Foster", "Tony Brothers", "Marc Davis"], ["Zach Zarba", "Eric Dalen", "Jason Goldenberg"]]
    for r, d in enumerate(["2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16", "2026-10-17"]):
        for i in range(0, 16, 2):
            away, home = clubs[(i + r) % 16], clubs[(i + 1 + r) % 16]
            k += 1
            # a club scores 100 plus its strength (Boston 15 ... San Antonio 0) whoever it plays; its possessions rise down the list
            now.append(entry("40190%04d" % k, d, away, home, 115 - clubs.index(away), 115 - clubs.index(home), roster(away), roster(home), 85 + clubs.index(away), 85 + clubs.index(home)))
            now[-1]["off"] = crews[k % 2]
    now.append(entry("4019000098", "2026-10-18", "POR", "SAS", 98, 100, roster("POR"), roster("SAS"), 90, 100))
    now.append(entry("4019000099", "2026-10-19", "POR", "SAS", 97, 100, roster("POR"), roster("SAS"), 90, 100))
    # the sixth game, a back to back for both, with the traded man in Boston's rotation for the first time
    now.append(entry("4019000100", "2026-10-20", "BOS", "NYK", 115, 114, roster("BOS", [["7777", "Moved Man", 1, 28.0, 15, 2]]), roster("NYK"), 85, 86))
    prior = [entry("40180%04d" % j, "2025-11-%02d" % j, "GSW", "LAL", 110, 112, roster("GSW"), roster("LAL", [["7777", "Moved Man", 1, 30.0, 18, 3]]), 92, 94) for j in (1, 2, 3)]

    def comp(ab, name, home, score, ls):
        return {"homeAway": "home" if home else "away", "team": {"abbreviation": ab, "name": name, "displayName": name}, "score": score,
                "linescores": [{"displayValue": str(x), "value": float(x)} for x in ls]}

    def ev(gid, date, away, home, done, stype=2, venue="The Arena", odds=None):
        st = {"type": {"completed": done, "description": "Final" if done else "Scheduled", "name": "STATUS_FINAL" if done else "STATUS_SCHEDULED"}}
        c = {"id": gid, "date": date, "status": st, "venue": {"fullName": venue}, "competitors": [home, away]}
        if odds:
            c["odds"] = odds
        return {"id": gid, "date": date, "season": {"year": 2027, "type": stype}, "competitions": [c]}
    # the book on the scoreboard (the user's page of 15 Oct 2026): the lines at the run and where they opened
    dk = [{"provider": {"id": "100", "name": "Draft Kings"}, "details": "NY -1.5", "overUnder": 221.5, "spread": -1.5,
           "moneyline": {"home": {"close": {"odds": "-115"}, "open": {"odds": "-125"}}, "away": {"close": {"odds": "-105"}, "open": {"odds": "+105"}}},
           "pointSpread": {"home": {"close": {"line": "-1.5", "odds": "-108"}, "open": {"line": "-2.5", "odds": "-105"}}, "away": {"close": {"line": "+1.5", "odds": "-112"}, "open": {"line": "+2.5", "odds": "-115"}}},
           "total": {"over": {"close": {"line": "o221.5", "odds": "-115"}, "open": {"line": "o224.5", "odds": "-115"}}, "under": {"close": {"line": "u221.5", "odds": "-105"}, "open": {"line": "u224.5", "odds": "-105"}}}}]
    sb21 = {"events": [ev("4019000090", "2026-10-21T17:00Z", comp("MIA", "Heat", False, "101", [25, 26, 25, 25]), comp("CHI", "Bulls", True, "99", [24, 25, 25, 25]), True),
                       ev("4019000101", "2026-10-22T00:00Z", comp("BOS", "Celtics", False, "0", []), comp("NY", "Knicks", True, "0", []), False, venue="Madison Square Garden", odds=dk),
                       ev("4019000102", "2026-10-22T02:30Z", comp("POR", "Trail Blazers", False, "0", []), comp("LAL", "Lakers", True, "0", []), False),
                       ev("4019000103", "2026-10-22T01:00Z", comp("DEN", "Nuggets", False, "0", []), comp("UTAH", "Jazz", True, "0", []), False, stype=1)]}
    sb22 = {"events": [ev("4019000101", "2026-10-22T00:00Z", comp("BOS", "Celtics", False, "110", [28, 27, 30, 25]), comp("NY", "Knicks", True, "105", [25, 30, 22, 28]), True),
                       ev("4019000104", "2026-10-22T02:00Z", comp("GS", "Warriors", False, "120", []), comp("LAL", "Lakers", True, "118", []), True),
                       ev("4019000105", "2026-10-23T00:00Z", comp("DAL", "Mavericks", False, "0", []), comp("PHX", "Suns", True, "0", []), False)]}
    sum104 = {"header": {"competitions": [{"date": "2026-10-22T02:00Z", "competitors": [comp("LAL", "Lakers", True, "118", [29, 29, 30, 30]), comp("GS", "Warriors", False, "120", [30, 28, 32, 30])]}]},
              "boxscore": {"teams": [], "players": []}, "injuries": [], "gameInfo": {"officials": []}}
    # the injury page as the user's download of 15 Oct 2026 has it: no id on the athlete, only in his links and headshot; his club on his entry
    inj = {"injuries": [
        {"id": "2", "displayName": "Boston Celtics", "injuries": [
            {"status": "Out", "shortComment": "Man (hamstring) is out for Wednesday's game against the Knicks.",
             "athlete": {"displayName": "Moved Man", "shortName": "M. Man", "links": [{"rel": ["playercard"], "href": "https://www.espn.com/nba/player/_/id/7777/moved-man"}],
                         "headshot": {"href": "https://a.espncdn.com/i/headshots/nba/players/full/7777.png"}, "position": {"abbreviation": "F"}, "team": {"abbreviation": "BOS", "displayName": "Boston Celtics"}},
             "details": {"fantasyStatus": {"description": "OUT"}, "type": "Hamstring", "location": "Leg", "detail": "Strain", "returnDate": "2026-10-28"}},
            {"status": "Questionable", "athlete": {"displayName": "Celtics Star", "headshot": {"href": "https://a.espncdn.com/i/headshots/nba/players/full/9000.png"}, "position": {"abbreviation": "G"}, "team": {"abbreviation": "BOS"}},
             "details": {"type": "Ankle"}},
            {"status": "Out", "athlete": {"id": "8888", "displayName": "Rookie Kid"}, "details": {"type": "Knee", "returnDate": "2026-10-19"}}]},
        {"team": {"abbreviation": "NY", "displayName": "New York Knicks"}, "injuries": [
            {"status": "Day-To-Day", "athlete": {"id": "9001", "displayName": "Knicks Star"}, "details": {"type": "Illness"}},
            {"status": "Out", "athlete": {"displayName": "No Id Man"}, "details": {"type": "Rest"}}]},
        {"displayName": "Nowhere Club", "injuries": [{"status": "Out", "athlete": {"id": "1", "displayName": "Nobody"}, "details": {}}]}]}
    # the league's assignments feed as the user's download of 15 Oct 2026 has it: one row a game, the clubs as cities with the
    # tricodes beside them and in the game code, a fourth official slot usually null, the replay centre in a second table
    offs = {"nba": {"Table": {"rows": [
        {"game_id": "0022600003", "game_date": "10/21/2026", "season": "22026", "game_code": "20261021/BOSNYK", "home_team_id": 1610612752, "home_team": "New York", "home_team_abbr": "NYK",
         "away_team_id": 1610612738, "away_team": "Boston", "away_team_abbr": "BOS", "official1": "Scott Foster", "official1_code": 1, "official2": "Tony Brothers", "official2_code": 2,
         "official3": "Marc Davis", "official3_code": 3, "official4": None, "official4_code": None},
        {"game_id": "0022600004", "game_date": "10/21/2026", "game_code": "20261021/PORLAL", "home_team": "Los Angeles", "away_team": "Portland",
         "official1": "Zach Zarba", "official2": "Eric Dalen", "official3": "Jason Goldenberg", "official4": None}]},
                    "Table1": {"rows": [{"game_date": "10/21/2026", "official_code": 1151, "replaycenter_official": "Sean Corbin"}]}},
            "gl": {"Table": {"rows": [{"game_code": "20261021/ABCDEF", "home_team_abbr": "DEF", "away_team_abbr": "ABC", "official1": "G League Ref"}]}}, "wnba": {"Table": {"rows": []}}}
    return [("scoreboard?dates=20261021&", sb21), ("scoreboard?dates=20261022&", sb22), ("summary?event=4019000104", sum104), ("/injuries", inj),
            ("get-game-officials?date=2026-10-21", offs)], now, prior


def _canned_nhl_landing():
    return dict(x for x in _canned_nhl())["/landing"]


def _canned_nhl():
    def game(gid, date, aab, hab, a=None, h=None, state="FUT"):
        return {"id": gid, "season": 20262027, "gameType": 2, "gameDate": date, "startTimeUTC": date + "T23:00:00Z",
                "gameState": state, "venue": {"default": "TD Garden"},
                "awayTeam": {"id": 3 if aab == "NYR" else 6, "abbrev": aab, "score": a},
                "homeTeam": {"id": 6 if hab == "BOS" else 3, "abbrev": hab, "score": h}}
    sched7 = {"gameWeek": [{"date": "2026-10-07", "games": [game(2026020010, "2026-10-07", "NYR", "BOS")]}]}
    sched6 = {"gameWeek": [{"date": "2026-10-06", "games": [game(2026020005, "2026-10-06", "NYR", "BOS", 2, 3, "OFF")]}]}
    summary = {"data": [
        {"teamId": 3, "teamFullName": "New York Rangers", "gamesPlayed": 10, "shotsForPerGame": 31.2, "powerPlayPct": 0.221, "penaltyKillPct": 0.802},
        {"teamId": 6, "teamFullName": "Boston Bruins", "gamesPlayed": 10, "shotsForPerGame": 33.4, "powerPlayPct": 0.248, "penaltyKillPct": 0.781}]}
    def club(abbrev, goalies):
        return {"goalies": [{"playerId": pid, "firstName": {"default": fn}, "lastName": {"default": ln}, "savePercentage": sv,
                             "shotsAgainst": sh, "gamesPlayed": gp, "gamesStarted": gs} for pid, fn, ln, sv, sh, gp, gs in goalies]}
    nyr = club("NYR", [(1, "Igor", "S", 0.912, 1400, 48, 47), (2, "Jonathan", "Q", 0.902, 500, 18, 17)])
    bos = club("BOS", [(3, "Jeremy", "S", 0.921, 1900, 60, 60), (4, "Joonas", "K", 0.898, 300, 12, 11)])
    def season(abbrev, opp, last_dates, totals, h2h_dates):
        gs = []
        for k, d in enumerate(last_dates):
            o = opp if d in h2h_dates else "XXX"
            gs.append({"id": 900 + k, "gameType": 2, "gameDate": d, "gameState": "OFF",
                       "awayTeam": {"abbrev": abbrev, "score": totals[k] - 2}, "homeTeam": {"abbrev": o, "score": 2}})
        return {"games": gs}
    nyr_dates = ["2026-09-%02d" % d for d in range(20, 30)] + ["2026-10-06"]
    bos_dates = ["2026-09-%02d" % d for d in range(20, 30)] + ["2026-10-04"]
    # eleven finals; the last ten average 5.9, and the two meetings with Boston (28 Sept, 6 Oct) average 5.5
    nyr_season = season("NYR", "BOS", nyr_dates, [7, 6, 6, 6, 6, 6, 6, 6, 5, 6, 6], ["2026-09-28", "2026-10-06"])
    bos_season = season("BOS", "NYR", bos_dates, [6, 6, 7, 7, 6, 6, 7, 6, 6, 7, 6], [])
    box = {"awayTeam": {"abbrev": "NYR", "score": 4, "sog": 31}, "homeTeam": {"abbrev": "XXX", "score": 2, "sog": 28},
           "playerByGameStats": {"awayTeam": {"goalies": [{"playerId": 1, "name": {"default": "I. S"}, "starter": True, "saveShotsAgainst": "26/28", "goalsAgainst": 2, "toi": "59:30"}, {"playerId": 2, "starter": False}]},
                                 "homeTeam": {"goalies": [{"playerId": 9, "name": {"default": "J. S"}, "toi": "60:00", "saveShotsAgainst": "27/31"}]}}}
    landing = {"awayTeam": {"abbrev": "NYR", "score": 2}, "homeTeam": {"abbrev": "BOS", "score": 3}, "gameOutcome": {"lastPeriodType": "REG"},
               "summary": {"linescore": {"byPeriod": [{"periodDescriptor": {"number": 1, "periodType": "REG"}, "away": 1, "home": 0},
                                                      {"periodDescriptor": {"number": 2, "periodType": "REG"}, "away": 1, "home": 2}, {"periodDescriptor": {"number": 3, "periodType": "REG"}, "away": 0, "home": 1}]},
                           "shotsByPeriod": [{"periodDescriptor": {"number": 1}, "away": 10, "home": 9}, {"periodDescriptor": {"number": 2}, "away": 8, "home": 12}, {"periodDescriptor": {"number": 3}, "away": 11, "home": 7}],
                           "scoring": [{"periodDescriptor": {"number": 1}, "goals": [{"teamAbbrev": {"default": "NYR"}, "goalModifier": "none", "strength": "pp"}]},
                                       {"periodDescriptor": {"number": 3}, "goals": [{"teamAbbrev": {"default": "BOS"}, "goalModifier": "empty-net", "strength": "ev"}]}],
                           "penalties": [{"periodDescriptor": {"number": 1}, "penalties": [{"type": "MIN", "teamAbbrev": {"default": "BOS"}}, {"type": "MIN", "teamAbbrev": {"default": "NYR"}}, {"type": "MIS", "teamAbbrev": {"default": "BOS"}}]}]}}
    sjs_now = {"goalies": []}
    sjs_last = club("SJS", [(7, "Yaroslav", "A", 0.908, 1600, 55, 54), (8, "Gone", "Guy", 0.900, 600, 20, 19)])
    sjs_roster = {"goalies": [{"id": 7}, {"id": 9}]}
    # player pages: last season's line for the blend. Igor (1) and Joonas (4) have no page in the
    # canned set, so they keep this season's line alone; Jeremy (3) moved mid-season and is summed.
    def player(rows):
        return {"seasonTotals": [{"season": s, "gameTypeId": gt, "leagueAbbrev": "NHL", "shotsAgainst": sa, "goalsAgainst": ga} for s, gt, sa, ga in rows]}
    p2 = player([(20252026, 2, 1000, 90), (20252026, 3, 200, 10), (20242025, 2, 900, 100)])
    p3 = player([(20252026, 2, 1200, 102), (20252026, 2, 800, 68)])
    gsummary = {"data": [
        {"playerId": 1, "goalieFullName": "Igor S", "teamAbbrevs": "NYR", "savePct": 0.912, "shotsAgainst": 1400, "gamesStarted": 47},
        {"playerId": 2, "goalieFullName": "Jonathan Q", "teamAbbrevs": "NYR", "savePct": 0.902, "shotsAgainst": 500, "gamesStarted": 17},
        {"playerId": 3, "goalieFullName": "Jeremy S", "teamAbbrevs": "BOS", "savePct": 0.921, "shotsAgainst": 1900, "gamesStarted": 60},
        {"playerId": 4, "goalieFullName": "Joonas K", "teamAbbrevs": "BOS", "savePct": 0.898, "shotsAgainst": 300, "gamesStarted": 11},
        {"playerId": 5, "goalieFullName": "Thin Line", "teamAbbrevs": "SJS", "savePct": 0.950, "shotsAgainst": 40, "gamesStarted": 1}]}
    return [
        ("/schedule/2026-10-07", sched7), ("/schedule/2026-10-06", sched6),
        ("team/summary", summary), ("goalie/summary", gsummary),
        ("/club-stats/SJS/now", sjs_now), ("/club-stats/SJS/20252026/2", sjs_last), ("/roster/SJS/current", sjs_roster),
        ("/club-stats/NYR/", nyr), ("/club-stats/BOS/", bos),
        ("/club-schedule-season/NYR/", nyr_season), ("/club-schedule-season/BOS/", bos_season),
        ("/player/2/landing", p2), ("/player/3/landing", p3),
        ("/boxscore", box), ("/landing", landing),
    ]


def _canned_rotowire():
    """RotoWire's lineup page, cut to the markup the parser reads (19 Oct 2026):
    the date line, one game box with both clubs, each list's highlighted goalie
    with his status row, and the tools box that carries no game."""
    def goalie(side, href, name, cls, dot, word):
        return ('<ul class="lineup__list is-%s">\n<li class="lineup__player-highlight">\n<div class="lineup__player-highlight-name">\n'
                '<a href="%s">%s</a>\n</div>\n<div class="flex-row align-center %s" style="padding:3px 0 2px;font-size:11px;">\n'
                '<div class="dot is-medium %s" style="margin-right:5px;"></div>%s\n</div>\n</li>\n'
                '<li class="lineup__title">POWER PLAY #1</li>\n<li class="lineup__player"><div class="lineup__pos">C</div><a title="Some Guy" href="/hockey/player/some-guy-1">S. Guy</a></li>\n</ul>'
                % (side, href, name, cls, dot, word))
    return ('<div class="page-title__secondary">Starting NHL lineups for October 7, 2026<div class="lineup__partner-top"><b>Like a lineup?</b></div></div>\n'
            '<div class="lineups">\n<div class="lineup is-nhl">\n<div class="lineup__meta flex-row"><div class="lineup__time">7:00 PM ET</div></div>\n'
            '<div class="lineup__box"><div class="lineup__top"><div class="lineup__teams">'
            '<a href="/hockey/nhl-depth-charts/rangers-depth-chart-nyr" class="lineup__team is-visit"><div class="lineup__abbr">NYR</div></a>'
            '<a href="/hockey/nhl-depth-charts/bruins-depth-chart-bos" class="lineup__team is-home"><div class="lineup__abbr">BOS</div></a></div></div>\n'
            '<div class="lineup__matchup">\n<a href="/hockey/nhl-depth-charts/rangers-depth-chart-nyr" class="lineup__mteam is-visit white">\n'
            '    Rangers                                        <span class="lineup__wl">(6-3-1)</span>\n</a>\n'
            '<a href="/hockey/nhl-depth-charts/bruins-depth-chart-bos" class="lineup__mteam is-home white">\n'
            '    Bruins                                        <span class="lineup__wl">(5-4-0)</span>\n</a>\n</div>\n<div class="lineup__main">\n'
            + goalie("visit", "/hockey/player/igor-s-1", "I. S", "is-confirmed", "is-green", "Confirmed")
            + goalie("home", "/hockey/player/jeremy-s-3", "Jeremy S", "is-expected", "is-yellow", "Expected")
            + '</div><div class="lineup__bottom"></div></div></div>\n'
            '<div class="lineup is-nhl is-tools"><div class="lineup__tool-name">Lineup optimizer</div></div>\n</div>')


def _canned_cbs():
    """CBS's goalie depth chart, cut to the markup the parser reads: one table
    row a club with CBS's code, the short and long name of each goalie, a news
    tooltip on a starter and an injury tooltip on a reserve."""
    def player(short, long_, pid, tip=None):
        icon = ('<span class="CellPlayerName-icon icon-moon-injury"><div class="Tablebase-tooltip Tablebase-tooltip--playerIcons ">'
                '<div class="Tablebase-tooltipInner">\n                    %s\n                </div></div></span>' % tip) if tip else ""
        return ('<span class="CellPlayerName--short"><span class=""><a href="/nhl/players/%d/x/fantasy/" class="">%s</a>%s</span></span>'
                '<span class="CellPlayerName--long"><span class=""><a href="/nhl/players/%d/x/fantasy/" class="">%s</a>%s</span></span>' % (pid, short, icon, pid, long_, icon))
    def row(code, slug, starter, backup, reserves):
        cells = ['<span class="CellLogoNameLockup"><div class="TeamLogoNameLockup-name"><span class="TeamName"><a href="/nhl/teams/%s/%s/" class="">%s</a></span></div></span>' % (code, slug, code),
                 starter, backup, ('<div class="CellPlayerNames">' + "".join('<div class="CellPlayerNames-name">%s</div>' % r for r in reserves) + "</div>") if reserves else "\n                                        —                 "]
        return '<tr class="TableBase-bodyTr">' + "".join('<td class="TableBase-bodyTd \n                ">%s</td>' % c for c in cells) + "</tr>"
    return ('<table class="TableBase-table"><thead><tr class="TableBase-headTr"><th class="TableBase-headTh">Team</th><th class="TableBase-headTh">Starter</th>'
            '<th class="TableBase-headTh">Backup</th><th class="TableBase-headTh">Reserves</th></tr></thead><tbody>'
            + row("NYR", "new-york-rangers", player("I. S", "Igor S", 1, "Rangers&#x27; Igor S: First goalie off Wednesday"), player("J. Q", "Jonathan Q", 2), [])
            + row("BOS", "boston-bruins", player("J. S", "Jeremy S", 3), player("N. Body", "No Body", 99), [player("J. K", "Joonas K", 4, "Lower Body: IR. Expected to be out until at least Oct 20")])
            + row("CLB", "columbus-blue-jackets", player("J. G", "Jet G", 5), player("C. T", "Cam T", 6), [])
            + "</tbody></table>")


def _canned_rotowire_nba(date_line):
    """RotoWire's NBA lineups page, cut to the markup the parser reads (20 Oct
    2026): the date line, one game box with both clubs' codes and names, each
    list's status row, five starters with the position and the full name in
    the link's title, the MAY NOT PLAY title with the men under it (one hidden
    as out for the season), and the tools box that carries no game."""
    def li(pos, name, short, cls="is-pct-play-100", inj=None, style=""):
        return ('<li class="lineup__player %s" title="x">\n<div class="lineup__pos" %s>%s</div>\n<a title="%s" href="/basketball/player/x-1">%s</a>\n%s</li>\n'
                % (cls, style, pos, name, short, ('<span class="lineup__inj">%s</span>' % inj) if inj else ""))
    visit = ('<ul class="lineup__list is-visit">\n<li class="lineup__status is-expected">\n<div class="dot is-medium is-yellow"></div>Expected Lineup\n</li>\n'
             + li("PG", "Derrick White", "D. White") + li("SG", "Jaylen Brown", "J. Brown") + li("SF", "Jayson Tatum", "J. Tatum") + li("PF", "Moved Man", "M. Man") + li("C", "Mitchell Robinson", "M. Robinson")
             + '<li><button class="see-proj-minutes" data-team="BOS">Projected Minutes</button></li>\n<li class="lineup__title is-middle">MAY NOT PLAY</li>\n'
             + li("G", "Celtics Star", "C. Star", "is-pct-play-50 has-injury-status", "Ques", 'style="width:15px;"') + li("C", "Devin Carter", "D. Carter", "is-pct-play-0 has-injury-status", "Out")
             + li("G", "Season Over", "S. Over", "is-pct-play-0 has-injury-status hide is-ofs", "OFS") + "</ul>\n")
    home = ('<ul class="lineup__list is-home">\n<li class="lineup__status is-confirmed">\n<div class="dot is-medium is-green"></div>Confirmed Lineup\n</li>\n'
            + li("PG", "Jalen Brunson", "J. Brunson") + li("SG", "Mikal Bridges", "M. Bridges") + li("SF", "Josh Hart", "J. Hart") + li("PF", "OG Anunoby", "O. Anunoby") + li("C", "Karl-Anthony Towns", "K. Towns")
            + "</ul>\n")
    top = ('<h1>NBA Daily Starting Lineups</h1>\n<div class="page-title__secondary">Starting lineups for %s</div>\n<div class="lineups">\n' % date_line)
    return (top + '<div class="lineup is-nba" data-lnum="1">\n<div class="lineup__meta flex-row"><div class="lineup__time">7:00 PM ET</div></div>\n'
            '<div class="lineup__box"><div class="lineup__top"><div class="lineup__teams">'
            '<a href="/basketball/nba-depth-charts/celtics-depth-chart-bos" class="lineup__team is-visit">\n<img class="lineup__logo" src="x" alt="BOS">\n<div class="lineup__abbr">BOS</div>\n</a>'
            '<a href="/basketball/nba-depth-charts/knicks-depth-chart-nyk" class="lineup__team is-home">\n<img class="lineup__logo" src="x" alt="NYK">\n<div class="lineup__abbr">NYK</div>\n</a></div></div>\n'
            '<div class="lineup__matchup">\n<a href="/basketball/nba-depth-charts/celtics-depth-chart-bos" class="lineup__mteam is-visit white">\n    Celtics   <span class="lineup__wl">(0-0)</span>\n</a>\n'
            '<a href="/basketball/nba-depth-charts/knicks-depth-chart-nyk" class="lineup__mteam is-home white">\n    Knicks   <span class="lineup__wl">(0-0)</span>\n</a>\n</div>\n<div class="lineup__main">\n'
            + visit + home + '</div></div></div>\n<div class="lineup is-nba is-tools is-picks"><div class="lineup__box">Tools</div></div>\n</div>')


# ---- main ------------------------------------------------------------------
# The slates run for today, the grades for yesterday. The props run was left
# off this list on 19 Oct 2026 and the user's first run wrote an empty file
# for the 18th; the list is a name now, and the self-test reads it.
TODAY_MODES = ("slate", "nhl", "nhl-ledger", "nba", "nba-ledger", "nba-props", "odds", "splits")


def default_date(mode, today):
    if mode == "nba-early":     # the evening run reads tomorrow's games (27 Nov 2026)
        return (today + dt.timedelta(days=1)).isoformat()
    return (today if mode in TODAY_MODES else today - dt.timedelta(days=1)).isoformat()


def nba_early_date(now):
    """The games an early run reads when no date is given: tomorrow's. Run after midnight and before five in the morning it is
    the same evening's run made late, so it reads the games of the day that has just begun."""
    return default_date("nba-early", now.date() - dt.timedelta(days=1) if now.hour < 5 else now.date())


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write the day's slate (or yesterday's finals) for Call Sheet 2.0.")
    ap.add_argument("mode", nargs="?", choices=["slate", "grade", "nhl", "nhl-grade", "nhl-ledger", "nhl-pbp", "nhl-shots", "nba", "nba-early", "nba-grade", "nba-ledger", "nba-pbp", "nba-props", "nba-gap-retest", "odds", "odds-history", "odds-periods", "splits"], default="slate",
                    help="slate (default): today's MLB inputs. grade: MLB finals. nhl: today's NHL inputs. nhl-grade: NHL finals. "
                         "nhl-ledger: every NHL final this season, measured against the sheet's assumptions. "
                         "nba: today's NBA inputs (ratings, pace, rest, who is out, the context lines). nba-grade: NBA finals with the half-time score. "
                         "nba-early: TOMORROW's totals, run in the evening: the simulation's plain total against the number the scoreboard's book shows tonight (free). "
                         "nba-ledger: every NBA final of a season with quarters, pace and every player's minutes (--season 2024-25 for a past season). "
                         "nba-gap-retest: the team-total gap rule held against three numbers, from the ledger, the period lines and the lines history in the folder (no credit spent). "
                         "odds: today's lines, prices, openers, the sharp line, the alternates and every book's price from The Odds API (needs odds_key.txt). "
                         "odds-history: a past season's lines at two moments a day, for the backtest's openers (paid plans; asks before it spends). "
                         "splits: the share of the bets and of the money on today's games from DraftKings' open page, into splits-log.json, and the day's basketball counts as splits-DATE.json for the sheet's Load slate (free; the odds run reads the page too and its own file carries the counts).")
    ap.add_argument("--books", help="odds only: the books to read, first one carded, pinnacle never carded, e.g. fanatics,betmgm,draftkings,pinnacle (default: %s)" % ",".join(ODDS_BOOKS))
    ap.add_argument("--sports", help="odds only: which sports, e.g. NHL,MLB (default: MLB,NHL; odds-history: NHL)")
    ap.add_argument("--sport", help="odds-periods: NBA (default) or NHL; hockey pulls the first-period total and the team totals at the close.")
    ap.add_argument("--date", help="YYYY-MM-DD. Default: today for slate, yesterday for grade.")
    ap.add_argument("--season", help="nhl-ledger, nba-ledger and odds-history: a past season to pull in full, e.g. 20252026 or 2024-25 (for the backtest).")
    ap.add_argument("--from", dest="start", help="odds-history: the first date to pull, YYYY-MM-DD (with --to; else the season's dates).")
    ap.add_argument("--to", dest="end", help="odds-history: the last date to pull, YYYY-MM-DD.")
    ap.add_argument("--times", help="odds-history: the UTC snapshot times a day, e.g. 16:00,23:30 (the hockey default; the NBA's is 22:30 alone); +02:30 means the next day's 02:30.")
    ap.add_argument("--markets", help="odds-history: the markets to pull, e.g. totals or totals,h2h (default totals; the NBA's default h2h; each is 10 credits a snapshot).")
    ap.add_argument("--yes", action="store_true", help="odds-history and odds-periods: pull without asking first.")
    ap.add_argument("--minutes", type=int, default=ODDS_PERIODS_MINUTES, help="odds-periods: the snapshot this many minutes before tip (default %d, the close)." % ODDS_PERIODS_MINUTES)
    ap.add_argument("--keep", type=int, default=ODDS_HISTORY_KEEP, help="odds-history: stop when this many credits are left for the nightly runs (default %d)." % ODDS_HISTORY_KEEP)
    ap.add_argument("--detail", action="store_true", help="nhl-ledger only: also fetch each game's box score and game page for the starters, their lines, power-play goals and penalties (two calls a game; about 40 minutes a season).")
    ap.add_argument("--refs", action="store_true", help="nhl-ledger only: also fetch each game's side panel for the referees, linesmen and scratches (one call a game; about 20 minutes a season).")
    ap.add_argument("--no-ledger", action="store_true", help="nba and nba-props: do not bring this season's ledger up to date first (they do by default, 25 Oct 2026).")
    ap.add_argument("--runs", type=int, default=NBA_SIM_RUNS, help="nba and nba-props: how many times the simulation plays each game (default %d; 0 turns it off)." % NBA_SIM_RUNS)
    ap.add_argument("--close", action="store_true", help="nba-props: the closing-line run (6 Nov 2026), a few minutes before the first tip: writes nba-props-close-DATE.json, which the page attaches to the morning's props and grades every pick against.")
    ap.add_argument("--out", default=".", help="folder to write into (default: where you run it)")
    ap.add_argument("--selftest", action="store_true", help="run the offline checks and exit")
    ap.add_argument("--quiet", action="store_true", help="print only the final line")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if sys.version_info < (3, 7):
        print("This needs Python 3.7 or newer; you have %s." % sys.version.split()[0])
        return 2
    today = dt.date.today()
    if a.date:
        try:
            date_iso = dt.date.fromisoformat(a.date).isoformat()
        except ValueError:
            print("--date must look like 2026-09-28")
            return 2
    else:
        date_iso = nba_early_date(dt.datetime.now()) if a.mode == "nba-early" else default_date(a.mode, today)
    lines = []

    def log(s):
        if not a.quiet:
            print(s)
        lines.append(s)
    try:
        if a.mode == "grade":
            path = make_grade(date_iso, a.out, log)
        elif a.mode == "nhl":
            path = make_nhl_slate(date_iso, a.out, log)
        elif a.mode == "nhl-grade":
            path = make_nhl_grade(date_iso, a.out, log)
        elif a.mode == "nhl-ledger":
            path = make_nhl_ledger(date_iso, a.out, log, a.season, a.detail, a.refs)
        elif a.mode == "nba-ledger":
            path = make_nba_ledger(date_iso, a.out, log, a.season)
        elif a.mode == "nba-pbp":
            path = make_nba_pbp(date_iso, a.out, log, a.season)
        elif a.mode == "nhl-pbp":
            path = make_nhl_pbp(date_iso, a.out, log, a.season)
        elif a.mode == "nhl-shots":
            path = make_nhl_shots(date_iso, a.out, log, a.season, force=True)
        elif a.mode == "nba":
            path = make_nba_slate(date_iso, a.out, log, topup=not a.no_ledger, sim_runs=max(0, a.runs))
        elif a.mode == "nba-early":
            path = make_nba_early(date_iso, a.out, log, topup=not a.no_ledger)
        elif a.mode == "nba-grade":
            path = make_nba_grade(date_iso, a.out, log)
        elif a.mode == "nba-props":
            path = make_nba_props(date_iso, a.out, log, topup=not a.no_ledger, sim_runs=max(0, a.runs), close=a.close)
        elif a.mode == "nba-gap-retest":
            path = make_nba_gap_retest(a.out, log, a.season)
        elif a.mode == "odds":
            sports = tuple(s.strip().upper() for s in a.sports.split(",") if s.strip()) if a.sports else ("MLB", "NHL", "NBA")
            path = make_odds(date_iso, a.out, log, a.books, sports)
        elif a.mode == "splits":
            sports = tuple(s.strip().upper() for s in a.sports.split(",") if s.strip()) if a.sports else ("NBA", "NHL")
            path = make_splits(date_iso, a.out, log, sports, sheet=True)
        elif a.mode == "odds-history":
            sports = tuple(s.strip().upper() for s in a.sports.split(",") if s.strip()) if a.sports else ("NHL",)
            path = make_odds_history(a.out, log, a.books, sports, a.season, a.start, a.end, a.times, a.markets, a.yes, a.keep)
        elif a.mode == "odds-periods":
            if not a.season:
                raise RuntimeError("odds-periods needs --season (e.g. 2025-26)")
            path = make_odds_periods(a.out, log, a.season, a.markets if a.markets and "," in a.markets or (a.markets or "").startswith(("totals_", "team_", "spreads_")) else None, a.books, a.minutes, a.yes, a.keep,
                                     sport=(a.sport or "NBA").upper())
        else:
            path = make_slate(date_iso, a.out, log)
    except Exception as e:  # noqa: BLE001
        print("Stopped: %s" % e)
        print("If this says a name could not be resolved, the computer is offline or the site is blocked.")
        return 1
    if a.quiet:
        print(lines[-1] if lines else path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
