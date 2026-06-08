from PySide6.QtCore import QThread, Signal
from youtube_api import YouTubeAPI


class VideoInfoWorker(QThread):
    """Fetch thông tin video trên thread riêng để không block UI."""
    finished_signal = Signal(dict)   # info dict khi thành công
    error_signal = Signal(str)       # message lỗi

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            info = YouTubeAPI.get_video_info(self.url)
            self.finished_signal.emit(info)
        except Exception as e:
            self.error_signal.emit(str(e))