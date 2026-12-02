  /* ===== PROPS BLOCK: NBA player props (19 Oct 2026) =====
     The user: "set up another tab for player props". slate.py's nba-props run
     writes one file a day with every prop The Odds API lists on the day's
     games and, beside each, the slate's own projection (rate x minutes, the
     regulars out, pace, defence v position) blended with the book's own
     chance. This tab lists them, keeps them, grades them from the nba-grade
     file's box lines, and keeps a record tile. The page scores NOTHING here: a
     prop row is the slate's call as made, so the record is of what was shown
     at the price it was shown. */
  var PROPS_KEY = "callsheet3.props.v1";
  var PROPS_LABEL = { pts: "points", reb: "rebounds", ast: "assists", tpm: "threes", pra: "pts + reb + ast", pr: "pts + reb", pa: "pts + ast", ra: "reb + ast" };
  var PROPS_COMBO = { pra: ["pts", "reb", "ast"], pr: ["pts", "reb"], pa: ["pts", "ast"], ra: ["reb", "ast"] };   // the combination markets (27 Oct 2026)
  var PROPS_ORDER = ["pts", "reb", "ast", "tpm", "pra", "pr", "pa", "ra"];
  var props = [];
  try { props = JSON.parse(localStorage.getItem(PROPS_KEY) || "[]"); if (!Array.isArray(props)) props = []; } catch (e) { props = []; }
  /* the save trimmed (2 Nov 2026, the user: "the save files are getting larger too"; "do the trim, keep the last 7 nights
     whole"): the backup of 1 Nov ran 44.6 MB with 6,858 props, 10 MB of it why lines, 3 the last games, 2 each the fives and
     the levers, a night adding about 4 MB. A prop on a night older than the last seven on the tab keeps what the record, the
     tickets, the table and the phone sheet read (the call, the price, the chance, the band, the result, his minutes, the centre
     the chance was read around) and drops the panel's detail: the why, the last games, the levers, every book's line, the
     simulation, the fives, what happened. The panel says so. Runs on load and before every save, so a restored backup trims
     on its way in; a night's file loaded again is whole until its night falls off the seven */
  var PROPS_WHOLE_NIGHTS = 7;
  var PROPS_TRIM_FIELDS = ["why", "log", "parts", "sim", "gsim", "fives", "awhat", "atries", "step", "wlad"];   // the books stay (5 Nov 2026): the pairs are rebuilt at one app from them
  /* MINUTES ON THE WAY BACK (13 Nov 2026). The props run reads a man's minutes off the mean of his last five games. When one
     of the five is a short game (a night he left early, or his first one back) and he has climbed since, that mean is too
     low and the sheet calls the under on him: Ivica Zubac, 7, 19, 19, 28 then 31 minutes, read at 21 and then at 22, six
     unders lost on 11 Nov and five BETs on the under again on 13 Nov. Measured on the fourteen nights that keep the logs (29
     Oct to 12 Nov, 1,208 men-nights with five games behind them; lab ramp.py): a man with a short game in his last five
     (under half the median of the five) whose last two games run 3 minutes or more a game above the five played 4.8 minutes
     MORE than the sheet projected (17 men-nights, se 1.2; four or more over it on ten of them, never four under), where every
     man played 1.0 fewer. On his props the over landed 57.9% where the book said 48.7% (107 props), and the sheet's unders
     on him went 14-32 for -21.3 units where it claimed 57.8% (13 men-nights, four up and nine down; the BET band 1-4). So:
     a caution on the card and the panel, a line in the BETs' note, and such an under makes no leg of a ticket. Shown, not
     scored: the chance on the card is slate.py's and is not changed here. The record counts the sheet's unders on such men
     from the nights whose logs the page holds, and a row keeps the mark (`rmp`) when its log is trimmed.
     The cure, the same day (the user: "do it"): slate.py sets the short game aside in the minutes themselves, measured on
     every game of four seasons (57,141 rotation games; CALLSHEET3.md): left out for a man who started all five (he played
     4.4 minutes more than the mean of five said and what the other four say to within 0.2), counted as half a game for
     another man whose last two run 3 or more above the five. A row made that way carries `mshort` {how, min, mean, read}:
     the caution stands down on it (the read is no longer the mean it warned of), the card and the panel say what was set
     aside, and the record keeps a tile for the picks on such rows, by side */
  var PROPS_RAMP = { short: 0.5, rise: 3 };
  function propRamp(r) {   // null, or his last five when one of them is a short game and his last two run above the five
    if (!r || r.mshort) return null;   // the run set the short game aside itself (13 Nov 2026): nothing left to caution
    if (!r.log) return r.rmp ? { kept: true } : null;
    var ms = r.log.filter(function (g) { return g && g[3] && +g[3] > 0; }).map(function (g) { return +g[3]; });
    if (ms.length < 5) return null;
    var five = ms.slice(-5), m5 = (five[0] + five[1] + five[2] + five[3] + five[4]) / 5, s = five.slice().sort(function (a, b) { return a - b; }), l2 = (five[3] + five[4]) / 2;
    if (!(s[0] < PROPS_RAMP.short * s[2]) || !(l2 - m5 >= PROPS_RAMP.rise - 1e-9)) return null;
    return { five: five, m5: m5, l2: l2, short: s[0] };
  }
  function propRampUnder(r) { return !!r && r.side === "UNDER" && r.p !== null && r.p !== undefined && !!propRamp(r); }   // the sheet's under on such a man
  function propRampLine(r) {   // the caution on the card and the panel; "" where there is none to give
    if (!propRampUnder(r)) return "";
    var p = propRamp(r); if (!p || p.kept) return "";
    return "Minutes on the way back: the projection reads his last five games (" + p.five.join(", ") + " minutes, " + p.m5.toFixed(1) + " a game) and one of them is a short game; his last two ran " + p.l2.toFixed(1) + ". " +
           "Such a man played 4.8 minutes more than the sheet projected on fourteen nights and its under on him went 14-32. Shown, not scored: the chance on this card is not changed.";
  }
  /* THE SECOND PASS on the levers, the same day (the user: "Make sure those levers are as perfect as they can be"): a row with
     `lv` 3 or more had its minutes read from his last TEN games, each game back counting three quarters of the one after it
     (the mean of his last five to then), a short game kept in part at three tenths of a game where it was half, a starter's
     short LAST game among them (`mshort.how` "last"), his games in tonight's
     role read the same way with the flat number standing as the game before his first, and, after his own games missed, a
     share of the read for his first game back (`ret` {missed, f, dmin}). So on such a row `mshort.mean` and `mrole.mean` are
     what the same games say untouched, not the mean of five, and the lines below say so; a row with `lv` 2 reads as it did.
     Home and road (the league's own gap), the first games back, his season's minutes (the read takes back a share of
     the gap to his season's mean), the bench confirmed (a man who started none of his five, RotoWire's five confirmed
     without him: 0.96 of the read) and the top of the minutes (every minute over 36 read at half) are levers of their own
     on the panel. The chance was re-measured the same day: the sigma narrower on every market, assists' and threes' median
     nearer the mean, and the median leaning by whether he started all of his last five (the run's why lines say each) */
  function propLv3(r) { return !!r && +r.lv >= 3; }
  /* WHAT THE MEN OUT CARRIED (18 Nov 2026). slate.py's lever on who is out read the absent regulars by their minutes alone; measured on
     36,502 man-games of two seasons, what those men average in the stat says more (a teammate's assists rate +15% per five assists a game
     newly out and -10% per thirty minutes; the same shape on points and rebounds, and the other way when a man is back; assists t 10,
     points t 8 and 11, rebounds t 5, the same sign in each season). The run now scores it as a share of his rate and writes what it read
     on the row (`carry`). Replayed on 21 graded nights through the run's own functions it dropped 54 picks that went 23-31 and added 83
     that went 43-40 (+7.9 units; the nights drawn again, ahead in 78% of draws): a modest lever, so it keeps its own count here, the
     BET and LEAN picks whose projection it moved PROPS_CARRY_SHOW or more */
  var PROPS_CARRY_SHOW = 0.02;
  function propCarryMove(r) {   // the share of his rate the lever moved: what it added per 36 over the rate without it
    if (!r || !r.carry || !isFinite(+r.carry.d36) || !isFinite(+r.rate36)) return null;
    var base = +r.rate36 - +r.carry.d36;
    return base > 0 ? +r.carry.d36 / base : null;
  }
  function propShortLine(r) {   // what the run set aside in his minutes (13 Nov 2026); "" on a row made the old way or with nothing set aside
    var m = r && r.mshort; if (!m || !m.how || !m.min || !m.min.length || r.p === null || r.p === undefined) return "";
    var which = "his " + m.min.join("- and ") + "-minute game" + (m.min.length > 1 ? "s" : "");
    var part = propLv3(r) ? "three tenths of a game" : "half a game";   // what a short game kept in part counts for: half to the first pass, three tenths from the second
    var what = m.how === "out" ? which + (m.min.length > 1 ? " are" : " is") + " left out (he started all five, and a game cut short three or more back says nothing of tonight)"
             : m.how === "half2" ? which + " two games back counts as " + part + " (he started all five and his last was a full game)"
             : m.how === "last" ? which + ", his last, counts as " + part + " (he started all five and only his last was short)"
             : which + (m.min.length > 1 ? " count" : " counts") + " as " + part + " (his last two run above the five)";
    return "Minutes: " + what + ". The read is " + (+m.read).toFixed(1) + " a game where " + (propLv3(r) ? "the same games untouched say " : "the mean of his last five says ") + (+m.mean).toFixed(1) + ". Scored from 13 Nov 2026, measured on four seasons of box scores.";
  }
  function propBackLine(r) {   // his first game back (the second pass, 13 Nov 2026): after his own games missed he plays a share of the read; "" where the run read none
    var b = r && r.ret; if (!b || !(b.missed > 0) || !isFinite(b.f) || !(b.f < 1) || r.p === null || r.p === undefined) return "";
    return "Minutes: his club has played " + b.missed + " game" + (b.missed === 1 ? "" : "s") + " since his last. In his first game back from that many such a man plays " + (+b.f).toFixed(2) + " of what his games say" +
           (isFinite(b.dmin) && b.dmin ? ": " + sgn(+b.dmin, 1) + " minutes" : "") + ". Scored from 13 Nov 2026, measured on four seasons of box scores.";
  }
  function propRoleLine(r) {   // his games in tonight's role (13 Nov 2026): the run reads them when RotoWire's five is confirmed and the role is not that of all his last five; "" otherwise
    var m = r && r.mrole; if (!m || !m.how || r.p === null || r.p === undefined || !isFinite(m.read)) return "";
    var as = m.starter ? "as a starter" : "off the bench", flat = m.starter ? "27.5" : "20.5";
    if (propLv3(r)) {   // the second pass: his last ten in the role, the recent counting most, the flat number as the game before his first
      var what3 = m.how === "flat" ? "no game " + as + " this season, so the " + flat + " a rotation man with none plays, held to his own games"
                : "his last " + m.games + " game" + (m.games === 1 ? "" : "s") + " " + as + (m.games > 1 ? ", the recent counting most" : "") + (m.games < 10 ? ", with the " + flat + " a rotation man with none plays standing as the game before " + (m.games === 1 ? "it" : "them") : "");
      return "Minutes: the five is confirmed and he " + (m.starter ? "starts" : "comes off the bench") + " tonight, a role he has not had in all his last five. The read is " + what3 + ": " + (+m.read).toFixed(1) +
             " a game where his games of any kind say " + (+m.mean).toFixed(1) + ". Scored from 13 Nov 2026: with the real starters such a night misses by 4.8 minutes this way and 5.3 from his games of any kind (four seasons of box scores).";
    }
    var what = m.how === "role" ? "his last " + m.games + " games " + as
             : m.how === "few" ? "his " + m.games + " game" + (m.games === 1 ? "" : "s") + " " + as + " this season, with one game's weight on the " + flat + " a rotation man with none plays"
             : "no game " + as + " this season, so the " + flat + " a rotation man with none plays, held to his own five";
    return "Minutes: the five is confirmed and he " + (m.starter ? "starts" : "comes off the bench") + " tonight, a role he has not had in all his last five. The read is " + what + ": " + (+m.read).toFixed(1) +
           " a game where the mean of his last five says " + (+m.mean).toFixed(1) + ". Scored from 13 Nov 2026: with the real starters such a night misses by 5.0 minutes this way and 6.3 from his last five (three seasons of box scores).";
  }
  /* THE EXPECTED FIVE AS A ROLE (21 Nov 2026, the user, after the BET band lost twice on a centre read at 24 minutes who played 32: "Yes start
     with the first one bro"; "find anything and everything"). A man RotoWire's EXPECTED five has starting who has not started all of his
     last five was read from his games of any kind, and he played more: 2.4 minutes over that read on four seasons where he had started two
     or fewer of five (4.4 on the 24 graded nights), 0.9 (1.2) where three or four with his last game a start. slate.py now reads his
     minutes half way to the path it takes when the five is confirmed and writes what it read on the row (`mix`: the two reads, the share
     between them, the minutes it moved). It is a lever of its own on the panel, and the record keeps its picks and its minutes on a tile */
  function propMixLine(r) {
    var m = r && r.mix; if (!m || !isFinite(+m.dmin) || !+m.dmin || !isFinite(+m.any) || !isFinite(+m.role) || r.p === null || r.p === undefined) return "";
    var as = m.how === "flat" ? "no game as a starter this season, so the 27.5 a rotation man with none plays" : "his last " + m.games + " game" + (m.games === 1 ? "" : "s") + " as a starter";
    var share = Math.abs(+m.w - 0.5) < 1e-9 ? "half way" : (100 * +m.w).toFixed(0) + "% of the way";
    return "Minutes: RotoWire's expected five has him starting, a role he has not had in all his last five. His games of any kind say " + (+m.any).toFixed(1) + " and as a starter (" + as + ") the run reads " + (+m.role).toFixed(1) +
           "; the five is expected, not confirmed, so the read sits " + share + " between: " + sgn(+m.dmin, 1) + " minutes. Scored from 21 Nov 2026: such a man played more than his games of any kind said on four seasons of box scores and on the 24 graded nights (the reasons below carry the numbers).";
  }
  function propsTrim() {
    var seen = {}; props.forEach(function (r) { if (r.gdate) seen[r.gdate] = true; });
    var whole = {}; Object.keys(seen).sort().slice(-PROPS_WHOLE_NIGHTS).forEach(function (d) { whole[d] = true; });
    var n = 0, stamp = todayISO();
    props.forEach(function (r) {
      if (r.trim || !r.gdate || whole[r.gdate]) return;
      r.centre = propsCentre(r);   // the centre the chance was read around, off the why line about to go
      if (propRamp(r)) r.rmp = 1;   // minutes on the way back, read off the log about to go (13 Nov 2026)
      PROPS_TRIM_FIELDS.forEach(function (k) { delete r[k]; });
      r.trim = stamp; n++;
    });
    return n;
  }
  if (propsTrim()) saveProps();
  var propsView = false;
  var propsOrder = [], propDetailId = null;   // the Every-prop table's order, and the prop the panel shows (22 Oct 2026)
  var pairsOrder = [], propDetailKind = "prop";   // the night's tickets in order, and whether the panel shows a prop or a pair (26 Oct 2026)
  /* the table's view (22 Oct 2026, the user: "is there a way for me to rearrange the rows? all the rebound props, or
     the points for a player, by chance percentage and band"): a sort column with its direction, and filters by market,
     band, side and a name. Kept in this browser only; Reset view puts the table back to by game, then by edge */
  var PROPS_VIEW_KEY = "callsheet3.props.view.v1";
  var PROPS_VIEW_DEFAULT = { sort: "default", dir: -1, mk: "", band: "", side: "", q: "", agree: "", usage: "", role: "", sim: "", taken: "", tell: "" };   // taken: the props you marked (3 Nov 2026); tell: a minutes spike, a favourite's man, a green or a red tell (9 Nov 2026)
  /* the floors (26 Oct 2026, the user: "PRA alt lines at 95% or more, Sengun 10+ points, 5+ rebounds, 3+ assists"): the number
     the model says he clears 95, 90 and 80% of nights, read off the median and the sigma the chance already uses. Measured on
     2025-26 (tools_nba_usage_floors.py): the 95% floors cleared 97.5% of nights, the 90% 93%, the 80% 82%; posted as a whole
     number ("x+") the 95% line cleared 98%; one man's three 95% floors (points, rebounds, assists) all cleared 96.5% of nights,
     against 85.7% if they were independent, because his minutes carry all three. A file from before the slate wrote the median
     reads it off the projection with the same shift the slate uses */
  var PROPS_MEDIAN_SHIFT = { pts: 0.08, reb: 0.11, ast: 0.14, tpm: 0.23, pra: 0.05, pr: 0.06, pa: 0.05, ra: 0.08 };
  var PROPS_FLOOR_Z = { 95: 1.6449, 90: 1.2816, 80: 0.8416 };
  function propMedian(r) { return r.med !== undefined && r.med !== null ? +r.med : +r.proj - (PROPS_MEDIAN_SHIFT[r.mk] || 0) * +r.sd; }
  function propFloor(r, q) { var f = Math.floor(propMedian(r) - PROPS_FLOOR_Z[q] * +r.sd); return f >= 1 ? f : null; }
  function propUsageBucket(r) { return r.usg === null || r.usg === undefined ? "" : r.usg < 18 ? "lo" : r.usg < 24 ? "mid" : "hi"; }
  /* the simulation's stats on the Props page (26 Oct 2026, the user: "add the simulation stats to the Prop page as well"): the
     game's block from the props run (each club's points with the middle half against the ratings' points a game, the total,
     the margin, the blowout and overtime chances, the pace, the regulars out) rides on each of the game's rows, compact, and is
     shown as a strip above the picks, one card a game; the sim's own read of each prop is a column of the table, a filter, a
     line on the best cards and on the phone sheet. Shown, not scored: the scored part is the matchup lever at half weight */
  function propsGameSim(gs) {
    if (!gs || !gs.away || !gs.home) return null;
    var side = function (s) { return [s.median, s.p25, s.p75, s.ppg === undefined ? null : s.ppg]; };
    return { runs: gs.runs, a: side(gs.away), h: side(gs.home), t: gs.total, m: gs.margin, hw: gs.home_win, ot: gs.ot, bo: gs.blowout, poss: gs.poss,
             out: [+((gs.out || {}).away || 0), +((gs.out || {}).home || 0)] };
  }
  function propSimRead(r) { return r.sim && r.sim.read !== null && r.sim.read !== undefined && isFinite(+r.sim.read) ? +r.sim.read : null; }
  function propSimAgrees(r) { var v = propSimRead(r); if (v === null || !propHas(r) || v === +r.line) return null; return r.side === "UNDER" ? v < +r.line : v > +r.line; }
  function propSimGap(r) { var v = propSimRead(r); if (v === null || !propHas(r)) return null; return Math.round(((r.side === "UNDER" ? +r.line - v : v - +r.line)) * 10) / 10; }
  function propsPct(v) { v = +v * 100; return v.toFixed(v >= 10 ? 0 : 1) + "%"; }
  function propSimLine(r) {
    var v = propSimRead(r), ag = propSimAgrees(r), s = r.sim;
    if (v === null) return "";
    return 'Sim reads ' + v + ' v the ' + r.line + ' line, ' + (ag === true ? 'on the ' + esc(r.side) + '\'s side' : ag === false ? 'against the ' + esc(r.side) : 'on the line') + ' · ' + esc(r.team || 'his club') + ' ' + s.team_pts + ' (' + s.team_lo + '–' + s.team_hi + ') · blowout ' + propsPct(s.blowout);
  }
  /* the books' consensus in the simulation's place (5 Nov 2026, the user: "turn the simulation off for the props... what do you
     recommend we replace the simulation spot with"): the props run keeps on each prop the median line across the books posting
     one, Pinnacle's own and the carded line's gap to the median (cons), and the market on the game (mkt: his club's points
     implied by the total and spread against its points a game, the spread's expected margin and blowout chance). Measured on
     the 4,800 graded props of 27 Oct to 2 Nov with the simulation backed out: the carded line sat half a point or more off the
     consensus on 872, and there the truth sat about half way toward the consensus (the over +6.7 points above its market's
     rate when the others sat above the carded line, the under +3.8 when below; r +0.06, t 4.0). The slate scores it at half
     that on the book's chance; the page reads it on the best cards, the panel, the table's column and its filter, and the
     record keeps the consensus's own line. The simulation's own read, when an older file carries one, still shows */
  function propCons(r) { return r.cons && r.cons.line !== null && r.cons.line !== undefined && isFinite(+r.cons.line) ? r.cons : null; }
  function propShopGap(r) { var c = propCons(r); if (!c || !propHas(r)) return null; var g = +c.line - +r.line; return Math.round((r.side === "UNDER" ? -g : g) * 10) / 10; }   // the consensus's gap toward the pick's side, in the stat's units
  function propShopAgrees(r) { var g = propShopGap(r); return g === null || g === 0 ? null : g > 0; }
  function propShopLine(r) {
    var c = propCons(r); if (!c) return "";
    var g = +c.line - +r.line, ag = propShopAgrees(r), gap = Math.abs(g).toFixed(1).replace(/\.0$/, "");
    var s = 'The books: ' + c.n + ' post <b>' + esc(String(c.line)) + '</b>' + (c.pin !== null && c.pin !== undefined ? ' (Pinnacle ' + esc(String(c.pin)) + ')' : '') + ' · ' + esc(r.book || 'the carded book') + ' ' + esc(String(r.line)) +
            (Math.abs(g) < 0.05 ? ' sits with them' : ' sits ' + gap + ' ' + (g < 0 ? 'above' : 'below') + ' them, ' + (ag ? 'the ' + esc(r.side) + '\'s way' : 'against the ' + esc(r.side)));
    if (c.shift) s += ' · the book\'s chance read ' + sgn(100 * c.shift, 1) + ' on the over, measured';
    return s;
  }
  /* recent form (5 Nov 2026, the user: "what would have helped the model see those picks as likely to go over?"): his last
     three games with the stat against the line, from the slate's form block or the log a file from before carries. On the
     5,647 graded props with a log the over landed 6.7 points under the book's chance where his last three had averaged half a
     sigma or more under the line, and on the book's number where they had averaged over it; on 4 Nov it pointed over on 14 of
     the 35 losing unders against 4 of the 29 that won. Read as a lever, as a push on the projection or as a correction on the
     book's chance, it did not help the BET band walk-forward on seven nights of logs, so it is SHOWN, NOT SCORED, on the card,
     the panel and the record tile's own line */
  var PROPS_FORM_N = 3;
  function propForm(r) {
    if (r && r.form && r.form.vals && r.form.vals.length) return { vals: r.form.vals.map(Number), over: +r.form.over, on: +(r.form.on || 0), avg: +r.form.avg, n: r.form.vals.length };
    if (!r || r.line === null || r.line === undefined || isNaN(+r.line)) return null;
    var vals = (r.log || []).filter(function (g) { return g[3] && +g[3] > 0 && g[4] !== null && g[4] !== undefined && g[4] !== "" && !isNaN(+g[4]); }).map(function (g) { return +g[4]; }).slice(-PROPS_FORM_N);
    if (vals.length < PROPS_FORM_N) return null;
    var line = +r.line;
    return { vals: vals, over: vals.filter(function (v) { return v > line; }).length, on: vals.filter(function (v) { return v === line; }).length, avg: Math.round(vals.reduce(function (a, b) { return a + b; }, 0) / vals.length * 10) / 10, n: vals.length };
  }
  function propFormAgrees(r) {
    var f = propForm(r); if (!f || !propHas(r)) return null;
    var under = f.n - f.over - f.on, mine = r.side === "OVER" ? f.over : under, theirs = r.side === "OVER" ? under : f.over;
    return mine >= 2 ? true : theirs >= 2 ? false : null;
  }
  function propFormLine(r) {
    var f = propForm(r); if (!f) return "";
    var ag = propFormAgrees(r);
    return 'His last ' + f.n + ': <b>' + f.vals.map(function (v) { return esc(String(v)); }).join(" · ") + '</b> against ' + esc(String(r.line)) + ' · ' + f.over + ' of ' + f.n + ' over' + (f.on ? ', ' + f.on + ' on it' : '') +
           (ag === true ? ', with the ' + esc(r.side) : ag === false ? ', against the ' + esc(r.side) : propHas(r) ? ', split' : '');
  }
  /* the tells (7 Nov 2026, the user: "a color indicator on the lever that would stand out so i can see if that is a bet worth
     taking", "the props that fit in the green categories"): the two record lines a pick can sit in that held walk-forward, a
     minutes spike and a favourite's man, each read live off the record on the pick's side and coloured by it: green where the
     slice has done at least what it claimed on PROPS_TELL_MIN graded picks or more, red where less, grey under that. Measured
     walk-forward on the 17 nights to 6 Nov, each night reading the nights before it: a BET or LEAN pick with a green tell and no
     red did 52.3% against the band's 51.6% on 1,414 picks, and in the BET band 46% against 49%, because the form tells (his last
     three with or against the pick) flip from week to week; the favourite's over stayed at 42% after reading red (232 picks) and
     the spike stayed green after reading green (59% on the under over 180, 70% on the over over 33). So these two are the tells;
     his last three stays a line of its own with no colour for its record. Shown, not scored: the chance does not move */
  var PROPS_TELL_MIN = 50;
  function propFav(r) { return r && r.spread !== null && r.spread !== undefined && isFinite(+r.spread) ? (r.athome ? -(+r.spread) : +r.spread) : null; }   // his club's margin on the spread, positive when favoured
  function propSpike(r) { var p = ((r && r.parts) || []).filter(function (p) { return p.k === "minutes"; })[0]; return p && isFinite(+p.eff) ? +p.eff : null; }   // the minutes lever: his last five against his season, in the stat's units
  /* THE HOME AND ROAD CHIP (21 Nov 2026, the user, told where the book's price had been off: "Go bro, start with the chip"). With no model
     in it, on every graded prop of 31 nights (18,742), the over landed 2.2 points under the fair chance of its two prices; at home 3.7
     under and on the road 0.8; on a home favourite's man (his club favoured by 3.5 or more) 4.8 under (the error 0.8 by night), where
     every under paid 2.5% a bet, and on a road dog's man 0.6 over, where every under lost 7.8%. The season has shown no home edge (a man
     has done no more a minute at home; the home side has won half the games) and the lines still carry one. So each prop says where its
     man stands: home or road, his club favoured by PROPS_VENUE_LINE or more, a dog by as much, or inside it; and, read live off the
     page's own graded props, what the sheet's side has done there with no model: its rate against the price's fair chance, the gap and
     its error by night, and a unit on every such bet. GREEN where the price has leaned against the other side by two errors or more
     and this side has paid; RED where it has leaned against this side by two errors or more; no colour between. Nothing is drawn
     until the class holds PROPS_VENUE_MIN graded props on PROPS_VENUE_NIGHTS nights. Shown, not scored: the chance does not move and
     the chip keeps no leg out of a ticket. A shade on the book's chance for home favourites' men read well walk-forward on nineteen
     nights and is on record to read again at fifty */
  var PROPS_VENUE_MIN = 300, PROPS_VENUE_NIGHTS = 5, PROPS_VENUE_LINE = 3.5;
  var PROPS_VENUE_WHO = { HF: "a home favourite's man", HD: "a home dog's man", HI: "a home man in a game inside " + PROPS_VENUE_LINE, RF: "a road favourite's man", RD: "a road dog's man", RI: "a road man in a game inside " + PROPS_VENUE_LINE };
  function propVenueClass(r) {
    var fv = propFav(r); if (fv === null) return null;
    return (r.athome ? "H" : "R") + (fv >= PROPS_VENUE_LINE ? "F" : fv <= -PROPS_VENUE_LINE ? "D" : "I");
  }
  function propVenueLabel(r) {
    var fv = propFav(r), c = propVenueClass(r); if (!c) return "";
    return (r.athome ? "At home" : "On the road") + ", " + (c.charAt(1) === "F" ? "favoured by " + fv : c.charAt(1) === "D" ? "a dog by " + (-fv) : "a game inside " + PROPS_VENUE_LINE);
  }
  function propVenueRead(r, pools) {   // the class's pool as the pick's side reads it, or null under the minimum: {n, d, landed, fair, gap, se, ret, other, state}
    var c = propVenueClass(r), v = c ? ((pools || propsTellPools()).venue || {})[c] : null;
    if (!v || v.n < PROPS_VENUE_MIN || v.d < PROPS_VENUE_NIGHTS || v.se === null || (r.side !== "OVER" && r.side !== "UNDER")) return null;
    var over = r.side === "OVER", gap = over ? v.g : -v.g, ret = over ? v.ro : v.ru;
    return { c: c, n: v.n, d: v.d, landed: over ? v.y / v.n : 1 - v.y / v.n, fair: over ? v.f / v.n : 1 - v.f / v.n, gap: gap, se: v.se, ret: ret, other: over ? v.ru : v.ro,
             state: (gap >= 2 * v.se && ret > 0) ? "green" : (gap <= -2 * v.se ? "red" : "plain") };
  }
  var tellPools = null;   // cleared whenever the props change; the record and the chips read the same pools
  function propsTellPools() {
    if (tellPools) return tellPools;
    var mk = function () { return { n: 0, w: 0, l: 0, says: 0 }; };
    /* the spike's own pools (10 Nov 2026, the user: "which would be more impactful, the minutes spike for the over or the spread
       chip towards the under?"): the BET and LEAN picks on a spike man, off a favourite and on one. Measured on the ten nights
       that keep the levers, replayed under the current blend: read off every graded prop the spike's over is red on either
       side of the split and neither colour, read from the nights before, called the night (the picks under a red chip went
       116-85); read off the BET and LEAN picks the over on a spike man NOT on a favourite went 71-41, six winning nights of
       eight, and 47-23 after its own record read green, where on a favourite's man it went 24-38 and swung by the night
       (0-11, 9-0, 7-12). So the chip reads the bet bands, coloured off a favourite, and carries no colour on one */
    var pools = { fav: { UNDER: mk(), OVER: mk() }, spike: { UNDER: mk(), OVER: mk() }, spikeRest: { UNDER: mk(), OVER: mk() }, spikeFav: { UNDER: mk(), OVER: mk() }, plus: mk(), plusSide: { UNDER: mk(), OVER: mk() } };
    props.forEach(function (r) {
      if (!r.side || !r.result || r.result === "graded" || r.result === "void" || r.result === "push") return;
      var sinks = [], fv = propFav(r), sp = propSpike(r);
      if (fv !== null && fv >= 5 && pools.fav[r.side]) sinks.push(pools.fav[r.side]);
      if (sp !== null && sp >= 0.3 && pools.spike[r.side]) sinks.push(pools.spike[r.side]);
      if (sp !== null && sp >= 0.3 && (r.band === "BET" || r.band === "LEAN")) { var sb = (fv !== null && fv >= 5 ? pools.spikeFav : pools.spikeRest)[r.side]; if (sb) sinks.push(sb); }
      if ((r.band === "BET" || r.band === "LEAN") && isFinite(+r.price) && +r.price >= PROPS_PLUS && (r.gdate || "") >= PROPS_BLEND_FROM) { sinks.push(pools.plus); if (pools.plusSide[r.side]) sinks.push(pools.plusSide[r.side]); }   // the pick at even money or better, as carded under the blend as it stands (12 Nov 2026)
      sinks.forEach(function (s) { s.n++; s.says += +r.chance; if (r.result === "win") s.w++; else s.l++; });
    });
    /* the home and road pools (21 Nov 2026): every graded prop with both prices and a spread, the sheet's side or none, no model in it:
       the over's rate against the fair chance of the two prices, a unit on every under and on every over, the gap's error by night */
    var venue = {};
    props.forEach(function (r) {
      var c = propVenueClass(r);
      if (!c || !r.result || r.result === "void" || r.result === "push") return;
      if (r.actual === null || r.actual === undefined || r.actual === "" || !isFinite(+r.actual) || !isFinite(+r.line) || +r.actual === +r.line) return;
      if (r.op === null || r.op === undefined || r.up === null || r.up === undefined || !isFinite(+r.op) || !isFinite(+r.up) || !+r.op || !+r.up) return;
      var po = implied(+r.op), pu = implied(+r.up), fair = po / (po + pu), y = +r.actual > +r.line ? 1 : 0, d = r.gdate || "?";
      var v = venue[c] || (venue[c] = { n: 0, y: 0, f: 0, uu: 0, uo: 0, nights: {} });
      v.n++; v.y += y; v.f += fair; v.uu += y ? -1 : decimalOf(+r.up) - 1; v.uo += y ? decimalOf(+r.op) - 1 : -1;
      var nd = v.nights[d] || (v.nights[d] = [0, 0]); nd[0] += y - fair; nd[1]++;
    });
    Object.keys(venue).forEach(function (c) {
      var v = venue[c], ds = Object.keys(v.nights), g = (v.y - v.f) / v.n, ss = 0;
      ds.forEach(function (d) { var e = v.nights[d][0] - g * v.nights[d][1]; ss += e * e; });
      v.d = ds.length; v.g = g; v.se = ds.length > 1 ? Math.sqrt(ss * ds.length / (ds.length - 1)) / v.n : null; v.ru = v.uu / v.n; v.ro = v.uo / v.n;
    });
    pools.venue = venue;
    tellPools = pools; return pools;
  }
  function propTells(r) {
    if (!propHas(r)) return [];
    var pools = propsTellPools(), out = [];
    var state = function (s) { return s.n < PROPS_TELL_MIN ? "few" : (s.w / s.n >= s.says / s.n ? "green" : "red"); };
    var words = function (s, who, kind) { return "the " + r.side.toLowerCase() + " on " + who + (s.n ? " does " + (100 * s.w / s.n).toFixed(1) + "%, claimed " + (100 * s.says / s.n).toFixed(1) + "%, on " + s.n + (kind || "") + " pick" + (s.n === 1 ? "" : "s") + (s.n < PROPS_TELL_MIN ? ", too few to read" : "") : " has no graded" + (kind || "") + " pick yet"); };
    var sp = propSpike(r), fv = propFav(r);
    if (sp !== null && sp >= 0.3) {
      if (fv !== null && fv >= 5) {   // on a favourite's man the spike has no steady read: no colour, the favourite's chip is the read
        var sf = pools.spikeFav[r.side];
        out.push({ k: "spike", state: "plain", label: "Minutes spike " + sgn(sp, 1), words: "on a favourite's man the spike carries no colour: the " + r.side.toLowerCase() + " there is " + sf.w + "-" + sf.l + " on the BET and LEAN picks and swings by the night, so the favourite's chip is the read" });
      } else out.push({ k: "spike", state: state(pools.spikeRest[r.side]), label: "Minutes spike " + sgn(sp, 1), words: words(pools.spikeRest[r.side], "a spike man not on a favourite", " BET and LEAN") });
    }
    if (fv !== null && fv >= 5) out.push({ k: "fav", state: state(pools.fav[r.side]), label: "His club favoured by " + fv, words: words(pools.fav[r.side], "a favourite's man") });
    var vr = propVenueRead(r, pools);   // home and road (21 Nov 2026): no model in it, the side's rate against the price's fair chance where his club stands
    if (vr) out.push({ k: "venue", state: vr.state, label: propVenueLabel(r), words: "with no model the " + r.side.toLowerCase() + " on " + PROPS_VENUE_WHO[vr.c] + " has landed " + (100 * vr.landed).toFixed(1) + "% against a fair price of " + (100 * vr.fair).toFixed(1) +
      "% (" + sgn(100 * vr.gap, 1) + ", the error " + (100 * vr.se).toFixed(1) + ", " + vr.n + " props on " + vr.d + " nights): " + sgn(100 * vr.ret, 1) + "% a bet, the " + (r.side === "OVER" ? "under " : "over ") + sgn(100 * vr.other, 1) + "%" });
    if (propIsPlus(r)) {   // the pick at even money or better (12 Nov 2026): one pool for both sides, read from the day the blend changed
      var pl = pools.plus, pu = pools.plusSide.UNDER, po = pools.plusSide.OVER;
      out.push({ k: "plus", state: state(pl), label: "Pays even money or better", words: "the sheet's side at +100 or longer" + (pl.n ? " does " + (100 * pl.w / pl.n).toFixed(1) + "%, claimed " + (100 * pl.says / pl.n).toFixed(1) + "%, on " + pl.n + " BET and LEAN pick" + (pl.n === 1 ? "" : "s") + " since " + propsBlendDay() + " (unders " + pu.w + "-" + pu.l + ", overs " + po.w + "-" + po.l + ")" + (pl.n < PROPS_TELL_MIN ? ", too few to read" : "") : " has no graded pick since " + propsBlendDay() + " yet") + "; replayed on fourteen nights it went 83-58" });
    }
    return out;
  }
  function propTellsLine(r) {
    return propTells(r).map(function (t) { return '<span class="tell ' + t.state + '" title="' + esc(t.words) + '">' + esc(t.label) + ' · ' + esc(t.words) + '</span>'; }).join(" ");
  }
  function propTellsFilter(r, mode) {   // the best list's filter: a green tell and no red, or a red tell
    if (!mode) return true;
    var st = propTells(r).map(function (t) { return t.state; });
    return mode === "green" ? (st.indexOf("green") >= 0 && st.indexOf("red") < 0) : mode === "red" ? st.indexOf("red") >= 0 : true;
  }
  /* the best app for a single pick (6 Nov 2026, the user: "shop the line on single picks, the way the pairs already do"): the
     pick's side read at each of the four apps' line and price off the books kept on the prop, the chance re-read at the app's
     line by the slate's own blend, the app with the most edge named when it beats the carded book. On 185 BET picks of ten
     nights the best app had a better line or price on 64, worth 0.3 points of edge a pick. The call and the grade stay at the
     carded book: this is where to place it, not a rescore */
  function propBestApp(r) {
    if (!propHas(r) || !r.books) return null;
    var best = null, carded = +r.edge;
    PROPS_APPS.forEach(function (app) {
      var b = r.books[app]; if (!b || b.length < 3 || app === r.book) return;
      var line = +b[0], op = +b[1], up = +b[2]; if (!isFinite(line) || !isFinite(op) || !isFinite(up)) return;
      var price = r.side === "OVER" ? op : up, ch = propChanceAt(r, line, op, up); if (ch === null) return;
      var edge = ch - implied(price);
      if (edge > carded + 0.001 && (!best || edge > best.edge)) best = { app: app, line: line, price: price, chance: ch, edge: edge };
    });
    return best;
  }
  function propBestAppLine(r) {
    var b = propBestApp(r); if (!b) return "";
    return 'Best app: <b>' + esc(PROPS_APP_NAME[b.app] || b.app) + ' ' + esc(String(b.line)) + ' at ' + sgn(b.price, 0) + '</b> · ' + (100 * b.chance).toFixed(1) + '% there, edge ' + sgn(100 * b.edge, 1) + ' against ' + sgn(100 * +r.edge, 1) + ' at ' + esc(r.book || 'the carded book');
  }
  /* why a BET (6 Nov 2026, the user: "for the BET band cards, make that more visible and why"): one line in words from the row's
     own numbers, the chance against what the price needs, the model's and the book's say in the blend, the consensus, the top lever */
  var PROPS_EDGE_TIER = function (edge) { var e = 100 * edge; return e >= 8 ? "8 points of edge and up" : e >= 5 ? "5 to 8 points of edge" : "3 to 5 points of edge"; };
  /* THE OVER PRICED -110 TO -101, LEFT OFF THE LISTS (15 Nov 2026, the user, of the picks at that price: "Measure and let me know
     right away please"). Four readings of the same price, which asks 51.6% (lab px_bucket.py, px_over.py):
       with no model, both sides of every graded prop of the 25 nights to 14 Nov
                                           the over 1,271-1,679 (43.1%, -16.5% a bet, 3 nights of 25 up) · the under 1,591-1,498 (51.5%)
       the sheet's picks as carded on those nights
                                           the over 149-221 (40.3%: the BET band 31-45, the LEANs 118-176; 105-171 to 4 Nov, 44-49
                                           from the 5th) · the under 345-324 (51.6%)
       the levers as they stood under the blend as it is, fourteen nights replayed
                                           the over 87-127 · the under 111-92
       the levers as they stand, eighteen nights
                                           the over 11-12 · the under 83-104
     It is the sheet's worst price on the over by a distance: as carded its overs either side went 124-122 at -115 to -111
     and 56-68 at +100 to +119, and 91-52 at -159 to -130. With no model the over loses at every price on the board (9 to 17%
     a bet at the carded book, 9 to 14% at each app's own line), so the sheet has to choose well to bet one, and at this
     price it has not. So from 15 Nov 2026 a pick that is an over priced -110 to -101 at the carded book is left off the
     best list, the BETs' count, the tickets and the phone sheet, and a leg that is an over at such a price at an app makes
     no ticket there (replayed on the eighteen nights, lab tix_coin.py, no ticket of either rule changes: 27 of 69 and 13
     of 46 stand). The prop keeps the band the slate gave it and stays in the table and the same-game pairs; its panel says
     why; a tile counts what the ones left off did, so the rule measures itself. The under at that price stays on the lists:
     level with no model and as carded, 83-104 under the levers as they stand, so it has a tile of its own from the same
     day. A watch: nothing moves on it */
  var PROPS_COIN = { lo: -110, hi: -101, from: "2026-11-15" };
  var PROPS_COIN_WORDS = "with no model the over at such a price landed 43.1% on 25 nights where the price asks 51.6%, and the sheet's own went 149-221 as carded";
  function propCoinPrice(price) { return price !== null && price !== undefined && price !== "" && isFinite(+price) && +price >= PROPS_COIN.lo && +price <= PROPS_COIN.hi; }
  function propCoinOver(r, price) { return !!r && r.side === "OVER" && (r.gdate || "") >= PROPS_COIN.from && propCoinPrice(price); }   // an over at such a price, on a date the rule covers
  function propHeld(r) { return !!r && propHas(r) && +r.edge > 0 && propCoinOver(r, r.price); }   // a pick the lists leave off: the over carded at such a price
  function propCoinWhy(r, l) { return r.name + "'s is an over priced " + sgn(l.price, 0) + " there, and an over at " + PROPS_COIN.lo + " to " + PROPS_COIN.hi + " is left out"; }
  function propHeldLine(r) {
    if (!propHeld(r)) return "";
    return "Left off the lists: an over priced " + PROPS_COIN.lo + " to " + PROPS_COIN.hi + " (this one " + sgn(r.price, 0) + " at " + (PROPS_APP_NAME[r.book] || r.book || "the carded book") + "). " + PROPS_COIN_WORDS.charAt(0).toUpperCase() + PROPS_COIN_WORDS.slice(1) +
           " (the BET band 31-45), so from 15 Nov 2026 such a pick makes no card and no ticket leg. The band is the slate's own, and a tile in Is it working counts what the ones left off do.";
  }
  function propsHeldNote(rows) {   // the date's picks left off the lists, said above the cards
    var held = rows.filter(propHeld).sort(function (a, b) { return (b.edge - a.edge) || (String(a.id) < String(b.id) ? -1 : 1); }); if (!held.length) return "";
    var names = held.map(function (r) { return r.name + " OVER " + r.line + " " + (PROPS_LABEL[r.mk] || r.mk) + " at " + sgn(r.price, 0); });
    return (held.length === 1 ? "One over priced " : held.length + " overs priced ") + PROPS_COIN.lo + " to " + PROPS_COIN.hi + (held.length === 1 ? " is" : " are") + " left off the lists on this date (" +
           names.slice(0, 6).join("; ") + (names.length > 6 ? "; and " + (names.length - 6) + " more" : "") + "): " + PROPS_COIN_WORDS + ". " + (held.length === 1 ? "It stays" : "They stay") + " in the table below, and the panel says why.";
  }
  /* one bet a man (10 Nov 2026, the user took the suggestion the morning after Curry's four BETs lost as one in a 51-point win):
     a man's BETs on a date land or miss together, so the card with the most edge says it is the one and his others say they are
     the same bet; the list opens with how many men and games the date's BETs really sit on; and the record reads the band one
     bet a man a night beside the count by cards */
  function propsBetsOfMan(r) {
    return propsSource().filter(function (x) { return (x.gdate || "") === (r.gdate || "") && String(x.pid) === String(r.pid) && propHas(x) && x.band === "BET" && x.edge > 0 && !propHeld(x); })
                        .sort(function (a, b) { return (b.edge - a.edge) || (String(a.id) < String(b.id) ? -1 : 1); });
  }
  function propOneBetLine(r) {
    if (!propHas(r) || r.band !== "BET") return "";
    var mine = propsBetsOfMan(r); if (mine.length < 2) return "";
    var top = mine[0];
    return String(top.id) === String(r.id)
      ? "One bet, not " + mine.length + ": he holds " + mine.length + " BETs on this date (" + esc(mine.map(function (x) { return PROPS_LABEL[x.mk] || x.mk; }).join(", ")) + ") and they land or miss together. This is the one with the most edge."
      : "The same bet as his " + esc(top.side) + " " + esc(String(top.line)) + " " + esc(PROPS_LABEL[top.mk] || top.mk) + ": one outcome, so take one of his " + mine.length + " BETs, " + (mine.length === 2 ? "not both" : "not all " + mine.length) + ".";
  }
  function propsBetsNote(rows) {
    var bets = rows.filter(function (r) { return propHas(r) && r.band === "BET" && r.edge > 0 && !propHeld(r); });   // a BET the lists leave off is not counted among them (15 Nov 2026)
    /* the BETs that are unders on a man whose minutes are on the way back (13 Nov 2026): said here, above the cards */
    var ramp = bets.filter(function (r) { return propRampUnder(r); }), rmen = []; ramp.forEach(function (r) { if (rmen.indexOf(r.name) < 0) rmen.push(r.name); });
    var rnote = !ramp.length ? "" : (ramp.length === bets.length ? (bets.length === 1 ? "The BET on this date is an under" : bets.length === 2 ? "Both BETs on this date are unders" : "All " + bets.length + " BETs on this date are unders") : ramp.length + " of the " + bets.length + " BETs " + (ramp.length === 1 ? "is an under" : "are unders")) +
      " on a man whose minutes are on the way back (" + rmen.join(", ") + "): the projection reads a short game in his last five, and the sheet's under on such a man went 14-32.";
    if (bets.length < 2) return rnote;
    var men = {}, games = {}; bets.forEach(function (r) { men[r.pid] = 1; games[r.game] = 1; });
    var n = bets.length, m = Object.keys(men).length, g = Object.keys(games).length;
    if (n === m && !(g === 1 && m > 1)) return rnote;
    return "The " + n + " BETs on this date sit on " + m + " " + (m === 1 ? "man" : "men") + " in " + g + " game" + (g === 1 ? "" : "s") +
           (n > m ? ": a man's BETs land or miss together, so that is " + m + " bet" + (m === 1 ? "" : "s") + ", not " + n : "") +
           (g === 1 && m > 1 ? (n > m ? "; and " : ": ") + "one game carries them all, so a blowout or a slow night hits every one" : "") + "." + (rnote ? " " + rnote : "");
  }
  function propBetWhy(r) {
    if (!propHas(r) || r.band !== "BET") return "";
    var bits = [(100 * r.chance).toFixed(1) + "% clears the " + (100 * r.need).toFixed(1) + "% that " + sgn(r.price, 0) + " needs by " + (100 * r.edge).toFixed(1) + " points"];
    if (r.pm !== null && r.pm !== undefined && r.pb !== null && r.pb !== undefined) {
      var sideP = function (p) { return 100 * (r.side === "OVER" ? +p : 1 - +p); };
      bits.push("the model says " + sideP(r.pm).toFixed(0) + "% at a fifth of the say, the book " + sideP(r.pb).toFixed(0) + "%");
    }
    var c = propCons(r); if (c && c.shift) bits.push("the books' consensus " + (propShopAgrees(r) === true ? "with it" : propShopAgrees(r) === false ? "against it" : "level") + " (" + sgn(100 * c.shift, 1) + " on the over)");
    var lv = propsLevers(r)[0]; if (lv && Math.abs(+lv.eff) >= 0.05) bits.push("the top lever " + esc(lv.t) + " " + sgn(+lv.eff, 1) + (propsLeverHelps(r, +lv.eff) ? ", its way" : ", against it"));
    return "Why a BET: " + bits.join(" · ") + ".";
  }
  /* closing line value (6 Nov 2026, the user's first suggestion taken: "measure closing line value, not just results"): the
     closing-line run (Close NBA props.bat, a few minutes before tip) is loaded after the morning's props and attaches each prop's
     closing line and prices to its row (close: line, op, up, book, at). A pick's value against the close is the edge it was bought
     at less the edge at the close, the chance re-read at the closing line by the slate's own blend and the need from the closing
     price: positive when the market moved the pick's way, in line or in price. The record keeps how many picks beat the close and
     the points a pick, by band: a sheet that keeps beating the close has an edge the market agrees with, read in weeks */
  function propClose(r) { return r && r.close && r.close.line !== null && r.close.line !== undefined && isFinite(+r.close.line) ? r.close : null; }
  function propClv(r) {
    var c = propClose(r); if (!c || !propHas(r)) return null;
    var price = r.side === "OVER" ? +c.op : +c.up, ch = propChanceAt(r, +c.line, +c.op, +c.up); if (ch === null || !isFinite(price)) return null;
    return { line: +c.line, price: price, chance: ch, edge: ch - implied(price), clv: +r.edge - (ch - implied(price)), moved: (+c.line - +r.line) * (r.side === "OVER" ? 1 : -1) };
  }
  function propClvLine(r) {
    var v = propClv(r); if (!v) return "";
    var how = v.moved > 0 ? "the line moved the pick's way" : v.moved < 0 ? "the line moved against the pick" : (v.price < +r.price ? "the price moved the pick's way" : v.price > +r.price ? "the price moved against the pick" : "the close sat where it was carded");
    return 'The close: <b>' + esc(String(v.line)) + ' at ' + sgn(v.price, 0) + '</b> · ' + how + ' · ' + (v.clv > 0.0005 ? 'beat the close by ' : v.clv < -0.0005 ? 'behind the close by ' : 'level with the close, ') + Math.abs(100 * v.clv).toFixed(1) + ' points of edge';
  }
  function applyPropsClose(d, name) {
    if (!d || d.format !== "callsheet3.props.close" || !Array.isArray(d.games)) throw new Error("not a Super Model closing-line file");
    var have = {}; props.forEach(function (r, i) { have[propKey(r)] = i; });
    var matched = 0, missed = 0, at = String(d.generated || "");
    propsRowsFrom(d).forEach(function (row) {
      var i = have[propKey(row)];
      if (i === undefined) { missed++; return; }
      props[i].close = { line: row.line, op: row.op, up: row.up, book: row.book, at: at }; matched++;
    });
    saveProps();
    if ($("propsDate") && d.date) $("propsDate").value = d.date;
    showProps(true); renderCalib();
    propsSay("The close " + (name ? "<b>" + esc(name) + "</b> " : "") + "attached to <b>" + matched + "</b> prop" + (matched === 1 ? "" : "s") + (missed ? "; " + missed + " in the file had no prop loaded for the morning (load the morning's props first; the close adds none)" : "") + ". Every pick now reads against the close on its card, its panel and the record.");
    return { matched: matched, missed: missed };
  }
  /* A MARKS FILE (12 Nov 2026, the user, of three bets of 11 Nov the page had recorded wrong: "Take care of these bro"). The
     marks of that night were flags, so the record read Caleb Wilson UNDER 6.5 rebounds as the OVER 5.5 a later run carded, and
     two pairs with their legs turned. The sheet the phone had saved at the mark kept each bet as it was made, and a file made
     from it puts them back: {format: "callsheet3.marks", date, props: [{key, name, took: {side, line, price, chance, band,
     book, proj, at}}], pairs: [{ks: [key, key], names, app, kind, f, chance, at: [[line, price, chance, side, carded line],
     [...]], at0}]}. It corrects a mark that is on this page and makes none: a prop not marked Taking, or a pair whose two
     legs do not name each other, is left alone; a key the page does not hold is passed over; an entry it cannot read is
     refused. What it writes is what a mark made today writes (took, pairsAt), so the bet is listed, sent to the phone and
     graded from it like any other, on the line and the side kept, at the price kept. Loading the file twice changes nothing */
  function applyMarks(d, name) {
    if (!d || d.format !== "callsheet3.marks" || (!Array.isArray(d.props) && !Array.isArray(d.pairs))) throw new Error("not a Super Model marks file");
    var byKey = {}; props.forEach(function (r) { byKey[propKey(r)] = r; });
    var num = function (v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); }, sideOk = function (s) { return s === "OVER" || s === "UNDER"; }, pct = function (v) { return num(v) && +v > 0 && +v < 1; };
    var r4 = function (v) { return Math.round(+v * 10000) / 10000; }, done = [], alone = [], gone = [], bad = [], stamp = new Date().toISOString();
    (d.props || []).forEach(function (e) {
      var t = e && e.took, label = String((e && (e.name || e.key)) || "a prop");
      if (!e || !e.key || !t || !sideOk(t.side) || !num(t.line) || !num(t.price) || !+t.price || !pct(t.chance)) { bad.push(label); return; }
      var r = byKey[e.key]; if (!r) { gone.push(label); return; }
      if (!r.take) { alone.push(label); return; }
      r.took = { side: t.side, line: +t.line, price: +t.price, chance: r4(t.chance), band: t.band || r.band || "no edge", book: t.book || r.book || "", proj: num(t.proj) ? +t.proj : r.proj };
      if (t.at) r.took.at = String(t.at);
      if (t.px) r.took.px = true;   // a mark made on a price that beat the sharp book (30 Nov 2026)
      r.took.fixed = stamp;
      done.push(r.name + " " + t.side + " " + (+t.line) + " " + (PROPS_LABEL[r.mk] || r.mk) + " at " + sgn(+t.price, 0));
    });
    (d.pairs || []).forEach(function (e) {
      var label = String((e && e.names && e.names.join(" + ")) || (e && e.ks && e.ks.join(" + ")) || "a pair");
      var ok = e && Array.isArray(e.ks) && e.ks.length === 2 && e.ks[0] !== e.ks[1] && Array.isArray(e.at) && e.at.length === 2 && pct(e.chance) &&
               e.at.every(function (x) { return Array.isArray(x) && num(x[0]) && num(x[1]) && !!+x[1] && pct(x[2]) && sideOk(x[3]); });
      if (!ok) { bad.push(label); return; }
      var a = byKey[e.ks[0]], b = byKey[e.ks[1]]; if (!a || !b) { gone.push(label); return; }
      if ((a.pairs || []).indexOf(e.ks[1]) < 0 || (b.pairs || []).indexOf(e.ks[0]) < 0) { alone.push(label); return; }
      var has = propsPairSpecOf(a, b);   // what the page had kept of it goes: the file's ticket is the one kept
      while (has) { has.row.pairsAt = has.row.pairsAt.filter(function (x) { return x !== has.sp; }); if (!has.row.pairsAt.length) delete has.row.pairsAt; has = propsPairSpecOf(a, b); }
      var kind = e.kind || (String(a.pid) === String(b.pid) ? "same_man" : "cross");
      var sp = { ks: [e.ks[0], e.ks[1]], app: e.app || null, kind: kind, f: num(e.f) ? +e.f : (PROPS_PAIR_FACTOR[kind] || 1), chance: r4(e.chance),
                 at: e.at.map(function (x) { return [+x[0], +x[1], r4(x[2]), x[3], num(x[4]) ? +x[4] : +x[0]]; }) };
      if (e.split) sp.split = true;
      if (num(e.tie)) sp.tie = +e.tie;
      if (e.at0) sp.at0 = String(e.at0);
      sp.fixed = stamp;
      a.pairsAt = (a.pairsAt || []).concat([sp]);
      done.push([a, b].map(function (r, i) { return r.name + " " + sp.at[i][3] + " " + sp.at[i][4] + " " + (PROPS_LABEL[r.mk] || r.mk); }).join(" + ") + " at " + sgn(americanOf(decimalOf(sp.at[0][1]) * decimalOf(sp.at[1][1])), 0));
    });
    if (done.length) saveProps();
    if ($("propsDate") && d.date && propsDates().indexOf(d.date) >= 0) $("propsDate").value = d.date;
    showProps(true); renderCalib(); if (typeof renderBoard === "function") renderBoard();
    var list = function (xs) { return xs.map(function (x) { return esc(x); }).join("; "); };
    propsSay("The marks file " + (name ? "<b>" + esc(name) + "</b> " : "") + "put <b>" + done.length + "</b> bet" + (done.length === 1 ? "" : "s") + " back as " + (done.length === 1 ? "it was" : "they were") + " marked" + (done.length ? ": " + list(done) + ". Each is listed and graded from here on the line and the side kept, at the price kept" : "") + "." +
      (alone.length ? " <b>" + alone.length + "</b> left alone, not marked on this page: " + list(alone) + "." : "") +
      (gone.length ? " <b>" + gone.length + "</b> passed over, not among the props this page holds: " + list(gone) + "." : "") +
      (bad.length ? " <b>" + bad.length + "</b> refused, not a mark this page can read: " + list(bad) + "." : ""));
    return { done: done.length, alone: alone.length, gone: gone.length, bad: bad.length };
  }
  function propsMarketHtml(r, tile) {
    var m = r.mkt || null, c = propCons(r), club = r.team || "his club";
    if (!m && !c) return "";
    var pc = function (v) { return (v * 100).toFixed(v * 100 >= 10 ? 0 : 1) + "%"; }, g = c ? +c.line - +r.line : null;
    var h = '<div class="pd-sim pd-mkt"><h4>The market on this game <span class="dim">· the books\' numbers in the simulation\'s old place; the consensus is the scored part</span></h4><div class="pd-simtiles">';
    if (c) h += tile("The books", esc(String(c.line)), c.n + " post it" + (c.pin !== null && c.pin !== undefined ? " · Pinnacle " + esc(String(c.pin)) : "") + " · " + esc(r.book || "the book") + " " + esc(String(r.line)) + (Math.abs(g) < 0.05 ? ", with them" : ", " + Math.abs(g).toFixed(1).replace(/\.0$/, "") + (g < 0 ? " above" : " below")), g === null || Math.abs(g) < 0.05 ? "" : (propShopAgrees(r) ? "good" : "bad"));
    if (c && c.shift) h += tile("Consensus lever", sgn(100 * c.shift, 1) + " pts", "on the book's over chance: half the measured slope, capped at six", propsLeverHelps(r, +c.shift) ? "good" : "bad");
    if (m && m.tt !== null && m.tt !== undefined) h += tile(esc(club) + " points", esc(String(m.tt)), "implied by the book's total and spread" + (m.ppg ? " · " + esc(String(m.ppg)) + " a game by the ratings" + (m.f ? " (×" + (+m.f).toFixed(3) + ", shown: measured null as a lever)" : "") : ""));
    if (m && m.em !== null && m.em !== undefined) h += tile("Expected margin", esc(String(m.em)), "off the spread · a starter's minutes follow it (the game script, scored)");
    if (m && m.blow !== null && m.blow !== undefined) h += tile("Blowout", pc(+m.blow), "15 or more either way, off the spread");
    h += '</div><p class="pd-base">The simulation came off the props on 5 Nov 2026: replayed on 4,800 graded props with its two levers backed out, the record did not move and its pushes landed on the wrong side; the market\'s own team points measured the same null. ' +
         'What the score takes from the market now is the <b>books\' consensus</b>: where the carded line sits off the median across the books, the truth sat about half way toward the consensus (the over +6.7 points above its market\'s rate when the others sat above the carded line, the under +3.8 when below), scored at half that on the book\'s chance. The expected margin sets the game script on a starter\'s minutes; the club\'s implied points are shown, not scored.</p></div>';
    return h;
  }
  function propsGameSimFromRows(gr, r0) {
    /* a file loaded before the strip existed carries the game's block on no row; the props' own sim blocks give most of it back */
    var aab = r0.aab || r0.away, hab = r0.hab || r0.home, a = null, h = null, any = null;
    gr.forEach(function (x) { if (!x.sim || x.sim.team_pts === undefined || x.sim.team_pts === null) return; any = any || x.sim; if (x.team === aab && !a) a = x.sim; if (x.team === hab && !h) h = x.sim; });
    if (!a || !h || !any) return null;
    var side = function (s) { return [s.team_pts, s.team_lo, s.team_hi, s.team_ppg || null]; };
    return { runs: any.runs, a: side(a), h: side(h), t: Math.round(+a.team_pts + +h.team_pts), m: null, hw: any.home_win, ot: any.ot, bo: any.blowout, poss: any.poss, out: [+(a.out || 0), +(h.out || 0)], approx: true };
  }
  function propsSimStripHtml(rows) {
    var games = {}, order = [];
    rows.forEach(function (r) {
      if (!games[r.game]) { games[r.game] = { r: r, n: 0, yes: 0 }; order.push(r.game); }
      var g = games[r.game]; if (!g.r.gsim && r.gsim) g.r = r;
      if (propHas(r) && propSimAgrees(r) !== null) { g.n++; if (propSimAgrees(r)) g.yes++; }
    });
    if (!order.length) return '';
    return order.sort().map(function (game) {
      var g = games[game], r = g.r, s = r.gsim || propsGameSimFromRows(rows.filter(function (x) { return x.game === game; }), r);
      if (!s) {
        /* the market on the game (5 Nov 2026), in the simulation's place: the two clubs' points implied by the book's total and
           spread against their points a game, the expected margin and the blowout chance, and how many carded lines sit off the books' consensus */
        var gr = rows.filter(function (x) { return x.game === game; }), tts = {}, mk0 = null, off = 0, withSide = 0;
        gr.forEach(function (x) { if (x.mkt && x.mkt.tt !== null && x.mkt.tt !== undefined) { tts[x.team] = x.mkt; mk0 = mk0 || x.mkt; } if (propHas(x)) { withSide++; if (propShopAgrees(x) !== null) off++; } });
        var aab0 = r.aab || r.away || "away", hab0 = r.hab || r.home || "home";
        if (mk0 && tts[aab0] && tts[hab0]) {
          var pcs = function (v) { return (v * 100).toFixed(v * 100 >= 10 ? 0 : 1) + "%"; };
          var side = function (ab) { var m = tts[ab]; return esc(ab) + ' ' + m.tt + (m.ppg ? ' <span class="dim">(' + m.ppg + ' a game)</span>' : ''); };
          return '<div class="pk simg mkt"><div class="n1">' + esc(game) + ' · the market</div>' +
            '<div class="n2">' + side(aab0) + ' · ' + side(hab0) + (r.total !== null && r.total !== undefined ? ' <span class="dim">total ' + esc(String(r.total)) + (r.spread !== null && r.spread !== undefined ? ' · spread ' + esc(String(r.spread)) : '') + '</span>' : '') + '</div>' +
            '<div class="n4">each club\'s points implied by the book\'s total and spread, against its points a game by the ratings · shown, not scored</div>' +
            '<div class="n5">expected margin ' + esc(String(mk0.em)) + ' · blowout of 15 or more ' + pcs(+mk0.blow) + ', off the spread' + (withSide ? ' · the carded line sits off the books\' consensus on <b>' + off + ' of ' + withSide + '</b> props' : '') + '</div></div>';
        }
        return '<div class="pk simg dim"><div class="n1">' + esc(game) + '</div><div class="n4">' + (r.trim ? 'The simulation on this game was trimmed from the save with the night\'s detail; the last seven nights keep theirs.' : 'This file\'s run carried no simulation on the game and no market block; a props run with the current slate.py carries the market\'s numbers.') + '</div></div>';
      }
      var aab = r.aab || r.away || "away", hab = r.hab || r.home || "home", hasM = s.m !== null && s.m !== undefined && isFinite(+s.m), fav = +s.m >= 0 ? hab : aab;
      var book = r.total !== null && r.total !== undefined && isFinite(+r.total) ? ' · the book\'s ' + r.total + ' (' + sgn(+s.t - +r.total, 1) + ')' : '';
      var outs = [[aab, s.out[0]], [hab, s.out[1]]].filter(function (x) { return x[1]; }).map(function (x) { return ' · ' + esc(x[0]) + '\'s regulars out ' + sgn(x[1], 1) + ' per 100 on the offence'; }).join('');
      return '<div class="pk simg"><div class="n1">' + esc(game) + ' · played ' + esc(Number(s.runs).toLocaleString()) + ' times</div>' +
        '<div class="n2">' + esc(aab) + ' ' + s.a[0] + ' · ' + esc(hab) + ' ' + s.h[0] + ' <span class="dim">total ' + (s.approx ? 'about ' : '') + s.t + '</span></div>' +
        '<div class="n3">' + (hasM ? esc(fav) + ' by ' + Math.abs(+s.m).toFixed(1) + ' · ' : '') + (s.hw !== null && s.hw !== undefined ? 'home win ' + propsPct(s.hw) + ' · ' : '') + 'total ' + (s.approx ? 'about ' : '') + s.t + book + '</div>' +
        '<div class="n4">' + esc(aab) + ' middle half ' + s.a[1] + '–' + s.a[2] + (s.a[3] ? ' against ' + s.a[3] + ' a game by the ratings' : '') + ' · ' + esc(hab) + ' ' + s.h[1] + '–' + s.h[2] + (s.h[3] ? ' against ' + s.h[3] : '') + '</div>' +
        '<div class="n5">blowout of 15 or more ' + propsPct(s.bo) + ' · overtime ' + propsPct(s.ot) + ' · ' + s.poss + ' possessions' + outs + (g.n ? ' · the sim\'s read on the pick\'s side for <b>' + g.yes + ' of ' + g.n + '</b> props' : '') + '</div></div>';
    }).join('');
  }
  /* THE WAR MACHINE (28 Nov 2026). The user: "I'm wondering if the simulation can be more like a war machine in regards to
     'this battle has been replayed 10k times' and here is what's left after the dust settles", then "Go bro, build the
     player-level war machine". slate.py's props run replays each game man by man 6,000 times (nbawar.py: nbasim's game with
     every score, pass and rebound given to a man, each man's mean the props engine's own projection) and its file carries,
     on every projected prop, `war` {p, raw, mean, sd} (the chance of the over on the replays' own shape) and `wlad` (his
     odds shape), and on every game `war`: the men with a prop, their spreads and how every two of their lines moved
     together across the same replays (`ties`, two characters a pair). Read on the 30 graded prop nights before it scored
     anything (20,061 props, 229 games; CALLSHEET3.md, "The war machine"):
       ONE PROP. At the line the bell curve's chance is a hair the better of the two alone (Brier 0.2526 against the
         replays' 0.2531, two standard errors; the book 0.2479) and inside the card's blend with the book the two come out
         the same (0.2478 each), so the card's chance is NOT changed: the replays' chance and his odds shape are shown on
         the panel and a record tile counts them. Away from the line the replays' shape is the truer one (where what he
         did fell in each one's range for him, ten bins that should each hold a tenth: the curve 650 off even, the replays 55).
       TWO LINES OF ONE GAME. Of what the replays' tie moves a pair off the plain product, the share that showed up in the
         results was 1.02 for two lines on one man (se 0.03), 0.93 for teammates (0.13), 1.22 for men of the two clubs
         (0.32); through the props run itself on 29 nights, 1.02, 0.79 (0.16) and 0.70 (0.33). The four fixed factors below
         put one man's two lines at 37.2% where 32.1% landed; joined at the tie they read 32.2%. So a pair in a game whose
         file carries the table is SCORED at the tie (two bells tied at the two lines' correlation and cut at the two legs'
         own chances: with no tie the product, with a full one the lesser leg), and a game without the table keeps the fixed
         factors. Two overs on one club keep their x0.95 on top of the tie: with the tie in it still earned its place
         (Brier 0.2010 with it, 0.2015 without, on 26,135 such pairs), being the overs' own lean and no tie between the men.
     The table rides on one row of its game (`wg`), so it is saved, backed up, restored and kept through the trim with the
     rows it prices; the newest file's table is the one read */
  var PROPS_WAR_STATS = ["pts", "reb", "ast", "tpm"], PROPS_WAR_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  var PROPS_WAR_GL = (function (n) {   // Gauss-Legendre, n points on (-1, 1): [x, weight]
    var out = [];
    for (var i = 1; i <= n; i++) {
      var x = Math.cos(Math.PI * (i - 0.25) / (n + 0.5)), dp = 1;
      for (var it = 0; it < 100; it++) {
        var p0 = 1, p1 = x;
        for (var k = 2; k <= n; k++) { var p2 = ((2 * k - 1) * x * p1 - (k - 1) * p0) / k; p0 = p1; p1 = p2; }
        dp = n * (x * p1 - p0) / (x * x - 1);
        var dx = p1 / dp; x -= dx;
        if (Math.abs(dx) < 1e-15) break;
      }
      out.push([x, 2 / ((1 - x * x) * dp * dp)]);
    }
    return out;
  })(24);
  function propsWarRow(w) { return w && isFinite(+w.p) && isFinite(+w.raw) && +w.p >= 0 && +w.p <= 1 ? { p: +w.p, raw: +w.raw, mean: +w.mean, sd: +w.sd } : null; }
  function propsWarBlock(w, at) {   // a game's table off the file, or null when it is not one this page can read (the run's {off: why} is none)
    if (!w || typeof w.ties !== "string" || !Array.isArray(w.men) || !Array.isArray(w.sd) || w.sd.length !== w.men.length || !w.men.length) return null;
    var size = 4 * w.men.length;
    if (w.ties.length !== size * (size - 1) || w.sd.some(function (x) { return !Array.isArray(x) || x.length !== 4; })) return null;
    return { v: +w.v || 1, n: +w.n || 0, men: w.men.map(String), sd: w.sd.map(function (x) { return x.map(Number); }), ties: w.ties, ot: isFinite(+w.ot) ? +w.ot : null, gone: isFinite(+w.gone) ? +w.gone : null,
             tot: Array.isArray(w.tot) ? w.tot.map(Number) : null, lines: Array.isArray(w.lines) ? w.lines.map(Number) : null, at: String(at || "") };
  }
  var propsWarCache = null;   // {gdate|game: {g: the table, t: its ties unpacked}}, rebuilt whenever the rows change
  function propsWarGame(r) {
    r = r && (r._row || r);
    if (!r || !r.gdate) return null;
    var src = propsSource();
    if (!propsWarCache || propsWarCache.src !== src || propsWarCache.n !== src.length) {
      var by = {};
      src.forEach(function (x) { if (x.wg && x.wg.ties) { var k = (x.gdate || "") + "|" + x.game, e = by[k]; if (!e || String(x.wg.at || "") >= String(e.g.at || "")) by[k] = { g: x.wg, t: null }; } });
      propsWarCache = { src: src, n: src.length, by: by };
    }
    return propsWarCache.by[r.gdate + "|" + r.game] || null;
  }
  function propsWarTies(e) {
    if (e.t) return e.t;
    var s = e.g.ties, t = new Array(s.length >> 1);
    for (var i = 0; i + 1 < s.length; i += 2) t[i >> 1] = ((PROPS_WAR_B64.indexOf(s.charAt(i)) << 6) + PROPS_WAR_B64.indexOf(s.charAt(i + 1))) / 2047.5 - 1;
    e.t = t;
    return t;
  }
  /* how two lines of a game moved together across its replays: the correlation of the two lines' values (a combination is its
     parts added, so its spread and its ties come from the parts'); null where the game carries no table or a man is not on it */
  function propsWarTie(a, b) {
    var ra = a && (a._row || a), rb = b && (b._row || b);
    if (!ra || !rb || (ra.gdate || "") !== (rb.gdate || "") || ra.game !== rb.game) return null;
    var e = propsWarGame(ra); if (!e) return null;
    var g = e.g, ma = g.men.indexOf(String(ra.pid)), mb = g.men.indexOf(String(rb.pid)); if (ma < 0 || mb < 0) return null;
    var t = propsWarTies(e), size = 4 * g.men.length;
    var cols = function (m, mk) { return (PROPS_COMBO[mk] || [mk]).map(function (k) { var i = PROPS_WAR_STATS.indexOf(k); return i < 0 ? null : [4 * m + i, +g.sd[m][i]]; }); };
    var ca = cols(ma, ra.mk), cb = cols(mb, rb.mk);
    if (ca.some(function (x) { return !x; }) || cb.some(function (x) { return !x; })) return null;
    var rho = function (i, j) { if (i === j) return 1; if (i > j) { var q = i; i = j; j = q; } return t[i * size - i * (i + 1) / 2 + (j - i - 1)]; };
    var sum = function (x, y) { var v = 0; x.forEach(function (p) { y.forEach(function (q) { v += rho(p[0], q[0]) * p[1] * q[1]; }); }); return v; };
    var va = sum(ca, ca), vb = sum(cb, cb); if (!(va > 0) || !(vb > 0)) return 0;
    var v = sum(ca, cb) / Math.sqrt(va * vb);
    return isFinite(v) ? Math.max(-1, Math.min(1, v)) : null;
  }
  function propsWarInv(p) {   // the bell's value at a chance (Acklam's fit and one step of Halley's on it), held inside 1e-6 of the ends
    p = Math.min(1 - 1e-6, Math.max(1e-6, p));
    var a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00],
        b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01],
        c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00],
        d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00], q, r, x;
    if (p < 0.02425) { q = Math.sqrt(-2 * Math.log(p)); x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    else if (p > 1 - 0.02425) { q = Math.sqrt(-2 * Math.log(1 - p)); x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    else { q = p - 0.5; r = q * q; x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
    var e = nbaNormCdf(x) - p, u = e * Math.sqrt(2 * Math.PI) * Math.exp(x * x / 2);
    return x - u / (1 + x * u / 2);
  }
  function propsWarPhi2(h, k, r) {   // both of two standard bells tied at r under h and k (the integral over the tie, 24 points)
    if (r > 0.9999) return nbaNormCdf(Math.min(h, k));
    if (r < -0.9999) return Math.max(0, nbaNormCdf(h) + nbaNormCdf(k) - 1);
    var a = Math.asin(r), s = 0;
    for (var i = 0; i < PROPS_WAR_GL.length; i++) { var t = 0.5 * a * (PROPS_WAR_GL[i][0] + 1), c = Math.cos(t); s += PROPS_WAR_GL[i][1] * Math.exp(-(h * h + k * k - 2 * h * k * Math.sin(t)) / (2 * c * c)); }
    return Math.min(1, Math.max(0, nbaNormCdf(h) * nbaNormCdf(k) + s * 0.5 * a / (2 * Math.PI)));
  }
  /* two legs both landing: each leg's own chance (of ITS side) joined at the tie between the two lines; two overs or two unders
     read the tie as it is, an over and an under read it turned over. null where it cannot be read */
  function propsWarBoth(qa, qb, rho, same) {
    if (typeof nbaNormCdf !== "function" || rho === null || rho === undefined || !isFinite(+qa) || !isFinite(+qb) || !isFinite(+rho) || !(+qa > 0) || !(+qb > 0) || !(+qa < 1) || !(+qb < 1)) return null;
    return propsWarPhi2(propsWarInv(+qa), propsWarInv(+qb), Math.max(-0.999, Math.min(0.999, same ? +rho : -rho)));
  }
  function propsWarSgn(tie) { return Math.abs(+tie) < 0.005 ? "0.00" : sgn(+tie, 2); }   // a tie that rounds to nothing reads 0.00
  function propsWarTieWords(a, b, tie) {   // the tie in words, for a card and a panel
    var one = String(a.pid) === String(b.pid), same = a.side === b.side, r = same ? tie : -tie;
    var how = Math.abs(tie) < 0.015 ? "hardly moved together" : (tie > 0 ? "rose and fell together" : "moved against each other");
    return (one ? "his two lines " : a.team === b.team ? "the two teammates' lines " : "the two lines ") + how + " across the replays (" + propsWarSgn(tie) + ")" +
           (Math.abs(tie) < 0.015 ? "" : ", which " + (r > 0 ? "helps" : "hurts") + " " + (same ? (a.side === "OVER" ? "two overs" : "two unders") : "an over with an under"));
  }
  /* two props from one game as a ticket (26 Oct 2026, the user: "the ones that hit quickly were same game parlays with 2 legs...
     offer same game parlay tickets with the players' matchups on the same games that are the most likely to hit"): the legs are
     the date's projected props at 55% or better, likeliest first, up to four a game; every pair in a game is a ticket whose chance
     is the product of the two chances times what 2025-26 measured for the pair's kind (two players' props land almost
     independently: two overs on one club 0.95 of the product, anything else 1.0; one man's two markets together more often,
     1.15, and his points with his threes 1.5), capped at the lesser leg; the price is the two legs' prices multiplied and what it
     needs is one over that. The tickets are rebuilt from the rows every time, so a graded night's tickets are the night's as
     it stood, and the record grades them the same way */
  var PROPS_PAIR_FACTOR = { same_club_overs: 0.95, cross: 1.0, same_man: 1.15, same_man_pts_tpm: 1.5 };
  var PROPS_PAIR_MIN = 0.52, PROPS_PAIR_LEGS = 4, PROPS_PAIR_MAX = 8;
  /* one app a ticket (5 Nov 2026, the user: "when you put together the same game pairs... pair them up with the same bet
     app... that way it's easier to put the pairs in the correct apps"): from this night each ticket is built at one of the
     four apps, both legs read at that app's line and price (the chance re-read at the app's line by the slate's own blend
     when it differs from the carded one), the app with the best edge chosen; a pair no single app posts is listed last,
     its legs split across apps. Nights before keep the carded legs, so the record stands as it was */
  var PROPS_APPS = ["fanatics", "draftkings", "fanduel", "betmgm"], PROPS_APP_NAME = { fanatics: "Fanatics", draftkings: "DraftKings", fanduel: "FanDuel", betmgm: "BetMGM" };
  var PROPS_PAIR_APP_FROM = "2026-11-05";
  /* THE APPS' OWN NUMBER (29 Nov 2026, the user, told the pairs were listed three points high and no props list had a measured edge:
     "make it awesome"). Measured on the 30 nights that keep every app's prices (216,240 quotes, a side of a line at an app; lab
     hp_quotes.py, hp_quotes2.py, hp_shop.py, hp_top.py, hp_replay.py, hp_replay2.py):
       a side lands as often as the apps' own two prices say with the vig out: inside a point from 40% to 60% (186,000 quotes), and
         every pick the apps make 60% or better landed 62.5% where they said 62.5% (1,276 picks);
       the sheet's chance on the legs the pairs take (a game's four likeliest) said 64.2% and 60.1% landed (912 legs; the apps' own
         61.2%), and where the sheet sat four points or more above the apps the leg landed with the apps;
       a price better than the other apps' own number is about a fair bet and no more (2,138 such prices at the four apps: 49.3%
         landed where the others said 50.7% and the price asked 49.9%, -1.2% a bet), so there is no edge to shop for, only vig to save;
       a side priced -200 or shorter is the dearest on the board (9,144 quotes: 2 to 3 points under its own prices, -10% a bet).
     So from this night a ticket's leg is priced at the apps' own number: the middle of every app that posts the leg's line, each with
     the vig out (the app alone where no other does). The sheet still chooses the legs. The pairs as listed to 28 Nov went 130-174
     where the sheet said 47.0%; the same pairs re-read this way say 39.5%. The eight a night chosen this way and with no leg at -200
     or shorter landed 88 of 240 (36.7%) where this number said 35.9% and the prices asked 38.6%. Nights before keep the chance they
     were listed at, so the record stands as it was read */
  var PROPS_HONEST_FROM = "2026-11-29";
  function propsHonestOn(dateISO) { return (dateISO || "") >= PROPS_HONEST_FROM; }
  function propHonestAt(r, line, side) {   // a side's chance at a line by the apps' own prices: null where no app the row keeps posts that line
    var ds = [], add = function (o, u) { var io = implied(+o), iu = implied(+u); if (io + iu > 0) ds.push(side === "OVER" ? io / (io + iu) : iu / (io + iu)); };
    var ok = function (v) { return v !== null && v !== undefined && v !== "" && isFinite(+v); }, bk = (r && r.books) || {};
    Object.keys(bk).forEach(function (app) { var v = bk[app]; if (v && ok(v[0]) && ok(v[1]) && ok(v[2]) && Math.abs(+v[0] - +line) < 1e-9) add(v[1], v[2]); });
    if (!ds.length && r && ok(r.line) && ok(r.op) && ok(r.up) && Math.abs(+r.line - +line) < 1e-9) add(r.op, r.up);   // a row that keeps no apps: the carded book's own two prices
    if (!ds.length) return null;
    ds.sort(function (x, y) { return x - y; });
    var n = ds.length; return n % 2 ? ds[(n - 1) / 2] : (ds[n / 2 - 1] + ds[n / 2]) / 2;
  }
  /* THE WATCH LIST (29 Nov 2026, asked of the user on 28 Nov, "do you want me to turn the LEAN lists and the tickets into a watch list
     on the page", and answered "make it awesome"): from the night the tickets are priced at the apps' own number no pair, ticket or
     LEAN is put forward as a bet. Each list says so at its head with the record behind it, a card says what its price takes, Take
     and the record go on as they were, and a list is a bet again when its record says so */
  var PROPS_WATCH = { pairs: "130-174 where the sheet said 47.0% and the apps' own prices on the same legs 39.5%", tickets: "27-89 where the sheet said 32.8% and the apps' own prices 27.0%" };
  function propsLeanRecord() {   // the LEAN band's own record as the rows stand: every graded LEAN at the price posted
    var w = 0, l = 0, u = 0;
    props.forEach(function (r) { if (r.band !== "LEAN" || (r.result !== "win" && r.result !== "loss")) return; if (r.result === "win") { w++; u += decimalOf(+r.price) - 1; } else { l++; u -= 1; } });
    return { w: w, l: l, units: u };
  }
  function propsWatchWords(kind) {
    if (kind === "pairs") return "A watch list from 29 Nov 2026, not bets. To 28 Nov the pairs listed here went " + PROPS_WATCH.pairs + ". Each card now says what lands by the apps' own prices, the price that would be fair for it, and what the two prices multiplied take of a unit staked. An app prices two legs of one game its own way: hold its own quote against the fair price. No leg priced " + PROPS_T3_HEAVY + " or shorter, the dearest side on the board. The sheet still chooses the legs.";
    if (kind === "tickets") return "A watch list from 29 Nov 2026, not bets. The tickets kept at grading to 28 Nov went " + PROPS_WATCH.tickets + ". Each card now says what lands by the apps' own prices and what the price takes; the sheet still chooses and ranks the legs.";
    var s = propsLeanRecord();
    return "LEANs below, a watch list from 29 Nov 2026: information, not a measured edge" + (s.w + s.l ? " (" + s.w + "-" + s.l + " at the price posted, " + sgn(s.units, 1) + " units on the record)" : "");
  }
  function propsLegCh(t, l) { return t && t.hon && l && l.hon !== null && l.hon !== undefined ? +l.hon : (l ? +l.chance : NaN); }   // the chance a ticket reads a leg at: the apps' own where the ticket is priced by it
  function propsAgreed(t) { return !t.hon && t.chance >= t.need; }   // a ticket drawn as agreed: only one read at the sheet's own chances, on a night before the apps' numbers (29 Nov 2026); the phone sheet's line follows it
  function propsTakeOf(t) { return 1 - t.chance * t.dec; }   // what the price keeps of a unit staked, on average: one less the chance times what it pays
  function propsTakeWords(t) {   // the ticket's verdict in a phrase: what the price takes by the apps' own numbers, or the sheet's older phrase on a night before them
    if (!t.hon) return t.chance >= t.need ? "the price agrees" : "the price asks more";
    var k = propsTakeOf(t);
    return k > 0.005 ? "the price takes " + Math.round(k * 100) + "%" : "the app's own price decides";
  }
  /* the price at which nothing is taken, by the apps' own numbers: what to hold the app's own quote against. The two prices multiplied
     are the most an app pays on two legs of one game, and on one man's two markets it pays well under them: with the rule replayed
     from 28 Oct 2026 every pair whose two prices multiplied beat this price was one man's two markets (45 of 240; lab hp_gives.py),
     so such a card says the app's own price decides and never that the price gives. A price longer than the apps' number was no
     bet on singles either (2,138 prices that beat the other apps' number: 49.3% landed where 49.9% was asked) */
  function propsFairOf(t) { return americanOf(1 / t.chance); }
  function propsPairOneMan(kind) { return kind === "same_man" || kind === "same_man_pts_tpm"; }
  function propsPairAppPrice(kind) { return propsPairOneMan(kind) ? "an app prices one man's two markets as tied and quotes well under the two prices multiplied" : "an app prices two legs of one game its own way, usually a little under the two prices multiplied"; }
  /* ---- THE PRICE FIRST (30 Nov 2026, the user, told the sheet's BETs and LEANs had gone 250-253 from 14 Nov: "Whatever is making it
     worse needs to be fixed and optimized"). What made it worse was the market, not the run (lab fix_decomp.py, fix_replay.py,
     fix_replay_read.py, fix_levers.py, on the 31 nights that keep every app's prices):
       to 12 Nov the whole board was tilted: with no model the over landed 3.8 points under the apps' own number to 4 Nov and 2.9
       under it from 5 to 12 Nov (every under at the price posted about broke even, vig and all), and the sheet, which called four
       unders in five, rode it. From 13 Nov the board is level (+0.1, +0.3) and both sides pay the vig;
       it is not the run: every graded row projected again by the run of the morning of 13 Nov, by the first pass and by the file as
       it stands. What each one's lean off the apps' number was worth (the slope of the over less the apps' number on the run's own
       chance less it): +0.22 to +0.34 from 5 to 12 Nov under all three, and -0.10 to -0.01 from 13 Nov under all three. No lever
       alone holds either;
       what a price returns follows what it takes or gives by the SHARP book's number. At the four apps, on a line Pinnacle posts,
       41,772 quotes: a price's return = +0.0% (se 1.7) + 1.00 (se 0.28) x its edge by Pinnacle's two prices with the vig out. A
       price that beat that number by 1% of a unit or more, one a man a night, none priced -200 or shorter: 715 graded picks,
       389-326 (54.4%) where Pinnacle said 51.8% and the price asked 50.5%, +56.0 units, in front on 20 nights of 31, and in front
       on each of four stretches and at each of the three apps that post enough (lab fix_sharp.py, fix_rule3.py). Its edge alone
       says +2.6% a bet and the +7.8% it made is two standard errors from nothing: the list is headed as a test and keeps its own
       record;
       the same with the middle of the OTHER books as the number, where Pinnacle does not post: nothing (a price 3% or more over
       it, 48-66). And the books are not alike: as the anchor Pinnacle, FanDuel, ESPN Bet and BetRivers run 0.6 to 0.9 of a true
       number on both halves of the nights, DraftKings, BetMGM and Bovada 0.1 to 0.3 (lab fix_anchor.py, fix_anchor2.py).
     So from the night of 30 Nov 2026 the Props tab leads with the prices that beat the sharp book's number, and the sheet's own
     picks, BETs and LEANs alike, sit under them as a watch list. Nothing in the props run changed: the list is read off the books
     each row already keeps. A night before it shows the same list replayed, for study, and is not in the list's record ---- */
  var PROPS_PRICE = { from: "2026-11-30", sharp: "pinnacle", bar: 0.01, show: 12, since: "2026-11-14" };
  var PROPS_PRICE_BACK = "389-326, +56.0 units, on the 31 nights before it that keep every app's prices (the edge alone says +2.6% a bet)";
  function propsPriceOn(dateISO) { return (dateISO || "") >= PROPS_PRICE.from; }
  function propQuote(v) {   // a book's line and its two prices as numbers; null where any of the three is missing
    var ok = function (x) { return x !== null && x !== undefined && x !== "" && isFinite(+x); };
    return v && ok(v[0]) && ok(v[1]) && ok(v[2]) ? [+v[0], +v[1], +v[2]] : null;
  }
  function propSharpAt(r, line, side) {   // the sharp book's chance of a side on a line: its two prices there with the vig out; null where it does not post that line
    var q = propQuote(((r && r.books) || {})[PROPS_PRICE.sharp]); if (!q || Math.abs(q[0] - +line) > 1e-9) return null;
    var io = implied(q[1]), iu = implied(q[2]); if (!(io + iu > 0)) return null;
    return side === "OVER" ? io / (io + iu) : iu / (io + iu);
  }
  function propPriceQuotes(r) {   // each side of the row at each of the four apps that is on the sharp book's line: what its price gives or takes by that number
    var out = [], bk = (r && r.books) || {};
    PROPS_APPS.forEach(function (app) {
      var q = propQuote(bk[app]); if (!q) return;
      ["OVER", "UNDER"].forEach(function (side) {
        var fair = propSharpAt(r, q[0], side); if (fair === null) return;
        var price = side === "OVER" ? q[1] : q[2];
        out.push({ r: r, side: side, app: app, line: q[0], price: price, fair: fair, need: implied(price), edge: fair * decimalOf(price) - 1 });
      });
    });
    return out;
  }
  function propPxMan(r) { return r.pid !== null && r.pid !== undefined && r.pid !== "" ? "p:" + r.pid : "n:" + r.name; }
  function propsPriceList(dateISO, rowsIn) {   // the night's prices that beat the sharp book's number: none priced -200 or shorter, one a man (his best, the first met on a tie), the largest edge first
    var best = {}, keys = [];
    (rowsIn || propsSource()).forEach(function (r) {
      if ((r.gdate || "") !== dateISO || !propHas(r)) return;
      propPriceQuotes(r).forEach(function (x) {
        if (!(x.edge >= PROPS_PRICE.bar) || propT3Heavy(x.price)) return;
        var k = propPxMan(r);
        if (!best[k]) { best[k] = x; keys.push(k); } else if (x.edge > best[k].edge + 1e-12) best[k] = x;
      });
    });
    return keys.map(function (k, i) { var x = best[k]; x.n0 = i; return x; }).sort(function (a, b) { return (b.edge - a.edge) || (a.n0 - b.n0); });
  }
  function propPxKey(x) { return x.r.id + "|" + x.side + "|" + x.app; }
  function propPxRes(x) { var res = propResOn(x.r, x.side, x.line); return res === "win" || res === "loss" || res === "push" || res === "void" ? res : null; }
  function propPxUnits(x, res) { return res === "win" ? decimalOf(x.price) - 1 : res === "loss" ? -1 : 0; }
  function propPxFair(x) { return americanOf(1 / x.fair); }   // the price at which the bet is level by the sharp book's number
  function propPxTaken(x) { var t = x.r.take ? x.r.took : null; return !!(t && t.px && t.side === x.side && t.book === x.app && Math.abs(+t.line - x.line) < 1e-9); }
  function propPxNow(r, t) {   // the price the mark's app posts now for the mark's side on the mark's line: null when it no longer posts it
    var q = propQuote(((r && r.books) || {})[t.book]); if (!q || Math.abs(q[0] - +t.line) > 1e-9) return null;
    return t.side === "OVER" ? q[1] : q[2];
  }
  function propPxMovedWords(v) {   // a price marked, read against what its app posts now
    var t = (v._row || v).took, app = bookName(t.book);
    return v.pxNow === null ? app + " no longer posts " + (+t.line) + " for him" : sgn(+v.pxNow, 0) + " at " + app + " now";
  }
  function propPxTakeBtn(x, big) {
    var on = propPxTaken(x);
    if (x.r.result) return on ? ' <span class="chip taken">TAKEN</span>' : "";
    return '<button type="button" class="takebtn' + (on ? ' on' : '') + (big ? ' big' : '') + '" data-pxtake="' + esc(propPxKey(x)) + '" title="' + (on ? 'Marked as a bet you are placing at this price: click to unmark it' : 'Mark this price as a bet you are placing: the mark keeps the side, the line, the app and the price') + '">' + (on ? '&#10003; Taking' : (big ? 'Take this price' : 'Take')) + '</button>';
  }
  function togglePriceTake(key) {   // a price marked as a bet: the mark is the row's own (one a prop), kept at the side, the line, the app and the price of the card
    var p = String(key).split("|"), r = propById(p[0]); if (!r || !propHas(r)) return;
    if (r.result) { propsSay("<b>" + esc(r.name) + "</b> is graded: a prop is marked before the game, not after."); return; }
    var x = propPriceQuotes(r).filter(function (q) { return q.side === p[1] && q.app === p[2]; })[0]; if (!x) return;
    if (propPxTaken(x)) { r.take = false; delete r.took; }
    else { r.take = true; r.took = { side: x.side, line: x.line, price: x.price, chance: Math.round(x.fair * 1e6) / 1e6, band: "PRICE", book: x.app, proj: r.proj, at: new Date().toISOString(), px: true }; }
    if (!propsPreview) saveProps();
    renderProps(); renderCalib(); if (typeof renderBoard === "function") renderBoard();
    refreshPropDetail();
  }
  function propPxCard(x, i) {
    var r = x.r, res = propPxRes(x), units = res ? propPxUnits(x, res) : null, on = propPxTaken(x), q = propQuote(r.books[PROPS_PRICE.sharp]), sharp = bookName(PROPS_PRICE.sharp);
    return '<div class="pk price' + (res ? ' ' + res : '') + (on ? ' taking' : '') + '" data-prop="' + r.id + '" data-px="' + esc(propPxKey(x)) + '"><div class="n1">#' + (i + 1) + ' · ' + esc(bookName(x.app)) + ' · gives ' + (x.edge * 100).toFixed(1) + '%</div>' +
      '<div class="n2">' + esc(r.name) + ' ' + esc(x.side) + ' ' + x.line + ' ' + esc(PROPS_LABEL[r.mk] || r.mk) + (res ? ' <span class="chip ' + (res === "void" ? "push" : res) + '">' + esc(res === "void" ? "VOID · did not play" : res.toUpperCase()) + (res === "void" || r.actual === null || r.actual === undefined ? '' : ' · ' + esc(String(r.actual))) + '</span>' : '') + '</div>' +
      '<div class="n3">' + (x.fair * 100).toFixed(1) + '% by ' + esc(sharp) + '\'s number · ' + sgn(x.price, 0) + ' needs ' + (x.need * 100).toFixed(1) + '% · level at ' + sgn(propPxFair(x), 0) + '</div>' +
      '<div class="n4">' + esc(r.game) + ' · ' + esc(sharp) + ' ' + sgn(q[1], 0) + ' / ' + sgn(q[2], 0) + ' on ' + q[0] + (res === "win" || res === "loss" ? ' · ' + sgn(units, 2) + 'u' : '') + '</div>' +
      '<div class="n6">' + propPxTakeBtn(x) + '</div></div>';
  }
  /* the list's own record: every listed price graded at the price listed, as the rows stood at the night's last run. Live from the
     night the list began; the same rule read off the nights before it is a replay, for study, and stands apart */
  var propsPxRec = null;
  function propsPriceRecord() {
    if (propsPxRec) return propsPxRec;
    var mk = function () { return { n: 0, w: 0, l: 0, p: 0, v: 0, says: 0, units: 0, edge: 0, nights: 0 }; }, by = {}, out = { live: mk(), back: mk(), byDate: {} };
    props.forEach(function (r) { var d = r.gdate || ""; if (d) (by[d] = by[d] || []).push(r); });   // every row of the night: the list is chosen as the night listed it, and only what was graded is counted
    Object.keys(by).sort().forEach(function (d) {
      var s = propsPriceOn(d) ? out.live : out.back, day = mk();
      propsPriceList(d, by[d]).forEach(function (x) {
        var res = propPxRes(x); if (!res) return;
        [s, day].forEach(function (t) {
          if (res === "void") { t.v++; return; } if (res === "push") { t.p++; return; }
          t.n++; t.says += x.fair; t.edge += x.edge;
          if (res === "win") { t.w++; t.units += decimalOf(x.price) - 1; } else { t.l++; t.units -= 1; }
        });
      });
      if (day.n || day.p || day.v) { out.byDate[d] = day; if (day.n) s.nights++; }
    });
    return (propsPxRec = out);
  }
  function propsPriceWords(on) {
    var sharp = bookName(PROPS_PRICE.sharp), rule = "a price at one of your four apps, on a line " + sharp + " posts, that beats " + sharp + "'s two prices with the vig out by 1% of a unit or more; none priced " + PROPS_T3_HEAVY + " or shorter; one a man, the largest edge first";
    if (!on) return "Replayed for study: this list began on 30 Nov 2026, was not on the page on this night, and the night is not in its record. The rule: " + rule + ".";
    var s = propsPriceRecord().live;
    return "The list to bet from, from 30 Nov 2026, as a test: " + rule + ". The same rule replayed: " + PROPS_PRICE_BACK + "." + (s.n ? " Since 30 Nov: " + s.w + "-" + s.l + ", " + sgn(s.units, 1) + " units." : "") +
           " Bet a price only while the app still shows it or better: at the price marked level the bet is worth nothing.";
  }
  function propsPriceHtml(dateISO, rows) {
    if (!rows || !rows.length) return "";
    var on = propsPriceOn(dateISO), list = propsPriceList(dateISO, rows), sharp = bookName(PROPS_PRICE.sharp);
    if (!on && !list.length) return "";   // a night before the list with nothing to replay: the tab as it was
    var head = '<div class="pk-note pricen' + (on ? '' : ' study') + '">' + esc(propsPriceWords(on)) + '</div>';
    if (!list.length) {
      var nSharp = rows.filter(function (r) { return propHas(r) && propQuote((r.books || {})[PROPS_PRICE.sharp]); }).length;
      return head + '<div class="empty pricenone">' + (nSharp ? 'No price at your four apps beats ' + esc(sharp) + '\'s number by 1% on this date (' + nSharp + ' prop' + (nSharp === 1 ? ' carries' : 's carry') + ' its line).'
                                                               : 'This file carries no line from ' + esc(sharp) + ': there is no sharp number to hold a price against on this date.') + '</div>';
    }
    return head + list.slice(0, PROPS_PRICE.show).map(function (x, i) { return propPxCard(x, i); }).join("") +
      (list.length > PROPS_PRICE.show ? '<details class="pricemore"><summary>' + (list.length - PROPS_PRICE.show) + ' more, smaller edges</summary><div class="picks">' + list.slice(PROPS_PRICE.show).map(function (x, i) { return propPxCard(x, i + PROPS_PRICE.show); }).join("") + '</div></details>' : '');
  }
  function propPxPanelHtml(r) {   // on a prop's own panel: each of the four apps against the sharp book's number, both sides
    var q = propQuote((r.books || {})[PROPS_PRICE.sharp]); if (!q) return "";
    var io = implied(q[1]), iu = implied(q[2]); if (!(io + iu > 0)) return "";
    var fo = io / (io + iu), rows = [], sharp = bookName(PROPS_PRICE.sharp);
    PROPS_APPS.forEach(function (app) {
      var a = propQuote((r.books || {})[app]); if (!a) return;
      if (Math.abs(a[0] - q[0]) > 1e-9) { rows.push('<tr><td>' + esc(bookName(app)) + '</td><td>' + a[0] + '</td><td colspan="2" class="dim">another line: ' + esc(sharp) + ' has no number on it</td></tr>'); return; }
      var cell = function (price, fair) { var e = fair * decimalOf(price) - 1; return '<td class="' + (e >= PROPS_PRICE.bar ? 'pos' : e < 0 ? 'neg' : '') + '">' + sgn(price, 0) + ' · ' + (e >= 0 ? 'gives ' : 'takes ') + (Math.abs(e) * 100).toFixed(1) + '%</td>'; };
      rows.push('<tr><td>' + esc(bookName(app)) + '</td><td>' + a[0] + '</td>' + cell(a[1], fo) + cell(a[2], 1 - fo) + '</tr>');
    });
    if (!rows.length) return "";
    return '<h4 class="pd-sharph">The price against the sharp book <span class="dim">· ' + esc(sharp) + ' ' + q[0] + ' at ' + sgn(q[1], 0) + ' / ' + sgn(q[2], 0) + ': the over ' + (fo * 100).toFixed(1) + '% with the vig out (level at ' + sgn(americanOf(1 / fo), 0) + '), the under ' + ((1 - fo) * 100).toFixed(1) + '% (level at ' + sgn(americanOf(1 / (1 - fo)), 0) + ')</span></h4>' +
      '<table class="form pd-sharp"><thead><tr><th>App</th><th>Line</th><th>Over</th><th>Under</th></tr></thead><tbody>' + rows.join("") + '</tbody></table>' +
      '<p class="note pd-sharpnote">What a price returned on 41,772 graded quotes followed what it gives or takes by this number, one for one. A price that gives 1% or more is listed under Prices that beat the sharp book.</p>';
  }
  /* the list's bet at the head of the prop's panel (2 Dec 2026, the user, with the list's card saying the under on a man's assists and the
     panel it opened saying the over: "How come ... when i open the card it says over 6.5 assists?"). The panel is the prop's own, and
     what it led with was the sheet's read of it, whose side may be the other one; its Take marked that side. So a prop the list
     carries a price on says so first, in a box with the list's own Take, and names what is under the box as the sheet's read */
  function propPxOf(r) {   // the price the list carries on this prop's row, if it carries one
    if (!r || !propHas(r)) return null;
    var L = propsPriceList(r.gdate || "");
    for (var i = 0; i < L.length; i++) if (String(L[i].r.id) === String(r.id)) { L[i].rank = i; return L[i]; }
    return null;
  }
  function propPxBannerHtml(r, x) {
    if (!x) return "";
    var on = propsPriceOn(r.gdate), res = propPxRes(x), sharp = bookName(PROPS_PRICE.sharp), app = bookName(x.app), btn = propPxTakeBtn(x, true);
    var other = x.side !== r.side ? ", which is the other side" : Math.abs(x.line - +r.line) > 1e-9 ? ", on another line" : "";
    return '<div class="pd-px' + (res ? ' ' + res : '') + '"><div class="k">' + (on ? 'The list\'s bet · #' + (x.rank + 1) + ' of the prices that beat the sharp book' : 'Replayed, for study · the price the list would have carried') + '</div>' +
      '<div class="v">' + esc(r.name) + ' ' + esc(x.side) + ' ' + x.line + ' ' + esc(PROPS_LABEL[r.mk] || r.mk) + ' · ' + sgn(x.price, 0) + ' at ' + esc(app) + (res ? ' <span class="chip ' + (res === "void" ? "push" : res) + '">' + esc(res === "void" ? "VOID" : res.toUpperCase()) + '</span>' : '') + '</div>' +
      '<div class="s">gives ' + (x.edge * 100).toFixed(1) + '% · ' + (x.fair * 100).toFixed(1) + '% by ' + esc(sharp) + '\'s number, ' + sgn(x.price, 0) + ' needs ' + (x.need * 100).toFixed(1) + '% · level at ' + sgn(propPxFair(x), 0) + ' · bet it only while ' + esc(app) + ' still shows ' + sgn(x.price, 0) + ' or better</div>' +
      (btn ? '<div class="pd-pxtake">' + btn + '</div>' : '') +
      '<div class="s under">Everything under this box is the sheet\'s own read of the prop (' + esc(r.side) + ' ' + r.line + ', ' + esc(r.band) + ')' + other + ': a watch from 30 Nov 2026, not the list\'s bet.</div></div>';
  }
  /* the sheet's own picks from that night: a watch list, the BETs with the LEANs. The note at their head counts the record live */
  function propsSheetSince() {   // the sheet's BETs and LEANs from 14 Nov 2026 at the price posted, as the rows stand
    var w = 0, l = 0, u = 0;
    props.forEach(function (r) {
      if ((r.gdate || "") < PROPS_PRICE.since || (r.band !== "BET" && r.band !== "LEAN") || (r.result !== "win" && r.result !== "loss")) return;
      if (r.result === "win") { w++; u += decimalOf(+r.price) - 1; } else { l++; u -= 1; }
    });
    return { w: w, l: l, units: u };
  }
  function propsSheetWords() {
    var s = propsSheetSince(), n = s.w + s.l;
    return "The sheet's own picks: a watch list from 30 Nov 2026, BETs and LEANs alike, not bets." + (n ? " From 14 Nov they went " + s.w + "-" + s.l + " at the price posted (" + sgn(100 * s.units / n, 1) + "% a bet)." : "") +
           " What paid before was the board, not the picks: to 12 Nov every under at the price posted about broke even with no model at all, and the sheet called four unders in five. From 13 Nov the board is level, and projected again under three versions of the run the sheet's lean off the books' own number has been worth nothing." +
           " Each card says what its price takes. The bets are the prices that beat the sharp book, above.";
  }
  function propFairLine(r) {   // what the carded price takes by the apps' own prices, and by the sharp book's number where it posts the carded line
    var h = propHonestAt(r, r.line, r.side); if (h === null || !isFinite(+r.price)) return "";
    var dec = decimalOf(+r.price), k = 1 - h * dec, s = propSharpAt(r, r.line, r.side), ks = s === null ? null : 1 - s * dec, sharp = bookName(PROPS_PRICE.sharp);
    return "By the apps' own prices " + (100 * h).toFixed(1) + "%: " + (k > 0.0005 ? "the price takes " + (100 * k).toFixed(1) + "%" : "the price takes nothing") +
      (ks === null ? "" : " · by " + esc(sharp) + "'s number " + (100 * s).toFixed(1) + "%: " + (ks > 0.0005 ? "takes " + (100 * ks).toFixed(1) + "%" : ks >= -0.0005 ? "level" :
        propT3Heavy(r.price) ? "gives " + (-100 * ks).toFixed(1) + "% (priced " + PROPS_T3_HEAVY + " or shorter: not listed)" :   // the list leaves such a price out, so the card does not put it forward
        -ks >= PROPS_PRICE.bar ? '<span class="pos">gives ' + (-100 * ks).toFixed(1) + '%</span>' : "gives " + (-100 * ks).toFixed(1) + "%"));
  }
  /* the slate's own blend, re-read at another line and price pair: the model's chance from the centre and the sigma (a whole
     line pushing), the book's from the prices (less the over's shade by market on the nights that carried one), the books'
     consensus shift at that line, the two blended on the logit at the anchor's weight. The constants mirror slate.py by the
     night: to 4 Nov 2026 the shade by market and the model at a ninth; from 5 Nov the shade off and the model a fifth of the
     say (the shade had called the under on four props in five, so the sheet chooses on the prop's own evidence again) */
  var PROPS_SHADE = { pts: 0.04, ast: 0.04, tpm: 0.04, reb: 0.015, ra: 0.015, pra: 0.055, pr: 0.055, pa: 0.055 }, PROPS_SHADE_TENT = [0.40, 0.46, 0.55, 0.63];
  var PROPS_ANCHOR = 4.0, PROPS_CONS_K = 0.11, PROPS_CONS_CAP = 0.06, PROPS_BLEND_FROM = "2026-11-05";
  function propsBlendFor(dateISO) { return (dateISO || "") >= PROPS_BLEND_FROM ? { w: 1.0, shade: false } : { w: 0.5, shade: true }; }
  function propChanceAt(r, line, op, up) {
    var med = propMedian(r), sd = +r.sd; line = +line;
    if (!isFinite(med) || !isFinite(sd) || sd <= 0 || !isFinite(line) || !isFinite(+op) || !isFinite(+up) || typeof nbaNormCdf !== "function") return null;
    var pm, push = 0;
    if (Math.abs(line - Math.round(line)) < 1e-9) { var hi = nbaNormCdf((line + 0.5 - med) / sd), lo = nbaNormCdf((line - 0.5 - med) / sd); pm = 1 - hi; push = hi - lo; } else pm = 1 - nbaNormCdf((line - med) / sd);
    var pmc = push < 1 ? pm / (1 - push) : 0.5;
    var io = implied(+op), iu = implied(+up), pb0 = io + iu > 0 ? io / (io + iu) : 0.5;
    var bl = propsBlendFor(r.gdate), pu = 1 - pb0, t = PROPS_SHADE_TENT, w = (pu <= t[0] || pu >= t[3]) ? 0 : pu < t[1] ? (pu - t[0]) / (t[1] - t[0]) : pu > t[2] ? (t[3] - pu) / (t[3] - t[2]) : 1;
    var pb = pb0 - (bl.shade ? (PROPS_SHADE[r.mk] || 0.04) * w : 0), c = propCons(r);
    if (c) pb = Math.min(Math.max(pb + Math.max(-PROPS_CONS_CAP, Math.min(PROPS_CONS_CAP, PROPS_CONS_K * (+c.line - line) / sd)), 0.02), 0.98);
    var lg = function (p) { p = Math.min(Math.max(p, 1e-4), 1 - 1e-4); return Math.log(p / (1 - p)); };
    var z = (PROPS_ANCHOR * lg(pb) + bl.w * lg(pmc)) / (PROPS_ANCHOR + bl.w), p = 1 / (1 + Math.exp(-z));
    return r.side === "OVER" ? p : 1 - p;
  }
  /* one leg at one app: its line there, the pick's price and the chance at that line (the sheet's own when the line is the carded one) */
  function propLegAt(r, app) {
    var bk = r.books && r.books[app]; if (!bk || bk[0] === null || bk[0] === undefined || !isFinite(+bk[0])) return null;
    var line = +bk[0], price = r.side === "OVER" ? bk[1] : bk[2]; if (price === null || price === undefined || !isFinite(+price)) return null;
    var same = Math.abs(line - +r.line) < 1e-9, chance = same ? r.chance : propChanceAt(r, line, bk[1], bk[2]);
    if (chance === null || chance === undefined) return null;
    return { app: app, line: line, price: +price, chance: chance, same: same, hon: propHonestAt(r, line, r.side) };
  }
  function propsPairTicket(a, b, at) {
    if (!a || !b || !propHas(a) || !propHas(b) || String(a.id) === String(b.id)) return null;
    if (b.chance > a.chance) { var s = a; a = b; b = s; if (at) at = [at[1], at[0]]; }   // the likelier carded leg first, so a ticket's id is the same from either leg
    var la = at ? at[0] : { app: a.book || null, line: +a.line, price: +a.price, chance: a.chance, same: true, hon: propHonestAt(a, +a.line, a.side) }, lb = at ? at[1] : { app: b.book || null, line: +b.line, price: +b.price, chance: b.chance, same: true, hon: propHonestAt(b, +b.line, b.side) };
    var kind;
    if (String(a.pid) === String(b.pid)) { if (a.mk === b.mk) return null; kind = ((a.mk === "pts" && b.mk === "tpm") || (a.mk === "tpm" && b.mk === "pts")) ? "same_man_pts_tpm" : "same_man"; }
    else kind = (a.team === b.team && a.side === "OVER" && b.side === "OVER") ? "same_club_overs" : "cross";
    /* the two legs at the apps' own number from 29 Nov 2026 (PROPS_HONEST_FROM), at the sheet's chance on a night before it or where a leg has none */
    var has = function (l) { return l.hon !== null && l.hon !== undefined && isFinite(+l.hon); }, hon = propsHonestOn(a.gdate) && has(la) && has(lb);
    var both = function (ca, cb) {   // the chance both land from the two legs' chances: the measured factor of the pair's kind, or the replays' tie where the game's file carries it
      var f = PROPS_PAIR_FACTOR[kind], chance = Math.min(ca, cb, ca * cb * f);
      /* the war machine (28 Nov 2026): a game whose file carries the table of ties joins the two legs at theirs; two overs on one club keep their factor on top */
      var tie = propsWarTie(a, b), joined = tie === null ? null : propsWarBoth(ca, cb, tie, a.side === b.side);
      if (joined !== null) { chance = Math.min(ca, cb, joined * (kind === "same_club_overs" ? PROPS_PAIR_FACTOR.same_club_overs : 1)); f = chance / (ca * cb); } else tie = null;
      return { f: f, tie: tie, chance: chance };
    };
    var x = both(hon ? +la.hon : la.chance, hon ? +lb.hon : lb.chance), dec = decimalOf(la.price) * decimalOf(lb.price);
    return { id: a.id + "|" + b.id, game: a.game, legs: [a, b], at: [la, lb], app: at ? la.app : null, kind: kind, f: x.f, tie: x.tie, chance: x.chance, dec: dec, price: americanOf(dec), need: 1 / dec,
             hon: hon, sheet: hon ? both(la.chance, lb.chance).chance : null };   // sheet: the same ticket by the sheet's own chances, shown beside the apps' number
  }
  function propsPairHeavy(t) { return !!(t && t.at && (propT3Heavy(t.at[0].price) || propT3Heavy(t.at[1].price))); }   // a leg priced -200 or shorter at the ticket's app
  function propsPairTicketAt(a, b, app) {
    var la = propLegAt(a, app), lb = propLegAt(b, app);
    return la && lb ? propsPairTicket(a, b, [la, lb]) : null;
  }
  /* the pair as the night builds it: at the best app from PROPS_PAIR_APP_FROM, the carded legs before that night or when no app posts both */
  function propsPairBest(a, b, dateISO) {
    if (!a || !b) return null;
    var d = dateISO || a.gdate || "";
    if (!d || d < PROPS_PAIR_APP_FROM) return propsPairTicket(a, b);
    var best = null, shun = propsHonestOn(d);   // from 29 Nov 2026 an app where a leg is priced -200 or shorter is chosen only when every app is
    PROPS_APPS.forEach(function (app) {
      var t = propsPairTicketAt(a, b, app); if (!t) return;
      var hv = shun && propsPairHeavy(t) ? 1 : 0, bh = best && shun && propsPairHeavy(best) ? 1 : 0;
      if (!best || hv < bh || (hv === bh && (t.chance - t.need) > (best.chance - best.need) + 1e-9)) best = t;
    });
    if (best) return best;
    var t0 = propsPairTicket(a, b); if (t0) t0.split = true;
    return t0;
  }
  function propsPairs(dateISO, rowsIn) {
    var hon = propsHonestOn(dateISO);   // from 29 Nov 2026 no leg priced -200 or shorter, on the card or at the ticket's app: the dearest side on the board
    var rows = (rowsIn || propsSource()).filter(function (r) { return (r.gdate || "") === dateISO && propHas(r) && r.chance >= PROPS_PAIR_MIN && r.result !== "void" && !(hon && propT3Heavy(r.price)); });
    var byGame = {};
    rows.forEach(function (r) { (byGame[r.game] = byGame[r.game] || []).push(r); });
    var out = [];
    Object.keys(byGame).forEach(function (game) {
      var legs = byGame[game].slice().sort(function (a, b) { return b.chance - a.chance; }).slice(0, PROPS_PAIR_LEGS);
      for (var i = 0; i < legs.length; i++) for (var j = i + 1; j < legs.length; j++) {
        var t = propsPairBest(legs[i], legs[j], dateISO); if (t && !(hon && propsPairHeavy(t))) out.push(t);
      }
    });
    out.sort(function (x, y) { return ((x.split ? 1 : 0) - (y.split ? 1 : 0)) || (y.chance - x.chance) || (x.need - y.need); });   // one-app tickets first
    return out.slice(0, PROPS_PAIR_MAX);
  }
  /* a pair you take (26 Oct 2026, the user: "when I click on the same-game pairs they don't open to show any details; I'd like
     something similar to how the props are for the singles"): the mark lives on both legs as the other leg's key (`pairs`),
     so it rides through a reload like a prop's own mark, and the ticket is rebuilt from the two rows as the night stood */
  function propsPairTaken(t) { return ((t.legs[0].pairs || []).indexOf(propKey(t.legs[1])) >= 0); }
  /* THE MARK KEEPS WHAT WAS MARKED (12 Nov 2026). A prop's mark was a flag and a pair's was the other leg's key, so a props
     file loaded after the mark re-read the bet at whatever the newer run carried: on 11 Nov the user marked Caleb Wilson
     UNDER 6.5 rebounds at -155 (five rebounds: a win) and the later run moved the card to OVER 5.5, which is what the record
     graded, a loss; his Horford and Smart pair was rebuilt with both sides turned and read a loss where it won, and his Fox
     pair read a win where it lost (the sheet he had saved to the phone at the mark is what showed it). From here a mark
     keeps the bet: a prop's side, line, price, chance, band and book (`took`), a pair's app with each leg's line, price,
     chance and side (`pairsAt`, on one of its two rows, like a ticket's spec). They ride through a reload, a backup and
     the trim, and the bet is listed, copied, sent to the phone and graded on them: the actual against the line that was
     marked, at the price that was marked, the chance the sheet gave it then. A mark made before this is kept as the rows
     stand just before the next props file replaces them (propsFreezeMarks), the nearest thing to the mark there is; a
     night already graded stays as it was recorded. The card and the panel still show the prop as it stands now, and say
     so when it has moved from the mark */
  function propTookSpec(r, at) { var s = { side: r.side, line: +r.line, price: +r.price, chance: Math.round(+r.chance * 10000) / 10000, band: r.band || "no edge", book: r.book || "", proj: r.proj }; if (at) s.at = at; return s; }
  function propResOn(r, side, line) {   // the row's result read on another line and side: the actual against it; void and ungraded stay as they are
    if (!r.result || r.result === "graded" || r.result === "void") return r.result;
    if (r.actual === null || r.actual === undefined || !isFinite(+r.actual)) return side === r.side && Math.abs(+line - +r.line) < 1e-9 ? r.result : undefined;
    return +r.actual > +line ? (side === "OVER" ? "win" : "loss") : +r.actual < +line ? (side === "UNDER" ? "win" : "loss") : "push";
  }
  function propAsMarked(r, side, line, price, chance, extra) {   // the row seen as a bet on it was marked: a view over the row, never stored
    var v = Object.create(r);
    v._row = r; v.side = side; v.line = +line; v.price = +price; v.chance = isFinite(+chance) ? +chance : r.chance; v.need = implied(v.price); v.edge = v.chance - v.need;
    v.moved = !(side === r.side && Math.abs(+line - +r.line) < 1e-9 && +price === +r.price);
    var res = propResOn(r, side, line); v.result = res === undefined ? null : res;   // graded on the line and the side that were marked
    if (extra) Object.keys(extra).forEach(function (k) { v[k] = extra[k]; });
    return v;
  }
  function propTook(r) {   // a marked prop as it was marked; the row itself when the mark kept nothing
    var t = r && r.take ? r.took : null;
    if (!t || (t.side !== "OVER" && t.side !== "UNDER") || !isFinite(+t.line) || !isFinite(+t.price)) return r;
    var v = propAsMarked(r, t.side, t.line, t.price, t.chance, { band: t.band || r.band, book: t.book || r.book, proj: t.proj === undefined ? r.proj : t.proj });
    if (t.px) { v.px = true; v.pxNow = propPxNow(r, t); v.moved = v.pxNow === null || +v.pxNow !== +t.price; }   // a price marked (30 Nov 2026): moved is its app's price for that side on that line, not the sheet's card
    return v;
  }
  function propsPairSpecOf(a, b) {   // the kept ticket of a marked pair, on whichever of its two rows carries it
    var ka = propKey(a), kb = propKey(b), rows = [a._row || a, b._row || b];
    for (var i = 0; i < rows.length; i++) {
      var s = (rows[i].pairsAt || []).filter(function (x) { return x && x.ks && x.at && x.ks.length === 2 && ((x.ks[0] === ka && x.ks[1] === kb) || (x.ks[0] === kb && x.ks[1] === ka)); })[0];
      if (s) return { sp: s, row: rows[i] };
    }
    return null;
  }
  /* a leg of a kept pair: what it read at the ticket's app (line, price, chance), its side, and the card's own line then, which
     is what the ticket's heading names (a pair's card heads each leg as carded and says the app's line beside it where it differs) */
  function propsPairSpec(t, at) {
    var q = t.hon ? 1e6 : 1e4;   // a ticket priced at the apps' own number keeps six places, so read back from its mark it says what the card said to the tenth
    var s = { ks: t.legs.map(function (r) { return propKey(r); }), app: t.app || null, kind: t.kind, f: t.f, chance: Math.round(t.chance * q) / q,
              at: t.legs.map(function (r, i) { var l = t.at ? t.at[i] : { line: +r.line, price: +r.price, chance: r.chance }; var x = [+l.line, +l.price, Math.round(+l.chance * 10000) / 10000, r.side, +r.line]; if (t.hon) x.push(Math.round(+l.hon * q) / q); return x; }) };
    if (t.hon) { s.hon = true; if (t.sheet !== null && t.sheet !== undefined) s.sheet = Math.round(t.sheet * q) / q; }   // priced at the apps' own number when it was marked (29 Nov 2026): each leg's sits sixth on its line
    if (t.tie !== null && t.tie !== undefined) { s.tie = Math.round(t.tie * 1000) / 1000; s.f = Math.round(t.f * 10000) / 10000; }   // joined at the replays' tie when it was marked (28 Nov 2026)
    if (t.split) s.split = true; if (at) s.at0 = at;
    return s;
  }
  function propsPairFromSpec(sp, a, b) {   // the ticket as it was marked: its two legs on the side and the lines kept, at the app's prices kept
    var rows = propKey(a) === sp.ks[0] ? [a, b] : [b, a], carded = function (x) { return x[4] === undefined || x[4] === null ? +x[0] : +x[4]; };
    var legs = rows.map(function (r0, i) { var r = r0._row || r0; return propAsMarked(r, sp.at[i][3] || r.side, carded(sp.at[i]), r.price, r.chance); });
    var at = sp.at.map(function (x) { return { app: sp.app || null, line: +x[0], price: +x[1], chance: +x[2], same: Math.abs(+x[0] - carded(x)) < 1e-9, hon: sp.hon && x[5] !== undefined && x[5] !== null && isFinite(+x[5]) ? +x[5] : null }; });
    var dec = decimalOf(at[0].price) * decimalOf(at[1].price);
    var t = { id: legs[0].id + "|" + legs[1].id, game: legs[0].game, legs: legs, at: at, app: sp.app || null, split: !!sp.split, kind: sp.kind, f: +sp.f || 1, tie: (sp.tie === null || sp.tie === undefined || !isFinite(+sp.tie) ? null : +sp.tie), chance: +sp.chance, dec: dec, price: americanOf(dec), need: 1 / dec, kept: sp,
              hon: !!sp.hon && at.every(function (l) { return l.hon !== null; }), sheet: sp.hon && isFinite(+sp.sheet) ? +sp.sheet : null };
    t.now = legs.map(function (l, i) {   // each leg as the rows read it now, at the ticket's app: null where nothing has moved from the mark
      var r = l._row, n = sp.app ? propLegAt(r, sp.app) : (propHas(r) ? { line: +r.line, price: +r.price } : null);
      if (propHas(r) && r.side === l.side && n && Math.abs(n.line - at[i].line) < 1e-9 && n.price === at[i].price) return null;
      return !propHas(r) || !n ? esc(r.name) + ' off ' + (sp.app ? esc(bookName(sp.app)) + '\'s' : 'the') + ' board' : esc(r.name) + ' ' + esc(r.side) + ' ' + n.line + ' at ' + sgn(n.price, 0);
    });
    t.moved = t.now.some(function (x) { return !!x; });
    return t;
  }
  function propsPairKept(a, b) { var has = a && b ? propsPairSpecOf(a, b) : null; return has ? propsPairFromSpec(has.sp, a._row || a, b._row || b) : null; }
  /* before a props file replaces a date's rows: every mark on them that kept nothing is kept as the rows stand */
  function propsFreezeMarks(rows) {
    var byKey = {}, n = 0; rows.forEach(function (r) { byKey[propKey(r)] = r; });
    rows.forEach(function (r) {
      if (r.result) return;
      if (r.take && !r.took && propHas(r)) { r.took = propTookSpec(r); n++; }
      (r.pairs || []).forEach(function (k) {
        var o = byKey[k]; if (!o || o.result || !propHas(r) || !propHas(o) || propsPairSpecOf(r, o)) return;
        var t = propsPairBest(r, o, r.gdate); if (!t) return;
        r.pairsAt = (r.pairsAt || []).concat([propsPairSpec(t)]); n++;
      });
    });
    return n;
  }
  function propsPairTakeBtn(t, big) {
    var a = t.legs[0], b = t.legs[1], on = propsPairTaken(t);
    if (a.result || b.result) return on ? ' <span class="chip taken">TAKEN</span>' : "";
    return '<button type="button" class="takebtn' + (on ? ' on' : '') + (big ? ' big' : '') + '" data-ttake="' + a.id + '|' + b.id + '" title="' +
           (on ? 'Marked as a ticket you are placing: click to unmark it' : 'Mark this pair as a ticket you are placing') + '">' + (on ? '&#10003; Taking' : (big ? 'Take this pair' : 'Take')) + '</button>';
  }
  function togglePairTake(spec) {
    var p = String(spec).split("|"), a = propById(p[0]), b = propById(p[1]); if (!a || !b || !propHas(a) || !propHas(b)) return;
    if (a.result || b.result) { propsSay("<b>" + esc(a.name) + " + " + esc(b.name) + "</b> is graded: a ticket is marked before the game, not after."); return; }
    var ka = propKey(a), kb = propKey(b), on = (a.pairs || []).indexOf(kb) >= 0;
    var drop = function (r, k) { r.pairs = (r.pairs || []).filter(function (x) { return x !== k; }); if (!r.pairs.length) delete r.pairs; };
    var add = function (r, k) { if ((r.pairs || []).indexOf(k) < 0) r.pairs = (r.pairs || []).concat([k]); };
    var unkeep = function () { var has = propsPairSpecOf(a, b); while (has) { has.row.pairsAt = has.row.pairsAt.filter(function (x) { return x !== has.sp; }); if (!has.row.pairsAt.length) delete has.row.pairsAt; has = propsPairSpecOf(a, b); } };
    if (on) { drop(a, kb); drop(b, ka); unkeep(); }
    else {
      var shown = propsPairBest(a, b, a.gdate);   // the ticket as its card reads now: what the mark keeps (12 Nov 2026)
      add(a, kb); add(b, ka); unkeep();
      if (shown) a.pairsAt = (a.pairsAt || []).concat([propsPairSpec(shown, new Date().toISOString())]);
    }
    if (!propsPreview) saveProps();
    renderProps(); renderCalib(); if (typeof renderBoard === "function") renderBoard();
    refreshPropDetail();
  }
  function pairTakesOn(dateISO) {
    var rows = propsSource().filter(function (r) { return (r.gdate || "") === dateISO; }), byKey = {}, seen = {}, out = [];
    rows.forEach(function (r) { byKey[propKey(r)] = r; });
    rows.forEach(function (a) {
      (a.pairs || []).forEach(function (k) {
        var b = byKey[k], t = b ? (propsPairKept(a, b) || propsPairBest(a, b, dateISO)) : null; if (!t || seen[t.id]) return;   // as it was marked, where the mark kept it
        seen[t.id] = true; out.push(t);
      });
    });
    out.sort(function (x, y) { return (y.chance - x.chance) || (x.need - y.need); });
    return out;
  }
  function pairTakesAll() { var out = []; propsDates().forEach(function (d) { out = out.concat(pairTakesOn(d)); }); return out; }
  /* a leg's result on the ticket's own line: the carded result when the app's line is the carded one, else the actual against the app's line */
  function propsPairLegRes(t, i) {
    var r = t.legs[i], l = t.at ? t.at[i] : null;
    if (!r.result || r.result === "graded" || r.result === "void") return r.result || null;
    if (!l || l.same || r.actual === null || r.actual === undefined || !isFinite(+r.actual)) return r.result;
    return +r.actual > l.line ? (r.side === "OVER" ? "win" : "loss") : +r.actual < l.line ? (r.side === "UNDER" ? "win" : "loss") : "push";
  }
  function propsPairRes(t) {
    var rs = t.legs.map(function (r, i) { return propsPairLegRes(t, i); });
    if (rs.some(function (r) { return !r || r === "graded"; })) return null;
    if (rs.some(function (r) { return r === "void"; })) return null;
    if (rs.some(function (r) { return r === "loss"; })) return "loss";
    var live = rs.filter(function (r) { return r !== "push"; });
    return live.length ? "win" : "push";
  }
  function propsPairUnits(t, res) {
    if (res === "loss") return -1;
    if (res !== "win") return 0;
    var dec = 1;
    t.legs.forEach(function (r, i) { if (propsPairLegRes(t, i) === "win") dec *= decimalOf(t.at ? t.at[i].price : r.price); });   // a pushed leg drops out of the ticket
    return dec - 1;
  }
  function propsPairAppWords(t) { return t.app ? 'at ' + esc(bookName(t.app)) : t.split ? 'legs at two apps' : ''; }
  function propsPairLegAt(t, i) {   // the leg as the ticket reads it: the app's line when it differs from the carded one
    var r = t.legs[i], l = t.at ? t.at[i] : null;
    return esc(r.name) + ' ' + (l ? (propsLegCh(t, l) * 100).toFixed(1) : (r.chance * 100).toFixed(1)) + '% at ' + sgn(l ? l.price : r.price, 0) + (l && !l.same ? ' (' + esc(String(l.line)) + ' there, the card\'s ' + esc(String(r.line)) + ')' : '') +
           (t.hon && l ? ' (the sheet ' + (l.chance * 100).toFixed(1) + '%)' : '');
  }
  function propsPairKindWords(kind) { return kind === "same_club_overs" ? "two overs on one club" : kind === "cross" ? "two players" : kind === "same_man_pts_tpm" ? "one man, his points with his threes" : "one man, two markets"; }
  function propsPairLeg(r) { return esc(r.name) + ' ' + esc(r.side) + ' ' + r.line + ' ' + esc(PROPS_LABEL[r.mk] || r.mk); }
  function propsPairMarkedWords(t) {   // under a marked pair: when it was marked, and whether its legs have moved from it
    var when = t.kept && t.kept.at0 && typeof takeWhen === "function" ? takeWhen(t.kept.at0) : "";
    return 'As you marked it' + (when ? ' at ' + esc(when) : '') + (t.moved ? ': the card has moved since (' + t.now.filter(Boolean).join(', ') + ' now). Your ticket stays as marked.' : '.');
  }
  function propsPairCard(t, i, asTaking) {
    var res = propsPairRes(t), ok = propsAgreed(t), a = t.legs[0], b = t.legs[1], on = propsPairTaken(t), leg = propsPairLeg;
    var appW = propsPairAppWords(t);
    return '<div class="pk pair' + (ok ? ' agrees' : '') + (res ? ' ' + res : '') + (on ? ' taking' : '') + '" data-pair="' + esc(t.id) + '"><div class="n1">' + (asTaking ? 'TAKING · SAME-GAME PAIR' : 'PAIR #' + (i + 1)) + ' · ' + esc(t.game) + (appW ? ' · ' + appW : '') + ' · ' + esc(propsTakeWords(t)) + '</div>' +
      '<div class="n2">' + leg(a) + ' <span class="amp">+</span> ' + leg(b) + (res ? ' <span class="chip ' + res + '">' + esc(res.toUpperCase()) + '</span>' : '') + '</div>' +
      '<div class="n3">both land ' + (t.chance * 100).toFixed(1) + '%' + (t.hon ? ' by the apps\' own prices, fair at ' + sgn(propsFairOf(t), 0) : '') + ' · pays ' + sgn(t.price, 0) + ' (' + t.dec.toFixed(2) + '×) needs ' + (t.need * 100).toFixed(1) + '%</div>' +
      '<div class="n4">' + propsPairLegAt(t, 0) + ' · ' + propsPairLegAt(t, 1) + ' · ' + esc(propsPairKindWords(t.kind)) + (t.tie !== null && t.tie !== undefined ? ', joined at the replays\' tie: ×' + t.f.toFixed(2) + ' of the product' : ', measured ×' + t.f.toFixed(2)) +
        (t.hon && t.sheet !== null && t.sheet !== undefined ? ' · the sheet reads both at ' + (t.sheet * 100).toFixed(1) + '%' : '') + '</div>' +
      (t.kept ? '<div class="n5 marked">' + propsPairMarkedWords(t) + '</div>' : '') +
      '<div class="n6">' + propsPairTakeBtn(t) + '</div></div>';
  }
  /* three-leg tickets to test (11 Nov 2026, the user: "replace in the leans section of the 'Leans Below' with 3 leg props cards,
     in the same betting apps, that have great last 5-10 hit rates, no red chips, levers towards the over, that I can use to test
     for 3 leg parlays", then "what about for unders too... basically 3 guys on a card that have really recent history towards
     that outcome", then "make it awesome"). A leg is a pick with an edge at the app's own line and price whose last five games
     went his way four times or more and whose last ten at least half the time, with more measured levers toward the pick than
     against and no red chip; a ticket is three legs on three men at one app, three different games before a shared one (the
     apps price same-game legs their own way), the most expected value first, a man in one ticket a date. Two overs on one club
     carry the pairs' measured 0.95. Measured before it was built (lab props_t3_apps.py: the page's own rule at each app's own
     line and price, the chips read from the nights before, nothing known after the tip): on the eleven nights that keep the
     logs and the levers the qualifying legs went 45-28 one at a time (61.6%; the overs 20-7, the unders 25-21) and the
     tickets 2 of 12 for +0.7 units, the overs alone 1 of 4, the unders alone 2 of 8; held to three different games 1 of 9.
     A test with its own record line, not a measured edge. A date's list is kept on its rows when the date is graded, before
     the results land, so the record grades the tickets the tab showed and nothing chosen after the fact */
  var PROPS_T3 = { l5: 4, l10: 0.5, n10: 8, max: 6, pool: 60 }, PROPS_BELOW_KEY = "callsheet3.props.below.v1";
  var PROPS_BELOW_MODES = { t3: 1, t3o: 1, t3u: 1, t3c: 1, leans: 1, plus: 1 };
  /* the pick at even money or better (12 Nov 2026, the user, told the sheet's plus-money sides had gone 83-58: "Take care of
     these bro"). The blend is four parts book to one part model, so the sheet only sides against the book's favourite when its
     own model sits far from the book (near 70% alone, the book at 45%). Replayed under the blend as it stands on the fourteen
     nights that keep the logs (28 Oct to 11 Nov, 1,566 picks with an edge; lab plus_money.py, plus_money3.py, plus_final.py):
       the pick at +100 or longer        83-58   58.9%   says 51.5%   the prices ask 49.2%   +27.5 units   59-41 then 24-17 by half
       the unders 49-34, the overs 34-24; at +100 itself 45-33, longer than that 38-25; one a man a night 68-55
       eleven nights of fourteen up; the nights drawn again 5,000 times, above zero in 99.6%; each night's picks taken only
       once the nights before were above water, 75-53
       every other pick with an edge     768-657   53.9%   -25.2 units (the over at -110 to -101 alone 87-127)
     It is the sheet's choice and not the price: every plus-money side on the board went 1,222-1,637 for -7.1% a bet. As the
     page carded them the picture is narrower: 24-17 from 5 Nov, and under the older blends to 4 Nov, which sided with the dog
     far more readily (281 such picks in fifteen nights against six a night now), 147-134 with the unders 101-73 and the overs
     46-61. So it is a list of its own under the BETs, a chip coloured by its own record from the day the blend changed, and
     a tile: a test, shown and not scored. No chance, band or ticket moves */
  var PROPS_PLUS = 100;
  function propIsPlus(r) { return !!r && propHas(r) && +r.edge > 0 && isFinite(+r.price) && +r.price >= PROPS_PLUS; }
  function propsBlendDay() { return +PROPS_BLEND_FROM.slice(8) + " " + ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+PROPS_BLEND_FROM.slice(5, 7) - 1]; }
  function propsPlusWords() {
    return "<b>The sheet's side at even money or better below, to test</b>, in the LEANs' place: every pick with an edge whose price pays +100 or longer, the most edge first. " +
      "The sheet only sides against the book's favourite when its own model sits far from the book, and replayed under the blend as it stands on the fourteen nights to 11 Nov those picks went 83-58 (58.9%) where the sheet said 51.5% and the prices asked 49.2%, +27.5 units: " +
      "the unders 49-34, the overs 34-24, 59-41 then 24-17 by half, eleven nights of fourteen up, 75-53 taking each night's only once the nights before were above water, and one a man a night 68-55. Every other pick with an edge went 768-657 for -25.2 units. " +
      "It is 141 picks, and under the older blends, which sided with the dog far more readily, the overs lost (46-61 as carded to 4 Nov): a test with a record of its own in Is it working, not a scored edge.";
  }
  /* tickets by best chance (12 Nov 2026, the user: "put together the best two and three guys that have a good chance to each hit to
     complete the parlay ... keep them as we have but add the new option as well", and of a night's six tickets, "find how we were
     able to get the one that hit vs the ones that didn't"). Measured on the fourteen nights that keep the logs and the levers
     (28 Oct to 11 Nov, 10,014 graded picks replayed under the current blend, lab props_hits.py and props_halves.py), each split
     read in both halves of the nights: the sheet's chance is honest all the way up (picks it gives 58 to 62% land 58.4%, 62 to
     66% land 65.6%, 66 to 72% land 68.1%); among the picks with an edge the unders land 57.3% and the overs 50.5%; an over in
     a game with a spread of five or more, either club, lands 47.0% then 47.3% where an over in a close game lands 55.4%; and an
     over on a man whose minutes swing (a spread of six or more across his last ten) lands 11 of 37 in each half. So a leg here
     is a pick with an edge on its card and at the app's own line and price that the sheet gives 58% or more there, no over in
     a lopsided game and none on swinging minutes, and a ticket is the two or three most likely to land together, each on its
     own game. Replayed (lab props_chance.py): two legs landed 31 of 71 where the sheet said 41.3% and the prices asked 37.8%,
     +11.0 units, 16 of 38 then 15 of 33 by half; the last-five rule's two legs landed 8 of 25 on the same nights. Three legs
     landed 10 of 55 where the sheet said 25.7%. A test with a record of its own: both lists are kept at grading */
  var PROPS_T3C = { chance: 0.58, lop: 5, swing: 6 };
  /* no leg priced -200 or shorter (15 Nov 2026, the user, of the tickets: "I dont like that they are not hitting. Find the issue and
     lets win today"). The best-chance list ranks by the sheet's chance, so it led with the heaviest prices, and since the levers were
     corrected the sheet sits near the books: most such legs show under a point of edge. Measured with no model on every graded prop
     of the 25 nights to 14 Nov (14,573; lab tix_market.py): a favourite priced -200 or shorter asks 69% and landed 64.6% (376 props;
     69% on the first sixteen nights, 56% on the last nine). Under the levers as they stand (sixteen nights replayed through slate.py
     and 13 and 14 Nov as carded; lab tix_legs.py, tix_replay.py) the sheet's own picks at such a price landed 23 of 43 where it said
     69.4%, and the tickets as first built 26 of 77 at two legs (said 42.3%) and 11 of 53 at three (said 27.1%); tickets of such legs
     alone 3 of 16 and 0 of 6; with them left out 27 of 69 (said 40.1%, the prices asked 37.6%; 18 of 40 then 9 of 29 by half) and
     13 of 46 (said 25.1%, asked 22.9%; 8 of 32 then 5 of 14). A cap at -180 or -160 did worse (the unders at -199 to -160 are the
     sheet's best legs, 51 of 73), an edge of a point or more helped two legs and not three, unders alone the same: left as it is.
     The price is the market's, so it keeps a leg out of either rule's ticket at that app; the pick stays on its card and in the
     same-game pairs, whose record is level (99-101 at the parlay price). The lists kept from this day have their own count */
  var PROPS_T3_HEAVY = -200, PROPS_T3_HEAVY_FROM = "2026-11-15";
  function propT3Heavy(price) { return isFinite(+price) && +price <= PROPS_T3_HEAVY; }
  function propT3HeavyWhy(r, l) { return r.name + " is priced " + sgn(l.price, 0) + " there, and a leg at " + PROPS_T3_HEAVY + " or shorter is left out"; }
  /* two legs or three (11 Nov 2026, the user: "what about instead of the 3, we do 2 legs? would those be better?"). The same
     legs either way, so the question is the parlay's own: replayed on the same eleven nights by the same rule, two legs on
     separate games went 7 of 20 for +2.8 units (the sheet said 34.9%, the price needed 31.4%), the overs alone 5 of 6, the
     unders alone 5 of 11, where three legs went 2 of 12 for +0.7. Two legs land about one ticket in three against one in
     five, so the record reads sooner and the losing runs are shorter; three pay more a ticket if the legs' rate is real.
     Two is the default, three a choice away, and the list kept at grading keeps both, each with its own record line */
  var PROPS_LEGS_KEY = "callsheet3.props.legs.v1", propsLegs = 2;
  try { var legs0 = localStorage.getItem(PROPS_LEGS_KEY); if (legs0 === "2" || legs0 === "3") propsLegs = +legs0; } catch (e) {}
  function propsT3Word(n, cap) { var w = n === 2 ? "two" : "three"; return cap ? w.charAt(0).toUpperCase() + w.slice(1) : w; }
  function propsT3Measured(k) {
    return "Replayed on the eleven nights that keep the logs and the levers, exactly as built here: such legs went 45-28 one at a time (the overs 20-7, the unders 25-21) and the tickets " +
      (k === 2 ? "7 of 20 for +2.8 units, where three legs went 2 of 12 for +0.7" : "2 of 12 for +0.7 units, where two legs went 7 of 20 for +2.8") +
      ". A test, not a measured edge: its record builds in Is it working, and the LEANs are one choice away.";
  }
  var propsBelow = "t3";   // what sits under the BETs: the tickets from either side, the overs only, the unders only, or the LEANs one by one
  try { var below0 = localStorage.getItem(PROPS_BELOW_KEY); if (PROPS_BELOW_MODES[below0]) propsBelow = below0; } catch (e) {}
  function propsT3Mode() { return propsBelow === "t3o" || propsBelow === "t3u" || propsBelow === "t3c" ? propsBelow : "t3"; }
  function propsT3FormMode() { var m = propsT3Mode(); return m === "t3c" ? "t3" : m; }   // the last-five list kept at grading beside the best-chance one
  function propsT3CMeasured(k) {
    return "Replayed on the eighteen nights to 14 Nov under the levers as they stand: as first built the tickets landed " +
      (k === 2 ? "26 of 77 at two legs where the sheet said 42.3%, and tickets of legs priced -200 or shorter alone 3 of 16"
               : "11 of 53 at three legs where the sheet said 27.1%, and tickets of legs priced -200 or shorter alone 0 of 6") +
      " (such a price asks 69%, and every favourite so priced landed 64.6% on 25 nights, the sheet's own picks among them 23 of 43); with those legs left out, " +
      (k === 2 ? "27 of 69 (the sheet said 40.1%, the prices asked 37.6%; 18 of 40 then 9 of 29 by half)"
               : "13 of 46 (the sheet said 25.1%, the prices asked 22.9%; 8 of 32 then 5 of 14 by half)") +
      ". A test, not a measured edge: its record builds in Is it working beside the last-five tickets'.";
  }
  function propLastGames(r) { return (r.log || []).filter(function (g) { return g && g[3] && +g[3] > 0 && g[4] !== null && g[4] !== undefined && g[4] !== "" && !isNaN(+g[4]); }).slice(-10); }
  function propHitRate(r, line, side) {   // his last five and last ten against a line, on a side (the pick's own unless given)
    var gs = propLastGames(r), sd = side || r.side, on = function (g) { return sd === "OVER" ? +g[4] > +line : +g[4] < +line; }, l5 = gs.slice(-5), sum = 0;
    l5.forEach(function (g) { sum += +g[4]; });
    return { h5: l5.filter(on).length, n5: l5.length, h10: gs.filter(on).length, n10: gs.length, avg5: l5.length ? sum / l5.length : null, games: gs };
  }
  function propMinSwing(r) {   // how far his minutes swing: the spread (sd) of the minutes of his last ten games played, null under four
    var gs = propLastGames(r), n = gs.length; if (n < 4) return null;
    var m = 0, v = 0; gs.forEach(function (g) { m += +g[3]; }); m /= n; gs.forEach(function (g) { v += (+g[3] - m) * (+g[3] - m); });
    return Math.sqrt(v / n);
  }
  function propT3CWhy(r, l) {   // why a pick is not a best-chance leg at an app's line and price; "" when it is
    if (!(l.chance - implied(l.price) > 0)) return r.name + " has no edge at " + sgn(l.price, 0) + " there" + (l.same ? "" : ", the line " + l.line);
    if (propT3Heavy(l.price)) return propT3HeavyWhy(r, l);   // 15 Nov 2026: such a price asks 67% or more and those favourites landed 64.6%
    if (propCoinOver(r, l.price)) return propCoinWhy(r, l);   // 15 Nov 2026: the over priced -110 to -101
    if (l.chance < PROPS_T3C.chance) return r.name + " reads " + (l.chance * 100).toFixed(1) + "% at " + l.line + " there, under the " + Math.round(PROPS_T3C.chance * 100) + "% a leg asks";
    var fv = propFav(r), sw = propMinSwing(r);
    if (r.side === "OVER" && fv !== null && Math.abs(fv) >= PROPS_T3C.lop) return r.name + "'s is an over in a game with a spread of " + Math.abs(fv);
    if (r.side === "OVER" && sw !== null && sw >= PROPS_T3C.swing) return r.name + "'s is an over on minutes that swing";
    if (propRampUnder(r)) return r.name + "'s is an under on a man whose minutes are on the way back";   // 13 Nov 2026: the sheet's under on such a man went 14-32
    return "";
  }
  function propT3Leg(r, app, mode) {
    if (!propHas(r) || !(r.edge > 0)) return null;   // a man who then did not play stays a leg: nothing known after the tip chooses the list, and his leg drops out of the ticket as the apps settle it
    if (propHeld(r)) return null;   // a pick left off the lists makes no leg at any app (15 Nov 2026): the over carded at -110 to -101
    if ((mode === "t3o" && r.side !== "OVER") || (mode === "t3u" && r.side !== "UNDER")) return null;
    var l = propLegAt(r, app); if (!l) return null;
    var edge = l.chance - implied(l.price); if (!(edge > 0)) return null;
    if (propT3Heavy(l.price)) return null;   // no leg priced -200 or shorter in either rule's ticket (15 Nov 2026)
    if (propCoinOver(r, l.price)) return null;   // and no over priced -110 to -101 at the app (15 Nov 2026)
    if (mode === "t3c") {   // by best chance: the sheet's own chance at the app's line, and the two measured leaks on the over kept out
      if (propT3CWhy(r, l) !== "") return null;
      return { r: r, side: r.side, line: l.line, price: l.price, chance: l.chance, hon: l.hon, same: l.same, hr: propLastGames(r).length ? propHitRate(r, l.line) : null, ev: l.chance * decimalOf(l.price) - 1 };
    }
    var hr = propHitRate(r, l.line);
    if (hr.n5 < 5 || hr.h5 < PROPS_T3.l5 || hr.n10 < PROPS_T3.n10 || hr.h10 / hr.n10 < PROPS_T3.l10) return null;
    var t = propsLeverTally(r); if (!(t.toward > t.against)) return null;
    var tells = propTells(r), fv = propFav(r);
    if (tells.some(function (x) { return x.state === "red" && x.k !== "plus" && x.k !== "venue"; })) return null;   // the even-money chip is a test of its own and keeps no leg out; the home and road chip is shown, not scored (21 Nov 2026)
    if (propRampUnder(r)) return null;   // an under on a man whose minutes are on the way back makes no leg (13 Nov 2026)
    /* the over on a favourite's man is the measured leak (5.4 points under the book's chance on 3,223 props, both halves): out
       unless its own record reads green, so a page with little graded yet does not list it for want of a colour */
    if (r.side === "OVER" && fv !== null && fv >= 5 && !tells.some(function (x) { return x.k === "fav" && x.state === "green"; })) return null;
    return { r: r, side: r.side, line: l.line, price: l.price, chance: l.chance, hon: l.hon, same: l.same, hr: hr, ev: l.chance * decimalOf(l.price) - 1 };
  }
  function propsT3Make(app, legs, spec) {
    var dec = 1, games = {};
    legs.forEach(function (l) { dec *= decimalOf(l.price); games[l.r.game] = 1; });
    var join = function (cOf) {   // the chance every leg lands, from each leg's own: the product, two legs of one game joined at the replays' tie, capped at the least likely leg
      var f = 1, ch = 1, war = false;
      for (var i = 0; i < legs.length; i++) {
        ch *= cOf(legs[i]);
        for (var j = i + 1; j < legs.length; j++) {
          if (legs[i].r.game === legs[j].r.game) {   // two legs of one game: joined at the replays' tie where the game's file carries it (28 Nov 2026)
            var tie = propsWarTie(legs[i].r, legs[j].r), jn = tie === null ? null : propsWarBoth(cOf(legs[i]), cOf(legs[j]), tie, legs[i].side === legs[j].side);
            if (jn !== null) { f *= jn / (cOf(legs[i]) * cOf(legs[j])); war = true; }
          }
          if (legs[i].r.team === legs[j].r.team && legs[i].r.game === legs[j].r.game && legs[i].side === "OVER" && legs[j].side === "OVER") f *= PROPS_PAIR_FACTOR.same_club_overs;
        }
      }
      return { f: f, war: war, chance: Math.min.apply(null, legs.map(cOf).concat([ch * f])) };
    };
    /* the legs at the apps' own number from 29 Nov 2026 (PROPS_HONEST_FROM): what the ticket says. The sheet's own chances still choose
       and rank the tickets (sch, sev), as the lists were tested, and are shown beside it */
    var gd = legs[0].r.gdate || "", hon = propsHonestOn(gd) && legs.every(function (l) { return l.hon !== null && l.hon !== undefined && isFinite(+l.hon); });
    var S = join(function (l) { return l.chance; }), H = hon ? join(function (l) { return +l.hon; }) : S;
    /* the id is the app and the three legs whatever their order, so a ticket taken before a reload is the same ticket after it */
    return { id: "t3|" + gd + "|" + app + "|" + legs.map(function (l) { return l.r.pid + ":" + l.r.mk; }).sort().join("|"), app: app, gdate: gd, legs: legs, f: H.f, war: H.war, chance: H.chance, dec: dec,
             price: americanOf(dec), need: 1 / dec, ev: H.chance * dec - 1, games: Object.keys(games).length, spec: spec || null, hon: hon, sheet: hon ? S.chance : null, sch: S.chance, sev: S.chance * dec - 1 };
  }
  function propsTreblesLive(dateISO, rowsIn, mode, k) {
    k = k === 3 ? 3 : 2;
    var rows = (rowsIn || propsSource()).filter(function (r) { return (r.gdate || "") === dateISO; }), pools = {}, usedMan = {}, out = [];
    var byCh = mode === "t3c";
    PROPS_APPS.forEach(function (app) { pools[app] = rows.map(function (r) { return propT3Leg(r, app, mode); }).filter(Boolean).sort(byCh ? propsT3LegSortCh : propsT3LegSort); });
    while (out.length < PROPS_T3.max) {
      var best = null;
      var consider = function (app, legs) {
        for (var a = 0; a < legs.length; a++) for (var b = a + 1; b < legs.length; b++) if (legs[a].r.pid === legs[b].r.pid) return;
        var t = propsT3Make(app, legs);
        if (byCh) {   // each leg on its own game, then the most likely to land together, then the most expected value
          if (t.games < k) return;
          if (!best || t.sch > best.sch + 1e-12 || (Math.abs(t.sch - best.sch) <= 1e-12 && t.sev > best.sev + 1e-12)) best = t;
          return;
        }
        if (k === 2 && t.games < 2) return;   // two legs sit on two games: a same-game two is priced the app's own way and has the pairs' section
        if (!best || t.games > best.games || (t.games === best.games && t.sev > best.sev + 1e-12)) best = t;   // separate games before a shared one, then the most expected value by the sheet
      };
      PROPS_APPS.forEach(function (app) {
        var c = pools[app].filter(function (l) { return !usedMan[l.r.pid]; });
        if (byCh) { var seenG = {}; c = c.filter(function (l) { if (seenG[l.r.game]) return false; seenG[l.r.game] = true; return true; }); }   // a game's likeliest leg left: with a leg a game the likeliest ticket never needs another, so the search is exact and small
        if (k === 3) c = c.slice(0, PROPS_T3.pool);   // two legs read every qualifying leg, so the best pair is exact; three read the first sixty by expected value, beyond any night's count
        for (var i = 0; i < c.length; i++) for (var j = i + 1; j < c.length; j++) {
          if (k === 2) consider(app, [c[i], c[j]]);
          else for (var m = j + 1; m < c.length; m++) consider(app, [c[i], c[j], c[m]]);
        }
      });
      if (!best) break;
      best.mode = mode;
      out.push(best); best.legs.forEach(function (l) { usedMan[l.r.pid] = true; });
    }
    return out;
  }
  /* the same three at another app (11 Nov 2026, the user: "it's important that each card for the 3 legs it comes up with is all
     for the same betting app, or if the same guy can cover his line in two or more betting apps along with 2 other guys as
     well, that way I can have a mix"): a ticket is always one app. Where the same three men each pass the leg's test at
     another app's own line and price the card carries a tab for that app and shows the ticket there, Take and Copy acting on
     the version shown; where all three are posted but one does not pass, the card says which and why. The list, the list kept
     at grading and the record stay on the app with the most expected value, so a ticket is counted once */
  var t3View = {};   // the app a ticket is shown at, by its date, men and markets: a view, not kept
  function propsT3LegSort(a, b) { return (b.ev - a.ev) || (String(a.r.id) < String(b.r.id) ? -1 : 1); }
  function propsT3LegSortCh(a, b) { return (b.chance - a.chance) || (b.ev - a.ev) || (String(a.r.id) < String(b.r.id) ? -1 : 1); }
  function propsT3ModeOf(t) { var b = t && (t.primary || t), m = b && (b.mode || (b.spec && b.spec.m)); return m === "t3c" ? "t3c" : "t3"; }   // which rule a ticket was built by: the last five, or best chance
  function propsT3Base(t) { return (t.gdate || "") + "|" + t.legs.map(function (l) { return l.r.pid + ":" + l.r.mk; }).sort().join("|"); }
  function propT3LegWhy(r, app, side, mode) {   // "" when the leg passes at the app's line and price, null when the app does not post it, else why it does not
    var l = propLegAt(r, app); if (!l) return null;
    if (mode === "t3c") return propT3CWhy(r, l);
    if (!(l.chance - implied(l.price) > 0)) return r.name + " has no edge at " + sgn(l.price, 0) + " there" + (l.same ? "" : ", the line " + l.line);
    if (propT3Heavy(l.price)) return propT3HeavyWhy(r, l);
    if (propCoinOver(r, l.price)) return propCoinWhy(r, l);
    var hr = propHitRate(r, l.line, side);
    if (hr.n5 < 5 || hr.h5 < PROPS_T3.l5) return r.name + "'s line is " + l.line + " there, " + hr.h5 + " of his last " + hr.n5 + " " + (side === "OVER" ? "over" : "under") + " it";
    if (hr.n10 < PROPS_T3.n10 || hr.h10 / hr.n10 < PROPS_T3.l10) return r.name + "'s line is " + l.line + " there, " + hr.h10 + " of his last " + hr.n10 + " " + (side === "OVER" ? "over" : "under") + " it";
    return "";
  }
  function propsT3At(t, app) {   // the same three legs at another app, each passing there; null when one does not
    var legs = [];
    var md = propsT3ModeOf(t);
    for (var i = 0; i < t.legs.length; i++) { var l0 = t.legs[i]; if (l0.side !== l0.r.side) return null; var l = propT3Leg(l0.r, app, md); if (!l) return null; legs.push(l); }
    var alt = propsT3Make(app, legs.sort(md === "t3c" ? propsT3LegSortCh : propsT3LegSort)); alt.mode = md;
    return alt;
  }
  function propsT3Apps(t) {   // the apps that post all three: the ticket there when all three pass, else why not; the ticket's own app among them
    return PROPS_APPS.map(function (app) {
      if (app === t.app) return { app: app, t: t };
      var whys = t.legs.map(function (l) { return l.side === l.r.side ? propT3LegWhy(l.r, app, l.side, propsT3ModeOf(t)) : null; });
      if (whys.some(function (w) { return w === null; })) return null;
      var alt = propsT3At(t, app);
      return { app: app, t: alt, why: alt ? "" : (whys.filter(Boolean)[0] || "one leg does not pass the test there") };
    }).filter(Boolean);
  }
  function propsT3FromId(id) {   // a ticket from its id alone: the app and the three legs, each read at that app as the rows stand
    var p = String(id).split("|"); if ((p.length !== 5 && p.length !== 6) || p[0] !== "t3") return null;
    var byKey = {}, legs = [];
    propsSource().forEach(function (r) { if ((r.gdate || "") === p[1]) byKey[r.pid + ":" + r.mk] = r; });
    var md = "t3";
    for (var i = 3; i < p.length; i++) { var r = byKey[p[i]], l = r ? (propT3Leg(r, p[2], "t3") || propT3Leg(r, p[2], "t3c")) : null; if (!l) return null; if (r && !propT3Leg(r, p[2], "t3")) md = "t3c"; legs.push(l); }
    var made = propsT3Make(p[2], legs.sort(md === "t3c" ? propsT3LegSortCh : propsT3LegSort)); made.mode = md;
    return made;
  }
  /* a ticket kept on the rows: the spec sits on its first leg's row (`t3`), with the app, the three legs' keys and what each read
     at the app (line, price, chance, side), so it rides through a backup, a reload of the props file and the trim, and is graded
     on the app's own lines and the side it was listed on */
  function propsT3Spec(t, mode) { return { id: t.id, app: t.app, m: mode, ks: t.legs.map(function (l) { return propKey(l.r); }), at: t.legs.map(function (l) { var x = [l.line, l.price, Math.round(l.chance * 10000) / 10000, l.side]; if (t.hon) x.push(Math.round(+l.hon * 1e6) / 1e6); return x; }) }; }   // the apps' own number sits fifth on a leg where the ticket was priced by it (29 Nov 2026), to six places so the kept ticket reads to the tenth as the card did
  function propsT3FromSpec(spec, byKey) {
    var legs = [];
    for (var i = 0; i < spec.ks.length; i++) {
      var r = byKey[spec.ks[i]], a = spec.at[i]; if (!r || !a) return null;
      var side = a[3] || r.side;
      legs.push({ r: r, side: side, line: +a[0], price: +a[1], chance: +a[2], hon: a[4] !== undefined && a[4] !== null && isFinite(+a[4]) ? +a[4] : null, same: Math.abs(+a[0] - +r.line) < 1e-9, hr: propLastGames(r).length ? propHitRate(r, +a[0], side) : null });
    }
    return legs.length === 2 || legs.length === 3 ? propsT3Make(spec.app, legs, spec) : null;
  }
  function propsT3Stored(dateISO) {   // every ticket kept on the date's rows (every date's when none is given), as tickets
    var src = propsPreview ? propsSource() : props, rows = src.filter(function (r) { return !dateISO || (r.gdate || "") === dateISO; }), byKey = {}, seen = {}, out = [];
    if (!rows.some(function (r) { return r.t3 && r.t3.length; })) return out;
    src.forEach(function (r) { byKey[propKey(r)] = r; });
    rows.forEach(function (r) { (r.t3 || []).forEach(function (sp) { if (!sp || !sp.ks || !sp.at || seen[sp.id]) return; var t = propsT3FromSpec(sp, byKey); if (t) { seen[sp.id] = true; out.push(t); } }); });
    return out;
  }
  function propsT3SpecOf(t) {   // the ticket's spec, on whichever of its three rows carries it
    for (var i = 0; i < t.legs.length; i++) { var s = (t.legs[i].r.t3 || []).filter(function (x) { return x.id === t.id; })[0]; if (s) return { sp: s, row: t.legs[i].r }; }
    return null;
  }
  function propsT3Kept(dateISO, mode, k) {
    if (mode === "t3c") return propsT3Stored(dateISO).filter(function (t) { return t.spec.c && t.legs.length === k; }).sort(function (a, b) { return a.spec.c - b.spec.c; });   // the best-chance list: its own rank on the spec
    return propsT3Stored(dateISO).filter(function (t) { return t.spec.listed && (t.spec.m || "t3") === mode && t.legs.length === k; }).sort(function (a, b) { return (a.spec.n || 0) - (b.spec.n || 0); });
  }
  function propsTrebles(dateISO, rowsIn, mode, k) {   // the date's tickets at k legs: the list kept before the games once the date is graded, else as the rows stand now
    var kept = propsT3Kept(dateISO, mode, k);
    kept.forEach(function (t) { t.mode = mode; });
    return kept.length ? kept : propsTreblesLive(dateISO, rowsIn, mode, k);
  }
  function propsT3Find(id) { var d = String(id).split("|")[1] || ""; return propsT3Stored(d).filter(function (t) { return t.id === id; })[0] || propsT3FromId(id); }
  function propsT3Freeze(dateISO) {   // at grading: the list as the tab would show it, kept before any result lands; a date with a result already on it is never listed after the fact
    var rows = props.filter(function (r) { return (r.gdate || "") === dateISO; });
    if (!rows.length || rows.some(function (r) { return !!r.result; }) || rows.some(function (r) { return (r.t3 || []).some(function (sp) { return sp.listed || sp.c; }); })) return 0;
    var mode = propsT3FormMode(), n = 0;
    [2, 3].forEach(function (k) {   // both lists are kept, two legs and three, so each has its record whichever the tab showed
      var rank = 0;
      propsTreblesLive(dateISO, rows, mode, k).forEach(function (t) {
        var has = propsT3SpecOf(t), sp = has ? has.sp : null;
        if (!sp) { sp = propsT3Spec(t, mode); t.legs[0].r.t3 = (t.legs[0].r.t3 || []).concat([sp]); }
        sp.listed = true; sp.m = mode; sp.n = ++rank; n++;
      });
      /* and the best-chance list (12 Nov 2026), whichever the tab showed: its rank sits on the spec as `c`, so a ticket both rules
         list is kept once and counted on each rule's line */
      var rankC = 0;
      propsTreblesLive(dateISO, rows, "t3c", k).forEach(function (t) {
        var has = propsT3SpecOf(t), sp = has ? has.sp : null;
        if (!sp) { sp = propsT3Spec(t, "t3c"); t.legs[0].r.t3 = (t.legs[0].r.t3 || []).concat([sp]); }
        sp.c = ++rankC; n++;
      });
    });
    return n;
  }
  function propsT3LegRes(t, i) {   // a leg on the ticket's own line and side: the actual against the app's line
    var l = t.legs[i], r = l.r;
    if (!r.result || r.result === "graded") return null;
    if (r.result === "void") return "void";
    if (r.actual === null || r.actual === undefined || !isFinite(+r.actual)) return l.side === r.side ? r.result : null;
    return +r.actual > l.line ? (l.side === "OVER" ? "win" : "loss") : +r.actual < l.line ? (l.side === "UNDER" ? "win" : "loss") : "push";
  }
  function propsT3Res(t) {
    var rs = t.legs.map(function (l, i) { return propsT3LegRes(t, i); });
    if (rs.some(function (x) { return !x; })) return null;
    if (rs.some(function (x) { return x === "loss"; })) return "loss";
    if (rs.every(function (x) { return x === "void"; })) return "void";
    return rs.some(function (x) { return x === "win"; }) ? "win" : "push";
  }
  function propsT3Units(t, res) {   // a void or pushed leg drops out and the ticket pays on the rest, as the apps settle it
    if (res === "loss") return -1;
    if (res !== "win") return 0;
    var dec = 1; t.legs.forEach(function (l, i) { if (propsT3LegRes(t, i) === "win") dec *= decimalOf(l.price); });
    return dec - 1;
  }
  function propsT3Taken(t) { var has = propsT3SpecOf(t); return !!(has && has.sp.take); }
  function propsT3TakesOn(dateISO) { return propsT3Stored(dateISO).filter(function (t) { return t.spec.take; }); }
  function propsT3TakesAll() { return propsT3Stored("").filter(function (t) { return t.spec.take; }); }
  function propsT3LegText(l) { return l.r.name + " " + l.side + " " + l.line + " " + (PROPS_LABEL[l.r.mk] || l.r.mk); }
  function propsT3Text(t) {
    var res = propsT3Res(t);
    return t.legs.length + "-leg ticket at " + bookName(t.app) + " · pays " + sgn(t.price, 0) + " (" + t.dec.toFixed(2) + "x) · " + (t.legs.length === 2 ? "both" : "all three") + " land " + (t.chance * 100).toFixed(1) + "%, needs " + (t.need * 100).toFixed(1) + "%" + (res ? " · " + res.toUpperCase() : "") + "\n" +
      t.legs.map(function (l, i) { return (i + 1) + ". " + propsT3LegText(l) + " " + sgn(l.price, 0) + (l.hr ? " · last 5: " + l.hr.h5 + " of " + l.hr.n5 + ", last 10: " + l.hr.h10 + " of " + l.hr.n10 : "") + " · " + l.r.game; }).join("\n");
  }
  function propsT3TakeBtn(t) {
    var on = propsT3Taken(t);
    if (t.legs.some(function (l) { return !!l.r.result; })) return on ? '<span class="chip taken">TAKEN</span>' : "";
    return '<button type="button" class="takebtn' + (on ? ' on' : '') + '" data-t3take="' + esc(t.id) + '" title="' + (on ? 'Marked as a ticket you are placing: click to unmark it' : 'Mark this ' + propsT3Word(t.legs.length) + '-leg ticket as one you are placing') + '">' + (on ? '&#10003; Taking' : 'Take') + '</button>';
  }
  function toggleT3Take(id) {
    var t = propsT3Find(id); if (!t) return;
    if (t.legs.some(function (l) { return !!l.r.result; })) { propsSay("That ticket has a graded leg: a ticket is marked before the games, not after."); return; }
    var has = propsT3SpecOf(t), sp = has ? has.sp : null;
    if (sp && sp.take) { delete sp.take; if (!sp.listed && !sp.c) { has.row.t3 = has.row.t3.filter(function (x) { return x !== sp; }); if (!has.row.t3.length) delete has.row.t3; } }
    else { if (!sp) { sp = propsT3Spec(t, propsT3Mode()); t.legs[0].r.t3 = (t.legs[0].r.t3 || []).concat([sp]); } sp.take = true; }
    if (!propsPreview) saveProps();
    renderProps(); renderCalib(); if (typeof renderBoard === "function") renderBoard();
  }
  /* the card: a ticket, the price up front, each leg a line that opens his panel with his last ten as pips (filled where the
     game went the pick's way, a ring where it did not, the last five set apart), the counts, his last five's average, the levers */
  function propsT3Pips(l) {
    var gs = l.hr && l.hr.games; if (!gs || !gs.length) return "";
    var n = gs.length;
    return '<span class="pips" role="img" aria-label="his last ' + n + ' games, oldest first: ' + l.hr.h10 + ' went the pick\'s way">' + gs.map(function (g, i) {
      var v = +g[4], st = v === l.line ? "p" : ((v > l.line) === (l.side === "OVER") ? "h" : "m");
      return '<i class="' + st + (n > 5 && i === n - 5 ? ' g5' : '') + '" title="' + esc(String(g[0] || "").slice(5) + " " + (g[2] ? "v " : "@ ") + (g[1] || "") + ": " + v + (st === "h" ? ", his way" : st === "m" ? ", against" : ", on the line")) + '"></i>';
    }).join("") + '</span>';
  }
  function propsT3Card(t, i, asTaking) {
    var res = propsT3Res(t), on = propsT3Taken(t), ok = propsAgreed(t), units = res ? propsT3Units(t, res) : null;
    var legLine = function (l, k) {
      var r = l.r, lr = propsT3LegRes(t, k), tl = (r.parts && r.parts.length && l.side === r.side) ? propsLeverTally(r) : null, hr = l.hr;
      var tells = l.side === r.side ? propTells(r).filter(function (x) { return x.state === "green"; }) : [];
      return '<div class="leg' + (lr ? ' ' + lr : '') + '" data-prop="' + r.id + '" title="Open his panel">' +
        '<div class="l1"><span class="lno">' + (k + 1) + '</span><span class="lwho"><b class="lname">' + esc(r.name) + '</b> <span class="chip ' + (l.side === "OVER" ? 'over' : 'under') + '">' + esc(l.side) + ' ' + esc(String(l.line)) + ' <i>' + esc(PROPS_LABEL[r.mk] || r.mk) + '</i></span></span>' +
          '<span class="lpr"' + (t.hon ? ' title="' + (propsLegCh(t, l) * 100).toFixed(1) + '% by the apps\' own prices at this line with the vig out; the sheet reads it ' + (l.chance * 100).toFixed(1) + '%"' : '') + '>' + sgn(l.price, 0) + ' · ' + (propsLegCh(t, l) * 100).toFixed(1) + '%</span></div>' +
        (hr ? '<div class="l2">' + propsT3Pips(l) + '<span class="lhr">last 5: <b>' + hr.h5 + ' of ' + hr.n5 + '</b> · last 10: <b>' + hr.h10 + ' of ' + hr.n10 + '</b></span></div>' : '') +
        '<div class="l3">' + esc((r.team || "") + (r.athome ? " v " : " @ ") + (r.opp || "")) + (hr && hr.avg5 !== null ? ' · averaging ' + hr.avg5.toFixed(1) + ' his last five' : '') + (tl && tl.n ? ' · <span class="llev" title="' + esc(tl.words) + '">levers ' + tl.text + '</span>' : '') +
          (l.same ? '' : ' · ' + esc(String(l.line)) + (t.spec ? ' on the ticket' : ' at this app') + ', the card\'s ' + esc(String(r.line))) +
          (t.hon ? ' · the sheet ' + (l.chance * 100).toFixed(1) + '%' : '') +
          tells.map(function (x) { return ' <span class="tell green" title="' + esc(x.words) + '">' + esc(x.label) + '</span>'; }).join("") +
          (lr ? ' <span class="chip ' + lr + '">' + esc(lr.toUpperCase()) + (r.actual !== null && r.actual !== undefined ? ' · ' + esc(String(r.actual)) : '') + '</span>' : '') + '</div></div>';
    };
    var base = t.primary || t, apps = asTaking ? [] : propsT3Apps(base), offs = apps.filter(function (a) { return !a.t; });
    var nL = t.legs.length, wL = propsT3Word(nL);
    var tabs = apps.length < 2 ? '' : '<div class="t3apps"><span class="t3apl">the same ' + wL + ' at</span>' + apps.map(function (a) {
      var cur = a.app === t.app;
      return a.t ? '<button type="button" class="t3app' + (cur ? ' on' : '') + '" data-t3app="' + a.app + '" data-t3base="' + esc(propsT3Base(base)) + '" aria-pressed="' + (cur ? 'true' : 'false') + '" title="' + (cur ? 'Shown at ' : 'Show this ticket at ') + esc(bookName(a.app)) + ': the same ' + wL + ' legs at its own lines and prices, what it pays and the chance ' + (nL === 2 ? 'both' : 'all three') + ' land there">' + (propsT3Taken(a.t) ? '&#10003; ' : '') + esc(bookName(a.app)) + ' <b>' + sgn(a.t.price, 0) + '</b> <i>' + (a.t.chance * 100).toFixed(1) + '%</i></button>'
                 : '<span class="t3app off" title="' + esc(a.why) + '">' + esc(bookName(a.app)) + ' <b>&times;</b></span>';
    }).join("") + (offs.length ? '<span class="t3why">' + offs.map(function (a) { return 'Not at ' + esc(bookName(a.app)) + ': ' + esc(a.why) + '.'; }).join(" ") + '</span>' : '') + '</div>';
    return '<div class="pk t3' + (ok ? ' agrees' : '') + (res ? ' ' + res : '') + (on ? ' taking' : '') + '" data-t3="' + esc(t.id) + '">' +
      '<div class="t3top"><div class="n1">' + (asTaking ? 'TAKING · ' + nL + ' LEGS' : nL + ' LEGS #' + (i + 1)) + ' · at ' + esc(bookName(t.app)) + ' · ' + (t.games >= 3 ? 'three games' : t.games === 2 ? 'two games' : 'one game') +
        (res ? ' <span class="chip ' + res + '">' + esc(res.toUpperCase()) + '</span>' : '') + '</div>' +
        '<div class="t3pay" title="what a unit wins: the product of the ' + wL + ' legs\' prices at this app"><b>' + sgn(t.price, 0) + '</b><span>' + t.dec.toFixed(2) + '×</span></div></div>' + tabs +
      '<div class="n2 legs">' + t.legs.map(legLine).join("") + '</div>' +
      '<div class="t3foot"><div class="t3stats"><div><span>' + (nL === 2 ? 'both land' : 'all three land') + '</span><b>' + (t.chance * 100).toFixed(1) + '%</b></div><div><span>needs</span><b>' + (t.need * 100).toFixed(1) + '%</b></div>' +
        (t.hon ? '<div title="what the price keeps of a unit staked, on average: one less the chance by the apps\' own prices times what the ticket pays"><span>the price takes</span><b' + (propsTakeOf(t) > 0.005 ? ' class="neg">' + (propsTakeOf(t) * 100).toFixed(0) + '%' : '>nothing') + '</b></div>'
               : '<div><span>edge</span><b class="' + (ok ? 'pos' : 'neg') + '">' + sgn((t.chance - t.need) * 100, 1) + '</b></div>') +
        (res ? '<div><span>result</span><b class="' + (units > 0 ? 'pos' : units < 0 ? 'neg' : '') + '">' + sgn(units, 2) + 'u</b></div>' : '<div><span>a unit wins</span><b>' + (t.dec - 1).toFixed(2) + 'u</b></div>') + '</div>' +
      (t.hon ? '<div class="n4 t3hon">' + (nL === 2 ? 'Both' : 'All three') + ' land ' + (t.chance * 100).toFixed(1) + '% by the apps\' own prices, each leg the middle of the apps that post its line with the vig out' + (t.sheet !== null && t.sheet !== undefined ? '; the sheet, which chose the legs, reads ' + (t.sheet * 100).toFixed(1) + '%' : '') + '. A watch, not a measured edge.</div>' : '') +
      (t.games < nL ? '<div class="n4">Two legs share a game: the app prices same-game legs its own way, usually a little under the product shown' + (t.war ? '; here they are joined at the tie between the two lines in the war machine\'s replays (×' + t.f.toFixed(2) + ' of the product)' : t.f < 1 ? '; two overs on one club carry the measured ×' + PROPS_PAIR_FACTOR.same_club_overs.toFixed(2) : '') + '.</div>' : '') +
      '<div class="n6">' + propsT3TakeBtn(t) + ' <button type="button" class="takebtn copy" data-t3copy="' + esc(t.id) + '" title="Copy this ticket as text, to key it into the app">Copy ticket</button></div></div></div>';
  }
  /* the pair's own panel (26 Oct 2026): the ticket's numbers as tiles, how the chance is made from the two legs and the
     measured factor, then each leg's numbers with a button to its own panel. Previous / Next walk the night's tickets */
  function propsPairMeasured(kind) {
    return kind === "cross" ? "Two players' props in one game landed almost as independence says on 2025-26 (both over the median 25.2% of pairs on opposite clubs and 23.7% on one club, against 25.0%), so the product carries ×1.00"
         : kind === "same_club_overs" ? "Two overs on one club landed together a shade less often than independence says on 2025-26 (23.7% of pairs against 25.0%), so the product carries ×0.95"
         : kind === "same_man_pts_tpm" ? "One man's points and threes land together far more often than independence says on 2025-26 (38.2% of pairs against 25%): the threes are points, so the product carries ×1.5"
         : "One man's two markets land together more often than independence says on 2025-26 (28 to 29% of pairs against 25%), his minutes carrying both, so the product carries ×1.15";
  }
  function propsPairDetailHtml(t) {
    var a = t.legs[0], b = t.legs[1], res = propsPairRes(t), ok = t.chance >= t.need, leg = propsPairLeg, pc = function (v) { return (v * 100).toFixed(1) + "%"; };
    var tile = function (k, v, s, cls) { return '<div class="pd-tile' + (cls ? ' ' + cls : '') + '"><div class="k">' + esc(k) + '</div><div class="v">' + v + '</div>' + (s ? '<div class="s">' + s + '</div>' : '') + '</div>'; };
    var h = '<div class="pd-band">Same-game pair · ' + esc(propsTakeWords(t)) + '</div>';
    h += '<h3>' + leg(a) + ' <span class="amp">+</span> ' + leg(b) + '</h3>';
    h += '<div class="pd-pick">both land ' + pc(t.chance) + (t.hon ? ' by the apps\' own prices, fair at ' + sgn(propsFairOf(t), 0) : '') + ' · pays ' + sgn(t.price, 0) + ' (' + t.dec.toFixed(2) + '×) needs ' + pc(t.need) + (res ? ' <span class="chip ' + res + '">' + esc(res.toUpperCase()) + '</span>' : '') + '</div>';
    var la = t.at ? t.at[0] : { line: +a.line, price: +a.price, chance: a.chance, same: true }, lb = t.at ? t.at[1] : { line: +b.line, price: +b.price, chance: b.chance, same: true }, appW = propsPairAppWords(t);
    h += '<div class="pd-sub">' + esc(t.game) + ' · ' + esc(gameDate(a.gdate)) + ' · ' + esc(propsPairKindWords(t.kind)) + (t.tie !== null && t.tie !== undefined ? ', joined at the replays\' tie: ×' + t.f.toFixed(2) + ' of the product' : ', measured ×' + t.f.toFixed(2)) + ' · ' + (t.app ? 'both ' + appW : t.split ? appW + ': ' + esc(a.book || "the book") + (b.book && b.book !== a.book ? ' and ' + esc(b.book) : '') : esc(a.book || "the book") + (b.book && b.book !== a.book ? ' and ' + esc(b.book) : '')) + '</div>';
    if ((propsPairTakeBtn(t, true) || "").length) h += '<div class="pd-take">' + propsPairTakeBtn(t, true) + '</div>';
    if (t.kept) h += '<p class="note pd-took">' + propsPairMarkedWords(t) + ' The ticket above is the one you marked, graded on its own lines; each leg\'s panel reads as the card stands now.</p>';
    var ca = propsLegCh(t, la), cb = propsLegCh(t, lb), napps = function (r, l) { var n = 0, bk = r.books || {}; Object.keys(bk).forEach(function (k) { var v = bk[k]; if (v && v[0] !== null && v[0] !== undefined && isFinite(+v[0]) && Math.abs(+v[0] - l.line) < 1e-9 && v[1] !== null && v[2] !== null && isFinite(+v[1]) && isFinite(+v[2])) n++; }); return n; };
    var byApps = function (r, l) { var n = napps(r, l); return n >= 2 ? "the middle of the " + n + " apps on that line" : n === 1 ? "the one app on that line" : "the carded book's prices"; };
    h += '<div class="pd-tiles">' +
      tile("Both land", pc(t.chance), (t.hon ? "by the apps' own prices, " : "") + (t.tie !== null && t.tie !== undefined ? "the two chances joined at the tie between the two lines in the replays (" + propsWarSgn(t.tie) + "): × " + t.f.toFixed(2) + " of the product" : "the two chances multiplied, × " + t.f.toFixed(2) + " measured, capped at the lesser leg")) +
      tile("Parlay price", sgn(t.price, 0), t.dec.toFixed(2) + "× the stake · needs " + pc(t.need)) +
      (t.hon ? (propsTakeOf(t) > 0.005 ? tile("The price takes", (propsTakeOf(t) * 100).toFixed(0) + "%", "of a unit staked, on average: one less " + pc(t.chance) + " × " + t.dec.toFixed(2) + " · fair at " + sgn(propsFairOf(t), 0), "bad")
                                        : tile("Fair at", sgn(propsFairOf(t), 0), "the price at which nothing is taken, by the apps' own numbers. The two prices multiplied are longer, but " + propsPairAppPrice(t.kind) + ": its own price decides")) +
               (t.sheet !== null && t.sheet !== undefined ? tile("By the sheet", pc(t.sheet), "the same two legs at the sheet's own chances: it chose them; the apps' number prices them") : "")
             : tile("Edge", sgn((t.chance - t.need) * 100, 1), "points of chance over the parlay price", ok ? "good" : "bad")) +
      tile("Leg 1", pc(ca), leg(a) + " at " + sgn(la.price, 0) + (la.same ? "" : " (" + esc(String(la.line)) + " there)") + (t.hon ? " · the sheet " + pc(la.chance) : "") + " · " + esc(a.band)) +
      tile("Leg 2", pc(cb), leg(b) + " at " + sgn(lb.price, 0) + (lb.same ? "" : " (" + esc(String(lb.line)) + " there)") + (t.hon ? " · the sheet " + pc(lb.chance) : "") + " · " + esc(b.band)) +
      '</div>';
    var raw = ca * cb * t.f, capped = t.chance < raw - 1e-9;
    h += '<h4>How the chance is made</h4><p class="pd-base">' +
         (t.hon ? leg(a) + ' lands <b>' + pc(ca) + '</b> by the apps\' own prices (' + byApps(a, la) + ', each with the vig out; the sheet reads it ' + pc(la.chance) + ') and ' + leg(b) + ' <b>' + pc(cb) + '</b> (' + byApps(b, lb) + '; the sheet ' + pc(lb.chance) + '). ' +
                  'From 29 Nov 2026 a ticket is priced at the apps\' number: on 30 graded nights a side landed as often as its own prices say with the vig out (every pick the apps made 60% or better: 62.5% said, 62.5% landed), where the sheet\'s chance on the pairs\' legs said 64.2% and 60.1% landed. The sheet still chooses the legs. '
                : leg(a) + ' lands <b>' + pc(la.chance) + '</b> by the sheet and ' + leg(b) + ' <b>' + pc(lb.chance) + '</b>, each the blended chance on its own panel. ') +
         (t.tie !== null && t.tie !== undefined
           ? 'The war machine replayed this game man by man and ' + esc(propsWarTieWords(a, b, t.tie)) + '. Joined at that tie (two bells tied there and cut at the two legs\' own chances: with no tie the product, with a full one the lesser leg) the two give <b>' + pc(t.chance) + '</b>, where the plain product is ' + pc(ca * cb) +
             (t.kind === "same_club_overs" ? ' (two overs on one club keep their measured ×' + PROPS_PAIR_FACTOR.same_club_overs.toFixed(2) + ' on top: the overs\' own lean, no tie)' : '') +
             '. Measured on 30 graded nights: of what the tie moves a pair off the product, the share that showed up in the results was 1.02 for two lines on one man, 0.93 for teammates and 1.22 for men of the two clubs (within the noise of 1 each), and the old fixed factor put one man\'s two lines at 37.2% where 32.1% landed'
           : propsPairMeasured(t.kind) + ': ' + pc(ca) + ' × ' + pc(cb) + ' × ' + t.f.toFixed(2) + ' = <b>' + pc(raw) + '</b>' + (capped ? ', capped at the lesser leg\'s ' + pc(t.chance) : '')) +
         '. The ticket pays the two prices multiplied, ' + decimalOf(la.price).toFixed(2) + ' × ' + decimalOf(lb.price).toFixed(2) + ' = ' + t.dec.toFixed(2) + '×, ' + sgn(t.price, 0) + ', which needs ' + pc(t.need) + ': ' +
         (t.hon ? (propsTakeOf(t) > 0.005 ? 'the price asks ' + ((t.need - t.chance) * 100).toFixed(1) + ' points more than the apps\' own numbers give, so it takes ' + (propsTakeOf(t) * 100).toFixed(0) + '% of a unit staked on average: a watch, not a measured edge. By the apps\' own numbers the pair is fair at ' + sgn(propsFairOf(t), 0) + ', and ' + propsPairAppPrice(t.kind)
                                             : 'by the two prices multiplied nothing is taken, but that is not the price the app pays: ' + propsPairAppPrice(t.kind) + '. By the apps\' own numbers the pair is fair at <b>' + sgn(propsFairOf(t), 0) + '</b>: at a shorter quote the app keeps the difference, and a price longer than the apps\' number was no bet on singles either (2,138 prices that beat the other apps\' number: 49.3% landed where 49.9% was asked). A watch, not a measured edge')
                : (ok ? 'the price agrees by ' + ((t.chance - t.need) * 100).toFixed(1) + ' points' : 'the price asks ' + ((t.need - t.chance) * 100).toFixed(1) + ' points more than the sheet gives')) +
         '. A pushed leg drops out of the ticket as the books do it; a lost leg loses it.' +
         (t.app ? ' Both legs are read at ' + esc(bookName(t.app)) + (la.same && lb.same ? ', at the carded lines' : ', the chance re-read at its line where it differs from the carded one') + ', so the ticket goes into one app as it reads here.' : t.split ? ' No single app posts both legs, so this ticket is the carded legs, one app each.' : '') + '</p>';
    /* the same ticket at each of the four apps (5 Nov 2026): both legs at that app's line and price, the chosen one marked */
    if ((a.gdate || "") >= PROPS_PAIR_APP_FROM) {
      var legAt = function (l) { return l ? esc(String(l.line)) + ' ' + sgn(l.price, 0) : '<span class="dim">—</span>'; };
      h += '<h4>The ticket at each app <span class="dim">· both legs in one app; ' + (t.hon ? 'the app whose two prices multiplied ask least against the apps\' own numbers is the one above, and its own same-game quote is what it pays' : 'the best edge is the one above') + '</span></h4><table class="form pd-apps"><thead><tr><th>App</th><th>Leg 1</th><th>Leg 2</th><th>Both land</th><th>Pays</th><th>Needs</th><th>' + (t.hon ? 'Lands less needs' : 'Edge') + '</th></tr></thead><tbody>' +
        PROPS_APPS.map(function (app) {
          var x = propsPairTicketAt(a, b, app), ch = app === t.app;
          if (!x) return '<tr><td>' + esc(bookName(app)) + '</td><td>' + legAt(propLegAt(a, app)) + '</td><td>' + legAt(propLegAt(b, app)) + '</td><td colspan="4" class="dim">does not post both legs</td></tr>';
          var hv = t.hon && propsPairHeavy(x);
          return '<tr' + (ch ? ' class="carded"' : '') + '><td>' + esc(bookName(app)) + (ch ? ' <span class="tag">chosen</span>' : hv ? ' <span class="tag" title="a side priced ' + PROPS_T3_HEAVY + ' or shorter landed 2 to 3 points under its own prices on 9,144 quotes, -10% a bet: an app where a leg is so priced is chosen only when every app is">a leg at ' + PROPS_T3_HEAVY + ' or shorter</span>' : '') + '</td><td>' + legAt(x.at[0]) + '</td><td>' + legAt(x.at[1]) + '</td><td>' + pc(x.chance) + '</td><td>' + sgn(x.price, 0) + '</td><td>' + pc(x.need) + '</td><td class="' + (x.chance >= x.need ? (t.hon ? '' : 'pos') : 'neg') + '">' + sgn((x.chance - x.need) * 100, 1) + '</td></tr>';   // no green on a ticket priced at the apps' own numbers: the two prices multiplied are not what an app pays on two legs of one game
        }).join('') + '</tbody></table>';
    }
    [a, b].forEach(function (r, i) {
      var lv = propsLeversLine(r), sl = propShopLine(r) || propSimLine(r), tally = propsLeverTally(r), tl = propsLogTally(r), ag = propShopAgrees(r) !== null ? propShopAgrees(r) : propSimAgrees(r);   // the books' consensus first (5 Nov 2026)
      h += '<div class="pd-leg"><h4>Leg ' + (i + 1) + ' <span class="dim">· ' + leg(r) + (r.pos ? ' · ' + esc(r.pos) : '') + (r.team ? ' ' + esc(r.team) : '') + (r.starter === true ? ' · starter' : r.starter === false ? ' · bench' : '') + '</span></h4>';
      h += '<div class="pd-tiles">' +
        tile("Chance", pc(r.chance), "the over " + pc(r.pm) + " by the model, " + pc(r.pb) + " by the book") +
        tile("Price", sgn(r.price, 0), "needs " + pc(r.need)) +
        tile("Edge", sgn(r.edge * 100, 1), esc(r.band), r.edge > 0 ? "good" : "bad") +
        tile("Projection", esc(String(r.proj)), "± " + esc(String(r.sd)) + " one sigma · line " + esc(String(r.line))) +
        tile("Minutes", esc(String(r.mins)), esc(String(r.rate36)) + " per 36") +
        (r.usg !== null && r.usg !== undefined ? tile("Usage", esc(String(r.usg)) + "%", "of his club's possessions") : "") +
        '</div>';
      h += '<p class="pd-base">' + (lv ? 'Moves it: ' + lv + (tally.n ? ' (' + esc(tally.words) + ')' : '') + '. ' : '') + (sl ? '<span class="' + (ag === true ? 'pos' : ag === false ? 'neg' : '') + '">' + sl + '</span>. ' : '') + (tl ? 'Last games' + tl + '.' : '') + '</p>';
      h += '<div class="row"><button type="button" class="btn" data-prop="' + r.id + '">Open this prop</button> ' + propTakeBtn(r) + '</div></div>';
    });
    h += '<p class="note">Two of the slate\'s calls as made, priced as one ticket at the two legs\' prices multiplied; the Same-game pairs tile in Is it working is the test, and a pair you mark grades under What you took.</p>';
    return h;
  }
  function openPairDetail(spec) {
    var p = String(spec).split("|"), a = propById(p[0]), b = propById(p[1]), dlg = $("propDetail"); if (!a || !b || !dlg) return;
    var t = propsPairKept(a, b) || propsPairBest(a, b, a.gdate); if (!t) return;   // a marked pair opens as it was marked
    propDetailId = String(t.id); propDetailKind = "pair";
    $("propDetailBody").innerHTML = propsPairDetailHtml(t);
    var i = pairsOrder.indexOf(propDetailId), nav = $("propDetailNav");
    if (nav) {
      nav.hidden = i < 0 || pairsOrder.length < 2;
      $("propDetailPos").textContent = i >= 0 ? (i + 1) + " of " + pairsOrder.length + " pairs" : "";
      $("propDetailPrev").disabled = i <= 0;
      $("propDetailNext").disabled = i < 0 || i >= pairsOrder.length - 1;
    }
    dlg.hidden = false; dlg.scrollTop = 0;
    document.body.classList.add("noscroll");
    if ($("propDetailClose")) $("propDetailClose").focus();
  }
  function refreshPropDetail() {
    var dlg = $("propDetail"); if (!dlg || dlg.hidden || !propDetailId) return;
    if (propDetailKind === "pair") { var p = propDetailId.split("|"), a = propById(p[0]), b = propById(p[1]), t = a && b ? (propsPairKept(a, b) || propsPairTicket(a, b)) : null; if (t) $("propDetailBody").innerHTML = propsPairDetailHtml(t); }
    else { var r = propById(propDetailId); if (r) $("propDetailBody").innerHTML = propsDetailHtml(r); }
  }
  var propsTableView = Object.assign({}, PROPS_VIEW_DEFAULT);
  try { var pv0 = JSON.parse(localStorage.getItem(PROPS_VIEW_KEY) || "null"); if (pv0 && typeof pv0 === "object") propsTableView = Object.assign({}, PROPS_VIEW_DEFAULT, pv0); } catch (e) {}
  function savePropsTableView() { try { localStorage.setItem(PROPS_VIEW_KEY, JSON.stringify(propsTableView)); } catch (e) {} }
  var PROPS_BAND_RANK = { "BET": 0, "LEAN": 1, "no edge": 2 };
  var PROPS_SORT_COLS = [["game", "Game"], ["name", "Player"], ["mk", "Market"], ["line", "Line"], ["side", "Pick"], ["chance", "Chance"], ["price", "Price"], ["need", "Needs"], ["edge", "Edge"], ["proj", "Proj"], ["band", "Band"], ["result", "Result"], ["agree", "Levers"], ["sim", "Sim"], ["usage", "Usage"], ["spike", "Spike"]];   // Spike (9 Nov 2026, the user: "a filter on the every props on the date section to find the players with minute spikes")
  /* the levers' tally (26 Oct 2026, the user: "find props like this one, where What moves it shows multiple green bars
     pointing toward the pick"): how many of the factors push toward the pick's side and how many against, a push under
     0.05 in the stat's units counting as neither. A column to sort by, a filter, a tag on the card and the panel's heading */
  function propsLeverTally(r) {
    var toward = 0, against = 0;
    if (propHas(r)) propsLevers(r).forEach(function (p) {   // the measured levers only (5 Nov 2026)
      if (Math.abs(+p.eff) < 0.05) return;
      if (propsLeverHelps(r, +p.eff)) toward++; else against++;
    });
    var n = toward + against;
    return { toward: toward, against: against, n: n, all: n >= 2 && against === 0, most: toward > against,
             text: n ? toward + "▲ " + against + "▼" : "", words: n ? toward + " of " + n + " lever" + (n === 1 ? "" : "s") + " toward the " + (r.side || "pick") + (against ? ", " + against + " against" : "") : "" };
  }
  function propsSortValue(r, key) {
    var has = propHas(r);
    switch (key) {
      case "agree": return has ? (function (t) { return t.n ? (t.toward - t.against) + t.toward / 10 : -50; })(propsLeverTally(r)) : -99;
      case "sim": return has ? (function (g) { return g === null ? -99 : g; })(propShopGap(r) !== null ? propShopGap(r) : propSimGap(r)) : -999;
      case "usage": return r.usg === null || r.usg === undefined ? -1 : +r.usg;
      case "spike": return (function (s) { return s === null ? -99 : s; })(propSpike(r));   // the minutes lever, his last five against his season, in the stat's units
      case "game": return r.game || "";
      case "name": return r.name || "";
      case "mk": return PROPS_LABEL[r.mk] || r.mk || "";
      case "line": return +r.line;
      case "side": return has ? (r.side || "") : "~";
      case "chance": return has ? +r.chance : -1;
      case "price": return has ? +r.price : -99999;
      case "need": return has ? +r.need : -1;
      case "edge": return has ? +r.edge : -9;
      case "proj": return has ? +r.proj : -1;
      case "band": return has ? (PROPS_BAND_RANK[r.band] !== undefined ? PROPS_BAND_RANK[r.band] : 3) : 4;
      case "result": return r.result || "~";
    }
    return 0;
  }
  function propsTableRows(rows) {
    var v = propsTableView, q = String(v.q || "").trim().toLowerCase();
    var list = rows.filter(function (r) {
      if (v.mk && r.mk !== v.mk) return false;
      if (v.band && (!propHas(r) || r.band !== v.band)) return false;
      if (v.side && (!propHas(r) || r.side !== v.side)) return false;
      if (v.agree) { var t = propsLeverTally(r); if (!propHas(r) || (v.agree === "all" ? !t.all : !t.most)) return false; }
      if (v.usage && propUsageBucket(r) !== v.usage) return false;
      if (v.role && !(v.role === "starter" ? r.starter === true : r.starter === false)) return false;
      if (v.sim) { var ag = propShopAgrees(r); if (ag === null) ag = propSimAgrees(r); if (ag === null || (v.sim === "yes" ? !ag : ag)) return false; }   // the books' consensus first (5 Nov 2026), the sim's read on older files
      if (v.taken && !r.take) return false;   // the props you marked (3 Nov 2026)
      if (v.tell) {   // the tells (9 Nov 2026): a minutes spike, a favourite's man, or the chips' colour on the pick
        var sp = propSpike(r), fv = propFav(r);
        if (v.tell === "spike" && !(sp !== null && sp >= 0.3)) return false;
        if (v.tell === "fav" && !(fv !== null && fv >= 5)) return false;
        if ((v.tell === "green" || v.tell === "red") && !propTellsFilter(r, v.tell)) return false;
      }
      if (q && String(r.name || "").toLowerCase().indexOf(q) < 0 && String(r.game || "").toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
    var byDefault = function (a, b) { return (a.game < b.game ? -1 : a.game > b.game ? 1 : 0) || ((propHas(b) ? b.edge : -9) - (propHas(a) ? a.edge : -9)) || String(a.name).localeCompare(String(b.name)); };
    if (v.sort === "default") return list.sort(byDefault);
    return list.sort(function (a, b) {
      var x = propsSortValue(a, v.sort), y = propsSortValue(b, v.sort), c = typeof x === "string" ? x.localeCompare(y) : (x - y);
      if (v.sort === "band") c = -c;   // the band's rank runs BET first; a "descending" band sort still reads BET at the top
      return (c * v.dir) || byDefault(a, b);
    });
  }
  /* the example (19 Oct 2026, the user: "put an example on the NBA props model
     like you did for the NBA"): one game's props computed at build time through
     the slate's own projection, previewed in the tab and never saved -- a real
     file, Clear this date or a sport button puts it away */
  var PROPS_EXAMPLE_GAMES = /*PROPS_EXAMPLE*/[];
  var propsPreview = null;
  function propsSource() { return propsPreview || props; }
  function saveProps() { tellPools = null; propsWarCache = null; propsPxRec = null; propsTrim(); try { localStorage.setItem(PROPS_KEY, JSON.stringify(props)); } catch (e) {} }
  function propsSay(msg) { var el = $("propsMsg"); if (!el) return; el.hidden = false; el.innerHTML = msg; }
  function propKey(r) { return (r.gdate || "") + "|" + r.pid + "|" + r.mk; }
  function propsDates() { var d = {}; propsSource().forEach(function (r) { if (r.gdate) d[r.gdate] = true; }); return Object.keys(d).sort(); }
  /* one row per player per market from a props file's games */
  function propsRowsFrom(d) {
    var rows = [];
    (d.games || []).forEach(function (g) {
      var first_ = rows.length;
      (g.props || []).forEach(function (x) {
        rows.push({ id: 0, gdate: d.date || "", game: g.away + " @ " + g.home, away: g.away, home: g.home, aab: g.aab, hab: g.hab, spread: g.spread, total: g.total, pace: g.pace,
                    pid: String(x.pid), name: x.name, team: x.team, opp: x.opp, athome: !!x.home, pos: x.pos || "", mk: x.mk, line: x.line, op: x.op, up: x.up, book: x.book, books: x.books || {},
                    proj: x.proj, sd: x.sd, pm: x.pm, pb: x.pb, p: x.p, push: x.push, side: x.side, chance: x.chance, price: x.price, need: x.need, edge: x.edge, band: x.band,
                    mins: x.mins, rate36: x.rate36, base: x.base, parts: x.parts || [], why: x.why || [], log: x.log || [], sim: x.sim || null,
                    mkt: x.mkt || null, cons: x.cons || null,   // the market on the game and the books' consensus (5 Nov 2026), in the simulation's place
                    form: x.form || null,   // his last three against the line (7 Nov 2026: the block was not copied off the file, so the line read the log and went with it when the night was trimmed)
                    med: x.med, usg: x.usg, sdf: x.sdf, starter: x.starter === undefined ? null : x.starter, start_src: x.start_src || null, gsim: propsGameSim(g.sim), fives: g.fives || null, actual: null, result: null,
                    mshort: x.mshort && x.mshort.how ? { how: String(x.mshort.how), min: (x.mshort.min || []).map(Number), mean: +x.mshort.mean, read: +x.mshort.read } : null,   // a short game the run set aside in his minutes (13 Nov 2026)
                    /* the levers as corrected on 13 Nov 2026 (the levers' audit): the run's mark on the row, his games in tonight's role when the
                       five is confirmed and the role is new, and what the lever on who is out read; the record splits its picks on the mark */
                    lv: isFinite(+x.lv) && +x.lv > 0 ? +x.lv : null,
                    ret: x.ret && +x.ret.missed > 0 && isFinite(+x.ret.f) ? { missed: +x.ret.missed, f: +x.ret.f, dmin: isFinite(+x.ret.dmin) ? +x.ret.dmin : null } : null,   // his first game back (the second pass)
                    mrole: x.mrole && x.mrole.how ? { how: String(x.mrole.how), games: +x.mrole.games || 0, starter: !!x.mrole.starter, mean: +x.mrole.mean, read: +x.mrole.read } : null,
                    /* the expected five as a role (21 Nov 2026): his games of any kind, the confirmed path's read, the share between them and the minutes it moved */
                    mix: x.mix && isFinite(+x.mix.dmin) && +x.mix.dmin !== 0 && isFinite(+x.mix.any) && isFinite(+x.mix.role) ? { w: isFinite(+x.mix.w) ? +x.mix.w : 0.5, any: +x.mix.any, role: +x.mix.role, dmin: +x.mix.dmin, games: +x.mix.games || 0, how: String(x.mix.how || "") } : null,
                    chg: x.chg ? { nw: x.chg["new"] === null || x.chg["new"] === undefined ? null : +x.chg["new"], back: x.chg.back === null || x.chg.back === undefined ? null : +x.chg.back, dmin: +x.chg.dmin || 0,
                                   lvl: x.chg.lvl === null || x.chg.lvl === undefined ? null : +x.chg.lvl, lg: x.chg.lg === null || x.chg.lg === undefined ? null : +x.chg.lg } : null,
                    /* what the men out carried (18 Nov 2026): what the lever added to his rate per 36, and the minutes newly out and back it read */
                    carry: x.carry && isFinite(+x.carry.drate36) && +x.carry.drate36 !== 0 ? { d36: +x.carry.drate36, mnew: isFinite(+x.carry.mnew) ? +x.carry.mnew : null, mback: isFinite(+x.carry.mback) ? +x.carry.mback : null } : null,
                    step: x.step && x.step.length ? x.step : null });   // who steps up (18 Nov 2026): his games with and without his club's scorers out, for the game's decision card
        var wr_ = propsWarRow(x.war);   // the war machine (28 Nov 2026): the replays' read of this prop, and his odds shape
        if (wr_) { rows[rows.length - 1].war = wr_; if (Array.isArray(x.wlad) && x.wlad.length) rows[rows.length - 1].wlad = x.wlad; }
      });
      var wg_ = propsWarBlock(g.war, d.generated);   // ... and the game's table of ties, on the first of its rows the replays read
      if (wg_) for (var wi_ = first_; wi_ < rows.length; wi_++) if (rows[wi_].war) { rows[wi_].wg = wg_; break; }
    });
    return rows;
  }
  function propsExample() {
    var doc = { format: "callsheet3.props", date: todayISO(), games: PROPS_EXAMPLE_GAMES };
    propsPreview = propsRowsFrom(doc).map(function (r, i) { r.id = 90001 + i; return r; });
    if ($("propsDate")) $("propsDate").value = doc.date;
    showProps(true);
    propsSay("<b>An example</b>, one game's props as a real file lists them, with the projection built the slate's way. Nothing here is saved or graded: load a real props file, press Clear this date or a sport button, and it goes.");
  }
  function propsCanon(s) { return String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); }
  /* the matchup and the fives on the prop (27 Oct 2026, the user: "a button to take me to the matchup for that game, or show the
     lineup for that team in the prop"): the NBA card's row for the prop's game, when the slate put it there, opens into the form
     from the panel or the card; the props file carries each club's starting five from RotoWire, shown on the panel with the man marked */
  function propsCardRow(r) {
    if (!r || typeof card === "undefined") return null;
    for (var i = 0; i < card.length; i++) {
      var x = card[i];
      if (x.sport === "NBA" && (x.gdate || "") === (r.gdate || "") && propsCanon(x.away) === propsCanon(r.away) && propsCanon(x.home) === propsCanon(r.home)) return x;
    }
    return null;
  }
  function propsGoBtn(r, big) {
    var row = propsCardRow(r);
    return '<button type="button" class="btn go' + (row ? '' : ' off') + '" data-pgo="' + r.id + '" title="' + (row ? 'Open ' + esc(r.game) + ' on the NBA card, into the form' : 'The NBA card has no row for ' + esc(r.game) + ' on ' + esc(gameDate(r.gdate)) + ': load the NBA slate for the date and Add the game') + '">' + (big ? 'Open the matchup on the NBA card' : 'Matchup') + '</button>';
  }
  function openPropMatchup(id) {
    var r = propById(id); if (!r) return;
    var row = propsCardRow(r);
    if (!row) { propsSay("The NBA card has no row for <b>" + esc(r.game) + "</b> on " + esc(gameDate(r.gdate)) + ": load the NBA slate for the date (Load slate) and Add the game, and the button opens it."); return; }
    closePropDetail(); showProps(false);
    if (typeof openRow === "function") openRow(row.id);
  }
  /* Kalshi is off the props (5 Nov 2026, the user: "remove the kalshi completely from the props"): the crowd's lines on the
     matchup and the player ladders rode on the cards, the panel and the strip from 4 Nov and came off; a row's kal field, where a
     file from the 4th still carries one, is ignored. The crowd stayed on the NBA card's matchup until 23 Nov 2026, when it came off there too */
  function propsFivesHtml(r) {
    var f = r.fives; if (!f || (!f.away && !f.home)) return '';
    var me = propsNameKey(r.name);
    var h = '<h4>The starting fives <span class="dim">· RotoWire\'s, as the props run read them; expected is the morning\'s lineup, confirmed the club\'s; shown, not scored</span></h4><div class="pd-fives">';
    [["away", r.away], ["home", r.home]].forEach(function (s) {
      var L = f[s[0]];
      h += '<div class="five">';
      if (!L) { h += '<p><b>' + esc(s[1]) + '</b> <span class="lbadge none">no lineup</span> <span class="dim">RotoWire had not posted this side at the run.</span></p></div>'; return; }
      var st = String(L.status || "").toLowerCase();
      h += '<p><b>' + esc(s[1]) + '</b> <span class="lbadge ' + (st === "confirmed" ? 'conf' : 'exp') + '">' + esc(st || 'lineup') + '</span></p><table class="form"><tbody>' +
        (L.five || []).map(function (p) { return '<tr' + (propsNameKey(p[1]) === me ? ' class="me"' : '') + '><td class="pos">' + esc(p[0] || '') + '</td><td>' + esc(p[1] || '') + (propsNameKey(p[1]) === me ? ' <span class="tag">this prop</span>' : '') + '</td></tr>'; }).join('') + '</tbody></table>';
      if ((L.maybe || []).length) h += '<p class="dim">May not play: ' + L.maybe.map(function (p) { return (p[0] ? esc(p[0]) + ' ' : '') + esc(p[1] || '') + (p[2] ? ' (' + esc(p[2]) + ')' : ''); }).join('; ') + '.</p>';
      h += '</div>';
    });
    return h + '</div>';
  }
  function propsNameKey(n) { return String(n || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z ]+/g, "").replace(/\b(jr|sr|ii|iii|iv)\b/g, "").replace(/\s+/g, " ").trim(); }
  function propHas(r) { return r.p !== null && r.p !== undefined; }
  /* the tab: the matchup columns go, the props section comes, the sport buttons read unpressed */
  function showProps(on) {
    propsView = !!on;
    if (!propsView) { propsPreview = null; closePropDetail(); }
    var cols = document.querySelector(".cols"); if (cols) cols.hidden = propsView;
    var v = $("propsView"); if (v) v.hidden = !propsView;
    var b = $("m-props"); if (b) b.setAttribute("aria-pressed", propsView ? "true" : "false");
    ["m-mlb", "m-nhl", "m-nba", "m-wnba"].forEach(function (id) { if (propsView && $(id)) $(id).setAttribute("aria-pressed", "false"); });
    if (!propsView && typeof sport === "string") { var sb = $("m-" + sport.toLowerCase()); if (sb) sb.setAttribute("aria-pressed", "true"); }
    if (propsView) { $("eyebrow").textContent = "NBA · player props"; renderProps(); }
    else if (typeof sport === "string") $("eyebrow").textContent = sport + " · every market on the game";
  }
  /* the file: one row per player per market per date; a row already graded is a record and stays */
  function applyProps(d, name) {
    if (!d || d.format !== "callsheet3.props" || !Array.isArray(d.games)) throw new Error("not a Super Model props file");
    var added = 0, replaced = 0, kept = 0, inPlay = 0, nextP = props.reduce(function (m, r) { return Math.max(m, r.id || 0); }, 0) + 1;
    var have = {}; props.forEach(function (r, i) { have[propKey(r)] = i; });
    propsPreview = null;
    var dates = {}; (d.games || []).forEach(function (g) { if (g.date) dates[g.date] = true; }); if (d.date) dates[d.date] = true;
    propsFreezeMarks(props.filter(function (r) { return dates[r.gdate || ""]; }));   // a mark that kept nothing keeps the bet as it reads before this file replaces it (12 Nov 2026)
    /* a game that had tipped when the file was written carries in-play lines (23 Oct 2026, the Bulls at the Bucks in the
       second half): its props are left out, so the calls made before tip stand. The run skips such games from today;
       this guards a file from an older run */
    var gen = String(d.generated || ""), startedGames = {};
    (d.games || []).forEach(function (g) { if (g.tip && gen && String(g.tip).slice(0, 19) <= gen.slice(0, 19)) startedGames[g.away + " @ " + g.home] = true; });
    propsRowsFrom(d).forEach(function (row) {
      if (startedGames[row.game]) { inPlay++; return; }
      var k = propKey(row), i = have[k];
      if (i !== undefined) { if (props[i].result) { kept++; return; } row.id = props[i].id; if (props[i].take) row.take = true; if (props[i].took) row.took = props[i].took; if (props[i].pairs) row.pairs = props[i].pairs; if (props[i].pairsAt) row.pairsAt = props[i].pairsAt; if (props[i].t3) row.t3 = props[i].t3; props[i] = row; replaced++; }   // the take and pair marks ride through a reload (26 Oct 2026), and the three-leg tickets kept on the row (11 Nov 2026)
      else { row.id = nextP++; have[k] = props.length; props.push(row); added++; }
    });
    saveProps();
    if ($("propsDate") && d.date) $("propsDate").value = d.date;
    showProps(true); renderCalib();
    /* a file that projects nothing (23 Oct 2026, the user's file of the 23rd: 712 props, every one "no history"):
       the run read no ledger, and the file says so from today; the message names the cause instead of leaving the cards empty */
    var incoming = propsRowsFrom(d), none = incoming.length && !incoming.some(propHas), lg = d.ledgers || null, warn = "";
    if (none) {
      var lastSeason = (lg && lg.last && lg.last.season) || "2025-26", lastFile = "nba-ledger-" + lastSeason.replace("-", "") + ".json";
      warn = " <b>None of the " + incoming.length + " props has a projection.</b>" +
             (lg ? " The run read " + (lg.this ? lg.this.games : 0) + " games of " + esc((lg.this || {}).season || "this season") + " and " + (lg.last ? lg.last.games : 0) + " of " + esc(lastSeason) +
                   (lg.folder ? " in " + esc(lg.folder) : "") + "." : "") +
             (!lg || (lg.last || {}).games === 0
               ? " <b>Last season's ledger, " + esc(lastFile) + ", was not read.</b> With a game or two this season nobody has the sixty minutes a projection needs, so every prop reads no history. Put that file back in the slate folder beside slate.py" +
                 ((lg && (lg.this || {}).games === 0) ? ", with this season's ledger beside it" : "") + ", run the props again from that folder, and load the new file; it replaces these."
               : "");
    }
    /* a file whose projections rest on this season alone (25 Oct 2026, the user's file of the 24th: 140 projected, 135 of them
       "no last season to blend", 263 with no side at all): the run read no last-season ledger, and nothing had said so */
    var withSide = incoming.filter(propHas), noHist = incoming.length - withSide.length,
        thin = withSide.filter(function (r) { return (r.why || []).some(function (w) { return /no last season to blend/.test(String(w)); }); }).length;
    if (!none && withSide.length && ((lg && lg.last && !lg.last.games) || (!lg && thin > withSide.length / 2))) {
      var lastSeason2 = (lg && lg.last && lg.last.season) || "2025-26";
      warn += " <b>Last season's ledger, nba-ledger-" + esc(lastSeason2.replace("-", "")) + ".json, was not read by this run:</b> " + thin + " of the " + withSide.length +
              " projections rest on this season's two or three games a player, and " + noHist + (noHist === 1 ? " prop has" : " props have") +
              " no history at all. " + (lg && lg.folder ? "The run was started in <b>" + esc(lg.folder) + "</b>: copy the file into that folder, beside slate.py" : "Put the file back beside slate.py") +
              ", run the props again before tip, and load the new file; it replaces these.";
    }
    propsSay("Props " + (name ? "<b>" + esc(name) + "</b> " : "") + "loaded: <b>" + added + "</b> new, " + replaced + " replaced, " + kept + " graded and left as " +
             (kept === 1 ? "it was" : "they were") + (inPlay ? ", <b>" + inPlay + "</b> on " + Object.keys(startedGames).length + " game" + (Object.keys(startedGames).length === 1 ? "" : "s") + " already under way left out (in-play lines; the calls made before tip stand)" : "") +
             ". A prop is the slate's call as made; the page does not rescore it." + warn);
    return { added: added, replaced: replaced, kept: kept };
  }
  /* the grade: the nba-grade file carries each game's box by ESPN id,
     [name, minutes, points, rebounds, assists, threes]; a player with a prop
     and no box line did not play, and the row is void, as the books void it */
  function propActual(r, box) {
    var b = box[r.pid]; if (!b) return null;
    var idx = { pts: 2, reb: 3, ast: 4, tpm: 5 }, v;
    if (PROPS_COMBO[r.mk]) {
      v = 0;
      for (var i = 0; i < PROPS_COMBO[r.mk].length; i++) { var c = b[idx[PROPS_COMBO[r.mk][i]]]; if (c === null || c === undefined) { v = null; break; } v += c; }
    } else v = b[idx[r.mk]];
    return (v === null || v === undefined) ? undefined : v;
  }
  var propsMinsFilled = 0;   // graded props whose minutes a second load of the night's grade file filled in (25 Oct 2026)
  function gradeProps(d) {
    if (!d || !Array.isArray(d.games)) return 0;
    var n = 0, filled = 0;
    /* the three-leg tickets as the tab lists them (11 Nov 2026), kept on the date's rows before the results land */
    var t3Dates = {}; d.games.forEach(function (g) { if (g.box) { var gd = g.gdate || d.date || ""; if (gd) t3Dates[gd] = true; } });
    Object.keys(t3Dates).forEach(function (gd) { tellPools = null; propsT3Freeze(gd); });
    d.games.forEach(function (g) {
      if (!g.box) return;
      props.forEach(function (r) {
        if ((r.gdate || "") !== (g.gdate || d.date || "")) return;
        if (propsCanon(r.away) !== propsCanon(g.away) || propsCanon(r.home) !== propsCanon(g.home)) return;
        var bl = g.box[r.pid] || [], mins = bl[1] === null || bl[1] === undefined ? null : bl[1];   // his minutes that night, for the panel's last-games row
        var what = bl[6] && typeof bl[6] === "object" && Array.isArray(bl[6][r.mk]) ? bl[6][r.mk] : null;   // what happened on his game, per market (27 Oct 2026)
        var tries = bl[7] && typeof bl[7] === "object" && typeof bl[7][r.mk] === "string" && bl[7][r.mk] ? bl[7][r.mk] : null;   // the tries behind it (7 Nov 2026)
        if (r.result) {
          /* graded already: the result stands, and only the minutes fill in when the row has none (25 Oct 2026, the user:
             "could the older graded props get their minutes filled in too?"): load the night's grade file again */
          if ((r.amin === null || r.amin === undefined) && mins !== null) { r.amin = mins; filled++; }
          if (!(r.awhat && r.awhat.length) && what && what.length) { r.awhat = what; filled++; }
          if (!r.atries && tries) { r.atries = tries; filled++; }
          return;
        }
        var v = propActual(r, g.box);
        if (v === undefined) return;
        r.amin = mins;
        if (what && what.length) r.awhat = what;
        if (tries) r.atries = tries;
        if (v === null) { r.result = "void"; r.actual = null; n++; return; }
        r.actual = v;
        r.result = !r.side ? "graded" : (v === r.line ? "push" : ((v > r.line) === (r.side === "OVER") ? "win" : "loss"));
        n++;
      });
    });
    propsMinsFilled = filled;
    if (n || filled) { saveProps(); renderProps(); }
    return n;
  }
  /* the record: every graded prop with a side, by market, by band, by side; says is the blended chance.
     propsRecordHtml() is the block on the card's "Is it working" section; propsRecordHtml(true) is the
     fuller one on the Props tab itself (22 Oct 2026, the user: "a section at the top similar to the
     'is this working' on the other models"): the bands as tiles, the edge the sheet claimed, the centre
     the chance was read around (the mean to 21 Oct, the median from 22 Oct), night by night, and
     says against does by the chance claimed */
  var PROPS_EDGE_BUCKETS = ["10+ points of edge", "6 to 10 points", "3 to 6 points", "under 3 points", "no edge"];
  var PROPS_CHANCE_BUCKETS = ["50 to 55%", "55 to 60%", "60 to 65%", "65% and up"];
  function propsEdgeBucket(r) { var e = (r.edge || 0) * 100; return e >= 10 ? PROPS_EDGE_BUCKETS[0] : e >= 6 ? PROPS_EDGE_BUCKETS[1] : e >= 3 ? PROPS_EDGE_BUCKETS[2] : e > 0 ? PROPS_EDGE_BUCKETS[3] : PROPS_EDGE_BUCKETS[4]; }
  function propsChanceBucket(r) { var c = (r.chance || 0) * 100; return c < 55 ? PROPS_CHANCE_BUCKETS[0] : c < 60 ? PROPS_CHANCE_BUCKETS[1] : c < 65 ? PROPS_CHANCE_BUCKETS[2] : PROPS_CHANCE_BUCKETS[3]; }
  function propsCentre(r) { return r.centre || ((r.why || []).some(function (w) { return /around the median/.test(String(w)); }) ? "median" : "mean"); }
  function propsRecordHtml(full) {
    var graded = props.filter(function (r) { return r.result && r.result !== "graded"; });
    if (!graded.length) return "";
    var mk = function () { return { n: 0, w: 0, l: 0, p: 0, v: 0, says: 0, units: 0 }; };
    var all = mk(), byMk = {}, byBand = {}, bySide = {}, byEdge = {}, byChance = {}, byDate = {}, byDateBet = {}, byDateTake = {}, byCentre = {}, byTake = mk();
    /* the same-game pairs' record (26 Oct 2026): each graded date's tickets as the night built them, a ticket won when both legs did */
    var byPair = mk(), byPairTake = mk(), pairDates = {}, byCons = { toward: mk(), against: mk() };   // the books' consensus's own line (5 Nov 2026): the picks it sided with and the ones it stood against, half a point or more
    var byForm = { toward: mk(), against: mk() };   // recent form's own line (5 Nov 2026): the picks his last three sided with (two of three or more) and the ones they stood against; shown, not scored
    /* two more lines that measure themselves (6 Nov 2026): a man on a club favoured by five or more (the favourite's players landed over 43%
       against the book's 49% on the first sixteen nights) and a man whose last five games' minutes ran above his season (a spike reverses);
       shown, not scored, by the side the sheet took. And the close (6 Nov 2026): how many picks beat it and the points of edge a pick, by band */
    var byFav = { UNDER: mk(), OVER: mk() }, bySpike = { UNDER: mk(), OVER: mk() }, byClose = { BET: [0, 0, 0.0], LEAN: [0, 0, 0.0], "no edge": [0, 0, 0.0] };
    var byPlus = mk(), byPlusSide = { UNDER: mk(), OVER: mk() };   // the pick at even money or better, as carded from the day the blend changed (12 Nov 2026): the chip's own pool
    var byRamp = mk();   // the sheet's under, BET or LEAN, on a man whose minutes are on the way back (13 Nov 2026): shown, not scored
    var byShort = { UNDER: mk(), OVER: mk() }, byShortAll = mk();   // the BET and LEAN picks on a man whose short game the run set aside in his minutes (13 Nov 2026): scored, so it measures itself
    var byMix = { UNDER: mk(), OVER: mk() }, byMixAll = mk(), mixMen = {};   // the BET and LEAN picks on a man whose minutes the expected five's mix moved (21 Nov 2026), and what each such man played against the read: scored, so it measures itself
    var byCarry = { up: mk(), down: mk(), "with": mk(), against: mk() }, byCarryAll = mk();   // the BET and LEAN picks whose projection the lever on what the men out carried moved 2% or more (18 Nov 2026): scored, so it measures itself
    /* the pick priced -110 to -101 from the day its over was left off the lists (15 Nov 2026): the overs left off, counted as the slate carded
       them so the rule measures itself, and the unders, which stay on the lists and are watched */
    var byCoin = { OVER: mk(), UNDER: mk() }, byCoinBand = { OVER: { BET: mk(), LEAN: mk() }, UNDER: { BET: mk(), LEAN: mk() } };
    var byLv = { BET: mk(), LEAN: mk() }, byLvSide = { UNDER: mk(), OVER: mk() }, byLvAll = mk();   // the picks made under the levers as corrected on 13 Nov 2026 (the run's mark on the row): their own pool, so the correction measures itself
    props.forEach(function (r) {
      var v = propClv(r); if (!v || !byClose[r.band]) return;
      byClose[r.band][0]++; if (v.clv > 0.0005) byClose[r.band][1]++; byClose[r.band][2] += v.clv;
    });
    graded.forEach(function (r) { if (r.gdate) pairDates[r.gdate] = true; });
    var pairSink = function (s) { return function (t) {
      var res = propsPairRes(t); if (!res) return;
      if (res === "push") { s.p++; return; }
      s.n++; s.says += t.chance;
      if (res === "win") { s.w++; s.units += propsPairUnits(t, res); } else { s.l++; s.units -= 1; }
    }; };
    var byPairWar = mk();   // the same-game pairs joined at the replays' tie (28 Nov 2026): scored, so the tile measures them
    var byPairHon = mk();   // the same-game pairs priced at the apps' own number (29 Nov 2026): a watch list, and this is its test
    var byPairHonMan = mk();   // one man's two markets among them: an app pays those well under the two prices multiplied, so their units flatter them
    Object.keys(pairDates).forEach(function (d) { propsPairs(d, props).forEach(function (t) { pairSink(byPair)(t); if (t.tie !== null && t.tie !== undefined) pairSink(byPairWar)(t); if (t.hon) { pairSink(byPairHon)(t); if (propsPairOneMan(t.kind)) pairSink(byPairHonMan)(t); } }); pairTakesOn(d).forEach(pairSink(byPairTake)); });
    /* the replays' chance beside the bell curve's on every graded prop that carries it (28 Nov 2026; shown, not scored): each one's
       Brier, and where the two sit on opposite sides of even money, the replays' side */
    var byWar = { n: 0, bw: 0, bc: 0, w: 0, l: 0 };
    graded.forEach(function (r) {
      if (!r.war || (r.result !== "win" && r.result !== "loss") || !isFinite(+r.pm)) return;
      var y = (r.result === "win") === (r.side === "OVER") ? 1 : 0, c = propsWarCurve(r), p = +r.war.p;
      byWar.n++; byWar.bw += (p - y) * (p - y); byWar.bc += (c - y) * (c - y);
      if ((p - 0.5) * (c - 0.5) < 0) { if ((p > 0.5) === (y === 1)) byWar.w++; else byWar.l++; }
    });
    var dec = function (price) { return price > 0 ? 1 + price / 100 : 1 + 100 / (-price); };
    graded.forEach(function (r) {
      var d = r.gdate || "?";
      var sinks = [all, byMk[r.mk] || (byMk[r.mk] = mk()), byBand[r.band] || (byBand[r.band] = mk()), bySide[r.side] || (bySide[r.side] = mk()),
                   byEdge[propsEdgeBucket(r)] || (byEdge[propsEdgeBucket(r)] = mk()), byChance[propsChanceBucket(r)] || (byChance[propsChanceBucket(r)] = mk()),
                   byDate[d] || (byDate[d] = mk()), byCentre[propsCentre(r)] || (byCentre[propsCentre(r)] = mk())];
      if (r.band === "BET") sinks.push(byDateBet[d] || (byDateBet[d] = mk()));
      if (r.take) {   // the props marked as taken (26 Oct 2026), and by night (3 Nov 2026), each as it was marked (12 Nov 2026): its own line, side, price and chance
        var tv = propTook(r);
        [byTake, byDateTake[d] || (byDateTake[d] = mk())].forEach(function (s) {
          if (tv.result === "void") { s.v++; return; }
          if (tv.result === "push") { s.p++; return; }
          if (tv.result !== "win" && tv.result !== "loss") return;
          s.n++; s.says += tv.chance;
          if (tv.result === "win") { s.w++; s.units += dec(tv.price) - 1; } else { s.l++; s.units -= 1; }
        });
      }
      var cg = propShopGap(r); if (cg !== null && Math.abs(cg) >= 0.5) sinks.push(cg > 0 ? byCons.toward : byCons.against);
      var fa = propFormAgrees(r); if (fa !== null) sinks.push(fa ? byForm.toward : byForm.against);
      var fav = propFav(r);   // the same predicates as the cards' tells (7 Nov 2026), so the tile and the chip never disagree
      if (fav !== null && fav >= 5 && byFav[r.side]) sinks.push(byFav[r.side]);
      var spk = propSpike(r);
      if (spk !== null && spk >= 0.3 && bySpike[r.side]) sinks.push(bySpike[r.side]);
      if ((r.band === "BET" || r.band === "LEAN") && isFinite(+r.price) && +r.price >= PROPS_PLUS && d >= PROPS_BLEND_FROM) { sinks.push(byPlus); if (byPlusSide[r.side]) sinks.push(byPlusSide[r.side]); }
      if ((r.band === "BET" || r.band === "LEAN") && propRampUnder(r)) sinks.push(byRamp);
      if ((r.band === "BET" || r.band === "LEAN") && r.mshort && r.mshort.how) { sinks.push(byShortAll); if (byShort[r.side]) sinks.push(byShort[r.side]); }
      if ((r.band === "BET" || r.band === "LEAN") && r.lv >= 2) { sinks.push(byLvAll); sinks.push(byLv[r.band]); if (byLvSide[r.side]) sinks.push(byLvSide[r.side]); }
      if (r.mix && isFinite(+r.mix.dmin) && +r.mix.dmin) {
        if (r.band === "BET" || r.band === "LEAN") { sinks.push(byMixAll); if (byMix[r.side]) sinks.push(byMix[r.side]); }
        if (r.result && r.result !== "void" && isFinite(+r.amin) && r.amin !== null && isFinite(+r.mins)) mixMen[r.gdate + "|" + r.pid] = [+r.amin - +r.mins, +r.mix.dmin];   // a man once a night
      }
      var cmv = propCarryMove(r);
      if ((r.band === "BET" || r.band === "LEAN") && cmv !== null && Math.abs(cmv) >= PROPS_CARRY_SHOW - 1e-9) { sinks.push(byCarryAll); sinks.push(cmv > 0 ? byCarry.up : byCarry.down); sinks.push((cmv > 0) === (r.side === "OVER") ? byCarry["with"] : byCarry.against); }
      if ((r.band === "BET" || r.band === "LEAN") && byCoin[r.side] && d >= PROPS_COIN.from && propCoinPrice(r.price)) { sinks.push(byCoin[r.side]); sinks.push(byCoinBand[r.side][r.band]); }
      sinks.forEach(function (s) {
        if (r.result === "void") { s.v++; return; }
        if (r.result === "push") { s.p++; return; }
        s.n++; s.says += r.chance;
        if (r.result === "win") { s.w++; s.units += dec(r.price) - 1; } else { s.l++; s.units -= 1; }
      });
    });
    /* one bet a man a night (10 Nov 2026): a man's BETs on a night land or miss together, so the band is also read with one bet
       a man a night, the one with the most edge; and of those the over on a favourite's man on its own, the slice the cards
       flag red, so the question keeps its honest sample */
    var byBetOne = mk(), byBetOneFav = mk(), byBetOneRest = mk(), oneKey = {};
    graded.forEach(function (r) {
      if (r.band !== "BET" || !propHas(r)) return;
      var k = (r.gdate || "?") + "|" + r.pid;
      if (!oneKey[k] || +r.edge > +oneKey[k].edge) oneKey[k] = r;
    });
    Object.keys(oneKey).forEach(function (k) {
      var r = oneKey[k], fv1 = propFav(r), favOver = r.side === "OVER" && fv1 !== null && fv1 >= 5;
      [byBetOne, favOver ? byBetOneFav : byBetOneRest].forEach(function (s) {
        if (r.result === "void") { s.v++; return; }
        if (r.result === "push") { s.p++; return; }
        s.n++; s.says += r.chance;
        if (r.result === "win") { s.w++; s.units += dec(r.price) - 1; } else { s.l++; s.units -= 1; }
      });
    });
    /* the three-leg tickets (11 Nov 2026): the list frozen when each date was graded, and the ones marked as taken */
    var byT3 = { 2: mk(), 3: mk() }, byT3Take = { 2: mk(), 3: mk() }, byT3C = { 2: mk(), 3: mk() };   // byT3C: the best-chance list kept at grading (12 Nov 2026)
    var byT3Cap = { 2: mk(), 3: mk() }, byT3CCap = { 2: mk(), 3: mk() };   // the lists kept from the day a leg priced -200 or shorter was left out (15 Nov 2026)
    var byT3Hon = { 2: mk(), 3: mk() };   // the tickets kept from the night they were priced at the apps' own number (29 Nov 2026), either list, a ticket once
    propsT3Stored().forEach(function (t) {
      var res3 = propsT3Res(t); if (!res3 || res3 === "void") return;
      var capped = (t.gdate || "") >= PROPS_T3_HEAVY_FROM;
      [t.spec.listed ? byT3[t.legs.length] : null, t.spec.take ? byT3Take[t.legs.length] : null, t.spec.c ? byT3C[t.legs.length] : null,
       capped && t.spec.listed ? byT3Cap[t.legs.length] : null, capped && t.spec.c ? byT3CCap[t.legs.length] : null,
       t.hon && (t.spec.listed || t.spec.c) ? byT3Hon[t.legs.length] : null].forEach(function (s) {
        if (!s) return;
        if (res3 === "push") { s.p++; return; }
        s.n++; s.says += t.chance;
        if (res3 === "win") { s.w++; s.units += propsT3Units(t, res3); } else { s.l++; s.units -= 1; }
      });
    });
    var rec = function (s) { return s.w + "-" + s.l + (s.p ? "-" + s.p : ""); };
    var t3CapNote = function (all, cap) {   // what the lists did before a leg priced -200 or shorter was left out, and since
      var bw = all.w - cap.w, bl = all.l - cap.l;
      return " · from 15 Nov 2026 no leg priced " + PROPS_T3_HEAVY + " or shorter and no over priced " + PROPS_COIN.lo + " to " + PROPS_COIN.hi + ": " + (cap.n ? rec(cap) + " " + sgn(cap.units, 1) + "u since" : "none graded since") + ", " + bw + "-" + bl + " before it";
    };
    var says = function (s) { return s.n ? (s.says / s.n * 100).toFixed(1) + "%" : "—"; };
    var does = function (s) { return s.n ? (s.w / s.n * 100).toFixed(1) + "%" : "—"; };
    var line = function (s) {
      if (!s.n) return "pushes only";
      return "says " + says(s) + " · does " + does(s) + " (±" + (100 / Math.sqrt(s.n) / 2).toFixed(1) + ") · " + sgn(s.units, 2) + "u";
    };
    /* the tab's tiles carry colour (22 Oct 2026, the user: "jazz that up with some colors"): the record
       green when the units are up and red when down, does marked against says the same way */
    var tile = function (label, s, parts) {
      var cls = full && s.n ? (s.units > 0 ? ' class="good"' : s.units < 0 ? ' class="bad"' : '') : '';
      var body = line(s);
      if (full && s.n) body = "says " + says(s) + ' · does <span class="does ' + (s.w / s.n >= s.says / s.n ? 'up' : 'down') + '">' + does(s) + '</span> (±' + (100 / Math.sqrt(s.n) / 2).toFixed(1) + ') · <span class="units">' + sgn(s.units, 2) + 'u</span>';
      return '<div' + cls + '><p class="k">' + esc(label) + '</p><p class="v">' + rec(s) + '</p><p class="s">' + body + (s.v ? ' · ' + s.v + ' void' : '') + '</p>' +
        (parts && parts.length ? '<p class="s sides">' + esc(parts.join(" · ")) + '</p>' : '') + '</div>';
    };
    var parts = [];
    ["OVER", "UNDER"].forEach(function (sd) { if (bySide[sd]) parts.push(sd.toLowerCase() + " " + rec(bySide[sd])); });
    ["BET", "LEAN", "no edge"].forEach(function (b) { if (byBand[b]) parts.push(b + " " + rec(byBand[b]) + (byBand[b].n ? " " + sgn(byBand[b].units, 1) + "u" : "")); });
    if (byBetOne.n || byBetOne.p) parts.push("BET, one a man a night " + rec(byBetOne) + (byBetOne.n ? " " + sgn(byBetOne.units, 1) + "u" : "") + " (the over on a favourite's man " + rec(byBetOneFav) + ")");
    if (byTake.n || byTake.p) parts.push("taken " + rec(byTake) + (byTake.n ? " " + sgn(byTake.units, 1) + "u" : ""));
    if (byPair.n || byPair.p) parts.push("same-game pairs " + rec(byPair) + (byPair.n ? " " + sgn(byPair.units, 1) + "u" : ""));
    if (byPairTake.n || byPairTake.p) parts.push("pairs taken " + rec(byPairTake) + (byPairTake.n ? " " + sgn(byPairTake.units, 1) + "u" : ""));
    [2, 3].forEach(function (k) { if (byT3[k].n || byT3[k].p) parts.push(propsT3Word(k) + "-leg tickets as listed " + rec(byT3[k]) + (byT3[k].n ? " " + sgn(byT3[k].units, 1) + "u" : "")); });
    [2, 3].forEach(function (k) { if (byT3C[k].n || byT3C[k].p) parts.push(propsT3Word(k) + "-leg tickets by best chance " + rec(byT3C[k]) + (byT3C[k].n ? " " + sgn(byT3C[k].units, 1) + "u" : "")); });
    [2, 3].forEach(function (k) { if (byT3Take[k].n || byT3Take[k].p) parts.push(propsT3Word(k) + "-leg tickets taken " + rec(byT3Take[k]) + (byT3Take[k].n ? " " + sgn(byT3Take[k].units, 1) + "u" : "")); });
    if (byPlus.n || byPlus.p) parts.push("picks at even money or better since " + propsBlendDay() + " " + rec(byPlus) + (byPlus.n ? " " + sgn(byPlus.units, 1) + "u" : ""));
    if (byRamp.n || byRamp.p) parts.push("unders on a man whose minutes are on the way back " + rec(byRamp) + (byRamp.n ? " " + sgn(byRamp.units, 1) + "u" : "") + " (shown, not scored)");
    if (byShortAll.n || byShortAll.p) parts.push("picks on a man with a short game set aside in his minutes " + rec(byShortAll) + (byShortAll.n ? " " + sgn(byShortAll.units, 1) + "u" : ""));
    if (byLvAll.n || byLvAll.p) parts.push("picks under the levers as corrected on 13 Nov 2026: the BET band " + rec(byLv.BET) + (byLv.BET.n ? " " + sgn(byLv.BET.units, 1) + "u" : "") + " · the leans " + rec(byLv.LEAN) + (byLv.LEAN.n ? " " + sgn(byLv.LEAN.units, 1) + "u" : ""));
    if (byCons.toward.n || byCons.against.n) parts.push("the books' consensus with the pick " + rec(byCons.toward) + (byCons.toward.n ? " " + sgn(byCons.toward.units, 1) + "u" : "") + " · against it " + rec(byCons.against) + (byCons.against.n ? " " + sgn(byCons.against.units, 1) + "u" : ""));
    if (byForm.toward.n || byForm.against.n) parts.push("his last three with the pick " + rec(byForm.toward) + (byForm.toward.n ? " " + sgn(byForm.toward.units, 1) + "u" : "") + " · against it " + rec(byForm.against) + (byForm.against.n ? " " + sgn(byForm.against.units, 1) + "u" : "") + " (shown, not scored)");
    if (byFav.UNDER.n || byFav.OVER.n) parts.push("a man on a club favoured by 5 or more: unders " + rec(byFav.UNDER) + (byFav.UNDER.n ? " " + sgn(byFav.UNDER.units, 1) + "u" : "") + " · overs " + rec(byFav.OVER) + (byFav.OVER.n ? " " + sgn(byFav.OVER.units, 1) + "u" : "") + " (shown, not scored)");
    if (bySpike.UNDER.n || bySpike.OVER.n) parts.push("a minutes spike (his last five above his season): unders " + rec(bySpike.UNDER) + (bySpike.UNDER.n ? " " + sgn(bySpike.UNDER.units, 1) + "u" : "") + " · overs " + rec(bySpike.OVER) + (bySpike.OVER.n ? " " + sgn(bySpike.OVER.units, 1) + "u" : "") + " (shown, not scored)" + (function (tp) { return "; the chip reads the BET and LEAN picks: the over off a favourite " + tp.spikeRest.OVER.w + "-" + tp.spikeRest.OVER.l + ", on one " + tp.spikeFav.OVER.w + "-" + tp.spikeFav.OVER.l; })(propsTellPools()));
    var closeN = byClose.BET[0] + byClose.LEAN[0] + byClose["no edge"][0];
    if (closeN) parts.push("against the close: BET beat it " + byClose.BET[1] + " of " + byClose.BET[0] + (byClose.BET[0] ? " (" + sgn(100 * byClose.BET[2] / byClose.BET[0], 1) + " pts a pick)" : "") + " · LEAN " + byClose.LEAN[1] + " of " + byClose.LEAN[0] + (byClose.LEAN[0] ? " (" + sgn(100 * byClose.LEAN[2] / byClose.LEAN[0], 1) + ")" : "") + " · no edge " + byClose["no edge"][1] + " of " + byClose["no edge"][0]);
    var markets = PROPS_ORDER.map(function (k) { return byMk[k] ? tile(PROPS_LABEL[k], byMk[k], []) : ""; }).join("");
    var verdict = 'The props are a priori: the pooled rules behind them were measured on last season\'s box scores. Read the BET band against the rest and <i>does</i> against <i>says</i>; under 100 graded props nothing here is a reading. ' +
                  'Measured on the first ten nights (30 Oct 2026, 4,321 graded props): the model\'s own lean added nothing to the book\'s price (the best weight on it was none; where it stood ten points from Pinnacle the outcome followed Pinnacle), the over\'s shade is real (the under landed 53.2% at prices saying 50.7%), and a starter\'s minutes follow the game script. From the 30th the sheet runs with the market as its spine (the model at a ninth, the over read 2.5 points lower) and the game script on starters\' minutes; the nights before carry the old weights. ' +
                  'From 2 Nov the over\'s shade is by market, measured on the 6,216 graded props of the first thirteen nights (1.5 points on rebounds, 4 on points, assists and threes, 5.5 on the combinations), in full at a coin-flip price and fading past it, and the bands follow it: replayed on those nights the BET and LEAN unders read 1,345-1,072 (+91 units) where the sheet as it stood had 477-414 (−9) and had left the money in no edge; every over at the carded price went 2,832-3,384 (−875). ' +
                  'From 5 Nov the shade is OFF and the model has a fifth of the say instead of a ninth: with the shade in, the book\'s price less the shade was the pick and the sheet called the under on four props in five from 30 Oct (on 4 Nov every BET and LEAN an under, 257-272, −50 units; the shade\'s BET band 83-85 over its life). Replayed on the 8,676 graded props of the fifteen nights to 4 Nov, the new blend\'s BET band read 146-106 (+10.6 units, 52-34 then 94-72 in the two halves, eight nights of fifteen up; 1,000 bootstrap draws of the nights put it above water 71% of the time) where a ninth with no shade left two BETs a night and the old 2.0 read 53% and −42; the LEAN band read 51.6% and is not an edge. The nights before carry their own weights; the record decides. ' +
                  'The same day three more levers were measured walk-forward, each fitted on the nights before and scored on the next, as pushes on the projection and as corrections on the book\'s chance, and none helped the bet: recent form (his last three against the line), the favourite\'s script (a club favoured by 5 to 10 lands over 43% against the book\'s 49%) and a shrink of the last five games\' minutes toward the season (a minutes spike reverses). Recent form rides on the cards and the panel as a line of its own, shown, not scored, with its record here; the other two are on record in CALLSHEET3.md. ' +
                  'On 7 Nov the record\'s own lines were read walk-forward as tells for the cards, each night reading the nights before it: a BET or LEAN pick with a green tell and no red did 52.3% against the band\'s 51.6% on 1,414 picks, and in the BET band 46% against 49%, because his last three flips from week to week; the favourite\'s over stayed at 42% after reading red on 232 picks and the minutes spike stayed green after reading green (59% on the under over 180 picks, 70% on the over over 33). Those two ride on the best cards as chips coloured live off these tiles on the pick\'s side, green where the slice has done at least what it claimed on 50 picks or more; the form stays a line. ' +
                  'On 10 Nov, the morning after Curry\'s four BETs lost as one in a 51-point win, the BET band is also read one bet a man a night (a man\'s BETs land or miss together, and the cards say so), and the favourite\'s over was measured as a rule two ways on the 11,528 graded props of twenty nights replayed under the current blend. Held out of the BET band, the overs on men favoured by five or more lost by cards (11-16) and broke even one a man a night (8-7), and holds chosen from the nights before alone did not help. As a correction on the book\'s chance (the over on such a man lands 5.4 points under the book\'s own number on 3,223 props, in both halves), half the gap changed nothing, and the whole gap put the BET band at three times its size and 87% unders for a gain inside the noise (above zero in 77% of 4,000 draws of the nights). Neither is scored; the red chip stays a tell and the one-a-man tile carries the favourite\'s over on its own line. ' +
                  'The same day the two chips were put head to head on the ten nights that keep the levers (7,207 graded props, replayed): the market prices a minutes spike (the over lands 1.5 points under the book\'s chance on a spike man not on a favourite, 6.3 under on a favourite\'s spike man, 5.9 under on a favourite\'s man with no spike), so the favourite is the larger of the two; read off every prop the spike\'s over was red on both sides of the split and neither colour, read from the nights before, called the night; read off the BET and LEAN picks the over on a spike man not on a favourite went 71-41 (six winning nights of eight, 47-23 after its own record read green) and on a favourite\'s man 24-38, swinging by the night. The spike\'s chip now reads the BET and LEAN picks, coloured off a favourite and plain on one.';
    if (!full) {
      var h = '<div class="subhead" data-sport="PROPS">NBA player props <span class="tag">' + graded.length + ' graded · the slate\'s call as made, at the price posted · says is the blended chance</span></div>';
      h += '<div class="calib" data-sport="PROPS">' + tile("Every prop with a side", all, parts) + markets + '</div>';
      h += '<div class="verdict">' + verdict + '</div>';
      return h;
    }
    var dates = Object.keys(byDate).sort();
    var h2 = '<div class="calib" data-sport="PROPS-TAB">' + tile("Every prop with a side", all, parts.slice(0, 2));
    ["BET", "LEAN", "no edge"].forEach(function (b) {
      if (byBand[b]) h2 += tile(b === "no edge" ? "No edge: the book's own side" : b + " band", byBand[b], []);
      if (b === "BET" && (byBetOne.n || byBetOne.p)) h2 += tile("BET band, one bet a man a night", byBetOne, ["the over on a favourite's man " + rec(byBetOneFav) + (byBetOneFav.n ? " " + sgn(byBetOneFav.units, 1) + "u" : "") + " · every other " + rec(byBetOneRest) + (byBetOneRest.n ? " " + sgn(byBetOneRest.units, 1) + "u" : "")]);
    });
    if (byTake.n || byTake.p) h2 += tile("Taken: the props you marked", byTake, []);
    /* the prices that beat the sharp book (30 Nov 2026): the list's own record from the night it began, and the same rule read off the nights before it */
    var pxRec = propsPriceRecord(), pxSharp = bookName(PROPS_PRICE.sharp), pxAny = Object.keys(pxRec.byDate).length > 0;
    if (pxRec.live.n || pxRec.live.p || pxRec.live.v) h2 += tile("Prices that beat the sharp book's number, from 30 Nov 2026 (to test)", pxRec.live, ["a price at one of your four apps that beat " + pxSharp + "'s two prices with the vig out by 1% of a unit or more, one a man a night, none priced " + PROPS_T3_HEAVY + " or shorter, at the price listed at the night's last run; says is " + pxSharp + "'s number" + (pxRec.live.n ? " · the edge alone says " + sgn(100 * pxRec.live.edge / pxRec.live.n, 1) + "% a bet" : "")]);
    if (pxRec.back.n || pxRec.back.p) h2 += tile("The same rule on the nights before it (replayed, for study)", pxRec.back, [pxRec.back.nights + " night" + (pxRec.back.nights === 1 ? "" : "s") + " that keep every app's prices" + (pxRec.back.n ? " · the edge alone says " + sgn(100 * pxRec.back.edge / pxRec.back.n, 1) + "% a bet" : "") + " · measured on 30 Nov 2026 at +7.8% a bet with a standard error of 3.9: a test, not a proof"]);
    if (byPair.n || byPair.p) h2 += tile("Same-game pairs, at the parlay price", byPair, []);
    if (byPairHon.n || byPairHon.p) h2 += tile("Same-game pairs at the apps' own numbers, from 29 Nov 2026 (a watch list)", byPairHon, ["each leg at the middle of the apps that post its line with the vig out, no leg priced " + PROPS_T3_HEAVY + " or shorter, the sheet choosing the legs; to 28 Nov the pairs as listed went " + PROPS_WATCH.pairs + ". Says against does on this tile is the test"].concat(byPairHonMan.n ? ["one man's two markets among them " + byPairHonMan.w + "-" + byPairHonMan.l + ", " + sgn(byPairHonMan.units, 2) + "u of the units: an app pays those well under the two prices multiplied, so their units flatter them"] : []));
    [2, 3].forEach(function (k) { if (byT3Hon[k].n || byT3Hon[k].p) h2 += tile(propsT3Word(k, true) + "-leg tickets at the apps' own numbers, from 29 Nov 2026 (a watch list)", byT3Hon[k], ["either list kept at grading, each ticket said at the apps' own numbers; to 28 Nov the kept tickets went " + PROPS_WATCH.tickets]); });
    if (byPairWar.n || byPairWar.p) h2 += tile("Same-game pairs joined at the war machine's tie (scored)", byPairWar, ["the pairs in games whose file carries the replays, at the parlay price: the two legs joined at how their lines moved together across the replays" + (byPairWar.n ? ", " + (100 * byPairWar.says / byPairWar.n).toFixed(1) + "% said on average and " + (100 * byPairWar.w / byPairWar.n).toFixed(1) + "% landed" : "") +
      " · measured on 30 graded nights before it scored: the tie's move off the plain product showed up in the results at 1.02 of its size for two lines on one man, 0.93 for teammates, 1.22 for men of the two clubs"]);
    if (byWar.n) h2 += '<div><p class="k">' + esc("The war machine: the replays' chance beside the bell curve's (shown, not scored)") + '</p><p class="v">' + byWar.n + ' prop' + (byWar.n === 1 ? '' : 's') + '</p><p class="s sides">' +
      esc("Brier, lower is better: the replays " + (byWar.bw / byWar.n).toFixed(4) + ", the bell curve " + (byWar.bc / byWar.n).toFixed(4) + " · where the two sit on opposite sides of even money, the replays' side " + byWar.w + "-" + byWar.l +
          " · on the 30 graded nights before it was shown the bell curve was a hair the better alone (0.2526 against the replays' 0.2531 on 20,061 props) and inside the card's blend with the book the two came out the same (0.2478 each), so the card's chance stays the blend it was") + '</p></div>';
    [2, 3].forEach(function (k) { if (byT3[k].n || byT3[k].p) h2 += tile(propsT3Word(k, true) + "-leg tickets as listed, to test", byT3[k], ["at the product of the " + propsT3Word(k) + " legs' prices; a void or pushed leg drops out" + t3CapNote(byT3[k], byT3Cap[k])]); });
    [2, 3].forEach(function (k) { if (byT3C[k].n || byT3C[k].p) h2 += tile(propsT3Word(k, true) + "-leg tickets by best chance, as listed, to test", byT3C[k], ["the " + propsT3Word(k) + " picks likeliest to land together, each on its own game, at the product of their prices; a void or pushed leg drops out" + t3CapNote(byT3C[k], byT3CCap[k])]); });
    [2, 3].forEach(function (k) { if (byT3Take[k].n || byT3Take[k].p) h2 += tile(propsT3Word(k, true) + "-leg tickets you took", byT3Take[k], []); });
    if (byPlus.n || byPlus.p) h2 += tile("The pick at even money or better, to test", byPlus, ["an edge on the card at a price of +100 or longer, as carded since " + propsBlendDay() + " (the blend as it stands): unders " + rec(byPlusSide.UNDER) + (byPlusSide.UNDER.n ? " " + sgn(byPlusSide.UNDER.units, 1) + "u" : "") + " · overs " + rec(byPlusSide.OVER) + (byPlusSide.OVER.n ? " " + sgn(byPlusSide.OVER.units, 1) + "u" : "") + " · replayed under this blend on fourteen nights it went 83-58 (shown, not scored)"]);
    if (byRamp.n || byRamp.p) h2 += tile("The under on a man whose minutes are on the way back (shown, not scored)", byRamp, ["a short game in his last five and his last two above them: the projection's minutes run low; counted from the nights whose logs the page holds · measured on fourteen nights before it, 14-32"]);
    if (byShortAll.n || byShortAll.p) h2 += tile("A short game set aside in his minutes (scored from 13 Nov 2026)", byShortAll, ["the BET and LEAN picks on a man whose short game the run left out of his minutes or counted only in part: unders " + rec(byShort.UNDER) + (byShort.UNDER.n ? " " + sgn(byShort.UNDER.units, 1) + "u" : "") + " · overs " + rec(byShort.OVER) + (byShort.OVER.n ? " " + sgn(byShort.OVER.units, 1) + "u" : "") + " · measured on four seasons of box scores: the minutes missed by 6.3 with the short game in, 5.6 with it set aside"]);
    if (byLvAll.n || byLvAll.p) h2 += tile("Picks under the levers as corrected (from 13 Nov 2026)", byLvAll, ["the BET band " + rec(byLv.BET) + (byLv.BET.n ? " " + sgn(byLv.BET.units, 1) + "u" : "") + " · the leans " + rec(byLv.LEAN) + (byLv.LEAN.n ? " " + sgn(byLv.LEAN.units, 1) + "u" : "") +
      " · unders " + rec(byLvSide.UNDER) + (byLvSide.UNDER.n ? " " + sgn(byLvSide.UNDER.units, 1) + "u" : "") + " · overs " + rec(byLvSide.OVER) + (byLvSide.OVER.n ? " " + sgn(byLvSide.OVER.units, 1) + "u" : "") +
      " · the sixteen nights before it, replayed with the ledgers in place: every pick with an edge 518-445 as the levers stand against 464-384 as they stood, the BET band 38-33 against 32-13 (71 and 45 picks: too few to tell apart, so this tile keeps the count)"]);
    var cu = function (x) { return rec(x) + (x.n ? " " + sgn(x.units, 1) + "u" : ""); };
    var mixKeys = Object.keys(mixMen), mixGap = mixKeys.length ? mixKeys.reduce(function (a, k) { return a + mixMen[k][0]; }, 0) / mixKeys.length : 0, mixOld = mixKeys.length ? mixKeys.reduce(function (a, k) { return a + mixMen[k][0] + mixMen[k][1]; }, 0) / mixKeys.length : 0;
    var mixNote = ["the BET and LEAN picks on a man RotoWire's expected five had starting in a role he had not had in all his last five, his minutes read half way to his games as a starter: unders " + cu(byMix.UNDER) + " · overs " + cu(byMix.OVER) +
      " · the minutes: " + (mixKeys.length ? mixKeys.length + " such m" + (mixKeys.length === 1 ? "an" : "en") + " played " + sgn(mixGap, 1) + " against the read, " + sgn(mixOld, 1) + " against the read without the mix" : "none graded yet") +
      " · measured on four seasons of box scores (2.4 over the old read, 0.2 with the mix) and replayed on the 24 graded nights (4.4 and 2.3 over 90 men, the miss 5.72 and 4.73)"];
    if (byMixAll.n || byMixAll.p) h2 += tile("The expected five as a role (scored from 21 Nov 2026)", byMixAll, mixNote);
    else if (mixKeys.length) h2 += '<div><p class="k">' + esc("The expected five as a role (scored from 21 Nov 2026)") + '</p><p class="v">no pick yet</p><p class="s sides">' + esc(mixNote.join(" · ")) + '</p></div>';   // the minutes are the measure: shown from the first such man graded, pick or no pick
    if (byCarryAll.n || byCarryAll.p) h2 += tile("What the men out carried, 2% or more on the read (scored from 18 Nov 2026)", byCarryAll, ["the BET and LEAN picks whose projection the lever moved 2% or more: lifted " + cu(byCarry.up) + " · cut " + cu(byCarry.down) +
      " · the pick on the lever's side " + cu(byCarry["with"]) + " · against it " + cu(byCarry.against) +
      " · measured on 36,502 man-games of two seasons (assists t 10, points t 8 and 11, rebounds t 5); replayed on 21 graded nights the 54 picks it dropped went 23-31 and the 83 it added 43-40"]);
    /* the pick priced -110 to -101 (15 Nov 2026): what the overs left off the lists did, and the unders, which stay on them */
    var coinBands = function (sd) { var b = byCoinBand[sd]; return "the BET band " + rec(b.BET) + (b.BET.n ? " " + sgn(b.BET.units, 1) + "u" : "") + " · the leans " + rec(b.LEAN) + (b.LEAN.n ? " " + sgn(b.LEAN.units, 1) + "u" : ""); };
    if (byCoin.OVER.n || byCoin.OVER.p) h2 += tile("The over priced " + PROPS_COIN.lo + " to " + PROPS_COIN.hi + ", left off the lists (from 15 Nov 2026)", byCoin.OVER,
      ["the BET and LEAN overs at that price as the slate carded them, not listed and not in a ticket: " + coinBands("OVER") + " · " + PROPS_COIN_WORDS + " (the price's own worst for the sheet: 124-122 at -115 to -111, 56-68 at +100 to +119), so this tile says whether leaving them off earns its place"]);
    if (byCoin.UNDER.n || byCoin.UNDER.p) h2 += tile("The under priced " + PROPS_COIN.lo + " to " + PROPS_COIN.hi + ", a watch (from 15 Nov 2026)", byCoin.UNDER,
      ["the BET and LEAN unders at that price, which stay on the lists: " + coinBands("UNDER") + " · with no model the under at such a price landed 51.5% on 25 nights where the price asks 51.6% and the sheet's own went 345-324 as carded, but replayed under the levers as they stand on the eighteen nights to 14 Nov they went 83-104, so this tile keeps the count before anything moves"]);
    if (byCons.toward.n || byCons.toward.p) h2 += tile("The books' consensus with the pick, half a point or more", byCons.toward, []);
    if (byCons.against.n || byCons.against.p) h2 += tile("The books' consensus against the pick", byCons.against, []);
    if (byForm.toward.n || byForm.toward.p) h2 += tile("His last three with the pick (shown, not scored)", byForm.toward, []);
    if (byForm.against.n || byForm.against.p) h2 += tile("His last three against the pick (shown, not scored)", byForm.against, []);
    if (byFav.UNDER.n || byFav.OVER.n) h2 += tile("A favourite's man (5+), the under (shown, not scored)", byFav.UNDER, []) + tile("A favourite's man (5+), the over", byFav.OVER, []);
    h2 += (function (tp) {   // home and road with no model (21 Nov 2026): the chip's own pools, every under of a class as a tile, the six classes under the first
      var V = tp.venue || {}, ok = function (c) { return V[c] && V[c].n >= PROPS_VENUE_MIN && V[c].d >= PROPS_VENUE_NIGHTS && V[c].se !== null; };
      var order = ["HF", "HD", "HI", "RF", "RD", "RI"].filter(ok); if (!order.length) return "";
      var pool = function (c) { var v = V[c]; return { n: v.n, w: v.n - v.y, l: v.y, p: 0, v: 0, says: v.n - v.f, units: v.uu }; };
      var one = function (c) { var v = V[c]; return PROPS_VENUE_WHO[c] + ": the over " + (100 * v.y / v.n).toFixed(1) + "% where the price says " + (100 * v.f / v.n).toFixed(1) + "% (" + sgn(100 * v.g, 1) + ", the error " + (100 * v.se).toFixed(1) + ", " + v.n + " props), every under " + sgn(100 * v.ru, 1) + "% a bet and every over " + sgn(100 * v.ro, 1) + "%"; };
      var note = "every graded prop with both prices and a spread, the fair chance the two prices with the hold taken out, the error by night; no model in it · " + order.map(one).join(" · ") +
        " · on 31 nights to 20 Nov 2026 a home favourite's man 4.8 under the price (the error 0.8) and a road dog's man 0.6 over it; the season has shown no home edge and the lines still carry one";
      var out = "";
      if (ok("HF")) out += tile("A home favourite's man (" + PROPS_VENUE_LINE + "+), every under with no model (shown, not scored)", pool("HF"), [note]);
      if (ok("RD")) out += tile("A road dog's man (" + PROPS_VENUE_LINE + "+), every under with no model (shown, not scored)", pool("RD"), ok("HF") ? [] : [note]);
      if (!ok("HF") && !ok("RD")) out += tile(PROPS_VENUE_WHO[order[0]].replace(/^a /, "A ") + ", every under with no model (shown, not scored)", pool(order[0]), [note]);
      return out;
    })(propsTellPools());
    if (bySpike.UNDER.n || bySpike.OVER.n) h2 += (function (tp) {   // the chip's own pools under each tile (10 Nov 2026), so the tile and the chip read the same numbers
      var sub = function (sd) { var a = tp.spikeRest[sd], b = tp.spikeFav[sd]; return ["the chip reads the BET and LEAN picks: not on a favourite " + a.w + "-" + a.l + (a.n ? " (" + (100 * a.w / a.n).toFixed(1) + "%)" : "") + " · on a favourite " + b.w + "-" + b.l + (b.n ? " (" + (100 * b.w / b.n).toFixed(1) + "%)" : "") + ", no colour"]; };
      return tile("A minutes spike, the under (shown, not scored)", bySpike.UNDER, sub("UNDER")) + tile("A minutes spike, the over", bySpike.OVER, sub("OVER"));
    })(propsTellPools());
    if (closeN) {
      var cb = byClose.BET, cl = byClose.LEAN, cn = byClose["no edge"], beat = cb[1] + cl[1] + cn[1], tot = cb[2] + cl[2] + cn[2];
      h2 += '<div' + (tot > 0 ? ' class="good"' : tot < 0 ? ' class="bad"' : '') + '><p class="k">Against the close · closing line value</p><p class="v">' + beat + ' of ' + closeN + '</p><p class="s">' + sgn(100 * tot / closeN, 1) + ' points of edge a pick kept against the close · BET ' + cb[1] + ' of ' + cb[0] + (cb[0] ? ' (' + sgn(100 * cb[2] / cb[0], 1) + ')' : '') + ' · LEAN ' + cl[1] + ' of ' + cl[0] + (cl[0] ? ' (' + sgn(100 * cl[2] / cl[0], 1) + ')' : '') + ' · no edge ' + cn[1] + ' of ' + cn[0] + '</p><p class="s sides">a pick beats the close when the market moved its way, in line or in price, read by the sheet\'s own blend at the closing line; a sheet that keeps beating the close has an edge the market agrees with</p></div>';
    }
    h2 += '</div>';
    h2 += '<div class="subhead">By market</div><div class="calib" data-sport="PROPS-MK">' + markets + '</div>';
    h2 += '<div class="subhead">By the edge the sheet claimed <span class="tag">the chance less what the price needs</span></div><div class="calib" data-sport="PROPS-EDGE">' +
          PROPS_EDGE_BUCKETS.map(function (b) { return byEdge[b] ? tile(b, byEdge[b], []) : ""; }).join("") + '</div>';
    h2 += '<div class="subhead">By the centre the chance was read around <span class="tag">the mean to 21 Oct 2026, the median from the 22nd: a box-score stat skews right</span></div><div class="calib" data-sport="PROPS-CENTRE">' +
          (byCentre.mean ? tile("Called at the mean, to 21 Oct", byCentre.mean, []) : "") + (byCentre.median ? tile("Called at the median, from 22 Oct", byCentre.median, []) : "") + '</div>';
    h2 += '<div class="subhead">Night by night <span class="tag">' + dates.length + ' night' + (dates.length === 1 ? '' : 's') + ' graded</span></div>' +
          '<table class="form" id="propsNights"><thead><tr><th>Night</th><th>Record</th><th>Says</th><th>Does</th><th>Units</th><th>BET band</th><th>You took</th>' + (pxAny ? '<th title="the prices that beat the sharp book\'s number that night, at the price listed: the list\'s own record from 30 Nov 2026, the same rule replayed before it">Sharp prices</th>' : '') + '</tr></thead><tbody>' +
          dates.slice().reverse().map(function (d) {
            var s = byDate[d], b = byDateBet[d], t = byDateTake[d];
            var up = s.n && s.w / s.n >= s.says / s.n;
            return '<tr><td>' + esc(gameDate(d)) + '</td><td class="' + (s.units >= 0 ? 'pos' : 'neg') + '">' + rec(s) + (s.v ? ' <span class="dim">' + s.v + ' void</span>' : '') + '</td><td>' + says(s) + '</td><td class="' + (up ? 'pos' : 'neg') + '">' + does(s) + '</td><td class="' + (s.units >= 0 ? 'pos' : 'neg') + '">' + sgn(s.units, 1) + 'u</td>' +
                   '<td class="' + (b ? (b.units >= 0 ? 'pos' : 'neg') : '') + '">' + (b ? rec(b) + ' ' + sgn(b.units, 1) + 'u' : '—') + '</td>' +
                   '<td class="' + (t && t.n ? (t.units >= 0 ? 'pos' : 'neg') : '') + '" title="' + (t && t.n ? 'the props you marked Taking that night: the sheet said ' + says(t) + ', ' + does(t) + ' landed' : 'no prop marked that night') + '">' + (t ? rec(t) + (t.n ? ' ' + sgn(t.units, 1) + 'u' : '') : '—') + '</td>' +
                   (pxAny ? (function (x) { return '<td class="' + (x && x.n ? (x.units >= 0 ? 'pos' : 'neg') : '') + '">' + (x ? rec(x) + (x.n ? ' ' + sgn(x.units, 1) + 'u' : '') + (propsPriceOn(d) ? '' : ' <span class="dim">replayed</span>') : '—') + '</td>'; })(pxRec.byDate[d]) : '') + '</tr>';
          }).join("") + '</tbody></table>';
    h2 += '<div class="subhead">Says against does, by the chance claimed <span class="tag">a calibrated sheet reads the same in both columns</span></div>' +
          '<table class="form" id="propsLadder"><thead><tr><th>Chance claimed</th><th>Props</th><th>Says</th><th>Does</th><th>±</th><th>Units</th></tr></thead><tbody>' +
          PROPS_CHANCE_BUCKETS.map(function (b) {
            var s = byChance[b]; if (!s || !s.n) return "";
            var up = s.w / s.n >= s.says / s.n;
            return '<tr><td>' + esc(b) + '</td><td>' + s.n + '</td><td>' + says(s) + '</td><td class="' + (up ? 'pos' : 'neg') + '">' + does(s) + '</td><td>' + (100 / Math.sqrt(s.n) / 2).toFixed(1) + '</td><td class="' + (s.units >= 0 ? 'pos' : 'neg') + '">' + sgn(s.units, 1) + 'u</td></tr>';
          }).join("") + '</tbody></table>';
    h2 += '<div class="verdict">' + verdict + ' The first two nights (829 props) were called at the mean and read 423-406, the sheet saying 55.7% and doing 51.0%; ' +
          're-scored at the median they read 452-377 with the say-so within a point of the done. The median tile is the one to read from here, on its own, once it has a hundred props.</div>';
    return h2;
  }
  function propResChip(r) {
    if (!r.result) return '';
    var cls = r.result === "win" ? "win" : r.result === "loss" ? "loss" : "push";
    return ' <span class="chip ' + cls + '">' + esc(r.result === "void" ? "VOID · did not play" : r.result.toUpperCase()) + (r.actual !== null && r.actual !== undefined ? " · " + r.actual : "") + '</span>';
  }
  /* the props you take (26 Oct 2026, the user: "a select or picked option for the props or bets I take, that way I
     can see on the page the ones I will place"): a Take button on every projected prop, on the best cards, the table
     and the panel; the mark is a flag on the row, kept with the props, carried through a reload of the night's file,
     listed under Taking on this tab and under Taking tonight on the day board, and graded on its own line in the
     record. A graded prop cannot be marked after the fact. Nothing here changes a chance or a band */
  function propTakeBtn(r, big, alt) {
    if (!propHas(r)) return "";
    if (r.result) return r.take ? ' <span class="chip taken">TAKEN</span>' : "";
    var px = r.take && r.took && r.took.px ? r.took : null;   // marked at a price that beat the sharp book (30 Nov 2026): the button says so on whichever card it sits
    return '<button type="button" class="takebtn' + (r.take ? ' on' : '') + (big ? ' big' : '') + '" data-ptake="' + r.id + '" title="' +
           (px ? 'Marked at the price: ' + esc(px.side) + ' ' + (+px.line) + ' at ' + esc(bookName(px.book)) + ' ' + sgn(+px.price, 0) + ': click to unmark it' : r.take ? 'Marked as a bet you are placing: click to unmark it' : 'Mark this prop as a bet you are placing') + '">' +
           (px ? '&#10003; Taking the price' : r.take ? '&#10003; Taking' : esc(alt || (big ? 'Take this prop' : 'Take'))) + '</button>';
  }
  function propTakeCard(r0) {   // the bet as it was marked; under it, where the card has moved since
    var r = propTook(r0._row || r0), b = r._row || r, t = b.took, when = t && t.at && typeof takeWhen === "function" ? takeWhen(t.at) : "";
    var px = !!r.px, sharp = bookName(PROPS_PRICE.sharp);   // a price that beat the sharp book (30 Nov 2026): its app, the sharp book's number, and whether the app's price has moved
    return '<div class="pk taking' + (px ? ' pxt' : '') + '" data-prop="' + r.id + '"><div class="n1">TAKING · NBA PROP · ' + (px ? 'PRICE at ' + esc(bookName(r.book)) : esc(r.band)) + (when ? ' · marked ' + esc(when) : '') + '</div>' +
      '<div class="n2">' + esc(r.name) + ' ' + esc(r.side) + ' ' + r.line + ' ' + esc(PROPS_LABEL[r.mk] || r.mk) + '</div>' +
      '<div class="n3">' + (r.chance * 100).toFixed(1) + '%' + (px ? ' by ' + esc(sharp) + '\'s number' : '') + ' · ' + sgn(r.price, 0) + ' needs ' + (r.need * 100).toFixed(1) + '%' + propResChip(r) + '</div>' +
      '<div class="n4">' + esc(r.game) + ' · ' + esc(px ? bookName(r.book) : r.book) + ' · projected ' + r.proj + '</div>' +
      (r.moved ? '<div class="n5 marked">' + (px ? 'The price has moved since you marked it: ' + esc(propPxMovedWords(r)) + '.' : 'The card has moved since you marked it: ' + esc(b.side) + ' ' + b.line + ' at ' + sgn(b.price, 0) + ' now (' + esc(b.band) + ').') + ' Your bet stays as marked.</div>' : '') +
      '<div class="n6">' + propTakeBtn(b) + '</div></div>';
  }
  function propTookWords(r) {   // on the prop's own panel: what was marked, and whether the card has moved from it
    if (!r.take || !r.took) return "";
    var v = propTook(r), t = r.took, when = t.at && typeof takeWhen === "function" ? takeWhen(t.at) : "", res = v.result && v.result !== "graded" ? v.result : "";
    if (v.px) return 'You marked <b>' + esc(v.side) + ' ' + v.line + '</b> at ' + sgn(v.price, 0) + ' at ' + esc(bookName(t.book)) + ' (' + (v.chance * 100).toFixed(1) + '% by ' + esc(bookName(PROPS_PRICE.sharp)) + '\'s number, a price that beat the sharp book)' + (when ? ' at ' + esc(when) : '') + '. ' +
           (v.moved ? 'The price has moved since: ' + esc(propPxMovedWords(v)) + '; your bet is listed and graded as you marked it' : 'The price reads the same now') + (res ? ': <b>' + esc(res === "void" ? "void, did not play" : res.toUpperCase()) + '</b>' : '') + '.';
    return 'You marked <b>' + esc(v.side) + ' ' + v.line + '</b> at ' + sgn(v.price, 0) + ' (' + (v.chance * 100).toFixed(1) + '%, ' + esc(v.band) + ')' + (when ? ' at ' + esc(when) : '') + '. ' +
           (v.moved ? 'The card has moved since and reads as above; your bet is listed and graded as you marked it' + (res ? ': <b>' + esc(res === "void" ? "void, did not play" : res.toUpperCase()) + '</b>' : '') + '.'
                    : 'The card reads the same now.');
  }
  function togglePropTake(id) {
    var r = propById(id); if (!r || !propHas(r)) return;
    if (r.result) { propsSay("<b>" + esc(r.name) + "</b> is graded: a prop is marked before the game, not after."); return; }
    r.take = !r.take;
    if (r.take) r.took = propTookSpec(r, new Date().toISOString()); else delete r.took;   // the mark keeps the bet as it reads now (12 Nov 2026)
    if (!propsPreview) saveProps();
    renderProps(); renderCalib(); if (typeof renderBoard === "function") renderBoard();
    refreshPropDetail();
  }
  /* the last games (20 Oct 2026, the user: "highlight their scored numbers so it's easy to see"):
     the stat of each game in its own mark, green over the prop's line, red under it, grey on it,
     and a tally at the end of how many of them cleared the number */
  function propsLogMark(v, line) {
    var val = (v === null || v === undefined || v === "") ? null : +v;
    var cls = val === null || line === null || line === undefined || isNaN(+line) ? "" : (val > +line ? " over" : val < +line ? " under" : " push");
    return '<b class="lg' + cls + '">' + (val === null ? "?" : esc(String(v))) + '</b>';
  }
  function propsLogTally(r) {
    var vals = (r.log || []).map(function (g) { return g[4]; }).filter(function (v) { return v !== null && v !== undefined && v !== "" && !isNaN(+v); });
    if (!vals.length || r.line === null || r.line === undefined || isNaN(+r.line)) return "";
    var over = vals.filter(function (v) { return +v > +r.line; }).length, push = vals.filter(function (v) { return +v === +r.line; }).length;
    return ' <span class="dim">(' + over + " of " + vals.length + " over " + r.line + (push ? ", " + push + " on it" : "") + ")</span>";
  }
  /* ---- the detail panel (21 Oct 2026, the user: "when I click one, could you have it open a
     page or something with the details of the prop instead of in the list below"): a best-prop
     card opens the prop on its own panel over the page, the numbers as tiles, the why as a
     list, the last games as a table with the marks, every book's line; a table row still folds
     its why open below it. Escape, the Close button or a click outside puts it away ---- */
  function propById(id) {
    var s = propsSource();
    for (var i = 0; i < s.length; i++) if (String(s[i].id) === String(id)) return s[i];
    return null;
  }
  /* what moves it (21 Oct 2026, the user: "highlight the areas of the prop bet that are helping
     with the prediction the most"): the slate writes each factor's push on the projection in the
     stat's units (parts: regulars out, their centre out on a big man's rebounds (28 Oct 2026),
     pace, the defence, the matchup, last season's prior, the minutes trend), each pointing at
     its why line. Ranked by size, largest first; a push toward the pick's side helps, away
     from it hurts */
  /* the levers that count (5 Nov 2026, the user: "keep the ones that matter and only have levers for measurable movement that
     helps make the prop bet more accurate"): the parts with a measured rule behind them, each moving the projection or the
     market's number (the regulars out, their centre out, the game script, pace, the defence by position, the books'
     consensus). Last season's prior and the minutes trend say what sits inside the start, and the matchup from the profiles
     measured null, so they stay off the list, the tally and the card, and read as a line of their own on the panel */
  var PROPS_LEVER_KEYS = { pull: 1, out: 1, ret: 1, stay: 1, oppc: 1, script: 1, top: 1, mix: 1, pace: 1, home: 1, dvp: 1, cons: 1 };   // 13 Nov 2026, the second pass: his season's minutes, his first games back, the top of the minutes and the league's home and road
  var PROPS_LEVER_WORDS = { pull: "his season's minutes", out: "the regulars out", ret: "his first games back", stay: "the bench confirmed", oppc: "their centre out", script: "the game script", top: "the top of the minutes", mix: "the expected five", pace: "pace", home: "home and road", dvp: "the defence" };
  function propsLevers(r) {
    return (r.parts || []).filter(function (p) { return p && isFinite(+p.eff) && PROPS_LEVER_KEYS[p.k]; }).slice().sort(function (a, b) { return Math.abs(b.eff) - Math.abs(a.eff); });
  }
  function propsInside(r) { return (r.parts || []).filter(function (p) { return p && isFinite(+p.eff) && !PROPS_LEVER_KEYS[p.k]; }); }
  function propsLeverHelps(r, eff) { return r.side === "UNDER" ? eff < 0 : eff > 0; }
  function propsLeversLine(r) {
    var lv = propsLevers(r).slice(0, 2);
    return lv.length ? lv.map(function (p) { return esc(p.t) + " " + sgn(+p.eff, 1); }).join(" · ") : "";
  }
  /* the simulation on the prop (26 Oct 2026, the user: "confirm the simulation is being run for the props as
     well, and attach the results to the player props when I select them to see what the simulation did in
     regards to how it was scored"): the props run plays each game the same 10,000 times as the slate, from
     the same profiles, and the file carries on every prop his club's points in those runs with the middle
     half, against the club's points a game by its ratings alone, the blowout and overtime chances and the
     game's possessions. What the SCORE takes from the simulation is the matchup lever (the club's efficiency
     into tonight's defence, from the same profiles, at the half weight that measured; none on rebounds), so
     that lever is the tile in colour; the sim's full-weight read of his number is beside the projection and
     the rest is shown, not scored */
  function propsSimHtml(r, tile) {
    var s = r.sim, lab = PROPS_LABEL[r.mk] || r.mk, club = r.team || "his club";
    var match = (r.parts || []).filter(function (p) { return p && p.k === "match" && isFinite(+p.eff); })[0] || null;
    var h = '<div class="pd-sim"><h4>Simulation' + (s ? ' <span class="dim">· ' + esc(r.game) + ' played ' + esc(Number(s.runs).toLocaleString()) + ' times</span>' : '') + '</h4>';
    if (!s) {
      h += '<p class="note">This file\'s run carried no simulation on the props' + (match ? ', though the matchup lever (' + sgn(+match.eff, 1) + ') came from its profiles' : '') +
           '. A props run with the current slate.py plays the game 10,000 times and attaches it here.</p></div>';
      return h;
    }
    var pc = function (v) { return (v * 100).toFixed(v * 100 >= 10 ? 0 : 1) + "%"; };
    var vsProj = s.read !== null && s.read !== undefined ? sgn(s.read - r.proj, 1) + " against the model's " + esc(String(r.proj)) : "no read";
    var mEff = match ? sgn(+match.eff, 1) : "0.0";
    var mSub = r.mk === "reb" ? "scored at no weight on rebounds (measured)" : match ? "the scored part, at half weight" + (propsLeverHelps(r, +match.eff) ? ", toward the " + esc(r.side) : ", against the " + esc(r.side)) : "no lever on this prop";
    h += '<div class="pd-simtiles">' +
      tile(esc(club) + " points", esc(String(s.team_pts)), "middle half " + esc(String(s.team_lo)) + "–" + esc(String(s.team_hi)) + (s.team_ppg ? " · " + esc(String(s.team_ppg)) + " a game by the ratings" : "")) +
      tile("Sim's read", s.read === null || s.read === undefined ? "–" : esc(String(s.read)), "his per 36 at his minutes × " + (s.ratio ? esc(s.ratio.toFixed(2)) : "–") + "; " + vsProj) +
      tile("Matchup lever", mEff, mSub, match && r.mk !== "reb" ? (propsLeverHelps(r, +match.eff) ? "good" : "bad") : "") +
      tile("Blowout", pc(s.blowout), "15 or more either way; shown, not scored") +
      tile("Overtime", pc(s.ot), "chance of extra minutes") +
      tile("Possessions", esc(String(s.poss)), "the game's pace in the runs") +
      '</div>';
    h += '<p class="pd-base">The slate played the game ' + esc(Number(s.runs).toLocaleString()) + ' times from the two clubs\' profiles (ratings, pace, shot mix, rest) and the injury report as it stood at the run' +
         (s.out ? ' (' + esc(club) + '\'s regulars out took ' + esc(Math.abs(+s.out).toFixed(1)) + ' per 100 off its offence)' : '') + '; a later run carries the later report. It puts ' + esc(club) + ' at <b>' + esc(String(s.team_pts)) +
         '</b> points, the middle half ' + esc(String(s.team_lo)) + ' to ' + esc(String(s.team_hi)) + (s.team_ppg ? ', against ' + esc(String(s.team_ppg)) + ' a game by the ratings alone' : '') +
         (s.ratio ? ', so the matchup is worth ×' + esc(s.ratio.toFixed(2)) + ' on the club\'s scoring' : '') + '. ' +
         (s.read !== null && s.read !== undefined ? 'Applied in full to his ' + esc(String(r.rate36)) + ' per 36 at ' + esc(String(r.mins)) + ' minutes, that reads <b>' + esc(String(s.read)) + '</b> ' + esc(lab) + ' against the model\'s ' + esc(String(r.proj)) + '. ' : '') +
         'What the score takes from the simulation is the <b>matchup lever</b>, ' + (r.mk === "reb" ? 'none on rebounds, where it measured nothing' : mEff + ' here, at half weight, the weight that measured against 2025-26\'s box scores (full weight counted the defence twice)') +
         '. The blowout chance (' + pc(s.blowout) + ') and overtime (' + pc(s.ot) + ') are shown, not scored: his minutes come from his own last games, and trimming them for a rout made the projection worse out of sample.</p></div>';
    return h;
  }
  /* the war machine on a prop's panel (28 Nov 2026): the replays' chance of the card's side beside the bell curve's, their spread,
     the game's overtime and blowout shares, and his odds shape. Shown, not scored: the card's chance is the blend it was */
  function propsWarCurve(r) { var push = +r.push || 0; return push < 1 ? +r.pm / (1 - push) : 0.5; }   // the bell curve's chance of the over, pushes out, as the blend reads it
  function propsWarHtml(r, tile) {
    var w = r.war; if (!w || !propHas(r)) return "";
    var e = propsWarGame(r), g = e ? e.g : null, lab = PROPS_LABEL[r.mk] || r.mk, pc = function (v) { return (v * 100).toFixed(1) + "%"; };
    var over = r.side !== "UNDER", mine = over ? w.p : 1 - w.p, curve = over ? propsWarCurve(r) : 1 - propsWarCurve(r), n = g && g.n ? g.n : 6000;
    var h = '<div class="pd-sim pd-war"><h4>The war machine <span class="dim">· ' + esc(r.game) + ' replayed man by man ' + esc(Number(n).toLocaleString()) + ' times · shown, not scored: the chance on this card is not changed</span></h4><div class="pd-simtiles">' +
      tile(esc(r.side || "OVER") + " " + esc(String(r.line)), pc(mine), "of the replays, their mean set on his projection of " + esc(String(r.proj)) + " · the bell curve says " + pc(curve)) +
      tile("His spread", esc(String(w.sd)), "across the replays · the curve's " + esc(String(r.sd)));
    if (g && g.ot !== null) h += tile("Overtime", pc(g.ot), "of the replays: five more minutes for the men who finish");
    if (g && g.gone !== null) h += tile("Gone by the fourth", pc(g.gone), "of the replays began the fourth 16 or more apart: the starters sit");
    h += '</div>';
    if (r.wlad && r.wlad.length) h += '<p class="pd-base pd-wlad">His odds shape by the replays: ' + r.wlad.map(function (x) { return '<b>' + esc(String(x[0])) + '+</b> ' + (100 * +x[1]).toFixed(0) + '%'; }).join(' · ') + ' ' + esc(lab) +
      '. These are the replays\' own chances at his projection: no book\'s price is in them, so set one against an alternate line\'s price before taking it.</p>';
    h += '<p class="pd-base">Each replay is one whole box score for both clubs on the book\'s spread and total: who scored each possession, who passed it, who took the miss, who was on the floor, with garbage time and overtime as they fall. His mean stays the projection above; what the replays add is the shape around it and how his line moves with every other line in the game, which is what joins a same-game pair. ' +
         'Measured on 30 graded nights (20,061 props) before it was shown: at the line the bell curve\'s chance was a hair the better of the two alone and the two came out the same inside the card\'s blend with the book (so the card keeps its blend), and away from the line the replays\' shape was the truer one.</p></div>';
    return h;
  }
  function propsDetailHtml(r) {
    var has = propHas(r), lab = PROPS_LABEL[r.mk] || r.mk;
    var tile = function (k, v, s, cls) { return '<div class="pd-tile' + (cls ? ' ' + cls : '') + '"><div class="k">' + esc(k) + '</div><div class="v">' + v + '</div>' + (s ? '<div class="s">' + s + '</div>' : '') + '</div>'; };
    var pxx = propPxOf(r);   // the price the list carries on this prop, said first (2 Dec 2026)
    var h = propPxBannerHtml(r, pxx) + '<div class="pd-band">' + esc(has ? r.band : "no projection") + (propHeld(r) ? ' · left off the lists' : '') + '</div>';
    h += '<h3>' + esc(r.name) + (r.pos ? ' <span class="tag">' + esc(r.pos) + '</span>' : '') + (r.team ? ' <span class="tag">' + esc(r.team) + '</span>' : '') +
         (r.starter === true ? ' <span class="tag role" title="' + esc(r.start_src || '') + '">starter</span>' : r.starter === false ? ' <span class="tag role" title="' + esc(r.start_src || '') + '">bench</span>' : '') + '</h3>';
    h += '<div class="pd-pick">' + (has ? esc(r.side) + ' ' : '') + esc(String(r.line)) + ' ' + esc(lab) + propResChip(r) + '</div>';
    h += '<div class="pd-sub">' + esc(r.game) + ' · ' + esc(gameDate(r.gdate)) + (r.opp ? ' · ' + (r.athome ? 'at home against ' : 'on the road at ') + esc(r.opp) : '') +
         ' · ' + esc(r.book || "the book") + ' ' + esc(String(r.line)) + ' (' + sgn(r.op, 0) + '/' + sgn(r.up, 0) + ')</div>';
    var sheetAlt = pxx ? "Take the sheet's " + r.side + " instead" : null;   // on a prop the list carries, the panel's own button says whose side it marks
    h += '<div class="pd-take pd-go">' + (has && (propTakeBtn(r, true, sheetAlt) || "").length ? propTakeBtn(r, true, sheetAlt) + ' ' : '') + propsGoBtn(r, true) + '</div>';
    if (propTookWords(r)) h += '<p class="note pd-took">' + propTookWords(r) + '</p>';
    if (r.trim) h += '<p class="note trimmed">The detail on this prop (the reasons, the last games, the levers, the simulation, the fives and what happened) was <b>trimmed from the save on ' + esc(gameDate(r.trim)) + '</b> to keep the backup small: the last seven nights on the tab stay whole, older nights keep the call, the price, the chance, the band, the result and every book\'s line.</p>';
    h += propPxPanelHtml(r);   // each of the four apps against the sharp book's number (30 Nov 2026): the price first, above the sheet's own read
    if (has) {
      if (propHeld(r)) h += '<p class="note pd-held">' + esc(propHeldLine(r)) + '</p>';   // the over priced -110 to -101 (15 Nov 2026): said first, and the BET's own lines stand down
      else {
        if (propBetWhy(r)) h += '<p class="note pd-betwhy">' + propBetWhy(r) + '</p>';
        if (propOneBetLine(r)) h += '<p class="note pd-onebet">' + propOneBetLine(r) + '</p>';
      }
      h += '<div class="pd-tiles">' +
        tile("Chance", (r.chance * 100).toFixed(1) + "%", "blended: the over is " + (r.pm * 100).toFixed(1) + "% by the model, " + (r.pb * 100).toFixed(1) + "% by the book") +
        tile("Price", sgn(r.price, 0), "needs " + (r.need * 100).toFixed(1) + "%") +
        tile("Edge", sgn(r.edge * 100, 1), "points of chance over the price", r.edge > 0 ? "good" : "bad") +
        tile("Projection", esc(String(r.proj)), "± " + esc(String(r.sd)) + " one sigma") +
        tile("Minutes", esc(String(r.mins)), "projected") +
        tile("Per 36", esc(String(r.rate36)), esc(lab) + " per 36 minutes") +
        (r.usg !== null && r.usg !== undefined ? tile("Usage", esc(String(r.usg)) + "%", "of his club's possessions while on; " + (r.starter === true ? "a starter" : r.starter === false ? "off the bench" : "role unknown") + (r.sdf && r.sdf !== 1 ? ", the miss read at " + esc(String(r.sdf)) + " sigmas (measured)" : "")) : "") +
        '</div>';
      h += propsWarHtml(r, tile);   // the war machine (28 Nov 2026): the replays' chance and his odds shape; shown, not scored
      if (propFormLine(r)) h += '<p class="note pd-form' + (propFormAgrees(r) === true ? ' pos' : propFormAgrees(r) === false ? ' neg' : '') + '">' + propFormLine(r) + ' <span class="dim">· shown, not scored: it did not help the bet as a lever walk-forward (5 Nov 2026), so it is measured on the record tile\'s own line</span></p>';
      if (propRampLine(r)) h += '<p class="note pd-ramp">' + esc(propRampLine(r)) + '</p>';
      if (propShortLine(r)) h += '<p class="note pd-msh">' + esc(propShortLine(r)) + '</p>';
      if (propRoleLine(r)) h += '<p class="note pd-mrole">' + esc(propRoleLine(r)) + '</p>';
      if (propMixLine(r)) h += '<p class="note pd-mmix">' + esc(propMixLine(r)) + '</p>';
      if (propBackLine(r)) h += '<p class="note pd-mret">' + esc(propBackLine(r)) + '</p>';
      if (propTellsLine(r)) h += '<p class="note pd-tells">' + propTellsLine(r) + ' <span class="dim">· the tells (7 Nov 2026), shown, not scored: the favourite\'s chip reads every graded pick on this side, the spike\'s chip the BET and LEAN picks on a spike man not on a favourite (10 Nov 2026: on a favourite\'s man the spike swings by the night and carries no colour), the even-money chip the BET and LEAN picks at +100 or longer since the blend changed on ' + propsBlendDay() + ' (12 Nov 2026: a test); green where the line has done at least what it claimed on ' + PROPS_TELL_MIN + ' picks or more, red where less. The home and road chip (21 Nov 2026) has no model in it: every graded prop where his club stands as tonight (at home or on the road, favoured by ' + PROPS_VENUE_LINE + ' or more, a dog by as much, or inside it), this side\'s rate against the fair chance of the two prices; green where the price has leaned against the other side by two errors or more and this side has paid, red where it has leaned against this side by as much, drawn from ' + PROPS_VENUE_MIN + ' graded props</span></p>';
      if (propBestAppLine(r)) h += '<p class="note pd-bestapp">' + propBestAppLine(r) + ' <span class="dim">· where to place it; the call and the grade stay at the carded book</span></p>';
      var clvP = propClv(r); if (clvP) h += '<p class="note pd-clv' + (clvP.clv > 0.0005 ? ' pos' : clvP.clv < -0.0005 ? ' neg' : '') + '">' + propClvLine(r) + ' <span class="dim">· the chance re-read at the closing line by the sheet\'s own blend, the need from the closing price</span></p>';
      /* the floors (26 Oct 2026): the number he clears 95, 90 and 80% of nights by the model, and his other markets' 95% floors tonight */
      var f95 = propFloor(r, 95), f90 = propFloor(r, 90), f80 = propFloor(r, 80);
      if (f95 || f90 || f80) {
        var mine = propsSource().filter(function (x) { return String(x.pid) === String(r.pid) && (x.gdate || "") === (r.gdate || "") && propHas(x) && !PROPS_COMBO[x.mk]; })
          .sort(function (a, b) { return ["pts", "reb", "ast", "tpm"].indexOf(a.mk) - ["pts", "reb", "ast", "tpm"].indexOf(b.mk); });
        var ladder = mine.map(function (x) { var f = propFloor(x, 95); return f ? f + "+ " + (PROPS_LABEL[x.mk] || x.mk) : null; }).filter(function (s) { return s; });
        h += '<h4>Floors <span class="dim">· the number he clears, by the model</span></h4><p class="pd-floors">' +
             (f95 ? '95% of nights: <b>' + f95 + '+</b>' : '') + (f90 ? ' · 90%: <b>' + f90 + '+</b>' : '') + (f80 ? ' · 80%: <b>' + f80 + '+</b>' : '') + ' ' + esc(lab) +
             (ladder.length >= 2 ? '. His 95% floors tonight: <b>' + ladder.join(', ') + '</b>' + (ladder.length >= 3 ? ' (one man\'s three 95% floors all cleared 96.5% of nights last season, his minutes carrying them together)' : '') : '') +
             '. Measured on 2025-26: the 95% floors cleared 97.5% of nights, the 90% 93%, the 80% 82%; posted as a whole number the 95% line cleared 98%. Honest to conservative, and priced by the book as an alternate line.</p>';
      }
    } else {
      h += '<p class="note">' + esc((r.why && r.why[0]) || "No projection on this prop.") + '</p>';
    }
    h += propsFivesHtml(r);
    var levers = has ? propsLevers(r) : [];
    /* the Why's marked lines (26 Oct 2026, the user: "are those the two biggest reasons for the pick?"; they had been the two
       biggest by size in either direction, so a pace lever against the over read as a reason for it): the two biggest levers
       toward the pick's side are bold, the biggest against it is tagged, a push under 0.05 in the stat's units counting as neither */
    var felt = levers.filter(function (p) { return Math.abs(+p.eff) >= 0.05; });
    var top = felt.filter(function (p) { return propsLeverHelps(r, +p.eff); }).slice(0, 2).map(function (p) { return +p.i; });
    var against = felt.filter(function (p) { return !propsLeverHelps(r, +p.eff); }).slice(0, 1).map(function (p) { return +p.i; });
    if (levers.length && r.base !== undefined && r.base !== null) {
      var maxE = Math.max.apply(null, levers.map(function (p) { return Math.abs(+p.eff); }).concat([0.01])), gap = r.proj - r.line;
      var tally = propsLeverTally(r), inside = propsInside(r), hasCons = levers.some(function (p) { return p.k === "cons"; });
      var onProj = ["pull", "out", "ret", "stay", "oppc", "script", "top", "mix", "pace", "home", "dvp"].filter(function (k) { return levers.some(function (p) { return p.k === k; }); }).map(function (k) { return PROPS_LEVER_WORDS[k]; });
      var onProjTxt = onProj.length ? onProj.slice(0, -1).join(', ') + (onProj.length > 1 ? ' and ' : '') + onProj[onProj.length - 1] + ' take it to' : 'nothing measured moves it from';
      h += '<h4>What moves it' + (tally.n ? ' <span class="dim">· ' + esc(tally.words) + '</span>' : '') + '</h4><p class="pd-base">Starts from <b>' + esc(String(r.base)) + '</b>, his ' + esc(String(r.rate36)) + ' per 36 at his minutes; ' + onProjTxt + ' <b>' + esc(String(r.proj)) +
           '</b>, ' + sgn(gap, 1) + ' against the line' + (hasCons ? '; the books\' consensus moves the market\'s number, not the projection' : '') + '. Green pushes toward the ' + esc(r.side || "pick") + ', red away from it: the measured levers only (5 Nov 2026).' +
           (inside.length ? ' Inside the start, not a lever: ' + inside.map(function (p) { return esc(p.t) + ' ' + sgn(+p.eff, 1); }).join(' · ') + '.' : '') + '</p>';
      h += '<div class="pd-levers">' + levers.map(function (p, i) {
        var helps = propsLeverHelps(r, +p.eff), w = Math.max(3, Math.round(Math.abs(+p.eff) / maxE * 100));
        return '<div class="lever' + (helps ? ' helps' : ' hurts') + (i === 0 ? ' top' : '') + '"><div class="lt">' + esc(p.t) + (i === 0 ? ' <span class="tag">biggest lever</span>' : '') + '</div>' +
               '<div class="lb"><span style="width:' + w + '%"></span></div><div class="lv">' + sgn(+p.eff, 1) + '</div></div>';
      }).join("") + '</div>';
    }
    if (has && !r.trim) h += (r.mkt || propCons(r)) ? propsMarketHtml(r, tile) : propsSimHtml(r, tile);   // the market in the simulation's place (5 Nov 2026); older files keep their sim block
    if (r.why && r.why.length) h += '<h4>Why' + (felt.length ? ' <span class="dim">· ' + (top.length ? 'the biggest reason' + (top.length > 1 ? 's' : '') + ' for the ' + esc(r.side || "pick") + ' in green' : 'no lever toward the ' + esc(r.side || "pick")) + (against.length ? (top.length ? ', ' : '; ') + 'the biggest against it in red' : '') + '</span>' : '') + '</h4><ul class="pd-why">' + r.why.map(function (w, i) {
      var rank = top.indexOf(i), cls = rank >= 0 ? ' class="lever-line"' : against.indexOf(i) >= 0 ? ' class="lever-against"' : '';
      return '<li' + cls + '>' + esc(w) + (rank >= 0 ? ' <span class="tag helps">the ' + (rank === 0 ? '' : 'second ') + 'biggest for the ' + esc(r.side || "pick") + '</span>' : '') +
             (against.indexOf(i) >= 0 ? ' <span class="tag hurts">the biggest against the ' + esc(r.side || "pick") + '</span>' : '') + '</li>';
    }).join("") + '</ul>';
    /* the game the prop was on joins the list once it is graded (25 Oct 2026, the user: "they only show the last
       date of 10/23 and not 10/24 for the props that were on yesterday"): the last games are the history the
       call was made from, as the file carried them, and the graded night goes under them with his minutes from
       the box line and the stat marked like the rest; a prop graded before the minutes were kept shows a dash */
    var played = !!(r.result && r.result !== "graded");
    if ((r.log && r.log.length) || played) {
      /* what happened (26 Oct 2026, the user, on P.J. Washington's panel: "on the last games, the ones that didn't cover, is there a
         way to put next to those losses what may have been the factor?"): the slate writes beside each game what the box says,
         the night's causes first (a regular back or out, a blowout, his role), then his minutes, shots and shooting against his
         season's, then overtime and the pace; the first is bold, red under the line and green over it. A file from before carries
         none, and the column stays away. The graded night's own line gets his minutes against the games above it */
      /* the tries (7 Nov 2026, the user: "how many attempts the player made at the 3's", "in the same section as what the box
         says happened", "highlight in yellow or purple"): the slate's seventh element on a game, and the grade file's eighth on
         the night's box line, his shots from the floor, from three and from the line with the market's own kind first and his
         usual at those minutes, in its own colour after the factors */
      var what = (r.log || []).some(function (g) { return (g[5] && g[5].length) || g[6]; }) || !!(r.awhat && r.awhat.length) || !!r.atries;
      var anyTries = (r.log || []).some(function (g) { return !!g[6]; }) || !!r.atries;
      var whatCell = function (f, v, t) {
        var tries = t ? '<span class="tries">' + esc(t) + '</span>' : '';
        if (!f || !f.length) return '<td class="pd-what">' + tries + '</td>';
        var side = v === null || v === undefined || r.line === null || r.line === undefined || isNaN(+r.line) ? "" : (+v > +r.line ? " over" : +v < +r.line ? " under" : "");
        return '<td class="pd-what"><b class="' + side.trim() + '">' + esc(f[0]) + '</b>' + (f.length > 1 ? ' · ' + f.slice(1).map(esc).join(' · ') : '') + (tries ? ' ' + tries : '') + '</td>';
      };
      var thisWhat = function () {
        if (r.awhat && r.awhat.length) return r.awhat;   // the grade file's own line for the night (27 Oct 2026)
        var mins = (r.log || []).map(function (g) { return +g[3]; }).filter(function (m) { return isFinite(m) && m > 0; });
        if (r.result === "void") return ["did not play"];
        if (!mins.length || r.amin === null || r.amin === undefined) return [];
        var avg = mins.reduce(function (a, b) { return a + b; }, 0) / mins.length, d = +r.amin - avg;
        return Math.abs(d) >= 4 ? [Math.round(+r.amin) + " min, " + Math.round(Math.abs(d)) + (d < 0 ? " under" : " over") + " his usual " + Math.round(avg)] : [];
      };
      h += '<h4>Last games' + propsLogTally(r) + (what ? ' <span class="dim">· what the box says happened, the biggest factor first' + (anyTries ? ', <span class="tries">the tries</span> in their own colour' : '') + '</span>' : '') + '</h4><table class="form pd-log"><thead><tr><th>Date</th><th>Opp</th><th>Min</th><th>' + esc(lab) + '</th>' + (what ? '<th>What happened</th>' : '') + '</tr></thead><tbody>' +
        (r.log || []).map(function (g) {
          return '<tr><td>' + esc(String(g[0] || "").slice(5)) + '</td><td>' + esc((g[2] ? "v " : "@ ") + (g[1] || "")) + '</td><td>' + esc(String(g[3] === null || g[3] === undefined ? "" : g[3])) + '</td><td>' + propsLogMark(g[4], r.line) + '</td>' + (what ? whatCell(g[5], g[4], g[6]) : '') + '</tr>';
        }).join("") +
        (played ? '<tr class="this"><td>' + esc(String(r.gdate || "").slice(5)) + '</td><td>' + esc((r.athome ? "v " : "@ ") + (r.opp || "")) + ' <span class="tag">this game</span></td><td>' +
                  esc(r.amin === null || r.amin === undefined ? "–" : String(r.amin)) + '</td><td>' + (r.result === "void" ? '<b class="lg">DNP</b>' : propsLogMark(r.actual, r.line)) + '</td>' + (what ? whatCell(thisWhat(), r.actual, r.atries) : '') + '</tr>' : '') +
        '</tbody></table>';
    }
    var bks = Object.keys(r.books || {});
    if (bks.length) {
      h += '<h4>Every book</h4><table class="form pd-books"><thead><tr><th>Book</th><th>Line</th><th>Over</th><th>Under</th></tr></thead><tbody>' + bks.map(function (b) {
        var x = r.books[b] || [];
        return '<tr' + (b === r.book ? ' class="carded"' : '') + '><td>' + esc(b) + (b === r.book ? ' <span class="tag">carded</span>' : '') + '</td><td>' + esc(String(x[0])) + '</td><td>' + (x[1] === null || x[1] === undefined ? "" : sgn(+x[1], 0)) + '</td><td>' + (x[2] === null || x[2] === undefined ? "" : sgn(+x[2], 0)) + '</td></tr>';
      }).join("") + '</tbody></table>';
    }
    h += '<p class="note">A prop is the slate\'s call as made at the price posted; the page does not rescore it, and the Props record tile is the test.</p>';
    return h;
  }
  /* a best-prop card or a row of the Every-prop table opens the panel (22 Oct 2026, the user:
     "the same for the entries on the list so they are easy to review"); Previous / Next and the
     arrow keys walk the table's order from there */
  function openPropDetail(id) {
    var r = propById(id), dlg = $("propDetail"); if (!r || !dlg) return;
    propDetailId = String(id); propDetailKind = "prop";
    $("propDetailBody").innerHTML = propsDetailHtml(r);
    var i = propsOrder.indexOf(propDetailId), nav = $("propDetailNav");
    if (nav) {
      nav.hidden = i < 0 || propsOrder.length < 2;
      $("propDetailPos").textContent = i >= 0 ? (i + 1) + " of " + propsOrder.length : "";
      $("propDetailPrev").disabled = i <= 0;
      $("propDetailNext").disabled = i < 0 || i >= propsOrder.length - 1;
    }
    dlg.hidden = false; dlg.scrollTop = 0;
    document.body.classList.add("noscroll");
    if ($("propDetailClose")) $("propDetailClose").focus();
  }
  function stepPropDetail(d) {
    var order = propDetailKind === "pair" ? pairsOrder : propsOrder, i = order.indexOf(propDetailId); if (i < 0) return;
    var j = i + d; if (j < 0 || j >= order.length) return;
    if (propDetailKind === "pair") openPairDetail(order[j]); else openPropDetail(order[j]);
  }
  function closePropDetail() {
    var dlg = $("propDetail"); if (!dlg) return;
    dlg.hidden = true; propDetailId = null; propDetailKind = "prop";
    document.body.classList.remove("noscroll");
  }
  function renderProps() {
    var v = $("propsView"); if (!v) return;
    tellPools = null;   // the tells read the record as it stands now
    propsPxRec = null;   // and the price list's record with them (30 Nov 2026)
    var dates = propsDates(), sel = $("propsDate");
    if (!sel.value || dates.indexOf(sel.value) < 0) sel.value = dates.length ? dates[dates.length - 1] : "";
    var date = sel.value;
    var rows = propsSource().filter(function (r) { return (r.gdate || "") === date; });
    if ($("propsCalib")) $("propsCalib").innerHTML = propsRecordHtml(true) || '<div class="verdict">Nothing graded yet. The morning\'s grade file (Grade NBA yesterday.bat, then Load slate) grades every prop with a side against the box score, and the record builds here: by band, by market, by the edge claimed, night by night, and says against does.</div>';
    $("propsCount").textContent =(propsPreview ? "EXAMPLE · " : "") + (rows.length ? rows.length + " props on " + gameDate(date) + " · " + dates.length + " date" + (dates.length === 1 ? "" : "s") + " kept"
                                              : (propsSource().length ? "no props on this date" : "no props loaded"));
    var resChip = propResChip;
    var tellMode = $("propsTells") ? $("propsTells").value : "";   // the tells filter (7 Nov 2026): a green tell and no red, or a red tell
    var picks = rows.filter(function (r) { return propHas(r) && r.edge > 0 && !propHeld(r) && propTellsFilter(r, tellMode); }).sort(function (a, b) { return b.edge - a.edge; });   // an over priced -110 to -101 is left off (15 Nov 2026)
    /* under the BETs (11 Nov 2026): three-leg tickets to test, from the overs or either side, in the LEANs' place; or the LEANs one by one */
    if ($("propsBelow") && $("propsBelow").value !== propsBelow) $("propsBelow").value = propsBelow;
    if ($("propsLegs") && $("propsLegs").value !== String(propsLegs)) $("propsLegs").value = String(propsLegs);
    var plusMode = propsBelow === "plus", plusPicks = [];   // the pick at even money or better, one by one (12 Nov 2026)
    var t3Mode = (propsBelow === "leans" || plusMode) ? "" : propsBelow, t3List = t3Mode ? propsTrebles(date, rows, t3Mode, propsLegs) : [], nBetCards = picks.filter(function (r) { return r.band === "BET"; }).length;
    if (t3Mode) picks = picks.filter(function (r) { return r.band === "BET"; });
    if (plusMode) { plusPicks = picks.filter(function (r) { return r.band !== "BET" && propIsPlus(r); }); picks = picks.filter(function (r) { return r.band === "BET"; }).slice(0, 12).concat(plusPicks); }
    var plusNone = plusMode && !plusPicks.length && rows.length ? '<div class="pk-divider plusd">' + (nBetCards ? '' : (tellMode ? 'No BET among these. ' : 'No BET on this date. ')) + propsPlusWords() + '</div><div class="empty plusnone">No pick with an edge on this date pays even money or better' + (nBetCards ? ' outside the BETs above' : '') + '.</div>' : '';
    t3List = t3List.map(function (t) { var a = t3View[propsT3Base(t)], alt = a && a !== t.app ? propsT3At(t, a) : null; if (alt) alt.primary = t; return alt || t; });   // the same three at the app chosen on the card
    var t3Spec0 = t3Mode && t3List.length ? (t3List[0].primary || t3List[0]).spec : null, t3Kept = !!(t3Spec0 && (t3Mode === "t3c" ? t3Spec0.c : t3Spec0.listed)), t3Graded = rows.some(function (r) { return !!r.result; });
    var t3Html = !t3Mode ? '' : '<div class="pk-divider t3d">' + (nBetCards ? '' : (tellMode ? 'No BET among these. ' : 'No BET on this date. ')) + (propsHonestOn(date) ? '<b class="watchw">' + esc(propsWatchWords("tickets")) + '</b> ' : '') +
      (t3Mode === "t3c"
        ? '<b>' + propsT3Word(propsLegs, true) + '-leg tickets by best chance below, to test</b>, in the LEANs\' place: the ' + propsT3Word(propsLegs) + ' picks likeliest to land together at one app, each on its own game. A leg is a pick with an edge on its card and at the app\'s own line and price that the sheet gives ' + Math.round(PROPS_T3C.chance * 100) + '% or more there; an over in a game with a spread of ' + PROPS_T3C.lop + ' or more is left out, an over on a man whose minutes swing, and from 15 Nov 2026 any leg priced ' + PROPS_T3_HEAVY + ' or shorter and any over priced ' + PROPS_COIN.lo + ' to ' + PROPS_COIN.hi + '. A card is one app throughout; where the same ' + propsT3Word(propsLegs) + ' also pass at another app, a tab on the card shows the ticket there. ' + propsT3CMeasured(propsLegs)
        : '<b>' + propsT3Word(propsLegs, true) + '-leg tickets below, to test</b>, in the LEANs\' place: ' + propsT3Word(propsLegs) + ' men at one app' + (propsLegs === 2 ? ' on two games' : '') + ', each a pick with an edge whose last five games went his way four times or more and his last ten at least half, more levers toward the pick than against, no red chip and, from 15 Nov 2026, no leg priced ' + PROPS_T3_HEAVY + ' or shorter and no over priced ' + PROPS_COIN.lo + ' to ' + PROPS_COIN.hi + (t3Mode === "t3o" ? ', the overs only' : t3Mode === "t3u" ? ', the unders only' : '') + '. A card is one app throughout; where the same ' + propsT3Word(propsLegs) + ' also pass at another app, a tab on the card shows the ticket there. ' + propsT3Measured(propsLegs)) +
      (t3Kept ? ' This list was kept before the games and is in the record.' : (t3Graded && t3List.length ? ' Rebuilt from the night\'s rows after the games: for study, not in the record.' : '')) + '</div>' +
      (t3List.length ? '<div class="t3grid">' + t3List.map(function (t, i) { return propsT3Card(t, i); }).join("") + '</div>' : '<div class="empty t3none">' + (rows.length ? (t3Mode === "t3c" ? 'No ' + propsT3Word(propsLegs) + ' picks on this date pass the best-chance test at one app on ' + propsT3Word(propsLegs) + ' games.' : 'No ' + propsT3Word(propsLegs) + ' legs on this date pass the test at one app' + (propsLegs === 2 ? ' on two games' : '') + (t3Mode === "t3o" ? ' among the overs' : t3Mode === "t3u" ? ' among the unders' : '') + '.') : 'Load a props file and the tickets land here.') + '</div>');
    /* the BET band in front (6 Nov 2026, the user: "for the BET band cards, make that more visible and why"): a BET card carries
       a badge, its edge tier and a line that says why in words; the LEANs sit under a divider that says what the record says of them */
    var leanDivider = false, betsNote = propsBetsNote(rows);   // how many men and games the date's BETs really sit on (10 Nov 2026)
    var heldNote = propsHeldNote(rows), heldHtml = heldNote ? '<div class="pk-note heldn">' + esc(heldNote) + '</div>' : '';   // the picks left off the lists, said whatever the list shows (15 Nov 2026)
    /* from 30 Nov 2026 the sheet's own picks are a watch list, the BETs with the LEANs: the note at their head says why, a BET card is drawn as a LEAN's, and every card says what its price takes */
    var priceOn = propsPriceOn(date), sheetHtml = priceOn && rows.length ? '<div class="pk-watch sheetn">' + esc(propsSheetWords()) + '</div>' : '';
    if ($("propsBestTitle")) $("propsBestTitle").textContent = priceOn ? "The sheet's own picks (a watch list)" : "Best props";
    $("propsBest").innerHTML = (picks.length || ((t3Mode || plusMode) && rows.length)) ? sheetHtml + (betsNote ? '<div class="pk-note">' + esc(betsNote) + '</div>' : '') + heldHtml + (plusMode ? picks : picks.slice(0, 12)).map(function (r, i) {
      var tl = propsLeverTally(r), isBet = r.band === "BET", div = '';
      if (!isBet && !leanDivider) { leanDivider = true; div = '<div class="pk-divider' + (plusMode ? ' plusd' : '') + '">' + (i === 0 ? (tellMode ? 'No BET among these. ' : 'No BET on this date. ') : '') + (plusMode ? propsPlusWords() : (propsHonestOn(date) ? esc(propsWatchWords("leans")) : 'LEANs below: information, not a measured edge (the band says 55% and does 52% over 1,300 graded picks)') + (i === 0 ? '.' : priceOn ? '; the BETs above are a watch list too.' : '; the BETs above are the bets.')) + '</div>'; }
      var clv = propClv(r);
      return div + '<div class="pk' + (isBet && !priceOn ? ' scored bet' : isBet ? ' lean wasbet' : ' lean') + '" data-prop="' + r.id + '"><div class="n1">' + (isBet && !priceOn ? '<span class="betbadge">BET</span> ' : '') + '#' + (i + 1) + ' · ' + esc(r.band) + (isBet ? ' · ' + esc(PROPS_EDGE_TIER(+r.edge)) : '') + (tl.n ? ' <span class="tag' + (tl.all ? ' agree' : '') + '" title="' + esc(tl.words) + '">levers ' + tl.text + '</span>' : '') + '</div>' +
        '<div class="n2">' + esc(r.name) + ' ' + esc(r.side) + ' ' + r.line + ' ' + esc(PROPS_LABEL[r.mk] || r.mk) + '</div>' +
        '<div class="n3">' + (r.chance * 100).toFixed(1) + '% · ' + sgn(r.price, 0) + ' needs ' + (r.need * 100).toFixed(1) + '% · edge ' + sgn(r.edge * 100, 1) + resChip(r) + '</div>' +
        '<div class="n4">' + esc(r.game) + ' · projected ' + r.proj + ' (±' + r.sd + ') · ' + esc(r.book) + '</div>' +
        (propBetWhy(r) ? '<div class="n5 betwhy">' + propBetWhy(r) + '</div>' : '') +
        (propOneBetLine(r) ? '<div class="n5 onebet">' + propOneBetLine(r) + '</div>' : '') +
        (propRampLine(r) ? '<div class="n5 ramp">' + esc(propRampLine(r)) + '</div>' : '') +
        (propShortLine(r) ? '<div class="n5 msh">' + esc(propShortLine(r)) + '</div>' : '') +
        (propRoleLine(r) ? '<div class="n5 mrole">' + esc(propRoleLine(r)) + '</div>' : '') +
        (propMixLine(r) ? '<div class="n5 mmix">' + esc(propMixLine(r)) + '</div>' : '') +
        (propBackLine(r) ? '<div class="n5 mret">' + esc(propBackLine(r)) + '</div>' : '') +
        (propsLeversLine(r) ? '<div class="n5">Moves it: ' + propsLeversLine(r) + '</div>' : '') +
        (propTellsLine(r) ? '<div class="n5 tells">' + propTellsLine(r) + '</div>' : '') +
        (propShopLine(r) ? '<div class="n5 shopline' + (propShopAgrees(r) === true ? ' pos' : propShopAgrees(r) === false ? ' neg' : '') + '">' + propShopLine(r) + '</div>' :
         propSimLine(r) ? '<div class="n5 simline' + (propSimAgrees(r) === true ? ' pos' : propSimAgrees(r) === false ? ' neg' : '') + '">' + propSimLine(r) + '</div>' : '') +
        (propFormLine(r) ? '<div class="n5 formline' + (propFormAgrees(r) === true ? ' pos' : propFormAgrees(r) === false ? ' neg' : '') + '">' + propFormLine(r) + '</div>' : '') +
        (propBestAppLine(r) ? '<div class="n5 bestapp">' + propBestAppLine(r) + '</div>' : '') +
        (clv ? '<div class="n5 clvline' + (clv.clv > 0.0005 ? ' pos' : clv.clv < -0.0005 ? ' neg' : '') + '">' + propClvLine(r) + '</div>' : '') +
        (priceOn && propFairLine(r) ? '<div class="n7 fairl">' + propFairLine(r) + '</div>' : '') +
        '<div class="n6">' + propTakeBtn(r) + propsGoBtn(r) + '</div></div>';
    }).join("") + t3Html + plusNone : heldHtml + '<div class="empty">' + (rows.length ? (tellMode === "green" ? 'No pick on this date carries a green tell without a red one.' : tellMode === "red" ? 'No pick on this date carries a red tell.' : 'No prop on this date clears its price.') : 'Load a props file: Run NBA props.bat writes nba-props-DATE.json.') + '</div>';
    /* the prices that beat the sharp book (30 Nov 2026): the list to bet from, above the pairs and the sheet's own picks; a night before it shows the list replayed */
    if ($("propsPrice")) { var pxHtml = propsPriceHtml(date, rows); $("propsPrice").innerHTML = pxHtml; $("propsPrice").hidden = !pxHtml; if ($("propsPriceHead")) $("propsPriceHead").hidden = !pxHtml; }
    /* the simulation's strip (26 Oct 2026): one card a game */
    if ($("propsSim")) $("propsSim").innerHTML = rows.length ? propsSimStripHtml(rows) : '<div class="empty">Load a props file and each game\'s simulation lands here.</div>';
    /* a date whose props were made without last season's ledger (12 Nov 2026): the load says so once and the line scrolls away,
       and on 11 Nov the night was bet on 982 props that read this season alone. The rows say it themselves, so the tab says
       it for as long as the date is shown: more than half of the projections reading "no last season to blend" is the run's
       folder, not the players (a normal night has one such projection in twelve) */
    if ($("propsWarn")) {
      var wSide = rows.filter(function (r) { return propHas(r) && r.why && r.why.length; }), wThin = wSide.filter(function (r) { return r.why.some(function (w) { return /no last season to blend/.test(String(w)); }); }).length;
      var wOn = wSide.length >= 20 && wThin > wSide.length / 2, wGraded = rows.some(function (r) { return !!r.result; });
      var wY = +String(date).slice(0, 4) - (+String(date).slice(5, 7) >= 8 ? 1 : 2), wFile = "nba-ledger-" + wY + ("0" + ((wY + 1) % 100)).slice(-2) + ".json";   // the season before the date's own, as slate.py names it
      $("propsWarn").hidden = !wOn;
      $("propsWarn").innerHTML = !wOn ? "" : '<b>The props on this date were made without last season\'s ledger.</b> ' + wThin + ' of the ' + wSide.length + ' projections rest on this season\'s games alone, with nothing from last season behind them, and the defence a position faces reads this season alone too. ' +
        'The run did not find last season\'s ledger file, ' + wFile + ', in the folder it was started in. ' +
        (wGraded ? 'The night is graded as it was made.' : 'Copy that file into the folder you run the props from, beside slate.py (a copy costs nothing and nothing is pulled again), run the props again before tip and load the new file: it replaces these, and a bet you have marked stays as you marked it.');
    }
    /* the props marked as taken on the date (26 Oct 2026), above the best list */
    var taken = rows.filter(function (r) { return r.take && propHas(r); }).map(propTook), takenPairs = pairTakesOn(date), takenT3 = propsT3TakesOn(date), nTaken = taken.length + takenPairs.length + takenT3.length;
    if ($("propsTaking")) {
      $("propsTakingHead").hidden = !nTaken; $("propsTaking").hidden = !nTaken;
      $("propsTaking").innerHTML = takenT3.map(function (t, i) { return propsT3Card(t, i, true); }).join("") + takenPairs.map(function (t, i) { return propsPairCard(t, i, true); }).join("") + taken.map(propTakeCard).join("");
      $("propsTakingCount").textContent = nTaken ? nTaken + " marked" : "";
    }
    var pool = ($("propsAll").checked ? rows : rows.filter(propHas)).slice(), list = propsTableRows(pool);
    ["propsMk", "propsBand", "propsSide", "propsQ", "propsAgree", "propsUsage", "propsRole", "propsSimSel", "propsTakenSel", "propsTellSel"].forEach(function (id) { var el = $(id); if (el) { var k = { propsMk: "mk", propsBand: "band", propsSide: "side", propsQ: "q", propsAgree: "agree", propsUsage: "usage", propsRole: "role", propsSimSel: "sim", propsTakenSel: "taken", propsTellSel: "tell" }[id]; if (el.value !== (propsTableView[k] || "")) el.value = propsTableView[k] || ""; } });
    /* the same-game pairs (26 Oct 2026), the likeliest tickets first */
    if ($("propsPairs")) {
      var pairs = propsPairs(date, rows);
      pairsOrder = pairs.map(function (t) { return String(t.id); });   // the panel's Previous / Next walk the night's tickets
      $("propsPairs").innerHTML = pairs.length ? (propsHonestOn(date) ? '<div class="pk-note watchn">' + esc(propsWatchWords("pairs")) + '</div>' : '') + pairs.map(function (t, i) { return propsPairCard(t, i); }).join("")
        : '<div class="empty">' + (rows.length ? (propsHonestOn(date) ? 'No game on this date has two props at 52% or better priced longer than ' + PROPS_T3_HEAVY + '.' : 'No game on this date has two props at 52% or better.') : 'Load a props file and the pairs land here.') + '</div>';
    }
    if ($("propsShown")) $("propsShown").textContent = rows.length ? (list.length === pool.length ? pool.length + " shown" : list.length + " of " + pool.length + " shown") + (propsTableView.sort !== "default" ? " · sorted by " + (PROPS_SORT_COLS.filter(function (c) { return c[0] === propsTableView.sort; })[0] || ["", propsTableView.sort])[1].toLowerCase() + (propsTableView.dir < 0 ? " ▾" : " ▴") : "") : "";
    var h = '<table class="form props"><thead><tr>' + PROPS_SORT_COLS.map(function (c) {
      var on = propsTableView.sort === c[0];
      return '<th data-sort="' + c[0] + '" class="sortable' + (on ? ' on' : '') + '" title="Sort by ' + c[1].toLowerCase() + '">' + c[1] + (on ? (propsTableView.dir < 0 ? ' ▾' : ' ▴') : '') + '</th>';
    }).join('') + '<th>Take</th></tr></thead><tbody>';
    list.forEach(function (r) {
      h += '<tr data-prop="' + r.id + '" class="' + (r.result || '') + (r.take ? ' taking' : '') + '"><td>' + esc(r.game) + '</td><td>' + esc(r.name) + (r.pos ? ' <span class="tag">' + esc(r.pos) + '</span>' : '') + '</td>' +
        '<td>' + esc(PROPS_LABEL[r.mk] || r.mk) + '</td><td>' + r.line + ' (' + sgn(r.op, 0) + '/' + sgn(r.up, 0) + ')</td>' +
        (propHas(r) ? '<td>' + esc(r.side) + '</td><td>' + (r.chance * 100).toFixed(1) + '%</td><td>' + sgn(r.price, 0) + '</td><td>' + (r.need * 100).toFixed(1) + '%</td>' +
                      '<td class="' + (r.edge > 0 ? 'pos' : 'neg') + '">' + sgn(r.edge * 100, 1) + '</td><td>' + r.proj + '</td><td>' + esc(r.band) + (propHeld(r) ? ' <span class="tag heldt" title="' + esc(propHeldLine(r)) + '">off the lists</span>' : '') + '</td>'
                    : '<td colspan="7" class="dim">' + esc((r.why && r.why[0]) || 'no projection') + '</td>') +
        '<td>' + (r.result ? esc(r.result) + (r.actual !== null && r.actual !== undefined ? ' · ' + r.actual : '') : '') + '</td>' +
        (function (t) { return '<td class="agree' + (t.n ? (t.all ? ' pos' : t.against > t.toward ? ' neg' : '') : '') + '" title="' + esc(t.words) + '">' + t.text + '</td>'; })(propsLeverTally(r)) +
        (function (v, ag, c) {   // the books' consensus first (5 Nov 2026): its line, green when it sits the pick's way; the sim's read on an older file
          if (c) return '<td class="simc' + (propShopAgrees(r) === true ? ' pos' : propShopAgrees(r) === false ? ' neg' : '') + '" title="the books\' consensus line across ' + c.n + ' books' + (c.pin !== null && c.pin !== undefined ? ' (Pinnacle ' + esc(String(c.pin)) + ')' : '') + '; ' + (propShopAgrees(r) === true ? 'the carded line sits off it the ' + esc(r.side) + '\'s way' : propShopAgrees(r) === false ? 'the carded line sits off it against the ' + esc(r.side) : 'the carded line sits with it') + ' (scored at half the measured slope)">' + esc(String(c.line)) + '</td>';
          return '<td class="simc' + (ag === true ? ' pos' : ag === false ? ' neg' : '') + '" title="' + (v === null ? 'no simulation on this prop' : 'the simulation\'s own read of the stat, his per 36 at his minutes scaled by his club\'s runs; ' + (ag === true ? 'on the ' + esc(r.side) + '\'s side of the line' : ag === false ? 'against the ' + esc(r.side) : 'on the line') + ' (shown, not scored)') + '">' + (v === null ? '' : v) + '</td>'; })(propSimRead(r), propSimAgrees(r), propCons(r)) +
        (function (u) { return '<td class="usgc' + (u === "hi" ? ' pos' : '') + '" title="' + (r.usg === null || r.usg === undefined ? 'no usage on this prop' : 'his share of his club\'s possessions while on the floor' + (r.starter === true ? '; a starter' : r.starter === false ? '; off the bench' : '') + (r.sdf && r.sdf !== 1 ? '; the miss read at ' + r.sdf + ' sigmas (measured)' : '')) + '">' + (r.usg === null || r.usg === undefined ? '' : esc(String(r.usg)) + '%' + (r.starter === true ? ' <span class="tag">S</span>' : r.starter === false ? ' <span class="tag">B</span>' : '')) + '</td>'; })(propUsageBucket(r)) +
        (function (s) {   // the minutes spike (9 Nov 2026): the minutes lever's push, green at +0.3 and up (the chip's own rule), red at -0.3 and under, a column to sort by
          return '<td class="spikec' + (s !== null && s >= 0.3 ? ' pos' : s !== null && s <= -0.3 ? ' neg' : '') + '" title="' + (s === null ? 'no minutes lever on this prop' : 'Minutes, his last 5 against the season: ' + sgn(s, 1) + ' ' + esc(PROPS_LABEL[r.mk] || r.mk) + ' at his minutes; a spike at +0.3 and up, read on the record as its own line') + '">' + (s === null ? '' : sgn(s, 1)) + '</td>'; })(propSpike(r)) +
        '<td class="take">' + propTakeBtn(r) + '</td></tr>';
    });
    h += '</tbody></table>';
    propsOrder = list.map(function (r) { return String(r.id); });   // the panel's Previous / Next walk the table's order
    $("propsTable").innerHTML = rows.length ? h : '';
  }
  function propsAsText() {
    var date = $("propsDate").value;
    var rows = props.filter(function (r) { return (r.gdate || "") === date && propHas(r); }).sort(function (a, b) { return b.edge - a.edge; });
    var out = ["The Super Model — NBA props — " + gameDate(date)];
    rows.forEach(function (r, i) {
      out.push((i + 1) + ". " + (r.take ? "TAKING · " : "") + r.name + " " + r.side + " " + r.line + " " + (PROPS_LABEL[r.mk] || r.mk) + " " + sgn(r.price, 0) + " · " + (r.chance * 100).toFixed(1) + "% needs " +
               (r.need * 100).toFixed(1) + "% · " + r.band + (propHeld(r) ? " (off the lists: an over priced " + PROPS_COIN.lo + " to " + PROPS_COIN.hi + ")" : "") + " · " + r.game + " · proj " + r.proj + (propSimRead(r) !== null ? " · sim " + propSimRead(r) : "") + (r.result ? " · " + r.result.toUpperCase() + (r.actual !== null && r.actual !== undefined ? " " + r.actual : "") : ""));
    });
    return out.join("\n");
  }
  if ($("m-props")) {
    $("m-props").addEventListener("click", function () { showProps(!propsView); });
    $("loadProps").addEventListener("click", function () { $("slateFile").click(); });
    $("propsDate").addEventListener("change", renderProps);
    $("propsAll").addEventListener("change", renderProps);
    if ($("propsTells")) $("propsTells").addEventListener("change", renderProps);
    if ($("propsLegs")) $("propsLegs").addEventListener("change", function () { propsLegs = $("propsLegs").value === "3" ? 3 : 2; try { localStorage.setItem(PROPS_LEGS_KEY, String(propsLegs)); } catch (e) {} renderProps(); });
    if ($("propsBelow")) $("propsBelow").addEventListener("change", function () { var v = $("propsBelow").value; propsBelow = PROPS_BELOW_MODES[v] ? v : "t3"; try { localStorage.setItem(PROPS_BELOW_KEY, propsBelow); } catch (e) {} renderProps(); });
    $("propsExample").addEventListener("click", propsExample);
    $("propsClear").addEventListener("click", function () {
      if (propsPreview) { propsPreview = null; renderProps(); propsSay("The example is gone. Load a real props file when you have one."); return; }
      var date = $("propsDate").value, before = props.length;
      props = props.filter(function (r) { return (r.gdate || "") !== date || r.result; });
      saveProps(); renderProps(); renderCalib();
      propsSay("Cleared <b>" + (before - props.length) + "</b> ungraded prop" + (before - props.length === 1 ? "" : "s") + " on " + esc(gameDate(date)) + "; graded ones are records and stay.");
    });
    $("propsText").addEventListener("click", function () {
      var text = propsAsText();
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { propsSay("Copied the props as text."); }, function () { propsSay("The clipboard is blocked here; the text is below.<pre>" + esc(text) + "</pre>"); });
      else propsSay("<pre>" + esc(text) + "</pre>");
    });
    var openFrom = function (e) { var t = e.target.closest("[data-prop]"); if (t) openPropDetail(t.getAttribute("data-prop")); };
    document.addEventListener("click", function (e) {
      var t = e.target && e.target.closest ? e.target.closest("[data-pgo]") : null; if (!t) return;
      e.stopPropagation(); e.preventDefault(); openPropMatchup(t.getAttribute("data-pgo"));
    }, true);
    $("propsTable").addEventListener("click", function (e) {
      var th = e.target.closest("th[data-sort]");
      if (th) {
        var k = th.getAttribute("data-sort");
        if (propsTableView.sort === k) { if (propsTableView.dir < 0) propsTableView.dir = 1; else { propsTableView.sort = "default"; propsTableView.dir = -1; } }
        else { propsTableView.sort = k; propsTableView.dir = (k === "game" || k === "name" || k === "mk" || k === "side" || k === "result" || k === "band") ? 1 : -1; }
        savePropsTableView(); renderProps(); return;
      }
      openFrom(e);
    });
    [["propsMk", "mk"], ["propsBand", "band"], ["propsSide", "side"], ["propsQ", "q"], ["propsAgree", "agree"], ["propsUsage", "usage"], ["propsRole", "role"], ["propsSimSel", "sim"], ["propsTakenSel", "taken"], ["propsTellSel", "tell"]].forEach(function (p) {
      var el = $(p[0]); if (!el) return;
      el.addEventListener(p[0] === "propsQ" ? "input" : "change", function () { propsTableView[p[1]] = el.value; savePropsTableView(); renderProps(); });
    });
    if ($("propsReset")) $("propsReset").addEventListener("click", function () { propsTableView = Object.assign({}, PROPS_VIEW_DEFAULT); try { localStorage.removeItem(PROPS_VIEW_KEY); } catch (e) {} renderProps(); });
    $("propsBest").addEventListener("click", openFrom);
    if ($("propsPrice")) $("propsPrice").addEventListener("click", openFrom);   // a price card opens its prop's panel (30 Nov 2026)
    $("propsBest").addEventListener("click", function (e) {   // a ticket's app tab (11 Nov 2026): the same three at another app
      var a = e.target.closest("button[data-t3app]"); if (!a) return;
      var b = a.getAttribute("data-t3base"), app = a.getAttribute("data-t3app");
      if (a.classList.contains("on")) return;
      t3View[b] = app; renderProps();
    });
    var openPairFrom = function (e) { var t = e.target.closest("[data-pair]"); if (t) { openPairDetail(t.getAttribute("data-pair")); return true; } return false; };
    if ($("propsPairs")) $("propsPairs").addEventListener("click", openPairFrom);
    if ($("propsTaking")) {
      $("propsTaking").addEventListener("click", function (e) { if (!openPairFrom(e)) openFrom(e); });
      $("propsTakingText").addEventListener("click", function () { copyText(takingAsText($("propsDate").value), propsSay, "the props you are taking"); });
    }
    if ($("propDetail")) {
      $("propDetailClose").addEventListener("click", closePropDetail);
      $("propDetailPrev").addEventListener("click", function () { stepPropDetail(-1); });
      $("propDetailNext").addEventListener("click", function () { stepPropDetail(1); });
      $("propDetail").addEventListener("click", function (e) { if (e.target === $("propDetail")) closePropDetail(); });
      $("propDetailBody").addEventListener("click", function (e) { if (propDetailKind !== "pair") return; var t = e.target.closest("[data-prop]"); if (t) openPropDetail(t.getAttribute("data-prop")); });   // a leg's own panel from the pair's
      document.addEventListener("keydown", function (e) {
        if ($("propDetail").hidden) return;
        var tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "";
        if (e.key === "Escape") closePropDetail();
        else if (e.key === "ArrowLeft" && tag !== "input" && tag !== "textarea") stepPropDetail(-1);
        else if (e.key === "ArrowRight" && tag !== "input" && tag !== "textarea") stepPropDetail(1);
      });
    }
  }
  /* ===== END PROPS BLOCK ===== */
