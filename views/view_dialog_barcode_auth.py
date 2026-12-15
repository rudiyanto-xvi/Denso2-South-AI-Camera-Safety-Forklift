from imports import *
from views.view_dialog_responsive import ResponsiveDialog
from backend.back_login import BackLogin
from backend.back_activity_logger import ActivityLogger

class ViewDialogBarcodeAuth(ResponsiveDialog):
    WINDOW_TITLE = "Input Barcode to Delete History"
    EYEBROW = "HISTORY ACCESS"
    HEADING = "Authorize History Deletion"
    SUBTITLE = "Only leaders or administrators can delete history."
    DENIED_MESSAGE = "Access denied. Only leaders or administrators can delete history."
    ACTION = "DELETE HISTORY"
    DATABASE_ERROR_REASON = "Database error while verifying history deletion barcode"
    AUTHORIZED_MESSAGE = "Authorized to delete history"
    ALLOWED_ROLES = frozenset({"leader", "superadmin", "admin"})

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(self.WINDOW_TITLE)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setModal(True)
        self.setMaximumWidth(600)
        self.setMinimumSize(420, 280)
        self.resize(640, 320)
        self.barcode = ""
        self.user = None

        self.initUI()
        self.apply_modern_theme(preserve_styles=(self.validation_message,))
        self.db_connection = BackLogin()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            self.EYEBROW,
            self.HEADING,
            self.SUBTITLE,
        )

        barcode_card = self.create_dialog_card("settingsCard")
        barcode_layout = QVBoxLayout(barcode_card)
        barcode_layout.setContentsMargins(18, 18, 18, 18)
        barcode_layout.setSpacing(10)

        barcode_label = QLabel("Barcode")
        barcode_label.setObjectName("settingLabel")
        barcode_layout.addWidget(barcode_label)

        self.validation_message = QLabel()
        self.validation_message.setObjectName("validationMessage")
        self.validation_message.setWordWrap(True)
        self.validation_message.setStyleSheet(
            "color: #FF9B9B; font-size: 12px; font-weight: 600;"
        )
        self.validation_message.hide()
        barcode_layout.addWidget(self.validation_message)

        self.barcode_input = QLineEdit()
        self.barcode_input_unlock_violation = self.barcode_input
        self.barcode_input.setAccessibleName("Barcode")
        self.barcode_input.setEchoMode(QLineEdit.Password)
        self.barcode_input.setPlaceholderText("Scan or type the barcode here")
        self.barcode_input.setStyleSheet("color: #ffffff; font-size: 14px;")
        self.barcode_input.setClearButtonEnabled(True)
        toggle_barcode_action = self.barcode_input.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_barcode_action.setToolTip("Show barcode")
        toggle_barcode_action.triggered.connect(
            lambda: self._toggle_barcode_visibility(self.barcode_input, toggle_barcode_action)
        )
        self.barcode_input.setMinimumWidth(280)
        self.barcode_input.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Fixed
        )
        barcode_layout.addWidget(self.barcode_input)
        layout.addWidget(barcode_card)

        buttons_layout = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.setObjectName("saveButton")
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("cancelButton")
        ok_button.setCursor(QCursor(Qt.PointingHandCursor))
        cancel_button.setCursor(QCursor(Qt.PointingHandCursor))

        buttons_layout.addStretch()
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(cancel_button)
        layout.addLayout(buttons_layout)

        cancel_button.clicked.connect(self.reject)
        ok_button.clicked.connect(self.handle_barcode_input)
        self.barcode_input.returnPressed.connect(self.handle_barcode_input)

        self.setLayout(layout)
        self.barcode_input.setFocus()

    def handle_barcode_input(self):
        """Authenticate an authorized user and return the accepted barcode/user."""
        barcode = self.barcode_input.text().strip()
        self.validation_message.clear()
        self.validation_message.hide()
        if not barcode:
            self._show_validation_error("Barcode is required.")
            return

        user = self.db_connection.get_user_barcode(barcode)
        if user is None:
            if self.db_connection.last_error:
                ActivityLogger.log_login_failed(
                    "[REDACTED]",
                    reason=self.DATABASE_ERROR_REASON,
                    is_error=True,
                    action=self.ACTION,
                )
                self._show_validation_error(
                    "Unable to verify the barcode because of a database error. Please try again."
                )
            else:
                ActivityLogger.log_login_failed(
                    "[REDACTED]",
                    reason="Invalid barcode",
                    action=self.ACTION,
                )
                self._show_validation_error(
                    "Invalid barcode. Please contact your Leader."
                )
            return

        role = str(user.get("frole") or "").strip().lower()
        if role not in self.ALLOWED_ROLES:
            ActivityLogger.log_login_failed(
                "[REDACTED]",
                reason=f"Access denied for role '{role or 'unknown'}'",
                user=user,
                role=role,
                action=self.ACTION,
            )
            self._show_validation_error(self.DENIED_MESSAGE)
            return

        if not self.db_connection.update_last_login(user.get("username")):
            ActivityLogger.log_activity(
                "WARNING",
                f"{self.ACTION} NOTICE - Username: {user.get('username')} - "
                "Barcode verified, but last-login time could not be updated",
            )

        ActivityLogger.log_login_success(
            barcode="[REDACTED]",
            user=user,
            role=role,
            message=self.AUTHORIZED_MESSAGE,
            action=self.ACTION,
        )
        self.barcode = barcode
        self.user = user
        self._on_authorized()

    def _on_authorized(self):
        self.accept()

    def _show_validation_error(self, message):
        self.validation_message.setText(message)
        self.validation_message.show()
        self.barcode_input.clear()
        self.barcode_input.setFocus()
        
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

    def _toggle_barcode_visibility(self, barcode_input, toggle_action):
        show = barcode_input.echoMode() == QLineEdit.Password
        barcode_input.setEchoMode(QLineEdit.Normal if show else QLineEdit.Password)
        toggle_action.setIcon(self._eye_icon(show))
        toggle_action.setToolTip("Hide barcode" if show else "Show barcode")


class ViewDialogBarcodeSettings(ViewDialogBarcodeAuth):
    WINDOW_TITLE = "Input Barcode for Settings"
    EYEBROW = "SETTINGS ACCESS"
    HEADING = "Authorize Settings"
    SUBTITLE = "Only leaders or administrators can access settings."
    DENIED_MESSAGE = "Access denied. Only leaders or administrators can access settings."
    ACTION = "SETTINGS"
    DATABASE_ERROR_REASON = "Database error while verifying settings barcode"
    AUTHORIZED_MESSAGE = "Authorized to access settings"


class ViewDialogBarcodeUserManagement(ViewDialogBarcodeAuth):
    WINDOW_TITLE = "Input Barcode for User Settings"
    EYEBROW = "USER SETTINGS ACCESS"
    HEADING = "Authorize User Settings"
    SUBTITLE = "Only administrators can manage users."
    DENIED_MESSAGE = "Access denied. Only administrators can manage users."
    ACTION = "USER SETTINGS"
    DATABASE_ERROR_REASON = "Database error while verifying user settings barcode"
    AUTHORIZED_MESSAGE = "Authorized to manage users"
    ALLOWED_ROLES = frozenset({"admin"})