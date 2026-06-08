"""
setup_checker.py
Chạy khi khởi động app — tự kiểm tra và cài yt-dlp + FFmpeg nếu thiếu.
Hỗ trợ: Windows, macOS
"""

import os
import sys
import shutil
import platform
import subprocess
import urllib.request
import zipfile
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QProgressBar, QPushButton, QApplication
)
from PySide6.QtCore import QThread, Signal, Qt


# ── Thư mục đặt FFmpeg (cạnh file exe / script) ──────────────────────────── #
def _app_dir() -> Path:
    """Thư mục chứa app (hoặc thư mục script khi dev)."""
    if getattr(sys, 'frozen', False):          # PyInstaller
        return Path(sys.executable).parent
    return Path(__file__).parent


def _ffmpeg_local_path() -> Path:
    """Đường dẫn ffmpeg trong thư mục app (Windows: ffmpeg.exe, macOS: ffmpeg)."""
    name = "ffmpeg.exe" if platform.system() == "Windows" else "ffmpeg"
    return _app_dir() / "bin" / name


def _test_ffmpeg_executable(ffmpeg_path: str) -> bool:
    """Kiểm tra xem ffmpeg có thực sự chạy được không."""
    try:
        result = subprocess.run(
            [ffmpeg_path, "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0 and "ffmpeg" in result.stdout.lower()
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return False


def ffmpeg_available() -> tuple:
    """
    Kiểm tra FFmpeg — ưu tiên bản local trong app/bin/, sau đó PATH hệ thống.
    Trả về (available: bool, path: str)
    """
    # Kiểm tra local trước
    local = _ffmpeg_local_path()
    if local.exists():
        if _test_ffmpeg_executable(str(local)):
            return True, str(local)
        else:
            print(f"[WARN] FFmpeg local found but not working: {local}")

    # Kiểm tra trong PATH
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        if _test_ffmpeg_executable(system_ffmpeg):
            return True, system_ffmpeg
        else:
            print(f"[WARN] FFmpeg in PATH found but not working: {system_ffmpeg}")

    return False, "ffmpeg"


def ffmpeg_exe() -> str:
    """Trả về đường dẫn ffmpeg để truyền cho yt-dlp."""
    available, path = ffmpeg_available()
    return path if available else "ffmpeg"


def ytdlp_available() -> bool:
    try:
        import yt_dlp  # noqa
        return True
    except ImportError:
        return False


# ── Worker cài đặt chạy trên thread riêng ────────────────────────────────── #
class SetupWorker(QThread):
    progress_signal = Signal(int)          # 0-100
    status_signal   = Signal(str)          # dòng trạng thái
    finished_signal = Signal(bool, str)    # (success, error_msg)

    def run(self):
        try:
            total_steps = 0
            steps_done  = 0

            need_ytdlp = not ytdlp_available()
            ffmpeg_avail, _ = ffmpeg_available()
            need_ffmpeg = not ffmpeg_avail

            if not need_ytdlp and not need_ffmpeg:
                self.progress_signal.emit(100)
                self.finished_signal.emit(True, "")
                return

            total_steps = (1 if need_ytdlp else 0) + (1 if need_ffmpeg else 0)

            # ── Cài yt-dlp ── #
            if need_ytdlp:
                self.status_signal.emit("Installing yt-dlp...")
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", "yt-dlp", "--quiet"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                steps_done += 1
                self.progress_signal.emit(int(steps_done / total_steps * 100))
                self.status_signal.emit("yt-dlp installed.")

            # ── Cài FFmpeg ── #
            if need_ffmpeg:
                self.status_signal.emit("Downloading FFmpeg...")
                self._install_ffmpeg()
                steps_done += 1
                self.progress_signal.emit(int(steps_done / total_steps * 100))
                self.status_signal.emit("FFmpeg installed.")

            self.finished_signal.emit(True, "")

        except Exception as e:
            self.finished_signal.emit(False, str(e))

    # ── FFmpeg installer ──────────────────────────────────────────────────── #
    def _install_ffmpeg(self):
        system = platform.system()
        bin_dir = _app_dir() / "bin"
        bin_dir.mkdir(exist_ok=True)

        if system == "Windows":
            self._install_ffmpeg_windows(bin_dir)
        elif system == "Darwin":
            self._install_ffmpeg_macos(bin_dir)
        else:
            raise Exception(f"Unsupported OS for automatic FFmpeg installation: {system}")

    def _install_ffmpeg_windows(self, bin_dir: Path):
        """Tải ffmpeg-release-essentials.zip từ GitHub và giải nén ffmpeg.exe."""
        url = (
            "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
            "ffmpeg-master-latest-win64-gpl.zip"
        )
        zip_path = bin_dir / "ffmpeg_tmp.zip"

        self.status_signal.emit("Downloading FFmpeg for Windows...")
        self._download_with_progress(url, zip_path)

        self.status_signal.emit("Extracting FFmpeg...")
        with zipfile.ZipFile(zip_path, 'r') as z:
            for member in z.namelist():
                if member.endswith("ffmpeg.exe"):
                    # Giải nén thẳng vào bin/ với tên ffmpeg.exe
                    data = z.read(member)
                    target = bin_dir / "ffmpeg.exe"
                    target.write_bytes(data)
                    break

        zip_path.unlink(missing_ok=True)

    def _install_ffmpeg_macos(self, bin_dir: Path):
        """Tải ffmpeg static binary cho macOS (universal)."""
        machine = platform.machine().lower()
        if "arm" in machine or "aarch64" in machine:
            # Apple Silicon
            url = (
                "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
                "ffmpeg-master-latest-macos-arm64-gpl.zip"
            )
        else:
            # Intel
            url = (
                "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
                "ffmpeg-master-latest-macos-amd64-gpl.zip"
            )

        zip_path = bin_dir / "ffmpeg_tmp.zip"
        self.status_signal.emit("Downloading FFmpeg for macOS...")
        self._download_with_progress(url, zip_path)

        self.status_signal.emit("Extracting FFmpeg...")
        with zipfile.ZipFile(zip_path, 'r') as z:
            for member in z.namelist():
                if member.endswith("/ffmpeg") and not member.endswith("ffprobe"):
                    data = z.read(member)
                    target = bin_dir / "ffmpeg"
                    target.write_bytes(data)
                    target.chmod(0o755)
                    break

        zip_path.unlink(missing_ok=True)

    def _download_with_progress(self, url: str, dest: Path):
        """Download file với progress emit (dựa trên Content-Length)."""
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as response:
            total = int(response.headers.get("Content-Length", 0))
            downloaded = 0
            chunk_size = 64 * 1024  # 64 KB
            with open(dest, "wb") as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = int(downloaded / total * 80)   # max 80% (20% cho giải nén)
                        self.progress_signal.emit(pct)


# ── Dialog hiển thị tiến trình cài đặt ───────────────────────────────────── #
class SetupDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Starting...")
        self.setFixedSize(420, 160)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        self.label_status = QLabel("Checking dependencies...")
        self.label_status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)

        self.btn_close = QPushButton("Close")
        self.btn_close.setVisible(False)
        self.btn_close.clicked.connect(self.reject)

        layout.addWidget(self.label_status)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.btn_close)

        self._success = False
        self._start_worker()

    def _start_worker(self):
        self.worker = SetupWorker()
        self.worker.progress_signal.connect(self.progress_bar.setValue)
        self.worker.status_signal.connect(self.label_status.setText)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.start()

    def _on_finished(self, success, error_msg):
        self._success = success
        if success:
            self.progress_bar.setValue(100)
            self.accept()   # Đóng dialog, tiếp tục mở app
        else:
            self.label_status.setText(f"Installation error:\n{error_msg}")
            self.btn_close.setVisible(True)
            print(f"[SETUP ERROR] {error_msg}")

    def was_successful(self) -> bool:
        return self._success


# ── Hàm gọi từ main ──────────────────────────────────────────────────────── #
def run_setup_if_needed(app: QApplication) -> bool:
    """
    Gọi trước khi hiện cửa sổ chính.
    Trả về True nếu đủ điều kiện chạy, False nếu user đóng do lỗi.
    """
    ytdlp_ok = ytdlp_available()
    ffmpeg_ok, ffmpeg_path = ffmpeg_available()

    print(f"[SETUP] yt-dlp: {'OK' if ytdlp_ok else 'MISSING'}")
    print(f"[SETUP] FFmpeg: {'OK' if ffmpeg_ok else 'MISSING'} (path: {ffmpeg_path})")

    if ytdlp_ok and ffmpeg_ok:
        print("[SETUP] All dependencies OK")
        return True

    dialog = SetupDialog()
    dialog.exec()
    return dialog.was_successful()