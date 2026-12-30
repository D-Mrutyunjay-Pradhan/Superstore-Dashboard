# Beginner's DevOps walkthrough — Superstore Dashboard

For Windows, VS Code, GitHub and Render. No prior Docker or CI/CD experience assumed.
Repository: https://github.com/D-Mrutyunjay-Pradhan/Superstore-Dashboard

## 1. Understand what you're building

- **Docker image:** a packaged, repeatable version of the Flask app, including Python and dependencies.
- **Container:** a running image. The web container and the PostgreSQL container are separate locally.
- **Docker Compose:** starts both containers, connects them on a private local network, and preserves database records in a volume.
- **GitHub:** stores the code and its version history.
- **CI (continuous integration):** checks pull requests and pushes, tests the code against PostgreSQL, then builds and starts the real container and checks its endpoints.
- **CD (continuous delivery/deployment):** after all CI jobs pass, a branch-specific deployment job calls Render, requests the exact Git commit, waits for success, and checks the live app.
- **Render:** runs the app on the internet as a Docker Web Service and provides managed PostgreSQL.
- **Blueprint:** the YAML configuration file that declares Render resources.

| Git branch | GitHub environment | Render Web Service | Database | Purpose |
|---|---|---|---|---|
| dev | dev | superstore-dev | superstore-dev-db | New features / experiments |
| stage | stage | superstore-stage | superstore-stage-db | Final release testing |
| main | prod | superstore-prod | superstore-prod-db | Public portfolio/live application |

The initial Render service creation is a one-time bootstrap; subsequent app deployments
are gated by GitHub Actions. Render builds the Dockerfile from the exact Git SHA that CI
tested, not a shared prebuilt image digest. For advanced artifact promotion, later use
a registry such as GHCR and promote an immutable digest; it isn't required here.

## 2. Pick an infrastructure budget BEFORE clicking Deploy Blueprint

- **Recommended learning path:** choose `render.demo.yaml` for one free DEV web
  service and one free DEV database. Stage / prod branches, CI checks, and environment
  configurations will be ready, but they are not hosted until you provision those services.
  Use local Docker to test further.
- **Full hosted setup:** choose `render.yaml` for three paid web services and
  three paid PostgreSQL instances, each with its own credentials and database.
  Do NOT apply both Blueprints unchanged; the duplicate dev names may create separate resources.
- Free PostgreSQL is limited to one per workspace and expires after 30 days; export your
  records before expiration. Free web services sleep after inactivity and share 750
  free running instance hours per workspace per month. Do not use free instances for
  a real production deployment.
- Published example rates: 3 × $7/month web + 3 × $6/month PostgreSQL compute +
  3 × 1 GB × $0.30/GB/month storage ≈ **$39.90/month** before any usage overage,
  taxes, or other charges. Check the actual Render estimate before approving.
  These are entry-sized services; increase resources if memory/load requires it.
- The Blueprint uses top-level services instead of putting all three environments in
  one Render project. Hobby workspaces allow only two environments per project.
  Optional Render project organization is separate from the GitHub environments.
- Singapore is selected for the web services and databases (same region). Do not
  change a DB region without planning data migration.

Pricing: https://render.com/pricing
Free limits: https://render.com/docs/free
Projects: https://render.com/docs/projects
Blueprint specification: https://render.com/docs/blueprint-spec

## 3. Install your tools

1. Install Git for Windows: https://git-scm.com/download/win
2. Install VS Code: https://code.visualstudio.com/download
3. Install Docker Desktop: https://docs.docker.com/desktop/setup/install/windows-install/
   Use the WSL 2 backend and Linux containers. If the installer requires WSL 2, open
   PowerShell as Administrator, run `wsl --install`, restart if requested, then launch
   Docker Desktop. Enable hardware virtualization if the machine requires it.
4. Open Docker Desktop and wait for the engine to start.
5. Open VS Code > Terminal > New Terminal and select PowerShell. Verify:

```powershell
git --version
docker --version
docker compose version
docker info
```

You need GitHub sign-in permission to push to your repo. No Python or PostgreSQL
installation on Windows is required for the Docker path. For bare-Python tests,
install Python 3.12 separately.

## 4. Put the updated files into your GitHub repository

Keep your existing project folder as a backup. The delivery ZIP deliberately excludes
.env, the unusual '-files .env', .git, caches, and local database files. It preserves
the application assets and dataset. It does not rewrite Git history.

