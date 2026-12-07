# Onboarding Guide

Follow these steps to set up the ShopStream data project locally. Expect about 20 minutes.

## Prerequisites
- Python 3.12 (`python --version`)
- Git (`git --version`)
- Docker Desktop (`docker --version`)
- DuckDB CLI (`duckdb --version`)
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

## Workflow
- `main` is protected, so every change needs a pull request.
- Create a branch: git checkout -b <feature-name>
- Commit, push, open a PR, then merge.

## Problems I hit and fixes
| Problem | Cause | Fix |
|---|---|---|
| `activate` blocked on Windows ("running scripts is disabled") | PowerShell execution policy | Set-ExecutionPolicy -Scope CurrentUser RemoteSigned |
| `.venv` showing in `git status` | Not in .gitignore | Add `.venv/` to .gitignore; if already tracked: git rm -r --cached .venv |
| Ruff reported lint errors | Unused imports / formatting | ruff check . --fix, then fix the rest manually |
| Push to main rejected | Branch protection is on (expected) | Push to a branch and open a PR |
| `docker run hello-world` fails ("cannot connect to the Docker daemon") | Docker Desktop not running | Start Docker Desktop and wait until it shows "Engine running" |
| `duckdb` not recognized after install | PATH not refreshed | Close and reopen the terminal |

## Verify your setup
- [ ] `.venv` is active (prompt shows `(.venv)`)
- [ ] `ruff check .` passes
- [ ] `git check-ignore .venv` prints `.venv`
- [ ] `docker run hello-world` prints "Hello from Docker!"
- [ ] `duckdb --version` prints a version

8. Start the database
   - Copy the example env file and set your own password (Windows PowerShell):
     copy .env.example .env
   - Open `.env` and replace `your_user` and `your_password` with values you choose.
     `.env` is git-ignored; never commit it.
   - Start Postgres in the background:
     docker compose up -d
   - Check it is running:
     docker compose ps
   Expected output: `shopstream-postgres` with status `running` (or `Up`)
9. Connect to the database
     docker exec -it shopstream-postgres psql -U <your_user> -d shopstream
   Expected output: a `shopstream=#` prompt. Type `\l` to list databases, `\q` to quit.
10. Stop the database
   - Keep your data:   docker compose down
   - Wipe everything:  docker compose down -v   (deletes the volume and all tables)

| `docker compose up` fails: "port 5432 is already allocated" | Another Postgres is already running on your PC | Stop it, or change the port mapping to "5433:5432" in docker-compose.yml |
| Login fails after changing the password in `.env` | Postgres only reads the password the first time the volume is created | `docker compose down -v`, then `docker compose up -d` (this deletes your data) |

- [ ] `docker compose ps` shows `shopstream-postgres` running