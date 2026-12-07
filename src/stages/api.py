
from __future__ import annotations

import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from src.io_utils import fmt_two_decimals


def _load_receita_por_categoria(path: Path) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            cat = str(row.get("category", "")).strip()
            raw_rev = row.get("revenue")
            if not cat or raw_rev is None or str(raw_rev).strip() == "":
                continue
            items.append({"category": cat, "revenue": fmt_two_decimals(float(raw_rev))})
    items.sort(key=lambda x: x["category"])
    return items


def _load_top_categorias(path: Path) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            cat = str(row.get("category", "")).strip()
            if not cat:
                continue
            rank_val = int(str(row["rank"]).strip())
            rev_str = fmt_two_decimals(float(str(row["revenue"]).strip()))
            pct_str = fmt_two_decimals(float(str(row["pct_share"]).strip()))
            items.append(
                {
                    "category": cat,
                    "revenue": rev_str,
                    "rank": rank_val,
                    "pct_share": pct_str,
                }
            )
    items.sort(key=lambda x: int(x["rank"]))
    return items



def load_artifacts(input_dir: Path) -> dict[str, object]:
    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(
            f"Diretorio de entrada invalido: {input_dir}"
        )

    base = input_dir

    required_files = [
        "revenue_by_category.csv",
        "top_categories.csv",
        "dashboard_dataset.csv",
        "pipeline_summary.json",
    ]

    missing_files = [
        filename
        for filename in required_files
        if not (base / filename).is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"Arquivos obrigatorios nao encontrados em {base}: "
            + ", ".join(missing_files)
        )

    receita_list = _load_receita_por_categoria(
        base / "revenue_by_category.csv"
    )
    receita_map = {
        item["category"]: item for item in receita_list
    }
    top_list = _load_top_categorias(
        base / "dashboard_dataset.csv"
    )
    resumo_data = json.loads(
        (base / "pipeline_summary.json").read_text(
            encoding="utf-8"
        )
    )

    return {
        "receita_list": receita_list,
        "receita_map": receita_map,
        "top_list": top_list,
        "resumo": resumo_data,
    }

def run_api(input_path: Path, output_path: Path | None = None, port: int = 8000) -> None:
    state = load_artifacts(input_path)

    class MercadoFacilHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, payload: object) -> None:
            body = (
                json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
            ).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = unquote(urlparse(self.path).path)
            if path == "/health":
                self._send_json(200, {"status": "ok"})
                return
            if path == "/receita-por-categoria":
                self._send_json(200, state["receita_list"])
                return
            prefix = "/receita-por-categoria/"
            if path.startswith(prefix):
                categoria = path[len(prefix):]
                receita_map: dict[str, dict[str, str]] = state["receita_map"]  # type: ignore[assignment]
                if categoria and categoria in receita_map:
                    self._send_json(200, receita_map[categoria])
                else:
                    self._send_json(404, {"erro": f"Categoria nao encontrada: {categoria}"})
                return
            if path == "/top-categorias":
                self._send_json(200, state["top_list"])
                return
            if path == "/resumo":
                self._send_json(200, state["resumo"])
                return
            self._send_json(404, {"erro": f"Caminho nao encontrado: {path}"})

        def _handle_disallowed(self) -> None:
            self._send_json(405, {"erro": f"Metodo nao permitido: {self.command}"})

        def do_POST(self) -> None:
            self._handle_disallowed()

        def do_PUT(self) -> None:
            self._handle_disallowed()

        def do_DELETE(self) -> None:
            self._handle_disallowed()

        def do_PATCH(self) -> None:
            self._handle_disallowed()

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("0.0.0.0", port), MercadoFacilHandler)
    try:
        server.serve_forever()
    finally:
        server.server_close()
