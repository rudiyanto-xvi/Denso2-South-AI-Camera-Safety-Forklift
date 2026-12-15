"""Reusable, modern-styled message boxes for the application."""

import re

from imports import *


class ViewDialogMessageBox(QMessageBox):
	"""A compact message box with a consistent, polished appearance."""

	_STYLE = """
		QMessageBox {
			background-color: #f7faff;
			color: #b8c9dc;
			font-family: 'Segoe UI', Arial, sans-serif;
			font-size: 14px;
		}
		QMessageBox QLabel {
			color: #344256;
			padding: 8px 12px 8px 4px;
		}
		QMessageBox QLabel#qt_msgbox_label {
			color: #24364d;
			font-size: 14px;
			font-weight: 600;
			padding-top: 4px;
			padding-bottom: 4px;
		}
		QMessageBox QLabel#qt_msgbox_informativelabel {
			color: #607187;
			font-size: 13px;
		}
		QMessageBox QPushButton {
			background-color: #edf2f8;
			color: #26364a;
			border: 1px solid #d6e0ec;
			border-radius: 9px;
			padding: 8px 18px;
			font-weight: 600;
		}
		QMessageBox QPushButton:hover {
			background-color: #e1eaf5;
			border-color: #b8c9dc;
		}
		QMessageBox QPushButton:pressed {
			background-color: #d4e0ed;
		}
		QMessageBox QPushButton:default,
		QMessageBox QPushButton:default:hover,
		QMessageBox QPushButton:default:pressed {
			background-color: #edf2f8;
			color: #26364a;
			border: 1px solid #d6e0ec;
			border-radius: 9px;
		}
	"""

	def __init__(self, title="Informasi", message="", icon=QMessageBox.Information,
				 buttons=QMessageBox.Ok, parent=None):
		super().__init__(parent)
		self.setWindowTitle(title)
		self.setText(self._allow_long_word_wrap(message))
		self.setTextFormat(Qt.PlainText)
		self.setIcon(icon)
		self.setIconPixmap(self._make_icon_pixmap(icon))
		self.setStandardButtons(buttons)
		screen = self.screen() or QApplication.primaryScreen()
		max_width = 560
		max_height = 600
		if screen is not None:
			available = screen.availableGeometry()
			max_width = max(360, available.width() - 32)
			max_height = max(200, available.height() - 32)

		style = self._STYLE.replace("min-width: 260px;", f"min-width: {min(260, max_width - 100)}px;")
		style = style.replace("max-width: 460px;", f"max-width: {min(460, max_width - 80)}px;")
		self.setStyleSheet(style)

		message_label = self.findChild(QLabel, "qt_msgbox_label")
		if message_label is not None:
			message_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
			message_label.setWordWrap(True)

		for button in self.buttons():
			button.setCursor(QCursor(Qt.PointingHandCursor))

		if buttons & QMessageBox.Yes:
			self.setDefaultButton(QMessageBox.Yes)

		self.setMinimumWidth(min(400, max_width))
		self.setMaximumSize(max_width, max_height)
		self.resize(
			min(self.sizeHint().width(), max_width),
			min(self.sizeHint().height(), max_height),
		)

	@staticmethod
	def _allow_long_word_wrap(message, chunk=16):
		"""QLabel only wraps at word boundaries, so add zero-width breaks inside very long words."""
		return re.sub(r"(\S{%d})(?=\S)" % chunk, "\\1\u200b", str(message))

	@staticmethod
	def _make_icon_pixmap(icon):
		icon_styles = {
			QMessageBox.Information: (QColor("#2384c6"), "i"),
			QMessageBox.Warning: (QColor("#e49a22"), "!"),
			QMessageBox.Critical: (QColor("#d9534f"), "×"),
			QMessageBox.Question: (QColor("#7257c8"), "?"),
		}
		color, symbol = icon_styles.get(
			icon, (QColor("#2384c6"), "i")
		)

		pixmap = QPixmap(56, 56)
		pixmap.fill(Qt.transparent)
		painter = QPainter(pixmap)
		painter.setRenderHint(QPainter.Antialiasing)
		painter.setPen(Qt.NoPen)
		painter.setBrush(QColor(color.red(), color.green(), color.blue(), 28))
		painter.drawEllipse(1, 1, 54, 54)
		painter.setBrush(color)
		painter.drawEllipse(7, 7, 42, 42)
		painter.setPen(QColor("#ffffff"))
		font = QFont("Segoe UI", 24, QFont.Bold )
		painter.setFont(font)
		painter.drawText(pixmap.rect(), Qt.AlignCenter, symbol)
		painter.end()
		return pixmap

	@classmethod
	def _normalize_args(cls, title, message=None, parent=None):
		if isinstance(title, QWidget):
			return str(message or ""), str(parent or ""), title
		return str(title or ""), str(message or ""), parent

	@classmethod
	def information(cls, title, message="", parent=None):
		t, m, p = cls._normalize_args(title, message, parent)
		return cls(t, m, QMessageBox.Information, QMessageBox.Ok, p).exec_()

	@classmethod
	def success(cls, title, message="", parent=None):
		t, m, p = cls._normalize_args(title, message, parent)
		return cls(t, m, QMessageBox.Information, QMessageBox.Ok, p).exec_()

	@classmethod
	def warning(cls, title, message="", parent=None):
		t, m, p = cls._normalize_args(title, message, parent)
		return cls(t, m, QMessageBox.Warning, QMessageBox.Ok, p).exec_()

	@classmethod
	def error(cls, title, message="", parent=None):
		t, m, p = cls._normalize_args(title, message, parent)
		return cls(t, m, QMessageBox.Critical, QMessageBox.Ok, p).exec_()

	@classmethod
	def critical(cls, title, message="", parent=None):
		t, m, p = cls._normalize_args(title, message, parent)
		return cls(t, m, QMessageBox.Critical, QMessageBox.Ok, p).exec_()

	@classmethod
	def question(cls, title, message="", parent=None, buttons=None, default_button=None):
		# Accept both question(title, msg, parent) and question(parent, title, msg, buttons, default).
		if isinstance(title, QWidget):
			parent_widget, t, m = title, str(message or ""), str(parent or "")
			p = parent_widget
		else:
			t, m, p = cls._normalize_args(title, message, parent)
		dialog = cls(
			t,
			m,
			QMessageBox.Question,
			buttons if buttons is not None else QMessageBox.Yes | QMessageBox.No,
			p,
		)
		dialog.setDefaultButton(default_button if default_button is not None else QMessageBox.No)
		return dialog.exec_()
