from functools import wraps

from imports import *

from views.view_main_zone import ViewMainZone
from views.view_dialog_database_setting import ViewDialogDatabaseSetting
from views.view_dialog_database_moxa_setting import ViewDialogDatabaseMoxaSetting
from views.view_dialog_setting_config_tables import ViewDialogSettingConfigTables
from views.view_dialog_setting_config_signals import ViewDialogSettingConfigSignals
from views.view_dialog_camera_setting import ViewDialogCameraSetting
from views.view_dialog_compress_images_setting import ViewDialogCompressImagesSetting
from views.view_dialog_compress_videos_setting import ViewDialogCompressVideosSetting
from views.view_dialog_thickness_setting import ViewDialogThicknessSetting
from views.view_dialog_directory_history import ViewDialogDirectoryHistory
from views.view_dialog_shift_schedule import ViewDialogShiftSetting
from views.view_dialog_model_setting import ViewDialogModelSetting
# from views.view_dialog_set_coordinates import ViewDialogSetCoordinates
from views.view_dialog_coordinates import ViewDialogCoordinates
from views.view_dialog_view_record import ViewDialogViewRecord
from views.view_dialog_about import ViewDialogAbout
from views.view_dialog_logs import ViewDialogLogs
from views.view_dialog_camera_loss_connection import ViewDialogCameraLossConnection
from views.view_dialog_violation import AutoRefreshThread, ViewDialogViolation
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_mode_theme import ThemeManager, ThemeModeIcon, ThemeSwitch
from views.view_dialog_notification import ViewDialogNotification
from views.view_dialog_email_setting import ViewDialogEmailSetting
from views.view_dialog_register_forklifts import ViewDialogRegisterForklifts
from views.view_dialog_registered_users import ViewDialogRegisteredUsers
from views.view_dialog_barcode_auth import ViewDialogBarcodeSettings, ViewDialogBarcodeUserManagement

from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_database_connection_moxa import BackConnectionDatabaseMoxa
from backend.back_status_signals import BackStatusSignals
from backend.back_moxa_forklift_A_connection import BackMoxaForkliftAConnection
from backend.back_moxa_forklift_B_connection import BackMoxaForkliftBConnection
from backend.back_moxa_zone_connection import BackMoxaZoneConnection
from backend.back_update_to_zero import BackUpdatetoZero
from backend.back_camera_connection_status import BackCameraConnectionStatus
from backend.back_check_connection_internet import BackCheckConnectionInternet
from backend.back_data_violation import BackDataViolation
from backend.back_media_compression import load_image_settings, load_video_settings

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_ICON_PATH = os.path.join(PROJECT_ROOT, "assets", "icons", "icon.ico")


def require_settings_authorization(method):
    @wraps(method)
    def authorized(self):
        authorization = ViewDialogBarcodeSettings(self)
        if authorization.exec_() == QDialog.Accepted:
            return method(self)
    return authorized


class MainWindowClockThread(QThread):
    time_updated = pyqtSignal(str)

    def run(self):
        while not self.isInterruptionRequested():
            self.time_updated.emit(datetime.now().strftime("%H:%M:%S"))
            self.msleep(1000)

    def stop(self):
        if self.isRunning():
            self.requestInterruption()
            self.wait()


class NeuralNetworkHeader(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = 0.0
        self._is_dark_theme = True
        self._border_color = QColor("#354B65")
        self._layers = (3, 5, 6, 5, 3)
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._animate)
        self._timer.start()

    def set_theme(self, is_dark):
        self._is_dark_theme = bool(is_dark)
        self._border_color = QColor(
            "#354B65" if self._is_dark_theme else "#D2DCE8"
        )
        self.update()

    def _animate(self):
        self._phase += 0.04
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setClipRect(event.rect())

        bounds = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(bounds, 12, 12)
        painter.setClipPath(path)

        background = QLinearGradient(bounds.topLeft(), bounds.bottomRight())
        if self._is_dark_theme:
            background.setColorAt(0, QColor("#111A2E"))
            background.setColorAt(1, QColor("#202C45"))
        else:
            background.setColorAt(0, QColor("#F8FBFF"))
            background.setColorAt(1, QColor("#DCE8F5"))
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

        border_path = QPainterPath()
        border_path.addRoundedRect(bounds.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(self._border_color, 1))
        painter.drawPath(border_path)

class FlowLayout(QLayout):
    def __init__(self, parent=None, spacing=5):
        super().__init__(parent)
        self.item_list = []
        self.setContentsMargins(5, 5, 5, 5)
        self.setSpacing(spacing)

    def addItem(self, item):
        self.item_list.append(item)

    def count(self):
        return len(self.item_list)

    def itemAt(self, index):
        if 0 <= index < len(self.item_list):
            return self.item_list[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self.item_list):
            return self.item_list.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientations()

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._layout_items(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._layout_items(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self.item_list:
            size = size.expandedTo(item.minimumSize())
        left, top, right, bottom = self.getContentsMargins()
        return size + QSize(left + right, top + bottom)

    def _layout_items(self, rect, test_only):
        left, top, right, bottom = self.getContentsMargins()
        area = rect.adjusted(left, top, -right, -bottom)
        x = area.x()
        y = area.y()
        row_height = 0
        horizontal_spacing = self.spacing()
        vertical_spacing = self.spacing()

        for item in self.item_list:
            item_size = item.sizeHint()
            next_x = x + item_size.width() + horizontal_spacing
            if next_x - horizontal_spacing > area.right() + 1 and row_height > 0:
                x = area.x()
                y += row_height + vertical_spacing
                next_x = x + item_size.width() + horizontal_spacing
                row_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item_size))

            x = next_x
            row_height = max(row_height, item_size.height())

        return y + row_height - rect.y() + bottom


