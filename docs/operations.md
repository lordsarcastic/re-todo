# Operations & Tooling

## Developer Onboarding Checklist
1. **Clone the repo & install prerequisites**
   - Python 3.12+
   - Node.js 20+
   - Docker Desktop / Podman
   - `uv` (`pipx install uv`) and `npm` (ships with Node)
2. **Copy environment examples**
   - Backend uses `DATABASE_URL`, `REDIS_URL`, `DJANGO_SECRET_KEY` (set via shell or `.env`).
   - Frontend reads `VITE_API_BASE_URL` at build/run time.
3. **Install deps**
   ```bash
   make be-test   # installs via uv automatically during pytest
   make fe-test   # runs npm install via npm scripts
   ```

## Running the Full Stack
### With Docker Compose (recommended parity)
```bash
make up
```
This builds backend/frontend images, starts Postgres, Redis, API, Celery worker, Celery beat, and the frontend container. Logs stream until interrupted. To tear down:
```bash
make down
```

### Manual (hot reload while developing)
1. Start Postgres + Redis locally (Docker or system services).
2. Run backend server via `uv run python manage.py runserver`.
3. Run Celery worker and beat in separate terminals (see [backend.md](backend.md)).
4. Run frontend with `npm run dev` and ensure `VITE_API_BASE_URL` points to the backend.

## Make Targets
| Target | Description |
|--------|-------------|
| `make up` | Build + launch docker-compose stack (foreground logs). |
| `make down` | Stop containers and prune volumes. |
| `make be-fmt` / `make be-lint` | Ruff format/check via `uv`. |
| `make be-test` | Pytest suite. |
| `make fe-check` | Biome lint/format. |
| `make fe-test` | Vitest unit tests. |

## Continuous Integration
Two GitHub Actions workflows enforce quality:
- `.github/workflows/backend.yml`
  - Spins up Postgres/Redis services.
  - Installs Python deps via `uv sync --frozen` (requires `uv.lock` once available).
  - Runs Ruff format check, Ruff lint, and Pytest.
- `.github/workflows/frontend.yml`
  - Installs Node 20.
  - Executes `npm ci`, Biome check, Vitest, and Vite build.

CI artifacts provide parity with local commands. Keep both pipelines green before merging.

## Container Images
- **Backend Dockerfile**: Python 3.12 slim + `uv pip compile` for deterministic installs; launches Django via `uv run python manage.py runserver` by default.
- **Frontend Dockerfile**: Multi-stage build producing static assets served by nginx (port 80). Compose maps it to host `5173`.

## Observability & Health
- `/api/health` returns build metadata (`version`, `commit`). Populate via environment variables in deployment pipelines.
- Celery logs surface in `docker compose logs celery` / `beat`.
- Database readiness ensured via healthcheck in `docker-compose.yml` (`pg_isready`).

## Release Workflow (suggested)
1. Ensure `uv lock` and `package-lock.json`/`pnpm-lock.yaml` are up-to-date.
2. Run `make be-test fe-test` locally.
3. Push feature branch; GitHub Actions gates PR.
4. Tag release and push; downstream CD system pulls container images built from the Dockerfiles provided.

Refer back to the [index](index.md) for navigation.
