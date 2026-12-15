import sys
import os
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from views.view_dialog_responsive import ResponsiveDialog
from backend.back_data_violation import BackDataViolation
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_barcode_unlock_violation import ViewDialogBarcodeUnlockViolation
from views.view_dialog_reason import ViewDialogReason

def _frame_to_pixmap(frame, max_size):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    image = QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(image).scaled(max_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


class ViolationImageDialog(QDialog):
    def __init__(self, title, frame, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        layout = QVBoxLayout(self)
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        label.setPixmap(_frame_to_pixmap(frame, QSize(1100, 650)))
        layout.addWidget(label)


class ViolationVideoDialog(QDialog):
    """Decodes a video blob to a temp file and plays it with OpenCV."""

    def __init__(self, title, video_bytes, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self._capture = None
        self._temp_path = None

        layout = QVBoxLayout(self)
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setMinimumSize(960, 540)
        layout.addWidget(self.video_label)
        self.toggle_button = QPushButton("Pause")
        self.toggle_button.clicked.connect(self.toggle_playback)
        layout.addWidget(self.toggle_button)

        import tempfile
        fd, self._temp_path = tempfile.mkstemp(suffix=".mp4")
        with os.fdopen(fd, "wb") as f:
            f.write(video_bytes)

        self._capture = cv2.VideoCapture(self._temp_path)
        fps = self._capture.get(cv2.CAP_PROP_FPS) or 30.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._next_frame)
        self._timer.start(int(1000 / max(1.0, fps)))

    def toggle_playback(self):
        if self._timer.isActive():
            self._timer.stop()
            self.toggle_button.setText("Play")
        else:
            self._timer.start()
            self.toggle_button.setText("Pause")

    def _next_frame(self):
        ok, frame = self._capture.read()
        if not ok:
            # Loop the clip.
            self._capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return
        self.video_label.setPixmap(_frame_to_pixmap(frame, self.video_label.size()))

    def done(self, result):
        self._timer.stop()
        if self._capture is not None:
            self._capture.release()
        if self._temp_path and os.path.exists(self._temp_path):
            try:
                os.remove(self._temp_path)
            except OSError:
                pass
        super().done(result)


class DurationTickThread(QThread):
    tick = pyqtSignal()

    def run(self):
        while not self.isInterruptionRequested():
            self.msleep(1000)
            if not self.isInterruptionRequested():
                self.tick.emit()

    def stop(self):
        self.requestInterruption()
        self.wait(2000)


class AutoRefreshThread(QThread):
    """Polls the database off the UI thread and emits the rows only when they change."""
    rows_ready = pyqtSignal(list)

    def __init__(self, violation_backend, interval_ms=200, parent=None, emit_unchanged=False):
        super().__init__(parent)
        self._violation_backend = violation_backend
        self._interval = interval_ms
        self._last = None
        self._emit_unchanged = emit_unchanged

    def run(self):
        while not self.isInterruptionRequested():
            rows = self._violation_backend.fetch_violations()
            if rows is not None and not self.isInterruptionRequested():
                snapshot = [tuple(str(v) for v in r) for r in rows]
                if self._emit_unchanged or snapshot != self._last:
                    self._last = snapshot
                    self.rows_ready.emit([tuple(r) for r in rows])
            self.msleep(self._interval)

    def stop(self):
        self.requestInterruption()
        self.wait()


class ViewDialogViolation(ResponsiveDialog):
    _persisted_log_html = ""

    def __init__(self, parent=None, initial_rows=None):
        super().__init__(parent)
        self.setWindowTitle("⚠️ CRITICAL VIOLATION ALERT - All Records")
        self.setFixedSize(1500, 850)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        # self.setWindowFlags(Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
        self.setModal(True)

        # Gradient background
        palette = QPalette()
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#2b0d10"))
        gradient.setColorAt(1.0, QColor("#4a1318"))
        gradient.setColorAt(0.5, QColor("#ffffff"))
        gradient.setSpread(QLinearGradient.PadSpread)
        palette.setBrush(QPalette.Window, QBrush(gradient))
        self.setAutoFillBackground(True)
        self.setPalette(palette)

        self.initUI()
        
        # Database operations are kept in the backend layer.
        self.violation_backend = BackDataViolation()
        self._occurrences = []
        self._last_signature = None
        self.violation_ids = []
        if initial_rows is None:
            self.load_data_violation()
        else:
            self.render_violations(initial_rows, force=True)

        # Thread that ticks every second to keep the Duration column running
        self._duration_thread = DurationTickThread(self)
        self._duration_thread.tick.connect(self.update_durations)
        self._duration_thread.start()

        # Background thread that polls the database (200 ms) and pushes changed rows to the UI
        self._autorefresh_thread = AutoRefreshThread(
            self.violation_backend, interval_ms=200, parent=self
        )
        self._autorefresh_thread.rows_ready.connect(self.on_auto_refresh_rows)
        self._autorefresh_thread.start()
    

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)

        # Title Label
        self.title_label = title_label = QLabel()
        self._update_title(0, [])
        title_label.setStyleSheet("""
            QLabel {
                color: #ffffff;
                background-color: #c0392b;
                font-size: 24px;
                font-weight: bold;
                padding: 15px;
                border-radius: 8px;
                margin-bottom: 15px;
                border: 3px solid #f1c40f;
            }
        """)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        layout.addWidget(title_label)
        
        # Refresh Button
        layout_button = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh Data")
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: #1c1f2b;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #f1c40f;
            }
        """)
        layout_button.addWidget(self.refresh_button)
        self.refresh_button.clicked.connect(self.refresh_data)
        self.refresh_button.setCursor(Qt.PointingHandCursor)
        
        # unlock button
        self.unlock_button = QPushButton("Unlock Violation")
        self.unlock_button.setStyleSheet("""
            QPushButton {
                background-color: #8e1b1b;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.unlock_button.setCursor(Qt.PointingHandCursor)
        layout_button.addWidget(self.unlock_button)
        layout.addLayout(layout_button)
        self.unlock_button.clicked.connect(self.show_unlock_violation_dialog)

        # Single tree view: records grouped by zone, each record is one row with columns
        self.table_widget = QTreeWidget()
        self.table_widget.setColumnCount(10)
        self.table_widget.setHeaderLabels([
            "No.", "Date", "Time", "Duration", "CAM", "Zone", "Code", "Description", "Image", "Video"
        ])
        self.table_widget.setRootIsDecorated(True)
        self.table_widget.setIndentation(22)
        self.table_widget.setUniformRowHeights(False)
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_widget.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_widget.setStyleSheet("""
            QTreeWidget {
                background-color: #1c1f2b;
                color: #ffffff;
                font-size: 14px;
                border: 2px solid #e74c3c;
                border-radius: 6px;
            }
            QTreeWidget::item:selected {
                background-color: #e74c3c;
                color: #ffffff;
            }
            QHeaderView::section {
                background-color: #8e1b1b;
                color: #ffffff;
                padding: 10px;
                border: none;
                border-right: 1px solid #c0392b;
                font-weight: bold;
                font-size: 14px;
            }
        """)
        for col, width in enumerate((70, 120, 110, 120, 90, 90, 100, 410, 130, 130)):
            self.table_widget.setColumnWidth(col, width)
        self.table_widget.header().setStretchLastSection(True)
        self.table_widget.header().setDefaultAlignment(Qt.AlignCenter)
        self.table_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.table_widget)

        self.counting_records_label = QLabel(f"Total Records: {self.table_widget.topLevelItemCount()}")
        self.counting_records_label.setAlignment(Qt.AlignCenter)
        self.counting_records_label.setStyleSheet("""
            QLabel {
                color: #8e1b1b;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
        """)
        layout.addWidget(self.counting_records_label)

        self.setLayout(layout)
        
    # View unlock violation
    def show_unlock_violation_dialog(self):
        """Open the modal barcode prompt for unlocking a violation."""
        dialog = ViewDialogBarcodeUnlockViolation(self)
        if dialog.exec_() != QDialog.Accepted:
            return

        self.unlock_reason = dialog.reason
        self.unlock_user = dialog.user
        
    
    def load_data_violation(self):
        """Manual/initial load: fetch violation rows and render them."""
        rows = self.violation_backend.fetch_violations()
        if rows is None:
            ViewDialogMessageBox.critical("Database Connection", "Failed to load violation data.")
            return
        self.render_violations(rows, force=True)

    def on_auto_refresh_rows(self, rows):
        """Slot for rows fetched by the background thread; re-renders only when data changed."""
        self.render_violations(rows)

    def render_violations(self, rows, force=False):
        """Render rows grouped by zone, keeping scroll position and expanded groups."""
        signature = [tuple(str(v) for v in r) for r in rows]
        if not force and signature == self._last_signature:
            return
        self._last_signature = signature
        self.violation_ids = [r[0] for r in rows]

        scroll_pos = self.table_widget.verticalScrollBar().value()
        collapsed_zones = set()
        for i in range(self.table_widget.topLevelItemCount()):
            group = self.table_widget.topLevelItem(i)
            if not group.isExpanded():
                collapsed_zones.add(group.data(0, Qt.UserRole))

        button_style = """
            QPushButton {
                background-color: #c0392b; color: #FFFFFF;
                border: 1px solid #7b241c; border-radius: 3px;
                font-size: 12px; font-weight: bold; padding: 2px 6px; min-height: 18px;
            }
            QPushButton:hover { background-color: #e74c3c; }
        """
        row_brush = QBrush(QColor("#3b1f24"))
        group_brush = QBrush(QColor("#c0392b"))

        self._occurrences = []
        self.table_widget.clear()
        groups = {}
        zone_counts = {}
        for fid, occurred, cam, zone, code, desc in rows:
            zone_key = str(zone or "-")
            zone_counts[zone_key] = zone_counts.get(zone_key, 0) + 1
            row_number = zone_counts[zone_key]
            group = groups.get(zone_key)
            if group is None:
                group = QTreeWidgetItem(self.table_widget)
                group.setFirstColumnSpanned(True)
                group.setFont(0, QFont("Arial", 13, QFont.Bold))
                for col in range(self.table_widget.columnCount()):
                    group.setBackground(col, group_brush)
                    group.setForeground(col, QBrush(QColor("#ffffff")))
                group.setSizeHint(0, QSize(0, 40))
                group.setData(0, Qt.UserRole, zone_key)
                groups[zone_key] = group

            if isinstance(occurred, datetime):
                date_text, time_text = occurred.strftime("%Y-%m-%d"), occurred.strftime("%H:%M:%S")
            else:
                date_text, time_text = str(occurred or ""), ""
            values = [row_number, date_text, time_text, "", cam, zone, code, desc]
            item = QTreeWidgetItem(group, ["" if v is None else str(v) for v in values])
            for col_idx in range(len(values)):
                item.setBackground(col_idx, row_brush)
                if col_idx != 7:
                    item.setTextAlignment(col_idx, Qt.AlignCenter)
            item.setForeground(3, QBrush(QColor("#ff6b6b")))
            item.setSizeHint(0, QSize(0, 48))
            if isinstance(occurred, datetime):
                self._occurrences.append((item, occurred))

            image_button = QPushButton("View Image")
            image_button.setStyleSheet(button_style)
            image_button.clicked.connect(lambda _=False, f=fid: self.show_image(f))
            self.table_widget.setItemWidget(item, 8, self._center_widget(image_button))

            video_button = QPushButton("Play Video")
            video_button.setStyleSheet(button_style)
            video_button.clicked.connect(lambda _=False, f=fid: self.play_video(f))
            self.table_widget.setItemWidget(item, 9, self._center_widget(video_button))

        for zone_key, group in groups.items():
            group.setText(0, f"⚠️ ZONE {zone_key} - {group.childCount()} VIOLATION(S)")
            group.setExpanded(zone_key not in collapsed_zones)

        self.table_widget.verticalScrollBar().setValue(scroll_pos)
        self._update_title(
            len(groups),
            list(groups),
        )
        self.counting_records_label.setText(f"Total Records: {len(rows)}")
        self.update_durations()

    def _update_title(self, violation_count, zone_summaries):
        """Show how many zones currently contain violations."""
        zones = ", ".join(zone_summaries) if zone_summaries else "-"
        self.title_label.setText(
            f"⚠️ CRITICAL VIOLATION ALERT - {violation_count} Violations in Zone {zones}"
        )

    @staticmethod
    def _center_widget(widget):
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        box = QHBoxLayout(container)
        box.setContentsMargins(4, 6, 4, 6)
        box.setAlignment(Qt.AlignCenter)
        box.addWidget(widget)
        return container

    def update_durations(self):
        """Show elapsed time since each violation (Now - Time) as HH:MM:SS."""
        now = datetime.now()
        for item, occurred in self._occurrences:
            total = max(0, int((now - occurred).total_seconds()))
            days, rem = divmod(total, 86400)
            hours, rem = divmod(rem, 3600)
            minutes, seconds = divmod(rem, 60)
            text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            if days:
                text = f"{days}d {text}"
            item.setText(3, text)

    def done(self, result):
        self._stop_threads()
        super().done(result)

    def closeEvent(self, event):
        self._stop_threads()
        super().closeEvent(event)

    def _stop_threads(self):
        self._autorefresh_thread.stop()
        self._duration_thread.stop()

    def _fetch_blob(self, fid, media_type):
        return self.violation_backend.fetch_violation_blob(fid, media_type)

    def show_image(self, fid):
        data = self._fetch_blob(fid, "image")
        if not data:
            ViewDialogMessageBox.warning("Image", "No image stored for this violation.")
            return
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            ViewDialogMessageBox.error("Image", "Failed to decode the stored image.")
            return
        ViolationImageDialog(f"Violation #{fid} - Image", frame, self).exec_()

    def play_video(self, fid):
        data = self._fetch_blob(fid, "video")
        if not data:
            ViewDialogMessageBox.warning("Video", "No video stored for this violation.")
            return
        ViolationVideoDialog(f"Violation #{fid} - Video", data, self).exec_()

    def refresh_data(self):
        self.load_data_violation()

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     dialog = ViewDialogViolation()
#     dialog.show()
#     sys.exit(app.exec_())