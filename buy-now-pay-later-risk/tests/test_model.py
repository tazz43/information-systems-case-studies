import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_bnpl as m


class TestModel(unittest.TestCase):
    def setUp(self):
        self.co = m.load()

    def test_random_score_catches_defaults_in_proportion(self):
        self.assertAlmostEqual(m.caught(0.2, 0.5), 0.2)

    def test_curve_area_matches_auc(self):
        n, auc = 20000, 0.75
        self.assertAlmostEqual(sum(m.caught((i + .5) / n, auc) for i in range(n)) / n, auc, places=3)

    def test_no_rejection_means_no_change_in_losses(self):
        returning = [c for c in self.co if c["tier"] == "Verified Returning"]
        self.assertEqual(m.portfolio(returning, "none")["loss"], m.portfolio(returning, "policy")["loss"])

    def test_sales_are_conserved(self):
        base = m.portfolio(self.co, "none")["bnpl"]
        for how in ("policy", "best"):
            t = m.portfolio(self.co, how)
            self.assertAlmostEqual(t["bnpl"] + t["step"] + t["lost_sales"], base, places=4)

    def test_closed_form_threshold_is_optimal(self):
        for c in self.co:
            top = m.cohort(c, m.best_reject(c, m.BASE_P), m.BASE_P)["net"]
            grid = max(m.cohort(c, i / 200, m.BASE_P)["net"] for i in range(201))
            self.assertGreaterEqual(top, grid - 1e-6)


if __name__ == "__main__":
    unittest.main()
