from imports import *
from urllib.parse import urlparse
from datetime import datetime
from backend.back_login_function_test import BackLoginFunctionTest
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_smtp import BackSMTP
from backend.back_moxa_zone_connection import BackMoxaZoneConnection
from backend.back_moxa_forklift_A_connection import BackMoxaForkliftAConnection
from backend.back_moxa_forklift_B_connection import BackMoxaForkliftBConnection
from backend.back_function_test_opc_moxa import BackFunctionTestOPCMoxa
from backend.back_update_to_zero import BackUpdatetoZero
from backend.back_check_connection_internet import BackCheckConnectionInternet
from backend.back_activity_logger import ActivityLogger
from backend.back_signal_config import get_table_config
from views.view_main_window import ViewMainWindow
from views.view_dialog_message_box import ViewDialogMessageBox

class FunctionTestClockThread(QThread):
    time_updated = pyqtSignal(str)

    def run(self):
        while not self.isInterruptionRequested():
            self.time_updated.emit(datetime.now().strftime("%H:%M:%S"))
            self.msleep(1000)

    def stop(self):
        if self.isRunning():
            self.requestInterruption()
            self.wait()


class FunctionTestTaskThread(QThread):
    result_ready = pyqtSignal(object)
    task_failed = pyqtSignal(str)

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self._task = task

    def run(self):
        try:
            result = self._task()
        except Exception as error:
            logging.exception("Function test background task failed.")
            self.task_failed.emit(str(error))
        else:
            self.result_ready.emit(result)


class NeuralNetworkHeader(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = 0.0
        self._layers = (4, 6, 7, 6, 4)
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._animate)
        self._timer.start()

    def _animate(self):
        self._phase += 0.04
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setClipRect(event.rect())

        bounds = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(bounds, 18, 18)
        painter.setClipPath(path)

        background = QLinearGradient(bounds.topLeft(), bounds.bottomRight())
        background.setColorAt(0, QColor("#111A2E"))
        background.setColorAt(1, QColor("#202C45"))
        painter.fillPath(path, background)

        width = max(bounds.width(), 1)
        height = max(bounds.height(), 1)
        network_layers = []
        node_index = 0
        for layer_index, node_count in enumerate(self._layers):
            layer_positions = []
            for node_in_layer in range(node_count):
                x_ratio = layer_index / (len(self._layers) - 1)
                y_ratio = 0.12 + 0.76 * node_in_layer / max(node_count - 1, 1)
                phase = self._phase + node_index * 0.55
                layer_positions.append(
                    QPointF(
                        width * (0.53 + x_ratio * 0.44)
                        + math.sin(phase) * width * 0.004,
                        height * y_ratio
                        + math.cos(phase * 0.8) * height * 0.025,
                    )
                )
                node_index += 1
            network_layers.append(layer_positions)

        for layer_index in range(len(network_layers) - 1):
            for source_index, source in enumerate(network_layers[layer_index]):
                for target_index, target in enumerate(network_layers[layer_index + 1]):
                    pulse = (
                        math.sin(
                            self._phase * 1.6
                            + source_index * 0.7
                            + target_index * 0.5
                            + layer_index
                        )
                        + 1
                    ) / 2
                    alpha = int(24 + pulse * 48)
                    painter.setPen(QPen(QColor(83, 195, 237, alpha), 1.1))
                    painter.drawLine(source, target)

        node_index = 0
        for layer in network_layers:
            for position in layer:
                pulse = (math.sin(self._phase * 2 + node_index) + 1) / 2
                radius = 2.5 + pulse * 1.4
                painter.setPen(Qt.NoPen)
                painter.setBrush(
                    QColor(92, 204, 242, int(100 + pulse * 100))
                )
                painter.drawEllipse(position, radius, radius)
                node_index += 1


