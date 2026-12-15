import sys
import os
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogDatabaseSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Database General Settings")
        # self.setFixedSize(700, 600)
        self.setMinimumSize(460, 420)
        self.resize(780, 800)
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

        # Load existing database settings if available
        self.load_database_settings()
        self.apply_modern_theme()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "CONNECTION CONFIGURATION",
            "Database General Settings",
            "Set the connection details for the application database.",
        )
        settings_card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(10)
        settings_title = QLabel("Database connection")
        settings_title.setObjectName("sectionTitle")
        settings_layout.addWidget(settings_title)

        # Database Host
        host_layout = QHBoxLayout()
        self.db_host_label = QLabel("Database Host:")
        self.db_host_label.setObjectName("settingLabel")
        self.db_host_label.setFixedWidth(130)
        self.db_host_input = QLineEdit()
        self.db_host_input.setPlaceholderText("127.0.0.1 or 192.168.x.x")
        self.db_host_input.setClearButtonEnabled(True)
        host_layout.addWidget(self.db_host_label)
        host_layout.addWidget(self.db_host_input)
        settings_layout.addLayout(host_layout)

        # Database Port
        port_layout = QHBoxLayout()
        self.db_port_label = QLabel("Database Port:")
        self.db_port_label.setObjectName("settingLabel")
        self.db_port_label.setFixedWidth(130)
        self.db_port_input = QLineEdit()
        self.db_port_input.setPlaceholderText("1433 or 3306")
        self.db_port_input.setClearButtonEnabled(True)
        port_layout.addWidget(self.db_port_label)
        port_layout.addWidget(self.db_port_input)
        settings_layout.addLayout(port_layout)

        # Database User
        database_user_layout = QHBoxLayout()
        self.db_user_label = QLabel("Database User:")
        self.db_user_label.setObjectName("settingLabel")
        self.db_user_label.setFixedWidth(130)
        self.db_user_input = QLineEdit()
        self.db_user_input.setPlaceholderText("Enter database user")
        self.db_user_input.setClearButtonEnabled(True)
        database_user_layout.addWidget(self.db_user_label)
        database_user_layout.addWidget(self.db_user_input)
        settings_layout.addLayout(database_user_layout)

        # Database Password
        database_password_layout = QHBoxLayout()
        self.db_password_label = QLabel("Database Password:")
        self.db_password_label.setObjectName("settingLabel")
        self.db_password_label.setFixedWidth(130)
        self.db_password_input = QLineEdit()
        self.db_password_input.setEchoMode(QLineEdit.Password)
        self.db_password_input.setClearButtonEnabled(True)
        self.db_password_input.setPlaceholderText("Enter database password")
        toggle_password_action = self.db_password_input.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_password_action.setToolTip("Show password")
        toggle_password_action.triggered.connect(
            lambda: self._toggle_password_visibility(self.db_password_input, toggle_password_action)
        )
        database_password_layout.addWidget(self.db_password_label)
        database_password_layout.addWidget(self.db_password_input)
        settings_layout.addLayout(database_password_layout)

        # database name
        database_name_layout = QHBoxLayout()
        self.db_name_label = QLabel("Database Name:")
        self.db_name_label.setObjectName("settingLabel")
        self.db_name_label.setFixedWidth(130)
        self.db_name_input = QLineEdit()
        self.db_name_input.setClearButtonEnabled(True)
        self.db_name_input.setPlaceholderText("Enter database name")
        database_name_layout.addWidget(self.db_name_label)
        database_name_layout.addWidget(self.db_name_input)
        settings_layout.addLayout(database_name_layout)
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
        self.save_button.clicked.connect(self.save_database_settings)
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

    # Save database settings to JSON file
    def save_database_settings(self):
        reply = ViewDialogMessageBox.question(
            self,
            "Confirm Save",
            "Are you sure you want to save the database settings?"
        )

        if reply == ViewDialogMessageBox.Yes:
            # Save the database settings to a JSON file
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_database = {
                "db_host": self.db_host_input.text().strip(),
                "db_port": self.db_port_input.text().strip(),
                "db_user": self.db_user_input.text().strip(),
                "db_password": self.db_password_input.text().strip(),
                "db_name": self.db_name_input.text().strip(),
                "timestamp": now
            }
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_database(config_database, dialog=self)
            self._append_log("Database Settings Saved")
        else:
            self._append_log("Database Settings Save Cancelled")

    def load_database_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_database = self.config_saver.load_config_database()
        if config_database:
            self.db_host_input.setText(config_database.get("db_host", ""))
            self.db_port_input.setText(config_database.get("db_port", ""))
            self.db_user_input.setText(config_database.get("db_user", ""))
            self.db_password_input.setText(config_database.get("db_password", ""))
            self.db_name_input.setText(config_database.get("db_name", ""))
            self._append_log("Database Settings Loaded")
        else:
            self._append_log("No Database Settings Found")
            
    @staticmethod
    def _eye_icon(visible):
        pixmap = QPixmap(20, 20)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#B9C9DA"), 1.6))
        painter.drawEllipse(QRectF(2, 5.5, 16, 9))
        painter.setBrush(QColor("#B9C9DA"))
        painter.drawEllipse(QPointF(10, 10), 2.4, 2.4)
        if not visible:
            painter.setPen(QPen(QColor("#B9C9DA"), 1.8))
            painter.drawLine(3, 17, 17, 3)
        painter.end()
        return QIcon(pixmap)

    def _toggle_password_visibility(self, password_input, toggle_action):
        show = password_input.echoMode() == QLineEdit.Password
        password_input.setEchoMode(QLineEdit.Normal if show else QLineEdit.Password)
        toggle_action.setIcon(self._eye_icon(show))
        toggle_action.setToolTip("Hide password" if show else "Show password")