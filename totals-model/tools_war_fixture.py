"""The harness's war-machine fixture (28 Nov 2026): one toy game through slate/nbawar.py (the self-test's two clubs), the game's
block and the props' reads as slate.py writes them, and what Python's own arithmetic makes of every pair of its five legs, for the
page's JavaScript to be held to (tools_check_callsheet3_page.js). Writes web/callsheet3-war-fixture.json; run it again only when
nbawar.py's card changes shape.
    python3 tools_war_fixture.py"""
import sys, json, math, os
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "slate"))
import nbawar
def wman(tag, i, st, mn, pts, reb, ast, tpm, fill=False):
    return {"id": "%s%d" % (tag, i), "n": "%s man %d" % (tag, i), "st": st, "min": mn, "pts": pts, "reb": reb, "ast": ast, "tpm": tpm, "fill": fill}
def wclub(tag):
    return [wman(tag, 0, True, 35, 27.0, 6.0, 7.0, 3.0), wman(tag, 1, True, 33, 19.0, 5.0, 4.0, 2.2), wman(tag, 2, True, 31, 15.0, 8.5, 2.5, 1.2), wman(tag, 3, True, 30, 12.0, 4.5, 3.0, 1.8),
            wman(tag, 4, True, 27, 10.0, 9.0, 1.5, 0.3), wman(tag, 5, False, 24, 11.0, 3.5, 3.0, 1.5), wman(tag, 6, False, 20, 8.0, 3.0, 1.5, 1.0),
            wman(tag, 7, False, 17, 6.0, 3.0, 1.2, 0.7, True), wman(tag, 8, False, 13, 4.5, 2.5, 0.8, 0.5, True), wman(tag, 9, False, 10, 3.0, 2.0, 0.6, 0.3, True)]
ws = nbawar.war_setup(nbawar.plain_setup("AAA", "HHH"), wclub("A"), wclub("H"), seed=11, lines=(112.0, 118.0))
nbawar.war_tune(ws, seed=12); run = nbawar.war_run(ws, n=3000, seed=13)
# the overs are priced outside -110 to -101, which the lists leave off from 15 Nov 2026
legs = [("A0", "pts", 26.5, 27.0, "OVER", 0.60, -115), ("A0", "reb", 6.5, 6.0, "UNDER", 0.59, -120), ("A1", "pts", 18.5, 19.0, "OVER", 0.58, -115), ("H0", "pra", 39.5, 40.0, "OVER", 0.57, -115), ("A0", "pra", 39.5, 40.0, "OVER", 0.53, -115),
        # a big man, most of whose night is rebounds: his combination is weighed by HIS spreads, which are not the star's
        ("A4", "reb", 8.5, 9.0, "OVER", 0.56, -115), ("A4", "pra", 20.5, 20.5, "OVER", 0.54, -115)]
card = nbawar.war_card(ws, run, [{"pid": l[0], "mk": l[1], "line": l[2], "proj": l[3]} for l in legs])
g = card["game"]; T = nbawar.unpack_ties(g["ties"])
out = {"game": g, "rows": [dict(r, pid=l[0], mk=l[1], line=l[2], proj=l[3], side=l[4], chance=l[5], price=l[6]) for l, r in zip(legs, card["rows"])]}
def pairs_of(game, ties, idx):
    """Every pair of the legs in idx by Python's own arithmetic: the tie off the game's table, the two chances joined at it, two overs on one club 0.95 on top."""
    rows = []
    for x, i in enumerate(idx):
        for j in idx[x + 1:]:
            a, b = legs[i], legs[j]
            if a[0] == b[0] and a[1] == b[1]: continue
            tie = nbawar.tie(game, a[0], a[1], b[0], b[1], ties); same = a[4] == b[4]
            joined = nbawar.both(a[5], b[5], tie, same)
            overs = (a[0][0] == b[0][0] and a[0] != b[0] and a[4] == b[4] == "OVER")
            chance = min(a[5], b[5], joined * (0.95 if overs else 1.0))
            rows.append({"a": [a[0], a[1], a[4]], "b": [b[0], b[1], b[4]], "tie": round(tie, 6), "same": same, "joined": round(joined, 6), "overs": overs, "chance": round(chance, 6), "product": round(a[5] * b[5], 6), "f": round(chance / (a[5] * b[5]), 6)})
    return rows
out["pairs"] = pairs_of(g, T, list(range(len(legs))))
# the same game under a table with no tie between any two base lines ("gA" is zero to the table's grain): what is left is what a
# combination shares with its own parts, which no table can take away
flat = dict(g, ties="gA" * (len(g["ties"]) // 2))
out["flat"] = pairs_of(flat, nbawar.unpack_ties(flat["ties"]), [0, 1, 2, 4])
# a three-leg ticket: two overs of this game (two teammates) and a leg at 60% in another game: the two joined at their tie,
# their measured 0.95 on top, the third multiplied in
a, b, third = legs[0], legs[2], 0.60
tie = nbawar.tie(g, a[0], a[1], b[0], b[1], T); joined = nbawar.both(a[5], b[5], tie, True); f = joined / (a[5] * b[5]) * 0.95
out["ticket"] = {"a": [a[0], a[1], a[4]], "b": [b[0], b[1], b[4]], "third": third, "tie": round(tie, 6), "f": round(f, 6), "chance": round(min(a[5], b[5], third, a[5] * b[5] * third * f), 6),
                 "product": round(a[5] * b[5] * third, 6), "old": round(a[5] * b[5] * third * 0.95, 6)}
path = os.path.join(ROOT, "web", "callsheet3-war-fixture.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("wrote %s: %d men, %d legs, %d pairs, %d under a flat table, a ticket at %.4f" % (path, len(g["men"]), len(out["rows"]), len(out["pairs"]), len(out["flat"]), out["ticket"]["chance"]))
