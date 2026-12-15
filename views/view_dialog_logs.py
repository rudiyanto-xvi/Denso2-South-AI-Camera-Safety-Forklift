import os

from imports import *
from views.view_dialog_responsive import ResponsiveDialog


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACTIVITY_LOG_PATH = os.path.join(PROJECT_ROOT, "logs", "activity.log")


class ActivityLogReader(QThread):
    log_updated = pyqtSignal(str)
    log_status_changed = pyqtSignal(str)

    def __init__(self, log_path, interval_ms=1000, parent=None):
        super().__init__(parent)
        self.log_path = log_path
        self.interval_ms = max(200, int(interval_ms))
        self._stop_event = threading.Event()
        self._refresh_event = threading.Event()
        self._last_signature = None

    def request_refresh(self):
        self._refresh_event.set()

    def run(self):
        while not self._stop_event.is_set() and not self.isInterruptionRequested():
            force_refresh = self._refresh_event.is_set()
            self._refresh_event.clear()
            self._read_log(force_refresh=force_refresh)
            self._stop_event.wait(self.interval_ms / 1000)

    def _read_log(self, force_refresh=False):
        try:
            file_stat = os.stat(self.log_path)
            signature = (file_stat.st_size, file_stat.st_mtime_ns)
            if not force_refresh and signature == self._last_signature:
                return

            with open(self.log_path, "r", encoding="utf-8") as log_file:
                log_text = log_file.read()
        except FileNotFoundError:
            signature = None
            if not force_refresh and signature == self._last_signature:
                return
            self._last_signature = signature
            self.log_updated.emit("")
            self.log_status_changed.emit("File log belum tersedia.")
            return
        except (OSError, UnicodeError) as error:
            self._last_signature = None
            self.log_status_changed.emit(f"Gagal membaca activity log: {error}")
            return

        self._last_signature = signature
        self.log_updated.emit(log_text)

    def stop(self):
        self._stop_event.set()
        self.requestInterruption()
        self._refresh_event.set()
        self.wait()


class ViewDialogLogs(ResponsiveDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Activity Log")
        self.setWindowIcon(QIcon(os.path.join(PROJECT_ROOT, "assets", "icons", "icon.ico")))
        self.setMinimumSize(1080, 900)

        self.initUI()
        self.log_reader = ActivityLogReader(ACTIVITY_LOG_PATH, parent=self)
        self.log_reader.log_updated.connect(self.update_log_text)
        self.log_reader.log_status_changed.connect(self.update_log_status)
        self.finished.connect(self._stop_log_reader)
        self.log_reader.start()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title_label = QLabel("Activity Log")
        title_label.setStyleSheet(
            "color: #24364d; font-size: 18px; font-weight: 700;"
        )
        layout.addWidget(title_label)

        path_label = QLabel(ACTIVITY_LOG_PATH)
        path_label.setStyleSheet("color: #607187; font-size: 11px;")
        path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(path_label)

        self.text_edit = QTextEdit(self)
        self.text_edit.setReadOnly(True)
        self.text_edit.setLineWrapMode(QTextEdit.NoWrap)
        self.text_edit.setFont(QFont("Consolas", 10))
        self.text_edit.setStyleSheet(
            "QTextEdit {"
            "background-color: #111827;"
            "color: #dbeafe;"
            "border: 1px solid #334155;"
            "border-radius: 8px;"
            "padding: 8px;"
            "}"
        )
        layout.addWidget(self.text_edit, 1)

        self.status_label = QLabel()
        self.status_label.setStyleSheet("color: #607187; font-size: 11px;")
        layout.addWidget(self.status_label)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.refresh_button.clicked.connect(self.request_log_refresh)
        buttons_layout.addWidget(self.refresh_button)

        close_button = QPushButton("Close")
        close_button.setCursor(QCursor(Qt.PointingHandCursor))
        close_button.clicked.connect(self.accept)
        buttons_layout.addWidget(close_button)

        layout.addLayout(buttons_layout)
        self.setLayout(layout)

    def request_log_refresh(self):
        if self.log_reader.isRunning():
            self.log_reader.request_refresh()

    def update_log_text(self, log_text):
        self.text_edit.setPlainText(log_text or "Activity log masih kosong.")
        self.text_edit.moveCursor(QTextCursor.End)
        self.status_label.setText(
            f"Terakhir diperbarui: "
            f"{QDateTime.currentDateTime().toString('yyyy-MM-dd HH:mm:ss')}"
        )

    def update_log_status(self, status):
        self.status_label.setText(status)
        if status == "File log belum tersedia.":
            self.text_edit.setPlainText("Belum ada activity log.")
        elif status.startswith("Gagal membaca activity log:"):
            self.text_edit.setPlainText(status)

    def append_log(self, message):
        self.text_edit.append(message)

    def _stop_log_reader(self, _result=None):
        if hasattr(self, "log_reader") and self.log_reader.isRunning():
            self.log_reader.stop()

    def closeEvent(self, event):
        self._stop_log_reader()
        super().closeEvent(event)
