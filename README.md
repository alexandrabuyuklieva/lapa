# Lapa – Lost & Found Pets Platform 🐾

Lapa helps lost pets get back home faster by connecting owners with the people
around them: report a lost or found pet, alert the neighbourhood, log sightings
on a map, follow the trail and celebrate the reunion.

> **Status:** in active development (day 2 of 4 – full CRUD for reports, photos
> and sightings, map picker). See the [roadmap](#roadmap).

---

## Features

| Area | What it does |
|------|--------------|
| Reports | Lost / found reports with up to 5 photos, distinctive features and a map pin picked on a map; edit, delete (with confirmation), "Mark as reunited" |
| My reports | Personal dashboard with status tabs and quick actions |
| Alerts | E-mail to everyone subscribed to the report's city *(day 3)* |
| Sightings | "I've seen this pet": map pin + photo + note; editable by the author, removable by the author or the report owner; owner e-mail *(day 3)* |
| Trail | Sightings drawn on the report map in chronological order |
| Posters | One-click printable PDF with a QR code *(day 3)* |
| Shelters | Staff verify reports and register intakes *(day 3)* |
| Happy endings | "Reunited ❤️" reports and platform statistics *(day 3)* |
| Digest & archive | Daily digest, auto-archive after 60 days (Celery) *(day 3)* |

## Tech stack

- Python 3.12+ (developed on 3.14)
- Django 6.1, Django REST Framework 3.18, django-filter
- PostgreSQL (SQLite fallback for zero-config local runs)
- Celery + Redis for background tasks
- Bootstrap 5, Bootstrap Icons, Leaflet + OpenStreetMap
- WhiteNoise + Gunicorn for production

## Project structure

| App | Responsibility |
|-----|----------------|
| `core` | Home/about pages, shared abstract models, validators, mixins, template tags |
| `accounts` | Custom `User` model, `Profile`, registration/login, roles & groups |
| `locations` | Cities (map centres, alert subscriptions) |
| `reports` | Pet reports, photos, species and distinctive features |
| `sightings` | Sightings logged on a report |
| `shelters` | Shelters, their staff and animal intakes |

### Data model

- `User` ↔ `Profile` – one-to-one (extended built-in user)
- `PetReport` → `User`, `City`, `Species` – many-to-one
- `ReportPhoto` → `PetReport`, `Sighting` → `PetReport` / `User` – many-to-one
- `ShelterIntake` → `Shelter` / `PetReport` – many-to-one
- `PetReport` ↔ `DistinctiveFeature` – many-to-many
- `Profile.subscribed_cities` ↔ `City` – many-to-many
- `Shelter.staff` ↔ `User` – many-to-many

### Who can do what

| Action | Anonymous | Logged-in user | Report owner | Moderator |
|--------|:---------:|:--------------:|:------------:|:---------:|
| Browse reports, cities, profiles | ✅ | ✅ | ✅ | ✅ |
| Create a report / add a sighting | – | ✅ | ✅ | ✅ |
| Edit report, manage photos, mark reunited | – | – | ✅ | ✅ |
| Delete report | – | – | ✅ | ✅ |
| Edit a sighting | – | own only | own only | ✅ |
| Delete a sighting | – | own only | ✅ (on own report) | ✅ |

### Roles

Two groups are created automatically after `migrate` (or with
`python manage.py setup_groups`):

- **Shelter Staff** – view reports, verify reports, manage shelter intakes
- **Moderators** – edit/delete reports and sightings, manage cities, species, features and shelters

Users can be assigned to groups in the admin panel (`/admin/`).

## Getting started

```bash
git clone <repo-url> lapa && cd lapa
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate             # creates tables, groups, cities, species
python manage.py runserver
```

That is all – without a `.env` file the project runs with `DEBUG=True`,
SQLite and e-mails printed to the console.

Optional extras:

```bash
python manage.py createsuperuser     # admin access
python manage.py seed_demo           # demo users, shelter, reports and sightings
```

Demo accounts created by `seed_demo` (password `LapaDemo123!`):
`demo_maria`, `demo_ivan` (regular users), `demo_shelter` (Shelter Staff),
`demo_moderator` (Moderators, admin access).

### Using PostgreSQL

```bash
createdb lapa
cp .env.example .env                 # then edit DATABASE_URL
python manage.py migrate
```

## Environment variables

All variables are optional for local development. See [`.env.example`](.env.example).

| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_DEBUG` | `True` | Debug mode – **must be `False` in production** |
| `DJANGO_SECRET_KEY` | dev-only key | Required when `DEBUG=False` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host names |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | – | e.g. `https://lapa.example.com` |
| `SITE_URL` | `http://127.0.0.1:8000` | Absolute URL used in e-mails and QR codes |
| `DATABASE_URL` | SQLite file | e.g. `postgres://user:pass@localhost:5432/lapa` |
| `EMAIL_BACKEND` | console backend | SMTP: `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | – | SMTP settings |
| `DEFAULT_FROM_EMAIL` | `Lapa <noreply@lapa.local>` | Sender address |
| `REPORT_ARCHIVE_AFTER_DAYS` | `60` | Inactive reports are archived after this many days |

## Running the tests

```bash
python manage.py test
```

## Roadmap

- [x] **Day 1** – project setup, settings via env vars, 6 apps, all models,
      admin, groups & permissions, registration/login/logout, profiles,
      report & city browsing with filters, maps, base templates, first tests
- [x] **Day 2** – full CRUD for reports, photos and sightings with owner/moderator
      permissions and delete confirmations; Leaflet map picker; "My reports"
      dashboard; reunited flow; new forms (disabled/read-only fields) and template
      tags; 31 tests
- [ ] **Day 3** – Celery alerts, digest & auto-archive; PDF posters; shelters; success stories; REST API
- [ ] **Day 4** – error pages, security review, full test suite, deployment, final docs
