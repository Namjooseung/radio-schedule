"""Microsoft Edge 헤드리스 스크린샷. Windows에 기본으로 깔려 있는 Edge만 쓴다."""
from __future__ import annotations

import os
import struct
import subprocess
import tempfile
import time
from pathlib import Path

EDGE_ENV = "SONEFM_EDGE"   # 테스트·특수 PC용: Edge 경로를 직접 지정


class EdgeError(Exception):
    """사용자에게 그대로 보여줄 한국어 메시지를 담는다."""


def find_edge() -> Path:
    cands: list[Path] = []
    if os.environ.get(EDGE_ENV):
        cands.append(Path(os.environ[EDGE_ENV]))
    try:
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe") as k:
                    cands.append(Path(winreg.QueryValue(k, None)))
            except OSError:
                pass
    except ImportError:   # Windows가 아님
        pass
    for var in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        if os.environ.get(var):
            cands.append(Path(os.environ[var]) / "Microsoft" / "Edge" / "Application" / "msedge.exe")
    for c in cands:
        if c.is_file():
            return c
    raise EdgeError("Microsoft Edge를 찾을 수 없습니다. Edge를 설치하거나 업데이트한 뒤 다시 시도해 주세요.")


def png_size(path: Path) -> tuple[int, int]:
    """PNG 머리말(IHDR)에서 가로·세로를 읽는다."""
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise EdgeError("만들어진 이미지가 PNG가 아닙니다.")
    return struct.unpack(">II", head[16:24])


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        proc.kill()


def _complete_png(path: Path) -> bool:
    """파일 끝이 PNG IEND 청크(+CRC)이면 다 쓴 것으로 본다."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            if f.tell() < 20:
                return False
            f.seek(-12, 2)
            tail = f.read(12)
    except OSError:
        return False
    return tail[:4] == b"\x00\x00\x00\x00" and tail[4:8] == b"IEND"


def _shoot(html: Path, out_png: Path, width: int, height: int, timeout: float = 90) -> None:
    """html 파일을 width x height 로 찍어 out_png 에 쓴다. 크기가 다르면 오류."""
    edge = find_edge()
    with tempfile.TemporaryDirectory(prefix="sonefm-edge-", ignore_cleanup_errors=True) as profile:   # 사용자 Edge와 분리된 프로필
        cmd = [str(edge), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--disable-lcd-text", "--no-first-run",
               "--disable-extensions", "--force-device-scale-factor=1", "--allow-file-access-from-files",
               "--default-background-color=FFFFFFFF", f"--user-data-dir={profile}",
               f"--window-size={width},{height}", "--virtual-time-budget=4000",
               f"--screenshot={out_png}", html.resolve().as_uri()]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        try:
            deadline = time.monotonic() + timeout
            exit_seen = None   # 프로세스별 지역 값 (PID는 재사용되므로 전역 기록 금지)
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    exit_seen = exit_seen or time.monotonic()
                if exit_seen is not None and time.monotonic() > exit_seen + 15:
                    break   # Edge가 끝났는데 15초가 지나도 파일이 없으면 포기
                if _complete_png(out_png):   # 완전한 PNG(끝 IEND)이면 Edge가 안 끝나도 끝낸다
                    time.sleep(0.2)
                    if _complete_png(out_png):
                        break
                time.sleep(0.15)
        finally:
            if proc.poll() is None:
                _kill_tree(proc)
    if not out_png.exists() or out_png.stat().st_size == 0:
        raise EdgeError("Edge가 이미지를 만들지 못했습니다. Edge를 모두 닫고 다시 시도해 주세요.")
    if png_size(out_png) != (width, height):
        raise EdgeError(f"이미지 크기가 맞지 않습니다({png_size(out_png)}, 기대 {width}x{height}).")


def screenshot(html: Path, out_png: Path, width: int, height: int, timeout: float = 90,
               log=lambda msg: None) -> None:
    """_shoot 를 부르되, 실패하면 깨진 파일을 지우고 새 프로필로 1회 다시 시도한다."""
    try:
        _shoot(html, out_png, width, height, timeout)
    except EdgeError as first:
        log(f"Edge 이미지 만들기 실패, 다시 시도합니다: {first}")
        try:
            out_png.unlink()
        except OSError:
            pass
        _shoot(html, out_png, width, height, timeout)
