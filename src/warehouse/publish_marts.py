"""Publish the tested marts from DuckDB to the lake for dashboards.

    python -m src.warehouse.publish_marts

Run it after `dbt build` succeeds. Dashboards read these files, so they never show data
that failed a test and never lock the warehouse file.
"""

import os

import duckdb

from src.common.config import PROJECT_ROOT, lake_client
from src.common.lake import write_parquet


def main() -> None:
    path = os.getenv("WAREHOUSE_PATH", str(PROJECT_ROOT / "data" / "warehouse.duckdb"))
    client = lake_client()
    with duckdb.connect(path, read_only=True) as conn:
        names = conn.execute(
            "select table_name from information_schema.tables "
            "where table_schema = 'marts' order by table_name"
        ).fetchall()
        if not names:
            raise SystemExit(f"No marts in {path}. Run dbt build first.")
        for (name,) in names:
            table = conn.sql(f'select * from marts."{name}"').to_arrow_table()
            write_parquet(client, table, f"marts/{name}.parquet")
            print(f"{name:<28}{table.num_rows:>10,} rows")


if __name__ == "__main__":
    main()
