"""The basketball book, totals/nba.py: the constants as measured, the fade,
the stage deltas, the labels, the half, the sides, the grading."""
import unittest

from totals.nba import (
    DEADLINE_DELTA, HALF_SHARE, LAST_TWO_WEEKS_DELTA, LEAGUE_RATING, MARGIN_SD, RATINGS_FADE, RATINGS_FADE_UNTIL,
    RATINGS_MIN_GAMES, RATINGS_SHRINK_K, TOTAL_SD, forecast_matchup_nba, forecast_nba, grade, margin_from_spread,
    nba_fair_total, nba_split, ratings_projection, stage_of,
)

LG = dict(away_ort=112.7, home_ort=112.7, away_drt=112.7, home_drt=112.7, away_pace=101.5, home_pace=101.5, away_games=20, home_games=20)


class TestTheDistribution(unittest.TestCase):
    def test_a_normal_at_the_measured_spread(self):
        o, pu, u = nba_split(228.5, 228.5)
        self.assertAlmostEqual(o, 0.5, places=9)
        self.assertEqual(pu, 0.0)
        o2, pu2, u2 = nba_split(228.0, 228.0)
        self.assertGreater(pu2, 0.02)              # a whole number pushes
        self.assertAlmostEqual(o2, u2, places=9)
        o3, _, _ = nba_split(228.5, 228.5 + TOTAL_SD)
        self.assertAlmostEqual(o3, 0.8413, places=3)

    def test_the_anchor_is_the_line_at_even_prices_and_moves_with_them(self):
        mu, _ = nba_fair_total("NBA", 228.5, -110, -110)
        self.assertAlmostEqual(mu, 228.5, places=6)
        mu2, why = nba_fair_total("NBA", 228.5, -125, 105)
        self.assertGreater(mu2, 229.0)
        self.assertLess(mu2, 232.0)
        self.assertIn("de-vigs to", why)
        mu3, _ = nba_fair_total("NBA", 228.5, None, None)
        self.assertAlmostEqual(mu3, 228.5, places=6)

    def test_the_league_rating_is_the_points_over_the_pace(self):
        self.assertAlmostEqual(LEAGUE_RATING, 112.7, places=1)


