# CI/CD Pipeline

AlphaAudit uses one GitHub Actions workflow, [`cicd.yml`](../workflows/cicd.yml). It has five jobs that run in parallel: linting and types, tests, package build, Docker image and CodeQL analysis. See the [root README](../../README.md) for the project overview.

## Triggers

| Trigger             | Scope                       | Jobs that run              |
| ------------------- | --------------------------- | -------------------------- |
| `push`              | `main` and tags `v*`        | All five                   |
| `pull_request`      | Pull requests to any branch | All five                   |
| `schedule`          | Mondays at 05:17 UTC        | All five                   |
| `workflow_dispatch` | Manual, `run` = `ci`        | All five                   |
| `workflow_dispatch` | Manual, `run` = `study`     | None: every job is skipped |

The manual form also offers `refresh`, `power_seeds` and `histories`. No job reads them at present.

A `v*` tag runs the same checks as any push. The workflow does not create a GitHub release or publish a package.

## Pipeline Overview

```mermaid
flowchart LR
    trigger["Push, pull request, schedule, manual"] --> lint["lint and types"]
    trigger --> test["tests"]
    trigger --> build["build package"]
    trigger --> docker["docker image"]
    trigger --> codeql["codeql"]
```

| Job ID   | Display name   | Timeout    | Runtime        |
| -------- | -------------- | ---------- | -------------- |
| `lint`   | lint and types | 15 minutes | Python 3.12    |
| `test`   | tests          | 30 minutes | Python 3.12    |
| `build`  | build package  | 15 minutes | Python 3.12    |
| `docker` | docker image   | 20 minutes | Docker         |
| `codeql` | codeql         | 20 minutes | CodeQL, Python |

All jobs run on `ubuntu-latest`. No job depends on another, and there is no single summary job. To block merges, add a branch protection rule or ruleset that requires all five checks.

## Shared Settings

| Setting     | Value                                                                                 |
| ----------- | ------------------------------------------------------------------------------------- |
| Concurrency | One group per Git ref. A newer run cancels the one in progress only for pull requests |
| Permissions | `contents: read`; `codeql` also has `security-events: write`                          |
| Environment | `PYTHON_VERSION=3.12`, `PIP_DISABLE_PIP_VERSION_CHECK=1`, `PYTHONUTF8=1`              |
| Pip cache   | `lint`, `test` and `build`, keyed on `infrastructure/requirements*.txt`               |

## Job: lint and types

Installs `infrastructure/requirements-dev.txt` and the package in editable mode. The format, type and ShellCheck steps still run if an earlier check fails.

| Step       | Command                               |
| ---------- | ------------------------------------- |
| Lint       | `ruff check . --output-format=github` |
| Format     | `ruff format --check --diff .`        |
| Types      | `mypy`                                |
| ShellCheck | `shellcheck -x scripts/*.sh`          |

## Job: tests

| Step       | Command or detail                                                       |
| ---------- | ----------------------------------------------------------------------- |
| Tests      | `pytest -q --cov=alphaaudit --cov-report=xml --cov-report=term-missing` |
| Coverage   | Fails below 90% (`fail_under` in `pyproject.toml`)                      |
| Smoke test | `alphaaudit --help` and `python -m alphaaudit --help`                   |
| Artifact   | Uploads `coverage.xml` only when the earlier steps pass                 |

## Job: build package

| Step          | Detail                                                                                  |
| ------------- | --------------------------------------------------------------------------------------- |
| Build         | `python -m build` with `build==1.6.1`                                                   |
| Metadata      | `twine check --strict dist/*` with `twine==7.0.0`                                       |
| Contents      | The wheel must include `configs/study.toml` and `py.typed`, and must not include tests  |
| Clean install | Installs the pinned requirements and the wheel in a new environment, then runs `--help` |
| Artifact      | Uploads `dist/`                                                                         |

## Job: docker image

Builds `infrastructure/Dockerfile` as `alphaaudit:ci` and runs `--help` in the container. The image is not pushed.

## Job: codeql

Initialises CodeQL for Python and runs the analysis. Results appear in the repository's code scanning alerts.

## Artifacts

| Artifact       | Produced by   | Contents        | Retention |
| -------------- | ------------- | --------------- | --------- |
| `coverage-xml` | tests         | `coverage.xml`  | 14 days   |
| `dist`         | build package | Wheel and sdist | 14 days   |

## Reproducing the Checks Locally

Run from the repository root, in a virtual environment with Python 3.12.

```bash
pip install -r infrastructure/requirements-dev.txt
pip install -e . --no-deps

# lint and types
ruff check .
ruff format --check --diff .
mypy
shellcheck -x scripts/*.sh

# tests
pytest -q --cov=alphaaudit --cov-report=term-missing
alphaaudit --help
python -m alphaaudit --help

# build package (clear old builds first)
rm -rf dist build
python -m build
twine check --strict dist/*

# docker image
docker build -f infrastructure/Dockerfile -t alphaaudit:ci .
docker run --rm alphaaudit:ci --help
```

`bash scripts/check.sh --build` covers Ruff, mypy, the tests and the package metadata check. It does not run ShellCheck, the smoke test, the clean wheel install, Docker or CodeQL.

## Changing the Workflow

| If you change           | Also update                                                                           |
| ----------------------- | ------------------------------------------------------------------------------------- |
| `build` or `twine` pins | `cicd.yml`, `pyproject.toml` and `infrastructure/requirements-dev.txt`                |
| The Python version      | `PYTHON_VERSION`, `infrastructure/Dockerfile` and the classifiers in `pyproject.toml` |
| Jobs or triggers        | This file and the CI/CD section of the root README                                    |
