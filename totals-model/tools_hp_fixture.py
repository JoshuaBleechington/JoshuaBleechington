"""The harness's fixture for the apps' own numbers (29 Nov 2026): two toy games of props as the props run writes them, every app's line and
two prices on each, and what Python's own arithmetic makes of the night two ways, for the page's JavaScript to be held to
(tools_check_callsheet3_page.js):

  the rule from 29 Nov 2026: a ticket's leg is priced at the apps' own number (the middle of every app that posts the leg's line, each with
    the vig out); a game's four likeliest by the sheet, none priced -200 or shorter on the card; each pair at the app that asks least
    against that chance, an app where a leg is priced -200 or shorter chosen only when every app is, and such a pair left off the list;
    the eight likeliest of the night; what the price takes is one less the chance times what the ticket pays, the fair price is one
    over the chance, and where the two prices multiplied are no shorter than fair the card says the app's own price decides;
  the rule before it: the sheet's own chances, every leg, the app with the best edge by the sheet.

Writes web/callsheet3-hp-fixture.json; run it again only when the rule changes.
    python3 tools_hp_fixture.py"""
import json, os, itertools, statistics
ROOT = os.path.dirname(os.path.abspath(__file__))
APPS = ["fanatics", "draftkings", "fanduel", "betmgm"]
FACTOR = {"same_club_overs": 0.95, "cross": 1.0, "same_man": 1.15, "same_man_pts_tpm": 1.5}
HEAVY = -200
def imp(a): return (-a) / ((-a) + 100) if a < 0 else 100 / (a + 100)
def dec(a): return 1 + (100 / -a if a < 0 else a / 100)
def american(d): return round((d - 1) * 100) if d >= 2 else -round(100 / (d - 1))
def r4(v): return round(v, 4)
# ---- the rows. (pid, name, team, home, market, line, side, the sheet's chance, the carded book, every app's [line, over, under], a ticket leg?, what he did)
LEGS = [
    ("A0", "Star One", "AAA", False, "pts", 24.5, "OVER", 0.60, "fanatics", {"fanatics": [24.5, -115, -105], "draftkings": [24.5, -110, -110], "fanduel": [25.5, -150, 120], "betmgm": [24.5, -118, -102], "pinnacle": [24.5, -112, -104]}, True, 30),   # FanDuel posts him a point higher: no part of his middle at 24.5
    ("A1", "Mate Two", "AAA", False, "reb", 6.5, "UNDER", 0.62, "fanatics", {"fanatics": [6.5, 100, -130], "draftkings": [6.5, -105, -125], "fanduel": [6.5, 105, -135], "betmgm": [6.5, -102, -128]}, False, 4),
    # at BetMGM his over is priced -210: that app's number still counts in the middle, and no pair is built there while another app will do
    ("H0", "Foe Three", "HHH", True, "ast", 5.5, "OVER", 0.61, "fanatics", {"fanatics": [5.5, -140, 110], "draftkings": [5.5, -135, 105], "fanduel": [5.5, -150, 120], "betmgm": [5.5, -210, 165]}, False, 3),
    # priced -200 or shorter everywhere: the sheet's likeliest leg of the game, and from 29 Nov no leg of a pair
    ("A4", "Big Four", "AAA", False, "reb", 9.5, "OVER", 0.70, "fanatics", {"fanatics": [9.5, -230, 180], "draftkings": [9.5, -220, 170], "fanduel": [9.5, -240, 185], "betmgm": [9.5, -225, 175]}, False, 12),
    ("A2", "Fifth Man", "AAA", False, "pts", 14.5, "OVER", 0.58, "fanatics", {"fanatics": [14.5, -112, -108], "draftkings": [14.5, -115, -105], "fanduel": [14.5, -120, 100], "betmgm": [14.5, 135, -165]}, False, 20),   # BetMGM far longer on his over: with Foe Three the two prices multiplied are longest there, where Foe Three is priced -210
]
FAR = [
    ("F1", "Far Man", "CHI", False, "pts", 14.5, "UNDER", 0.60, "fanatics", {"fanatics": [14.5, -105, -115]}, True, 12),
    ("F2", "Far Mate", "MIL", True, "reb", 9.5, "OVER", 0.55, "fanatics", {"fanatics": [9.5, -112, -108], "draftkings": [9.5, -115, -105]}, False, 11),
    # his points too: one man's two markets, whose two prices multiplied are longer than fair by the apps' own numbers (the measured 1.15), so the card says the app's own price decides
    ("F2", "Far Mate", "MIL", True, "pts", 11.5, "OVER", 0.56, "fanatics", {"fanatics": [11.5, -112, -108], "draftkings": [11.5, -105, -115]}, False, 14),
    # carded at an app the user does not bet (-150 there) and -200 or shorter at every one of the four: he passes the card's test, and every pair of his is left off
    ("F3", "Far Six", "MIL", True, "tpm", 1.5, "UNDER", 0.63, "espnbet", {"espnbet": [1.5, 120, -150], "fanatics": [1.5, 165, -205], "draftkings": [1.5, 170, -210], "fanduel": [1.5, 160, -200], "betmgm": [1.5, 165, -205]}, False, 3),
]
# a third game with one man, posted at DraftKings alone: the sheet reads his under a point under the far man's, the apps' own number reads it higher.
# The best-chance ticket is still the sheet's (his mate with the far man at Fanatics), not the one the apps' number would rank first
LONE = [
    ("L1", "Lone Man", "SAC", False, "reb", 8.5, "UNDER", 0.59, "draftkings", {"draftkings": [8.5, 100, -130]}, False, 6),
]
OV = lambda L: [L + 2, L - 2, L + 3, L - 1, L + 1, L + 2, L + 4, L - 3, L + 1, L + 2]   # four of his last five and seven of his last ten over the line
UN = lambda L: [L - 2, L + 2, L - 3, L + 1, L - 1, L - 2, L - 4, L + 3, L - 1, L - 2]
def row(l, opp):
    pid, name, team, home, mk, line, side, chance, book, books, leg, actual = l
    over = side == "OVER"; op, up = books[book][1], books[book][2]; price = op if over else up
    io, iu = imp(op), imp(up)
    x = {"pid": pid, "name": name, "team": team, "opp": opp, "home": home, "pos": "G", "mk": mk, "line": line, "op": op, "up": up, "book": book, "books": books,
         "proj": line + (1.5 if over else -1.5), "sd": 7.5 if mk == "pts" else 2.5, "pm": r4(chance + 0.05 if over else 1 - chance - 0.05), "pb": r4(io / (io + iu)), "p": r4(chance if over else 1 - chance), "push": 0,
         "side": side, "chance": chance, "price": price, "need": r4(imp(price)), "edge": r4(chance - imp(price)), "band": "LEAN" if chance - imp(price) > 0 else "no edge", "mins": 34.0, "rate36": 20.0,
         "base": line, "med": line + (1.5 if over else -1.5), "usg": 24, "sdf": 1, "why": ["a reason"], "starter": True, "start_src": "RotoWire's expected five",
         "log": [["2026-10-%d" % (20 + i), "OPP", i % 2, 32, v, ["won by 3"]] for i, v in enumerate(OV(line) if over else UN(line))] if leg else []}
    if leg: x["parts"] = [{"k": "pace", "t": "Pace", "eff": 0.4 if over else -0.4, "i": 0}, {"k": "dvp", "t": "Defence v position", "eff": 0.6 if over else -0.6, "i": 0}]
    return x
