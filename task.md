# ReTodo — Technical Specification

## 0. Stack & Standards
Monorepo setup with backend and frontend folders.
* Frontend: Angular 19 + Vite, TypeScript, Tailwind CSS, Biome (lint/format), Vitest + Testing Library.
* Backend: Django 5 + Django REST Framework, Postgres 16, Celery 5 with Redis (broker & result backend), `uv` for env/lock, Ruff (lint/format), Pytest + pytest-django + coverage.
* Email: SendGrid (preferred) or SMTP. Feature-flaggable.
* Auth: No auth by default. Optional Google OAuth (Google Identity Services) when user enables email reminders or multi-device sync.
* Containerization: Docker + docker-compose.
* CI: GitHub Actions (lint, format check, type check, tests, build).

---

## 1. Product Behavior Summary (for engineering)

* CRUD for lists and tasks.
* DnD ordering within a list.
* Prioritized and Sensitive list concepts:

  * Prioritized list: visually elevated; tasks inherit “priority” context; reminder weight > normal.
  * Sensitive list: blurred/hidden by default, excluded from emails by default, soft unlock per session.
* Completing a task plays a ta-da sound in the client and automatically re-adds the task back to the “uncompleted” column. Re-add instant by default (configurable grace, default 0 s).
* Reminder engine: any task still uncompleted 3 hours after last “activation” time (creation or re-add) is eligible for reminder. Aggregate by user/email. Sensitive lists excluded unless user opts in.

---

## 2. Data Model (Django)

### 2.1 Entities

* `UserProfile` (optional; only when OAuth/email is enabled)

  * `id: UUID`
  * `email: EmailField` (unique, nullable)
  * `google_sub: str` (nullable)
  * `device_key: UUID` (for no-auth sessions, persisted client-side; one profile per device until linked)
  * `reminder_opt_in: bool` (default false)
  * `include_sensitive_in_emails: bool` (default false)
  * Indexes: `email`, `google_sub`, `device_key`

* `TodoList`

  * `id: UUID`
  * `owner: FK(UserProfile, null=True, on_delete=SET_NULL)` (nullable for fully local/no-auth; still store device_key below)
  * `device_key: UUID` (nullable; links to anonymous device)
  * `name: str`
  * `kind: Enum('normal','prioritized','sensitive')`
  * `color: str` (UI hint)
  * `created_at: datetime`, `updated_at: datetime`
  * Constraints: either `owner` or `device_key` must be present
  * Indexes: `(owner, created_at)`, `(device_key, created_at)`

* `Task`

  * `id: UUID`
  * `list: FK(TodoList, CASCADE)`
  * `title: str`
  * `description: Text` (nullable)
  * `order_index: int` (for stable DnD ordering; default 0; unique within list via partial unique or enforced in service)
  * `is_completed: bool` (default false)
  * `activated_at: datetime` (set at creation and each time it is re-added after completion; drives the 3-hour reminder clock)
  * `completed_at: datetime` (nullable)
  * `is_sensitive: bool` (derived from parent list at write; denormalized for fast email filtering)
  * `priority: Enum('none','low','medium','high')` (default ‘none’; for prioritized lists default to ‘high’)
  * `created_at: datetime`, `updated_at: datetime`
  * Indexes: `(list_id, order_index)`, `(is_completed, activated_at)`, `(is_sensitive, is_completed)`

* `ReminderLog`

  * `id: UUID`
  * `user: FK(UserProfile, null=True)`
  * `device_key: UUID` (nullable)
  * `task_ids: JSONB` (list of UUIDs included)
  * `sent_at: datetime`
  * `email: EmailField`
  * `window_start: datetime`, `window_end: datetime`
  * Indexes: `email`, `sent_at`

### 2.2 Notes

* Anonymous mode: no `UserProfile` row until user opts into email; we still persist lists via `device_key`. The frontend creates and stores a `device_key` (UUID v4) in localStorage and passes it on each request.
* Sensitive behavior: `is_sensitive` copied to tasks at write time for quick filtering.

---

## 3. API Design (Django REST Framework)

### 3.1 Auth & Session

