from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import json
from pathlib import Path

from pyspark.sql import SparkSession

from src.io_utils import write_json_sorted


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
        catalog_path = input_path.parent / "products.json"
        events_rows = [
            json.loads(line)
            for line in input_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        products_rows = json.loads(catalog_path.read_text(encoding="utf-8"))

        events_df = spark.createDataFrame(events_rows)
        products_df = spark.createDataFrame(products_rows)

        events_df.createOrReplaceTempView("events")
        products_df.createOrReplaceTempView("products")

        summary_row = spark.sql(
            """
            SELECT
                COUNT(*) AS total_events,
                SUM(CASE WHEN e.event_type = 'view' THEN 1 ELSE 0 END) AS total_views,
                SUM(CASE WHEN e.event_type = 'purchase' THEN 1 ELSE 0 END) AS total_purchases,
                COALESCE(
                    SUM(CASE WHEN e.event_type = 'purchase' THEN p.price ELSE 0.0 END),
                    0.0
                ) AS total_revenue
            FROM events e
            LEFT JOIN products p ON e.product_id = p.product_id
            """
        ).collect()[0]

        total_events = int(summary_row["total_events"] or 0)
        total_views = int(summary_row["total_views"] or 0)
        total_purchases = int(summary_row["total_purchases"] or 0)
        total_revenue = round(float(summary_row["total_revenue"] or 0.0), 2)
        avg_ticket = round(total_revenue / total_purchases, 2) if total_purchases > 0 else 0.0
        conversion_rate = round(total_purchases / total_views, 4) if total_views > 0 else 0.0

        cat_rows = spark.sql(
            """
            SELECT
                p.category AS category,
                ROUND(SUM(p.price), 2) AS revenue
            FROM events e
            JOIN products p ON e.product_id = p.product_id
            WHERE e.event_type = 'purchase'
            GROUP BY p.category
            ORDER BY revenue DESC, category ASC
            """
        ).collect()

        payload = {
            "total_events": total_events,
            "total_views": total_views,
            "total_purchases": total_purchases,
            "total_revenue": total_revenue,
            "avg_ticket": avg_ticket,
            "conversion_rate": conversion_rate,
            "revenue_by_category": [
                {"category": str(r["category"]), "revenue": float(r["revenue"])}
                for r in cat_rows
            ],
        }
        write_json_sorted(output_path, payload)
    finally:
        spark.stop()
