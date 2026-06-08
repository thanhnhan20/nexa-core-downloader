import yt_dlp
from PySide6.QtCore import QThread, Signal

class PlaylistInfoWorker(QThread):
    """Thread lấy thông tin playlist"""
    finished_signal = Signal(dict)
    log_signal = Signal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            self.log_signal.emit("⏳ Đang lấy thông tin playlist...")

            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,
                'ignoreerrors': True,  # Quan trọng: bỏ qua video lỗi
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)

                result = {
                    'success': True,
                    'title': info.get('title', 'Unknown Playlist'),
                    'video_count': info.get('playlist_count', 0),
                    'videos': [],
                    'error_count': 0  # Thêm biến đếm lỗi
                }

                if 'entries' in info:
                    for idx, entry in enumerate(info['entries'], 1):
                        # Xử lý entry bị lỗi (None)
                        if entry is None:
                            result['error_count'] += 1
                            video_info = {
                                'index': idx,
                                'title': f'⚠️ Video #{idx} (không thể tải thông tin - bị ẩn hoặc riêng tư)',
                                'duration': 0,
                                'video_id': '',
                                'url': '',
                                'is_error': True
                            }
                            result['videos'].append(video_info)
                            continue

                        # Xử lý duration
                        duration = entry.get('duration')
                        if duration is None:
                            duration = 0
                        else:
                            duration = int(duration)

                        # Kiểm tra nếu title bị lỗi
                        title = entry.get('title')
                        if title is None or title == '':
                            title = f'Video #{idx} (không rõ tiêu đề)'

                        video_info = {
                            'index': idx,
                            'title': title,
                            'duration': duration,
                            'video_id': entry.get('id', ''),
                            'url': f"https://youtube.com/watch?v={entry.get('id', '')}" if entry.get('id') else '',
                            'is_error': False
                        }
                        result['videos'].append(video_info)

                # Thông báo chi tiết
                total = result['video_count']
                errors = result['error_count']
                success = total - errors

                self.log_signal.emit(f"✅ Tìm thấy {total} video (thành công: {success}, lỗi: {errors})")
                if errors > 0:
                    self.log_signal.emit(f"⚠️ Có {errors} video bị ẩn/riêng tư/xóa, không thể tải")
                self.finished_signal.emit(result)

        except Exception as e:
            self.log_signal.emit(f"❌ Lỗi: {str(e)}")
            self.finished_signal.emit({'success': False, 'error': str(e)})