class TestTheTotal(unittest.TestCase):
    def test_nothing_but_the_number_is_the_market(self):
        f = forecast_nba("A @ B", 228.5, -110, -110)
        self.assertAlmostEqual(f.projected, 228.5, places=6)
        self.assertEqual(f.band, "NO BET")
        self.assertEqual([e.name for e in f.estimates], ["Market"])

    def test_four_league_ratings_on_the_leagues_number_move_nothing(self):
        # the projection is the backtest's: an absolute against the close, so the zero sits where
        # the ratings' own total meets the line, the league's 228.8
        lg = 228.8 / 2.0 / 101.5 * 100.0
        f = forecast_nba("A @ B", 228.8, -110, -110, away_ort=lg, home_ort=lg, away_drt=lg, home_drt=lg, away_pace=101.5, home_pace=101.5,
                         away_games=20, home_games=20, league_rating=lg, league_pace=101.5)
        self.assertAlmostEqual(f.projected, 228.8, places=6)
        g = forecast_nba("A @ B", 228.5, -110, -110, **LG)       # on 228.5 the league ratings lean +0.3 and the fade is three hundredths
        self.assertAlmostEqual(g.projected, 228.5 - RATINGS_FADE * -1 * (2 * 101.5 / 100.0 * LEAGUE_RATING - 228.5) * 0.5, places=6)

    def test_the_ratings_are_faded_shrunk_and_tagged(self):
        rp = ratings_projection(118.0, 118.0, 112.7, 112.7, 101.5, 101.5)
        self.assertAlmostEqual(rp[0], 101.5 / 100.0 * (118.0 + 112.7 - 112.7) * 2, places=6)   # 239.5
        f = forecast_nba("A @ B", 228.5, -110, -110, away_ort=118.0, home_ort=118.0, away_drt=112.7, home_drt=112.7,
                         away_pace=101.5, home_pace=101.5, away_games=20, home_games=30)
        d = [x for x in f.deltas if x.name == "Ratings, faded"]
        self.assertEqual(len(d), 1)
        lean = rp[0] - 228.5
        self.assertAlmostEqual(d[0].runs, RATINGS_FADE * lean * 20 / (20 + RATINGS_SHRINK_K), places=6)
        self.assertLess(f.projected, 228.5)        # two high-rated offences pull the line DOWN
        self.assertFalse(d[0].mechanism)
        self.assertEqual(f.band, "NO BET")         # tagged: cannot buy a band alone

    def test_the_fade_needs_ten_games_and_stops_at_fifty(self):
        kw = dict(away_ort=118.0, home_ort=118.0, away_drt=112.7, home_drt=112.7, away_pace=101.5, home_pace=101.5)
        f = forecast_nba("A @ B", 228.5, -110, -110, away_games=RATINGS_MIN_GAMES - 1, home_games=40, **kw)
        self.assertFalse(f.deltas)
        self.assertTrue(any("SHOWN, NOT SCORED" in n and "needs" in n for n in f.notes))
        g = forecast_nba("A @ B", 228.5, -110, -110, away_games=RATINGS_FADE_UNTIL, home_games=60, **kw)
        self.assertFalse(g.deltas)
        self.assertTrue(any("past 50 games" in n for n in g.notes))
        h = forecast_nba("A @ B", 228.5, -110, -110, **kw)       # no games typed: shown
        self.assertFalse(h.deltas)

    def test_a_partial_set_of_ratings_is_dropped(self):
        f = forecast_nba("A @ B", 228.5, -110, -110, away_ort=118.0, home_drt=110.0, away_games=20, home_games=20)
        self.assertFalse(f.deltas)
        self.assertTrue(any("travel together" in n for n in f.notes))

    def test_the_stage_deltas(self):
        self.assertIsNone(stage_of("2026-12-01"))
        self.assertIsNone(stage_of("2027-02-04"))                 # the deadline day itself: before
        self.assertEqual(stage_of("2027-02-05")[0], DEADLINE_DELTA)
        self.assertEqual(stage_of("2027-03-29")[0], LAST_TWO_WEEKS_DELTA)
        self.assertEqual(stage_of("2027-04-11")[0], LAST_TWO_WEEKS_DELTA)
        self.assertIsNone(stage_of("2027-04-20"))                 # the playoffs: no delta
        self.assertIsNone(stage_of(None))
        self.assertIsNone(stage_of("garbage"))
        f = forecast_nba("A @ B", 228.5, -110, -110, game_date="2027-03-01")
        self.assertAlmostEqual(f.projected, 228.5 + DEADLINE_DELTA, places=6)
        self.assertFalse(f.deltas[0].mechanism)
        self.assertEqual(f.band, "NO BET")
        g = forecast_nba("A @ B", 228.5, -110, -110, game_date="2027-04-05")
        self.assertAlmostEqual(g.projected, 228.5 + LAST_TWO_WEEKS_DELTA, places=6)

    def test_the_labels(self):
        f = forecast_nba("Nuggets @ Jazz", 238.5, -110, -110, away="Nuggets", home="Jazz", away_rest_days=0, home_rest_days=2,
                         away_out_minutes=48.0, home_out_minutes=0.0)
        self.assertAlmostEqual(f.projected, 238.5, places=6)     # none of it moves the number
        self.assertTrue(any("Nuggets" in n and "WATCHED" in n for n in f.notes))
        self.assertTrue(any("Jazz" in n and "WATCHED" in n for n in f.notes))
        self.assertTrue(any("Back to back for the away side" in n for n in f.notes))
        self.assertTrue(any("Regulars out" in n and "away 48" in n for n in f.notes))

    def test_an_absurd_total_is_refused(self):
        with self.assertRaises(ValueError):
            forecast_nba("A @ B", 28.5, -110, -110)


