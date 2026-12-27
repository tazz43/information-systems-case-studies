from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from passau_is.db import init_db
from passau_is.process_mining import run_process_mining


class TestProcessMining(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.sqlite3"
        init_db(self.db_path, force_reseed=True)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_dfg_and_conformance_discovery(self) -> None:
        pm = run_process_mining(db_path=self.db_path)
        self.assertEqual(pm["kpis"]["total_cases"], 16)
        self.assertGreater(pm["kpis"]["variant_count"], 1)
        self.assertGreater(len(pm["dfg"]["edges"]), 5)
        self.assertGreater(pm["kpis"]["total_sla_breaches"], 0)
        self.assertTrue(len(pm["recommendations"]) >= 2)

        # Verify rework & precedence violation detection works on known cases
        by_case = {c["case_id"]: c for c in pm["cases"]}
        self.assertIn("Sandbag_Logistics_Trigger", by_case["PAS-2013-EXTREME-01"]["rework_activities"])
        self.assertTrue(len(by_case["PAS-2024-PFINGST-03"]["precedence_violations"]) >= 1)
        self.assertTrue(by_case["PAS-2025-DRILL-01"]["structurally_conformant"])

    def test_filter_by_meldestufe(self) -> None:
        pm4 = run_process_mining(min_meldestufe=4, db_path=self.db_path)
        self.assertEqual(pm4["kpis"]["total_cases"], 8)
        self.assertTrue(all(c["meldestufe"] == 4 for c in pm4["cases"]))


if __name__ == "__main__":
    unittest.main()
