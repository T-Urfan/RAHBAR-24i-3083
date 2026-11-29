"""Run an authorized Windows model command while recording memory and disk headroom."""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import json
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

MIB = 1024 ** 2
GIB = 1024 ** 3


class MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.wintypes.DWORD),
        ("load", ctypes.wintypes.DWORD),
        *[(name, ctypes.c_ulonglong) for name in (
            "physical_total", "physical_available", "commit_limit", "commit_available",
            "virtual_total", "virtual_available", "extended_available")],
    ]


def sample() -> dict:
    memory = MemoryStatus()
    memory.length = ctypes.sizeof(memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise ctypes.WinError()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "physical_available_bytes": memory.physical_available,
        "physical_total_bytes": memory.physical_total,
        "commit_available_bytes": memory.commit_available,
        "system_drive_free_bytes": shutil.disk_usage("C:\\").free,
        "model_drive_free_bytes": shutil.disk_usage("D:\\").free,
    }


def stop_child(worker: subprocess.Popen) -> None:
    # Windows' venv launcher can spawn the actual Python interpreter as its child.
    subprocess.run(["taskkill.exe", "/PID", str(worker.pid), "/T", "/F"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   check=False, timeout=10)
    if worker.poll() is None:
        worker.terminate()
    worker.wait(timeout=10)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("specify the command after --")
    with args.samples.open("x", encoding="utf-8") as samples, args.output.open("xb") as output:

        def record(**event: object) -> None:
            samples.write(json.dumps({**sample(), **event}) + "\n")
            samples.flush()

        record(phase="start", command=command)
        initial = sample()
        if (initial["commit_available_bytes"] < GIB
                or initial["physical_available_bytes"] < 768 * MIB
                or initial["model_drive_free_bytes"] < 5 * GIB
                or initial["system_drive_free_bytes"] < GIB):
            record(phase="guard", reason="insufficient headroom before launch")
            return 75
        with subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT) as worker:
            low_physical = 0
            try:
                while worker.poll() is None:
                    status = sample()
                    record(phase="running", pid=worker.pid)
                    low_physical = (low_physical + 1
                                    if status["physical_available_bytes"] < 768 * MIB else 0)
                    if (status["commit_available_bytes"] < GIB or low_physical >= 3
                            or status["model_drive_free_bytes"] < 5 * GIB
                            or status["system_drive_free_bytes"] < GIB):
                        record(phase="guard", reason="low memory or disk space", pid=worker.pid)
                        stop_child(worker)
                        return 75
                    time.sleep(5)
            except BaseException:
                if worker.poll() is None:
                    stop_child(worker)
                raise
            record(phase="exit", code=worker.returncode)
            return int(worker.returncode or 0)


if __name__ == "__main__":
    raise SystemExit(main())