G1 = [row(l, "HHH" if l[2] == "AAA" else "AAA") for l in LEGS]
G2 = [row(l, "MIL" if l[2] == "CHI" else "CHI") for l in FAR]
G3 = [row(l, "PHX") for l in LONE]
GAME = {r["pid"]: "Aways @ Homes" for r in G1}; GAME.update({r["pid"]: "Bulls @ Bucks" for r in G2})
ACTUAL = {l[0] + "|" + l[4]: l[11] for l in LEGS + FAR + LONE}
def honest(r, line):
    """the side's chance at a line by the apps' own prices: the middle of every app the row keeps on that line, each with the vig out"""
    ds = []
    for app, v in r["books"].items():
        if abs(v[0] - line) > 1e-9: continue
        io, iu = imp(v[1]), imp(v[2]); ds.append(io / (io + iu) if r["side"] == "OVER" else iu / (io + iu))
    return statistics.median(ds) if ds else None
def leg_at(r, app):
    v = r["books"].get(app)
    if not v: return None
    return {"app": app, "line": v[0], "price": v[1] if r["side"] == "OVER" else v[2], "chance": r["chance"], "hon": honest(r, v[0])}   # every app posts the carded line here, so the sheet's chance there is the card's
def kind_of(a, b):
    if a["pid"] == b["pid"]: return "same_man_pts_tpm" if {a["mk"], b["mk"]} == {"pts", "tpm"} else "same_man"
    return "same_club_overs" if (a["team"] == b["team"] and a["side"] == "OVER" and b["side"] == "OVER") else "cross"