class ViewMainWindow(QWidget):
    def __init__(self, parent=None, logged_in_user=None):
        super().__init__(parent)
        self.setWindowTitle("AI Camera Safety Forklift - BUS AC AREA")
        app_icon = QIcon(APP_ICON_PATH)
        self.setWindowIcon(app_icon)
        app = QApplication.instance()
        if app is not None:
            app.setWindowIcon(app_icon)
        self.resize(1360, 850)
        self.setMinimumSize(680, 560)
        self.logged_in_user = logged_in_user or {}
        self._is_dark_theme = True
        self.theme_manager = ThemeManager(
            QApplication.instance(), self._is_dark_theme
        )

        self.db_connection_worker = None
        self.db_connection_moxa_worker = None
        self.moxa_forklift_connection_worker = None
        self.moxa_forklift_B_connection_worker = None
        self.moxa_zone_connection_worker = None
        self.camera_connection_worker = None
        self.internet_connection_worker = None
        self.back_status_signals = None
        self._workers_stopped = False
        self._configuration_refresh_failed = False
        self.camera_loss_dialog = None
        self.violation_dialog = None
        self.record_dialog = None
        self.zone_views = ()
        self.notification_manager = ViewDialogNotification(parent=self)
        self._last_notified_status = None
        self._last_notified_offline_count = None
        self._last_notified_offline_systems = ()
        self._notification_reopen_timer = QTimer(self)
        self._notification_reopen_timer.setSingleShot(True)
        self._notification_reopen_timer.setInterval(1000)
        self._notification_reopen_timer.timeout.connect(
            self._refresh_status_summary
        )
        self.notification_manager.close_button.clicked.connect(
            self._schedule_notification_reopen
        )

        # update signal to zero
        self.back_update_to_zero = BackUpdatetoZero()
        self.back_update_output_to_zero = BackUpdatetoZero()

        self.initUI()

        self.clock_thread = MainWindowClockThread(self)
        self.clock_thread.time_updated.connect(self.time_label.setText)
        self.clock_thread.start()

        # Checking database general connection status in a separate thread
        self.db_connection_worker = BackConnectionDatabase(interval=1000)
        self.db_connection_worker.start()

        # Checking database moxa connection status in a separate thread
        self.db_connection_moxa_worker = BackConnectionDatabaseMoxa(interval=1000)
        self.db_connection_moxa_worker.start()

        # Checking Moxa Forklift connection status in a separate thread
        self.moxa_forklift_connection_worker = BackMoxaForkliftAConnection(interval=1000)
        self.moxa_forklift_connection_worker.start()

        self.moxa_forklift_B_connection_worker = BackMoxaForkliftBConnection(interval=1000)
        self.moxa_forklift_B_connection_worker.start()

        self.moxa_zone_connection_worker = BackMoxaZoneConnection(interval=1000)
        self.moxa_zone_connection_worker.start()

        self.camera_connection_worker = BackCameraConnectionStatus(interval=1000)
        self.camera_connection_worker.start()
        
        self.internet_connection_worker = BackCheckConnectionInternet(interval=1000)
        self.internet_connection_worker.start()

        self.back_status_signals = BackStatusSignals(interval_ms=1000)
        
        self.back_status_signals.checking_db_general_signal.connect(self.update_indicator_db_general_status)
        self.back_status_signals.checking_db_moxa_signal.connect(self.update_indicator_db_moxa_status)
        self.back_status_signals.checking_conn_moxa_zone_signal.connect(self.update_indicator_conn_moxa_zone_status)
        self.back_status_signals.checking_conn_moxa_flt_A_signal.connect(self.update_indicator_conn_moxa_flt_A_status)
        self.back_status_signals.checking_conn_moxa_flt_B_signal.connect(self.update_indicator_conn_moxa_flt_B_status)
        self.back_status_signals.checking_rotary_zone_A_signal.connect(self.update_indicator_rotary_zone_A_status)
        self.back_status_signals.checking_rotary_leader_signal.connect(self.update_indicator_rotary_leader_status)
        self.back_status_signals.checking_seatbelt_flt_A_signal.connect(self.update_indicator_seatbelt_flt_A_status)
        self.back_status_signals.checking_rotary_flt_A_signal.connect(self.update_indicator_rotary_flt_A_status)
        self.back_status_signals.checking_stopping_flt_A_signal.connect(self.update_indicator_stopping_flt_A_status)
        self.back_status_signals.checking_seatbelt_flt_B_signal.connect(self.update_indicator_seatbelt_flt_B_status)
        self.back_status_signals.checking_rotary_flt_B_signal.connect(self.update_indicator_rotary_flt_B_status)
        self.back_status_signals.checking_stopping_flt_B_signal.connect(self.update_indicator_stopping_flt_B_status)
        self.back_status_signals.checking_all_cameras_signal.connect(self.update_indicator_all_cameras_status)
        self.back_status_signals.checking_internet_smtp_signal.connect(self.update_indicator_internet_smtp_status)
        self.back_status_signals.start()

        self.violation_monitor = AutoRefreshThread(
            BackDataViolation(), interval_ms=1000, parent=self, emit_unchanged=True
        )
        self.violation_monitor.rows_ready.connect(self._show_pending_violations)
        self.violation_monitor.start()

        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.stop_workers)
            
        # SHOW DIALOG NOTIFICATION
        # self.notification_dialog = ViewDialogNotification()
        # self.notification_dialog.set_notification(
        #     title="Notification",
        #     message="lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
        #     notification_type="success",
        # )
        # self.notification_dialog.show()
        
    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)

        header = NeuralNetworkHeader(self)
        self.header = header
        header.setObjectName("functionTestHeader")
        header.setMinimumHeight(100)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(14, 9, 14, 9)
        header_layout.setSpacing(5)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(12)

        logo_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
            "icons",
            "icon.png",
        )
        self.brand_logo = QLabel()
        self.brand_logo.setObjectName("brandLogo")
        self.brand_logo.setFixedSize(48, 48)
        self.brand_logo.setAlignment(Qt.AlignCenter)
        self.brand_logo.setAccessibleName("AI Camera Safety Forklift logo")
        logo_pixmap = QPixmap(logo_path)
        if not logo_pixmap.isNull():
            self.brand_logo.setPixmap(
                logo_pixmap.scaled(
                    self.brand_logo.size(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
            )
        else:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Unable to load application logo: {logo_path}"
            )

        brand_layout = QVBoxLayout()
        brand_layout.setSpacing(2)
        brand_title = QLabel("AI CAMERA SAFETY FORKLIFT")
        self.brand_title = brand_title
        brand_subtitle = QLabel("BUS AC AREA - <span style='color: #dc3545;'>DENSO INDONESIA</span>")
        self.brand_subtitle = brand_subtitle
        brand_subtitle.setWordWrap(True)
        self.time_label = QLabel(datetime.now().strftime("%H:%M:%S"))
        self.time_label.setObjectName("timeLabel")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setStyleSheet("""
            QLabel#timeLabel {
                min-width: 92px;
                padding: 8px 12px;
                color: #F3B544;
                background-color: rgba(8, 19, 35, 205);
                border: 1px solid rgba(89, 199, 238, 150);
                border-radius: 10px;
                font-family: "Consolas";
                font-size: 15px;
                font-weight: 700;
            }
        """)
        brand_layout.addWidget(brand_title)
        brand_layout.addWidget(brand_subtitle)
        brand_row.addWidget(self.brand_logo, 0, Qt.AlignVCenter)
        brand_row.addLayout(brand_layout, 1)
        # brand_row.addWidget(self.time_label, 0, Qt.AlignVCenter)

        menu_bar = QMenuBar(self)
        self.menu_bar = menu_bar
        # File menu
        file_menu = menu_bar.addMenu("File")
        start_action = file_menu.addAction("Start")
        pause_action = file_menu.addAction("Pause")
        log_action = file_menu.addAction("View Logs")
        file_menu.addSeparator()
        refresh_action = file_menu.addAction("Refresh")
        minimize_action = file_menu.addAction("Minimize")
        restart_action = file_menu.addAction("Restart")
        logout_action = file_menu.addAction("Logout")
        exit_action = file_menu.addAction("Exit")
        

        # Settings menu
        settings_menu = menu_bar.addMenu("Settings")
        database_general_action = settings_menu.addAction("Database General Settings")
        database_moxa_action = settings_menu.addAction("Database Moxa Settings")
        config_tables_action = settings_menu.addAction("Config Tables Settings")
        config_signals_action = settings_menu.addAction("Config Signals Settings")
        camera_action = settings_menu.addAction("Camera Settings")
        model_action = settings_menu.addAction("Choose Model Settings")
        coordinates_action = settings_menu.addAction("Set Zone/Territory Coordinates Settings")
        register_forklift_action = settings_menu.addAction("Register Forklift Settings")
        register_user_action = settings_menu.addAction("Register User Settings")
        email_action = settings_menu.addAction("Email Settings")
        compress_images_action = settings_menu.addAction("Compress Images Settings")
        compress_videos_action = settings_menu.addAction("Compress Videos Settings")
        thickness_action = settings_menu.addAction("Display and Detection Settings")
        history_directory_action = settings_menu.addAction("History Directory Settings")
        # shift_schedule_action = settings_menu.addAction("Shift Schedule Settings")

        # Record menu
        record_menu = menu_bar.addMenu("Record Data Violation")
        view_record_action = record_menu.addAction("View Record")

        # Help menu
        help_menu = menu_bar.addMenu("Help")
        about_action = help_menu.addAction("About")

        # ACTION MENU
        start_action.triggered.connect(self.start_streaming)
        pause_action.triggered.connect(self.pause_streaming)
        refresh_action.triggered.connect(self.refresh_configuration)
        # exit_action.triggered.connect(self.close)
        exit_action.triggered.connect(self.exit_confirm)
        log_action.triggered.connect(self.view_logs)
        minimize_action.triggered.connect(self.showMinimized)
        restart_action.triggered.connect(self.restart)
        logout_action.triggered.connect(self.logout)
        database_general_action.triggered.connect(self.open_database_general_settings)
        database_moxa_action.triggered.connect(self.open_database_moxa_settings)
        config_tables_action.triggered.connect(self.open_config_tables_settings)
        config_signals_action.triggered.connect(self.open_config_signals_settings)
        camera_action.triggered.connect(self.open_camera_settings)
        model_action.triggered.connect(self.open_model_settings)
        coordinates_action.triggered.connect(self.open_coordinates_settings)
        register_forklift_action.triggered.connect(self.open_register_forklift_settings)
        register_user_action.triggered.connect(self.open_register_user_settings)
        compress_images_action.triggered.connect(self.open_compress_images_settings)
        compress_videos_action.triggered.connect(self.open_compress_videos_settings)
        thickness_action.triggered.connect(self.open_thickness_settings)
        history_directory_action.triggered.connect(self.open_history_directory_settings)
        # shift_schedule_action.triggered.connect(self.open_shift_schedule_settings)
        view_record_action.triggered.connect(self.open_view_record)
        about_action.triggered.connect(self.open_about_dialog)
        email_action.triggered.connect(self.open_email_settings)

        # Login/Logout Section
        user_name = str(self.logged_in_user.get("name") or "Rudiyanto").strip()
        name_parts = [part for part in user_name.split() if part]
        if len(name_parts) >= 2:
            user_initial = f"{name_parts[0][0]}{name_parts[1][0]}".upper()
        elif len(name_parts) == 1:
            user_initial = name_parts[0][:2].upper()
        else:
            user_initial = "RY"

        op_circle = QLabel(user_initial)
        op_circle.setFont(QFont('Segoe UI', 10, QFont.Bold))
        op_circle.setFixedSize(34, 34)
        op_circle.setAlignment(Qt.AlignCenter)
        self.op_circle = op_circle

        op_label = QLabel(f'Login as: {user_name}')
        op_label.setFont(QFont('Segoe UI', 9, QFont.DemiBold))
        op_label.setToolTip(f'Logged in as: {user_name}')
        op_label.setMaximumWidth(190)
        op_label.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        self.op_label = op_label

        # Dropdown tombol logout
        logout_btn = QToolButton()
        logout_btn.setStyleSheet('background: #e0e0e0; color: #555; border: 0.5px solid #000; border-radius: 0px; font-size:15px; min-width:24px; min-height:24px;')
        logout_menu = QMenu()
        logout_action = QAction("Logout", self)
        logout_menu.addAction(logout_action)
        logout_btn.setMenu(logout_menu)
        logout_btn.setPopupMode(QToolButton.InstantPopup)

        user_chip = QFrame()
        user_chip.setObjectName("userChip")
        user_chip_layout = QHBoxLayout(user_chip)
        user_chip_layout.setContentsMargins(5, 4, 10, 4)
        user_chip_layout.setSpacing(8)
        user_chip_layout.addWidget(op_circle)
        user_chip_layout.addWidget(op_label)
        self.user_chip = user_chip

        theme_control = QWidget()
        theme_layout = QHBoxLayout(theme_control)
        theme_layout.setContentsMargins(0, 0, 0, 0)
        theme_layout.setSpacing(6)
        self.theme_mode_icon = ThemeModeIcon()
        self.theme_mode_label = QLabel("DARK")
        self.theme_mode_label.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        self.theme_switch = ThemeSwitch()
        self.theme_switch.toggled.connect(self.set_theme)
        theme_layout.addWidget(self.theme_mode_icon)
        theme_layout.addWidget(self.theme_mode_label)
        theme_layout.addWidget(self.theme_switch)
        brand_row.addWidget(theme_control, 0, Qt.AlignRight | Qt.AlignVCenter)
        brand_row.addWidget(user_chip, 0, Qt.AlignRight | Qt.AlignVCenter)

        header_layout.addLayout(brand_row)
        header_layout.addWidget(menu_bar)
        main_layout.addWidget(header)

        view_main = ViewMainZone(active=True)
        self.zone_views = (view_main,)

        # --- FOOTER STATUS ---
        footer = QFrame()
        footer.setObjectName("statusPanel")
        footer_outer_layout = QVBoxLayout(footer)
        footer_outer_layout.setContentsMargins(14, 12, 14, 12)
        footer_outer_layout.setSpacing(10)

        status_header = QHBoxLayout()
        status_header.setContentsMargins(2, 0, 2, 0)
        status_header.setSpacing(10)

        status_icon = QLabel("•")
        status_icon.setAlignment(Qt.AlignCenter)
        status_icon.setFixedSize(30, 30)
        status_icon.setStyleSheet(
            "background: rgba(73, 201, 123, 35); color: #49C97B; "
            "border: 1px solid rgba(73, 201, 123, 90); border-radius: 15px; "
            "font-size: 20pt; font-weight: 700; padding-bottom: 4px;"
        )
        self.status_icon = status_icon
        status_header.addWidget(status_icon, 0, Qt.AlignVCenter)

        status_title_layout = QVBoxLayout()
        status_title_layout.setSpacing(1)
        footer_heading = QLabel("SYSTEM STATUS")
        self.footer_heading = footer_heading
        footer_heading.setFont(QFont("Segoe UI", 10, QFont.Bold))
        status_subtitle = QLabel("Live connectivity and safety signals")
        self.status_subtitle = status_subtitle
        status_title_layout.addWidget(footer_heading)
        status_title_layout.addWidget(status_subtitle)
        status_header.addLayout(status_title_layout, 1)

        signal_badge = QFrame()
        signal_badge.setObjectName("signalCountBadge")
        signal_badge_layout = QHBoxLayout(signal_badge)
        signal_badge_layout.setContentsMargins(10, 5, 10, 5)
        signal_badge_layout.setSpacing(6)
        signal_badge_dot = QLabel()
        signal_badge_dot.setFixedSize(7, 7)
        signal_badge_dot.setStyleSheet(
            "background: #49C97B; border-radius: 3px;"
        )
        self.signal_badge_dot = signal_badge_dot
        signal_badge_layout.addWidget(signal_badge_dot)
        self.signal_count_label = QLabel("16 SIGNALS")
        self.signal_count_label.setFont(
            QFont("Segoe UI", 8, QFont.DemiBold)
        )
        signal_badge_layout.addWidget(self.signal_count_label)
        status_header.addWidget(
            signal_badge, 0, Qt.AlignRight | Qt.AlignVCenter
        )
        footer_outer_layout.addLayout(status_header)

        status_container = QWidget()
        footer_layout = FlowLayout(status_container, spacing=8)
        footer_layout.setContentsMargins(0, 2, 0, 0)
        status_container.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Preferred
        )
        footer_outer_layout.addWidget(status_container)
        self.status_cards = []

        def status_box(text, color, textcolor, icon_path=None):
            box = QFrame()
            box.setObjectName("statusCard")
            box.setProperty("statusState", "checking")
            # box.setFixedSize(158, 34)
            box.setMinimumSize(180, 25)
            h = QHBoxLayout(box)
            h.setContentsMargins(9, 0, 8, 0)
            h.setSpacing(4)
            dot = QLabel()
            dot.setObjectName("statusDot")
            dot.setFixedSize(9, 9)
            h.addWidget(dot)
            label = QLabel(text)
            label.setFont(QFont('Segoe UI', 8, QFont.DemiBold))
            label.setMinimumWidth(0)
            label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            label.setText(self._compact_status_text(text))
            label.setToolTip(text)
            h.addWidget(label)
            if icon_path:
                icon_label = QLabel()
                icon_label.setPixmap(QIcon(icon_path).pixmap(16, 16))
                icon_label.setFixedSize(16, 16)
                h.addWidget(icon_label)
            box.status_dot = dot
            box.status_label = label
            self.status_cards.append(box)
            return box, label

        # ============= UPDATE INDICATOR MAIN DATABASE ===============
        db_general_status_text          = "MAIN DATABASE: CHECKING..."
        db_general_status_color         = "#30364F"
        db_general_status_text_color    = "#ACBAC4"
        db_general_status_box, db_general_status_label = status_box(
            db_general_status_text,
            db_general_status_color,
            db_general_status_text_color
        )
        self.db_general_status_box  = db_general_status_box
        self.db_general_status_label = db_general_status_label
        
        # ============= UPDATE INDICATOR DB MOXA ===============
        db_moxa_status_text             = "DATABASE CONTROLLER: CHECKING..."
        db_moxa_status_color            = "#30364F"
        db_moxa_status_text_color       = "#ACBAC4"
        db_moxa_status_box, db_moxa_status_label = status_box(
            db_moxa_status_text,
            db_moxa_status_color,
            db_moxa_status_text_color
        )
        self.db_moxa_status_box = db_moxa_status_box
        self.db_moxa_status_label = db_moxa_status_label
        
        # ============= UPDATE INDICATOR MOXA ZONE ===============
        moxa_zone_status_text          = "CONTROLLER ZONE: CHECKING..."
        moxa_zone_status_color         = "#30364F"
        moxa_zone_status_text_color    = "#ACBAC4"
        moxa_zone_status_box, moxa_zone_status_label = status_box(
            moxa_zone_status_text,
            moxa_zone_status_color,
            moxa_zone_status_text_color
        )
        self.moxa_zone_status_box = moxa_zone_status_box
        self.moxa_zone_status_label = moxa_zone_status_label
        
        # ============= UPDATE INDICATOR MOXA FORKLIFT A ===============
        moxa_flt_A_status_text          = "CONTROLLER FORKLIFT A: CHECKING..."
        moxa_flt_A_status_color         = "#30364F"
        moxa_flt_A_status_text_color    = "#ACBAC4"
        moxa_flt_A_status_box, moxa_flt_A_status_label = status_box(
            moxa_flt_A_status_text,
            moxa_flt_A_status_color,
            moxa_flt_A_status_text_color
        )
        self.moxa_flt_A_status_box = moxa_flt_A_status_box
        self.moxa_flt_A_status_label = moxa_flt_A_status_label
        
        # ============= UPDATE INDICATOR MOXA FORKLIFT B ===============
        moxa_flt_B_status_text          = "CONTROLLER FORKLIFT B: CHECKING..."
        moxa_flt_B_status_color         = "#30364F"
        moxa_flt_B_status_text_color    = "#ACBAC4"
        moxa_flt_B_status_box, moxa_flt_B_status_label = status_box(
            moxa_flt_B_status_text,
            moxa_flt_B_status_color,
            moxa_flt_B_status_text_color
        )
        self.moxa_flt_B_status_box = moxa_flt_B_status_box
        self.moxa_flt_B_status_label = moxa_flt_B_status_label
        
        # ============= UPDATE INDICATOR ROTARY ZONE A ===============
        rotary_zone_A_status_text       = "ROTARY ZONE: CHECKING..."
        rotary_zone_A_status_color      = "#30364F"
        rotary_zone_A_status_text_color = "#ACBAC4"
        rotary_zone_A_status_box, rotary_zone_A_status_label = status_box(
            rotary_zone_A_status_text,
            rotary_zone_A_status_color,
            rotary_zone_A_status_text_color
        )
        self.rotary_zone_A_status_box = rotary_zone_A_status_box
        self.rotary_zone_A_status_label = rotary_zone_A_status_label
        
        # ============= UPDATE INDICATOR ROTARY LEADER ===============
        rotary_leader_status_text       = "ROTARY LEADER: CHECKING..."
        rotary_leader_status_color      = "#30364F"
        rotary_leader_status_text_color = "#ACBAC4"
        rotary_leader_status_box, rotary_leader_status_label = status_box(
            rotary_leader_status_text,
            rotary_leader_status_color,
            rotary_leader_status_text_color
        )
        self.rotary_leader_status_box = rotary_leader_status_box
        self.rotary_leader_status_label = rotary_leader_status_label
        
        # ============= UPDATE INDICATOR SEATBELT FORKLIFT A ===============
        seatbelt_flt_A_status_text       = "SEATBELT FORKLIFT A: CHECKING..."
        seatbelt_flt_A_status_color      = "#30364F"
        seatbelt_flt_A_status_text_color = "#ACBAC4"
        seatbelt_flt_A_status_box, seatbelt_flt_A_status_label = status_box(
            seatbelt_flt_A_status_text,
            seatbelt_flt_A_status_color,
            seatbelt_flt_A_status_text_color,
            "assets/imgs/seatbelt_7.png",
        )
        self.seatbelt_flt_A_status_box = seatbelt_flt_A_status_box
        self.seatbelt_flt_A_status_label = seatbelt_flt_A_status_label
        
        # ============= UPDATE INDICATOR ROTARY FORKLIFT A =================
        rotary_flt_A_status_text        = "ROTARY FORKLIFT A: CHECKING..."
        rotary_flt_A_status_color       = "#30364F"
        rotary_flt_A_status_text_color  = "#ACBAC4"
        rotary_flt_A_status_box, rotary_flt_A_status_label = status_box(
            rotary_flt_A_status_text,
            rotary_flt_A_status_color,
            rotary_flt_A_status_text_color
        )
        self.rotary_flt_A_status_box = rotary_flt_A_status_box
        self.rotary_flt_A_status_label = rotary_flt_A_status_label
        
        # ============= UPDATE INDICATOR STOPPING FORKLIFT A ===============
        stopping_flt_A_status_text       = "STOPPING FORKLIFT A: CHECKING..."
        stopping_flt_A_status_color      = "#30364F"
        stopping_flt_A_status_text_color = "#ACBAC4"
        stopping_flt_A_status_box, stopping_flt_A_status_label = status_box(
            stopping_flt_A_status_text,
            stopping_flt_A_status_color,
            stopping_flt_A_status_text_color
        )
        self.stopping_flt_A_status_box = stopping_flt_A_status_box
        self.stopping_flt_A_status_label = stopping_flt_A_status_label
        
        # ============= UPDATE INDICATOR SEATBELT FORKLIFT B ===============
        seatbelt_flt_B_status_text       = "SEATBELT FORKLIFT B: CHECKING..."
        seatbelt_flt_B_status_color      = "#30364F"
        seatbelt_flt_B_status_text_color = "#ACBAC4"
        seatbelt_flt_B_status_box, seatbelt_flt_B_status_label = status_box(
            seatbelt_flt_B_status_text,
            seatbelt_flt_B_status_color,
            seatbelt_flt_B_status_text_color,
            "assets/imgs/seatbelt_7.png",
        )
        self.seatbelt_flt_B_status_box = seatbelt_flt_B_status_box
        self.seatbelt_flt_B_status_label = seatbelt_flt_B_status_label
        
        # ============= UPDATE INDICATOR ROTARY FORKLIFT B =================
        rotary_flt_B_status_text        = "ROTARY FORKLIFT B: CHECKING..."
        rotary_flt_B_status_color       = "#30364F"
        rotary_flt_B_status_text_color  = "#ACBAC4"
        rotary_flt_B_status_box, rotary_flt_B_status_label = status_box(
            rotary_flt_B_status_text,
            rotary_flt_B_status_color,
            rotary_flt_B_status_text_color
        )
        self.rotary_flt_B_status_box = rotary_flt_B_status_box
        self.rotary_flt_B_status_label = rotary_flt_B_status_label
        
        # ============= UPDATE INDICATOR STOPPING FORKLIFT B ===============
        stopping_flt_B_status_text       = "STOPPING FORKLIFT B: CHECKING..."
        stopping_flt_B_status_color      = "#30364F"
        stopping_flt_B_status_text_color = "#ACBAC4"
        stopping_flt_B_status_box, stopping_flt_B_status_label = status_box(
            stopping_flt_B_status_text,
            stopping_flt_B_status_color,
            stopping_flt_B_status_text_color
        )
        self.stopping_flt_B_status_box = stopping_flt_B_status_box
        self.stopping_flt_B_status_label = stopping_flt_B_status_label
        
        
        # ============= UPDATE INDICATOR ALL CAMERAS =======================
        all_cameras_status_text         = "ALL CAMERAS: CHECKING..."
        all_cameras_status_color        = "#30364F"
        all_cameras_status_text_color   = "#ACBAC4"
        all_cameras_status_box, all_cameras_status_label = status_box(
            all_cameras_status_text,
            all_cameras_status_color,
            all_cameras_status_text_color
        )
        self.all_cameras_status_box = all_cameras_status_box
        self.all_cameras_status_label = all_cameras_status_label
        
        # ============= UPDATE INDICATOR INTERNET =====================
        internet_status_text       = "INTERNET: CHECKING..."
        internet_status_color      = "#30364F"
        internet_status_text_color = "#ACBAC4"
        internet_status_box, internet_status_label = status_box(
            internet_status_text,
            internet_status_color,
            internet_status_text_color
        )
        self.internet_status_box = internet_status_box
        self.internet_status_label = internet_status_label

        # LAYOUT STATUS BOXES
        footer_layout.addWidget(seatbelt_flt_A_status_box)  
        footer_layout.addWidget(seatbelt_flt_B_status_box)
        footer_layout.addWidget(db_general_status_box)
        footer_layout.addWidget(db_moxa_status_box)
        footer_layout.addWidget(internet_status_box)
        footer_layout.addWidget(all_cameras_status_box)
        footer_layout.addWidget(moxa_zone_status_box)
        footer_layout.addWidget(moxa_flt_A_status_box)
        footer_layout.addWidget(moxa_flt_B_status_box)
        footer_layout.addWidget(rotary_zone_A_status_box)
        footer_layout.addWidget(rotary_leader_status_box)
        footer_layout.addWidget(rotary_flt_A_status_box)
        footer_layout.addWidget(stopping_flt_A_status_box)
        footer_layout.addWidget(rotary_flt_B_status_box)
        footer_layout.addWidget(stopping_flt_B_status_box)
        
        # Main Layout
        main_layout.addWidget(view_main, 1)
        main_layout.addWidget(footer)
        self._apply_theme()
        self._refresh_status_summary()

    def set_theme(self, is_dark):
        self._is_dark_theme = bool(is_dark)
        self.header.set_theme(self._is_dark_theme)
        self._apply_theme()
        self.theme_manager.set_theme(self._is_dark_theme)

        for zone_view in self.zone_views:
            if hasattr(zone_view, "set_theme"):
                zone_view.set_theme(self._is_dark_theme)

    def _apply_theme(self):
        if self._is_dark_theme:
            window_start, window_end = "#0D1728", "#17243A"
            panel, panel_border = "#142034", "#354B65"
            heading, secondary = "#F5FAFF", "#B9C9DA"
            menu_hover, menu_border = "#354363", "#465474"
            menu_selected = "#40517A"
            chip_background = "rgba(255, 255, 255, 12)"
            chip_border = "rgba(181, 208, 227, 60)"
            status_border = "rgba(255, 255, 255, 45)"
        else:
            window_start, window_end = "#F3F6FA", "#E8EEF5"
            panel, panel_border = "#FFFFFF", "#D2DCE8"
            heading, secondary = "#1B2A3D", "#52657A"
            menu_hover, menu_border = "#E3EAF2", "#C7D2DE"
            menu_selected = "#D5E2F0"
            chip_background = "#F4F7FA"
            chip_border = "#D2DCE8"
            status_border = "rgba(36, 52, 70, 55)"

        self.setStyleSheet(f"""
            ViewMainWindow {{
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 {window_start}, stop: 1 {window_end}
                );
            }}
            QFrame#statusPanel {{
                background: {panel};
                border: 1px solid {panel_border};
                border-radius: 12px;
            }}
            QFrame#statusCard {{
                border-radius: 10px;
            }}
            QFrame#signalCountBadge {{
                background: {"rgba(73, 201, 123, 22)" if self._is_dark_theme else "#E8F7EE"};
                border: 1px solid {"rgba(73, 201, 123, 75)" if self._is_dark_theme else "#B9E5C8"};
                border-radius: 13px;
            }}
            QFrame#userChip {{
                background: {chip_background};
                border: 1px solid {chip_border};
                border-radius: 20px;
            }}
        """)
        self.brand_title.setStyleSheet(
            f"color: {heading}; font-size: 12pt; font-weight: 700;"
        )
        self.brand_subtitle.setStyleSheet(
            f"color: {secondary}; font-size: 8pt; letter-spacing: 0.5px;"
        )
        self.op_circle.setStyleSheet(
            "background: #40517a; color: #ffffff; border-radius: 17px; "
            "border: 1px solid #647497;"
        )
        self.op_label.setStyleSheet(
            f"color: {heading}; padding-left: 2px;"
        )
        self.footer_heading.setStyleSheet(
            f"color: {heading}; font-size: 9pt; font-weight: 700; "
            "letter-spacing: 1px;"
        )
        self.status_subtitle.setStyleSheet(
            f"color: {secondary}; font-size: 8pt;"
        )
        self.signal_count_label.setStyleSheet(
            "color: #247A45;" if not self._is_dark_theme
            else "color: #9AE6B4;"
        )
        for status_card in getattr(self, "status_cards", ()):
            self._style_status_card(status_card)
        self.theme_mode_icon.set_dark(self._is_dark_theme)
        self.theme_mode_label.setText("DARK" if self._is_dark_theme else "LIGHT")
        self.theme_mode_label.setStyleSheet(f"color: {heading};")
        self.theme_switch.setAccessibleName(
            "Dark theme" if self._is_dark_theme else "Light theme"
        )
        menu_text = "#E7EDF7" if self._is_dark_theme else "#26374A"
        selected_text = "#FFFFFF" if self._is_dark_theme else "#1B2A3D"
        self.menu_bar.setStyleSheet(f"""
            QMenuBar {{
                background-color: transparent;
                color: {menu_text};
            }}
            QMenuBar::item {{
                background-color: transparent;
                color: {menu_text};
                padding: 6px 9px;
                border-radius: 6px;
            }}
            QMenuBar::item:selected {{
                background-color: {menu_hover};
                color: {selected_text};
            }}
            QMenu {{
                background-color: {panel};
                color: {menu_text};
                border: 1px solid {menu_border};
                padding: 5px;
            }}
            QMenu::item:selected {{
                background-color: {menu_selected};
                color: {selected_text};
            }}
        """)
        if hasattr(self, "status_cards"):
            self._refresh_status_summary()

    """ AREA DIALOG """
    # start streaming action
    def start_streaming(self):
        if self._configuration_refresh_failed:
            ViewDialogMessageBox.warning(
                "Refresh Configuration",
                "The last refresh failed. Correct the configuration and refresh again before starting detection.",
                self,
            )
            return
        for zone_view in self.zone_views:
            zone_view.start_streaming()

    # pause streaming action
    def pause_streaming(self):
        for zone_view in self.zone_views:
            zone_view.pause_streaming()

    @staticmethod
    def _validate_refresh_configs():
        config_directory = os.path.join(PROJECT_ROOT, "configs")
        filenames = (
            "config_camera.json", "config_model_ai.json", "config_coordinates.json",
            "config_database.json", "config_database_moxa.json",
            "config_moxa_forklift_A.json", "config_moxa_forklift_B.json",
            "config_moxa_zone.json", "config_thickness.json",
            "config_directory_history.json", "config_compress_image.json",
            "config_compress_videos.json", "config_shift_schedule.json",
        )
        configs = {}
        for filename in filenames:
            try:
                with open(os.path.join(config_directory, filename), encoding="utf-8") as file:
                    value = json.load(file)
            except (OSError, UnicodeError, json.JSONDecodeError) as error:
                raise ValueError(f"{filename}: {error}") from error
            if not isinstance(value, dict) and not (
                filename == "config_model_ai.json" and isinstance(value, str)
            ):
                raise ValueError(f"{filename}: expected a JSON object.")
            configs[filename] = value

        cameras = configs["config_camera.json"]
        if not any(
            isinstance(cameras.get(f"camera_{i}"), str)
            and cameras[f"camera_{i}"].strip()
            for i in range(1, 9)
        ):
            raise ValueError("config_camera.json: no camera sources configured.")

        coordinates = configs["config_coordinates.json"]
        for key in ("coordinates_zone_a", "coordinates_zone_b"):
            zone = coordinates.get(
                key, coordinates.get("coordinates", {}) if key == "coordinates_zone_a" else {}
            )
            if not isinstance(zone, dict):
                raise ValueError(f"config_coordinates.json: {key} must be an object.")
            for camera, points in zone.items():
                if not isinstance(points, list):
                    raise ValueError(f"config_coordinates.json: {key}/{camera} must be a list.")
                if points:
                    try:
                        array = np.asarray(points, dtype=np.int32)
                    except (TypeError, ValueError, OverflowError) as error:
                        raise ValueError(f"config_coordinates.json: invalid {key}/{camera}.") from error
                    if array.ndim != 2 or array.shape[0] < 3 or array.shape[1] != 2:
                        raise ValueError(f"config_coordinates.json: invalid polygon {key}/{camera}.")

        history = configs["config_directory_history.json"].get("directory_history")
        if not isinstance(history, str) or not history.strip():
            raise ValueError("config_directory_history.json: directory_history is required.")

        for filename in ("config_database.json", "config_database_moxa.json"):
            config = configs[filename]
            for primary, alternate in (("host", "db_host"), ("database", "db_name")):
                value = config.get(primary) or config.get(alternate)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{filename}: {primary} is required.")

        thickness = configs["config_thickness.json"]
        for key in ("confidence_threshold", "iou_threshold", "delay_seatbelt_after", "delay_violation_after"):
            if key not in thickness:
                continue
            value = thickness[key]
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or value < 0
                    or (key.endswith("threshold") and value > 1)):
                raise ValueError(f"config_thickness.json: invalid {key}.")

        for filename in ("config_moxa_forklift_A.json", "config_moxa_forklift_B.json", "config_moxa_zone.json"):
            config = configs[filename]
            if not isinstance(config.get("ip_address"), str) or not config["ip_address"].strip():
                raise ValueError(f"{filename}: ip_address is required.")
            for key in ("port", "timeout", "interval"):
                value = config.get(key)
                if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                    raise ValueError(f"{filename}: invalid {key}.")
            if config["port"] > 65535:
                raise ValueError(f"{filename}: invalid port.")

        load_image_settings()
        load_video_settings()

    def refresh_configuration(self):
        if self._workers_stopped:
            ViewDialogMessageBox.warning("Refresh Configuration", "The application is shutting down.", self)
            return
        if any(zone_view._active for zone_view in self.zone_views):
            ViewDialogMessageBox.warning(
                "Refresh Configuration",
                "Pause streaming before refreshing configuration. "
                "Detection is unavailable while streaming is paused.",
                self,
            )
            return

        worker_types = (
            ("db_connection_worker", BackConnectionDatabase),
            ("db_connection_moxa_worker", BackConnectionDatabaseMoxa),
            ("moxa_forklift_connection_worker", BackMoxaForkliftAConnection),
            ("moxa_forklift_B_connection_worker", BackMoxaForkliftBConnection),
            ("moxa_zone_connection_worker", BackMoxaZoneConnection),
            ("camera_connection_worker", BackCameraConnectionStatus),
            ("internet_connection_worker", BackCheckConnectionInternet),
        )
        try:
            self._validate_refresh_configs()
            new_workers = [(name, worker_type(interval=1000)) for name, worker_type in worker_types]
            new_reset_helpers = (BackUpdatetoZero(), BackUpdatetoZero())
            for zone_view in self.zone_views:
                zone_view.refresh_configuration()
            for name, worker in new_workers:
                previous = getattr(self, name)
                if previous is not None and previous.isRunning():
                    previous.stop()
                setattr(self, name, worker)
                worker.start()
            self.back_update_to_zero, self.back_update_output_to_zero = new_reset_helpers
        except Exception as error:
            logging.exception("Failed to refresh configuration")
            self._configuration_refresh_failed = True
            ViewDialogMessageBox.error(
                "Refresh Configuration",
                f"Configuration refresh failed: {error}\n"
                "Some changes may already be applied. Check the configuration and logs, "
                "then refresh again before starting streaming.",
                self,
            )
            return

        self._configuration_refresh_failed = False
        ViewDialogMessageBox.information(
            "Refresh Configuration",
            "Configuration reloaded. Streaming is still paused; select Start to resume detection. "
            "Check camera, database, and MOXA status before use.",
            self,
        )

    # database settings dialog
    @require_settings_authorization
    def open_database_general_settings(self):
        dialog = ViewDialogDatabaseSetting(self)
        dialog.exec_()

    # database moxa settings dialog
    @require_settings_authorization
    def open_database_moxa_settings(self):
        dialog = ViewDialogDatabaseMoxaSetting(self)
        dialog.exec_()

    # config tables settings dialog
    @require_settings_authorization
    def open_config_tables_settings(self):
        dialog = ViewDialogSettingConfigTables(self)
        dialog.exec_()

    # config signals settings dialog
    @require_settings_authorization
    def open_config_signals_settings(self):
        dialog = ViewDialogSettingConfigSignals(self)
        dialog.exec_()

    # camera settings dialog
    @require_settings_authorization
    def open_camera_settings(self):
        dialog = ViewDialogCameraSetting(self)
        dialog.exec_()

    # coordinates settings dialog
    @require_settings_authorization
    def open_coordinates_settings(self):
        dialog = ViewDialogCoordinates(self)
        dialog.exec_()
        
    # register forklift settings dialog
    @require_settings_authorization
    def open_register_forklift_settings(self):
        db_connection = BackConnectionDatabase()
        dialog = ViewDialogRegisterForklifts(db_connection, self)
        dialog.exec_()
        
    # Register user settings dialog
    def open_register_user_settings(self):
        authorization = ViewDialogBarcodeUserManagement(self)
        if authorization.exec_() != QDialog.Accepted:
            return
        db_connection = BackConnectionDatabase()
        dialog = ViewDialogRegisteredUsers(db_connection, self)
        dialog.exec_()

    # email settings dialog
    @require_settings_authorization
    def open_email_settings(self):
        dialog = ViewDialogEmailSetting(self)
        dialog.exec_()

    # compress images settings dialog
    @require_settings_authorization
    def open_compress_images_settings(self):
        dialog = ViewDialogCompressImagesSetting(self)
        dialog.exec_()

    @require_settings_authorization
    def open_compress_videos_settings(self):
        dialog = ViewDialogCompressVideosSetting(self)
        dialog.exec_()

    # thickness settings dialog
    @require_settings_authorization
    def open_thickness_settings(self):
        dialog = ViewDialogThicknessSetting(self)
        dialog.exec_()

    # directory history settings dialog
    @require_settings_authorization
    def open_history_directory_settings(self):
        dialog = ViewDialogDirectoryHistory(self)
        dialog.exec_()
    # shift schedule settings dialog
    @require_settings_authorization
    def open_shift_schedule_settings(self):
        dialog = ViewDialogShiftSetting(self)
        dialog.exec_()

    # model settings dialog
    @require_settings_authorization
    def open_model_settings(self):
        dialog = ViewDialogModelSetting(self)
        dialog.exec_()
    
    # view record dialog
    def open_view_record(self):
        if self.record_dialog is not None:
            self.record_dialog.raise_()
            self.record_dialog.activateWindow()
            return
        dialog = ViewDialogViewRecord(self)
        self.record_dialog = dialog
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.finished.connect(lambda _result: self._record_dialog_finished(dialog))
        dialog.show()

    def _record_dialog_finished(self, dialog):
        if self.record_dialog is dialog:
            self.record_dialog = None

    # about dialog
    def open_about_dialog(self):
        dialog = ViewDialogAbout()
        dialog.exec_()
    
    # show logs dialog
    def view_logs(self):
        dialog = ViewDialogLogs()
        dialog.exec_()

    @staticmethod
    def _compact_status_text(text):
        compact_text = text
        for full_name, short_name in (
            ("DATABASE CONTROLLER", "DATABASE CONTROLLER"),
            ("MAIN DATABASE", "MAIN DATABASE"),
            ("CONTROLLER ZONE", "CONTROLLER ZONE"),
            ("CONTROLLER FORKLIFT", "CONTROLLER FORKLIFT"),
            ("ROTARY ZONE", "ROTARY ZONE"),
            ("ROTARY LEADER", "ROTARY LEADER"),
            ("SEATBELT FORKLIFT", "SEATBELT FORKLIFT"),
            ("ROTARY FORKLIFT", "ROTARY FORKLIFT"),
            ("STOPPING FORKLIFT", "STOPPING FORKLIFT"),
            ("ALL CAMERAS", "ALL CAMERA"),
            ("INTERNET", "INTERNET"),
        ):
            compact_text = compact_text.replace(full_name, short_name)

        return (
            compact_text.replace("NOT CONNECTED", "")
            .replace("CONNECTED", "")
            .replace("CHECKING...", "")
        )

    @classmethod
    def _set_status_label_text(cls, label, text):
        label.setText(cls._compact_status_text(text))
        label.setToolTip(text)

    def _style_status_card(self, box):
        state = box.property("statusState")
        if state == "online":
            accent = "#49C97B" if self._is_dark_theme else "#258A4A"
            background = "#19332D" if self._is_dark_theme else "#ECF8F0"
            border = "#315C48" if self._is_dark_theme else "#C5E7D0"
            text = "#C4F0D2" if self._is_dark_theme else "#285B3D"
        elif state == "offline":
            accent = "#F07D7D" if self._is_dark_theme else "#D94D4D"
            background = "#38282D" if self._is_dark_theme else "#FDF0F0"
            border = "#634049" if self._is_dark_theme else "#F0CCCC"
            text = "#F4D0D0" if self._is_dark_theme else "#7B3434"
        else:
            accent = "#E8B84F" if self._is_dark_theme else "#B47B14"
            background = "#342F26" if self._is_dark_theme else "#FFF7E8"
            border = "#5D5037" if self._is_dark_theme else "#EFDFB9"
            text = "#F3E3B8" if self._is_dark_theme else "#72521B"

        box.setStyleSheet(
            f"QFrame#statusCard {{ background: {background}; "
            f"border: 1px solid {border}; border-radius: 10px; }}"
        )
        box.status_dot.setStyleSheet(
            f"background: {accent}; border-radius: 4px;"
        )
        box.status_label.setStyleSheet(
            f"color: {text}; background: transparent; border: none;"
        )

    def _update_status_card(self, box, label, text, is_online):
        box.setProperty("statusState", "online" if is_online else "offline")
        self._set_status_label_text(label, text)
        self._style_status_card(box)
        self._refresh_status_summary()

    def _schedule_notification_reopen(self):
        if self._last_notified_status in ("warning", "error"):
            self._notification_reopen_timer.start()

    def _refresh_status_summary(self):
        if not hasattr(self, "signal_count_label"):
            return

        online_count = sum(
            card.property("statusState") == "online"
            for card in self.status_cards
        )
        total_count = len(self.status_cards)
        self.signal_count_label.setText(f"{online_count} / {total_count} ONLINE")
        
        # Update badge color based on the status of the signals
        """ 
        if main_database_status == "online" and
        database_controller_status == "online" and
        controller_zone_status == "online" and
        controller_forklift_A_status == "online" and
        controller_forklift_B_status == "online" and
        cameras_status == "online" and
        internet_status == "online"
            > badge color: green
        
        elif online_count == total_count and total_count:
            > badge color: red
        
        else 
            > badge color: yellow
        """

        critical_systems = (
            ("Main database", self.db_general_status_box),
            ("Controller database", self.db_moxa_status_box),
            ("Zone controller", self.moxa_zone_status_box),
            ("Forklift A controller", self.moxa_flt_A_status_box),
            ("Forklift B controller", self.moxa_flt_B_status_box),
            ("Camera system", self.all_cameras_status_box),
            ("Internet connection", self.internet_status_box),
        )
        critical_states = tuple(
            card.property("statusState") for _, card in critical_systems
        )
        critical_system_online = all(
            state == "online" for state in critical_states
        )
        offline_systems = tuple(
            name
            for name, card in critical_systems
            if card.property("statusState") == "offline"
        )
        critical_offline_count = len(offline_systems)
        all_statuses_offline = total_count > 0 and all(
            card.property("statusState") == "offline"
            for card in self.status_cards
        )

        if critical_system_online:
            accent = "#49C97B" if self._is_dark_theme else "#258A4A"
            badge_background = (
                "rgba(73, 201, 123, 22)" if self._is_dark_theme else "#E8F7EE"
            )
            badge_border = (
                "rgba(73, 201, 123, 75)" if self._is_dark_theme else "#B9E5C8"
            )
        elif all_statuses_offline:
            accent = "#F07D7D" if self._is_dark_theme else "#D94D4D"
            badge_background = (
                "rgba(240, 125, 125, 22)" if self._is_dark_theme else "#FCEEEE"
            )
            badge_border = (
                "rgba(240, 125, 125, 75)" if self._is_dark_theme else "#F0CCCC"
            )
        else:
            accent = "#E8B84F" if self._is_dark_theme else "#B47B14"
            badge_background = (
                "rgba(232, 184, 79, 22)" if self._is_dark_theme else "#FFF6E2"
            )
            badge_border = (
                "rgba(232, 184, 79, 75)" if self._is_dark_theme else "#EFDFB9"
            )

        if critical_offline_count == len(critical_systems):
            notification_status = "error"
        elif critical_offline_count:
            notification_status = "warning"
        elif critical_system_online:
            notification_status = "online"
        else:
            notification_status = None

        if notification_status in ("warning", "error"):
            status_changed = notification_status != self._last_notified_status
            offline_systems_changed = (
                offline_systems != self._last_notified_offline_systems
            )
            if status_changed or offline_systems_changed:
                self._last_notified_status = notification_status
                self._last_notified_offline_count = critical_offline_count
                self._last_notified_offline_systems = offline_systems
                offline_list = ", ".join(offline_systems)
                if notification_status == "error":
                    self.notification_manager.set_notification(
                        "Critical System Failure",
                        f"All 7 critical systems are offline: {offline_list}. "
                        "Check system power and network connections.",
                        notification_type="error",
                    )
                else:
                    self.notification_manager.set_notification(
                        "Warning: Some Critical Systems Offline",
                        f"Offline ({critical_offline_count}/7): {offline_list}. "
                        "Check the affected system connections.",
                        notification_type="warning",
                    )
            if (
                not self.notification_manager.isVisible()
                and not self._notification_reopen_timer.isActive()
            ):
                self.notification_manager.show()
        elif notification_status == "online":
            self._notification_reopen_timer.stop()
            if self._last_notified_status in ("warning", "error"):
                self.notification_manager.close()
            self._last_notified_status = "online"
            self._last_notified_offline_count = 0
            self._last_notified_offline_systems = ()

        self.signal_badge_dot.setStyleSheet(
            f"background: {accent}; border-radius: 3px;"
        )
        self.status_icon.setStyleSheet(
            f"background: {badge_background}; color: {accent}; "
            f"border: 1px solid {badge_border}; border-radius: 15px; "
            "font-size: 20pt; font-weight: 700; padding-bottom: 4px;"
        )

    
    """ 
    self.back_status_signals.checking_db_general_signal.connect(self.update_indicator_db_general_status)
    self.back_status_signals.checking_db_moxa_signal.connect(self.update_indicator_db_moxa_status)
    self.back_status_signals.checking_conn_moxa_zone_signal.connect(self.update_indicator_conn_moxa_zone_status)
    self.back_status_signals.checking_conn_moxa_flt_A_signal.connect(self.update_indicator_conn_moxa_flt_A_status)
    self.back_status_signals.checking_conn_moxa_flt_B_signal.connect(self.update_indicator_conn_moxa_flt_B_status)
    self.back_status_signals.checking_rotary_zone_A_signal.connect(self.update_indicator_rotary_zone_A_status)
    self.back_status_signals.checking_rotary_leader_signal.connect(self.update_indicator_rotary_leader_status)
    self.back_status_signals.checking_seatbelt_flt_A_signal.connect(self.update_indicator_seatbelt_flt_A_status)
    self.back_status_signals.checking_rotary_flt_A_signal.connect(self.update_indicator_rotary_flt_A_status)
    self.back_status_signals.checking_stopping_flt_A_signal.connect(self.update_indicator_stopping_flt_A_status)
    self.back_status_signals.checking_seatbelt_flt_B_signal.connect(self.update_indicator_seatbelt_flt_B_status)
    self.back_status_signals.checking_rotary_flt_B_signal.connect(self.update_indicator_rotary_flt_B_status)
    self.back_status_signals.checking_stopping_flt_B_signal.connect(self.update_indicator_stopping_flt_B_status)
    self.back_status_signals.checking_all_cameras_signal.connect(self.update_indicator_all_cameras_status)
    self.back_status_signals.checking_internet_smtp_signal.connect(self.update_indicator_internet_smtp_status)
    """
    
    # ============================= UPDATE INDICATOR STATUS MAIN DATABASE ==========================================
    def update_indicator_db_general_status(self, status=0):
        try:
            get_status_db_general = int(status) == 1
        except (TypeError, ValueError):
            get_status_db_general = False

        db_general_status_text = "MAIN DATABASE" if get_status_db_general else "MAIN DATABASE"
        self._update_status_card(
            self.db_general_status_box,
            self.db_general_status_label,
            db_general_status_text,
            get_status_db_general,
        )
        
    # ============================= UPDATE INDICATOR STATUS DB MOXA ==========================================
    def update_indicator_db_moxa_status(self, status=0):
        try:
            get_status_db_moxa = int(status) == 1
        except (TypeError, ValueError):
            get_status_db_moxa = False

        db_moxa_status_text = "DATABASE CONTROLLER" if get_status_db_moxa else "DATABASE CONTROLLER"
        self._update_status_card(
            self.db_moxa_status_box,
            self.db_moxa_status_label,
            db_moxa_status_text,
            get_status_db_moxa,
        )
            
    # ============================= UPDATE INDICATOR STATUS MOXA ZONE ==========================================
    def update_indicator_conn_moxa_zone_status(self, status=0):
        try:
            get_status_moxa_zone = int(status) == 1
        except (TypeError, ValueError):
            get_status_moxa_zone = False
        
        moxa_zone_status_text = "CONTROLLER ZONE" if get_status_moxa_zone else "CONTROLLER ZONE"
        self._update_status_card(
            self.moxa_zone_status_box,
            self.moxa_zone_status_label,
            moxa_zone_status_text,
            get_status_moxa_zone,
        )
        
    # ============================= UPDATE INDICATOR STATUS MOXA FORKLIFT A ==========================================
    def update_indicator_conn_moxa_flt_A_status(self, status=0):
        try:
            get_status_moxa_flt_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_moxa_flt_A = False
        
        moxa_flt_A_status_text = "CONTROLLER FORKLIFT A" if get_status_moxa_flt_A else "CONTROLLER FORKLIFT A"
        self._update_status_card(
            self.moxa_flt_A_status_box,
            self.moxa_flt_A_status_label,
            moxa_flt_A_status_text,
            get_status_moxa_flt_A,
        )
        
    # ============================= UPDATE INDICATOR STATUS MOXA FORKLIFT B ==========================================
    def update_indicator_conn_moxa_flt_B_status(self, status=0):
        try:
            get_status_moxa_flt_B = int(status) == 1
        except (TypeError, ValueError):
            get_status_moxa_flt_B = False
        
        moxa_flt_B_status_text = "CONTROLLER FORKLIFT B" if get_status_moxa_flt_B else "CONTROLLER FORKLIFT B"
        self._update_status_card(
            self.moxa_flt_B_status_box,
            self.moxa_flt_B_status_label,
            moxa_flt_B_status_text,
            get_status_moxa_flt_B,
        )
    
    # ============================= UPDATE INDICATOR STATUS ROTARY ZONE A ==========================================
    def update_indicator_rotary_zone_A_status(self, status=0):
        try:
            get_status_rotary_zone_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_rotary_zone_A = False
        
        rotary_zone_A_status_text = "ROTARY ZONE" if get_status_rotary_zone_A else "ROTARY ZONE"
        self._update_status_card(
            self.rotary_zone_A_status_box,
            self.rotary_zone_A_status_label,
            rotary_zone_A_status_text,
            get_status_rotary_zone_A,
        )
    
    # ============================= UPDATE INDICATOR STATUS ROTARY LEADER ==========================================
    def update_indicator_rotary_leader_status(self, status=0):
        try:
            get_status_rotary_leader = int(status) == 1
        except (TypeError, ValueError):
            get_status_rotary_leader = False
        
        rotary_leader_status_text = "ROTARY LEADER" if get_status_rotary_leader else "ROTARY LEADER"
        self._update_status_card(
            self.rotary_leader_status_box,
            self.rotary_leader_status_label,
            rotary_leader_status_text,
            get_status_rotary_leader,
        )
    
    # ============================= UPDATE INDICATOR STATUS SEAT BELT FLT A ==========================================
    def update_indicator_seatbelt_flt_A_status(self, status=0):
        try:
            get_status_seatbelt_flt_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_seatbelt_flt_A = False
        
        seatbelt_flt_A_status_text = "SEATBELT FORKLIFT A" if get_status_seatbelt_flt_A else "SEATBELT FORKLIFT A"
        self._update_status_card(
            self.seatbelt_flt_A_status_box,
            self.seatbelt_flt_A_status_label,
            seatbelt_flt_A_status_text,
            get_status_seatbelt_flt_A,
        )
    
    # ============================= UPDATE INDICATOR STATUS ROTARY FORKLIFT A ==========================================
    def update_indicator_rotary_flt_A_status(self, status=0):
        try:
            get_status_rotary_flt_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_rotary_flt_A = False
        
        rotary_flt_A_status_text = "ROTARY FORKLIFT A" if get_status_rotary_flt_A else "ROTARY FORKLIFT A"
        self._update_status_card(
            self.rotary_flt_A_status_box,
            self.rotary_flt_A_status_label,
            rotary_flt_A_status_text,
            get_status_rotary_flt_A,
        )
    
    # ============================= UPDATE INDICATOR STATUS ROTARY FORKLIFT A ==========================================
    def update_indicator_stopping_flt_A_status(self, status=0):
        try:
            get_status_stopping_flt_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_stopping_flt_A = False
        
        stopping_flt_A_status_text = "STOP FORKLIFT A" if get_status_stopping_flt_A else "STOP FORKLIFT A"
        self._update_status_card(
            self.stopping_flt_A_status_box,
            self.stopping_flt_A_status_label,
            stopping_flt_A_status_text,
            get_status_stopping_flt_A,
        )
    
    # ============================= UPDATE INDICATOR STATUS SEAT BELT FLT B ==========================================
    def update_indicator_seatbelt_flt_B_status(self, status=0):
        try:
            get_status_seatbelt_flt_B = int(status) == 1
        except (TypeError, ValueError):
            get_status_seatbelt_flt_B = False
        
        seatbelt_flt_B_status_text = "SEATBELT FORKLIFT B" if get_status_seatbelt_flt_B else "SEATBELT FORKLIFT B"
        self._update_status_card(
            self.seatbelt_flt_B_status_box,
            self.seatbelt_flt_B_status_label,
            seatbelt_flt_B_status_text,
            get_status_seatbelt_flt_B,
        )
    
    # ============================= UPDATE INDICATOR STATUS ROTARY FORKLIFT B ==========================================
    def update_indicator_rotary_flt_B_status(self, status=0):
        try:
            get_status_rotary_flt_B = int(status) == 1
        except (TypeError, ValueError):
            get_status_rotary_flt_B = False
        
        rotary_flt_B_status_text = "ROTARY FORKLIFT B" if get_status_rotary_flt_B else "ROTARY FORKLIFT B"
        self._update_status_card(
            self.rotary_flt_B_status_box,
            self.rotary_flt_B_status_label,
            rotary_flt_B_status_text,
            get_status_rotary_flt_B,
        )
    
    # ============================= UPDATE INDICATOR STATUS STOPPING FORKLIFT B ==========================================
    def update_indicator_stopping_flt_B_status(self, status=0):
        try:
            get_status_stopping_flt_B = int(status) == 1
        except (TypeError, ValueError):
            get_status_stopping_flt_B = False
        
        stopping_flt_B_status_text = "STOP FORKLIFT B" if get_status_stopping_flt_B else "STOP FORKLIFT B"
        self._update_status_card(
            self.stopping_flt_B_status_box,
            self.stopping_flt_B_status_label,
            stopping_flt_B_status_text,
            get_status_stopping_flt_B,
        )
        
    # ============================= UPDATE INDICATOR STATUS ALL CAMERAS ==========================================
    def update_indicator_all_cameras_status(self, status=0):
        try:
            get_status_all_cameras = int(status) == 1
        except (TypeError, ValueError):
            get_status_all_cameras = False
        
        all_cameras_status_text = "ALL CAMERAS" if get_status_all_cameras else "ALL CAMERAS"
        self._update_status_card(
            self.all_cameras_status_box,
            self.all_cameras_status_label,
            all_cameras_status_text,
            get_status_all_cameras,
        )
        
    # ============================= UPDATE INDICATOR STATUS INTERNET smtp ==========================================
    def update_indicator_internet_smtp_status(self, status=0):
        try:
            get_status_internet_smtp = int(status) == 1
        except (TypeError, ValueError):
            get_status_internet_smtp = False
        
        internet_smtp_status_text = "INTERNET" if get_status_internet_smtp else "INTERNET"
        self._update_status_card(
            self.internet_status_box,
            self.internet_status_label,
            internet_smtp_status_text,
            get_status_internet_smtp,
        )

    def _show_pending_violations(self, rows):
        if self._workers_stopped or not rows or self.violation_dialog is not None:
            return
        dialog = ViewDialogViolation(self, initial_rows=rows)
        self.violation_dialog = dialog
        dialog.finished.connect(
            lambda _result: self._violation_dialog_finished(dialog)
        )
        dialog.show()

    def _violation_dialog_finished(self, dialog):
        if self.violation_dialog is dialog:
            self.violation_dialog = None
        dialog.deleteLater()

    def stop_workers(self):
        if self._workers_stopped:
            return
        self._workers_stopped = True

        self.violation_monitor.stop()
        if self.violation_dialog is not None:
            self.violation_dialog.close()
        self.clock_thread.stop()
        for zone_view in self.zone_views:
            zone_view.stop_streaming()

        if self.db_connection_worker is not None and self.db_connection_worker.isRunning():
            self.db_connection_worker.stop()

        if self.db_connection_moxa_worker is not None and self.db_connection_moxa_worker.isRunning():
            self.db_connection_moxa_worker.stop()

        if self.moxa_forklift_connection_worker is not None and self.moxa_forklift_connection_worker.isRunning():
            self.moxa_forklift_connection_worker.stop()

        if self.moxa_forklift_B_connection_worker is not None and self.moxa_forklift_B_connection_worker.isRunning():
            self.moxa_forklift_B_connection_worker.stop()

        if self.moxa_zone_connection_worker is not None and self.moxa_zone_connection_worker.isRunning():
            self.moxa_zone_connection_worker.stop()

        if self.camera_connection_worker is not None and self.camera_connection_worker.isRunning():
            self.camera_connection_worker.stop()

        if self.internet_connection_worker is not None and self.internet_connection_worker.isRunning():
            self.internet_connection_worker.stop()

        if self.back_status_signals is not None and self.back_status_signals.isRunning():
            self.back_status_signals.stop()

    def closeEvent(self, event):
        self.stop_workers()
        event.accept()
        super().closeEvent(event)

    def exit_confirm(self):
        reply = ViewDialogMessageBox.question(
            "Confirm Exit",
            "Are you sure you want to exit?",
            self,
        )
        if reply != ViewDialogMessageBox.Yes:
            return

        self.stop_workers()
        self.back_update_to_zero.update_signal_to_zero()
        self.back_update_output_to_zero.update_output_to_zero()
        print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Exiting application and update signal and moxa I/O to zero.")
        self.close()

    # LOGOUT FUNCTION
    def logout(self, checked=False):
        reply = ViewDialogMessageBox.question(
            "Confirm Logout",
            "Are you sure you want to logout?",
            self,
        )
        if reply != ViewDialogMessageBox.Yes:
            return
        
        # Local import to avoid circular import with view_function_test -> view_main_window
        # from views.view_function_test import ViewFunctionTest
        
        from views.view_login import ViewLogin

        self.stop_workers()
        self.back_update_to_zero.update_signal_to_zero()
        self.back_update_output_to_zero.update_output_to_zero()
        print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Logging out and update signal and moxa I/O to zero.")
        self.view_login = ViewLogin()
        self.view_login.showFullScreen()
        self.close()
        # self.view_function_test = ViewFunctionTest()
        # self.view_function_test.showFullScreen()
        
    def restart(self):
        reply = ViewDialogMessageBox.question(
            "Confirm Restart",
            "Are you sure you want to restart the application?",
            self,
        )
        if reply != ViewDialogMessageBox.Yes:
            return

        self.stop_workers()
        self.back_update_to_zero.update_signal_to_zero()
        self.back_update_output_to_zero.update_output_to_zero()
        print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Restarting application and update signal and moxa I/O to zero.")
        self.close()
        QTimer.singleShot(0, lambda: os.execl(sys.executable, sys.executable, *sys.argv))
