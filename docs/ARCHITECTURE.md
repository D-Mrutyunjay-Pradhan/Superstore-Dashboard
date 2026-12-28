# Architecture

```text
Browser -> Flask routes/session -> SQLAlchemy -> PostgreSQL
                       |                 |
                       +-> /api/analytics +-> superstore_orders
                       +-> Plotly dashboard (same-page iframe)
```

`app.py` owns HTTP flow and authentication. `models.py` defines users, audit logs, and the imported order fact table. `seed_db.py` creates missing tables and performs a no-op when data already exists. The browser requests filtered aggregates and renders charts with Plotly; no credentials or SQL are exposed to the client.

The current seed guard is intentionally conservative: it skips loading when any `row_id` exists. If a partial import is interrupted, clear remediation should be performed through a reviewed migration/maintenance job rather than silently duplicating records.
