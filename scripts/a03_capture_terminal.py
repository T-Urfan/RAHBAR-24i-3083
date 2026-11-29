"""Capture an actual Windows Terminal run for the A03 screenshot appendix."""

from __future__ import annotations

import argparse
import ctypes
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import ImageGrab


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("command")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = root / "output/screenshots" / f"{args.name}.png"
    title = f"A03-CAPTURE-{args.name}-{int(time.time())}"
    script = Path(tempfile.gettempdir()) / "rahbar-a03" / f"{title}.ps1"
    script.parent.mkdir(exist_ok=True)
    safe_command = args.command.replace("'", "''")
    script.write_text(
        f"$Host.UI.RawUI.WindowTitle='{title} RUNNING'\n"
        f"Set-Location '{root}'\nClear-Host\n"
        f"Write-Host 'PS> {safe_command}' -ForegroundColor Cyan\n"
        f"{args.command}\n"
        f"$Host.UI.RawUI.WindowTitle='{title} READY'\n"
        "Read-Host 'Press Enter to close'\n",
        encoding="utf-8",
    )
    subprocess.Popen(["wt.exe", "new-tab", "powershell.exe", "-NoExit", "-File", str(script)])
    user32 = ctypes.windll.user32
    hwnd = None
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def find_window(handle: int, _unused: int) -> bool:
        nonlocal hwnd
        length = user32.GetWindowTextLengthW(handle)
        if length:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(handle, buf, length + 1)
            if f"{title} READY" in buf.value:
                hwnd = handle
                return False
        return True

    for _ in range(90):
        user32.EnumWindows(callback_type(find_window), 0)
        if hwnd:
            break
        time.sleep(0.5)
    if not hwnd:
        raise TimeoutError("terminal command did not finish")
    user32.ShowWindow(hwnd, 3)
    user32.keybd_event(0x12, 0, 0, 0)
    user32.keybd_event(0x12, 0, 2, 0)
    user32.SetForegroundWindow(hwnd)
    user32.SetCursorPos(1800, 500)
    time.sleep(1.2)
    ImageGrab.grab().save(out)
    print(out)


if __name__ == "__main__":
    main()