class TestTheMatchup(unittest.TestCase):
    def test_the_half_anchors_on_its_market_and_takes_the_games_lean_at_the_share(self):
        m = forecast_matchup_nba("Knicks", "Celtics", total_line=228.5, over_price=-110, under_price=-110,
                                 h1_line=114.5, h1_over_price=-110, h1_under_price=-110, game_date="2027-04-05")
        h1 = next(x for x in m.markets if x.key == "h1")
        proj = 114.5 + LAST_TWO_WEEKS_DELTA * HALF_SHARE
        self.assertIn(f"Projected {proj:.1f} against 114.5", " ".join(h1.notes))
        self.assertEqual(h1.side, "OVER")
        self.assertTrue(h1.anchored)
        self.assertIn("1H OVER 114.5", h1.pick)

    def test_the_sides_are_the_books_number(self):
        m = forecast_matchup_nba("Knicks", "Celtics", total_line=228.5, over_price=-110, under_price=-110,
                                 spread=-6.5, spread_home_price=-110, spread_away_price=-110, home_ml=-250, away_ml=205)
        ml = next(x for x in m.markets if x.key == "ml")
        sp = next(x for x in m.markets if x.key == "spread")
        self.assertEqual(ml.side, "HOME")
        self.assertAlmostEqual(ml.p, 0.5 + 0.5 * __import__("math").erf(6.5 / MARGIN_SD / 2 ** 0.5), places=6)
        self.assertAlmostEqual(sp.p, 0.5, places=6)                 # at the spread's own number, a coin
        self.assertAlmostEqual(m.lam_home - m.lam_away, 6.5, places=6)
        self.assertAlmostEqual(m.lam_home + m.lam_away, 228.5, places=6)
        self.assertTrue(any("never the pick" in n for n in m.notes))

    def test_a_priced_spread_moves_fair_off_the_number(self):
        mg, why = margin_from_spread(-6.5, -125, 105)
        self.assertGreater(mg, 6.5)
        self.assertIn("de-vigs", why)
        mg2, _ = margin_from_spread(-6.5, None, None)
        self.assertEqual(mg2, 6.5)

    def test_a_moneyline_alone_gives_the_margin(self):
        m = forecast_matchup_nba("Knicks", "Celtics", total_line=228.5, home_ml=-250, away_ml=205)
        self.assertGreater(m.lam_home, m.lam_away)
        self.assertEqual([x.key for x in m.markets], ["total", "ml"])

    def test_no_sides_without_a_number(self):
        m = forecast_matchup_nba("Knicks", "Celtics", total_line=228.5)
        self.assertEqual([x.key for x in m.markets], ["total"])
        self.assertIsNone(m.lam_home)

    def test_the_big_home_favourite_is_watched(self):
        m = forecast_matchup_nba("Wizards", "Celtics", total_line=228.5, spread=-14.5, spread_home_price=-110, spread_away_price=-110)
        self.assertTrue(any("ten or more" in n for n in m.notes))

    def test_a_bad_half_line_is_refused(self):
        with self.assertRaises(ValueError):
            forecast_matchup_nba("A", "B", total_line=228.5, h1_line=228.5)

    def test_the_short_dog_is_watched_and_moves_nothing(self):
        # 29 Nov 2026: nineteen seasons of closing moneylines say a dog at 40% or better is priced right, so the lift came off
        # -120/+100 de-vigs the dog to 47.8%: a short dog, named on the watch, the moneyline the book's own number
        m = forecast_matchup_nba("Hornets", "Bucks", total_line=229.5, over_price=-110, under_price=-110, home_ml=-120, away_ml=100)
        ml = next(x for x in m.markets if x.key == "ml")
        away = ml.p if ml.side == "AWAY" else ml.other_side["p"]
        base = forecast_matchup_nba("Hornets", "Bucks", total_line=229.5, over_price=-110, under_price=-110, spread=-1.5)   # the same margin with no prices
        self.assertFalse(any(n.startswith("UPSET SIGNAL") for n in ml.notes))
        note = [n for n in m.notes if n.startswith("Upset watch, Hornets at +100: Hornets a short dog at 48% (watched: dogs at 40% or better won 45.4% where 44.6% was priced on 5,602 games of nineteen seasons")]
        self.assertEqual(len(note), 1)
        self.assertIn("WATCHED, NOT SCORED", note[0])
        # -250/+205 de-vigs the dog to 30%: not short, the watch stays quiet
        long = forecast_matchup_nba("Hornets", "Bucks", total_line=229.5, over_price=-110, under_price=-110, home_ml=-250, away_ml=205)
        mll = next(x for x in long.markets if x.key == "ml")
        self.assertFalse(any("short dog" in n for n in mll.notes))
        self.assertFalse(any(n.startswith("Upset watch") for n in long.notes))
        # nothing is lifted: the moneyline round-trips to the book's own de-vigged chance
        from totals.fullgame import devig
        self.assertAlmostEqual(away, 1.0 - devig(-120, 100)[0], places=4)
        self.assertFalse(hasattr(__import__("totals.nba", fromlist=["x"]), "SHORT_DOG_LIFT"))
        self.assertEqual(len(base.markets), 3)   # total, ml, spread: the spread alone still gives sides

    def test_the_favourite_off_an_overtime_game_is_scored_a_point_of_margin(self):
        from totals.nba import OT_FAV_MARGIN, MARGIN_SD, _ncdf
        base = dict(total_line=229.5, over_price=-110, under_price=-110, spread=-6.5, spread_home_price=-110, spread_away_price=-110, home_ml=-250, away_ml=205)
        home_p = lambda m: next(x.p if x.side == "HOME" else x.other_side["p"] for x in m.markets if x.key == "ml")
        plain = forecast_matchup_nba("Hornets", "Bucks", **base)
        fav = forecast_matchup_nba("Hornets", "Bucks", home_last_ot=True, **base)           # the Bucks, the favourite, played overtime last time out
        dog = forecast_matchup_nba("Hornets", "Bucks", away_last_ot=True, **base)           # the Hornets, the dog, did: nothing
        both = forecast_matchup_nba("Hornets", "Bucks", away_last_ot=True, home_last_ot=True, **base)
        self.assertEqual(OT_FAV_MARGIN, 1.0)
        self.assertAlmostEqual(home_p(plain), 1.0 - _ncdf(-6.5 / MARGIN_SD), places=4)   # the market keeps five places
        self.assertAlmostEqual(home_p(fav), 1.0 - _ncdf(-(6.5 - OT_FAV_MARGIN) / MARGIN_SD), places=4)
        self.assertTrue(0.02 < home_p(plain) - home_p(fav) < 0.035)          # about three points of chance at this number
        self.assertAlmostEqual(home_p(dog), home_p(plain), places=9)
        self.assertAlmostEqual(home_p(both), home_p(fav), places=9)          # the favourite's is what counts
        ml = next(x for x in fav.markets if x.key == "ml")
        self.assertTrue(any(n.startswith("UPSET SIGNAL, the favourite off an overtime game: Bucks played overtime last time out.") for n in ml.notes))
        note = [n for n in fav.notes if n.startswith("Upset watch, Hornets at +205: Bucks played overtime last time out (scored, 1 point of margin to Hornets: such dogs won +4.1 points more than priced on 1,136 games of nineteen seasons)")]
        self.assertEqual(len(note), 1)
        self.assertTrue(note[0].endswith("The scored signal is the favourite off overtime; the rest are watched on the record."))
        self.assertFalse(any("overtime" in n for n in dog.notes))
        self.assertFalse(any("overtime" in n for x in dog.markets for n in x.notes))
        # the total, the half and the spread do not read it
        for key in ("total", "spread"):
            a, b = next(x for x in plain.markets if x.key == key), next(x for x in fav.markets if x.key == key)
            self.assertAlmostEqual(a.p, b.p, places=12)
        # the road favourite: the home dog gets the point
        road = dict(total_line=229.5, over_price=-110, under_price=-110, spread=6.5, spread_home_price=-110, spread_away_price=-110, home_ml=205, away_ml=-250)
        r0, r1 = forecast_matchup_nba("Bucks", "Hornets", **road), forecast_matchup_nba("Bucks", "Hornets", away_last_ot=True, **road)
        self.assertAlmostEqual(home_p(r1), 1.0 - _ncdf((6.5 - OT_FAV_MARGIN) / MARGIN_SD), places=4)
        self.assertTrue(0.02 < home_p(r1) - home_p(r0) < 0.035)
        self.assertAlmostEqual(home_p(forecast_matchup_nba("Bucks", "Hornets", home_last_ot=True, **road)), home_p(r0), places=9)
        # with a short dog as well: the watch names both, the overtime is the scored one
        sd = forecast_matchup_nba("Hornets", "Bucks", total_line=229.5, over_price=-110, under_price=-110, home_ml=-120, away_ml=100, home_last_ot=True)
        n2 = [n for n in sd.notes if n.startswith("Upset watch, Hornets at +100")]
        self.assertEqual(len(n2), 1)
        self.assertIn("Bucks played overtime last time out (scored", n2[0]); self.assertIn("Hornets a short dog at 48% (watched", n2[0])

    def test_the_upset_watch_names_the_signals_and_moves_nothing(self):
        base = dict(total_line=229.5, over_price=-110, under_price=-110, spread=-11.5, spread_home_price=-110, spread_away_price=-110, home_ml=-600, away_ml=420)
        quiet = forecast_matchup_nba("Hornets", "Bucks", **base)
        self.assertFalse(any(n.startswith("Upset watch") for n in quiet.notes))
        # 29 Nov 2026: the favourite's missing minutes are named from 60 (40 to 59 showed nothing on four seasons), and a big favourite on a
        # back to back is off the watch (nothing on 452 games of nineteen seasons)
        mid = forecast_matchup_nba("Hornets", "Bucks", home_out_minutes=48.0, home_rest_days=0, away_rest_days=2, **base)
        self.assertFalse(any(n.startswith("Upset watch") for n in mid.notes))
        loud = forecast_matchup_nba("Hornets", "Bucks", home_out_minutes=64.0, home_rest_days=0, away_rest_days=2, **base)
        note = [n for n in loud.notes if n.startswith("Upset watch, Hornets at +420")]
        self.assertEqual(len(note), 1)
        self.assertIn("Bucks missing 64 minutes a game of regulars: against a favourite missing 60 or more the dog won 35.1% where 32.4% was priced on 646 games", note[0])
        self.assertNotIn("back to back", note[0])
        self.assertIn("WATCHED, NOT SCORED", note[0])
        ml_q, ml_l = (next(m for m in quiet.markets if m.key == "ml"), next(m for m in loud.markets if m.key == "ml"))
        self.assertAlmostEqual(ml_q.p, ml_l.p, places=9)   # named, not scored
        late = forecast_matchup_nba("Hornets", "Bucks", game_date="2027-04-06", **base)
        self.assertTrue(any("FEWER upsets" in n for n in late.notes))

    def test_the_early_season_side_watch(self):
        # the ratings make the Bucks 16 better over 100 possessions; the spread says 3.5
        kw = dict(total_line=229.5, over_price=-110, under_price=-110, spread=-3.5, spread_home_price=-110, spread_away_price=-110,
                  away_ort=110.0, away_drt=118.0, home_ort=118.0, home_drt=110.0, away_pace=100.0, home_pace=100.0)
        early = forecast_matchup_nba("Hornets", "Bucks", away_games=15, home_games=16, **kw)
        note = [n for n in early.notes if n.startswith("Early-season side watch")]
        self.assertEqual(len(note), 1)
        self.assertIn("toward the Bucks", note[0])
        self.assertIn("WATCHED, NOT SCORED", note[0])
        sp = next(m for m in early.markets if m.key == "spread")
        self.assertAlmostEqual(sp.p, 0.5, places=2)   # a watch moves nothing
        later = forecast_matchup_nba("Hornets", "Bucks", away_games=35, home_games=36, **kw)
        self.assertFalse(any(n.startswith("Early-season side watch") for n in later.notes))
        nine = forecast_matchup_nba("Hornets", "Bucks", away_games=9, home_games=16, **kw)
        self.assertFalse(any(n.startswith("Early-season side watch") for n in nine.notes))
        close = forecast_matchup_nba("Hornets", "Bucks", away_games=15, home_games=16, **dict(kw, away_ort=114.0, home_ort=114.0, away_drt=114.0, home_drt=114.0))
        self.assertFalse(any(n.startswith("Early-season side watch") for n in close.notes))   # even ratings: 3.5 points of lean, under four


