"""The harness's fixture for the prices that beat the sharp book (30 Nov 2026): two toy games of props as the props run writes them,
every app's line and two prices on each and Pinnacle's on most, and what Python's own arithmetic makes of the night, for the page's
JavaScript to be held to (tools_check_callsheet3_page.js):

  the rule: a price at one of the four apps (Fanatics, DraftKings, FanDuel, BetMGM, in that order), on the line Pinnacle posts, on a
    prop the sheet projects, whose edge by Pinnacle's two prices with the vig out (the fair chance times what the price pays, less
    one) is 1% of a unit or more; none priced -200 or shorter; one a man a night, his best, the first met on a tie (the rows in the
    file's order, the apps in theirs, the over before the under); the largest edge first;
  a card: what the price gives, Pinnacle's number, what the price needs, the price at which the bet is level (one over the fair chance);
  the record: each listed price graded on its own side and line at the price listed, a push and a man who did not play apart;
  a second run of the night that moves one price and drops one line, for a mark kept at the price it was made at.

Writes web/callsheet3-px-fixture.json; run it again only when the rule changes.
    python3 tools_px_fixture.py"""
import json, os, statistics
ROOT = os.path.dirname(os.path.abspath(__file__))
APPS = ["fanatics", "draftkings", "fanduel", "betmgm"]
NAME = {"fanatics": "Fanatics", "draftkings": "DraftKings", "fanduel": "FanDuel", "betmgm": "BetMGM", "pinnacle": "Pinnacle"}
LABEL = {"pts": "points", "reb": "rebounds", "ast": "assists", "tpm": "threes"}
SHARP, BAR, HEAVY = "pinnacle", 0.01, -200
def imp(a): return (-a) / ((-a) + 100) if a < 0 else 100 / (a + 100)
def dec(a): return 1 + (100 / -a if a < 0 else a / 100)
def american(d): return int((d - 1) * 100 + 0.5) if d >= 2 else -int(100 / (d - 1) + 0.5)
def r4(v): return round(v, 4)
def sg(v): return ("+" if v >= 0 else "") + "%d" % v
# ---- the rows: (pid, name, team, home, market, the carded line, the sheet's side, the sheet's chance, the carded book, every book's [line, over, under], the band, what he did)
G1 = [
    # the price that beats Pinnacle is the OVER at DraftKings (+100), and the sheet's own pick is the under: the list goes by the price, not the sheet
    ("A1", "Ace One", "AAA", False, "pts", 24.5, "UNDER", 0.56, "fanatics", {"fanatics": [24.5, -115, -105], "draftkings": [24.5, 100, -120], "fanduel": [25.5, -150, 120], "betmgm": [24.5, -118, 104], "pinnacle": [24.5, -112, -104]}, "LEAN", 30),
    # one man, two markets with a price that beats the number: his best is listed (the assists at BetMGM), the other is not
    ("A2", "Bee Two", "AAA", False, "reb", 6.5, "UNDER", 0.60, "fanatics", {"fanatics": [6.5, 105, -105], "draftkings": [6.5, -102, -118], "pinnacle": [6.5, 100, -122]}, "BET", 9),
    ("A2", "Bee Two", "AAA", False, "ast", 4.5, "OVER", 0.57, "betmgm", {"betmgm": [4.5, -105, -115], "fanduel": [4.5, -110, -110], "pinnacle": [4.5, -130, 106]}, "LEAN", 6),
    # the best price on him gives 0.7%: under the bar, not listed
    ("H3", "Cee Three", "HHH", True, "tpm", 2.5, "UNDER", 0.59, "fanduel", {"fanduel": [2.5, 110, -130], "draftkings": [2.5, 115, -140], "pinnacle": [2.5, 120, -150]}, "LEAN", 2),
    ("H4", "Dee Four", "HHH", True, "pts", 18.5, "OVER", 0.52, "fanatics", {"fanatics": [18.5, 110, -135], "betmgm": [18.5, 105, -128], "pinnacle": [18.5, 120, -150]}, "LEAN", 18),
    # her only price over the bar is -200: left out
    ("H5", "Eve Five", "HHH", True, "reb", 10.5, "OVER", 0.70, "fanatics", {"fanatics": [10.5, -200, 160], "draftkings": [10.5, -240, 190], "pinnacle": [10.5, -260, 200]}, "no edge", 12),
    # -199 is longer than -200: listed
    ("A6", "Fay Six", "AAA", False, "reb", 8.5, "OVER", 0.69, "draftkings", {"draftkings": [8.5, -199, 160], "pinnacle": [8.5, -255, 195]}, "LEAN", 9),
]
G2 = [
    # no projection: a price that beats the number by 5%, and no card (the sheet does not project the prop)
    ("C7", "Gus Seven", "CHI", False, "pts", 12.5, None, None, "draftkings", {"draftkings": [12.5, 110, -135], "pinnacle": [12.5, -110, -110]}, None, 14),
    # every app on another line than Pinnacle: no number to hold a price against
    ("C8", "Hal Eight", "CHI", False, "ast", 5.5, "OVER", 0.56, "fanatics", {"fanatics": [5.5, -120, 100], "draftkings": [5.5, -125, 100], "pinnacle": [6.5, 120, -150]}, "LEAN", 7),
    # Pinnacle does not post him
    ("M9", "Ivy Nine", "MIL", True, "pts", 20.5, "UNDER", 0.55, "draftkings", {"fanatics": [20.5, -110, -110], "draftkings": [20.5, 105, -125]}, "no edge", 19),
    # the same price at two apps: the first in the apps' order has it (DraftKings before BetMGM)
    ("M10", "Jay Ten", "MIL", True, "tpm", 1.5, "OVER", 0.55, "draftkings", {"draftkings": [1.5, 100, -122], "fanduel": [1.5, -102, -120], "betmgm": [1.5, 100, -125], "pinnacle": [1.5, -120, 100]}, "LEAN", 1),
    # a whole line he lands on: a push
    ("M11", "Kit Eleven", "MIL", True, "reb", 8, "OVER", 0.51, "fanatics", {"fanatics": [8, 104, -125], "pinnacle": [8, -110, -110]}, "LEAN", 8),
    # listed, and he does not play: void
    ("C12", "Lou Twelve", "CHI", False, "pts", 15.5, "UNDER", 0.54, "fanduel", {"fanduel": [15.5, -120, 102], "pinnacle": [15.5, -105, -115]}, "LEAN", None),
]
GAME = {"g1": "Aways @ Homes", "g2": "Bulls @ Bucks"}
OV = lambda L: [L + 2, L - 2, L + 3, L - 1, L + 1, L + 2, L + 4, L - 3, L + 1, L + 2]
UN = lambda L: [L - 2, L + 2, L - 3, L + 1, L - 1, L - 2, L - 4, L + 3, L - 1, L - 2]
def row(l, opp):
    pid, name, team, home, mk, line, side, chance, book, books, band, actual = l
    op, up = books[book][1], books[book][2]
    x = {"pid": pid, "name": name, "team": team, "opp": opp, "home": home, "pos": "G", "mk": mk, "line": line, "op": op, "up": up, "book": book, "books": books}
    if side is None:
        x.update({"why": ["no history to project from (under 60 minutes with the stat in the ledgers)"], "log": [], "parts": []}); return x
    over = side == "OVER"; price = op if over else up; io, iu = imp(op), imp(up)
    x.update({"proj": line + (1.5 if over else -1.5), "sd": 7.5 if mk == "pts" else 2.5, "pm": r4(chance + 0.05 if over else 1 - chance - 0.05), "pb": r4(io / (io + iu)), "p": r4(chance if over else 1 - chance), "push": 0,
              "side": side, "chance": chance, "price": price, "need": r4(imp(price)), "edge": r4(chance - imp(price)), "band": band, "mins": 34.0, "rate36": 20.0,
              "base": line, "med": line + (1.5 if over else -1.5), "usg": 24, "sdf": 1, "why": ["a reason"], "starter": True, "start_src": "RotoWire's expected five",
              "log": [["2026-10-%d" % (20 + i), "OPP", i % 2, 32, v, ["won by 3"]] for i, v in enumerate(OV(line) if over else UN(line))], "parts": []})
    return x
