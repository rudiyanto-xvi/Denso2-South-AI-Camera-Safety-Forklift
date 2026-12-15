from imports import *
from backend.back_signal_config import get_table_config
from views.view_dialog_message_box import ViewDialogMessageBox

ROLES = ["leader", "admin", "operator"]

DIALOG_STYLE = """
    QDialog {
        background-color: #111A2E;
    }
    QLabel#title {
        color: #F5FAFF;
        font-size: 21px;
        font-weight: 700;
    }
    QLabel#countLabel {
        color: #B9C9DA;
        font-size: 13px;
    }
    QLabel#fieldLabel {
        color: #E0EBF5;
        font-size: 13px;
        font-weight: 700;
    }
    QLabel#validationMessage {
        color: #FF9B9B;
        font-size: 12px;
    }
    QLineEdit, QComboBox {
        min-height: 38px;
        padding: 0 12px;
        border: 1px solid rgba(166, 202, 228, 100);
        border-radius: 9px;
        background-color: rgba(8, 19, 35, 210);
        color: #FFFFFF;
        font-size: 14px;
        selection-background-color: #277B9E;
    }
    QLineEdit:focus, QComboBox:focus {
        border: 2px solid #59C7EE;
    }
    QLineEdit:disabled {
        color: #8DA0B5;
        background-color: rgba(8, 19, 35, 120);
    }
    QComboBox QAbstractItemView {
        background-color: #17263B;
        color: #FFFFFF;
        selection-background-color: #277B9E;
    }
    QCheckBox {
        color: #E0EBF5;
        font-size: 14px;
    }
    QTableWidget {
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
    QTableWidget::item {
        padding: 4px 12px;
        border: none;
    }
    QHeaderView::section {
        background-color: #1B2B45;
        color: #F3B544;
        padding: 10px 12px;
        border: none;
        font-size: 12px;
        font-weight: 700;
    }
    QPushButton#primaryButton {
        min-height: 38px;
        padding: 0 22px;
        border: none;
        border-radius: 9px;
        background-color: #E6A52E;
        color: #252C40;
        font-size: 14px;
        font-weight: 700;
    }
    QPushButton#primaryButton:hover {
        background-color: #F0B444;
    }
    QPushButton#secondaryButton {
        min-height: 38px;
        padding: 0 22px;
        border: 1px solid rgba(181, 208, 227, 115);
        border-radius: 9px;
        background-color: rgba(255, 255, 255, 15);
        color: #E3EDF6;
        font-size: 14px;
        font-weight: 700;
    }
    QPushButton#secondaryButton:hover {
        background-color: rgba(255, 255, 255, 32);
    }
    QPushButton#editButton, QPushButton#deleteButton {
        min-height: 28px;
        padding: 0 12px;
        border-radius: 7px;
        font-size: 12px;
        font-weight: 700;
    }
    QPushButton#editButton {
        border: 1px solid #59C7EE;
        background-color: rgba(89, 199, 238, 25);
        color: #8FDDF8;
    }
    QPushButton#editButton:hover {
        background-color: rgba(89, 199, 238, 70);
    }
    QPushButton#deleteButton {
        border: 1px solid #E5646C;
        background-color: rgba(229, 100, 108, 25);
        color: #FF9B9B;
    }
    QPushButton#deleteButton:hover {
        background-color: rgba(229, 100, 108, 70);
    }
"""


