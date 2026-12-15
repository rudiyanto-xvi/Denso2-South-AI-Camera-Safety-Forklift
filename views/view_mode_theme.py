from imports import *


class ThemeSwitch(QCheckBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setChecked(True)
        self.setFixedSize(48, 26)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Switch between light and dark themes")
        self.setAccessibleName("Dark theme")

    def sizeHint(self):
        return QSize(48, 26)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        track = QRectF(1, 2, self.width() - 2, self.height() - 4)
        track_color = QColor("#38536F" if self.isChecked() else "#C7D2DE")
        painter.setPen(Qt.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)

        knob_diameter = track.height() - 4
        knob_x = (
            track.right() - knob_diameter - 2
            if self.isChecked()
            else track.left() + 2
        )
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(
            QRectF(knob_x, track.top() + 2, knob_diameter, knob_diameter)
        )


class ThemeModeIcon(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_dark = True
        self.setFixedSize(28, 28)
        self.setAccessibleName("Dark theme: moon and stars")

    def set_dark(self, is_dark):
        self._is_dark = bool(is_dark)
        self.setAccessibleName(
            "Dark theme: moon and stars"
            if self._is_dark
            else "Light theme: sun and cloud"
        )
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)

        if self._is_dark:
            moon = QPainterPath()
            moon.addEllipse(QRectF(4, 4, 17, 17))
            cutout = QPainterPath()
            cutout.addEllipse(QRectF(10, 1, 17, 17))
            painter.setBrush(QColor("#F6C96B"))
            painter.drawPath(moon.subtracted(cutout))

            painter.setBrush(QColor("#8FC8F4"))
            for x, y, size in ((20, 6, 2.2), (23, 13, 1.7), (15, 23, 1.5)):
                painter.drawEllipse(QRectF(x, y, size, size))
            painter.setBrush(Qt.NoBrush)
            painter.setPen(
                QPen(QColor("#8FC8F4"), 1.2, Qt.SolidLine, Qt.RoundCap)
            )
            painter.drawLine(22, 19, 22, 23)
            painter.drawLine(20, 21, 24, 21)
            return

        sun_color = QColor("#F1B84B")
        painter.setPen(QPen(sun_color, 1.5, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(sun_color)
        painter.drawEllipse(QRectF(7, 4, 9, 9))
        painter.setBrush(Qt.NoBrush)
        for x1, y1, x2, y2 in (
            (11.5, 1, 11.5, 3),
            (5.5, 5, 4, 3.5),
            (17.5, 5, 19, 3.5),
        ):
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        cloud = QPainterPath()
        cloud.moveTo(5, 22)
        cloud.cubicTo(2.1, 22, 1.5, 18.3, 3.7, 16.7)
        cloud.cubicTo(4.8, 15.9, 6, 15.9, 7, 16.2)
        cloud.cubicTo(7.6, 13.2, 10.5, 11.7, 13, 12.6)
        cloud.cubicTo(14.6, 13.1, 15.5, 14.4, 15.8, 15.8)
        cloud.cubicTo(18.6, 15, 21, 16.9, 21, 19.1)
        cloud.cubicTo(21, 20.8, 19.7, 22, 18, 22)
        cloud.closeSubpath()
        painter.setBrush(QColor("#DCE8F3"))
        painter.setPen(QPen(QColor("#8AA3BA"), 1.1))
        painter.drawPath(cloud)


class ThemeManager(QObject):
    _DARK_DIALOG_STYLE = """
        QDialog {
            background: #111A2E;
            color: #E3EDF6;
        }
        QDialog QLabel {
            color: #DCE8F3;
        }
        QDialog QLabel#dialogTitle { color: #F5FAFF; }
        QDialog QLabel#eyebrow { color: #F3B544; }
        QDialog QLabel#dialogSubtitle,
        QDialog QLabel#sectionHint { color: #B9C9DA; }
        QDialog QLabel#sectionTitle { color: #EAF4FC; }
        QDialog QLabel#settingLabel { color: #DCE8F3; }
        QDialog QFrame#settingsCard,
        QDialog QFrame#logCard,
        QDialog QFrame#recordCard,
        QDialog QFrame#filterCard {
            background: #101D31;
            border-color: #3D5971;
        }
        QDialog QLineEdit,
        QDialog QSpinBox,
        QDialog QDoubleSpinBox,
        QDialog QComboBox,
        QDialog QTimeEdit,
        QDialog QDateEdit,
        QDialog QTextEdit,
        QDialog QPlainTextEdit,
        QDialog QListWidget,
        QDialog QTableWidget,
        QDialog QTableView,
        QDialog QTreeWidget {
            background: #081323;
            color: #E3EDF6;
            selection-background-color: #277B9E;
            selection-color: #FFFFFF;
            border-color: #526A82;
        }
        QDialog QHeaderView::section {
            background: #1B2B42;
            color: #E3EDF6;
            border-color: #3D526B;
        }
        QDialog QGroupBox {
            color: #EAF4FC;
            border-color: #3D5971;
        }
        QDialog QPushButton {
            background: #E6A52E;
            color: #252C40;
            border-color: #E6A52E;
        }
        QDialog QPushButton#cancelButton,
        QDialog QPushButton#secondaryButton {
            background: #26374A;
            color: #E3EDF6;
            border-color: #526A82;
        }
        QDialog QPushButton#dangerButton {
            background: #5A3038;
            color: #FFB0B5;
            border-color: #E5646C;
        }
        QDialog QScrollArea,
        QDialog QScrollArea > QWidget > QWidget {
            background: transparent;
        }
        QDialog QScrollBar:vertical,
        QDialog QScrollBar:horizontal {
            background: #0B1728;
        }
        QDialog QScrollBar::handle:vertical,
        QDialog QScrollBar::handle:horizontal {
            background: #526A82;
        }
        QDialog#responsiveDialog {
            background: #111A2E;
            color: #E3EDF6;
        }
        QDialog#responsiveDialog QLabel { color: #DCE8F3; }
        QDialog#responsiveDialog QLabel#dialogTitle { color: #F5FAFF; }
        QDialog#responsiveDialog QLabel#eyebrow { color: #F3B544; }
        QDialog#responsiveDialog QLabel#dialogSubtitle,
        QDialog#responsiveDialog QLabel#sectionHint { color: #B9C9DA; }
        QDialog#responsiveDialog QLabel#sectionTitle { color: #EAF4FC; }
        QDialog#responsiveDialog QLabel#settingLabel { color: #DCE8F3; }
        QDialog#responsiveDialog QFrame#settingsCard,
        QDialog#responsiveDialog QFrame#logCard {
            background: #101D31;
            border-color: #3D5971;
        }
        QDialog#responsiveDialog QLineEdit,
        QDialog#responsiveDialog QSpinBox,
        QDialog#responsiveDialog QDoubleSpinBox,
        QDialog#responsiveDialog QComboBox,
        QDialog#responsiveDialog QTimeEdit,
        QDialog#responsiveDialog QDateEdit,
        QDialog#responsiveDialog QTextEdit,
        QDialog#responsiveDialog QPlainTextEdit,
        QDialog#responsiveDialog QListWidget {
            background: #081323;
            color: #E3EDF6;
            border-color: #526A82;
        }
        QDialog#responsiveDialog QPushButton#cancelButton,
        QDialog#responsiveDialog QPushButton#secondaryButton {
            background: #26374A;
            color: #E3EDF6;
            border-color: #526A82;
        }
        QWidget#responsiveContent QLabel { color: #DCE8F3; }
        QWidget#responsiveContent QLabel#dialogTitle { color: #F5FAFF; }
        QWidget#responsiveContent QLabel#eyebrow { color: #F3B544; }
        QWidget#responsiveContent QLabel#dialogSubtitle,
        QWidget#responsiveContent QLabel#sectionHint { color: #B9C9DA; }
        QWidget#responsiveContent QLabel#sectionTitle { color: #EAF4FC; }
        QWidget#responsiveContent QLabel#settingLabel { color: #DCE8F3; }
        QWidget#responsiveContent QLineEdit,
        QWidget#responsiveContent QSpinBox,
        QWidget#responsiveContent QDoubleSpinBox,
        QWidget#responsiveContent QComboBox,
        QWidget#responsiveContent QTimeEdit,
        QWidget#responsiveContent QDateEdit {
            background: #081323;
            color: #E3EDF6;
            border-color: #526A82;
        }
        QWidget#responsiveContent QPushButton#cancelButton,
        QWidget#responsiveContent QPushButton#secondaryButton {
            background: #26374A;
            color: #E3EDF6;
            border-color: #526A82;
        }
    """
    _LIGHT_DIALOG_STYLE = """
        QDialog {
            background: #F3F6FA;
            color: #26374A;
        }
        QDialog QLabel {
            color: #35485C;
        }
        QDialog QLabel#dialogTitle { color: #1B2A3D; }
        QDialog QLabel#eyebrow { color: #A86C0B; }
        QDialog QLabel#dialogSubtitle,
        QDialog QLabel#sectionHint { color: #52657A; }
        QDialog QLabel#sectionTitle { color: #26374A; }
        QDialog QLabel#settingLabel { color: #35485C; }
        QDialog QFrame#settingsCard,
        QDialog QFrame#logCard,
        QDialog QFrame#recordCard,
        QDialog QFrame#filterCard {
            background: #FFFFFF;
            border-color: #D2DCE8;
        }
        QDialog QLineEdit,
        QDialog QSpinBox,
        QDialog QDoubleSpinBox,
        QDialog QComboBox,
        QDialog QTimeEdit,
        QDialog QDateEdit,
        QDialog QTextEdit,
        QDialog QPlainTextEdit,
        QDialog QListWidget,
        QDialog QTableWidget,
        QDialog QTableView,
        QDialog QTreeWidget {
            background: #FFFFFF;
            color: #26374A;
            selection-background-color: #CDE4F5;
            selection-color: #1B2A3D;
            border-color: #C7D2DE;
        }
        QDialog QHeaderView::section {
            background: #E8EEF5;
            color: #26374A;
            border-color: #D2DCE8;
        }
        QDialog QGroupBox {
            color: #26374A;
            border-color: #D2DCE8;
        }
        QDialog QPushButton {
            background: #E6A52E;
            color: #252C40;
            border-color: #D79A27;
        }
        QDialog QPushButton#cancelButton,
        QDialog QPushButton#secondaryButton {
            background: #EDF2F7;
            color: #35485C;
            border-color: #C7D2DE;
        }
        QDialog QPushButton#dangerButton {
            background: #FCEEEE;
            color: #8A343A;
            border-color: #E8A6AA;
        }
        QDialog QScrollArea,
        QDialog QScrollArea > QWidget > QWidget {
            background: transparent;
        }
        QDialog QScrollBar:vertical,
        QDialog QScrollBar:horizontal {
            background: #E8EEF5;
        }
        QDialog QScrollBar::handle:vertical,
        QDialog QScrollBar::handle:horizontal {
            background: #A7B7C8;
        }
        QDialog#responsiveDialog {
            background: #F3F6FA;
            color: #26374A;
        }
        QDialog#responsiveDialog QLabel { color: #35485C; }
        QDialog#responsiveDialog QLabel#dialogTitle { color: #1B2A3D; }
        QDialog#responsiveDialog QLabel#eyebrow { color: #A86C0B; }
        QDialog#responsiveDialog QLabel#dialogSubtitle,
        QDialog#responsiveDialog QLabel#sectionHint { color: #52657A; }
        QDialog#responsiveDialog QLabel#sectionTitle { color: #26374A; }
        QDialog#responsiveDialog QLabel#settingLabel { color: #35485C; }
        QDialog#responsiveDialog QFrame#settingsCard,
        QDialog#responsiveDialog QFrame#logCard {
            background: #FFFFFF;
            border-color: #D2DCE8;
        }
        QDialog#responsiveDialog QLineEdit,
        QDialog#responsiveDialog QSpinBox,
        QDialog#responsiveDialog QDoubleSpinBox,
        QDialog#responsiveDialog QComboBox,
        QDialog#responsiveDialog QTimeEdit,
        QDialog#responsiveDialog QDateEdit,
        QDialog#responsiveDialog QTextEdit,
        QDialog#responsiveDialog QPlainTextEdit,
        QDialog#responsiveDialog QListWidget {
            background: #FFFFFF;
            color: #26374A;
            border-color: #C7D2DE;
        }
        QDialog#responsiveDialog QPushButton#cancelButton,
        QDialog#responsiveDialog QPushButton#secondaryButton {
            background: #EDF2F7;
            color: #35485C;
            border-color: #C7D2DE;
        }
        QWidget#responsiveContent QLabel { color: #35485C; }
        QWidget#responsiveContent QLabel#dialogTitle { color: #1B2A3D; }
        QWidget#responsiveContent QLabel#eyebrow { color: #A86C0B; }
        QWidget#responsiveContent QLabel#dialogSubtitle,
        QWidget#responsiveContent QLabel#sectionHint { color: #52657A; }
        QWidget#responsiveContent QLabel#sectionTitle { color: #26374A; }
        QWidget#responsiveContent QLabel#settingLabel { color: #35485C; }
        QWidget#responsiveContent QLineEdit,
        QWidget#responsiveContent QSpinBox,
        QWidget#responsiveContent QDoubleSpinBox,
        QWidget#responsiveContent QComboBox,
        QWidget#responsiveContent QTimeEdit,
        QWidget#responsiveContent QDateEdit {
            background: #FFFFFF;
            color: #26374A;
            border-color: #C7D2DE;
        }
        QWidget#responsiveContent QPushButton#cancelButton,
        QWidget#responsiveContent QPushButton#secondaryButton {
            background: #EDF2F7;
            color: #35485C;
            border-color: #C7D2DE;
        }
    """

    def __init__(self, application, is_dark=True):
        super().__init__(application)
        self.application = application
        self._is_dark = bool(is_dark)
        application.installEventFilter(self)
        self._apply_to_open_dialogs()

    def eventFilter(self, watched, event):
        if (
            isinstance(watched, QDialog)
            and not isinstance(watched, QMessageBox)
            and event.type() == QEvent.Show
        ):
            self._apply_dialog_theme(watched)
        return super().eventFilter(watched, event)

    def set_theme(self, is_dark):
        self._is_dark = bool(is_dark)
        self._apply_to_open_dialogs()

    def _apply_to_open_dialogs(self):
        for widget in self.application.topLevelWidgets():
            if isinstance(widget, QDialog) and not isinstance(widget, QMessageBox):
                self._apply_dialog_theme(widget)

    def _apply_dialog_theme(self, dialog):
        if isinstance(dialog, QMessageBox):
            return

        property_name = "_theme_base_stylesheet"
        base_stylesheet = dialog.property(property_name)
        if base_stylesheet is None:
            base_stylesheet = dialog.styleSheet()
            dialog.setProperty(property_name, base_stylesheet)

        theme_stylesheet = (
            self._DARK_DIALOG_STYLE if self._is_dark else self._LIGHT_DIALOG_STYLE
        )
        dialog.setStyleSheet(f"{base_stylesheet}\n{theme_stylesheet}")

        content_stylesheet = (
            theme_stylesheet
            .replace("QWidget#responsiveContent", "QDialog")
            .replace("QDialog#responsiveDialog", "QDialog")
            .replace("QDialog", "QWidget#responsiveContent")
        )
        for content_widget in dialog.findChildren(QWidget, "responsiveContent"):
            content_base = content_widget.property(property_name)
            if content_base is None:
                content_base = content_widget.styleSheet()
                content_widget.setProperty(property_name, content_base)
            content_widget.setStyleSheet(
                f"{content_base}\n{content_stylesheet}"
            )
