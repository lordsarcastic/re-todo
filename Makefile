.PHONY: up down be-fmt be-lint fe-check be-test fe-test

up:
	docker compose up -d --build
	docker compose logs -f

down:
	docker compose down -v

be-fmt:
	cd backend && uv run ruff format .

be-lint:
	cd backend && uv run ruff check .

fe-check:
	cd frontend && npx @biomejs/biome check .

be-test:
	docker compose run --rm backend uv run --extra dev pytest

fe-test:
	cd frontend && npm run test -- --run
