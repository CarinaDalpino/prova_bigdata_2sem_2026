from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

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
        .config("spark.jars.ivy", "/tmp/.ivy2")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    try:
        if not input_path.exists() or not input_path.is_dir():
            raise FileNotFoundError(f"Diretorio de entrada invalido: {input_path}")
        base_dir = input_path
        events_parquet = base_dir / "events.parquet"
        products_parquet = base_dir / "products.parquet"

        if not events_parquet.exists() or not products_parquet.exists():
            raise FileNotFoundError(
                f"Arquivos Parquet obrigatorios nao encontrados em {base_dir}: "
                f"events.parquet={events_parquet.exists()}, products.parquet={products_parquet.exists()}"
            )

        events_df = spark.read.parquet(str(events_parquet))
        products_df = spark.read.parquet(str(products_parquet))

        events_df.createOrReplaceTempView("events")
        products_df.createOrReplaceTempView("products")

        agg_df = spark.sql(
            """
            SELECT
                p.category AS category,
                SUM(CAST(e.price AS DOUBLE)) AS total_revenue
            FROM events e
            INNER JOIN products p
                ON CAST(e.product_id AS LONG) = CAST(p.product_id AS LONG)
            WHERE e.event_type = 'purchase'
              AND e.price IS NOT NULL
              AND p.category IS NOT NULL
            GROUP BY p.category
            ORDER BY ROUND(SUM(CAST(e.price AS DOUBLE)), 2) DESC, p.category ASC
            """
        )

        rows = [
            {
                "category": str(row["category"]),
                "revenue": fmt_two_decimals(row["total_revenue"]),
            }
            for row in agg_df.collect()
        ]
        write_csv(output_path, ["category", "revenue"], rows)
    finally:
        spark.stop()
