from imports import *
from urllib.parse import urlparse
from views.view_dialog_responsive import ResponsiveDialog


class DowntimeTickerThread(QThread):
    tick = pyqtSignal()

    def __init__(self, interval_ms=1000, parent=None):
        super().__init__(parent)
        self.interval_ms = max(200, int(interval_ms))
        self._running = True

    def run(self):
        while self._running and not self.isInterruptionRequested():
            self.msleep(self.interval_ms)
            if not self._running or self.isInterruptionRequested():
                break
            self.tick.emit()

    def stop(self):
        self._running = False
        self.requestInterruption()
        self.wait()

class ViewDialogCameraLossConnection(ResponsiveDialog):
    _offline_since_by_ip = {}

    def __init__(self, parent=None, camera_worker=None):
        super().__init__(parent)
        self.camera_worker = camera_worker
        self.setWindowTitle("⚠️ CRITICAL CAMERA LOSS CONNECTION")
        self.setFixedSize(1600, 820)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(False)
        self.setWindowModality(Qt.NonModal)

        palette = QPalette()
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#1D2233"))
        gradient.setColorAt(0.45, QColor("#202944"))
        gradient.setColorAt(1.0, QColor("#111623"))
        gradient.setSpread(QLinearGradient.PadSpread)
        palette.setBrush(QPalette.Window, QBrush(gradient))
        self.setAutoFillBackground(True)
        self.setPalette(palette)

        self.total_cameras = 0
        self.current_rows = []
        self.downtime_thread = DowntimeTickerThread(parent=self)
        self.downtime_thread.tick.connect(self.update_live_downtime)

        self.initUI()
        self.downtime_thread.start()

    def initUI(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(14)

        self.title_label = QLabel()
        self.title_label.setStyleSheet("""
            QLabel {
                color: #FFD7D1;
                background-color: #432432;
                font-size: 21px;
                font-weight: bold;
                padding: 16px;
                border-radius: 8px;
                border: 2px solid #F46C5A;
            }
        """)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setFont(QFont("Segoe UI", 20, QFont.Bold))
        main_layout.addWidget(self.title_label)

        card_row = QHBoxLayout()
        card_row.setSpacing(12)

        self.card_total_monitored = self.create_summary_card("Total Cameras", "0", "#5BC0EB")
        self.card_offline = self.create_summary_card("Offline Now", "0", "#F46C5A")
        self.card_longest = self.create_summary_card("Longest Downtime", "00:00:00", "#FFD166")
        self.card_network_issue = self.create_summary_card("Unreachable IPs", "0", "#A0E8AF")

        card_row.addWidget(self.card_total_monitored)
        card_row.addWidget(self.card_offline)
        card_row.addWidget(self.card_longest)
        card_row.addWidget(self.card_network_issue)
        main_layout.addLayout(card_row)

        control_row = QHBoxLayout()
        control_row.setSpacing(10)

        self.refresh_button = QPushButton("Refresh Data")
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #2D5BFF;
                color: #ffffff;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 18px;
                border: none;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #3A68FF;
            }
        """)
        self.refresh_button.setFixedWidth(150)
        control_row.addWidget(self.refresh_button)

        self.status_hint = QLabel("Monitor issue terbaru dan prioritaskan kamera dengan downtime terpanjang")
        self.status_hint.setStyleSheet("""
            QLabel {
                color: #D8E3F5;
                font-size: 13px;
                background-color: rgba(255, 255, 255, 0.05);
                padding: 10px;
                border-radius: 6px;
            }
        """)
        control_row.addWidget(self.status_hint, 1)
        main_layout.addLayout(control_row)

        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(12)
        self.table_widget.setHorizontalHeaderLabels([
            "Detected At",
            "Camera Index",
            "Camera Name",
            "IP Address",
            "RTSP Source",
            "Last Check",
            "Downtime",
            "Problem",
            "Impact",
            "Ping Result",
            "Status",
            "Action"
        ])
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_widget.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_widget.setStyleSheet("""
            QTableWidget {
                gridline-color: #2d3959;
                background-color: #171E2F;
                border: 1px solid #2A3550;
                border-radius: 8px;
                font-size: 12px;
                color: #E8ECF7;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #1F2740;
            }
            QTableWidget::item:selected {
                background-color: #394B8A;
                color: #FFFFFF;
            }
            QHeaderView::section {
                background-color: #26365C;
                color: #F7FAFF;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 13px;
            }
            QTableWidget::item:alternate {
                background-color: #1B2439;
            }
        """)
        self.table_widget.setColumnWidth(0, 150)
        self.table_widget.setColumnWidth(1, 110)
        self.table_widget.setColumnWidth(2, 130)
        self.table_widget.setColumnWidth(3, 130)
        self.table_widget.setColumnWidth(4, 280)
        self.table_widget.setColumnWidth(5, 150)
        self.table_widget.setColumnWidth(6, 105)
        self.table_widget.setColumnWidth(7, 260)
        self.table_widget.setColumnWidth(8, 220)
        self.table_widget.setColumnWidth(9, 130)
        self.table_widget.setColumnWidth(10, 110)
        self.table_widget.setColumnWidth(11, 110)
        self.table_widget.horizontalHeader().setStretchLastSection(False)

        self.table_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table_widget.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table_widget.setMinimumSize(0, 0)
        self.table_widget.setMaximumHeight(620)
        self.table_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main_layout.addWidget(self.table_widget)

        self.counting_records_label = QLabel(f"Total Records: {self.table_widget.rowCount()}")
        self.counting_records_label.setAlignment(Qt.AlignCenter)
        self.counting_records_label.setStyleSheet("""
            QLabel {
                color: #E8ECF7;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                border-radius: 6px;
                background-color: rgba(255, 255, 255, 0.06);
            }
        """)
        main_layout.addWidget(self.counting_records_label)

        main_layout.addStretch()

        self.setLayout(main_layout)
        self.refresh_button.clicked.connect(self.refresh_camera_data)
        self.refresh_camera_data()

    def create_summary_card(self, title, value, accent_color):
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: #18213A;
                border: 1px solid #2E3B60;
                border-left: 4px solid {accent_color};
                border-radius: 8px;
            }}
        """)
        frame.setMinimumHeight(92)

        card_layout = QVBoxLayout(frame)
        card_layout.setContentsMargins(12, 10, 12, 10)
        card_layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #9FB0D3; font-size: 12px; font-weight: 600;")
        value_label = QLabel(value)
        value_label.setStyleSheet(f"color: {accent_color}; font-size: 24px; font-weight: bold;")
        value_label.setProperty("metricLabel", True)

        card_layout.addWidget(title_label)
        card_layout.addWidget(value_label)

        return frame

    def update_summary_cards(self, data):
        offline_count = len(data)
        monitored_count = self.total_cameras
        network_related = len({row[3] for row in data})
        longest_downtime = "00:00:00"
        max_seconds = -1

        for row in data:
            seconds = self.to_seconds(row[6])
            if seconds > max_seconds:
                max_seconds = seconds
                longest_downtime = row[6]

        self.set_card_value(self.card_total_monitored, str(monitored_count))
        self.set_card_value(self.card_offline, str(offline_count))
        self.set_card_value(self.card_longest, longest_downtime)
        self.set_card_value(self.card_network_issue, str(network_related))

        self.title_label.setText(
            f"⚠️ CRITICAL CAMERA LOSS CONNECTION - {offline_count} Cameras Offline"
        )
        if offline_count > 0:
            self.status_hint.setText("Kamera di bawah ini gagal di-ping. Periksa power, switch, kabel LAN, dan akses RTSP.")
        else:
            self.status_hint.setText("Semua kamera pada config saat ini terhubung normal.")

    def set_card_value(self, card_frame, value):
        value_label = card_frame.findChildren(QLabel)[1]
        value_label.setText(value)

    def to_seconds(self, hhmmss_text):
        try:
            hours, minutes, seconds = hhmmss_text.split(":")
            return int(hours) * 3600 + int(minutes) * 60 + int(seconds)
        except (ValueError, AttributeError):
            return 0

    def format_duration(self, start_dt, end_dt):
        total_seconds = max(0, int((end_dt - start_dt).total_seconds()))
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def parse_datetime_text(self, datetime_text):
        try:
            return datetime.strptime(str(datetime_text), "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError):
            return None

    def get_config_path(self):
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs", "config_camera.json")

    def extract_camera_ip(self, camera_source):
        if camera_source is None:
            return None

        value = str(camera_source).strip()
        if not value:
            return None

        if "://" in value:
            parsed = urlparse(value)
            return parsed.hostname

        if ":" in value:
            return value.split(":", 1)[0].strip()

        return value

    def load_camera_config(self):
        try:
            with open(self.get_config_path(), "r") as file_handle:
                config = json.load(file_handle)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

        camera_entries = []
        for index in range(1, 5):
            camera_key = f"camera_{index}"
            camera_source = str(config.get(camera_key, "")).strip()
            camera_ip = self.extract_camera_ip(camera_source)
            if not camera_source or not camera_ip:
                continue

            camera_entries.append({
                "index": f"IDX-{index:02d}",
                "name": f"CAM-{index:02d}",
                "ip": camera_ip,
                "source": camera_source,
            })

        return camera_entries

    def ping_camera(self, ip_address):
        try:
            response = subprocess.run(
                ["ping", "-n", "1", "-w", "1000", str(ip_address).strip()],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return response.returncode == 0
        except Exception:
            return False

    def build_offline_camera_rows(self):
        now = datetime.now()
        camera_entries = self.load_camera_config()
        self.total_cameras = len(camera_entries)

        if not camera_entries:
            return [[
                now.strftime("%Y-%m-%d %H:%M:%S"),
                "-",
                "No Config",
                "-",
                "config_camera.json",
                now.strftime("%Y-%m-%d %H:%M:%S"),
                "00:00:00",
                "No valid camera URL/IP found in config_camera.json.",
                "Camera monitoring signal cannot be verified.",
                "CONFIG ERROR",
                "CRITICAL",
            ]]

        active_offline_ips = set()
        offline_rows = []

        for camera_entry in camera_entries:
            camera_ip = camera_entry["ip"]
            is_connected = self.ping_camera(camera_ip)
            if is_connected:
                self._offline_since_by_ip.pop(camera_ip, None)
                continue

            active_offline_ips.add(camera_ip)
            offline_since = self._offline_since_by_ip.setdefault(camera_ip, now)
            downtime = self.format_duration(offline_since, now)
            offline_rows.append([
                offline_since.strftime("%Y-%m-%d %H:%M:%S"),
                camera_entry["index"],
                camera_entry["name"],
                camera_entry["ip"],
                camera_entry["source"],
                now.strftime("%Y-%m-%d %H:%M:%S"),
                downtime,
                "Ping timeout or host unreachable. Stream endpoint cannot be reached.",
                "Live safety monitoring and evidence capture are unavailable for this camera.",
                "PING FAILED",
                "CRITICAL",
            ])

        for known_ip in list(self._offline_since_by_ip.keys()):
            if known_ip not in active_offline_ips:
                self._offline_since_by_ip.pop(known_ip, None)

        return offline_rows

    def refresh_camera_data(self):
        if self.camera_worker is not None:
            data = self.camera_worker.get_offline_camera_rows()
            self.total_cameras = self.camera_worker.get_total_cameras()
        else:
            data = self.build_offline_camera_rows()

        if not data and self.current_rows and self.isVisible():
            data = self.current_rows

        self.current_rows = data
        self.table_widget.setRowCount(len(data))
        self.table_widget.clearContents()

        for row_idx, row_data in enumerate(data):
            for col_idx, value in enumerate(row_data):
                item = QTableWidgetItem(str(value))
                if col_idx == 10:
                    item.setTextAlignment(Qt.AlignCenter)
                    if value == "CRITICAL":
                        item.setBackground(QColor("#5F2C36"))
                        item.setForeground(QColor("#FFD9D9"))
                    elif value == "HIGH":
                        item.setBackground(QColor("#5E4625"))
                        item.setForeground(QColor("#FFE9BF"))
                elif col_idx == 9:
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setBackground(QColor("#49341F"))
                    item.setForeground(QColor("#FFE7C2"))
                self.table_widget.setItem(row_idx, col_idx, item)

            action_button = QPushButton("Refresh")
            action_button.setStyleSheet("""
                QPushButton {
                    background-color: #2B6AE6;
                    color: #FFFFFF;
                    border: 1px solid #1E4EA8;
                    border-radius: 4px;
                    font-size: 10px;
                    font-weight: bold;
                    padding: 4px 8px;
                    min-height: 24px;
                }
                QPushButton:hover {
                    background-color: #3A79FF;
                }
            """)
            action_button.clicked.connect(self.refresh_camera_data)
            self.table_widget.setCellWidget(row_idx, 11, action_button)
            self.table_widget.setRowHeight(row_idx, 42)

        self.counting_records_label.setText(f"Total Records: {len(data)}")
        self.update_summary_cards(data)

    def update_live_downtime(self):
        if not self.current_rows:
            return

        now = datetime.now()
        has_changes = False

        for row_index, row_data in enumerate(self.current_rows):
            detected_at = self.parse_datetime_text(row_data[0])
            if detected_at is None:
                continue

            updated_downtime = self.format_duration(detected_at, now)
            if row_data[6] == updated_downtime:
                continue

            row_data[6] = updated_downtime
            downtime_item = self.table_widget.item(row_index, 6)
            if downtime_item is not None:
                downtime_item.setText(updated_downtime)
            has_changes = True

        if has_changes:
            self.update_summary_cards(self.current_rows)

    def closeEvent(self, event):
        if self.downtime_thread is not None and self.downtime_thread.isRunning():
            self.downtime_thread.stop()
        super().closeEvent(event)