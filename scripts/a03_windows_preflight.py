"""Physical-memory admission check for a Windows A03 candidate repeat."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from .a03_windows_guard import MIB, sample

MIN_AVAILABLE_BYTES = 4608 * MIB
WINDOW_SECONDS = 30
SAMPLE_SECONDS = 5
MAX_SAMPLE_GAP_SECONDS = 6  # Allow one second of scheduler and sampling overhead.

MemorySample = dict[str, int | str]


def check_memory(
    read_sample: Callable[[], MemorySample],
    record: Callable[[dict], None],
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> bool:
    start = clock()
    previous = start
    while True:
        try:
            reading = read_sample()
        except OSError as exc:
            record({"phase": "preflight", "outcome": "FAIL",
                    "reason": f"memory sample failed: {exc}",
                    "elapsed_seconds": clock() - start})
            return False
        now = clock()
        elapsed = now - start
        available = reading.get("physical_available_bytes")
        record({**reading, "phase": "preflight_sample", "elapsed_seconds": elapsed})
        if type(available) is not int or available < 0:
            reason = "memory sample did not report a valid physical_available_bytes value"
        elif available < MIN_AVAILABLE_BYTES:
            reason = f"available physical RAM {available} bytes is below {MIN_AVAILABLE_BYTES} bytes"
        elif now - previous > MAX_SAMPLE_GAP_SECONDS:
            reason = (f"memory sampling gap of {now - previous:.3f} seconds exceeds "
                      f"{MAX_SAMPLE_GAP_SECONDS} seconds")
        else:
            if elapsed >= WINDOW_SECONDS:
                record({"phase": "preflight", "outcome": "PASS", "elapsed_seconds": elapsed,
                        "physical_available_bytes": available})
                return True
            previous = now
            sleep(min(SAMPLE_SECONDS, WINDOW_SECONDS - elapsed))
            continue
        record({"phase": "preflight", "outcome": "FAIL", "reason": reason,
                "elapsed_seconds": elapsed, "physical_available_bytes": available})
        return False


def candidate_preflight(evidence: Path) -> bool:
    with evidence.open("x", encoding="utf-8") as stream:
        def record(event: dict) -> None:
            timestamp = datetime.now(timezone.utc).isoformat()
            stream.write(json.dumps({"timestamp": timestamp, **event}) + "\n")
            stream.flush()

        record({"phase": "preflight_start", "minimum_physical_available_bytes": MIN_AVAILABLE_BYTES,
                "window_seconds": WINDOW_SECONDS, "sample_seconds": SAMPLE_SECONDS})
        try:
            return check_memory(sample, record, time.monotonic, time.sleep)
        except KeyboardInterrupt:
            record({"phase": "preflight", "outcome": "FAIL", "reason": "interrupted"})
            raise