* Anonymous session header: `X-Device-Key: <uuid>`. Required for all write calls when no OAuth.
* OAuth flow (optional):

  * Frontend obtains Google ID token, posts to `/api/auth/google/verify` → backend verifies, upserts `UserProfile`, links any lists with same `device_key` to the `UserProfile`, returns JWT access token (or session cookie).
  * Endpoints accept either Bearer JWT or `X-Device-Key`.

### 3.2 Endpoints

#### Lists

* `POST /api/lists`

  * Body: `{ name, kind: 'normal'|'prioritized'|'sensitive', color? }`
  * Returns: `ListDTO`
* `GET /api/lists`

  * Query supports pagination; returns lists for current `owner` or `device_key`
* `GET /api/lists/:id`
* `PATCH /api/lists/:id`
* `DELETE /api/lists/:id`

#### Tasks

* `POST /api/lists/:listId/tasks`

  * Body: `{ title, description?, priority? }`
  * Server sets: `order_index = max+1`, `is_completed=false`, `activated_at=now`
  * Returns: `TaskDTO`
* `GET /api/lists/:listId/tasks?completed=false|true|all`
* `PATCH /api/tasks/:id`

  * Fields allowed: `title`, `description`, `priority`
* `PATCH /api/tasks/:id/complete`

  * Body: `{ completed: true }`
  * Behavior: set `is_completed=true`, `completed_at=now`, enqueue “re-add” job (immediate). Response includes task state.
* `PATCH /api/tasks/:id/readd`

  * Behavior: set `is_completed=false`, `completed_at=null`, `activated_at=now`, move task to end (`order_index=max+1`); returns updated task.
  * This is called by the backend re-add job for consistency.
* `DELETE /api/tasks/:id`

#### Reordering

* `PATCH /api/lists/:listId/tasks/reorder`

  * Body: `{ orderedIds: UUID[] }`
  * Server writes sequential `order_index` for given list.

#### Settings

* `PATCH /api/me/settings`

  * Body: `{ reminder_opt_in: bool, include_sensitive_in_emails: bool, email?: string }`
  * If anonymous with only device_key, we create a `UserProfile` with that email and link lists.

#### Health/Meta

* `GET /api/health` → `{ ok: true, version, commit }`

### 3.3 DTOs (examples)

```json
// ListDTO
{
  "id": "uuid",
  "name": "Daily Focus",
  "kind": "prioritized",
  "color": "#F59E0B",
  "created_at": "...",
  "updated_at": "..."
}

// TaskDTO
{
  "id": "uuid",
  "list_id": "uuid",
  "title": "Read 10 minutes",
  "description": null,
  "order_index": 12,
  "is_completed": false,
  "activated_at": "...",
  "completed_at": null,
  "is_sensitive": false,
  "priority": "high",
  "created_at": "...",
  "updated_at": "..."
}
```

---

## 4. Reminder & Re-add Jobs (Celery)

### 4.1 Re-add on completion

* Signal path:

  * `PATCH /api/tasks/:id/complete` sets completed.
  * Publish Celery task `tasks.readd_task(task_id)` with ETA = now (or `READD_GRACE_SECONDS`).
  * Worker executes: flip `is_completed=false`, null `completed_at`, set `activated_at=now`, put at end of list by `order_index=max+1`.
* This guarantees the authoritative state change happens server-side even if client disconnects.

### 4.2 3-hour reminder

* Celery Beat schedule every 10 minutes:

  * Query eligible tasks:

    * `is_completed=false`
    * `now() - activated_at >= interval '3 hours'`
  * Group by user/email or device_key.
  * Exclude sensitive tasks unless `include_sensitive_in_emails=true`.
  * Deduplicate against `ReminderLog` in the last 2 hours window.
  * Send a single aggregated email:

    * Subject: “You have tasks waiting”
    * Body lists task titles and deep link to web app.
  * Write `ReminderLog`.

### 4.3 Config

* `REMINDER_HOURS=3`
* `RECHECK_INTERVAL_MINUTES=10`
* `READD_GRACE_SECONDS=0`
* `EMAIL_PROVIDER=sendgrid|smtp`
* `INCLUDE_SENSITIVE_DEFAULT=false`

