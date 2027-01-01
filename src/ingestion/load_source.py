"""SS-2: load the Olist CSVs into the PostgreSQL source database.

    python -m src.ingestion.load_source              # reload every table
    python -m src.ingestion.load_source --recreate   # drop and rebuild the tables first

The whole load is one transaction: it either finishes completely or changes nothing.
"""

import argparse
import csv
import time
from collections.abc import Iterator
from pathlib import Path

from psycopg import sql

from src.common.config import PROJECT_ROOT, connect_postgres

DATA_DIR = PROJECT_ROOT / "data" / "raw" / "olist"
SCHEMA_FILE = PROJECT_ROOT / "sql" / "create_source_tables.sql"

# Parents first, so foreign keys hold while loading.
TABLES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "products": "olist_products_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
}


def clean_value(column: str, value: str) -> str | None:
    """Turn blanks into NULL and restore leading zeros in five-digit zip prefixes."""
    if value == "":
        return None
    if column.endswith("zip_code_prefix"):
        return value.zfill(5)
    return value


def read_rows(path: Path) -> Iterator[list[str | None]]:
    """Yield the header, then each cleaned row. utf-8-sig drops a BOM if there is one."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader)
        yield header
        for row in reader:
            if len(row) != len(header):
                raise ValueError(
                    f"{path.name} line {reader.line_num}: "
                    f"expected {len(header)} values, found {len(row)}"
                )
            yield [clean_value(column, value) for column, value in zip(header, row, strict=True)]


def load_table(cur, table: str, path: Path) -> int:
    rows = read_rows(path)
    header = next(rows)
    statement = sql.SQL("copy shop.{} ({}) from stdin").format(
        sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, header))
    )
    sent = 0
    with cur.copy(statement) as copy:
        for row in rows:
            copy.write_row(row)
            sent += 1
    stored = cur.execute(
        sql.SQL("select count(*) from shop.{}").format(sql.Identifier(table))
    ).fetchone()[0]
    if stored != sent:
        raise RuntimeError(f"{table}: read {sent} rows but stored {stored}")
    return stored


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--recreate", action="store_true", help="drop and rebuild the source tables first"
    )
    args = parser.parse_args()

    missing = [name for name in TABLES.values() if not (DATA_DIR / name).exists()]
    if missing:
        raise SystemExit(f"Missing files in {DATA_DIR}: {', '.join(missing)}")

    names = sql.SQL(", ").join(sql.Identifier("shop", table) for table in TABLES)
    with connect_postgres() as conn, conn.cursor() as cur:
        # The files store dates as DD-MM-YYYY HH:MM.
        cur.execute("set datestyle to 'ISO, DMY'")
        if args.recreate:
            cur.execute(sql.SQL("drop table if exists {}").format(names))
        cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
        cur.execute(sql.SQL("truncate {}").format(names))
        for table, filename in TABLES.items():
            started = time.perf_counter()
            count = load_table(cur, table, DATA_DIR / filename)
            print(f"{table:<22}{count:>10,} rows  {time.perf_counter() - started:5.1f}s")
    print("Load committed.")


if __name__ == "__main__":
    main()
