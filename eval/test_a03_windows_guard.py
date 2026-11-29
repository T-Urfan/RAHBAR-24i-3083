"""Exercise the existing guard using deterministic resource observations."""

from types import SimpleNamespace

import pytest

from scripts import a03_windows_guard as guard


@pytest.mark.parametrize("readings,expected", [([767, 767, 767], 75), ([767, 768, 767], 0)])
def test_runtime_physical_cutoff(monkeypatch, tmp_path, readings, expected):
    # Each running sample is observed once and sampled again for its evidence line.
    values = iter([4096, 4096] + [v for v in readings for _ in range(2)] + [readings[-1]])
    monkeypatch.setattr(guard, "sample", lambda: {
        "physical_available_bytes": next(values) * guard.MIB,
        "commit_available_bytes": 4 * guard.GIB,
        "model_drive_free_bytes": 10 * guard.GIB,
        "system_drive_free_bytes": 4 * guard.GIB,
    })
    worker = SimpleNamespace(pid=42, returncode=None, polls=0)

    class Task:
        pid = worker.pid
        returncode = None

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def poll(self):
            worker.polls += 1
            if worker.polls > len(readings):
                self.returncode = 0
            return self.returncode

    stopped = []
    monkeypatch.setattr(guard.subprocess, "Popen", lambda *a, **kw: Task())
    monkeypatch.setattr(guard, "stop_child", lambda task: stopped.append(task.pid))
    monkeypatch.setattr(guard.time, "sleep", lambda _: None)
    monkeypatch.setattr("sys.argv", ["guard", "--samples", str(tmp_path / "samples.jsonl"),
                                    "--output", str(tmp_path / "run.log"), "--", "fake"])
    assert guard.main() == expected
    assert stopped == ([42] if expected == 75 else [])

