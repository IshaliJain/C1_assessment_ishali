"""Bronze ingestion: orders.csv → Delta bronze_orders."""

from __future__ import annotations

from pyspark.sql import SparkSession

from src.bronze.bronze_common import build_arg_parser, configure_logging
from src.bronze.ingest_tasks import ingest_orders


def main() -> None:
    configure_logging()
    parser = build_arg_parser("Ingest orders.csv into Bronze Delta table")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("bronze_ingest_orders").getOrCreate()
    ingest_orders(spark, args.catalog, args.schema, args.source_base_path)


if __name__ == "__main__":
    main()