---

## 5. Frontend (Angular 19)

### 5.1 App Architecture

* Standalone components, Vite build.
* State management: lightweight (signals or RxJS store); lists and tasks cached.
* Services:

  * `AuthService` (handles device_key, optional Google OAuth)
  * `ListService`, `TaskService`, `SettingsService`
  * `DnDService` for reorder logic
  * `SoundService` to play ta-da (preload small mp3)
* Guards: `RemindersEnabledGuard` (for settings views)
* Feature modules (standalone):

  * `ListsPage` (grid of lists; create/edit/delete; filter by kind)
  * `ListDetailPage` (DnD columns: Uncompleted, Completed history)
  * `SettingsPage` (email, sensitive preferences)
* Tailwind for styling; “prioritized” uses accent ring; “sensitive” blurs title until toggle.

### 5.2 DnD

* Use `@angular/cdk/drag-drop`.
* On drop, send `reorder` with ordered IDs; optimistic UI with rollback on error.

### 5.3 Ta-da Sound

* `SoundService.play('complete')` on successful `complete` response.
* Asset: `/assets/sounds/tada.mp3` (<50 KB).

### 5.4 Anonymous device key

* On first load, if no key in `localStorage.deviceKey`, generate UUID and store.
* All API calls add `X-Device-Key` header when not authenticated.

---

## 6. Security & Privacy

* CORS restricted by env.
* Rate limit sensitive endpoints (helmet equivalent at reverse proxy). Django: `django-ratelimit`.
* Sensitive lists:

  * Not included in reminder emails by default.
  * Obscured in UI until “reveal” click (not cryptographic; UX-level privacy).
* PII minimization: store only email and Google `sub` when provided.
* CSRF: not applicable if pure API + Bearer or device header; if cookies used, enable CSRF correctly.

---

## 7. Validation & Business Rules

* List `kind` drives defaults:

  * `prioritized` → new tasks default `priority='high'`.
  * `sensitive` → new tasks `is_sensitive=true`, excluded from emails.
* Completing a task always schedules a re-add backend job, even if client shows it immediately.
* Reorder requires entire ordered ID array; backend validates membership and assigns sequential indices.
* Reminder only if `reminder_opt_in=true` and valid email present. If no profile, but device_key has provided email via settings, create a `UserProfile` and link lists.

---

## 8. Configuration & Environment

### 8.1 Environment Variables

Backend:

```
DJANGO_SECRET_KEY=...
DJANGO_DEBUG=false
DATABASE_URL=postgres://user:pass@db:5432/retodo
REDIS_URL=redis://redis:6379/0
ALLOWED_HOSTS=retodo.local,localhost
EMAIL_PROVIDER=sendgrid
SENDGRID_API_KEY=...
SMTP_HOST=...
SMTP_USER=...
SMTP_PASS=...
REMINDER_HOURS=3
RECHECK_INTERVAL_MINUTES=10
READD_GRACE_SECONDS=0
GOOGLE_CLIENT_ID=...
GOOGLE_AUDIENCE=...
```

Frontend:

```
VITE_API_BASE_URL=https://api.example.com
VITE_GOOGLE_CLIENT_ID=...
```

---

## 9. Deployment & Containers

### 9.1 docker-compose.yml (top-level)

```yaml
version: "3.9"
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: retodo
      POSTGRES_USER: retodo
      POSTGRES_PASSWORD: retodo
    volumes: [db_data:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL","pg_isready -U retodo -d retodo"]
      interval: 5s
      retries: 10

  redis:
    image: redis:7-alpine

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgres://retodo:retodo@db:5432/retodo
      REDIS_URL: redis://redis:6379/0
      DJANGO_DEBUG: "false"
      DJANGO_SECRET_KEY: change-me
    depends_on: [db, redis]
    ports: ["8000:8000"]

  celery:
    build: ./backend
    command: celery -A app worker -l info
    environment:
      DATABASE_URL: postgres://retodo:retodo@db:5432/retodo
      REDIS_URL: redis://redis:6379/0
      DJANGO_SECRET_KEY: change-me
    depends_on: [backend, db, redis]

  beat:
    build: ./backend
    command: celery -A app beat -l info
    environment:
      DATABASE_URL: postgres://retodo:retodo@db:5432/retodo
      REDIS_URL: redis://redis:6379/0
      DJANGO_SECRET_KEY: change-me
    depends_on: [backend, db, redis]

  frontend:
    build: ./frontend
    ports: ["5173:5173"]
    environment:
      VITE_API_BASE_URL: http://localhost:8000
volumes:
  db_data:
```

