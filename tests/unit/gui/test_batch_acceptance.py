"""STD 3.8 ek durumları. Gerçek veri koşuları yerel ayrım dosyalarını kullanır."""

import csv
from collections.abc import Iterator
from pathlib import Path

import openpyxl
import pytest
from PySide6.QtWidgets import QMessageBox
from pytestqt.qtbot import QtBot

from testzede.datasets.splits import read_split
from testzede.gui.pages.batch_page import BatchPage

DATA_DIR = Path(__file__).resolve().parents[3] / "data"


@pytest.fixture(autouse=True)
def capture_warnings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Arka plan işi başarısız olursa modal iletiyi açmadan hata nedenini gösterir."""
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text: messages.append(text))
    yield
    assert not messages, messages


def _run(qtbot: QtBot, data_dir: Path, reports: Path, label: str, limit: int) -> BatchPage:
    page = BatchPage(data_dir=data_dir, reports_root=reports)
    qtbot.addWidget(page)
    index = page.target_box.findText(label)
    assert index >= 0, label
    page.target_box.setCurrentIndex(index)
    page.limit_box.setValue(limit)
    page.start_button.click()
    qtbot.waitUntil(lambda: page.start_button.isEnabled() and not page._tasks.busy, timeout=300_000)
    assert page.status.text().startswith("Bitti")
    return page


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


@pytest.mark.parametrize(
    ("split", "dataset"), [("development", "testgeneval-lite"), ("main", "testgeneval")]
)
def test_batch_real_split(qtbot: QtBot, tmp_path: Path, split: str, dataset: str) -> None:
    """8.5–8.6: ayrımdaki ilk birim arayüzde tamamlanır ve üç biçimde raporlanır."""
    split_path = DATA_DIR / "splits" / f"{split}.json"
    if not split_path.is_file():
        pytest.skip(f"Gerçek veri ve {split}.json gerekli: testzede make-splits")
    if any(not (DATA_DIR / "raw" / name).is_file() for name in read_split(split_path).sources):
        pytest.skip(f"{split} için ham veri dosyaları gerekli")
    page = _run(qtbot, DATA_DIR, tmp_path, f"Split: {split}", 1)
    assert page.table.rowCount() == page.progress.value() == page.progress.maximum() == 1
    assert page.table.item(0, 1).text() == "tamam"
    (folder,) = tmp_path.glob(f"*/{dataset}")
    (row,) = _rows(folder / "results.csv")
    assert row["uid"] == page.table.item(0, 0).text()
    assert row["dataset"] == dataset and row["status"] == "ok" and row["error"] == ""
    assert int(row["tests"]) > 0
    assert (folder / "report.xlsx").is_file() and (folder / "report.html").is_file()


def test_batch_continues_after_bad_unit(qtbot: QtBot, tmp_path: Path) -> None:
    """8.7: ilk birimin hatası rapora yazılır ve sonraki birim için test üretilir."""
    folder = tmp_path / "data" / "raw" / "small67"
    folder.mkdir(parents=True)
    book = openpyxl.Workbook()
    # Kaynak ayrıştırılabilir, ancak varsayılan sözlükte liste anahtarı geçersizdir.
    book.active.append(["def broken(labels={['tr']: 1}):\n    return len(labels)\n"])
    book.active.append(["def increment(x: int):\n    return x + 1\n"])
    book.save(folder / "cases.xlsx")
    reports = tmp_path / "reports"
    page = _run(qtbot, tmp_path / "data", reports, "Veri seti: small67", 2)

    assert page.table.rowCount() == page.progress.value() == page.progress.maximum() == 2
    assert [page.table.item(i, 1).text() for i in range(2)] == ["hata", "tamam"]
    (folder,) = reports.glob("*/small67")
    failed, ok = _rows(folder / "results.csv")
    assert (failed["uid"], failed["status"]) == ("small67/1", "error")
    assert failed["error"] and failed["error"] == page.table.item(0, 7).text()
    assert (ok["uid"], ok["status"], ok["error"]) == ("small67/2", "ok", "")
    assert int(ok["tests"]) > 0
    (summary,) = _rows(folder / "summary.csv")
    assert (summary["units"], summary["failed"]) == ("2", "1")
