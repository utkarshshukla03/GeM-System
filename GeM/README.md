# GeM HVAC & Refrigeration Tender Monitor

Continuously monitors the **GeM (Government e-Marketplace)** portal and emails
the configured recipient whenever new **HVAC, air-conditioning, refrigeration,
cooling, ventilation, chiller, cold-storage or AMC** tenders are published or
updated.

- Discovers new tenders and detects **updates, corrigenda, deadline extensions
  and value changes**.
- Keyword + fuzzy + weighted scoring filter, plus a zero-cost **AI-style
  classifier** that catches tenders even when exact keywords are absent.
- **Immediate email alerts** + a **weekly Excel/CSV report**.
- Runs on **GitHub Actions (₹0/month)**, Docker, or a VPS.
- Needs only a **Gmail sender account + App Password** — no phone number, no GeM
  credentials (unless public access proves insufficient).

Notifications are delivered to **shuklamanoj7425@gmail.com** (configurable).

---

## Quick start (local)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit SMTP_* values

python -m app.main init-db    # create tables
python -m app.main sync       # one collect→filter→notify cycle
python -m app.main serve      # FastAPI dashboard at http://localhost:8000/docs
```

By default `COLLECTOR_SOURCE=sample` uses bundled sample tenders so the whole
pipeline runs with **no network and no credentials**. Set `COLLECTOR_SOURCE=gem`
to hit the live portal (see [Collector notes](#collector-notes)).

With `EMAIL_ENABLED=false` (or no `SMTP_PASSWORD`), emails are **logged** instead
of sent — handy for dev and CI.

---

## CLI

| Command | Action |
| --- | --- |
| `python -m app.main sync` | Run one synchronization cycle (used by GitHub Actions) |
| `python -m app.main report` | Generate + email the weekly report |
| `python -m app.main scheduler` | Run the blocking APScheduler loop (sync every 30 min, report Mon 08:00) |
| `python -m app.main serve` | Run the FastAPI dashboard |
| `python -m app.main init-db` | Create database tables |

## API endpoints

`GET /health`, `/tenders`, `/tenders/new`, `/tenders/hvac`, `/tenders/updated`,
`/tenders/{id}`, `/reports/latest`. Listing endpoints support pagination
(`limit`/`offset`), sorting (`sort_by`/`descending`), search and filtering by
status, department, category, location, value range and closing date. Full
interactive docs at `/docs`.

---

## Configuration

Two layers, intentionally separate so **secrets never touch version control**:

- **`.env`** (from `.env.example`) — secrets + infrastructure: `DATABASE_URL`,
  `SMTP_*`, `NOTIFICATION_EMAIL`, `COLLECTOR_SOURCE`, thresholds.
- **`config.yaml`** — business config: recipient, per-type notification
  toggles, category list, `min_tender_value`, report schedule, sync interval.

---

## Architecture

```
collector → filter + AI classifier → repository (SQLite/Postgres)
                                          ↓
                                  change detector
                                          ↓
                              email notifier  +  weekly report
```

| Layer | Module |
| --- | --- |
| Collection | `app/collectors/` (`SampleCollector`, `GeMCollector`, factory) |
| Detection | `app/filters/` (`TenderFilter`, `AIClassifier`) |
| Persistence | `app/models/`, `app/repositories/`, `app/database/` |
| Pipeline | `app/services/` (`SyncService`, `ChangeDetector`) |
| Notifications | `app/notifications/` (`EmailNotifier`, templates) |
| Reporting | `app/reports/` (`WeeklyReportGenerator`) |
| Scheduling | `app/schedulers/` (APScheduler) |
| API | `app/api/` (FastAPI) |

---

## Collector notes

GeM does **not** publish a documented open API, and `bidplus.gem.gov.in` is
protected (CSRF tokens, cookies, intermittent bot mitigation). `GeMCollector`
implements the bid-search flow with polite rate-limiting + retries and degrades
gracefully (logs and returns empty) when the portal blocks programmatic access.
The parsing layer (`_parse_listing`) is isolated so it can be adapted to markup
changes. If live access proves insufficient, swap in the CPPP
(`eprocure.gov.in`) listing or an authenticated GeM session — the
`TenderCollector` interface keeps the rest of the system unchanged.

---

## Testing

```bash
python -m pytest        # 80%+ coverage enforced via pytest.ini
```

## Deployment

See **[DEPLOYMENT.md](DEPLOYMENT.md)** for GitHub Actions, Docker and VPS setup.
