"""Zero-dependency HTTP REST API & Web Cockpit server for Dreiflüsse-Leitstand."""

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, urlparse

from .config import WEB_DIR
from .db import fetch_recent_audit_runs, get_connection, init_db, record_audit_run
from .hydrology import evaluate_hydrology, fetch_live_pegelonline
from .kritis_graph import evaluate_kritis_network
from .optimizer import optimize_resource_dispatch
from .process_mining import run_process_mining
from .reporting import build_executive_briefing


def _load_scenarios(db_path: Optional[Path] = None) -> list:
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT * FROM scenarios").fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["timeline_hours"] = json.loads(item.pop("timeline_json"))
            item["donau_series_cm"] = json.loads(item.pop("donau_series_json"))
            item["inn_series_cm"] = json.loads(item.pop("inn_series_json"))
            item["ilz_series_cm"] = json.loads(item.pop("ilz_series_json"))
            out.append(item)
        return out
    finally:
        conn.close()


def create_handler(db_path: Optional[Path] = None, web_dir: Optional[Path] = None):
    """Create a request handler bound to a specific SQLite DB and static web directory."""
    static_root = (web_dir or WEB_DIR).resolve()

    class LeitstandHandler(BaseHTTPRequestHandler):
        server_version = "DreifluesseLeitstand/1.0"

        def log_message(self, format: str, *args: Any) -> None:
            # Quiet clean stdout logging when running tests; server script prints startup banner
            return

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_text(self, text: str, content_type: str = "text/plain; charset=utf-8") -> None:
            body = text.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            return json.loads(raw)

        def _serve_static(self, rel_path: str) -> None:
            clean = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
            candidate = (static_root / clean).resolve()
            if static_root not in candidate.parents and candidate != static_root:
                self._send_json({"error": "Forbidden"}, HTTPStatus.FORBIDDEN)
                return
            if not candidate.is_file():
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                return
            mime, _ = mimetypes.guess_type(str(candidate))
            data = candidate.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _guarded(self, handler) -> None:
            """Answer malformed numbers or bodies with HTTP 400 instead of dropping the connection."""
            try:
                handler()
            except (ValueError, TypeError, AttributeError) as exc:
                self._send_json({"error": f"Invalid input: {exc}"}, HTTPStatus.BAD_REQUEST)

        def do_GET(self) -> None:
            self._guarded(self._handle_get)

        def do_POST(self) -> None:
            self._guarded(self._handle_post)

        def _handle_get(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/api/health":
                self._send_json({"status": "ok", "service": "Dreiflüsse-Leitstand Passau IS"})
                return

            if path == "/api/overview":
                scenarios = _load_scenarios(db_path)
                req_sid = qs.get("scenario", ["PFINGST_2024"])[0]
                chosen = next(
                    (s for s in scenarios if s["scenario_id"] == req_sid),
                    scenarios[0],
                )
                hydro = evaluate_hydrology(
                    chosen["donau_cm"], chosen["inn_cm"], chosen["ilz_cm"], db_path=db_path
                )
                kritis = evaluate_kritis_network(
                    chosen["donau_cm"], chosen["inn_cm"], chosen["ilz_cm"], db_path=db_path
                )
                opt = optimize_resource_dispatch(
                    chosen["donau_cm"], chosen["inn_cm"], chosen["ilz_cm"], db_path=db_path
                )
                pm = run_process_mining(db_path=db_path)
                audits = fetch_recent_audit_runs(limit=8, db_path=db_path)
                self._send_json(
                    {
                        "active_scenario": chosen,
                        "scenarios": scenarios,
                        "hydrology": hydro,
                        "kritis": kritis,
                        "optimization": opt,
                        "process_mining": pm,
                        "audit_runs": audits,
                    }
                )
                return

            if path == "/api/process-mining":
                ms_raw = qs.get("min_meldestufe", [None])[0]
                min_ms = int(ms_raw) if ms_raw not in (None, "", "all") else None
                self._send_json(run_process_mining(min_meldestufe=min_ms, db_path=db_path))
                return

            if path == "/api/live-pegel":
                self._send_json(fetch_live_pegelonline())
                return

            if path == "/api/report":
                donau_cm = int(qs.get("donau_cm", ["998"])[0])
                inn_cm = int(qs.get("inn_cm", ["700"])[0])
                ilz_cm = int(qs.get("ilz_cm", ["335"])[0])
                fmt = qs.get("format", ["markdown"])[0]
                briefing = build_executive_briefing(
                    donau_cm, inn_cm, ilz_cm, db_path=db_path
                )
                if fmt == "json":
                    self._send_json(briefing)
                else:
                    self._send_text(briefing["markdown"], "text/markdown; charset=utf-8")
                return

            if not path.startswith("/api/"):
                self._serve_static(path)
                return

            self._send_json({"error": "Unknown endpoint"}, HTTPStatus.NOT_FOUND)

        def _handle_post(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json_body()
            except json.JSONDecodeError as exc:
                self._send_json({"error": f"Invalid JSON body: {exc}"}, HTTPStatus.BAD_REQUEST)
                return

            if path == "/api/simulate":
                donau_cm = int(body.get("donau_cm", 490))
                inn_cm = int(body.get("inn_cm", 335))
                ilz_cm = int(body.get("ilz_cm", 145))
                hydro = evaluate_hydrology(donau_cm, inn_cm, ilz_cm, db_path=db_path)
                kritis = evaluate_kritis_network(donau_cm, inn_cm, ilz_cm, db_path=db_path)
                if body.get("save_audit", True):
                    record_audit_run(
                        mode="SIMULATION",
                        donau_cm=donau_cm,
                        inn_cm=inn_cm,
                        ilz_cm=ilz_cm,
                        effective_donau_cm=hydro["confluence"]["effective_donau_cm"],
                        overall_alert_level=hydro["overall_meldestufe"],
                        mean_kritis_risk=kritis["summary"]["mean_kritis_risk"],
                        notes=str(body.get("notes", "Interactive cockpit simulation")),
                        db_path=db_path,
                    )
                self._send_json(
                    {
                        "hydrology": hydro,
                        "kritis": kritis,
                        "audit_runs": fetch_recent_audit_runs(limit=8, db_path=db_path),
                    }
                )
                return

            if path == "/api/optimize":
                donau_cm = int(body.get("donau_cm", 998))
                inn_cm = int(body.get("inn_cm", 700))
                ilz_cm = int(body.get("ilz_cm", 335))
                res = optimize_resource_dispatch(
                    donau_cm=donau_cm,
                    inn_cm=inn_cm,
                    ilz_cm=ilz_cm,
                    budget_barrier_m=int(body.get("budget_barrier_m", 800)),
                    budget_pumps=int(body.get("budget_pumps", 18)),
                    budget_sandbag_pallets=int(body.get("budget_sandbag_pallets", 180)),
                    budget_crews=int(body.get("budget_crews", 18)),
                    db_path=db_path,
                )
                record_audit_run(
                    mode="OPTIMIZATION",
                    donau_cm=donau_cm,
                    inn_cm=inn_cm,
                    ilz_cm=ilz_cm,
                    effective_donau_cm=res["optimized_kritis_summary"]["effective_donau_cm"],
                    overall_alert_level=evaluate_hydrology(donau_cm, inn_cm, ilz_cm, db_path=db_path)[
                        "overall_meldestufe"
                    ],
                    mean_kritis_risk=res["optimized_kritis_summary"]["mean_kritis_risk"],
                    notes=f"Dispatched {len(res['dispatch_sequence'])} sectors",
                    db_path=db_path,
                )
                self._send_json(res)
                return

            self._send_json({"error": "Unknown POST endpoint"}, HTTPStatus.NOT_FOUND)

    return LeitstandHandler


def run_server(host: str = "127.0.0.1", port: int = 8765, db_path: Optional[Path] = None) -> None:
    """Initialize SQLite DB and serve the Dreiflüsse-Leitstand API + Web Cockpit."""
    resolved_db = init_db(db_path)
    handler = create_handler(db_path=resolved_db)
    httpd = ThreadingHTTPServer((host, port), handler)
    print(f"Dreiflüsse-Leitstand initialized DB at: {resolved_db}")
    print(f"Web Cockpit & API listening on: http://{host}:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Dreiflüsse-Leitstand server.")
    finally:
        httpd.server_close()
