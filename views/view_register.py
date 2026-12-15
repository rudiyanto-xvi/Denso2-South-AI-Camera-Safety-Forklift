from imports import *
from datetime import datetime
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_registered_users import ViewDialogRegisteredUsers
from backend.back_database_connection_general import BackConnectionDatabase


class ViewRegister(QMainWindow):
    sign_in_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Register | AI Camera Safety Forklift")
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setMinimumSize(620, 720)
        self._build_ui()
        from views.view_login import ClockThread

        self.clock_thread = ClockThread(self)
        self.clock_thread.time_updated.connect(self.time_label.setText)
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._stop_clock_thread)
        
        self.db_connection = BackConnectionDatabase()

    def _build_ui(self):
        self.setStyleSheet("""
            QFrame#registerCard {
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
            QLabel#brandSubtitle, QLabel#formHint {
                color: #D7DEEA;
                font-size: 13px;
            }
            QLabel#formTitle {
                color: #F5FAFF;
                font-size: 21px;
                font-weight: 700;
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
                min-height: 42px;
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
                background-color: rgba(8, 19, 35, 235);
            }
            QComboBox QAbstractItemView {
                background-color: #17263B;
                color: #FFFFFF;
                selection-background-color: #277B9E;
            }
            QPushButton#registerButton {
                min-height: 48px;
                border: none;
                border-radius: 10px;
                background-color: #E6A52E;
                color: #252C40;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton#registerButton:hover {
                background-color: #F0B444;
            }
            QPushButton#registerButton:pressed {
                background-color: #D8951F;
            }
            QPushButton#secondaryButton {
                min-height: 48px;
                border: 1px solid rgba(181, 208, 227, 115);
                border-radius: 10px;
                background-color: rgba(255, 255, 255, 15);
                color: #E3EDF6;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton#secondaryButton:hover {
                background-color: rgba(255, 255, 255, 32);
            }
        """)

        # Imported lazily because view_login imports this module.
        from views.view_login import NeuralNetworkBackground

        page = NeuralNetworkBackground()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("registerCard")
        # card.setMaximumWidth(720)
        card.setMinimumWidth(720)
        card.setMinimumHeight(640)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        brand_panel = QFrame()
        brand_panel.setObjectName("brandPanel")
        brand_layout = QVBoxLayout(brand_panel)
        brand_layout.setContentsMargins(30, 22, 30, 18)
        brand_layout.setSpacing(5)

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
        brand_subtitle = QLabel(
            "Safety and Efficiency Monitoring System for Forklift Operations"
        )
        brand_subtitle.setObjectName("brandSubtitle")
        brand_subtitle.setWordWrap(True)
        brand_layout.addWidget(eyebrow)
        brand_layout.addLayout(title_layout)
        brand_layout.addWidget(brand_subtitle)
        card_layout.addWidget(brand_panel)

        form = QWidget()
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(30, 20, 30, 24)
        form_layout.setSpacing(10)

        form_title = QLabel("Create an Account")
        form_title.setObjectName("formTitle")
        form_hint = QLabel("Enter the account details below.")
        form_hint.setObjectName("formHint")
        form_hint.setWordWrap(True)
        form_layout.addWidget(form_title)
        form_layout.addWidget(form_hint)

        fields_layout = QFormLayout()
        fields_layout.setContentsMargins(0, 6, 0, 0)
        fields_layout.setHorizontalSpacing(18)
        fields_layout.setVerticalSpacing(10)
        fields_layout.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        fields_layout.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter full name")
        self.name_input.setMaxLength(128)
        self.name_input.setAccessibleName("Name")
        self.name_input.setClearButtonEnabled(True)
        self.name_input.setFocus()

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        self.username_input.setMaxLength(128)
        self.username_input.setAccessibleName("Username")
        self.username_input.setClearButtonEnabled(True)

        self.barcode_input = QLineEdit()
        self.barcode_input.setPlaceholderText("Scan or enter barcode")
        self.barcode_input.setMaxLength(128)
        self.barcode_input.setAccessibleName("Barcode")
        self.barcode_input.setClearButtonEnabled(True)
        self.barcode_input.setEchoMode(QLineEdit.Password)
        self.toggle_barcode_action = self.barcode_input.addAction(
            self._eye_icon(False), QLineEdit.TrailingPosition
        )
        self.toggle_barcode_action.setToolTip("Show barcode")
        self.toggle_barcode_action.triggered.connect(self._toggle_barcode_visibility)
        
        self.show_list_users = QLabel('Show users registered? <a href="#" style="color:#ffffff;">Click here</a>.')
        self.show_list_users.setStyleSheet("color: #ffffff;")
        self.show_list_users.setObjectName("showListUsers")
        # self.show_list_users.setWordWrap(True)
        self.show_list_users.setAlignment(Qt.AlignRight)
        self.show_list_users.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
        # self.show_list_users.linkActivated.connect(self.register_users)
        self.show_list_users.linkActivated.connect(self.show_list_users_popup)
        
        self.status_active = QCheckBox("Active")
        self.status_active.setAccessibleName("Status Active")
        self.status_active.setChecked(True)
        self.status_active.setStyleSheet("color: white;")

        self.role_input = QComboBox()
        self.role_input.addItems(["Select role", "admin", "leader", "operator"])
        self.role_input.setAccessibleName("Role")

        self.leader_name_input = QLineEdit()
        self.leader_name_input.setPlaceholderText("Enter SPV/Leader name")
        self.leader_name_input.setMaxLength(128)
        self.leader_name_input.setAccessibleName("SPV/Leader Name")
        self.leader_name_input.setClearButtonEnabled(True)

        fields = (
            ("Name", self.name_input),
            ("Username", self.username_input),
            ("Barcode", self.barcode_input),
            ("Role", self.role_input),
            ("SPV/Leader Name", self.leader_name_input),
            ("Status", self.status_active),
            ("Show List Users", self.show_list_users)
        )
        self.field_labels = {}
        for label_text, field in fields:
            label = QLabel(label_text)
            label.setObjectName("fieldLabel")
            fields_layout.addRow(label, field)
            self.field_labels[field] = label
            if field is self.leader_name_input:
                label.hide()
                field.hide()
        self.role_input.currentTextChanged.connect(self._toggle_leader_fields)
        form_layout.addLayout(fields_layout)

        self.validation_message = QLabel()
        self.validation_message.setObjectName("validationMessage")
        self.validation_message.setWordWrap(True)
        self.validation_message.setMinimumHeight(18)
        form_layout.addWidget(self.validation_message)

        register_button = QPushButton("Register")
        register_button.setObjectName("registerButton")
        register_button.setCursor(QCursor(Qt.PointingHandCursor))
        register_button.clicked.connect(self._handle_register_input)

        exit_button = QPushButton("Exit")
        exit_button.setObjectName("secondaryButton")
        exit_button.setCursor(QCursor(Qt.PointingHandCursor))
        exit_button.clicked.connect(self.exit_confirmation)

        sign_in_button = QPushButton("Sign in")
        sign_in_button.setObjectName("secondaryButton")
        sign_in_button.setCursor(QCursor(Qt.PointingHandCursor))
        sign_in_button.clicked.connect(self.sign_in_requested.emit)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        buttons_layout.addWidget(register_button)
        buttons_layout.addWidget(exit_button)
        buttons_layout.addWidget(sign_in_button)
        form_layout.addLayout(buttons_layout)
        card_layout.addWidget(form)

        page_layout.addStretch(1)
        card_container = QHBoxLayout()
        card_container.addStretch(1)
        card_container.addWidget(card)
        card_container.addStretch(1)
        page_layout.addLayout(card_container)
        page_layout.addStretch(1)
        self.setCentralWidget(page)
        for widget in [page, *page.findChildren(QWidget)]:
            widget.setMouseTracking(True)
        self.name_input.setFocus()

    def showEvent(self, event):
        super().showEvent(event)
        if not self.clock_thread.isRunning():
            if self.clock_thread.isFinished():
                from views.view_login import ClockThread

                self.clock_thread = ClockThread(self)
                self.clock_thread.time_updated.connect(self.time_label.setText)
            self.clock_thread.start()

    def closeEvent(self, event):
        self._stop_clock_thread()
        super().closeEvent(event)

    def _stop_clock_thread(self):
        self.clock_thread.stop()
        
    def exit_confirmation(self):
        reply = ViewDialogMessageBox.question(
            "Exit Confirmation",
            "Are you sure you want to exit?",
            self,
        )
        if reply == ViewDialogMessageBox.Yes:
            self.close()
        else:
            return
        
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

    def _toggle_barcode_visibility(self):
        show = self.barcode_input.echoMode() == QLineEdit.Password
        self.barcode_input.setEchoMode(QLineEdit.Normal if show else QLineEdit.Password)
        self.toggle_barcode_action.setIcon(self._eye_icon(show))
        self.toggle_barcode_action.setToolTip("Hide barcode" if show else "Show barcode")

    def _toggle_leader_fields(self, role):
        is_role = role.strip().lower() == "leader" or role.strip().lower() == "operator"
        self.field_labels[self.leader_name_input].setVisible(is_role)
        self.leader_name_input.setVisible(is_role)
        if not is_role:
            self.leader_name_input.clear()

    def _handle_register_input(self):
        name_input = self.name_input.text().strip()
        username_input = self.username_input.text().strip()
        barcode_input = self.barcode_input.text().strip()
        leader_name_input = self.leader_name_input.text().strip()
        
        fields = [
            ("Name", self.name_input),
            ("Username", self.username_input),
            ("Barcode", self.barcode_input),
        ]
        if self.role_input.currentText().strip().lower() == "operator" or self.role_input.currentText().strip().lower() == "leader":
            fields.append(("SPV/Leader Name", self.leader_name_input))
        for label, field in fields:
            if not field.text().strip():
                self.validation_message.setText(f"{label} is required.")
                field.setFocus()
                return

        if self.role_input.currentIndex() == 0:
            self.validation_message.setText("Role is required.")
            self.role_input.setFocus()
            return
        
        self.validation_message.clear()
        
        # CONNECT WITH THE DATABASE
        self.db_connection.check_connection()

        status = 1 if self.status_active.isChecked() else 0

        if self.db_connection.register_user(
            name=name_input,
            username=username_input,
            barcode=barcode_input,
            leader_name=leader_name_input,
            role=self.role_input.currentText(),
            status=status,
        ):
            self.validation_message.setText("User registered successfully.")
            self.validation_message.setStyleSheet("color: green;")
            self._reset_form()
            ViewDialogMessageBox.information(
                "Registration Successful",
                "User registered successfully.",
                self,
            )
        else:
            self.validation_message.setText("Failed to register user.")
            self.validation_message.setStyleSheet("color: red;")
            ViewDialogMessageBox.critical(
                "Registration Failed",
                "Failed to register user. Please try again.",
                self,
            )
        
    def _reset_form(self):
        self.name_input.clear()
        self.username_input.clear()
        self.barcode_input.clear()
        self.leader_name_input.clear()
        self.role_input.setCurrentIndex(0)
        self.status_active.setChecked(True)
        # self.validation_message.clear()
        
    def show_list_users_popup(self):
        ViewDialogRegisteredUsers(self.db_connection, self).exec_()
        
