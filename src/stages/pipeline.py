from __future__ import annotations

import csv
import json
import shutil
import tempfile
from pathlib import Path

from src.io_utils import write_json_sorted
from src.stages.dw import run_dw
from src.stages.ml import run_ml
from src.stages.nlp import run_nlp
from src.stages.nosql import run_nosql
from src.stages.rdd import run_rdd
from src.stages.sql import run_sql
from src.stages.stream import run_stream
from src.stages.viz import run_viz


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def run_pipeline(input_path: Path, output_path: Path) -> None:
    raw_dir = input_path if input_path.is_dir() else input_path.parent
    events_path = raw_dir / "events.jsonl"
    products_path = raw_dir / "products.json"
    features_path = raw_dir / "features.parquet"
    reviews_path = raw_dir / "reviews.jsonl"

    tmp_dir = Path(tempfile.mkdtemp(prefix="mf_pipe_"))
    try:
        stream_out = tmp_dir / "stream.csv"
        nosql_out = tmp_dir / "nosql.json"
        rdd_out = tmp_dir / "rdd.csv"
        sql_out = tmp_dir / "sql.csv"
        dw_out = tmp_dir / "dw.csv"
        viz_out = tmp_dir / "viz.csv"
        ml_out = tmp_dir / "ml.json"
        nlp_out = tmp_dir / "nlp.csv"

        run_stream(events_path, stream_out)
        run_nosql(products_path, nosql_out)
        run_rdd(events_path, rdd_out)
        run_sql(events_path, sql_out)
        run_dw(sql_out, dw_out)
        run_viz(dw_out, viz_out)
        run_ml(features_path, ml_out)
        run_nlp(reviews_path, nlp_out)

        event_counts = {
            str(r["event_type"]): int(r["count"])
            for r in _read_csv_rows(stream_out)
        }
        products_por_categoria = json.loads(nosql_out.read_text(encoding="utf-8"))
        usuarios_com_receita = len(_read_csv_rows(rdd_out))

        dw_rows = _read_csv_rows(dw_out)
        dw_rows.sort(key=lambda r: int(r["rank"]))
        categorias_ranqueadas = [str(r["category"]) for r in dw_rows]
        top_category = categorias_ranqueadas[0] if categorias_ranqueadas else ""

        ml_data = json.loads(ml_out.read_text(encoding="utf-8"))
        ml_accuracy = float(ml_data["accuracy"])

        sentiment_counts = {"neg": 0, "neu": 0, "pos": 0}
        for r in _read_csv_rows(nlp_out):
            label = str(r.get("sentiment", "")).strip()
            if label in sentiment_counts:
                sentiment_counts[label] += 1

        summary = {
            "event_counts": event_counts,
            "products_por_categoria": products_por_categoria,
            "usuarios_com_receita": usuarios_com_receita,
            "categorias_ranqueadas": categorias_ranqueadas,
            "top_category": top_category,
            "ml_accuracy": ml_accuracy,
            "sentiment_counts": sentiment_counts,
        }
        write_json_sorted(output_path, summary)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
