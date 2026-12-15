# import sys
# import os
# path = os.path.dirname(os.path.abspath(__file__))
# project_root = os.path.dirname(path)
# if project_root not in sys.path:
#     sys.path.insert(0, project_root)

from imports import *
from views.view_dialog_responsive import ResponsiveDialog


class ViewDialogEmailSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False
    _email_settings_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "configs",
        ".env",
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Email Settings")
        self.setMinimumSize(420, 420)
        self.resize(680, 800)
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
        
        self.load_email_settings()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "EMAIL CONFIGURATION",
            "Email Sender and Receiver Settings",
            "Set the connection details for the email server.",
        )

        settings_card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(10)
        settings_title = QLabel("Email Configuration")
        settings_title.setObjectName("sectionTitle")
        settings_layout.addWidget(settings_title)

        email_layout = QFormLayout()
        email_layout.setContentsMargins(0, 0, 0, 0)
        email_layout.setSpacing(10)

        self.smtp_server_input = QLineEdit()
        self.smtp_server_input.setClearButtonEnabled(True)
        self.smtp_port_input = QLineEdit()
        self.smtp_port_input.setClearButtonEnabled(True)
        self.email_sender_input = QLineEdit()
        self.email_sender_input.setClearButtonEnabled(True)
        self.password_sender_input = QLineEdit()
        self.password_sender_input.setEchoMode(QLineEdit.Password)
        self.password_sender_input.setClearButtonEnabled(True)
        toggle_password_action = self.password_sender_input.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_password_action.setToolTip("Show password")
        toggle_password_action.triggered.connect(
            lambda: self._toggle_password_visibility(self.password_sender_input, toggle_password_action)
        )
        self.email_receiver_input = QLineEdit()
        self.email_receiver_input.setClearButtonEnabled(True)

        email_layout.addRow("SMTP Server:", self.smtp_server_input)
        email_layout.addRow("SMTP Port:", self.smtp_port_input)
        email_layout.addRow("Email Address:", self.email_sender_input)
        email_layout.addRow("Password:", self.password_sender_input)
        email_layout.addRow("Receiver Email:", self.email_receiver_input)

        settings_layout.addLayout(email_layout)
        layout.addWidget(settings_card)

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

        self._append_log("Email Settings Dialog Opened")

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        save_button = QPushButton("Save")
        save_button.setObjectName("saveButton")
        save_button.setCursor(QCursor(Qt.PointingHandCursor))
        save_button.clicked.connect(self.save_settings)

        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("cancelButton")
        cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)

        self.install_pinned_content_layout(layout, button_layout)
        self.apply_modern_theme()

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
        
    def save_settings(self):
        """ Save the email setting to file .env """
        smtp_server = self.smtp_server_input.text().strip()
        smtp_port = self.smtp_port_input.text().strip()
        email_sender = self.email_sender_input.text().strip()
        password_sender = self.password_sender_input.text().strip()
        email_receiver = self.email_receiver_input.text().strip()

        if not all([smtp_server, smtp_port, email_sender, password_sender, email_receiver]):
            QMessageBox.warning(self, "Input Error", "Please fill in all fields.")
            return

        # Save to .env file
        env_path = self._email_settings_path
        with open(env_path, "r") as f:
            lines = f.readlines()

        with open(env_path, "w") as f:
            for line in lines:
                if line.startswith("SMTP_SERVER="):
                    f.write(f"SMTP_SERVER={smtp_server}\n")
                elif line.startswith("SMTP_PORT="):
                    f.write(f"SMTP_PORT={smtp_port}\n")
                elif line.startswith("EMAIL_SENDER="):
                    f.write(f"EMAIL_SENDER={email_sender}\n")
                elif line.startswith("EMAIL_PASSWORD="):
                    f.write(f"EMAIL_PASSWORD={password_sender}\n")
                elif line.startswith("EMAIL_RECEIVER="):
                    f.write(f"EMAIL_RECEIVER={email_receiver}\n")
                else:
                    f.write(line)

        QMessageBox.information(self, "Success", "Email settings saved successfully.")
        self._append_log("Email settings saved successfully")
        self.accept()
        
    def load_email_settings(self):
        """ Load the email setting from file .env """
        env_path = self._email_settings_path
        if not os.path.exists(env_path):
            self._append_log("Email settings file not found")
            return

        with open(env_path, "r") as f:
            lines = f.readlines()

        settings = {}
        for line in lines:
            if "=" in line:
                key, value = line.strip().split("=", 1)
                settings[key] = value

        self.smtp_server_input.setText(settings.get("SMTP_SERVER", ""))
        self.smtp_port_input.setText(settings.get("SMTP_PORT", ""))
        self.email_sender_input.setText(settings.get("EMAIL_SENDER", ""))
        self.password_sender_input.setText(settings.get("EMAIL_PASSWORD", ""))
        self.email_receiver_input.setText(settings.get("EMAIL_RECEIVER", ""))
        self._append_log("Email settings loaded")

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     dialog = ViewDialogEmailSetting()
#     dialog.show()
#     sys.exit(app.exec_())
