from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import json
from pathlib import Path

from pyspark.sql import SparkSession

from src.io_utils import fmt_two_decimals, write_csv


def run_sql(input_path: Path, output_path: Path) -> None:
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    spark = (
        SparkSession.builder.appName("MercadoFacilSQL")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    try:
        base_dir = input_path.parent if input_path.is_file() else input_path
        events_file = input_path if input_path.is_file() else base_dir / "events.jsonl"
        catalog_path = base_dir / "products.json"

        events_rows = [
            json.loads(line)
            for line in events_file.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        products_rows = json.loads(catalog_path.read_text(encoding="utf-8"))

        events_df = spark.createDataFrame(events_rows)
        products_df = spark.createDataFrame(products_rows)

        events_df.createOrReplaceTempView("events")
        products_df.createOrReplaceTempView("products")

        cat_rows = spark.sql(
            """
            SELECT
                p.category AS category,
                SUM(CAST(e.price AS DOUBLE)) AS revenue
            FROM events e
            JOIN products p ON CAST(e.product_id AS BIGINT) = CAST(p.product_id AS BIGINT)
            WHERE e.event_type = 'purchase'
            GROUP BY p.category
            ORDER BY revenue DESC, category ASC
            """
        ).collect()

        rows = [
            {
                "category": str(r["category"]),
                "revenue": fmt_two_decimals(float(r["revenue"] or 0.0)),
            }
            for r in cat_rows
        ]
        write_csv(output_path, ["category", "revenue"], rows)
    finally:
        spark.stop()