class ViewDialogEditUser(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit User")
        self.setMinimumWidth(440)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        title = QLabel("Edit User")
        title.setObjectName("title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.name_input = QLineEdit(user["name"])
        self.name_input.setMaxLength(128)

        self.username_input = QLineEdit(user["username"])
        self.username_input.setEnabled(False)

        self.role_input = QComboBox()
        self.role_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.role_input.addItems(ROLES)
        role = user["role"].lower()
        if role not in ROLES:
            self.role_input.addItem(role)
        self.role_input.setCurrentText(role)

        self.leader_input = QLineEdit(user["leader"])
        self.leader_input.setMaxLength(128)

        self.barcode_input = QLineEdit()
        self.barcode_input.setPlaceholderText("Leave blank to keep the current barcode")
        self.barcode_input.setMaxLength(128)
        self.barcode_input.setClearButtonEnabled(True)
        self.barcode_input.setStyleSheet("QLineEdit { color: #FFFFFF; }")
        self.barcode_input.setEchoMode(QLineEdit.Password)
        toggle_barcode_action = self.barcode_input.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        toggle_barcode_action.setToolTip("Show barcode")
        toggle_barcode_action.triggered.connect(
            lambda: self._toggle_barcode_visibility(self.barcode_input, toggle_barcode_action)
        )

        self.status_input = QCheckBox("Active")
        self.status_input.setChecked(user["status"])

        for text, widget in (
            ("Name", self.name_input),
            ("Username", self.username_input),
            ("Role", self.role_input),
            ("Leader Name", self.leader_input),
            ("New Barcode", self.barcode_input),
            ("Status", self.status_input),
        ):
            label = QLabel(text)
            label.setObjectName("fieldLabel")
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

    def _save(self):
        if not self.name_input.text().strip():
            self.validation_message.setText("Name is required.")
            self.name_input.setFocus()
            return
        self.accept()

    def values(self):
        return {
            "name": self.name_input.text().strip(),
            "role": self.role_input.currentText(),
            "leader_name": self.leader_input.text().strip(),
            "status": 1 if self.status_input.isChecked() else 0,
            "barcode": self.barcode_input.text().strip() or None,
        }


class ViewDialogRegisteredUsers(QDialog):
    COLUMNS = ["No", "Name", "Username", "Role", "Leader", "Status", "Actions"]

    def __init__(self, db_connection, parent=None):
        super().__init__(parent)
        self.db_connection = db_connection
        self.users = []
        self.setWindowTitle("Registered Users")
        self.setMinimumSize(760, 460)
        self.resize(1000, 600)
        self.setStyleSheet(DIALOG_STYLE)
        self._build_ui()
        self.load_users()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        title = QLabel("Registered Users")
        title.setObjectName("title")
        self.count_label = QLabel()
        self.count_label.setObjectName("countLabel")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search name, username, role or leader")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setStyleSheet("QLineEdit { color: #FFFFFF; }")
        self.search_input.textChanged.connect(self._apply_filter)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(title)
        title_box.addWidget(self.count_label)
        header.addLayout(title_box)
        header.addStretch(1)
        self.search_input.setMinimumWidth(280)
        header.addWidget(self.search_input)
        layout.addLayout(header)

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
        for column in (1, 2, 3, 4):
            header_view.setSectionResizeMode(column, QHeaderView.Stretch)
        for column in (0, 5):
            header_view.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(6, QHeaderView.Fixed)
        self.table.setColumnWidth(6, 190)
        layout.addWidget(self.table, 1)

        refresh_button = QPushButton("Refresh")
        refresh_button.setObjectName("secondaryButton")
        refresh_button.setCursor(QCursor(Qt.PointingHandCursor))
        refresh_button.clicked.connect(self.load_users)
        close_button = QPushButton("Close")
        close_button.setObjectName("primaryButton")
        close_button.setCursor(QCursor(Qt.PointingHandCursor))
        close_button.clicked.connect(self.accept)

        footer = QHBoxLayout()
        footer.addStretch(1)
        footer.addWidget(refresh_button)
        footer.addWidget(close_button)
        layout.addLayout(footer)

    def load_users(self):
        self.users = []
        rows = None
        if self.db_connection.check_connection():
            rows = self.db_connection.fetch_rows(
                "SELECT FNAME, FUSERNAME, FROLE, FLEADER, FSTATUS "
                f"FROM {get_table_config('table_user_registration')} ORDER BY FNAME"
            )
        if rows is None:
            ViewDialogMessageBox.error(
                "Registered Users", "Unable to load users from the database.", self
            )
            rows = []

        for name, username, role, leader, status in rows:
            self.users.append({
                "name": str(name or ""),
                "username": str(username or ""),
                "role": str(role or ""),
                "leader": str(leader or ""),
                "status": str(status).strip().lower() in ("1", "true"),
            })
        self._populate()

    def _populate(self):
        self.table.setRowCount(len(self.users))
        for row, user in enumerate(self.users):
            values = [
                str(row + 1),
                user["name"],
                user["username"],
                user["role"].capitalize(),
                user["leader"] or "-",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, column, item)

            status_item = QTableWidgetItem("● Active" if user["status"] else "● Inactive")
            status_item.setForeground(QColor("#5FD38D" if user["status"] else "#FF9B9B"))
            status_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 5, status_item)

            self.table.setCellWidget(row, 6, self._action_widget(user))
        self._apply_filter()

    def _action_widget(self, user):
        edit_button = QPushButton("Edit")
        edit_button.setObjectName("editButton")
        edit_button.setMinimumWidth(64)
        edit_button.setCursor(QCursor(Qt.PointingHandCursor))
        edit_button.clicked.connect(lambda _=False, u=user: self.edit_user(u))

        delete_button = QPushButton("Delete")
        delete_button.setObjectName("deleteButton")
        delete_button.setMinimumWidth(72)
        delete_button.setCursor(QCursor(Qt.PointingHandCursor))
        delete_button.clicked.connect(lambda _=False, u=user: self.delete_user(u))

        container = QWidget()
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(8, 0, 8, 0)
        container_layout.setSpacing(8)
        container_layout.addWidget(edit_button)
        container_layout.addWidget(delete_button)
        return container

    def _apply_filter(self):
        text = self.search_input.text().strip().lower()
        visible = 0
        for row, user in enumerate(self.users):
            haystack = " ".join((user["name"], user["username"], user["role"], user["leader"])).lower()
            hidden = bool(text) and text not in haystack
            self.table.setRowHidden(row, hidden)
            visible += 0 if hidden else 1
        self.count_label.setText(f"Showing {visible} of {len(self.users)} users")

    def edit_user(self, user):
        dialog = ViewDialogEditUser(user, self)
        if dialog.exec_() != QDialog.Accepted:
            return
        if self.db_connection.update_user(user["username"], **dialog.values()):
            self.load_users()
        else:
            ViewDialogMessageBox.error("Edit User", "Failed to update the user.", self)

    def delete_user(self, user):
        reply = ViewDialogMessageBox.question(
            "Delete User",
            f"Are you sure you want to delete '{user['username']}'?\n\nThis cannot be undone.",
            self,
        )
        if reply != ViewDialogMessageBox.Yes:
            return
        if self.db_connection.delete_user(user["username"]):
            self.load_users()
        else:
            ViewDialogMessageBox.error("Delete User", "Failed to delete the user.", self)
