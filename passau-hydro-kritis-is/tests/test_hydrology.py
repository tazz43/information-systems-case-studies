from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from passau_is.db import init_db
from passau_is.hydrology import compute_confluence_backwater, evaluate_hydrology


class TestHydrology(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.sqlite3"
        init_db(self.db_path, force_reseed=True)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_baseline_normal_water(self) -> None:
        res = evaluate_hydrology(490, 335, 145, db_path=self.db_path)
        self.assertEqual(res["overall_meldestufe"], 0)
        self.assertFalse(res["hsw_shipping_suspended"])
        self.assertFalse(res["katastrophenfall_advised"])
        self.assertEqual(res["confluence"]["total_backwater_boost_cm"], 0)
        self.assertEqual(len(res["triggered_marks"]), 0)

    def test_pfingst_2024_thresholds(self) -> None:
        res = evaluate_hydrology(998, 700, 335, db_path=self.db_path)
        self.assertEqual(res["overall_meldestufe"], 4)
        self.assertTrue(res["hsw_shipping_suspended"])
        self.assertTrue(res["katastrophenfall_advised"])
        self.assertGreater(res["confluence"]["total_backwater_boost_cm"], 0)
        codes = {m["code"] for m in res["triggered_marks"]}
        self.assertIn("HSW", codes)
        self.assertIn("MS4", codes)
        self.assertIn("MARK_900", codes)

    def test_official_alert_ignores_model_allowance(self) -> None:
        # 765 cm is below the 770 cm threshold; the model allowance must not lift it to Meldestufe 3
        res = evaluate_hydrology(765, 610, 295, db_path=self.db_path)
        self.assertGreaterEqual(res["confluence"]["effective_donau_cm"], 770)
        self.assertEqual(res["overall_meldestufe"], 2)
        self.assertNotIn("MS3", {m["code"] for m in res["triggered_marks"]})
        self.assertFalse(evaluate_hydrology(775, 700, 335, db_path=self.db_path)["hsw_shipping_suspended"])

    def test_confluence_backwater_monotonicity(self) -> None:
        low_inn = compute_confluence_backwater(760, 400, 150)
        high_inn = compute_confluence_backwater(760, 720, 340)
        self.assertGreater(high_inn["effective_donau_cm"], low_inn["effective_donau_cm"])


if __name__ == "__main__":
    unittest.main()
