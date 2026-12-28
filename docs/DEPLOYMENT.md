# Deployment

## Local Docker

1. Copy `.env.example` to `.env` and set a strong `FLASK_SECRET_KEY` and PostgreSQL password.
2. Run `docker compose up --build`.
3. Open `http://localhost:5000/login`; verify `http://localhost:5000/health`.

## Render

`render.yaml` creates a PostgreSQL database and Docker web service. Set the blueprint up from the repository; Render supplies `DATABASE_URL`, and `config.py` normalizes both `postgres://` and `postgresql://` forms. Enable the optional `RENDER_DEPLOY_HOOK` GitHub secret only when automatic deployment is desired.

## Security checklist

- Replace every local/default secret before deployment.
- Keep `.env` out of source control and rotate secrets through the platform secret store.
- Set `SESSION_COOKIE_SECURE=true` behind HTTPS.
- Restrict database networking and backups according to the hosting provider.
- Add CSRF protection/rate limiting at the edge before exposing the registration and login forms to an untrusted public audience.
