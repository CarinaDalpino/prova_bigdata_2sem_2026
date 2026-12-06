
from __future__ import annotations

import os

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

import json
import shutil
import tempfile
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    IntegerType,
    LongType,
    DecimalType,
)

from src.io_utils import write_csv


def run_stream(input_path: Path, output_path: Path) -> None:
    schema = StructType([
        StructField("event_id", StringType(), True),
        StructField("user_id", IntegerType(), True),
        StructField("product_id", IntegerType(), True),
        StructField("event_type", StringType(), True),
        StructField("price", DecimalType(10, 2), True),
        StructField("ts", LongType(), True),
    ])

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
    checkpoint_dir = tmp_root / "checkpoint"
    stream_in.mkdir(parents=True, exist_ok=True)

    try:
        batch_size = 5
        batch_lines = []
        file_idx = 0

        with input_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                raw = line.strip()
                if not raw:
                    continue

                json.loads(raw)
                batch_lines.append(raw)

                if len(batch_lines) >= batch_size:
                    batch_file = stream_in / f"events_{file_idx:06d}.json"
                    batch_file.write_text(
                        "\n".join(batch_lines) + "\n",
                        encoding="utf-8",
                    )
                    batch_lines.clear()
                    file_idx += 1

        if batch_lines:
            batch_file = stream_in / f"events_{file_idx:06d}.json"
            batch_file.write_text(
                "\n".join(batch_lines) + "\n",
                encoding="utf-8",
            )

        events_df = (
            spark.readStream
            .schema(schema)
            .option("maxFilesPerTrigger", 10)
            .json(str(stream_in))
        )

        aggregated_df = (
            events_df
            .groupBy("event_type")
            .count()
        )

        query = (
            aggregated_df.writeStream
            .format("memory")
            .queryName("event_counts")
            .outputMode("complete")
            .option("checkpointLocation", str(checkpoint_dir))
            .trigger(availableNow=True)
            .start()
        )

        query.awaitTermination()
        print(f"Micro-lotes processados: {len(query.recentProgress)}")

        result_df = spark.sql("""
            SELECT event_type, count
            FROM event_counts
            ORDER BY event_type ASC
        """)

        rows = [
            {
                "event_type": str(row["event_type"]),
                "count": int(row["count"]),
            }
            for row in result_df.collect()
        ]

        write_csv(output_path, ["event_type", "count"], rows)

    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
        spark.stop()
