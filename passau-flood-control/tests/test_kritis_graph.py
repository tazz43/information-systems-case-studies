from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from passau_is.db import init_db
from passau_is.kritis_graph import evaluate_kritis_network


class TestKritisGraph(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.sqlite3"
        init_db(self.db_path, force_reseed=True)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_nominal_baseline_low_risk(self) -> None:
        res = evaluate_kritis_network(490, 335, 145, db_path=self.db_path)
        self.assertEqual(res["summary"]["total_assets"], 16)
        self.assertEqual(res["summary"]["critical_assets"], 0)
        self.assertLess(res["summary"]["mean_kritis_risk"], 0.1)

    def test_cascading_impact_reaches_klinikum(self) -> None:
        res = evaluate_kritis_network(998, 700, 335, db_path=self.db_path)
        by_id = {n["asset_id"]: n for n in res["nodes"]}
        klinikum = by_id["KLINIKUM_PASSAU"]
        # Klinikum is elevated geographically, so cascade risk from bridges/substation must exceed direct risk
        self.assertGreater(klinikum["cascade_risk_added"], 0.0)
        self.assertGreater(klinikum["total_risk"], klinikum["direct_risk"])
        self.assertTrue(len(klinikum["cascade_drivers"]) >= 1)

    def test_extreme_2013_triggers_bridge_closures(self) -> None:
        res = evaluate_kritis_network(1290, 1030, 395, db_path=self.db_path)
        self.assertGreaterEqual(res["summary"]["critical_assets"], 10)
        statuses = {b["status"] for b in res["bridges"]}
        self.assertIn("GESPERRT / UNPASSIERBAR", statuses)


if __name__ == "__main__":
    unittest.main()
