from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from passau_is.db import init_db
from passau_is.optimizer import optimize_resource_dispatch


class TestOptimizer(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.sqlite3"
        init_db(self.db_path, force_reseed=True)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_constraints_and_risk_reduction(self) -> None:
        res = optimize_resource_dispatch(
            donau_cm=998,
            inn_cm=700,
            ilz_cm=335,
            budget_barrier_m=650,
            budget_pumps=14,
            budget_sandbag_pallets=140,
            budget_crews=14,
            db_path=self.db_path,
        )
        util = res["utilization"]
        self.assertLessEqual(util["barrier_m"]["used"], 650)
        self.assertLessEqual(util["pumps"]["used"], 14)
        self.assertLessEqual(util["sandbag_pallets"]["used"], 140)
        self.assertLessEqual(util["crews"]["used"], 14)

        comp = res["comparison"]
        self.assertLess(comp["optimized_mean_risk"], comp["unprotected_mean_risk"])
        self.assertLessEqual(comp["optimized_mean_risk"], comp["naive_dispatch_mean_risk"])
        self.assertGreater(comp["exposure_points_avoided"], 0)

    def test_optimizer_is_never_beaten_by_simple_rules(self) -> None:
        for levels in ((765, 610, 295), (870, 660, 310), (998, 700, 335), (1290, 1030, 395)):
            for crews in (6, 12, 18, 30):
                comp = optimize_resource_dispatch(*levels, budget_crews=crews, db_path=self.db_path)["comparison"]
                best = comp["weighted_risk_cut_optimized_pct"]
                self.assertGreaterEqual(best, comp["weighted_risk_cut_naive_pct"])
                self.assertGreaterEqual(best, comp["weighted_risk_cut_worst_first_pct"])
                self.assertGreaterEqual(best, comp["weighted_risk_cut_importance_first_pct"])

    def test_most_important_first_finds_the_same_plan_at_2024_level(self) -> None:
        comp = optimize_resource_dispatch(998, 700, 335, db_path=self.db_path)["comparison"]
        self.assertTrue(comp["importance_first_same_plan"])
        self.assertEqual(comp["weighted_risk_cut_importance_first_pct"], comp["weighted_risk_cut_optimized_pct"])


if __name__ == "__main__":
    unittest.main()
