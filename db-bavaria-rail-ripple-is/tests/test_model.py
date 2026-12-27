import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_rail_corridor as m


class TestModel(unittest.TestCase):
    def setUp(self):
        self.tr = m.load()

    def test_refund_tiers(self):
        self.assertEqual(m.refund_per_pax(59, 100, False), 0)
        self.assertEqual(m.refund_per_pax(60, 100, False), 25)
        self.assertEqual(m.refund_per_pax(120, 100, False), 50)
        self.assertEqual(m.refund_per_pax(130, 100, True), 0)
        self.assertEqual(m.refund_per_pax(70, 15, False), 0)  # EUR 3.75 is below the payout minimum

    def test_hold_shorter_than_needed_saves_nobody(self):
        need = {t["id"]: t["need"] for t in self.tr}
        for cap in (0, 4, 7, 15, 30):
            self.assertTrue(all(need[i] <= cap for i in m.run(self.tr, "fixed", cap)["held"]))

    def test_every_passenger_is_saved_or_missed(self):
        total = sum(t["pax"] for t in self.tr)
        for rule in ("none", "fixed", "dss"):
            r = m.run(self.tr, rule, 15)
            self.assertEqual(r["saved_pax"] + r["missed_pax"], total)

    def test_dss_never_worse_than_fixed_rule(self):
        for cap in range(41):
            self.assertGreaterEqual(m.run(self.tr, "dss", cap)["net_pax_min"], m.run(self.tr, "fixed", cap)["net_pax_min"])


if __name__ == "__main__":
    unittest.main()
