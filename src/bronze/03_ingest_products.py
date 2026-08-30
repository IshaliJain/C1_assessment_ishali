"""Bronze ingestion: products.csv → Delta bronze_products."""

from __future__ import annotations

from pyspark.sql import SparkSession

from src.bronze.bronze_common import build_arg_parser, configure_logging
from src.bronze.ingest_tasks import ingest_products


def main() -> None:
    configure_logging()
    parser = build_arg_parser("Ingest products.csv into Bronze Delta table")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("bronze_ingest_products").getOrCreate()
    ingest_products(spark, args.catalog, args.schema, args.source_base_path)


if __name__ == "__main__":
    main()