In PowerShell, choose a parent folder that does not already contain a folder named
Superstore-Dashboard. Clone into a fresh working copy:

```powershell
cd "$HOME\Documents"
git clone https://github.com/D-Mrutyunjay-Pradhan/Superstore-Dashboard.git
cd Superstore-Dashboard
git switch main
git pull --ff-only origin main
git status
code .
```

Download the updated ZIP to Downloads. From the **root of the cloned repository**:

```powershell
Expand-Archive -LiteralPath "$HOME\Downloads\Superstore-Dashboard-deployment.zip" -DestinationPath . -Force
git status --short
git diff --stat
```

If your download has a different filename/path, use that exact path. The ZIP has
files at its root, including .github/workflows/ci-cd.yml. Keep the clone's .git
directory. Do not overwrite unrelated changes from other developers; compare
git diff before committing.

Check that sensitive files are ignored and never staged:

```powershell
git check-ignore .env "-files .env"
git ls-files -- .env "-files .env"
```

The second command should print nothing. The original supplied repository's local
history did not show those files as tracked, but the live remote was not verified.
If you have ever committed a real credential, remove it from tracking and rotate it
with its provider; .gitignore alone does not remove existing Git history.

## 5. Run the application locally first

From the repository root:

```powershell
Copy-Item .env.example .env
docker compose up --build -d --wait
docker compose ps
Invoke-RestMethod http://localhost:5000/health
```

Expected health: status = ok, database = reachable, environment = local.
Open http://localhost:5000/register, create a test account, sign in, click Dashboard,
and test filters. The bundled CSV has 9,994 rows and seeds an empty database during
startup. The database volume persists account/data records across container restarts.

**Important:** .env.example contains intentionally local-only defaults; do not use
them on Render. Docker Compose injects the correct internal DATABASE_URL using
the `db` hostname. For a stronger local secret, use random URL-safe values in .env.
Docker's host port binds to 127.0.0.1, so the app is not exposed to your LAN by default.

Useful commands:

```powershell
docker compose logs -f web
docker compose down
docker compose up -d --wait
```

If port 5000 is occupied, set PORT=5001 in .env and use http://localhost:5001.
**Warning:** `docker compose down --volumes` deletes the local database and
all its users. Only use that command when you intentionally want a fresh database.
The CI workflow uses it only for disposable CI containers.

## 6. Push the setup and create branches

After local testing and reviewing the diff:

```powershell
git add -A
git diff --cached --name-only
git commit -m "Set up Docker and three-environment Render CI/CD"
git push origin main
```

This is the one-time bootstrap push before applying branch protection.
If the repo already has protections, don't bypass them; coordinate an initial
release with the existing branch policies.

Create dev and stage from the prepared main commit (only if they do not exist):

```powershell
git switch -c dev
git push -u origin dev
git switch main
git switch -c stage
git push -u origin stage
git switch dev
```

If a branch already exists remotely, fetch/switch to it and merge the prepared
configuration rather than overwriting it. Do not force-push.
On GitHub, open Actions > CI/CD. All three branches should run the policy check,
PostgreSQL tests and Docker smoke test. Deploy intentionally shows Skipped until
configured. Wait for successful checks on all branches before provisioning Render.

## 7. Create a new Render account

1. Visit https://dashboard.render.com/ and choose Sign Up / Get Started.
2. Choose GitHub sign-in (recommended because your code is there), or use email and
   later connect GitHub. Complete verification if prompted. Do not share credentials.
3. Authorize Render GitHub access. Choose only the Superstore-Dashboard repo
   where the installation screen offers repository-specific access.
4. Render automatically creates a Hobby workspace for a new account. Confirm the
   workspace is the one you want. Do not upgrade or add paid resources until ready.
5. If your repo is not visible, open Render Account Settings > Account Security >
   Git Deployment Credentials > Add credential, authorize GitHub, and ensure the
   Render GitHub app has access to that repository.

Official walkthrough: https://render.com/docs/your-first-deploy
Git provider setup: https://render.com/docs/git-provider

## 8. Create Render resources using the Blueprint

1. Render Dashboard > New > Blueprint.
2. Select the connected GitHub repository Superstore-Dashboard. Use the **connected
   GitHub repository**, not the public Git URL input.
3. Choose Blueprint name (e.g. superstore-demo or superstore-full), branch main.
4. Set Blueprint Path:
   - **Free learning:** render.demo.yaml (creates only the dev pair)
   - **Full three environments:** render.yaml (paid, creates all three pairs)
