from imports import *
from views.view_dialog_responsive import ResponsiveDialog
from backend.back_status_signals import BackStatusSignals

class ViewDialogReason(ResponsiveDialog):
    """Dialog with a text area to enter the reason for a violation."""

    MAX_LENGTH = 255  # matches TB_H_VIOLATION.FDESCRIPTION VARCHAR(255)
    MIN_LENGTH = 5

    def __init__(self, parent=None, title="Reason for Violation", unlocked_by=None, violation_ids=None, initial_text=""):
        super().__init__(parent)
        self.unlocked_by = unlocked_by
        self.violation_ids = violation_ids
        self.initial_text = initial_text
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        self.reason = ""
        self._violation_moved_to_history = False
        self.reset_signal_moxa = BackStatusSignals()
        self.initUI(title)

    def initUI(self, title):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title_label)

        hint_label = QLabel("Please describe the reason for this violation.")
        hint_label.setWordWrap(True)
        layout.addWidget(hint_label)

        self.reason_input = QPlainTextEdit()
        self.reason_input.setPlaceholderText("Type the reason here...")
        self.reason_input.setMinimumHeight(140)
        self.reason_input.setStyleSheet("""
            QPlainTextEdit {
                padding: 8px;
                border: 1px solid #B8C0CC;
                border-radius: 6px;
                font-size: 14px;
            }
            QPlainTextEdit:focus { border: 1px solid #30364F; }
        """)
        self.reason_input.setFixedWidth(750)
        self.reason_input.setFixedHeight(400)
        self.reason_input.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.reason_input)

        self.counter_label = QLabel(f"0 / {self.MAX_LENGTH}")
        self.counter_label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.counter_label)

        self.validation_message = QLabel()
        self.validation_message.setWordWrap(True)
        self.validation_message.setStyleSheet("color: #c0392b; font-weight: bold;")
        self.validation_message.hide()
        layout.addWidget(self.validation_message)

        buttons_layout = QHBoxLayout()
        ok_button = QPushButton("Submit")
        cancel_button = QPushButton("Cancel")
        self.cancel_button = cancel_button
        ok_button.setCursor(QCursor(Qt.PointingHandCursor))
        cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        ok_button.setStyleSheet("background-color: #30364F; color: white; padding: 8px 16px; border-radius: 5px;")
        cancel_button.setStyleSheet("background-color: #ACBAC4; color: black; padding: 8px 16px; border-radius: 5px;")
        buttons_layout.addStretch()
        buttons_layout.addWidget(ok_button)
        buttons_layout.addWidget(cancel_button)
        layout.addLayout(buttons_layout)

        ok_button.clicked.connect(self.submit_reason)
        cancel_button.clicked.connect(self.reject)

        self.setLayout(layout)
        if self.initial_text:
            self.reason_input.setPlainText(self.initial_text)
            self.reason_input.moveCursor(QTextCursor.End)
        self.reason_input.setFocus()

    def _on_text_changed(self):
        text = self.reason_input.toPlainText()
        if len(text) > self.MAX_LENGTH:
            cursor = self.reason_input.textCursor()
            self.reason_input.blockSignals(True)
            self.reason_input.setPlainText(text[:self.MAX_LENGTH])
            self.reason_input.blockSignals(False)
            cursor.setPosition(self.MAX_LENGTH)
            self.reason_input.setTextCursor(cursor)
            text = text[:self.MAX_LENGTH]
        self.counter_label.setText(f"{len(text)} / {self.MAX_LENGTH}")
        self.validation_message.hide()

    def submit_reason(self):
        """Validate the text and close with the trimmed reason in self.reason."""
        reason = " ".join(self.reason_input.toPlainText().split())
        if len(reason) < self.MIN_LENGTH:
            self.validation_message.setText(f"Reason must be at least {self.MIN_LENGTH} characters.")
            self.validation_message.show()
            self.reason_input.setFocus()
            return

        # Without unlock info (plain reason prompt) just return the reason.
        if self.unlocked_by is not None:
            if not self._violation_moved_to_history:
                from backend.back_data_violation import BackDataViolation
                if not BackDataViolation().move_to_history(reason, self.unlocked_by, self.violation_ids):
                    self.validation_message.setText("Failed to move the violation to history. Please try again.")
                    self.validation_message.show()
                    return
                self._violation_moved_to_history = True

            if not self.reset_signal_moxa.reset_all_moxa_signals():
                self.validation_message.setText(
                    "Violation moved to history, but failed to reset MOXA signals. "
                    "Please retry submitting to reset the signals."
                )
                self.validation_message.show()
                self.reason_input.setEnabled(False)
                self.cancel_button.setEnabled(False)
                return

        self.reason = reason
        self.accept()
