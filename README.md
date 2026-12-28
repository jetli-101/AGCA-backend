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

Without `EMAIL_HOST_USER`, emails are saved to `sent_emails/` and not sent. Without Ollama, agents use template text.

```bash
python manage.py migrate
python manage.py seed_rbac
python manage.py setup_schedules
```

`seed_rbac` creates `admin@smoothsurf.com` with the password `admin123`. Change it before any real deployment.

## Run

```bash
python manage.py runall   # Django, Celery worker and Celery beat
```

The API runs at http://localhost:8000. The web app is [AGCA-frontend](https://github.com/jetli-101/AGCA-frontend).
