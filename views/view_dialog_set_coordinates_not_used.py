import os
import sys

path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from backend.back_config_save_json import BackConfigSaveJson
from views.view_dialog_message_box import ViewDialogMessageBox
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogSetCoordinates(ResponsiveDialog):
    _persisted_log_html = ""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Coordinates")
        self.setMinimumSize(1080, 720)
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

        # Load existing coordinates settings if available
        self.load_coordinates_settings()

    def initUI(self):
        layout = QVBoxLayout()
        horizontal_layout = QHBoxLayout()
        vertical_layout = QVBoxLayout()
        horizontal_layout.setContentsMargins(20, 20, 20, 20)
        horizontal_layout.setSpacing(12)
        vertical_layout.setContentsMargins(20, 20, 20, 20)
        vertical_layout.setSpacing(12)
        

        # Title Label
        title_label = QLabel("Coordinates Configuration")
        title_label.setStyleSheet("color: #ACBAC4")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        layout.addWidget(title_label)
        layout.addSpacing(8)

        # add label for camera streams
        video_frame = QFrame()
        video_frame.setStyleSheet('background: #ededf3; border: None solid #bfc2d6; border-radius: 8px;')
        video_layout = QVBoxLayout(video_frame)
        video_layout.setContentsMargins(1, 1, 1, 1)  # Increased margins

        # Video display label
        self.video_label = QLabel()
        self.video_label.setStyleSheet('background: #000; border-radius: 4px;')
        self.video_label.setAlignment(Qt.AlignCenter)
        # Use the same minimum size as main.py (16:9 aspect ratio)
        self.video_label.setMinimumSize(320, 300)  # Same as main.py
        self.video_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.video_label.setScaledContents(False)  # Maintain aspect ratio

        # Default text when no video
        self.video_label.setText("Select a camera to set coordinates")
        self.video_label.setStyleSheet('background: #000000; color: #666; font-size: 16px; border-radius: 4px;')
        video_layout.addWidget(self.video_label)

        # Set video_frame to be more flexible
        video_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        video_frame.setMinimumHeight(320)  # Minimum height instead of fixed
        video_frame.setMinimumWidth(180)   # Increased minimum width

        horizontal_layout.addWidget(video_frame)

        # Select camera dropdown
        camera_selector_layout = QHBoxLayout()
        self.camera_selector_label = QLabel("Select Camera:")
        self.camera_selector_label.setStyleSheet("color: #ACBAC4; font-size: 12px; font-weight: bold;")
        self.camera_selector_label.setFixedWidth(150)
        self.camera_selector = QComboBox()
        self.camera_selector.setStyleSheet("background-color: white; color: black; padding: 6px; border-radius: 5px;")
        self.camera_selector.addItems(["Camera 1", "Camera 2", "Camera 3", "Camera 4"])
        # self.camera_selector.currentIndexChanged.connect(self.on_camera_selection_changed)
        camera_selector_layout.addWidget(self.camera_selector_label)
        camera_selector_layout.addWidget(self.camera_selector)
        vertical_layout.addLayout(camera_selector_layout)
        
        # Coordinates camera 1
        camera_1_layout = QHBoxLayout()
        self.camera_1_label = QLabel("Camera 1 Coordinates:")   
        self.camera_1_label.setStyleSheet("color: #ACBAC4; font-size: 12px; font-weight: bold;")
        self.camera_1_label.setFixedWidth(150)
        self.camera_1_input = QLineEdit()
        self.camera_1_input.setStyleSheet("background-color: white; color: black; padding: 6px; border-radius: 5px;")
        self.camera_1_input.setPlaceholderText("[x1, y1, x2, y2]")
        self.camera_1_input.setEnabled(False)  # Disable editing for now
        camera_1_layout.addWidget(self.camera_1_label)
        camera_1_layout.addWidget(self.camera_1_input)
        vertical_layout.addLayout(camera_1_layout)

        # Coordinates camera 2
        camera_2_layout = QHBoxLayout()
        self.camera_2_label = QLabel("Camera 2 Coordinates:")   
        self.camera_2_label.setStyleSheet("color: #ACBAC4; font-size: 12px; font-weight: bold;")
        self.camera_2_label.setFixedWidth(150)
        self.camera_2_input = QLineEdit()
        self.camera_2_input.setStyleSheet("background-color: white; color: black; padding: 6px; border-radius: 5px;")
        self.camera_2_input.setPlaceholderText("[x1, y1, x2, y2]")
        self.camera_2_input.setEnabled(False)  # Disable editing for now
        camera_2_layout.addWidget(self.camera_2_label)
        camera_2_layout.addWidget(self.camera_2_input)
        vertical_layout.addLayout(camera_2_layout)

        # Coordinates camera 3
        camera_3_layout = QHBoxLayout()
        self.camera_3_label = QLabel("Camera 3 Coordinates:")   
        self.camera_3_label.setStyleSheet("color: #ACBAC4; font-size: 12px; font-weight: bold;")
        self.camera_3_label.setFixedWidth(150)
        self.camera_3_input = QLineEdit()
        self.camera_3_input.setStyleSheet("background-color: white; color: black; padding: 6px; border-radius: 5px;")
        self.camera_3_input.setPlaceholderText("[x1, y1, x2, y2]")
        self.camera_3_input.setEnabled(False)  # Disable editing for now
        camera_3_layout.addWidget(self.camera_3_label)
        camera_3_layout.addWidget(self.camera_3_input)
        vertical_layout.addLayout(camera_3_layout)

        # Coordinates camera 4
        camera_4_layout = QHBoxLayout()
        self.camera_4_label = QLabel("Camera 4 Coordinates:")   
        self.camera_4_label.setStyleSheet("color: #ACBAC4; font-size: 12px; font-weight: bold;")
        self.camera_4_label.setFixedWidth(150)
        self.camera_4_input = QLineEdit()
        self.camera_4_input.setStyleSheet("background-color: white; color: black; padding: 6px; border-radius: 5px;")
        self.camera_4_input.setPlaceholderText("[x1, y1, x2, y2]")
        self.camera_4_input.setEnabled(False)  # Disable editing for now
        camera_4_layout.addWidget(self.camera_4_label)
        camera_4_layout.addWidget(self.camera_4_input)
        vertical_layout.addLayout(camera_4_layout)

        vertical_layout.addSpacing(20)

        # Log box
        logbox_layout = QVBoxLayout()
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setFont(QFont("Arial", 10))
        self.log_box.setStyleSheet("background-color: #c0c0c0; border: 1px solid #ced4da; border-radius: 5px;")
        self.log_box.setFixedHeight(150)
        self.log_box.setHtml(self.__class__._persisted_log_html)
        logbox_layout.addWidget(self.log_box)
        vertical_layout.addLayout(logbox_layout)

        # example log
        self._append_log("Coordinates Setting Dialog Opened")

        vertical_layout.addStretch()

        # buttons
        buttons_layout = QGridLayout()

        self.start_camera_button = QPushButton("Start Camera")
        self.start_camera_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.start_camera_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }
        """)

        self.stop_camera_button = QPushButton("Stop Camera")
        self.stop_camera_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.stop_camera_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }
        """)

        self.select_coordinates_button = QPushButton("Select Coordinates")
        self.select_coordinates_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.select_coordinates_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }
        """)

        self.undo_coordinates_button = QPushButton("Undo Coordinates")
        self.undo_coordinates_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.undo_coordinates_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }
        """)

        self.redo_coordinates_button = QPushButton("Redo Coordinates")
        self.redo_coordinates_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.redo_coordinates_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }
        """)

        self.clear_coordinates_button = QPushButton("Clear Coordinates")
        self.clear_coordinates_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.clear_coordinates_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }
        """)

        self.save_button = QPushButton("Save coordinates")
        self.save_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.save_button.setStyleSheet("""
            QPushButton {
            background-color: #30364F;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #50576B;
            color: white;
            }                           
        """)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.cancel_button.setStyleSheet("""
            QPushButton {
            background-color: #ACBAC4;
            color: white;
            padding: 8px 16px;
            border-radius: 5px;
            }
            QPushButton:hover {
            background-color: #C0C8D4;
            color: white;
            }                           
        """)

        # Connect buttons to actions
        self.save_button.clicked.connect(self.save_coordinates_settings)
        self.cancel_button.clicked.connect(self.reject)

        buttons = [
            self.start_camera_button,
            self.stop_camera_button,
            self.select_coordinates_button,
            self.undo_coordinates_button,
            self.redo_coordinates_button,
            self.clear_coordinates_button,
            self.save_button,
            self.cancel_button,
        ]
        for index, button in enumerate(buttons):
            buttons_layout.addWidget(button, index // 2, index % 2)
        vertical_layout.addLayout(buttons_layout)

        control_panel = QWidget()
        control_panel.setLayout(vertical_layout)
        control_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        horizontal_layout.addWidget(control_panel)
        horizontal_layout.setStretch(0, 8)
        horizontal_layout.setStretch(1, 2)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        layout.addLayout(horizontal_layout)
        self.setLayout(layout)

    """ AREA FUNCTION LOG """
    def _append_log(self, message):
        now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
        self.log_box.append(
            f"<span style='color: #30364F; font-weight: bold;'>{now} - [INFO] </span>"
            f"<span style='color: #30364F;'>{message}</span>"
        )
        self.__class__._persisted_log_html = self.log_box.toHtml()

    def closeEvent(self, event):
        self.__class__._persisted_log_html = self.log_box.toHtml()
        super().closeEvent(event)


    def save_coordinates_settings(self):
        reply = ViewDialogMessageBox.question(
            self,
            "Save Coordinates",
            "Are you sure you want to save the coordinates?",
            ViewDialogMessageBox.Yes | ViewDialogMessageBox.No,
            ViewDialogMessageBox.No
        )

        if reply == ViewDialogMessageBox.Yes:
            # Save the coordinates settings to a JSON file
            now = QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")
            config_coordinates = {
                "coordinates": {
                    "CAM-01": json.loads(self.camera_1_input.text().strip() or "[]"),
                    "CAM-02": json.loads(self.camera_2_input.text().strip() or "[]"),
                    "CAM-03": json.loads(self.camera_3_input.text().strip() or "[]"),
                    "CAM-04": json.loads(self.camera_4_input.text().strip() or "[]"),
                },
                "configured": True,
                "timestamp": now
            }
            self.config_saver = BackConfigSaveJson()
            self.config_saver.save_config_coordinates(config_coordinates, dialog=self)

    def _coordinate_to_text(self, value):
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        if isinstance(value, (list, dict)):
            return json.dumps(value)
        return str(value)

    def load_coordinates_settings(self):
        self.config_saver = BackConfigSaveJson()
        config_coordinates = self.config_saver.load_config_coordinates()
        if config_coordinates:
            coordinates = config_coordinates.get("coordinates", config_coordinates)
            self.camera_1_input.setText(self._coordinate_to_text(coordinates.get("CAM-01", [])))
            self.camera_2_input.setText(self._coordinate_to_text(coordinates.get("CAM-02", [])))
            self.camera_3_input.setText(self._coordinate_to_text(coordinates.get("CAM-03", [])))
            self.camera_4_input.setText(self._coordinate_to_text(coordinates.get("CAM-04", [])))

# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     dialog = ViewDialogSetCoordinates()
#     dialog.show()
#     sys.exit(app.exec_())