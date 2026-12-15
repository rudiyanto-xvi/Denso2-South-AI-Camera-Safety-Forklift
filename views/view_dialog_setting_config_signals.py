from imports import *
from backend.back_signal_config import (
    SIGNAL_CONFIG_PATH,
    read_json_config,
    validate_devices,
    write_json_config,
)
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog


class ViewDialogSettingConfigSignals(ResponsiveDialog):
    """Edit the device names (FDEVICES) in configs/config_signals.json."""

    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Config Signals Settings")
        self.setMinimumSize(460, 420)
        self.resize(780, 800)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)

        self.config = {}
        self.device_inputs = {}

        self.initUI()
        self.load_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "SIGNAL CONFIGURATION",
            "Config Signals Settings",
            "Device names (FDEVICES) stored in config_signals.json.",
        )

        card = self.create_dialog_card("settingsCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(10)
        title_label = QLabel("Devices (FDEVICES)")
        title_label.setObjectName("sectionTitle")
        card_layout.addWidget(title_label)
        self.devices_form = QFormLayout()
        self.devices_form.setSpacing(8)
        card_layout.addLayout(self.devices_form)
        layout.addWidget(card)

        self.message_label = QLabel("")
        self.message_label.setObjectName("settingLabel")
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)
        layout.addStretch()

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch(1)
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("saveButton")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("cancelButton")
        self.save_button.clicked.connect(self.save_settings)
        self.cancel_button.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.save_button)
        self.install_pinned_content_layout(layout, buttons_layout)

    def load_settings(self):
        try:
            self.config = read_json_config(SIGNAL_CONFIG_PATH)
            devices = self.config.get("devices")
            validate_devices(devices)
        except (OSError, ValueError) as error:
            self.config = {}
            self.message_label.setText(f"Cannot load config_signals.json: {error}")
            self.save_button.setEnabled(False)
            return

        for key, value in devices.items():
            editor = QLineEdit(value)
            self.device_inputs[key] = editor
            label = QLabel(key)
            label.setObjectName("settingLabel")
            self.devices_form.addRow(label, editor)

    def save_settings(self):
        updated = dict(self.config)
        updated["devices"] = {
            key: editor.text().strip() for key, editor in self.device_inputs.items()
        }
        try:
            validate_devices(updated["devices"])
        except ValueError as error:
            ViewDialogMessageBox.warning("Invalid Configuration", f"{error}.", self)
            return

        reply = ViewDialogMessageBox.question(
            self,
            "Confirm Save",
            "Are you sure you want to save the config signals settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No,
        )
        if reply != ViewDialogMessageBox.Yes:
            return

        try:
            write_json_config(SIGNAL_CONFIG_PATH, updated)
        except OSError as error:
            ViewDialogMessageBox.warning("Save Failed", f"Cannot save config: {error}", self)
            return
        ViewDialogMessageBox.information("Success", "Config signals settings saved successfully.", self)
        self.accept()
