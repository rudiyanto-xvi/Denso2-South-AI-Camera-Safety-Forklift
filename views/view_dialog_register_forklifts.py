import os
import sys
import threading

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_MODULE_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from imports import *
from backend.back_signal_config import get_table_config
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

FORKLIFT_EXTRA_STYLE = """
    QDialog#responsiveDialog QLabel#countLabel {
        color: #B9C9DA;
        font-size: 13px;
    }
    QDialog#responsiveDialog QLabel#validationMessage {
        color: #FF9B9B;
        font-size: 12px;
    }
    QDialog#responsiveDialog QTableWidget {
        background-color: rgba(16, 29, 49, 230);
        alternate-background-color: rgba(115, 194, 229, 14);
        border: 1px solid rgba(111, 209, 244, 105);
        border-radius: 12px;
        color: #E8F1F8;
        font-size: 13px;
        gridline-color: transparent;
        selection-background-color: rgba(39, 123, 158, 150);
        selection-color: #FFFFFF;
    }
    QDialog#responsiveDialog QTableWidget::item {
        padding: 4px 12px;
        border: none;
    }
    QDialog#responsiveDialog QHeaderView::section {
        background-color: #1B2B45;
        color: #F3B544;
        padding: 10px 12px;
        border: none;
        font-size: 12px;
        font-weight: 700;
    }
    QDialog#responsiveDialog QPushButton#editButton,
    QDialog#responsiveDialog QPushButton#dangerButton {
        min-height: 28px;
        min-width: 88px;
        padding: 0 10px;
        border-radius: 7px;
        font-size: 12px;
        font-weight: 700;
    }
    QDialog#responsiveDialog QPushButton#editButton {
        border: 1px solid #59C7EE;
        background-color: rgba(89, 199, 238, 25);
        color: #8FDDF8;
    }
    QDialog#responsiveDialog QPushButton#dangerButton {
        border: 1px solid #E5646C;
        background-color: rgba(229, 100, 108, 35);
        color: #FFB0B5;
    }
    QDialog#responsiveDialog QPushButton#editButton:hover {
        background-color: rgba(89, 199, 238, 70);
    }
    QDialog#responsiveDialog QPushButton#dangerButton:hover {
        background-color: rgba(229, 100, 108, 85);
    }
"""

