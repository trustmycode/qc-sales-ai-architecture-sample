.PHONY: test coverage ruff format-check types semgrep complexity gitleaks verify migrate up down

PYTHON ?= python
PYTEST ?= pytest
SEMGREP_HOME ?= /tmp/crm-quality-review-semgrep
SEMGREP_CERT_FILE := $(shell "$(PYTHON)" -c 'import certifi; print(certifi.where())')

test:
	"$(PYTEST)" tests -v

coverage:
	"$(PYTEST)" tests --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=80

ruff:
	"$(PYTHON)" -m ruff check .

format-check:
	"$(PYTHON)" -m ruff format --check .

types:
	"$(PYTHON)" -m mypy app

semgrep:
	mkdir -p $(SEMGREP_HOME)
	HOME="$(SEMGREP_HOME)" SSL_CERT_FILE="$(SEMGREP_CERT_FILE)" semgrep --metrics off --disable-version-check --config semgrep/rules.yml --error app tests

complexity:
	"$(PYTHON)" -m radon cc app --show-complexity --average

gitleaks:
	gitleaks dir --redact .

verify: coverage ruff format-check types semgrep complexity

migrate:
	"$(PYTHON)" -m alembic upgrade head

up:
	docker compose up --build

down:
	docker compose down
