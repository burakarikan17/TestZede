# Repository Guidelines

## Project Structure and Module Organization

TestZede is a Python 3.11 desktop and CLI tool for code analysis and reinforcement-learning-based test generation. Source lives in `src/testzede/`. `cli.py` defines the `testzede` command, and the PySide6 interface lives in `gui/`. Route GUI operations through `services/` and use shared models from `domain/models.py` across layers. Core packages include `analysis/`, `execution/`, `rl/`, `mutation/`, `prediction/`, `datasets/`, and `batch/`.

`configs/` holds experiment settings, `scripts/bench.py` runs benchmarks, and `docs/` contains specifications, diagrams, and manual acceptance-test evidence. Keep downloaded datasets, generated splits, and local reports out of commits. See [ARCHITECTURE.md](ARCHITECTURE.md) for module boundaries.

## Build, Test, and Development Commands

Create and activate a Python 3.11 virtual environment (`python -m venv .venv`), then run commands from the repository root.

- `python -m pip install -e ".[dev]"` installs the package in editable mode with development tools.
- `pre-commit install` enables Ruff lint and format hooks.
- `testzede gui` launches the desktop app. `testzede --help` lists CLI commands.
- `python -m pip wheel --no-deps --wheel-dir dist .` builds the package wheel.
- `ruff check .` and `ruff format --check .` reproduce CI style checks. Use `ruff format .` to apply formatting.

## Coding Style and Naming

Use four-space indentation, Ruff's 100-character line length, `snake_case` for modules and functions, and `PascalCase` for classes. Give public functions type annotations and short docstrings. Use `pathlib.Path` for paths and explicit UTF-8 encoding for text files. Execute code under test in the sandbox subprocess with a timeout.

## Testing Guidelines

Run `pytest -q` for the full suite or `pytest -q tests/unit/gui` for a focused run. Use `test_*.py` files and `test_*` functions under `tests/unit/<module>/`. GUI tests use `pytest-qt` in offscreen mode, and white-box tests live in `tests/whitebox/`. Run `pytest --cov=testzede` and aim for at least 70% line coverage in core modules. Real-dataset tests skip when local fixtures are absent.

## Commit and Pull Request Guidelines

Branch from `develop` and open PRs against it. Link the GitHub Projects card and summarize the change and verification. Screenshots help reviewers assess visible GUI changes. Use Conventional Commits such as `fix(gui): ignore analysis results that arrive after shutdown`. PRs require green Windows and macOS CI and one approval. Changes to `domain/models.py` require three approvals. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow.
