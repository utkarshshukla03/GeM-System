# GeM HVAC & Refrigeration Tender Monitoring System

## End-to-End Implementation Plan

### Owner

Manoj Shukla

### Notification Email

All alerts and reports must be sent to:

```text
shuklamanoj7425@gmail.com
```

---

# Project Objective

Build a production-ready system that continuously monitors the GeM (Government e-Marketplace) portal and automatically notifies the user whenever new HVAC, Air Conditioning, Refrigeration, Cooling System, Ventilation, Chiller, Cold Storage, or AMC-related tenders are published or updated.

The system should:

- Discover new tenders automatically.
- Detect updates to existing tenders.
- Detect corrigenda.
- Detect deadline extensions.
- Detect tender value changes.
- Send immediate email notifications.
- Generate weekly reports.
- Run with minimal maintenance.
- Be deployable on GitHub Actions, Docker, or a VPS.

---

# Business Scope

The system must focus on tenders related to:

## Air Conditioning

- Split AC
- Cassette AC
- Window AC
- Centralized Air Conditioning
- Precision AC
- HVAC Systems
- HVAC Maintenance
- HVAC Installation
- HVAC AMC

## Refrigeration

- Refrigeration Systems
- Refrigeration Plants
- Cold Storage
- Cold Rooms
- Walk-in Coolers
- Walk-in Freezers

## Cooling Equipment

- Chillers
- Water Chillers
- Air-Cooled Chillers
- Cooling Towers
- Heat Exchangers

## Ventilation

- Ventilation Systems
- Exhaust Systems
- Fresh Air Systems
- Ducting Work
- Air Distribution Systems

## Maintenance Contracts

- AMC of AC Systems
- AMC of Chillers
- HVAC Maintenance
- Preventive Maintenance Contracts

---

# Deployment Architecture

## Recommended Deployment

GitHub Repository
↓
GitHub Actions
↓
Tender Monitoring Job
↓
SQLite Database
↓
Email Notification Service
↓
shuklamanoj7425@gmail.com

### Schedule

- Tender Monitoring: Every 30 minutes
- Weekly Report: Every Monday 08:00 AM

### Monthly Cost

₹0

---

# Technology Stack

## Backend

- Python 3.12
- FastAPI
- SQLAlchemy
- Alembic
- APScheduler
- Pandas
- OpenPyXL
- Pydantic Settings

## Database

Default:

- SQLite

Optional:

- PostgreSQL

## Email

- Gmail SMTP

## Testing

- Pytest
- Coverage

## Packaging

- Docker
- Docker Compose

---

# Project Structure

```text
gem-hvac-monitor/

app/
├── api/
├── config/
├── database/
├── models/
├── repositories/
├── collectors/
├── services/
├── filters/
├── notifications/
├── reports/
├── schedulers/
├── utils/

tests/

alembic/

.github/
└── workflows/

docker/

requirements.txt
docker-compose.yml
README.md
```

---

# Functional Requirements

## 1. Tender Collection Module

Create:

```python
class TenderCollector:
    pass
```

Methods:

```python
collect_new_tenders()
collect_tender_details()
sync_tenders()
```

Requirements:

- Use official GeM APIs if available.
- Use public tender listings when possible.
- Fall back to scraping if required.
- Respect rate limits.
- Retry transient failures.
- Store raw responses for debugging.
- Support incremental synchronization.

---

# 2. Database Schema

## tenders

```sql
id
gem_tender_id
title
department
category
description
estimated_value
publication_date
closing_date
location
url
status
match_score
created_at
updated_at
```

## tender_changes

```sql
id
tender_id
change_type
old_value
new_value
detected_at
```

## notifications

```sql
id
tender_id
notification_type
sent_at
```

---

# 3. HVAC Tender Detection Engine

Create:

```python
class TenderFilter:
    pass
```

Keywords:

```python
HVAC_KEYWORDS = [
    "air conditioning",
    "air conditioner",
    "ac",
    "hvac",
    "hvac maintenance",
    "hvac installation",
    "hvac amc",
    "refrigeration",
    "refrigeration plant",
    "refrigeration system",
    "cold storage",
    "cold room",
    "walk in cooler",
    "walk in freezer",
    "chiller",
    "water chiller",
    "air cooled chiller",
    "cooling tower",
    "cooling system",
    "ventilation",
    "fresh air system",
    "air handling unit",
    "ahu",
    "fan coil unit",
    "fcu",
    "vrf",
    "vrv",
    "ducting",
    "split ac",
    "cassette ac",
    "central air conditioning",
    "precision air conditioning",
    "annual maintenance contract",
    "amc of ac"
]
```

Methods:

```python
is_hvac_related()
calculate_match_score()
extract_matching_keywords()
```

Requirements:

- Exact matching
- Fuzzy matching
- Weighted scoring
- Confidence score

---

# 4. AI-Based Classification

Implement an additional AI classifier.

The classifier should determine whether a tender belongs to:

