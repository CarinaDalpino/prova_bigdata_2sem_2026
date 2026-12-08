from __future__ import annotations

import argparse
import os
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

VALID_EVENT_TYPES = ("view", "add_to_cart", "purchase")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ETL Raw -> Silver/Quarentena -> Gold")
    parser.add_argument("--local-input", type=str, default="", help="Diretorio local de entrada")
    parser.add_argument("--local-output", type=str, default="", help="Diretorio local de saida")
    parser.add_argument("--bucket_name", type=str, default=os.environ.get("BUCKET_NAME", ""), help="Bucket S3")
    parser.add_argument("--raw_prefix", type=str, default="raw")
    parser.add_argument("--silver_prefix", type=str, default="silver")
    parser.add_argument("--gold_prefix", type=str, default="gold")
    parser.add_argument("--quarantine_prefix", type=str, default="quarentena")
    args, _ = parser.parse_known_args()
    return args


def _read_events(spark: SparkSession, base_path: str):
    jsonl_path = f"{base_path.rstrip('/')}/events.jsonl"
    parquet_path = f"{base_path.rstrip('/')}/events.parquet"
    if jsonl_path.startswith("s3://") or Path(jsonl_path).exists():
        return spark.read.json(jsonl_path)
    return spark.read.parquet(parquet_path)


def _read_products(spark: SparkSession, base_path: str):
    json_path = f"{base_path.rstrip('/')}/products.json"
    parquet_path = f"{base_path.rstrip('/')}/products.parquet"
    if json_path.startswith("s3://") or Path(json_path).exists():
        return spark.read.option("multiline", "true").json(json_path)
    return spark.read.parquet(parquet_path)


