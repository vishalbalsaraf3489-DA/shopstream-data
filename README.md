# ShopStream Data Platform

An end-to-end data engineering project for **ShopStream**, a fictional online marketplace.
The goal: give Finance, Marketing, Operations and Product one trusted, tested, daily-refreshed
source for revenue, orders, delivery performance and customer behaviour.

The project is built ticket by ticket, the way a real data team works: every change goes
through a branch, a pull request and a code review.

## Architecture (target)

```
PostgreSQL (orders)  ──► Python batch extract ──┐
                                                ├──► Data lake (MinIO, Parquet) ──► DuckDB + dbt ──► Dashboards
Clickstream events   ──► Kafka (Redpanda) ──────┘
                    Orchestrated by Airflow · Tested with dbt tests · CI with GitHub Actions
```

## Tech stack

| Layer | Tool |
|---|---|
| Source database | PostgreSQL 16 (Docker) |
| Ingestion | Python |
| Streaming | Redpanda (Kafka API) |
| Data lake | MinIO (S3-compatible) |
| Warehouse | DuckDB |
| Transformation and tests | dbt |
| Orchestration | Airflow |
| Containers | Docker Compose |
| CI/CD | GitHub Actions |

## Getting started

Full setup steps are in [docs/onboarding.md](docs/onboarding.md). Short version:

```bash
git clone https://github.com/vishalbalsaraf3489-DA/shopstream-data.git
cd shopstream-data
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env  (then set your own values)
docker compose up -d
```

## Project status

| Ticket | Description | Status |
|---|---|---|
| SS-1 | Development environment and repo setup | Done |
| SS-2 | PostgreSQL in Docker + source data loader | In progress |
| SS-3 | Data discovery and data dictionary | To do |
| SS-4 | Clickstream event generator | To do |

## Repository structure

```
shopstream-data/
├── docs/                 # onboarding, data dictionary, design docs, runbooks
├── docker-compose.yml    # local services (PostgreSQL, more to come)
├── .env.example          # template for local secrets (copy to .env)
└── requirements.txt      # Python dependencies
```