5. Review names, region, plans, databases, and projected charges. Click Deploy
   Blueprint only if you agree. For the free demo do not accept a paid resource.
6. Once provisioned, open each Web Service. Verify its linked branch and
   Runtime Docker. The Blueprint sets health check /health and Auto-Deploy Off.
   Also open the Blueprint Settings and set **Auto Sync = No** so a future
   configuration-file push cannot bypass your GitHub deployment gates.
   Review and sync infrastructure changes deliberately.
7. Confirm that the service Environment shows APP_ENV, DATABASE_URL,
   FLASK_SECRET_KEY, SESSION_COOKIE_SECURE=true, and WEB_CONCURRENCY=1.
   The database is injected automatically, no passwords in GitHub or Dockerfile.
   Render automatically provides its PORT (the app listens on it).
8. Open the service's actual public URL. Add /health and verify status ok,
   database reachable, and environment dev/stage/prod as appropriate.
   Use /register and /login to test each environment separately.
9. Record the actual public URL and service ID (looks like srv-...). The service
   ID is on the service page / its Render dashboard URL or settings. Do not use
   the database ID.

The Blueprint's initial provisioning deploy is not run by GitHub Actions; subsequent
application changes will go through CI/CD. Do not manually deploy untested commits.
For the free option, do not apply the paid Blueprint on top of the demo without
planning migration/adoption of the old resources (and backups); it can create a
duplicate dev pair. To stop charges or remove demo resources, review Render's
Blueprint and deletion guidance; do not delete a DB until its required data is backed up.

Blueprint walkthrough: https://render.com/docs/infrastructure-as-code

## 9. Set up GitHub Environments and secrets

Go to the GitHub repository > Settings > Environments.
Create exactly three environments: dev, stage, prod.

For each, under Deployment branches and tags select Selected branches and tags,
then add a branch rule:

| Environment | Allowed branch |
|---|---|
| dev | dev |
| stage | stage |
| prod | main |

For production, enable Required reviewers if your GitHub plan supports it.
Select a trusted reviewer. If this is your solo learning repo, you can select
yourself and leave Prevent self-review off; for a team, require an independent
reviewer and enable Prevent self-review.

If the repo is private on GitHub Free, environments may not be supported.
Use a supported paid GitHub plan or only make the repo public if you explicitly
intend to disclose the source and have verified it contains no secrets or private data.
Required reviewers on Free/Pro/Team are generally available for public repositories.

### Render API key

For each hosted environment, in Render Account Settings > API Keys > Create API key:
name e.g. superstore-dev-ci, select the workspace, clear unrelated permissions,
grant Deploys > Run (includes deployment status read), then Generate API key.
Copy the key directly to GitHub. It is a secret, not a file or application variable.
Render keys are workspace-scoped; separate keys aid rotation but are not
per-service isolation. Use separate workspaces if strict credential isolation is needed.

Back in GitHub Settings > Environments > dev (repeat for stage and prod when hosted):

| Where | Name | Value |
|---|---|---|
| Environment secrets | RENDER_API_KEY | copied key |
| Environment variables | RENDER_SERVICE_ID | actual web service ID, srv-... |
| Environment variables | RENDER_APP_URL | actual HTTPS web URL, no /health suffix |

Do not put these in the repo or chat. Do not put FLASK_SECRET_KEY / DATABASE_URL
there: those belong to Render's app environment.

### Enable CD only after provisioning

GitHub Settings > Secrets and variables > Actions > Variables > New repository variable.

| Repository variable | Value when corresponding host exists |
|---|---|
| DEPLOY_DEV | true |
| DEPLOY_STAGE | true |
| DEPLOY_PROD | true |

These are **repository** variables, not individual environment variables.
Leave the stage/prod variables absent or false until provisioned.
This prevents accidental deploys and supports the free-dev-only path.

GitHub Environments: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
Render API keys: https://render.com/docs/api-keys
Render trigger API: https://api-docs.render.com/reference/create-deploy
Render deploy status: https://api-docs.render.com/reference/retrieve-deploy

## 10. Protect the release branches

After the first CI runs, GitHub repo Settings > Branches (or Rules > Rulesets)
and create branch protection for dev, stage and main, subject to the account plan:

- Require a pull request before merging.
- Require status checks to pass: Promotion policy, Test and lint (PostgreSQL),
  and Build and smoke-test Docker. Pick the exact displayed check names after
  their first run; do not require the Deploy to Render job on a pull request.
