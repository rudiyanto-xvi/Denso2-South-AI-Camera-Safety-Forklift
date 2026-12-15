from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogDirectoryHistory(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Directory History")
        self.setMinimumSize(440, 360)
        self.resize(760, 600)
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

        # Load existing directory history settings if available
        self.load_directory_history_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "STORAGE CONFIGURATION",
            "Directory History",
            "Choose where the application stores directory history.",
        )
        settings_card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(10)
        settings_title = QLabel("History directory")
        settings_title.setObjectName("sectionTitle")
        settings_layout.addWidget(settings_title)

        # Directory History Setting
        directory_history_layout = QHBoxLayout()
        self.directory_history_label = QLabel("Directory History:")
        self.directory_history_label.setObjectName("settingLabel")
        self.directory_history_label.setFixedWidth(130)
        self.directory_history_input = QLineEdit()
        self.directory_history_input.setClearButtonEnabled(True)
        self.directory_history_input.setPlaceholderText("Enter directory path for history")
        self.browse_button = QPushButton("Browse")
        self.browse_button.setObjectName("secondaryButton")
        self.browse_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.browse_button.clicked.connect(self.browse_directory)
        directory_history_layout.addWidget(self.directory_history_label)
        directory_history_layout.addWidget(self.directory_history_input)
        directory_history_layout.addWidget(self.browse_button)
        settings_layout.addLayout(directory_history_layout)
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
        self._append_log("Directory History Settings Dialog Opened")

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

        # Connect buttons to actions
        self.save_button.clicked.connect(self.save_directory_history_settings)
        self.cancel_button.clicked.connect(self.reject)

        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.save_button)
        self.install_pinned_content_layout(layout, buttons_layout)

    """ AREA FUNCTION LOG """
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

    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Directory")
        if directory:
            self.directory_history_input.setText(directory)
            self._append_log(f"Directory selected: {directory}")

    def save_directory_history_settings(self):
        reply = ViewDialogMessageBox.question(
            self,
            "Confirm Save",
            "Are you sure you want to save the directory history settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No
        )
        if reply == ViewDialogMessageBox.Yes:
            # save the directory history settings to JSON file
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_directory_history = {
                "directory_history": self.directory_history_input.text(),
                "timestamp": now
            }
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_directory_history(config_directory_history)
            self._append_log("Directory History Settings Saved")
        else:
            self._append_log("Directory History Settings Save Cancelled")

    def load_directory_history_settings(self):
        self.config_saver = BackConfigSaveJson()
        config = self.config_saver.load_config_directory_history()
        if config:
            self.directory_history_input.setText(config.get("directory_history", ""))
            self._append_log("Directory History Settings Loaded")
        else:
            self._append_log("No Directory History Settings Found")