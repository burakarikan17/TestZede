"""Timeout'ta torun süreçlerin de öldürüldüğünü gerçek alt süreçle doğrular."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from testzede.domain.models import CodeUnit, TestCase
from testzede.execution.coverage_runner import run_tests


def _alive(pid: int) -> bool:
    if sys.platform == "win32":
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], check=False, capture_output=True, text=True
        ).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_timeout_kills_grandchild(tmp_path: Path):
    pid_file = tmp_path / "grandchild.pid"
    code = (
        "def test_spawn():\n"
        "    import subprocess, sys\n"
        "    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"    open({str(pid_file)!r}, 'w').write(str(p.pid))\n"
        "    while True:\n"
        "        pass\n"
    )
    unit = CodeUnit(uid="t/0", source="def f():\n    return 1\n", entry_point="f", dataset=None)
    result = run_tests(unit, [TestCase(name="test_spawn", code=code, origin="rl")], timeout=3)
    assert result.test_outcomes["test_spawn"] == "timeout"

    pid = int(pid_file.read_text())
    try:
        deadline = time.monotonic() + 5
        while _alive(pid) and time.monotonic() < deadline:
            time.sleep(0.2)
        assert not _alive(pid), "torun süreç timeout sonrası hâlâ canlı"
    finally:
        if _alive(pid):
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/PID", str(pid)], check=False, capture_output=True
                )
            else:
                os.kill(pid, signal.SIGKILL)
