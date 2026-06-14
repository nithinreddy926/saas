.PHONY: install install-dev run-api run-cli test lint format typecheck docker-build docker-run clean

PYTHON ?= python
PIP ?= pip
APP_MODULE ?= sstl.api.main:app
HOST ?= 0.0.0.0
PORT ?= 8000
IMAGE_NAME ?= sstl

install:
	$(PIP) install -r requirements.txt

install-dev:
	$(PIP) install -e ".[dev]"

run-api:
	uvicorn $(APP_MODULE) --host $(HOST) --port $(PORT) --reload

run-cli:
	$(PYTHON) -m sstl.cli.main

test:
	pytest

lint:
	ruff check .

format:
	ruff format .

typecheck:
	mypy

docker-build:
	docker build -t $(IMAGE_NAME):latest .

docker-run:
	docker run --rm -p $(PORT):8000 --env-file .env $(IMAGE_NAME):latest

clean:
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
