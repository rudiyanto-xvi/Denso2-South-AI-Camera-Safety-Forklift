from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogCompressImagesSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Compress Images Settings")
        self.setMinimumSize(420, 360)
        self.resize(760, 620)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)

        # Gradient background
        palette = QPalette()
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#30364F"))
        gradient.setColorAt(1.0, QColor("#ACBAC4"))
        gradient.setColorAt(0.5, QColor("#30364F"))
        gradient.setSpread(QLinearGradient.PadSpread)
        palette.setBrush(QPalette.Window, QBrush(gradient))
        self.setAutoFillBackground(True)
        self.setPalette(palette)

        self.initUI()

        # Load existing compress images settings if available
        self.load_compress_images_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "IMAGE PROCESSING",
            "Compress Images",
            "Configure image size and quality targets.",
        )

        settings_card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(12)
        section_title = QLabel("Compression targets")
        section_title.setObjectName("sectionTitle")
        settings_layout.addWidget(section_title)

        # target size input (in KB)
        layout_target_size = QHBoxLayout()
        self.label_target_size = QLabel('Target Size (KB):')
        self.label_target_size.setObjectName("settingLabel")
        self.label_target_size.setMinimumWidth(150)
        self.label_target_size.setWordWrap(True)
        self.input_target_size = QSpinBox()
        self.input_target_size.setRange(10, 10000)  # Range dari 10KB sampai 10MB
        self.input_target_size.setValue(200)  # Default 200KB
        layout_target_size.addWidget(self.label_target_size)
        layout_target_size.addWidget(self.input_target_size, 1)
        settings_layout.addLayout(layout_target_size)

        # target quality input (1-100)
        layout_target_quality = QHBoxLayout()
        self.label_target_quality = QLabel('Target Quality (1-100):')
        self.label_target_quality.setObjectName("settingLabel")
        self.label_target_quality.setMinimumWidth(150)
        self.label_target_quality.setWordWrap(True)
        self.input_target_quality = QSpinBox()
        self.input_target_quality.setRange(1, 100)
        self.input_target_quality.setValue(30)  # Default quality 30
        layout_target_quality.addWidget(self.label_target_quality)
        layout_target_quality.addWidget(self.input_target_quality, 1)
        settings_layout.addLayout(layout_target_quality)
        layout.addWidget(settings_card)

        # Log box
        log_card = self.create_dialog_card("logCard")
        logbox_layout = QVBoxLayout(log_card)
        logbox_layout.setContentsMargins(16, 14, 16, 14)
        logbox_layout.setSpacing(8)
        log_title = QLabel("Activity log")
        log_title.setObjectName("sectionTitle")
        logbox_layout.addWidget(log_title)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFont(QFont("Segoe UI", 10))
        self.log_box.setMinimumHeight(120)
        self.log_box.setHtml(self.__class__._persisted_log_html)
        logbox_layout.addWidget(self.log_box)
        layout.addWidget(log_card, 1)

        # example log
        self._append_log("Database Settings Dialog Opened")

        layout.addStretch()

        # buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch(1)
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("saveButton")
        self.save_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("cancelButton")
        self.cancel_button.setCursor(QCursor(Qt.PointingHandCursor))


        # connect buttons to functions
        self.save_button.clicked.connect(self.save_compress_images_settings)
        self.cancel_button.clicked.connect(self.reject)

        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.save_button)
        self.install_pinned_content_layout(layout, buttons_layout)

    """ AREA FUNCTIONS LOG"""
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


    def save_compress_images_settings(self):
        reply = ViewDialogMessageBox.question(
            self, "Confirm Save", "Are you sure you want to save the compress images settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No, ViewDialogMessageBox.No
        )

        if reply == ViewDialogMessageBox.Yes:
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_compress_images = {
                "target_size_kb": self.input_target_size.value(),
                "target_quality": self.input_target_quality.value(),
                "timestamp": now
            }
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_compress_image(config_compress_images, dialog=self)
            self._append_log("Compress Images Settings Saved")

    def load_compress_images_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_compress_images = self.config_saver.load_config_compress_image()
        if config_compress_images:
            self.input_target_size.setValue(config_compress_images.get("target_size_kb", 200))
            self.input_target_quality.setValue(config_compress_images.get("target_quality", 30))
            self._append_log("Compress Images Settings Loaded")
        else:
            self._append_log("No existing Compress Images Settings found.")