"""Kesilen pytest koşusundan sonuç kurtarmak için geçici conftest.py olarak yüklenir."""

import os
from pathlib import Path

import pytest

_WORKSPACE = Path(__file__).parent
# Dizin yolu ortamdan çekilir; test kodu bulamasın diye pop edilir. Yoksa eklenti pasif kalır.
_DIR = os.environ.pop("TESTZEDE_PROGRESS_DIR", None)
_PROGRESS = Path(_DIR) / "progress.tsv" if _DIR else None
_SELECTION = Path(_DIR) / "pending-tests.txt" if _DIR else None
_PENDING = (
    set(_SELECTION.read_text(encoding="utf-8").splitlines())
    if _SELECTION is not None and _SELECTION.exists()
    else None
)
_FAILED: dict[str, str] = {}


def _record(path: Path, state: str) -> None:
    if _PROGRESS is None:
        return
    with _PROGRESS.open("a", encoding="utf-8") as progress:
        progress.write(f"{path.name}\t{state}\n")


def pytest_ignore_collect(collection_path: Path) -> bool | None:
    if (
        _PENDING is not None
        and collection_path.match("test_*.py")
        and collection_path.name not in _PENDING
    ):
        return True
    return None


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report(collector):
    path = collector.path
    if path.parent == _WORKSPACE and path.match("test_*.py"):
        _record(path, "running")
        result = yield
        if result.failed:
            _FAILED[path.name] = "error"
        _record(path, "idle")
        return result
    return (yield)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.failed:
        name = report.nodeid.split("::", 1)[0]
        if report.when != "call":
            _FAILED[name] = "error"
        else:
            _FAILED.setdefault(name, "failed")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item, nextitem):
    _record(item.path, "running")
    result = yield
    if nextitem is None or nextitem.path != item.path:
        if os.environ.get("COVERAGE_RUN"):
            from coverage import Coverage

            # Coverage verisini pytest normal çıkışına bırakmak timeout'ta kayba yol açar.
            if (coverage := Coverage.current()) is not None:
                coverage.save()
        _record(item.path, _FAILED.pop(item.path.name, "passed"))
    else:
        _record(item.path, "idle")
    return result
