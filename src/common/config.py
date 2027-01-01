"""Settings and shared clients. Values come from the environment or the local .env file."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from minio import Minio

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")  # real environment variables win over .env


def require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing setting {name}. Copy it from .env.example into .env.")
    return value


def lake_bucket() -> str:
    return os.getenv("LAKE_BUCKET", "shopstream-lake")


def kafka_bootstrap() -> str:
    return os.getenv("KAFKA_BOOTSTRAP", "127.0.0.1:19092")


def connect_postgres() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=require("POSTGRES_DB"),
        user=require("POSTGRES_USER"),
        password=require("POSTGRES_PASSWORD"),
        connect_timeout=10,
    )


def lake_client() -> Minio:
    """Return a MinIO client, creating the lake bucket on first use."""
    client = Minio(
        os.getenv("MINIO_ENDPOINT", "127.0.0.1:9000"),
        access_key=require("MINIO_ROOT_USER"),
        secret_key=require("MINIO_ROOT_PASSWORD"),
        secure=False,
    )
    if not client.bucket_exists(lake_bucket()):
        client.make_bucket(lake_bucket())
    return client
