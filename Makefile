install:
	poetry lock
	poetry install --with dev

start-app: selfcheck lint test
	poetry run python -m airflights.app

lint:
	poetry run ruff check airflights tests

format:
	poetry run ruff format airflights tests

test:
	poetry run pytest -v

test-coverage:
	poetry run pytest --cov=airflights --cov-report=term-missing

selfcheck:
	poetry check

dev-start:
	poetry run python -m airflights.app

.PHONY: install start-app lint format test test-coverage selfcheck dev-start
