# Onboarding Guide

Follow these steps to set up the ShopStream data project locally. Expect about 30 minutes.

## Prerequisites
- Python 3.12 (`python --version`)
- Git (`git --version`)
- Docker Desktop (`docker --version`)
- DuckDB CLI (`duckdb --version`)
- Free Kaggle account (for the source data)
- GitHub account with access to this repo
- OS used: Windows 11

## Setup steps
1. Clone the repo
   git clone https://github.com/vishalbalsaraf3489-DA/shopstream-data.git
   cd shopstream-data
2. Create a virtual environment
   python -m venv .venv
3. Activate it
   - Windows: .venv\Scripts\activate
   - Mac/Linux: source .venv/bin/activate
4. Install dependencies
   pip install -r requirements.txt
5. Run the linter
   ruff check .
   Expected output: "All checks passed!"
6. Install Docker Desktop
   - Download from https://www.docker.com/products/docker-desktop, install, and start it
   - Accept the prompt to enable WSL 2, then restart if asked
   - Check:
     docker --version
     docker run hello-world
   Expected output includes: "Hello from Docker!"
7. Install the DuckDB CLI
   winget install DuckDB.cli
   Open a new terminal, then check:
     duckdb --version
   Expected output: a version such as v1.x.x
8. Start the database
   - Copy the example env file and set your own password (Windows PowerShell):
     copy .env.example .env
   - Open `.env` and replace every `your_...` value with your own.
     The MinIO password needs at least 8 characters.
     `.env` is git-ignored; never commit it.
   - Start PostgreSQL, MinIO and Redpanda in the background:
     docker compose up -d --wait
   - Check it is running:
     docker compose ps
   Expected output: `shopstream-postgres`, `shopstream-minio` and `shopstream-redpanda`, all `healthy`
9. Connect to the database
     docker exec -it shopstream-postgres psql -U <your_user> -d shopstream
   Expected output: a `shopstream=#` prompt. Type `\l` to list databases, `\q` to quit.
10. Stop the database
   - Keep your data:   docker compose down
   - Wipe everything:  docker compose down -v   (deletes all volumes: tables, lake files and events)
11. Get the source data
   ShopStream's order history comes from the public Brazilian E-Commerce dataset on Kaggle
   (https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce): 9 CSVs, about 100k orders.
   The CSVs live in `data/raw/olist/`, which is git-ignored. Never commit them.
   - Set up the Kaggle CLI (one time):
     pip install kaggle
     On kaggle.com: profile → Settings → API → Create New Token. This downloads `kaggle.json`.
     Move it to C:\Users\<your-windows-name>\.kaggle\kaggle.json
     `kaggle.json` is a secret; never put it inside the repo.
   - Download and unzip:
     kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw/olist --unzip
   - No CLI? Download the zip from the dataset page in a browser and unzip it into `data\raw\olist\`.
   - Check you have all 9 files:
     dir data\raw\olist
   Expected: olist_customers_dataset.csv, olist_geolocation_dataset.csv,
   olist_order_items_dataset.csv, olist_order_payments_dataset.csv,
   olist_order_reviews_dataset.csv, olist_orders_dataset.csv, olist_products_dataset.csv,
   olist_sellers_dataset.csv, product_category_name_translation.csv
   - Check Git ignores them:
     git check-ignore -v data\raw\olist\olist_orders_dataset.csv
   Expected output: the `.gitignore` line that matches (`data/`)
12. Run the pipeline and open the dashboard
   Follow "Run the pipeline" in the README.

## Workflow
- `main` is protected, so every change needs a pull request.
- Create a branch: git checkout -b <type>/<ticket>-<short-name> (e.g. feature/SS-2-postgres)
- Commit, push, open a PR, send the PR link for review, and merge only after approval.

## Problems I hit and fixes
| Problem | Cause | Fix |
|---|---|---|
| `activate` blocked on Windows ("running scripts is disabled") | PowerShell execution policy | Set-ExecutionPolicy -Scope CurrentUser RemoteSigned |
| `.venv` showing in `git status` | Not in .gitignore | Add `.venv/` to .gitignore; if already tracked: git rm -r --cached .venv |
| Ruff reported lint errors | Unused imports / formatting | ruff check . --fix, then fix the rest manually |
| Push to main rejected | Branch protection is on (expected) | Push to a branch and open a PR |
| `docker run hello-world` fails ("cannot connect to the Docker daemon") | Docker Desktop not running | Start Docker Desktop and wait until it shows "Engine running" |
| `duckdb` not recognized after install | PATH not refreshed | Close and reopen the terminal |
| `docker compose up` fails: "port 5432 is already allocated" | Another Postgres is already running on your PC | Stop it, or set `POSTGRES_PORT=5433` in `.env` |
| Login fails after changing the password in `.env` | Postgres only reads the password the first time the volume is created | `docker compose down -v`, then `docker compose up -d` (this deletes your data) |
| `kaggle` fails: "Could not find kaggle.json" | Token not in the expected folder | Move it to C:\Users\<your-windows-name>\.kaggle\kaggle.json |
| CSVs show up in `git status` | `data/` missing from .gitignore | Add `data/` to .gitignore; if already tracked: git rm -r --cached data |

## Verify your setup
- [ ] `.venv` is active (prompt shows `(.venv)`)
- [ ] `ruff check .` passes
- [ ] `git check-ignore .venv` prints `.venv`
- [ ] `docker run hello-world` prints "Hello from Docker!"
- [ ] `duckdb --version` prints a version
- [ ] `docker compose ps` shows three healthy services
- [ ] `pytest` passes
- [ ] `data\raw\olist\` has all 9 CSVs and `git status` lists none of them