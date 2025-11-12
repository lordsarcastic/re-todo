# Backend (Django + Celery)

## Stack Summary
- **Framework:** Django 5 with Django REST Framework
- **Async jobs:** Celery 5 + Redis broker
- **Database:** Postgres 16 (via `DATABASE_URL`)
- **Tooling:** `uv` for dependency management, Ruff for lint/format, Pytest for tests

## Project Layout
```
backend/
├─ app/
│  ├─ settings.py        # Core Django settings + Celery config
│  ├─ urls.py            # Route table for REST API
│  ├─ celery.py          # Celery app bootstrap
│  └─ todos/
│     ├─ models.py       # UserProfile, TodoList, Task, ReminderLog
│     ├─ serializers.py  # DTOs exposed by DRF
│     ├─ services.py     # Business helpers (scoping, re-add logic)
│     ├─ views.py        # ViewSets + specialized endpoints
│     └─ tasks.py        # Celery tasks (re-add + reminder)
├─ tests/
│  └─ test_complete_then_readd_celery.py
├─ manage.py
└─ pyproject.toml
```

## API Highlights
- `TodoListViewSet`: CRUD on `/api/lists/`
- `ListTasksView`: `/api/lists/<list_id>/tasks` (GET/POST with completion filter)
- `TaskViewSet`: `/api/tasks/<id>` (PATCH/DELETE for metadata)
- `CompleteTaskView`: `/api/tasks/<id>/complete` toggles completion + enqueues Celery job
- `ReaddTaskView`: `/api/tasks/<id>/readd` used by the worker for idempotency
- `SettingsView`: `/api/me/settings` stores reminder preferences + email
- `HealthView`: `/api/health`

All write requests require either an authenticated `UserProfile` (future OAuth) or an `X-Device-Key` header for anonymous sessions.

## Running Locally
1. **Install deps**
   ```bash
   cd backend
   uv sync
   ```
2. **Apply migrations**
   ```bash
   uv run python manage.py migrate
   ```
3. **Start the server**
   ```bash
   uv run python manage.py runserver 0.0.0.0:8000
   ```
4. **Start Celery worker + beat** (separate shells)
   ```bash
   uv run celery -A app worker -l info
   uv run celery -A app beat -l info
   ```

Environment variables you may override:
```
DATABASE_URL=postgres://retodo:retodo@localhost:5432/retodo
REDIS_URL=redis://localhost:6379/0
DJANGO_SECRET_KEY=dev-secret
DJANGO_DEBUG=true
READD_GRACE_SECONDS=0
REMINDER_LOOKBACK_HOURS=3
```

## Testing & Linting
- **Unit tests:** `uv run pytest`
- **Formatting:** `uv run ruff format .`
- **Lint:** `uv run ruff check .`

CI mirrors these steps inside `.github/workflows/backend.yml` and runs against Postgres/Redis services to catch integration issues early.

## Celery Workflows
- `enqueue_readd_task()` schedules `readd_task_job` using an optional grace (seconds).
- `send_three_hour_reminders()` runs every 10 minutes (configured in `settings.py`) to populate `ReminderLog` entries; plugging in SendGrid later is as simple as hooking into this task.

## Extending the Domain
- Add new serializers in `todos/serializers.py` and wire them into `views.py`.
- For new background flows, colocate tasks under `todos/tasks.py` and register periodic schedules via `CELERY_BEAT_SCHEDULE` in settings.

Return to the [architecture overview](architecture.md) or read about the [frontend](frontend.md).
