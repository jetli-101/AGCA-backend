# AGCA-backend

Django REST API for SmoothSurf AI, a client acquisition platform that finds leads, analyses them with AI agents and manages outreach.

## Stack

Python 3.12, Django 6, Django REST Framework (JWT), Celery, Redis, PostgreSQL, Ollama (optional), Africa's Talking (SMS and voice).

## Apps

| App | Purpose | API prefix |
|---|---|---|
| `accounts` | Users, roles, permissions, audit logs | `/api/accounts/` |
| `leads` | Leads, companies, clients | `/api/leads/` |
| `pipeline` | Deal stages and activities | `/api/pipeline/` |
| `agents` | AI agents, AI Boss, scheduled tasks, voice chat | `/api/agents/` |
| `outreach` | Templates, campaigns, follow-ups, proposals | `/api/outreach/` |
| `discovery` | Discovered businesses, buying signals, website analysis | `/api/discovery/` |
| `analytics`, `competitors` | No endpoints yet | |

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
mkdir -p logs
```

Create a `.env` file:

```ini
SECRET_KEY=change-me
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=smoothsurf_db
DB_USER=postgres
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=5433
REDIS_URL=redis://localhost:6379/0
CORS_ALLOWED_ORIGINS=http://localhost:3000
OLLAMA_MODEL=llama3.2:3b
```

Optional: `OLLAMA_BASE_URL`, `AT_USERNAME`, `AT_API_KEY`, `AT_SENDER_ID`, `AT_VOICE_PHONE`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`.

Without `EMAIL_HOST_USER`, emails are saved to `sent_emails/` and not sent. Without Ollama, agent tasks fail with a clear error; nothing is made up.

```bash
python manage.py migrate
python manage.py seed_rbac
python manage.py setup_schedules
```

`seed_rbac` creates `admin@smoothsurf.com`. It uses `ADMIN_PASSWORD` if set, otherwise it prints a random password once.

## Tests

```bash
python manage.py test
```

## Production

In `.env` set `DEBUG=False`, `HTTPS_ONLY=True`, a long random `SECRET_KEY`, your domain in `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS`, and `AT_WEBHOOK_TOKEN`. Give Africa's Talking callback URLs ending in `?token=<that value>`.

Run behind a reverse proxy that terminates HTTPS:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi --bind 127.0.0.1:8000 --workers 3
celery -A config worker -l info
celery -A config beat -l info   # exactly one
```

## Run

```bash
python manage.py runall   # Django, Celery worker and Celery beat
```

The API runs at http://localhost:8000. The web app is [AGCA-frontend](https://github.com/jetli-101/AGCA-frontend).
