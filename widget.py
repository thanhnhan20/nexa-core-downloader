import sys
import os
from pathlib import Path

from PySide6.QtWidgets import QApplication, QWidget, QFileDialog, QMessageBox
from PySide6.QtCore import Qt

from ui_form import Ui_Widget
from download_worker import DownloadWorker
from video_info_worker import VideoInfoWorker
from playlist_worker import PlaylistFetchWorker, PlaylistDownloadWorker
from setup_checker import run_setup_if_needed, ffmpeg_available


class Widget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Widget()
        self.ui.setupUi(self)

        self.download_path = str(Path.home() / "Downloads" / "YouTube")
        os.makedirs(self.download_path, exist_ok=True)

        self.worker = None              # DownloadWorker
        self.info_worker = None         # VideoInfoWorker
        self.current_formats = []

        # Playlist state
        self.playlist_path = str(Path.home() / "Downloads" / "YouTube")
        self.playlist_videos = []
        self.playlist_fetch_worker = None
        self.playlist_download_worker = None

        self.setup_connections()
        self.setup_defaults()

        # Lưu tên gốc của các button (lấy từ .ui, không hardcode)
        self._btn_download_text     = self.ui.btn_download.text()
        self._btn_stopdownload_text = self.ui.btn_stopdownload.text()
        self._btn_pl_fetch_text     = self.ui.btn_playlist_fetch.text()
        self._btn_pl_download_text  = self.ui.btn_playlist_download.text()
        self._btn_pl_stop_text      = self.ui.btn_playlist_stopdownload.text()

    # ------------------------------------------------------------------ #
    #  Setup
    # ------------------------------------------------------------------ #
    def setup_connections(self):
        # Tab đơn
        self.ui.btn_paste.clicked.connect(self.paste_url)
        self.ui.btn_browse.clicked.connect(self.browse_folder)
        self.ui.btn_download.clicked.connect(self.start_download)
        self.ui.btn_clear.clicked.connect(self.clear_all)
        self.ui.btn_stopdownload.clicked.connect(self.stop_download)
        self.ui.lineEdit_url.textChanged.connect(self.on_url_changed)
        self.ui.comboBox_format.currentTextChanged.connect(self.on_format_changed)

        # Tab playlist
        self.ui.btn_playlist_paste.clicked.connect(self.playlist_paste_url)
        self.ui.btn_playlist_fetch.clicked.connect(self.playlist_fetch)
        self.ui.btn_playlist_browse.clicked.connect(self.playlist_browse_folder)
        self.ui.btn_playlist_download.clicked.connect(self.playlist_start_download)
        self.ui.btn_playlist_stopdownload.clicked.connect(self.playlist_stop_download)
        self.ui.btn_playlist_clear.clicked.connect(self.playlist_clear)

    def setup_defaults(self):
        # Tab labels

        # --- Tab đơn ---
        self.ui.lineEdit_url.setPlaceholderText("Paste YouTube URL here...")
        self.ui.lineEdit_path.setPlaceholderText("Select download folder...")
        self.ui.lineEdit_path.setReadOnly(True)

        self.ui.comboBox_format.clear()
        self.ui.comboBox_format.addItems(['mp4', 'mp3'])

        self.ui.textEdit_display.setReadOnly(True)
        self.ui.progressBar.setValue(0)
        self.ui.btn_download.setEnabled(False)
        self.ui.btn_stopdownload.setEnabled(False)

        self._reset_quality_combo()

        # Thông báo khởi động ra terminal
        print("[INFO] YouTube Downloader started")
        _ffmpeg_ok, _ = ffmpeg_available()
        if _ffmpeg_ok:
            print("[INFO] FFmpeg found – all qualities available")
        else:
            print("[WARN] FFmpeg not found")

        # --- Tab playlist defaults ---
        self.ui.comboBox_playlist_quality.clear()
        self.ui.comboBox_playlist_quality.addItems([
            'Tự động (cao nhất)', '1080p', '720p', '480p', '360p'
        ])
        self.ui.comboBox_playlist_quality.setEnabled(True)
        self.ui.comboBox_playlist_format.clear()
        self.ui.comboBox_playlist_format.addItems(['mp4', 'mp3'])
        self.ui.comboBox_playlist_format.currentTextChanged.connect(self._on_playlist_format_changed)
        self.ui.lineEdit_playlist_url.setPlaceholderText("Paste YouTube playlist URL here...")

        self.ui.lineEdit_playlist_path.setPlaceholderText("Select download folder...")
        self.ui.textEdit_playlist_log.setReadOnly(True)
        self.ui.progressBar_playlist.setValue(0)
        self.ui.btn_playlist_download.setEnabled(False)
        self.ui.btn_playlist_stopdownload.setEnabled(False)

    # ------------------------------------------------------------------ #
    #  Tab đơn – helpers UI
    # ------------------------------------------------------------------ #
    def _show_status(self, message):
        """Hiện 1 dòng trạng thái trên display area."""
        self.ui.textEdit_display.setText(message)

    def _show_video_info(self, info):
        """Hiện thông tin video gọn gàng trên display area."""
        views = f"{info['views']:,}" if info.get('views') else "N/A"
        likes = f"{info['likes']:,}" if info.get('likes') else "N/A"
        lines = [
            info['title'],
            f"{info.get('uploader', 'N/A')}  ·  {info.get('duration', '--')}  ·  {views} lượt xem  ·  {likes} likes",
        ]
        self.ui.textEdit_display.setText("\n".join(lines))

    def _reset_quality_combo(self):
        self.ui.comboBox_quality.clear()
        self.ui.comboBox_quality.addItem("Paste URL to load quality")
        self.ui.comboBox_quality.setEnabled(False)

    def _set_downloading_state(self, downloading: bool):
        """Bật/tắt UI khi đang tải."""
        self.ui.btn_download.setEnabled(not downloading)
        self.ui.btn_download.setText("Đang tải..." if downloading else self._btn_download_text)
        self.ui.btn_stopdownload.setEnabled(downloading)
        self.ui.btn_stopdownload.setText(self._btn_stopdownload_text)
        self.ui.btn_paste.setEnabled(not downloading)
        self.ui.btn_clear.setEnabled(not downloading)
        self.ui.comboBox_format.setEnabled(not downloading)
        self.ui.comboBox_quality.setEnabled(not downloading and bool(self.current_formats))

    # ------------------------------------------------------------------ #
    #  Tab đơn – URL & fetch info
    # ------------------------------------------------------------------ #
    def on_url_changed(self):
        self.ui.textEdit_display.clear()
        self.ui.progressBar.setValue(0)
        self._reset_quality_combo()
        self.current_formats = []
        self.ui.btn_download.setEnabled(False)

    def on_format_changed(self, fmt_text):
        """Khi đổi sang mp3 thì ẩn quality combo (không cần chọn)."""
        is_mp3 = fmt_text == 'mp3'
        self.ui.comboBox_quality.setEnabled(not is_mp3 and bool(self.current_formats))
        if is_mp3:
            self.ui.btn_download.setEnabled(True)
        else:
            self.ui.btn_download.setEnabled(bool(self.current_formats))

    def paste_url(self):
        clipboard = QApplication.clipboard()
        url = clipboard.text().strip()
        if not url:
            self._show_status("Clipboard trống.")
            return
        self.ui.lineEdit_url.blockSignals(True)
        self.ui.lineEdit_url.setText(url)
        self.ui.lineEdit_url.blockSignals(False)
        self.ui.textEdit_display.clear()
        self.ui.progressBar.setValue(0)
        self._reset_quality_combo()
        self.current_formats = []
        self.ui.btn_download.setEnabled(False)
        self.fetch_video_info(url)

    def fetch_video_info(self, url):
        """Chạy VideoInfoWorker – không block UI."""
        # Cleanup worker cũ nếu còn chạy
        if self.info_worker and self.info_worker.isRunning():
            self.info_worker.quit()
            self.info_worker.wait(2000)

        self._show_status("Đang lấy thông tin video...")
        self.ui.btn_paste.setEnabled(False)
        self.ui.btn_download.setEnabled(False)
        self._reset_quality_combo()
        self.current_formats = []

        print(f"[INFO] Fetching info: {url}")

        self.info_worker = VideoInfoWorker(url)
        self.info_worker.finished_signal.connect(self._on_info_fetched)
        self.info_worker.error_signal.connect(self._on_info_error)
        self.info_worker.start()

    def _on_info_fetched(self, info):
        self.ui.btn_paste.setEnabled(True)
        self._show_video_info(info)

        self.current_formats = info.get('formats', [])
        self.ui.comboBox_quality.clear()

        fmt_text = self.ui.comboBox_format.currentText()
        is_mp3 = fmt_text == 'mp3'

        if self.current_formats and not is_mp3:
            for fmt in self.current_formats:
                self.ui.comboBox_quality.addItem(fmt['display_name'])
            self.ui.comboBox_quality.setEnabled(True)

            # Chọn mặc định: format tốt nhất không cần FFmpeg
            best_idx = 0
            for i, fmt in enumerate(self.current_formats):
                if not fmt.get('needs_merge'):
                    best_idx = i
                    break
            self.ui.comboBox_quality.setCurrentIndex(best_idx)

            print(f"[INFO] {len(self.current_formats)} formats found, "
                  f"suggested: {self.current_formats[best_idx]['display_name']}")
        else:
            self.ui.comboBox_quality.addItem("Không tìm thấy format")

        self.ui.btn_download.setEnabled(True)

    def _on_info_error(self, error_msg):
        self.ui.btn_paste.setEnabled(True)
        self._show_status(f"Không lấy được thông tin video.\n{error_msg}")
        print(f"[ERROR] fetch info: {error_msg}")

    # ------------------------------------------------------------------ #
    #  Tab đơn – Browse & Download
    # ------------------------------------------------------------------ #
    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu", self.download_path)
        if folder:
            self.download_path = folder
            self.ui.lineEdit_path.setText(folder)
            print(f"[INFO] Save path changed: {folder}")

    def start_download(self):
        url = self.ui.lineEdit_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng nhập URL YouTube!")
            return

        save_path = self.ui.lineEdit_path.text().strip()
        if not save_path:
            save_path = self.download_path

        fmt_text = self.ui.comboBox_format.currentText()

        if fmt_text == 'mp3':
            selected_format = {'display_name': 'MP3', 'needs_merge': False, 'has_audio': True}
            format_string = 'bestaudio/best'
        else:
            if not self.current_formats:
                QMessageBox.warning(self, "Cảnh báo", "Vui lòng lấy thông tin video trước!")
                return
            idx = self.ui.comboBox_quality.currentIndex()
            if idx < 0 or idx >= len(self.current_formats):
                QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn chất lượng!")
                return
            selected_format = self.current_formats[idx]
            format_string = selected_format.get('format_string', selected_format['format_id'])

        # Cleanup download worker cũ
        if self.worker and self.worker.isRunning():
            self.worker.quit()
            self.worker.wait(2000)

        self._set_downloading_state(True)
        self.ui.progressBar.setValue(0)
        self.ui.textEdit_display.clear()
        self.ui.textEdit_display.append(f"⏳ Đang tải: {selected_format['display_name']}...")
        self._current_save_path = save_path  # lưu để dùng khi finished

        print(f"[INFO] Download start | format={selected_format['display_name']} | path={save_path}")

        ffmpeg_available_flag, ffmpeg_path = ffmpeg_available()
        if not ffmpeg_available_flag:
            self.ui.textEdit_display.append("⚠️ FFmpeg không khả dụng, chỉ tải được định dạng có sẵn video+audio")
            print("[WARN] FFmpeg not available, will use single-format downloads")
        self.worker = DownloadWorker(url, save_path, format_string, fmt_text, selected_format,
                                     ffmpeg_path=ffmpeg_path)
        self.worker.log_signal.connect(self._on_download_log)
        self.worker.progress_signal.connect(self.ui.progressBar.setValue)
        self.worker.finished_signal.connect(self._on_download_finished)
        self.worker.start()

    def _on_download_log(self, message):
        """Hiện log lên display area và terminal."""
        self.ui.textEdit_display.append(message)
        cursor = self.ui.textEdit_display.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.ui.textEdit_display.setTextCursor(cursor)
        print(f"[DL] {message}")

    def _on_download_finished(self, success, message):
        self._set_downloading_state(False)

        if message == "cancelled":
            self.ui.textEdit_display.append("\n⏹️ Đã dừng tải.")
            self.ui.progressBar.setValue(0)
            print("[INFO] Download cancelled by user")
        elif success:
            self.ui.progressBar.setValue(100)
            save_path = getattr(self, '_current_save_path', self.download_path)
            self.ui.textEdit_display.append(f"\n✅ Đã tải xong  ·  Lưu tại: {save_path}")
            print(f"[INFO] Download success: {message}")
        else:
            self._show_status(f"Tải thất bại.\n{message}")
            self.ui.progressBar.setValue(0)
            print(f"[ERROR] Download failed: {message}")

    # ------------------------------------------------------------------ #
    #  Tab đơn – Clear
    # ------------------------------------------------------------------ #
    def clear_all(self):
        # Không cho clear khi đang tải
        if self.worker and self.worker.isRunning():
            return
        self.ui.lineEdit_url.clear()
        self.ui.textEdit_display.clear()
        self.ui.progressBar.setValue(0)
        self._reset_quality_combo()
        self.ui.comboBox_format.setCurrentIndex(0)
        self.current_formats = []
        self.ui.btn_download.setEnabled(False)
        print("[INFO] Cleared")

    def stop_download(self):
        """Yêu cầu dừng DownloadWorker đang chạy."""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.ui.btn_stopdownload.setEnabled(False)
            self.ui.btn_stopdownload.setText("Đang dừng...")
            self.ui.textEdit_display.append("⏳ Yêu cầu dừng – đợi hoàn tất chunk hiện tại...")
            print("[INFO] Stop requested")

    # ================================================================== #
    #  Tab Playlist
    # ================================================================== #

    def _on_playlist_format_changed(self, fmt_text):
        """Ẩn quality combo khi chọn mp3."""
        self.ui.comboBox_playlist_quality.setEnabled(fmt_text.lower() != 'mp3')

    def _playlist_add_log(self, message):
        self.ui.textEdit_playlist_log.append(message)
        cursor = self.ui.textEdit_playlist_log.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.ui.textEdit_playlist_log.setTextCursor(cursor)
        print(f"[PL] {message}")

    # ------------------------------------------------------------------ #
    #  Paste & Fetch
    # ------------------------------------------------------------------ #
    def playlist_paste_url(self):
        clipboard = QApplication.clipboard()
        url = clipboard.text().strip()
        if url:
            self.ui.lineEdit_playlist_url.setText(url)
            print(f"[PL] URL pasted: {url[:80]}")
        else:
            self._playlist_add_log("Clipboard trống.")

    def playlist_fetch(self):
        url = self.ui.lineEdit_playlist_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng nhập URL playlist!")
            return

        self.ui.listWidget_videos.clear()
        self.playlist_videos = []
        self.ui.progressBar_playlist.setValue(0)
        self._playlist_add_log("─" * 40)

        self.ui.btn_playlist_fetch.setEnabled(False)
        self.ui.btn_playlist_fetch.setText("Đang lấy...")

        self.playlist_fetch_worker = PlaylistFetchWorker(url)
        self.playlist_fetch_worker.video_found_signal.connect(self._on_playlist_video_found)
        self.playlist_fetch_worker.finished_signal.connect(self._on_playlist_fetch_finished)
        self.playlist_fetch_worker.error_signal.connect(self._on_playlist_fetch_error)
        self.playlist_fetch_worker.start()

    def _on_playlist_video_found(self, video):
        from PySide6.QtWidgets import QListWidgetItem
        from PySide6.QtCore import Qt
        self.playlist_videos.append(video)
        idx = len(self.playlist_videos)
        duration = video.get('duration', '--:--')
        title = video.get('title', 'N/A')
        item = QListWidgetItem(f"[{idx}] {title}  ({duration})")
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Unchecked)  # Mặc định không tick
        self.ui.listWidget_videos.addItem(item)

    def _on_playlist_fetch_finished(self, count):
        self.ui.btn_playlist_fetch.setEnabled(True)
        self.ui.btn_playlist_fetch.setText(self._btn_pl_fetch_text)
        self._playlist_add_log(f"✅ Tìm thấy {count} video. Tick những video muốn tải, hoặc bấm tải luôn để tải tất cả.")
        if count > 0:
            self.ui.btn_playlist_download.setEnabled(True)

    def _on_playlist_fetch_error(self, error):
        self.ui.btn_playlist_fetch.setEnabled(True)
        self.ui.btn_playlist_fetch.setText(self._btn_pl_fetch_text)
        self._playlist_add_log(f"Lỗi: {error}")
        QMessageBox.critical(self, "Lỗi", f"Không thể lấy playlist:\n{error}")

    # ------------------------------------------------------------------ #
    #  Browse folder
    # ------------------------------------------------------------------ #
    def playlist_browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu playlist", self.playlist_path)
        if folder:
            self.playlist_path = folder
            self.ui.lineEdit_playlist_path.setText(folder)
            print(f"[PL] Save path: {folder}")

    # ------------------------------------------------------------------ #
    #  Download
    # ------------------------------------------------------------------ #
    def playlist_start_download(self):
        if not self.playlist_videos:
            QMessageBox.warning(self, "Cảnh báo", "Chưa có danh sách video!")
            return

        save_path = self.ui.lineEdit_playlist_path.text().strip() or self.playlist_path
        fmt_text = self.ui.comboBox_playlist_format.currentText().lower()
        format_type = 'mp3' if 'mp3' in fmt_text else 'mp4'

        # Lấy quality_height từ combo
        quality_map = {
            'Tự động (cao nhất)': 0,
            '1080p': 1080, '720p': 720, '480p': 480, '360p': 360
        }
        quality_text = self.ui.comboBox_playlist_quality.currentText()
        quality_height = quality_map.get(quality_text, 0)

        # Lấy các video được tick — nếu không tick gì thì tải tất cả
        from PySide6.QtCore import Qt
        checked_indexes = []
        for i in range(self.ui.listWidget_videos.count()):
            item = self.ui.listWidget_videos.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                checked_indexes.append(i)

        if checked_indexes:
            videos_to_download = [self.playlist_videos[i] for i in checked_indexes]
            mode_label = f"{len(videos_to_download)}/{len(self.playlist_videos)} video được chọn"
        else:
            videos_to_download = self.playlist_videos
            checked_indexes = list(range(len(self.playlist_videos)))
            mode_label = f"toàn bộ {len(videos_to_download)} video"

        self.ui.btn_playlist_download.setEnabled(False)
        self.ui.btn_playlist_download.setText("Đang tải...")
        self.ui.btn_playlist_stopdownload.setEnabled(True)
        self.ui.progressBar_playlist.setValue(0)

        quality_label = quality_text if format_type != 'mp3' else 'MP3'
        self._playlist_add_log("═" * 40)
        self._playlist_add_log(f"Bắt đầu tải – {mode_label} | {format_type.upper()} | {quality_label}")
        self._playlist_add_log(f"Lưu tại: {save_path}")

        self._download_index_map = checked_indexes

        self.playlist_download_worker = PlaylistDownloadWorker(
            videos_to_download, save_path, format_type, quality_height
        )
        self.playlist_download_worker.log_signal.connect(self._playlist_add_log)
        self.playlist_download_worker.progress_signal.connect(self.ui.progressBar_playlist.setValue)
        self.playlist_download_worker.overall_signal.connect(self._on_playlist_overall_progress)
        self.playlist_download_worker.video_done_signal.connect(self._on_playlist_video_done)
        self.playlist_download_worker.finished_signal.connect(self._on_playlist_download_finished)
        self.playlist_download_worker.start()

    def _on_playlist_overall_progress(self, current, total):
        percent = int((current / total) * 100) if total > 0 else 0
        self.ui.progressBar_playlist.setValue(percent)

    def _on_playlist_video_done(self, index, success):
        real_index = self._download_index_map[index] if hasattr(self, '_download_index_map') else index
        item = self.ui.listWidget_videos.item(real_index)
        if item:
            prefix = "✅" if success else "❌"
            text = item.text()
            for old in ("✅ ", "❌ ", "⏳ ", "✓ ", "✗ "):
                text = text.replace(old, "")
            item.setText(f"{prefix} {text}")

    def _on_playlist_download_finished(self, success_count, fail_count):
        self.ui.btn_playlist_download.setEnabled(True)
        self.ui.btn_playlist_download.setText(self._btn_pl_download_text)
        self.ui.btn_playlist_stopdownload.setEnabled(False)
        self.ui.btn_playlist_stopdownload.setText(self._btn_pl_stop_text)
        total = success_count + fail_count
        self.ui.progressBar_playlist.setValue(
            100 if fail_count == 0 else int(success_count / total * 100) if total > 0 else 0
        )
        QMessageBox.information(
            self, "Hoàn thành",
            f"Thành công: {success_count}\nThất bại: {fail_count}\n\nLưu tại: {self.playlist_path}"
        )

    # ------------------------------------------------------------------ #
    #  Stop download
    # ------------------------------------------------------------------ #
    def playlist_stop_download(self):
        if self.playlist_download_worker and self.playlist_download_worker.isRunning():
            self.playlist_download_worker.stop()
            self.ui.btn_playlist_stopdownload.setEnabled(False)
            self.ui.btn_playlist_stopdownload.setText("Đang dừng...")
            self._playlist_add_log("Yêu cầu dừng – đợi video hiện tại xong...")

    # ------------------------------------------------------------------ #
    #  Clear
    # ------------------------------------------------------------------ #
    def playlist_clear(self):
        from PySide6.QtWidgets import QMessageBox as _QMB
        if self.playlist_download_worker and self.playlist_download_worker.isRunning():
            reply = _QMB.question(
                self, "Xác nhận", "Đang tải! Bạn có muốn dừng và xóa không?",
                _QMB.StandardButton.Yes | _QMB.StandardButton.No
            )
            if reply != _QMB.StandardButton.Yes:
                return
            self.playlist_download_worker.stop()
            self.playlist_download_worker.wait(3000)
        self.ui.listWidget_videos.clear()
        self.ui.textEdit_playlist_log.clear()
        self.ui.lineEdit_playlist_url.clear()
        self.ui.progressBar_playlist.setValue(0)
        self.playlist_videos = []
        self.ui.btn_playlist_download.setEnabled(False)
        self.ui.btn_playlist_stopdownload.setEnabled(False)
        self.ui.btn_playlist_stopdownload.setText(self._btn_pl_stop_text)
        self._playlist_add_log("Đã xóa – sẵn sàng cho playlist mới.")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Kiểm tra và cài dependencies trước khi mở cửa sổ chính
    if not run_setup_if_needed(app):
        sys.exit(1)

    widget = Widget()
    widget.show()
    sys.exit(app.exec())