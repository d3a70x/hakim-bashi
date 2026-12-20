.PHONY: install install-db dev format lint typecheck test test-db check docker-build docker-up docker-down

install:
	uv sync --locked

install-db:
	uv sync --locked --extra db

dev:
	uv run uvicorn app.main:app --reload

format:
	uv run --locked ruff format .

lint:
	uv run --locked ruff check .

typecheck:
	uv run --locked --extra db pyright

test: install
	uv run --no-sync pytest -m "not db"

test-db: install-db
	uv run --no-sync pytest -m "not base"

check: test
	$(MAKE) install-db
	uv lock --check
	uv run --no-sync ruff check .
	uv run --no-sync ruff format --check .
	uv run --no-sync pyright
	uv run --no-sync pytest -m "not base"

docker-build:
	docker build -t hakim-bashi-api .

docker-up:
	docker compose up --build -d --wait

docker-down:
	docker compose down
