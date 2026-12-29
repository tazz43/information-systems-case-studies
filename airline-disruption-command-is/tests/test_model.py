import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import occ_engine as occ


class ModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        con = occ.build_db(":memory:")
        cls.tails, cls.conns = occ.load(con)
        con.close()
        cls.p = occ.PARAMS

    def test_crew_limits_match_official_table(self):
        # Regulation 965/2012, ORO.FTL.205(b)(1) Table 2
        for report, sectors, hours in ((300, 2, 12), (315, 2, 12.25), (315, 3, 11.75), (330, 2, 12.5), (345, 2, 12.75), (360, 2, 13),
                                       (360, 3, 12.5), (809, 1, 13), (810, 2, 12.75), (1019, 2, 11.25), (1020, 2, 11), (299, 2, 11), (0, 8, 9)):
            self.assertEqual(occ.max_fdp(report, sectors), hours * 60, (report, sectors))
        self.assertEqual((occ.max_fdp(0, 1, 1), occ.max_fdp(0, 1, 2)), (960, 1020))
        self.assertEqual((occ.discretion(0), occ.discretion(2)), (120, 180))

    def test_eu261_amounts(self):
        for km, delay, eur in ((1500, 179, 0), (1500, 180, 250), (1501, 180, 400), (3501, 180, 300), (3501, 239, 300), (3501, 240, 600), (9000, None, 600)):
            self.assertEqual(occ.eu261(km, delay), eur, (km, delay))

    def test_timetable_is_physically_possible(self):
        for leg in itertools.chain(*self.tails.values()):
            speed = leg["distance_km"] / ((leg["sched_arr_min"] - leg["sched_dep_min"]) / 60)
            self.assertTrue(300 < speed < 950, (leg["flight_no"], speed))

    def test_ground_time_comes_from_timetable(self):
        legs = self.tails["D-AIXA"]
        self.assertEqual(legs[1]["ground_min"], 190)
        r = occ.simulate(self.tails, self.conns, {}, self.p)
        self.assertEqual(next(l for l in r["legs"] if l["leg_id"] == "L11")["dep_delay"], 160 - (190 - 55))

    def test_expected_day_by_hand(self):
        r = occ.simulate(self.tails, self.conns, {}, self.p)
        missed = {k["conn_id"] for k in r["links"] if k["missed"]}
        self.assertEqual(missed, {"C01", "C05", "C06", "C08"})
        self.assertEqual(r["parts"]["rebooking"], 42 * 180 + 38 * 210 + 46 * 210 + 36 * 190)
        self.assertEqual(r["statutory"], 42 * 400 + (38 + 46 + 36) * 600)
        self.assertEqual(r["cancelled"], 0)

    def test_delay_outside_airline_control_pays_no_compensation(self):
        r = occ.simulate(self.tails, self.conns, {}, occ.with_params(severity=3.0))
        legs = {l["leg_id"]: l for l in r["legs"]}
        self.assertGreaterEqual(legs["L04"]["arr_delay"], 180)
        inbound = occ.inbound_delays(self.tails, occ.with_params(severity=3.0), None)
        first = {l[0]["leg_id"]: l[0] for l in self.tails.values()}
        self.assertEqual(occ.run_tail(self.tails["D-AIBB"], self.conns, first, inbound, occ.with_params(severity=3.0), None)["statutory"], 0)

    def test_crew_out_of_hours_cancels_rest_of_the_day(self):
        p = occ.with_params(severity=2.5)
        r = occ.simulate(self.tails, self.conns, {}, p)
        legs = {l["leg_id"]: l for l in r["legs"]}
        self.assertTrue(legs["L03"]["cancelled"])
        self.assertGreater(r["parts"]["cancel_care"], 0)
        rescued = occ.simulate(self.tails, self.conns, {"D-AIBA": (0, True)}, p)
        self.assertFalse({l["leg_id"]: l for l in rescued["legs"]}["L03"]["cancelled"])

    def test_waiting_is_not_free(self):
        free = occ.simulate(self.tails, self.conns, {}, self.p)
        held = occ.simulate(self.tails, self.conns, {"D-AIBB": (30, False)}, self.p)
        self.assertGreater(held["cost"], free["cost"])

    def test_tail_by_tail_choice_equals_full_search(self):
        """Compare with every combination of two tails' options and spares, all evaluated on the whole network."""
        p, seeds = occ.with_params(severity=1.4, max_hold=20), range(1, 13)
        tails = {t: self.tails[t] for t in ("D-AIBA", "D-AIBC", "D-AIBB", "D-AIXA")}
        conns = [c for c in self.conns if c["conn_id"] in ("C01", "C02", "C03", "C05")]
        noises = [occ.scenario(tails, s) for s in seeds]

        def mean(plan):
            return sum(occ.simulate(tails, conns, plan, p, n)["cost"] for n in noises) / len(noises)
        options = [(h, s) for h in (0, 10, 20) for s in (False, True)]
        best = min(mean(dict(zip(("D-AIBA", "D-AIBC", "D-AIXA"), o))) for o in itertools.product(options, repeat=3)
                   if sum(x[1] for x in o[:2]) <= 1)
        self.assertLessEqual(mean(occ.optimise(tails, conns, p, seeds)["plan"]), best + 1e-6)

    def test_spare_aircraft_limit(self):
        for a320, a350 in ((0, 0), (1, 0), (2, 1)):
            p = occ.with_params(severity=1.6, standby={"A320": a320, "A350": a350}, swap_cost={"A320": 100, "A350": 100})
            plan = occ.optimise(self.tails, self.conns, p, range(1, 21))["plan"]
            used = [self.tails[t][0]["aircraft_type"] for t, (_, spare) in plan.items() if spare]
            self.assertLessEqual(used.count("A320"), a320)
            self.assertLessEqual(used.count("A350"), a350)

    def test_plan_and_test_scenarios_do_not_overlap(self):
        self.assertFalse(set(occ.TRAIN) & set(occ.TEST))


if __name__ == "__main__":
    unittest.main()
