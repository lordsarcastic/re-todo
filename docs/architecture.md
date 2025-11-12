# Architecture Overview

## Monorepo Layout

```
re-todo/
├─ backend/          # Django project, Celery workers, tests
├─ frontend/         # Angular 19 app bootstrapped with Vite
├─ docs/             # This documentation set
├─ task.md           # Product spec / requirements
├─ docker-compose.yml
├─ Makefile
└─ .github/workflows # CI for backend and frontend
```

Key characteristics:

- **Single source of truth** for infrastructure, application code, and CI definitions.
- **Shared .env contract** via `docker-compose.yml`, ensuring local parity with CI/CD.
- **Language-specific tooling** kept inside each package (`pyproject.toml`, `package.json`).

## Runtime Topology

| Component | Technology | Responsibilities | Ports |
|-----------|------------|------------------|-------|
| Backend API | Django 5 + DRF | REST APIs, device-key auth, business rules | 8000 |
| Celery Worker | Celery 5 | Task re-add + reminder jobs | n/a |
| Celery Beat | Celery | Schedules reminder scans | n/a |
| Database | Postgres 16 | Persistent storage for lists, tasks, reminder logs | 5432 |
| Cache/Broker | Redis 7 | Celery broker + result backend | 6379 |
| Frontend SPA | Angular 19 + Vite | UI, drag & drop, local device key management | 4173 (dev) / 80 (container) |

All services communicate inside the Docker network when run via `docker compose`. The frontend speaks to the backend through `VITE_API_BASE_URL` (defaults to `http://localhost:8000`).

## Cross-Cutting Concepts

### Device Keys & Profiles
- Anonymous users are tracked through the `X-Device-Key` header (UUID).
- Backend auto-binds new lists/tasks to the device key and later links them to a `UserProfile` when email reminders are enabled.

### Prioritized vs. Sensitive Lists
- `TodoList.kind` drives task defaults (`priority` and `is_sensitive`).
- Sensitive lists/tasks are skipped by reminder jobs unless the profile opts in.

### Reminder/Re-add Flow
```
User completes task → PATCH /api/tasks/:id/complete
  ↳ Task marked completed
  ↳ Celery task enqueued (optional grace period)
Celery worker re-adds task
  ↳ Task moved to end of list, activated_at reset
Celery beat runs every 10 minutes
  ↳ Queries tasks whose activated_at is >3h old
  ↳ Inserts ReminderLog rows (SendGrid integration pluggable later)
```

### Observability Hooks
- `/api/health` exposes `{ ok, version, commit }` for uptime checks.
- Celery jobs log to stdout; Docker and GitHub Actions stream logs for quick diagnosis.

Continue to [backend.md](backend.md) for domain models, APIs, and testing strategy.