def take_words(k): return "the price takes %d%%" % int(k * 100 + 0.5) if k > 0.005 else "the app's own price decides"
def pairs(rule):
    out = []
    for rows in (G1, G2):
        cand = [r for r in rows if r["chance"] >= 0.52 and not (rule == "honest" and r["price"] <= HEAVY)]
        legs = sorted(cand, key=lambda r: -r["chance"])[:4]
        for a, b in itertools.combinations(legs, 2):
            if b["chance"] > a["chance"]: a, b = b, a
            k = kind_of(a, b); best = None
            for app in APPS:
                la, lb = leg_at(a, app), leg_at(b, app)
                if not la or not lb: continue
                ca, cb = (la["hon"], lb["hon"]) if rule == "honest" else (la["chance"], lb["chance"])
                ch = min(ca, cb, ca * cb * FACTOR[k]); d = dec(la["price"]) * dec(lb["price"])
                t = {"a": a["pid"] + "|" + a["mk"], "b": b["pid"] + "|" + b["mk"], "names": [a["name"], b["name"]], "game": GAME[a["pid"]], "app": app, "kind": k, "chance": ch, "dec": d, "need": 1 / d, "price": american(d),
                     "legs": [ca, cb], "sheetLegs": [la["chance"], lb["chance"]], "prices": [la["price"], lb["price"]], "sheet": min(la["chance"], lb["chance"], la["chance"] * lb["chance"] * FACTOR[k]),
                     "heavy": la["price"] <= HEAVY or lb["price"] <= HEAVY}
                hv = 1 if (rule == "honest" and t["heavy"]) else 0; bh = 1 if (best and rule == "honest" and best["heavy"]) else 0
                if best is None or hv < bh or (hv == bh and (t["chance"] - t["need"]) > (best["chance"] - best["need"]) + 1e-9): best = t
            if best is None or (rule == "honest" and best["heavy"]): continue
            best["take"] = 1 - best["chance"] * best["dec"]; best["words"] = take_words(best["take"]) if rule == "honest" else ("the price agrees" if best["chance"] >= best["need"] else "the price asks more")
            best["fair"] = american(1 / best["chance"])
            # every app's ticket here is read at the carded lines but the star's at FanDuel, which is never the app chosen: so the sheet's chance of a chosen leg is the card's
            assert all(abs(r["books"][best["app"]][0] - r["line"]) < 1e-9 for r in (a, b)), (best["names"], best["app"])
            ra = [ACTUAL[p] for p in (best["a"], best["b"])]
            won = all((x > r["line"]) == (r["side"] == "OVER") for x, r in zip(ra, (a, b)))
            best["res"] = "win" if won else "loss"; best["units"] = best["dec"] - 1 if won else -1.0
            out.append(best)
    out.sort(key=lambda t: (-t["chance"], t["need"]))
    return out[:8]
def ticket(a, b, app, rule):
    la, lb = leg_at(a, app), leg_at(b, app); d = dec(la["price"]) * dec(lb["price"])
    ca, cb = (la["hon"], lb["hon"]) if rule == "honest" else (la["chance"], lb["chance"])
    ch = min(ca, cb, ca * cb); ra = [ACTUAL[a["pid"] + "|" + a["mk"]], ACTUAL[b["pid"] + "|" + b["mk"]]]
    won = all((x > r["line"]) == (r["side"] == "OVER") for x, r in zip(ra, (a, b)))
    return {"names": [a["name"], b["name"]], "app": app, "chance": ch, "sheet": min(la["chance"], lb["chance"], la["chance"] * lb["chance"]), "legs": [ca, cb], "sheetLegs": [la["chance"], lb["chance"]], "prices": [la["price"], lb["price"]],
            "dec": d, "need": 1 / d, "price": american(d), "take": 1 - ch * d, "res": "win" if won else "loss", "units": d - 1 if won else -1.0}
