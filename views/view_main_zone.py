from os import stat
from io import BytesIO
import threading
from logging.handlers import RotatingFileHandler
from concurrent.futures import ThreadPoolExecutor

from imports import *
from backend.back_status_signals import BackStatusSignals
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_media_compression import (
    compress_video_if_needed, load_image_settings, load_video_settings,
    save_compressed_image,
)
from backend.back_email_sender import EmailNotifier
from backend.back_signal_config import get_table_config

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_ICON_PATH = os.path.join(PROJECT_ROOT, "assets", "icons", "icon.ico")
VIOLATION_CODE = "V001"
VIOLATION_DESCRIPTION = "person entered on the zone {zone} when forklift running"
MULTIPLE_FORKLIFTS_VIOLATION_CODE = "V002"
MULTIPLE_FORKLIFTS_VIOLATION_DESCRIPTION = (
    "There is more than one forklift in same Zone"
)
DEFAULT_SEATBELT_DELAY_SECONDS = 10
DEFAULT_VIOLATION_DELAY_SECONDS = 5
FORKLIFT_WARNING_DELAY_SECONDS = 1.0


def _create_performance_logger():
    logger = logging.getLogger("ai_camera_performance")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if logger.handlers:
        return logger

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        log_dir = os.path.join(local_app_data, "AI Camera Safety Forklift BUS AC Area")
    else:
        log_dir = os.path.join(PROJECT_ROOT, "logs")
    os.makedirs(log_dir, exist_ok=True)

    handler = RotatingFileHandler(
        os.path.join(log_dir, "performance.log"),
        maxBytes=2 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )
    logger.addHandler(handler)
    return logger


def _load_safety_delay_settings():
    config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
    defaults = (DEFAULT_SEATBELT_DELAY_SECONDS, DEFAULT_VIOLATION_DELAY_SECONDS)
    try:
        with open(config_path, "r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except FileNotFoundError:
        logging.warning("Delay config not found; using default delay settings.")
        return defaults
    except (OSError, json.JSONDecodeError):
        logging.exception("Failed to load delay settings; using defaults.")
        return defaults

    if not isinstance(config, dict):
        logging.error("Delay config must be a JSON object; using defaults.")
        return defaults

    delays = []
    for key, default in (
        ("delay_seatbelt_after", DEFAULT_SEATBELT_DELAY_SECONDS),
        ("delay_violation_after", DEFAULT_VIOLATION_DELAY_SECONDS),
    ):
        value = config.get(key, default)
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 60:
            logging.warning("Invalid %s; using default %s seconds.", key, default)
            value = default
        delays.append(value)
    return tuple(delays)


class MoxaOutputUpdateThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="moxa-output-updates")
        self._updates = Queue()
        self._stop_event = threading.Event()

    def submit(self, key, operation, status):
        if self._stop_event.is_set():
            logging.error("Cannot queue MOXA output update after worker shutdown.")
            return False
        self._updates.put((key, operation, bool(status)))
        return True

    def _collect_pending(self, pending):
        while True:
            try:
                key, operation, status = self._updates.get_nowait()
            except Empty:
                return
            pending[key] = (operation, status)

    def run(self):
        pending = {}
        while not self._stop_event.is_set():
            if not pending:
                try:
                    key, operation, status = self._updates.get(timeout=0.1)
                except Empty:
                    continue
                pending[key] = (operation, status)

            self._collect_pending(pending)
            key = next(iter(pending))
            operation, status = pending[key]
            try:
                succeeded = operation(status)
            except Exception:
                logging.exception("Unexpected error updating MOXA output %s.", key)
                succeeded = False

            self._collect_pending(pending)
            if succeeded is not False and pending.get(key) == (operation, status):
                del pending[key]
            elif succeeded is False and pending.get(key) == (operation, status):
                pending.pop(key)
                pending[key] = (operation, status)
                self._stop_event.wait(0.5)

    def stop(self):
        self._stop_event.set()


