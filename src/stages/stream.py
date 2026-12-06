from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import json
import shutil
import tempfile
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.io_utils import write_csv


def run_stream(input_path: Path, output_path: Path) -> None:
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    spark = (
        SparkSession.builder.appName("MercadoFacilStream")
        .master("local[*]")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    tmp_root = Path(tempfile.mkdtemp(prefix="mf_stream_"))
    stream_in = tmp_root / "in"
    stream_in.mkdir(parents=True, exist_ok=True)

    try:
        with input_path.open("r", encoding="utf-8") as fh:
            batch_idx = 0
            for line in fh:
                raw = line.strip()
                if not raw:
                    continue
                record = json.loads(raw)
                batch_dir = stream_in / f"batch_{batch_idx:06d}"
                batch_dir.mkdir(parents=True, exist_ok=True)
                (batch_dir / "event.json").write_text(
                    json.dumps({"event_type": str(record["event_type"])}) + "\n",
                    encoding="utf-8",
                )
                batch_idx += 1

        events_df = spark.read.option("recursiveFileLookup", "true").json(str(stream_in))
        aggregated_df = (
            events_df.groupBy("event_type")
            .agg(F.count("*").alias("count"))
            .orderBy(F.col("event_type").asc())
        )
        rows = [
            {"event_type": str(r["event_type"]), "count": int(r["count"])}
            for r in aggregated_df.collect()
        ]
        write_csv(output_path, ["event_type", "count"], rows)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
        spark.stop()
