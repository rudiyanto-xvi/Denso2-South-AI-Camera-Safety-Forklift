from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogShiftSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Shift Settings")
        self.setMinimumSize(460, 400)
        self.resize(900, 660)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)

        # Gradient background
        palette = QPalette()
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#30364F"))
        gradient.setColorAt(1.0, QColor("#ACBAC4"))
        gradient.setColorAt(0.5, QColor("#30364F"))
        gradient.setSpread(QLinearGradient.PadSpread)
        palette.setBrush(QPalette.Window, QBrush(gradient))
        self.setAutoFillBackground(True)
        self.setPalette(palette)

        self.initUI()
        self.apply_modern_theme()

    
    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)

        self.add_dialog_heading(
            content_layout,
            "SCHEDULE CONFIGURATION",
            "Shift Settings",
            "Set the daily operating hours for each shift.",
            centered=True,
        )

        self.shift_count = 0
        self.shift_time_fields = []
        self.shift_section_layout = QVBoxLayout()
        self.shift_section_layout.setSpacing(8)
        content_layout.addLayout(self.shift_section_layout)

        # Default shifts
        self._add_shift_group_widget()
        self._add_shift_group_widget()

        content_layout.addSpacing(20)

        # Log box
        log_card = self.create_dialog_card("logCard")
        logbox_layout = QVBoxLayout(log_card)
        logbox_layout.setContentsMargins(16, 14, 16, 14)
        logbox_layout.setSpacing(8)
        log_title = QLabel("Activity log")
        log_title.setObjectName("sectionTitle")
        logbox_layout.addWidget(log_title)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFont(QFont("Segoe UI", 10))
        self.log_box.setFixedHeight(150)
        self.log_box.setHtml(self.__class__._persisted_log_html)
        logbox_layout.addWidget(self.log_box)
        content_layout.addWidget(log_card)

        # example log
        self._append_log("Shift Schedule Dialog Opened")

        content_layout.addStretch()

        buttons_layout = QHBoxLayout()
        self.add_shift_button = QPushButton("Add Shift")
        self.add_shift_button.setObjectName("secondaryButton")
        self.add_shift_button.setCursor(QCursor(Qt.PointingHandCursor))

        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("saveButton")
        self.save_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("cancelButton")
        self.cancel_button.setCursor(QCursor(Qt.PointingHandCursor))

        # Connect buttons to actions
        self.add_shift_button.clicked.connect(self.add_shift)
        self.save_button.clicked.connect(self.save_shift_schedule_settings)
        self.cancel_button.clicked.connect(self.reject)

        buttons_layout.addWidget(self.add_shift_button)
        buttons_layout.addStretch(1)
        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.save_button)

        scroll_area.setWidget(content_widget)
        layout.addWidget(scroll_area, 1)
        footer_widget = QWidget()
        footer_widget.setObjectName("responsiveContent")
        footer_widget.setLayout(buttons_layout)
        layout.addWidget(footer_widget)

        self.setLayout(layout)


    # Setup analog time input for QTimeEdit
    def _setup_analog_time_input(self, time_edit):
        time_edit.installEventFilter(self)
        time_edit.setCursor(QCursor(Qt.PointingHandCursor))

    def _add_shift_group_widget(self):
        self.shift_count += 1

        group_box = QGroupBox(f"Shift {self.shift_count} Schedule")

        shift_setting_layout = QHBoxLayout()

        from_setting_label = QLabel("From:")
        from_setting_label.setMinimumWidth(42)

        shift_from = QTimeEdit()
        shift_from.setDisplayFormat("HH:mm:ss")
        shift_from.setMinimumWidth(90)
        shift_from.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        shift_from.setTime(QTime(0, 0, 0))
        self._setup_analog_time_input(shift_from)

        to_setting_label = QLabel("To:")
        to_setting_label.setMinimumWidth(28)

        shift_to = QTimeEdit()
        shift_to.setDisplayFormat("HH:mm:ss")
        shift_to.setMinimumWidth(90)
        shift_to.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        shift_to.setTime(QTime(0, 0, 0))
        self._setup_analog_time_input(shift_to)

        delete_shift_button = QPushButton("Delete Shift")
        delete_shift_button.setCursor(QCursor(Qt.PointingHandCursor))
        delete_shift_button.setObjectName("dangerButton")
        delete_shift_button.clicked.connect(lambda: self._delete_shift_group_widget(group_box, shift_from, shift_to))

        shift_setting_layout.addWidget(from_setting_label)
        shift_setting_layout.addWidget(shift_from)
        shift_setting_layout.addWidget(to_setting_label)
        shift_setting_layout.addWidget(shift_to)
        shift_setting_layout.addWidget(delete_shift_button)
        group_box.setLayout(shift_setting_layout)
        self.shift_section_layout.addWidget(group_box)
        self.shift_time_fields.append({"from": shift_from, "to": shift_to})

    def _delete_shift_group_widget(self, group_box, shift_from, shift_to):
        if self.shift_section_layout.count() <= 1:
            ViewDialogMessageBox.warning(self, "Delete Shift", "Minimum 1 shift is required.")
            return

        deleted_shift_title = group_box.title()

        self.shift_time_fields = [
            item for item in self.shift_time_fields
            if not (item["from"] is shift_from and item["to"] is shift_to)
        ]

        self.shift_section_layout.removeWidget(group_box)
        group_box.deleteLater()

        self._reindex_shift_groups()
        self._append_log(f"{deleted_shift_title} Deleted")

    def _reindex_shift_groups(self):
        visible_shift_index = 1
        for index in range(self.shift_section_layout.count()):
            item = self.shift_section_layout.itemAt(index)
            widget = item.widget()
            if isinstance(widget, QGroupBox):
                widget.setTitle(f"Shift {visible_shift_index} Schedule")
                visible_shift_index += 1

        self.shift_count = visible_shift_index - 1

    def eventFilter(self, obj, event):
        if isinstance(obj, QTimeEdit) and event.type() == QEvent.MouseButtonPress:
            self._open_analog_time_picker(obj)
            return True
        return super().eventFilter(obj, event)

    def _open_analog_time_picker(self, target_time_edit):
        current_time = target_time_edit.time()

        dialog = ResponsiveDialog(self)
        dialog.setWindowTitle("Select Time")
        dialog.setModal(True)
        dialog.setFixedSize(420, 300)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        preview_label = QLabel()
        preview_label.setAlignment(Qt.AlignCenter)
        preview_label.setStyleSheet("color: #30364F; font-size: 18px; font-weight: bold;")
        layout.addWidget(preview_label)

        dials_layout = QHBoxLayout()

        def create_dial_widget(title, min_value, max_value, initial):
            wrap = QVBoxLayout()
            wrap.setSpacing(6)

            title_label = QLabel(title)
            title_label.setAlignment(Qt.AlignCenter)
            title_label.setStyleSheet("color: #30364F; font-weight: bold;")

            dial = QDial()
            dial.setRange(min_value, max_value)
            dial.setValue(initial)
            dial.setWrapping(True)
            dial.setNotchesVisible(True)

            value_label = QLabel(f"{initial:02d}")
            value_label.setAlignment(Qt.AlignCenter)
            value_label.setStyleSheet("color: #30364F; font-size: 14px;")

            wrap.addWidget(title_label)
            wrap.addWidget(dial)
            wrap.addWidget(value_label)
            return wrap, dial, value_label

        hour_wrap, hour_dial, hour_value = create_dial_widget("Hour", 0, 23, current_time.hour())
        minute_wrap, minute_dial, minute_value = create_dial_widget("Minute", 0, 59, current_time.minute())
        second_wrap, second_dial, second_value = create_dial_widget("Second", 0, 59, current_time.second())

        dials_layout.addLayout(hour_wrap)
        dials_layout.addLayout(minute_wrap)
        dials_layout.addLayout(second_wrap)
        layout.addLayout(dials_layout)

        def refresh_preview():
            h = hour_dial.value()
            m = minute_dial.value()
            s = second_dial.value()
            hour_value.setText(f"{h:02d}")
            minute_value.setText(f"{m:02d}")
            second_value.setText(f"{s:02d}")
            preview_label.setText(f"{h:02d}:{m:02d}:{s:02d}")

        hour_dial.valueChanged.connect(refresh_preview)
        minute_dial.valueChanged.connect(refresh_preview)
        second_dial.valueChanged.connect(refresh_preview)
        refresh_preview()

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec_() == QDialog.Accepted:
            target_time_edit.setTime(
                QTime(hour_dial.value(), minute_dial.value(), second_dial.value())
            )

    """ AREA FUNCTION LOG """
    def _append_log(self, message):
        now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
        self.log_box.append(
            f"<span style='color: #F3B544; font-weight: bold;'>{now} - [INFO] </span>"
            f"<span style='color: #D7E2EE;'>{message}</span>"
        )
        self.__class__._persisted_log_html = self.log_box.toHtml()

    def closeEvent(self, event):
        self.__class__._persisted_log_html = self.log_box.toHtml()
        super().closeEvent(event)

    def add_shift(self):
        self._add_shift_group_widget()
        self._append_log(f"Shift {self.shift_count} Added")
   
    def save_shift_schedule_settings(self):
        reply = ViewDialogMessageBox.question(
            self,
            "Save Shift Schedule",
            "Are you sure you want to save the shift schedule settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No
        )

        if reply == ViewDialogMessageBox.Yes:
            shift_schedule = []
            for index, shift in enumerate(self.shift_time_fields, start=1):
                shift_from = shift["from"].time().toString("HH:mm:ss")
                shift_to = shift["to"].time().toString("HH:mm:ss")
                shift_schedule.append({
                    "shift_number": index,
                    "from": shift_from,
                    "to": shift_to
                })

            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_shift_schedule = {
                "shift_schedule": shift_schedule,
                "timestamp": now
            }

            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_shift_schedule(config_shift_schedule, dialog=self)
            self._append_log("Shift Schedule Settings Saved")

    def load_shift_schedule_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_shift_schedule = self.config_saver.load_config_shift_schedule()
        if config_shift_schedule:
            shift_schedule = config_shift_schedule.get("shift_schedule", [])
            for index, shift in enumerate(shift_schedule):
                if index < len(self.shift_time_fields):
                    self.shift_time_fields[index]["from"].setTime(QTime.fromString(shift["from"], "HH:mm:ss"))
                    self.shift_time_fields[index]["to"].setTime(QTime.fromString(shift["to"], "HH:mm:ss"))
                else:
                    self._add_shift_group_widget()
                    self.shift_time_fields[-1]["from"].setTime(QTime.fromString(shift["from"], "HH:mm:ss"))
                    self.shift_time_fields[-1]["to"].setTime(QTime.fromString(shift["to"], "HH:mm:ss"))
        else:
            self._append_log("No Shift Schedule Settings Found")