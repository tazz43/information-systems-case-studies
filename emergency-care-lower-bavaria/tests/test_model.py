import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyze_emergency_routing as m

SETTINGS = [(s, lf, tf) for s in m.STEPS for lf in (.5, 1, 1.5) for tf in (0, .5, 1, 1.5)]


class TestSafetyRules(unittest.TestCase):
    def setUp(self):
        self.cases = m.load()

    def test_red_patients_are_never_diverted(self):
        for s in SETTINGS:
            for c, r in zip(self.cases, m.simulate(self.cases, *s)["rows"]):
                if c["mts"] == 1:
                    self.assertEqual(r["dest"], c["origin"])

    def test_transfers_go_only_to_capable_hospitals(self):
        for s in SETTINGS:
            for c, r in zip(self.cases, m.simulate(self.cases, *s)["rows"]):
                if r["moved"]:
                    self.assertIn(r["dest"], m.capable(c))

    def test_children_stay_at_passau_and_critical_cases_never_go_to_116117(self):
        for c, r in zip(self.cases, m.simulate(self.cases, "rebalance")["rows"]):
            if c["age"] < 16:
                self.assertEqual(r["dest"], m.PASSAU)
            if c["mts"] <= 3:
                self.assertNotEqual(r["dest"], m.KVB)

    def test_as_is_reproduces_the_data(self):
        for c, r in zip(self.cases, m.simulate(self.cases, "as_is")["rows"]):
            self.assertEqual((r["wait"], r["dest"]), (c["wait0"], c["origin"]))

    def test_pzc_is_six_digits_and_contains_the_age(self):
        for c in self.cases:
            self.assertRegex(c["pzc"], r"^\d{6}$")
            self.assertEqual(int(c["pzc"][3:5]), c["age"])


if __name__ == "__main__":
    unittest.main()
