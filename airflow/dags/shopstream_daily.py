"""Daily refresh: source database and events -> lake -> tested marts -> dashboards."""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PYTHON = "/home/airflow/pipeline/bin/python"
DBT = "/home/airflow/pipeline/bin/dbt"

with DAG(
    dag_id="shopstream_daily",
    description=__doc__,
    schedule="0 5 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,  # DuckDB allows one writer
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=1),
        "execution_timeout": timedelta(minutes=30),
        "cwd": "/opt/shopstream",
        "append_env": True,
    },
    tags=["shopstream"],
):
    extract = BashOperator(
        task_id="extract_orders",
        bash_command=f"{PYTHON} -m src.ingestion.extract_to_lake "
        "--load-date {{ dag_run.run_after.strftime('%Y-%m-%d') }}",
    )
    events = BashOperator(
        task_id="consume_clickstream",
        bash_command=f"{PYTHON} -m src.streaming.consume_to_lake",
    )
    build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{DBT} build --project-dir dbt --profiles-dir dbt",
    )
    publish = BashOperator(
        task_id="publish_marts",
        bash_command=f"{PYTHON} -m src.warehouse.publish_marts",
    )
    [extract, events] >> build >> publish
