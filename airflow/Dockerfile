FROM apache/airflow:3.1.0-python3.12

# A separate environment keeps the pipeline's packages from clashing with Airflow's.
COPY requirements-pipeline.txt /tmp/requirements-pipeline.txt
RUN python -m venv /home/airflow/pipeline \
    && /home/airflow/pipeline/bin/pip install --no-cache-dir -r /tmp/requirements-pipeline.txt

# Owned by airflow, so the named volume mounted here is writable.
RUN mkdir -p /opt/airflow/state