R1 = [row(l, "HHH" if l[2] == "AAA" else "AAA") for l in G1]
R2 = [row(l, "MIL" if l[2] == "CHI" else "CHI") for l in G2]
ACTUAL = {l[0] + "|" + l[4]: l[11] for l in G1 + G2}
def fair_at(books, line, side):
    q = books.get(SHARP)
    if not q or abs(q[0] - line) > 1e-9: return None
    io, iu = imp(q[1]), imp(q[2]); return io / (io + iu) if side == "OVER" else iu / (io + iu)
def quotes(r):
    out = []
    for app in APPS:
        v = r["books"].get(app)
        if not v: continue
        for side, price in (("OVER", v[1]), ("UNDER", v[2])):
            f = fair_at(r["books"], v[0], side)
            if f is None: continue
            out.append({"pid": r["pid"], "name": r["name"], "mk": r["mk"], "side": side, "app": app, "line": v[0], "price": price, "fair": f, "need": imp(price), "edge": f * dec(price) - 1})
    return out
def price_list(rows, game_of):
    best, order = {}, []
    for r in rows:
        if r.get("p") is None: continue
        for q in quotes(r):
            if q["edge"] < BAR or q["price"] <= HEAVY: continue
            k = r["pid"]
            if k not in best: best[k] = q; order.append(k)
            elif q["edge"] > best[k]["edge"] + 1e-12: best[k] = q
    out = [best[k] for k in order]
    for i, q in enumerate(out): q["n0"] = i
    out.sort(key=lambda q: (-q["edge"], q["n0"]))
    for i, q in enumerate(out):
        pin = next(r for r in rows if r["pid"] == q["pid"] and r["mk"] == q["mk"])["books"][SHARP]
        act = ACTUAL[q["pid"] + "|" + q["mk"]]
        q["res"] = "void" if act is None else "push" if act == q["line"] else ("win" if (act > q["line"]) == (q["side"] == "OVER") else "loss")
        q["units"] = dec(q["price"]) - 1 if q["res"] == "win" else -1.0 if q["res"] == "loss" else 0.0
        q["game"] = game_of[q["pid"]]
        q["level"] = american(1 / q["fair"])
        q["card"] = {"n1": "#%d · %s · gives %.1f%%" % (i + 1, NAME[q["app"]], 100 * q["edge"]),
                     "n2": "%s %s %s %s" % (q["name"], q["side"], ("%g" % q["line"]), LABEL[q["mk"]]),
                     "n3": "%.1f%% by Pinnacle's number · %s needs %.1f%% · level at %s" % (100 * q["fair"], sg(q["price"]), 100 * q["need"], sg(q["level"])),
                     "n4": "%s · Pinnacle %s / %s on %g" % (q["game"], sg(pin[1]), sg(pin[2]), pin[0])}
        q["phone"] = {"p": "%s %s %g %s at %s" % (q["name"], q["side"], q["line"], LABEL[q["mk"]], NAME[q["app"]]), "c": round(q["fair"] * 1000) / 10, "pr": q["price"], "gv": round(q["edge"] * 1000) / 10,
                      "m": "level at %s by Pinnacle's number" % sg(q["level"]), "g": q["game"]}
    return out