by = {r["pid"] + "|" + r["mk"]: r for r in G1 + G2 + G3}
def box(ls, mins):   # a man's line of the night: his name, his minutes, points, rebounds, assists, threes (a market of his not on the card reads nought)
    out = {}
    for l in ls:
        x = out.setdefault(l[0], [l[1], mins, 0, 0, 0, 0]); x[2 + ("pts", "reb", "ast", "tpm").index(l[4])] = l[11]
    return out
hp, old = pairs("honest"), pairs("old")
out = {"note": "tools_hp_fixture.py: the apps' own numbers (29 Nov 2026). Do not edit by hand.", "g1": G1, "g2": G2, "g3": G3,
       "box": {"g1": box(LEGS, 34.0), "g2": box(FAR, 32.0), "g3": box(LONE, 30.0)},
       "honest": {"pairs": hp, "middle": {r["pid"] + "|" + r["mk"]: honest(r, r["line"]) for r in G1 + G2 + G3},
                  # the two tickets the lists make: the last-five rule's (the two men with a log) and the best-chance rule's (the two unders at 58% or better: an over in a game with a spread of six is no leg there)
                  "t3": ticket(by["A0|pts"], by["F1|pts"], "fanatics", "honest"), "t3c": ticket(by["A1|reb"], by["F1|pts"], "fanatics", "honest")},
       "old": {"pairs": old, "t3": ticket(by["A0|pts"], by["F1|pts"], "fanatics", "old"), "t3c": ticket(by["A1|reb"], by["F1|pts"], "fanatics", "old")}}
def rec(ts, sub=True):
    w = sum(1 for t in ts if t["res"] == "win"); r = {"w": w, "l": len(ts) - w, "says": sum(t["chance"] for t in ts) / len(ts) if ts else 0, "units": sum(t["units"] for t in ts)}
    if sub: r["man"] = rec([t for t in ts if t["kind"] in ("same_man", "same_man_pts_tpm")], False)   # one man's two markets among them
    return r
out["honest"]["record"] = rec(hp); out["old"]["record"] = rec(old)
p = os.path.join(ROOT, "web", "callsheet3-hp-fixture.json")
json.dump(out, open(p, "w", encoding="utf-8"), indent=1)
print("wrote", p)
for nm, ts in (("from 29 Nov", hp), ("before", old)):
    print(nm + ": %d pairs" % len(ts))
    for t in ts: print("   %-10s + %-10s at %-10s %-16s both %.4f (the sheet %.4f) fair %+d pays %+d (%.4f) needs %.4f  %s  %s" % (t["names"][0], t["names"][1], t["app"], t["kind"], t["chance"], t["sheet"], t["fair"], t["price"], t["dec"], t["need"], t["words"], t["res"]))
for nm in ("honest", "old"):
    for k in ("t3", "t3c"): t = out[nm][k]; print("   %s %s: %s + %s both %.4f (the sheet %.4f) pays %+d needs %.4f takes %.3f %s" % (nm, k, t["names"][0], t["names"][1], t["chance"], t["sheet"], t["price"], t["need"], t["take"], t["res"]))
print("records:", out["honest"]["record"], out["old"]["record"])
# the ticket the apps' number would rank first is not the sheet's: the lone man with his mate at DraftKings
alt = ticket(by["A1|reb"], by["L1|reb"], "draftkings", "honest"); t3c = out["honest"]["t3c"]
assert alt["chance"] > t3c["chance"] + 0.005 and alt["sheet"] < t3c["sheet"] - 0.005, (alt["chance"], t3c["chance"], alt["sheet"], t3c["sheet"])
out["honest"]["t3cOther"] = alt; json.dump(out, open(p, "w", encoding="utf-8"), indent=1)
print("the other best-chance ticket: by the apps %.4f against %.4f, by the sheet %.4f against %.4f" % (alt["chance"], t3c["chance"], alt["sheet"], t3c["sheet"]))
