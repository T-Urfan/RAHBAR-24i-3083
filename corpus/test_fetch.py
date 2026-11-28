"""Regression tests for verifying downloads against the tracked reference."""

import hashlib
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).with_name("fetch.py")


def test_verify_uses_independent_reference(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    data = raw / "policy.txt"
    data.write_bytes(b"sample policy")
    digest = hashlib.sha256(data.read_bytes()).hexdigest()
    reference = tmp_path / "reference.md"
    reference.write_text(f"| `policy.txt` | {data.stat().st_size} | `{digest}` |\n", encoding="utf-8")
    (raw / "MANIFEST.md").write_text("# Generated, untrusted manifest\n", encoding="utf-8")
    cmd = [sys.executable, "-B", str(SCRIPT), "--verify", "--dest", str(raw)]
    empty = subprocess.run(cmd, capture_output=True, text=True)
    assert empty.returncode == 1
    assert "Invalid manifest" in empty.stderr

    pinned = cmd + ["--manifest", str(reference)]
    good = subprocess.run(pinned, capture_output=True, text=True)
    assert good.returncode == 0
    assert "1 of 1 match the manifest" in good.stdout

    data.write_bytes(b"modified")
    bad = subprocess.run(pinned, capture_output=True, text=True)
    assert bad.returncode == 1
    assert "changed" in bad.stdout