def record(lst):
    s = {"n": 0, "w": 0, "l": 0, "p": 0, "v": 0, "says": 0.0, "units": 0.0, "edge": 0.0}
    for q in lst:
        if q["res"] == "void": s["v"] += 1; continue
        if q["res"] == "push": s["p"] += 1; continue
        s["n"] += 1; s["says"] += q["fair"]; s["edge"] += q["edge"]; s["units"] += q["units"]
        s["w" if q["res"] == "win" else "l"] += 1
    return s
def honest(r):
    ds = []
    for app, v in r["books"].items():
        if abs(v[0] - r["line"]) > 1e-9: continue
        io, iu = imp(v[1]), imp(v[2]); ds.append(io / (io + iu) if r["side"] == "OVER" else iu / (io + iu))
    return statistics.median(ds) if ds else None
def fair_line(r):   # the line on a card of the sheet's own: what its price takes by the apps' own prices, and by Pinnacle's number where it posts the carded line
    h = honest(r); d = dec(r["price"]); k = 1 - h * d; s = fair_at(r["books"], r["line"], r["side"])
    out = "By the apps' own prices %.1f%%: %s" % (100 * h, "the price takes %.1f%%" % (100 * k) if k > 0.0005 else "the price takes nothing")
    if s is not None:
        ks = 1 - s * d
        out += " · by Pinnacle's number %.1f%%: %s" % (100 * s, "takes %.1f%%" % (100 * ks) if ks > 0.0005 else "level" if ks >= -0.0005 else "gives %.1f%%" % (-100 * ks) + (" (priced -200 or shorter: not listed)" if r["price"] <= HEAVY else ""))
    return out
