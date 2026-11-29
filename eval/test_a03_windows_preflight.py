from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import a03_windows_preflight as preflight


class FakeClock:
    now = 0.0

    def read(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def run_check(values: list[int], clock: FakeClock) -> tuple[bool, list[dict]]:
    samples = iter(values)
    events: list[dict] = []
    passed = preflight.check_memory(
        lambda: {"physical_available_bytes": next(samples)},
        events.append, clock.read, clock.sleep)
    return passed, events


def test_admits_only_after_full_window() -> None:
    clock = FakeClock()
    passed, events = run_check([preflight.MIN_AVAILABLE_BYTES] * 7, clock)
    assert passed
    assert [event["elapsed_seconds"] for event in events[:-1]] == list(range(0, 31, 5))
    assert events[-1]["outcome"] == "PASS"


@pytest.mark.parametrize("good_samples", [0, 3, 6])
def test_refuses_low_memory_including_at_end_of_window(good_samples: int) -> None:
    clock = FakeClock()
    lower = preflight.MIN_AVAILABLE_BYTES - 1
    passed, events = run_check([preflight.MIN_AVAILABLE_BYTES] * good_samples + [lower], clock)
    assert not passed
    assert events[-1]["outcome"] == "FAIL"
    assert events[-1]["reason"] == (
        f"available physical RAM {lower} bytes is below {preflight.MIN_AVAILABLE_BYTES} bytes")
    assert events[-1]["elapsed_seconds"] == 5 * good_samples


def test_refuses_unobserved_window_after_scheduler_gap() -> None:
    clock = FakeClock()
    events: list[dict] = []
    assert not preflight.check_memory(
        lambda: {"physical_available_bytes": preflight.MIN_AVAILABLE_BYTES},
        events.append, clock.read, lambda _: clock.sleep(30))
    assert events[-1]["outcome"] == "FAIL"
    assert events[-1]["reason"] == "memory sampling gap of 30.000 seconds exceeds 6 seconds"


def test_logs_timestamped_sampling_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> dict:
        raise OSError("memory API unavailable")

    monkeypatch.setattr(preflight, "sample", fail)
    evidence = tmp_path / "attempt.jsonl"
    assert not preflight.candidate_preflight(evidence)
    saved = evidence.read_bytes()
    rows = [json.loads(line) for line in saved.splitlines()]
    assert [row["phase"] for row in rows] == ["preflight_start", "preflight"]
    assert all(row["timestamp"].endswith("+00:00") for row in rows)
    assert rows[-1]["outcome"] == "FAIL"
    assert rows[-1]["reason"] == "memory sample failed: memory API unavailable"
    with pytest.raises(FileExistsError):
        preflight.candidate_preflight(evidence)
    assert evidence.read_bytes() == saved

