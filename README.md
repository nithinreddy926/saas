# SSTL: Social Stream Trust Layer

SSTL is a Python 3.12 project scaffold for a FastAPI service with a Rich-powered CLI dashboard.

## Status

Project scaffolding only. Business logic has not been implemented yet.

## Tech Stack

- Python 3.12
- FastAPI
- Pydantic v2
- Rich CLI Dashboard
- Pytest
- Docker

## Project Layout

```text
sstl/
  src/sstl/
    api/
    cli/
    core/
    models/
    services/
  tests/
  docker/
```

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run API

```bash
make run-api
```

## Run CLI

```bash
make run-cli
```

## Tests

```bash
make test
```

## Docker

```bash
make docker-build
make docker-run
```
