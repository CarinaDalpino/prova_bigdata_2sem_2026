from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from src.stages.pipeline import run_pipeline


def build_summary_payload(input_path: Path) -> dict[str, object]:
    temp_out = Path("/tmp/mf_api_summary.json")
    run_pipeline(input_path, temp_out)
    data = json.loads(temp_out.read_text(encoding="utf-8"))
    temp_out.unlink(missing_ok=True)
    return data


def run_api(input_path: Path, output_path: Path | None = None, port: int = 8000) -> None:
    summary_data = build_summary_payload(input_path)
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(summary_data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    class MercadoFacilHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                body = json.dumps({"status": "ok", "stage": "api"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if parsed.path in ("/", "/summary"):
                body = json.dumps(
                    summary_data, indent=2, ensure_ascii=False, sort_keys=True
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            body = json.dumps({"error": "not_found"}).encode("utf-8")
            self.send_response(404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("0.0.0.0", port), MercadoFacilHandler)
    try:
        server.serve_forever()
    finally:
        server.server_close()
