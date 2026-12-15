from email.mime import message
import os
import sys
import math
from datetime import datetime

basedir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(basedir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    with open(os.path.join(basedir, "version.txt"), "r") as version_file:
        __version__ = version_file.read().strip()
except FileNotFoundError:
    __version__ = "Unknown"

from imports import *
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_login import BackLogin
from backend.back_activity_logger import ActivityLogger
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_function_test import ViewFunctionTest
from views.view_register import ViewRegister

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_ICON_PATH = os.path.join(PROJECT_ROOT, "assets", "icons", "icon.ico")

class ClockThread(QThread):
    time_updated = pyqtSignal(str)

    def run(self):
        while not self.isInterruptionRequested():
            self.time_updated.emit(datetime.now().strftime("%H:%M:%S"))
            self.msleep(1000)

    def stop(self):
        if self.isRunning():
            self.requestInterruption()
            self.wait()


class NeuralNetworkBackground(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._animation_phase = 0.0
        self._target_cursor_position = None
        self._cursor_position = None
        layer_sizes = (3, 5, 6, 5, 3)
        self._layers = [
            [
                (layer_index / (len(layer_sizes) - 1),
                 node_index / (node_count - 1))
                for node_index in range(node_count)
            ]
            for layer_index, node_count in enumerate(layer_sizes)
        ]
        self.setMouseTracking(True)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self._animation_timer = QTimer(self)
        self._animation_timer.setInterval(40)
        self._animation_timer.timeout.connect(self._animate)
        self._animation_timer.start()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.MouseMove:
            cursor_position = self.mapFromGlobal(event.globalPos())
            if self.rect().contains(cursor_position):
                self._target_cursor_position = QPointF(cursor_position)
            else:
                self._target_cursor_position = None
        return super().eventFilter(watched, event)

    def _animate(self):
        self._animation_phase += 0.04
        if self._target_cursor_position is None:
            self._cursor_position = None
        elif self._cursor_position is None:
            self._cursor_position = QPointF(self._target_cursor_position)
        else:
            self._cursor_position += (
                self._target_cursor_position - self._cursor_position
            ) * 0.22
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setClipRect(event.rect())

        bounds = self.rect()
        background = QLinearGradient(
            bounds.topLeft(),
            QPointF(bounds.right(), bounds.bottom()),
        )
        background.setColorAt(0, QColor("#0A1324"))
        background.setColorAt(0.52, QColor("#14233A"))
        background.setColorAt(1, QColor("#202B43"))
        painter.fillRect(bounds, background)

        width = max(bounds.width(), 1)
        height = max(bounds.height(), 1)
        ambient_phase = self._animation_phase * 0.16
        ambient_lights = (
            (
                QPointF(
                    width * (0.18 + 0.025 * math.sin(ambient_phase)),
                    height * (0.24 + 0.035 * math.cos(ambient_phase)),
                ),
                min(width, height) * 0.72,
                QColor(42, 139, 184, 42),
            ),
            (
                QPointF(
                    width * (0.82 + 0.03 * math.cos(ambient_phase * 0.8)),
                    height * (0.72 + 0.04 * math.sin(ambient_phase * 0.8)),
                ),
                min(width, height) * 0.62,
                QColor(112, 93, 157, 30),
            ),
        )
        for center, radius, color in ambient_lights:
            glow = QRadialGradient(center, radius)
            glow.setColorAt(0, color)
            glow.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
            painter.fillRect(bounds, glow)

        painter.setPen(QPen(QColor(160, 196, 220, 12), 1))
        grid_spacing = 48
        grid_offset = int(self._animation_phase * 2) % grid_spacing
        for x in range(-grid_spacing + grid_offset, width, grid_spacing):
            painter.drawLine(x, 0, x, height)
        for y in range(-grid_spacing + grid_offset, height, grid_spacing):
            painter.drawLine(0, y, width, y)

        positions = []
        node_number = 0
        for layer_index, layer in enumerate(self._layers):
            layer_positions = []
            for x_ratio, y_ratio in layer:
                phase = self._animation_phase + node_number * 0.7
                position = QPointF(
                    width * x_ratio
                    + width * 0.006 * math.sin(phase),
                    height * y_ratio
                    + height * 0.009 * math.cos(phase * 0.8),
                )
                if self._cursor_position is not None:
                    distance_to_cursor = math.hypot(
                        position.x() - self._cursor_position.x(),
                        position.y() - self._cursor_position.y(),
                    )
                    influence_radius = min(width, height) * 0.38
                    if distance_to_cursor < influence_radius:
                        influence = (
                            1 - distance_to_cursor / influence_radius
                        ) ** 2 * 0.72
                        position += (
                            self._cursor_position - position
                        ) * influence
                layer_positions.append(position)
                node_number += 1
            positions.append(layer_positions)

        for layer_index in range(len(positions) - 1):
            for source_index, source in enumerate(positions[layer_index]):
                for target_index, target in enumerate(positions[layer_index + 1]):
                    pulse_phase = (
                        self._animation_phase * 1.8
                        + source_index * 0.8
                        + target_index * 0.6
                        + layer_index
                    )
                    pulse = (math.sin(pulse_phase) + 1) / 2
                    alpha = int(18 + pulse * 58)
                    painter.setPen(QPen(QColor(93, 191, 224, alpha), 1.0))
                    painter.drawLine(source, target)

        node_number = 0
        for layer in positions:
            for position in layer:
                pulse = (
                    math.sin(self._animation_phase * 2 + node_number * 0.7) + 1
                ) / 2
                radius = 2.2 + pulse * 1.1
                glow = QRadialGradient(position, radius * 5)
                glow.setColorAt(0, QColor(76, 207, 255, int(55 + pulse * 55)))
                glow.setColorAt(1, QColor(76, 207, 255, 0))
                painter.setPen(Qt.NoPen)
                painter.setBrush(glow)
                painter.drawEllipse(position, radius * 5, radius * 5)
                painter.setBrush(QColor(174, 231, 247, int(145 + pulse * 75)))
                painter.drawEllipse(position, radius, radius)
                node_number += 1

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(243, 181, 68, 105))
        for index, (x_ratio, y_ratio, radius) in enumerate(
            ((0.09, 0.18, 2.0), (0.91, 0.34, 1.5), (0.17, 0.82, 1.4))
        ):
            twinkle = (math.sin(self._animation_phase * 1.3 + index) + 1) / 2
            painter.setBrush(QColor(243, 181, 68, int(35 + twinkle * 55)))
            painter.drawEllipse(
                QPointF(width * x_ratio, height * y_ratio),
                radius + twinkle,
                radius + twinkle,
            )


class ViewLogin(QMainWindow):
    barcode_submitted = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Login | AI Camera Safety Forklift")
        # self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        app_icon = QIcon(APP_ICON_PATH)
        self.setWindowIcon(app_icon)
        app = QApplication.instance()
        if app is not None:
            app.setWindowIcon(app_icon)
        self.setMinimumSize(360, 500)

        self.db_connection = BackLogin()
        self.function_test_page = None
        self.register_page = None

        self._build_ui()
        self.barcode_submitted.connect(self.handle_barcode_input)
        self.clock_thread = ClockThread(self)
        self.clock_thread.time_updated.connect(self.time_label.setText)
        self.clock_thread.start()
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._stop_clock_thread)

    def _build_ui(self):
        self.setStyleSheet("""
            QFrame#loginCard {
                background-color: rgba(16, 29, 49, 218);
                border: 1px solid rgba(111, 209, 244, 105);
                border-radius: 20px;
            }
            QFrame#brandPanel {
                background-color: rgba(115, 194, 229, 18);
                border: none;
                border-top-left-radius: 20px;
                border-top-right-radius: 20px;
            }
            QLabel#brandEyebrow {
                color: #F3B544;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#brandTitle {
                color: #FFFFFF;
                font-size: 25px;
                font-weight: 700;
            }
            QLabel#brandSubtitle {
                color: #D7DEEA;
                font-size: 13px;
            }
            QLabel#formTitle {
                color: #F5FAFF;
                font-size: 21px;
                font-weight: 700;
            }
            QLabel#formHint, QLabel#barcodeHint {
                color: #B9C9DA;
                font-size: 13px;
            }
            QLabel#barcodeLabel {
                color: #E0EBF5;
                font-size: 13px;
                font-weight: 700;
            }
            QLabel#validationMessage {
                color: #FF9B9B;
                font-size: 12px;
            }
            QLineEdit#barcodeInput {
                min-height: 50px;
                padding: 0 14px;
                border: 1px solid rgba(166, 202, 228, 100);
                border-radius: 10px;
                background-color: rgba(8, 19, 35, 190);
                color: #FFFFFF;
                font-size: 16px;
                selection-background-color: #277B9E;
            }
            QLineEdit#barcodeInput:focus {
                color: #FFFFFF;
                border: 2px solid #59C7EE;
                background-color: rgba(8, 19, 35, 225);
            }
            QPushButton#loginButton {
                min-height: 50px;
                border: none;
                border-radius: 10px;
                background-color: #E6A52E;
                color: #252C40;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton#loginButton:hover {
                background-color: #F0B444;
            }
            QPushButton#loginButton:pressed {
                background-color: #D8951F;
            }
            QPushButton#exitButton {
                min-height: 50px;
                border: 1px solid rgba(181, 208, 227, 115);
                border-radius: 10px;
                background-color: rgba(255, 255, 255, 15);
                color: #E3EDF6;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton#exitButton:hover {
                background-color: rgba(255, 255, 255, 32);
            }
            QLabel#timeLabel {
                min-width: 92px;
                padding: 8px 12px;
                color: #F3B544;
                background-color: rgba(8, 19, 35, 205);
                border: 1px solid rgba(89, 199, 238, 150);
                border-radius: 10px;
                font-family: "Roboto", "Arial", sans-serif;
                font-size: 15px;
                font-weight: 700;
            }
        """)

        page = NeuralNetworkBackground()
        page.setObjectName("loginPage")
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addStretch(1)

        card = QFrame()
        card.setObjectName("loginCard")
        # card.setMaximumWidth(520)
        # card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        card.setMinimumSize(640, 480)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        brand_panel = QFrame()
        brand_panel.setObjectName("brandPanel")
        brand_layout = QVBoxLayout(brand_panel)
        brand_layout.setContentsMargins(32, 24, 32, 20)
        brand_layout.setSpacing(6)

        eyebrow = QLabel(
            'AI CAMERA SAFETY FORKLIFT - '
            '<span style="color:#dc3545;">DENSO INDONESIA</span>'
        )
        eyebrow.setTextFormat(Qt.RichText)
        eyebrow.setObjectName("brandEyebrow")
        brand_title = QLabel("BUS AC AREA")
        brand_title.setObjectName("brandTitle")
        self.time_label = QLabel(datetime.now().strftime("%H:%M:%S"))
        self.time_label.setObjectName("timeLabel")
        self.time_label.setAlignment(Qt.AlignCenter)
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.addWidget(brand_title)
        title_layout.addStretch(1)
        title_layout.addWidget(self.time_label, alignment=Qt.AlignRight)
        brand_subtitle = QLabel("Safety and Efficiency Monitoring System for Forklift Operations")
        brand_subtitle.setObjectName("brandSubtitle")
        brand_subtitle.setWordWrap(True)
        brand_layout.addWidget(eyebrow)
        brand_layout.addLayout(title_layout)
        brand_layout.addWidget(brand_subtitle)
        card_layout.addWidget(brand_panel)

        form = QWidget()
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(32, 24, 32, 20)
        form_layout.setSpacing(8)

        form_title = QLabel("Login to System")
        form_title.setObjectName("formTitle")
        form_hint = QLabel("Please scan your barcode to proceed.")
        form_hint.setObjectName("formHint")
        form_hint.setWordWrap(True)
        barcode_label = QLabel("Barcode")
        barcode_label.setObjectName("barcodeLabel")

        self.barcode_input = QLineEdit()
        self.barcode_input.setObjectName("barcodeInput")
        self.barcode_input.setPlaceholderText("Scan or enter barcode")
        self.barcode_input.setClearButtonEnabled(True)
        self.barcode_input.setMaxLength(128)
        self.barcode_input.setAccessibleName("Barcode")
        self.barcode_input.setEchoMode(QLineEdit.Password)
        self.barcode_input.setStyleSheet("color: #FFFFFF;")
        barcode_palette = self.barcode_input.palette()
        barcode_palette.setColor(QPalette.PlaceholderText, QColor("#FFFFFF"))
        self.barcode_input.setPalette(barcode_palette)
        toggle_barcode_action = self.barcode_input.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_barcode_action.setToolTip("Show barcode")
        toggle_barcode_action.triggered.connect(
            lambda: self._toggle_barcode_visibility(self.barcode_input, toggle_barcode_action)
        )
        self.barcode_input.setFocus()
        self.barcode_input.returnPressed.connect(self._submit_barcode)

        self.register_text = QLabel('Not registered? <a href="#" style="color:#ffffff;">Register and Contact Administrator</a>.')
        self.register_text.setStyleSheet("QLineEdit { color: #FFFFFF; }")
        self.register_text.setObjectName("registerText")
        self.register_text.setWordWrap(True)
        self.register_text.setAlignment(Qt.AlignRight)
        self.register_text.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
        # self.register_text.linkActivated.connect(self.register_users)
        self.register_text.linkActivated.connect(self.show_popup_barcode_input)

        self.validation_message = QLabel()
        self.validation_message.setObjectName("validationMessage")
        self.validation_message.setWordWrap(True)
        self.validation_message.setMinimumHeight(18)

        login_button = QPushButton("Login")
        login_button.setObjectName("loginButton")
        login_button.setCursor(QCursor(Qt.PointingHandCursor))
        login_button.clicked.connect(self._submit_barcode)
        self.login_button = login_button

        exit_button = QPushButton("Exit")
        exit_button.setObjectName("exitButton")
        exit_button.setCursor(QCursor(Qt.PointingHandCursor))
        # exit_button.clicked.connect(self.close)
        exit_button.clicked.connect(self.exit_confirm)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(12)
        buttons_layout.addWidget(login_button)
        buttons_layout.addWidget(exit_button)

        barcode_hint = QLabel("Use the registered work barcode.")
        barcode_hint.setObjectName("barcodeHint")
        barcode_hint.setWordWrap(True)

        form_layout.addWidget(form_title)
        form_layout.addWidget(form_hint)
        form_layout.addSpacing(4)
        form_layout.addWidget(barcode_label)
        form_layout.addWidget(self.barcode_input)
        form_layout.addWidget(self.validation_message)
        form_layout.addLayout(buttons_layout)
        form_layout.addWidget(barcode_hint)
        form_layout.addWidget(self.register_text)
        card_layout.addWidget(form)

        card_container = QHBoxLayout()
        card_container.addStretch(1)
        card_container.addWidget(card)
        card_container.addStretch(1)
        page_layout.addLayout(card_container)
        page_layout.addStretch(1)
        self.setCentralWidget(page)
        self._enable_mouse_tracking(page)
        self.barcode_input.setFocus()

    def _enable_mouse_tracking(self, widget):
        widget.setMouseTracking(True)
        for child in widget.findChildren(QWidget):
            child.setMouseTracking(True)

    def _contact_administrator(self, _link=None):
        ViewDialogMessageBox.warning(
            "Registration",
            "Please contact your administrator to register your barcode.",
            self,
        )
        self.barcode_input.setFocus()

    def _submit_barcode(self):
        barcode = self.barcode_input.text().strip()
        if not barcode:
            self.validation_message.setText("Barcode is required.")
            self.barcode_input.setFocus()
            return

        self.validation_message.clear()
        self.barcode_submitted.emit(barcode)


    # HANDLE BARCODE FOR LOGIN
    def handle_barcode_input(self, barcode):
        """Authenticate the scanned barcode and open the function test page."""
        barcode = barcode.strip()
        if not barcode:
            self.validation_message.setText("Barcode is required.")
            self.barcode_input.clear()
            self.barcode_input.setFocus()
            return

        user = self.db_connection.get_user_barcode(barcode)
        if user is None:
            if self.db_connection.last_error:
                ActivityLogger.log_login_failed(
                    barcode,
                    reason="Database Error (Unable to verify barcode because the database request failed)",
                    is_error=True,
                )
                ViewDialogMessageBox.error(
                    "Database Error",
                    "Unable to verify the barcode because the database request failed.",
                    self,
                )
            else:
                ActivityLogger.log_login_failed(
                    barcode,
                    reason="Invalid barcode",
                )
                ViewDialogMessageBox.warning(
                    "Login Failed",
                    "Invalid barcode!\n\nPlease contact your SPV/Leader.",
                    self,
                )
            self.barcode_input.clear()
            self.barcode_input.setFocus()
            return

        role = user.get("frole")
        if role == "operator":
            ActivityLogger.log_login_failed(
                barcode,
                reason="Access Denied (Operator role not permitted for Function Test)",
                user=user,
                role=role,
            )
            ViewDialogMessageBox.warning(
                "Login Failed",
                "Access denied!\n\nPlease contact your SPV/Leader.",
                self,
            )
            self.barcode_input.clear()
            self.barcode_input.setFocus()
            return

        if role not in ("leader", "superadmin", "admin"):
            ActivityLogger.log_login_failed(
                barcode,
                reason=f"Access Denied (Role '{role}' does not have access to Function Test)",
                user=user,
                role=role,
            )
            ViewDialogMessageBox.warning(
                "Login Failed",
                "This account does not have access to Function Test.",
                self,
            )
            self.barcode_input.clear()
            self.barcode_input.setFocus()
            return

        if not self.db_connection.update_last_login(user.get("username")):
            ActivityLogger.log_activity(
                "WARNING",
                f"LOGIN NOTICE - Barcode: {barcode} - Username: {user.get('username')} - "
                "Message: Barcode verified, but last-login time could not be updated in database",
            )
            ViewDialogMessageBox.warning(
                "Login Notice",
                "Barcode verified, but the last-login time could not be updated.",
                self,
            )

        ActivityLogger.log_login_success(
            barcode=barcode,
            user=user,
            role=role,
            message="Access Granted for Function Test",
        )
        print(
            f"{GetTimestampColor.get_colored_timestamp('INFO')} - "
            f"Barcode: {barcode} - User: {user.get('name')} - Role: {role} - "
            "Access Granted for Function Test."
        )
        self.function_test_page = ViewFunctionTest(logged_in_user=user)
        self.function_test_page.showFullScreen()
        # self.function_test_page.showMaximized()
        self.close()

    def show_popup_barcode_input(self, barcode):
        dialog = QDialog(self)
        dialog.setWindowTitle("Continue to New Registration Users")
        dialog.setObjectName("loginCard")
        dialog.setMinimumWidth(420)
        dialog.setStyleSheet("""
            QDialog#loginCard {
                background-color: rgba(16, 29, 49, 218);
                border: 1px solid rgba(111, 209, 244, 105);
                border-radius: 0px;
            }
            QLabel#formTitle {
                color: #F5FAFF;
                font-size: 21px;
                font-weight: 700;
            }
            QLabel#formHint {
                color: #B9C9DA;
                font-size: 13px;
            }
            QLabel#validationMessage {
                color: #FF9B9B;
                font-size: 12px;
            }
            QLineEdit#barcodeInput {
                min-height: 50px;
                padding: 0 14px;
                border: 1px solid rgba(166, 202, 228, 100);
                border-radius: 10px;
                background-color: rgba(8, 19, 35, 190);
                color: #FFFFFF;
                font-size: 16px;
                selection-background-color: #277B9E;
            }
            QLineEdit#barcodeInput:focus {
                color: #FFFFFF;
                border: 2px solid #59C7EE;
                background-color: rgba(8, 19, 35, 225);
            }
            QPushButton#loginButton {
                min-height: 50px;
                border: none;
                border-radius: 10px;
                background-color: #E6A52E;
                color: #252C40;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton#loginButton:hover {
                background-color: #F0B444;
            }
            QPushButton#loginButton:pressed {
                background-color: #D8951F;
            }
            QPushButton#exitButton {
                min-height: 50px;
                border: 1px solid rgba(181, 208, 227, 115);
                border-radius: 10px;
                background-color: rgba(255, 255, 255, 15);
                color: #E3EDF6;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton#exitButton:hover {
                background-color: rgba(255, 255, 255, 32);
            }
        """)
        layout = QVBoxLayout()
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(10)

        title = QLabel("Administrator Barcode")
        title.setObjectName("formTitle")
        hint = QLabel("Scan or enter an authorized barcode to continue.")
        hint.setObjectName("formHint")
        hint.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(hint)

        self.barcode_input_register = QLineEdit()
        self.barcode_input_register.setObjectName("barcodeInput")
        self.barcode_input_register.setPlaceholderText("Scan or enter barcode")
        self.barcode_input_register.setMaxLength(128)
        self.barcode_input_register.setAccessibleName("Barcode")
        self.barcode_input_register.setClearButtonEnabled(True)
        self.barcode_input_register.setEchoMode(QLineEdit.Password)
        register_barcode_palette = self.barcode_input_register.palette()
        register_barcode_palette.setColor(
            QPalette.PlaceholderText, QColor("#FFFFFF")
        )
        self.barcode_input_register.setPalette(register_barcode_palette)
        toggle_barcode_action = self.barcode_input_register.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_barcode_action.setToolTip("Show barcode")
        toggle_barcode_action.triggered.connect(
            lambda: self._toggle_barcode_visibility(self.barcode_input_register, toggle_barcode_action)
        )
        self.barcode_input_register.returnPressed.connect(lambda: self.handle_input_register(self.barcode_input_register, dialog, self.message_register))
        layout.addWidget(self.barcode_input_register)

        self.message_register = QLabel()
        self.message_register.setObjectName("validationMessage")
        self.message_register.setWordWrap(True)
        layout.addWidget(self.message_register)

        ok_button = QPushButton("OK")
        ok_button.setObjectName("loginButton")
        ok_button.setCursor(QCursor(Qt.PointingHandCursor))
        ok_button.clicked.connect(lambda: self.handle_input_register(self.barcode_input_register, dialog, self.message_register))

        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("exitButton")
        cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        cancel_button.clicked.connect(dialog.reject)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(12)
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(cancel_button)
        layout.addLayout(buttons_layout)

        dialog.setLayout(layout)
        self.barcode_input_register.setFocus()
        if dialog.exec_() == QDialog.Accepted:
            self.register_users()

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

    def handle_input_register(self, barcode_input, dialog, message):
        """Verify the popup barcode and accept the dialog only for authorized roles."""
        barcode = barcode_input.text().strip()

        def reject(display_text, reason, title=None, user=None, role=None, is_error=False):
            ActivityLogger.log_login_failed(
                barcode,
                reason=reason,
                user=user,
                role=role,
                is_error=is_error,
                action="REGISTER ACCESS DENIED",
            )
            message.setText(display_text)
            if title:
                show_message = (
                    ViewDialogMessageBox.error
                    if is_error
                    else ViewDialogMessageBox.warning
                )
                show_message(title, display_text, self)
            barcode_input.clear()
            barcode_input.setFocus()

        if not barcode:
            # message.setText("Barcode is required.")
            barcode_input.clear()
            barcode_input.setFocus()
            return

        user = self.db_connection.get_user_barcode(barcode)
        if user is None:
            if self.db_connection.last_error:
                reject(
                    "Unable to verify the barcode because the database request failed.",
                    "Database Error (Unable to verify barcode for registration)",
                    title="Database Error",
                    is_error=True,
                )
            else:
                reject(
                    "Invalid barcode!\n\nPlease contact your SPV/Administrator.",
                    "Invalid barcode",
                    title="Login Failed",
                )
            return

        role = user.get("frole")
        if role == "operator":
            reject(
                "Access denied!\n\nPlease contact your SPV/Administrator.",
                "Access Denied (Operator role not permitted for Register new users)",
                title="Login Failed",
                user=user,
                role=role,
            )
            return

        if role == "leader":
            reject(
                "Access denied!\n\nPlease contact your SPV/Administrator.",
                "Access Denied (Leader role not permitted for Register new users)",
                title="Login Failed",
                user=user,
                role=role,
            )
            return

        if role != "admin":
            reject(
                "This account does not have access to Register new users.",
                f"Access Denied (Role '{role}' does not have access to Register new users)",
                title="Login Failed",
                user=user,
                role=role,
            )
            return

        if not self.db_connection.update_last_login(user.get("username")):
            ActivityLogger.log_activity(
                "WARNING",
                f"LOGIN NOTICE - Barcode: {barcode} - Username: {user.get('username')} - "
                "Message: Barcode verified, but last-login time could not be updated in database",
            )
            ViewDialogMessageBox.warning(
                "Login Notice",
                "Barcode verified, but the last-login time could not be updated.",
                self,
            )

        ActivityLogger.log_login_success(
            barcode=barcode,
            user=user,
            role=role,
            message="Access Granted for Register new users",
        )
        print(
            f"{GetTimestampColor.get_colored_timestamp('INFO')} - "
            f"Barcode: {barcode} - User: {user.get('name')} - Role: {role} - "
            "Access Granted for Register new users."
        )

        dialog.accept()

    def register_users(self, _link=None):
        if self.register_page is None:
            self.register_page = ViewRegister()
            self.register_page.sign_in_requested.connect(self._return_to_login)
        self.register_page.showFullScreen()
        self.hide()

    def _return_to_login(self):
        self.register_page.hide()
        self.show()
        self.barcode_input_register.setFocus()

    def _stop_clock_thread(self):
        self.clock_thread.stop()

    # def closeEvent(self, event):
    #     reply = ViewDialogMessageBox.question(
    #         "Exit Confirmation",
    #         "Are you sure you want to exit?",
    #         self,
    #     )
    #     if reply == ViewDialogMessageBox.Yes:
    #         self._stop_clock_thread()
    #         event.accept()
    #     else:
    #         event.ignore()

    def exit_confirm(self):
        reply = ViewDialogMessageBox.question(
            "Confirm Exit",
            "Are you sure you want to exit?",
            self,
        )
        if reply != ViewDialogMessageBox.Yes:
            return

        self._stop_clock_thread()
        app = QApplication.instance()
        if app is not None:
            app.quit()


# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     window = ViewLogin()
#     window.showFullScreen()
#     sys.exit(app.exec_())