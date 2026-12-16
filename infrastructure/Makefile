ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
REQS := infrastructure/requirements-dev.txt

.PHONY: install lint format typecheck test cov build check study clean

install:
	cd $(ROOT) && pip install -r $(REQS) && pip install -e . --no-deps

lint:
	cd $(ROOT) && ruff check . && ruff format --check .

format:
	cd $(ROOT) && ruff check --fix . && ruff format .

typecheck:
	cd $(ROOT) && mypy

test:
	cd $(ROOT) && pytest -q

cov:
	cd $(ROOT) && pytest -q --cov=alphaaudit --cov-report=term-missing

build:
	cd $(ROOT) && python -m build && twine check --strict dist/*

check:
	cd $(ROOT) && bash scripts/check.sh --build

study:
	cd $(ROOT) && alphaaudit study

clean:
	cd $(ROOT) && rm -rf dist build .pytest_cache .mypy_cache .ruff_cache .coverage coverage.xml
	cd $(ROOT) && find . -name __pycache__ -type d -prune -exec rm -rf {} +
