import os
from PySide6.QtCore import QThread, Signal
import yt_dlp


class DownloadWorker(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int)
    finished_signal = Signal(bool, str)

    def __init__(self, url, save_path, format_string, format_type, selected_format,
                 ffmpeg_path: str = "ffmpeg"):
        super().__init__()
        self.url = url
        self.save_path = save_path
        self.format_string = format_string
        self.format_type = format_type
        self.selected_format = selected_format
        self.ffmpeg_path = ffmpeg_path
        # Theo dõi progress riêng cho video và audio
        self._video_bytes = 0
        self._audio_bytes = 0
        self._video_total = 0
        self._audio_total = 0
        self._last_percent = -1
        self._stop_flag = False
        # Kiểm tra FFmpeg có thực sự dùng được không
        self._has_valid_ffmpeg = self._check_ffmpeg()

    def stop(self):
        """Yêu cầu dừng – sẽ raise exception để thoát yt-dlp."""
        self._stop_flag = True

    def _check_ffmpeg(self):
        """Kiểm tra FFmpeg có hoạt động không."""
        import subprocess
        if not self.ffmpeg_path:
            return False
        try:
            result = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False

    def progress_hook(self, d):
        if self._stop_flag:
            raise Exception("⏹️ Người dùng yêu cầu dừng")
        if d['status'] == 'downloading':
            info_dict = d.get('info_dict', {})
            is_audio = info_dict.get('vcodec', 'none') == 'none'
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes', 0)

            if is_audio:
                self._audio_bytes = downloaded
                self._audio_total = max(self._audio_total, total)
            else:
                self._video_bytes = downloaded
                self._video_total = max(self._video_total, total)

            # Tính tổng progress
            grand_total = self._video_total + self._audio_total
            grand_downloaded = self._video_bytes + self._audio_bytes

            if grand_total > 0:
                percent = int((grand_downloaded / grand_total) * 100)
                if percent != self._last_percent:
                    self._last_percent = percent
                    self.progress_signal.emit(percent)

                    # Log chi tiết hơn
                    v_mb = self._video_bytes / (1024 * 1024)
                    a_mb = self._audio_bytes / (1024 * 1024)
                    self.log_signal.emit(
                        f"📥 {percent}%  |  🎬 Video: {v_mb:.1f}MB  🎵 Audio: {a_mb:.1f}MB"
                    )

        elif d['status'] == 'finished':
            info_dict = d.get('info_dict', {})
            is_audio = info_dict.get('vcodec', 'none') == 'none'
            if is_audio:
                self.log_signal.emit("✅ Audio tải xong – đang chờ video...")
            else:
                self.log_signal.emit("✅ Video tải xong – đang chờ audio...")

        elif d['status'] == 'error':
            self.log_signal.emit("❌ Lỗi khi tải một luồng")

    def run(self):
        try:
            os.makedirs(self.save_path, exist_ok=True)
            if self.format_type == 'mp3':
                self._download_mp3()
            else:
                self._download_video()
        except Exception as e:
            if self._stop_flag:
                self.log_signal.emit("⏹️ Đã dừng theo yêu cầu")
                self.finished_signal.emit(False, "cancelled")
            else:
                self._handle_error(str(e))

    # ------------------------------------------------------------------ #
    #  MP3
    # ------------------------------------------------------------------ #
    def _download_mp3(self):
        self.log_signal.emit("🎵 Đang tải audio MP3 chất lượng cao nhất...")
        ydl_opts = {
            'outtmpl': os.path.join(self.save_path, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': True,
            'no_warnings': True,
            'format': 'bestaudio[ext=m4a]/bestaudio/best',
            'concurrent_fragment_downloads': 4,
        }
        # Chỉ dùng FFmpeg nếu có
        if self._has_valid_ffmpeg:
            ydl_opts['ffmpeg_location'] = self.ffmpeg_path
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '320',
            }]
        else:
            self.log_signal.emit("⚠️ Không có FFmpeg, tải file audio gốc (có thể không phải MP3)")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(self.url, download=True)
            title = info.get('title', 'audio')
        self.log_signal.emit(f"✅ Tải xong: {title}")
        self.finished_signal.emit(True, title)

    # ------------------------------------------------------------------ #
    #  Video
    # ------------------------------------------------------------------ #
    def _download_video(self):
        display = self.selected_format.get('display_name', '')
        height = self.selected_format.get('height', 0)
        needs_merge = self.selected_format.get('needs_merge', False)

        self.log_signal.emit(f"🎬 Chất lượng: {display}")

        # Nếu format cần merge nhưng không có FFmpeg → fallback ngay
        if needs_merge and not self._has_valid_ffmpeg:
            self.log_signal.emit("⚠️ Format này cần FFmpeg để ghép video+audio, nhưng FFmpeg không khả dụng")
            self.log_signal.emit("🔄 Chuyển sang tải format có sẵn video+audio...")
            self._download_no_ffmpeg(height)
            return

        # Không có FFmpeg thì chỉ tải 1 luồng
        if not self._has_valid_ffmpeg:
            self.log_signal.emit("⚠️ FFmpeg không khả dụng, tải format có sẵn video+audio...")
            self._download_no_ffmpeg(height)
            return

        fmt = self._build_format_selector(height)

        ydl_opts = {
            'outtmpl': os.path.join(self.save_path, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': True,
            'no_warnings': True,
            'format': fmt,
            'merge_output_format': 'mp4',
            'ffmpeg_location': self.ffmpeg_path,
            'concurrent_fragment_downloads': 4,
            'retries': 5,
            'fragment_retries': 5,
            'buffersize': 1024 * 16,
            'http_chunk_size': 10 * 1024 * 1024,
            'socket_timeout': 30,
            'postprocessor_args': ['-c:v', 'copy', '-c:a', 'copy', '-movflags', '+faststart'],
        }

        try:
            self.log_signal.emit("⚙️ FFmpeg đang ghép video + audio → AAC (tương thích mọi trình phát)...")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                title = info.get('title', 'video')
                actual_height = self._get_actual_height(info)

            note = f" ({actual_height}p)" if actual_height else ""
            self.log_signal.emit(f"✅ Tải xong{note}: {title}")
            self.finished_signal.emit(True, title)

        except Exception as e:
            err = str(e).lower()
            self.log_signal.emit(f"⚠️ Lỗi: {str(e)[:100]} – thử fallback...")
            self._download_fallback()

    def _build_format_selector(self, height):
        """
        Ưu tiên m4a (AAC có sẵn) để tránh phải convert audio.
        Nếu không có m4a thì lấy bestaudio (Opus) và FFmpeg sẽ convert sang AAC.
        """
        if height and height > 0:
            return (
                f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
                f"bestvideo[height<={height}][ext=mp4]+bestaudio/"
                f"bestvideo[height<={height}]+bestaudio[ext=m4a]/"
                f"bestvideo[height<={height}]+bestaudio/"
                f"bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                f"bestvideo+bestaudio/"
                f"best"
            )
        return (
            "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
            "bestvideo+bestaudio/"
            "best"
        )

    def _download_no_ffmpeg(self, height):
        """Không có FFmpeg: tải 1 luồng có sẵn cả video+audio"""
        if height and height > 0:
            fmt = (
                f"best[height<={height}][vcodec!=none][acodec!=none]/"
                f"best[vcodec!=none][acodec!=none]/best"
            )
        else:
            fmt = "best[vcodec!=none][acodec!=none]/best"

        self.log_signal.emit("🔄 Tải format 1 luồng (không cần FFmpeg)...")
        ydl_opts = {
            'outtmpl': os.path.join(self.save_path, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': True,
            'no_warnings': True,
            'format': fmt,
            'concurrent_fragment_downloads': 4,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(self.url, download=True)
            title = info.get('title', 'video')
            actual_height = self._get_actual_height(info)
        note = f" ({actual_height}p)" if actual_height else ""
        self.log_signal.emit(f"✅ Tải xong{note}: {title}")
        self.finished_signal.emit(True, title)

    def _download_fallback(self):
        """Fallback cuối cùng - ưu tiên format không cần merge nếu không có FFmpeg"""
        if not self._has_valid_ffmpeg:
            self.log_signal.emit("Fallback: tải format có sẵn video+audio...")
            ydl_opts = {
                'outtmpl': os.path.join(self.save_path, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
                'format': 'best[ext=mp4][vcodec!=none][acodec!=none]/best[vcodec!=none][acodec!=none]/best',
                'concurrent_fragment_downloads': 4,
            }
        else:
            self.log_signal.emit("Fallback: tải chất lượng tốt nhất có thể...")
            ydl_opts = {
                'outtmpl': os.path.join(self.save_path, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best',
                'merge_output_format': 'mp4',
                'ffmpeg_location': self.ffmpeg_path,
                'concurrent_fragment_downloads': 4,
                'postprocessor_args': ['-c:v', 'copy', '-c:a', 'copy', '-movflags', '+faststart'],
            }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                title = info.get('title', 'video')
                actual_height = self._get_actual_height(info)
            note = f" ({actual_height}p)" if actual_height else ""
            self.log_signal.emit(f"Tải xong{note}: {title}")
            self.finished_signal.emit(True, title)
        except Exception as e:
            self._handle_error(str(e))

    # ------------------------------------------------------------------ #
    #  Helpers
    # ------------------------------------------------------------------ #
    def _get_actual_height(self, info):
        if info.get('requested_formats'):
            for rf in info['requested_formats']:
                if rf.get('height'):
                    return rf['height']
        return info.get('height')

    def _handle_error(self, error_msg):
        self.log_signal.emit(f"❌ Lỗi: {error_msg}")
        err_lower = error_msg.lower()
        if 'ffmpeg' in err_lower:
            self.log_signal.emit("💡 FFmpeg không khả dụng. Vui lòng cài đặt FFmpeg hoặc chọn format có sẵn video+audio.")
        elif 'requested format not available' in err_lower:
            self.log_signal.emit("💡 Format không khả dụng, thử lấy thông tin lại")
        elif 'private' in err_lower or 'login' in err_lower:
            self.log_signal.emit("💡 Video bị riêng tư hoặc yêu cầu đăng nhập")
        elif 'geo' in err_lower or 'not available in your country' in err_lower:
            self.log_signal.emit("💡 Video bị giới hạn theo khu vực")
        self.finished_signal.emit(False, error_msg)