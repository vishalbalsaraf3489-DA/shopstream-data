"""Write Arrow tables to the data lake as Parquet."""

import io

import pyarrow as pa
import pyarrow.parquet as pq
from minio import Minio

from src.common.config import lake_bucket


def write_parquet(client: Minio, table: pa.Table, key: str) -> None:
    """Upload one Parquet object. Writing the same key again replaces it."""
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="zstd")
    size = buffer.tell()
    buffer.seek(0)
    client.put_object(lake_bucket(), key, buffer, size)