class ViewMainZone(QWidget):
    CAMERA_IDS = tuple(range(1, 9))

    def __init__(self, detector=None, parent=None, active=True):
        super().__init__(parent)
        app_icon = QIcon(APP_ICON_PATH)
        self.setWindowIcon(app_icon)
        app = QApplication.instance()
        if app is not None:
            app.setWindowIcon(app_icon)
        self.detector = detector
        self._active = active
        self._is_dark_theme = True
        self.camera_ids = self._get_configured_camera_ids()
        self.update_thread = None
        self._is_shutting_down = False
        self.fullscreen_window = None
        self.back_status_signals = None
        self.back_status_seatbelt_flt_A = False
        self.back_status_seatbelt_flt_B = False
        self.back_status_conn_moxa_flt_A = False
        self.back_status_conn_moxa_flt_B = False
        self.back_status_conn_moxa_zone = False
        self._moxa_output_updates = MoxaOutputUpdateThread()
        self._moxa_output_updates.start()
        self._seatbelt_flt_A_yellow_until = 0.0
        self._seatbelt_flt_B_yellow_until = 0.0
        self._seatbelt_flt_A_yellow_started_at = None
        self._seatbelt_flt_B_yellow_started_at = None
        self.delay_seatbelt_flt_A = DEFAULT_SEATBELT_DELAY_SECONDS
        self.delay_seatbelt_flt_B = DEFAULT_SEATBELT_DELAY_SECONDS
        self._delay_settings_mtime = None
        self.reload_delay_settings()
        
        self.db_connection = BackConnectionDatabase()
        
        self.initUI()
        
        self.back_status_signals = BackStatusSignals(self, interval_ms=1000)
        self.back_status_signals.checking_seatbelt_flt_A_signal.connect(self.update_indicator_seatbelt_flt_A_status)
        self.back_status_signals.checking_seatbelt_flt_B_signal.connect(self.update_indicator_seatbelt_flt_B_status)
        self.back_status_signals.checking_conn_moxa_flt_A_signal.connect(self.update_indicator_conn_moxa_flt_A_status)
        self.back_status_signals.checking_conn_moxa_flt_B_signal.connect(self.update_indicator_conn_moxa_flt_B_status)
        self.back_status_signals.checking_conn_moxa_zone_signal.connect(self.update_indicator_conn_moxa_zone_status)
        self.back_status_signals.checking_rotary_flt_A_signal.connect(
            self._handle_rotary_flt_A_output_status
        )
        self.back_status_signals.checking_rotary_flt_B_signal.connect(
            self._handle_rotary_flt_B_output_status
        )
        self.back_status_signals.start()

        if self.detector is None:
            try:
                self.detector = self._create_default_detector()
            except (ImportError, OSError, RuntimeError, ValueError) as error:
                logging.exception("Failed to initialize the detection model")
                QMessageBox.warning(self, "Model Error", f"Failed to load the detection model:\n{error}")

        if self.detector is not None:
            self.detector.set_active(self._active)
            self.detector.start()
            self.update_thread = FrameUpdateThread(self.detector, self)
            self.update_thread.frames_available.connect(self._display_latest_frames)
            self.update_thread.processing_error.connect(self._handle_processing_error)
            self.update_thread.set_active(self._active)
            self.update_thread.start()
        else:
            QMessageBox.warning(
                self,
                "Camera Configuration Error",
                "Camera streaming was not started. Check that config_camera.json "
                "contains valid camera sources and that the configured model exists "
                "in the models folder.",
            )

    def reload_delay_settings(self):
        seatbelt_delay, _ = _load_safety_delay_settings()
        self.delay_seatbelt_flt_A = seatbelt_delay
        self.delay_seatbelt_flt_B = seatbelt_delay

        for forklift in ("A", "B"):
            started_at = getattr(self, f"_seatbelt_flt_{forklift}_yellow_started_at")
            if started_at is not None and getattr(self, f"back_status_seatbelt_flt_{forklift}"):
                setattr(
                    self,
                    f"_seatbelt_flt_{forklift}_yellow_until",
                    started_at + seatbelt_delay,
                )

        config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
        try:
            self._delay_settings_mtime = os.path.getmtime(config_path)
        except OSError:
            self._delay_settings_mtime = None

    def _refresh_delay_settings(self):
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
        try:
            config_mtime = os.path.getmtime(config_path)
        except OSError:
            config_mtime = None
        if config_mtime != self._delay_settings_mtime:
            self.reload_delay_settings()

    def _handle_processing_error(self, message):
        self.stop_streaming()
        QMessageBox.warning(self, "Detection Error", f"Camera detection stopped:\n{message}")

    def _display_latest_frames(self):
        if self.update_thread is None:
            return
        for index, frame in self.update_thread.take_latest_frames().items():
            self.update_stream_labels(index, frame)

    def set_active(self, active):
        self._active = active
        if self.detector is not None:
            self.detector.set_active(active)
        if self.update_thread is not None:
            self.update_thread.set_active(active)

    def start_streaming(self):
        if self._is_shutting_down:
            return
        self.set_active(True)

    def pause_streaming(self):
        """Pause camera readers and frame processing without destroying workers."""
        self.set_active(False)

    def stop_streaming(self):
        if self._is_shutting_down:
            return
        self._is_shutting_down = True

        if self.update_thread is not None:
            try:
                self.update_thread.frames_available.disconnect(
                    self._display_latest_frames
                )
            except Exception:
                pass
            self.update_thread.stop()
            self.update_thread = None

        if self.detector is not None:
            self.detector.stop()

        status_signals = self.back_status_signals
        self.back_status_signals = None
        if status_signals is not None and status_signals.isRunning():
            status_signals.stop()
        output_updates = getattr(self, "_moxa_output_updates", None)
        if output_updates is not None:
            output_updates.stop()

    def initUI(self):
        self.setStyleSheet('background: #111827;')
        main_layout = QGridLayout(self)
        main_layout.setSpacing(4)
        main_layout.setContentsMargins(8, 8, 8, 8)
        self._rebuild_camera_labels()

    def _rebuild_camera_labels(self):
        main_layout = self.layout()
        while main_layout.count():
            item = main_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self.labels = [QLabel() for _ in self.camera_ids]
        self.empty_label = None

        camera_count = len(self.labels)
        columns = (
            1
            if camera_count <= 1
            else min(4, max(2, (camera_count + 1) // 2))
        )

        for i, (camera_id, lbl) in enumerate(zip(self.camera_ids, self.labels)):
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(
                "background-color: #111827; color: #cbd5e1; "
                "border: 1px solid #334155; border-radius: 4px;"
            )
            lbl.setText(f"NO STREAM\nCAMERA {camera_id:02d}")
            # lbl.setMinimumSize(240, 135)
            lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            lbl.setMouseTracking(True)
            lbl.installEventFilter(self)
            main_layout.addWidget(lbl, i // columns, i % columns)

        if not self.labels:
            empty_label = QLabel("No cameras configured for Zone A")
            empty_label.setAlignment(Qt.AlignCenter)
            empty_label.setStyleSheet("color: #475569; font-size: 14px;")
            main_layout.addWidget(empty_label, 0, 0)
            self.empty_label = empty_label

        self.set_theme(self._is_dark_theme)

    def set_theme(self, is_dark):
        self._is_dark_theme = bool(is_dark)
        if self._is_dark_theme:
            background = "#111827"
            feed_background = "#111827"
            feed_text = "#CBD5E1"
            feed_border = "#334155"
            empty_text = "#CBD5E1"
        else:
            background = "#F3F6FA"
            feed_background = "#E1E8F0"
            feed_text = "#43556A"
            feed_border = "#C2CEDB"
            empty_text = "#52657A"

        self.setStyleSheet(f"background: {background};")
        for label in self.labels:
            label.setStyleSheet(
                f"background-color: {feed_background}; color: {feed_text}; "
                f"border: 1px solid {feed_border}; border-radius: 4px;"
            )
        if self.empty_label is not None:
            self.empty_label.setStyleSheet(
                f"color: {empty_text}; font-size: 14px;"
            )

    def _get_configured_camera_ids(self):
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_camera.json")
        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config = json.load(config_file)
        except (OSError, json.JSONDecodeError) as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to load camera config: {e}")
            return []

        if not isinstance(config, dict):
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Camera config must be a JSON object.")
            return []

        return [
            camera_id
            for camera_id in self.CAMERA_IDS
            if isinstance(config.get(f"camera_{camera_id}"), str)
            and config[f"camera_{camera_id}"].strip()
        ]

    def _create_default_detector(self, camera_ids=None):
        model_path = self._load_model_path_from_config()
        if not model_path or not (self.camera_ids if camera_ids is None else camera_ids):
            return None

        detector = Streaming4CamDetection(
            model_path,
            [],
            self.CAMERA_IDS,
            status_provider=self,
        )
        camera_config_path = os.path.join(PROJECT_ROOT, "configs", "config_camera.json")
        if not detector.load_config(camera_config_path, self.CAMERA_IDS):
            detector.stop()
            return None
        detector.loaded_coordinates = detector._load_camera_coordinates_config()
        return detector

    def refresh_configuration(self):
        if self._active:
            raise RuntimeError("Pause streaming before refreshing configuration.")
        if self._is_shutting_down:
            raise RuntimeError("Streaming has already stopped and cannot be refreshed.")

        camera_ids = self._get_configured_camera_ids()
        if not camera_ids:
            raise ValueError("config_camera.json must contain at least one camera source.")
        replacement = self._create_default_detector(camera_ids)
        if replacement is None:
            raise ValueError("Unable to load the configured camera sources or model.")
        replacement.set_active(False)

        old_detector = self.detector
        if self.update_thread is not None:
            self.update_thread.frames_available.disconnect(self._display_latest_frames)
            self.update_thread.processing_error.disconnect(self._handle_processing_error)
            self.update_thread.stop()
            self.update_thread = None

        if old_detector is not None:
            old_detector.stop()
            replacement._tb_output_flt_latched_zones = set(
                old_detector._tb_output_flt_latched_zones
            )
            replacement._tb_output_flt_states = dict(old_detector._tb_output_flt_states)
            with old_detector._tb_output_flt_reset_lock:
                replacement._tb_output_flt_pending_resets.update(
                    old_detector._tb_output_flt_pending_resets
                )

        if self.fullscreen_window is not None:
            self.fullscreen_window.close()
        self.detector = replacement
        self.camera_ids = list(replacement.camera_ids)
        self.reload_delay_settings()
        self._rebuild_camera_labels()
        replacement.start()
        self.update_thread = FrameUpdateThread(replacement, self)
        self.update_thread.frames_available.connect(self._display_latest_frames)
        self.update_thread.processing_error.connect(self._handle_processing_error)
        self.update_thread.set_active(False)
        self.update_thread.start()

    def _load_model_path_from_config(self):
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_model_ai.json")
        if not os.path.exists(config_path):
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} config_model_ai.json not found, please check the file path."
            )
            return None

        try:
            with open(config_path, "r") as f:
                config_model_ai = json.load(f)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading config_model_ai.json: {e}")
            return None

        model_path = None
        if isinstance(config_model_ai, dict):
            model_path = config_model_ai.get("model_path")
        elif isinstance(config_model_ai, str):
            model_path = config_model_ai

        if isinstance(model_path, str) and not os.path.isabs(model_path):
            model_path = os.path.join(PROJECT_ROOT, model_path)

        if not isinstance(model_path, str) or not model_path.strip():
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} Model path is invalid or file does not exist: {model_path}"
            )
            return None

        if not os.path.isfile(model_path):
            packaged_model_path = os.path.join(
                PROJECT_ROOT, "models", os.path.basename(model_path)
            )
            if os.path.isfile(packaged_model_path):
                logging.warning(
                    "Configured model path is unavailable; using packaged model: %s",
                    packaged_model_path,
                )
                model_path = packaged_model_path
            else:
                print(
                    f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                    f"Model path is invalid or file does not exist: {model_path}"
                )
                return None

        if os.path.splitext(model_path)[1].lower() not in (".pt", ".onnx"):
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Model must be a .pt or .onnx file: {model_path}")
            return None

        return model_path

    def update_stream_labels(self, index, frame):
        if index < 0 or index >= len(self.labels):
            return

        lbl = self.labels[index]
        if frame is None:
            lbl.clear()
            lbl.setText(f"NO STREAM\nCAMERA {self.camera_ids[index]:02d}")
            return

        pix = QPixmap.fromImage(frame)
        scaled_pixmap = pix.scaled(
            lbl.size(),
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation,
        )
        crop_x = (scaled_pixmap.width() - lbl.width()) // 2
        crop_y = (scaled_pixmap.height() - lbl.height()) // 2
        lbl.setPixmap(
            scaled_pixmap.copy(crop_x, crop_y, lbl.width(), lbl.height())
        )
        if (
            self.fullscreen_window is not None
            and self.fullscreen_window.camera_id == self.camera_ids[index]
        ):
            self.fullscreen_window.update_frame(frame)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.MouseButtonDblClick and watched in self.labels:
            camera_index = self.labels.index(watched)
            if self.fullscreen_window is not None:
                self.fullscreen_window.close()
            self.fullscreen_window = FullscreenCameraWindow(
                self.camera_ids[camera_index],
                self,
            )
            self.fullscreen_window.showFullScreen()
            return True
        return super().eventFilter(watched, event)

    def closeEvent(self, event):
        self.stop_streaming()

        super().closeEvent(event)

    # ==========================================================
    # UPDATE STATUS SIGNAL FLT A
    # ==========================================================
    def update_indicator_seatbelt_flt_A_status(self, status=0):
        try:
            get_status_seatbelt_flt_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_seatbelt_flt_A = False
        
        if get_status_seatbelt_flt_A:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Seatbelt FLT A: {status} (Active)")
            if not self.back_status_seatbelt_flt_A:
                self._refresh_delay_settings()
                self._seatbelt_flt_A_yellow_started_at = time.monotonic()
                self._seatbelt_flt_A_yellow_until = (
                    self._seatbelt_flt_A_yellow_started_at + self.delay_seatbelt_flt_A
                )
            self.back_status_seatbelt_flt_A = True
            if self.back_status_seatbelt_flt_A:
                print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Seatbelt FLT A indicator updated to Active")
        else:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Seatbelt FLT A: {status} (Inactive)")
            self.back_status_seatbelt_flt_A = False
            self._seatbelt_flt_A_yellow_until = 0.0
            self._seatbelt_flt_A_yellow_started_at = None
    
    # ==========================================================
    # UPDATE STATUS SIGNAL FLT B
    # ==========================================================
        
    def update_indicator_seatbelt_flt_B_status(self, status=0):
        try:
            get_status_seatbelt_flt_B = int(status) == 1
        except (TypeError, ValueError):
            get_status_seatbelt_flt_B = False
        
        if get_status_seatbelt_flt_B:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Seatbelt FLT B: {status} (Active)")
            if not self.back_status_seatbelt_flt_B:
                self._refresh_delay_settings()
                self._seatbelt_flt_B_yellow_started_at = time.monotonic()
                self._seatbelt_flt_B_yellow_until = (
                    self._seatbelt_flt_B_yellow_started_at + self.delay_seatbelt_flt_B
                )
            self.back_status_seatbelt_flt_B = True
        else:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Seatbelt FLT B: {status} (Inactive)")
            self.back_status_seatbelt_flt_B = False
            self._seatbelt_flt_B_yellow_until = 0.0
            self._seatbelt_flt_B_yellow_started_at = None
    
    # ==========================================================
    # UPDATE STATUS SIGNAL CONN MOXA FLT A
    # ==========================================================
    def update_indicator_conn_moxa_flt_A_status(self, status=0):
        try:
            get_status_conn_moxa_flt_A = int(status) == 1
        except (TypeError, ValueError):
            get_status_conn_moxa_flt_A = False
        
        if get_status_conn_moxa_flt_A:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Conn Moxa FLT A: {status} (Active)")
            self.back_status_conn_moxa_flt_A = True
        else:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Conn Moxa FLT A: {status} (Inactive)")
            self.back_status_conn_moxa_flt_A = False


    # ==========================================================
    # UPDATE STATUS SIGNAL CONN MOXA FLT B
    # ==========================================================
    def update_indicator_conn_moxa_flt_B_status(self, status=0):
        try:
            get_status_conn_moxa_flt_B = int(status) == 1
        except (TypeError, ValueError):
            get_status_conn_moxa_flt_B = False
        
        if get_status_conn_moxa_flt_B:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Conn Moxa FLT B: {status} (Active)")
            self.back_status_conn_moxa_flt_B = True
        else:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Conn Moxa FLT B: {status} (Inactive)")
            self.back_status_conn_moxa_flt_B = False

    # ==========================================================
    # UPDATE STATUS SIGNAL CONN MOXA ZONE
    # ==========================================================
    def update_indicator_conn_moxa_zone_status(self, status=0):
        try:
            get_status_conn_moxa_zone = int(status) == 1
        except (TypeError, ValueError):
            get_status_conn_moxa_zone = False
        
        if get_status_conn_moxa_zone:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Conn Moxa ZONE: {status} (Active)")
            self.back_status_conn_moxa_zone = True
        else:
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Signal Conn Moxa ZONE: {status} (Inactive)")
            self.back_status_conn_moxa_zone = False

    def set_tb_output_flt_a_m(self, status):
        if self.back_status_signals is None:
            logging.error("Cannot update forklift A output: status signals are unavailable.")
            return False
        return self._queue_moxa_output_update(
            "flt_a_rotary",
            self.back_status_signals.update_signal_rotary_flt_A,
            status,
        )

    def set_tb_output_flt_b_m(self, status):
        if self.back_status_signals is None:
            logging.error("Cannot update forklift B output: status signals are unavailable.")
            return False
        return self._queue_moxa_output_update(
            "flt_b_rotary",
            self.back_status_signals.update_signal_rotary_flt_B,
            status,
        )

    def set_rotary_violation_zone_a(self, status):
        if self.back_status_signals is None:
            logging.error("Cannot update FLT A violation zone: status signals are unavailable.")
            return False
        return self._queue_moxa_output_update(
            "zone_a_violation",
            self.back_status_signals.update_rotary_violation_zone_A,
            status,
        )

    def set_rotary_violation_zone_b(self, status):
        if self.back_status_signals is None:
            logging.error("Cannot update FLT B violation zone: status signals are unavailable.")
            return False
        return self._queue_moxa_output_update(
            "zone_b_violation",
            self.back_status_signals.update_rotary_violation_zone_B,
            status,
        )

    def _queue_moxa_output_update(self, key, operation, status):
        worker = getattr(self, "_moxa_output_updates", None)
        if worker is None:
            return operation(status=status)
        return worker.submit(key, operation, status)

    def _handle_rotary_flt_A_output_status(self, status):
        self._handle_rotary_flt_output_status("zone_a", status)

    def _handle_rotary_flt_B_output_status(self, status):
        self._handle_rotary_flt_output_status("zone_b", status)

    def _handle_rotary_flt_output_status(self, zone, status):
        if int(status) != 0:
            return
        if not getattr(self.back_status_signals, "checking_db_general", 0):
            return

        detector = self.detector
        request_reset = getattr(
            detector, "request_tb_output_flt_latch_reset", None
        )
        if callable(request_reset):
            request_reset(zone)

    # =========================================================
    # LOAD CONFIG DATETIME THICKNESS AND FONT SIZE
    # =========================================================
    def _load_datetime_thickness_and_font_size(self):
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
        if not os.path.exists(config_path):
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} config_thickness.json not found, using default timestamp settings."
            )
            return 1, 1.0, 0.62, (0, 0, 0)

        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config_thickness = json.load(config_file)
        except (OSError, json.JSONDecodeError) as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Error loading config_thickness.json: {e}"
            )
            return 1, 1.0, 0.62, (0, 0, 0)

        if not isinstance(config_thickness, dict):
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                "config_thickness.json must contain a JSON object."
            )
            return 1, 1.0, 0.62, (0, 0, 0)

        font_scale = config_thickness.get("dt_font_scale", 1.0)
        thickness = config_thickness.get("dt_thickness", 1)
        transparency = config_thickness.get("dt_transparency", 0.62)
        color_r = config_thickness.get("dt_color_r", 0)
        color_g = config_thickness.get("dt_color_g", 0)
        color_b = config_thickness.get("dt_color_b", 0)

        if not isinstance(thickness, int) or not 1 <= thickness <= 10:
            thickness = 1
        if (
            not isinstance(font_scale, (int, float))
            or not 0.1 <= font_scale <= 5.0
        ):
            font_scale = 1.0
        if (
            not isinstance(transparency, (int, float))
            or not 0.0 <= transparency <= 1.0
        ):
            transparency = 0.62

        color_values = (color_r, color_g, color_b)
        if any(
            not isinstance(value, int) or not 0 <= value <= 255
            for value in color_values
        ):
            color_r, color_g, color_b = 0, 0, 0

        return thickness, font_scale, transparency, (color_r, color_g, color_b)

