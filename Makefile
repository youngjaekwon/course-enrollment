.PHONY: setup check lint typecheck arch test django-checks up down

setup:
	uv sync --locked
	uv run pre-commit install

check: lint typecheck arch test django-checks

lint:
	uv run pre-commit run --all-files

typecheck:
	uv run mypy

arch:
	PYTHONPATH=src uv run lint-imports

test:
	docker compose up --detach --wait db
	uv run pytest

django-checks:
	uv run python src/manage.py makemigrations --check --dry-run
	DJANGO_SETTINGS_MODULE=config.settings.production uv run python src/manage.py check --deploy --fail-level WARNING

up:
	docker compose up --detach --build --wait

down:
	docker compose down
