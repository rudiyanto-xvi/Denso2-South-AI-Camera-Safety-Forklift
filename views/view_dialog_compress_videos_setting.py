from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from backend.back_media_compression import load_video_settings
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog


class ViewDialogCompressVideosSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Compress Videos Settings")
        self.setMinimumSize(420, 360)
        self.resize(760, 620)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)
        self.initUI()
        self.load_compress_videos_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        self.add_dialog_heading(
            layout, "VIDEO PROCESSING", "Compress Videos",
            "Compress videos exceeding the target size using FFmpeg.",
        )

        card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(12)
        title = QLabel("Compression targets")
        title.setObjectName("sectionTitle")
        settings_layout.addWidget(title)
        form = QFormLayout()
        self.input_target_size = QSpinBox()
        self.input_target_size.setRange(100, 100000)
        self.input_target_size.setValue(10000)
        self.input_max_width = QSpinBox()
        self.input_max_width.setRange(160, 7680)
        self.input_max_width.setValue(1280)
        self.input_max_height = QSpinBox()
        self.input_max_height.setRange(120, 4320)
        self.input_max_height.setValue(720)
        form.addRow("Target Size (KB):", self.input_target_size)
        form.addRow("Maximum Width (px):", self.input_max_width)
        form.addRow("Maximum Height (px):", self.input_max_height)
        settings_layout.addLayout(form)
        layout.addWidget(card)

        log_card = self.create_dialog_card("logCard")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(16, 14, 16, 14)
        log_title = QLabel("Activity log")
        log_title.setObjectName("sectionTitle")
        log_layout.addWidget(log_title)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFont(QFont("Segoe UI", 10))
        self.log_box.setMinimumHeight(120)
        self.log_box.setHtml(self.__class__._persisted_log_html)
        log_layout.addWidget(self.log_box)
        layout.addWidget(log_card, 1)
        self._append_log("Compress Videos Settings Dialog Opened")
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("cancelButton")
        cancel.setCursor(QCursor(Qt.PointingHandCursor))
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save")
        save.setObjectName("saveButton")
        save.setCursor(QCursor(Qt.PointingHandCursor))
        save.clicked.connect(self.save_compress_videos_settings)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        self.install_pinned_content_layout(layout, buttons)

    def _append_log(self, message):
        now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
        self.log_box.append(
            f"<span style='color: #F3B544; font-weight: bold;'>{now} - [INFO] </span>"
            f"<span style='color: #D7E2EE;'>{message}</span>"
        )
        self.__class__._persisted_log_html = self.log_box.toHtml()

    def closeEvent(self, event):
        self.__class__._persisted_log_html = self.log_box.toHtml()
        super().closeEvent(event)

    def save_compress_videos_settings(self):
        reply = ViewDialogMessageBox.question(
            self, "Confirm Save", "Are you sure you want to save the compress videos settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No, ViewDialogMessageBox.No,
        )
        if reply == ViewDialogMessageBox.Yes:
            config = {
                "target_size_kb": self.input_target_size.value(),
                "max_width": self.input_max_width.value(),
                "max_height": self.input_max_height.value(),
                "timestamp": QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss"),
            }
            self.config_saver = BackConfigSaveJson()
            if self.config_saver.save_config_compress_videos(config, dialog=self):
                self._append_log("Compress Videos Settings Saved")

    def load_compress_videos_settings(self):
        try:
            target_size, max_width, max_height = load_video_settings()
        except (RuntimeError, ValueError) as error:
            logging.error("Failed to load video compression settings: %s", error)
            self._append_log("Failed to load Compress Videos Settings.")
            ViewDialogMessageBox.warning("Load Error", str(error), self)
            return
        self.input_target_size.setValue(target_size)
        self.input_max_width.setValue(max_width)
        self.input_max_height.setValue(max_height)
        self._append_log("Compress Videos Settings Loaded")
