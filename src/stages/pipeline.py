from __future__ import annotations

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
from src.stages.viz import run_viz


def run_pipeline(input_path: Path, output_path: Path) -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="mf_pipe_"))
    try:
        catalog_path = input_path.parent / "products.json"
        nosql_out = tmp_dir / "nosql.json"
        rdd_out = tmp_dir / "rdd.csv"
        sql_out = tmp_dir / "sql.json"
        ml_out = tmp_dir / "ml.json"
        nlp_out = tmp_dir / "nlp.json"
        dw_out = tmp_dir / "dw.json"
        viz_out = tmp_dir / "viz.json"

        if catalog_path.exists():
            run_nosql(catalog_path, nosql_out)
        run_rdd(input_path, rdd_out)
        run_sql(input_path, sql_out)
        run_ml(input_path, ml_out)
        run_nlp(input_path, nlp_out)
        run_dw(input_path, dw_out)
        run_viz(input_path, viz_out)

        summary = {
            "stages_executed": [
                "nosql",
                "rdd",
                "sql",
                "ml",
                "nlp",
                "dw",
                "viz",
            ],
            "nosql": json.loads(nosql_out.read_text(encoding="utf-8")) if nosql_out.exists() else {},
            "rdd_rows": [
                line
                for line in rdd_out.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ],
            "sql": json.loads(sql_out.read_text(encoding="utf-8")),
            "ml_summary": {
                k: v
                for k, v in json.loads(ml_out.read_text(encoding="utf-8")).items()
                if k != "products"
            },
            "nlp_summary": {
                k: v
                for k, v in json.loads(nlp_out.read_text(encoding="utf-8")).items()
                if k != "top_terms"
            },
            "dw_summary": {
                "dim_products_count": json.loads(dw_out.read_text(encoding="utf-8"))["dim_products_count"],
                "fact_category_performance": json.loads(dw_out.read_text(encoding="utf-8"))["fact_category_performance"],
            },
            "viz": json.loads(viz_out.read_text(encoding="utf-8")),
        }
        write_json_sorted(output_path, summary)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
