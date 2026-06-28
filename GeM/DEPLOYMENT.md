# Deployment Guide

Three supported targets. **GitHub Actions is recommended** (₹0/month, no server
to maintain).

---

## 0. Prerequisites — Gmail App Password

The notifier uses Gmail SMTP. You need an **App Password** (not your normal
Gmail password):

1. Enable **2-Step Verification** on the sender Google account.
2. Go to <https://myaccount.google.com/apppasswords>.
3. Create an app password (e.g. "GeM Monitor"). You get a 16-character code.
4. Use that code as `SMTP_PASSWORD`. Use the sender address as `SMTP_USERNAME`.

No phone number is required for the *recipient*. The system never stores GeM
credentials.

---

## 1. GitHub Actions (recommended)

1. Push this repository to GitHub.
2. **Settings → Secrets and variables → Actions → New repository secret**, add:

   | Secret | Value |
   | --- | --- |
   | `SMTP_HOST` | `smtp.gmail.com` |
   | `SMTP_PORT` | `587` |
   | `SMTP_USERNAME` | your sender Gmail address |
   | `SMTP_PASSWORD` | the 16-char Gmail App Password |
   | `NOTIFICATION_EMAIL` | `shuklamanoj7425@gmail.com` |

   Optionally add a **repository variable** `COLLECTOR_SOURCE` = `gem` (live) or
   `sample` (demo). Defaults to `gem` in the workflow.

3. The workflows are already in `.github/workflows/`:
   - **`tender-monitor.yml`** — runs `sync` every 30 minutes. The SQLite DB is
     persisted between runs via `actions/cache`, so change detection and
     notification de-duplication survive across runs.
   - **`weekly-report.yml`** — runs `report` every Monday 08:00 IST.
   - **`ci.yml`** — runs the test suite on every push/PR.

4. Trigger a manual run from the **Actions** tab (**Run workflow**) to verify
   email delivery before relying on the schedule.

> Note: GitHub's `cache` is best-effort and entries expire after ~7 days of
> disuse. For long-term history, use the PostgreSQL option below or a VPS.

---

## 2. Docker / Docker Compose (VPS or local)

```bash
cp .env.example .env        # edit SMTP_* and set COLLECTOR_SOURCE=gem
docker compose up -d        # starts `api` (port 8000) + `scheduler`
```

The `scheduler` service runs sync every 30 min and the weekly report. SQLite
data persists in `./data`. For PostgreSQL:

```bash
# In .env:
#   DATABASE_URL=postgresql+psycopg://gem:gem@postgres:5432/gem
docker compose --profile postgres up -d
docker compose exec api alembic upgrade head   # run migrations on Postgres
```

---

## 3. Bare VPS (systemd)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && nano .env
alembic upgrade head        # or: python -m app.main init-db
```

Create `/etc/systemd/system/gem-monitor.service`:

```ini
[Unit]
Description=GeM HVAC Tender Monitor (scheduler)
After=network.target

[Service]
WorkingDirectory=/opt/gem-hvac-monitor
EnvironmentFile=/opt/gem-hvac-monitor/.env
ExecStart=/opt/gem-hvac-monitor/.venv/bin/python -m app.main scheduler
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now gem-monitor
```

Optionally run the dashboard as a second service with
`ExecStart=.../.venv/bin/uvicorn app.api.app:app --host 0.0.0.0 --port 8000`.

---

## Database migrations

```bash
alembic upgrade head                      # apply migrations
alembic revision --autogenerate -m "msg"  # create a new migration after model changes
```

`python -m app.main init-db` is a convenience that creates tables directly
(used for SQLite/dev); production should prefer `alembic upgrade head`.

---

## Verifying it works

```bash
EMAIL_ENABLED=false COLLECTOR_SOURCE=sample python -m app.main sync
# -> logs DRY-RUN emails for the 4 sample HVAC tenders

python -m app.main serve
# -> open http://localhost:8000/tenders
```

## Security checklist

- Secrets only via environment / GitHub Secrets — never in `config.yaml` or git.
- `.env` is git-ignored; only `.env.example` is committed.
- Passwords are masked in logs (`SensitiveFilter`).
- The system requires no GeM credentials for public listing access.
