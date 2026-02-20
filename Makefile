.PHONY: setup up down test lint fmt migrate logs shell

setup:
	cp -n .env.example .env || true
	pip install -e ".[dev]"

up:
	docker compose up -d --build

down:
	docker compose down

test:
	python -m pytest tests/ -v --tb=short

test-cov:
	python -m pytest tests/ -v --tb=short --cov=app --cov-report=term-missing

lint:
	ruff check app/ tests/
	ruff format --check app/ tests/

fmt:
	ruff check --fix app/ tests/
	ruff format app/ tests/

migrate:
	alembic upgrade head

migrate-create:
	alembic revision --autogenerate -m "$(msg)"

logs:
	docker compose logs -f app

shell:
	docker compose exec app bash
