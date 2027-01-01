# ShopStream Data Platform

An end-to-end data engineering project for **ShopStream**, a fictional online marketplace.
The goal: give Finance, Marketing, Operations and Product one trusted, tested, daily-refreshed
source for revenue, orders, delivery performance and customer behaviour.

![Finance dashboard: revenue, orders and revenue by month](assets/dashboard_finance.png)

## At a glance

- **1.55 million rows** loaded from 9 source files into PostgreSQL
- **342,510 website events** streamed through Kafka
- **18 dbt models** checked by **46 data tests**, plus 23 unit tests
- **Daily Airflow run**; dashboards only receive data that passed every test

The orders are real public data (Olist, Brazil, 2016 to 2018). The website browsing data is
simulated.

## What the data shows

- **Late deliveries get worse reviews.** Late orders average 2.27 stars; orders on time average 4.29.
- **March 2018 was the worst month.** 19.0% of its delivered orders were late, against 6.8% overall.
- **Location matters.** 21.4% of deliveries to Alagoas were late, against 4.5% to São Paulo.
- **Few customers return.** Only 3.0% of customers ordered more than once.

![Operations dashboard: late deliveries by month](assets/dashboard_operations.png)

## Architecture

```
PostgreSQL (orders)  ──► Python batch extract ──┐
                                                ├──► Data lake (MinIO, Parquet) ──► DuckDB + dbt ──► Dashboards
Clickstream events   ──► Kafka (Redpanda) ──────┘
                    Orchestrated by Airflow · Tested with dbt tests and pytest
```

## Engineering decisions

| Problem | Solution |
|---|---|
| Joining order items directly to payments repeats rows and overstates order value by R$ 723,134 (4.6%) | Each table is reduced to one row per order before joining, and a test compares the totals with the source |
| A crash while reading events could lose data | Files are saved before the Kafka offset is committed. Events may repeat but are never skipped, and repeats are removed by `event_id` |
| One malformed event could stop the stream | Events are validated, and bad ones go to a quarantine folder with the reason |
| Failed jobs get run again | Every step is safe to repeat: loads are one transaction and daily snapshots are replaced, not appended |
| Dates were day first, zip codes had lost leading zeros, and some ids repeat | Found by profiling the files first, then handled in the loader and table keys |
| Dashboards could show untested data | Marts are published only after all tests pass |

## Data model

| Table | One row per |
|---|---|
| `fct_orders` | order, with revenue, delivery time and review score |
| `fct_order_items` | order line |
| `fct_sessions` | website session |
| `dim_customers` | person (the source creates a new customer id for every order) |
| `mart_daily_revenue`, `mart_category_revenue` | day; month and category (Finance) |
| `mart_delivery_performance` | month and state (Operations) |
| `mart_channel_performance` | day, channel and device (Marketing) |
| `mart_customer_cohorts` | first-order month and months since (Product) |

Revenue is item price plus freight, excluding canceled and unavailable orders.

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
| Dashboards | Streamlit |

## Getting started

```bash
git clone https://github.com/vishalbalsaraf3489-DA/shopstream-data.git
cd shopstream-data
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env  (then set your own values)
docker compose up -d --wait
```

## Run the pipeline

Download the [Olist dataset from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
and unzip its 9 CSV files into `data/raw/olist/`. Then run from the project root:

```bash
python -m src.ingestion.load_source          # CSVs -> PostgreSQL
python -m src.streaming.generate_events      # simulated events -> Kafka
python -m src.ingestion.extract_to_lake      # PostgreSQL -> lake
python -m src.streaming.consume_to_lake      # Kafka -> lake
dotenv run -- dbt build --project-dir dbt --profiles-dir dbt   # lake -> tested marts
python -m src.warehouse.publish_marts        # marts -> lake, for the dashboard
streamlit run dashboard/app.py
```

To run it daily with Airflow, use `docker compose --profile airflow up -d --build`, open
http://127.0.0.1:8080 and switch on `shopstream_daily`.

## Checks

```bash
ruff check .
pytest
dotenv run -- dbt build --project-dir dbt --profiles-dir dbt   # needs the services and lake data
```

## Repository structure

```
shopstream-data/
├── airflow/              # Airflow image and the daily DAG
├── assets/               # README images
├── dashboard/            # Streamlit app
├── dbt/                  # staging models, marts and data tests
├── docs/                 # onboarding
├── sql/                  # source database schema
├── src/
│   ├── common/           # settings and shared clients
│   ├── ingestion/        # CSV loader and batch extract
│   ├── streaming/        # event generator and lake writer
│   └── warehouse/        # publishes marts for dashboards
├── tests/                # unit tests
├── docker-compose.yml    # PostgreSQL, MinIO, Redpanda, Airflow
├── .env.example          # template for local secrets (copy to .env)
└── requirements.txt      # Python dependencies (requirements-pipeline.txt is the Airflow subset)
```
