"""ADB helpers for the MuMu / Android emulator.

Only the Python standard library is used here so the module can also be
imported by small standalone diagnostics.
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _complete_frame(img: np.ndarray | None) -> bool:
    """Reject decoded screenshots with a large zero-filled edge block.

    MuMu's ADB screencap can occasionally return a valid PNG whose framebuffer
    is only partly populated.  Those frames are not decode errors: the missing
    rectangle is filled with exact zeroes and reaches a screen edge.
    """
    if img is None or img.ndim != 3 or img.shape[2] != 3:
        return False
    black = np.all(img == 0, axis=2).astype(np.uint8)
    if not black.any():
        return True
    count, labels, stats, _ = cv2.connectedComponentsWithStats(black, 4)
    height, width = black.shape
    limit = height * width * .02
    for x, y, w, h, area in stats[1:count]:
        if area >= limit and (x == 0 or y == 0 or x + w == width or y + h == height):
            return False
    return True


class ADBError(RuntimeError):
    """Raised when adb or the device does not answer."""


def find_adb() -> str:
    """Return the path of a usable adb executable.

    Order: $ROK_ADB -> $ADB_PATH -> adb on PATH -> MuMu bundled adb ->
    Google platform-tools installed by WinGet on this machine.
    """
    for env_name in ("ROK_ADB", "ADB_PATH"):
        value = os.environ.get(env_name)
        if value and Path(value).exists():
            return value
    exe = shutil.which("adb") or shutil.which("adb.exe")
    if exe:
        return exe
    candidates = [
        r"D:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe",
        r"D:\Program Files\Netease\MuMuPlayer\nx_device\15.0\shell\adb.exe",
        r"C:\Program Files\Netease\MuMuPlayer\shell\adb.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
    ]
    local = os.environ.get("LOCALAPPDATA", "")
    candidates += glob.glob(
        os.path.join(local, "Microsoft", "WinGet", "Packages",
                     "Google.PlatformTools_*", "platform-tools", "adb.exe")
    )
    for cand in candidates:
        if Path(cand).exists():
            return cand
    raise ADBError(
        "Khong tim thay adb.exe. Dat bien moi truong ROK_ADB=<duong dan adb.exe>."
    )


class Device:
    """A thin wrapper around `adb -s <serial>`."""

    def __init__(self, serial: str = "emulator-5554", adb_path: str | None = None,
                 timeout: float = 30.0):
        self.serial = serial
        self.adb = str(adb_path or find_adb())
        self.timeout = timeout

    # ------------------------------------------------------------------ low level
    def _base(self) -> list[str]:
        return [self.adb, "-s", self.serial]

    def run(self, *args: str, timeout: float | None = None) -> bytes:
        """Run an adb command (without the adb -s prefix) and return raw stdout."""
        cmd = self._base() + [str(a) for a in args]
        try:
            cp = subprocess.run(cmd, capture_output=True,
                                timeout=timeout or self.timeout)
        except subprocess.TimeoutExpired as exc:
            raise ADBError(f"adb timeout: {' '.join(args)}") from exc
        except OSError as exc:
            raise ADBError(f"khong chay duoc adb: {exc}") from exc
        if cp.returncode != 0:
            err = (cp.stderr or cp.stdout).decode("utf-8", "replace").strip()
            raise ADBError(f"adb loi ({cp.returncode}): {err[:300]}")
        return cp.stdout

    def shell(self, *args: str, timeout: float = 20.0) -> str:
        out = self.run("shell", *[str(a) for a in args], timeout=timeout)
        return out.decode("utf-8", "replace").strip()

    # ------------------------------------------------------------------ screens
    def screenshot(self, retries: int = 3) -> np.ndarray:
        reader=getattr(self,"sdk_reader",None)
        if reader is not None:
            return reader.read(lambda:self._adb_screenshot(retries))
        return self._adb_screenshot(retries)

    def _adb_screenshot(self,retries=3):
        """Grab one frame as an OpenCV BGR ndarray (1280x720 landscape)."""
        last_error = None
        if getattr(self,"fast_capture",False):
            try:
                raw=self.run("exec-out","screencap",timeout=5)
                if len(raw) in (3686412,3686416) and raw[:12]==bytes.fromhex("00050000d002000001000000"):
                    rgba=np.frombuffer(raw[-3686400:],dtype=np.uint8).reshape(720,1280,4)
                    img=cv2.cvtColor(rgba,cv2.COLOR_RGBA2BGR)
                    if _complete_frame(img):
                        return img
            except ADBError:
                pass
            self.fast_capture=False
        for attempt in range(retries):
            try:
                raw = self.run("exec-out", "screencap", "-p", timeout=25)
                if raw[:8] == PNG_SIG:
                    arr = np.frombuffer(raw, dtype=np.uint8)
                    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if _complete_frame(img):
                        return img
                    last_error = "anh PNG khong day du"
                last_error = f"du lieu khong phai PNG ({len(raw)} bytes)"
            except ADBError as exc:
                last_error = str(exc)
            # Fallback: write PNG on the device and pull it via exec-out cat.
            try:
                self.shell("screencap", "-p", "/sdcard/__rok_shot.png")
                raw = self.run("exec-out", "cat", "/sdcard/__rok_shot.png", timeout=25)
                if raw[:8] == PNG_SIG:
                    img = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8),
                                       cv2.IMREAD_COLOR)
                    if _complete_frame(img):
                        return img
                    last_error = "anh PNG khong day du"
            except ADBError as exc:
                last_error = str(exc)
            time.sleep(0.5)
        raise ADBError(f"khong chup duoc man hinh: {last_error}")

    # ------------------------------------------------------------------ input
    def tap(self, x: int, y: int) -> None:
        self.run("shell", "input", "tap", str(int(x)), str(int(y)), timeout=15)

    def long_press(self, x: int, y: int, ms: int = 800) -> None:
        self.run("shell", "input", "swipe", str(int(x)), str(int(y)),
                 str(int(x)), str(int(y)), str(int(ms)), timeout=15)

    def swipe(self, x1: int, y1: int, x2: int, y2: int,
              duration_ms: int = 300) -> None:
        self.run("shell", "input", "swipe", str(int(x1)), str(int(y1)),
                 str(int(x2)), str(int(y2)), str(int(duration_ms)), timeout=15)

    def keyevent(self, code: int) -> None:
        self.run("shell", "input", "keyevent", str(int(code)), timeout=15)

    def back(self) -> None:
        self.keyevent(4)

    # ------------------------------------------------------------------ info
    def state(self) -> str:
        """Return the adb connection state, e.g. 'device' or 'offline'."""
        out = self.run("get-state", timeout=10)
        return out.decode("utf-8", "replace").strip()

    def foreground(self) -> str:
        out = self.shell("dumpsys", "window", "displays", timeout=20)
        for line in out.splitlines():
            if "mCurrentFocus" in line or "mFocusedApp" in line:
                return line.strip()
        return ""

    def ensure_connected(self, connect_addr: str | None = None) -> None:
        """Check the device; optionally try `adb connect` once."""
        try:
            if self.state() == "device":
                return
        except ADBError:
            pass
        if connect_addr:
            try:
                subprocess.run([self.adb, "connect", connect_addr],
                               capture_output=True, timeout=10)
                time.sleep(1.0)
            except Exception:
                pass
        if self.state() != "device":
            raise ADBError(
                f"Thiet bi '{self.serial}' khong o trang thai 'device'. "
                "Kiem tra MuMu da bat ADB chua (`adb devices`)."
            )
