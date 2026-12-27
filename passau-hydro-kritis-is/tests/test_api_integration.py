import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from passau_is.db import init_db
from passau_is.server import create_handler


class _DummySocket:
    def makefile(self, *args, **kwargs):
        return io.BytesIO()


class TestApiIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "api_test.sqlite3"
        init_db(self.db_path, force_reseed=True)
        self.handler_cls = create_handler(db_path=self.db_path)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def _invoke(self, method: str, path: str, body_dict: dict = None):
        raw_body = json.dumps(body_dict).encode("utf-8") if body_dict is not None else b""
        headers_lines = [
            f"{method} {path} HTTP/1.1",
            "Host: 127.0.0.1",
            f"Content-Length: {len(raw_body)}",
            "Content-Type: application/json",
            "",
            "",
        ]
        rfile = io.BytesIO(raw_body)
        wfile = io.BytesIO()

        # Instantiate handler without binding a real TCP socket
        handler = self.handler_cls.__new__(self.handler_cls)
        handler.rfile = rfile
        handler.wfile = wfile
        handler.client_address = ("127.0.0.1", 50000)
        handler.server = None
        handler.close_connection = True
        handler.requestline = f"{method} {path} HTTP/1.1"
        handler.command = method
        handler.path = path
        handler.request_version = "HTTP/1.1"

        from email.parser import BytesParser
        header_block = "\r\n".join(headers_lines[1:-2]).encode("utf-8")
        handler.headers = BytesParser().parsebytes(header_block)

        if method == "GET":
            handler.do_GET()
        elif method == "POST":
            handler.do_POST()

        raw_resp = wfile.getvalue()
        head, _, body = raw_resp.partition(b"\r\n\r\n")
        status_line = head.decode("utf-8").splitlines()[0]
        status_code = int(status_line.split()[1])
        return status_code, body.decode("utf-8")

    def test_end_to_end_endpoints_and_ui(self) -> None:
        code, html = self._invoke("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn("Dreiflüsse-Leitstand", html)

        code, health_raw = self._invoke("GET", "/api/health")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(health_raw)["status"], "ok")

        code, ov_raw = self._invoke("GET", "/api/overview?scenario=PFINGST_2024")
        self.assertEqual(code, 200)
        overview = json.loads(ov_raw)
        self.assertEqual(overview["hydrology"]["overall_meldestufe"], 4)
        self.assertEqual(overview["kritis"]["summary"]["total_assets"], 16)

        code, sim_raw = self._invoke(
            "POST",
            "/api/simulate",
            {"donau_cm": 775, "inn_cm": 620, "ilz_cm": 300, "save_audit": True},
        )
        self.assertEqual(code, 200)
        sim = json.loads(sim_raw)
        self.assertEqual(sim["hydrology"]["overall_meldestufe"], 3)
        self.assertTrue(len(sim["audit_runs"]) >= 1)

        code, opt_raw = self._invoke(
            "POST",
            "/api/optimize",
            {"donau_cm": 998, "inn_cm": 700, "ilz_cm": 335, "budget_crews": 16},
        )
        self.assertEqual(code, 200)
        opt = json.loads(opt_raw)
        self.assertGreater(len(opt["dispatch_sequence"]), 0)

        code, _ = self._invoke("POST", "/api/simulate", {"donau_cm": "abc"})
        self.assertEqual(code, 400)
        code, _ = self._invoke("GET", "/api/report?donau_cm=abc")
        self.assertEqual(code, 400)

        code, md = self._invoke("GET", "/api/report?donau_cm=998&inn_cm=700&ilz_cm=335&format=markdown")
        self.assertEqual(code, 200)
        self.assertIn("Dreiflüsse-Leitstand", md)


if __name__ == "__main__":
    unittest.main()
