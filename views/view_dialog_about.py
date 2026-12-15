from imports import *
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogAbout(ResponsiveDialog):
    _persisted_log_html = ""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About")
        self.setMinimumSize(340, 200)
        self.resize(620, 280)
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

        self.add_dialog_heading(
            layout,
            "APPLICATION INFORMATION",
            "AI CAMERA SAFETY FORKLIFT SYSTEM - BUS AC AREA",
            "Product details and version information.",
            centered=True,
        )

        year = 2026

        about_card = self.create_dialog_card("settingsCard")
        about_layout = QVBoxLayout(about_card)
        about_layout.setContentsMargins(18, 18, 18, 18)
        about_text = QLabel(
            "This application is AI Camera Safety Forklift - BUS AC Area\n"
            "Version: 1.0.0"
        )

        about_text.setAlignment(Qt.AlignCenter)
        about_text.setWordWrap(True)
        about_text.setObjectName("sectionHint")
        about_layout.addWidget(about_text)

        self.developed_label = QLabel(
            "Developed System Supported by: "
            "<span style='color: #005447; font-weight: 600;'>"
            "PT. Adaptive Automation System</span>"
        )
        self.developed_label.setAlignment(Qt.AlignCenter)
        self.developed_label.setWordWrap(True)
        about_layout.addWidget(self.developed_label)

        copyright_text = QLabel(f"© {year} All rights reserved.")
        copyright_text.setAlignment(Qt.AlignCenter)
        copyright_text.setObjectName("sectionHint")
        about_layout.addWidget(copyright_text)

        layout.addStretch(1)
        layout.addWidget(about_card)
        layout.addStretch(1)

        self.setLayout(layout)