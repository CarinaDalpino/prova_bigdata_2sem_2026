from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import json
from collections import defaultdict
from pathlib import Path

from pyspark.sql import SparkSession

from src.io_utils import fmt_two_decimals, write_csv


def run_rdd(input_path: Path, output_path: Path) -> None:
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    spark = (
        SparkSession.builder.appName("MercadoFacilRDD")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    sc = spark.sparkContext

    try:
        catalog_path = input_path.parent / "products.json"
        catalog_docs = json.loads(catalog_path.read_text(encoding="utf-8"))
        product_map: dict[int, tuple[str, float]] = {
            int(item["product_id"]): (str(item["category"]), float(item["price"]))
            for item in catalog_docs
        }
        broadcast_catalog = sc.broadcast(product_map)

        raw_lines = sc.textFile(str(input_path))
        purchase_pairs = (
            raw_lines.map(lambda line: line.strip())
            .filter(lambda line: bool(line))
            .map(json.loads)
            .filter(lambda ev: str(ev.get("event_type", "")) == "purchase")
            .map(lambda ev: (int(ev["product_id"]), int(ev.get("quantity", 1))))
            .mapPartitions(
                lambda part: [
                    (
                        broadcast_catalog.value[pid][0],
                        broadcast_catalog.value[pid][1] * qty,
                    )
                    for pid, qty in part
                    if pid in broadcast_catalog.value
                ]
            )
        )

        totals: dict[str, float] = defaultdict(float)
        for category, amount in purchase_pairs.collect():
            totals[category] += float(amount)

        ordered = sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))
        rows = [
            {"category": category, "revenue": fmt_two_decimals(revenue)}
            for category, revenue in ordered
        ]
        write_csv(output_path, ["category", "revenue"], rows)
    finally:
        spark.stop()
