"""``TaskRunner`` biten işi güvenle temizler: worker yalnızca bir kez silinir."""

from testzede.gui import worker as worker_module


def test_cleanup_waits_for_thread_and_does_not_schedule_second_delete(qtbot, monkeypatch):
    scheduled = []

    class SpyWorker(worker_module.Worker):
        def deleteLater(self) -> None:
            scheduled.append(self)
            super().deleteLater()

    monkeypatch.setattr(worker_module, "Worker", SpyWorker)
    runner = worker_module.TaskRunner()
    results = []
    runner.start(lambda w: 42, on_finished=results.append, on_failed=results.append)
    thread = runner._thread
    qtbot.waitUntil(lambda: not runner.busy, timeout=5000)
    assert results == [42]
    assert thread.isFinished()
    assert scheduled == []


def test_runner_can_be_reused_many_times(qtbot):
    runner = worker_module.TaskRunner()
    results = []
    for i in range(50):
        runner.start(lambda w, i=i: i, on_finished=results.append, on_failed=results.append)
        qtbot.waitUntil(lambda: not runner.busy, timeout=5000)
    assert results == list(range(50))
