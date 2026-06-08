from PySide6.QtCore import QThread, Signal
import yt_dlp


class PlaylistFetchWorker(QThread):
    """Worker lấy danh sách video từ playlist (không tải)"""
    video_found_signal = Signal(dict)   # Mỗi video tìm thấy emit 1 lần
    finished_signal = Signal(int)       # Tổng số video
    error_signal = Signal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,   # Chỉ lấy metadata, không tải
                'ignoreerrors': True,   # Bỏ qua video lỗi/riêng tư
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)

                entries = info.get('entries', [])
                count = 0
                for entry in entries:
                    if entry is None:
                        continue
                    video = {
                        'title': entry.get('title', 'N/A'),
                        'url': entry.get('url') or entry.get('webpage_url') or f"https://www.youtube.com/watch?v={entry.get('id')}",
                        'id': entry.get('id', ''),
                        'duration': self._format_duration(entry.get('duration')),
                        'uploader': entry.get('uploader') or entry.get('channel', 'N/A'),
                    }
                    self.video_found_signal.emit(video)
                    count += 1

                self.finished_signal.emit(count)

        except Exception as e:
            self.error_signal.emit(str(e))

    def _format_duration(self, seconds):
        if not seconds:
            return '--:--'
        seconds = int(seconds)
        m, s = divmod(seconds, 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"


class PlaylistDownloadWorker(QThread):
    """Worker tải từng video trong danh sách đã chọn"""
    log_signal = Signal(str)
    progress_signal = Signal(int)           # Progress từng video (0-100)
    overall_signal = Signal(int, int)       # (video hiện tại, tổng số)
    video_done_signal = Signal(int, bool)   # (index, success)
    finished_signal = Signal(int, int)      # (thành công, thất bại)
    video_quality_signal = Signal(str)      # Chất lượng thực tế của video vừa tải

    def __init__(self, videos, save_path, format_type, quality_height):
        super().__init__()
        self.videos = videos          # List dict {title, url, ...}
        self.save_path = save_path
        self.format_type = format_type
        self.quality_height = quality_height  # int, ví dụ 720
        self._last_percent = -1
        self._current_index = 0
        self._stop_flag = False       # Cờ dừng

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes', 0)
            if total > 0:
                percent = int((downloaded / total) * 100)
                if percent != self._last_percent:
                    self._last_percent = percent
                    self.progress_signal.emit(percent)
        elif d['status'] == 'finished':
            print("[PL] Stream finished, processing...")

    def stop(self):
        """Yêu cầu dừng sau video hiện tại xong"""
        self._stop_flag = True

    def run(self):
        import os
        from setup_checker import ffmpeg_available
        os.makedirs(self.save_path, exist_ok=True)
        has_ffmpeg, ffmpeg_path = ffmpeg_available()

        success_count = 0
        fail_count = 0
        total = len(self.videos)

        for i, video in enumerate(self.videos):
            # Kiểm tra cờ dừng trước mỗi video
            if self._stop_flag:
                print("[PL] Stop flag set, breaking loop")
                break

            self._current_index = i
            self._last_percent = -1
            self.overall_signal.emit(i + 1, total)
            title = video['title']
            print(f"[PL] [{i+1}/{total}] Downloading: {title}")
            self.log_signal.emit(f"[{i+1}/{total}] {title}")

            try:
                actual_quality = self._download_one(video['url'], has_ffmpeg, ffmpeg_path)
                success_count += 1
                self.video_done_signal.emit(i, True)
                quality_str = f" · {actual_quality}" if actual_quality else ""
                print(f"[PL] Done{quality_str}: {title}")
                self.log_signal.emit(f"✓ {title}{quality_str}")
            except Exception as e:
                fail_count += 1
                self.video_done_signal.emit(i, False)
                print(f"[PL] Error [{i+1}]: {str(e)}")
                self.log_signal.emit(f"✗ {title}")

        if self._stop_flag:
            skipped = total - success_count - fail_count
            msg = f"Đã dừng  ·  {success_count} xong  ·  {fail_count} lỗi  ·  {skipped} bỏ qua"
            print(f"[PL] Stopped. {msg}")
        else:
            msg = f"Hoàn thành  ·  {success_count} thành công  ·  {fail_count} thất bại"
            print(f"[PL] Finished. {msg}")

        self.log_signal.emit(msg)
        self.finished_signal.emit(success_count, fail_count)

    def _download_one(self, url, has_ffmpeg, ffmpeg_path='ffmpeg'):
        import os

        h = self.quality_height  # 0 = tự động (cao nhất)

        if self.format_type == 'mp3':
            fmt = 'bestaudio[ext=m4a]/bestaudio/best'
        elif has_ffmpeg:
            if h > 0:
                fmt = (
                    f'bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/'
                    f'bestvideo[height<={h}][ext=mp4]+bestaudio/'
                    f'bestvideo[height<={h}]+bestaudio[ext=m4a]/'
                    f'bestvideo[height<={h}]+bestaudio/'
                    f'bestvideo[ext=mp4]+bestaudio[ext=m4a]/'
                    f'bestvideo+bestaudio/best'
                )
            else:
                fmt = (
                    'bestvideo[ext=mp4]+bestaudio[ext=m4a]/'
                    'bestvideo+bestaudio/best'
                )
        else:
            # Không có FFmpeg: tải 1 luồng có sẵn video+audio
            if h > 0:
                fmt = (
                    f'best[height<={h}][vcodec!=none][acodec!=none]/'
                    f'best[vcodec!=none][acodec!=none]/best'
                )
            else:
                fmt = 'best[vcodec!=none][acodec!=none]/best'

        ydl_opts = {
            'outtmpl': os.path.join(self.save_path, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': True,
            'no_warnings': True,
            'format': fmt,
            'concurrent_fragment_downloads': 4,
            'http_chunk_size': 10 * 1024 * 1024,
            'ignoreerrors': False,
        }

        if self.format_type == 'mp3' and has_ffmpeg:
            ydl_opts['ffmpeg_location'] = ffmpeg_path
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '320',
            }]
        elif has_ffmpeg:
            ydl_opts['ffmpeg_location'] = ffmpeg_path
            ydl_opts['merge_output_format'] = 'mp4'
            ydl_opts['postprocessor_args'] = [
                '-c:v', 'copy', '-c:a', 'copy', '-movflags', '+faststart'
            ]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        # Lấy chất lượng thực tế
        if self.format_type == 'mp3':
            abr = info.get('abr') or 0
            return f"MP3 {int(abr)}kbps" if abr else "MP3"
        else:
            height = None
            fps = info.get('fps')
            if info.get('requested_formats'):
                for rf in info['requested_formats']:
                    if rf.get('height'):
                        height = rf['height']
                        break
            height = height or info.get('height')
            if height:
                fps_str = f" {int(fps)}fps" if fps and fps > 30 else ""
                return f"{height}p{fps_str}"
            return None