class TestGrading(unittest.TestCase):
    def setUp(self):
        m = forecast_matchup_nba("Knicks", "Celtics", total_line=228.5, over_price=-110, under_price=-110,
                                 spread=-6.5, spread_home_price=-110, spread_away_price=-110, home_ml=-250, away_ml=205,
                                 h1_line=114.5, h1_over_price=-110, h1_under_price=-110)
        self.by = {x.key: x for x in m.markets}

    def test_the_total_and_the_half(self):
        t = self.by["total"]
        res = grade(t, home_points=120, away_points=110)
        self.assertEqual(res, "win" if t.side == "OVER" else "loss")
        self.assertEqual(grade(self.by["h1"], home_points=120, away_points=110, h1_home=60, h1_away=60), "win" if self.by["h1"].side == "OVER" else "loss")   # 120 at the half clears 114.5
        self.assertEqual(grade(self.by["h1"], home_points=120, away_points=110, h1_home=60, h1_away=50), "loss" if self.by["h1"].side == "OVER" else "win")   # 110 does not
        self.assertEqual(grade(self.by["h1"], home_points=120, away_points=110, h1_home=130, h1_away=50), "invalid")
        self.assertIsNone(grade(self.by["h1"], home_points=120, away_points=110))

    def test_the_spread_and_the_moneyline(self):
        sp, ml = self.by["spread"], self.by["ml"]
        self.assertEqual(grade(ml, home_points=120, away_points=110), "win" if ml.side == "HOME" else "loss")
        self.assertEqual(grade(sp, home_points=120, away_points=110), "win" if sp.side == "HOME" else "loss")   # by ten covers 6.5
        self.assertEqual(grade(sp, home_points=116, away_points=110), "loss" if sp.side == "HOME" else "win")   # by six does not
        self.assertIsNone(grade(sp, home_points=None, away_points=None))


if __name__ == "__main__":
    unittest.main()
