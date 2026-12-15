import sys
import os
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog, fit_window_to_screen

class ViewDialogThicknessSetting(ResponsiveDialog):
    _persisted_log_html = ""
    scroll_content = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Thickness Datetime Settings")
        self.setMinimumSize(760, 420)
        self.resize(780, 780)
        self.setWindowIcon(QIcon("assets/icons/icon.ico"))
        self.setModal(True)
        self.setStyleSheet("""
            QDialog#responsiveDialog {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #111A2E, stop: 1 #202C45
                );
            }
            QDialog#responsiveDialog QScrollArea,
            QDialog#responsiveDialog QScrollArea > QWidget > QWidget {
                background: transparent;
            }
            QDialog#responsiveDialog QScrollBar:vertical {
                width: 9px;
                margin: 3px 1px 3px 1px;
                background: rgba(8, 19, 35, 100);
                border-radius: 4px;
            }
            QDialog#responsiveDialog QScrollBar::handle:vertical {
                min-height: 28px;
                background: rgba(166, 202, 228, 125);
                border-radius: 4px;
            }
            QDialog#responsiveDialog QScrollBar::handle:vertical:hover {
                background: #59C7EE;
            }
            QDialog#responsiveDialog QScrollBar::add-line:vertical,
            QDialog#responsiveDialog QScrollBar::sub-line:vertical {
                height: 0;
            }
            QFrame#settingsCard, QFrame#logCard {
                background-color: rgba(16, 29, 49, 225);
                border: 1px solid rgba(111, 209, 244, 90);
                border-radius: 14px;
            }
            QLabel#eyebrow {
                color: #F3B544;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#dialogTitle {
                color: #F5FAFF;
                font-size: 22px;
                font-weight: 700;
            }
            QLabel#dialogSubtitle, QLabel#sectionHint {
                color: #B9C9DA;
                font-size: 13px;
            }
            QLabel#sectionTitle {
                color: #EAF4FC;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#settingLabel {
                color: #DCE8F3;
                font-size: 13px;
                font-weight: 600;
            }
            QDoubleSpinBox, QSpinBox {
                min-height: 38px;
                padding: 0 10px;
                border: 1px solid rgba(166, 202, 228, 100);
                border-radius: 8px;
                background-color: rgba(8, 19, 35, 220);
                color: #FFFFFF;
                font-size: 14px;
                selection-background-color: #277B9E;
            }
            QDoubleSpinBox:focus, QSpinBox:focus {
                border: 2px solid #59C7EE;
            }
            QTextEdit#logBox {
                min-height: 130px;
                border: 1px solid rgba(166, 202, 228, 65);
                border-radius: 9px;
                background-color: rgba(8, 19, 35, 180);
                color: #D7E2EE;
                padding: 8px;
                font-size: 12px;
            }
            QPushButton#saveButton, QPushButton#cancelButton {
                min-width: 100px;
                min-height: 40px;
                padding: 0 18px;
                border-radius: 9px;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton#saveButton {
                border: none;
                background-color: #E6A52E;
                color: #252C40;
            }
            QPushButton#saveButton:hover {
                background-color: #F0B444;
            }
            QPushButton#cancelButton {
                border: 1px solid rgba(181, 208, 227, 115);
                background-color: rgba(255, 255, 255, 15);
                color: #E3EDF6;
            }
            QPushButton#cancelButton:hover {
                background-color: rgba(255, 255, 255, 32);
            }
        """)

        self.initUI()
        
        self.load_thickness_settings()

    def showEvent(self, event):
        if not getattr(self, "_responsive_size_configured", False):
            self._responsive_size_configured = True
            fit_window_to_screen(self, self.size(), min_size=(760, 420))
        super().showEvent(event)

    def initUI(self):
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(8, 8, 8, 8)
        outer_layout.setSpacing(10)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.viewport().setStyleSheet("background: transparent;")

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)
        content_layout.setSpacing(14)

        eyebrow = QLabel("DISPLAY CONFIGURATION")
        eyebrow.setObjectName("eyebrow")
        title_label = QLabel("Display and Detection Configuration")
        title_label.setObjectName("dialogTitle")
        subtitle = QLabel(
            "Adjust timestamp styling, detection thresholds, and safety delays."
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        content_layout.addWidget(eyebrow)
        content_layout.addWidget(title_label)
        content_layout.addWidget(subtitle)

        settings_card = QFrame()
        settings_card.setObjectName("settingsCard")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setSpacing(12)

        settings_title = QLabel("Overlay, detection, and delay settings")
        settings_title.setObjectName("sectionTitle")
        settings_hint = QLabel(
            "Confidence Threshold sets the minimum score for a zone violation. "
            "Inference displays detections from 0.25; IoU controls model overlap filtering. "
            "Seatbelt After delays zone readiness; Violation After sets how long "
            "both objects must remain in a zone before recording a violation."
        )
        settings_hint.setObjectName("sectionHint")
        settings_hint.setWordWrap(True)
        settings_layout.addWidget(settings_title)
        settings_layout.addWidget(settings_hint)

        settings_form = QGridLayout()
        settings_form.setContentsMargins(0, 6, 0, 0)
        settings_form.setHorizontalSpacing(12)
        settings_form.setVerticalSpacing(12)
        settings_form.setColumnStretch(0, 1)
        settings_form.setColumnStretch(1, 2)
        settings_form.setColumnStretch(2, 1)
        settings_form.setColumnStretch(3, 3)

        def create_setting_label(label_text):
            label = QLabel(label_text)
            label.setObjectName("settingLabel")
            label.setWordWrap(True)
            return label

        def add_setting(row, left_label, left_field, right_label, right_field):
            settings_form.addWidget(create_setting_label(left_label), row, 0)
            settings_form.addWidget(left_field, row, 1)
            settings_form.addWidget(create_setting_label(right_label), row, 2)
            settings_form.addWidget(right_field, row, 3)

        def configure_numeric_input(field):
            field.setMinimumWidth(0)
            field.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.dt_font_scale_input = QDoubleSpinBox()
        self.dt_font_scale_input.setRange(0.1, 5.0)
        self.dt_font_scale_input.setSingleStep(0.1)
        self.dt_font_scale_input.setDecimals(1)
        self.dt_font_scale_input.setValue(1.0)
        self.dt_font_scale_input.setSuffix("×")
        configure_numeric_input(self.dt_font_scale_input)

        self.dt_thickness_input = QSpinBox()
        self.dt_thickness_input.setRange(1, 10)
        self.dt_thickness_input.setValue(1)
        self.dt_thickness_input.setSuffix(" px")
        configure_numeric_input(self.dt_thickness_input)
        add_setting(
            0, "Font Scale", self.dt_font_scale_input,
            "Thickness", self.dt_thickness_input
        )

        self.dt_transparency_input = QDoubleSpinBox()
        self.dt_transparency_input.setRange(0.0, 1.0)
        self.dt_transparency_input.setSingleStep(0.05)
        self.dt_transparency_input.setDecimals(2)
        self.dt_transparency_input.setValue(0.6)
        configure_numeric_input(self.dt_transparency_input)
        
        self.dt_margin_input = QSpinBox()
        self.dt_margin_input.setRange(0, 1920)
        self.dt_margin_input.setValue(25)
        self.dt_margin_input.setSuffix(" px")
        configure_numeric_input(self.dt_margin_input)
        add_setting(
            1, "Transparency", self.dt_transparency_input,
            "Margin", self.dt_margin_input
        )
        
        self.dt_padding_input = QSpinBox()
        self.dt_padding_input.setRange(0, 1920)
        self.dt_padding_input.setValue(10)
        self.dt_padding_input.setSuffix(" px")
        configure_numeric_input(self.dt_padding_input)
        
        self.dash_length_input = QSpinBox()
        self.dash_length_input.setRange(1, 100)
        self.dash_length_input.setValue(12)
        self.dash_length_input.setSuffix(" px")
        configure_numeric_input(self.dash_length_input)
        add_setting(
            2, "Padding", self.dt_padding_input,
            "Dash length", self.dash_length_input
        )
        
        self.space_length_input = QSpinBox()
        self.space_length_input.setRange(1, 100)
        self.space_length_input.setValue(12)
        self.space_length_input.setSuffix(" px")
        configure_numeric_input(self.space_length_input)

        color_controls = QWidget()
        color_row = QHBoxLayout(color_controls)
        color_row.setContentsMargins(0, 0, 0, 0)
        color_row.setSpacing(4)
        self.dt_color_r = QSpinBox()
        self.dt_color_r.setRange(0, 255)
        self.dt_color_r.setValue(0)
        self.dt_color_r.setPrefix('R:')
        self.dt_color_g = QSpinBox()
        self.dt_color_g.setRange(0, 255)
        self.dt_color_g.setValue(0)
        self.dt_color_g.setPrefix('G:')
        self.dt_color_b = QSpinBox()
        self.dt_color_b.setRange(0, 255)
        self.dt_color_b.setValue(0)
        self.dt_color_b.setPrefix('B:')
        for color_input in (self.dt_color_r, self.dt_color_g, self.dt_color_b):
            color_input.setFixedWidth(82)
            color_row.addWidget(color_input, 1)
        settings_form.addWidget(create_setting_label("Space Length"), 3, 0)
        settings_form.addWidget(self.space_length_input, 3, 1)
        settings_form.addWidget(create_setting_label("Fill Color (RGB)"), 3, 2)
        settings_form.addWidget(color_controls, 3, 3)
        settings_layout.addLayout(settings_form)
        content_layout.addWidget(settings_card)

        # Detection thresholds
        self.confidence_input = QDoubleSpinBox()
        self.confidence_input.setRange(0.0, 1.0)
        self.confidence_input.setSingleStep(0.01)
        self.confidence_input.setDecimals(2)
        self.confidence_input.setValue(0.5)
        self.confidence_input.setToolTip(
            "Minimum detection confidence for considering a person or forklift in a violation zone."
        )
        configure_numeric_input(self.confidence_input)

        self.iou_threshold_input = QDoubleSpinBox()
        self.iou_threshold_input.setRange(0.0, 1.0)
        self.iou_threshold_input.setSingleStep(0.01)
        self.iou_threshold_input.setDecimals(2)
        self.iou_threshold_input.setValue(0.5)
        self.iou_threshold_input.setToolTip(
            "IoU threshold used by model inference for overlapping detection boxes."
        )
        configure_numeric_input(self.iou_threshold_input)
        add_setting(
            4, "Confidence Threshold", self.confidence_input,
            "IoU Threshold", self.iou_threshold_input
        )

        # Seatbelt delay setting
        self.seatbelt_after_input = QSpinBox()
        self.seatbelt_after_input.setRange(1, 60)
        self.seatbelt_after_input.setValue(10)
        self.seatbelt_after_input.setSuffix(" seconds")
        self.violation_after_input = QSpinBox()
        self.violation_after_input.setRange(1, 60)
        self.violation_after_input.setValue(5)
        self.violation_after_input.setSuffix(" seconds")
        add_setting(
            5, "Seatbelt After", self.seatbelt_after_input,
            "Violation After", self.violation_after_input
        )

        log_card = QFrame()
        log_card.setObjectName("logCard")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(18, 16, 18, 16)
        log_layout.setSpacing(8)
        log_title = QLabel("Activity log")
        log_title.setObjectName("sectionTitle")
        log_layout.addWidget(log_title)
        self.log_box = QTextEdit()
        self.log_box.setObjectName("logBox")
        self.log_box.setReadOnly(True)
        self.log_box.setFont(QFont("Segoe UI", 10))
        self.log_box.setMinimumHeight(130)
        self.log_box.setHtml(self.__class__._persisted_log_html)
        log_layout.addWidget(self.log_box)
        content_layout.addWidget(log_card)
        content_layout.addStretch(1)
        scroll_area.setWidget(content)
        outer_layout.addWidget(scroll_area, 1)

        self._append_log("Thickness Settings Dialog Opened")

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch(1)
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("saveButton")
        self.save_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("cancelButton")
        self.cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.save_button.clicked.connect(self.save_thickness_settings)
        self.cancel_button.clicked.connect(self.reject)

        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addWidget(self.save_button)
        outer_layout.addLayout(buttons_layout)

        self.setLayout(outer_layout)


    """ AREA FUNCTIONS LOG"""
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


    def save_thickness_settings(self):
        reply = ViewDialogMessageBox.question(
            self,
            "Confirm Save",
            "Are you sure you want to save the thickness settings?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No
        )

        if reply == ViewDialogMessageBox.Yes:
            # Save the thickness settings to a JSON file
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_thickness = {
                "dt_font_scale": self.dt_font_scale_input.value(),
                "dt_thickness": self.dt_thickness_input.value(),
                "dt_transparency": self.dt_transparency_input.value(),
                "dt_color_r": self.dt_color_r.value(),
                "dt_color_g": self.dt_color_g.value(),
                "dt_color_b": self.dt_color_b.value(),
                "dt_margin": self.dt_margin_input.value(),
                "dt_padding": self.dt_padding_input.value(),
                "dash_length": self.dash_length_input.value(),
                "space_length": self.space_length_input.value(),
                "confidence_threshold": self.confidence_input.value(),
                "iou_threshold": self.iou_threshold_input.value(),
                "delay_seatbelt_after": self.seatbelt_after_input.value(),
                "delay_violation_after": self.violation_after_input.value(),
                "timestamp": now
            }
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_thickness(config_thickness, dialog=self)
            self._append_log("Thickness Settings Saved")

    def load_thickness_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_thickness = self.config_saver.load_config_thickness()
        if config_thickness:
            self.dt_font_scale_input.setValue(config_thickness.get("dt_font_scale", 1.0))
            self.dt_thickness_input.setValue(config_thickness.get("dt_thickness", 1))
            self.dt_transparency_input.setValue(config_thickness.get("dt_transparency", 0.6))
            self.dt_color_r.setValue(config_thickness.get("dt_color_r", 0))
            self.dt_color_g.setValue(config_thickness.get("dt_color_g", 0))
            self.dt_color_b.setValue(config_thickness.get("dt_color_b", 0))
            self.dt_margin_input.setValue(config_thickness.get("dt_margin", 0))
            self.dt_padding_input.setValue(config_thickness.get("dt_padding", 0))
            self.dash_length_input.setValue(config_thickness.get("dash_length", 12))
            self.space_length_input.setValue(config_thickness.get("space_length", 12))
            self.confidence_input.setValue(config_thickness.get("confidence_threshold", 0.5))
            self.iou_threshold_input.setValue(config_thickness.get("iou_threshold", 0.5))
            self.seatbelt_after_input.setValue(config_thickness.get("delay_seatbelt_after", 10))
            self.violation_after_input.setValue(config_thickness.get("delay_violation_after", 5))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    dialog = ViewDialogThicknessSetting()
    dialog.show()
    sys.exit(app.exec_())