class ViewFunctionTest(QWidget):
    _FUNCTION_TEST_CHECKS = (
        ("main_database", "Checking Main Database"),
        ("database_controller", "Checking Database Controller"),
        ("controller_zone", "Checking Module Controller Zone"),
        ("controller_forklift_a", "Checking Module Controller Forklift A"),
        ("controller_forklift_b", "Checking Module Controller Forklift B"),
        ("rotary_zone_a", "Checking Rotary Zone A"),
        ("rotary_leader", "Checking Rotary Leader"),
        ("seatbelt_forklift_a", "Checking Seatbelt Forklift A"),
        ("rotary_forklift_a", "Checking Rotary Forklift A"),
        ("stopping_forklift_a", "Checking Stopping Forklift A"),
        ("seatbelt_forklift_b", "Checking Seatbelt Forklift B"),
        ("rotary_forklift_b", "Checking Rotary Forklift B"),
        ("stopping_forklift_b", "Checking Stopping Forklift B"),
        ("cameras", "Checking Camera Connection [1,..8]"),
        ("internet", "Checking Internet Connection"),
    )

    def __init__(self, parent=None, logged_in_user=None):
        super().__init__(parent)
        self.setWindowTitle("Function Test | AI Camera Safety Forklift")
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.resize(1200, 800)
        # setGeometry(100, 100, ...) pinned the window to the primary display;
        # place it on the display under the cursor so fullscreen opens there.
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is not None:
            frame = self.frameGeometry()
            frame.moveCenter(screen.availableGeometry().center())
            self.move(frame.topLeft())
        self.logged_in_user = logged_in_user or {}

        # Gradient background
        palette = QPalette()
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#30364F"))
        gradient.setColorAt(1.0, QColor("#ACBAC4"))
        gradient.setSpread(QLinearGradient.PadSpread)
        palette.setBrush(QPalette.Window, QBrush(gradient))
        self.setAutoFillBackground(True)
        self.setPalette(palette)

        self.initUI()

        self.db_connection = BackLoginFunctionTest()
        self.db_connection_db_moxa = BackLoginFunctionTest()
        self._authorized_user_to_open_main = None
        
        self.moxa_zone_check_thread = None
        self.moxa_forklift_A_check_thread = None
        self.moxa_forklift_B_check_thread = None
        self._background_task_threads = []
        self._is_closing = False
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._perform_exit_cleanup)

        self.clock_thread = FunctionTestClockThread(self)
        self.clock_thread.time_updated.connect(self.time_label.setText)
        self.clock_thread.start()
        
        # starting function test
        self.audio_poll_timer =  QTimer(self)
        self.audio_poll_timer.setInterval(100)
        self.audio_poll_timer.timeout.connect(self._check_function_test_audio)
        
        # finish function test
        self.audio_poll_timer_finish = QTimer(self)
        self.audio_poll_timer_finish.setInterval(100)
        self.audio_poll_timer_finish.timeout.connect(self._check_function_test_audio_finish)

        # function test database moxa connection
        self.db_connection_moxa = BackFunctionTestOPCMoxa()

        # UPDATE SIGNAL TO ZERO
        self.back_update_to_zero = BackUpdatetoZero()


        # PROGRESS TRACKING FOR EQUIPMENT CHECKING
        # self.total_check_steps = 9 + max(len(self.camera_ips), 1)
        self.total_check_steps = 13  # Total steps for checking process
        self.completed_check_steps = 0
        self.set_progress_running(reset=True)
        self._reset_function_test_report(self.logged_in_user)
        
        # AUTOMATIC START OF FUNCTION TEST
        self.automatically_start_function_test()


    def initUI(self):
        self.setObjectName("functionTestPage")
        self.setStyleSheet("""
            QWidget#functionTestPage { background-color: #EDF2F8; }
            QFrame#functionTestHeader {
                border-radius: 18px;
            }
            QFrame#testPanel {
                background-color: #FFFFFF;
                border: 1px solid #DCE5EF;
                border-radius: 18px;
            }
            QLabel#eyebrow {
                color: #78D7F4;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#pageTitle { color: #FFFFFF; }
            QLabel#pageSubtitle { color: #C4D3E2; font-size: 14px; }
            QLabel#sectionTitle {
                color: #202E43;
                font-size: 20px;
                font-weight: 700;
            }
            QLabel#sectionHint { color: #718198; font-size: 13px; }
            QLabel#statusLabel {
                background-color: #F0F6FC;
                color: #263B54;
                padding: 14px;
                border: 1px solid #DCE9F5;
                border-left: 4px solid #48A9D4;
                border-radius: 10px;
            }
            QLabel#countdownLabel {
                background-color: #EAF4FA;
                color: #28799D;
                padding: 8px 14px;
                border: 1px solid #D5EAF4;
                border-radius: 9px;
                font-weight: 700;
            }
            QLabel#countdownLabelFailed {
                background-color: #FDE8E8;
                color: #D9534F;
                padding: 8px 14px;
                border: 1px solid #F5D6D6;
                border-radius: 9px;
                font-weight: 700;
            }
            QLabel#countdownLabelPleaseWait {
                background-color: #ffff80;
                color: #263B54;
                padding: 8px 14px;
                border: 1px solid #ffff00;
                border-radius: 9px;
                font-weight: 700;
            }
            QLabel#logTitle {
                color: #40536B;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 0.8px;
            }
            QTextEdit#logBox {
                background-color: #F9FBFE;
                color: #34465C;
                border: 1px solid #DFE7F0;
                border-radius: 12px;
                padding: 12px;
                selection-background-color: #CBEAF7;
            }
            QProgressBar {
                background-color: #E8EEF5;
                border: none;
                border-radius: 9px;
                color: #34465C;
                min-height: 20px;
                text-align: center;
                font-weight: 700;
            }
            QProgressBar::chunk {
                background-color: #36A5D0;
                border-radius: 9px;
            }
            QPushButton {
                min-height: 46px;
                padding: 0 20px;
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton#startButton {
                background-color: #176F99;
                color: #FFFFFF;
            }
            QPushButton#startButton:hover { background-color: #115D82; }
            QPushButton#startButton:pressed { background-color: #0E506F; }
            QPushButton#startButton:disabled {
                background-color: #8798A9;
                color: #FFFFFF;
            }
            QPushButton#exitButton {
                background-color: #EDF2F7;
                color: #34465C;
                border: 1px solid #D7E0EA;
            }
            QPushButton#exitButton:hover {
                background-color: #E1EAF3;
                border-color: #C2D1DF;
            }
        """)

        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        page_layout.addWidget(scroll_area)

        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(36, 28, 36, 28)
        self.content_layout.setSpacing(20)
        scroll_area.setWidget(content)

        header = NeuralNetworkHeader()
        header.setObjectName("functionTestHeader")
        self.header_layout = QVBoxLayout(header)
        self.header_layout.setContentsMargins(26, 22, 26, 22)
        self.header_layout.setSpacing(6)

        self.hello_label = QLabel("AI CAMERA SAFETY FORKLIFT - BUS AC AREA")
        self.hello_label.setObjectName("eyebrow")
        self.header_layout.addWidget(self.hello_label)

        self.title_label = QLabel("Function Test")
        self.title_label.setObjectName("pageTitle")
        self.title_label.setFont(QFont("Arial", 34, QFont.Bold))
        self.title_label.setWordWrap(True)
        self.time_label = QLabel(datetime.now().strftime("%H:%M:%S"))
        self.time_label.setObjectName("timeLabel")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setStyleSheet("""
            QLabel#timeLabel {
                min-width: 92px;
                padding: 8px 12px;
                color: #36A5D0;
                background-color: transparent;
                border: 3px solid #36A5D0;
                border-radius: 10px;
                font-family: "Consolas";
                font-size: 15px;
                font-weight: 700;
            }
        """)
        self.header_layout.addWidget(self.title_label)

        self.subtitle_label = QLabel("Denso Indonesia")
        self.subtitle_label.setStyleSheet("QLabel#pageSubtitle { color: #dc3545; font-size: 20px; }")
        self.subtitle_label.setObjectName("pageSubtitle")
        self.subtitle_label.setWordWrap(True)
        self.header_layout.addWidget(self.subtitle_label)
        self.content_layout.addWidget(header)

        frame = QFrame()
        frame.setObjectName("testPanel")
        frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.frame_layout = QVBoxLayout(frame)
        self.frame_layout.setContentsMargins(24, 22, 24, 22)
        self.frame_layout.setSpacing(14)

        self.section_title = QLabel("System health check")
        self.section_title.setObjectName("sectionTitle")
        section_header_layout = QHBoxLayout()
        section_header_layout.setSpacing(12)
        section_header_layout.addWidget(self.section_title)
        section_header_layout.addStretch(1)
        section_header_layout.addWidget(self.time_label, 0, Qt.AlignRight | Qt.AlignVCenter)
        self.frame_layout.addLayout(section_header_layout)

        self.section_hint = QLabel("Device status and connection will be displayed here.")
        self.section_hint.setObjectName("sectionHint")
        self.section_hint.setWordWrap(True)
        self.frame_layout.addWidget(self.section_hint)

        self.status_label = QLabel("Status: Ready to start the test.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setFont(QFont("Arial", 13, QFont.Bold))
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setWordWrap(True)
        self.frame_layout.addWidget(self.status_label)

        self.countdown_label = QLabel("Countdown: 0s")
        self.countdown_label.setObjectName("countdownLabel")
        self.countdown_label.setFont(QFont("Arial", 11, QFont.Bold))
        self.countdown_label.setAlignment(Qt.AlignCenter)
        self.countdown_label.setWordWrap(True)
        self.frame_layout.addWidget(self.countdown_label, alignment=Qt.AlignRight)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.progress_bar.setFont(QFont("Arial", 10, QFont.Bold))
        self.frame_layout.addWidget(self.progress_bar)

        self.log_title = QLabel("LOG STATUS")
        self.log_title.setObjectName("logTitle")
        self.frame_layout.addWidget(self.log_title)

        self.log_box = QTextEdit()
        self.log_box.setObjectName("logBox")
        self.log_box.setReadOnly(True)
        self.log_box.setFont(QFont("Arial", 11))
        self.log_box.setMinimumHeight(130)
        self.log_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.log_box.setHtml("")
        self.log_box.append(
            f"{GetTimestampColor.get_timestamp()} - Function Test is ready to start. "
            "Please click <span>'<b>Start Test</b>'</span> and input the barcode."
        )
        self.frame_layout.addWidget(self.log_box, 1)

        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setSpacing(12)
        self.start_button = QPushButton("Start Test")
        self.start_button.setObjectName("startButton")
        self.exit_button = QPushButton("Exit")
        self.exit_button.setObjectName("exitButton")
        self.start_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.exit_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.start_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.exit_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.start_button.clicked.connect(self.start_test)
        self.exit_button.clicked.connect(self.exit_function_test)
        self.buttons_layout.addWidget(self.start_button)
        self.buttons_layout.addWidget(self.exit_button)
        self.frame_layout.addLayout(self.buttons_layout)

        self.content_layout.addWidget(frame, 1)
        self.content_layout.addStretch()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "content_layout") and hasattr(self, "title_label"):
            width = event.size().width()
            is_narrow = width < 640
            horizontal_margin = 16 if is_narrow else 36
            vertical_margin = 16 if is_narrow else 28
            self.content_layout.setContentsMargins(
                horizontal_margin, vertical_margin, horizontal_margin, vertical_margin
            )
            self.content_layout.setSpacing(14 if is_narrow else 20)
            self.title_label.setFont(QFont("Arial", 26 if is_narrow else 34, QFont.Bold))
            self.header_layout.setContentsMargins(
                18 if is_narrow else 26, 18 if is_narrow else 22,
                18 if is_narrow else 26, 18 if is_narrow else 22
            )
            self.frame_layout.setContentsMargins(
                16 if is_narrow else 24, 16 if is_narrow else 22,
                16 if is_narrow else 24, 16 if is_narrow else 22
            )
            self.buttons_layout.setDirection(
                QBoxLayout.TopToBottom if width < 420 else QBoxLayout.LeftToRight
            )

    def start_test(self):
        """ Show Dialog LineEdit to input the barcode, then start the test process. """
        if self.start_button.text() == "Reload Test":
            self.reload_test()
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Input Barcode for Function Test")
        dialog.setFont(QFont("Arial", 12))
        # dialog.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        dialog.setModal(True)
        dialog.setMaximumWidth(600)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title_label = QLabel("Enter Barcode to Start Test")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title_label)

        self.barcode_input = QLineEdit()
        self.barcode_input.setEchoMode(QLineEdit.Password)
        self.barcode_input.setPlaceholderText("Scan or type the barcode here")
        self.barcode_input.setClearButtonEnabled(True)
        self.barcode_input.setStyleSheet(
            """
            QLineEdit {
                color: #FFFFFF;
                padding: 8px;
                border: 1px solid #B8C0CC;
                border-radius: 6px;
                font-size: 14px;
            }
            QLineEdit:focus {
                color: #FFFFFF;
                border: 1px solid #30364F;
            }
            """
        )
        layout.addWidget(self.barcode_input)

        buttons_layout = QHBoxLayout()
        ok_button = QPushButton("OK")
        cancel_button = QPushButton("Cancel")
        ok_button.setCursor(QCursor(Qt.PointingHandCursor))
        cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        ok_button.setStyleSheet("background-color: #30364F; color: white; padding: 8px 16px; border-radius: 5px;")
        cancel_button.setStyleSheet("background-color: #ACBAC4; color: black; padding: 8px 16px; border-radius: 5px;")

        buttons_layout.addStretch()
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(cancel_button)
        layout.addLayout(buttons_layout)

        cancel_button.clicked.connect(dialog.reject)
        self.barcode_input.returnPressed.connect(lambda: self.handle_barcode_input(self.barcode_input.text().strip()))
        ok_button.clicked.connect(lambda: self.handle_barcode_input(self.barcode_input.text().strip()))
        dialog.resize(min(600, max(220, self.width() - 32)), dialog.sizeHint().height())
        self.barcode_input.setFocus()
        dialog.exec_()

    def reload_test(self):
        """Reset UI state and restart test flow from checking_data."""
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()

        self._reset_function_test_report(
            {"name": self._function_test_report_user}
        )
        self.set_progress_running(reset=True)
        self.log_box.clear()
        self.countdown_label.setText("Countdown: 0s")
        self.status_label.setText("Checking for <b><span style='color:#30364F;'>SOUND</span></b>...")

        self.start_button.setEnabled(False)
        self.start_button.setText("Starting Test...")
        self.start_button.setStyleSheet("")

        self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Reload test triggered. Restarting checking flow...")
        # self.start_countdown(self.sound_to_speech_start_function_test, seconds=10)
        self.start_countdown(self.checking_database_general, seconds=3)

    def set_progress_running(self, reset=False):
        """Set progress bar to running state (blue)."""
        self.progress_bar.setStyleSheet("""
            QProgressBar { background-color: #E7ECF3; border: none; border-radius: 8px; color: #30364F; }
            QProgressBar::chunk {
                background-color: #69799D;
                border-radius: 8px;
            }
        """)
        if reset:
            self.completed_check_steps = 0
            self.progress_bar.setValue(0)
            self._set_countdown_label_failed(False)

    def _set_countdown_label_style(self, object_name):
        self.countdown_label.setObjectName(object_name)
        style = self.countdown_label.style()
        style.unpolish(self.countdown_label)
        style.polish(self.countdown_label)
        self.countdown_label.update()

    def _set_countdown_label_failed(self, failed):
        object_name = "countdownLabelFailed" if failed else "countdownLabel"
        self._set_countdown_label_style(object_name)
        if failed:
            self.countdown_label.setText("Test Failed")

    def set_progress_failed(self):
        """Set progress bar to failed state (red)."""
        self.progress_bar.setStyleSheet("""
            QProgressBar { background-color: #E7ECF3; border: none; border-radius: 8px; color: #30364F; }
            QProgressBar::chunk {
                background-color: #dc3545;
                border-radius: 8px;
            }
        """)
        self._set_countdown_label_failed(True)
        self.start_button.setEnabled(True)
        self.start_button.setText("Reload Test")
        self.start_button.setStyleSheet("")

    def set_progress_success(self):
        """Set progress bar to success state (green)."""
        self.progress_bar.setStyleSheet("""
            QProgressBar { background-color: #E7ECF3; border: none; border-radius: 8px; color: #30364F; }
            QProgressBar::chunk {
                background-color: #28a745;
                border-radius: 8px;
            }
        """)

    def increment_progress_success(self):
        """Increase progress based on completed checking steps."""
        if self.total_check_steps <= 0:
            return
        self.completed_check_steps = min(self.completed_check_steps + 1, self.total_check_steps)
        percent = int((self.completed_check_steps / self.total_check_steps) * 100)
        self.progress_bar.setValue(percent)

        if percent >= 100:
            self.set_progress_success()

    def _reset_function_test_report(self, user):
        user = user or {}
        self._function_test_report_user = (
            user.get("name") or user.get("username") or "Unknown"
        )
        self._function_test_report_started_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        self._function_test_report_status = {
            key: "Waiting" for key, _ in self._FUNCTION_TEST_CHECKS
        }
        self._function_test_report_sent = False

    def _record_function_test_check(self, check_key, succeeded):
        if check_key not in self._function_test_report_status:
            raise KeyError(f"Unknown function-test check: {check_key}")

        self._function_test_report_status[check_key] = (
            "OK" if succeeded else "Not OK"
        )
        has_failure = any(
            status == "Not OK"
            for status in self._function_test_report_status.values()
        )
        all_checks_succeeded = all(
            status == "OK"
            for status in self._function_test_report_status.values()
        )
        if has_failure or all_checks_succeeded:
            self._send_function_test_report()

    def _start_background_task(self, task, on_result, on_error):
        if self._is_closing:
            return

        worker = FunctionTestTaskThread(task, self)
        self._background_task_threads.append(worker)
        worker.result_ready.connect(on_result)
        worker.task_failed.connect(on_error)
        worker.finished.connect(
            lambda current=worker: self._release_background_task(current)
        )
        worker.start()

    def _release_background_task(self, worker):
        if worker in self._background_task_threads:
            self._background_task_threads.remove(worker)
        worker.deleteLater()

    def _send_function_test_report(self):
        if self._function_test_report_sent:
            return

        self._set_countdown_label_style("countdownLabelPleaseWait")
        self.countdown_label.setText(
            "Please wait..."
        )
        self.countdown_label.repaint()
        self._function_test_report_sent = True
        lines = [
            "Unlock function test accessed by: "
            f"{self._function_test_report_user} at "
            f"{self._function_test_report_started_at}"
        ]
        for index, (check_key, label) in enumerate(
            self._FUNCTION_TEST_CHECKS, start=1
        ):
            status = self._function_test_report_status[check_key]
            lines.append(f"{index}. {label} = {status}")
            #             lines.append(f"{index:>2}. {label:<48} = {status}")

        report_message = "\n".join(lines)
        self._start_background_task(
            lambda: self._deliver_function_test_report(report_message),
            self._handle_function_test_report_result,
            self._handle_function_test_report_error,
        )

    def _deliver_function_test_report(self, report_message):
        image_attachments = self._capture_function_test_images()
        sent, result_message = BackSMTP().message_email_function_test(
            report_message,
            image_attachments=image_attachments,
        )
        return sent, result_message, len(image_attachments)

    def _handle_function_test_report_result(self, result):
        if self._is_closing:
            return

        sent, result_message, image_count = result
        if sent:
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - "
                f"Function test report sent with {image_count} "
                "camera image(s)."
            )
        else:
            self._set_countdown_label_failed(True)
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - "
                f"Function test report could not be sent: {result_message}"
            )

    def _handle_function_test_report_error(self, error):
        if self._is_closing:
            return

        self._set_countdown_label_failed(True)
        self.log_box.append(
            f"{GetTimestampColor.get_timestamp()} - "
            f"Function test report could not be sent: {error}"
        )

    # Start Countdown and Process Logic
    def start_countdown(self, callback, seconds=5):
        if self._is_closing:
            return

        # Stop any existing timer
        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        self.remaining_seconds = seconds
        self._set_countdown_label_style("countdownLabel")
        self.countdown_label.setText(f"Countdown: {self.remaining_seconds}s")
        self._countdown_callback = callback
        if not hasattr(self, 'timer'):  
            self.timer = QTimer(self)
            self.timer.timeout.connect(self.update_countdown)
        self.timer.start(1000)

    def update_countdown(self):
        if self._is_closing:
            return

        self.remaining_seconds -= 1
        if self.remaining_seconds > 0:
            self.countdown_label.setText(f"Countdown: {self.remaining_seconds}s")
        else:
            self.timer.stop()
            cb = getattr(self, '_countdown_callback', None)
            if cb:
                self._set_countdown_label_style("countdownLabelPleaseWait")
                self.countdown_label.setText("Please wait...")
                # Do not clear _countdown_callback here; let the next process set it
                cb()

    # Handle the barcode input and start the test process
    def handle_barcode_input(self, barcode):
        """ Handle the barcode input and start the test process, get barcode from table master_login """
        barcode = self.barcode_input.text().strip()
        if not barcode:
            ViewDialogMessageBox.warning(self, "Input Error", "Please insert barcode!")
            self.barcode_input.clear()
            return
        
        user = self.db_connection.get_user_barcode(barcode)
        if user and user.get("frole") == "operator":
            ActivityLogger.log_login_failed(
                barcode,
                reason="Access Denied (Operator role not permitted for Function Test)",
                user=user,
                role="operator",
                action="FUNCTION TEST UNLOCK FAILED",
            )
            ViewDialogMessageBox.warning(self, "Login Failed", "Access Denied!\n\nPlease contact your Leader.")
            self.barcode_input.clear()

        elif user and user.get("frole") in ["leader", "superadmin", "admin"]:
            self._reset_function_test_report(user)
            self.db_connection.update_last_login(user.get("username"))
            ActivityLogger.log_login_success(
                barcode=barcode,
                user=user,
                role=user.get("frole"),
                message="Access Granted for Function Test",
                action="FUNCTION TEST UNLOCKED",
            )
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} - Barcode: {barcode} - User: {user.get('name')} - Role: {user.get('frole')} - Access Granted for Function Test.")
            dialog = self.sender().parent()
            if isinstance(dialog, QDialog):
                dialog.accept()
                self.start_button.setEnabled(False)
                self.start_button.setText("Starting Test...")
                self.start_button.setStyleSheet("")

                self.status_label.setText("Checking for <b><span style='color:#30364F;'>SOUND</span></b>...")
                user_name = self.logged_in_user.get("name")
                if user_name:
                    self.log_box.append(
                        f"{GetTimestampColor.get_timestamp()} - "
                        "Unlocked function test accessed by: "
                        f"<b><span style='color:#30364F;'>{user_name}</span></b>"
                    )
                else:
                    self.log_box.append(
                        f"{GetTimestampColor.get_timestamp()} - "
                        "Unlocked function test accessed."
                    )
                # self.start_countdown(self.sound_to_speech_start_function_test, seconds=10)
                self.start_countdown(self.checking_database_general, seconds=3)
        else:
            ActivityLogger.log_login_failed(
                barcode,
                reason="Invalid Barcode",
                action="FUNCTION TEST UNLOCK FAILED",
            )
            ViewDialogMessageBox.warning(self, "Login Failed", "Invalid Barcode!\n\nPlease contact your Leader.")
            self.barcode_input.clear()
            
    # =========================================================================
    # AUTOMATICALLY START FUNCTION TEST WHEN SHOW THIS PAGE
    # =========================================================================
    # def showEvent(self, event):
    #     """ START COUNTDOWN FOR FUNCTION TEST AUTOMATICALLY WHEN SHOW THIS PAGE """
    #     super().showEvent(event)
    #     self.start_button.setEnabled(False)
    #     self.start_button.setText("Starting Test...")
    #     self.start_button.setStyleSheet("")

    #     self.status_label.setText("Function test is <b><span style='color:#30364F;'>starting</span></b>...")
    #     user_name = self.logged_in_user.get("name")
    #     if user_name:
    #         self.log_box.append(
    #             f"{GetTimestampColor.get_timestamp()} - "
    #             "Unlocked function test accessed by: "
    #             f"<b><span style='color:#30364F;'>{user_name}</span></b>"
    #         )
    #     else:
    #         self.log_box.append(
    #             f"{GetTimestampColor.get_timestamp()} - "
    #             "Unlocked function test accessed."
    #         )
    #     self.start_countdown(self.sound_to_speech_start_function_test, seconds=3)
        
    def automatically_start_function_test(self):
        self.start_button.setEnabled(False)
        self.start_button.setText("Starting Test...")
        self.start_button.setStyleSheet("")

        self.status_label.setText("Function test is <b><span style='color:#30364F;'>starting</span></b>...")
        user_name = self.logged_in_user.get("name")
        if user_name:
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - "
                "Unlocked function test accessed by: "
                f"<b><span style='color:#30364F;'>{user_name}</span></b>"
            )
        else:
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - "
                "Unlocked function test accessed."
            )
        # self.start_countdown(self.sound_to_speech_start_function_test, seconds=3)
        self.start_countdown(self.checking_database_general, seconds=3)


    # ==========================================================================
    # FLOW FUNCTION TEST
    # ==========================================================================
    """ 
    1. Sound Speech "Function test akan dilakukan, hentikan forklift terlebih dahulu"
    2. Checking database general
    3. Checking database moxa
    4. Checking connection moxa zone
    5. Checking connection moxa forklift A
    6. Checking connection moxa forklift B
    7. Checking rotary zone A
    8. Checking rotary zone B
    9. Checking rotary leader 
    10. Checking seat belt forklift A
    11. Checking rotary forklift A
    12. Checking stopping forklift A
    13. Checking seat belt forklift B
    14. Checking rotary forklift B
    15. Checking stopping forklift B
    16. Checking connection camera [1,.. 8]
    17. Checking internet connection for SMTP
    18. UNLOCKED Function Test (Sound Speech "Function test Finish, forklift dapat beroperasi kembali")
    19. To page main menu
    """
    
    # ==========================================================================
    # Sound Speech "Function test akan dilakukan, hentikan forklift terlebih dahulu"
    # ==========================================================================
    def sound_to_speech_start_function_test(self):
        try:
            pygame.mixer.init()
            pygame.mixer.music.load("inputs/function_test_check.mp3")
            pygame.mixer.music.play()
        except (pygame.error, OSError) as error:
            logging.error("Failed to play function test announcement: %s", error)
            self.status_label.setText(
                "<b><span style='color:#e57373;'>Safety announcement failed to play</span></b>"
            )
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - Checking for SOUND is: "
                f"<span style='color:#e57373;'>FAILED</span> - {error}"
            )
            self.set_progress_failed()
            return False

        self.status_label.setText(
            "Playing <b><span style='color:#30364F;'>safety announcement</span></b>..."
        )
        self.log_box.append(
            f"{GetTimestampColor.get_timestamp()} - Playing function test announcement..."
        )
        self.audio_poll_timer.start()

    def _check_function_test_audio(self):
        try:
            is_playing = pygame.mixer.music.get_busy()
        except pygame.error as error:
            self.audio_poll_timer.stop()
            logging.error("Failed to check function test announcement playback: %s", error)
            self.status_label.setText(
                "<b><span style='color:#e57373;'>Safety announcement playback failed</span></b>"
            )
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - Checking for SOUND is: "
                f"<span style='color:#e57373;'>FAILED</span> - {error}"
            )
            self.set_progress_failed()
            return

        if is_playing:
            return

        self.audio_poll_timer.stop()
        self.status_label.setText("Checking for <b><span style='color:#30364F;'>Database General Connection</span></b>...")
        self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Checking for SOUND is: <span style='color:#28a745;'> OK!</span>")
        self.increment_progress_success()
        self.start_countdown(self.checking_database_general, seconds=3)
      
    def play_function_test_finish_sound(self):
        """Play the finish announcement, then show the finish barcode dialog."""
        try:
            pygame.mixer.init()
            pygame.mixer.music.load("inputs/function_test_finish.mp3")
            pygame.mixer.music.play()
        except (pygame.error, OSError) as error:
            logging.error("Failed to play function test finish announcement: %s", error)
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - Finish announcement: "
                f"<span style='color:#e57373;'>FAILED</span> - {error}"
            )
            self.show_finish_test_dialog()
            return

        self.status_label.setText(
            "Playing <b><span style='color:#30364F;'>finish announcement</span></b>..."
        )
        self.audio_poll_timer_finish.start()

    def _check_function_test_audio_finish(self):
        try:
            is_playing = pygame.mixer.music.get_busy()
        except pygame.error as error:
            logging.error("Failed to check finish announcement playback: %s", error)
            is_playing = False

        if is_playing:
            return

        self.audio_poll_timer_finish.stop()
        self.show_finish_test_dialog()


    # ==========================================================================
    # Checking database general
    # ==========================================================================
    def checking_database_general(self):
        self._start_background_task(
            self.db_connection.check_connection,
            self._handle_database_general_result,
            self._handle_database_general_error,
        )

    def _handle_database_general_result(self, db_check_result):
        if self._is_closing:
            return

        if self.check_result(db_check_result, "Database General Connection"):
            self.status_label.setText("Checking for <b><span style='color:#30364F;'>Database Controller Connection</span></b>...")
            self.start_countdown(self.check_database_moxa_connection, seconds=3)

    def _handle_database_general_error(self, error):
        if self._is_closing:
            return
        logging.error("Main database check failed: %s", error)
        self.check_result(False, "Database General Connection")

    def check_result(self, result, label):
        """Validate a check result and update UI/log on failure."""
        ok = bool(result)
        self._record_function_test_check("main_database", ok)
        if ok:
            self.increment_progress_success()
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Checking for {label} is: <span style='color:#28a745;'> OK!</span>")
            return True

        self.set_progress_failed()
        self.status_label.setText(f"Checking for <b><span style='color:#e57373;'>{label}</span></b>... FAILED")
        self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Checking for {label} is: <span style='color:#e57373;'>FAILED</span>")
        return False
    
    # ==========================================================================
    # Checking database moxa
    # ========================================================================== 
    def check_database_moxa_connection(self):
        self._start_background_task(
            self.db_connection_db_moxa.check_connection_db_moxa,
            self._handle_database_moxa_result,
            self._handle_database_moxa_error,
        )

    def _handle_database_moxa_result(self, db_moxa_check):
        if self._is_closing:
            return
        if self.db_check_result_moxa(db_moxa_check, "Database Controller Connection"):
            self.status_label.setText("Checking for <b><span style='color:#30364F;'>Check Module Controller Zone Connection</span></b>...")
            self.start_countdown(self.check_moxa_zone_connection, seconds=3)

    def _handle_database_moxa_error(self, error):
        if self._is_closing:
            return
        logging.error("Controller database check failed: %s", error)
        self.db_check_result_moxa(False, "Database Controller Connection")
            
    def db_check_result_moxa(self, result, label):
        """Validate a check result and update UI/log on failure."""
        ok = bool(result)
        self._record_function_test_check("database_controller", ok)
        if ok:
            self.increment_progress_success()
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Checking for {label} is: <span style='color:#28a745;'> OK!</span>")
            return True

        self.set_progress_failed()
        self.status_label.setText(f"Checking for <b><span style='color:#e57373;'>{label}</span></b>... FAILED")
        self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Checking for {label} is: <span style='color:#e57373;'>FAILED</span>")
        return False
    
    # ==========================================================================
    # Checking connection moxa zone
    # ========================================================================== 
    def check_moxa_zone_connection(self):
        if self._is_closing:
            return

        # Stop old checker if it exists before creating a new one.
        if self.moxa_zone_check_thread and self.moxa_zone_check_thread.isRunning():
            self.moxa_zone_check_thread.stop()

        self.moxa_zone_check_thread = BackMoxaZoneConnection()
        self.moxa_zone_check_thread.status_changed.connect(self.handle_moxa_zone_check_result)
        self.moxa_zone_check_thread.start()

    def handle_moxa_zone_check_result(self, is_connected):
        if self._is_closing:
            return

        if self.moxa_zone_check_thread and self.moxa_zone_check_thread.isRunning():
            self.moxa_zone_check_thread.stop()

        if is_connected:
            self._record_function_test_check("controller_zone", True)
            self.increment_progress_success()
            self.status_label.setText("Checking for <b><span style='color:#30364F;'>Module Controller Forklift A Connection</span></b>...")
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Module Controller Zone Connection: <b><span style='color:#28a745;'>OK!</span></b>")
            self.start_countdown(self.check_moxa_forklift_A_connection, seconds=3)
        else:
            self._record_function_test_check("controller_zone", False)
            self.set_progress_failed()
            self.status_label.setText("Checking for <b><span style='color:#e57373;'>Module Controller Zone Connection FAILED</span></b>")
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Module Controller Zone Connection: <b><span style='color:#e57373;'>FAILED!, Please Check Network or Module Devices</span></b>")
        
    # ==========================================================================
    # Checking connection moxa forklift A
    # ========================================================================== 
    def check_moxa_forklift_A_connection(self):
        if self._is_closing:
            return
 
        if self.moxa_forklift_A_check_thread and self.moxa_forklift_A_check_thread.isRunning():
            self.moxa_forklift_A_check_thread.stop()
            
        self.moxa_forklift_A_check_thread = BackMoxaForkliftAConnection()
        self.moxa_forklift_A_check_thread.status_changed.connect(self.handle_moxa_forklift_A_check_result)
        self.moxa_forklift_A_check_thread.start()

    def handle_moxa_forklift_A_check_result(self, is_connected):
        if self._is_closing:
            return

        if self.moxa_forklift_A_check_thread and self.moxa_forklift_A_check_thread.isRunning():
            self.moxa_forklift_A_check_thread.stop()

        if is_connected:
            self._record_function_test_check("controller_forklift_a", True)
            self.increment_progress_success()
            self.status_label.setText("Checking for <b><span style='color:#30364F;'>Module Controller Forklift B Connection</span></b>...")
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Module Controller Forklift A Connection: <b><span style='color:#28a745;'>OK!</span></b>")
            self.start_countdown(self.check_moxa_forklift_B_connection, seconds=3)
        else:
            self._record_function_test_check("controller_forklift_a", False)
            self.set_progress_failed()
            self.status_label.setText("Checking for <b><span style='color:#e57373;'>Module Controller Forklift A Connection FAILED</span></b>")
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Module Controller Forklift A Connection: <b><span style='color:#e57373;'>FAILED!, Please Check Router or Module Devices</span></b>")

    # ==========================================================================
    # Checking connection moxa forklift B
    # ==========================================================================
    def check_moxa_forklift_B_connection(self):
        if self._is_closing:
            return

        if self.moxa_forklift_B_check_thread and self.moxa_forklift_B_check_thread.isRunning():
            self.moxa_forklift_B_check_thread.stop()

        self.moxa_forklift_B_check_thread = BackMoxaForkliftBConnection()
        self.moxa_forklift_B_check_thread.status_changed.connect(self.handle_moxa_forklift_B_check_result)
        self.moxa_forklift_B_check_thread.start()
        
    def handle_moxa_forklift_B_check_result(self, is_connected):
        if self._is_closing:
            return

        if self.moxa_forklift_B_check_thread and self.moxa_forklift_B_check_thread.isRunning():
            self.moxa_forklift_B_check_thread.stop()

        if is_connected:
            self._record_function_test_check("controller_forklift_b", True)
            self.increment_progress_success()
            self.status_label.setText("Checking for <b><span style='color:#30364F;'>Rotary Zone</span></b>...")
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Module Controller Forklift B Connection: <b><span style='color:#28a745;'>OK!</span></b>")
            self.start_countdown(self.check_rotary_zone_A, seconds=3)
        else:
            self._record_function_test_check("controller_forklift_b", False)
            self.set_progress_failed()
            self.status_label.setText("Checking for <b><span style='color:#e57373;'>Module Controller Forklift B Connection FAILED</span></b>")
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Module Controller Forklift B Connection: <b><span style='color:#e57373;'>FAILED!, Please Check Router or Module Devices</span></b>")

    def _check_rotary_output(
        self, status_key, update_query, feedback_query, device_fid, label,
        success_message, next_label, next_check, seconds=3
    ):
        self._start_background_task(
            lambda: self._execute_rotary_check_queries(
                update_query, feedback_query, device_fid
            ),
            lambda result: self._handle_rotary_output_result(
                status_key,
                label,
                success_message,
                next_label,
                next_check,
                seconds,
                result,
            ),
            lambda error: self._handle_rotary_output_error(
                status_key,
                label,
                success_message,
                next_label,
                next_check,
                seconds,
                error,
            ),
        )

    def _execute_rotary_check_queries(self, update_query, feedback_query, device_fid):
        update_result = self.db_connection_moxa.execute_query_with_params(update_query, (device_fid,))
        feedback_result = (
            self.db_connection_moxa.execute_query_with_params(feedback_query, (device_fid,))
            if update_result is not None
            else None
        )
        return update_result, feedback_result

    def _handle_rotary_output_result(
        self,
        status_key,
        label,
        success_message,
        next_label,
        next_check,
        seconds,
        query_results,
    ):
        if self._is_closing:
            return

        _, feedback_result = query_results or (None, None)
        succeeded = bool(feedback_result) and (
            feedback_result[0][0] != "CONNECTION_ERROR"
        )
        self._record_function_test_check(status_key, succeeded)

        if succeeded:
            self.increment_progress_success()
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - {success_message}: "
                "<b><span style='color:#28a745;'>OK!</span></b>"
            )
            self.status_label.setText(
                f"Checking for <b><span style='color:#30364F;'>"
                f"{next_label}</span></b>..."
            )
            self.start_countdown(next_check, seconds=seconds)
            return

        self.set_progress_failed()
        self.status_label.setText(
            f"Checking for <b><span style='color:#e57373;'>"
            f"{label} FAILED</span></b>"
        )
        self.log_box.append(
            f"{GetTimestampColor.get_timestamp()} - Checking {label}: "
            "<b><span style='color:#e57373;'>NOT OK!, please check "
            "network or module devices</span></b>"
        )

    def _handle_rotary_output_error(
        self,
        status_key,
        label,
        success_message,
        next_label,
        next_check,
        seconds,
        error,
    ):
        logging.error("Rotary check failed for %s: %s", label, error)
        self._handle_rotary_output_result(
            status_key,
            label,
            success_message,
            next_label,
            next_check,
            seconds,
            None,
        )

    # ==========================================================================
    # Checking rotary zone A
    # ==========================================================================
    def check_rotary_zone_A(self):
        self._check_rotary_output(
            "rotary_zone_a",
            f"UPDATE {get_table_config('table_moxa_output_zone')} SET FBIT_STATUS = 1 WHERE FID = ?",
            f"SELECT FSTATUS_FEEDBACK FROM {get_table_config('table_moxa_output_zone')} WHERE FID = ?",
            get_table_config("fid_rotary_zone"),
            "Rotary Zone A", "Rotary Zone A is Active", "Rotary Leader",
            self.check_rotary_leader,
        )

    # ==========================================================================
    # Checking rotary Leader
    # ==========================================================================
    def check_rotary_leader(self):
        self._check_rotary_output(
            "rotary_leader",
            f"UPDATE {get_table_config('table_moxa_output_zone')} SET FBIT_STATUS = 1 WHERE FID = ?",
            f"SELECT FSTATUS_FEEDBACK FROM {get_table_config('table_moxa_output_zone')} WHERE FID = ?",
            get_table_config("fid_rotary_leader"),
            "Rotary Leader", "Rotary Leader is Active", "Seat Belt Forklift A",
            # self.check_seat_belt_flt_A,
            self.check_rotary_forklift_A,
        )

    # ==========================================================================
    # Checking seat belt forklift A
    # ==========================================================================
    def check_seat_belt_flt_A(self):
        query = f"SELECT FSIGNAL FROM {get_table_config('table_signal')} WHERE FID = ?"
        device_fid = get_table_config("fid_signal_seatbelt_flt_A")
        self._start_background_task(
            lambda: self.db_connection.execute_query(query, (device_fid,)),
            lambda result: self._handle_seat_belt_result("A", result),
            lambda error: self._handle_seat_belt_result("A", None, error),
        )

    def _handle_seat_belt_result(self, forklift, result, error=None):
        if self._is_closing:
            return

        check_label = f"Seat Belt Forklift {forklift}"
        check_key = f"seatbelt_forklift_{forklift.lower()}"
        next_check = (
            self.check_rotary_forklift_A
            if forklift == "A"
            else self.check_rotary_forklift_B
        )
        seat_belt_ok = False
        if result:
            reg_value = result[0][0]
            try:
                seat_belt_ok = int(reg_value) == 1
            except (TypeError, ValueError):
                seat_belt_ok = str(reg_value).strip().lower() in ["1", "true", "active", "on", "yes"]

            if seat_belt_ok:
                self.log_box.append(
                    f"{GetTimestampColor.get_timestamp()} - Checking "
                    f"{check_label}: <b><span style='color:#28a745;'>OK!</span></b>"
                )
            else:
                self.set_progress_failed()
                self.log_box.append(
                    f"{GetTimestampColor.get_timestamp()} - Checking "
                    f"{check_label}: <b><span style='color:#e57373;'>"
                    "NOT OK!</span>The driver has not fastened their seatbelt</b>"
                )
        else:
            self.set_progress_failed()
            detail = f" - {error}" if error else ""
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - Checking "
                f"{check_label}: <b><span style='color:#ffc107;'>"
                f"NO DATA</span></b>{detail}"
            )

        if seat_belt_ok:
            self.increment_progress_success()
            self.status_label.setText(
                f"Checking for <b><span style='color:#30364F;'>"
                f"Rotary Forklift {forklift}</span></b>..."
            )
            self.start_countdown(next_check, seconds=3)
        else:
            self.set_progress_failed()
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - Checking "
                f"{check_label}: <b><span style='color:#e57373;'>FAILED!, "
                "The driver has not fastened their seatbelt</span></b>"
            )
        self._record_function_test_check(check_key, seat_belt_ok)
    
    
    # ==========================================================================
    # Checking rotary forklift A
    # ==========================================================================
    def check_rotary_forklift_A(self):
        self._check_rotary_output(
            "rotary_forklift_a",
            f"UPDATE {get_table_config('table_moxa_output_flt_A')} SET FBIT_STATUS = 1 WHERE FID = ?",
            f"SELECT FSTATUS_FEEDBACK FROM {get_table_config('table_moxa_output_flt_A')} WHERE FID = ?",
            get_table_config("fid_rotary_flt_A"),
            "Rotary Forklift A", "Rotary Forklift A is Active",
            "Rotary Stopping Forklift A", self.check_stopping_forklift_A, seconds=10,
        )
    
    # ==========================================================================
    # Checking Stopping forklift A
    # ==========================================================================
    def check_stopping_forklift_A(self):
        self._check_rotary_output(
            "stopping_forklift_a",
            f"UPDATE {get_table_config('table_moxa_output_flt_A')} SET FBIT_STATUS = 1 WHERE FID = ?",
            f"SELECT FSTATUS_FEEDBACK FROM {get_table_config('table_moxa_output_flt_A')} WHERE FID = ?",
            get_table_config("fid_stopping_flt_A"),
            "Stopping Forklift A", "Stopping Forklift A is Active",
            # "Seat Belt Forklift B", self.check_seat_belt_flt_B,
            "Rotary Forklift B", self.check_rotary_forklift_B,
        )
    
    # ==========================================================================
    # Checking seat belt forklift B
    # ==========================================================================
    def check_seat_belt_flt_B(self):
        query = f"SELECT FSIGNAL FROM {get_table_config('table_signal')} WHERE FID = ?"
        device_fid = get_table_config("fid_signal_seatbelt_flt_B")
        self._start_background_task(
            lambda: self.db_connection.execute_query(query, (device_fid,)),
            lambda result: self._handle_seat_belt_result("B", result),
            lambda error: self._handle_seat_belt_result("B", None, error),
        )

    # ==========================================================================
    # Checking rotary forklift B
    # ==========================================================================
    def check_rotary_forklift_B(self):
        self._check_rotary_output(
            "rotary_forklift_b",
            f"UPDATE {get_table_config('table_moxa_output_flt_B')} SET FBIT_STATUS = 1 WHERE FID = ?",
            f"SELECT FSTATUS_FEEDBACK FROM {get_table_config('table_moxa_output_flt_B')} WHERE FID = ?",
            get_table_config("fid_rotary_flt_B"),
            "Rotary Forklift B", "Rotary Forklift B is Active",
            "Rotary Stopping Forklift B", self.check_stopping_forklift_B,
            seconds=10,
        )
    
    # ==========================================================================
    # Checking Stopping forklift B
    # ==========================================================================
    def check_stopping_forklift_B(self):
        self._check_rotary_output(
            "stopping_forklift_b",
            f"UPDATE {get_table_config('table_moxa_output_flt_B')} SET FBIT_STATUS = 1 WHERE FID = ?",
            f"SELECT FSTATUS_FEEDBACK FROM {get_table_config('table_moxa_output_flt_B')} WHERE FID = ?",
            get_table_config("fid_stopping_flt_B"),
            "Stopping Forklift B", "Stopping Forklift B is Active",
            "Connection Camera", self.check_camera_connection,
        )
    

    # ==========================================================================
    # Checking connection camera [1,.. 8]
    # ==========================================================================
    def check_camera_connection(self):
        self._set_countdown_label_style("countdownLabelPleaseWait")
        self.countdown_label.setText("Please wait...")
        self.countdown_label.repaint()
        camera_ips = self.load_camera_config()
        self.camera_ips = camera_ips

        if not camera_ips:
            self.log_box.append(f"{GetTimestampColor.get_timestamp()} - No camera IPs found in configuration.")
            self.status_label.setText("Checking for <b><span style='color:#e57373;'>Camera Connection FAILED</span></b>")
            self.set_progress_failed()
            self._record_function_test_check("cameras", False)
            return

        self.status_label.setText(
            "Checking for <b><span style='color:#30364F;'>IP Camera Connection</span></b>..."
        )
        self._start_background_task(
            lambda: self._ping_camera_sources(camera_ips),
            self._handle_camera_check_result,
            self._handle_camera_check_error,
        )

    def _ping_camera_sources(self, camera_ips):
        results = []
        for camera_ip in camera_ips:
            camera_connected = self.ping_camera(camera_ip)
            results.append((camera_ip, camera_connected))
            if not camera_connected:
                break
        return results

    def _handle_camera_check_result(self, results):
        if self._is_closing:
            return

        for camera_ip, camera_connected in results:
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - Checking for "
                f"Camera Connection ({camera_ip})..."
            )
            if camera_connected:
                self.increment_progress_success()
                self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Camera {camera_ip} Connection: <b><span style='color:#28a745;'>OK!</span></b>")
            else:
                self.set_progress_failed()
                self.status_label.setText(f"Checking for <b><span style='color:#e57373;'>Camera Connection ({camera_ip}) FAILED</span></b>")
                self.log_box.append(f"{GetTimestampColor.get_timestamp()} - Camera {camera_ip} Connection: <b><span style='color:#e57373;'>NOT OK!</span></b>")
                self._record_function_test_check("cameras", False)
                return

        self._record_function_test_check("cameras", True)
        self.status_label.setText(
            "Checking for <b><span style='color:#30364F;'>SMTP Connection</span></b>..."
        )
        # self.start_countdown(self.check_internet_connection_smtp, seconds=3)
        self.start_countdown(self.finish_test, seconds=3)

    def _handle_camera_check_error(self, error):
        if self._is_closing:
            return

        logging.error("Camera connection check failed: %s", error)
        self.status_label.setText(
            "Checking for <b><span style='color:#e57373;'>"
            "Camera Connection FAILED</span></b>"
        )
        self.log_box.append(
            f"{GetTimestampColor.get_timestamp()} - Camera connection check "
            f"failed: {error}"
        )
        self.set_progress_failed()
        self._record_function_test_check("cameras", False)

    def load_camera_sources(self):
        """Load configured camera sources in camera-number order."""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "configs",
            "config_camera.json",
        )
        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config = json.load(config_file)
        except (OSError, json.JSONDecodeError) as error:
            logging.error("Failed to load camera config: %s", error)
            return []

        if not isinstance(config, dict):
            logging.error("Camera config must contain a JSON object.")
            return []

        camera_sources = []
        for key, source in config.items():
            key_parts = str(key).strip().lower().split("_", 1)
            if len(key_parts) != 2 or key_parts[0] != "camera":
                continue
            try:
                camera_index = int(key_parts[1])
            except ValueError:
                continue

            if source is None:
                camera_sources.append((camera_index, None))
            elif isinstance(source, str):
                camera_sources.append((camera_index, source.strip() or None))

        return sorted(camera_sources, key=lambda camera: camera[0])

    def load_camera_config(self):
        """Return configured camera IPs/hosts for legacy ping checks."""
        camera_ips = []
        for _, source in self.load_camera_sources():
            if self._is_video_source(source):
                continue
            camera_ip = self.extract_camera_ip(source)
            if camera_ip:
                camera_ips.append(camera_ip)
        return camera_ips

    @staticmethod
    def _is_video_source(source):
        if not isinstance(source, str):
            return False
        return os.path.splitext(source.strip())[1].lower() in {
            ".mp4", ".avi", ".mov", ".mkv", ".wmv",
        }

    @staticmethod
    def _resolve_camera_video_path(source):
        if not ViewFunctionTest._is_video_source(source):
            return None

        video_path = os.path.expanduser(source.strip())
        if not os.path.isabs(video_path):
            video_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                video_path,
            )
        return os.path.abspath(video_path)

    def _capture_function_test_images(self):
        camera_sources = self.load_camera_sources()
        fallback_video = next(
            (
                self._resolve_camera_video_path(source)
                for _, source in camera_sources
                if self._is_video_source(source)
                and os.path.isfile(self._resolve_camera_video_path(source))
            ),
            None,
        )

        image_attachments = []
        for camera_index, source in camera_sources:
            frame = self.capture_camera_image(source, fallback_video)
            if frame is None:
                logging.warning(
                    "Could not capture a function-test image for camera %s.",
                    camera_index,
                )
                continue

            encoded, image = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 85],
            )
            if not encoded:
                logging.error(
                    "Could not encode a function-test image for camera %s.",
                    camera_index,
                )
                continue

            image_attachments.append(
                (f"function_test_camera_{camera_index}.jpg", image.tobytes())
            )

        if not image_attachments:
            logging.warning(
                "No function-test camera images were captured from camera config."
            )
        return image_attachments

    def extract_camera_ip(self, camera_source):
        """Extract camera host/IP from plain IP or RTSP URL value."""
        if camera_source is None:
            return None

        value = str(camera_source).strip()
        if not value:
            return None

        if "://" in value:
            parsed = urlparse(value)
            return parsed.hostname

        # Support plain IP/hostname with optional port, e.g. 192.168.1.2:554
        if ":" in value:
            return value.split(":", 1)[0].strip()

        return value
        
    def ping_camera(self, ip):
        """Ping a camera IP to check connectivity."""
        try:
            target_ip = str(ip).strip()
            if not target_ip:
                return False

            response = subprocess.run(
                ["ping", "-n", "1", "-w", "1000", target_ip],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return response.returncode == 0
        except Exception as e:
            logging.error(f"Error pinging camera {ip}: {e}")
            
            return False
        
    def capture_camera_image(self, source, fallback_video=None):
        """Capture one frame from a configured stream or MP4 fallback."""
        target = source.strip() if isinstance(source, str) else ""
        video_path = self._resolve_camera_video_path(target)
        if video_path is not None:
            if not os.path.isfile(video_path):
                logging.error("Configured camera video does not exist.")
                return None
            capture_target = video_path
            is_video_file = True
        elif target:
            capture_target = (
                target
                if "://" in target
                else f"rtsp://{target}/stream"
            )
            is_video_file = False
        else:
            capture_target = fallback_video
            is_video_file = True

        if not capture_target:
            logging.warning(
                "No camera source or configured MP4 fallback is available."
            )
            return None

        cap = None
        try:
            cap = cv2.VideoCapture(capture_target)
            if not cap.isOpened():
                logging.error("Failed to open configured camera source.")
                return None

            if is_video_file:
                cap.set(cv2.CAP_PROP_POS_MSEC, 1000)
            ret, frame = cap.read()
            if not ret:
                if is_video_file:
                    cap.set(cv2.CAP_PROP_POS_MSEC, 0)
                    ret, frame = cap.read()
                if not ret:
                    logging.error("Failed to capture frame from camera source.")
                    return None
            return frame
        except (cv2.error, OSError, TypeError, ValueError) as error:
            logging.error("Error capturing image from camera source: %s", error)
            return None
        finally:
            if cap is not None:
                cap.release()

    # ==========================================================================
    # Checking internet connection for SMTP
    # ==========================================================================
    def check_internet_connection_smtp(self):
        """Validate internet access, SMTP credentials, sender, and receiver."""
        self._start_background_task(
            lambda: BackSMTP().test_connection(),
            self._handle_smtp_check_result,
            self._handle_smtp_check_error,
        )

    def _handle_smtp_check_result(self, result):
        if self._is_closing:
            return

        is_valid, message = result
        self._finish_smtp_check(is_valid, message)

    def _handle_smtp_check_error(self, error):
        if self._is_closing:
            return

        logging.error("SMTP connection check failed: %s", error)
        self._finish_smtp_check(False, f"SMTP connection check failed: {error}")

    def _finish_smtp_check(self, is_valid, message):
        if not is_valid:
            self._record_function_test_check("internet", False)
            self.set_progress_failed()
            self.status_label.setText(
                "Checking for <b><span style='color:#e57373;'>SMTP Connection</span></b>... FAILED"
            )
            self.log_box.append(
                f"{GetTimestampColor.get_timestamp()} - SMTP connection: "
                f"<span style='color:#e57373;'>FAILED</span> - {message}"
            )
            return False

        self._record_function_test_check("internet", True)
        self.increment_progress_success()
        self.log_box.append(
            f"{GetTimestampColor.get_timestamp()} - SMTP connection: "
            f"<span style='color:#28a745;'>OK!</span> - {message}"
        )
        self.status_label.setText(
            "<b><span style='color:#28a745;'>SMTP Connection OK</span></b>"
        )
        self.start_countdown(self.finish_test, seconds=3)
        return True
        
    
    # FINISH TEST
    def finish_test(self):
        self.log_box.append(f"{GetTimestampColor.get_timestamp()} - <b><span style='color:#28a745;'>Function Test Finished Successfully!</span></b>")
        self.play_function_test_finish_sound()


    def show_finish_test_dialog(self):
        """Ask an authorized user to scan a barcode before finishing the test."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Input Barcode for Finish Test")
        dialog.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        dialog.setObjectName("finishTestCard")
        dialog.setMinimumSize(420, 220)
        dialog.resize(640, 320)
        dialog.setModal(True)
        dialog.setStyleSheet("""
            QDialog#finishTestCard {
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

        title_label = QLabel("Finish Function Test")
        title_label.setObjectName("formTitle")
        hint_label = QLabel("Scan or enter an authorized barcode to continue.")
        hint_label.setObjectName("formHint")
        hint_label.setWordWrap(True)
        layout.addWidget(title_label)
        layout.addWidget(hint_label)

        self.barcode_input_finish_test = QLineEdit()
        self.barcode_input_finish_test.setObjectName("barcodeInput")
        self.barcode_input_finish_test.setEchoMode(QLineEdit.Password)
        self.barcode_input_finish_test.setPlaceholderText("Scan or enter barcode")
        self.barcode_input_finish_test.setMaxLength(128)
        self.barcode_input_finish_test.setAccessibleName("Barcode")
        self.barcode_input_finish_test.setClearButtonEnabled(True)
        toggle_barcode_action = self.barcode_input_finish_test.addAction(
            self._finish_test_eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_barcode_action.setToolTip("Show barcode")
        toggle_barcode_action.triggered.connect(
            lambda: self._toggle_finish_test_barcode(
                toggle_barcode_action
            )
        )
        layout.addWidget(self.barcode_input_finish_test)

        self.finish_test_validation_message = QLabel()
        self.finish_test_validation_message.setObjectName("validationMessage")
        self.finish_test_validation_message.setWordWrap(True)
        layout.addWidget(self.finish_test_validation_message)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(12)
        ok_button = QPushButton("OK")
        ok_button.setObjectName("loginButton")
        exit_button = QPushButton("Exit")
        exit_button.setObjectName("exitButton")
        ok_button.setCursor(QCursor(Qt.PointingHandCursor))
        exit_button.setCursor(QCursor(Qt.PointingHandCursor))
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(exit_button)
        layout.addLayout(buttons_layout)

        dialog.setLayout(layout)
        self.finish_test_dialog = dialog
        exit_button.clicked.connect(self.exit_function_test)
        submit_barcode = lambda: self.update_signal_to_zero(
            self.barcode_input_finish_test.text().strip()
        )
        self.barcode_input_finish_test.returnPressed.connect(submit_barcode)
        ok_button.clicked.connect(submit_barcode)
        dialog.resize(460, dialog.sizeHint().height())
        self.barcode_input_finish_test.setFocus()
        dialog.exec_()
        self.finish_test_dialog = None

        authorized_user = self._authorized_user_to_open_main
        self._authorized_user_to_open_main = None
        if authorized_user is not None:
            self.main_window_show(authorized_user)
            self._perform_exit_cleanup()
            self.close()

    @staticmethod
    def _finish_test_eye_icon(visible):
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

    def _toggle_finish_test_barcode(self, toggle_action):
        show = self.barcode_input_finish_test.echoMode() == QLineEdit.Password
        self.barcode_input_finish_test.setEchoMode(
            QLineEdit.Normal if show else QLineEdit.Password
        )
        toggle_action.setIcon(self._finish_test_eye_icon(show))
        toggle_action.setToolTip("Hide barcode" if show else "Show barcode")

    def update_signal_to_zero(self, barcode):
        """ Update zero signal to back_update_to_zero.update_output_to_zero """
        barcode = self.barcode_input_finish_test.text().strip()
        if not barcode:
            # ViewDialogMessageBox.warning(self, "Input Error", "Please insert barcode!")
            self.barcode_input_finish_test.clear()
            return
        
        user = self.db_connection.get_user_barcode(barcode)
        # if user and user.get("frole") == "operator":
        #     ActivityLogger.log_login_failed(
        #         barcode,
        #         reason="Access Denied (Operator role not permitted)",
        #         user=user,
        #         role="operator",
        #         action="FINISH TEST AUTH FAILED",
        #     )
        #     ViewDialogMessageBox.warning(self, "Login Failed", "Access Denied!\n\nPlease contact your Leader.")
        #     self.barcode_input_finish_test.clear()

        if user and user.get("frole") in ["leader", "admin", "operator"]:
            self.db_connection.update_last_login(user.get("username"))
            ActivityLogger.log_login_success(
                barcode=barcode,
                user=user,
                role=user.get("frole"),
                message="Access Granted for Update Signal to Zero and Open Main Window",
                action="FINISH TEST AUTH SUCCESS",
            )
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} - Barcode: {barcode} - User: {user.get('name')} - Role: {user.get('frole')} - Access Granted for Update Signal to Zero.")
            dialog = getattr(self, "finish_test_dialog", None)
            if isinstance(dialog, QDialog):
                self.back_update_to_zero.update_output_to_zero()
                self._authorized_user_to_open_main = user
                dialog.accept()

        else:
            ActivityLogger.log_login_failed(
                barcode,
                reason="Invalid Barcode",
                action="FINISH TEST AUTH FAILED",
            )
            ViewDialogMessageBox.warning(self, "Login Failed", "Invalid Barcode!\n\nPlease contact your Leader.")
            self.barcode_input_finish_test.clear()

    def _perform_exit_cleanup(self):
        """Stop active timers/threads before closing view."""
        if self._is_closing:
            return
        self._is_closing = True

        if hasattr(self, 'timer') and self.timer.isActive():
            self.timer.stop()
        self.clock_thread.stop()
        if self.audio_poll_timer.isActive():
            self.audio_poll_timer.stop()
        if self.audio_poll_timer_finish.isActive():
            self.audio_poll_timer_finish.stop()
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
        if self.moxa_zone_check_thread and self.moxa_zone_check_thread.isRunning():
            self.moxa_zone_check_thread.stop()
            
        if self.moxa_forklift_A_check_thread and self.moxa_forklift_A_check_thread.isRunning():
            self.moxa_forklift_A_check_thread.stop()
            
        if self.moxa_forklift_B_check_thread and self.moxa_forklift_B_check_thread.isRunning():
            self.moxa_forklift_B_check_thread.stop()

        for worker in list(self._background_task_threads):
            if worker.isRunning():
                worker.requestInterruption()
                worker.wait()

    def closeEvent(self, event):
        self._perform_exit_cleanup()
        event.accept()
        super().closeEvent(event)

    # closeevent
    def exit_function_test(self):
        """Handle Exit button click with confirmation dialog."""
        reply = ViewDialogMessageBox.question(
            "Exit Confirmation",
            "Are you sure you want to exit?",
            self,
        )
        if reply == ViewDialogMessageBox.Yes:
            self._perform_exit_cleanup()
            self.back_update_to_zero.update_output_to_zero()
            self.close()

    # Show the main window after finishing the function test
    def main_window_show(self, logged_in_user=None):
        """ Show the main window after finishing the function test. """
        self.main_window = ViewMainWindow(logged_in_user=logged_in_user)
        self.main_window.showFullScreen()