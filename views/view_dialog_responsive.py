from imports import *


def fit_window_to_screen(window, preferred_size=None, min_size=(320, 180)):
    screen = window.screen()
    if screen is None:
        screen = QApplication.primaryScreen()
    if screen is None:
        return

    available = screen.availableGeometry()
    max_width = max(240, available.width() - 32)
    max_height = max(200, available.height() - 32)
    preferred_size = preferred_size or window.size()

    window.setMinimumSize(min(min_size[0], max_width), min(min_size[1], max_height))
    window.setMaximumSize(max_width, max_height)
    window.resize(
        min(max(preferred_size.width(), window.minimumWidth()), max_width),
        min(max(preferred_size.height(), window.minimumHeight()), max_height),
    )

    parent = window.parentWidget()
    if parent is not None and parent.isVisible():
        parent_geometry = parent.frameGeometry()
        window.move(
            parent_geometry.center().x() - window.width() // 2,
            parent_geometry.center().y() - window.height() // 2,
        )
    else:
        window.move(
            available.center().x() - window.width() // 2,
            available.center().y() - window.height() // 2,
        )


class ResponsiveDialog(QDialog):
    """Base dialog that keeps its content usable within the current screen."""

    scroll_content = True
    _modern_theme_applied = False
    _MODERN_THEME = """
        QDialog#responsiveDialog {
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 #111A2E, stop: 1 #202C45
            );
            color: #E3EDF6;
            font-family: 'Segoe UI', Arial, sans-serif;
        }
        QDialog#responsiveDialog QLabel {
            color: #DCE8F3;
        }
        QDialog#responsiveDialog QLabel#dialogTitle {
            color: #F5FAFF;
            font-size: 22px;
            font-weight: 700;
        }
        QDialog#responsiveDialog QLabel#eyebrow {
            color: #F3B544;
            font-size: 11px;
            font-weight: 700;
        }
        QDialog#responsiveDialog QLabel#dialogSubtitle,
        QDialog#responsiveDialog QLabel#sectionHint {
            color: #B9C9DA;
            font-size: 13px;
        }
        QDialog#responsiveDialog QLabel#sectionTitle {
            color: #EAF4FC;
            font-size: 15px;
            font-weight: 700;
        }
        QDialog#responsiveDialog QLabel#settingLabel {
            color: #DCE8F3;
            font-size: 13px;
            font-weight: 600;
        }
        QDialog#responsiveDialog QLineEdit,
        QDialog#responsiveDialog QSpinBox,
        QDialog#responsiveDialog QDoubleSpinBox,
        QDialog#responsiveDialog QComboBox,
        QDialog#responsiveDialog QTimeEdit,
        QDialog#responsiveDialog QDateEdit {
            min-height: 34px;
            padding: 4px 9px;
            border: 1px solid rgba(166, 202, 228, 100);
            border-radius: 8px;
            background-color: rgba(8, 19, 35, 220);
            color: #FFFFFF;
            selection-background-color: #277B9E;
        }
        QDialog#responsiveDialog QLineEdit:focus {
            color: #FFFFFF;
        }
        QDialog#responsiveDialog QSpinBox:focus,
        QDialog#responsiveDialog QDoubleSpinBox:focus,
        QDialog#responsiveDialog QComboBox:focus,
        QDialog#responsiveDialog QTimeEdit:focus,
        QDialog#responsiveDialog QDateEdit:focus {
            border: 2px solid #59C7EE;
        }
        QDialog#responsiveDialog QComboBox QAbstractItemView {
            background-color: #17263B;
            color: #FFFFFF;
            selection-background-color: #277B9E;
        }
        QDialog#responsiveDialog QPushButton {
            min-height: 40px;
            padding: 0 18px;
            border: none;
            border-radius: 9px;
            background-color: #E6A52E;
            color: #252C40;
            font-weight: 700;
        }
        QDialog#responsiveDialog QPushButton:hover {
            background-color: #F0B444;
        }
        QDialog#responsiveDialog QPushButton#secondaryButton {
            border: 1px solid rgba(181, 208, 227, 115);
            background-color: rgba(255, 255, 255, 15);
            color: #E3EDF6;
        }
        QDialog#responsiveDialog QPushButton#secondaryButton:hover {
            background-color: rgba(255, 255, 255, 32);
        }
        QDialog#responsiveDialog QPushButton#dangerButton {
            border: 1px solid #E5646C;
            background-color: rgba(229, 100, 108, 35);
            color: #FFB0B5;
        }
        QDialog#responsiveDialog QPushButton#dangerButton:hover {
            background-color: rgba(229, 100, 108, 85);
        }
        QDialog#responsiveDialog QPushButton#saveButton {
            min-width: 100px;
            background-color: #E6A52E;
            color: #252C40;
        }
        QDialog#responsiveDialog QPushButton#saveButton:hover {
            background-color: #F0B444;
        }
        QDialog#responsiveDialog QPushButton#cancelButton {
            min-width: 100px;
            border: 1px solid rgba(181, 208, 227, 115);
            background-color: rgba(255, 255, 255, 15);
            color: #E3EDF6;
        }
        QDialog#responsiveDialog QPushButton#cancelButton:hover {
            background-color: rgba(255, 255, 255, 32);
        }
        QDialog#responsiveDialog QFrame#settingsCard,
        QDialog#responsiveDialog QFrame#logCard {
            background-color: rgba(16, 29, 49, 225);
            border: 1px solid rgba(111, 209, 244, 90);
            border-radius: 14px;
        }
        QDialog#responsiveDialog QGroupBox {
            margin-top: 10px;
            border: 1px solid rgba(111, 209, 244, 90);
            border-radius: 10px;
            color: #EAF4FC;
            font-weight: 700;
        }
        QDialog#responsiveDialog QGroupBox::title {
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 5px;
        }
        QDialog#responsiveDialog QTextEdit,
        QDialog#responsiveDialog QPlainTextEdit,
        QDialog#responsiveDialog QListWidget {
            border: 1px solid rgba(166, 202, 228, 65);
            border-radius: 8px;
            background-color: rgba(8, 19, 35, 180);
            color: #D7E2EE;
            padding: 7px;
        }
        QDialog#responsiveDialog QScrollArea {
            border: none;
            background: transparent;
        }
        QDialog#responsiveDialog QScrollBar:vertical,
        QDialog#responsiveDialog QScrollBar:horizontal {
            background: rgba(8, 19, 35, 100);
            border: none;
            border-radius: 4px;
            width: 9px;
            height: 9px;
            margin: 2px;
        }
        QDialog#responsiveDialog QScrollBar::handle:vertical,
        QDialog#responsiveDialog QScrollBar::handle:horizontal {
            background: rgba(166, 202, 228, 125);
            border-radius: 4px;
            min-height: 26px;
            min-width: 26px;
        }
        QDialog#responsiveDialog QScrollBar::add-line,
        QDialog#responsiveDialog QScrollBar::sub-line {
            width: 0;
            height: 0;
        }
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("responsiveDialog")
        self.setStyleSheet(self.styleSheet() + """
            QDialog#responsiveDialog QPushButton {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 7px 14px;
                min-height: 20px;
                font-weight: 600;
            }
            QDialog#responsiveDialog QPushButton:hover {
                border-color: #5b8ac5;
            }
            QDialog#responsiveDialog QLineEdit,
            QDialog#responsiveDialog QSpinBox,
            QDialog#responsiveDialog QDoubleSpinBox,
            QDialog#responsiveDialog QComboBox,
            QDialog#responsiveDialog QTimeEdit,
            QDialog#responsiveDialog QDateEdit {
                border: 1px solid #cbd5e1;
                border-radius: 7px;
                padding: 6px 8px;
                selection-background-color: #3b82f6;
            }
            QDialog#responsiveDialog QScrollArea {
                border: none;
                background: transparent;
            }
            QDialog#responsiveDialog QScrollBar:vertical,
            QDialog#responsiveDialog QScrollBar:horizontal {
                background: #e8edf4;
                border: none;
                border-radius: 5px;
                width: 10px;
                height: 10px;
                margin: 2px;
            }
            QDialog#responsiveDialog QScrollBar::handle:vertical,
            QDialog#responsiveDialog QScrollBar::handle:horizontal {
                background: #9aaac0;
                border-radius: 5px;
                min-height: 24px;
                min-width: 24px;
            }
        """)

    def setLayout(self, layout):
        if not self.scroll_content:
            super().setLayout(layout)
            return

        content = QWidget()
        content.setObjectName("responsiveContent")
        content.setLayout(layout)
        self._responsive_content_widget = content

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setWidget(content)

        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(8, 8, 8, 8)
        outer_layout.setSpacing(0)
        outer_layout.addWidget(scroll_area)
        super().setLayout(outer_layout)

    def showEvent(self, event):
        if not getattr(self, "_responsive_size_configured", False):
            self._responsive_size_configured = True
            fit_window_to_screen(self, self.size())
        super().showEvent(event)

    def apply_modern_theme(self, preserve_styles=()):
        """Apply the shared dark theme while preserving explicitly styled widgets."""
        preserved_widgets = set(preserve_styles)
        if not self._modern_theme_applied:
            self.setStyleSheet(self.styleSheet() + self._MODERN_THEME)
            self._modern_theme_applied = True

        content_theme = self._MODERN_THEME.replace(
            "QDialog#responsiveDialog", "QWidget#responsiveContent"
        )
        content_widgets = []
        responsive_content = getattr(self, "_responsive_content_widget", None)
        if responsive_content is not None:
            content_widgets.append(responsive_content)
        for content_widget in self.findChildren(QWidget, "responsiveContent"):
            if content_widget not in content_widgets:
                content_widgets.append(content_widget)
        for scroll_area in self.findChildren(QScrollArea):
            scroll_content = scroll_area.widget()
            if scroll_content is not None and scroll_content not in content_widgets:
                scroll_content.setObjectName("responsiveContent")
                content_widgets.append(scroll_content)
        for content_widget in content_widgets:
            content_widget.setStyleSheet(content_theme)

        styled_types = (
            QLabel,
            QLineEdit,
            QSpinBox,
            QDoubleSpinBox,
            QComboBox,
            QTimeEdit,
            QDateEdit,
            QPushButton,
            QGroupBox,
            QTextEdit,
            QPlainTextEdit,
            QListWidget,
        )
        for widget in self.findChildren(QWidget):
            if widget not in preserved_widgets and isinstance(widget, styled_types):
                widget.setStyleSheet("")
            if isinstance(widget, QLineEdit):
                palette = widget.palette()
                palette.setColor(QPalette.PlaceholderText, QColor("#FFFFFF"))
                widget.setPalette(palette)
            if widget in preserved_widgets or not isinstance(widget, styled_types):
                continue
            if isinstance(widget, QPushButton):
                button_text = widget.text().strip().lower()
                if widget.objectName() not in {
                    "saveButton",
                    "cancelButton",
                    "secondaryButton",
                    "dangerButton",
                }:
                    if button_text in {"cancel", "close", "browse", "remove"}:
                        widget.setObjectName("secondaryButton")
                    elif button_text.startswith("delete"):
                        widget.setObjectName("dangerButton")
                widget.setCursor(QCursor(Qt.PointingHandCursor))

    def add_dialog_heading(self, layout, eyebrow, title, subtitle, centered=False):
        heading = QWidget()
        heading_layout = QVBoxLayout(heading)
        heading_layout.setContentsMargins(0, 0, 0, 4)
        heading_layout.setSpacing(5)
        alignment = Qt.AlignLeft if centered else Qt.AlignLeft

        eyebrow_label = QLabel(eyebrow)
        eyebrow_label.setObjectName("eyebrow")
        eyebrow_label.setAlignment(alignment)

        title_label = QLabel(title)
        title_label.setObjectName("dialogTitle")
        title_label.setAlignment(alignment)
        title_label.setWordWrap(True)

        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("dialogSubtitle")
        subtitle_label.setAlignment(alignment)
        subtitle_label.setWordWrap(True)

        heading_layout.addWidget(eyebrow_label)
        heading_layout.addWidget(title_label)
        heading_layout.addWidget(subtitle_label)
        layout.addWidget(heading)
        return heading

    def create_dialog_card(self, object_name):
        card = QFrame()
        card.setObjectName(object_name)
        return card

    def install_pinned_content_layout(self, content_layout, footer_layout):
        content = QWidget()
        content.setObjectName("responsiveContent")
        content.setLayout(content_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setWidget(content)

        footer = QWidget()
        footer.setObjectName("responsiveContent")
        footer.setLayout(footer_layout)

        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(8, 8, 8, 8)
        outer_layout.setSpacing(10)
        outer_layout.addWidget(scroll_area, 1)
        outer_layout.addWidget(footer)
        self.setLayout(outer_layout)
