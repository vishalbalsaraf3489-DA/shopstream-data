"""Batch extract: copy every source table from PostgreSQL to the lake as Parquet.

    python -m src.ingestion.extract_to_lake [--load-date YYYY-MM-DD]

Each run writes a full snapshot to raw/shop/<table>/load_date=<date>/<table>.parquet.
Running it again for the same date replaces that snapshot.
"""

import argparse
from datetime import UTC, date, datetime

import psycopg
import pyarrow as pa
from psycopg import sql

from src.common.config import connect_postgres, lake_client
from src.common.lake import write_parquet
from src.ingestion.load_source import TABLES

ARROW_TYPES = {
    "text": pa.string(),
    "int4": pa.int32(),
    "float8": pa.float64(),
    "numeric": pa.decimal128(12, 2),
    "timestamp": pa.timestamp("us"),
}
BATCH_ROWS = 100_000


def read_table(conn: psycopg.Connection, table: str) -> pa.Table:
    """Read a table in batches through a server-side cursor to keep memory low."""
    with conn.cursor(name=f"extract_{table}") as cur:
        cur.itersize = BATCH_ROWS
        cur.execute(sql.SQL("select * from shop.{}").format(sql.Identifier(table)))
        schema = pa.schema(
            (col.name, ARROW_TYPES[conn.adapters.types[col.type_code].name])
            for col in cur.description
        )
        batches = []
        while rows := cur.fetchmany(BATCH_ROWS):
            columns = zip(*rows, strict=True)
            arrays = [pa.array(c, type=f.type) for c, f in zip(columns, schema, strict=True)]
            batches.append(pa.RecordBatch.from_arrays(arrays, schema=schema))
    return pa.Table.from_batches(batches, schema=schema)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--load-date", type=date.fromisoformat, default=datetime.now(UTC).date())
    args = parser.parse_args()

    client = lake_client()
    with connect_postgres() as conn:
        # One snapshot for all tables, so an order never arrives without its items.
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        conn.read_only = True
        for table in TABLES:
            data = read_table(conn, table)
            if data.num_rows == 0:
                raise SystemExit(f"shop.{table} is empty. Run src.ingestion.load_source first.")
            key = f"raw/shop/{table}/load_date={args.load_date}/{table}.parquet"
            write_parquet(client, data, key)
            print(f"{table:<22}{data.num_rows:>10,} rows -> {key}")


if __name__ == "__main__":
    main()