- HVAC
- Refrigeration
- Cooling Systems
- Ventilation
- Maintenance Contracts

Even when exact keywords are absent.

Example:

"Supply, Installation, Testing and Commissioning of VRF System"

Must be detected as HVAC.

---

# 5. Duplicate Detection

Rules:

```python
if gem_tender_id exists:
    update record
else:
    create record
```

Requirements:

- No duplicate tenders
- No duplicate notifications
- Maintain change history

---

# 6. Change Detection

Detect:

## Tender Updates

- Title changes
- Description changes
- Category changes

## Corrigenda

Detect and notify.

## Deadline Extensions

Example:

```text
Old:
15-Jul-2026

New:
25-Jul-2026
```

## Tender Value Changes

Example:

```text
₹25,00,000 → ₹40,00,000
```

Store changes in:

```sql
tender_changes
```

---

# 7. Email Notification Service

Create:

```python
class EmailNotifier:
    pass
```

Use Gmail SMTP.

Environment Variables:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587

SMTP_USERNAME=<SENDER_GMAIL>
SMTP_PASSWORD=<GMAIL_APP_PASSWORD>

NOTIFICATION_EMAIL=shuklamanoj7425@gmail.com
```

---

## New Tender Email

Subject:

```text
🚨 New HVAC Tender Found
```

Body:

```text
Title:
Department:
Tender Value:
Location:
Closing Date:
Tender Link:
Matching Keywords:
```

---

## Tender Update Email

Subject:

```text
📢 HVAC Tender Updated
```

Include:

```text
Old Value
New Value
What Changed
```

---

## Corrigendum Email

Subject:

```text
📄 HVAC Tender Corrigendum
```

---

## Deadline Extension Email

Subject:

```text
⏳ HVAC Tender Deadline Extended
```

---

# 8. Weekly Report

Create:

```python
class WeeklyReportGenerator:
    pass
```

Generate:

```text
weekly_report.xlsx
weekly_report.csv
```

Include:

- New tenders
- Updated tenders
- Corrigenda
- Deadline extensions
- Top departments
- Tender value summary
- Upcoming closing dates

Email report to:

```text
shuklamanoj7425@gmail.com
```

Every Monday.

---

# 9. Scheduler

Use APScheduler.

## Every 30 Minutes

```python
sync_tenders()
```

## Every Monday 08:00 AM

```python
generate_weekly_report()
send_weekly_summary()
```

---

# 10. FastAPI Dashboard

Endpoints:

```python
GET /health

GET /tenders

GET /tenders/new

GET /tenders/hvac

GET /tenders/updated

GET /tenders/{id}

GET /reports/latest
```

Features:

- Pagination
- Sorting
- Search
- Filtering

---

# 11. Search Filters

Support:

- State
- Department
- Category
- Closing Date
- Publication Date
- Tender Value

---

# 12. Configuration

Use config.yaml.

Example:

```yaml
notifications:
  email:
    recipient: shuklamanoj7425@gmail.com

filters:
  categories:
    - hvac
    - refrigeration
    - air conditioning
    - chillers
    - cooling towers
    - ventilation
    - cold storage

  min_tender_value: 100000

  locations:
    - All India
```

---

# 13. Logging

Implement structured logging.

Log:

- Collection
- Parsing
- Classification
- Notifications
- Scheduler
- Database
- Errors

Requirements:

- Rotating logs
- Error stack traces
- Debug mode

---

# 14. GitHub Actions

## Workflow 1

Tender Monitoring

Schedule:

```yaml
every 30 minutes
```

Tasks:

- Collect tenders
- Classify tenders
- Save tenders
- Detect changes
- Send notifications

---

## Workflow 2

Weekly Report

Schedule:

```yaml
Every Monday 08:00
```

Tasks:

- Generate report
- Email report

---

# 15. Docker

Provide:

- Dockerfile
- docker-compose.yml

Support:

- SQLite
- PostgreSQL

---

# 16. Testing

Use:

```python
pytest
```

Coverage:

```text
80%+
```

Test:

- TenderCollector
- TenderFilter
- AIClassifier
- EmailNotifier
- Scheduler
- API Endpoints

---

# Security Requirements

Never hardcode:

- Gmail passwords
- App passwords
- GeM credentials

Use environment variables only.

Mask sensitive values in logs.

---

# Deliverables

Generate:

- Complete source code
- Docker configuration
- GitHub Actions workflows
- Database migrations
- Unit tests
- README.md
- Sample config.yaml
- Deployment guide

No pseudocode.

Generate fully runnable production-ready code.

---

# Success Criteria

The system must:

1. Discover HVAC and refrigeration-related tenders automatically.
2. Notify shuklamanoj7425@gmail.com within 30 minutes.
3. Detect updates, corrigenda, and deadline changes.
4. Generate weekly Excel reports.
5. Run on GitHub Actions with zero hosting cost.
6. Require only:
   - Gmail sender account
   - Gmail App Password
7. Not require a phone number.
8. Not require GeM credentials unless public access becomes insufficient.
