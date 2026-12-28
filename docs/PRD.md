# Product Requirements

## Goal

Provide an authenticated, server-hosted Superstore analytics workspace. Unauthenticated users go directly to `/login`; authenticated users reach a dashboard shell and open the interactive analytics view in the same browser page.

## Functional requirements

- Register and sign in with a hashed password stored in PostgreSQL.
- Protect the dashboard and analytics API with a signed Flask session.
- Seed the bundled `Sample - Superstore.csv` into `superstore_orders` once, safely and idempotently.
- Provide four tabs, server-side filter queries, reset/preset controls, KPI cards, charts, a state map, and a matrix table.
- Expose `/health` without credentials and report PostgreSQL reachability.

## Non-functional requirements

Secrets come from environment variables. Database access uses SQLAlchemy ORM/query builders; the analytics API applies filters in memory only after a bounded dataset query. The production container runs as a non-root user and uses Gunicorn.
