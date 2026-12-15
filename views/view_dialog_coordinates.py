import os
import sys
import threading

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_MODULE_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from imports import *
from views.view_dialog_responsive import ResponsiveDialog

class ViewDialogCoordinates(ResponsiveDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Coordinates Setting")
        self.setMinimumSize(720, 520)
        self.resize(1400, 850)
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
        self.streaming_thread = None
        self.current_frame = None
        self.selecting_coordinates = False
        self._active_zone = "a"
        self.selected_points = []
        self.redo_points = []
        self.camera_points = {}
        self.camera_points_zone_b = {}
        self._active_camera_index = 0
        self._pending_dialog_result = None
        
        self.initUI()
        self._make_coordinate_controls_responsive()
        self.apply_modern_theme(preserve_styles=(self.video_label,))
        self._frame_timer = QTimer(self)
        self._frame_timer.setInterval(33)
        self._frame_timer.timeout.connect(self._show_latest_frame)
        self._load_coordinates_config()
        self.selected_points = list(self.camera_points.get(0, []))
        self._update_coordinate_controls()

    def _make_coordinate_controls_responsive(self):
        self.select_camera_label.setMinimumWidth(0)
        self.select_camera_label.setMaximumWidth(16777215)
        self.select_camera_combo.setMinimumWidth(0)
        self.select_camera_combo.setMaximumWidth(16777215)
        self.select_camera_combo.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Fixed
        )
        for camera_index in range(1, 9):
            if camera_index == 1:
                title_label = self.title_cam_1_label
            else:
                title_label = getattr(self, f"title_cam_{camera_index}_label")
            labels = (
                title_label,
                getattr(self, f"coord_cam_{camera_index}_label_zone_a"),
                getattr(self, f"coord_cam_{camera_index}_label_zone_b"),
            )
            inputs = (
                getattr(self, f"coord_cam_{camera_index}_input_zone_a"),
                getattr(self, f"coord_cam_{camera_index}_input_zone_b"),
            )

            for label in labels:
                label.setMinimumWidth(0)
                label.setMaximumWidth(16777215)
            for input_widget in inputs:
                input_widget.setMinimumWidth(0)
                input_widget.setMaximumWidth(16777215)
                input_widget.setSizePolicy(
                    QSizePolicy.Expanding, QSizePolicy.Fixed
                )
        
    def initUI(self):
        main_layout = QVBoxLayout()
        h_layout = QHBoxLayout()
        
        self.add_dialog_heading(
            main_layout,
            "CAMERA CONFIGURATION",
            "Coordinate Calibration",
            "Select a camera and define the overlay region coordinates.",
            centered=True,
        )
        
        # left layout for video display
        video_frame = QFrame()
        video_frame.setStyleSheet('background: rgba(8, 19, 35, 180); border: 1px solid rgba(111, 209, 244, 90); border-radius: 8px;')
        video_layout = QVBoxLayout(video_frame)
        video_layout.setContentsMargins(1, 1, 1, 1)
        
        self.video_label = QLabel()
        self.video_label.setStyleSheet('background: #081323; color: #9AAEC2; border-radius: 4px;')
        self.video_label.setAlignment(Qt.AlignCenter)
        
        self.video_label.setMinimumSize(320, 300)
        self.video_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.video_label.setScaledContents(False)

        self.video_label.setText("Select a camera to set coordinates")
        self.video_label.setStyleSheet('background: #081323; color: #9AAEC2; font-size: 16px; border-radius: 4px;')
        self.video_label.mousePressEvent = self._video_label_mouse_press
        video_layout.addWidget(self.video_label)

        video_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        video_frame.setMinimumHeight(320)
        video_frame.setMinimumWidth(180)
        h_layout.addWidget(video_frame)
        
        # Right layout for controls
        group_box = QGroupBox("Settings")
        group_box.setStyleSheet("""
            QGroupBox::title {
                color: white;
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
            }
        """)
        control_frame = QFrame()    
        control_layout = QVBoxLayout(control_frame)
        control_layout.setContentsMargins(1, 1, 1, 1)
        
        # Select Camera ComboBox
        select_camera_layout = QHBoxLayout()
        self.select_camera_label = QLabel("Select Camera:")
        self.select_camera_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.select_camera_label.setMinimumSize(0, 0)
        self.select_camera_combo = QComboBox()
        self.select_camera_combo.setStyleSheet("QComboBox { padding: 4px; }")
        self.select_camera_combo.setMinimumSize(0, 0)
        self.select_camera_combo.addItems(
            [f"Camera {camera_id}" for camera_id in range(1, 9)]
        )
        control_layout.addWidget(self.select_camera_label)
        select_camera_layout.addWidget(self.select_camera_combo)
        control_layout.addLayout(select_camera_layout)
        
        # Camera 1 Coordinates
        coord_cam_1_layout_horizon_1 = QHBoxLayout()
        coord_cam_1_layout_horizon_2 = QHBoxLayout()
        self.title_cam_1_label = QLabel("Cam-1 (x, y):")
        self.title_cam_1_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.title_cam_1_label.setMinimumSize(0, 0)
        control_layout.addWidget(self.title_cam_1_label)

        self.coord_cam_1_label_zone_a = QLabel("Zone A:")
        self.coord_cam_1_label_zone_a.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_1_label_zone_a.setMinimumSize(0, 0)
        self.coord_cam_1_input_zone_a = QLineEdit()
        self.coord_cam_1_input_zone_a.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_1_input_zone_a.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_1_input_zone_a.setEnabled(False)
        self.coord_cam_1_input_zone_a.setMinimumSize(0, 0)
        coord_cam_1_layout_horizon_1.addWidget(self.coord_cam_1_label_zone_a)
        coord_cam_1_layout_horizon_1.addWidget(self.coord_cam_1_input_zone_a)

        self.coord_cam_1_label_zone_b = QLabel("Zone B:")
        self.coord_cam_1_label_zone_b.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_1_label_zone_b.setMinimumSize(0, 0)
        self.coord_cam_1_input_zone_b = QLineEdit()
        self.coord_cam_1_input_zone_b.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_1_input_zone_b.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_1_input_zone_b.setEnabled(False)
        coord_cam_1_layout_horizon_2.addWidget(self.coord_cam_1_label_zone_b)
        coord_cam_1_layout_horizon_2.addWidget(self.coord_cam_1_input_zone_b)

        control_layout.addLayout(coord_cam_1_layout_horizon_1)
        control_layout.addLayout(coord_cam_1_layout_horizon_2)

        # Camera 2 Coordinates
        coord_cam_2_layout_horizon_1 = QHBoxLayout()
        coord_cam_2_layout_horizon_2 = QHBoxLayout()
        self.title_cam_2_label = QLabel("Coords Cam-2 (x, y):")
        self.title_cam_2_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.title_cam_2_label.setMinimumSize(0, 0)
        control_layout.addWidget(self.title_cam_2_label)
        
        self.coord_cam_2_label_zone_a = QLabel("Zone A:")
        self.coord_cam_2_label_zone_a.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_2_label_zone_a.setMinimumSize(0, 0)
        self.coord_cam_2_input_zone_a = QLineEdit()
        self.coord_cam_2_input_zone_a.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_2_input_zone_a.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_2_input_zone_a.setEnabled(False)
        self.coord_cam_2_input_zone_a.setMinimumSize(0, 0)
        coord_cam_2_layout_horizon_1.addWidget(self.coord_cam_2_label_zone_a)
        coord_cam_2_layout_horizon_1.addWidget(self.coord_cam_2_input_zone_a)

        self.coord_cam_2_label_zone_b = QLabel("Zone B:")
        self.coord_cam_2_label_zone_b.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_2_label_zone_b.setMinimumSize(0, 0)
        self.coord_cam_2_input_zone_b = QLineEdit()
        self.coord_cam_2_input_zone_b.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_2_input_zone_b.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_2_input_zone_b.setEnabled(False)
        self.coord_cam_2_input_zone_b.setMinimumSize(0, 0)
        coord_cam_2_layout_horizon_2.addWidget(self.coord_cam_2_label_zone_b)
        coord_cam_2_layout_horizon_2.addWidget(self.coord_cam_2_input_zone_b)

        control_layout.addLayout(coord_cam_2_layout_horizon_1)
        control_layout.addLayout(coord_cam_2_layout_horizon_2)

        # Camera 3 Coordinates
        coord_cam_3_layout_horizon_1 = QHBoxLayout()
        coord_cam_3_layout_horizon_2 = QHBoxLayout()
        self.title_cam_3_label = QLabel("Coords Cam-3 (x, y):")
        self.title_cam_3_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.title_cam_3_label.setMinimumSize(0, 0)
        control_layout.addWidget(self.title_cam_3_label)
        self.coord_cam_3_label_zone_a = QLabel("Zone A:")
        self.coord_cam_3_label_zone_a.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_3_label_zone_a.setMinimumSize(0, 0)
        self.coord_cam_3_input_zone_a = QLineEdit()
        self.coord_cam_3_input_zone_a.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_3_input_zone_a.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_3_input_zone_a.setEnabled(False)
        self.coord_cam_3_input_zone_a.setMinimumSize(0, 0)
        coord_cam_3_layout_horizon_1.addWidget(self.coord_cam_3_label_zone_a)
        coord_cam_3_layout_horizon_1.addWidget(self.coord_cam_3_input_zone_a)
        self.coord_cam_3_label_zone_b = QLabel("Zone B:")
        self.coord_cam_3_label_zone_b.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_3_label_zone_b.setMinimumSize(0, 0)
        self.coord_cam_3_input_zone_b = QLineEdit()
        self.coord_cam_3_input_zone_b.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_3_input_zone_b.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_3_input_zone_b.setEnabled(False)
        self.coord_cam_3_input_zone_b.setMinimumSize(0, 0)
        coord_cam_3_layout_horizon_2.addWidget(self.coord_cam_3_label_zone_b)
        coord_cam_3_layout_horizon_2.addWidget(self.coord_cam_3_input_zone_b)
        control_layout.addLayout(coord_cam_3_layout_horizon_1)
        control_layout.addLayout(coord_cam_3_layout_horizon_2)

        # Camera 4 Coordinates
        coord_cam_4_layout_horizon_1 = QHBoxLayout()
        coord_cam_4_layout_horizon_2 = QHBoxLayout()
        self.title_cam_4_label = QLabel("Coords Cam-4 (x, y):")
        self.title_cam_4_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.title_cam_4_label.setMinimumSize(0, 0)
        control_layout.addWidget(self.title_cam_4_label)
        self.coord_cam_4_label_zone_a = QLabel("Zone A:")
        self.coord_cam_4_label_zone_a.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_4_label_zone_a.setMinimumSize(0, 0)
        self.coord_cam_4_input_zone_a = QLineEdit()
        self.coord_cam_4_input_zone_a.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_4_input_zone_a.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_4_input_zone_a.setEnabled(False)
        self.coord_cam_4_input_zone_a.setMinimumSize(0, 0)
        coord_cam_4_layout_horizon_1.addWidget(self.coord_cam_4_label_zone_a)
        coord_cam_4_layout_horizon_1.addWidget(self.coord_cam_4_input_zone_a)
        self.coord_cam_4_label_zone_b = QLabel("Zone B:")
        self.coord_cam_4_label_zone_b.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_4_label_zone_b.setMinimumSize(0, 0)
        self.coord_cam_4_input_zone_b = QLineEdit()
        self.coord_cam_4_input_zone_b.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_4_input_zone_b.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_4_input_zone_b.setEnabled(False)
        self.coord_cam_4_input_zone_b.setMinimumSize(0, 0)
        coord_cam_4_layout_horizon_2.addWidget(self.coord_cam_4_label_zone_b)
        coord_cam_4_layout_horizon_2.addWidget(self.coord_cam_4_input_zone_b)
        control_layout.addLayout(coord_cam_4_layout_horizon_1)
        control_layout.addLayout(coord_cam_4_layout_horizon_2)

        # Camera 5 Coordinates
        coord_cam_5_layout_horizon_1 = QHBoxLayout()
        coord_cam_5_layout_horizon_2 = QHBoxLayout()
        self.title_cam_5_label = QLabel("Coords Cam-5 (x, y):")
        self.title_cam_5_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.title_cam_5_label.setMinimumSize(0, 0)
        control_layout.addWidget(self.title_cam_5_label)
        self.coord_cam_5_label_zone_a = QLabel("Zone A:")
        self.coord_cam_5_label_zone_a.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_5_label_zone_a.setMinimumSize(0, 0)
        self.coord_cam_5_input_zone_a = QLineEdit()
        self.coord_cam_5_input_zone_a.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_5_input_zone_a.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_5_input_zone_a.setEnabled(False)
        self.coord_cam_5_input_zone_a.setMinimumSize(0, 0)
        coord_cam_5_layout_horizon_1.addWidget(self.coord_cam_5_label_zone_a)
        coord_cam_5_layout_horizon_1.addWidget(self.coord_cam_5_input_zone_a)
        self.coord_cam_5_label_zone_b = QLabel("Zone B:")
        self.coord_cam_5_label_zone_b.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_5_label_zone_b.setMinimumSize(0, 0)
        self.coord_cam_5_input_zone_b = QLineEdit()
        self.coord_cam_5_input_zone_b.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_5_input_zone_b.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_5_input_zone_b.setEnabled(False)
        self.coord_cam_5_input_zone_b.setMinimumSize(0, 0)
        coord_cam_5_layout_horizon_2.addWidget(self.coord_cam_5_label_zone_b)
        coord_cam_5_layout_horizon_2.addWidget(self.coord_cam_5_input_zone_b)
        control_layout.addLayout(coord_cam_5_layout_horizon_1)
        control_layout.addLayout(coord_cam_5_layout_horizon_2)

        # Camera 6 Coordinates
        coord_cam_6_layout_horizon_1 = QHBoxLayout()
        coord_cam_6_layout_horizon_2 = QHBoxLayout()
        self.title_cam_6_label = QLabel("Coords Cam-6 (x, y):")
        self.title_cam_6_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.title_cam_6_label.setMinimumSize(0, 0)
        control_layout.addWidget(self.title_cam_6_label)
        self.coord_cam_6_label_zone_a = QLabel("Zone A:")
        self.coord_cam_6_label_zone_a.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_6_label_zone_a.setMinimumSize(0, 0)
        self.coord_cam_6_input_zone_a = QLineEdit()
        self.coord_cam_6_input_zone_a.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_6_input_zone_a.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_6_input_zone_a.setEnabled(False)
        self.coord_cam_6_input_zone_a.setMinimumSize(0, 0)
        coord_cam_6_layout_horizon_1.addWidget(self.coord_cam_6_label_zone_a)
        coord_cam_6_layout_horizon_1.addWidget(self.coord_cam_6_input_zone_a)
        self.coord_cam_6_label_zone_b = QLabel("Zone B:")
        self.coord_cam_6_label_zone_b.setStyleSheet("font-weight: bold; color: #ACBAC4;")
        self.coord_cam_6_label_zone_b.setMinimumSize(0, 0)
        self.coord_cam_6_input_zone_b = QLineEdit()
        self.coord_cam_6_input_zone_b.setPlaceholderText("[1023, 116], [1011, 143], [909, 134], [568, 645], [504, 651], [329, 934], [338, 969], [379, 1004], [341, 1069], [524, 1086], [411, 1428], [2554, 1437], [2548, 619], [1699, 81], [1029, 67]")
        self.coord_cam_6_input_zone_b.setStyleSheet("QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }")
        self.coord_cam_6_input_zone_b.setEnabled(False)
        self.coord_cam_6_input_zone_b.setMinimumSize(0, 0)
        coord_cam_6_layout_horizon_2.addWidget(self.coord_cam_6_label_zone_b)
        coord_cam_6_layout_horizon_2.addWidget(self.coord_cam_6_input_zone_b)
        control_layout.addLayout(coord_cam_6_layout_horizon_1)
        control_layout.addLayout(coord_cam_6_layout_horizon_2)

        for camera_id in range(7, 9):
            title_label = QLabel(f"Coords Cam-{camera_id} (x, y):")
            title_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
            title_label.setMinimumSize(0, 0)
            setattr(self, f"title_cam_{camera_id}_label", title_label)
            control_layout.addWidget(title_label)

            for zone in ("a", "b"):
                zone_layout = QHBoxLayout()
                zone_label = QLabel(f"Zone {zone.upper()}:")
                zone_label.setStyleSheet("font-weight: bold; color: #ACBAC4;")
                zone_label.setMinimumSize(0, 0)
                zone_input = QLineEdit()
                zone_input.setPlaceholderText(
                    "[1023, 116], [1011, 143], [909, 134], [568, 645]"
                )
                zone_input.setStyleSheet(
                    "QLineEdit { padding: 4px; background-color: #f0f0f0; color: #888; }"
                )
                zone_input.setEnabled(False)
                zone_input.setMinimumSize(0, 0)
                setattr(
                    self,
                    f"coord_cam_{camera_id}_label_zone_{zone}",
                    zone_label,
                )
                setattr(
                    self,
                    f"coord_cam_{camera_id}_input_zone_{zone}",
                    zone_input,
                )
                zone_layout.addWidget(zone_label)
                zone_layout.addWidget(zone_input)
                control_layout.addLayout(zone_layout)
        
        control_layout.addSpacing(20)

        
        button_layout = QVBoxLayout()
        button_layout.setSpacing(6)
        operation_buttons = QHBoxLayout()
        operation_buttons.setSpacing(6)
        self.start_button = QPushButton("Start")
        # self.start_button.setStyleSheet("QPushButton { padding: 6px; background-color: #4CAF50; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #45a049; }")
        self.start_button.setFixedWidth(100)
        self.start_button.clicked.connect(self.start_streaming)
        self.start_button.setCursor(Qt.PointingHandCursor)
        
        self.stop_button = QPushButton("Stop")
        # self.stop_button.setStyleSheet("QPushButton { padding: 6px; background-color: #f44336; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #da190b; }")
        self.stop_button.setFixedWidth(100)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_streaming)
        self.stop_button.setCursor(Qt.PointingHandCursor)
        
        self.select_coord_button = QPushButton("Coords Zone A")
        # self.select_coord_button.setStyleSheet("QPushButton { padding: 6px; background-color: #008CBA; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #007bb5; }")
        self.select_coord_button.setMinimumWidth(100)
        self.select_coord_button.setEnabled(False)
        self.select_coord_button.clicked.connect(self.toggle_coordinate_selection_zone_a)
        self.select_coord_button.setCursor(Qt.PointingHandCursor)
        
        self.select_coord_zone_b_button = QPushButton("Coords Zone B")
        self.select_coord_zone_b_button.setMinimumWidth(100)
        self.select_coord_zone_b_button.setEnabled(False)
        self.select_coord_zone_b_button.clicked.connect(self.toggle_coordinate_selection_zone_b)
        self.select_coord_zone_b_button.setCursor(Qt.PointingHandCursor)

        self.undo_button = QPushButton("Undo")
        # self.undo_button.setStyleSheet("QPushButton { padding: 6px; background-color: #e7e7e7; color: black; border: none; border-radius: 4px; } QPushButton:hover { background-color: #d6d6d6; }")
        self.undo_button.setFixedWidth(100)
        self.undo_button.setEnabled(False)
        self.undo_button.clicked.connect(self.undo_coordinate)
        self.undo_button.setCursor(Qt.PointingHandCursor)
        
        self.redo_button = QPushButton("Redo")
        # self.redo_button.setStyleSheet("QPushButton { padding: 6px; background-color: #e7e7e7; color: black; border: none; border-radius: 4px; } QPushButton:hover { background-color: #d6d6d6; }")
        self.redo_button.setFixedWidth(100)
        self.redo_button.setEnabled(False)
        self.redo_button.clicked.connect(self.redo_coordinate)
        self.redo_button.setCursor(Qt.PointingHandCursor)
        
        self.save_button = QPushButton("Save")
        # self.save_button.setStyleSheet("QPushButton { padding: 6px; background-color: #4CAF50; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #45a049; }")
        self.save_button.setFixedWidth(100)
        self.save_button.setObjectName("saveButton")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_coordinates)
        self.save_button.setCursor(Qt.PointingHandCursor)
        
        self.cancel_button = QPushButton("Cancel")
        # self.cancel_button.setStyleSheet("QPushButton { padding: 6px; background-color: #f44336; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #da190b; }")
        self.cancel_button.setFixedWidth(100)
        self.cancel_button.setObjectName("cancelButton")
        self.cancel_button.clicked.connect(self.cancel_dialog)
        self.cancel_button.setCursor(Qt.PointingHandCursor)

        operation_buttons.addWidget(self.start_button)
        operation_buttons.addWidget(self.stop_button)
        operation_buttons.addWidget(self.select_coord_button)
        operation_buttons.addWidget(self.select_coord_zone_b_button)
        operation_buttons.addStretch()
        history_buttons = QHBoxLayout()
        history_buttons.setSpacing(6)
        history_buttons.addWidget(self.undo_button)
        history_buttons.addWidget(self.redo_button)
        history_buttons.addWidget(self.save_button)
        history_buttons.addWidget(self.cancel_button)
        history_buttons.addStretch()
        button_layout.addLayout(operation_buttons)
        button_layout.addLayout(history_buttons)
        button_layout.setAlignment(Qt.AlignLeft)
        control_layout.addLayout(button_layout)
        
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
        
        self.log_activity = QPlainTextEdit()
        self.log_activity.setReadOnly(True)
        self.log_activity.setPlaceholderText(f"{timestamp} - Activity log will appear here... " + " " * 50)
        self.log_activity.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse |
            Qt.TextInteractionFlag.TextSelectableByKeyboard
        )

        self.log_activity.setStyleSheet("""
            QPlainTextEdit {
                background-color: #f0f0f0;
                color: #333333;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                font-family: Consolas;
            }
            
            QScrollBar:vertical {
                width: 12px;
            }
        """)
        self.log_activity.setMinimumHeight(200)

        log_title = QLabel("Activity log")
        log_title.setObjectName("sectionTitle")
        control_layout.addWidget(log_title)
        control_layout.addWidget(self.log_activity)

        self.settings_scroll_area = QScrollArea(group_box)
        self.settings_scroll_area.setWidgetResizable(True)
        self.settings_scroll_area.setFrameShape(QFrame.NoFrame)
        self.settings_scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        self.settings_scroll_area.setWidget(control_frame)

        group_layout = QVBoxLayout(group_box)
        group_layout.setContentsMargins(8, 12, 8, 8)
        group_layout.addWidget(self.settings_scroll_area)
        h_layout.addWidget(group_box)
        h_layout.setStretch(0, 6)
        h_layout.setStretch(1, 4)
        
        main_layout.addLayout(h_layout)
        self.setLayout(main_layout)

    def _load_camera_source(self, camera_index):
        config_path = os.path.join(_PROJECT_ROOT, "configs", "config_camera.json")
        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config = json.load(config_file)
        except (OSError, json.JSONDecodeError) as error:
            self.log_activity.appendPlainText(f"Failed to load camera config: {error}")
            return None

        source = config.get(f"camera_{camera_index + 1}")
        if not isinstance(source, str) or not source.strip():
            self.log_activity.appendPlainText(
                f"No source configured for Camera {camera_index + 1}."
            )
            return None

        source = source.strip()
        if not urlsplit(source).scheme and not os.path.isabs(source):
            source = os.path.join(_PROJECT_ROOT, source)
        return source

    def start_streaming(self):
        if self.streaming_thread is not None and self.streaming_thread.isRunning():
            self.log_activity.appendPlainText("The current camera stream is still stopping.")
            return

        self.stop_streaming()
        camera_index = self.select_camera_combo.currentIndex()
        source = self._load_camera_source(camera_index)
        if source is None:
            return

        self._active_camera_index = camera_index
        self.selected_points = [
            list(point) for point in self.camera_points.get(camera_index, [])
        ]
        self.redo_points = []
        self._update_coordinate_controls()

        self.streaming_thread = VideoStreaming(source, self)
        self.streaming_thread.error_signal.connect(self.log_activity.appendPlainText)
        self.streaming_thread.finished.connect(self._streaming_finished)
        self.select_camera_combo.setEnabled(False)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.select_coord_button.setEnabled(True)
        self.select_coord_zone_b_button.setEnabled(True)
        self._active_zone = "a"
        self._frame_timer.start()
        self.streaming_thread.start()
        self.log_activity.appendPlainText(
            f"Started streaming Camera {camera_index + 1}: {source}"
        )

    def _show_latest_frame(self):
        if self.streaming_thread is None:
            return
        frame = self.streaming_thread.latest_frame()
        if frame is not None:
            self.update_video_label(frame)

    def update_video_label(self, frame):
        if frame is None or frame.size == 0:
            return
        self.current_frame = frame.copy()
        display_frame = self.current_frame.copy()
        zone_points = {
            "a": (
                self.selected_points
                if self._active_zone == "a"
                else self.camera_points.get(self._active_camera_index, [])
            ),
            "b": (
                self.selected_points
                if self._active_zone == "b"
                else self.camera_points_zone_b.get(self._active_camera_index, [])
            ),
        }
        for zone, points_data in zone_points.items():
            if not points_data:
                continue
            points = np.asarray(points_data, dtype=np.int32)
            line_color = (0, 0, 255) if zone == "a" else (0, 255, 0)
            point_color = (255, 0, 0) if zone == "a" else (0, 255, 255)
            if len(points) > 1:
                cv2.polylines(
                    display_frame,
                    [points],
                    len(points) > 2,
                    line_color,
                    2,
                    cv2.LINE_AA,
                )
            for point in points:
                cv2.circle(
                    display_frame,
                    tuple(point),
                    5,
                    point_color,
                    -1,
                    cv2.LINE_AA,
                )

        rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb_frame.shape
        image = QImage(
            rgb_frame.data,
            width,
            height,
            channels * width,
            QImage.Format_RGB888,
        ).copy()
        self.video_label.setPixmap(
            QPixmap.fromImage(image).scaled(
                self.video_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def toggle_coordinate_selection_zone_a(self):
        self._toggle_coordinate_selection("a")

    def toggle_coordinate_selection_zone_b(self):
        self._toggle_coordinate_selection("b")

    def _toggle_coordinate_selection(self, zone):
        if self.current_frame is None:
            self.log_activity.appendPlainText("Cannot select coordinates before a video frame is available.")
            return

        if self.selecting_coordinates:
            if self._active_zone != zone:
                self.log_activity.appendPlainText(
                    f"Finish Zone {self._active_zone.upper()} selection before selecting Zone {zone.upper()}."
                )
                return
            self.selecting_coordinates = False
            self._set_zone_button_text(zone, selecting=False)
            self.log_activity.appendPlainText(
                f"Zone {zone.upper()} coordinate selection finished: {self.selected_points}"
            )
            return

        self._active_zone = zone
        self.selected_points = []
        self.redo_points = []
        self.selecting_coordinates = True
        self._set_zone_button_text(zone, selecting=True)
        self._store_current_camera_points()
        self._update_coordinate_controls()
        self.update_video_label(self.current_frame)
        self.log_activity.appendPlainText(
            f"Zone {zone.upper()} coordinate selection started. Click points on the video, then finish the selection."
        )

    def _set_zone_button_text(self, zone, selecting):
        button = (
            self.select_coord_button
            if zone == "a"
            else self.select_coord_zone_b_button
        )
        button.setText(
            f"Finish Zone {zone.upper()}" if selecting else f"Coords Zone {zone.upper()}"
        )

    def _video_label_mouse_press(self, event):
        if not self.selecting_coordinates or self.current_frame is None:
            return

        pixmap = self.video_label.pixmap()
        if pixmap is None or pixmap.isNull():
            return

        label_width = self.video_label.width()
        label_height = self.video_label.height()
        pixmap_width = pixmap.width()
        pixmap_height = pixmap.height()
        offset_x = (label_width - pixmap_width) / 2
        offset_y = (label_height - pixmap_height) / 2
        x = event.pos().x() - offset_x
        y = event.pos().y() - offset_y
        if not (0 <= x < pixmap_width and 0 <= y < pixmap_height):
            return

        frame_height, frame_width = self.current_frame.shape[:2]
        frame_x = min(round(x * frame_width / pixmap_width), frame_width - 1)
        frame_y = min(round(y * frame_height / pixmap_height), frame_height - 1)
        self.selected_points.append([frame_x, frame_y])
        self.update_video_label(self.current_frame)

        self._camera_input(
            self.select_camera_combo.currentIndex(), self._active_zone
        ).setText(
            json.dumps(self.selected_points)
        )
        self.redo_points = []
        self._store_current_camera_points()
        self._update_coordinate_controls()

    def _camera_input(self, camera_index, zone="a"):
        return getattr(
            self,
            f"coord_cam_{camera_index + 1}_input_zone_{zone.lower()}",
        )

    def _store_current_camera_points(self):
        points_by_zone = (
            self.camera_points
            if self._active_zone == "a"
            else self.camera_points_zone_b
        )
        points_by_zone[self._active_camera_index] = [
            list(point) for point in self.selected_points
        ]
        self._camera_input(self._active_camera_index, self._active_zone).setText(
            json.dumps(self.selected_points)
        )

    def _update_coordinate_controls(self):
        self.undo_button.setEnabled(bool(self.selected_points))
        self.redo_button.setEnabled(bool(self.redo_points))
        self.save_button.setEnabled(True)

    def undo_coordinate(self):
        if not self.selected_points:
            return
        self.redo_points.append(self.selected_points.pop())
        self._store_current_camera_points()
        self._update_coordinate_controls()
        if self.current_frame is not None:
            self.update_video_label(self.current_frame)

    def redo_coordinate(self):
        if not self.redo_points:
            return
        self.selected_points.append(self.redo_points.pop())
        self._store_current_camera_points()
        self._update_coordinate_controls()
        if self.current_frame is not None:
            self.update_video_label(self.current_frame)

    def _load_coordinates_config(self):
        config_path = os.path.join(_PROJECT_ROOT, "configs", "config_coordinates.json")
        if not os.path.exists(config_path):
            self.camera_points = {index: [] for index in range(8)}
            self.camera_points_zone_b = {index: [] for index in range(8)}
            return

        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config = json.load(config_file)
            if not isinstance(config, dict):
                raise ValueError("The coordinate config must be a JSON object.")

            zone_coordinates = {
                "a": config.get("coordinates_zone_a", config.get("coordinates", {})),
                "b": config.get("coordinates_zone_b", {}),
            }
            loaded_points = {"a": {}, "b": {}}
            for index in range(8):
                camera_name = f"CAM-{index + 1:02d}"
                for zone, coordinates in zone_coordinates.items():
                    if not isinstance(coordinates, dict):
                        raise ValueError(
                            f"The Zone {zone.upper()} coordinates must be a JSON object."
                        )
                    points = coordinates.get(camera_name, [])
                    if not isinstance(points, list) or any(
                        not isinstance(point, list)
                        or len(point) != 2
                        or any(
                            not isinstance(value, (int, float))
                            for value in point
                        )
                        for point in points
                    ):
                        raise ValueError(
                            f"Invalid Zone {zone.upper()} coordinates for {camera_name}."
                        )
                    loaded_points[zone][index] = [
                        [int(point[0]), int(point[1])] for point in points
                    ]

            self.camera_points = loaded_points["a"]
            self.camera_points_zone_b = loaded_points["b"]
            for index in range(8):
                self._camera_input(index, "a").setText(
                    json.dumps(self.camera_points[index])
                )
                self._camera_input(index, "b").setText(
                    json.dumps(self.camera_points_zone_b[index])
                )
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
            self.camera_points = {index: [] for index in range(8)}
            self.camera_points_zone_b = {index: [] for index in range(8)}
            self.log_activity.appendPlainText(
                f"Failed to load coordinate config: {error}"
            )

    def save_coordinates(self):
        self._store_current_camera_points()
        config_path = os.path.join(_PROJECT_ROOT, "configs", "config_coordinates.json")
        try:
            config = {}
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as config_file:
                    config = json.load(config_file)
                if not isinstance(config, dict):
                    raise ValueError("The coordinate config must be a JSON object.")

            coordinates_zone_a = config.get(
                "coordinates_zone_a", config.get("coordinates", {})
            )
            coordinates_zone_b = config.get("coordinates_zone_b", {})
            if not isinstance(coordinates_zone_a, dict):
                raise ValueError("The Zone A coordinates must be a JSON object.")
            if not isinstance(coordinates_zone_b, dict):
                raise ValueError("The Zone B coordinates must be a JSON object.")
            for index in range(8):
                camera_name = f"CAM-{index + 1:02d}"
                coordinates_zone_a[camera_name] = self.camera_points.get(index, [])
                coordinates_zone_b[camera_name] = self.camera_points_zone_b.get(
                    index, []
                )

            config.pop("coordinates", None)
            config["coordinates_zone_a"] = coordinates_zone_a
            config["coordinates_zone_b"] = coordinates_zone_b
            config["configured"] = True
            config["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(config_path, "w", encoding="utf-8") as config_file:
                json.dump(config, config_file, indent=4)
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
            self.log_activity.appendPlainText(
                f"Failed to save coordinate config: {error}"
            )
            return

        self.log_activity.appendPlainText("Coordinate settings saved successfully.")
        # self._finish_dialog(self.Accepted)

    def cancel_dialog(self):
        self._finish_dialog(self.Rejected)

    def _finish_dialog(self, result):
        if self.streaming_thread is not None and self.streaming_thread.isRunning():
            self._pending_dialog_result = result
            self.stop_streaming()
            return
        self.done(result)

    def stop_streaming(self):
        worker_is_running = (
            self.streaming_thread is not None
            and self.streaming_thread.isRunning()
        )
        self._frame_timer.stop()
        if worker_is_running:
            self.streaming_thread.stop()
        else:
            self.streaming_thread = None
        self.selecting_coordinates = False
        self.select_coord_button.setText("Coords Zone A")
        self.select_coord_zone_b_button.setText("Coords Zone B")
        self.select_coord_button.setEnabled(False)
        self.select_coord_zone_b_button.setEnabled(False)
        self.start_button.setEnabled(not worker_is_running)
        self.stop_button.setEnabled(False)
        self.select_camera_combo.setEnabled(not worker_is_running)
        self._store_current_camera_points()
        self._update_coordinate_controls()

    def _streaming_finished(self):
        worker = self.streaming_thread
        if worker is not None:
            frame = worker.latest_frame()
            if frame is not None:
                self.update_video_label(frame)
            self.streaming_thread = None
        self._frame_timer.stop()
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.select_camera_combo.setEnabled(True)
        self.select_coord_button.setEnabled(False)
        self.select_coord_zone_b_button.setEnabled(False)
        if self._pending_dialog_result is not None:
            result = self._pending_dialog_result
            self._pending_dialog_result = None
            self.done(result)

    def closeEvent(self, event):
        if self.streaming_thread is not None and self.streaming_thread.isRunning():
            self._pending_dialog_result = self.Rejected
            self.stop_streaming()
            event.ignore()
            return
        self.stop_streaming()
        super().closeEvent(event)
        
class VideoStreaming(QThread):
    error_signal = pyqtSignal(str)
    
    def __init__(self, camera_index="rtsp://admin:Admin123@192.168.1.169:554/Streaming/Channels/101", parent=None):
        super().__init__(parent)
        self.camera_index = camera_index
        self._stop_event = threading.Event()
        self._frame_lock = threading.Lock()
        self._latest_frame = None
        self.cap = None

    def latest_frame(self):
        with self._frame_lock:
            return self._latest_frame

    def run(self):
        is_rtsp = (
            isinstance(self.camera_index, str)
            and urlsplit(self.camera_index).scheme.lower() == "rtsp"
        )
        try:
            if is_rtsp:
                os.environ.setdefault(
                    "OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp"
                )
                self.cap = cv2.VideoCapture(
                    self.camera_index,
                    cv2.CAP_FFMPEG,
                    [
                        cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                        5000,
                        cv2.CAP_PROP_READ_TIMEOUT_MSEC,
                        3000,
                    ],
                )
            else:
                self.cap = cv2.VideoCapture(self.camera_index)

            if not self.cap.isOpened():
                self.error_signal.emit(
                    f"Unable to open video source: {self.camera_index}"
                )
                return

            while not self._stop_event.is_set():
                ret, frame = self.cap.read()
                if not ret:
                    if not self._stop_event.is_set():
                        self.error_signal.emit(
                            "Video source opened, but no frame was received."
                        )
                    break
                with self._frame_lock:
                    self._latest_frame = frame
        except cv2.error as error:
            self.error_signal.emit(f"Video streaming error: {error}")
        finally:
            if self.cap is not None:
                self.cap.release()
                self.cap = None

    def stop(self):
        self._stop_event.set()
        
        
# if __name__ == "__main__":
#     app = QApplication(sys.argv)
#     dialog = ViewDialogCoordinates()
#     dialog.show()
#     sys.exit(app.exec_())