- Require branches to be up to date before merging where practical.
- Block force pushes and deletion; restrict bypass permissions.
- Add independent review for stage/main if teammates are available.

The promotion policy job allows PRs to stage only from this repo's dev branch,
and PRs to main only from its stage branch. This does not stop direct pushes
unless branch protection is enabled. It does not guarantee the same artifact:
each branch is tested and Render builds that branch's exact commit.

## 11. First GitHub Actions deployment and normal workflow

In GitHub > Actions > CI/CD > Run workflow, select dev and run.
If all CI jobs succeed and DEPLOY_DEV=true, the job calls Render for the
exact passing SHA, waits for its status to become live, then checks /health.
Repeat for stage and main only if configured and provisioned. If required reviewers
are enabled, open the waiting job > Review deployments > Approve and deploy.

Normal work:

```powershell
git switch dev
git pull --ff-only origin dev
git switch -c feature/my-first-change
# Make the change in VS Code; test with Docker.
git add -A
git commit -m "Improve dashboard"
git push -u origin feature/my-first-change
```

1. GitHub > Pull requests > New pull request: base dev, compare feature/my-first-change.
   Wait for CI; merge.
2. The dev push triggers CI followed by the dev deployment. Verify the dev URL.
3. New PR: base stage, compare dev. Wait for CI and merge only after dev passes.
   Test the stage URL (if hosted).
4. New PR: base main, compare stage. Wait for CI, review, merge, then approve
   the prod environment job when configured. Verify the production URL.
5. Use merge commits for environment promotion when possible. Do not use force push.

If dev/stage aren't hosted, perform those checks with Docker locally and treat
production as unhosted until a paid plan and credentials are configured.
Avoid manually running an old workflow commit unless intentionally rolling back.

## 12. How to fix common problems

| Symptom | What to inspect |
|---|---|
| Docker cannot connect to daemon | Start Docker Desktop; verify WSL/Linux containers. |
| Port already allocated | Set PORT=5001 in local .env, then use localhost:5001. |
| DB connection refused | docker compose logs db; ensure DB is healthy, do not point container at localhost for PostgreSQL. |
| Render app crashes | Render service Logs / Deploys; verify Docker runtime, DATABASE_URL, strong generated secret, APP_ENV and PORT. |
| Render Free DB expired | Restore a backup into a replacement DB or upgrade during the grace period; check Render account. |
| Render deploy is skipped | Check repository variable DEPLOY_DEV/STAGE/PROD is true and event is a branch push/manual run. |
| GitHub unrecognized secret / variable | Confirm exact environment names and variable names from Step 9. |
| Render 401/403/404 | Verify secret, deploy Run permissions, workspace and correct web service ID. |
| Health says wrong environment | Check APP_ENV and RENDER_APP_URL correspond to the correct service. |
| Memory limit exceeded | Check Render metrics; one Gunicorn worker is the default, but increase memory plan if needed. |
| First load is slow | Free web instances may cold-start after inactivity. |

Rollback: disable the relevant DEPLOY_* repository variable if you need to pause
CD, open Render service Deploys, and roll back to a known healthy deployment if
available. Verify /health and user flows. Then revert the faulty change in Git
through the regular dev → stage → main flow so the next deploy doesn't reintroduce
it. A web rollback does not restore database records or reverse schema changes.

## 13. Production-safety caveats

- This is a portfolio/demo setup, not a full security audit. Basic CSRF tokens were added
  to the existing login/register/logout forms; public authentication still needs
  durable abuse rate limiting, account recovery/email verification, privacy review,
  logging/monitoring, and an incident/backup strategy before real customer use.
- The app uses create_all and seeds only an empty database on startup. Existing
  datasets are not automatically refreshed when CSV changes, and create_all is not
  a migration tool. Use a documented migration system (e.g. Alembic) before
  changing production schemas. Do not run the included tests against hosted DBs.
- DB public network access is denied in the Blueprint; each service uses its own
  database and generated cookie key. Keep backups before destructive changes.
- Never store real user/customer data in dev or stage, and never leak credentials.
- Render and GitHub plans and UI can change; check the price/availability on the live
  screens. The supplied configuration was locally linted and tested using SQLite
  and mocked deploy calls. The GitHub-hosted PostgreSQL and Docker test, real
  Render account provisioning and live deployment still need to run in your account.
