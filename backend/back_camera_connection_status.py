from imports import *
from urllib.parse import urlparse
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_signal_config import get_signal_device, get_table_config

class BackCameraConnectionStatus(QThread):
    status_changed = pyqtSignal(bool)

    def __init__(self, camera_ip=None, interval=1000):
        super().__init__()
        self.camera_ip = camera_ip
        self.camera_ips = []
        self.camera_entries = []
        self.interval = interval  # ms
        self._running = True
        self._last_connection_status = None
        self._stable_connection_status = False
        self._consecutive_success_count = 0
        self._success_threshold = 3
        self._offline_since_by_ip = {}
        self._latched_offline_rows = []
        self._last_check_timestamp = None
        self.db_general_connection = BackConnectionDatabase()

        self.load_config_camera()  # Load konfigurasi kamera dari file JSON

    def run(self):
        while self._running and not self.isInterruptionRequested():
            self.load_config_camera()
            raw_status, offline_rows = self.check_connection_details()
            effective_status = self.get_stable_status(raw_status)

            if not raw_status:
                self._latched_offline_rows = offline_rows
            elif effective_status:
                self._latched_offline_rows = []
                self._offline_since_by_ip.clear()

            if self._last_connection_status is None or effective_status != self._last_connection_status:
                if self.update_signal(status=effective_status):
                    self._last_connection_status = effective_status

            self.status_changed.emit(effective_status)
            self.msleep(max(200, int(self.interval)))

    def stop(self):
        self._running = False
        self.requestInterruption()
        self.wait()

    def load_config_camera(self, config_path=""):
        """ Load konfigurasi kamera dari file JSON."""
        self.config_path = config_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "configs",
            "config_camera.json"
        )
        try:
            with open(self.config_path, "r") as _f:
                _camera_cfg = json.load(_f)
        except (FileNotFoundError, json.JSONDecodeError):
            _camera_cfg = {}

        camera_sources = [
            _camera_cfg.get("camera_1"),
            _camera_cfg.get("camera_2"),
            _camera_cfg.get("camera_3"),
            _camera_cfg.get("camera_4"),
            _camera_cfg.get("camera_5"),
            _camera_cfg.get("camera_6"),
            _camera_cfg.get("camera_7"),
            _camera_cfg.get("camera_8"),
        ]

        self.camera_entries = []
        self.camera_ips = []
        seen_ips = set()
        for index, source in enumerate(camera_sources, start=1):
            parsed_ip = self.extract_camera_ip(source)
            source_text = "" if source is None else str(source).strip()
            if not source_text or not parsed_ip:
                continue

            self.camera_entries.append({
                "index": f"IDX-{index:02d}",
                "name": f"CAM-{index:02d}",
                "ip": parsed_ip,
                "source": source_text,
            })

            if parsed_ip not in seen_ips:
                self.camera_ips.append(parsed_ip)
                seen_ips.add(parsed_ip)

        if self.camera_ips:
            self.camera_ip = self.camera_ips[0]

    def get_stable_status(self, raw_status):
        """Drop to disconnected immediately, but require repeated successes before reconnecting."""
        if not raw_status:
            self._consecutive_success_count = 0
            self._stable_connection_status = False
            return False

        self._consecutive_success_count += 1
        if self._stable_connection_status:
            return True

        if self._consecutive_success_count >= self._success_threshold:
            self._stable_connection_status = True
            return True

        return False

    def extract_camera_ip(self, camera_source):
        """Extract host/IP from RTSP URL or plain host string."""
        if camera_source is None:
            return None

        value = str(camera_source).strip()
        if not value:
            return None

        if "://" in value:
            parsed = urlparse(value)
            return parsed.hostname

        if ":" in value:
            return value.split(":", 1)[0].strip()

        return value

    def format_duration(self, start_dt, end_dt):
        total_seconds = max(0, int((end_dt - start_dt).total_seconds()))
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def check_connection_details(self):
        """Return overall connectivity plus detailed offline rows for the dialog."""
        now = datetime.now()
        self._last_check_timestamp = now

        if not self.camera_entries:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No camera IPs found in config_camera.json")
            return False, [[
                now.strftime("%Y-%m-%d %H:%M:%S"),
                "-",
                "No Config",
                "-",
                "config_camera.json",
                now.strftime("%Y-%m-%d %H:%M:%S"),
                "00:00:00",
                "No valid camera URL/IP found in config_camera.json.",
                "Camera monitoring signal cannot be verified.",
                "CONFIG ERROR",
                "CRITICAL",
            ]]

        ip_reachability = {}
        for camera_ip in self.camera_ips:
            try:
                response = subprocess.run(
                    ["ping", "-n", "1", "-w", "1000", camera_ip],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                ip_reachability[camera_ip] = response.returncode == 0
                if not ip_reachability[camera_ip]:
                    # print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Camera {camera_ip} is not reachable")
                    pass
            except Exception as e:
                ip_reachability[camera_ip] = False
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to check camera {camera_ip} connection: {e}")

        offline_rows = []
        active_offline_ips = set()
        for camera_entry in self.camera_entries:
            camera_ip = camera_entry["ip"]
            if ip_reachability.get(camera_ip, False):
                continue

            active_offline_ips.add(camera_ip)
            offline_since = self._offline_since_by_ip.setdefault(camera_ip, now)
            offline_rows.append([
                offline_since.strftime("%Y-%m-%d %H:%M:%S"),
                camera_entry["index"],
                camera_entry["name"],
                camera_entry["ip"],
                camera_entry["source"],
                now.strftime("%Y-%m-%d %H:%M:%S"),
                self.format_duration(offline_since, now),
                "Ping timeout or host unreachable. Stream endpoint cannot be reached.",
                "Live safety monitoring and evidence capture are unavailable for this camera.",
                "PING FAILED",
                "CRITICAL",
            ])

        for known_ip in list(self._offline_since_by_ip.keys()):
            if known_ip not in active_offline_ips:
                self._offline_since_by_ip.pop(known_ip, None)

        return len(offline_rows) == 0, offline_rows

    def get_offline_camera_rows(self):
        return [row[:] for row in self._latched_offline_rows]

    def get_total_cameras(self):
        return len(self.camera_entries)
    
    def update_signal(self, status):
        """ Update signal device 'camera_connection' in signal table. """
        conn = None
        cursor = None
        try:
            device_name = get_signal_device("all_cameras")
            conn_str = self.db_general_connection._build_connection_string()
            conn = pyodbc.connect(conn_str, timeout=2)
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE {get_table_config('table_signal')} SET FSIGNAL = ? WHERE FDEVICES = ?",
                (1 if status else 0, device_name),
            )
            if cursor.rowcount == 0:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No camera signal row found for device '{device_name}'")
                return False
            conn.commit()
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Updated camera connection signal to {'1 (all cameras connected)' if status else '0 (one or more cameras disconnected)'}")
            return True
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to update camera connection signal: {e}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()