### 9.2 Backend Dockerfile (Django + uv)

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY . .
CMD ["uv", "run", "python", "manage.py", "runserver", "0.0.0.0:8000"]
```

### 9.3 Frontend Dockerfile (Angular 19 + Vite)

```dockerfile
FROM node:20-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
EXPOSE 5173
CMD ["npm","run","start"]  # vite dev or serve built assets behind a reverse proxy in prod
```

---

## 10. Backend Project Layout

```
backend/
  app/
    __init__.py
    settings.py
    urls.py
    asgi.py
    wsgi.py
    celery.py
  todos/
    models.py
    serializers.py
    views.py
    urls.py
    permissions.py
    selectors.py
    services.py
    signals.py
    tasks.py
    tests/
      test_models.py
      test_api_lists.py
      test_api_tasks.py
      test_reorder.py
      test_reminders.py
  authn/
    views.py (google verify)
    urls.py
  manage.py
pyproject.toml   # ruff, pytest, tooling via uv
uv.lock
```

### 10.1 Django Settings Highlights

* DRF default auth: JWT if OAuth used; otherwise permissive with device header validation.
* CORS: `django-cors-headers`.
* Celery config in `app/celery.py`; beat schedule for reminders.

### 10.2 Celery Beat Schedule

```python
CELERY_BEAT_SCHEDULE = {
  "reminder-scan": {
    "task": "todos.tasks.scan_and_send_reminders",
    "schedule": crontab(minute="*/10")
  }
}
```

---

## 11. Frontend Project Layout

```
frontend/
  src/
    app/
      pages/
        lists/
        list-detail/
        settings/
      components/
        task-card/
        list-card/
        sensitive-toggle/
      services/
        auth.service.ts
        list.service.ts
        task.service.ts
        settings.service.ts
        sound.service.ts
        api.interceptor.ts
      store/
        lists.store.ts
        tasks.store.ts
    assets/sounds/tada.mp3
  tailwind.config.js
  biome.json
  vitest.config.ts
```

### 11.1 Tailwind setup

* PostCSS + Tailwind; preflight enabled.
* Utility classes for `prioritized` and `sensitive` badges.

---

## 12. Testing Strategy

### 12.1 Backend (Pytest)

* Models:

  * `Task` activation/re-add transitions, ordering integrity.
  * List kind defaulting (prioritized → high priority; sensitive propagation).
* API:

  * Lists CRUD: anon via device_key and user via OAuth.
  * Tasks CRUD: create/complete/readd; DnD reorder endpoint.
  * Settings: reminder opt-in, sensitive email inclusion.
* Jobs:

  * Re-add task job flips state and updates `activated_at`.
  * Reminder scan aggregates by user, excludes sensitive by default, writes `ReminderLog`.
* Email adapter mocked; assert payload.

Example test (abbrev):

```python
def test_complete_then_readd_celery(db, client):
    task = make_task()
    client.patch(f"/api/tasks/{task.id}/complete")
    # simulate worker
    tasks.readd_task.delay(task.id)  # in test: call tasks.readd_task(task.id)
    task.refresh_from_db()
    assert not task.is_completed
    assert task.completed_at is None
```

### 12.2 Frontend (Vitest + Testing Library)

* Components render and respond to DnD.
* `TaskService.complete` triggers sound on success (mock SoundService).
* Reorder sends correct payload and reverts on 409.
* Sensitive toggle masks title.

---

## 13. Lint, Format, Type-check

### 13.1 Backend (Ruff + Pyright optional)

`pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"
lint.select = ["E","F","I","UP","B"]
format.quote-style = "single"