class ViewDialogRegisterForklifts(ResponsiveDialog):
    COLUMNS = [
        "No",
        "Unit ID",
        "IP Module",
        "Forklift No.",
        "Zone No",
        "Status",
        "Action",
        "Created At",
        "Updated At",
    ]
    
    def __init__(self, db_connection, parent=None):
        super().__init__(parent)
        self.db_connection = db_connection
        self.forklifts = []
        self.setWindowTitle("Registered Forklifts")
        self.setMinimumSize(1000, 440)
        self.resize(1100, 600)
        self._build_ui()
        self.load_forklifts()
        self.apply_modern_theme()
        self.setStyleSheet(self.styleSheet() + FORKLIFT_EXTRA_STYLE)
        
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "FORKLIFT REGISTRATION",
            "Registered Forklifts",
            "View and manage registered forklift modules.",
        )
        settings_card = self.create_dialog_card("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(10)
        settings_title = QLabel("Forklift registration list")
        settings_title.setObjectName("sectionTitle")
        settings_layout.addWidget(settings_title)

        self.count_label = QLabel()
        self.count_label.setObjectName("countLabel")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search Unit ID, IP Module, Forklift Number, Zone Number")
        self.search_input.setClearButtonEnabled(True)
        
        self.search_input.textChanged.connect(self._apply_filter)

        header = QHBoxLayout()
        header.addWidget(self.count_label)
        header.addStretch(1)
        self.search_input.setMinimumWidth(280)
        header.addWidget(self.search_input)
        settings_layout.addLayout(header)

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(46)

        # Text columns share the width; No, Status and Actions fit their content.
        header_view = self.table.horizontalHeader()
        header_view.setHighlightSections(False)
        header_view.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for column in (1, 2, 3, 4, 6, 7, 8):
            header_view.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        for column in (0, 5):
            header_view.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(6, QHeaderView.Fixed)
        self.table.setColumnWidth(6, 270)
        settings_layout.addWidget(self.table, 1)
        layout.addWidget(settings_card, 1)

        refresh_button = QPushButton("Refresh")
        refresh_button.setObjectName("secondaryButton")
        refresh_button.setCursor(QCursor(Qt.PointingHandCursor))
        refresh_button.clicked.connect(self.load_forklifts)
        close_button = QPushButton("Close")
        close_button.setObjectName("cancelButton")
        close_button.setCursor(QCursor(Qt.PointingHandCursor))
        close_button.clicked.connect(self.accept)

        footer = QHBoxLayout()
        footer.addStretch(1)
        footer.addWidget(refresh_button)
        footer.addWidget(close_button)
        layout.addLayout(footer)
        
    def load_forklifts(self):
        """Load forklift registrations from the database."""
        self.forklifts = []
        rows = None
        if self.db_connection.check_connection():
            rows = self.db_connection.fetch_rows(
                "SELECT FID, FUNIT_ID, FIP_MODULE, FFLT_NO, FZONE_NO, "
                "FSTATUS, FCREATED_AT, FUPDATED_AT "
                f"FROM {get_table_config('table_forklift_registration')} ORDER BY FUNIT_ID"
            )
        if rows is None:
            ViewDialogMessageBox.error(
                "Registered Forklifts",
                "Unable to load forklifts from the database.",
                self,
            )
            rows = []

        for (
            forklift_id,
            unit_id,
            ip_module,
            forklift_no,
            zone_no,
            status,
            created_at,
            updated_at,
        ) in rows:
            self.forklifts.append(
                {
                    "id": forklift_id,
                    "unit_id": str(unit_id or ""),
                    "ip_module": str(ip_module or ""),
                    "forklift_no": str(forklift_no or ""),
                    "zone_no": str(zone_no or ""),
                    "status": str(status or ""),
                    "created_at": self._format_datetime(created_at),
                    "updated_at": self._format_datetime(updated_at),
                }
            )
        self._populate()

    @staticmethod
    def _format_datetime(value):
        if value is None:
            return "-"
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        return str(value)

    @staticmethod
    def _is_active(status):
        return str(status).strip().lower() in ("1", "true", "active")

    def _populate(self):
        self.table.setRowCount(len(self.forklifts))
        for row, forklift in enumerate(self.forklifts):
            values = (
                str(row + 1),
                forklift["unit_id"],
                forklift["ip_module"],
                forklift["forklift_no"],
                forklift["zone_no"],
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, column, item)

            active = self._is_active(forklift["status"])
            status_item = QTableWidgetItem(
                "● Active" if active else "● Inactive"
            )
            status_item.setForeground(
                QColor("#5FD38D" if active else "#FF9B9B")
            )
            status_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 5, status_item)
            self.table.setCellWidget(row, 6, self._action_widget(forklift))
            self.table.setItem(
                row, 7, QTableWidgetItem(forklift["created_at"])
            )
            self.table.setItem(
                row, 8, QTableWidgetItem(forklift["updated_at"])
            )
        self._apply_filter()

    def _action_widget(self, forklift):
        edit_button = QPushButton("Edit")
        edit_button.setObjectName("editButton")
        edit_button.setFixedSize(88, 36)
        edit_button.setCursor(QCursor(Qt.PointingHandCursor))
        edit_button.clicked.connect(
            lambda _=False, item=forklift: self.edit_forklift(item)
        )

        delete_button = QPushButton("Delete")
        delete_button.setObjectName("dangerButton")
        delete_button.setFixedSize(88, 36)
        delete_button.setCursor(QCursor(Qt.PointingHandCursor))
        delete_button.clicked.connect(
            lambda _=False, item=forklift: self.delete_forklift(item)
        )

        container = QWidget()
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(12, 0, 12, 0)
        container_layout.setSpacing(14)
        container_layout.addWidget(edit_button)
        container_layout.addWidget(delete_button)
        container_layout.setAlignment(Qt.AlignCenter)
        return container

    def _apply_filter(self):
        text = self.search_input.text().strip().lower()
        visible = 0
        for row, forklift in enumerate(self.forklifts):
            haystack = " ".join(
                (
                    forklift["unit_id"],
                    forklift["ip_module"],
                    forklift["forklift_no"],
                    forklift["zone_no"],
                    forklift["status"],
                    forklift["created_at"],
                    forklift["updated_at"],
                )
            ).lower()
            hidden = bool(text) and text not in haystack
            self.table.setRowHidden(row, hidden)
            visible += 0 if hidden else 1
        self.count_label.setText(
            f"Showing {visible} of {len(self.forklifts)} forklifts"
        )

    def edit_forklift(self, forklift):
        dialog = ViewDialogEditForklift(forklift, self)
        if dialog.exec_() != QDialog.Accepted:
            return

        values = dialog.values()
        success = self.db_connection.execute_non_query(
            f"UPDATE {get_table_config('table_forklift_registration')} "
            "SET FIP_MODULE = ?, FFLT_NO = ?, FZONE_NO = ?, "
            "FSTATUS = ?, FUPDATED_AT = ? WHERE FID = ?",
            (
                values["ip_module"],
                values["forklift_no"],
                values["zone_no"],
                values["status"],
                datetime.now(),
                forklift["id"],
            ),
        )
        if success:
            self.load_forklifts()
        else:
            ViewDialogMessageBox.error(
                "Edit Forklift", "Failed to update the forklift.", self
            )

    def delete_forklift(self, forklift):
        reply = ViewDialogMessageBox.question(
            "Delete Forklift",
            f"Are you sure you want to delete '{forklift['unit_id']}'?\n\n"
            "This cannot be undone.",
            self,
        )
        if reply != ViewDialogMessageBox.Yes:
            return

        success = self.db_connection.execute_non_query(
            f"DELETE FROM {get_table_config('table_forklift_registration')} WHERE FID = ?",
            (forklift["id"],),
        )
        if success:
            self.load_forklifts()
        else:
            ViewDialogMessageBox.error(
                "Delete Forklift", "Failed to delete the forklift.", self
            )


