# Superstore Dashboard

A Flask sales analytics portal with registration, login, an interactive dashboard,
and PostgreSQL. This repository includes Docker and a three-environment GitHub Actions
CI/CD pipeline for Render.

**New to DevOps? Start with [the complete deployment walkthrough](docs/DEPLOYMENT.md).**

## Local quick start

Install Docker Desktop (Windows: use Linux containers with WSL 2).
Open the repository in VS Code and run in PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build -d --wait
docker compose ps
Invoke-RestMethod http://localhost:5000/health
```

Open http://localhost:5000/register to create an account, then log in.
Stop with `docker compose down` (keeps the database volume).

## Deployment choices

| File | Purpose |
|---|---|
| Dockerfile | Packages the Flask application in a non-root Python container. |
| docker-compose.yml | Runs the application and PostgreSQL locally. |
| .github/workflows/ci-cd.yml | Tests, Docker build/smoke check, and gated deployment. |
| scripts/deploy_render.py | Deploys the exact passing SHA and verifies Render status and health. |
| render.demo.yaml | Free, temporary DEV hosting only. |
| render.yaml | Paid DEV + STAGE + PROD, with one database per service. |

Git branches: feature → dev → stage → main (production).
GitHub environments: dev, stage, prod. Deployment is off until the corresponding
GitHub repository variable is set to true and environment credentials are configured.

The data is seeded automatically into a new empty database.
The deployment walkthrough explains the cost implications, setup order,
security limitations, troubleshooting, and rollback.

## Tests

```powershell
python -m pip install -r requirements.txt
python -m ruff check .
python -m pytest -q
```

Local tests use in-memory SQLite by default. GitHub Actions sets a dedicated
`TEST_DATABASE_URL` for its temporary PostgreSQL instance and tests the real
Docker Compose stack. Never use a hosted database for tests.
