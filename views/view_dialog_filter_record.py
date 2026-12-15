import os
import sys
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from views.view_dialog_responsive import ResponsiveDialog


class ViewDialogFilterRecord(ResponsiveDialog):
    """Dialog to choose the filters applied to the history records.

    After accept(), read the result from `self.filters` (empty dict = no filters).
    """

    DATETIME_FORMAT = "yyyy-MM-dd HH:mm:ss"
    scroll_content = False

    def __init__(self, parent=None, options=None, current_filters=None):
        super().__init__(parent)
        self.setWindowTitle("Filter Records | AI Camera Safety Forklift")
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)
        self.setMinimumSize(420, 420)
        self.resize(760, 680)
        self.options = options or {}
        self.filters = dict(current_filters or {})
        self.initUI()
        self.apply_to_form(self.filters)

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
            QWidget#responsiveContent {
                background: transparent;
                color: #DCE8F3;
            }
            QScrollArea, QScrollArea QWidget#responsiveContent {
                background: transparent;
                border: none;
            }
            QLabel#filterEyebrow {
                color: #F3B544;
                font-size: 11px;
                font-weight: 700;
            }
            QLabel#filterTitle {
                color: #F5FAFF;
                font-size: 23px;
                font-weight: 700;
            }
            QLabel#filterSubtitle, QLabel#filterHint {
                color: #B9C9DA;
                font-size: 13px;
            }
            QLabel#filterSectionTitle {
                color: #EAF4FC;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#filterFieldLabel {
                color: #DCE8F3;
                font-size: 13px;
                font-weight: 600;
            }
            QFrame#filterCard, QFrame#filterFooter {
                background-color: rgba(16, 29, 49, 225);
                border: 1px solid rgba(111, 209, 244, 90);
                border-radius: 12px;
            }
            QComboBox, QLineEdit, QDateTimeEdit {
                min-height: 36px;
                padding: 4px 9px;
                border: 1px solid rgba(166, 202, 228, 100);
                border-radius: 8px;
                background-color: rgba(8, 19, 35, 220);
                color: #FFFFFF;
                selection-background-color: #277B9E;
            }
            QComboBox:focus, QLineEdit:focus, QDateTimeEdit:focus {
                border: 2px solid #59C7EE;
            }
            QComboBox QAbstractItemView {
                background-color: #17263B;
                color: #FFFFFF;
                selection-background-color: #277B9E;
            }
            QDateTimeEdit:disabled {
                background-color: rgba(8, 19, 35, 100);
                color: #8293A8;
                border-color: rgba(166, 202, 228, 45);
            }
            QCheckBox {
                spacing: 6px;
                color: #DCE8F3;
            }
            QCheckBox::indicator {
                width: 17px;
                height: 17px;
            }
            QCheckBox::indicator:unchecked {
                border: 1px solid #8298AE;
                border-radius: 4px;
                background-color: #0D1728;
            }
            QCheckBox::indicator:checked {
                border: 1px solid #E6A52E;
                border-radius: 4px;
                background-color: #E6A52E;
            }
            QLabel#filterValidation {
                color: #FFB0B5;
                font-weight: 600;
            }
            QPushButton {
                min-height: 40px;
                min-width: 92px;
                padding: 0 16px;
                border: none;
                border-radius: 9px;
                background-color: #E6A52E;
                color: #252C40;
                font-weight: 700;
            }
            QPushButton:hover { background-color: #F0B444; }
            QPushButton#filterSecondaryButton {
                border: 1px solid rgba(181, 208, 227, 115);
                background-color: rgba(255, 255, 255, 15);
                color: #E3EDF6;
            }
            QPushButton#filterSecondaryButton:hover {
                background-color: rgba(255, 255, 255, 32);
            }
        """)

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(14, 14, 14, 14)
        content_layout.setSpacing(12)

        heading = QVBoxLayout()
        heading.setSpacing(4)
        eyebrow = QLabel("HISTORY SEARCH")
        eyebrow.setObjectName("filterEyebrow")
        title_label = QLabel("Filter Records")
        title_label.setObjectName("filterTitle")
        title_label.setWordWrap(True)
        subtitle = QLabel(
            "Narrow the history by camera, violation details, or date and time."
        )
        subtitle.setObjectName("filterSubtitle")
        subtitle.setWordWrap(True)
        heading.addWidget(eyebrow)
        heading.addWidget(title_label)
        heading.addWidget(subtitle)
        content_layout.addLayout(heading)

        details_card = self._make_card("Record details")
        details_layout = details_card.layout()
        details_form = self._make_form()

        self.zone_combo = self._make_combo("zones")
        self.camera_combo = self._make_combo("cameras")
        self.code_combo = self._make_combo("codes")
        self.user_combo = self._make_combo("users")
        self._add_form_row(details_form, "Zone", self.zone_combo)
        self._add_form_row(details_form, "Camera", self.camera_combo)
        self._add_form_row(details_form, "Violation code", self.code_combo)
        self._add_form_row(details_form, "Unlocked by", self.user_combo)

        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("Search reason or description...")
        self.keyword_input.setClearButtonEnabled(True)
        self._add_form_row(details_form, "Keyword", self.keyword_input)
        details_layout.addLayout(details_form)
        content_layout.addWidget(details_card)

        datetime_card = self._make_card("Date and time range")
        datetime_layout = datetime_card.layout()
        datetime_hint = QLabel(
            "Enable each boundary you want to include in the search."
        )
        datetime_hint.setObjectName("filterHint")
        datetime_hint.setWordWrap(True)
        datetime_layout.addWidget(datetime_hint)
        datetime_form = self._make_form()
        self.occurance_from, self.occurance_from_check = self._make_datetime_row(
            datetime_form, "Occurrence from"
        )
        self.occurance_to, self.occurance_to_check = self._make_datetime_row(
            datetime_form, "Occurrence to"
        )
        self.unlocked_from, self.unlocked_from_check = self._make_datetime_row(
            datetime_form, "Unlocked from"
        )
        self.unlocked_to, self.unlocked_to_check = self._make_datetime_row(
            datetime_form, "Unlocked to"
        )
        datetime_layout.addLayout(datetime_form)
        content_layout.addWidget(datetime_card)

        self.validation_message = QLabel()
        self.validation_message.setObjectName("filterValidation")
        self.validation_message.setWordWrap(True)
        self.validation_message.hide()
        content_layout.addWidget(self.validation_message)
        content_layout.addStretch(1)

        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(12, 8, 12, 8)
        reset_button = QPushButton("Reset")
        reset_button.setObjectName("filterSecondaryButton")
        apply_button = QPushButton("Apply filters")
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("filterSecondaryButton")
        for button in (reset_button, apply_button, cancel_button):
            button.setCursor(QCursor(Qt.PointingHandCursor))
        footer_layout.addWidget(reset_button)
        footer_layout.addStretch(1)
        footer_layout.addWidget(cancel_button)
        footer_layout.addWidget(apply_button)

        reset_button.clicked.connect(lambda: self.apply_to_form({}))
        apply_button.clicked.connect(self.apply_filters)
        cancel_button.clicked.connect(self.reject)

        self.install_pinned_content_layout(content_layout, footer_layout)

    @staticmethod
    def _make_form():
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        return form

    @staticmethod
    def _add_form_row(form, label_text, widget):
        label = QLabel(f"{label_text}:")
        label.setObjectName("filterFieldLabel")
        label.setMinimumWidth(110)
        label.setWordWrap(True)
        widget.setMinimumWidth(0)
        widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        form.addRow(label, widget)

    @staticmethod
    def _make_card(title):
        card = QFrame()
        card.setObjectName("filterCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        section_title = QLabel(title)
        section_title.setObjectName("filterSectionTitle")
        layout.addWidget(section_title)
        return card

    def _make_combo(self, option_key):
        combo = QComboBox()
        combo.addItem("All", None)
        for value in self.options.get(option_key, []):
            combo.addItem(str(value), value)
        combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        return combo

    def _make_datetime_row(self, form, label):
        """Add a row with an enable checkbox and a date-time editor; return (editor, checkbox)."""
        check = QCheckBox()
        editor = QDateTimeEdit(QDateTime.currentDateTime())
        editor.setDisplayFormat(self.DATETIME_FORMAT)
        editor.setCalendarPopup(True)
        editor.setEnabled(False)
        editor.setMinimumWidth(0)
        editor.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        check.toggled.connect(editor.setEnabled)

        row = QHBoxLayout()
        row.addWidget(check)
        row.addWidget(editor, 1)
        field_label = QLabel(f"{label}:")
        field_label.setObjectName("filterFieldLabel")
        field_label.setMinimumWidth(110)
        field_label.setWordWrap(True)
        form.addRow(field_label, row)
        return editor, check

    def apply_to_form(self, filters):
        """Fill the form widgets from a filters dict ({} clears everything)."""
        for combo, key in (
            (self.zone_combo, "zone"),
            (self.camera_combo, "camera"),
            (self.code_combo, "code"),
            (self.user_combo, "unlocked_by"),
        ):
            index = combo.findData(filters.get(key))
            combo.setCurrentIndex(index if index >= 0 else 0)

        self.keyword_input.setText(filters.get("keyword", ""))

        now = datetime.now().replace(microsecond=0)
        day_start = now.replace(hour=0, minute=0, second=0)
        defaults = {
            "occurance_from": day_start, "occurance_to": now,
            "unlocked_from": day_start, "unlocked_to": now,
        }
        for key, editor, check in (
            ("occurance_from", self.occurance_from, self.occurance_from_check),
            ("occurance_to", self.occurance_to, self.occurance_to_check),
            ("unlocked_from", self.unlocked_from, self.unlocked_from_check),
            ("unlocked_to", self.unlocked_to, self.unlocked_to_check),
        ):
            value = filters.get(key)
            check.setChecked(value is not None)
            editor.setDateTime(QDateTime(value or defaults[key]))

    def apply_filters(self):
        """Validate the form and store the result in self.filters."""
        filters = {}
        for combo, key in (
            (self.zone_combo, "zone"),
            (self.camera_combo, "camera"),
            (self.code_combo, "code"),
            (self.user_combo, "unlocked_by"),
        ):
            if combo.currentData() is not None:
                filters[key] = combo.currentData()

        keyword = self.keyword_input.text().strip()
        if keyword:
            filters["keyword"] = keyword

        for key, editor, check in (
            ("occurance_from", self.occurance_from, self.occurance_from_check),
            ("occurance_to", self.occurance_to, self.occurance_to_check),
            ("unlocked_from", self.unlocked_from, self.unlocked_from_check),
            ("unlocked_to", self.unlocked_to, self.unlocked_to_check),
        ):
            if check.isChecked():
                filters[key] = editor.dateTime().toPyDateTime()

        for label, start, end in (
            ("Occurance", "occurance_from", "occurance_to"),
            ("Un-locked", "unlocked_from", "unlocked_to"),
        ):
            if start in filters and end in filters and filters[start] > filters[end]:
                self.validation_message.setText(f"{label}: 'From' must not be later than 'To'.")
                self.validation_message.show()
                return

        self.filters = filters
        self.accept()
