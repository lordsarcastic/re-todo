# ReTodo

ReTodo is a productivity-focused todo application that automatically re-adds completed tasks, nudges users when items remain untouched, and supports sensitive/prioritized lists. The repo is a monorepo containing both the Django backend (REST API + Celery workers) and Angular frontend (Vite + Tailwind), along with Docker, CI, and developer tooling.

## Contents

- `backend/` — Django 5 + DRF project with Celery jobs, Postgres persistence, and Ruff/Pytest tooling.
- `frontend/` — Angular 19 SPA bootstrapped with Vite, Tailwind CSS, Biome linting, and Vitest tests.
- `docs/` — Architecture and onboarding guides that can be published as a static site.
- `docker-compose.yml` — Development/deployment topology for Postgres, Redis, backend, worker, beat, and frontend containers.
- `.github/workflows/` — GitHub Actions pipelines for backend and frontend quality gates.
- `Makefile` — Convenience targets for running the stack, linting, and tests.

## Quick Start

1. **Clone & install prerequisites**
   - Python 3.12+, Node 20+, Docker (for full stack), `uv` (`pipx install uv`).
2. **Bring up services via Docker Compose**
   ```bash
   make up
   ```
   This builds backend/frontend images and starts Postgres, Redis, Django API, Celery worker/beat, and the frontend served via nginx.
3. **Shut down the stack**
   ```bash
   make down
   ```

### Manual development workflow

Backend:
```bash
cd backend
uv sync
uv run python manage.py migrate
uv run python manage.py runserver 0.0.0.0:8000
```
Run Celery worker and beat in separate terminals:
```bash
uv run celery -A app worker -l info
uv run celery -A app beat -l info
```

Frontend:
```bash
cd frontend
npm install
npm run dev -- --host
```
Set `VITE_API_BASE_URL` if the API is not on `http://localhost:8000`.

## Quality & Testing

- **Backend:** `make be-fmt`, `make be-lint`, `make be-test`
- **Frontend:** `make fe-check`, `make fe-test`

CI mirrors these via `backend-ci` and `frontend-ci` workflows.

## Documentation

Comprehensive architecture and onboarding notes are available under `docs/`:
- [Architecture Overview](docs/architecture.md)
- [Backend Guide](docs/backend.md)
- [Frontend Guide](docs/frontend.md)
- [Operations & Tooling](docs/operations.md)

## License

See [LICENSE](LICENSE) for details.
