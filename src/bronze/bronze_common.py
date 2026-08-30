"""Shared helpers for Bronze CSV → Delta ingestion."""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import current_timestamp, lit
from pyspark.sql.types import StructType

logger = logging.getLogger(__name__)

DEFAULT_CATALOG = "main"
DEFAULT_BRONZE_SCHEMA = "bronze"
DEFAULT_SOURCE_SUBDIR = "data"


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_source_base_path() -> str:
    env_path = os.getenv("PIPELINE_SOURCE_PATH")
    if env_path:
        return env_path
    return str(repo_root() / DEFAULT_SOURCE_SUBDIR)


def resolve_source_path(base_path: str, filename: str) -> str:
    """Resolve a CSV path for local filesystem or DBFS/S3-style URIs."""
    if base_path.startswith(("dbfs:", "s3:", "s3a:", "s3n:", "hdfs:")):
        return f"{base_path.rstrip('/')}/{filename}"

    path = Path(base_path)
    if not path.is_absolute():
        path = repo_root() / path
    return str(path / filename)


def qualify_table(catalog: str, schema: str, table: str) -> str:
    return f"{catalog}.{schema}.{table}"


def create_bronze_schema_if_not_exists(spark: SparkSession, catalog: str, schema: str) -> None:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")


def read_source_csv(spark: SparkSession, source_path: str, schema: StructType) -> DataFrame:
    if not _path_exists(spark, source_path):
        raise FileNotFoundError(f"Source CSV not found: {source_path}")

    return spark.read.option("header", True).schema(schema).csv(source_path)


def _path_exists(spark: SparkSession, path: str) -> bool:
    jvm = spark._jvm
    hconf = spark._jsc.hadoopConfiguration()
    fs = jvm.org.apache.hadoop.fs.FileSystem.get(hconf)
    return fs.exists(jvm.org.apache.hadoop.fs.Path(path))


def add_bronze_metadata(df: DataFrame, source_file: str) -> DataFrame:
    return df.withColumn("_ingestion_timestamp", current_timestamp()).withColumn(
        "_source_file", lit(source_file)
    )


def ingest_csv_to_bronze(
    spark: SparkSession,
    source_path: str,
    schema: StructType,
    target_table: str,
    source_file_name: str,
    catalog: str,
    bronze_schema: str,
    table_name: str,
) -> int:
    logger.info("Preparing Bronze ingestion for table %s", target_table)
    create_bronze_schema_if_not_exists(spark, catalog, bronze_schema)
    logger.info("Target Delta table: %s (mode=overwrite)", target_table)

    raw_df = read_source_csv(spark, source_path, schema)
    rows_read = raw_df.count()
    logger.info("Read %s rows from %s", rows_read, source_path)

    if rows_read == 0:
        raise ValueError(f"Source file is empty: {source_path}")

    bronze_df = add_bronze_metadata(raw_df, source_file_name)
    bronze_df.write.format("delta").mode("overwrite").saveAsTable(target_table)

    rows_written = spark.table(target_table).count()
    logger.info(
        "Bronze ingestion complete for %s: read=%s written=%s",
        table_name,
        rows_read,
        rows_written,
    )

    if rows_read != rows_written:
        raise RuntimeError(
            f"Row count mismatch for {table_name}: read={rows_read} written={rows_written}"
        )

    return rows_written


def build_arg_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--catalog",
        default=os.getenv("PIPELINE_CATALOG", DEFAULT_CATALOG),
        help="Unity Catalog name (default: env PIPELINE_CATALOG or 'main')",
    )
    parser.add_argument(
        "--schema",
        default=os.getenv("PIPELINE_BRONZE_SCHEMA", DEFAULT_BRONZE_SCHEMA),
        help="Bronze schema name (default: env PIPELINE_BRONZE_SCHEMA or 'bronze')",
    )
    parser.add_argument(
        "--source-base-path",
        default=default_source_base_path(),
        help="Base directory or URI prefix for source CSV files",
    )
    return parser
