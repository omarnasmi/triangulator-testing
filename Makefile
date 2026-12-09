test:
	python -m pytest

unit_test:
	python -m pytest -m "not performance"

perf_test:
	python -m pytest -m performance

coverage:
	coverage run -m pytest && coverage report --show-missing --fail-under=100

lint:
	ruff check

doc:
	pdoc --html -o docs --force triangulator

run:
	python -m flask --app triangulator.app:create_app run --debug
