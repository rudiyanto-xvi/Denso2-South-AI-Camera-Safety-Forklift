import os
import sys
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from views.view_dialog_responsive import ResponsiveDialog
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_violation import ViolationImageDialog, ViolationVideoDialog
from views.view_dialog_filter_record import ViewDialogFilterRecord
from views.view_dialog_reason import ViewDialogReason
from views.view_dialog_barcode_auth import ViewDialogBarcodeAuth
from backend.back_activity_logger import ActivityLogger
from backend.back_records import BackRecords


class ClickableThumbnail(QLabel):
    clicked = pyqtSignal()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class HistoryLoadSignals(QObject):
    completed = pyqtSignal(object, object, int)
    failed = pyqtSignal(str)


class HistoryLoadTask(QRunnable):
    def __init__(self, filters, cases, page, page_size, cached_keys):
        super().__init__()
        self.signals = HistoryLoadSignals()
        self.filters = dict(filters)
        self.cases = cases
        self.page = page
        self.page_size = page_size
        self.cached_keys = set(cached_keys)
        self.cancelled = threading.Event()

    def run(self):
        try:
            records = BackRecords()
            cases = self.cases
            if cases is None:
                cases = records.fetch_cases(self.filters)
                if cases is None:
                    raise RuntimeError("Failed to load history data from the database.")
            if self.cancelled.is_set():
                return

            page_count = max(1, -(-len(cases) // self.page_size))
            page = min(max(1, self.page), page_count)
            start = (page - 1) * self.page_size
            thumbnails = {}
            for case in cases[start:start + self.page_size]:
                for camera in case["cameras"]:
                    for media_type in ("image", "video"):
                        if self.cancelled.is_set():
                            return
                        key = (camera["fid"], media_type)
                        if camera[f"has_{media_type}"] and key not in self.cached_keys:
                            thumbnails[key] = ViewDialogViewRecord._load_media_thumbnail(
                                records, camera, media_type
                            )
            if not self.cancelled.is_set():
                self.signals.completed.emit(cases, thumbnails, page)
        except Exception as error:
            logging.exception("Failed to load history data or thumbnails")
            if not self.cancelled.is_set():
                self.signals.failed.emit(str(error))


class ViewDialogViewRecord(ResponsiveDialog):
    PAGE_SIZE = 10  # cases per page
    THUMBNAIL_SIZE = QSize(128, 76)
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("View Record Violations | AI Camera Safety Forklift Receiving Area")
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setMinimumSize(720, 480)
        self.resize(1500, 900)
        self.setModal(False)

        # Database operations are kept in the backend layer.
        self.back_records = BackRecords()
        self.active_filters = {}
        self.all_cases = []
        self.checked_cases = set()
        self.current_page = 1
        self._rendered_page = 1
        self._thumbnail_cache = {}
        self._load_task = None
        self._closed = False

        self.initUI()
        self._loading_popup = QProgressDialog("Loading history data. Please wait...", "", 0, 0, self)
        self._loading_popup.setWindowTitle("Please Wait")
        self._loading_popup.setWindowModality(Qt.NonModal)
        self._loading_popup.setCancelButton(None)
        self._loading_popup.setWindowFlag(Qt.WindowCloseButtonHint, False)
        self._loading_popup.setMinimumDuration(0)
        self.finished.connect(self._cancel_loading)
        QTimer.singleShot(0, self.load_data)

    def initUI(self):
        self.setStyleSheet("""
            QDialog#responsiveDialog {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #111A2E, stop: 1 #202C45
                );
                color: #DCE8F3;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel#recordEyebrow {
                color: #F3B544;
                font-size: 11px;
                font-weight: 700;
            }
            QLabel#recordTitle {
                color: #F5FAFF;
                font-size: 24px;
                font-weight: 700;
            }
            QLabel#recordSubtitle, QLabel#recordHint {
                color: #B9C9DA;
                font-size: 13px;
            }
            QFrame#recordToolbar, QFrame#recordTableCard, QFrame#recordFooter {
                background-color: rgba(16, 29, 49, 225);
                border: 1px solid rgba(111, 209, 244, 90);
                border-radius: 12px;
            }
            QLabel#sectionTitle {
                color: #EAF4FC;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton {
                min-height: 36px;
                padding: 4px 14px;
                border: none;
                border-radius: 8px;
                background-color: #E6A52E;
                color: #252C40;
                font-weight: 700;
            }
            QPushButton:hover { background-color: #F0B444; }
            QPushButton:disabled {
                background-color: rgba(255, 255, 255, 18);
                color: #7F91A5;
            }
            QPushButton#secondaryButton {
                border: 1px solid rgba(181, 208, 227, 115);
                background-color: rgba(255, 255, 255, 15);
                color: #E3EDF6;
            }
            QPushButton#secondaryButton:hover {
                background-color: rgba(255, 255, 255, 32);
            }
            QPushButton#dangerButton {
                border: 1px solid #E5646C;
                background-color: rgba(229, 100, 108, 35);
                color: #FFB0B5;
            }
            QPushButton#dangerButton:hover {
                background-color: rgba(229, 100, 108, 85);
            }
            QFrame#recordToolbar QPushButton {
                min-height: 32px;
                padding: 3px 9px;
                font-size: 12px;
            }
            QFrame#recordFooter QPushButton {
                min-height: 32px;
                padding: 3px 9px;
                font-size: 12px;
            }
            QTreeWidget {
                background-color: #0D1728;
                alternate-background-color: #121F33;
                color: #DCE8F3;
                border: 1px solid #344B65;
                border-radius: 8px;
                outline: 0;
                selection-background-color: #24496A;
                selection-color: #FFFFFF;
                padding: 4px;
            }
            QTreeWidget::item {
                min-height: 28px;
                padding: 4px 6px;
                border-bottom: 1px solid rgba(111, 145, 176, 35);
            }
            QTreeWidget::item:hover { background-color: #1B2B42; }
            QTreeWidget::item:selected { background-color: #24496A; }
            QHeaderView::section {
                background-color: #1B2B42;
                color: #EAF4FC;
                border: none;
                border-right: 1px solid #344B65;
                border-bottom: 1px solid #49627E;
                padding: 4px 6px;
                font-weight: 700;
            }
            QTreeWidget QScrollBar:vertical,
            QTreeWidget QScrollBar:horizontal {
                background: #101D31;
                border: none;
                border-radius: 4px;
                width: 10px;
                height: 10px;
                margin: 2px;
            }
            QTreeWidget QScrollBar::handle:vertical,
            QTreeWidget QScrollBar::handle:horizontal {
                background: #607A95;
                border-radius: 4px;
                min-height: 28px;
                min-width: 28px;
            }
            QTreeWidget QScrollBar::add-line,
            QTreeWidget QScrollBar::sub-line {
                width: 0;
                height: 0;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(12)

        heading = QVBoxLayout()
        heading.setSpacing(4)
        eyebrow = QLabel("SAFETY MONITORING")
        eyebrow.setObjectName("recordEyebrow")
        self.title = QLabel("Violation History")
        self.title.setObjectName("recordTitle")
        self.title.setWordWrap(True)
        subtitle = QLabel(
            "Review captured events, inspect image and video evidence, and manage records."
        )
        subtitle.setObjectName("recordSubtitle")
        subtitle.setWordWrap(True)
        heading.addWidget(eyebrow)
        heading.addWidget(self.title)
        heading.addWidget(subtitle)
        layout.addLayout(heading)

        toolbar_card = QFrame()
        toolbar_card.setObjectName("recordToolbar")
        toolbar_card_layout = QHBoxLayout(toolbar_card)
        toolbar_card_layout.setContentsMargins(12, 10, 12, 10)
        toolbar_card_layout.setSpacing(8)
        filter_label = QLabel("FILTERS")
        filter_label.setObjectName("sectionTitle")
        toolbar_card_layout.addWidget(filter_label)

        self.btn_filter = QPushButton("Open Filters")
        self.btn_filter.setObjectName("secondaryButton")
        self.btn_filter.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_filter.clicked.connect(self.dialog_open_filter)
        
        self.btn_clear_filters = QPushButton("Clear Filters")
        self.btn_clear_filters.setObjectName("secondaryButton")
        self.btn_clear_filters.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_clear_filters.setEnabled(False)  # Initially disabled
        self.btn_clear_filters.clicked.connect(self.clear_filters)

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setObjectName("secondaryButton")
        self.btn_refresh.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_refresh.clicked.connect(self.load_data)
        
        self.filter_status = QLabel("No filters applied")
        self.filter_status.setObjectName("recordHint")
        self.filter_status.setMinimumWidth(0)
        self.filter_status.setWordWrap(True)
        toolbar_card_layout.addWidget(self.btn_filter)
        toolbar_card_layout.addWidget(self.btn_clear_filters)
        toolbar_card_layout.addWidget(self.btn_refresh)
        toolbar_card_layout.addWidget(self.filter_status, 1)
        layout.addWidget(toolbar_card)

        self.header = ["CHECKBOX", "CASE", "DATE & TIME (OCCURANCE)", "DATE & TIME (UN-LOCKED)", "DURATION (HH:MM:SS)", "CAMERAS", "IMAGES", "VIDEOS", "VIOLATION CODE", "ZONE",
                        "UNLOCKED BY", "REASON", "DESCRIPTION"]
        
        table_card = QFrame()
        table_card.setObjectName("recordTableCard")
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(12, 10, 12, 12)
        table_card_layout.setSpacing(8)
        table_heading = QHBoxLayout()
        section_title = QLabel("Records")
        section_title.setObjectName("sectionTitle")
        self.record_hint = QLabel("Select a case to enable record actions.")
        self.record_hint.setObjectName("recordHint")
        self.record_hint.setWordWrap(False)
        self.record_hint.setMinimumHeight(22)
        self.record_hint.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        table_heading.addWidget(section_title)
        table_heading.addStretch(1)
        table_heading.addWidget(self.record_hint)
        table_card_layout.addLayout(table_heading)

        self.table = QTreeWidget()
        self.table.setMinimumSize(0, 0)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setHeaderLabels(self.header)
        self.table.setAlternatingRowColors(True)
        self.table.setRootIsDecorated(True)
        self.table.setUniformRowHeights(False)
        self.table.header().setMinimumSectionSize(72)
        self.table.header().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.header().setSectionResizeMode(QHeaderView.Interactive)
        self.table.header().setStretchLastSection(False)

        column_widths = (54, 120, 160, 160, 130, 90, 150, 150, 125, 80, 130, 260, 260)
        for column, width in enumerate(column_widths):
            self.table.setColumnWidth(column, width)
        for visual_index, logical_index in enumerate(
            (0, 1, 5, 6, 7, 2, 3, 4, 8, 9, 10, 11, 12)
        ):
            current_visual_index = self.table.header().visualIndex(logical_index)
            self.table.header().moveSection(current_visual_index, visual_index)
        table_card_layout.addWidget(self.table, 1)
        layout.addWidget(table_card, 1)

        footer_card = QFrame()
        footer_card.setObjectName("recordFooter")
        pagination_layout = QHBoxLayout(footer_card)
        pagination_layout.setContentsMargins(12, 8, 12, 8)
        pagination_layout.setSpacing(8)
        self.btn_prev = QPushButton("Previous")
        self.btn_prev.setObjectName("secondaryButton")
        self.btn_prev.clicked.connect(self.prev_page)
        self.btn_prev.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_next = QPushButton("Next")
        self.btn_next.setObjectName("secondaryButton")
        self.btn_next.clicked.connect(self.next_page)
        self.btn_next.setCursor(QCursor(Qt.PointingHandCursor))

        self.page_label = QLabel("Page 1")
        self.page_label.setObjectName("recordHint")
        self.page_label.setAlignment(Qt.AlignCenter)

        self.btn_exit = QPushButton("Back")
        self.btn_exit.setObjectName("secondaryButton")
        self.btn_exit.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_exit.clicked.connect(self.reject)

        pagination_layout.addWidget(self.btn_exit)
        pagination_layout.addWidget(self.btn_prev)
        pagination_layout.addWidget(self.btn_next)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addStretch()

        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setObjectName("dangerButton")
        self.btn_delete.setCursor(QCursor(Qt.PointingHandCursor))

        self.btn_export = QPushButton("Export")
        self.btn_export.setObjectName("secondaryButton")
        self.btn_export.setCursor(QCursor(Qt.PointingHandCursor))

        self.btn_edit_reason = QPushButton("Edit Reason")
        self.btn_edit_reason.setObjectName("secondaryButton")
        self.btn_edit_reason.setCursor(QCursor(Qt.PointingHandCursor))

        pagination_layout.addWidget(self.btn_delete)
        pagination_layout.addWidget(self.btn_export)
        pagination_layout.addWidget(self.btn_edit_reason)
        self.btn_delete.clicked.connect(self.delete_selected)
        self.btn_export.clicked.connect(self.export_to_excel)
        self.btn_edit_reason.clicked.connect(self.edit_reason_selected)
        self.table.itemChanged.connect(self.on_item_changed)

        layout.addWidget(footer_card)

        self.setLayout(layout)

    def dialog_open_filter(self):
        """ Open dialog for filtering the displayed records. """
        options = self.back_records.fetch_filter_options()
        if options is None:
            ViewDialogMessageBox.critical("Database Connection", "Failed to load filter options.", self)
            return

        dialog = ViewDialogFilterRecord(self, options, self.active_filters)
        if dialog.exec_() == QDialog.Accepted:
            self.active_filters = dialog.filters
            self.update_filter_status()
            self.load_data()

    def clear_filters(self):
        self.active_filters = {}
        self.update_filter_status()
        self.load_data()

    def update_filter_status(self):
        """Show the active filters next to the buttons and toggle Clear Filters."""
        labels = {
            "zone": "Zone", "camera": "Camera", "code": "Code", "unlocked_by": "Unlocked By",
            "keyword": "Keyword", "occurance_from": "Occurance From", "occurance_to": "Occurance To",
            "unlocked_from": "Un-locked From", "unlocked_to": "Un-locked To",
        }
        parts = []
        for key, label in labels.items():
            value = self.active_filters.get(key)
            if value is not None:
                parts.append(f"{label}: {self._format_datetime(value)}")
        self.btn_clear_filters.setEnabled(bool(parts))
        self.filter_status.setText(" | ".join(parts) if parts else "No filters applied")
        
    def clear_filter(self):
        """ Clear the applied filters on the displayed records and refresh the table. """
        self.active_filters = {}
        self.update_filter_status()
        self.load_data()

    @staticmethod
    def _format_datetime(value):
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        return "" if value is None else str(value)

    @staticmethod
    def _format_case(zone):
        """Case label such as 'Zone A'."""
        zone = str(zone or "-").strip()
        if zone.lower().startswith("zone"):
            zone = zone[4:].strip() or "-"
        return f"Zone {zone.upper()}"

    @staticmethod
    def _format_duration(seconds):
        """Format seconds as HH:MM:SS (e.g. 21:03:54); hours may exceed 24."""
        if seconds is None:
            return ""
        total = max(0, int(seconds))
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def load_data(self):
        """Fetch history and the current page's previews off the UI thread."""
        self._start_loading(reload_cases=True)

    def _start_loading(self, reload_cases):
        if self._closed or self._load_task is not None:
            return

        cases = None if reload_cases else self.all_cases
        cached_keys = () if reload_cases else self._thumbnail_cache
        task = HistoryLoadTask(
            self.active_filters, cases, self.current_page, self.PAGE_SIZE, cached_keys
        )
        task.signals.completed.connect(self._history_loaded)
        task.signals.failed.connect(self._history_load_failed)
        self._load_task = task
        self._reload_cases = reload_cases
        self._set_loading(True)
        self._loading_popup.show()
        QThreadPool.globalInstance().start(task)

    def _set_loading(self, loading):
        for control in (
            self.table, self.btn_filter, self.btn_refresh,
            self.btn_delete, self.btn_export, self.btn_edit_reason,
        ):
            control.setEnabled(not loading)
        self.btn_clear_filters.setEnabled(not loading and bool(self.active_filters))
        self.btn_prev.setEnabled(not loading and self.current_page > 1)
        self.btn_next.setEnabled(not loading and self.current_page < self._page_count())

    def _cancel_loading(self, _result):
        self._closed = True
        if self._load_task is not None:
            self._load_task.cancelled.set()
        self._loading_popup.hide()

    def _history_loaded(self, cases, thumbnails, page):
        if self._closed:
            return
        self._load_task = None
        self._loading_popup.hide()
        if self._reload_cases:
            self._thumbnail_cache.clear()
        self._thumbnail_cache.update(thumbnails)
        self.all_cases = cases
        self.current_page = page
        record_count = sum(len(case["cameras"]) for case in cases)
        case_label = "case" if len(cases) == 1 else "cases"
        record_label = "record" if record_count == 1 else "records"
        self.record_hint.setText(
            f"{len(cases)} {case_label} | {record_count} {record_label}"
        )
        self.checked_cases &= {self._case_key(c) for c in cases}
        self._set_loading(False)
        self.render_page()

    def _history_load_failed(self, error):
        if self._closed:
            return
        self._load_task = None
        self._loading_popup.hide()
        self.current_page = self._rendered_page
        self._set_loading(False)
        ViewDialogMessageBox.critical(
            "Database Connection", f"Failed to load history data or previews:\n{error}", self
        )

    @staticmethod
    def _case_key(case):
        return (case["zone"], case["unlocked"])

    def _page_count(self):
        return max(1, -(-len(self.all_cases) // self.PAGE_SIZE))

    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.render_page()

    def next_page(self):
        if self.current_page < self._page_count():
            self.current_page += 1
            self.render_page()

    def render_page(self):
        """Render the cases of the current page, one child row per camera."""
        self.current_page = min(max(1, self.current_page), self._page_count())
        start = (self.current_page - 1) * self.PAGE_SIZE
        cases = self.all_cases[start:start + self.PAGE_SIZE]

        if any(
            camera[f"has_{media_type}"]
            and (camera["fid"], media_type) not in self._thumbnail_cache
            for case in cases
            for camera in case["cameras"]
            for media_type in ("image", "video")
        ):
            self._start_loading(reload_cases=False)
            return

        self.page_label.setText(
            f"Page {self.current_page} / {self._page_count()}  ({len(self.all_cases)} cases)"
        )
        self.btn_prev.setEnabled(self.current_page > 1)
        self.btn_next.setEnabled(self.current_page < self._page_count())

        self.table.blockSignals(True)
        self.table.clear()

        for data in cases:
            case_key = self._case_key(data)
            parent_item = QTreeWidgetItem(self.table)
            parent_item.setFlags(parent_item.flags() | Qt.ItemIsUserCheckable)
            parent_item.setCheckState(0, Qt.Checked if case_key in self.checked_cases else Qt.Unchecked)
            parent_item.setData(1, Qt.UserRole, case_key)
            parent_item.setText(1, self._format_case(data["zone"]))            # CASE
            parent_item.setText(2, self._format_datetime(data["occurance"]))   # DATE & TIME (OCCURANCE)
            parent_item.setText(3, self._format_datetime(data["unlocked"]))    # DATE & TIME (UN-LOCKED)
            parent_item.setText(4, self._format_duration(data["duration"]))    # DURATION (HH:MM:SS)
            parent_item.setTextAlignment(1, Qt.AlignCenter)

            # Child items: one row per camera
            for cam in data["cameras"]:
                child_item = QTreeWidgetItem(parent_item)
                child_item.setText(2, self._format_datetime(cam["occurance"]))
                child_item.setText(3, self._format_datetime(data["unlocked"]))
                child_item.setText(4, self._format_duration(cam["duration"]))
                child_item.setText(5, cam["camera"] or "")
                child_item.setText(8, cam["code"] or "")
                child_item.setText(9, cam["zone"] or "")
                child_item.setText(10, cam["unlocked_by"] or "")
                child_item.setText(11, cam["reason"] or "")
                child_item.setText(12, cam["description"] or "")
                child_item.setSizeHint(6, QSize(140, 84))
                child_item.setSizeHint(7, QSize(140, 84))

                fid = cam["fid"]
                if cam["has_image"]:
                    image_thumbnail = self._create_media_thumbnail(cam, "image")
                    if image_thumbnail.pixmap() is not None:
                        image_thumbnail.clicked.connect(
                            lambda f=fid: self.fullscreen_image(f)
                        )
                    self.table.setItemWidget(child_item, 6, image_thumbnail)
                else:
                    child_item.setText(6, "No image")
                    child_item.setTextAlignment(6, Qt.AlignCenter)

                if cam["has_video"]:
                    video_thumbnail = self._create_media_thumbnail(cam, "video")
                    if video_thumbnail.pixmap() is not None:
                        video_thumbnail.clicked.connect(
                            lambda f=fid: self.play_video(f)
                        )
                    self.table.setItemWidget(child_item, 7, video_thumbnail)
                else:
                    child_item.setText(7, "No video")
                    child_item.setTextAlignment(7, Qt.AlignCenter)

            parent_item.setExpanded(True)

        self.table.blockSignals(False)
        self._rendered_page = self.current_page

    def _create_media_thumbnail(self, camera_record, media_type):
        cache_key = (camera_record["fid"], media_type)
        image = self._thumbnail_cache[cache_key]
        thumbnail = ClickableThumbnail()
        thumbnail.setAlignment(Qt.AlignCenter)
        thumbnail.setFixedSize(self.THUMBNAIL_SIZE)
        thumbnail.setStyleSheet(
            "QLabel { background-color: #081323; border: 1px solid #49627E; "
            "border-radius: 6px; padding: 3px; }"
        )
        media_label = "Image" if media_type == "image" else "Video"
        if image is None:
            thumbnail.setText(f"{media_label} preview unavailable")
            thumbnail.setToolTip(f"The {media_label.lower()} file could not be previewed.")
            thumbnail.setCursor(QCursor(Qt.ArrowCursor))
            return thumbnail

        pixmap = QPixmap.fromImage(image)
        if media_type == "video":
            pixmap = self._add_video_play_overlay(pixmap)
        thumbnail.setPixmap(pixmap)
        thumbnail.setToolTip(f"Click to view {media_label.lower()}")
        thumbnail.setCursor(QCursor(Qt.PointingHandCursor))
        return thumbnail

    @staticmethod
    def _load_media_thumbnail(back_records, camera_record, media_type):
        media_path = camera_record.get(f"{media_type}_path")
        if media_path:
            resolved_path = os.fsdecode(media_path).strip()
            if resolved_path and not os.path.isabs(resolved_path):
                resolved_path = os.path.join(project_root, resolved_path)
            if resolved_path and os.path.isfile(resolved_path):
                if media_type == "video":
                    frame = ViewDialogViewRecord._read_video_frame(resolved_path)
                else:
                    frame = cv2.imread(resolved_path, cv2.IMREAD_COLOR)
                if frame is not None:
                    return ViewDialogViewRecord._frame_to_thumbnail(frame)

        data = back_records.fetch_record_blob(camera_record["fid"], media_type)
        if not data:
            return None
        if media_type == "image":
            frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        else:
            frame = ViewDialogViewRecord._read_video_frame_from_bytes(data)
        return ViewDialogViewRecord._frame_to_thumbnail(frame) if frame is not None else None

    @staticmethod
    def _read_video_frame(video_path):
        capture = cv2.VideoCapture(video_path)
        try:
            success, frame = capture.read()
            return frame if success else None
        finally:
            capture.release()

    @staticmethod
    def _read_video_frame_from_bytes(video_bytes):
        import tempfile

        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as media_file:
                media_file.write(video_bytes)
                temporary_path = media_file.name
            return ViewDialogViewRecord._read_video_frame(temporary_path)
        finally:
            if temporary_path and os.path.exists(temporary_path):
                os.remove(temporary_path)

    @staticmethod
    def _frame_to_thumbnail(frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width = rgb_frame.shape[:2]
        image = QImage(
            rgb_frame.data,
            width,
            height,
            rgb_frame.strides[0],
            QImage.Format_RGB888,
        ).copy()
        return image.scaled(
            ViewDialogViewRecord.THUMBNAIL_SIZE - QSize(8, 8),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

    @staticmethod
    def _add_video_play_overlay(pixmap):
        pixmap = QPixmap(pixmap)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        center = pixmap.rect().center()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(8, 19, 35, 185))
        painter.drawEllipse(center, 18, 18)
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawPolygon(
            QPolygon([
                QPoint(center.x() - 5, center.y() - 8),
                QPoint(center.x() - 5, center.y() + 8),
                QPoint(center.x() + 8, center.y()),
            ])
        )
        painter.end()
        return pixmap

    def on_item_changed(self, item, column):
        """Remember checked cases so the selection survives page changes."""
        if column != 0 or item.parent() is not None:
            return
        case_key = item.data(1, Qt.UserRole)
        if item.checkState(0) == Qt.Checked:
            self.checked_cases.add(case_key)
        else:
            self.checked_cases.discard(case_key)
        self.page_label.setText(
            f"Page {self.current_page} / {self._page_count()}  "
            f"({len(self.all_cases)} cases, {len(self.checked_cases)} selected)"
        )

    def _selected_cases(self):
        return [c for c in self.all_cases if self._case_key(c) in self.checked_cases]

    @staticmethod
    def _record_ids(cases):
        return [cam["fid"] for case in cases for cam in case["cameras"]]

    def delete_selected(self):
        """Delete all records of the checked cases after confirmation."""
        cases = self._selected_cases()
        if not cases:
            ViewDialogMessageBox.warning("Delete", "Please check at least one case to delete.", self)
            return
        record_ids = self._record_ids(cases)
        authorization = ViewDialogBarcodeAuth(self)
        if authorization.exec_() != QDialog.Accepted:
            return
        answer = ViewDialogMessageBox.question(
            "Delete",
            f"Delete {len(cases)} case(s) with {len(record_ids)} record(s)? This cannot be undone.",
            self,
        )
        if answer != QMessageBox.Yes:
            return
        if not self.back_records.delete_records(record_ids):
            ViewDialogMessageBox.error("Delete", "Failed to delete the selected records.", self)
            return
        ActivityLogger.log_activity(
            "INFO",
            f"HISTORY DELETE - Username: {authorization.user.get('username')} - "
            f"Role: {authorization.user.get('frole')} - "
            f"{len(record_ids)} record(s) in {len(cases)} case(s)",
        )
        self.checked_cases.clear()
        self.load_data()

    def edit_reason_selected(self):
        """Set a new reason on all records of the checked cases."""
        cases = self._selected_cases()
        if not cases:
            ViewDialogMessageBox.warning("Edit Reason", "Please check at least one case to edit.", self)
            return
        record_ids = self._record_ids(cases)
        reasons = {cam["reason"] for case in cases for cam in case["cameras"]}
        initial = next(iter(reasons)) if len(reasons) == 1 else ""

        dialog = ViewDialogReason(self, "Edit Reason", initial_text=initial or "")
        if dialog.exec_() != QDialog.Accepted:
            return
        if not self.back_records.update_reason(record_ids, dialog.reason):
            ViewDialogMessageBox.error("Edit Reason", "Failed to update the reason.", self)
            return
        ActivityLogger.log_activity("INFO", f"HISTORY EDIT REASON - {len(record_ids)} record(s) in {len(cases)} case(s)")
        self.load_data()

    def export_to_excel(self):
        """Export the checked cases (or every listed case when none is checked) to an .xlsx file."""
        cases = self._selected_cases() or self.all_cases
        if not cases:
            ViewDialogMessageBox.warning("Export", "There is no data to export.", self)
            return

        default_name = f"history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export to Excel", os.path.join(os.getcwd(), default_name), "Excel Workbook (*.xlsx)"
        )
        if not file_path:
            return
        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"

        try:
            count = self.back_records.export_cases_xlsx(cases, file_path)
        except Exception as e:
            ViewDialogMessageBox.error("Export", f"Failed to export: {e}", self)
            return
        ViewDialogMessageBox.information("Export", f"Exported {count} record(s) to:\n{file_path}", self)

    def fullscreen_image(self, record_id):
        """Decode the stored image or image file and show it in a preview dialog."""
        try:
            data = self.back_records.fetch_record_blob(record_id, "image")
        except OSError as error:
            ViewDialogMessageBox.error(
                "Image", f"Could not read the image file:\n{error}", self
            )
            return
        if not data:
            ViewDialogMessageBox.warning("Image", "No image stored for this record.", self)
            return
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            ViewDialogMessageBox.error("Image", "Failed to decode the stored image.", self)
            return
        ViolationImageDialog(f"History #{record_id} - Image", frame, self).exec_()

    def play_video(self, record_id):
        """Load the stored video or video file and play it in a dialog."""
        try:
            data = self.back_records.fetch_record_blob(record_id, "video")
        except OSError as error:
            ViewDialogMessageBox.error(
                "Video", f"Could not read the video file:\n{error}", self
            )
            return
        if not data:
            ViewDialogMessageBox.warning("Video", "No video stored for this record.", self)
            return
        ViolationVideoDialog(f"History #{record_id} - Video", data, self).exec_()

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     dialog = ViewDialogViewRecord()  # Assuming the main class is named ViewDialogViewRecord
#     dialog.show()
#     sys.exit(app.exec_())
