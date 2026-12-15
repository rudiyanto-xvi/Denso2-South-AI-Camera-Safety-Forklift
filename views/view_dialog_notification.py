import re

from imports import *


class ViewDialogNotification(QDialog):
    _NOTIFICATION_STYLES = {
        "info": ("#4AA3DF", "i", "INFORMATION"),
        "success": ("#49C97B", "✓", "SUCCESS"),
        "warning": ("#E8B84F", "!", "WARNING"),
        "error": ("#F07D7D", "×", "ERROR"),
    }

    def __init__(
        self,
        title="Notification",
        message="",
        notification_type="info",
        parent=None,
    ):
        super().__init__(parent)
        if notification_type not in self._NOTIFICATION_STYLES:
            raise ValueError(
                "notification_type must be info, success, warning, or error"
            )

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setObjectName("notificationDialog")
        self.setFixedWidth(390)

        self.initUI()
        self.set_notification(title, message, notification_type)

    def initUI(self):
        self.card = QFrame(self)
        self.card.setObjectName("notificationCard")
        self.card.setStyleSheet(
            """
            QFrame#notificationCard {
                background-color: #152238;
                border: 1px solid #3B5571;
                border-radius: 14px;
            }
            QLabel#notificationTitle {
                color: #F5FAFF;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#notificationType {
                color: #91A8C0;
                font-size: 9px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#notificationMessage {
                color: #C3D0DF;
                font-size: 12px;
            }
            QLabel#notificationIcon {
                border-radius: 15px;
                font-size: 18px;
                font-weight: 700;
            }
            QFrame#notificationAccent {
                border: none;
                border-radius: 2px;
            }
            QPushButton#notificationClose {
                background: transparent;
                border: none;
                border-radius: 12px;
                color: #8FA3BA;
                font-size: 18px;
                font-weight: 600;
                min-width: 24px;
                max-width: 24px;
                min-height: 24px;
                max-height: 24px;
            }
            QPushButton#notificationClose:hover {
                background-color: #30445D;
                color: #FFFFFF;
            }
            """
        )

        self.icon_label = QLabel(self.card)
        self.icon_label.setObjectName("notificationIcon")
        self.icon_label.setFixedSize(38, 38)
        self.icon_label.setAlignment(Qt.AlignCenter)

        self.accent_bar = QFrame(self.card)
        self.accent_bar.setObjectName("notificationAccent")
        self.accent_bar.setFixedWidth(4)

        self.type_label = QLabel(self.card)
        self.type_label.setObjectName("notificationType")

        self.title_label = QLabel(self.card)
        self.title_label.setObjectName("notificationTitle")
        self.title_label.setWordWrap(True)
        self.title_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.title_label.setMinimumSize(0, 40)

        self.message_label = QLabel(self.card)
        self.message_label.setObjectName("notificationMessage")
        self.message_label.setWordWrap(True)
        self.message_label.setTextFormat(Qt.PlainText)

        self.close_button = QPushButton("×", self.card)
        self.close_button.setObjectName("notificationClose")
        self.close_button.setCursor(Qt.PointingHandCursor)
        self.close_button.setToolTip("Close notification")
        self.close_button.clicked.connect(self.close)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)
        text_layout.addWidget(self.type_label)
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.message_label)

        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(12, 12, 10, 12)
        content_layout.setSpacing(12)
        content_layout.addWidget(self.accent_bar)
        content_layout.addWidget(self.icon_label, 0, Qt.AlignTop)
        content_layout.addLayout(text_layout, 1)
        content_layout.addWidget(self.close_button, 0, Qt.AlignTop)
        self.card.setLayout(content_layout)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.card)

    def set_notification(self, title, message, notification_type="info"):
        if notification_type not in self._NOTIFICATION_STYLES:
            raise ValueError(
                "notification_type must be info, success, warning, or error"
            )

        self._notification_type = notification_type

        accent, symbol, type_label = self._NOTIFICATION_STYLES[notification_type]
        self.type_label.setText(type_label)
        self.title_label.setText(self._allow_long_word_wrap(title))
        self.message_label.setText(self._allow_long_word_wrap(message))
        self.icon_label.setText(symbol)
        color = QColor(accent)
        icon_background = (
            f"rgba({color.red()}, {color.green()}, {color.blue()}, 38)"
        )
        self.icon_label.setStyleSheet(
            f"background-color: {icon_background}; color: {accent};"
        )
        self.accent_bar.setStyleSheet(f"background-color: {accent};")
        self.adjustSize()

    @staticmethod
    def _allow_long_word_wrap(text, chunk_size=16):
        return re.sub(
            rf"\S{{{chunk_size}}}(?=\S)",
            lambda match: match.group() + "\u200b",
            str(text),
        )

    def showEvent(self, event):
        self._move_to_top_right()
        super().showEvent(event)

    def _move_to_top_right(self):
        screen = None
        if self.parentWidget() is not None:
            screen = self.parentWidget().window().screen()
        if screen is None:
            screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return

        margin = 16
        available = screen.availableGeometry()
        self.move(
            available.right() - self.width() - margin + 1,
            available.top() + margin,
        )
