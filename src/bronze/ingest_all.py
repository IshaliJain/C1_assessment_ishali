"""Orchestrate Bronze ingestion for all three source CSV files."""

from __future__ import annotations

import logging

from pyspark.sql import SparkSession

from src.bronze.bronze_common import build_arg_parser, configure_logging
from src.bronze.ingest_tasks import ingest_customers, ingest_orders, ingest_products

logger = logging.getLogger(__name__)


def ingest_all(
    spark: SparkSession,
    catalog: str,
    bronze_schema: str,
    source_base_path: str,
) -> dict[str, int]:
    logger.info(
        "Starting Bronze ingestion for catalog=%s schema=%s source_base=%s",
        catalog,
        bronze_schema,
        source_base_path,
    )

    counts = {
        "bronze_customers": ingest_customers(spark, catalog, bronze_schema, source_base_path),
        "bronze_orders": ingest_orders(spark, catalog, bronze_schema, source_base_path),
        "bronze_products": ingest_products(spark, catalog, bronze_schema, source_base_path),
    }

    logger.info("Bronze ingestion summary: %s", counts)
    return counts


def main() -> None:
    configure_logging()
    parser = build_arg_parser("Ingest all Bronze source CSV files into Delta tables")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("bronze_ingest_all").getOrCreate()
    ingest_all(spark, args.catalog, args.schema, args.source_base_path)


if __name__ == "__main__":
    main()