class FullscreenCameraWindow(QWidget):
    def __init__(self, camera_id, parent=None):
        super().__init__(parent)
        self.camera_id = camera_id
        self.parent_zone = parent
        self.setWindowTitle(f"Camera {camera_id} - Fullscreen")
        self.setStyleSheet("background-color: black;")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)

        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.fullscreen_label = QLabel(
            f"Camera {camera_id} - Fullscreen Mode"
        )
        self.fullscreen_label.setAlignment(Qt.AlignCenter)
        self.fullscreen_label.setStyleSheet(
            "background-color: black; color: white; font-size: 24px;"
        )
        self.fullscreen_label.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding,
        )
        layout.addWidget(self.fullscreen_label)

    def update_frame(self, frame):
        if frame is None or frame.isNull():
            return
        pixmap = QPixmap.fromImage(frame).scaled(
            self.fullscreen_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.fullscreen_label.setPixmap(pixmap)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.close()

    def closeEvent(self, event):
        if (
            self.parent_zone is not None
            and self.parent_zone.fullscreen_window is self
        ):
            self.parent_zone.fullscreen_window = None
        super().closeEvent(event)
        

class FrameUpdateThread(QThread):
    frames_available = pyqtSignal()
    processing_error = pyqtSignal(str)

    def __init__(self, detector, parent=None):
        super().__init__(parent)
        self.detector = detector
        self._running = False
        self._active = threading.Event()
        self._frames_lock = threading.Lock()
        self._latest_frames = {}
        self._frame_notification_pending = False
        self._performance_logger = None
        self._performance_logging_unavailable = False
        self._metrics_started_at = time.perf_counter()
        self._metrics_cycles = 0
        self._metrics_process_seconds = 0.0
        self._metrics_inference_batches = 0
        self._metrics_inference_seconds = 0.0
        self._metrics_camera_frames = 0

    def _publish_frames(self, frames):
        converted_frames = {}
        for index, frame in enumerate(frames):
            if frame is None:
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            height, width, channels = rgb.shape
            converted_frames[index] = QImage(
                rgb.data,
                width,
                height,
                channels * width,
                QImage.Format_RGB888,
            ).copy()

        if not converted_frames:
            return

        with self._frames_lock:
            self._latest_frames.update(converted_frames)
            if self._frame_notification_pending:
                return
            self._frame_notification_pending = True
        self.frames_available.emit()

    def take_latest_frames(self):
        with self._frames_lock:
            frames = self._latest_frames
            self._latest_frames = {}
            self._frame_notification_pending = False
        return frames

    def _record_performance_metrics(self, cycle_seconds, frames):
        self._metrics_cycles += 1
        self._metrics_process_seconds += cycle_seconds
        camera_frames = sum(frame is not None for frame in frames or ())
        if camera_frames:
            self._metrics_inference_batches += 1
            self._metrics_inference_seconds += getattr(
                self.detector, "last_inference_seconds", 0.0
            )
            self._metrics_camera_frames += camera_frames

        now = time.perf_counter()
        window_seconds = now - self._metrics_started_at
        if window_seconds < 5.0:
            return

        if self._performance_logger is None and not self._performance_logging_unavailable:
            try:
                self._performance_logger = _create_performance_logger()
            except OSError:
                self._performance_logging_unavailable = True
                logging.exception("Could not create camera performance log")

        if self._performance_logger is not None:
            average_cycle_ms = (
                self._metrics_process_seconds / max(1, self._metrics_cycles) * 1000
            )
            average_inference_ms = (
                self._metrics_inference_seconds
                / max(1, self._metrics_inference_batches)
                * 1000
            )
            self._performance_logger.info(
                "stream cameras=%s device=%s imgsz=%s process_every_n=%s "
                "batch_fps=%.2f average_cycle_ms=%.1f average_inference_ms=%.1f "
                "output_camera_fps=%.2f",
                getattr(self.detector, "num_cams", "?"),
                getattr(self.detector, "device", "?"),
                getattr(self.detector, "inference_size", "?"),
                getattr(self.detector, "process_every_n", "?"),
                self._metrics_inference_batches / window_seconds,
                average_cycle_ms,
                average_inference_ms,
                self._metrics_camera_frames / window_seconds,
            )

        self._metrics_started_at = now
        self._metrics_cycles = 0
        self._metrics_process_seconds = 0.0
        self._metrics_inference_batches = 0
        self._metrics_inference_seconds = 0.0
        self._metrics_camera_frames = 0

    def set_active(self, active):
        if active:
            self._active.set()
        else:
            self._active.clear()

    def run(self):
        self._running = True

        while self._running and not self.isInterruptionRequested():
            if not self._active.wait(timeout=0.05):
                if self.detector is not None:
                    try:
                        self.detector._stop_video_recording()
                    except Exception as error:
                        logging.exception("Failed to stop violation recording")
                        self.processing_error.emit(str(error))
                        return
                continue
            if self.detector is None:
                self.msleep(50)
                continue

            cycle_started_at = time.perf_counter()
            try:
                frames = self.detector.process_once()
            except Exception as error:
                logging.exception("Camera detection failed")
                self.processing_error.emit(str(error))
                return
            self._record_performance_metrics(
                time.perf_counter() - cycle_started_at, frames
            )
            if frames and any(frame is not None for frame in frames):
                self._publish_frames(frames)
            else:
                self.msleep(5)

    def stop(self):
        if not self.isRunning():
            return
        self._running = False
        self.requestInterruption()
        self.wait()
        with self._frames_lock:
            self._latest_frames.clear()
            self._frame_notification_pending = False


class CameraReader(threading.Thread):
    """Thread per kamera yang selalu membaca frame terbaru."""

    def __init__(self, url, cam_id, active=True):
        super().__init__(daemon=True)
        self.url = url
        self.cam_id = cam_id
        self.queue = Queue(maxsize=1)
        self.cap = None
        self._stop_event = threading.Event()
        self._active_event = threading.Event()
        if active:
            self._active_event.set()
        self.is_file = os.path.isfile(url)
        self.target_interval = 1.0 / 30.0

    def run(self):
        while not self._stop_event.is_set():
            if not self._active_event.wait(timeout=0.05):
                continue
            if self.cap is None or not self.cap.isOpened():
                self.cap = cv2.VideoCapture(self.url)
                if self.cap and self.cap.isOpened():
                    if not self.is_file:
                        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    fps = self.cap.get(cv2.CAP_PROP_FPS)
                    if fps and fps > 0:
                        self.target_interval = 1.0 / fps
                else:
                    time.sleep(0.2)
                    continue

            tick = time.perf_counter()
            try:
                ret, frame = self.cap.read()
            except cv2.error:
                try:
                    self.cap.release()
                except Exception:
                    pass
                self.cap = None
                time.sleep(0.05)
                continue

            if not ret:
                if self.is_file:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                else:
                    time.sleep(0.01)
                continue

            if not self.queue.empty():
                try:
                    self.queue.get_nowait()
                except Empty:
                    pass
            self.queue.put(frame)

            if self.is_file:
                elapsed = time.perf_counter() - tick
                wait = self.target_interval - elapsed
                if wait > 0:
                    time.sleep(wait)

        if self.cap:
            self.cap.release()

    def get_fps(self):
        if self.cap and self.cap.isOpened():
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            return fps if fps and fps > 0 else 30.0
        return 30.0

    def get_resolution(self):
        if self.cap and self.cap.isOpened():
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            if width > 0 and height > 0:
                return width, height
        return None

    def stop(self):
        self._stop_event.set()
        self._active_event.set()

    def set_active(self, active):
        if active:
            self._active_event.set()
        else:
            self._active_event.clear()


class Streaming4CamDetection:
    def __init__(self, model_path, rtsp_urls, camera_ids=None, status_provider=None):
        cv2.setNumThreads(1)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.is_onnx = os.path.splitext(model_path)[1].lower() == ".onnx"
        if self.is_onnx:
            try:
                import onnxruntime
            except ImportError as error:
                raise ImportError("ONNX models require onnxruntime. Install onnxruntime or onnxruntime-gpu.") from error
            if self.device == "cuda" and "CUDAExecutionProvider" not in onnxruntime.get_available_providers():
                logging.warning("ONNX Runtime CUDA provider is unavailable; using CPU for ONNX inference.")
                self.device = "cpu"
            self.model = YOLO(model_path, task="detect")
        else:
            self.model = YOLO(model_path).to(self.device)
        self.rtsp_urls = rtsp_urls
        self.num_cams = len(rtsp_urls)
        self.camera_ids = list(camera_ids or range(1, self.num_cams + 1))
        self.status_provider = status_provider
        self._active = True
        self.process_every_n = 1
        self.frame_count = 0
        self._bar_flip_started_at = None
        self._zone_detections = {"zone_a": {}, "zone_b": {}}
        self._zone_detection_started_at = {}
        self._tb_output_flt_latched_zones = set()
        self._tb_output_flt_states = {}
        self._tb_output_flt_active_episodes = set()
        self._tb_output_flt_zone_updated_episodes = set()
        self._tb_output_flt_reset_lock = threading.Lock()
        self._tb_output_flt_pending_resets = set()
        self._warning_requested = False
        self._warning_sound = None
        self._warning_channel = None
        self._threshold_config_mtime = None
        self._reload_detection_thresholds()
        self._violation_sessions = {}
        self._active_recordings = []
        self._evidence_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="violation-db")
        self._email_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="violation-email")
        self._compression_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="violation-video")
        self.db_connection = BackConnectionDatabase()  # used only for queries; thread not started
        history_config_path = os.path.join(
            PROJECT_ROOT, "configs", "config_directory_history.json"
        )
        self._history_root = self._load_path_save_history(history_config_path)
        self._history_image_root = os.path.join(self._history_root, "images")
        self._history_video_root = os.path.join(self._history_root, "videos")
        self._prepare_history_directories()
        self.readers = []
        self.source_fps = 30.0
        self.frame_budget = 1.0 / self.source_fps
        self._source_fps_initialized = False
        self.inference_size = 640
        self.last_inference_seconds = 0.0

        # self.status_forklift = True
        # self.moxa_forklift = False
        self.loaded_coordinates = self._load_camera_coordinates_config()

    def _load_detection_thresholds(self):
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
        defaults = (0.5, 0.5)
        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                config = json.load(config_file)
        except FileNotFoundError:
            logging.warning("Detection threshold config not found; using defaults.")
            return defaults
        except (OSError, json.JSONDecodeError):
            logging.exception("Failed to load detection thresholds; using defaults.")
            return defaults

        if not isinstance(config, dict):
            logging.error("Detection threshold config must be a JSON object; using defaults.")
            return defaults

        thresholds = []
        for key, default in zip(
            ("confidence_threshold", "iou_threshold"), defaults
        ):
            value = config.get(key, default)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0.0 <= value <= 1.0
            ):
                logging.warning(
                    "Invalid %s in detection threshold config; using %.2f.",
                    key,
                    default,
                )
                value = default
            thresholds.append(float(value))
        return tuple(thresholds)

    def _reload_detection_thresholds(self):
        self.confidence_threshold, self.iou_threshold = self._load_detection_thresholds()
        _, self.delay_violation_after = _load_safety_delay_settings()
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
        try:
            self._threshold_config_mtime = os.path.getmtime(config_path)
        except OSError:
            self._threshold_config_mtime = None

    def _refresh_detection_thresholds(self):
        config_path = os.path.join(PROJECT_ROOT, "configs", "config_thickness.json")
        try:
            config_mtime = os.path.getmtime(config_path)
        except OSError:
            config_mtime = None
        if config_mtime != getattr(self, "_threshold_config_mtime", None):
            self._reload_detection_thresholds()

    def _prepare_history_directories(self):
        for camera_id in range(1, 9):
            os.makedirs(
                os.path.join(self._history_image_root, f"CAM-{camera_id}"),
                exist_ok=True,
            )
            os.makedirs(
                os.path.join(self._history_video_root, f"CAM-{camera_id}"),
                exist_ok=True,
            )

    def load_config(self, config_path, camera_ids=None):
        coordinates_need_reload = not self.camera_ids
        if not os.path.isfile(config_path):
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Config file {config_path} does not exist.")
            return False

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to read {config_path}: {e}")
            return False

        camera_items = []
        if isinstance(data, list):
            camera_items = [
                (index, url.strip())
                for index, url in enumerate(data, start=1)
                if isinstance(url, str) and url.strip()
            ]
        elif isinstance(data, dict):
            if isinstance(data.get("rtsp_urls"), list):
                camera_items = [
                    (index, url.strip())
                    for index, url in enumerate(data["rtsp_urls"], start=1)
                    if isinstance(url, str) and url.strip()
                ]
            elif isinstance(data.get("cameras"), list):
                for index, cam in enumerate(data["cameras"], start=1):
                    if isinstance(cam, str) and cam.strip():
                        camera_items.append((index, cam.strip()))
                    elif isinstance(cam, dict):
                        url = cam.get("url") or cam.get("rtsp")
                        if isinstance(url, str) and url.strip():
                            camera_items.append((index, url.strip()))
            else:
                for key, value in data.items():
                    if not isinstance(value, str):
                        continue
                    key_text = str(key).strip().lower()
                    if key_text.startswith("camera_") and value.strip():
                        try:
                            idx = int(key_text.split("_", 1)[1])
                        except (ValueError, IndexError):
                            continue
                        camera_items.append((idx, value.strip()))

        camera_items.sort(key=lambda item: item[0])
        selected_camera_ids = set(camera_ids or self.camera_ids or ())
        if selected_camera_ids:
            camera_items = [
                (camera_id, url)
                for camera_id, url in camera_items
                if camera_id in selected_camera_ids
            ]

        new_urls = [url for _, url in camera_items]
        if not new_urls:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"No valid camera URLs found for cameras {sorted(selected_camera_ids)} "
                f"in {config_path}."
            )
            return False

        self.camera_ids = [camera_id for camera_id, _ in camera_items]
        self.rtsp_urls = [
            url
            if os.path.isabs(url) or "://" in url
            else os.path.join(PROJECT_ROOT, url)
            for url in new_urls
        ]
        self.num_cams = len(new_urls)
        if coordinates_need_reload:
            self.loaded_coordinates = self._load_camera_coordinates_config()
        print(
            f"{GetTimestampColor.get_colored_timestamp('INFO')} "
            f"Loaded cameras {self.camera_ids} from config."
        )
        return True

    def start(self):
        self.readers = [
            CameraReader(url, camera_id, active=self._active)
            for url, camera_id in zip(self.rtsp_urls, self.camera_ids)
        ]
        for r in self.readers:
            r.start()

        time.sleep(1.0)
        self.source_fps = self.readers[0].get_fps() if self.readers else 30.0
        self.frame_budget = 1.0 / max(1.0, self.source_fps)
        self._source_fps_initialized = bool(self.readers and self._active)

        source_resolution = self.readers[0].get_resolution() if self.readers else None
        print(
            f"{GetTimestampColor.get_colored_timestamp('INFO')} Device: {self.device} | "
            f"Source FPS: {self.source_fps:.1f} | Cameras: {self.num_cams}"
        )
        if source_resolution:
            print(
                f"{GetTimestampColor.get_colored_timestamp('INFO')} Source Resolution: "
                f"{source_resolution[0]}x{source_resolution[1]}"
            )
        print(
            f"{GetTimestampColor.get_colored_timestamp('INFO')} Inference Image Size: "
            f"{self.inference_size}"
        )

    def get_display_interval_ms(self):
        return max(1, int(1000 / max(1.0, self.source_fps)))

    def set_active(self, active):
        self._active = active
        for reader in self.readers:
            reader.set_active(active)

    def _is_seatbelt_flt_A_delay_active(self):
        return (
            self.status_provider is not None
            and time.monotonic() < self.status_provider._seatbelt_flt_A_yellow_until
        )

    def _is_seatbelt_flt_B_delay_active(self):
        return (
            self.status_provider is not None
            and time.monotonic() < self.status_provider._seatbelt_flt_B_yellow_until
        )

    def _get_seatbelt_zone_color(self, forklift, delay_active):
        if delay_active:
            return (0, 248, 255)
        if self.status_provider is None:
            return (0, 165, 255)

        seatbelt_active = getattr(
            self.status_provider, f"back_status_seatbelt_flt_{forklift}"
        )
        connection_active = getattr(
            self.status_provider, f"back_status_conn_moxa_flt_{forklift}"
        )
        if seatbelt_active and connection_active:
            return (0, 0, 255)
        if not seatbelt_active and connection_active:
            return (102, 187, 106)
        if not seatbelt_active and not connection_active:
            return (0, 165, 255)
        return (102, 187, 106)

    def process_once(self):
        detection_time = time.monotonic()
        refresh_delay_settings = getattr(
            self.status_provider, "_refresh_delay_settings", None
        )
        if callable(refresh_delay_settings):
            refresh_delay_settings()

        raw_frames = [None] * self.num_cams
        valid_indices = []
        for i, r in enumerate(self.readers):
            latest = None
            while True:
                try:
                    latest = r.queue.get_nowait()
                except Empty:
                    break
            if latest is not None:
                raw_frames[i] = latest
                valid_indices.append(i)

        if self.num_cams == 0:
            return []

        if valid_indices and not self._source_fps_initialized:
            self.source_fps = self.readers[valid_indices[0]].get_fps()
            self.frame_budget = 1.0 / max(1.0, self.source_fps)
            self._source_fps_initialized = True

        valid_frames = [raw_frames[i] for i in valid_indices]
        updated_frames = [None] * self.num_cams

        self.process_every_n = 1
        frames_by_camera = {}
        zone_ready = {
            "zone_a": (
                self.status_provider.back_status_seatbelt_flt_A
                and self.status_provider.back_status_conn_moxa_flt_A
                and not self._is_seatbelt_flt_A_delay_active()
            ),
            "zone_b": (
                self.status_provider.back_status_seatbelt_flt_B
                and self.status_provider.back_status_conn_moxa_flt_B
                and not self._is_seatbelt_flt_B_delay_active()
            ),
        }
        active_zones = self._get_active_zone_detections(zone_ready, detection_time)
        self._reset_inactive_zone_timers(active_zones)
        if valid_frames:
            results = self._predict_frames(valid_frames)
            detection_time = time.monotonic()
            active_zones = self._get_active_zone_detections(zone_ready, detection_time)
            self._reset_inactive_zone_timers(active_zones)
            for cam_i, result in zip(valid_indices, results):
                camera_id = self.camera_ids[cam_i]
                for zone in ("zone_a", "zone_b"):
                    if zone_ready[zone]:
                        polygon = self._get_restricted_polygon(cam_i, zone)
                        if polygon is not None:
                            forklift_count, person = self.detection_on_zone(
                                [result], polygon
                            )
                            self._zone_detections[zone][camera_id] = (
                                detection_time,
                                forklift_count,
                                person,
                            )

            active_zones = self._get_active_zone_detections(zone_ready, detection_time)
            violations = self._get_confirmed_zone_violations(active_zones, detection_time)
            bar_colors = self._get_status_bar_colors(violations)
            for cam_i, result in zip(valid_indices, results):
                camera_id = self.camera_ids[cam_i]
                # Gunakan frame asli, bukan result.plot() untuk menghindari bounding box bawaan
                raw_frame = raw_frames[cam_i].copy()

                # custom draw bounding box
                annotated_frame = self.draw_custom_box(
                    raw_frame, result.boxes, result.names, cam_i
                )
                
                # Tambahkan timestamp di pojok kanan atas
                annotated_frame = self.draw_datetime_on_frame(annotated_frame)
                
                annotated_frame = self.draw_camera_index_on_frame(annotated_frame, cam_i)
                
                # Tambahkan status bar di bagian bawah frame
                annotated_frame = self._draw_status_bar(
                    annotated_frame, bar_colors[self.camera_ids[cam_i]]
                )
                
                # Tambahkan koordinat setiap kamera dari config/config_camera.json
                updated_frames[cam_i] = self._draw_camera_coordinates_on_frame(annotated_frame, cam_i)
                frames_by_camera[camera_id] = updated_frames[cam_i]
            
        else:
            violations = self._get_confirmed_zone_violations(active_zones, detection_time)
        warning_zones = self._get_warning_zone_violations(active_zones, detection_time)
        active_outputs = self._get_forklift_output_zones(warning_zones, zone_ready)
        confirmed_outputs = self._get_forklift_output_zones(violations, zone_ready)
        self._update_tb_output_flt_a_m(active_outputs, confirmed_outputs)
        self._update_tb_output_flt_b_m(active_outputs, confirmed_outputs)
        self._update_zone_violations(violations, frames_by_camera, detection_time)

        self.frame_count += 1

        return updated_frames

    def _predict_frames(self, frames):
        self._refresh_detection_thresholds()
        conf_predict = 0.25
        options = {
            "imgsz": self.inference_size,
            "conf": conf_predict,
            "iou": getattr(self, "iou_threshold", 0.5),
            "device": 0 if self.device == "cuda" else self.device,
            "verbose": False,
            "stream": False,
        }
        inference_started = time.perf_counter()
        try:
            if self.is_onnx:
                results = []
                for frame in frames:
                    frame_results = self.model.predict(source=frame, **options)
                    if len(frame_results) != 1:
                        raise RuntimeError(
                            "ONNX inference did not return one result per camera frame."
                        )
                    results.append(frame_results[0])
            else:
                results = self.model.predict(
                    source=frames,
                    quantize=16 if self.device == "cuda" else None,
                    **options,
                )
            if len(results) != len(frames):
                raise RuntimeError(
                    "Model inference returned an unexpected number of camera results."
                )
            return results
        finally:
            self.last_inference_seconds = time.perf_counter() - inference_started

    def stop(self):
        self._stop_video_recording()
        self._stop_forklift_warning()
        for r in self.readers:
            r.stop()
        for r in self.readers:
            r.join(timeout=1.0)
        self._compression_executor.shutdown(wait=True)
        self._evidence_executor.shutdown(wait=True)
        self._email_executor.shutdown(wait=True)

    # Draw Custom Bounding Box - Modern Design
    def draw_custom_box(self, img, boxes, names, camera_index):
        """
        Menggambar bounding box kustom dengan desain modern.
    
        Args:
            img: Frame gambar untuk digambar
            boxes: Detected boxes dari YOLO
            names: Dictionary nama kelas
    
        Returns:
            img: Frame dengan bounding box yang digambar
        """
        for box in boxes:
            coords = self._get_box_coordinates(box)
            class_info = self._get_class_info(box, names)
            zone = self._get_seatbelt_zone_for_box(camera_index, coords)
    
            self._draw_transparent_background(img, coords, zone)
            header_bounds = self._draw_header(img, coords, class_info, zone)
            self._draw_dashed_borders(img, coords, header_bounds)

        return img

    def _get_box_coordinates(self, box):
        """Ekstrak koordinat bounding box."""
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        return {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2}

    def _get_class_info(self, box, names, probs=None):
            """Ekstrak informasi kelas dan confidence."""
            class_id = int(box.cls[0])
            cls_name = names[class_id] if class_id < len(names) else f"Class {class_id}"
            # Ambil confidence langsung dari box, bukan dari probs
            conf = float(box.conf[0])
        
            return {'id': class_id, 'name': cls_name, 'confidence': conf}

    def _get_seatbelt_zone_for_box(self, camera_index, coords):
        center = (
            (coords["x1"] + coords["x2"]) / 2,
            (coords["y1"] + coords["y2"]) / 2,
        )
        zone_distances = []
        for zone in ("zone_a", "zone_b"):
            polygon = self._get_restricted_polygon(camera_index, zone)
            if polygon is not None:
                distance = cv2.pointPolygonTest(
                    polygon.reshape((-1, 1, 2)), center, True
                )
                zone_distances.append((distance, zone))

        if zone_distances:
            return max(zone_distances, key=lambda item: item[0])[1]

        camera_id = self.camera_ids[camera_index]
        return "zone_b" if camera_id in (5, 6) else "zone_a"

    def _get_seatbelt_status_color(self, zone):
        if zone == "zone_a":
            delay_active = self._is_seatbelt_flt_A_delay_active()
            seatbelt_active = self.status_provider.back_status_seatbelt_flt_A
            connected = self.status_provider.back_status_conn_moxa_flt_A
        elif zone == "zone_b":
            delay_active = self._is_seatbelt_flt_B_delay_active()
            seatbelt_active = self.status_provider.back_status_seatbelt_flt_B
            connected = self.status_provider.back_status_conn_moxa_flt_B
        else:
            raise ValueError(f"Unsupported seatbelt zone: {zone}")

        if delay_active:
            return (0, 248, 255)
        if not connected:
            return (0, 165, 255)
        return (102, 187, 106) if seatbelt_active else (0, 0, 255)

    def _draw_transparent_background(self, img, coords, zone):
        """Gambar background transparan berdasarkan status forklift."""
        bg_color = self._get_seatbelt_status_color(zone)
        overlay = img.copy()
        cv2.rectangle(
            overlay, 
            (coords['x1'], coords['y1']), 
            (coords['x2'], coords['y2']), 
            bg_color, 
            -1
        )
        
        # Terapkan transparansi (Opacity 25%)
        cv2.addWeighted(overlay, 0.25, img, 0.75, 0, img)

    def _draw_header(self, img, coords, class_info, zone):
        """Gambar header dengan label dan return bounds header."""
        BG_HEADER = self._get_seatbelt_status_color(zone)
        BG_TEXT = (0, 0, 0) if BG_HEADER == (0, 248, 255) else (255, 255, 255)
        font_scale = 1
        font_thickness = 1
        font_face = cv2.FONT_HERSHEY_SIMPLEX
    
        # Format teks dan tambahkan padding
        text_str = f"{class_info['name'].upper()} {class_info['confidence']:.0%}"
        (tw, th), _ = cv2.getTextSize(text_str, font_face, font_scale, int(round(font_thickness)))
        padding = 10
    
        # Hitung dimensi header berdasarkan ukuran teks + padding
        header_w = tw + (padding * 2)
        header_h = th + padding
        header_y1 = max(coords['y1'], 0)
        header_x1 = coords['x1']
        header_x2 = min(header_x1 + header_w, img.shape[1])
    
        # Draw header rectangle
        cv2.rectangle(img, (header_x1, header_y1), 
                        (header_x2, header_y1 + header_h), BG_HEADER, cv2.FILLED)
    
        # Gambar teks di dalam header
        text_x = header_x1 + padding
        text_y = header_y1 + th + (padding // 2)
        cv2.putText(img, text_str, (text_x, text_y), 
                    font_face, font_scale, BG_TEXT, int(round(font_thickness)))
    
        return {'y1': header_y1, 'y2': header_y1 + header_h}

    def _draw_dashed_borders(self, img, coords, header_bounds):
        """Gambar garis putus-putus untuk border."""
        WHITE = (255, 255, 255)
        dash_length = 12
        space_length = 12
    
        # Bottom border
        for x in range(coords['x1'], coords['x2'], dash_length + space_length):
            x_end = min(x + dash_length, coords['x2'])
            cv2.line(img, (x, coords['y2']), (x_end, coords['y2']), WHITE, 1)
    
        # Left border (dari bawah header ke y2)
        for y in range(header_bounds['y2'], coords['y2'], dash_length + space_length):
            y_end = min(y + dash_length, coords['y2'])
            cv2.line(img, (coords['x1'], y), (coords['x1'], y_end), WHITE, 1)
    
        # Right border (dari bawah header ke y2)
        for y in range(header_bounds['y2'], coords['y2'], dash_length + space_length):
            y_end = min(y + dash_length, coords['y2'])
            cv2.line(img, (coords['x2'], y), (coords['x2'], y_end), WHITE, 1)
            
    def draw_datetime_on_frame(self, frame):
        """Gambar timestamp di pojok kanan atas frame dengan format lengkap."""
        from datetime import datetime


        # Format: Friday, 31 July, 2026 15:41:42
        now = datetime.now()
        timestamp = now.strftime("%A, %d %B, %Y %H:%M:%S")
    
        # Font settings
        font_face = cv2.FONT_HERSHEY_SIMPLEX
        font_thickness, font_scale, alpha, (color_r, color_g, color_b) = (
            self.status_provider._load_datetime_thickness_and_font_size()
        )
    
        # Ukuran teks
        (text_w, text_h), _ = cv2.getTextSize(
            timestamp, font_face, font_scale, font_thickness
        )
    
        # Posisi di pojok kanan atas dengan margin
        margin = 25
        padding = 10
    
        # Koordinat background
        bg_x1 = frame.shape[1] - text_w - (padding * 2) - margin
        bg_y1 = margin
        bg_x2 = frame.shape[1] - margin
        bg_y2 = margin + text_h + (padding * 2)
    
        # Warna
        BG_COLOR = (color_b, color_g, color_r)
        TEXT_COLOR = (255, 255, 255)  # White text
    
        # Background semi-transparent
        overlay = frame.copy()
        cv2.rectangle(overlay, (bg_x1, bg_y1), (bg_x2, bg_y2), BG_COLOR, cv2.FILLED)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
    
        # Text dengan shadow untuk readability
        text_x = bg_x1 + padding
        text_y = bg_y1 + padding + text_h
        cv2.putText(frame, timestamp, (text_x, text_y),
                    font_face, font_scale, TEXT_COLOR, font_thickness)
        return frame
    
    def draw_camera_index_on_frame(self, frame, cam_i):
        """Gambar nomor kamera di pojok kiri atas frame."""
        camera_id = self.camera_ids[cam_i]
        label = f"CAM-{camera_id}"
    
        # Font settings
        font_face = cv2.FONT_HERSHEY_SIMPLEX
        font_thickness, font_scale, alpha, (color_r, color_g, color_b) = (
            self.status_provider._load_datetime_thickness_and_font_size()
        )
    
        # Ukuran teks
        (text_w, text_h), _ = cv2.getTextSize(
            label, font_face, font_scale, font_thickness
        )
    
        # Posisi di pojok kiri atas dengan margin
        margin = 25
        padding = 10
    
        # Koordinat background
        bg_x1 = margin
        bg_y1 = margin
        bg_x2 = margin + text_w + (padding * 2)
        bg_y2 = margin + text_h + (padding * 2)
    
        # Warna
        BG_COLOR = (color_b, color_g, color_r)
        TEXT_COLOR = (255, 255, 255)  # White text
    
        # Background semi-transparent
        overlay = frame.copy()
        cv2.rectangle(overlay, (bg_x1, bg_y1), (bg_x2, bg_y2), BG_COLOR, cv2.FILLED)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
    
        # Text dengan shadow untuk readability
        text_x = bg_x1 + padding
        text_y = bg_y1 + padding + text_h
        cv2.putText(frame, label, (text_x, text_y),
                    font_face, font_scale, TEXT_COLOR, font_thickness)
    
        return frame
    
    # Draw status bar at bottom of frame (type: ignore is for the previous error, it can be removed if not needed)
    # DRAW STATUS BAR ON FRAME BASED ON CURRENT STATUS
    def _draw_status_bar(self, frame, bar_color):
        """Draw status bar at bottom of frame"""
        try:
            # # Tentukan warna berdasarkan status (Format BGR OpenCV)
            # if self._is_seatbelt_flt_A_delay_active():
            #     bar_color = (0, 248, 255)  # YELLOW
            # elif self._last_cross_camera_violation:
            #     bar_color = (0, 0, 255)  # RED
            # elif self.status_provider.back_status_seatbelt_flt_A and self.status_provider.back_status_conn_moxa_flt_A:
            #     bar_color = (102, 187, 106) # GREEN
            # elif (
            #     not self.status_provider.back_status_seatbelt_flt_A
            #     and self.status_provider.back_status_conn_moxa_flt_A
            # ):
            #     bar_color = (0, 0, 255) # RED
            # elif self.status_provider.back_status_seatbelt_flt_A and not self.status_provider.back_status_conn_moxa_flt_A:
            #     bar_color = (0, 165, 255) # ORANGE
            # elif not self.status_provider.back_status_seatbelt_flt_A and not self.status_provider.back_status_conn_moxa_flt_A:
            #     bar_color = (0, 165, 255) # ORANGE

            alpha = 0.7  # Tingkat transparansi (0.0 = full transparan, 1.0 = solid)
            bar_height = 20
            frame_height, frame_width, _ = frame.shape
            
            # Buat overlay untuk status bar transparan
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, frame_height - bar_height), (frame_width, frame_height), bar_color, -1)
            
            # Gabungkan overlay dengan frame utama
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        except Exception:
            pass
        return frame
    
    def _get_status_bar_colors(self, active_zones):
        affected = {
            camera_id
            for detections in active_zones.values()
            for camera_id, (_, forklift_count, person) in detections.items()
            if forklift_count or person
        }
        zone_connected = self.status_provider.back_status_conn_moxa_zone
        forklift_a_connected = self.status_provider.back_status_conn_moxa_flt_A
        forklift_b_connected = self.status_provider.back_status_conn_moxa_flt_B
        disconnected = set()
        if not zone_connected:
            disconnected.update(self.camera_ids)
        else:
            for camera_index, camera_id in enumerate(self.camera_ids):
                zone_a_configured = (
                    self._get_restricted_polygon(camera_index, "zone_a") is not None
                )
                zone_b_configured = (
                    self._get_restricted_polygon(camera_index, "zone_b") is not None
                )
                if (
                    zone_a_configured and not forklift_a_connected
                ) or (
                    zone_b_configured and not forklift_b_connected
                ):
                    disconnected.add(camera_id)
        if disconnected:
            now = time.monotonic()
            if self._bar_flip_started_at is None:
                self._bar_flip_started_at = now
            flip_color = (0, 0, 255) if int(now - self._bar_flip_started_at) % 2 == 0 else (0, 165, 255)
        else:
            self._bar_flip_started_at = None
            flip_color = (102, 187, 106)
        return {
            camera_id: (
                (0, 0, 255) if camera_id in affected
                else flip_color if camera_id in disconnected
                else (102, 187, 106)
            )
            for camera_id in self.camera_ids
        }

    def _load_path_save_history(self, config_path):
        """Load the history root from the directory-history configuration."""
        default_path = os.path.join(PROJECT_ROOT, "history")
        if not os.path.isfile(config_path):
            print(
                f"{GetTimestampColor.get_colored_timestamp('WARNING')} "
                f"Config file {config_path} does not exist. Using default path."
            )
            return default_path

        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                data = json.load(config_file)
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")
            history_path = data.get("directory_history")
            if not isinstance(history_path, str) or not history_path.strip():
                raise ValueError("Missing 'directory_history' path")

            history_path = os.path.expandvars(history_path.strip())
            if not os.path.isabs(history_path):
                history_path = os.path.join(PROJECT_ROOT, history_path)
            return os.path.normpath(history_path)
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Failed to read {config_path}: {e}. Using default path."
            )
            return default_path

    def _load_camera_coordinates_config(self, config_path="configs/config_coordinates.json"):
        """Load Zone A and Zone B coordinates indexed by camera ID."""
        empty_coordinates = np.empty((0, 2), dtype=np.int32)
        default_zone_a = [
            np.array([[]], np.int32),
            np.array([[16, 1412], [8, 1412], [8, 836], [1308, 224], [2240, 396], [2476, 1432], [1132, 1428]], np.int32),
            np.array([[416, 1424], [716, 388], [1620, 352], [2536, 944], [2552, 1420], [1476, 1428], [416, 1416]], np.int32),
            np.array([[24, 1412], [20, 1412], [4, 868], [1208, 268], [2056, 296], [2484, 1404], [1220, 1420]], np.int32),
        ]
        default_zone_a.extend(
            empty_coordinates.copy() for _ in range(8 - len(default_zone_a))
        )

        # Resolve relative paths from the project root, not from the process CWD.
        resolved_config_path = (
            config_path
            if os.path.isabs(config_path)
            else os.path.join(PROJECT_ROOT, config_path)
        )

        if not os.path.isfile(resolved_config_path):
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Config file {resolved_config_path} does not exist. Using default coordinates."
            )
            return {
                "zone_a": default_zone_a,
                "zone_b": [empty_coordinates.copy() for _ in range(8)],
            }
        
        try:
            with open(resolved_config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object")
                zone_data = {
                    "zone_a": data.get(
                        "coordinates_zone_a", data.get("coordinates", {})
                    ),
                    "zone_b": data.get("coordinates_zone_b", {}),
                }
                loaded_coordinates = {}
                for zone, camera_coordinates in zone_data.items():
                    if not isinstance(camera_coordinates, dict):
                        raise ValueError(
                            f"'{zone.replace('_', ' ')}' must be a JSON object"
                        )

                    coordinates = [
                        empty_coordinates.copy() for _ in range(8)
                    ]
                    for camera_id in self.camera_ids:
                        if not 1 <= camera_id <= len(coordinates):
                            continue
                        camera_name = f"CAM-{camera_id:02d}"
                        raw_coordinates = camera_coordinates.get(camera_name)
                        if not isinstance(raw_coordinates, list) or not raw_coordinates:
                            continue

                        try:
                            points = np.asarray(raw_coordinates, dtype=np.int32)
                            if points.ndim != 2 or points.shape[1] != 2:
                                raise ValueError(
                                    "coordinates must be an array of [x, y] pairs"
                                )
                            coordinates[camera_id - 1] = points
                        except (TypeError, ValueError) as error:
                            print(
                                f"{GetTimestampColor.get_colored_timestamp('WARNING')} "
                                f"Invalid {zone.replace('_', ' ')} coordinates for "
                                f"{camera_name}: {error}"
                            )
                    loaded_coordinates[zone] = coordinates
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Failed to read {resolved_config_path}: {e}. No coordinates will be drawn."
            )
            return {
                "zone_a": [empty_coordinates.copy() for _ in range(8)],
                "zone_b": [empty_coordinates.copy() for _ in range(8)],
            }

        print(
            f"{GetTimestampColor.get_colored_timestamp('INFO')} "
            f"Loaded camera coordinates from {resolved_config_path}"
        )
        return loaded_coordinates

    def _draw_camera_coordinates_on_frame(self, frame, camera_index):
        """Draw both configured zone outlines on a camera frame."""
        if not self.loaded_coordinates or camera_index >= len(self.camera_ids):
            # If no coordinates are loaded or index is out of bounds, return original frame
            return frame

        coordinate_index = self.camera_ids[camera_index] - 1
        if coordinate_index < 0:
            return frame

        zone_a_coordinates = self.loaded_coordinates.get("zone_a", [])
        zone_b_coordinates = self.loaded_coordinates.get("zone_b", [])
        if coordinate_index < len(zone_a_coordinates):
            zone_a = zone_a_coordinates[coordinate_index]
            if zone_a.ndim == 2 and zone_a.shape[0] >= 2 and zone_a.shape[1] == 2:
                zone_a_color = self._get_seatbelt_zone_color(
                    "A", self._is_seatbelt_flt_A_delay_active()
                )
                cv2.polylines(frame, [zone_a], True, zone_a_color, 2)

        if coordinate_index < len(zone_b_coordinates):
            zone_b = zone_b_coordinates[coordinate_index]
            if zone_b.ndim == 2 and zone_b.shape[0] >= 2 and zone_b.shape[1] == 2:
                zone_b_color = self._get_seatbelt_zone_color(
                    "B", self._is_seatbelt_flt_B_delay_active()
                )
                cv2.polylines(frame, [zone_b], True, zone_b_color, 2)
        return frame
    
    
    # CASE VIOLATION DETECTION
    def _get_restricted_polygon(self, camera_index, zone="zone_a"):
        if camera_index < 0 or camera_index >= len(self.camera_ids):
            return None

        coordinate_index = self.camera_ids[camera_index] - 1
        if coordinate_index < 0:
            return None

        zone_coordinates = self.loaded_coordinates.get(zone, [])
        if coordinate_index >= len(zone_coordinates):
            return None

        coordinates = zone_coordinates[coordinate_index]
        if coordinates.ndim != 2 or coordinates.shape[0] < 3 or coordinates.shape[1] != 2:
            return None

        return coordinates.astype(np.float32)

    def detection_on_zone(self, results, polygon_points):
        """Count forklifts and detect people inside one restricted polygon."""
        forklift_count_in_zone = 0
        person_in_zone = False

        if not results or polygon_points is None:
            return forklift_count_in_zone, person_in_zone

        for result in results:
            if not hasattr(result, "boxes"):
                continue

            for box in result.boxes:
                confidence = float(box.conf[0])
                if confidence < getattr(self, "confidence_threshold", 0.5):
                    continue 

                class_id = int(box.cls[0])
                if isinstance(result.names, dict):
                    class_name = result.names.get(class_id, "")
                else:
                    class_name = result.names[class_id]
                class_name = str(class_name).strip().lower()

                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detection_feet = ((x1 + x2) / 2.0, float(y2))
                inside = cv2.pointPolygonTest(
                    polygon_points,
                    detection_feet,
                    False,
                ) >= 0
                if not inside:
                    continue

                if class_name in ("forklift", "fork lift"):
                    forklift_count_in_zone += 1
                elif class_name in ("person", "human"):
                    person_in_zone = True

        return forklift_count_in_zone, person_in_zone
    
    def _get_active_zone_detections(self, zone_ready, now):
        active_zones = {}
        forklift_to_forklift_ready = (
            zone_ready.get("zone_a", False)
            and zone_ready.get("zone_b", False)
        )
        for zone, detections in self._zone_detections.items():
            if not zone_ready[zone]:
                detections.clear()
            else:
                for camera_id, (seen_at, _, _) in list(detections.items()):
                    if now - seen_at >= 1.0:
                        del detections[camera_id]

            forklift_and_person, multiple_forklifts_in_camera = (
                self._get_zone_violation_types(detections, forklift_to_forklift_ready)
            )
            if forklift_and_person or multiple_forklifts_in_camera:
                active_zones[zone] = detections
        return active_zones

    @staticmethod
    def _get_zone_violation_types(detections, forklift_to_forklift_ready):
        forklift_and_person = (
            any(forklift_count for _, forklift_count, _ in detections.values())
            and any(person for _, _, person in detections.values())
        )
        multiple_forklifts = forklift_to_forklift_ready and any(
            forklift_count > 1 for _, forklift_count, _ in detections.values()
        )
        return forklift_and_person, multiple_forklifts

    def _get_forklift_output_zones(self, zones, zone_ready):
        outputs = {}
        forklift_to_forklift_ready = (
            zone_ready.get("zone_a", False) and zone_ready.get("zone_b", False)
        )
        for zone, detections in zones.items():
            forklift_and_person, multiple_forklifts = self._get_zone_violation_types(
                detections, forklift_to_forklift_ready
            )
            if forklift_and_person:
                outputs[zone] = detections
            if multiple_forklifts:
                opposite_zone = "zone_b" if zone == "zone_a" else "zone_a"
                outputs[opposite_zone] = detections
        return outputs

    def _reset_inactive_zone_timers(self, active_zones):
        for zone in self._zone_detections:
            if zone not in active_zones:
                self._zone_detection_started_at.pop(zone, None)

    def _get_confirmed_zone_violations(self, active_zones, now):
        self._reset_inactive_zone_timers(active_zones)
        violations = {}
        for zone, detections in active_zones.items():
            started_at = self._zone_detection_started_at.setdefault(zone, now)
            elapsed = now - started_at
            if elapsed >= getattr(
                self, "delay_violation_after", DEFAULT_VIOLATION_DELAY_SECONDS
            ):
                violations[zone] = detections

        warning_zones = self._get_warning_zone_violations(active_zones, now)
        if warning_zones and not self._warning_requested:
            self._warning_requested = True
            self._play_forklift_warning()
        elif not warning_zones and self._warning_requested:
            self._warning_requested = False
        elif warning_zones and self._warning_channel is not None:
            try:
                if (
                    not self._warning_channel.get_busy()
                    or self._warning_channel.get_sound() is not self._warning_sound
                ):
                    self._play_forklift_warning()
            except pygame.error as error:
                logging.error("Failed to check forklift warning playback: %s", error)
                self._warning_channel = None
        return violations

    def _get_warning_zone_violations(self, active_zones, now):
        return {
            zone: detections
            for zone, detections in active_zones.items()
            if now - self._zone_detection_started_at[zone] >= FORKLIFT_WARNING_DELAY_SECONDS
        }

    # UPDATE TB_OUTPUT_FLT_A_M (ROTARY FLT A), CONNECT TO BACK_STATUS_SIGNALS.update_signal_rotary_flt_A
    def _update_tb_output_flt_a_m(self, active_zones, confirmed_violations):
        """Set FLT A output during violations and latch after confirmation."""
        self._update_tb_output_flt_m(
            "zone_a",
            active_zones,
            confirmed_violations,
            "set_tb_output_flt_a_m",
            "set_rotary_violation_zone_a",
        )

    # UPDATE TB_OUTPUT_FLT_B_M (ROTARY FLT B), CONNECT TO BACK_STATUS_SIGNALS.update_signal_rotary_flt_B
    def _update_tb_output_flt_b_m(self, active_zones, confirmed_violations):
        """Set FLT B output during violations and latch after confirmation."""
        self._update_tb_output_flt_m(
            "zone_b",
            active_zones,
            confirmed_violations,
            "set_tb_output_flt_b_m",
            "set_rotary_violation_zone_b",
        )

    def _update_tb_output_flt_m(
        self,
        zone,
        active_zones,
        confirmed_violations,
        setter_name,
        violation_zone_setter_name,
    ):
        latched_zones = getattr(self, "_tb_output_flt_latched_zones", set())
        output_states = getattr(self, "_tb_output_flt_states", {})
        active_episodes = getattr(self, "_tb_output_flt_active_episodes", set())
        zone_updated_episodes = getattr(
            self, "_tb_output_flt_zone_updated_episodes", set()
        )
        self._tb_output_flt_latched_zones = latched_zones
        self._tb_output_flt_states = output_states
        self._tb_output_flt_active_episodes = active_episodes
        self._tb_output_flt_zone_updated_episodes = zone_updated_episodes

        with self._tb_output_flt_reset_lock:
            reset_requested = zone in self._tb_output_flt_pending_resets
            self._tb_output_flt_pending_resets.discard(zone)
        if reset_requested:
            latched_zones.discard(zone)
            output_states[zone] = False
            zone_updated_episodes.discard(zone)

        active_now = zone in active_zones
        new_episode = active_now and zone not in active_episodes
        if active_now:
            active_episodes.add(zone)
        else:
            active_episodes.discard(zone)
            zone_updated_episodes.discard(zone)

        confirmed = zone in confirmed_violations
        if confirmed:
            latched_zones.add(zone)

        output_status = active_now or zone in latched_zones

        if new_episode or output_states.get(zone) is not output_status:
            setter = getattr(self.status_provider, setter_name, None)
            if not callable(setter):
                logging.error("Status provider cannot update the %s forklift output.", zone)
                return

            if setter(output_status) is not False:
                output_states[zone] = output_status

        if confirmed and zone not in zone_updated_episodes:
            violation_zone_setter = getattr(
                self.status_provider, violation_zone_setter_name, None
            )
            if not callable(violation_zone_setter):
                logging.error(
                    "Status provider cannot update the %s violation-zone output.",
                    zone,
                )
                return

            if violation_zone_setter(True) is not False:
                zone_updated_episodes.add(zone)

    def request_tb_output_flt_latch_reset(self, zone):
        if zone not in ("zone_a", "zone_b"):
            raise ValueError(f"Unknown forklift zone: {zone}")
        with self._tb_output_flt_reset_lock:
            self._tb_output_flt_pending_resets.add(zone)

    def _play_forklift_warning(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            if (
                self._warning_channel is not None
                and self._warning_channel.get_busy()
                and self._warning_channel.get_sound() is self._warning_sound
            ):
                return
            with open(os.path.join(PROJECT_ROOT, "inputs", "awas ada forklift.mp3"), "rb") as audio_file:
                audio_data = audio_file.read()
            if audio_data.startswith(b"HTTP/"):
                # Some downloaded audio files include the HTTP response headers.
                _, separator, audio_data = audio_data.partition(b"\r\n\r\n")
                if not separator:
                    raise ValueError("Invalid HTTP header in forklift warning audio")
            self._warning_sound = pygame.mixer.Sound(file=BytesIO(audio_data))
            self._warning_channel = self._warning_sound.play()
            if self._warning_channel is None:
                logging.error("Failed to play forklift warning: no audio channel available")
        except (pygame.error, OSError, ValueError) as error:
            logging.error("Failed to play forklift warning: %s", error)

    def _stop_forklift_warning(self):
        try:
            if (
                self._warning_channel is not None
                and pygame.mixer.get_init()
                and self._warning_channel.get_sound() is self._warning_sound
            ):
                self._warning_channel.stop()
        except pygame.error as error:
            logging.error("Failed to stop forklift warning: %s", error)
        self._warning_channel = None
        self._warning_sound = None

    def _update_zone_violations(self, active_zones, frames_by_camera, now):
        for zone in self._zone_detections:
            if zone not in active_zones:
                self._violation_sessions.pop(zone, None)
                continue

            detections = active_zones[zone]
            session = self._violation_sessions.get(zone)
            if session is None:
                timestamp = datetime.now()
                violation_code, violation_description = (
                    self._get_violation_metadata(zone, detections)
                )
                session = {
                    "timestamp": timestamp,
                    "name": f"{zone}_{timestamp.strftime('%Y%m%d_%H%M%S_%f')}",
                    "violation_code": violation_code,
                    "violation_description": violation_description,
                    "cameras": {},
                }
                self._violation_sessions[zone] = session
                logging.info("Violation detected in %s", zone)

            for camera_id, frame in frames_by_camera.items():
                detection = detections.get(camera_id)
                if camera_id not in session["cameras"] and detection and (detection[1] or detection[2]):
                    camera_violation_code, camera_violation_description = (
                        self._get_camera_violation_metadata(
                            zone,
                            detection,
                            session["violation_code"],
                            session["violation_description"],
                        )
                    )
                    self._start_camera_recording(
                        zone,
                        session,
                        camera_id,
                        frame,
                        now,
                        camera_violation_code,
                        camera_violation_description,
                    )

            self._queue_violation_email(zone, session)

        for recording in list(self._active_recordings):
            if now - recording["last_frame_at"] >= 1.0 and not recording["gap_logged"]: # Log a warning if no new frames have been received for 1 second
                logging.warning(
                    "No new annotated frames for camera %s; repeating the last frame in %s",
                    recording["camera_id"], recording["path"],
                )
                recording["gap_logged"] = True
            if now - recording["start"] >= 10:
                self._finish_camera_recording(recording, recording["start"] + 10)
                continue
            frame = frames_by_camera.get(recording["camera_id"])
            if frame is not None:
                self._write_recording_frame(recording, frame, now)
                recording["last_frame_at"] = now
                recording["gap_logged"] = False

    def _submit_evidence(self, operation, *args):
        future = self._evidence_executor.submit(operation, *args)
        future.add_done_callback(self._report_evidence_failure)

    @staticmethod
    def _report_evidence_failure(result):
        error = result.exception()
        if error is not None:
            logging.error("Violation evidence task failed", exc_info=(type(error), error, error.__traceback__))

    @staticmethod
    def _get_violation_metadata(zone, detections):
        has_forklift = any(
            forklift_count
            for _, forklift_count, _ in detections.values()
        )
        has_person = any(person for _, _, person in detections.values())
        if has_forklift and has_person:
            zone_name = zone[-1].upper()
            return (
                VIOLATION_CODE,
                VIOLATION_DESCRIPTION.format(zone=zone_name),
            )

        if any(
            forklift_count > 1
            for _, forklift_count, _ in detections.values()
        ):
            return (
                MULTIPLE_FORKLIFTS_VIOLATION_CODE,
                MULTIPLE_FORKLIFTS_VIOLATION_DESCRIPTION,
            )
        zone_name = zone[-1].upper()
        return (
            VIOLATION_CODE,
            VIOLATION_DESCRIPTION.format(zone=zone_name),
        )

    @staticmethod
    def _get_camera_violation_metadata(
        zone, detection, zone_violation_code, zone_violation_description
    ):
        _, forklift_count, person = detection
        if person:
            zone_name = zone[-1].upper()
            return (
                VIOLATION_CODE,
                VIOLATION_DESCRIPTION.format(zone=zone_name),
            )
        if forklift_count > 1:
            return (
                MULTIPLE_FORKLIFTS_VIOLATION_CODE,
                MULTIPLE_FORKLIFTS_VIOLATION_DESCRIPTION,
            )
        return zone_violation_code, zone_violation_description

    def _queue_violation_email(self, zone, session):
        if session.get("email_sent"):
            return

        images = [
            (camera_id, recording["image_path"])
            for camera_id, recording in session["cameras"].items()
            if os.path.isfile(recording["image_path"])
        ]
        if not images:
            return

        session["email_sent"] = True
        future = self._email_executor.submit(
            self._send_violation_email,
            images,
            zone[-1].upper(),
            session.get(
                "violation_description",
                VIOLATION_DESCRIPTION.format(zone=zone[-1].upper()),
            ),
            session.get("violation_code", VIOLATION_CODE),
            session["timestamp"],
        )
        future.add_done_callback(self._report_email_failure)

    @staticmethod
    def _report_email_failure(result):
        error = result.exception()
        if error is not None:
            logging.error("Violation email task failed", exc_info=(type(error), error, error.__traceback__))

    @staticmethod
    def _send_violation_email(images, zone, description, violation_code, occurrence):
        notifier = EmailNotifier()
        if not notifier.send_violation_report(
            images, zone, description, violation_code, occurrence
        ):
            logging.error("Violation email delivery failed for zone %s.", zone)

    def _start_camera_recording(
        self,
        zone,
        session,
        camera_id,
        frame,
        now,
        violation_code=None,
        violation_description=None,
    ):
        if violation_code is None:
            violation_code = session.get("violation_code", VIOLATION_CODE)
        if violation_description is None:
            violation_description = session.get(
                "violation_description",
                VIOLATION_DESCRIPTION.format(zone=zone[-1].upper()),
            )
        filename = f"violation_{session['name']}"
        image_path = os.path.join(self._history_image_root, f"CAM-{camera_id}", filename + ".jpg")
        video_path = os.path.join(self._history_video_root, f"CAM-{camera_id}", filename + ".mp4")
        image_settings = load_image_settings()
        video_settings = load_video_settings()
        save_compressed_image(image_path, frame, *image_settings)
        height, width = frame.shape[:2]
        fps = max(1, round(float(self.source_fps)))
        writer = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
        if not writer.isOpened():
            writer.release()
            raise RuntimeError(f"Failed to open violation video: {video_path}")
        recording = {
            "camera_id": camera_id, "image_path": image_path,
            "writer": writer, "path": video_path, "fps": fps,
            "start": now, "count": 0, "last_frame": frame.copy(),
            "last_frame_at": now, "gap_logged": False,
            "compression_settings": video_settings,
        }
        session["cameras"][camera_id] = recording
        self._active_recordings.append(recording)
        self._submit_evidence(
            self._insert_violation_data,
            zone,
            camera_id,
            session["timestamp"],
            image_path,
            video_path,
            violation_code,
            violation_description,
        )

    def _write_recording_frame(self, recording, frame, now):
        target_count = max(1, int((now - recording["start"]) * recording["fps"]) + 1)
        while recording["count"] < target_count - 1:
            recording["writer"].write(recording["last_frame"])
            recording["count"] += 1
        if recording["count"] < target_count:
            recording["writer"].write(frame)
            recording["count"] += 1
        recording["last_frame"] = frame.copy()

    def _finish_camera_recording(self, recording, now):
        target_count = max(1, round((now - recording["start"]) * recording["fps"]))
        while recording["count"] < target_count:
            recording["writer"].write(recording["last_frame"])
            recording["count"] += 1
        recording["writer"].release()
        self._active_recordings = [item for item in self._active_recordings if item is not recording]
        future = self._compression_executor.submit(
            self._compress_and_update_video, recording["path"], recording["compression_settings"]
        )
        future.add_done_callback(self._report_evidence_failure)

    def _compress_and_update_video(self, video_path, settings):
        compress_video_if_needed(video_path, *settings)
        self._submit_evidence(self._update_violation_video, video_path)

    def _insert_violation_data(
        self,
        zone,
        camera_id,
        occurrence,
        image_path,
        video_path,
        violation_code=VIOLATION_CODE,
        violation_description=None,
    ):
        try:
            with open(image_path, "rb") as image_file:
                image_blob = image_file.read()
            zone_name = zone[-1].upper()
            if violation_description is None:
                violation_description = VIOLATION_DESCRIPTION.format(zone=zone_name)
            query = (
                f"INSERT INTO {get_table_config('table_violation')} "
                "(FDATETIME_OCCURANCE, FCAMERAS, FIMAGES, FVIDEOS, FBLOOB_IMAGES, "
                "FVIOLATION_CODE, FZONE, FDESCRIPTION) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
            )
            if not self.db_connection.execute_non_query(query, (
                occurrence.strftime("%Y-%m-%d %H:%M:%S"), camera_id, image_path,
                video_path, pyodbc.Binary(image_blob), violation_code, zone_name,
                violation_description,
            )):
                logging.error("Failed to save violation for %s camera %s", zone, camera_id)
        except OSError:
            logging.exception("Failed to read violation image: %s", image_path)

    def _update_violation_video(self, video_path):
        try:
            with open(video_path, "rb") as video_file:
                video_blob = pyodbc.Binary(video_file.read())
            query = (
                "SET XACT_ABORT ON; BEGIN TRAN; "
                f"UPDATE {get_table_config('table_violation')} SET FBLOOB_VIDEOS = ? WHERE FVIDEOS = ?; "
                f"UPDATE {get_table_config('table_history')} SET FBLOOB_VIDEOS = ? WHERE FVIDEOS = ?; COMMIT;"
            )
            if not self.db_connection.execute_non_query(
                query, (video_blob, video_path, video_blob, video_path)
            ):
                logging.error("Failed to save violation video to database: %s", video_path)
        except OSError:
            logging.exception("Failed to read violation video: %s", video_path)

    def _stop_video_recording(self):
        self._warning_requested = False
        self._zone_detection_started_at.clear()
        now = time.monotonic()
        for recording in list(self._active_recordings):
            end = min(now, recording["start"] + 10)
            if end < recording["start"] + 10:
                logging.warning("Violation recording stopped before 10 seconds: %s", recording["path"])
            self._finish_camera_recording(recording, end)
        self._violation_sessions.clear()
        for detections in self._zone_detections.values():
            detections.clear()

    def email_sender(self, subject, body, attachments=None):
        """Send an email with the given subject, body, and optional attachments."""
        try:
            msg = EmailMessage()
            msg['Subject'] = subject
            msg['From'] = self.email_sender_address
            msg['To'] = self.email_recipient_address
            msg.set_content(body)

            if attachments:
                for attachment_path in attachments:
                    with open(attachment_path, 'rb') as f:
                        file_data = f.read()
                        file_name = os.path.basename(attachment_path)
                        msg.add_attachment(file_data, maintype='application', subtype='octet-stream', filename=file_name)

            with smtplib.SMTP(self.email_smtp_server, self.email_smtp_port) as server:
                server.starttls()
                server.login(self.email_sender_address, self.email_sender_password)
                server.send_message(msg)
                logging.info("Email sent successfully to %s", self.email_recipient_address)
        except Exception as e:
            logging.error("Failed to send email: %s", e)