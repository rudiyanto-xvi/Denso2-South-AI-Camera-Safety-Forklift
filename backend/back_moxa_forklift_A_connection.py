from imports import *
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_database_connection_moxa import BackConnectionDatabaseMoxa
from backend.back_signal_config import get_signal_device, get_table_config

class BackMoxaForkliftAConnection(QThread):
    """
    Worker untuk cek koneksi Moxa Forklift di thread terpisah.
    Emit sinyal True/False tiap kali cek selesai.
    """
    status_changed = pyqtSignal(bool)

    def __init__(self, ip="192.168.100.32", port=502, timeout=2, interval=1000):
        super().__init__()
        self.ip = ip
        self.port = port
        self.timeout = timeout
        self.interval = interval  # ms
        self._running = True

        self._last_connection_status = None
        self._last_connection_status_moxa = None

        self.db_general_connection = BackConnectionDatabase()
        self.db_moxa_connection = BackConnectionDatabaseMoxa()

        self.load_config()

    def run(self):
        while self._running:
            status = self.check_connection()
            if self._last_connection_status is None or status != self._last_connection_status:
                self.update_signal(status=status)
                self._last_connection_status = status
            if status != self._last_connection_status_moxa:
                if self.update_signal_indicator_flt_a(status=status):
                    self._last_connection_status_moxa = status
            self.status_changed.emit(status)
            self.msleep(self.interval) 

    def stop(self, wait=True):
        self._running = False
        self.requestInterruption()
        if wait:
            self.wait()

    def check_connection(self):
        try:
            with socket.create_connection((self.ip, self.port), timeout=self.timeout):
                return True
        except Exception:
            return False
    
    def load_config(self, config=None):
        """ Load config from file config/config_moxa_forklift_A.json"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "configs",
            "config_moxa_forklift_A.json"
        )
        try:
            with open(config_path, "r") as _f:
                config = json.load(_f)
        except (FileNotFoundError, json.JSONDecodeError):
            config = {}
        self.ip = config.get("ip_address", self.ip)
        self.port = config.get("port", self.port)
        self.timeout = config.get("timeout", self.timeout)
        interval_sec = config.get("interval")
        if interval_sec is not None:
            self.interval = interval_sec * 1000

        # print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Load config Moxa Forklift IP: {self.ip}, Port: {self.port}, Timeout: {self.timeout}, Interval: {self.interval} ms")

    # Update signal device 'moxa_forklift_connection' in signal table.
    def update_signal(
        self,
        status,
        signal_table=None,
        signal_field="FSIGNAL",
        device_field="FDEVICES",
        device_name=None,
    ):
        signal_value = 1 if status else 0
        conn = None
        cursor = None

        try:
            if signal_table is None:
                signal_table = get_table_config("table_signal")
            if device_name is None:
                device_name = get_signal_device("conn_moxa_flt_A")
            # Always write MOXA status to General DB signal table connection.
            conn_str = self.db_general_connection._build_connection_string()
            conn = pyodbc.connect(conn_str, timeout=2)
            cursor = conn.cursor()

            update_query = (
                f"UPDATE {signal_table} "
                f"SET {signal_field} = ? "
                f"WHERE {device_field} = ?"
            )
            cursor.execute(update_query, (signal_value, device_name))

            if cursor.rowcount == 0:
                insert_query = (
                    f"INSERT INTO {signal_table} ({device_field}, {signal_field}) "
                    f"VALUES (?, ?)"
                )
                cursor.execute(insert_query, (device_name, signal_value))

            conn.commit()
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating signal for device '{device_name}': {error}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    # Update signal indicator device 'moxa_forklift_connection' in signal table database moxa, tabel TB_OUTPUT_FLT_A_M
    def update_signal_indicator_flt_a(
        self,
        status,
        signal_table = None,
        signal_field = "FBIT_STATUS",
        device_field = "FID",
        device_fid = None,
    ):
        signal_value = 1 if status else 0
        conn = None
        cursor = None

        try:
            if signal_table is None:
                signal_table = get_table_config("table_moxa_output_flt_A")
            if device_fid is None:
                device_fid = get_table_config("fid_indicator_module_flt_A")
            # Always write MOXA status to Moxa DB signal table connection.
            conn_str = self.db_moxa_connection._build_connection_string()
            conn = pyodbc.connect(conn_str, timeout=2)
            cursor = conn.cursor()

            update_query = (
                f"UPDATE {signal_table} "
                f"SET {signal_field} = ? "
                f"WHERE {device_field} = ?"
            )
            cursor.execute(update_query, (signal_value, device_fid))

            if cursor.rowcount == 0:
                print(
                    f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                    f"No signal indicator found for device FID '{device_fid}'"
                )
                return False

            conn.commit()
            return True
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating signal indicator for device FID '{device_fid}': {error}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()