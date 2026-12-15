from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogModelSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Choose Model Settings")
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

        # Load existing model settings if available
        self.load_model_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "AI CONFIGURATION",
            "Choose Model",
            "Select the PyTorch (.pt) or ONNX (.onnx) detection model.",
        )
        settings_card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(10)
        settings_title = QLabel("Model file")
        settings_title.setObjectName("sectionTitle")
        settings_layout.addWidget(settings_title)

        model_setting_layout = QHBoxLayout()
        self.model_setting_label = QLabel("Model Setting:")
        self.model_setting_label.setObjectName("settingLabel")
        self.model_setting_label.setFixedWidth(130)
        self.model_setting_input = QLineEdit()
        self.model_setting_input.setPlaceholderText("Choose a .pt or .onnx model file")
        self.model_setting_input.setClearButtonEnabled(True)
        self.browse_button = QPushButton("Browse")
        self.browse_button.setObjectName("secondaryButton")
        self.browse_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.browse_button.clicked.connect(self.browse_model)
        model_setting_layout.addWidget(self.model_setting_label)
        model_setting_layout.addWidget(self.model_setting_input)
        model_setting_layout.addWidget(self.browse_button)
        settings_layout.addLayout(model_setting_layout)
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
        self._append_log("Model Settings Dialog Opened")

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
        self.save_button.clicked.connect(self.save_model_settings)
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


    def browse_model(self):
        model = QFileDialog.getOpenFileName(self, "Select Model", "", "Model Files (*.pt *.onnx)")
        if model[0]:
            self.model_setting_input.setText(model[0])
            self._append_log(f"Model selected: {model[0]}")
    
    def save_model_settings(self):
        model_path = self.model_setting_input.text().strip()
        resolved_path = model_path
        if model_path and not os.path.isabs(model_path):
            resolved_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                model_path,
            )
        if os.path.splitext(model_path)[1].lower() not in (".pt", ".onnx") or not os.path.isfile(resolved_path):
            QMessageBox.warning(self, "Invalid Model", "Select an existing .pt or .onnx model file.")
            return

        reply = ViewDialogMessageBox.question(
            self,
            "Confirm Save",
            "Are you sure you want to save the model settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No
        )

        if reply == ViewDialogMessageBox.Yes:
            # Save the model settings to a JSON file
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_model = {
                "model_path": model_path,
                "timestamp": now
            }
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_model_ai(config_model, dialog=self)
            self._append_log(f"Model settings saved: {config_model}")

    def load_model_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_model = self.config_saver.load_config_model_ai()
        if config_model:
            self.model_setting_input.setText(config_model.get("model_path", ""))
            self._append_log(f"Model settings loaded: {config_model}")