def run_etl(spark: SparkSession, input_base: str, output_base: str) -> None:
    raw_events = _read_events(spark, input_base)
    raw_products = _read_products(spark, input_base)

    events_typed = (
        raw_events.withColumn("event_id_clean", F.trim(F.col("event_id").cast("string")))
        .withColumn("user_id_clean", F.trim(F.col("user_id").cast("string")))
        .withColumn("product_id_clean", F.trim(F.col("product_id").cast("string")))
        .withColumn("event_type_clean", F.lower(F.trim(F.col("event_type").cast("string"))))
        .withColumn("price_num", F.col("price").cast("double"))
        .withColumn("ts_num", F.col("ts").cast("long"))
    )

    motivo_expr = (
        F.when(
            F.col("event_id_clean").isNull()
            | (F.col("event_id_clean") == "")
            | F.col("user_id_clean").isNull()
            | (F.col("user_id_clean") == "")
            | F.col("product_id_clean").isNull()
            | (F.col("product_id_clean") == "")
            | F.col("event_type_clean").isNull()
            | (F.col("event_type_clean") == "")
            | F.col("ts_num").isNull(),
            F.lit("campo_obrigatorio_nulo_ou_vazio"),
        )
        .when(
            F.col("price_num").isNull() | (F.col("price_num") < 0.0) | (F.col("ts_num") <= 0),
            F.lit("tipo_ou_valor_invalido_price_ts"),
        )
        .when(
            ~F.col("event_type_clean").isin(*VALID_EVENT_TYPES),
            F.lit("event_type_fora_do_dominio"),
        )
        .when(
            (F.col("event_type_clean") == "purchase") & (F.col("price_num") <= 0.0),
            F.lit("compra_sem_preco_positivo"),
        )
        .otherwise(F.lit(None))
    )

    events_flagged = events_typed.withColumn("motivo_rejeicao", motivo_expr)
    events_valid_pre_dedup = events_flagged.filter(F.col("motivo_rejeicao").isNull())
    events_invalid_rules = events_flagged.filter(F.col("motivo_rejeicao").isNotNull())

    dedup_window = Window.partitionBy("event_id_clean").orderBy(
        F.col("ts_num").desc_nulls_last(),
        F.col("price_num").desc_nulls_last(),
    )
    events_ranked = events_valid_pre_dedup.withColumn("_rn", F.row_number().over(dedup_window))

    silver_events = events_ranked.filter(F.col("_rn") == 1).select(
        F.col("event_id_clean").alias("event_id"),
        F.col("user_id_clean").alias("user_id"),
        F.col("product_id_clean").alias("product_id"),
        F.col("event_type_clean").alias("event_type"),
        F.round(F.col("price_num"), 2).alias("price"),
        F.col("ts_num").alias("ts"),
    )

    dup_events = (
        events_ranked.filter(F.col("_rn") > 1)
        .drop("_rn")
        .withColumn("motivo_rejeicao", F.lit("duplicata_event_id"))
    )

    quarantine_events = events_invalid_rules.drop("_rn").unionByName(dup_events, allowMissingColumns=True)

    products_typed = (
        raw_products.withColumn("product_id_clean", F.trim(F.col("product_id").cast("string")))
        .withColumn("category_clean", F.trim(F.col("category").cast("string")))
        .withColumn("brand_clean", F.trim(F.col("brand").cast("string")))
        .withColumn("title_clean", F.trim(F.col("title").cast("string")))
        .withColumn("price_num", F.col("price").cast("double"))
    )

    products_reason = (
        F.when(
            F.col("product_id_clean").isNull()
            | (F.col("product_id_clean") == "")
            | F.col("category_clean").isNull()
            | (F.col("category_clean") == ""),
            F.lit("campo_obrigatorio_nulo_ou_vazio"),
        )
        .when(
            F.col("price_num").isNull() | (F.col("price_num") < 0.0),
            F.lit("tipo_ou_valor_invalido_price"),
        )
        .otherwise(F.lit(None))
    )

    products_flagged = products_typed.withColumn("motivo_rejeicao", products_reason)
    products_valid = products_flagged.filter(F.col("motivo_rejeicao").isNull())
    products_invalid = products_flagged.filter(F.col("motivo_rejeicao").isNotNull())

    product_window = Window.partitionBy("product_id_clean").orderBy(
        F.col("price_num").desc(),
        F.col("category_clean").asc(),
        F.coalesce(F.col("brand_clean"), F.lit("")).asc(),
        F.coalesce(F.col("title_clean"), F.lit("")).asc(),
    )
    products_ranked = products_valid.withColumn(
        "_rn", F.row_number().over(product_window)
    )

    silver_products = products_ranked.filter(F.col("_rn") == 1).select(
        F.col("product_id_clean").alias("product_id"),
        F.col("category_clean").alias("category"),
        F.col("brand_clean").alias("brand"),
        F.col("title_clean").alias("title"),
        F.round(F.col("price_num"), 2).alias("price"),
    )

    dup_products = (
        products_ranked.filter(F.col("_rn") > 1)
        .drop("_rn")
        .withColumn("motivo_rejeicao", F.lit("duplicata_product_id"))
    )

    quarantine_products = products_invalid.unionByName(
        dup_products, allowMissingColumns=True
    )

    silver_events.write.mode("overwrite").parquet(f"{output_base.rstrip('/')}/silver/events")
    silver_products.write.mode("overwrite").parquet(f"{output_base.rstrip('/')}/silver/products")
    quarantine_events.write.mode("overwrite").parquet(f"{output_base.rstrip('/')}/quarentena/events")
    quarantine_products.write.mode("overwrite").parquet(f"{output_base.rstrip('/')}/quarentena/products")

    events_for_gold = silver_events.withColumnRenamed("price", "event_price")
    products_for_gold = silver_products.withColumnRenamed("price", "product_price")

    gold_receita_categoria = (
        events_for_gold.filter(F.col("event_type") == "purchase")
        .join(products_for_gold, on="product_id", how="inner")
        .withColumn("valor_compra", F.coalesce(F.col("event_price"), F.col("product_price")))
        .groupBy("category")
        .agg(
            F.count("*").alias("total_compras"),
            F.round(F.sum("valor_compra"), 2).alias("receita_total"),
            F.round(F.avg("valor_compra"), 2).alias("ticket_medio"),
        )
        .orderBy(F.desc("receita_total"), F.asc("category"))
    )

    gold_funil_categoria = (
        events_for_gold.join(products_for_gold, on="product_id", how="left")
        .groupBy(
            F.coalesce(F.col("category"), F.lit("sem_categoria")).alias("category"),
            F.col("event_type"),
        )
        .agg(
            F.count("*").alias("total_eventos"),
            F.countDistinct("user_id").alias("usuarios_unicos"),
            F.round(F.sum("event_price"), 2).alias("valor_bruto"),
        )
        .orderBy("category", "event_type")
    )

    gold_receita_categoria.write.mode("overwrite").parquet(f"{output_base.rstrip('/')}/gold/receita_por_categoria")
    gold_funil_categoria.write.mode("overwrite").parquet(f"{output_base.rstrip('/')}/gold/funil_por_categoria")


def main() -> None:
    args = parse_args()
    spark = SparkSession.builder.appName("MercadoFacilAwsLabETL").getOrCreate()
    try:
        if args.local_input and args.local_output:
            run_etl(spark, args.local_input, args.local_output)
        else:
            if not args.bucket_name:
                raise ValueError("Informe --bucket_name ou --local-input e --local-output.")
            s3_base = f"s3://{args.bucket_name}"
            run_etl(spark, f"{s3_base}/{args.raw_prefix}", s3_base)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