class ViewDialogEditForklift(ResponsiveDialog):
    def __init__(self, forklift, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Forklift")
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        self.add_dialog_heading(
            layout,
            "FORKLIFT REGISTRATION",
            "Edit Forklift",
            "Update module, forklift, zone, and status details.",
        )

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.unit_id_input = QLineEdit(forklift["unit_id"])
        self.unit_id_input.setEnabled(False)
        self.ip_module_input = QLineEdit(forklift["ip_module"])
        self.ip_module_input.setMaxLength(50)
        self.forklift_no_input = QLineEdit(forklift["forklift_no"])
        self.forklift_no_input.setMaxLength(50)
        self.zone_no_input = QComboBox()
        self.zone_no_input.setEditable(True)
        self.zone_no_input.addItems(["ZONE A", "ZONE B"])
        if self.zone_no_input.findText(forklift["zone_no"]) < 0:
            self.zone_no_input.addItem(forklift["zone_no"])
        self.zone_no_input.setCurrentText(forklift["zone_no"])
        self.status_input = QComboBox()
        self.status_input.addItems(["Active", "Inactive"])
        if self.status_input.findText(
            forklift["status"], Qt.MatchFixedString
        ) < 0:
            self.status_input.addItem(forklift["status"])
        self.status_input.setCurrentText(forklift["status"])

        for label_text, widget in (
            ("Unit ID", self.unit_id_input),
            ("IP Module", self.ip_module_input),
            ("Forklift No.", self.forklift_no_input),
            ("Zone No.", self.zone_no_input),
            ("Status", self.status_input),
        ):
            label = QLabel(label_text)
            label.setObjectName("settingLabel")
            form.addRow(label, widget)
        layout.addLayout(form)

        self.validation_message = QLabel()
        self.validation_message.setObjectName("validationMessage")
        layout.addWidget(self.validation_message)

        save_button = QPushButton("Save")
        save_button.setObjectName("primaryButton")
        save_button.setCursor(QCursor(Qt.PointingHandCursor))
        save_button.clicked.connect(self._save)
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("secondaryButton")
        cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        cancel_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)
        layout.addLayout(buttons)
        self.apply_modern_theme()
        self.setStyleSheet(self.styleSheet() + FORKLIFT_EXTRA_STYLE)

    def _save(self):
        if not self.ip_module_input.text().strip():
            self.validation_message.setText("IP Module is required.")
            self.ip_module_input.setFocus()
            return
        if not self.forklift_no_input.text().strip():
            self.validation_message.setText("Forklift number is required.")
            self.forklift_no_input.setFocus()
            return
        if not self.zone_no_input.currentText().strip():
            self.validation_message.setText("Zone number is required.")
            self.zone_no_input.setFocus()
            return
        self.accept()

    def values(self):
        return {
            "ip_module": self.ip_module_input.text().strip(),
            "forklift_no": self.forklift_no_input.text().strip(),
            "zone_no": self.zone_no_input.currentText().strip(),
            "status": self.status_input.currentText(),
        }