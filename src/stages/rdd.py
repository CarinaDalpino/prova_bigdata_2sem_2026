from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import json
from pathlib import Path

from pyspark.sql import SparkSession

from src.io_utils import fmt_two_decimals, write_csv


def _parse_purchase_pair(line: str) -> tuple[int, float] | None:
    stripped = line.strip()
    if not stripped:
        return None
    try:
        record = json.loads(stripped)
    except json.JSONDecodeError:
        return None
    if not isinstance(record, dict):
        return None
    if str(record.get("event_type", "")) != "purchase":
        return None
    raw_user_id = record.get("user_id")
    raw_price = record.get("price")
    if raw_user_id is None or raw_price is None:
        return None
    try:
        user_id = int(raw_user_id)
        price = float(raw_price)
    except (TypeError, ValueError):
        return None
    return (user_id, price)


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
        parsed_rdd = (
            sc.textFile(str(input_path))
            .map(_parse_purchase_pair)
            .filter(lambda item: item is not None)
        )
        totals_sorted = (
            parsed_rdd.reduceByKey(lambda a, b: a + b)
            .sortBy(lambda kv: int(kv[0]), ascending=True)
            .collect()
        )
        rows = [
            {"user_id": int(user_id), "revenue": fmt_two_decimals(total)}
            for user_id, total in totals_sorted
        ]
        write_csv(output_path, ["user_id", "revenue"], rows)
    finally:
        spark.stop()
