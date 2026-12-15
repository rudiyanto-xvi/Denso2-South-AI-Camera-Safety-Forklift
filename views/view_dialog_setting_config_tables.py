from imports import *
from backend.back_signal_config import (
    INT_MAX,
    TABLE_CONFIG_PATH,
    read_json_config,
    validate_config_value,
    validate_devices,
    write_json_config,
)
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog


class ViewDialogSettingConfigTables(ResponsiveDialog):
    """Edit configs/config_tables.json: table names, device names, and fixed FIDs."""

    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Config Tables Settings")
        self.setMinimumSize(460, 420)
        self.resize(780, 800)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)

        self.config = {}
        self.table_inputs = {}
        self.device_inputs = {}
        self.fid_inputs = {}

        self.initUI()
        self.load_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "DATABASE CONFIGURATION",
            "Config Tables Settings",
            "Table names, device names (FDEVICES), and fixed IDs (FID) used by the database queries.",
        )

        self.tables_form = self._create_section(layout, "Tables")
        self.devices_form = self._create_section(layout, "Devices (FDEVICES)")
        self.fids_form = self._create_section(layout, "Fixed IDs (FID)")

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

    def _create_section(self, layout, title):
        card = self.create_dialog_card("settingsCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(10)
        title_label = QLabel(title)
        title_label.setObjectName("sectionTitle")
        card_layout.addWidget(title_label)
        form = QFormLayout()
        form.setSpacing(8)
        card_layout.addLayout(form)
        layout.addWidget(card)
        return form

    def _add_row(self, form, key, widget):
        label = QLabel(key)
        label.setObjectName("settingLabel")
        form.addRow(label, widget)

    def load_settings(self):
        try:
            self.config = read_json_config(TABLE_CONFIG_PATH)
        except (OSError, ValueError) as error:
            self.config = {}
            self.message_label.setText(f"Cannot load config_tables.json: {error}")
            self.save_button.setEnabled(False)
            return

        for key, value in self.config.items():
            if key.startswith("table_"):
                editor = QLineEdit(str(value))
                self.table_inputs[key] = editor
                self._add_row(self.tables_form, key, editor)
            elif key.startswith("fid_"):
                editor = QSpinBox()
                editor.setRange(1, INT_MAX)
                if isinstance(value, int) and not isinstance(value, bool):
                    editor.setValue(min(max(value, 1), INT_MAX))
                self.fid_inputs[key] = editor
                self._add_row(self.fids_form, key, editor)

        devices = self.config.get("devices")
        if isinstance(devices, dict):
            for key, value in devices.items():
                editor = QLineEdit(str(value))
                self.device_inputs[key] = editor
                self._add_row(self.devices_form, key, editor)

    def collect_settings(self):
        """Return the edited config; unknown keys in the file are preserved."""
        updated = dict(self.config)
        for key, editor in self.table_inputs.items():
            updated[key] = editor.text().strip()
        for key, editor in self.fid_inputs.items():
            updated[key] = editor.value()
        if self.device_inputs:
            updated["devices"] = {
                key: editor.text().strip() for key, editor in self.device_inputs.items()
            }
        return updated

    def save_settings(self):
        updated = self.collect_settings()
        try:
            for key in (*self.table_inputs, *self.fid_inputs):
                validate_config_value(key, updated[key])
            if self.device_inputs:
                validate_devices(updated["devices"])
        except ValueError as error:
            ViewDialogMessageBox.warning(
                "Invalid Configuration",
                f"{error}. Table names may only contain letters, digits, underscores, and one schema dot.",
                self,
            )
            return

        reply = ViewDialogMessageBox.question(
            self,
            "Confirm Save",
            "Are you sure you want to save the config tables settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No,
        )
        if reply != ViewDialogMessageBox.Yes:
            return

        try:
            write_json_config(TABLE_CONFIG_PATH, updated)
        except OSError as error:
            ViewDialogMessageBox.warning("Save Failed", f"Cannot save config: {error}", self)
            return
        ViewDialogMessageBox.information("Success", "Config tables settings saved successfully.", self)
        self.accept()
