"""CLI çıktısı, Türkçe harfleri içermeyen kod sayfalarında da çalışır (#46)."""

import io
import sys

import pytest

from testzede import cli


def _redirect(monkeypatch: pytest.MonkeyPatch, name: str) -> io.BytesIO:
    """Akışı, yönlendirilmiş Windows çıktısı gibi cp1252 kodlamalı bir akışla değiştirir."""
    raw = io.BytesIO()
    monkeypatch.setattr(sys, name, io.TextIOWrapper(raw, encoding="cp1252"))
    return raw


def test_help_is_written_as_utf8_when_redirected(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = _redirect(monkeypatch, "stdout")
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--help"])
    sys.stdout.flush()
    assert exit_info.value.code == 0
    assert "toplu test çalıştır" in raw.getvalue().decode("utf-8")


def test_error_message_is_written_as_utf8_when_redirected(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    raw = _redirect(monkeypatch, "stderr")
    argv = ["batch", "--dataset", "small67", "--config", str(tmp_path / "ığş.yaml")]
    assert cli.main(argv) == 1
    sys.stderr.flush()
    text = raw.getvalue().decode("utf-8")
    assert text.startswith("Hata: ") and "ığş.yaml" in text


def test_missing_streams_are_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    """Konsolsuz (pythonw) başlatmada akışlar ``None`` olur."""
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setitem(cli._COMMANDS, "gui", lambda args: 0)
    assert cli.main(["gui"]) == 0
