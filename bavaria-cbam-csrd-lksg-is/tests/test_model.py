import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_supply_chain as m


class TestModel(unittest.TestCase):
    def setUp(self):
        self.sup = m.load()

    def test_published_worked_example(self):
        # Indian hot-rolled steel, default value 4.280 + 10% mark-up, Q3 2026: 3.372 certificates per tonne (docs/05, S1)
        self.assertAlmostEqual(m.certificates_per_t(4.280, "Steel", 2026, False), 3.372, places=3)

    def test_never_negative(self):
        self.assertEqual(m.certificates_per_t(0.5, "Steel", 2026, True), 0)

    def test_cost_rises_as_free_allocation_is_phased_out(self):
        c = list(m.evaluate(self.sup)["cbam"].values())
        self.assertEqual(c, sorted(c))

    def test_2034_equals_full_charge_with_verified_data(self):
        full = sum(s["t"] * s["c0"] for s in self.sup if s["cbam"]) * m.PRICE
        self.assertAlmostEqual(m.evaluate(self.sup, verified=True)["cbam"][2034], full, places=2)

    def test_seven_unverified_but_six_audit_gaps(self):
        r = m.analyze(self.sup)
        self.assertEqual((r["suppliers_without_primary_data"], r["lksg_audit_gaps"]), (7, 6))


if __name__ == "__main__":
    unittest.main()
