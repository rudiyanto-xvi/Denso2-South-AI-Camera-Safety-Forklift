from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogCameraSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False
    MAX_CAMERAS = 8

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Camera Settings")
        self.setMinimumSize(460, 420)
        self.resize(1000, 900)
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

        # Load existing camera settings if available
        self.load_camera_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "CAMERA CONFIGURATION",
            "Camera Settings",
            "Manage the camera sources used by the application.",
        )

        self.camera_inputs = []
        camera_card = self.create_dialog_card("settingsCard")
        camera_card_layout = QVBoxLayout(camera_card)
        camera_card_layout.setContentsMargins(18, 18, 18, 18)
        camera_card_layout.setSpacing(10)
        section_title = QLabel("Configured cameras")
        section_title.setObjectName("sectionTitle")
        camera_card_layout.addWidget(section_title)

        self.camera_rows_widget = QWidget()
        self.camera_rows_layout = QVBoxLayout(self.camera_rows_widget)
        self.camera_rows_layout.setContentsMargins(0, 0, 0, 0)
        self.camera_rows_layout.setSpacing(8)

        camera_scroll = QScrollArea()
        camera_scroll.setWidgetResizable(True)
        camera_scroll.setWidget(self.camera_rows_widget)
        camera_scroll.setMinimumHeight(120)
        camera_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        camera_card_layout.addWidget(camera_scroll, 1)

        self.add_camera_button = QPushButton("Add Camera")
        self.add_camera_button.setObjectName("secondaryButton")
        self.add_camera_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.add_camera_button.clicked.connect(lambda *_: self.add_camera_input())
        camera_card_layout.addWidget(self.add_camera_button, alignment=Qt.AlignLeft)
        layout.addWidget(camera_card, 1)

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
        self.log_box.setMinimumHeight(90)
        self.log_box.setHtml(self.__class__._persisted_log_html)
        logbox_layout.addWidget(self.log_box)
        layout.addWidget(log_card)

        # example log
        self._append_log("Camera Settings Dialog Opened")

        layout.addStretch()

        # Buttons
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch(1)
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("saveButton")
        self.save_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("cancelButton")
        self.cancel_button.setCursor(QCursor(Qt.PointingHandCursor))

        self.save_button.clicked.connect(self.save_camera_settings)
        self.cancel_button.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.save_button)

        self.install_pinned_content_layout(layout, buttons_layout)

    def add_camera_input(self, value=""):
        if len(self.camera_inputs) >= self.MAX_CAMERAS:
            return

        row_widget = QWidget(self.camera_rows_widget)
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(0, 0, 0, 0)

        camera_input = QLineEdit(str(value or ""))
        camera_input.setPlaceholderText(
            "rtsp://192.168.x.x:554/stream or http://192.168.x.x:8080/video or 0 for webcam"
        )
        camera_input.setClearButtonEnabled(True)

        remove_button = QPushButton("Remove")
        remove_button.setCursor(QCursor(Qt.PointingHandCursor))
        remove_button.clicked.connect(
            lambda *_, row=row_widget: self.remove_camera_input(row)
        )

        row_layout.addWidget(QLabel())
        row_layout.addWidget(camera_input, 1)
        row_layout.addWidget(remove_button)
        self.camera_rows_layout.addWidget(row_widget)
        self.camera_inputs.append((row_widget, camera_input))
        self._update_camera_labels()

    def remove_camera_input(self, row_widget):
        for index, (row, _) in enumerate(self.camera_inputs):
            if row is row_widget:
                self.camera_inputs.pop(index)
                self.camera_rows_layout.removeWidget(row)
                row.deleteLater()
                self._update_camera_labels()
                break

    def _update_camera_labels(self):
        for index, (row, _) in enumerate(self.camera_inputs, start=1):
            label = row.layout().itemAt(0).widget()
            label.setText(f"Camera {index}:")
            label.setStyleSheet("")
            label.setFixedWidth(130)
        self.add_camera_button.setEnabled(
            len(self.camera_inputs) < self.MAX_CAMERAS
        )

    """ AREA FUNCTION LOG """
    def _append_log(self, message):
        now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
        self.log_box.append(
            f"<span style='color: #30364F; font-weight: bold;'>{now} - [INFO] </span>"
            f"<span style='color: #30364F;'>{message}</span>"
        )
        self.__class__._persisted_log_html = self.log_box.toHtml()

    def closeEvent(self, event):
        self.__class__._persisted_log_html = self.log_box.toHtml()
        super().closeEvent(event)


    def save_camera_settings(self):
        reply = ViewDialogMessageBox.question(
            "Confirm Save",
            "Are you sure you want to save the camera settings?",
            self,
        )

        if reply == ViewDialogMessageBox.Yes:
            # Save the camera settings to a JSON file
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_camera = {
                f"camera_{index}": camera_input.text().strip()
                for index, (_, camera_input) in enumerate(self.camera_inputs, start=1)
            }
            config_camera["timestamp"] = now
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_camera(config_camera, dialog=self)
            self._append_log("Camera Settings Saved")
        else:
            self._append_log("Camera Settings Save Cancelled")

    def load_camera_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_camera = self.config_saver.load_config_camera()
        if config_camera:
            camera_keys = sorted(
                (
                    key for key in config_camera
                    if key.startswith("camera_") and key[len("camera_"):].isdigit()
                ),
                key=lambda key: int(key[len("camera_"):]),
            )
            if camera_keys:
                for row, _ in self.camera_inputs:
                    self.camera_rows_layout.removeWidget(row)
                    row.deleteLater()
                self.camera_inputs.clear()
                for key in camera_keys[:self.MAX_CAMERAS]:
                    self.add_camera_input(config_camera.get(key, ""))
            self._append_log("Camera Settings Loaded")
        else:
            self.add_camera_input()
            self._append_log("No Camera Settings Found")