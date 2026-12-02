  /* ===== NBA BLOCK. Ported from totals/nba.py; web/callsheet3-cases.json is
     replayed through this page against the package on every change. It sits
     after Call Sheet #1's engine block and the NHL block and changes nothing
     inside them: the point distribution is registered by reassigning splitFor
     again, the plausibility windows are added to PLAUSIBLE, and the team table
     gets an NBA page. Built 15 Oct 2026 from two seasons of the user's ledger
     against KillerSports' closes (NBA.md): the sides are priced and shown,
     the total carries a faded ratings lean and two stage deltas, both tagged,
     and the first half anchors on its own market. ===== */
  var NBA = {
    /* measured 15 Oct 2026 on 2,449 closes, the 2024-25 and 2025-26 ledgers (totals/nba.py has each figure's story) */
    POINTS: 228.8,          // a game, both teams, at the close
    TOTAL_SD: 18.0,         // the total's residual on the close, flat across levels
    MARGIN_SD: 12.5,        // a normal margin at 12.5 fits the spread's home win rate (13.7 raw overstates the dog)
    HALF_SHARE: 0.5036, HALF_SD: 11.9,   // the first half's share of regulation points, the same at every level; the half's spread on half the close
    HOME_COURT: 1.7, OT: 0.047, PACE: 101.5,
    FADE: -0.25, SHRINK_K: 20, FADE_UNTIL: 50, MIN_GAMES: 10,   // the ratings projection, faded and tagged: -0.22 a point of lean under 50 games (t -2.6), null after
    DEADLINE_DELTA: 1.0, LAST_TWO_WEEKS_DELTA: 2.0,              // the stage of the season, tagged: +1.36 after the deadline (t 2.3), +2.25 in the last fortnight (t 1.8)
    SEASON: { deadline: "2027-02-04", last_two_weeks: "2027-03-29", end: "2027-04-11" },   // A PRIORI for 2026-27 until the league publishes
    REGULAR_MPG: 20,
    EARLY_SIDE_GAMES: 30, EARLY_SIDE_LEAN: 4,   // the WNBA card's pattern on the NBA: the ratings' side at 4+ points of lean 148-124 in a club's first thirty games, 50/50 after; a watch
    SHORT_DOG_MIN: 0.40,   // the short dog, WATCHED from 29 Nov 2026 (totals/nba.py): on nineteen seasons of closing moneylines a dog the book makes 40%+ won 45.4% where 44.6% was priced (5,602 games), so the lift of 16 Oct (two seasons' +5.6) came off
    UPSET_FAV_OUT_MIN: 60,   // the favourite's missing minutes are named from 60 (29 Nov 2026): at 40 to 59 four seasons of box scores showed nothing
    OT_FAV_MARGIN: 1.0,   // the favourite off an overtime game, SCORED (29 Nov 2026): its dog won 36.3% where 32.2% was priced on 1,136 games of nineteen seasons and it ran 1.3 points under the number; a point of margin to the dog on the moneyline, tagged, the moneyline pickable
    FAIR_SPAN: 30
  };
  NBA.RATING = Math.round(NBA.POINTS / 2 / NBA.PACE * 100 * 10) / 10;   // 112.7 points per 100 possessions
  var NBA_WEIGHTS = { market: 4.0, h1mkt: 4.0 };
  var NBA_WATCHED = { "Nuggets": "+5.1 and +4.3 a game over the close", "Jazz": "+3.0 and +5.7 a game over the close" };
  PLAUSIBLE.nba_total = [170, 300]; PLAUSIBLE.nba_half = [80, 150]; PLAUSIBLE.nba_pace = [85, 120]; PLAUSIBLE.nba_rating = [90, 135];

  function nbaSplit(line, mu) { return normalSplit(line, mu, NBA.TOTAL_SD); }
  function nbaHalfSplit(line, mu) { return normalSplit(line, mu, NBA.HALF_SD); }
  var splitForBaseNba = splitFor;
  splitFor = function (sport, line, mu) {
    if (sport === "NBA") return nbaSplit(line, mu);
    if (sport === "NBA_H1") return nbaHalfSplit(line, mu);
    return splitForBaseNba(sport, line, mu);
  };
  /* fairTotal with a basketball-sized bracket (totals/nba.py nba_fair_total): the
     engine block's solve brackets four runs, which a total that moves 18 points a
     sigma can leave. The same de-vig, reconstruction and confidence cut. */
  function nbaFairTotal(sport, line, op, up) {
    var quoted = op !== null && up !== null;
    var rebuilt = quoted ? null : completePair(op, up);
    if (rebuilt) { op = rebuilt[0]; up = rebuilt[1]; quoted = true; }
    if (!quoted) { op = -110; up = -110; }
    var o = implied(op), u = implied(up), s = o + u;
    var bookHold = s - 1;
    var conf = marketConfidence(rebuilt ? HOLD_90TH : bookHold);
    var rawOver = o / s;
    var pOver = 0.5 + (rawOver - 0.5) * conf;
    var lo = Math.max(0.5, line - NBA.FAIR_SPAN), hi = line + NBA.FAIR_SPAN;
    for (var i = 0; i < 80; i++) {
      var mid = (lo + hi) / 2, sp = splitFor(sport, line, mid);
      var live = sp[0] + sp[2];
      var conditional = live > 0 ? sp[0] / live : 0.5;
      if (conditional < pOver) lo = mid; else hi = mid;
    }
    var mu = (lo + hi) / 2;
    var tail = conf < 1
      ? " That is a " + (bookHold * 100).toFixed(1) + "% hold where a main line runs " + (HOLD_REFERENCE * 100).toFixed(0) +
        "%: most likely an ALTERNATE line. The read has been pulled back from " + (rawOver * 100).toFixed(1) + "% toward even and only " + (conf * 100).toFixed(0) + "% of it is kept."
      : "";
    var why = rebuilt
      ? ("Only one price was given, so the other side was reconstructed at the " + (TYPICAL_HOLD * 100).toFixed(1) + "% hold this book typically charges, giving " + sgn(op, 0) + "/" + sgn(up, 0) +
         ". That de-vigs to " + (pOver * 100).toFixed(1) + "% over and puts fair at " + mu.toFixed(1) + " rather than the " + line + " posted; the confidence is cut against the " +
         (HOLD_90TH * 100).toFixed(1) + "% 90th-percentile hold, so only " + (marketConfidence(HOLD_90TH) * 100).toFixed(0) + "% of the " + (rawOver * 100).toFixed(1) + "% read is kept.")
      : quoted
      ? (sgn(op, 0) + "/" + sgn(up, 0) + " de-vigs to " + (pOver * 100).toFixed(1) + "% over (" + (bookHold * 100).toFixed(2) + "% hold), which is the market saying fair is " +
         mu.toFixed(1) + " rather than the " + line + " it posted." + tail)
      : ("No prices given, so an evenly-priced market is assumed. A line of " + line + " splitting 50/50 implies a mean of " + mu.toFixed(1) +
         ": a basketball total is symmetric, so the mean sits on the number.");
    return [mu, why];
  }
  function nbaRatingsSides(ao, ho, ad, hd, ap, hp, lgr, lgp) {
    var four = [ao, ho, ad, hd];
    for (var i = 0; i < 4; i++) if (four[i] === null || !ok(four[i], "nba_rating")) return null;
    var lg = (lgr !== null && ok(lgr, "nba_rating")) ? lgr : NBA.RATING;
    var lp = (lgp !== null && ok(lgp, "nba_pace")) ? lgp : NBA.PACE;
    var paces = [ap, hp].filter(function (p) { return p !== null && ok(p, "nba_pace"); });
    var pace = paces.length === 2 ? (paces[0] + paces[1]) / 2 : lp;
    return [pace / 100 * (ao + hd - lg), pace / 100 * (ho + ad - lg), pace, lg];
  }
  function nbaRatingsProjection(ao, ho, ad, hd, ap, hp, lgr, lgp) {
    var s = nbaRatingsSides(ao, ho, ad, hd, ap, hp, lgr, lgp);
    if (!s) return null;
    var ea = s[0], eh = s[1], pace = s[2], lg = s[3];
    return [ea + eh, "away " + ao.toFixed(1) + " into " + hd.toFixed(1) + " and home " + ho.toFixed(1) + " into " + ad.toFixed(1) + ", each less the league's " + lg.toFixed(1) +
      ", over " + pace.toFixed(1) + " possessions: " + ea.toFixed(1) + " and " + eh.toFixed(1) + ", " + (ea + eh).toFixed(1) + " together"];
  }
  /* the same projection as a margin, home minus away: the spread's own projection,
     priced against two seasons of closes (slope -0.01); an early-season watch only */
  function nbaRatingsMargin(ao, ho, ad, hd, ap, hp, lgr, lgp) {
    var s = nbaRatingsSides(ao, ho, ad, hd, ap, hp, lgr, lgp);
    return s ? s[1] - s[0] : null;
  }
  function nbaStageOf(gdate) {
    var d = String(gdate || "").slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return null;
    var s = NBA.SEASON;
    if (d > s.end) return null;
    if (d >= s.last_two_weeks) return [NBA.LAST_TWO_WEEKS_DELTA, "the last two weeks of the season"];
    if (d > s.deadline) return [NBA.DEADLINE_DELTA, "after the trade deadline"];
    return null;
  }
  /* A REGULAR IN DOUBT (2 Dec 2026, the user, after a night the favourites went 3-5 and a moneyline on the Cavaliers at -165 lost with
     James Harden, listed questionable that morning, sitting: "I'd like to see what the human element may be that is missing"). The
     night was the prices' own one night in seven (five favourites of eight expected, three or fewer 13% of the time) and the one piece
     of news in it was that man. Measured on the 304 games of the season whose row keeps the injury list (lab human1.py): a favourite
     with a man of 24 minutes or more listed day to day at slate time won as often as the morning price said, 55-28 where 66.9% was
     priced; where he then sat (his props void) 19-14 where it said 65.2%, where he played 36-14 where it said 68.0%. The morning price
     is the two together and moves on the report (the Cavaliers 59.4% to 54.7%), so the card says who is in doubt beside a call on that
     club to win and says to wait. Shown, not scored: nothing in the chance changes */
  var NBA_DOUBT = { mpg: 24, words: "this season a favourite with a regular in doubt at slate time won 19-14 where he then sat and the morning price said 65%, and 36-14 where he played and it said 68%: the morning price is the two together and moves on the report, so wait for it (shown, not scored)" };
  function nbaDoubtList(inputs, side) {   // a side's regulars listed day to day in the row's injury list
    var out = null; try { out = JSON.parse((inputs || {}).nbaout || "null"); } catch (e) { out = null; }
    var list = (out && typeof out === "object" && out[side]) || [];
    return list.filter(function (p) { return p && /^day/i.test(String(p.st || "")) && +p.mpg >= NBA_DOUBT.mpg; });
  }
  function nbaDoubtLine(inputs, side, club) {
    var d = nbaDoubtList(inputs, side); if (!d.length) return "";
    return "In doubt at slate time for the " + club + ": " + d.map(function (p) { return p.n + " (" + (+p.mpg).toFixed(0) + " minutes)"; }).join(", ") + ". Before a bet on the " + club + " to win: " + NBA_DOUBT.words + ".";
  }
  /* the who-is-out list the slate writes (JSON in the hidden nbaout box): each side's
     players out or in doubt with his minutes, points and plus-minus a game to date; a
     questionable player counts as out when his box is ticked (the ids in nbaq) */
  function nbaOutList() {
    var raw = txt("nbaout") || "", d = null;
    try { d = raw ? JSON.parse(raw) : null; } catch (e) { d = null; }
    return d && typeof d === "object" ? d : { away: [], home: [] };
  }
  function nbaTicked() {
    return String(txt("nbaq") || "").split(",").filter(function (x) { return x; });
  }
  function nbaOutMinutes(side) {
    var list = nbaOutList()[side] || [], ticked = nbaTicked(), sum = 0;
    list.forEach(function (p) {
      var out = /^out/i.test(String(p.st || "")) || ticked.indexOf(String(p.id)) >= 0;
      if (out && +p.mpg >= NBA.REGULAR_MPG) sum += +p.mpg;
    });
    return sum;
  }
  function readNba() {
    var line = num("line");
    if (!ok(line, "nba_total")) return null;
    var w = NBA_WEIGHTS, notes = [];
    var fa = nbaFairTotal("NBA", line, num("op"), num("up")), anchor = fa[0];
    var estimates = [est("Market", anchor, w.market, fa[1])], deltas = [];
    /* the clubs through txt(), not the form: a card row re-scored while another game sat in
       the form (a slate or odds file merged into the card) took that game's names onto its
       moneyline and spread until 21 Oct 2026 (the user's backup: "Islanders ML" on Celtics @ Pistons) */
    var away = canonTeam(txt("away"), "NBA") || "Away", home = canonTeam(txt("home"), "NBA") || "Home";
    var ao = num("naort"), ho = num("nhort"), ad = num("nadrt"), hd = num("nhdrt"), ap = num("napace"), hp = num("nhpace");
    var ag = num("nagp"), hg = num("nhgp"), lgr = num("nlrtg"), lgp = num("nlpace");
    var rp = nbaRatingsProjection(ao, ho, ad, hd, ap, hp, lgr, lgp);
    if (rp) {
      var n = (ag !== null && hg !== null) ? Math.min(ag, hg) : null, lean = rp[0] - anchor;
      if (n === null || n < NBA.MIN_GAMES) {
        notes.push("Ratings projection " + rp[0].toFixed(1) + " (" + rp[1] + "), " + sgn(lean, 1) + " on the market's " + anchor.toFixed(1) + ". <b>SHOWN, NOT SCORED</b>: the fade needs " +
          NBA.MIN_GAMES + " games a side" + (n === null ? "" : " and the lesser side has " + n) + ".");
      } else if (n >= NBA.FADE_UNTIL) {
        notes.push("Ratings projection " + rp[0].toFixed(1) + " (" + rp[1] + "), " + sgn(lean, 1) + " on the market's " + anchor.toFixed(1) + ". <b>SHOWN, NOT SCORED</b>: past " +
          NBA.FADE_UNTIL + " games a side the market has the ratings priced (slope +0.003 on 944 games).");
      } else {
        var shrunk = lean * n / (n + NBA.SHRINK_K), size = NBA.FADE * shrunk;
        var fadeWhy = "Pace x efficiency projects " + rp[0].toFixed(1) + " (" + rp[1] + "), " + sgn(lean, 1) + " on the market's " + anchor.toFixed(1) + "; shrunk by " + n + "/(" + n + "+" + NBA.SHRINK_K +
          ") games to " + sgn(shrunk, 1) + ". The market OVER-MOVES with early-season ratings: against two seasons of closes the final ran 0.22 a point the OTHER way per point of lean under " +
          NBA.FADE_UNTIL + " games (t -2.6, both seasons), nothing after. So " + sgn(NBA.FADE, 2) + " a point goes on the line, " + sgn(size, 2) + "; tagged, it cannot buy a band.";
        deltas.push(delta("Ratings, faded", size, fadeWhy, false));
        notes.push("<b>Ratings, faded</b>: " + fadeWhy);
      }
    } else if (ao !== null || ho !== null || ad !== null || hd !== null) {
      notes.push("The four ratings travel together, each offence into the defence it faces; a partial set is dropped.");
    }
    var st = nbaStageOf(($("gdate") || {}).value);
    if (st) {
      var stWhy = st[1].charAt(0).toUpperCase() + st[1].slice(1) + ": against two seasons of closes the total ran " +
        (st[0] === NBA.LAST_TWO_WEEKS_DELTA ? "+2.25 a game in the last two weeks (224 games, +1.40 and +3.10 by season; April alone +3.2)" : "+1.36 a game after the deadline (933 games, +1.17 and +1.56 by season)") +
        ". Tanking, bench minutes and no defence; the market under-prices it. " + sgn(st[0], 1) + " on the line, tagged.";
      deltas.push(delta("Stage of the season", st[0], stWhy, false));
      notes.push("<b>Stage of the season</b>, " + stWhy);
    }
    [away, home].forEach(function (nm) {
      if (NBA_WATCHED[nm]) notes.push("<b>" + esc(nm) + "</b> games ran " + NBA_WATCHED[nm] + " both seasons, home and away. <b>WATCHED, NOT SCORED</b>: a club's own over/under residual does not persist within a season (slope -0.05 on 2,137 games).");
    });
    var ar = num("narest"), hr = num("nhrest"), b2b = [];
    if (ar !== null && ar <= 0) b2b.push("away");
    if (hr !== null && hr <= 0) b2b.push("home");
    /* 17 Nov 2026 (the user: "test the back to back games this season to see if there is anything there"): on three seasons of closing lines
       a club on the second night won 408 of 875 where the moneylines priced 411 and covered 425-441, so the side stays a label. The total is
       another matter where the tired club is a heavy favourite and the other is rested: that is the rest call on the game (nbaCallRest) */
    if (b2b.length) notes.push("Back to back for the " + b2b.join(" and ") + " side. <b>A LABEL</b> on the side: on three seasons of closing lines a club on the second night won 408 of 875 where the moneylines priced 411 and covered the spread 425-441, and rest, the second night on the road and three in four flipped sign between seasons. The market prices rest on the side. On the total the three seasons to hand had the game over 66-33 where the club on the second night is a favourite of 70% or more and the other is rested; the seventeen seasons before them had the same spot 419-436, so the call on the game carries it as a small bet.");
    var outA = nbaOutMinutes("away"), outH = nbaOutMinutes("home"), outBits = [];
    if (outA > 0) outBits.push("away " + outA.toFixed(0));
    if (outH > 0) outBits.push("home " + outH.toFixed(0));
    if (outBits.length) notes.push("Regulars out, minutes a game: " + outBits.join(", ") + ". <b>SHOWN, NOT SCORED</b>: announced absences are in the close (slope -0.01 on the total, +0.29 on the side, t 1.2); games with 40+ minutes of regulars out ran +0.87 over the close (t 1.8). The card measures the late ones from opening night.");
    [["away", away], ["home", home]].forEach(function (sd) { var dl = nbaDoubtLine({ nbaout: txt("nbaout") }, sd[0], sd[1]); if (dl) notes.push("<b>" + esc(dl.split(". ")[0]) + ".</b> " + esc(dl.split(". ").slice(1).join(". "))); });   // a regular in doubt (2 Dec 2026)
    var opened = num("opened");
    if (opened !== null && Math.abs(opened - line) > 1e-9) notes.push("The number moved " + opened + " to " + line + " (" + sgn(line - opened, 1) + "). Not scored — the current line is the anchor and the move is already inside it.");
    var f = assemble("NBA", away, home, line, estimates, deltas, notes);
    f.away = away; f.home = home; f.line = line;
    return f;
  }
  function nbaMarginFromSpread(spread, ph, pa) {
    if (ph !== null && pa !== null) {
      var pc = devig(ph, pa)[0], lo = -40, hi = 40;
      for (var i = 0; i < 60; i++) {
        var mid = (lo + hi) / 2, sp = spreadProbs(mid, spread, NBA.MARGIN_SD), live = sp[0] + sp[2];
        if ((live > 0 ? sp[0] / live : 0.5) < pc) lo = mid; else hi = mid;
      }
      var m = (lo + hi) / 2;
      return [m, "spread " + fmtLine(spread) + " at " + sgn(ph, 0) + "/" + sgn(pa, 0) + ", which de-vigs to " + (pc * 100).toFixed(1) + "% home and moves fair to " + sgn(m, 1)];
    }
    return [-spread, "spread " + fmtLine(spread) + " taken as the mean margin (no prices)"];
  }
  /* the context card: the slate's league ranks for the two clubs, each with the tag that
     says what the sheet did with the fact (the hockey card's shape, nhlCtxPanel) */
  /* the crew line: the names in the Crew box (the slate's, or typed from the league's page)
     against the referee table the slate writes from the ledger (nbarefs: each official's
     games, free throws and points a game, and the league's). Shown, not scored: NBA.md */
  var NBA_CREW_TAG = "shown, not scored: crews predict the night's free throws (slope 0.60, t 7.3 on two seasons) and the total does not follow them (t −1.0 against the close); a referee's over/under record is a watch until this season repeats it";
  function nbaCrewLine() {
    var names = String(($("ncrew") || {}).value || "").split(/[,;]+/).map(function (s) { return s.trim(); }).filter(function (s) { return s; });
    if (!names.length) return null;
    var raw = ($("nbarefs") || {}).value || "", refs = null;
    try { refs = raw ? JSON.parse(raw) : null; } catch (e) { refs = null; }
    var table = refs && refs.r ? refs.r : {}, keys = Object.keys(table);
    var find = function (n) {
      if (table[n]) return table[n];
      var low = n.toLowerCase(), hit = keys.filter(function (k) { return k.toLowerCase() === low; });
      if (!hit.length) { var last = low.split(" ").pop(); hit = keys.filter(function (k) { return k.toLowerCase().split(" ").pop() === last; }); }
      return hit.length === 1 ? table[hit[0]] : null;
    };
    var bits = names.map(function (n) {
      var d = find(n);
      if (!d) return n + " (no games in the ledger)";
      var ou = (d.length > 4 && (+d[3] || +d[4])) ? ", over the close " + d[3] + "-" + d[4] + " the last two seasons" : "";
      if (d.length > 6 && (+d[5] || +d[6])) ou += (ou ? " and " : ", over the close ") + d[5] + "-" + d[6] + " this season";
      return n + " " + (+d[1]).toFixed(1) + " free throws and " + (+d[2]).toFixed(1) + " points a game (" + d[0] + " games)" + ou;
    });
    return { side: "game", k: "crew", s: "shown", t: "Crew: " + bits.join("; ") + (refs && refs.lg ? "; the league " + (+refs.lg[1]).toFixed(1) + " and " + (+refs.lg[2]).toFixed(1) + "." : "."), tag: NBA_CREW_TAG };
  }
  /* the crowd on Kalshi rode here from 4 Nov to 22 Nov 2026: the exchange's price on each side beside the book's and Pinnacle's,
     its spread, total and team-total ladders, a chip on the board and a watch on the moneyline tile. Shown, never scored. Off on
     23 Nov 2026 (the user: "i'd like to remove the Kalshi from the NBA model as well"): slate.py no longer reads the exchange, and
     a row logged in between keeps its nbakalshi block in the backup, where nothing reads it */
  /* ---- tonight's signals (4 Nov 2026, the user: "it never gives a green bet signal anymore... make the other sections, like
     the simulation, refs, lineups, Kalshi, the board, the middles, the context be a little more of the forefront"). The
     sheet's own pick stays grey on most NBA rows because the close already carries what its inputs know; the calls that do
     fire live in the engines down the card. This strip gathers every one of them at the top of the matchup rail: the pick
     and #1's verdict, the upset signal, Pinnacle's shade, the agreement rule, the simulation's bands, the gap watch, the
     middles, the crew's lean and who is out (and the crowd on Kalshi until 23 Nov 2026). Green when a scored rule fires, gold
     for a watch, each chip a link to its section; the jump bar's dots and the sections' live lines read
     off the same list. Shown: it adds no number and takes nothing ---- */
  function signalChip(cls, go, badge, html) { return { cls: cls, go: go, badge: badge, html: html, text: badge + ": " + html.replace(/<[^>]+>/g, "") }; }
  function signalList(m, pk, upsetView, leg) {
    var out = [], pc = function (p) { return (100 * p).toFixed(1) + "%"; }, nba = sport === "NBA";
    var dec = null;
    if (nba && m) { try { dec = nbaCallOf(nbaDecRow(m, null)); } catch (e) { dec = null; } }
    if (dec) out.push(signalChip("go", "markets", "the decision · BET", "<b>" + esc(dec.pick) + "</b> · " + (dec.p !== null && dec.p !== undefined && isFinite(+dec.p) && dec.kind !== "rule" ? pc(dec.p) + " · " : "") + sgn(dec.price, 0) + (dec.app ? " at " + esc(bookName(dec.app)) : "")));
    if (pk && !pk.none && pk.mk && !(dec && dec.key === pk.mk.key && dec.side === pk.mk.side)) {
      var hot = !!(pk.mk.band && pk.mk.band !== "NO BET"), lab = dec ? "the sheet's read" : "the pick";
      out.push(signalChip(hot ? "go" : "watch", "markets", hot ? lab + " · " + pk.mk.band : lab, "<b>" + esc(pk.mk.pick) + "</b> · " + pc(pk.mk.p) + (pk.mk.edge !== null && pk.mk.edge !== undefined ? " · edge " + sgn(pk.mk.edge * 100, 1) : "")));
    }
    if (leg && typeof bandOf === "function" && bandOf(leg)) out.push(signalChip("go", "markets", "#1 says " + bandOf(leg), "<b>" + esc(leg.pick) + "</b> · " + pc(leg.p) + " at " + sgn(leg.price, 0)));
    if (upsetView && upsetView.dog) out.push(signalChip(upsetView.scored ? "go" : "watch", "markets", upsetView.scored ? "upset signal" : "upset watch", "<b>" + esc(upsetView.dog.pick) + "</b> · " + pc(upsetView.dog.p)));
    var ss = typeof sharpShadeShown === "function" ? sharpShadeShown(($("sharp") || {}).value || "") : null;   // not on basketball (12 Nov 2026)
    if (ss) out.push(signalChip("watch", "markets", "Pinnacle", "shades the <b>" + esc(ss.side) + "</b> by " + ss.pts.toFixed(1) + " points"));
    if (!nba) return out;
    var inputs = snapshot(), f = readNba(), row = nbaSimTakeRow(f), away = f.away || "Away", home = f.home || "Home";
    /* the money's chip stood here from 19 Nov 2026; it came off on 27 Nov with the box (the side with the larger bets 30-35 on 48 games) */
    var simOld = ""; try { simOld = nbaSimMixed(nbaJson(inputs.nbasim)); } catch (e) { simOld = ""; }   // the new slate.py run with the old nbasim.py beside it (27 Nov 2026)
    if (simOld) out.push(signalChip("watch", "secSim", "old nbasim.py", "this game was run by the new slate.py with <b>" + esc(simOld) + "</b> beside it · copy the new nbasim.py into the folder and run the slate again"));
    var V = null; try { V = nbaVoices({ sport: "NBA", inputs: inputs, markets: (m && m.markets) || [] }); } catch (e) { V = null; }
    var vrec = null; try { vrec = nbaCallsRecord().rule; } catch (e) { vrec = null; }
    if (V && V.fires && vrec && vrec.cold) out.push(signalChip("watch", "secSim", "three voices · cold here", "<b>" + esc(V.side) + " " + esc(String(V.line)) + "</b> · " + V.count + " of 3 on it · " + esc(nbaCallRecWords(vrec)) + ", so it is left out of the decision"));
    else if (V && V.fires) out.push(signalChip("go", "secSim", "three voices · BET", "<b>" + esc(V.side) + " " + esc(String(V.line)) + "</b> · " + V.count + " of 3 on it, none against"));
    else if (V && V.side && !V.against) out.push(signalChip("watch", "secSim", "three voices", V.count + " of 3 on the <b>" + esc(V.side) + "</b>" + (V.agree ? (V.alt ? ", but the row's line is an alternate" : ", but the price asks more than the rule's rate") : ", no rule without the sim and the crew")));
    var sim = nbaSim(), lines = nbaSimLinesFromForm();
    if (sim) {
      var seen = {};
      ["own", "mkt"].forEach(function (view) {
        if (view === "mkt" && !sim.mkt) return;
        nbaSimCalls(sim, lines, view).forEach(function (c) {
          if (c.band === "no call" || seen[c.key + c.side]) return;
          seen[c.key + c.side] = true;
          var what = c.key === "away_total" ? away + " team total " + c.side + " " + c.line : c.key === "home_total" ? home + " team total " + c.side + " " + c.line
                   : c.key === "ml" ? (c.side === "HOME" ? home : away) + " ML" : c.key === "spread" ? (c.side === "HOME" ? home : away) + " " + sgn(c.side === "HOME" ? +c.line : -c.line, 1)
                   : (c.key === "h1" ? "1H " : "") + c.side + " " + c.line;
          out.push(signalChip(c.band === "LEAN" ? "watch" : "go", "secSim", "sim · " + c.band, "<b>" + esc(what) + "</b> · worth " + (100 * c.worth).toFixed(0) + "%" + (view === "mkt" ? " · anchored to the market" : "")));
        });
      });
    }
    [["away_tt", away], ["home_tt", home]].forEach(function (t) {
      var tt = lines[t[0]]; if (!tt || !tt.rule || !tt.rule.call) return;
      out.push(signalChip("watch", "secSim", "gap watch", "<b>" + esc(t[1]) + " team total " + tt.rule.call + " " + esc(String(tt.line)) + "</b> · gap " + (tt.rule.gap > 0 ? "+" : "") + tt.rule.gap + " · not scored"));   // gold from 11 Nov 2026: the two-season edge was a fault in the season pull
    });
    try {
      var W = row ? nbaMiddleWatch(row) : [], paying = W.filter(function (x) { return x.m.pays; })[0];
      if (paying) out.push(signalChip("go", "secMid", "middle open", "<b>" + esc(paying.side) + " " + esc(String(paying.other.point)) + " at " + esc(bookName(paying.other.book)) + "</b> with your " + esc(paying.leg.side) + " " + esc(String(paying.leg.line)) + " · pays " + sgn(100 * paying.m.ev, 1) + "%"));
      else {
        var P = nbaMiddlePairs(row ? row.inputs : inputs, 6), pp = P ? P.pairs.filter(function (x) { return x.m.pays; })[0] : null;
        if (pp) out.push(signalChip("go", "secMid", "a pair pays", "<b>over " + esc(String(pp.over.point)) + " / under " + esc(String(pp.under.point)) + "</b> · " + sgn(100 * pp.m.ev, 1) + "% of the stake"));
      }
    } catch (e) {}
    var cl = null; try { cl = nbaCrewLean({ inputs: inputs }); } catch (e) { cl = null; }
    if (cl && cl.lean && cl.lean !== "even") out.push(signalChip("watch", "secCrew", "crew", "leans <b>" + esc(String(cl.lean).toUpperCase()) + "</b> · z " + sgn(cl.z, 1)));
    try {
      var d = nbaOutList(), outs = function (s) { return (d[s] || []).filter(function (p) { return /^out/i.test(String(p.st || "")); }).length; }, oa = outs("away"), oh = outs("home");
      if (oa || oh) out.push(signalChip("info", "secOut", "out", [oa ? esc(away) + " <b>" + oa + "</b> (" + nbaOutMinutes("away").toFixed(0) + " min of regulars)" : "", oh ? esc(home) + " <b>" + oh + "</b> (" + nbaOutMinutes("home").toFixed(0) + " min of regulars)" : ""].filter(Boolean).join(" · ")));
    } catch (e) {}
    return out;
  }
  function signalStrip(m, pk, upsetView, likely, leg) {
    var el = $("signals"); if (!el) return;
    var nav = $("nbaNav"), live = { secOut: [], secSim: [], secMid: [], secCrew: [] };
    var list = [];
    if (m) { try { list = signalList(m, pk, upsetView, leg); } catch (e) { list = []; } }
    if (!m) { el.hidden = true; el.innerHTML = ""; }
    else {
      el.hidden = false;
      el.innerHTML = '<div class="sighead">Tonight\'s signals <span class="tag">every engine\'s call on this row · green fires, gold watches</span></div>' +
        (list.length ? list.map(function (s) { return '<a class="sig ' + s.cls + '" href="#' + s.go + '"><span class="sb">' + esc(s.badge) + '</span><span class="st">' + s.html + '</span></a>'; }).join("")   // two flex items: the badge, then the words as one span, so the gap never splits a sentence
                     : '<span class="quiet">Nothing fires on this row tonight: the sheet\'s pick, the simulation, the agreement rule, the middles and the watches all sit inside their lines.</span>');
    }
    list.forEach(function (s) { if (live[s.go]) live[s.go].push(s); });
    Object.keys(live).forEach(function (id) {
      var t = $(id + "Live"); if (t) t.textContent = live[id].map(function (s) { return s.text; }).join(" · ");
      if (nav) {
        var dot = nav.querySelector('a[data-go="' + id + '"] .dot');
        if (dot) { var top = live[id].filter(function (s) { return s.cls === "go"; })[0] || live[id].filter(function (s) { return s.cls === "watch"; })[0] || live[id][0]; dot.className = "dot" + (top ? " " + top.cls : ""); }
      }
    });
  }
  function nbaCtxPanel() {
    var el = $("nbaCtxPanel"); if (!el) return;
    var raw = ($("nbactx") || {}).value || "", ctx = null;
    try { ctx = raw ? JSON.parse(raw) : null; } catch (e) { ctx = null; }
    var items = (ctx || []).slice();
    if (!items.length) {
      el.innerHTML = "No context on the row — load the slate and Fill form, and the lines come with it.";
      return;
    }
    var order = { scored: 0, faded: 1, shown: 2, label: 3 };
    items.sort(function (a, b) { return (order[a.s] || 0) - (order[b.s] || 0); });
    el.innerHTML = '<ul class="ctx">' + items.map(function (c) {
      var s = order[c.s] !== undefined ? c.s : "shown";
      return '<li class="ctx-' + s + '"><span class="cbadge">' + s + '</span> <span class="ctext">' + esc(c.t || "") + '</span>' +
             (c.tag ? ' <span class="ctag">' + esc(c.tag) + '</span>' : '') + '</li>';
    }).join("") + '</ul>';
  }
  /* the Referee stats card (22 Oct 2026, the user: "change the name from context to Referee stats... make sure that's set
     up for all NBA games"): the crew line on its own card, highlighted in the crew's lean with a badge, each official a
     chip with his past record, his own lean and this season; the sentence is nbaCrewLine's, unchanged */
  function nbaCrewPanel() {
    var el = $("nbaCrewPanel"); if (!el) return;
    var crew = nbaCrewLine();
    if (!crew) { el.innerHTML = "No crew on the row — load the slate and Fill form once the league has posted the assignments (about 9 am Eastern), or type the names below."; return; }
    var refsRaw = ($("nbarefs") || {}).value || "", refsD = null;
    try { refsD = refsRaw ? JSON.parse(refsRaw) : null; } catch (e) { refsD = null; }
    var det = nbaCrewDetails(nbaCrewNames(($("ncrew") || {}).value), refsD), lean = det && det.found ? det.lean : "even";
    var alert = lean === "even" ? '<span class="crewalert even">' + (det && det.found ? 'Crew even' : 'Crew unread') + '</span>' : '<span class="crewalert ' + lean + '">Crew leans ' + lean.toUpperCase() + ' · z ' + sgn(det.z, 1) + '</span>';
    var chips = det ? det.officials.map(function (o) {
      return '<span class="refchip ' + o.lean + '">' + esc(o.name) + (o.d ? ' <b>' + o.pastW + '-' + o.pastL + '</b>' + (o.lean !== "even" ? ' ' + o.lean.toUpperCase() + ' LEAN' : '') + (o.thisW + o.thisL ? ' · ' + o.thisW + '-' + o.thisL + ' this season' : '') : ' <span class="dim">no games</span>') + '</span>';
    }).join("") : "";
    /* the crew call (22 Oct 2026, the user: "maybe a little prediction too"): what the numbers say for tonight, with the
       honest weights: free throws against the league (the one thing a crew predicts, t 7.3), points a game by their history
       (the total did not follow, t -1.0), and the past table's over rate with these three as a soft lean. Never scored */
    var call = "";
    if (det && det.found) {
      var known = det.officials.filter(function (o) { return o.d; }), lg = refsD && refsD.lg ? refsD.lg : null;
      var fta = known.reduce(function (a, o) { return a + (+o.d[1] || 0); }, 0) / known.length, pts = known.reduce(function (a, o) { return a + (+o.d[2] || 0); }, 0) / known.length;
      var past = det.pastW + det.pastL, rate = past ? det.pastW / past : 0.5;
      var leanTxt = lean === "over" ? "a soft lean to the OVER" : lean === "under" ? "a soft lean to the UNDER" : "no lean";
      call = '<div class="crewcall"><b>Crew call for tonight:</b> ' +
             (lg ? 'free throws ' + sgn(fta - (+lg[1]), 1) + ' against the league\'s ' + (+lg[1]).toFixed(1) + ' (the one thing a crew predicts, t 7.3); points ' + sgn(pts - (+lg[2]), 1) + ' a game by their history' : 'free throws ' + fta.toFixed(1) + ' and points ' + pts.toFixed(1) + ' a game by their history') +
             (past ? '; the past table\'s over rate with these ' + known.length + ' is <b>' + (rate * 100).toFixed(1) + '%</b> on ' + past + ' games, ' + leanTxt : '') +
             '. <span class="dim">Shown, not scored: the total did not follow the crew over two seasons of closes; the referee watch on the record is the test.</span></div>';
    }
    el.innerHTML = '<div class="crewblock lean-' + lean + '"><span class="cbadge">shown</span> ' + alert + ' <span class="ctext">' + esc(crew.t || "") + '</span>' +
                   '<span class="crewchips">' + chips + '</span>' + call + (crew.tag ? ' <span class="ctag">' + esc(crew.tag) + '</span>' : '') + '</div>';
  }
  function forecastMatchupNba() {
    if (!SRC) { nbaOutPanel(); nbaLineupPanel(); nbaFormPanel(); nbaSimPanel(); nbaMidPanel(); nbaCrewPanel(); nbaCtxPanel(); }   // the form's panels: not while a card row is being re-scored
    var f = readNba();
    var away = f.away, home = f.home, line = f.line;
    var op = num("op"), up = num("up"), hml = num("hml"), aml = num("aml");
    var spIn = num("sp"), sph = num("sph"), spa = num("spa");
    var h1line = num("h1line"), h1op = num("h1op"), h1up = num("h1up");
    var notes = [], markets = [];
    markets.push(totalMarket(f, line, op, up, 1));
    var anchor = f.estimates.filter(function (e) { return e.name === "Market"; })[0].total;
    var projH1 = null;
    if (h1line !== null) {
      if (!ok(h1line, "nba_half")) throw new Error("first-half total out of range");
      var fh = nbaFairTotal("NBA_H1", h1line, h1op, h1up), lean1 = (f.projected - anchor) * NBA.HALF_SHARE;
      projH1 = fh[0] + lean1;
      var s1 = nbaHalfSplit(h1line, projH1);
      markets.push(pickOf("h1", "First half total " + h1line,
        [sideOf("1H OVER " + h1line, "OVER", s1[0], s1[1], h1op), sideOf("1H UNDER " + h1line, "UNDER", s1[2], s1[1], h1up)],
        h1op !== null && h1up !== null, "",
        ["Anchored on the first-half market: " + fh[1],
         "The full game's lean, " + sgn(f.projected - anchor, 1) + " on its anchor, comes over at the half's " + (NBA.HALF_SHARE * 100).toFixed(1) + "% share: " + sgn(lean1, 1) +
         ". The share holds at every total level (0.5037 under 220, 0.5003 at 240 and up); the half spreads " + NBA.HALF_SD + " points on its number.",
         "Projected " + projH1.toFixed(1) + " against " + h1line + "."]));
    }
    var margin = null, src = "";
    if (spIn !== null) { var ms = nbaMarginFromSpread(spIn, sph, spa); margin = ms[0]; src = ms[1]; }
    else if (hml !== null && aml !== null) {
      var pHm = devig(hml, aml)[0];
      margin = -NBA.MARGIN_SD * invNcdf(1 - pHm);
      src = "moneyline " + sgn(hml, 0) + "/" + sgn(aml, 0) + ", " + (pHm * 100).toFixed(1) + "% home";
    }
    var lamH = null, lamA = null;
    if (margin === null) {
      notes.push("No spread or moneyline entered, so no side markets on this card.");
    } else {
      notes.push("Margin (home minus away) of <b>" + sgn(margin, 1) + "</b> from the " + src + ", on a margin SD of " + NBA.MARGIN_SD + ". Nothing on this sheet moves it: against two seasons of closes the pace x efficiency margin projection read 0.00 on the spread, and rest, travel, time zones and announced absences all sat inside the number. The sides are the book's own number read back, shown and graded, never the pick.");
      var halfT = f.projected / 2;
      lamH = halfT + margin / 2; lamA = halfT - margin / 2;
      if (spIn !== null && spIn <= -10) notes.push("A home favourite of ten or more: against two seasons of closes these covered by +0.84 a game (426 games, +1.28 and +0.42 by season, t 1.3). Watched, not scored.");
      /* the WNBA card's pattern, early in the season: a watch, not scored (totals/nba.py EARLY_SIDE_*) */
      var rm = nbaRatingsMargin(num("naort"), num("nhort"), num("nadrt"), num("nhdrt"), num("napace"), num("nhpace"), num("nlrtg"), num("nlpace"));
      var agS = num("nagp"), hgS = num("nhgp"), nSide = (agS !== null && hgS !== null) ? Math.min(agS, hgS) : null;
      if (rm !== null && nSide !== null && nSide >= NBA.MIN_GAMES && nSide < NBA.EARLY_SIDE_GAMES && Math.abs(rm - margin) >= NBA.EARLY_SIDE_LEAN) {
        notes.push("<b>Early-season side watch</b>: the ratings' margin projects " + sgn(rm, 1) + " against the market's " + sgn(margin, 1) + ", " + Math.abs(rm - margin).toFixed(1) + " points toward the " +
          esc(rm > margin ? home : away) + ". <b>WATCHED, NOT SCORED</b>: in a club's first " + NBA.EARLY_SIDE_GAMES + " games the ratings' side at " + NBA.EARLY_SIDE_LEAN + "+ points of lean went 148-124 (54.4%; slope +0.156 a point, t 1.5) against two seasons of closes, " +
          "then 135-143 from thirty to sixty games and 113-125 after, 394-394 over the whole. The WNBA card's spread scores the ratings at 1.2 against the market's 4.0 and is 7-0 informed on seven games; on the NBA that blend went 351-344 at a point of lean. The record section keeps this watch from opening night.");
      }
      /* the upset watch (totals/nba.py): the favourite off an overtime game SCORED and tagged from 29 Nov 2026 (OT_FAV_MARGIN), the short dog and
         the rest named, not scored. Whether a club's last game went to overtime is read off the slate's own form (nbaform, each club's last games
         with how each ended), so the slate carries nothing new */
      var pH = 1 - ncdf((0 - margin) / NBA.MARGIN_SD);
      var pHomeBook = (hml !== null && aml !== null) ? devig(hml, aml)[0] : pH;
      var favHomeU = pHomeBook >= 0.5, dogU = favHomeU ? away : home, favU = favHomeU ? home : away, pDogBook = favHomeU ? 1 - pHomeBook : pHomeBook;
      var favOutU = favHomeU ? nbaOutMinutes("home") : nbaOutMinutes("away"), watchU = [];
      var mlNotesN = ["Read off the margin through a normal at " + NBA.MARGIN_SD + ", which fits the spread's home win rate within a few points at every bucket (big home dogs win a little less than it says). An edge here is only the book's moneyline disagreeing with its own spread."];
      var shortDog = pDogBook >= NBA.SHORT_DOG_MIN, favOtU = nbaLastOt(txt("nbaform"), favHomeU ? "home" : "away");   // txt reads the row's own inputs when a stored row is scored (Rescore card, a slate filling a row), the form's box otherwise
      if (favOtU) {
        pH = 1 - ncdf((0 - (favHomeU ? margin - NBA.OT_FAV_MARGIN : margin + NBA.OT_FAV_MARGIN)) / NBA.MARGIN_SD);
        mlNotesN.push("<b>UPSET SIGNAL, the favourite off an overtime game</b>: " + esc(favU) + " played overtime last time out. On nineteen seasons of closing lines a favourite in that spot ran 1.3 points under its number (1,053 games, t -3.4) and its dog won 36.3% where 32.2% was priced (1,136 games, +4.1 points; the same way on 2007-15, 2015-23 and the three recent seasons; +6.6% a bet at the close). " +
          "It was found in a scan of 59 spots, so it is scored under its size: " + NBA.OT_FAV_MARGIN + " point of margin to " + esc(dogU) + " on the moneyline, tagged: this side is pickable on the record's own line.");
        watchU.push(esc(favU) + " played overtime last time out (scored, " + NBA.OT_FAV_MARGIN + " point of margin to " + esc(dogU) + ": such dogs won +4.1 points more than priced on 1,136 games of nineteen seasons)");
      }
      if (shortDog) watchU.push(esc(dogU) + " a short dog at " + (pDogBook * 100).toFixed(0) + "% (watched: dogs at 40% or better won 45.4% where 44.6% was priced on 5,602 games of nineteen seasons, so the price has been right)" +
          (favOutU >= NBA.UPSET_FAV_OUT_MIN ? "; " + esc(favU) + " missing " + favOutU.toFixed(0) + " minutes of regulars, where a short dog won 52.0% against 44.9% priced on 202 games of three seasons (two standard errors, level in this one)" : ""));
      if (favOutU >= NBA.UPSET_FAV_OUT_MIN) watchU.push(esc(favU) + " missing " + favOutU.toFixed(0) + " minutes a game of regulars: against a favourite missing 60 or more the dog won 35.1% where 32.4% was priced on 646 games of three seasons (1.5 standard errors; the books price most of it)");
      if (rm !== null && nSide !== null && nSide >= NBA.MIN_GAMES && nSide < NBA.EARLY_SIDE_GAMES && (favHomeU ? (margin - rm) : (rm - margin)) >= NBA.EARLY_SIDE_LEAN)
        watchU.push("the ratings like " + esc(dogU) + " by " + Math.abs(rm - margin).toFixed(1) + " points more than the market in the first thirty games: dogs won +10.0 points more than priced on 89 games (z 2.0, but +0.4 and +25.5 by season: one season's)");
      var stU = nbaStageOf(($("gdate") || {}).value);
      if (stU) watchU.push(stU[1] + ": FEWER upsets, dogs won " + (stU[0] === NBA.LAST_TWO_WEEKS_DELTA ? "4.9" : "2.4") + " points less than priced (z -1.8); the favourites run through the tankers");
      if (watchU.length) notes.push("<b>Upset watch</b>, " + esc(dogU) + ((hml !== null && aml !== null) ? " at " + sgn(favHomeU ? aml : hml, 0) : "") + ": " + watchU.join("; ") +
        (favOtU ? ". The scored signal is the favourite off overtime; the rest are watched on the record." : ". <b>WATCHED, NOT SCORED</b>: none of these clears noise on the long record; the record decides."));
      var mlmN = pickOf("ml", "Moneyline",
        [sideOf(home + " ML", "HOME", pH, 0, hml), sideOf(away + " ML", "AWAY", 1 - pH, 0, aml)],
        hml !== null && aml !== null, "", mlNotesN);
      mlmN.informed = favOtU;
      if (favOtU) { mlmN.sig = "ot"; mlmN.dog = favHomeU ? "AWAY" : "HOME"; }   // what lifted it and which side it lifted, kept on the row: the record gives the spot its own line, apart from the short dogs scored to 28 Nov 2026
      markets.push(mlmN);
      if (spIn !== null) {
        var pr = spreadProbs(margin, spIn, NBA.MARGIN_SD);
        markets.push(pickOf("spread", "Spread " + home + ": " + fmtLine(spIn),
          [sideOf(home + " " + fmtLine(spIn), "HOME", pr[0], pr[1], sph), sideOf(away + " " + fmtLine(-spIn), "AWAY", pr[2], pr[1], spa)],
          sph !== null && spa !== null, "",
          ["The spread with both prices in is the anchor and nothing moves it off: the sides are priced. Shown and graded, never the pick."]));
      }
    }
    if (!SRC) nbaVoicesFill({ markets: markets });   // the three voices on the total (28 Oct 2026), with this render's sheet
    return { sport: "NBA", away: away, home: home, matchup: away + " @ " + home, markets: markets, lamHome: lamH, lamAway: lamA, total: f, notes: notes, period: projH1 };
  }
  /* ---- the who-is-out panel: each side's list, the regulars' minutes summed, a tick for the doubtful ---- */
  function nbaOutPanel() {
    var el = $("nbaOutPanel"); if (!el) return;
    var d = nbaOutList(), ticked = nbaTicked(), h = "";
    var any = (d.away || []).length || (d.home || []).length;
    if (!any) { el.innerHTML = "No list on the row — load the slate and Fill form, and each side's injury report comes with it."; return; }
    [["away", canonTeam($("away").value, "NBA") || "Away"], ["home", canonTeam($("home").value, "NBA") || "Home"]].forEach(function (s) {
      var list = d[s[0]] || [], mins = nbaOutMinutes(s[0]);
      h += "<p><b>" + esc(s[1]) + "</b>: " + (list.length ? list.length + " listed, <b>" + mins.toFixed(0) + " minutes a game</b> of regulars out." : "nobody listed.") + "</p>";
      if (!list.length) return;
      h += '<table class="form"><thead><tr><th>Player</th><th>Status</th><th>Min</th><th>Pts</th><th>+/-</th><th>Note</th><th>Out?</th></tr></thead><tbody>';
      list.forEach(function (p) {
        var isOut = /^out/i.test(String(p.st || "")), id = String(p.id || p.n);
        var box = isOut ? "out" : '<input type="checkbox" data-q="' + esc(id) + '"' + (ticked.indexOf(id) >= 0 ? " checked" : "") + ' title="Tick when he is ruled out">';
        var ret = p.ret && /^\d{4}-\d{2}-\d{2}$/.test(String(p.ret)) ? MONTHS[+String(p.ret).slice(5, 7) - 1] + " " + (+String(p.ret).slice(8, 10)) : (p.ret || "");
        var note = esc(p.note || "") + (ret ? (p.note ? "; " : "") + "back " + esc(ret) + (p.past ? " (before this game: likely stale)" : "") : "") + (p.src === "last season" ? '<span class="dim"> (last season\'s line)</span>' : "");
        h += "<tr" + (isOut || ticked.indexOf(id) >= 0 ? ' class="out"' : "") + "><td>" + esc(p.n || "?") + (p.c ? '<div class="dim">' + esc(p.c) + "</div>" : "") + "</td><td>" + esc(p.st || "") + "</td><td>" + (p.mpg !== undefined && p.mpg !== null ? (+p.mpg).toFixed(1) : "—") +
             "</td><td>" + (p.ppg !== undefined && p.ppg !== null ? (+p.ppg).toFixed(1) : "—") + "</td><td>" + (p.pm !== undefined && p.pm !== null ? sgn(+p.pm, 1) : "—") + "</td><td>" + note + "</td><td>" + box + "</td></tr>";
      });
      h += "</tbody></table>";
    });
    el.innerHTML = h;
  }
  /* ---- the starting five (20 Oct 2026): RotoWire's expected or confirmed lineup for each
     club, written by the slate into the hidden nbalineup box with the men who may not play
     under it. Shown beside the who-is-out list, never scored; the engine does not read it ---- */
  function nbaLineup() {
    var raw = ($("nbalineup") || {}).value || "", d = null;
    try { d = raw ? JSON.parse(raw) : null; } catch (e) { d = null; }
    return d && typeof d === "object" ? d : {};
  }
  function nbaLineupPanel() {
    var el = $("nbaLineupPanel"); if (!el) return;
    var d = nbaLineup();
    if (!d.away && !d.home) { el.innerHTML = "No lineup on the row — load the slate and Fill form, and RotoWire's starting five for each side comes with it (today's and tomorrow's games only)."; return; }
    var h = '<div class="grid2 fives">';
    [["away", canonTeam($("away").value, "NBA") || "Away"], ["home", canonTeam($("home").value, "NBA") || "Home"]].forEach(function (s) {
      var L = d[s[0]];
      h += '<div class="five" data-side="' + s[0] + '">';
      if (!L) { h += "<p><b>" + esc(s[1]) + "</b> <span class=\"lbadge none\">no lineup</span> <span class=\"dim\">RotoWire has not posted this side yet.</span></p></div>"; return; }
      var st = String(L.status || "").toLowerCase(), word = st === "confirmed" ? "confirmed" : st === "expected" ? "expected" : (st || "lineup");
      h += "<p><b>" + esc(s[1]) + "</b> <span class=\"lbadge " + (st === "confirmed" ? "conf" : "exp") + "\">" + esc(word) + "</span></p>";
      h += '<table class="form"><tbody>' + (L.five || []).map(function (p) {
        return "<tr><td class=\"pos\">" + esc(p[0] || "") + "</td><td>" + esc(p[1] || "") + "</td></tr>";
      }).join("") + "</tbody></table>";
      if ((L.maybe || []).length) h += '<p class="dim">May not play: ' + L.maybe.map(function (p) { return (p[0] ? esc(p[0]) + " " : "") + esc(p[1] || "") + (p[2] ? " (" + esc(p[2]) + ")" : ""); }).join("; ") + ".</p>";
      h += "</div>";
    });
    h += "</div>";
    if (d.src) h += '<p class="dim">Source: ' + esc(d.src) + ", as the slate read it. Expected is the morning's lineup; confirmed is the club's.</p>";
    el.innerHTML = h;
  }
  document.addEventListener("change", function (e) {
    var t = e.target;
    if (!t || !t.getAttribute || !t.getAttribute("data-q") || !$("nbaq")) return;
    var id = t.getAttribute("data-q"), ticked = nbaTicked().filter(function (x) { return x !== id; });
    if (t.checked) ticked.push(id);
    $("nbaq").value = ticked.join(",");
    $("nbaq").dispatchEvent(new Event("input", { bubbles: true }));
  });

  /* ---- the team table: an NBA page, same ordered first-hit-wins rule ------- */
  TEAM_PATTERNS.NBA = [
    ["Trail Blazers", /trail|blazer|portland|\bpor\b/],
    ["76ers",         /76|sixers|philadelphia|\bphi\b/],
    ["Timberwolves",  /timberwol|\bwolves\b|minnesota|\bmin\b/],
    ["Hawks",         /hawk|atlanta|\batl\b/],
    ["Celtics",       /celtic|boston|\bbos\b/],
    ["Nets",          /\bnets?\b|brooklyn|\bbkn\b/],
    ["Hornets",       /hornet|charlotte|\bcha\b/],
    ["Bulls",         /\bbulls?\b|chicago|\bchi\b/],
    ["Cavaliers",     /cavalier|\bcavs\b|cleveland|\bcle\b/],
    ["Mavericks",     /maverick|\bmavs\b|dallas|\bdal\b/],
    ["Nuggets",       /nugget|denver|\bden\b/],
    ["Pistons",       /piston|detroit|\bdet\b/],
    ["Warriors",      /warrior|golden state|\bgsw\b|\bgs\b/],
    ["Rockets",       /rocket|houston|\bhou\b/],
    ["Pacers",        /pacer|indiana|\bind\b/],
    ["Clippers",      /clipper|\blac\b/],
    ["Lakers",        /laker|\blal\b/],
    ["Grizzlies",     /grizzl|memphis|\bmem\b/],
    ["Heat",          /\bheat\b|miami|\bmia\b/],
    ["Bucks",         /\bbucks?\b|milwaukee|\bmil\b/],
    ["Pelicans",      /pelican|\bpels\b|new orleans|\bnop\b|\bno\b/],
    ["Knicks",        /knick|\bnyk\b|\bny\b/],
    ["Thunder",       /thunder|oklahoma|\bokc\b/],
    ["Magic",         /magic|orlando|\borl\b/],
    ["Suns",          /\bsuns?\b|phoenix|\bphx\b/],
    ["Kings",         /\bkings?\b|sacramento|\bsac\b/],
    ["Spurs",         /spur|san antonio|\bsas\b|\bsa\b/],
    ["Raptors",       /raptor|toronto|\btor\b/],
    ["Jazz",          /\bjazz\b|\butah\b|\buta\b/],
    ["Wizards",       /wizard|washington|\bwas\b|\bwsh\b/]
  ];
  var canonTeamBaseNba = canonTeam, teamsForBaseNba = teamsFor;
  canonTeam = function (sRaw, sport) {
    if (sport !== "NBA") return canonTeamBaseNba(sRaw, sport);
    var s = String(sRaw === undefined || sRaw === null ? "" : sRaw).trim();
    if (!s) return "";
    var low = s.toLowerCase(), list = TEAM_PATTERNS.NBA;
    for (var i = 0; i < list.length; i++) if (list[i][1].test(low)) return list[i][0];
    return s;
  };
  teamsFor = function (sport) {
    if (sport !== "NBA") return teamsForBaseNba(sport);
    return TEAM_PATTERNS.NBA.map(function (p) { return p[0]; }).sort();
  };
  /* ---- recent form (22 Oct 2026, the user: "add in the last 5 games for the teams like you do for
     NHL, with the scores like first half, total and spread covered or no, and with a little color"):
     the slate writes each side's last five finals from the ledger into the hidden nbaform box with
     the half-time score and the close the odds run last saw (the total, the first-half total, the
     home spread). A game the odds run never saw borrows the close from this card's own row when the
     game is on it. Shown, never scored ---- */
  function nbaForm() {
    var raw = ($("nbaform") || {}).value || "", d = null;
    try { d = raw ? JSON.parse(raw) : null; } catch (e) { d = null; }
    return d && typeof d === "object" ? d : {};
  }
  function nbaCardCloseFor(date, awayNick, homeNick) {
    var hit = card.filter(function (r) {
      return r.sport === "NBA" && (r.gdate || "") === date && canonTeam(r.away, "NBA") === canonTeam(awayNick, "NBA") && canonTeam(r.home, "NBA") === canonTeam(homeNick, "NBA");
    })[0];
    if (!hit) return {};
    var i = hit.inputs || {}, c = hit.close || {};
    var num = function (v) { var x = parseFloat(v); return isFinite(x) ? x : null; };
    return { ctot: num(c.ctot) !== null ? num(c.ctot) : num(i.line), ch1: num(c.cf5) !== null ? num(c.cf5) : num(i.h1line), csp: num(i.sp) };
  }
  function nbaFormPanel() {
    var el = $("nbaFormPanel"); if (!el) return;
    var d = nbaForm();
    if (!(d.away || []).length && !(d.home || []).length) { el.innerHTML = "No recent games on the row — load the slate and Fill form, and each side's last five come with it."; return; }
    var chip = function (cls, text) { return '<span class="chip ' + cls + '">' + esc(text) + '</span>'; };
    var h = "";
    [["away", canonTeam($("away").value, "NBA") || "Away"], ["home", canonTeam($("home").value, "NBA") || "Home"]].forEach(function (s) {
      var games = d[s[0]] || [];
      if (!games.length) { h += "<p><b>" + esc(s[1]) + "</b>: no finals in the ledger yet.</p>"; return; }
      var w = 0, ov = 0, un = 0, cov = 0, ncov = 0, pf = 0, pa = 0, h1f = 0, h1a = 0, nH1 = 0, h1o = 0, h1u = 0;
      var rows = games.map(function (g) {
        var us = +g.pf, them = +g.pa, hasScore = isFinite(us) && isFinite(them);
        var won = hasScore && us > them;
        if (won) w++;
        if (hasScore) { pf += us; pa += them; }
        var hasH1 = g.h1f !== null && g.h1f !== undefined && g.h1a !== null && g.h1a !== undefined;
        if (hasH1) { h1f += +g.h1f; h1a += +g.h1a; nH1++; }
        var awayNick = g.home ? g.opp : s[1], homeNick = g.home ? s[1] : g.opp;   // this side at home: the opponent was the visitor
        var fb = (g.ctot === null || g.ctot === undefined || g.csp === null || g.csp === undefined || g.ch1 === null || g.ch1 === undefined) ? nbaCardCloseFor(g.date, awayNick, homeNick) : {};
        var ctot = g.ctot !== null && g.ctot !== undefined ? +g.ctot : fb.ctot, ch1 = g.ch1 !== null && g.ch1 !== undefined ? +g.ch1 : fb.ch1, csp = g.csp !== null && g.csp !== undefined ? +g.csp : fb.csp;
        var total = hasScore ? us + them : null, totCell = "—", h1Cell = "—", spCell = "—";
        if (total !== null && ctot !== null && ctot !== undefined) {
          if (total > ctot) { ov++; totCell = chip("over", "OVER") + " " + total + "/" + ctot; }
          else if (total < ctot) { un++; totCell = chip("under", "UNDER") + " " + total + "/" + ctot; }
          else totCell = chip("push", "PUSH") + " " + total;
        } else if (total !== null) totCell = total + ' <span class="dim">no close</span>';
        if (hasH1) {
          var h1t = (+g.h1f) + (+g.h1a);
          h1Cell = esc(g.h1f) + "–" + esc(g.h1a);
          if (ch1 !== null && ch1 !== undefined) { if (h1t > ch1) { h1o++; h1Cell += " " + chip("over", "O " + ch1); } else if (h1t < ch1) { h1u++; h1Cell += " " + chip("under", "U " + ch1); } else h1Cell += " " + chip("push", "push"); }
        }
        if (hasScore && csp !== null && csp !== undefined) {
          var ours = g.home ? csp : -csp, margin = us - them + ours;   // the home spread turned to this side's view, then the result against it
          spCell = (ours >= 0 ? "+" : "") + ours + " " + (margin > 0 ? chip("win", "COVERED") : margin < 0 ? chip("loss", "NO") : chip("push", "PUSH"));
          if (margin > 0) cov++; else if (margin < 0) ncov++;
        }
        return "<tr><td>" + esc(String(g.date || "").slice(5)) + "</td><td>" + (g.home ? "v " : "@ ") + esc(g.opp || "?") + "</td>" +
               "<td>" + (hasScore ? chip(won ? "win" : "loss", won ? "W" : "L") + " " + us + "–" + them + (g.end && g.end !== "REG" ? " (" + esc(g.end) + ")" : "") : "—") + "</td>" +
               "<td>" + h1Cell + "</td><td>" + totCell + "</td><td>" + spCell + "</td></tr>";
      });
      var n = games.length;
      h += "<p><b>" + esc(s[1]) + "</b> last " + n + ": <b>" + w + "-" + (n - w) + "</b>" + (ov + un ? ", over " + ov + "-" + un : "") + (cov + ncov ? ", covered " + cov + "-" + ncov : "") +
           (n ? ", " + (pf / n).toFixed(1) + " for and " + (pa / n).toFixed(1) + " against" : "") + (nH1 ? ", the half " + (h1f / nH1).toFixed(1) + "–" + (h1a / nH1).toFixed(1) + (h1o + h1u ? " (over " + h1o + "-" + h1u + ")" : "") : "") + ".</p>" +
           '<div class="scroll"><table class="form nbaform"><thead><tr><th>Date</th><th>Opp</th><th>Result</th><th>Half</th><th>Total</th><th>Spread</th></tr></thead><tbody>' + rows.join("") + "</tbody></table></div>";
    });
    el.innerHTML = h;
  }
  /* ---- the referees as a watch (22 Oct 2026, the user: "add the tile so I can see it build... I want
     to see what impact the refs have on the game, even if small"). The frozen two-season table the
     slate writes into the row's nbarefs box gives each official's over/under record against the
     close; an official 1.5 sigma or more over or under across those seasons leans, the crew's lean is
     the sum of its three, and this block keeps the season's graded totals against the close by the
     crew's lean, with the points over the close a game. Shown, never scored: the decision is the
     season's end, and the test is whether the past table's lean carries ---- */
  /* ---- the simulation (25 Oct 2026): the slate plays each game NBA_SIM_RUNS times, twice, and the row carries the
     distributions as histograms. The sim's OWN view: the ledger's ratings, pace and shot mix, who is out, rest, the crew.
     The MARKET-ANCHORED view: the same game centred on the scoreboard book's total and spread, for the derivative
     markets (the first half, the quarters, the team totals). The page reads the chance of any line off the histograms,
     so the calls follow the lines on the row, and the record keeps says against does by band from the first night. */
  function nbaSim() {
    var raw = ($("nbasim") || {}).value || "", d = null;
    try { d = raw ? JSON.parse(raw) : null; } catch (e) { d = null; }
    return d && d.own ? d : null;
  }
  function nbaSimOver(h, line) {
    if (!h || line === null || line === undefined || line === "" || isNaN(+line)) return null;
    var n = 0, over = 0, push = 0, L = +line;
    h.c.forEach(function (c, i) { n += c; var v = h.lo + i; if (v > L) over += c; else if (v === L) push += c; });
    if (!n) return null;
    var live = n - push;
    return { over: live ? over / live : 0.5, push: push / n, n: n };
  }
  function nbaSimQ(h, p) {
    if (!h) return null;
    var n = h.c.reduce(function (a, b) { return a + b; }, 0), acc = 0;
    for (var i = 0; i < h.c.length; i++) { acc += h.c[i]; if (acc >= p * n) return h.lo + i; }
    return h.lo + h.c.length - 1;
  }
  function nbaSimMean(h) {
    if (!h) return null;
    var n = 0, s = 0;
    h.c.forEach(function (c, i) { n += c; s += c * (h.lo + i); });
    return n ? s / n : null;
  }
  function nbaSimBand(p, bands) {
    var c = Math.max(p, 1 - p), b = bands || [[0.7, "STRONG"], [0.65, "BET"], [0.6, "LEAN"]];
    for (var i = 0; i < b.length; i++) if (c >= b[i][0]) return b[i][1];
    return "no call";
  }
  /* the worth (26 Oct 2026): the team totals' shrink depends on the view and the side (nbasim.SHRINK); a row stored before
     the split lacks the new keys, so the measured defaults stand in. The band is read off the WORTH, not the raw chance,
     so a 71% that is worth 56% reads as no call and a 57% worth 61% reads LEAN: the replay's answer, not the sim's say-so */
  /* The home side's boost withdrawn (11 Nov 2026). The anchored home team total carried 1.5: the replay had its calls
     landing 60.7% and 59.0% over two seasons. The lines it was replayed on were not the book's. The season pull kept one
     line a book as the FIRST point listed with the LAST over and under prices, and the one book it read in 2025-26 was
     BetRivers on 673 of 674 games, which lists four or five team-total points a side. This season's rows keep every point,
     so the fault can be replayed on them: the point that pull would have kept is BetRivers' main line on three sides in
     ten and one or two points off it on the rest, a "gap" of a point or more shows on 63% of sides where the main line
     shows one on 2%, and the call on the kept point lands 111-77 (59.0%), +23.0 units at the prices kept beside it and
     +0.9 at the point's own. So the boost measured the fault, not the sim: an alternate's number at another line's price.
     The home side reads at the 0.3 of its two siblings on every row, whatever shrink the slate stored with it
     (NBA_SIM_SHRINK_RULES), and the record keeps what the boost would have called as a watch, so the place can be earned
     back on lines that are the book's. The gap rule below went the same way for the same reason */
  var NBA_SIM_SHRINK_DEFAULT = { team: 0.3, team_away: 0.3, team_own: 0.3 };
  var NBA_SIM_SHRINK_RULES = { team: 0.3 };   // the page's word over the row's: every slate written before 11 Nov 2026 stored 1.5
  var NBA_SIM_TEAM_WAS = 1.5;                 // the withdrawn boost, kept to tally what it would have called
  function nbaSimWorth(p, kind, shrink) { var k = NBA_SIM_SHRINK_RULES[kind]; if (k === undefined || k === null) k = (shrink || {})[kind]; if (k === undefined || k === null) k = NBA_SIM_SHRINK_DEFAULT[kind]; if (k === undefined || k === null) k = 1; return Math.max(0, Math.min(1, 0.5 + (p - 0.5) * k)); }
  function nbaSimTeamKind(view, key) { return view === "own" ? "team_own" : key === "away_total" ? "team_away" : "team"; }
  /* every call the row's lines allow, from one view's histograms: {key, view, label, line, side, p, worth, band, push} */
  var NBA_SIM_ML_OFF = "2026-12-02";
  function nbaSimCalls(sim, lines, view) {
    var H = sim[view]; if (!H) return [];
    var out = [], bands = sim.bands, shrink = sim.shrink || {};
    var add = function (key, kind, label, line, r, first, second) {
      if (!r) return;
      var p = r.over, side = p >= 0.5 ? first : second, prob = p >= 0.5 ? p : 1 - p, worth = nbaSimWorth(prob, kind, shrink);
      out.push({ key: key, view: view, label: label, line: line, side: side, p: prob, worth: worth, band: nbaSimBand(worth, bands), push: r.push });
    };
    add("total", "total", "Total", lines.total, nbaSimOver(H.total, lines.total), "OVER", "UNDER");
    add("h1", "h1", "First half", lines.h1, nbaSimOver(H.h1, lines.h1), "OVER", "UNDER");
    if (lines.sp !== null && lines.sp !== undefined && lines.sp !== "" && !isNaN(+lines.sp)) add("spread", "spread", "Spread", +lines.sp, nbaSimOver(H.margin, -(+lines.sp)), "HOME", "AWAY");
    if (view === "own") {
      add("ml", "ml", "Moneyline", null, nbaSimOver(H.margin, 0), "HOME", "AWAY");
      /* the price decides (23 Nov 2026, the user, quoting a professional: "its not to ask who will win, but can they cover the
         spread"). The moneyline was banded by its chance alone, so a favourite the runs made 78% read STRONG at a price that
         asked 80%. On the 206 games graded to 22 Nov those calls went 87-32 and lost 3.1 units; the 88 of them whose price
         asked more than the chance went 66-22, right about the winner three times in four, and lost 5.5; the 31 the price
         allowed went 21-10 for +2.3 (lab sim_ml_price.py). So with a price on the row the call stands only where the worth
         beats what the price needs; `was` keeps the band it would have had, for the record's line on the rest */
      var ml = out[out.length - 1], px = ml && ml.key === "ml" ? (ml.side === "HOME" ? lines.hml : lines.aml) : null;
      if (px !== null && px !== undefined && px !== "" && isFinite(+px) && +px) {
        ml.price = +px; ml.need = implied(+px); ml.was = ml.band;
        if (ml.worth <= ml.need) ml.band = "no call";
        /* and from 2 Dec 2026 no call at all where a price is on the row (the user: "I still think my simulation or the model itself is
           still relying on ODDS instead of what the actual outcome will most likely be"). The season's 268 games with the runs and both
           prices say the reverse (lab human1.py): the price is the better forecast of the winner (Brier 0.2046 against the runs' 0.2243);
           the two together put 1.75 on the price and -0.82 on the runs; where the runs stood five points or more from the price their
           side won 46 of 146 where they said 48.9% and the price 37.2%; and the calls the rule above let stand went 27-17, 61.4% where
           the runs said 69.6% and the price's own chance was 61.3% (the STRONG ones 10-8 at 77% said, and 1-5 on the third engine).
           They win at the price's rate, not their own, so the chance is shown and is no call. A row before that night reads as given */
        else if ((lines.gdate || "") >= NBA_SIM_ML_OFF && ml.band !== "no call") { ml.band = "no call"; ml.off = true; }
      }
    }
    if (lines.away_tt) add("away_total", nbaSimTeamKind(view, "away_total"), "Away team total", lines.away_tt.line, nbaSimOver(H.away, lines.away_tt.line), "OVER", "UNDER");
    if (lines.home_tt) add("home_total", nbaSimTeamKind(view, "home_total"), "Home team total", lines.home_tt.line, nbaSimOver(H.home, lines.home_tt.line), "OVER", "UNDER");
    return out;
  }
  /* the team totals (26 Oct 2026): the book's main line on each side from the row's odds JSON (the carded book first, the
     point whose two prices sit closest together; the shop also lists the alternates). The replay of 588 games of 2025-26
     found the book's team-total line sitting off the number the game's total and spread imply, and the anchored sim's call
     landing 60.7% at home and 53.9% away, so these two get their own rows and their own record. That replay's lines were
     not the book's (11 Nov 2026, the note above NBA_SIM_SHRINK_RULES): the rows and the record stay, the edge does not.
     This picker is the guard the season pull lacked: of the points a book lists, the one priced nearest even */
  function nbaTeamTotalLine(oddsRaw, side) {
    var o = null;
    try { o = oddsRaw ? JSON.parse(oddsRaw) : null; } catch (e) { o = null; }
    var t = o && o.team && o.team[side];
    if (!t) return null;
    var pick = function (bk) {
      var byPt = {};
      (t.OVER || []).forEach(function (x) { if (x[0] === bk && x[2] !== null && x[2] !== undefined) (byPt[x[2]] = byPt[x[2]] || {}).over = x[1]; });
      (t.UNDER || []).forEach(function (x) { if (x[0] === bk && x[2] !== null && x[2] !== undefined) (byPt[x[2]] = byPt[x[2]] || {}).under = x[1]; });
      var best = null;
      Object.keys(byPt).forEach(function (pt) {
        var e = byPt[pt];
        if (e.over === undefined || e.under === undefined) return;
        var gap = Math.abs((+e.over) - (+e.under));
        if (!best || gap < best.gap) best = { line: +pt, op: +e.over, up: +e.under, gap: gap, book: bk };
      });
      return best;
    };
    var books = [o.book].concat((t.OVER || []).map(function (x) { return x[0]; })).filter(function (b, i, a) { return b && a.indexOf(b) === i; });
    for (var i = 0; i < books.length; i++) { var b = pick(books[i]); if (b) return b; }
    return null;
  }
  /* a call on the record (11 Nov 2026, the user: "fix the NBA record so tiles count only real calls"). The NBA card reads the
     book's own number on the spread, the first half and most totals and moneylines, and its "pick" there is only the closer of
     two sides neither of which is priced below its chance (the note on the market says so). The record's tiles had counted
     every row: on the 160 games to 10 Nov the moneyline's line read 79-81 for -28.9 units, of which 130 rows were no call (35
     long dogs among them, 3-32 for -24.8) and 29 were calls (11-18, -6.7); the spread's 73-86-1 and the first half's 80-80
     were a coin less the price on a side nobody had called. A call is a side priced below the sheet's chance (an edge above
     zero) or one a verdict sits on; the rest is listed under the tile as no call and left out of its count. The watches that
     read both sides of a market (Pinnacle's shade, the short dog, the 54%+ line) keep every game. No
     chance and no pick moves: this is the record's arithmetic alone */
  function nbaIsCall(mk) { return !!mk && ((mk.edge !== null && mk.edge !== undefined && mk.edge > 1e-9) || !!bandOf(mk)); }
  /* the gap rule (26 Oct 2026): the book's team total against the number the game's own total and spread imply, (total -/+
     spread) / 2. Two seasons of closes: a home line a point or more ABOVE the implied went under 62.1% and 63.2% of the time
     (169 and 247 games), a point or more BELOW went over 68.1% and 63.1% (94 and 195); the away side 55.4% / 56.8% and
     57.1% / 56.5%; the slope of the over's chance on the gap -0.080 and -0.057 a point at home (t -5.1, -5.7), -0.036 and
     -0.030 away (t -2.4, -2.8). Scored: a gap of a point or more is a call, and the record keeps it from the first night */
  /* A watch from 11 Nov 2026, shown and not scored. The re-test (slate.py nba-gap-retest, the user's file of 674 games of
     2025-26) held every team-total line against three numbers. As the backtest had it the call went 278-177 at home
     (61.1%, t -5.2 on the gap), and every one of those lines but two was BetRivers'. BetRivers against its OWN total and
     spread: 177-107 (62.3%), a gap of a point or more on 73% of lines, sd 1.95. DraftKings, ESPN BET and FanDuel against
     theirs: 114-96, 164-150 and 72-62 at home, 100-102, 178-164 and 65-65 away, a gap on 20 to 47% of lines, sd 0.8 to 0.9,
     no slope above t 1.3. One call a game at the apps (FanDuel, DraftKings, BetMGM): 136-117 at home (53.8%, +3.4 units)
     and 130-123 away (-7.7) against the book's own number, 104-93 (-1.2) and 103-97 (-5.9) against the other books'
     middle. So the edge was one book's line, and that line was not the book's: the season pull kept the first point
     BetRivers listed with another point's prices (the note above NBA_SIM_SHRINK_RULES has the replay of the fault on this
     season's rows, where the call on the kept point is worth +23.0 units at the kept prices and +0.9 at its own). On the
     books' own lines the gap is a coin less the price. The number, the gap and the side still show on the Simulation
     card, the signal is gold, the Take button stays, and the record keeps counting both sides: a book that hangs a line
     a point off its own numbers can still earn the rule back.
     2024-25 read the same day (554 games, the user's two files and ledger): BetRivers' line again, on 552 of them, 142-92
     at home as it was scored and 152-106 against its own numbers; at the apps the home call LOST, 76-93 (-25.7 units), and
     the away call went 92-87. Two seasons at the apps, one call a game: 212-210 at home (-22.3 units) and 222-210 away
     (-13.6) against the book's own number, 176-190 (-34.8) and 194-179 (-7.8) against the other books' middle. In that
     file BetRivers' stored point sits a point or more off DraftKings' and FanDuel's line on 65% of sides, and where it does
     the stored price belongs to a point on the other side of the main line four times in five. The 53.8% at home in
     2025-26 was one season's noise */
  var NBA_TT_GAP = 1.0;
  function nbaTeamTotalGap(tt, total, sp, side) {
    if (!tt || total === null || total === undefined || sp === null || sp === undefined || isNaN(+total) || isNaN(+sp)) return null;
    var implied = side === "HOME" ? (+total - +sp) / 2.0 : (+total + +sp) / 2.0, gap = tt.line - implied;
    return { implied: Math.round(implied * 10) / 10, gap: Math.round(gap * 10) / 10, call: gap >= NBA_TT_GAP ? "UNDER" : gap <= -NBA_TT_GAP ? "OVER" : null };
  }
  function nbaSimLinesFrom(inputs) {
    var oddsRaw = inputs.odds || "";
    var total = blank(inputs.line) ? null : +inputs.line, sp = blank(inputs.sp) ? null : +inputs.sp;
    var out = { total: total, h1: blank(inputs.h1line) ? null : +inputs.h1line, sp: sp, away_tt: nbaTeamTotalLine(oddsRaw, "AWAY"), home_tt: nbaTeamTotalLine(oddsRaw, "HOME"),
                hml: blank(inputs.hml) ? null : +inputs.hml, aml: blank(inputs.aml) ? null : +inputs.aml,   // each side's moneyline price: the sim's call there is read against it (23 Nov 2026)
                gdate: inputs.gdate || "" };   // the game's date: the moneyline's own rule turns on it (2 Dec 2026)
    if (out.away_tt) out.away_tt.rule = nbaTeamTotalGap(out.away_tt, total, sp, "AWAY");
    if (out.home_tt) out.home_tt.rule = nbaTeamTotalGap(out.home_tt, total, sp, "HOME");
    return out;
  }
  function nbaSimLinesFromForm() { return nbaSimLinesFrom({ line: $("line").value, h1line: $("h1line").value, sp: $("sp").value, odds: ($("odds") || {}).value || "", hml: ($("hml") || {}).value, aml: ($("aml") || {}).value, gdate: ($("gdate") || {}).value || "" }); }
  function nbaSimChip(c) {
    if (!c) return '<span class="dim">—</span>';
    var cls = c.band === "no call" ? "simno" : c.band === "LEAN" ? "simlean" : c.band === "BET" ? "simbet" : "simstrong";
    return '<span class="simchip ' + cls + '"><b>' + esc(c.side) + '</b> ' + (100 * c.p).toFixed(0) + '%</span>' +
           (c.band !== "no call" ? ' <span class="tag">' + esc(c.band) + '</span>' : '') +
           ' <span class="dim">worth ' + (100 * c.worth).toFixed(0) + '%</span>';
  }
  /* the two files go together (27 Nov 2026). The user copied the slate.py of 23 Nov into his folder and left the old nbasim.py beside
     it, so the rows of 23, 24 and 25 Nov carry engine 3's mean for the men out under an engine number of 2: the rest in them is
     engine 2's and the other side's share of the men out was never played. A block like that is named: "engine 2", else "" */
  function nbaSimMixed(sim) { return sim && sim.out_mean !== undefined && sim.out_mean !== null && !(+sim.v >= 3) ? "engine " + (+sim.v || 0) : ""; }
  function nbaSimPanel() {
    var el = $("nbaSimPanel"); if (!el) return;
    var sim = nbaSim();
    if (!sim) { el.innerHTML = "No simulation on the row — load the slate and Fill form, and the game's runs come with it."; return; }
    var f = readNba(), away = f.away || "Away", home = f.home || "Home";
    var lines = nbaSimLinesFromForm(), own = sim.own, mkt = sim.mkt;
    var calls = { own: {}, mkt: {} };
    nbaSimCalls(sim, lines, "own").forEach(function (c) { calls.own[c.key] = c; });
    if (mkt) nbaSimCalls(sim, lines, "mkt").forEach(function (c) { calls.mkt[c.key] = c; });
    /* the layout (26 Oct 2026, the user: "off centred and a tiny bit hard to read"): four tiles for the game, one line
       of context, a three-column table that fits the card (the market and its line in the first column, a chip with its
       band and worth under it in each view's column), the medians as a small table, the profiles last */
    var fmt1 = function (x) { return x === null || x === undefined ? "?" : (+x).toFixed(1); };
    var mA = nbaSimMean(own.away), mH = nbaSimMean(own.home), mg = nbaSimMean(own.margin);
    var tile = function (k, v, s, cls) { return '<div class="simtile' + (cls ? ' ' + cls : '') + '"><div class="k">' + k + '</div><div class="v">' + v + '</div>' + (s ? '<div class="s">' + s + '</div>' : '') + '</div>'; };
    var h = '<div class="simtiles">' +
            tile("Total", nbaSimQ(own.total, 0.5), 'middle half ' + nbaSimQ(own.total, 0.25) + '–' + nbaSimQ(own.total, 0.75)) +
            tile("Margin", esc(mg >= 0 ? home : away) + ' by ' + Math.abs(mg).toFixed(1), esc(away) + ' ' + fmt1(mA) + ' · ' + esc(home) + ' ' + fmt1(mH)) +
            tile(esc(home) + " wins", (100 * (nbaSimOver(own.margin, 0) || {}).over).toFixed(0) + '%', 'of the runs · the price decides the bet') +
            tile("Overtime", (100 * (own.ot || 0)).toFixed(1) + '%', '') + '</div>';
    h += '<div class="simmeta"><b>' + String(sim.runs).replace(/\B(?=(\d{3})+(?!\d))/g, ",") + ' games</b>, the sim\'s own view. ' +
         (sim.anchor ? 'Anchored to ' + esc(sim.anchor.book) + '\'s ' + esc(String(sim.anchor.total)) + (sim.anchor.sp !== null && sim.anchor.sp !== undefined ? ' / ' + (sim.anchor.sp > 0 ? '+' : '') + esc(String(sim.anchor.sp)) : '') + ' for the market view.' : 'No book on the scoreboard at the run: no market view.') +
         (sim.level && sim.level.ortg ? ' The ratings ride the league\'s level of the last fortnight, ' + esc(String(sim.level.ortg)) + ' per 100 at ' + esc(String(sim.level.pace)) + ' possessions (30 Oct 2026).' : '') +
         (sim.v >= 3 ? ' Engine 3 (23 Nov 2026): the men out are priced against tonight\'s slate and a tired club the way the close prices it, part off a club\'s own scoring and part on the other side\'s, so the total sits on the books\' line where engine 2 sat 4 points under it.'
          : sim.v >= 2 ? ' Engine 2: score effects, the market\'s shape (30 Oct 2026).' : '') + '</div>';
    var mixed = nbaSimMixed(sim);
    if (mixed) h += '<div class="simmeta simold"><b>Old nbasim.py.</b> This game was run by the new slate.py with ' + esc(mixed) + ' of nbasim.py beside it: its rest is that engine\'s and the other side\'s share of the men out was not played. The two files go together. Copy the nbasim.py that came with slate.py into the folder and run the slate again (it is free).</div>';
    h += '<div id="nbaVoices"></div>';   // the three voices on the total (28 Oct 2026), filled once the sheet has scored this render
    var takeRow = nbaSimTakeRow(f);   // the card row this game is on, if any: a sim call is taken on the row (26 Oct 2026)
    var cell = function (c) {
      if (!c) return '<span class="dim">—</span>';
      var cls = c.band === "no call" ? "simno" : c.band === "LEAN" ? "simlean" : c.band === "BET" ? "simbet" : "simstrong";
      return '<span class="simchip ' + cls + '"><b>' + esc(c.side) + '</b> ' + (100 * c.p).toFixed(0) + '%</span>' +
             '<div class="simsub">' + (c.band !== "no call" ? esc(c.band) + ' · ' : '') + 'worth ' + (100 * c.worth).toFixed(0) + '%' +
             (c.key === "ml" && c.need !== undefined ? ' · ' + sgn(c.price, 0) + ' needs ' + (100 * c.need).toFixed(1) + '%' + (c.worth > c.need ? (c.off ? ': no call from 2 Dec 2026, the price is the better read of who wins' : '') : ': the price asks more, no call') : '') + '</div>' +
             '<div class="simtake">' + nbaSimTakeBtn(takeRow, c.view, c.key, c.side) + '</div>';
    };
    h += '<table class="form simtab"><thead><tr><th>Market</th><th>The sim\'s own view</th><th>Anchored to the market</th></tr></thead><tbody>';
    [["total", "Total", lines.total], ["h1", "First half", lines.h1], ["spread", "Spread (home)", lines.sp], ["ml", "Moneyline", null],
     ["away_total", esc(away) + " team total", lines.away_tt ? lines.away_tt.line : null], ["home_total", esc(home) + " team total", lines.home_tt ? lines.home_tt.line : null]].forEach(function (m) {
      var first = '<div class="mkname">' + m[1] + '</div>';
      if (m[2] === null || m[2] === undefined) {
        if (m[0] !== "ml") first += '<div class="mkline dim">no line on the row' + (/_total$/.test(m[0]) ? ' (the odds run brings it)' : '') + '</div>';
      } else {
        first += '<div class="mkline">' + esc(String(m[2]));
        if (/_total$/.test(m[0])) {
          var tt = m[0] === "away_total" ? lines.away_tt : lines.home_tt;
          first += ' <span class="dim">' + esc(tt.book) + ' ' + (tt.op > 0 ? '+' : '') + tt.op + '/' + (tt.up > 0 ? '+' : '') + tt.up + '</span></div>';
          if (tt.rule) {
            first += '<div class="ttgap">implied <b>' + tt.rule.implied + '</b>, gap <b>' + (tt.rule.gap > 0 ? '+' : '') + tt.rule.gap + '</b> · ' +
                     (tt.rule.call ? '<span class="simchip simwatch gaprule"><b>' + tt.rule.call + '</b> by the gap</span> <span class="dim">a watch, not scored</span> ' + nbaSimTakeBtn(takeRow, "gap", m[0], tt.rule.call) : '<span class="dim">inside a point</span>') + '</div>';
          }
        } else {
          first += '</div>';
        }
      }
      h += '<tr><td>' + first + '</td><td>' + cell(calls.own[m[0]]) + '</td><td>' + (m[0] === "ml" ? '<span class="dim">the own view\'s</span>' : cell(calls.mkt[m[0]])) + '</td></tr>';
    });
    h += '</tbody></table>';
    /* how to read the table (23 Nov 2026): the professional's rule the user brought, and what the play-out of three seasons says of each row */
    h += '<div class="simmeta simread"><b>Can they cover.</b> Every row asks one thing of a side: does it beat its number at its price. Who wins is not the bet. ' +
         'Played out on 2,444 games of three seasons, the runs\' own side covered the closing spread 701-691 and beat the closing total 737-751 at 55% and up, a coin, so the own view makes no call there (worth 50%). ' +
         'Its win chance runs a little low (its favourite at 65.7% won 68.5%) and is a call only where it beats what the price needs: this season the favourites it liked at a price that asked more went 66-22 and lost 5.5 units. From 2 Dec 2026 its moneyline is no call at all where a price is on the row: the calls the price had allowed went 27-17, 61.4% where the runs said 69.6% and the price\'s own chance was 61.3%, so they win at the price\'s rate and not their own.</div>';
    var V = mkt || own, tag = mkt ? "anchored to the market" : "the own view";
    var tot = nbaSimQ(V.total, 0.5);
    h += '<table class="form simq"><thead><tr><th>Medians, ' + tag + '</th><th>Q1</th><th>Q2</th><th>Q3</th><th>Q4</th><th>1H</th><th>2H</th><th>' + esc(away) + '</th><th>' + esc(home) + '</th></tr></thead><tbody><tr><td class="dim">' +
         (tot ? 'the fourth ' + (100 * nbaSimQ(V.q[3], 0.5) / tot).toFixed(1) + '% of the game' : '') + '</td>' +
         (V.q || []).map(function (q) { return '<td>' + nbaSimQ(q, 0.5) + '</td>'; }).join('') +
         '<td>' + nbaSimQ(V.h1, 0.5) + '</td><td>' + nbaSimQ(V.h2, 0.5) + '</td><td>' + nbaSimQ(V.away, 0.5) + '</td><td>' + nbaSimQ(V.home, 0.5) + '</td></tr></tbody></table>';
    h += nbaWindowHtml(sim, takeRow);   // the window on the total as one ticket (29 Oct 2026)
    var pa = sim.prof && sim.prof.away, ph = sim.prof && sim.prof.home;
    if (pa && ph) {
      /* the men out (engine 3, 23 Nov 2026): the club's charge against the mean charge of the clubs on the slate, and what that does to its
         own scoring and to the other side's; a row of engine 2 carries the one number, the whole charge off its own scoring */
      var e3 = sim.out_mean !== undefined && sim.out_mean !== null;
      var outW = function (p) {
        if (!e3 || p.charge === undefined) return p.out ? ', out ' + p.out + ' per 100' : '';
        if (!p.charge && !sim.out_mean) return '';
        return ', men out ' + p.charge + ' per 100 against the slate\'s ' + sim.out_mean + ' (' + sgn(+p.out, 2) + ' its own scoring, ' + sgn(+p.outo || 0, 2) + ' the other side\'s)';
      };
      var restW = function (p) { return (p.b2b ? ', back to back' : '') + (p.r3in4 ? ', third game in four nights' : ''); };
      h += '<div class="simprof dim">Profiles: ' + esc(away) + ' ' + pa.ortg + ' / ' + pa.drtg + ' per 100, pace ' + pa.pace + restW(pa) + outW(pa) +
           ' · ' + esc(home) + ' ' + ph.ortg + ' / ' + ph.drtg + ', pace ' + ph.pace + restW(ph) + outW(ph) +
           (sim.ft_factor && Math.abs(sim.ft_factor - 1) >= 0.02 ? ' · the crew\'s whistle x' + sim.ft_factor : '') + '</div>';
    }
    el.innerHTML = h;
  }
  /* the window on the total (29 Oct 2026, the user: "select the middle half at 221-246 ... over 221 and under 246 as a
     same game parlay"): one ticket, over the low number and under the high, paid when the total lands between them. The
     sim's histogram gives the chance of landing inside any window directly, a push at an integer number set aside (that
     leg voids on most apps, so the half-point numbers are the ones to type). The ANCHORED view prices the ticket, since
     the replay found the own view's centre carries nothing the close does not; the own view's chance is shown beside it.
     The boxes default to the anchored view's middle half on half-point numbers; the price is the app's parlay quote,
     typed. The ticket is taken like a sim call, listed under Taking tonight, graded inside or out, and recorded on its
     own line. Nothing here moves a call or a band. */
  var winCalc = { lo: "", hi: "", price: "" };
  function nbaWindowChance(H, lo, hi) {
    if (!H || !isFinite(lo) || !isFinite(hi) || hi <= lo) return null;
    var n = 0, inside = 0, pLo = 0, pHi = 0;
    H.c.forEach(function (c, i) { n += c; var v = H.lo + i; if (v > lo && v < hi) inside += c; else if (v === lo) pLo += c; else if (v === hi) pHi += c; });
    if (!n) return null;
    return { inside: inside / n, pushLo: pLo / n, pushHi: pHi / n };
  }
  function nbaWindowDefault(sim) {
    var V = (sim && (sim.mkt || sim.own)) || null; if (!V || !V.total) return null;
    return { lo: nbaSimQ(V.total, 0.25) - 0.5, hi: nbaSimQ(V.total, 0.75) + 0.5 };
  }
  function nbaWindowRead(sim) {
    var d = nbaWindowDefault(sim), lo = parseFloat(winCalc.lo), hi = parseFloat(winCalc.hi), price = parseFloat(winCalc.price);
    if (!isFinite(lo) && d) lo = d.lo;
    if (!isFinite(hi) && d) hi = d.hi;
    if (!isFinite(lo) || !isFinite(hi) || hi <= lo) return null;
    var own = nbaWindowChance(sim.own.total, lo, hi), mkt = sim.mkt ? nbaWindowChance(sim.mkt.total, lo, hi) : null;
    if (!own && !mkt) return null;
    return { lo: lo, hi: hi, price: isFinite(price) ? price : null, own: own, mkt: mkt, use: mkt || own, view: mkt ? "mkt" : "own", side: "WINDOW " + lo + "-" + hi };
  }
  function nbaWindowOut(sim) {
    var w = nbaWindowRead(sim);
    if (!w) {
      var d = nbaWindowDefault(sim);
      return '<span class="dim">' + (d ? 'The under number has to sit above the over number.' : 'Type the over number and the under number.') + '</span>';
    }
    var pc = function (p) { return (100 * p).toFixed(1) + "%"; }, u = w.use;
    var h = '<b>Over ' + esc(String(w.lo)) + ' and under ' + esc(String(w.hi)) + '</b>, a ' + (+(w.hi - w.lo).toFixed(1)) + '-point window: lands inside <b>' + pc(u.inside) + '</b>' +
            (w.mkt ? ' anchored to the market' + (w.own ? ' (the sim\'s own view ' + pc(w.own.inside) + ')' : '') : ' by the sim\'s own view') + ' · fair ' + sgn(priceFor(u.inside), 0);
    if (u.pushLo + u.pushHi > 0.0005) h += ' · lands on a number ' + pc(u.pushLo + u.pushHi) + ' (that leg voids on most apps; the half-point numbers are the ones to type)';
    if (w.price !== null) {
      var need = implied(w.price), edge = u.inside - need;
      h += ' · at ' + sgn(w.price, 0) + ' the ticket needs ' + pc(need) + ': <b>' + (edge > 0 ? 'PAYS, ' + sgn(100 * edge, 1) + ' points over the price' : 'the app\'s price, ' + sgn(100 * edge, 1) + ' points') + '</b>';
    } else {
      h += ' · type the app\'s parlay price and the edge reads here';
    }
    return h;
  }
  function nbaWindowHtml(sim, takeRow) {
    var d = nbaWindowDefault(sim), w = nbaWindowRead(sim);
    return '<div class="midcalc simwin"><b>The window</b> <span class="dim">· one ticket, over the low number and under the high, a same-game parlay · the boxes start at the middle half' + (sim.mkt ? ' anchored to the market' : '') + '</span><div class="midcalcrow">' +
           '<input id="winLo" inputmode="decimal" placeholder="' + (d ? 'over ' + d.lo : 'over') + '" value="' + esc(winCalc.lo) + '"><input id="winHi" inputmode="decimal" placeholder="' + (d ? 'under ' + d.hi : 'under') + '" value="' + esc(winCalc.hi) + '">' +
           '<input id="winPrice" inputmode="numeric" placeholder="parlay price" value="' + esc(winCalc.price) + '"><div class="simtake">' + nbaSimTakeBtn(takeRow, "window", "total", w ? w.side : "WINDOW") + '</div></div>' +
           '<div id="winOut">' + nbaWindowOut(sim) + '</div></div>';
  }
  /* the simulation's calls you take (26 Oct 2026, the user: "lets say I decide to go with the Thunder team total under
     119.5 at 72%, I would like to be able to select from this field too for tracking purposes and to show on the take for
     the home screen"): a Take button under every chip on the Simulation card and beside the gap rule's call. The mark
     lives on the card row (row.simTakes), one per view, market and side, and keeps the call as shown when it was
     marked: the line, the book's price on that side, the sim's chance, its worth and its band, with the pick in words.
     The game has to be on the card first, since the row is where the mark and the finals live. Listed under Taking
     tonight with the rest, graded off the row's finals the way the sim record grades (the half from the half-time
     score), on its own tile in What you took. Nothing here changes a call or a band. */
  function nbaSimTakeRow(f) {
    var away = (f && f.away) || $("away").value, home = (f && f.home) || $("home").value, gdate = $("gdate").value;
    if (!away || !home) return null;
    return card.filter(function (r) { return r.sport === "NBA" && sameGame(r, { sport: "NBA", gdate: gdate, away: away, home: home }); })[0] || null;
  }
  function nbaSimTakeId(view, key, side) { return view + "|" + key + "|" + side; }
  function nbaSimTakeOf(row, view, key, side) {
    var id = nbaSimTakeId(view, key, side);
    return ((row && row.simTakes) || []).filter(function (t) { return t.id === id; })[0] || null;
  }
  function nbaSimTakeBtn(row, view, key, side) {
    if (!row) return '<button type="button" class="takebtn off" disabled title="Add the game to the card first (Add, or Fill form from the slate and Add); the mark lives on the card row">Take</button>';
    var t = nbaSimTakeOf(row, view, key, side);
    if (isVoid(row) || rowGraded(row)) return t ? '<span class="chip taken">TAKEN</span>' : '';
    return '<button type="button" class="takebtn' + (t ? ' on' : '') + '" data-stake="' + row.id + '|' + view + '|' + key + '|' + side + '" title="' +
           (t ? 'Marked as a bet you are placing: click to unmark it' : 'Mark this call as a bet you are placing') + '">' + (t ? '&#10003; Taking' : 'Take') + '</button>';
  }
  /* the book's price on the call's side, from the form's boxes (the total, the half, the spread and the moneyline) or the team total's own line */
  function nbaSimPriceOf(key, side, lines, inp) {
    var v = key === "total" ? (side === "OVER" ? inp.op : inp.up) : key === "h1" ? (side === "OVER" ? inp.h1op : inp.h1up) : key === "spread" ? (side === "HOME" ? inp.sph : inp.spa)
          : key === "ml" ? (side === "HOME" ? inp.hml : inp.aml) : (function () { var tt = key === "away_total" ? lines.away_tt : lines.home_tt; return tt ? (side === "OVER" ? tt.op : tt.up) : null; })();
    return v === null || v === undefined || v === "" || isNaN(+v) ? null : +v;
  }
  function nbaSimPickText(key, side, line, away, home) {
    if (key === "total") return "Total " + side + " " + line;
    if (key === "h1") return "First half " + side + " " + line;
    if (key === "spread") return (side === "HOME" ? home + " " + fmtLine(+line) : away + " " + fmtLine(-(+line)));
    if (key === "ml") return (side === "HOME" ? home : away) + " ML";
    return (key === "away_total" ? away : home) + " team total " + side + " " + line;
  }
  function toggleSimTake(spec) {
    var p = String(spec).split("|"), row = card.filter(function (r) { return String(r.id) === p[0]; })[0]; if (!row) return;
    var view = p[1], key = p[2], side = p[3], id = nbaSimTakeId(view, key, side);
    if (rowGraded(row) || isVoid(row)) { say("<b>" + esc(row.matchup) + "</b> is graded: a bet is marked before the game, not after."); return; }
    var done = function () { save(); render(); renderCard(); renderBoard(); renderCalib(); };
    if (nbaSimTakeOf(row, view, key, side)) {   // marked already: unmark it
      row.simTakes = row.simTakes.filter(function (t) { return t.id !== id; });
      done(); return;
    }
    // mark it as the card shows it now: the call from the form's own runs and lines
    var sim = nbaSim(), lines = nbaSimLinesFromForm(), f = readNba();
    var tt = key === "away_total" ? lines.away_tt : key === "home_total" ? lines.home_tt : null, c = null;
    if (view === "gap") { if (tt && tt.rule && tt.rule.call === side) c = { line: tt.line, p: null, worth: null, band: "gap watch" }; }
    else if (view === "agree") {   // the agreement rule (28 Oct 2026): read off the ROW, so the board's card takes it whatever game the form holds
      var V = nbaVoices(row);
      if (V && V.fires && V.side === side && key === "total") c = { line: V.line, p: side === "OVER" ? V.sim.p : 1 - V.sim.p, worth: null, band: "agreement" };
    }
    else if (view === "middle") {   // the middle's second leg (28 Oct 2026): the number, the price and the app from the watch, paired with the leg held
      var W = nbaMiddleWatch(row).filter(function (x) { return x.side === side && String(x.other.point) === p[4] && x.other.book === p[6] && String(x.leg.id) === p[7]; })[0];
      if (W && W.m.pays) c = { line: W.other.point, p: W.second, worth: null, band: "middle", price: W.other.price, book: W.other.book, with: { side: W.leg.side, line: W.leg.line, price: W.leg.price, how: W.leg.how }, pair: { pBoth: +W.m.pBoth.toFixed(4), ev: +W.m.ev.toFixed(4), gap: W.m.gap, mu: W.mu } };
    }
    else if (view === "window") {   // the window on the total as one ticket (29 Oct 2026): the boxes as they stand, the anchored chance
      var Wn = sim ? nbaWindowRead(sim) : null;
      if (Wn && Wn.side === side) c = { line: Wn.lo + "-" + Wn.hi, p: Wn.use.inside, worth: Wn.use.inside, band: "window", price: Wn.price, lo: Wn.lo, hi: Wn.hi, winView: Wn.view };
    }
    else if (view === "call") {   // a call on the game (12 Nov 2026): the best number or the likelier winner, at the app, the line and the price its card shows
      var Ks = nbaCallKinds(row).filter(function (x) { return (x.kind === "rest" || x.kind === "number" || x.kind === "winner") && x.key === key && x.side === side; });
      var G = nbaCallOf(row), K = Ks.filter(function (x) { return G && x.kind === G.kind; })[0] || Ks[0];   // the kind whose card is shown: the rest call where it and the best number both say the over, the best number where the rest call is cold
      if (K) c = { line: K.kind === "winner" ? null : K.line, p: K.p, worth: null, band: K.kind === "number" ? "value" : K.kind === "rest" ? "rest" : "lean", price: K.price, book: K.app, call: K.kind };
    }
    else if (view === "h1") {   // a first-half best bet (23 Nov 2026): the kind's own number, app and price as its card shows them
      var Hk = nbaH1Kinds(row).filter(function (x) { return x.key === key && x.side === side; })[0];
      if (Hk) c = { line: Hk.line, p: null, worth: null, band: "first half", price: Hk.price, book: Hk.app, call: Hk.kind, text: Hk.pick };
    }
    else if (sim) c = nbaSimCalls(sim, lines, view).filter(function (x) { return x.key === key && x.side === side; })[0] || null;
    if (!c) { say("That call is not on the card as shown now; put the line back and take it again."); return; }
    var inp = view === "agree" ? { op: (row.inputs || {}).op, up: (row.inputs || {}).up }
            : { op: $("op").value, up: $("up").value, h1op: $("h1op").value, h1up: $("h1up").value, sph: $("sph").value, spa: $("spa").value, hml: $("hml").value, aml: $("aml").value };
    var take = { id: id, view: view, key: key, side: side, line: c.line, price: (view === "middle" || view === "window" || view === "call" || view === "h1") ? c.price : nbaSimPriceOf(key, side, lines, inp),
                 p: c.p === null ? null : +(+c.p).toFixed(4), worth: c.worth === null ? null : +(+c.worth).toFixed(4), band: c.band,
                 pick: view === "middle" ? "Total " + side + " " + c.line + " at " + bookName(c.book) + " (the middle with " + c.with.side + " " + c.with.line + ")"
                     : view === "window" ? "Total window " + c.lo + "-" + c.hi + " (over the low, under the high), one ticket"
                     : view === "call" ? (c.call !== "winner" ? "Total " + side + " " + c.line : (side === "HOME" ? row.home : row.away) + " ML") + (c.book ? " at " + bookName(c.book) : "")
                     : view === "h1" ? c.text + (c.book ? " at " + bookName(c.book) : "")
                     : nbaSimPickText(key, side, c.line, f.away || row.away, f.home || row.home), at: new Date().toISOString() };
    if (view === "middle") { take.book = c.book; take.with = c.with; take.pair = c.pair; }
    if (view === "window") { take.lo = c.lo; take.hi = c.hi; take.winView = c.winView; }
    if (view === "call" || view === "h1") { take.book = c.book; take.call = c.call; }
    row.simTakes = (row.simTakes || []).concat([take]);
    done();
  }
  /* a taken call's result off the row's finals, the sim record's reading: the half from the half-time score */
  function nbaSimTakeRes(t, row) {
    var fin = (row && row.finals) || {};
    if (fin.void) return null;
    var fa = parseFloat(fin.fa), fh = parseFloat(fin.fh);
    if (!isFinite(fa) || !isFinite(fh)) return null;
    var cmp = function (v, line, over) { if (v === line) return "push"; return ((v > line) === over) ? "win" : "loss"; };
    if (t.view === "window") { var tw = fa + fh; if (tw === +t.lo || tw === +t.hi) return "push"; return (tw > +t.lo && tw < +t.hi) ? "win" : "loss"; }   // inside the window wins the ticket (29 Oct 2026)
    if (t.key === "total") return cmp(fa + fh, +t.line, t.side === "OVER");
    if (t.key === "h1") { var f5a = parseFloat(fin.f5a), f5h = parseFloat(fin.f5h); if (!isFinite(f5a) || !isFinite(f5h)) return null; return cmp(f5a + f5h, +t.line, t.side === "OVER"); }
    if (t.key === "spread") { var m = fh - fa + +t.line; if (m === 0) return "push"; return ((m > 0) === (t.side === "HOME")) ? "win" : "loss"; }
    if (t.key === "ml") { if (fa === fh) return "push"; return ((fh > fa) === (t.side === "HOME")) ? "win" : "loss"; }
    if (t.key === "h1_away" || t.key === "h1_home") { var h5a = parseFloat(fin.f5a), h5h = parseFloat(fin.f5h); if (!isFinite(h5a) || !isFinite(h5h)) return null; return cmp(t.key === "h1_away" ? h5a : h5h, +t.line, t.side === "OVER"); }   // a club's own first half (23 Nov 2026)
    if (t.key === "away_total") return cmp(fa, +t.line, t.side === "OVER");
    if (t.key === "home_total") return cmp(fh, +t.line, t.side === "OVER");
    return null;
  }
  function nbaSimTakeViewLabel(view) { return view === "own" ? "the sim's own view" : view === "mkt" ? "anchored to the market" : view === "agree" ? "the agreement rule, the sim and the crew" : view === "middle" ? "the middle's second leg" : view === "window" ? "the window, one ticket (anchored to the market)" : view === "call" ? "a call on the game" : view === "h1" ? "a first-half best bet" : "the gap, a watch"; }
  function nbaSimTakeFrom(t) { return (t && (t.view === "call" || t.view === "h1") ? "" : "the simulation, ") + nbaSimTakeViewLabel(t && t.view); }   // whose call it was, in words: a call on the game is the board's, not the simulation's (12 Nov 2026)
  /* the record: every graded NBA row's sim calls at LEAN or better, says against does by view, market and band */
  function nbaSimUnits(price, win) { var p = +price; if (!p || isNaN(p)) p = -110; return win ? (p > 0 ? p / 100 : 100 / -p) : -1; }
  function nbaSimRecordHtml() {
    var rows = card.filter(function (r) { return r.sport === "NBA" && rowGraded(r) && r.inputs && (r.inputs.nbasim || (r.simTakes || []).some(function (t) { return t.view === "middle" || t.view === "window"; })); });
    if (!rows.length) return '';
    var T = {}, n = 0, G = { HOME: { n: 0, w: 0, units: 0 }, AWAY: { n: 0, w: 0, units: 0 } }, gn = 0;
    var A = { 2: { n: 0, w: 0, units: 0 }, 3: { n: 0, w: 0, units: 0 } }, an = 0;   // the agreement rule's own tally (28 Oct 2026)
    var B = { n: 0, w: 0, says: 0, units: 0 };   // the withdrawn boost (11 Nov 2026): what the anchored home team total would have called at 1.5 and no longer does
    var M = { n: 0, both: 0, half: 0, split: 0, units: 0, first: 0, says: 0 };   // the middles (28 Oct 2026): the pair graded together, and the first leg alone
    var Wd = { n: 0, w: 0, p: 0, says: 0, units: 0 };   // the windows (29 Oct 2026): one ticket, inside or out
    var Po = { n: 0, w: 0, says: 0, units: 0 };   // the moneyline calls off from 2 Dec 2026: the runs' favourite at LEAN or better whose chance beat what the price needs
    var Pr = { n: 0, w: 0, says: 0, units: 0 };   // the moneyline calls the price did not allow (23 Nov 2026): the runs' favourite at LEAN or better, its price asking more than its chance
    rows.forEach(function (r) {
      var fin = r.finals || {}, fa = +fin.fa, fh = +fin.fh, half = (fin.f5a !== undefined && fin.f5a !== "" && fin.f5h !== undefined && fin.f5h !== "") ? (+fin.f5a + +fin.f5h) : null;
      (r.simTakes || []).forEach(function (t) {
        if (t.view === "window") {
          var rw = nbaSimTakeRes(t, r); if (!rw) return;
          if (rw === "push") { Wd.p++; return; }
          Wd.n++; Wd.w += rw === "win" ? 1 : 0; Wd.says += t.p || 0.5; Wd.units += rw === "win" ? nbaWinAmount(t.price) : -1;
          return;
        }
        if (t.view !== "middle" || !t.with) return;
        var r2 = nbaSimTakeRes(t, r), r1 = nbaSimTakeRes({ key: "total", side: t.with.side, line: t.with.line }, r);
        if (!r2 || !r1) return;
        var u2 = r2 === "push" ? 0 : r2 === "win" ? nbaWinAmount(t.price) : -1, u1 = r1 === "push" ? 0 : r1 === "win" ? nbaWinAmount(t.with.price) : -1;
        M.n++; M.units += u1 + u2; M.first += u1; M.says += t.pair ? +t.pair.pBoth : 0;
        if (r1 === "win" && r2 === "win") M.both++; else if (r1 === "push" || r2 === "push") M.half++; else M.split++;
      });
      var sim = null; try { sim = JSON.parse(r.inputs.nbasim); } catch (e) { sim = null; }
      if (!sim || !sim.own) return;
      var lines = nbaSimLinesFrom(r.inputs);
      var V = nbaVoices(r);
      if (V && V.fires && V.line !== null && fa + fh !== V.line) {
        var wonA = (fa + fh > V.line) === (V.side === "OVER"), dA = A[V.count === 3 ? 3 : 2];
        dA.n++; dA.w += wonA ? 1 : 0; dA.units += nbaSimUnits(V.side === "OVER" ? r.inputs.op : r.inputs.up, wonA); an++;
      }
      // the gap's own tally: a watch from 11 Nov 2026, counted as it always was
      [["AWAY", lines.away_tt, fa], ["HOME", lines.home_tt, fh]].forEach(function (x) {
        var tt = x[1];
        if (!tt || !tt.rule || !tt.rule.call || x[2] === tt.line) return;
        var won = (x[2] > tt.line) === (tt.rule.call === "OVER"), d = G[x[0]];
        d.n++; d.w += won ? 1 : 0; d.units += nbaSimUnits(tt.rule.call === "OVER" ? tt.op : tt.up, won); gn++;
      });
      ["own", "mkt"].forEach(function (view) {
        nbaSimCalls(sim, lines, view).forEach(function (c) {
          if (view === "mkt" && c.key === "home_total" && c.band === "no call" && lines.home_tt && fh !== c.line &&
              nbaSimBand(Math.max(0, Math.min(1, 0.5 + (c.p - 0.5) * NBA_SIM_TEAM_WAS)), sim.bands) !== "no call") {
            var wonB = (fh > c.line) === (c.side === "OVER");
            B.n++; B.w += wonB ? 1 : 0; B.says += c.p; B.units += nbaSimUnits(c.side === "OVER" ? lines.home_tt.op : lines.home_tt.up, wonB);
          }
          if (view === "own" && c.key === "ml" && c.was && c.was !== "no call" && c.band === "no call" && fa !== fh) {
            var wonP = (fh > fa) === (c.side === "HOME"), prT = c.off ? Po : Pr;
            prT.n++; prT.w += wonP ? 1 : 0; prT.says += c.p; prT.units += nbaSimUnits(c.price, wonP);
          }
          if (c.band === "no call") return;
          var won = null, price = -110;
          if (c.key === "total") { if (fa + fh === c.line) return; won = (fa + fh > c.line) === (c.side === "OVER"); price = c.side === "OVER" ? r.inputs.op : r.inputs.up; }
          else if (c.key === "h1") { if (half === null || half === c.line) return; won = (half > c.line) === (c.side === "OVER"); price = c.side === "OVER" ? r.inputs.h1op : r.inputs.h1up; }
          else if (c.key === "spread") { var m = fh - fa + c.line; if (m === 0) return; won = (m > 0) === (c.side === "HOME"); price = c.side === "HOME" ? r.inputs.sph : r.inputs.spa; }
          else if (c.key === "ml") { if (fa === fh) return; won = (fh > fa) === (c.side === "HOME"); price = c.side === "HOME" ? r.inputs.hml : r.inputs.aml; }
          else if (c.key === "away_total" || c.key === "home_total") {
            var pts = c.key === "away_total" ? fa : fh, tt = c.key === "away_total" ? lines.away_tt : lines.home_tt;
            if (pts === c.line) return;
            won = (pts > c.line) === (c.side === "OVER"); price = c.side === "OVER" ? tt.op : tt.up;
          }
          if (won === null) return;
          var k = view + "|" + c.key + "|" + c.band;
          var d = T[k] || (T[k] = { view: view, key: c.key, band: c.band, n: 0, w: 0, says: 0, units: 0 });
          d.n++; d.w += won ? 1 : 0; d.says += c.p; d.units += nbaSimUnits(price, won); n++;
        });
      });
    });
    if (!n && !gn && !an && !B.n && !M.n && !Wd.n && !Wd.p && !Pr.n) return '';
    var order = { total: 0, h1: 1, spread: 2, ml: 3, away_total: 4, home_total: 5 }, bandOrder = { STRONG: 0, BET: 1, LEAN: 2 },
        label = { total: "Total", h1: "First half", spread: "Spread", ml: "Moneyline", away_total: "Away team total", home_total: "Home team total" };
    var h = '<div class="simrec"><div class="calibhead">SIMULATION · says against does, every call at LEAN or better</div>';
    ["own", "mkt"].forEach(function (view) {
      var ks = Object.keys(T).filter(function (k) { return T[k].view === view; }).sort(function (a, b) { return (order[T[a].key] - order[T[b].key]) || (bandOrder[T[a].band] - bandOrder[T[b].band]); });
      if (!ks.length) return;
      h += '<div class="simrecview">' + (view === "own" ? "The sim's own view" : "Anchored to the market") + '</div><table class="form simrectab"><thead><tr><th>Market</th><th>Band</th><th>Record</th><th>Says</th><th>Does</th><th>Units</th></tr></thead><tbody>';
      ks.forEach(function (k) {
        var d = T[k], does = d.w / d.n, says = d.says / d.n, cls = d.units > 0 ? "good" : d.units < 0 ? "bad" : "";
        h += '<tr><td>' + label[d.key] + '</td><td>' + esc(d.band) + '</td><td>' + d.w + '-' + (d.n - d.w) + '</td><td>' + (100 * says).toFixed(1) + '%</td><td class="' + cls + '">' + (100 * does).toFixed(1) + '%</td><td class="' + cls + '">' + (d.units >= 0 ? '+' : '') + d.units.toFixed(1) + 'u</td></tr>';
      });
      h += '</tbody></table>';
    });
    if (Pr.n) {
      var pcls = Pr.units > 0 ? "good" : Pr.units < 0 ? "bad" : "";
      h += '<div class="simrecview">The moneyline calls the price did not allow <span class="tag">the runs\' favourite at LEAN or better whose price asked more than its chance · no call from 23 Nov 2026: who wins is not the bet, the price is</span></div><table class="form simrectab pricetab"><thead><tr><th>Games</th><th>Record</th><th>Says</th><th>Does</th><th>Units at the price</th></tr></thead><tbody>' +
           '<tr><td>' + Pr.n + '</td><td>' + Pr.w + '-' + (Pr.n - Pr.w) + '</td><td>' + (100 * Pr.says / Pr.n).toFixed(1) + '%</td><td>' + (100 * Pr.w / Pr.n).toFixed(1) + '%</td><td class="' + pcls + '">' + (Pr.units >= 0 ? '+' : '') + Pr.units.toFixed(1) + 'u</td></tr></tbody></table>';
    }
    if (Po.n) {
      var ocls = Po.units > 0 ? "good" : Po.units < 0 ? "bad" : "";
      h += '<div class="simrecview">The moneyline calls off from 2 Dec 2026 <span class="tag">the runs\' favourite at LEAN or better whose chance beat what the price needs · shown and no call: to 1 Dec such calls went 27-17, 61.4% where the runs said 69.6% and the price\'s own chance was 61.3%</span></div><table class="form simrectab offtab"><thead><tr><th>Games</th><th>Record</th><th>Says</th><th>Does</th><th>Units at the price</th></tr></thead><tbody>' +
           '<tr><td>' + Po.n + '</td><td>' + Po.w + '-' + (Po.n - Po.w) + '</td><td>' + (100 * Po.says / Po.n).toFixed(1) + '%</td><td>' + (100 * Po.w / Po.n).toFixed(1) + '%</td><td class="' + ocls + '">' + (Po.units >= 0 ? '+' : '') + Po.units.toFixed(1) + 'u</td></tr></tbody></table>';
    }
    if (gn) {
      h += '<div class="simrecview">The team-total gap, a watch <span class="tag">the book\'s line a point or more off the number the game\'s total and spread imply · shown, not scored, from 11 Nov 2026 · the two seasons behind the rule read one book\'s line, and the season pull had kept that book\'s alternate points with another point\'s prices: 61% on those, a coin less the price on the books\' own lines</span></div><table class="form simrectab gaptab"><thead><tr><th>Side</th><th>Record</th><th>Does</th><th>Units</th><th>The re-test said, two seasons</th></tr></thead><tbody>';
      [["HOME", "212-210 (50.2%), −22.3u at the apps against the book\'s own number; 176-190, −34.8u against the other books\'"], ["AWAY", "222-210 (51.4%), −13.6u; 194-179, −7.8u"]].forEach(function (x) {
        var d = G[x[0]];
        if (!d.n) return;
        var cls = d.units > 0 ? "good" : d.units < 0 ? "bad" : "";
        h += '<tr><td>' + (x[0] === "HOME" ? "Home team total" : "Away team total") + '</td><td>' + d.w + '-' + (d.n - d.w) + '</td><td class="' + cls + '">' + (100 * d.w / d.n).toFixed(1) + '%</td><td class="' + cls + '">' + (d.units >= 0 ? '+' : '') + d.units.toFixed(1) + 'u</td><td class="dim">' + x[1] + '</td></tr>';
      });
      h += '</tbody></table>';
    }
    if (B.n) {
      var bcls = B.units > 0 ? "good" : B.units < 0 ? "bad" : "";
      h += '<div class="simrecview">The anchored home team total at its old weight, a watch <span class="tag">the sim\'s chance times 1.5, the weight the same replay gave it · withdrawn 11 Nov 2026 with the gap rule: it reads at 0.3 now, like the away side, and calls nothing here until a replay on the books\' own lines says otherwise</span></div><table class="form simrectab boosttab"><thead><tr><th>Calls it would have made</th><th>Record</th><th>Says</th><th>Does</th><th>Units</th></tr></thead><tbody>' +
           '<tr><td>' + B.n + '</td><td>' + B.w + '-' + (B.n - B.w) + '</td><td>' + (100 * B.says / B.n).toFixed(1) + '%</td><td class="' + bcls + '">' + (100 * B.w / B.n).toFixed(1) + '%</td><td class="' + bcls + '">' + (B.units >= 0 ? '+' : '') + B.units.toFixed(1) + 'u</td></tr></tbody></table>';
    }
    if (an) {
      h += '<div class="simrecview">The agreement rule on the total <span class="tag">' + esc(NBA_AGREE_TAG) + ' · scored, BET</span></div><table class="form simrectab agreetab"><thead><tr><th>Voices</th><th>Record</th><th>Does</th><th>Units</th><th>Three seasons said</th></tr></thead><tbody>';
      [[2, "2 of 3: the sim and the crew, the sheet silent", "130-104 (55.6%), +14.2u"], [3, "3 of 3: the sheet on it too", "19-9 (67.9%), +8.3u"]].forEach(function (x) {
        var d = A[x[0]];
        if (!d.n) return;
        var cls = d.units > 0 ? "good" : d.units < 0 ? "bad" : "";
        h += '<tr><td>' + x[1] + '</td><td>' + d.w + '-' + (d.n - d.w) + '</td><td class="' + cls + '">' + (100 * d.w / d.n).toFixed(1) + '%</td><td class="' + cls + '">' + (d.units >= 0 ? '+' : '') + d.units.toFixed(1) + 'u</td><td class="dim">' + x[2] + '</td></tr>';
      });
      h += '</tbody></table>';
    }
    if (M.n) {
      var cls = M.units > 0 ? "good" : M.units < 0 ? "bad" : "";
      h += '<div class="simrecview">Middles on the total <span class="tag">the second leg taken from the watch, the pair graded together · ' + esc(NBA_MIDDLE_TAG) + '</span></div><table class="form simrectab midrectab"><thead><tr><th>Pairs</th><th>Both won</th><th>One pushed</th><th>Split</th><th>Said both</th><th>The pair</th><th>The first leg alone</th></tr></thead><tbody>' +
           '<tr><td>' + M.n + '</td><td>' + M.both + ' (' + (100 * M.both / M.n).toFixed(1) + '%)</td><td>' + M.half + '</td><td>' + M.split + '</td><td>' + (100 * M.says / M.n).toFixed(1) + '%</td><td class="' + cls + '">' + (M.units >= 0 ? '+' : '') + M.units.toFixed(2) + 'u</td><td>' + (M.first >= 0 ? '+' : '') + M.first.toFixed(2) + 'u</td></tr></tbody></table>';
    }
    if (Wd.n || Wd.p) {
      var wcls = Wd.units > 0 ? "good" : Wd.units < 0 ? "bad" : "";
      h += '<div class="simrecview">Windows on the total <span class="tag">one ticket, over the low number and under the high; the chance is the anchored sim\'s mass inside the window</span></div><table class="form simrectab"><thead><tr><th>Tickets</th><th>Record</th><th>Says</th><th>Does</th><th>Units</th></tr></thead><tbody>' +
           '<tr><td>' + (Wd.n + Wd.p) + (Wd.p ? ' (' + Wd.p + ' on a number)' : '') + '</td><td>' + Wd.w + '-' + (Wd.n - Wd.w) + '</td><td>' + (Wd.n ? (100 * Wd.says / Wd.n).toFixed(1) + '%' : '—') + '</td><td class="' + wcls + '">' + (Wd.n ? (100 * Wd.w / Wd.n).toFixed(1) + '%' : '—') + '</td><td class="' + wcls + '">' + (Wd.units >= 0 ? '+' : '') + Wd.units.toFixed(2) + 'u</td></tr></tbody></table>';
    }
    h += '<div class="note dim">A call is the sim\'s side on the line the row carried whose WORTH (the chance shrunk by what the replay found) reads LEAN (60%) or better; "says" is the sim\'s own chance, "does" the share that landed. The replays: the own view\'s total and spread calls land at 50% whatever they say (the close already carries the ratings), its win chances within 3 points of true; the first half is a coin from either view over two seasons. Engine 3 (23 Nov 2026) played out on 2,444 games of three seasons: the total\'s centre 0.1 under the close where engine 2 sat 4.1 under, the cover 701-691 and the total 737-751 at 55% and up, the favourite at 65.7% winning 68.5%. A moneyline call stands only where its worth beats what the row\'s price needs. The team totals were scored until 11 Nov 2026 on a replay whose lines were not the book\'s: the season pull had kept, for the one book it read, an alternate point with another point\'s prices. On the books\' own lines the gap between a team total and the number the game\'s total and spread imply reads a coin less the price, so the gap and the anchored home team total are watches now, counted above and scored nowhere.</div></div>';
    return h;
  }

  var NBA_REF_Z = 1.5;
  function nbaRefZ(rec) { var w = +rec[3] || 0, l = +rec[4] || 0; return (w + l) ? (w - l) / Math.sqrt(w + l) : 0; }
  function nbaRefLean(z) { return z >= NBA_REF_Z ? "over" : z <= -NBA_REF_Z ? "under" : "even"; }
  function nbaRefLookup(table, n) {
    if (table[n]) return table[n];
    var keys = Object.keys(table), low = n.toLowerCase(), hit = keys.filter(function (k) { return k.toLowerCase() === low; });
    if (!hit.length) { var last = low.split(" ").pop(); hit = keys.filter(function (k) { return k.toLowerCase().split(" ").pop() === last; }); }
    return hit.length === 1 ? table[hit[0]] : null;
  }
  function nbaCrewNames(s) { return String(s || "").split(/[,;]+/).map(function (x) { return x.trim(); }).filter(function (x) { return x; }); }
  /* the crew read against the frozen table: each official's past record, its z and lean, this season's record, and the crew's own lean (the sum of the z's) */
  function nbaCrewDetails(names, refs) {
    if (!names.length) return null;
    var table = refs && refs.r ? refs.r : {}, z = 0, found = 0, pastW = 0, pastL = 0, officials = [];
    names.forEach(function (n) {
      var d = nbaRefLookup(table, n);
      var o = { name: n, d: d && d.length >= 5 ? d : null, z: 0, lean: "even", pastW: 0, pastL: 0, thisW: 0, thisL: 0 };
      if (o.d) {
        o.z = nbaRefZ(o.d); o.lean = nbaRefLean(o.z); o.pastW = +o.d[3] || 0; o.pastL = +o.d[4] || 0; o.thisW = +o.d[5] || 0; o.thisL = +o.d[6] || 0;
        found++; z += o.z; pastW += o.pastW; pastL += o.pastL;
      }
      officials.push(o);
    });
    return { officials: officials, z: z, lean: found ? nbaRefLean(z) : "even", pastW: pastW, pastL: pastL, found: found };
  }
  function nbaCrewLean(row) {
    var names = nbaCrewNames((row.inputs || {}).ncrew);
    if (!names.length) return null;
    var refs = null;
    try { refs = row.inputs.nbarefs ? JSON.parse(row.inputs.nbarefs) : null; } catch (e) { refs = null; }
    var det = nbaCrewDetails(names, refs);
    return det && det.found ? det : null;
  }
  /* ---- the three voices on the total (28 Oct 2026, the user: "if the simulation, the refs and the super model are all
     thinking over or under for the total, that should get a green BET signal; two out of three should be enough. Look at
     the Lakers and Spurs games: the simulation and the refs were pointing to the over"). Alone, each had measured nothing
     against two seasons of closes; asked together (tools_nba_total_agree.py, 2,449 games with a close), the sim's own
     view at 55%+ and the crew's lean on the same side, the sheet not against it, landed 157-108 (59.2%, +34.7 units at
     -110): 134-98 with the sheet silent, 23-10 with the sheet on it too, and 15-20 when the sheet was BET the other way,
     which is why a sheet against it blocks the rule. The sheet's own BET band lands 56.3% on the same games, so the rule
     reads BET, green: on the Simulation card, on the board's Agreement section, takeable, with its own record line.
     Re-measured 23 Nov 2026 with engine 3's own play-out (lab sim_agree3.py; 2,444 games with a close on three seasons, who
     played each night for the men out, the crew's record built in date order as the tool builds it): 149-113 (56.9%, +22.5
     units), by season 80-62, 56-37 and 13-14; 130-104 with the sheet silent, 19-9 with the sheet on it too, 11-21 with the
     sheet a BET the other way. The first measurement charged nothing for the men out; the slate's runs did (engine 2) and
     sat 4 points low, so the rule had been firing on unders four times in five: on the same games engine 2's centre gives
     124-97, with 131 games fired by both engines (77-54), 131 by engine 3 alone (72-59) and 90 by engine 2 alone (47-43).
     The rate that gates the price is the re-measured one ---- */
  var NBA_AGREE = { sim: 0.55, model: 0.53, rate: 0.569, alt: 1.5 };   // the rule's measured rate gates the price; a row line 1.5+ off the market's number is an alternate, outside the measurement
  var NBA_AGREE_TAG = "the sim's own view at 55%+ and the crew's lean on the same side, the sheet not against it: 149-113 (56.9%) on three seasons of closes with the realigned simulation, +22.5u at -110 (157-108 as first measured, 28 Oct); 19-9 with the sheet on it too, 11-21 when the sheet was against it. On watch (30 Oct 2026): an official's over/under lean did not carry from 2024-25 to 2025-26 (r -0.09 over 60 officials), so the crew's voice may be noise and the replay's 59% a lucky cut; the live record decides";
  /* the market's main number from the row's odds block: the carded book's total, else the commonest point across the books */
  function nbaMainTotal(inp) {
    var o = null; try { o = inp && inp.odds ? JSON.parse(inp.odds) : null; } catch (e) { o = null; }
    var t = o && o.total && o.total.OVER; if (!t || !t.length) return null;
    var pick = t.filter(function (x) { return x[0] === o.book && x[2] !== null && x[2] !== undefined && isFinite(+x[2]); })[0];
    if (pick) return +pick[2];
    var cnt = {}, best = null;
    t.forEach(function (x) { if (x[2] !== null && x[2] !== undefined && isFinite(+x[2])) cnt[x[2]] = (cnt[x[2]] || 0) + 1; });
    Object.keys(cnt).forEach(function (k) { if (best === null || cnt[k] > cnt[best]) best = k; });
    return best === null ? null : +best;
  }
  function nbaVoices(row) {
    if (!row || (row.sport && row.sport !== "NBA")) return null;
    var inp = row.inputs || {}, line = parseFloat(inp.line);
    var mk = (row.markets || []).filter(function (m) { return m.key === "total"; })[0] || null;
    var model = null;
    if (mk && isFinite(+mk.p)) {
      /* the sheet's voice is its LIKELIER side, not the pick by edge: a row at an alternate 225.5 (-208) carried "UNDER 36.6%" as
         the pick with the over at 63.4% behind it (the user's Spurs row, 27 Oct 2026) */
      var ms = mk.side, mp = +mk.p;
      if (mk.other && isFinite(+mk.other.p) && +mk.other.p > mp) { ms = /^UNDER/i.test(String(mk.other.pick || "")) ? "UNDER" : "OVER"; mp = +mk.other.p; }
      model = { side: ms, p: mp, band: mk.band1 || mk.band || "", votes: mp >= NBA_AGREE.model ? ms : null };
    }
    var sim = null; try { sim = inp.nbasim ? JSON.parse(inp.nbasim) : null; } catch (e) { sim = null; }
    var r = sim && sim.own && sim.own.total && isFinite(line) ? nbaSimOver(sim.own.total, line) : null;
    var simV = r ? { p: r.over, side: r.over >= 0.5 ? "OVER" : "UNDER", votes: null } : null;
    if (simV) simV.votes = Math.max(simV.p, 1 - simV.p) >= NBA_AGREE.sim ? simV.side : null;
    var cl = nbaCrewLean({ inputs: inp }), crew = cl ? { z: cl.z, lean: cl.lean, votes: cl.lean === "even" ? null : cl.lean.toUpperCase() } : null;
    if (!simV && !crew) return null;
    var v = [model && model.votes, simV && simV.votes, crew && crew.votes].filter(function (x) { return x; });
    var side = null, count = 0, against = false;
    ["OVER", "UNDER"].forEach(function (s) { var c = v.filter(function (x) { return x === s; }).length; if (c >= 2) { side = s; count = c; against = v.length > c; } });
    var agree = !!side && !against && !!simV && !!crew && simV.votes === side && crew.votes === side;
    /* the two gates (28 Oct 2026, the user's Spurs row): the rule was measured on the market's main number at -110, so an
       alternate line is outside it, and a price that asks more than the rule's rate (56.9% from 23 Nov 2026) is the book's price, not a bet */
    var main = nbaMainTotal(inp), alt = main !== null && isFinite(line) && Math.abs(line - main) >= NBA_AGREE.alt;
    var price = agree ? parseFloat(side === "OVER" ? inp.op : inp.up) : NaN, need = isFinite(price) ? implied(price) : implied(-110);
    var priceOk = need <= NBA_AGREE.rate;
    return { model: model, sim: simV, crew: crew, line: isFinite(line) ? line : null, side: side, count: count, against: against, agree: agree,
             main: main, alt: alt, price: isFinite(price) ? price : null, need: need, priceOk: priceOk, fires: agree && !alt && priceOk };
  }
  function nbaVoicesWords(V) {
    var pc = function (p) { return (100 * p).toFixed(0) + "%"; }, bits = [];
    bits.push(V.model ? (V.model.votes ? "the sheet " + esc(V.model.side) + " " + pc(V.model.p) + " (" + esc(V.model.band || "BET") + ")" : "the sheet silent (" + esc(V.model.side) + " " + pc(V.model.p) + ", no bet)") : "the sheet not scored here");
    bits.push(V.sim ? "the sim " + esc(V.sim.side) + " " + pc(Math.max(V.sim.p, 1 - V.sim.p)) + (V.sim.votes ? "" : " (short of 55%)") : "no simulation on the row");
    bits.push(V.crew ? (V.crew.votes ? "the crew leans " + esc(V.crew.votes) + " (z " + sgn(V.crew.z, 1) + ")" : "the crew even (z " + sgn(V.crew.z, 1) + ")") : "no crew on the row");
    var verdict = V.fires ? (V.count + " of 3 on the " + V.side + ", none against: BET by the agreement rule")
      : V.agree && V.alt ? (V.count + " of 3 on the " + V.side + ", but the row's line " + V.line + " is an alternate (the market's number is " + V.main + "): the rule was measured on the main line, no bet")
      : V.agree && !V.priceOk ? (V.count + " of 3 on the " + V.side + ", but at " + sgn(V.price, 0) + " it needs " + (100 * V.need).toFixed(1) + "%, more than the rule's " + (100 * NBA_AGREE.rate).toFixed(1) + "%: the book's price, not a bet")
      : V.side && V.against ? ("split, " + V.count + " on the " + V.side + " with one against: no rule")
      : V.side ? (V.count + " of 3 on the " + V.side + ", but the rule needs the sim and the crew; the sheet's own call stands")
      : "no two voices on a side: no rule";
    return { bits: bits, verdict: verdict };
  }
  function nbaVoicesHtml(V, row) {
    if (!V) return '<div class="voices none"><span class="vbadge">three voices</span> No simulation or crew on the row yet: the agreement read needs both.</div>';
    var w = nbaVoicesWords(V);
    var badge = V.fires ? '<span class="vbadge bet">BET · ' + V.count + ' of 3</span>' : '<span class="vbadge">' + (V.agree ? V.count + ' of 3 · no bet' : V.side && !V.against ? V.count + ' of 3' : 'no rule') + '</span>';
    return '<div class="voices' + (V.fires ? ' fires' : '') + '"><div class="vhead">' + badge + ' <b>The three voices on the total' + (V.line !== null ? ' ' + esc(String(V.line)) : '') + '</b></div>' +
           '<div class="vline">' + w.bits.join(' · ') + ' — ' + esc(w.verdict) + '.</div>' +
           (V.fires ? '<div class="vtake">' + nbaSimTakeBtn(row, "agree", "total", V.side) + ' <span class="dim">Total ' + esc(V.side) + ' ' + esc(String(V.line)) + ' by the agreement rule</span></div>' : '') +
           '<div class="vtag dim">Measured: ' + esc(NBA_AGREE_TAG) + '.</div></div>';
  }
  /* filled at the end of the form's forecast, so the sheet's voice is this render's and not the last one's */
  function nbaVoicesFill(m) {
    var el = $("nbaVoices"); if (!el) return;
    var row = nbaSimTakeRow(readNba());
    el.innerHTML = nbaVoicesHtml(nbaVoices({ sport: "NBA", inputs: snapshot(), markets: (m && m.markets) || [] }), row);
  }
  /* ---- middles on the total (28 Oct 2026, the user: "I use four apps, FanDuel, BetMGM, DraftKings and Fanatics; how could
     we use the model to capitalize on middle betting?"). The over at one number and the under at a higher one: the final
     between them wins both legs, outside them one leg loses and the other wins. Measured on two seasons of lines history
     (tools_nba_middles.py, NBA.md): the apps sit within a point of each other at tip in 99% of games and a one-point gap
     loses 3% of the stake; the money is the MOVE, a number that has run 3.5+ points from a leg you already hold (8-9% both
     win, +3% of the stake; 5+ points 17-20%, +12-14%). The sheet's normal at 18 points sizes the chance within a point of
     what landed, so the page prices any pair from it: the chance of landing between, the pushes on an integer line, the
     two prices. A pair pays when that expectation is positive and the gap is three points or more (under three the pairs
     the normal liked lost in both seasons). The value is made by the first leg, a bet you wanted anyway, once the number
     has moved away from it; the second leg gives up the vig and takes the loss off the table. The watch names it ---- */
  var NBA_MIDDLE = { sd: NBA.TOTAL_SD, minGap: 3.0, apps: ["fanduel", "betmgm", "draftkings", "fanatics"], maxPrice: 400 };
  var NBA_MIDDLE_TAG = "two seasons of lines history: the apps sit within a point of each other at tip in 99% of games and a one-point gap loses 3% of the stake; a number that has moved 3.5+ points from a leg you hold pays (8-9% both win, +3% of the stake; 5+ points 17-20%, +12-14%), the sheet's normal sizing the chance within a point of what landed; the pairs the rule takes ran +3.4% and +2.9% of the stake";
  function nbaWinAmount(price) { var p = isFinite(+price) ? +price : -110; return p < 0 ? 100 / -p : p / 100; }
  function nbaNormCdf(x) { return 0.5 * (1 + erf(x / Math.SQRT2)); }
  /* a pair priced from the sheet's normal on integer totals: both win between the numbers, a push on an integer line, one wins and one loses outside */
  function nbaMiddleEv(lo, loPrice, hi, hiPrice, mu) {
    if (!isFinite(lo) || !isFinite(hi) || !isFinite(mu) || hi <= lo) return null;
    var sd = NBA_MIDDLE.sd, wo = nbaWinAmount(loPrice), wu = nbaWinAmount(hiPrice);
    var tLo = Math.floor(lo) - 1, tHi = Math.ceil(hi) + 1;
    var pBelow = nbaNormCdf((tLo - 0.5 - mu) / sd), pAbove = 1 - nbaNormCdf((tHi + 0.5 - mu) / sd);
    var ev = pBelow * (wu - 1) + pAbove * (wo - 1), pBoth = 0, pHalf = 0;
    for (var t = tLo; t <= tHi; t++) {
      var p = nbaNormCdf((t + 0.5 - mu) / sd) - nbaNormCdf((t - 0.5 - mu) / sd);
      var o = t === lo ? null : t > lo, u = t === hi ? null : t < hi;
      ev += p * ((o === null ? 0 : o ? wo : -1) + (u === null ? 0 : u ? wu : -1));
      if (o && u) pBoth += p; else if ((o === null && u) || (u === null && o)) pHalf += p;
    }
    var wbar = (wo + wu) / 2, need = (1 - wbar) / (1 + wbar);
    return { ev: ev / 2, pBoth: pBoth, pHalf: pHalf, need: need, gap: hi - lo, pays: ev > 0 && hi - lo >= NBA_MIDDLE.minGap - 1e-9, wo: wo, wu: wu };
  }
  /* one leg alone: the chance the over at lo (or the under at hi) wins, the push left out */
  function nbaLegWin(side, line, mu) { var sd = NBA_MIDDLE.sd; return side === "OVER" ? 1 - nbaNormCdf((Math.floor(line) + 0.5 - mu) / sd) : nbaNormCdf((Math.ceil(line) - 0.5 - mu) / sd); }
  /* ---- a call on every game (12 Nov 2026) ----
     The user: "the model wont give 'green bet' and thats not cool. I know the model is not going to be 100% perfect but it still
     need to be able to provide a bet on something because an outcome is going to happen. game goes over or it goes under, team A
     covers the spread or Team B covers the + points, or upset likely to happen and take this team. Something bro", and "for the
     gamelines im not sure the Kalshi is helping or hurting". On the 170 games graded to 11 Nov the sheet had made one call on a
     total, none on a spread or a first half and 32 on a moneyline (11-21): the card reads the book's own number, because two
     seasons of closes say the sheet's own number on a total or a spread is worth a coin. Measured the same day, on the user's
     2024-25 file (1,242 games, every book at one moment, the last snapshot before tip unless said) and on the 170 rows here
     (lab sharp_value.py, board_value.py, sharp_dir.py, shade_nba.py, kalshi_check2.py):
       - a total at one of the four apps a point or more off the middle of every book's number: 105-84 (55.6%, +5.0% a bet) last
         season, 78-70 at the opener, 41-35 and 18-16 on the rows here. Half a point off is the price (353-344);
       - the favourite at the best of the four apps' prices: where the market gives him 80% or more 231-31 for -0.3% a bet last
         season (24-0 here), 70 to 80% 216-81 (-5.8%), 60 to 70% 230-134 (-6.0%), nearer a coin 162-146 (-8.2%); the dogs -1.7%;
       - the spread at the best number: 600-615, and no gap in it paid (a point or more off the middle 10-8, then 19-20 and 8-14
         here); the sharp book's line against the apps' middle called the side 227-234 and 46-41;
       - the sharp book's price shade, measured on hockey: three points or more is rare on an NBA total (56 of 1,219 closes) and
         the shaded side went 29-27 at last season's last snapshot, 15-26 at its opener and 8-22 on the rows here. Off the NBA
         card the same day (sharpShadeShown), its record line kept;
       - Kalshi moves no pick. Read against the books in the same odds run on the 63 games here that carry its winner market, it
         is the books' number to within a point (Brier 0.1609, the middle of the books 0.1619; 0.85 points apart on average), a
         little higher on the heavy favourite, and after the fee it beat the best of the four apps' prices on 20 favourites, lost
         on 36 and tied on 7. A first reading against the price the row was logged with (cheaper on 41, the better score) set a
         later quote beside an earlier price and is withdrawn. Off the page on 23 Nov 2026 at the user's word.
     So every game is given one call, by this order: the agreement rule when it fires (BET); a side the sheet prices below its
     chance, or one a verdict sits on (BET); the over behind a tired favourite (REST, 17 Nov 2026, below); a total a point or
     more off the market's middle at one of the four apps (VALUE); else the likelier winner at the best of the four prices
     (LEAN), which is the book's price and says what it has cost. Shown, not scored: no chance, band or pick on the card moves;
     each kind keeps its own record, replayed from the rows.

     THE OVER BEHIND A TIRED FAVOURITE (17 Nov 2026, the user: "Can you test the back to back games this season to see if there
     is anything there? The celtics were on a back to back and played at home with full starters and lost by 10"). Measured on
     2,409 games with a closing line (lab b2b.py to b2b6.py): all of 2024-25 at the middle of eight books, 2025-26 from late
     November at DraftKings' close as ESPN's game page keeps it, and this season's card to 16 Nov. A club is on the second night
     when it played the day before.
       - the side is priced: a club on the second night won 408 of 875 where the moneylines priced 410.6 and covered 425-441;
         the favourite on one won 264 of 396 where priced 269.3 (128 of 207 against 140.4 in 2024-25, then 112 of 156 against
         107.6 and 24 of 33 against 21.3);
       - the total is not, where the club on the second night is a favourite of 70% or more and the other club is rested: the
         game's points less the total +7.4 (t 3.6) on 99 games, over 66-33 (32-16, 28-15 and 6-2 by season). The tired
         favourite still wins as priced (77 of 99 against 77.7); the other club scores 4.6 more than the lines imply for it and
         the favourite 2.8 more. At home 47-23, on the road 19-10; at full strength 21-11, twenty minutes or more of regulars
         out 39-20; the other club rested one day 55-26, two or more 11-7; with the total set two points over the close 63-35;
         the cut moved, 60% or more 110-69 and 75% or more 42-23. January and February are the one level stretch (11-11);
       - the base: the same favourites with a day of rest and a rested dog 360-367 (+0.1); both clubs on the second night 36-31;
         the favourite rested and the dog on the second night 91-82. Ninety-nine games drawn at random from the 829 with a
         favourite of 70% or more and a rested dog ran this far over once in ten thousand draws.
     27 Nov 2026, THE SAME SPOT ON SEVENTEEN SEASONS IT WAS NOT FOUND ON (the user: "we could really be finding gaps or patterns ...
     If something needs to go then lets remove it"; lab sbr_parse.py, sbr_test.py, covers_parse.py, rest_all.py). Closing totals
     for 2007-08 to 2021-22 from sportsbookreviewsonline.com's archive and for 2022-23 and 2023-24 from each club's results at
     covers.com, 20,347 regular-season games, the rest days from the schedule itself. The tired favourite laying 5.5 or more with
     the other club rested (88-52 on the three seasons above by that cut): 339-377 (47.3%) on the fourteen seasons to 2020-21,
     32-19 in 2021-22, then 17-14 and 31-26 on the two seasons nobody here had looked at; 419-436 (49.0%) on all seventeen.
     By the page's own rule (70% or more on the moneylines) the archive's sixteen seasons went 270-298. So the 66-33 is three
     seasons and the long record is level: the call stays, since every game is given one and the kinds under it are the book's
     own price, but as a small bet that says so, and the cold rule still takes it out of the order when it loses here.
     Found by taking the back to back apart, so it is a strong lean on 99 games and not a proof: a call of its own, on the over
     at the lowest total the four apps post, ahead of the best number on the board (55.6%), with its own record line, and cold
     like the two BET kinds when it has lost here over ten or more calls. */
  var NBA_REST = { fav: 0.70 };
  function nbaCallBestOver(inp) {   // the lowest total one of the four apps posts, with its over price (the better price on a tie); the carded line where the shop is empty
    var o = nbaOddsBlock(inp), t = o && o.total, best = null;
    var num = function (v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); };
    if (t && t.OVER) NBA_CALL.apps.forEach(function (app) {
      var ov = t.OVER.filter(function (x) { return x[0] === app && num(x[2]) && num(x[1]); })[0]; if (!ov) return;
      if (!best || +ov[2] < best.line - 1e-9 || (Math.abs(+ov[2] - best.line) <= 1e-9 && implied(+ov[1]) < implied(best.price) - 1e-12)) best = { line: +ov[2], price: +ov[1], app: app };
    });
    if (!best && num(inp.line)) best = { line: +inp.line, price: num(inp.op) ? +inp.op : -110, app: (o && o.book) || "" };
    return best;
  }
  function nbaCallRest(row) {   // the likelier winner at 70% or more on the second night of a back to back, the other club with a day or more: the over
    var inp = row.inputs || {}, num = function (v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); };
    if (!num(inp.narest) || !num(inp.nhrest)) return null;
    var w = nbaCallWinner(row); if (!w || !(w.p >= NBA_REST.fav)) return null;
    var favRest = w.side === "HOME" ? +inp.nhrest : +inp.narest, dogRest = w.side === "HOME" ? +inp.narest : +inp.nhrest;
    if (!(favRest <= 0) || !(dogRest >= 1)) return null;
    var b = nbaCallBestOver(inp); if (!b) return null;
    return { fav: w.team, dog: w.side === "HOME" ? row.away : row.home, pfav: w.p, dogRest: dogRest, line: b.line, price: b.price, app: b.app };
  }
  var NBA_CALL = { apps: ["fanatics", "draftkings", "fanduel", "betmgm"], gap: 1, books: 4 };
  function nbaMedian(xs) { var a = xs.slice().sort(function (p, q) { return p - q; }), n = a.length; return n ? (n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2) : null; }
  function nbaCallNumber(inp) {   // the total at one of the four apps furthest on his side of the middle of every book's number, when that is a point or more
    var o = nbaOddsBlock(inp), t = o && o.total; if (!t || !t.OVER || !t.UNDER) return null;
    var num = function (v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); };
    var lines = t.OVER.filter(function (x) { return num(x[2]); }).map(function (x) { return +x[2]; });
    if (lines.length < NBA_CALL.books) return null;
    var mid = nbaMedian(lines), best = null;
    NBA_CALL.apps.forEach(function (app) {
      var ov = t.OVER.filter(function (x) { return x[0] === app && num(x[2]) && num(x[1]); })[0], un = t.UNDER.filter(function (x) { return x[0] === app && num(x[1]); })[0];
      if (!ov || !un) return;
      [["OVER", mid - +ov[2], +ov[1]], ["UNDER", +ov[2] - mid, +un[1]]].forEach(function (c) {
        if (!best || c[1] > best.gap + 1e-9 || (Math.abs(c[1] - best.gap) <= 1e-9 && implied(c[2]) < implied(best.price) - 1e-12)) best = { side: c[0], gap: c[1], price: c[2], line: +ov[2], app: app, mid: mid, books: lines.length };
      });
    });
    return best && best.gap >= NBA_CALL.gap - 1e-9 ? best : null;
  }
  function nbaCallWinner(row) {   // the side the middle of the books' prices makes the likelier winner, at the best of the four apps' prices
    var inp = row.inputs || {}, o = nbaOddsBlock(inp), ml = o && o.ml, pairs = {}, ps = [];
    var num = function (v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); };
    if (ml && ml.HOME && ml.AWAY) {
      ml.HOME.forEach(function (x) { if (num(x[1])) (pairs[x[0]] = pairs[x[0]] || {}).h = +x[1]; });
      ml.AWAY.forEach(function (x) { if (num(x[1])) (pairs[x[0]] = pairs[x[0]] || {}).a = +x[1]; });
    }
    Object.keys(pairs).forEach(function (b) { var q = pairs[b]; if (q.h !== undefined && q.a !== undefined) ps.push(implied(q.h) / (implied(q.h) + implied(q.a))); });
    var hml = num(inp.hml) ? +inp.hml : null, aml = num(inp.aml) ? +inp.aml : null;
    if (ps.length < NBA_CALL.books) { if (hml === null || aml === null) return null; ps = [implied(hml) / (implied(hml) + implied(aml))]; }   // the carded book alone where the shop is thin
    var ph = nbaMedian(ps), home = ph >= 0.5, best = null;
    NBA_CALL.apps.forEach(function (app) {
      var q = pairs[app], pr = q ? (home ? q.h : q.a) : undefined; if (pr === undefined) return;
      if (!best || implied(pr) < implied(best.price) - 1e-12) best = { price: pr, app: app };
    });
    if (!best) { var cp = home ? hml : aml; if (cp === null) return null; best = { price: cp, app: (o && o.book) || "" }; }
    return { side: home ? "HOME" : "AWAY", team: home ? row.home : row.away, p: home ? ph : 1 - ph, price: best.price, app: best.app, need: implied(best.price), books: ps.length };
  }
  function nbaCallKinds(row) {   // every kind of call the game carries, in the order they are given
    if (!row || row.sport !== "NBA" || isVoid(row)) return [];
    var inp = row.inputs || {}, V = nbaVoices(row), out = [];
    if (V && V.fires) out.push({ kind: "rule", tier: "BET", key: "total", side: V.side, line: V.line, price: V.price !== null ? V.price : -110, app: "", p: NBA_AGREE.rate, pick: "Total " + V.side + " " + V.line, count: V.count });
    var calls = (row.markets || []).filter(function (mk) { return (mk.key === "total" || mk.key === "ml" || mk.key === "spread" || mk.key === "h1") && nbaIsCall(mk) && mk.price !== null && mk.price !== undefined && isFinite(+mk.price) && isFinite(+mk.p); })
      .sort(function (a, b) { return (+b.edge || 0) - (+a.edge || 0); });
    if (calls.length) out.push({ kind: "sheet", tier: "BET", key: calls[0].key, side: calls[0].side, price: +calls[0].price, app: "", p: +calls[0].p, pick: calls[0].pick, mk: calls[0] });
    var rs = nbaCallRest(row);
    if (rs) out.push({ kind: "rest", tier: "REST", key: "total", side: "OVER", line: rs.line, price: rs.price, app: rs.app, p: null, pick: "Total OVER " + rs.line, fav: rs.fav, dog: rs.dog, pfav: rs.pfav, dogRest: rs.dogRest });
    var nb = nbaCallNumber(inp);
    if (nb) out.push({ kind: "number", tier: "VALUE", key: "total", side: nb.side, line: nb.line, price: nb.price, app: nb.app, p: null, pick: "Total " + nb.side + " " + nb.line, gap: nb.gap, mid: nb.mid, books: nb.books });
    var rd = nbaCallRead(row);
    if (rd) out.push(rd);
    var w = nbaCallWinner(row);
    if (w) out.push({ kind: "winner", tier: "LEAN", key: "ml", side: w.side, price: w.price, app: w.app, p: w.p, pick: w.team + " to win", need: w.need, books: w.books });
    return out;
  }
  /* THE SHEET'S OWN READ AS A CALL (18 Nov 2026, the user: "it would be nice if it actually made a decision and not a no bet ...
     if it believes the Magic are going to win then stand by that ... if it's an over/under game then make that choice"). The pick
     the matchup card names (thePick: the likeliest side among the markets the sheet's inputs inform, where they move its chance a
     point or more off the book's own number) is a kind of call, after the measured kinds and ahead of the likelier winner, so a
     game the sheet reads as an over game is given the over where nothing measured speaks. It is not held to the other kinds'
     cold rule (any loss over ten calls: it stood 11-12 on the day and the user asked for it to stand); it steps out only under
     four wins in ten over ten calls or more, and where it names the very pick of a kind that is cold on the game */
  var NBA_READ_COLD = 0.40;   // the sheet's read steps out of the order only under four wins in ten over NBA_CALL_COLD calls or more
  function nbaCallRead(row) {
    if (typeof thePick !== "function") return null;
    var pk = null; try { pk = thePick(row.markets || [], "NBA", row.gdate || ""); } catch (e) { pk = null; }
    if (!pk || pk.none || !pk.mk) return null;
    var mk = pk.mk;
    if (mk.price === null || mk.price === undefined || !isFinite(+mk.price) || !isFinite(+mk.p)) return null;
    return { kind: "read", tier: "READ", key: mk.key, side: mk.side, price: +mk.price, app: "", p: +mk.p, pick: mk.pick, mk: mk, type: pk.type,
             pMkt: isFinite(+mk.pMkt) ? +mk.pMkt : null, lean: isFinite(+mk.lean) ? +mk.lean : null };
  }
  function nbaCallRes(c, row) {   // a call against the final: its own line and side
    var fin = row && row.finals; if (!c || !fin || isVoid(row)) return null;
    if (c.kind === "sheet" || c.kind === "read") { var g = gradeMarket(c.mk, fin); return g === "invalid" ? null : g; }
    var fh = parseFloat(fin.fh), fa = parseFloat(fin.fa); if (!isFinite(fh) || !isFinite(fa)) return null;
    if (c.key === "total") { var tot = fh + fa; return Math.abs(tot - c.line) < 1e-9 ? "push" : ((tot > c.line) === (c.side === "OVER") ? "win" : "loss"); }
    return ((fh > fa) === (c.side === "HOME")) ? "win" : "loss";
  }
  function nbaCallBucket(c) { return c.kind !== "winner" ? c.kind : c.p >= 0.8 ? "w80" : c.p >= 0.7 ? "w70" : c.p >= 0.6 ? "w60" : "w50"; }
  var NBA_CALL_KINDS = [
    ["rule", "BET · the agreement rule", "the simulation and the crew on the same side of the total, the sheet not against it: 149-113 (56.9%) on three seasons of closes"],
    ["sheet", "BET · the sheet's own call", "a side the sheet prices below its chance, or one a verdict sits on"],
    ["rest", "REST · the over behind a tired favourite", "a favourite of 70% or more on the second night of a back to back, the other club rested: the game went over the closing total 66-33 on the three seasons it was found on (32-16, 28-15 and 6-2); on the seventeen seasons before them the same spot, the tired favourite laying 5.5 or more, went 419-436 (49.0%), and 48-40 on the two nearest: not proven, so a small bet"],
    ["number", "VALUE · the best number on the board", "a total at one of your four apps a point or more off the middle of every book's number: 105-84 (55.6%) on last season's closes, 78-70 at the opener"],
    ["read", "READ · the sheet's own read of the game", "the likeliest side where the sheet's inputs move its chance a point or more off the book's own number; no measured edge at the price, so it is given where nothing measured speaks, and it stands unless it wins under four in ten here"],
    ["w80", "LEAN · the likelier winner, 80% or more", "the book's price: such favourites at the best of the four prices went 231-31 last season, -0.3% a bet"],
    ["w70", "LEAN · the likelier winner, 70 to 80%", "the book's price: 216-81 last season at the best of the four prices, -5.8% a bet"],
    ["w60", "LEAN · the likelier winner, 60 to 70%", "the book's price: 230-134 last season at the best of the four prices, -6.0% a bet"],
    ["w50", "LEAN · the likelier winner, near a coin", "the book's price on a game near a coin: 162-146 last season, -8.2% a bet; the cheapest thing on this game is to pass it"]];
  /* A kind that has lost money here over ten or more graded calls is COLD: it is still counted on its own line, and it is left
     out of the order until its record is back above water, so the call a game is given is one whose kind is paying here or has
     not been tried. On the rows to 11 Nov that is the agreement rule (3-10) and the sheet's own calls (12-21) */
  var NBA_CALL_COLD = 10;
  var nbaCallsMemo = null;   // the record of every kind, replayed from the graded rows: built again when a final changes
  function nbaCallsStamp() { var n = 0, s = 0; card.forEach(function (r) { if (r.sport === "NBA" && r.finals && r.finals.fa !== undefined && r.finals.fa !== "") { n++; s += (+r.finals.fa || 0) * 3 + (+r.finals.fh || 0) * 7 + (r.finals.void ? 1 : 0); } }); return n + "|" + s + "|" + card.length; }
  function nbaCallsRecord() {
    var stamp = nbaCallsStamp();
    if (nbaCallsMemo && nbaCallsMemo.stamp === stamp) return nbaCallsMemo.rec;
    var mk = function () { return { w: 0, l: 0, p: 0, units: 0, says: 0, sn: 0, n: 0 }; }, rec = { given: mk(), by: { measured: mk(), read: mk(), winner: mk() } }, graded = [];
    NBA_CALL_KINDS.forEach(function (k) { rec[k[0]] = mk(); });
    var add = function (s, c, res) {
      if (res === "push") { s.p++; return; }
      s.n++; if (c.p !== null && isFinite(c.p)) { s.says += c.p; s.sn++; }
      if (res === "win") { s.w++; s.units += decimalOf(c.price) - 1; } else { s.l++; s.units -= 1; }
    };
    card.forEach(function (r) {
      if (r.sport !== "NBA" || isVoid(r)) return;
      var ks = nbaCallKinds(r).map(function (c) { return { c: c, res: nbaCallRes(c, r) }; }).filter(function (x) { return x.res; });
      if (!ks.length) return;
      ks.forEach(function (x) { add(rec[nbaCallBucket(x.c)], x.c, x.res); });   // every kind on its own line, on every game it speaks to
      graded.push({ r: r, ks: ks });
    });
    NBA_CALL_KINDS.forEach(function (k) { var s = rec[k[0]]; s.cold = s.n >= NBA_CALL_COLD && s.units < 0 && (k[0] === "rule" || k[0] === "sheet" || k[0] === "rest"); });   // the rest call is new and rests on 99 games: it steps out of the order too when it has lost here
    rec.read.cold = rec.read.n >= NBA_CALL_COLD && rec.read.w / rec.read.n < NBA_READ_COLD;   // the sheet's read stands through a losing run and steps out only when it is clearly losing here
    rec.list = [];   // the call as given on each graded game, for the records that read it against something else (the money's, 23 Nov 2026)
    graded.forEach(function (g) { var ks = g.ks, cs = ks.map(function (y) { return y.c; }), c = nbaCallLive(cs, rec)[0] || cs[cs.length - 1], x = ks.filter(function (y) { return y.c === c; })[0]; add(rec.given, x.c, x.res); add(rec.by[x.c.kind === "winner" ? "winner" : x.c.kind === "read" ? "read" : "measured"], x.c, x.res); rec.list.push({ r: g.r, c: x.c, res: x.res }); });   // the call as given: the first kind in the order that is live; and which part of the order gave it (27 Nov 2026)
    nbaCallsMemo = { stamp: stamp, rec: rec };
    return rec;
  }
  /* the calls that are live on a game: every kind whose record here is not cold, less a read that names the very pick of a kind
     that is cold on this game (18 Nov 2026: the sheet's own call, cold at 1-10, would come straight back as the sheet's read) */
  function nbaCallLive(ks, rec) {
    var cold = ks.filter(function (c) { return rec[nbaCallBucket(c)].cold; });
    return ks.filter(function (c) {
      if (rec[nbaCallBucket(c)].cold) return false;
      if (c.kind === "read" && cold.some(function (x) { return x.key === c.key && x.side === c.side; })) { c.dup = true; return false; }
      return true;
    });
  }
  function nbaCallOf(row) {   // the game's call: the first kind in the order that is live; the cold ones ride along as a note
    var ks = nbaCallKinds(row); if (!ks.length) return null;
    var rec = nbaCallsRecord(), live = nbaCallLive(ks, rec), c = live[0] || ks[ks.length - 1];
    c.also = ks.filter(function (x) { return x !== c && rec[nbaCallBucket(x)].cold; });
    return c;
  }
  function nbaCallsOn(dateISO) {   // the date's calls, one a game: the BETs first, then the rest call, the value, and the leans, the likelier first
    var out = [], rank = { BET: 0, REST: 1, VALUE: 2, READ: 3, LEAN: 4 };
    card.forEach(function (r) { if (r.sport !== "NBA" || (r.gdate || "") !== dateISO || isVoid(r)) return; var c = nbaCallOf(r); if (c) out.push({ row: r, c: c }); });
    out.sort(function (a, b) { return (rank[a.c.tier] - rank[b.c.tier]) || ((b.c.p || 0) - (a.c.p || 0)) || (String(a.row.matchup) < String(b.row.matchup) ? -1 : 1); });
    return out;
  }
  function nbaCallRecWords(s) { return s && (s.n || s.p) ? s.w + "-" + s.l + (s.p ? "-" + s.p : "") + " here, " + sgn(s.units, 1) + "u" : "none graded here yet"; }
  function nbaCallCard(x) {
    var c = x.c, r = x.row, res = nbaCallRes(c, r), all = nbaCallsRecord(), kind = NBA_CALL_KINDS.filter(function (k) { return k[0] === nbaCallBucket(c); })[0], rec = all[kind[0]];
    var at = c.app ? " at " + esc(bookName(c.app)) : "", line3, btn = "", doubt = "";
    if (c.kind === "rule") { line3 = c.count + " of 3 voices · " + sgn(c.price, 0) + " needs " + (implied(c.price) * 100).toFixed(1) + "% · the rule's rate " + (100 * NBA_AGREE.rate).toFixed(1) + "%"; btn = typeof nbaSimTakeBtn === "function" ? nbaSimTakeBtn(r, "agree", "total", c.side) : ""; }
    else if (c.kind === "sheet") { line3 = (c.p * 100).toFixed(1) + "% by the sheet · " + sgn(c.price, 0) + " needs " + (implied(c.price) * 100).toFixed(1) + "%"; btn = typeof takeBtn === "function" ? takeBtn(r, c.mk) : ""; }
    else if (c.kind === "rest") { line3 = sgn(c.price, 0) + at + " · " + esc(c.fav) + " are " + (c.pfav * 100).toFixed(1) + "% by the books on the second night of a back to back, " + esc(c.dog) + " rested " + (c.dogRest === 1 ? "a day" : c.dogRest + " days") + (c.app ? ": the lowest total at your four apps" : ": the carded total"); btn = nbaSimTakeBtn(r, "call", "total", c.side); }
    else if (c.kind === "read") { line3 = (c.p * 100).toFixed(1) + "% by the sheet" + (c.pMkt !== null ? " where the book's own prices say " + (c.pMkt * 100).toFixed(1) + "%" : "") + " · " + sgn(c.price, 0) + " needs " + (implied(c.price) * 100).toFixed(1) + "%" + " · " + esc(nbaDecType(c)); btn = typeof takeBtn === "function" ? takeBtn(r, c.mk) : ""; }
    else if (c.kind === "number") { line3 = sgn(c.price, 0) + at + " · the middle of " + c.books + " books is " + c.mid + ": " + (Math.abs(c.gap - 1) < 1e-9 ? "a point" : c.gap + " points") + " " + (c.side === "OVER" ? "under" : "over") + " it, on your side"; btn = nbaSimTakeBtn(r, "call", "total", c.side); }
    else {
      var cost = c.p * (decimalOf(c.price) - 1) - (1 - c.p);
      line3 = (c.p * 100).toFixed(1) + "% by the middle of " + (c.books > 1 ? c.books + " books" : "the carded book") + " · " + sgn(c.price, 0) + at + " needs " + (c.need * 100).toFixed(1) + "% · " + (cost >= 0 ? "pays " + sgn(cost * 100, 1) + "% a bet at that" : "costs " + (-cost * 100).toFixed(1) + "% a bet");
      btn = nbaSimTakeBtn(r, "call", "ml", c.side);   // the mark keeps this app and this price, not the price the row was logged with
    }
    if (c.key === "ml" && (c.side === "HOME" || c.side === "AWAY")) doubt = nbaDoubtLine(r.inputs, c.side === "HOME" ? "home" : "away", c.side === "HOME" ? r.home : r.away);   // a regular of the named club in doubt at slate time (2 Dec 2026), whichever kind gave the call
    var also = (c.also || []).map(function (a) { var ak = NBA_CALL_KINDS.filter(function (k) { return k[0] === nbaCallBucket(a); })[0]; return esc(ak[1].replace(/^[A-Z]+ · /, "")) + " says " + esc(a.pick) + " (" + esc(nbaCallRecWords(all[ak[0]])) + ": cold, and left out of the order until its record turns)"; });
    return '<div class="pk call ' + c.tier.toLowerCase() + (res ? ' ' + res : '') + '" data-open="' + r.id + '" title="Load ' + esc(r.matchup) + ' into the form">' +
      '<div class="n1">' + esc(kind[1]) + '</div>' +
      '<div class="n2">' + esc(c.pick) + (res ? ' <span class="chip ' + res + '">' + esc(resText(res).toUpperCase()) + '</span>' : '') + '</div>' +
      '<div class="n3">' + line3 + '</div>' +
      '<div class="n4">' + esc(r.matchup) + ' · ' + esc(kind[2]) + ' · ' + esc(nbaCallRecWords(rec)) + '</div>' +
      (doubt ? '<div class="n4 doubt">' + esc(doubt) + '</div>' : '') +
      (also.length ? '<div class="n4 also">Also on this game: ' + also.join("; ") + '.</div>' : '') +
      (btn ? '<div class="n6">' + btn + '</div>' : '') + '</div>';
  }
  function nbaCallsRecordHtml() {   // on the NBA record: each kind on every game it speaks to, and the call as it is given
    var rec = nbaCallsRecord(), any = false, cls = function (s) { return s.units > 0 ? "good" : s.units < 0 ? "bad" : ""; };
    var row = function (label, s, note) {
      if (s.n || s.p) any = true;
      return '<tr><td>' + label + '</td><td>' + (s.n || s.p ? s.w + "-" + s.l + (s.p ? "-" + s.p : "") : "none yet") + '</td><td>' + (s.sn && s.sn === s.n ? (100 * s.says / s.n).toFixed(1) + "%" : "") + '</td><td class="' + cls(s) + '">' + (s.n ? (100 * s.w / s.n).toFixed(1) + "%" : "") + '</td><td class="' + cls(s) + '">' + (s.n ? sgn(s.units, 1) + "u" : "") + '</td><td class="dim">' + note + '</td></tr>';
    };
    var h = '<div class="simrecview">A call on every game <span class="tag">each kind on every game it speaks to, replayed from the rows as their last odds run before tip stood; then the call as the board gives it, one a game · a kind that has lost here over ' + NBA_CALL_COLD + ' or more calls is cold and left out of the order until its record turns · shown, not scored</span></div><table class="form simrectab callstab"><thead><tr><th>Kind</th><th>Record</th><th>Says</th><th>Does</th><th>Units</th><th>Measured before</th></tr></thead><tbody>';
    NBA_CALL_KINDS.forEach(function (k) { h += row(esc(k[1]) + (rec[k[0]].cold ? ' <b>· cold here</b>' : ''), rec[k[0]], esc(k[2])); });
    h += row('<b>The call as given, one a game</b>', rec.given, 'the first kind in the order that is not cold');
    /* where it comes from (27 Nov 2026, the user: 'I noticed the "Decision as given" is 165-104-1 and that looks pretty good'): most of
       the calls are the likelier winner at the book's price, where six wins in ten is level money, so the line says which part of the
       order gave the calls and what each part is worth; the units are the referee */
    var part = function (s) { return s.n || s.p ? s.w + "-" + s.l + (s.p ? "-" + s.p : "") + ", " + sgn(s.units, 1) + "u" : "none yet"; };
    return any ? h + '</tbody></table><div class="note dim callsplit">The call as given, by what gave it: a kind with a measurement behind it (the agreement rule, the sheet\'s own call, the over behind a tired favourite, the best number) <b>' + part(rec.by.measured) +
      '</b> · the sheet\'s own read <b>' + part(rec.by.read) + '</b> · the likelier winner at the book\'s price <b>' + part(rec.by.winner) +
      '</b>. A favourite at -150 has to win six in ten to be level, so a record of six in ten here is the book\'s price coming in as priced: read the units, not the wins.</div>' : "";
  }

  /* ============================ THE FIRST HALF'S BEST BETS (23 Nov 2026) ============================
     The user: "since I'm seeing some positive trend with the first half totals, I'd like the model to focus a little more on that and
     for first half team totals. Help me get a lot of money by winning first half totals ... I want to be able to put a $100 on a 3-4
     best bet for either the first half totals for both teams combined or the best team total."
     The trend on the card (the sheet's first-half side 131-110) was taken apart first (lab h1_*.py): that side is mostly the CHEAPER
     of the carded book's two prices, since the page's lean on the half is a fifth of a point. Measured on the 789 games that carry
     the books' own first-half lines (2024-25 to 9 Jan at a quarter of an hour before the tip, and this season's card), the half
     graded off the quarter scores, every price the book's own:
       - nothing a plain signal reads beats the line: the clubs' own first halves, the size of the spread, the first-quarter line,
         the total's move, the tip, the book's number against the others' all read level, and the best side on the board by the
         middle of the books went 403-379 at prices asking 52.4% (-1.3% a bet);
       - THE CHEAPER SIDE. Where every app that posts the first-half total is on one number (three apps or more) and the two sides
         are priced apart, the cheaper side at the best of the four apps won 125-82 (60.4%, +17.3% a bet, the error 6.9) as this
         page reads it, a tired favourite's games left to the rule below: 63-44 in 2024-25 and 62-38 this season, the under
         70-45 and the over 55-37, 116-76 of it with four apps on the number. Where the apps split on the number, or only two
         post it, the same side was level (210-205). The first-quarter total, a market the rule was not drawn on, reads the same
         way with four apps on the number (103-69) and not with three (77-88). A side a book leans its own prices to has lost:
         1,474-1,481 where its prices said 52.5% and asked 55.6%;
       - THE OVER BEHIND A TIRED FAVOURITE, in the half. A favourite of 4 or more on the second night of a back to back, the other
         club rested: the first half went over 112-66 (62.9%) on three seasons of closes (the books' line where held, else the
         line the books' own fit of the half on the total gives), 32-19 at the lowest number among the four apps where the
         books' lines were held, and it is the RESTED club's half that does it: +1.9 points on its share of the line, over
         114-64, where the favourite's own half was level. No book's first-half TEAM lines were held, so that one starts its
         record here. The spread is read as it stands in the newest odds on the row, the middle of the books' numbers: the rule
         was measured on closes and a logged spread goes stale (Lakers at Clippers on 28 Oct was logged with the Lakers by 4
         on no rest and tipped with the Clippers by 1.5).
     So the board gives up to four first-half bets a night, the measured kinds first: the over behind a tired favourite (the half,
     then the rested club's own total), then the cheaper side where every app is on the number; and where those leave fewer than
     three, the cheaper side of a club's own first half, then of a half the apps split on, each marked as there to make three
     with what its record is. One unit is the $100 he stakes. Shown, not scored: no chance, band or pick on a card moves. The
     order was drawn on these same games, so each kind keeps two records here: the nights before 23 Nov 2026 and the nights from it.
     27 Nov 2026, THE BETS COME OFF (the user: "If something needs to go then lets remove it"). From 23 to 25 Nov the list as given
     went 2-9 (-$710); the cheaper side it led with went 2-8 from the build and 13-22 in the ten days before it, after 62-41 on the
     weeks the rule was drawn on; and the over behind a tired favourite, the other lead, does not carry to seasons it was not found
     on: on sixteen earlier seasons of quarter scores and closing lines (lab sbr_h1.py) the first half of those games ran level
     with its share of the closing lines, 553 over and 539 under, the rested club's own half 543 and 549. Nothing in the first half
     is proven, so from the night of 27 Nov the board shows the three lead kinds as a WATCH list: no fills to make three, no stake
     named, a Take still there for a bet he chooses to make, and off the phone's sheet. The nights of 23 to 26 Nov replay as they
     were given, and each kind keeps counting on every game it speaks to. */
  var NBA_H1 = { market: ["draftkings", "fanduel", "betmgm", "espnbet", "fanatics", "caesars"], minApps: 3, fav: 4, max: 4, fill: 3, since: "2026-11-23", off: "2026-11-27", stake: 100 };   // off: from this night the list is watched, not bet
  var NBA_H1_RANK = { rest: 0, ttrest: 1, cheap: 2, ttcheap: 3, split: 4 };
  var NBA_H1_KINDS = [
    ["rest", "FIRST HALF · THE OVER BEHIND A TIRED FAVOURITE", "a favourite of 4 or more on the second night of a back to back, the other club rested: the first half went over 112-66 (62.9%) on the three seasons it was found on; on sixteen earlier seasons the first half of those games ran level with its share of the closing lines, 553 over and 539 under: not proven"],
    ["ttrest", "FIRST HALF · THE RESTED CLUB'S OWN TOTAL", "the rested club's own first half in those games ran over 114-64 against a stand-in line on the three seasons it was found on, and level on sixteen earlier ones (543 over its share, 549 under): not proven"],
    ["cheap", "FIRST HALF · THE CHEAPER SIDE", "every app that posts the first-half total is on one number and prices the two sides apart: the cheaper side won 125-82 (60.4%) on the games it was found on and has lost here since the list was built: not proven"],
    ["ttcheap", "FIRST HALF · A CLUB'S OWN TOTAL, TO MAKE THREE", "the cheaper side where every app is on one number, on a club's own first half: no first-half team lines were held to test it, and on full-game team totals it was level (94-85)"],
    ["split", "FIRST HALF · TO MAKE THREE", "the apps split on the number, or only two post it: the cheaper side at the number most of them post was level (210-205) on two seasons; no edge measured"]];
  function nbaH1Measured(kind) { return kind === "rest" || kind === "ttrest" || kind === "cheap"; }   // the three kinds the list leads with (none of them proven: 27 Nov 2026); the other two were there to make three
  function nbaH1Watch(dateISO) { return String(dateISO || "") >= NBA_H1.off; }   // from the night of NBA_H1.off the list is watched, not bet
  function nbaH1Num(v) { return v !== null && v !== undefined && String(v).trim() !== "" && isFinite(+v); }
  /* {OVER: [[book, price, number]...], UNDER: [...]} -> {book: {line, o, u}}: the number a book posts both sides of, the most evenly priced one (the lower on a tie) */
  function nbaH1Mains(block) {
    var by = {}, out = {};
    ["OVER", "UNDER"].forEach(function (side) {
      ((block || {})[side] || []).forEach(function (x) {
        if (!x || x.length < 3 || !nbaH1Num(x[1]) || !nbaH1Num(x[2])) return;
        var k = x[0] + "|" + (+x[2]), e = by[k] || (by[k] = { book: String(x[0]), line: +x[2] }), f = side === "OVER" ? "o" : "u";
        if (e[f] === undefined) e[f] = +x[1];
      });
    });
    Object.keys(by).map(function (k) { return by[k]; }).sort(function (a, b) { return a.book < b.book ? -1 : a.book > b.book ? 1 : a.line - b.line; }).forEach(function (e) {
      if (e.o === undefined || e.u === undefined) return;
      var ev = Math.abs(implied(e.o) - implied(e.u));
      if (!out[e.book] || ev < out[e.book].ev - 1e-12) out[e.book] = { line: e.line, o: e.o, u: e.u, ev: ev };
    });
    return out;
  }
  function nbaH1Posted(block) { var m = nbaH1Mains(block), out = {}; NBA_H1.market.forEach(function (b) { if (m[b]) out[b] = m[b]; }); return out; }
  /* the home spread as it stands: the middle of the books' home handicaps in the newest odds on the row (of the middle two, the
     one nearer nought), else the spread the row was logged with */
  function nbaH1SpreadNow(inp) {
    var o = nbaOddsBlock(inp) || {}, pts = (((o.spread || {}).HOME) || []).filter(function (x) { return x && x.length >= 3 && nbaH1Num(x[2]); }).map(function (x) { return +x[2]; }).sort(function (a, b) { return a - b; });
    if (pts.length) { var n = pts.length; if (n % 2) return pts[(n - 1) / 2]; var a = pts[n / 2 - 1], b = pts[n / 2]; return Math.abs(a) <= Math.abs(b) ? a : b; }
    return nbaH1Num(inp.sp) ? +inp.sp : null;
  }
  function nbaH1Tired(inp) {   // a favourite of NBA_H1.fav or more that played yesterday, the other club with a day or more
    var sp = nbaH1SpreadNow(inp);
    if (sp === null || !nbaH1Num(inp.narest) || !nbaH1Num(inp.nhrest)) return null;
    var ra = +inp.narest, rh = +inp.nhrest;
    if (sp <= -NBA_H1.fav && rh <= 0 && ra >= 1) return { fav: "HOME", by: -sp, dogRest: ra };
    if (sp >= NBA_H1.fav && ra <= 0 && rh >= 1) return { fav: "AWAY", by: sp, dogRest: rh };
    return null;
  }
  function nbaH1LowestOver(posted, apps) {   // the lowest number among the apps, the better over price on a tie, the earlier app after that
    var best = null;
    apps.forEach(function (b) {
      var x = posted[b]; if (!x) return;
      if (!best || x.line < best.line - 1e-9 || (Math.abs(x.line - best.line) <= 1e-9 && implied(x.o) < implied(best.price) - 1e-12)) best = { line: x.line, price: x.o, app: b };
    });
    return best ? { side: "OVER", line: best.line, price: best.price, app: best.app } : null;
  }
  function nbaH1Cheaper(posted, within, betApps) {   // the cheaper side among the books on the number; the bet at the best of betApps among them
    var bo = -1, bu = -1;
    within.forEach(function (b) { bo = Math.max(bo, decimalOf(posted[b].o)); bu = Math.max(bu, decimalOf(posted[b].u)); });
    if (!within.length || Math.abs(bo - bu) < 1e-12) return null;
    var side = bo > bu ? "OVER" : "UNDER", f = side === "OVER" ? "o" : "u", g = side === "OVER" ? "u" : "o", mine = betApps.filter(function (b) { return within.indexOf(b) >= 0; }), best = null, other = null;
    if (!mine.length) return null;
    mine.forEach(function (b) { if (best === null || implied(posted[b][f]) < implied(posted[best][f]) - 1e-12) best = b; });
    within.forEach(function (b) { if (other === null || decimalOf(posted[b][g]) > decimalOf(other)) other = posted[b][g]; });
    return { side: side, line: posted[best].line, price: posted[best][f], app: best, other: other, n: within.length };
  }
  function nbaH1PickText(c, row) { return (c.key === "h1" ? "First half " : (c.key === "h1_away" ? row.away : row.home) + " first half ") + c.side + " " + c.line; }
  function nbaH1Kinds(row) {   // every first-half bet the game carries: the half's total, then each club's own
    if (!row || row.sport !== "NBA" || isVoid(row)) return [];
    var inp = row.inputs || {}, o = nbaOddsBlock(inp) || {}, out = [], t = nbaH1Tired(inp), his = NBA_CALL.apps, mkt = NBA_H1.market;
    var on = function (list, P) { return list.filter(function (b) { return !!P[b]; }); };
    var oneNumber = function (P, names) { var seen = {}; names.forEach(function (b) { seen[P[b].line] = (seen[P[b].line] || 0) + 1; }); return seen; };
    var posted = nbaH1Posted(o.period), names = on(mkt, posted), c = null;
    if (names.length) {
      if (t) { var a1 = on(his, posted); c = nbaH1LowestOver(posted, a1.length ? a1 : names); if (c) { c.kind = "rest"; c.key = "h1"; c.tired = t; c.own = a1.length > 0; } }
      else {
        var cnt = oneNumber(posted, names), nums = Object.keys(cnt);
        if (names.length >= NBA_H1.minApps && nums.length === 1) { c = nbaH1Cheaper(posted, names, his) || nbaH1Cheaper(posted, names, mkt); if (c) { c.kind = "cheap"; c.key = "h1"; } }
        else if (names.length >= 2) {
          var top = 0; nums.forEach(function (l) { top = Math.max(top, cnt[l]); });
          if (top >= 2) {
            var cands = nums.filter(function (l) { return cnt[l] === top; }).map(Number).sort(function (a, b) { return a - b; }), line = cands[Math.floor(cands.length / 2)];
            c = nbaH1Cheaper(posted, names.filter(function (b) { return Math.abs(posted[b].line - line) < 1e-9; }), his);
            if (c) { c.kind = "split"; c.key = "h1"; c.apps = names.length; }
          }
        }
      }
      if (c) out.push(c);
    }
    var pt = o.period_team || {};
    [["AWAY", "h1_away"], ["HOME", "h1_home"]].forEach(function (S) {
      var P = nbaH1Posted(pt[S[0]]), nm = on(mkt, P), d = null; if (!nm.length) return;
      if (t && t.fav !== S[0]) { var a2 = on(his, P); d = nbaH1LowestOver(P, a2.length ? a2 : nm); if (d) { d.kind = "ttrest"; d.key = S[1]; d.tired = t; d.own = a2.length > 0; } }
      else if (!t && nm.length >= NBA_H1.minApps && Object.keys(oneNumber(P, nm)).length === 1) { d = nbaH1Cheaper(P, nm, his) || nbaH1Cheaper(P, nm, mkt); if (d) { d.kind = "ttcheap"; d.key = S[1]; } }
      if (d) out.push(d);
    });
    out.forEach(function (x) { x.pick = nbaH1PickText(x, row); });
    return out;
  }
  function nbaH1Res(c, row) {   // against the half-time score: the half's total, or one club's own
    var fin = row && row.finals; if (!c || !fin || isVoid(row)) return null;
    var a = parseFloat(fin.f5a), h = parseFloat(fin.f5h); if (!isFinite(a) || !isFinite(h)) return null;
    var v = c.key === "h1" ? a + h : c.key === "h1_away" ? a : h;
    return Math.abs(v - c.line) < 1e-9 ? "push" : ((v > c.line) === (c.side === "OVER") ? "win" : "loss");
  }
  /* a night's list: every bet its games carry in the order, then up to NBA_H1.max of the lead kinds, and (on the nights it was
     given as best bets) where those leave fewer than NBA_H1.fill, a club's own total and then a split half from games not on the
     list yet. A watch night takes no fills */
  function nbaH1Night(rows, watch) {
    var C = [], picks = [], used = {};
    rows.forEach(function (r) { nbaH1Kinds(r).forEach(function (c) { C.push({ row: r, c: c }); }); });
    C.sort(function (a, b) {
      return (NBA_H1_RANK[a.c.kind] - NBA_H1_RANK[b.c.kind]) || (implied(a.c.price) - implied(b.c.price)) ||
             (String(a.row.matchup) < String(b.row.matchup) ? -1 : String(a.row.matchup) > String(b.row.matchup) ? 1 : 0) || (a.c.key < b.c.key ? -1 : a.c.key > b.c.key ? 1 : 0);
    });
    C.forEach(function (x) { if (nbaH1Measured(x.c.kind) && picks.length < NBA_H1.max) { picks.push(x); used[x.row.id] = 1; } });
    if (!watch) ["ttcheap", "split"].forEach(function (kind) {
      C.forEach(function (x) { if (picks.length < NBA_H1.fill && x.c.kind === kind && !used[x.row.id]) { picks.push(x); used[x.row.id] = 1; } });
    });
    return { all: C, picks: picks, watch: !!watch };
  }
  function nbaH1On(dateISO) { return nbaH1Night(card.filter(function (r) { return r.sport === "NBA" && (r.gdate || "") === dateISO && !isVoid(r); }), nbaH1Watch(dateISO)); }
  var nbaH1Memo = null;   // the record, replayed from the rows: built again when a half-time score, a row's odds, its spread or its rest, or the card changes
  function nbaH1Stamp() {
    var n = 0, s = 0, u = 0;
    card.forEach(function (r) {
      if (r.sport !== "NBA") return;
      var inp = r.inputs || {};
      u += String(inp.oddsNow || inp.odds || "").length + (parseFloat(inp.sp) || 0) * 3 + (parseFloat(inp.narest) || 0) * 5 + (parseFloat(inp.nhrest) || 0) * 11;   // a night's list is drawn from every row of the night, graded or not
      if (r.finals && r.finals.f5a !== undefined && r.finals.f5a !== "") { n++; s += (+r.finals.f5a || 0) * 3 + (+r.finals.f5h || 0) * 7 + (r.finals.void ? 1 : 0); }
    });
    return n + "|" + s + "|" + u + "|" + card.length;
  }
  function nbaH1Record() {
    var stamp = nbaH1Stamp();
    if (nbaH1Memo && nbaH1Memo.stamp === stamp) return nbaH1Memo.rec;
    var mk = function () { return { w: 0, l: 0, p: 0, units: 0, n: 0 }; }, two = function () { return { before: mk(), since: mk() }; }, rec = { given: two(), givenM: two(), givenF: two(), watch: mk(), nights: { before: 0, since: 0, watch: 0 } }, byDate = {};
    NBA_H1_KINDS.forEach(function (k) { rec[k[0]] = two(); });
    var add = function (s, c, res) { if (res === "push") { s.p++; return; } s.n++; if (res === "win") { s.w++; s.units += decimalOf(c.price) - 1; } else { s.l++; s.units -= 1; } };
    card.forEach(function (r) { if (r.sport !== "NBA" || isVoid(r)) return; var d = r.gdate || ""; (byDate[d] = byDate[d] || []).push(r); });
    Object.keys(byDate).forEach(function (d) {
      var watch = nbaH1Watch(d), N = nbaH1Night(byDate[d], watch), era = d >= NBA_H1.since ? "since" : "before", any = false;
      N.all.forEach(function (x) { var res = nbaH1Res(x.c, x.row); if (res) add(rec[x.c.kind][era], x.c, res); });   // every kind on every game it speaks to
      N.picks.forEach(function (x) {   // the list as it was given, and the two parts of it: the lead kinds and the fills; a watch night on a line of its own
        var res = nbaH1Res(x.c, x.row); if (!res) return;
        any = true;
        if (watch) { add(rec.watch, x.c, res); return; }
        add(rec.given[era], x.c, res); add((nbaH1Measured(x.c.kind) ? rec.givenM : rec.givenF)[era], x.c, res);
      });
      if (any) rec.nights[watch ? "watch" : era]++;
    });
    nbaH1Memo = { stamp: stamp, rec: rec };
    return rec;
  }
  function nbaH1Dollars(units) { var d = Math.round(units * NBA_H1.stake); return (d < 0 ? "-$" : "+$") + Math.abs(d).toLocaleString("en-US"); }
  function nbaH1Wins(price) { return "$" + (NBA_H1.stake * (decimalOf(price) - 1)).toFixed(2); }
  function nbaH1TakeWords(t) {   // on the Taking card: which kind the bet was when it was marked
    var k = t && t.call;
    return k === "rest" ? "the over behind a tired favourite, in the half" : k === "ttrest" ? "the rested club's own first half behind a tired favourite" : k === "cheap" ? "the cheaper side, every app on one number"
         : k === "ttcheap" ? "the cheaper side on a club's own first half, there to make three" : k === "split" ? "the apps split on the number, there to make three" : "a first-half best bet";
  }
  function nbaH1RecWords(s) { return s && (s.n || s.p) ? s.w + "-" + s.l + (s.p ? "-" + s.p : "") + ", " + sgn(s.units, 1) + "u" : "none graded yet"; }
  function nbaH1Why(c, row) {
    var away = row.away, home = row.home, days = function (n) { return n === 1 ? "a day" : n + " days"; }, poss = function (n) { return /s$/.test(n) ? n + "'" : n + "'s"; };
    if (c.kind === "rest" || c.kind === "ttrest") {   // which number: the lowest among the four apps; where none of them posts the market, the lowest among the apps that do, said so
      var fav = c.tired.fav === "HOME" ? home : away, dog = c.tired.fav === "HOME" ? away : home, what = c.kind === "rest" ? "the first-half total" : esc(poss(dog)) + " own first half";
      return esc(fav) + " are favoured by " + c.tired.by + " and played last night, " + esc(dog) + " rested " + days(c.tired.dogRest) +
             (c.own ? ": the lowest number your apps post on " + what : ": none of your four apps posts " + what + ", so the lowest number at the apps that do");
    }
    if (c.kind === "split") return (c.n === c.apps ? "only " + c.apps + " apps post it, both on " + c.line : c.n + " of the " + c.apps + " apps that post it are on " + c.line + ", the others off it") + ": the cheaper side there (" + sgn(c.price, 0) + " against " + sgn(c.other, 0) + ")";
    return (c.n === 2 ? "both apps" : "all " + c.n + " apps") + " that post it are on " + c.line + " and price the two sides apart (" + sgn(c.price, 0) + " against " + sgn(c.other, 0) + "): the cheaper side";
  }
  function nbaH1Card(x, i, watch) {   // watch: a night from 27 Nov 2026, the card of a watch and not of a bet
    var c = x.c, r = x.row, res = nbaH1Res(c, r), rec = nbaH1Record(), kind = NBA_H1_KINDS.filter(function (k) { return k[0] === c.kind; })[0], s = rec[c.kind];
    var cls = !watch && nbaH1Measured(c.kind) ? "value" : "lean", btn = nbaSimTakeBtn(r, "h1", c.key, c.side);
    return '<div class="pk call h1 ' + cls + ' h1-' + c.kind + (watch ? ' h1watch' : '') + (res ? ' ' + res : '') + '" data-open="' + r.id + '" title="Load ' + esc(r.matchup) + ' into the form">' +
      '<div class="n1">#' + (i + 1) + ' · ' + (watch ? 'WATCH · ' : '') + esc(kind[1]) + '</div>' +
      '<div class="n2">' + esc(c.pick) + (res ? ' <span class="chip ' + res + '">' + esc(resText(res).toUpperCase()) + '</span>' : '') + '</div>' +
      '<div class="n3">' + sgn(c.price, 0) + (c.app ? ' at ' + esc(bookName(c.app)) : '') + (watch ? '' : ' · $' + NBA_H1.stake + ' wins ' + nbaH1Wins(c.price)) + ' · needs ' + (implied(c.price) * 100).toFixed(1) + '% · ' + nbaH1Why(c, r) + '</div>' +
      '<div class="n4">' + esc(r.matchup) + ' · ' + esc(kind[2]) + ' · here from 23 Nov: ' + esc(nbaH1RecWords(s.since)) + (s.before.n || s.before.p ? ' (the nights before it: ' + esc(nbaH1RecWords(s.before)) + ')' : '') + '</div>' +
      (btn ? '<div class="n6">' + btn + '</div>' : '') + '</div>';
  }
  function nbaH1Head(N) {   // the line beside the list's heading: what is on it tonight and what the list has done
    var m = N.picks.filter(function (x) { return nbaH1Measured(x.c.kind); }).length, f = N.picks.length - m, rec = nbaH1Record(), g = rec.given;
    var wl = function (s) { return s.w + "-" + s.l + (s.p ? "-" + s.p : "") + ", " + nbaH1Dollars(s.units); };
    if (N.watch) return "watched, not bets, from 27 Nov 2026 · as $" + NBA_H1.stake + " best bets from 23 to 26 Nov the list went " + (g.since.n || g.since.p ? wl(g.since) : "ungraded") +
           ", and neither kind it led with has held up: the cheaper side has lost since the list was built, and on sixteen earlier seasons the first half behind a tired favourite ran level with its share of the closing lines (553 over, 539 under) · the watch list from 27 Nov: " +
           (rec.watch.n || rec.watch.p ? wl(rec.watch) + " at $" + NBA_H1.stake + " a bet" : "no night graded yet") + " · no stake is named: nothing in the first half is proven · shown, not scored";
    return "the first half's total and each club's own, at your four apps · up to " + NBA_H1.max + " a night, the measured kinds first: the over behind a tired favourite, then the cheaper side where every app is on one number · " +
           m + " tonight carr" + (m === 1 ? "ies" : "y") + " a measured record" + (f ? ", " + f + " " + (f === 1 ? "is" : "are") + " here to make three" : "") + " · $" + NBA_H1.stake + " a bet is one unit · the list from 23 Nov: " +
           (g.since.n || g.since.p ? g.since.w + "-" + g.since.l + (g.since.p ? "-" + g.since.p : "") + ", " + nbaH1Dollars(g.since.units) : "no night graded yet") +
           (g.before.n ? " · on the " + rec.nights.before + " night" + (rec.nights.before === 1 ? "" : "s") + " before it, which the order was drawn on: " + g.before.w + "-" + g.before.l + (g.before.p ? "-" + g.before.p : "") + ", " + nbaH1Dollars(g.before.units) : "") + " · shown, not scored";
  }
  function nbaH1RecordHtml() {   // on the NBA record: each kind on every game it speaks to, and the list as it was given
    var rec = nbaH1Record(), any = false, cls = function (s) { return s.units > 0 ? "good" : s.units < 0 ? "bad" : ""; };
    var cell = function (s) { return s.n || s.p ? s.w + "-" + s.l + (s.p ? "-" + s.p : "") : "none yet"; };
    var row = function (label, t, note) {
      var s = t.since, b = t.before; if (s.n || s.p || b.n || b.p) any = true;
      return '<tr><td>' + label + '</td><td>' + cell(s) + '</td><td class="' + cls(s) + '">' + (s.n ? (100 * s.w / s.n).toFixed(1) + "%" : "") + '</td><td class="' + cls(s) + '">' + (s.n ? sgn(s.units, 1) + "u" : "") + '</td><td class="' + cls(s) + '">' + (s.n ? nbaH1Dollars(s.units) : "") +
             '</td><td>' + cell(b) + (b.n ? ' · ' + (100 * b.w / b.n).toFixed(1) + '% · ' + sgn(b.units, 1) + 'u' : '') + '</td><td class="dim">' + note + '</td></tr>';
    };
    var h = '<div class="simrecview">The first half <span class="tag">each kind on every game it speaks to, replayed from the rows as their last odds run before the tip stood; then the list as the board gave it, $' + NBA_H1.stake + ' best bets from 23 to 26 Nov and a watch list from 27 Nov 2026, when the bets came off: the list had lost and neither kind it led with held up · up to ' + NBA_H1.max + ' a night · graded off the half-time score at the app\'s own number and price · one unit is $' + NBA_H1.stake +
            ' · the order was drawn on the nights before 23 Nov 2026, so those stand apart · shown, not scored</span></div><table class="form simrectab h1tab"><thead><tr><th>Kind</th><th>From 23 Nov</th><th>Does</th><th>Units</th><th>At $' + NBA_H1.stake + ' a bet</th><th>The nights before</th><th>Measured before</th></tr></thead><tbody>';
    NBA_H1_KINDS.forEach(function (k) { h += row(esc(k[1].replace(/^FIRST HALF · /, "").toLowerCase().replace(/^./, function (ch) { return ch.toUpperCase(); })), rec[k[0]], esc(k[2])); });
    h += row('<b>The list as given, $' + NBA_H1.stake + ' best bets, 23 to 26 Nov</b>', rec.given, 'the lead kinds first; a club\'s own total and a split half only to make three · ' + rec.nights.since + ' night' + (rec.nights.since === 1 ? '' : 's') + ' from 23 Nov, ' + rec.nights.before + ' before');
    /* the list's two parts (23 Nov 2026): on the lists of the two seasons the order was drawn on, the lead kinds went 145-89 (62.0%, +20.0% a bet) and the
       fills 44-53 (45.4%, -11.3% a bet). The user asked for three or four a night, so the fills stayed on the list while it was given as bets */
    h += row('&nbsp;&nbsp;of the list, the lead kinds', rec.givenM, 'the over behind a tired favourite, the rested club\'s own total and the cheaper side: on the lists of the two seasons the order was drawn on these went 145-89 (62.0%)');
    h += row('&nbsp;&nbsp;of the list, the fills to make three', rec.givenF, 'a club\'s own total and a split half, there when the lead kinds gave fewer than three: on those same lists they went 44-53 (45.4%)');
    h += row('<b>The watch list from 27 Nov, up to ' + NBA_H1.max + ' a night</b>', { since: rec.watch, before: { w: 0, l: 0, p: 0, units: 0, n: 0 } }, 'the three lead kinds, no fills and no stake: watched while nothing in the first half is proven · ' + rec.nights.watch + ' night' + (rec.nights.watch === 1 ? '' : 's'));
    return any ? h + '</tbody></table>' : "";
  }

  /* ============================ THE EARLY TOTAL (27 Nov 2026) ============================
     The user: "we could really be finding gaps or patterns to have this super model a lot more pinpoint. If something needs to go
     then lets remove it or lets enhance or optimize."
     Three seasons were swept for anything that beats the LATE number (lab sweep_*.py: 274 looks at 2,479 games) and nothing held.
     The two spots that looked best were then run on seasons they were not found on (sixteen from sportsbookreviewsonline.com's
     archive, two more from covers.com) and went level: the under after an overtime game 1,037-990, the over behind a tired
     favourite 419-436. What did hold is WHEN the bet is made. The simulation's plain total (the two clubs' ratings into each
     other at the game's pace, rest in it, nobody out) against the number a day ahead of the tip, 1,880 games on three seasons:
       - the line then moved the plain total's way by 0.21 of the gap between them (the error 0.015; 0.19, 0.18, 0.31 by season);
       - where they stood 8 or more apart it moved that way 68 times to 18, by 2.8 points on average, and the plain total's side
         at the early number won 54-38 (22-17, 24-16, 8-5), which is what 2.8 points of a total are worth; at 7 or more 86-68,
         at 6 or more 134-120, so the call is at 8;
       - by the morning nothing is left: of 2024-25's gap at eleven in the morning the late number kept +0.007, and of this
         season's gap at the user's own slate run +0.019 (the same side at his morning line went 24-41);
       - on the sixteen archived seasons a cruder centre shows it arriving: the opener kept nothing of the gap to 2014-15 and more
         every season since (0.03, 0.04, 0.05, 0.06, 0.08, 0.08, 0.10, 0.21 in 2022-23).
     So slate.py has an evening run for TOMORROW's games (python slate.py nba-early, Run NBA early.bat: free), which writes
     nba-early-DATE.json: each game's plain total, the number the scoreboard's book shows that evening, the gap, and the call where
     they stand 8 apart. The page keeps what it loads in a store of its own (nbaEarly, by date and clubs): a CALL STANDS AT THE
     NUMBER IT WAS MADE AT, so a later run's file only notes where the number went; a game that was not a call takes the newer
     read. The board lists the date's calls with the number each is good to and a Take; the game's decision says what the early
     call was; the NBA record grades every call at its own number once the game is on the card and graded (-110 a side, since
     no price is held), the ones marked on a line of their own, and counts what the number did afterwards (the row's close where
     it has one, else the line the row carries). Shown, never scored: no chance, band or pick on a card moves. */
  var NBA_EARLY_KEY = "callsheet3.early.v1";
  var NBA_EARLY = { gap: 8, price: -110 };
  var NBA_EARLY_NOTE = "the simulation's plain total against the number a day ahead: where they stood 8 or more apart the line then moved the simulation's way 68 times to 18, by 2.8 points, and its side won 54-38 at the early number on three seasons; by the morning the number has caught up";
  var nbaEarly = (function () { var d = null; try { d = JSON.parse(smStore.getItem(NBA_EARLY_KEY) || "{}"); } catch (e) { d = null; } return d && typeof d === "object" && !Array.isArray(d) ? d : {}; })();
  function nbaEarlySave() { try { smStore.setItem(NBA_EARLY_KEY, JSON.stringify(nbaEarly)); } catch (e) {} }
  function nbaEarlyStore() { return nbaEarly; }   // for the backup
  function nbaEarlyRestore(d) { nbaEarly = d && typeof d === "object" && !Array.isArray(d) ? d : {}; nbaEarlySave(); }
  function nbaEarlyNum(v) { return v !== null && v !== undefined && v !== "" && isFinite(+v) ? +v : null; }
  function nbaEarlyId(g) { return (g.gdate || "") + "|" + g.away + "|" + g.home; }
  function nbaEarlyWhen(iso) {   // "Fri 9:14 PM", on the reader's own clock
    var d = new Date(iso); if (!iso || isNaN(d.getTime())) return "";
    try { return d.toLocaleDateString([], { weekday: "short" }) + " " + d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }); } catch (e) { return ""; }
  }
  function nbaEarlyPts(x) { var a = Math.abs(x); return (Math.abs(a - Math.round(a)) < 1e-9 ? String(Math.round(a)) : a.toFixed(1)) + (Math.abs(a - 1) < 1e-9 ? " point" : " points"); }
  /* an early-total file from slate.py: every game read; a call already held stands at its number and only notes the newer one */
  function nbaEarlyApply(d, fname) {
    if (!d || d.format !== "callsheet2.early" || !Array.isArray(d.games)) throw new Error("not an early-total file");
    var calls = [], read = 0, kept = 0, waiting = 0;
    d.games.forEach(function (g) {
      if (!g || g.sport !== "NBA" || !g.away || !g.home || !g.gdate) return;
      var line = nbaEarlyNum(g.line), centre = nbaEarlyNum(g.centre), side = g.side === "OVER" || g.side === "UNDER" ? g.side : "";
      var e = { gdate: String(g.gdate), away: String(g.away), home: String(g.home), at: String(g.at || d.generated || ""), book: String(g.book || ""), line: line, opened: nbaEarlyNum(g.opened), centre: centre,
                gap: centre !== null && line !== null ? Math.round((centre - line) * 10) / 10 : null, side: side, call: !!g.call && !!side && line !== null && centre !== null, to: nbaEarlyNum(g.to),
                b2b: Array.isArray(g.b2b) ? [!!g.b2b[0], !!g.b2b[1]] : [false, false] };
      var id = nbaEarlyId(e), old = nbaEarly[id];
      read++;
      if (old && old.call) { if (line !== null) old.last = { at: e.at, line: line }; kept++; return; }
      nbaEarly[id] = e;
      if (e.call) calls.push(e); else if (line === null) waiting++;
    });
    nbaEarlySave();
    if (d.date && $("boardDate")) $("boardDate").value = d.date;
    renderBoard(); renderCalib();
    say("Early totals for <b>" + esc(d.date || "") + "</b> from " + esc(fname) + ": " + read + " game" + (read === 1 ? "" : "s") + " read, <b>" + calls.length + "</b> new call" + (calls.length === 1 ? "" : "s") +
        (calls.length ? " (" + calls.map(function (e) { return esc(e.away) + " @ " + esc(e.home) + " " + e.side + " " + e.line; }).join("; ") + ")" : "") +
        (kept ? "; " + kept + " call" + (kept === 1 ? "" : "s") + " already held " + (kept === 1 ? "stands" : "stand") + " at " + (kept === 1 ? "its" : "their") + " own number" : "") +
        (waiting ? "; " + waiting + " with no number yet: run it again later tonight" : "") + ". A call is a bet for tonight, at its number or better. The board shows the list.");
  }
  function nbaEarlyRow(e) { return card.filter(function (r) { return r.sport === "NBA" && (r.gdate || "") === e.gdate && r.away === e.away && r.home === e.home && !isVoid(r); })[0] || null; }
  function nbaEarlyRes(e, row) {   // the call against the final, at the number it was made at
    row = row === undefined ? nbaEarlyRow(e) : row;
    var fin = row && row.finals; if (!fin || !rowGraded(row)) return null;
    var fa = parseFloat(fin.fa), fh = parseFloat(fin.fh); if (!isFinite(fa) || !isFinite(fh)) return null;
    var t = fa + fh; return Math.abs(t - e.line) < 1e-9 ? "push" : ((t > e.line) === (e.side === "OVER") ? "win" : "loss");
  }
  /* where the number went: the row's close where it has one, else the line the row carries, else a later early run's number.
     {line, from, pts}: pts is how far it moved the call's way (an over's number up, an under's down) */
  function nbaEarlyLater(e, row) {
    row = row === undefined ? nbaEarlyRow(e) : row;
    var c = row && row.close ? nbaEarlyNum(row.close.ctot) : null, l = row && row.inputs ? nbaEarlyNum(row.inputs.line) : null, x = e.last ? nbaEarlyNum(e.last.line) : null;
    var line = c !== null ? c : l !== null ? l : x, from = c !== null ? "the close" : l !== null ? "the card's line" : "a later run";
    if (line === null || e.line === null) return null;
    return { line: line, from: from, pts: (line - e.line) * (e.side === "OVER" ? 1 : -1) };
  }
  function nbaEarlyOn(dateISO) {
    var all = Object.keys(nbaEarly).map(function (k) { return nbaEarly[k]; }).filter(function (e) { return e && e.gdate === dateISO; });
    var byGap = function (a, b) { return (Math.abs(b.gap || 0) - Math.abs(a.gap || 0)) || (a.away < b.away ? -1 : a.away > b.away ? 1 : 0); };
    return { all: all, calls: all.filter(function (e) { return e.call; }).sort(byGap), near: all.filter(function (e) { return !e.call && e.gap !== null; }).sort(byGap), waiting: all.filter(function (e) { return e.line === null; }) };
  }
  function nbaEarlyTakeBtn(e, res) {
    if (res) return e.taken ? '<span class="chip taken">TAKEN</span>' : '';
    return '<button type="button" class="takebtn' + (e.taken ? ' on' : '') + '" data-etake="' + esc(nbaEarlyId(e)) + '" title="' + (e.taken ? 'Marked as a bet you placed: click to unmark it' : 'Mark this call as a bet you placed') + '">' + (e.taken ? '&#10003; Taking' : 'Take') + '</button>';
  }
  function nbaEarlyToggle(id) {
    var e = nbaEarly[id]; if (!e || !e.call || nbaEarlyRes(e)) return;
    if (e.taken) delete e.taken; else e.taken = { at: new Date().toISOString() };
    nbaEarlySave(); renderBoard(); renderCalib();
  }
  function nbaEarlyRecWords(s) { return s && (s.n || s.p) ? s.w + "-" + s.l + (s.p ? "-" + s.p : "") + ", " + sgn(s.units, 1) + "u" : "none graded yet"; }
  function nbaEarlyCard(e, i) {
    var row = nbaEarlyRow(e), res = nbaEarlyRes(e, row), later = nbaEarlyLater(e, row), rec = nbaEarlyRecord(), when = nbaEarlyWhen(e.at);
    var moved = later ? (Math.abs(later.pts) < 1e-9 ? "where it was" : nbaEarlyPts(later.pts) + (later.pts > 0 ? " its way" : " against it")) : "";
    return '<div class="pk call early value' + (res ? ' ' + res : '') + '"' + (row ? ' data-open="' + row.id + '" title="Load ' + esc(e.away + " @ " + e.home) + ' into the form"' : '') + '>' +
      '<div class="n1">#' + (i + 1) + ' · EARLY · THE TOTAL A DAY AHEAD</div>' +
      '<div class="n2">Total ' + e.side + ' ' + e.line + (res ? ' <span class="chip ' + res + '">' + esc(resText(res).toUpperCase()) + '</span>' : '') + '</div>' +
      '<div class="n3">' + esc(e.book || "the scoreboard's book") + (when ? ' at ' + esc(when) : '') + ' · the simulation\'s plain total is ' + e.centre.toFixed(1) + ', ' + nbaEarlyPts(e.gap) + ' ' + (e.gap > 0 ? 'over' : 'under') + ' that number' +
        (e.to !== null ? ' · good ' + (e.side === 'OVER' ? 'up to ' : 'down to ') + e.to : '') + (e.b2b[0] || e.b2b[1] ? ' · ' + esc(e.b2b[0] && e.b2b[1] ? 'both clubs' : e.b2b[0] ? e.away : e.home) + ' on the second night' : '') +
        (later ? ' · the number since: ' + later.line + ' by ' + later.from + ', ' + moved : ' · a bet for the evening it is read: by the morning the number has caught up') + '</div>' +
      '<div class="n4">' + esc(e.away + " @ " + e.home) + ' · ' + esc(NBA_EARLY_NOTE) + ' · here: ' + esc(nbaEarlyRecWords(rec.all)) + '</div>' +
      '<div class="n6">' + nbaEarlyTakeBtn(e, res) + '</div></div>';
  }
  function nbaEarlyHead(N) {
    var rec = nbaEarlyRecord(), at = N.all.map(function (e) { return e.at || ""; }).sort().pop() || "", when = nbaEarlyWhen(at), w = N.near[0];
    return "tomorrow's totals, read the evening before (Run NBA early.bat, free) · " + N.all.length + " game" + (N.all.length === 1 ? "" : "s") + " read" + (when ? ", the last at " + when : "") + " · " +
           (N.calls.length ? N.calls.length + " call" + (N.calls.length === 1 ? "" : "s") + ": the simulation's plain total " + NBA_EARLY.gap + " or more from the number" : "no call: no game stands " + NBA_EARLY.gap + " or more from its number") +
           (w ? " · the widest of the rest " + w.away + " @ " + w.home + " at " + Math.abs(w.gap).toFixed(1) : "") + (N.waiting.length ? " · " + N.waiting.length + " with no number yet: run it again later tonight" : "") +
           " · bet a call the evening it is read, at its number or better · here: " + nbaEarlyRecWords(rec.all) + " · shown, not scored";
  }
  /* the record: every call at the number it was made at, once its game is on the card and graded; the ones marked; and what the
     number did afterwards on every call whose row has a later number */
  function nbaEarlyRecord() {
    var mk = function () { return { w: 0, l: 0, p: 0, units: 0, n: 0 }; }, R = { all: mk(), over: mk(), under: mk(), taken: mk(), clv: { n: 0, up: 0, down: 0, sum: 0 }, calls: 0, open: 0 };
    var add = function (s, res) { if (res === "push") { s.p++; return; } s.n++; if (res === "win") { s.w++; s.units += decimalOf(NBA_EARLY.price) - 1; } else { s.l++; s.units -= 1; } };
    Object.keys(nbaEarly).forEach(function (k) {
      var e = nbaEarly[k]; if (!e || !e.call) return;
      var row = nbaEarlyRow(e), res = nbaEarlyRes(e, row), later = nbaEarlyLater(e, row);
      R.calls++;
      if (later && later.from !== "a later run") { R.clv.n++; R.clv.sum += later.pts; if (later.pts > 1e-9) R.clv.up++; else if (later.pts < -1e-9) R.clv.down++; }
      if (!res) { R.open++; return; }
      add(R.all, res); add(e.side === "OVER" ? R.over : R.under, res); if (e.taken) add(R.taken, res);
    });
    return R;
  }
  function nbaEarlyRecordHtml() {   // on the NBA record, ahead of the first half
    var R = nbaEarlyRecord(); if (!R.calls) return "";
    var cls = function (s) { return s.units > 0 ? "good" : s.units < 0 ? "bad" : ""; };
    var row = function (label, s, note) {
      return '<tr><td>' + label + '</td><td>' + (s.n || s.p ? s.w + '-' + s.l + (s.p ? '-' + s.p : '') : 'none yet') + '</td><td class="' + cls(s) + '">' + (s.n ? (100 * s.w / s.n).toFixed(1) + '%' : '') + '</td><td class="' + cls(s) + '">' + (s.n ? sgn(s.units, 1) + 'u' : '') + '</td><td class="dim">' + note + '</td></tr>';
    };
    var c = R.clv, mean = c.n ? c.sum / c.n : 0;
    return '<div class="simrecview">The early total <span class="tag">the simulation\'s plain total against tomorrow\'s number, read the evening before (Run NBA early.bat) · ' + R.calls + ' call' + (R.calls === 1 ? '' : 's') + ', ' + R.open + ' not graded yet · each graded at the number it was made at, once its game is on the card and graded, at ' + sgn(NBA_EARLY.price, 0) + ' a side (no price is held) · shown, not scored</span></div>' +
      '<table class="form simrectab earlytab"><thead><tr><th>The call</th><th>Record</th><th>Does</th><th>Units</th><th>Measured before</th></tr></thead><tbody>' +
      row('<b>Every call</b>', R.all, '8 or more apart: the line then moved its way 68 times to 18, by 2.8 points, and its side won 54-38 on three seasons') + row('&nbsp;&nbsp;the overs', R.over, 'the plain total above the number: 33-28') + row('&nbsp;&nbsp;the unders', R.under, 'the plain total below it: 21-10') +
      row('<b>The ones you marked</b>', R.taken, 'the calls you pressed Take on') +
      '<tr><td><b>What the number did afterwards</b></td><td colspan="3">' + (c.n ? 'moved the call\'s way on ' + c.up + ' of ' + c.n + ', against it on ' + c.down + ': <b>' + sgn(mean, 2) + '</b> points a call' : 'no call has a later number yet') +
      '</td><td class="dim">the row\'s close, else its line: 68 of 86 moved the call\'s way on three seasons, +2.83 a call. It says whether the bets are placed in time</td></tr>' +
      '</tbody></table>';
  }

  /* ============================ THE DECISION ON EVERY GAME (18 Nov 2026) ============================
     The user: "the 'this matchup' setup for the NBA games, it would be nice if it actually made a decision and not a no bet ... If
     the model is going to make a decision, and it needs to for every game, then it needs to say bet ... it doesn't need to be all
     about the price ... let the explanation for the pick be detailed in sense of some math but trends for the teams, players,
     travel, usage increase for certain players ... If it's an over/under game then make that choice. I still like seeing the
     additional info in tonight's signals."
     So on a basketball matchup the pick card is THE DECISION: the game's call (nbaCallOf, the first kind in the order that is not
     cold, the sheet's own read among them from this day), named with a green BET on every game, with what kind of read it is and
     that kind's record, and a why in sections: the call, the numbers, each club's form, pace and the matchup, rest and the
     schedule, who is out and who steps up, the crew, what else speaks on the game, and what the kind has done.
     What the past says, so the card says it too (lab decide_read.py, the season's 210 graded games to 17 Nov):
       the sheet's own read where it had one (23 games)   11-12 (-1.8u): the total 7-6, the moneyline 4-6
       the sheet's side of the total on every game        97-107-6 (-15.4u), its overs 80-89
       the short dog 26-35 (after 315 of 626 where priced 280 on two seasons) · the simulation's side of the total 73-91-5 ·
       the crew's lean 56-59 · the three voices' rule 5-10
       the best number on the board 47-36-1 (+5.7u) · the over behind a tired favourite 6-2 · the likelier winner 145-65 (-3.7u)
     and on last season's closes every way of committing where nothing measured speaks costs the book's cut (lab board_value.py):
     a total half a point off the middle 353-344 (-3.6% a bet), the favourite at the best of four prices -0.3% at 80% and up
     and -6 to -8% below it. The decision says BET because the user asked it to; its strength line says which of these it is.
     Tested the same day for "other players stepping up", against three seasons of lines (lab star_out.py to star_out3.py): with a
     scorer of 18 points a game or more out three to fifteen of his club's games (so the books know) the SIDE is priced (49 to
     53% either way) and the game's TOTAL ran over 207-157 (56.9%, t 3.3; 95-70, 98-75, 14-12 by season), but 110-70 from
     February and 97-87 before it: on record, to build before the trade deadline. A scorer's FIRST games out could not be tested
     fairly: the 2024-25 lines are from two and a half hours before the tip, before the late scratches */
  /* 19 Nov 2026, after the best number went 1-6 on the card's first night and the user wrote "the Bucks vs the Heat went over by 30 points" (the under
     237.5 at one app against a middle of 236.5; the game ended 267): the better number is worth the games that land inside it, 10 of 280 over two
     seasons (lab board_side.py), about two wins in a hundred, so the card calls it a small edge and a small bet and not a measured read */
  var NBA_DEC_STRENGTH = { rule: "measured on two seasons of closes", sheet: "the sheet's own edge at the price", rest: "66-33 on the three seasons it was found on and 419-436 on the seventeen before them: not proven, a small bet",
    number: "a point better than the market's number: a small edge, so a small bet", read: "no measured edge at the price: a small bet", winner: "the book's favourite at the book's price: a small bet or a parlay leg" };
  function nbaJson(v) { var d = null; try { d = v ? (typeof v === "string" ? JSON.parse(v) : v) : null; } catch (e) { d = null; } return d && typeof d === "object" ? d : null; }
  /* whether a club's last game went to overtime, off the slate's form (29 Nov 2026): {away: [...], home: [...]}, each club's last games in order,
     each with how it ended ("REG", or "OT" for any number of overtimes). No form, or no games on it, is no */
  function nbaLastOt(form, side) { var f = nbaJson(form), g = f && Array.isArray(f[side]) ? f[side] : []; var last = g.length ? g[g.length - 1] : null; return !!last && typeof last === "object" && String(last.end || "REG") !== "REG"; }
  function nbaDecNum(v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); }
  function nbaDecType(c) {
    if (c.key === "total" || c.key === "h1") return (c.side === "OVER" ? "an OVER" : "an UNDER") + " game" + (c.key === "h1" ? ", first half" : "");
    if (c.key === "ml") {
      var o = c.mk && c.mk.other ? c.mk.other.price : null;
      var dog = +c.price > 0 || (o !== null && o !== undefined && isFinite(+o) && decimalOf(+c.price) > decimalOf(+o));
      return c.kind !== "winner" && dog ? "an UPSET game" : "a MONEYLINE game";
    }
    return "a SPREAD game";
  }
  function nbaDecRow(m, fin) {   // the game in the form as a row the calls can read
    return { sport: "NBA", id: 0, gdate: ($("gdate") || {}).value || "", away: m.away, home: m.home, matchup: m.matchup, inputs: snapshot(), markets: m.markets || [], finals: fin || {} };
  }
  function nbaDecFormOf(list, nick, gdate) {   // a club's last five off the row: the record, the scoring, its totals and spreads against their closes, the run it is on
    var g = (list || []).filter(function (x) { return nbaDecNum(x.pf) && nbaDecNum(x.pa); });
    if (!g.length) return null;
    var w = 0, pf = 0, pa = 0, ov = 0, un = 0, cov = 0, ncov = 0;
    g.forEach(function (x) {
      var us = +x.pf, them = +x.pa; if (us > them) w++; pf += us; pa += them;
      var fb = (!nbaDecNum(x.ctot) || !nbaDecNum(x.csp)) ? nbaCardCloseFor(x.date, x.home ? x.opp : nick, x.home ? nick : x.opp) : {};
      var ctot = nbaDecNum(x.ctot) ? +x.ctot : fb.ctot, csp = nbaDecNum(x.csp) ? +x.csp : fb.csp;
      if (nbaDecNum(ctot)) { if (us + them > ctot) ov++; else if (us + them < ctot) un++; }
      if (nbaDecNum(csp)) { var mg = us - them + (x.home ? +csp : -csp); if (mg > 0) cov++; else if (mg < 0) ncov++; }
    });
    var n = g.length, lw = +g[n - 1].pf > +g[n - 1].pa, streak = 1, road = 0, home = 0, i;
    for (i = n - 2; i >= 0; i--) { if ((+g[i].pf > +g[i].pa) === lw) streak++; else break; }
    for (i = n - 1; i >= 0; i--) { if (!g[i].home) road++; else break; }
    for (i = n - 1; i >= 0; i--) { if (g[i].home) home++; else break; }
    var dates = g.map(function (x) { return String(x.date || ""); }), since = gdate ? dates.filter(function (d) { return d >= nbaDecDaysBefore(gdate, 3) && d < gdate; }).length : 0;
    return { n: n, w: w, l: n - w, pf: pf / n, pa: pa / n, ov: ov, un: un, cov: cov, ncov: ncov, streak: streak, won: lw, road: road, home: home, three4: since >= 2 };
  }
  function nbaDecDaysBefore(iso, d) { var t = Date.parse(iso + "T12:00:00Z"); if (!isFinite(t)) return ""; return new Date(t - d * 86400000).toISOString().slice(0, 10); }
  function nbaDecFormLine(nick, f, atHome) {
    var words = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"], nth = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh"];
    var s = "<b>" + esc(nick) + "</b> " + f.w + "-" + f.l + " in their last " + (words[f.n] || f.n) + ", " + f.pf.toFixed(1) + " for and " + f.pa.toFixed(1) + " against";
    if (f.ov + f.un) s += "; their totals went over " + f.ov + "-" + f.un;
    if (f.cov + f.ncov) s += (f.ov + f.un ? " and they covered " : "; they covered ") + f.cov + "-" + f.ncov;
    s += "; " + (f.streak >= 2 ? (f.won ? "won " : "lost ") + "the last " + (words[f.streak] || f.streak) : (f.won ? "won" : "lost") + " the last one");
    if (f.three4) s += "; tonight is their third game in four nights";
    if (!atHome && f.road >= 2) s += "; the " + (nth[f.road + 1] || (f.road + 1) + "th") + " straight on the road";
    else if (atHome && f.road >= 3) s += "; home after " + (words[f.road] || f.road) + " on the road";
    else if (atHome && f.home >= 3) s += "; the " + (nth[f.home + 1] || (f.home + 1) + "th") + " straight at home";
    return s + ".";
  }
  function nbaDecRestWords(r) { return r <= 0 ? "on the second night of a back to back" : r === 1 ? "on a day's rest" : "on " + r + " days' rest"; }
  function nbaDecOut(list, ticked) {   // a club's men out (listed Out, or ticked out on the card), the scorers first, and the men listed short of it
    var out = [], maybe = [];
    (list || []).forEach(function (p) {
      if (!nbaDecNum(p.mpg) || +p.mpg < 10) return;
      (/^out/i.test(String(p.st || "")) || ticked.indexOf(String(p.id)) >= 0 ? out : maybe).push(p);
    });
    var byPts = function (a, b) { return (+b.ppg || 0) - (+a.ppg || 0); };
    out.sort(byPts); maybe.sort(byPts);
    return { out: out, maybe: maybe, pts: out.reduce(function (t, p) { return t + (+p.ppg || 0); }, 0) };
  }
  /* WHO STEPS UP (18 Nov 2026, the user: "other players stepping up ... usage increase for certain players"). For a club's leading
     scorer out (ten points a game or more): each teammate's points, minutes and usage in his games without the man against his
     games with him. From the props run's `step` on his points row (slate.py props_step_up, runs from 19 Nov 2026: his games for
     the club this season). A run before it carries only the game log's notes over his last ten, which name at most two men out
     a game, so that reading is kept to a man whose minutes are first or second among the club's absences. Shown, never scored */
  var NBA_STEP = { ppg: 10, games: 2, diff: 1.0, show: 3, watchPpg: 18, watchLo: 3, watchHi: 15, newPpg: 15 };
  function nbaDecClubRows(row, side) {   // the club's points rows on the night's props
    if (typeof props === "undefined" || !props || !props.length) return [];
    return props.filter(function (r) {
      return (r.gdate || "") === (row.gdate || "") && r.mk === "pts" && !!r.athome === (side === "home") &&
        canonTeam(r.away, "NBA") === canonTeam(row.away, "NBA") && canonTeam(r.home, "NBA") === canonTeam(row.home, "NBA");
    });
  }
  function nbaDecMissed(rows, name) {   // the club's games a man out has missed, by the props run's own split: the most any teammate has played without him; null where the run did not read him
    var n = null;
    rows.forEach(function (r) { (r.step || []).forEach(function (x) { if (x && x.n === name && isFinite(+x.gwo)) n = n === null ? +x.gwo : Math.max(n, +x.gwo); }); });
    return n;
  }
  /* the watch (NBA.md, "A scorer out, against three seasons of lines"): a scorer of 18 a game out three to fifteen of his club's
     games, and no 15-point man on the club inside his first three games out. {fires, clean} for one club */
  function nbaDecOutWatch(row, side, d) {
    var rows = nbaDecClubRows(row, side), fires = false, clean = true;
    d.out.forEach(function (p) {
      if (!(+p.ppg >= NBA_STEP.newPpg)) return;
      var ms = nbaDecMissed(rows, p.n);
      if (ms === null && p.src === "last season") ms = 99;   // the run did not read him and his numbers are last season's: out since before the watch's fifteen games, as far as the page can tell
      if (ms === null || ms < NBA_STEP.watchLo) clean = false;
      else if (+p.ppg >= NBA_STEP.watchPpg && ms <= NBA_STEP.watchHi) fires = true;
    });
    return { fires: fires, clean: clean };
  }
  function nbaDecStepUps(row, side, d) {
    var res = { man: null, src: "", split: [], flat: false, gone: false, fresh: false, lift: [], top: [] };
    var man = d.out.filter(function (p) { return +p.ppg >= NBA_STEP.ppg; })[0];
    if (!man) return res;
    res.man = man;
    var rows = nbaDecClubRows(row, side).filter(function (r) { return r.name !== man.n; });
    if (!rows.length) return res;
    var byMpg = d.out.slice().sort(function (a, b) { return (+b.mpg || 0) - (+a.mpg || 0); }), named = byMpg.slice(0, 2).indexOf(man) >= 0;
    var avg = function (gs, i) { return gs.length ? gs.reduce(function (t, g) { return t + (+g[i] || 0); }, 0) / gs.length : null; };
    var list = [];
    rows.forEach(function (r) {
      var e = (r.step || []).filter(function (x) { return x && x.n === man.n; })[0], src = "step";
      if (!e && named && r.log && r.log.length) {   // the game log's notes, his last ten
        var wo = r.log.filter(function (g) { return (g[5] || []).some(function (t) { return String(t).indexOf(man.n + " out (") === 0; }); });
        var w = r.log.filter(function (g) { return wo.indexOf(g) < 0; });
        e = { gw: w.length, gwo: wo.length, pw: avg(w, 4), pwo: avg(wo, 4), mw: avg(w, 3), mwo: avg(wo, 3), uw: null, uwo: null }; src = "log";
      }
      if (!e) return;
      var part = (r.parts || []).filter(function (x) { return x && x.k === "out" && isFinite(+x.eff); })[0];
      list.push({ name: r.name, e: e, src: src, proj: isFinite(+r.proj) ? +r.proj : null, usg: isFinite(+r.usg) && r.usg !== null ? +r.usg : null,
                  eff: part ? +part.eff : null, dmin: r.chg && isFinite(+r.chg.dmin) ? +r.chg.dmin : null });
    });
    var byProj = function (a, b) { return (b.proj || 0) - (a.proj || 0); };
    res.top = rows.map(function (r) { return { name: r.name, proj: isFinite(+r.proj) ? +r.proj : null, usg: isFinite(+r.usg) && r.usg !== null ? +r.usg : null }; }).filter(function (x) { return x.proj !== null; }).sort(byProj).slice(0, NBA_STEP.show);
    res.src = list.some(function (x) { return x.src === "step"; }) ? "step" : "log";
    if (res.src === "step") list = list.filter(function (x) { return x.src === "step"; });
    else if (man.src === "last season") { res.gone = true; return res; }   // his numbers are last season's: a game or two this season at most, so their numbers are already without him, whatever the log's notes name
    if (!list.length) return res;
    var maxWo = Math.max.apply(null, list.map(function (x) { return x.e.gwo; })), maxW = Math.max.apply(null, list.map(function (x) { return x.e.gw; }));
    var both = list.filter(function (x) { return x.e.gw >= NBA_STEP.games && x.e.gwo >= NBA_STEP.games && x.e.pw !== null && x.e.pwo !== null; });
    if (both.length) {
      res.split = both.filter(function (x) { return x.e.pwo - x.e.pw >= NBA_STEP.diff; }).sort(function (a, b) { return (b.e.pwo - b.e.pw) - (a.e.pwo - a.e.pw); }).slice(0, NBA_STEP.show);
      res.flat = !res.split.length && res.src === "step";   // the log's notes name two men a game at most: no "nobody moved" on them
    } else if (maxWo < NBA_STEP.games && (res.src === "step" || maxWo > 0)) {   // no games without him to read: newly out
      res.fresh = true;
      res.lift = list.filter(function (x) { return x.eff !== null && x.eff >= 0.3; }).sort(function (a, b) { return b.eff - a.eff; }).slice(0, NBA_STEP.show);
    } else if (maxW < NBA_STEP.games && res.src === "step") res.gone = true;
    return res;
  }
  function nbaDecStepWords(st) {
    if (!st.man) return "";
    var last = function (n) { return String(n).split(" ").slice(1).join(" ") || String(n); }, who = esc(last(st.man.n)), f1 = function (v) { return (+v).toFixed(1); };
    var topWords = function () { return st.top.map(function (x) { return esc(x.name) + " " + f1(x.proj) + (x.usg !== null ? " (usage " + f1(x.usg) + "%)" : ""); }).join(", "); };
    if (st.split.length) return " Stepping up without " + who + " (" + (st.src === "step" ? "each man's games for the club this season" : "each man's last ten games") + "): " + st.split.map(function (x) {
      var e = x.e, u = e.uwo !== null && e.uw !== null && e.uwo !== undefined && e.uw !== undefined;
      return esc(x.name) + " " + f1(e.pwo) + " points in " + f1(e.mwo) + " minutes" + (u ? " on " + f1(e.uwo) + "% usage" : "") + " over the " + e.gwo + " without him, " +
        f1(e.pw) + " in " + f1(e.mw) + (u ? " on " + f1(e.uw) + "%" : "") + " over the " + e.gw + " with him";
    }).join("; ") + ".";
    if (st.flat) return " Nobody's scoring has moved a point a game without " + who + " this season." + (st.top.length ? " Tonight's scoring by the props run: " + topWords() + "." : "");
    if (st.fresh) return " " + who + " is newly out: " + (st.src === "step" ? "no more than one game without him this season" : "no more than one game without him in their last ten") +
      (st.lift.length ? ". The props run lifts " + st.lift.map(function (x) { return esc(x.name) + " " + sgn(x.eff, 1) + " points to " + f1(x.proj) + (x.dmin !== null && Math.abs(x.dmin) >= 0.5 ? " (" + sgn(x.dmin, 1) + " minutes)" : ""); }).join(", ") : "") + ".";
    if (st.gone && st.top.length) return " " + who + (st.src !== "step" ? " has hardly played this season" : " has hardly played with them this season") + ": the scoring already runs through " + topWords() + " by the props run.";
    if (st.top.length) return " Tonight's scoring by the props run: " + topWords() + ".";
    return "";
  }
  function nbaDecCallWords(c, row, m, V) {   // the first paragraph: the call itself, by its kind
    var pc = function (p) { return (100 * p).toFixed(1) + "%"; };
    if (c.kind === "rest") return "<b>" + esc(c.fav) + "</b> are " + pc(c.pfav) + " by the books and played last night; <b>" + esc(c.dog) + "</b> rested " + (c.dogRest === 1 ? "a day" : c.dogRest + " days") +
      ". A favourite of 70% or more on the second night against a rested club went over the total 66-33 on the three seasons this was found on (32-16, 28-15 and 6-2), where the same favourites rested went 360-367. On the seventeen seasons before them the same spot, the tired favourite laying 5.5 or more, went 419-436, and 48-40 on the two nearest, so the long record does not back it: the over, as a small bet, at " + (c.app ? "the lowest total your four apps post" : "the carded total") + ".";
    if (c.kind === "number") {
      var s = (c.app ? esc(bookName(c.app)) + " posts " : "The app posts ") + c.line + " where the middle of " + c.books + " books is " + c.mid + ": " + (Math.abs(c.gap - 1) < 1e-9 ? "a point" : c.gap + " points") + " " + (c.side === "OVER" ? "under" : "over") +
        " it, on the " + c.side.toLowerCase() + "'s side. A total a point or more off the middle at one of your four apps won 105-84 (55.6%) on last season's closes. The point itself decides few games: the final landed within a point of the app's number on 10 of 280 such calls over two seasons, so this is a small edge and no read of the game.";
      if (m && m.total && isFinite(+m.total.projected)) {
        var sp = nbaSplit(+c.line, +m.total.projected), mine = c.side === "OVER" ? sp[0] : sp[2], live = 1 - sp[1];
        mine = live > 0 ? mine / live : 0.5;
        s += " The sheet's own projection is " + (+m.total.projected).toFixed(1) + ": at " + c.line + " that is the " + c.side.toLowerCase() + " " + pc(mine) + " of the time, so the sheet " + (mine >= 0.5 ? "does not argue." : "leans the other way; the number has the better record.");
      }
      return s;
    }
    if (c.kind === "rule" && V) { var vw = nbaVoicesWords(V); return "Three voices on the total: " + vw.bits.join("; ") + ". " + vw.verdict + ". The simulation and the crew on one side with the sheet not against it went 149-113 (56.9%) on three seasons of closes."; }
    if (c.kind === "sheet" || c.kind === "read") {
      var w0 = ""; try { w0 = pickWhy({ mk: c.mk, type: c.type || "" }, m, "NBA"); } catch (e) { w0 = ""; }
      if (c.kind === "read") w0 = w0.replace("the price asks more than that chance, so this is the likeliest side, not a value bet.", "the price asks a little more than that chance: this is the sheet's read of the game and not an edge at the price, so the bet is a small one.");
      return w0 || (esc(c.pick) + " at " + pc(c.p) + " by the sheet.");
    }
    var cost = c.p * (decimalOf(c.price) - 1) - (1 - c.p);
    return "By the middle of " + (c.books > 1 ? c.books + " books" : "the carded book") + " <b>" + esc(c.pick.replace(/ to win$/, "")) + "</b> win " + pc(c.p) + " of the time; the best of your four prices is " + sgn(c.price, 0) + (c.app ? " at " + esc(bookName(c.app)) : "") +
      ", which needs " + pc(c.need) + ": " + (cost >= 0 ? "it pays " + sgn(cost * 100, 1) + "% a bet at that." : "it costs " + (-cost * 100).toFixed(1) + "% a bet.") + " Nothing measured speaks on this game and the sheet's inputs do not move a side a point off the book, so the decision is the likelier winner.";
  }
  /* ---- the bets against the money (19 Nov 2026). The user, with a screenshot of "sharp money vs public money" (a club with 15% of
     the bets and 65% of the money): "Sharp betting from pros and where the money is going type stuff", and then: "Is there an
     example I may be able to see ... regarding the model". DraftKings prints the share of the bets and of the money on a game's
     spread, total and moneyline on an open page of its own; the odds run keeps it (splits-log.json) and puts the newest count on
     the row (nbasplits: {at, upd, n, ml {a, h: [odds, money, bets]}, sp {a, h: [number, odds, money, bets]}, tot {o, u: [number,
     odds, money, bets]}}). The decision's why says where the money sits and tonight's signals carry the widest gap. Shown, never
     scored: one book's customers, thin early in the day, and kept from this day to be measured (NBA.md, "Three in-play ideas
     and where the money goes") ---- */
  /* 27 Nov 2026, OFF THE CARD (the user: "Im wondering if the where money is is working or worth it"). On the 48 games of 19 to 25
     Nov that kept a count before the tip, the side with the larger bets went 30-35 (the spread 9-13, the moneyline 4-9, the total
     17-13) and every named side 80-64 at DraftKings' own prices, nearly all of that favourites on the moneyline at minus prices.
     Taken apart (lab money_deep.py): the spread side with most of the money where most of the BETS were on the other side, the
     "sharp against public" read itself, went 3-10; the spread side with most of the bets 29-19. It is not working, there is no
     history of the count to test it on, and the chip and the box were in the way of the decision. So the box, its chips and the
     box of a game with no lines yet are gone; a count that is loaded is still kept on the row and still counted on the NBA
     record, where it can turn if it is ever going to. */
  var NBA_SPLITS_GAP = 20;   // points of share, the money less the bets, at which a side is named
  function nbaSplitsOf(raw) {
    var s = null; try { s = raw ? JSON.parse(raw) : null; } catch (e) { s = null; }
    if (!s || typeof s !== "object") return null;
    var share = function (v) { return nbaDecNum(v) && +v >= 0 && +v <= 100; };
    var ok = function (v, n) { return Array.isArray(v) && v.length === n && share(v[n - 2]) && share(v[n - 1]) && (n === 3 || nbaDecNum(v[0])); };
    var out = { at: String(s.at || ""), upd: String(s.upd || ""), pre: s.pre !== false, n: nbaDecNum(s.n) ? +s.n : 1 };
    if (s.sp && ok(s.sp.a, 4) && ok(s.sp.h, 4)) out.sp = s.sp;
    if (s.tot && ok(s.tot.o, 4) && ok(s.tot.u, 4)) out.tot = s.tot;
    if (s.ml && ok(s.ml.a, 3) && ok(s.ml.h, 3)) out.ml = s.ml;
    return out.sp || out.tot || out.ml ? out : null;
  }
  function nbaSplitsSides(s, away, home) {   // every side the count names: {key, side, label, money, bets, gap}
    var out = [], add = function (key, side, label, v) { var n = v.length; out.push({ key: key, side: side, label: label, money: +v[n - 2], bets: +v[n - 1], gap: +v[n - 2] - +v[n - 1], num: n === 4 ? +v[0] : null, odds: n === 4 ? +v[1] : +v[0] }); };   // num and odds: DraftKings' own number and price in the count, for the record
    if (s.sp) { add("spread", "AWAY", away + " " + sgn(+s.sp.a[0], 1), s.sp.a); add("spread", "HOME", home + " " + sgn(+s.sp.h[0], 1), s.sp.h); }
    if (s.tot) { add("total", "OVER", "the over " + (+s.tot.o[0]), s.tot.o); add("total", "UNDER", "the under " + (+s.tot.u[0]), s.tot.u); }
    if (s.ml) { add("ml", "AWAY", away + " to win", s.ml.a); add("ml", "HOME", home + " to win", s.ml.h); }
    return out;
  }
  /* ---- the money's own record (23 Nov 2026, the user: "Is there a way to tell me how the Sharp better info we added is doing too").
     Every graded game whose row kept a count taken before the tip, graded at DraftKings' own number and price in that count: the
     side with the larger bets (NBA_SPLITS_GAP points more of the money than of the bets), by market; every market's named side
     (the one the card's box prints: ten points or more, else most of the money); and the decision as it was given when the larger
     bets were with it, on the other side, or neither. Shown, never scored. When it was built: 26 games on four nights, the larger
     bets' side 15-17 for +1.6 units (the total 8-6, the spread 4-6, the moneyline 3-5), every named side 42-36 ---- */
  function nbaMoneyRes(x, fa, fh) {
    var m = fh - fa, t = fa + fh, v;
    if (x.key === "ml") return m === 0 ? null : ((m > 0) === (x.side === "HOME") ? "win" : "loss");
    if (!nbaDecNum(x.num)) return null;
    v = x.key === "spread" ? (x.side === "HOME" ? m + +x.num : -m + +x.num) : (x.side === "OVER" ? t - +x.num : +x.num - t);
    return v === 0 ? "push" : v > 0 ? "win" : "loss";
  }
  function nbaMoneyRecord() {
    var mk = function () { return { w: 0, l: 0, p: 0, units: 0, n: 0 }; };
    var add = function (s, res, price) { if (!res) return; if (res === "push") { s.p++; return; } s.n++; if (res === "win") { s.w++; s.units += decimalOf(nbaDecNum(price) && +price ? +price : -110) - 1; } else { s.l++; s.units -= 1; } };
    var R = { hot: { all: mk(), spread: mk(), total: mk(), ml: mk() }, lead: { all: mk(), spread: mk(), total: mk(), ml: mk() }, dec: { "with": mk(), against: mk(), none: mk() }, games: 0, nights: 0, first: "", last: "" };
    var given = {}, nights = {};
    (nbaCallsRecord().list || []).forEach(function (x) { given[x.r.id] = x; });
    card.forEach(function (r) {
      if (r.sport !== "NBA" || isVoid(r) || !rowGraded(r)) return;
      var s = nbaSplitsOf((r.inputs || {}).nbasplits); if (!s || !s.pre) return;   // a count taken after the tip is no read of the game
      var fa = +(r.finals || {}).fa, fh = +(r.finals || {}).fh; if (!isFinite(fa) || !isFinite(fh)) return;
      var sides = nbaSplitsSides(s, r.away, r.home);
      R.games++; nights[r.gdate] = 1; if (!R.first || r.gdate < R.first) R.first = r.gdate; if (r.gdate > R.last) R.last = r.gdate;
      ["spread", "total", "ml"].forEach(function (key) {
        var two = sides.filter(function (x) { return x.key === key; }); if (two.length !== 2) return;
        var up = two[0].gap >= two[1].gap ? two[0] : two[1], big = two[0].money >= two[1].money ? two[0] : two[1], lead = up.gap >= NBA_SPLITS_GAP / 2 ? up : big, res = nbaMoneyRes(lead, fa, fh);
        add(R.lead[key], res, lead.odds); add(R.lead.all, res, lead.odds);
        if (lead.gap >= NBA_SPLITS_GAP) { add(R.hot[key], res, lead.odds); add(R.hot.all, res, lead.odds); }
      });
      var g = given[r.id], mine = g ? sides.filter(function (x) { return x.key === g.c.key && x.side === g.c.side; })[0] : null;
      if (mine) add(R.dec[mine.gap >= NBA_SPLITS_GAP ? "with" : mine.gap <= -NBA_SPLITS_GAP ? "against" : "none"], g.res, g.c.price);
    });
    R.nights = Object.keys(nights).length;
    return R;
  }
  function nbaMoneyRecordHtml() {   // on the NBA record, under the first half's best bets
    var R = nbaMoneyRecord(); if (!R.games) return '';
    var cls = function (s) { return s.units > 0 ? "good" : s.units < 0 ? "bad" : ""; };
    var row = function (label, s, note) {
      return '<tr><td>' + label + '</td><td>' + (s.n || s.p ? s.w + '-' + s.l + (s.p ? '-' + s.p : '') : 'none yet') + '</td><td class="' + cls(s) + '">' + (s.n ? (100 * s.w / s.n).toFixed(1) + '%' : '') + '</td><td class="' + cls(s) + '">' + (s.n ? sgn(s.units, 1) + 'u' : '') + '</td><td class="dim">' + note + '</td></tr>';
    };
    return '<div class="simrecview">Where the money is: the sharp-money read against the finals <span class="tag">off the game\'s card from 27 Nov 2026: the side with the larger bets had lost more than it won · DraftKings\' own count as each row kept it before the tip · ' + R.games + ' game' + (R.games === 1 ? '' : 's') + ' on ' + R.nights + ' night' + (R.nights === 1 ? '' : 's') +
           ', ' + esc(R.first) + ' to ' + esc(R.last) + ' · graded at DraftKings\' own number and price in the count · shown, not scored</span></div>' +
      '<table class="form simrectab moneytab"><thead><tr><th>The read</th><th>Record</th><th>Does</th><th>Units</th><th></th></tr></thead><tbody>' +
      row('<b>The side with the larger bets</b>', R.hot.all, NBA_SPLITS_GAP + ' points or more of the money than of the bets') +
      row('&nbsp;&nbsp;on the spread', R.hot.spread, '') + row('&nbsp;&nbsp;on the total', R.hot.total, '') + row('&nbsp;&nbsp;on the moneyline', R.hot.ml, '') +
      row('<b>Every market\'s named side</b>', R.lead.all, 'for each market, the side with ten points or more of the money than of the bets, else the side with most of the money') +
      row('&nbsp;&nbsp;on the spread', R.lead.spread, '') + row('&nbsp;&nbsp;on the total', R.lead.total, '') + row('&nbsp;&nbsp;on the moneyline', R.lead.ml, '') +
      row('<b>The decision, the larger bets with it</b>', R.dec["with"], 'the game\'s decision as it was given, at its own price') +
      row('<b>The decision, the larger bets on the other side</b>', R.dec.against, '') +
      row('The decision, no gap of ' + NBA_SPLITS_GAP + ' either way', R.dec.none, '') +
      '</tbody></table><div class="note dim">One book\'s customers, counted from 19 Nov 2026 and kept counting on any game whose count is loaded (python slate.py splits, free). A side that truly wins 55% needs about 400 games to show it, so this is a count and not a verdict; nothing here moves a pick, and from 27 Nov nothing of it is on the card. The test it comes from: backing the side a line had already moved to went 752-698 on spreads and 933-930 on totals at the closing number.</div>';
  }
  function nbaDecWhy(c, row, m) {
    var inp = row.inputs || {}, pc = function (p) { return (100 * p).toFixed(1) + "%"; }, li = [], V = null, all = nbaCallsRecord();
    try { V = nbaVoices(row); } catch (e) { V = null; }
    /* the numbers */
    var nums = [];
    if (m && m.total && isFinite(+m.total.projected)) {
      var line = parseFloat(inp.line), o = nbaOddsBlock(inp), tl = o && o.total && o.total.OVER ? o.total.OVER.filter(function (x) { return nbaDecNum(x[2]); }).map(function (x) { return +x[2]; }) : [];
      nums.push("The sheet projects " + (nbaDecNum(m.lamAway) && nbaDecNum(m.lamHome) ? "<b>" + esc(m.away) + " " + (+m.lamAway).toFixed(1) + ", " + esc(m.home) + " " + (+m.lamHome).toFixed(1) + "</b>, " : "") + "a total of <b>" + (+m.total.projected).toFixed(1) + "</b>" +
        (isFinite(line) ? " against the card's " + line + (nbaDecNum(inp.opened) && +inp.opened !== line ? " (it opened " + (+inp.opened) + ")" : "") : "") + (tl.length >= NBA_CALL.books ? "; the middle of " + tl.length + " books is " + nbaMedian(tl) : "") + ".");
    }
    if (nbaDecNum(inp.sp)) nums.push(+inp.sp === 0 ? "The spread is a pick'em." : "The spread is " + esc(+inp.sp > 0 ? row.away : row.home) + " -" + Math.abs(+inp.sp) + ".");
    var w = nbaCallWinner(row), ml = (row.markets || []).filter(function (k) { return k.key === "ml"; })[0];
    if (w) {
      var mine = ml && isFinite(+ml.p) ? (ml.side === w.side ? +ml.p : 1 - +ml.p) : null;
      nums.push("<b>" + esc(w.team) + "</b> win " + pc(w.p) + " of the time by the middle of " + (w.books > 1 ? w.books + " books" : "the carded book") + (mine !== null ? ", " + pc(mine) + " by the sheet" : "") + ".");
    }
    if (V && V.sim) nums.push("The simulation's own view has the " + V.sim.side.toLowerCase() + " at " + (100 * Math.max(V.sim.p, 1 - V.sim.p)).toFixed(0) + "%.");
    if (nums.length) li.push(["The numbers", nums.join(" ")]);
    /* form */
    var form = nbaJson(inp.nbaform) || {}, fa = nbaDecFormOf(form.away, row.away, row.gdate), fh = nbaDecFormOf(form.home, row.home, row.gdate), ctx = nbaJson(inp.nbactx), ctxList = ctx && ctx.length ? ctx : [];
    var ctxOf = function (side, kinds) { return ctxList.filter(function (x) { return x && x.side === side && kinds.indexOf(x.k) >= 0 && x.t; }).map(function (x) { return esc(String(x.t)); }); };
    var fbits = [];
    if (fa) fbits.push(nbaDecFormLine(row.away, fa, false));
    if (fh) fbits.push(nbaDecFormLine(row.home, fh, true));
    fbits = fbits.concat(ctxOf("away", ["record", "form"])).concat(ctxOf("home", ["record", "form"]));
    if (fbits.length) li.push(["Form", fbits.join(" ")]);
    /* pace and the matchup */
    var mbits = [];
    if (nbaDecNum(inp.napace) && nbaDecNum(inp.nhpace)) mbits.push("Pace: " + esc(row.away) + " " + (+inp.napace).toFixed(1) + " possessions a game, " + esc(row.home) + " " + (+inp.nhpace).toFixed(1) + (nbaDecNum(inp.nlpace) ? " (the league " + (+inp.nlpace).toFixed(1) + ")" : "") + ".");
    if (nbaDecNum(inp.naort) && nbaDecNum(inp.nhdrt) && nbaDecNum(inp.nhort) && nbaDecNum(inp.nadrt)) mbits.push(esc(row.away) + " score " + (+inp.naort).toFixed(1) + " per 100 into a defence that allows " + (+inp.nhdrt).toFixed(1) + "; " + esc(row.home) + " score " + (+inp.nhort).toFixed(1) + " into one that allows " + (+inp.nadrt).toFixed(1) + (nbaDecNum(inp.nlrtg) ? " (the league " + (+inp.nlrtg).toFixed(1) + ")" : "") + ".");
    mbits = mbits.concat(ctxOf("away", ["pace", "points", "ratings_faded", "ft", "watched"]).slice(0, 3)).concat(ctxOf("home", ["pace", "points", "ratings_faded", "ft", "watched"]).slice(0, 3));
    if (mbits.length) li.push(["Pace and the matchup", mbits.join(" ")]);
    /* rest and the schedule */
    var rbits = [];
    if (nbaDecNum(inp.narest) && nbaDecNum(inp.nhrest)) {
      var ra = +inp.narest, rh = +inp.nhrest;
      rbits.push(ra === rh ? "Both clubs " + nbaDecRestWords(ra) + "." : esc(row.away) + " " + nbaDecRestWords(ra) + ", " + esc(row.home) + " " + nbaDecRestWords(rh) + ".");
      if (ra <= 0 && rh <= 0) rbits.push("Both on the second night reads level on three seasons of lines (the over 70-73).");
      else if (ra <= 0 || rh <= 0) rbits.push("The books price rest on the side: a club on the second night won 408 of 875 where the moneylines priced 411" + (c.kind === "rest" ? "; on the three seasons to hand the total ran over behind a tired favourite of 70% or more, and that is this game's call, a small one." : "; the total has run over only behind a favourite of 70% or more, which this is not."));
    }
    if ((fa && (fa.road >= 2 || fa.three4)) || (fh && (fh.road >= 3 || fh.three4))) rbits.push("Rest days, time zones, a long trip and a third game in four nights each read nothing on the side or the total against two seasons of closing lines: the books price the schedule, so it is shown and not scored.");
    var mv = ctxOf("game", ["move"]); if (mv.length) rbits.push(mv.join(" "));
    if (rbits.length) li.push(["Rest and the schedule", rbits.join(" ")]);
    /* who is out, who steps up */
    var outs = nbaJson(inp.nbaout) || {}, ticked = String(inp.nbaq || "").split(",").filter(function (x) { return x; }), obits = [], wfire = false, wclean = true;
    [["away", row.away], ["home", row.home]].forEach(function (sd) {
      var d = nbaDecOut(outs[sd[0]], ticked);
      if (!d.out.length && !d.maybe.length) return;
      var man = function (p) { return esc(String(p.n)) + " (" + (nbaDecNum(p.ppg) ? (+p.ppg).toFixed(1) + " points" : "") + (nbaDecNum(p.mpg) ? (nbaDecNum(p.ppg) ? ", " : "") + (+p.mpg).toFixed(0) + " minutes" : "") + ")"; };
      var t = "<b>" + esc(sd[1]) + "</b>";
      if (d.out.length) t += " without " + d.out.slice(0, 4).map(man).join(", ") + (d.out.length > 4 ? " and " + (d.out.length - 4) + " more" : "") + ": " + d.pts.toFixed(1) + " points a game out";
      if (d.maybe.length) t += (d.out.length ? "; " : " ") + "listed short of out: " + d.maybe.slice(0, 3).map(function (p) { return esc(String(p.n)) + " (" + esc(String(p.st || "")) + (nbaDecNum(p.ppg) ? ", " + (+p.ppg).toFixed(1) + " points" : "") + ")"; }).join(", ");
      var st = nbaDecStepUps(row, sd[0], d), ww = nbaDecOutWatch(row, sd[0], d);
      if (ww.fires) wfire = true;
      if (!ww.clean) wclean = false;
      obits.push(t + "." + nbaDecStepWords(st));
    });
    if (obits.length) {
      if (wfire && wclean) obits.push("Watched, not scored: with a scorer of 18 a game out three to fifteen of his club's games, and nobody of 15 a game newly out, the total ran over 207-157 on three seasons of lines (56.9%), nearly all of it from February on (110-70, against 97-87 before); the side was priced.");
      obits.push("A club's own absences are in the line by the tip; what moves is the players' own numbers, which the props read.");
      li.push(["Who is out, who steps up", obits.join(" ")]);
    }
    /* the crew */
    var names = nbaCrewNames(inp.ncrew), cl = null; try { cl = nbaCrewLean(row); } catch (e) { cl = null; }
    if (names.length) li.push(["The crew", esc(names.join(", ")) + (cl ? ": " + (cl.lean === "even" ? "no lean (z " + sgn(cl.z, 1) + ")" : "leans " + cl.lean + " (z " + sgn(cl.z, 1) + ")") + ". A crew predicts the night's free throws, not the total: its lean alone went 56-59 on this season's games to 17 Nov, so it is a voice and not a call." : ": not in the table.")]);
    /* what else speaks on the game */
    var ks = nbaCallKinds(row); nbaCallLive(ks, all);   // marks a read that repeats a cold call's pick
    var also = ks.filter(function (x) { return x.kind !== c.kind; }).map(function (x) {
      var kd = NBA_CALL_KINDS.filter(function (q) { return q[0] === nbaCallBucket(x); })[0], rec = all[kd[0]];
      var t = esc(kd[1].replace(/^[A-Z]+ · /, "")) + " says <b>" + esc(x.pick) + "</b>" + (x.app ? " at " + esc(bookName(x.app)) : "") + " (" + esc(nbaCallRecWords(rec)) + (rec.cold ? ": cold, left out of the order" : x.dup ? ": the same pick as a call that is cold here, left out with it" : "") + ")";
      var xl = parseFloat(inp.line);
      if (x.kind === "read" && x.key === "total" && c.key === "total" && x.side !== c.side && nbaDecNum(c.line) && isFinite(xl) && m && m.total && isFinite(+m.total.projected)) {
        var pj = +m.total.projected, lo = Math.min(+c.line, xl), hi = Math.max(+c.line, xl);
        if (pj > lo && pj < hi) t += ": the sheet's " + pj.toFixed(1) + " sits between the two numbers, so it is the " + c.side.toLowerCase() + " at " + c.line + " and the " + x.side.toLowerCase() + " at " + xl + " at once, and the decision takes the better number";
      }
      return t;
    });
    if (also.length) { var at = also.join("; ") + "."; li.push(["Also on this game", at.charAt(0).toUpperCase() + at.slice(1)]); }
    /* the early total (27 Nov 2026): what was called on this game the evening before, at what number, and where the number is now */
    var ee = nbaEarly[nbaEarlyId({ gdate: row.gdate || "", away: row.away, home: row.home })];
    if (ee && ee.call) {
      var el = nbaEarlyLater(ee, nbaEarlyRow(ee) || { inputs: inp }), ew = nbaEarlyWhen(ee.at);
      li.push(["The early total", "Read " + (ew ? esc(ew) : "the evening before") + ": <b>Total " + ee.side + " " + ee.line + "</b> at " + esc(ee.book || "the scoreboard's book") + ", the simulation's plain total " + ee.centre.toFixed(1) + " standing " + nbaEarlyPts(ee.gap) + " " + (ee.gap > 0 ? "over" : "under") + " it." +
        (el ? " The number is " + el.line + " by " + el.from + ", " + (Math.abs(el.pts) < 1e-9 ? "where it was" : nbaEarlyPts(el.pts) + (el.pts > 0 ? " the call's way" : " against it")) + "." : "") +
        " It was a bet for the evening it was read: at today's number nothing of it is measured."]);
    }
    return li;
  }
  function nbaDecisionBlock(pk, m, fin) {
    var row = nbaDecRow(m, fin), c = null;
    try { c = nbaCallOf(row); } catch (e) { c = null; }
    if (!c) return pickBlock(pk, m, "NBA");
    var kd = NBA_CALL_KINDS.filter(function (q) { return q[0] === nbaCallBucket(c); })[0], rec = nbaCallsRecord()[kd[0]], given = nbaCallsRecord().given;
    var res = fin ? nbaCallRes(c, row) : null, V = null; try { V = nbaVoices(row); } catch (e) { V = null; }
    var o = nbaOddsBlock(row.inputs), where = c.app ? esc(bookName(c.app)) : (o && o.book && (c.kind === "read" || c.kind === "sheet" || c.kind === "rule") ? esc(bookName(o.book)) + ", the card's book" : "");
    var big = c.p !== null && c.p !== undefined && isFinite(+c.p) && c.kind !== "rule" ? (c.p * 100).toFixed(1) + "%" : sgn(c.price, 0);
    var why = nbaDecWhy(c, row, m), likely = likeliestOf(m && m.markets);
    var h = '<div class="pickcard decision ' + esc(c.kind) + (res ? ' ' + res : '') + '" data-key="' + esc(c.key) + '" data-side="' + esc(c.side) + '" data-kind="' + esc(c.kind) + '">' +
      '<div class="lab">The decision · ' + esc(nbaDecType(c)) + '</div>' +
      '<div class="head"><div class="pick ' + sideClass(c.side) + '">' + esc(c.pick) + '<span class="band hot">BET</span>' + (res ? '<span class="chip ' + res + '" style="margin-left:8px;vertical-align:2px">' + esc(resText(res)) + '</span>' : '') + '</div>' +
      '<div class="p">' + big + '</div></div>' +
      '<div class="dplace">' + (big === sgn(c.price, 0) ? (where ? 'at ' + where + ' · ' : '') : sgn(c.price, 0) + (where ? ' at ' + where : '') + ' · ') + 'needs ' + (implied(c.price) * 100).toFixed(1) + '%</div>' +
      '<div class="dkind"><b>' + esc(kd[1].replace(/^[A-Z]+ · /, "")) + '</b> · ' + esc(nbaCallRecWords(rec)) + ' · ' + esc(NBA_DEC_STRENGTH[c.kind] || "") + '</div>' +
      '<div class="why"><b>Why</b>: ' + nbaDecCallWords(c, row, m, V) + '</div>' +
      (why.length ? '<ul class="dwhy">' + why.map(function (x) { return '<li><b>' + esc(x[0]) + '.</b> ' + x[1] + '</li>'; }).join("") + '</ul>' : '') +
      '<div class="also">The decision as given, one a game: ' + esc(nbaCallRecWords(given)) + '. Each kind keeps its own line in the NBA record. A measured kind that has lost here over ' + NBA_CALL_COLD + ' or more calls steps out of the order; the sheet\'s own read steps out only under four wins in ten over as many; the likelier winner always stands.</div></div>';
    var lb = likely && likely.key === c.key && likely.side === c.side ? "" : likelyBlock(likely, pk).replace("Likeliest at any price · not the pick", "Likeliest at any price · not the decision");
    return h + lb;
  }
  /* the apps' numbers as they stand: the newest odds run on the row (oddsNow), else the odds the row was logged with */
  function nbaOddsBlock(inp) { var raw = inp && (inp.oddsNow || inp.odds), o = null; try { o = raw ? JSON.parse(raw) : null; } catch (e) { o = null; } return o; }
  function nbaMiddleMu(inp) { var mu = nbaMainTotal({ odds: (inp || {}).oddsNow || (inp || {}).odds }); if (mu === null) mu = parseFloat((inp || {}).line); return isFinite(mu) ? mu : null; }
  /* every over or under the apps post on the full-game total, the main lines and the alternates: [{book, price, point, alt}] */
  function nbaTotalLegs(o, side) {
    var out = [], seen = {};
    [["total", false], ["alt", true]].forEach(function (src) {
      (((o || {})[src[0]] || {})[side] || []).forEach(function (x) {
        if (NBA_MIDDLE.apps.indexOf(x[0]) < 0 || !isFinite(+x[2]) || !isFinite(+x[1]) || Math.abs(+x[1]) > NBA_MIDDLE.maxPrice) return;
        var k = x[0] + "|" + x[2]; if (seen[k]) return; seen[k] = 1;
        out.push({ book: x[0], price: +x[1], point: +x[2], alt: src[1] });
      });
    });
    return out;
  }
  /* every over/under pair across the apps, best first; the mains for the "apps now" line */
  function nbaMiddlePairs(inp, limit) {
    var o = nbaOddsBlock(inp), mu = nbaMiddleMu(inp); if (!o || mu === null) return null;
    var overs = nbaTotalLegs(o, "OVER"), unders = nbaTotalLegs(o, "UNDER"), out = [];
    overs.forEach(function (a) { unders.forEach(function (b) {
      var gap = b.point - a.point; if (gap < 1 || gap > 15) return;
      var m = nbaMiddleEv(a.point, a.price, b.point, b.price, mu); if (m) out.push({ over: a, under: b, m: m });
    }); });
    out.sort(function (x, y) { return y.m.ev - x.m.ev; });
    var mains = {};
    overs.concat(unders).forEach(function (x) { if (x.alt) return; var d = mains[x.book] || (mains[x.book] = { book: x.book, over: null, under: null }); });
    overs.forEach(function (a) { if (!a.alt && mains[a.book]) mains[a.book].over = a; });
    unders.forEach(function (b) { if (!b.alt && mains[b.book]) mains[b.book].under = b; });
    return { pairs: out.slice(0, limit || 6), n: out.length, pays: out.filter(function (x) { return x.m.pays; }).length, mu: mu, mains: NBA_MIDDLE.apps.map(function (b) { return mains[b]; }).filter(function (x) { return x; }) };
  }
  /* the full-game total legs you hold on a row: the sheet's pick taken, a sim call, the agreement rule; each {side, line, price, how, id} */
  function nbaHeldTotals(row) {
    var out = [];
    (row.markets || []).forEach(function (m) {
      if (m.key !== "total" || !m.take) return;
      var mm = /(OVER|UNDER)\s+(\d+(?:\.\d+)?)/i.exec(String(m.take.pick || m.pick || ""));
      if (mm) out.push({ side: mm[1].toUpperCase(), line: +mm[2], price: m.take.price === null || m.take.price === undefined ? null : +m.take.price, how: "the sheet's pick", id: "sheet" });
    });
    (row.simTakes || []).forEach(function (t) {
      if (t.key !== "total" || t.view === "middle") return;
      out.push({ side: t.side, line: +t.line, price: t.price === null || t.price === undefined ? null : +t.price, how: nbaSimTakeViewLabel(t.view), id: t.id });
    });
    return out;
  }
  /* the watch: for each leg you hold, the best number the apps post on the other side now and whether the pair pays */
  function nbaMiddleWatch(row) {
    var inp = (row && row.inputs) || {}, o = nbaOddsBlock(inp), mu = nbaMiddleMu(inp); if (!o || mu === null) return [];
    var out = [];
    nbaHeldTotals(row).forEach(function (leg) {
      var side2 = leg.side === "OVER" ? "UNDER" : "OVER", best = null;
      nbaTotalLegs(o, side2).forEach(function (x) {
        var lo = leg.side === "OVER" ? leg.line : x.point, hi = leg.side === "OVER" ? x.point : leg.line;
        var m = nbaMiddleEv(lo, leg.side === "OVER" ? leg.price : x.price, hi, leg.side === "OVER" ? x.price : leg.price, mu);
        if (m && (!best || m.ev > best.m.ev)) best = { leg: leg, side: side2, other: x, m: m, lo: lo, hi: hi, mu: mu, first: nbaLegWin(leg.side, leg.line, mu), second: nbaLegWin(side2, x.point, mu) };
      });
      if (best) out.push(best);
    });
    return out;
  }
  function nbaMiddleTakeBtn(row, x) {
    if (!row) return '';
    var t = nbaSimTakeOf(row, "middle", "total", x.side);
    if (isVoid(row) || rowGraded(row)) return t ? '<span class="chip taken">TAKEN</span>' : '';
    return '<button type="button" class="takebtn' + (t ? ' on' : '') + '" data-stake="' + row.id + '|middle|total|' + x.side + '|' + x.other.point + '|' + x.other.price + '|' + x.other.book + '|' + x.leg.id + '" title="' +
           (t ? 'Marked as the second leg you are placing: click to unmark it' : 'Mark the second leg as a bet you are placing') + '">' + (t ? '&#10003; Taking' : 'Take') + '</button>';
  }
  function nbaMiddleWatchHtml(x, row) {
    var pc = function (p) { return (100 * p).toFixed(1) + "%"; }, m = x.m;
    var head = m.pays ? 'MIDDLE OPEN · a ' + (+m.gap.toFixed(1)) + '-point window · pays ' + sgn(100 * m.ev, 1) + '% of the stake' : 'no window yet · ' + (+m.gap.toFixed(1)) + ' points between the numbers' + (m.gap >= NBA_MIDDLE.minGap ? ', the pair ' + sgn(100 * m.ev, 1) + '%' : ', the rule needs three');
    return '<div class="midwatch' + (m.pays ? ' pays' : '') + '"><div class="mwhead"><span class="vbadge' + (m.pays ? ' bet' : '') + '">' + (m.pays ? 'middle' : 'watch') + '</span> <b>' + esc(head) + '</b></div>' +
           '<div class="mwline">You hold <b>' + esc(x.leg.side) + ' ' + esc(String(x.leg.line)) + '</b>' + (x.leg.price === null ? '' : ' at ' + sgn(x.leg.price, 0)) + ' (' + esc(x.leg.how) + '); the market\'s number is ' + esc(String(x.mu)) +
           ', so that leg alone is ' + pc(x.first) + ' to win. The best ' + esc(x.side.toLowerCase()) + ' now: <b>' + esc(bookName(x.other.book)) + ' ' + esc(String(x.other.point)) + ' at ' + sgn(x.other.price, 0) + '</b>' + (x.other.alt ? ' (an alternate)' : '') +
           '. Both win ' + pc(m.pBoth) + ' (the pair needs ' + pc(m.need) + ')' + (m.pHalf > 0.001 ? ', one pushes and one wins ' + pc(m.pHalf) : '') + '; the second leg gives up its vig and takes the loss off the table.</div>' +
           (m.pays ? '<div class="mwtake">' + nbaMiddleTakeBtn(row, x) + ' <span class="dim">Total ' + esc(x.side) + ' ' + esc(String(x.other.point)) + ' at ' + esc(bookName(x.other.book)) + ', the middle with your ' + esc(x.leg.side) + ' ' + esc(String(x.leg.line)) + '</span></div>' : '') + '</div>';
  }
  var midCalc = { ol: "", op: "", ul: "", up: "" };
  function nbaMidCalcOut(mu) {
    var lo = parseFloat(midCalc.ol), hi = parseFloat(midCalc.ul), op = parseFloat(midCalc.op), up = parseFloat(midCalc.up);
    if (!isFinite(lo) || !isFinite(hi)) return '<span class="dim">Type an over number and an under number (the prices default to -110) and the pair is priced off the market\'s number ' + esc(String(mu)) + '.</span>';
    var m = nbaMiddleEv(lo, isFinite(op) ? op : -110, hi, isFinite(up) ? up : -110, mu);
    if (!m) return '<span class="dim">The under number has to sit above the over number.</span>';
    var pc = function (p) { return (100 * p).toFixed(1) + "%"; };
    return '<b>' + (m.pays ? 'Pays' : m.ev > 0 ? 'Positive, but under a three-point gap' : 'The book\'s price') + '</b>: a ' + (+m.gap.toFixed(1)) + '-point window, both win ' + pc(m.pBoth) + (m.pHalf > 0.001 ? ', one pushes and one wins ' + pc(m.pHalf) : '') +
           ', the pair needs ' + pc(m.need) + ' at these prices: ' + sgn(100 * m.ev, 1) + '% of the stake expected (' + sgn(2 * m.ev, 3) + 'u on a unit each).';
  }
  function nbaMidCalcHtml(mu) {
    return '<div class="midcalc"><b>Any pair</b> <span class="dim">· the over number and price, the under number and price</span><div class="midcalcrow">' +
           '<input id="midOverLine" inputmode="decimal" placeholder="over 227.5" value="' + esc(midCalc.ol) + '"><input id="midOverPrice" inputmode="numeric" placeholder="-110" value="' + esc(midCalc.op) + '">' +
           '<input id="midUnderLine" inputmode="decimal" placeholder="under 231.5" value="' + esc(midCalc.ul) + '"><input id="midUnderPrice" inputmode="numeric" placeholder="-110" value="' + esc(midCalc.up) + '"></div>' +
           '<div id="midCalcOut">' + (mu === null ? '<span class="dim">No market number on the row yet: load the odds file.</span>' : nbaMidCalcOut(mu)) + '</div></div>';
  }
  function nbaMidPanel() {
    var el = $("nbaMidPanel"); if (!el) return;
    var f = readNba(), row = nbaSimTakeRow(f), inp = row ? row.inputs : snapshot();
    var P = nbaMiddlePairs(inp, 6), pc = function (p) { return (100 * p).toFixed(1) + "%"; };
    if (!P) { el.innerHTML = '<p class="note">No odds on the row — load the odds file (Run NBA odds) and the apps\' numbers come with it.</p>' + nbaMidCalcHtml(null); return; }
    var h = '<div class="midnow"><b>The apps now</b>' + (row && row.inputs.oddsAt ? ' <span class="dim">(the odds run of ' + esc(String(row.inputs.oddsAt).replace("T", " ").slice(0, 16)) + ' UTC)</span>' : '') + ', the market\'s number <b>' + esc(String(P.mu)) + '</b>: ' +
            P.mains.map(function (x) { return esc(bookName(x.book)) + ' ' + esc(String((x.over || x.under).point)) + ' (' + (x.over ? sgn(x.over.price, 0) : '?') + '/' + (x.under ? sgn(x.under.price, 0) : '?') + ')'; }).join(' · ') + '</div>';
    var W = row ? nbaMiddleWatch(row) : [];
    if (!row) h += '<p class="note">Add the game to the card and take a total (the sheet\'s pick, a sim call or the agreement rule): the watch then names the other leg once the number has run.</p>';
    else if (!W.length) h += '<p class="note">You hold no total on this game yet. Take one (the sheet\'s pick, a sim call or the agreement rule) and the watch names the other leg once the number has run three points or more from it.</p>';
    else W.forEach(function (x) { h += nbaMiddleWatchHtml(x, row); });
    /* the table fits the card at any width (29 Oct 2026, the user: "the table for middles is off"): five columns on fixed widths, the
       app on its own line over the number and price, the break-even under the both-win chance, the verdict in the last cell */
    var leg = function (x) { return '<span class="mbook">' + esc(bookName(x.book)) + (x.alt ? ' <span class="dim">alt</span>' : '') + '</span><span class="mnum">' + esc(String(x.point)) + ' ' + sgn(x.price, 0) + '</span>'; };
    h += '<table class="midtab"><colgroup><col class="c1"><col class="c1"><col class="c2"><col class="c3"><col class="c3"></colgroup><thead><tr><th>Over</th><th>Under</th><th>Gap</th><th>Both win</th><th>The pair</th></tr></thead><tbody>';
    P.pairs.forEach(function (x) {
      h += '<tr class="' + (x.m.pays ? 'pays' : '') + '"><td>' + leg(x.over) + '</td><td>' + leg(x.under) + '</td><td>' + (+x.m.gap.toFixed(1)) + '</td><td>' + pc(x.m.pBoth) + '<span class="mneed">needs ' + pc(x.m.need) + '</span></td>' +
           '<td class="' + (x.m.ev > 0 ? 'good' : 'bad') + '">' + sgn(100 * x.m.ev, 1) + '%<span class="mneed">' + (x.m.pays ? 'pays' : x.m.ev > 0 ? 'under three' : 'the book\'s price') + '</span></td></tr>';
    });
    h += '</tbody></table><div class="dim midnote">' + P.n + ' pair' + (P.n === 1 ? '' : 's') + ' across the apps\' main and alternate numbers, the best six shown; ' + (P.pays ? P.pays + ' pay' + (P.pays === 1 ? 's' : '') + ' at these prices.' : 'none pays at these prices, which is the usual night: the books agree with each other, and the window opens when a number you hold has moved.') + '</div>';
    h += nbaMidCalcHtml(P.mu);
    el.innerHTML = h;
  }
  /* the block on the record (reworked 22 Oct 2026, the user: "add some color... a little more organized"): one table by the
     crew's lean, one by official for everyone who has worked a graded game, the colours on the season's rate and the points */
  function nbaRefsWatchHtml() {
    var mk = function (lean) { return { lean: lean, n: 0, o: 0, u: 0, p: 0, says: 0, pts: 0, units: 0 }; };
    var g = { over: mk("over"), even: mk("even"), under: mk("under") }, byRef = {}, noCrew = 0, noClose = 0;
    var tally = function (s, res, diff, says) {
      if (res === "push") { s.p++; return; }
      s.n++; s.pts += diff; s.says += says;
      if (res === "over") s.o++; else s.u++;
    };
    card.forEach(function (r) {
      if (r.sport !== "NBA" || !r.finals || blank(r.finals.fa) || blank(r.finals.fh)) return;
      var cl = nbaCrewLean(r);
      if (!cl) { noCrew++; return; }
      var c = parseFloat((r.close || {}).ctot);
      if (!isFinite(c)) c = parseFloat((r.inputs || {}).line);   // no close attached: the row's own line, the last the odds run filled (23 Oct 2026)
      if (!isFinite(c)) { noClose++; return; }
      var total = (+r.finals.fa) + (+r.finals.fh), res = total > c ? "over" : total < c ? "under" : "push", says = cl.pastW + cl.pastL ? cl.pastW / (cl.pastW + cl.pastL) : 0.5;
      var s = g[cl.lean];
      tally(s, res, total - c, says);
      if (res !== "push" && cl.lean !== "even") s.units += ((cl.lean === "over") === (res === "over")) ? 100 / 110 : -1;
      cl.officials.forEach(function (o) {
        if (!o.d) return;
        var sr = byRef[o.name] || (byRef[o.name] = { name: o.name, lean: o.lean, z: o.z, pastW: o.pastW, pastL: o.pastL, n: 0, o: 0, u: 0, p: 0, pts: 0, says: 0, units: 0 });
        tally(sr, res, total - c, o.pastW + o.pastL ? o.pastW / (o.pastW + o.pastL) : 0.5);
      });
    });
    var any = g.over.n + g.even.n + g.under.n + g.over.p + g.even.p + g.under.p;
    var chip = function (lean) { return lean === "over" ? '<span class="chip over">OVER LEAN</span>' : lean === "under" ? '<span class="chip under">UNDER LEAN</span>' : '<span class="chip push">EVEN</span>'; };
    var pct = function (x) { return (x * 100).toFixed(1) + "%"; };
    var rateCell = function (s) { var r = s.o / s.n; return '<td class="' + (r > 0.5 ? "over" : r < 0.5 ? "under" : "") + '">' + pct(r) + '</td>'; };
    var ptsCell = function (s) { var v = s.pts / s.n; return '<td class="' + (v > 0 ? "over" : v < 0 ? "under" : "") + '">' + sgn(v, 1) + '</td>'; };
    var unitsCell = function (s, lean) { return lean === "even" ? '<td class="dim">no side</td>' : '<td class="' + (s.units > 0 ? "pos" : s.units < 0 ? "neg" : "") + '">' + sgn(s.units, 2) + 'u</td>'; };
    var h = '<div class="subhead" data-sport="REFS">The referees, as a watch <span class="tag">this season\'s graded totals against the close, by the crew\'s lean in the frozen two-season table · shown, never scored</span></div>';
    h += '<table class="form refs" id="refsLean"><thead><tr><th>Crew lean</th><th>Games</th><th>Over–under</th><th>Past says over</th><th>This season over</th><th>±</th><th>Pts v close</th><th>Flat on the lean</th></tr></thead><tbody>';
    ["over", "even", "under"].forEach(function (lean) {
      var s = g[lean];
      if (!s.n) { h += '<tr><td>' + chip(lean) + '</td><td>0</td><td class="dim" colspan="6">' + (s.p ? s.p + ' push' + (s.p === 1 ? '' : 'es') + ' only' : 'nothing graded with a crew and a close yet') + '</td></tr>'; return; }
      h += '<tr><td>' + chip(lean) + '</td><td>' + s.n + '</td><td>' + s.o + '-' + s.u + (s.p ? '-' + s.p : '') + '</td><td>' + pct(s.says / s.n) + '</td>' + rateCell(s) + '<td class="dim">' + (100 / Math.sqrt(s.n) / 2).toFixed(1) + '</td>' + ptsCell(s) + unitsCell(s, lean) + '</tr>';
    });
    h += '</tbody></table>';
    var refs = Object.keys(byRef).map(function (k) { return byRef[k]; }).sort(function (a, b) { return Math.abs(b.z) - Math.abs(a.z) || a.name.localeCompare(b.name); });
    var refTable = function (id, list) {
      return '<table class="form refs" id="' + id + '"><thead><tr><th>Official</th><th>Lean</th><th>Past two seasons</th><th>This season</th><th>Over rate</th><th>Pts v close</th></tr></thead><tbody>' + list.map(function (s) {
        return '<tr><td>' + esc(s.name) + '</td><td>' + chip(s.lean) + '</td><td>' + s.pastW + '-' + s.pastL + ' <span class="dim">z ' + sgn(s.z, 1) + '</span></td><td>' + s.o + '-' + s.u + (s.p ? '-' + s.p : '') + '</td>' + (s.n ? rateCell(s) : '<td>—</td>') + (s.n ? ptsCell(s) : '<td>—</td>') + '</tr>';
      }).join("") + '</tbody></table>';
    };
    var leaning = refs.filter(function (s) { return s.lean !== "even"; }), even = refs.filter(function (s) { return s.lean === "even"; });
    if (refs.length) {
      h += '<div class="subhead">The leaning officials <span class="tag">the ones the past table flags, who have worked a graded game on the card</span></div>';
      h += leaning.length ? refTable("refsRefs", leaning) : '<div class="verdict">None of the leaning officials has worked a graded game on the card yet.</div>';
      if (even.length) h += '<details class="fold refsfold"><summary><span>Officials with no lean</span> <span class="tag">' + even.length + ' within 1.5 sigma of even in the past table, by the size of the tilt</span></summary><div class="body">' + refTable("refsEven", even) + '</div></details>';
    }
    h += '<div class="verdict">An official 1.5 sigma or more over or under the close across 2024-25 and 2025-26 <b>leans</b> (eight officials over, 450-286 pooled; seven under, 175-270), and a crew leans by the sum of its three. ' +
         'The test is whether the past lean carries: if the over crews keep running over and the under crews under, the crew becomes an input at the season\'s end, scored at what this block says. Two seasons of closes said crews predict free throws (t 7.3) and the total does not follow (t −1.0), so expect both leans to drift toward the league\'s rate. ' +
         'One standard error at twenty games is eleven points; read nothing under a hundred a line. On the matchup, the Referee stats card carries the same lean as its badge.' +
         (any ? '' : ' Nothing graded yet with a crew in the Crew box and a close on the card.') +
         (noCrew ? ' ' + noCrew + ' graded game' + (noCrew === 1 ? '' : 's') + ' without a crew.' : '') + (noClose ? ' ' + noClose + ' without a close or a line.' : '') + '</div>';
    return h;
  }
  /* ===== END NBA BLOCK ===== */