[tool.pytest.ini_options]
DJANGO_SETTINGS_MODULE = "app.settings"
addopts = "-q --disable-warnings --maxfail=1 --cov=todos --cov-report=xml"
```

### 13.2 Frontend (Biome)

`biome.json`:

```json
{
  "organizeImports": { "enabled": true },
  "linter": { "enabled": true },
  "formatter": { "enabled": true }
}
```

---

## 14. CI (GitHub Actions)

### 14.1 Backend workflow `.github/workflows/backend.yml`

```yaml
name: backend-ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_DB: retodo
          POSTGRES_USER: retodo
          POSTGRES_PASSWORD: retodo
        ports: ["5432:5432"]
        options: >-
          --health-cmd="pg_isready -U retodo -d retodo"
          --health-interval=5s --health-timeout=5s --health-retries=10
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - name: Install uv
        run: pipx install uv
      - name: Install deps
        working-directory: backend
        run: uv sync --frozen
      - name: Lint & format check
        working-directory: backend
        run: |
          uv run ruff format --check .
          uv run ruff check .
      - name: Test
        env:
          DATABASE_URL: postgres://retodo:retodo@localhost:5432/retodo
          REDIS_URL: redis://localhost:6379/0
          DJANGO_SECRET_KEY: test
        working-directory: backend
        run: uv run pytest
```

### 14.2 Frontend workflow `.github/workflows/frontend.yml`

```yaml
name: frontend-ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - name: Install deps
        working-directory: frontend
        run: npm ci
      - name: Lint & format check
        working-directory: frontend
        run: |
          npx @biomejs/biome check --write=false .
      - name: Unit tests
        working-directory: frontend
        run: npm run test -- --run
      - name: Build
        working-directory: frontend
        run: npm run build
```

---

## 15. Makefile (developer ergonomics)

Top-level `Makefile`:

```makefile
.PHONY: up down be-fmt be-lint fe-check be-test fe-test

up:
\tdocker compose up -d --build

down:
\tdocker compose down -v

be-fmt:
\tcd backend && uv run ruff format .

be-lint:
\tcd backend && uv run ruff check .

be-test:
\tcd backend && DATABASE_URL=postgres://retodo:retodo@localhost:5432/retodo REDIS_URL=redis://localhost:6379/0 uv run pytest

fe-check:
\tcd frontend && npx @biomejs/biome check .

fe-test:
\tcd frontend && npm run test -- --run
```

---

## 16. Migrations, Indexing, Seed

* Django migrations auto-generated and committed.
* Additional indexes declared as Meta indexes on models.
* Optional seed command `manage.py seed_demo` creates three lists: Normal, Prioritized, Sensitive with sample tasks.

---

## 17. Observability

* Logging: JSON to stdout; request ID middleware.
* Health endpoint returns commit SHA from env for release tracking.
* Celery task events logged with task id and duration.

---

## 18. Risks & Mitigations

* Email reminders on anonymous users: require email opt-in; until then skip.
* Sensitive leakage: server filters; tests assert exclusion; UI marks sensitive clearly.
* DnD conflicts in concurrent sessions: last-write wins; consider revision token later.
* Queue failure: retries with exponential backoff; dead-letter log; metrics on failures.

---

## 19. Acceptance Criteria (MVP)

1. Create lists of each kind; create tasks; reorder via DnD; delete; update.
2. Completing a task plays sound and server re-adds task instantly.
3. After 3 hours of inactivity, opted-in users receive a single aggregated email; sensitive excluded by default.
4. Anonymous usage works with device_key; enabling email creates a profile and links existing lists.
5. CI passes: lint, format check, tests, build both apps.

---

## 20. API Contract Tests (high level)

* Complete → Re-add job run → `is_completed=false`, `activated_at` bumped.
* Reminder scan with 2 overdue tasks in prioritized list + 1 sensitive in sensitive list:

  * Email includes 2 tasks, excludes sensitive unless opt-in set.
* Reorder persists stable indices and GET returns in new order.
