# Onboarding Guide

Follow these steps to set up the project locally. Expect about 15 minutes.

## Prerequisites
- Python <3.x> (`python --version`)
- Git (`git --version`)
- GitHub account with access to this repo
- OS used: <Windows 11 / macOS / Ubuntu>

## Setup steps
1. Clone the repo
   git clone https://github.com/<user>/<repo>.git
   cd <repo>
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

## Verify your setup
- [ ] `.venv` is active (prompt shows `(.venv)`)
- [ ] `ruff check .` passes
- [ ] `git check-ignore .venv` prints `.venv`