def panel(r):   # the prop's own panel: each app against Pinnacle's number
    q = r["books"].get(SHARP)
    if not q: return None
    io, iu = imp(q[1]), imp(q[2]); fo = io / (io + iu); rows = []
    for app in APPS:
        v = r["books"].get(app)
        if not v: continue
        if abs(v[0] - q[0]) > 1e-9: rows.append("%s %g another line: Pinnacle has no number on it" % (NAME[app], v[0])); continue
        cell = lambda price, f: "%s · %s %.1f%%" % (sg(price), "gives" if f * dec(price) - 1 >= 0 else "takes", 100 * abs(f * dec(price) - 1))
        rows.append("%s %g %s %s" % (NAME[app], v[0], cell(v[1], fo), cell(v[2], 1 - fo)))
    pos = sum(1 for app in APPS for v in [r["books"].get(app)] if v and abs(v[0] - q[0]) < 1e-9 for price, f in ((v[1], fo), (v[2], 1 - fo)) if f * dec(price) - 1 >= BAR)
    neg = sum(1 for app in APPS for v in [r["books"].get(app)] if v and abs(v[0] - q[0]) < 1e-9 for price, f in ((v[1], fo), (v[2], 1 - fo)) if f * dec(price) - 1 < 0)
    return {"head": "The price against the sharp book · Pinnacle %g at %s / %s: the over %.1f%% with the vig out (level at %s), the under %.1f%% (level at %s)" % (q[0], sg(q[1]), sg(q[2]), 100 * fo, sg(american(1 / fo)), 100 * (1 - fo), sg(american(1 / (1 - fo)))),
            "rows": rows, "pos": pos, "neg": neg}
game_of = {r["pid"]: GAME["g1"] for r in R1}; game_of.update({r["pid"]: GAME["g2"] for r in R2})
LIST = price_list(R1 + R2, game_of)
def box(ls, mins):
    out = {}
    for l in ls:
        if l[11] is None: continue   # he did not play: no line in the box
        e = out.setdefault(l[0], [l[1], mins, 0, 0, 0, 0]); e[2 + ["pts", "reb", "ast", "tpm"].index(l[4])] = l[11]
    return out
# ---- a second run of the night: DraftKings moves Ace One's over from +100 to -108 (the price no longer beats the number), and a third in which it moves him to another line
def rerun(rows, pid, mk, app, quote):
    out = json.loads(json.dumps(rows))
    for r in out:
        if r["pid"] == pid and r["mk"] == mk: r["books"][app] = quote
    return out
R1b = rerun(R1, "A1", "pts", "draftkings", [24.5, -108, -112]); R1c = rerun(R1, "A1", "pts", "draftkings", [25.5, 120, -150])
LISTb = price_list(R1b + R2, game_of); LISTc = price_list(R1c + R2, game_of)
sheet_rows = [r for r in R1 + R2 if r.get("p") is not None]
out = {"note": "tools_px_fixture.py: the prices that beat the sharp book (30 Nov 2026); the page is held to these numbers",
       "g1": R1, "g2": R2, "g1b": R1b, "g1c": R1c, "box": {"g1": box(G1, 34.0), "g2": box(G2, 32.0)},
       "list": LIST, "listb": [q["card"]["n2"] + " at " + q["app"] for q in LISTb], "listc": [q["card"]["n2"] + " at " + q["app"] for q in LISTc],
       "record": record(LIST),
       "fair": {r["pid"] + "|" + r["mk"]: fair_line(r) for r in sheet_rows},
       "fairGreen": {r["pid"] + "|" + r["mk"]: bool(fair_at(r["books"], r["line"], r["side"]) is not None and fair_at(r["books"], r["line"], r["side"]) * dec(r["price"]) - 1 >= BAR and r["price"] > HEAVY) for r in sheet_rows},
       "panel": {r["pid"] + "|" + r["mk"]: panel(r) for r in R1 + R2},
       "sharpRows": sum(1 for r in sheet_rows if r["books"].get(SHARP)),
       "sheet": {"bet": [r["name"] for r in sheet_rows if r["band"] == "BET" and r["edge"] > 0], "picks": sum(1 for r in sheet_rows if r["edge"] > 0)}}
json.dump(out, open(os.path.join(ROOT, "web", "callsheet3-px-fixture.json"), "w"), indent=1)
print("the list (%d):" % len(LIST))
for q in LIST: print("   %-44s %-11s %+5d  fair %.4f  edge %+.2f%%  level %+d  %s %+.3f" % (q["card"]["n2"], q["app"], q["price"], q["fair"], 100 * q["edge"], q["level"], q["res"], q["units"]))
print("after the second run:", out["listb"]); print("after the third:", out["listc"])
print("record:", out["record"]); print("sheet:", out["sheet"], "rows with Pinnacle's line and a projection:", out["sharpRows"])
for k, v in out["fair"].items(): print("   ", k, "::", v)
