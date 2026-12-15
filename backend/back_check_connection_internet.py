from imports import *
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_signal_config import get_signal_device, get_table_config

class BackCheckConnectionInternet(QThread):
    """
    Worker untuk cek koneksi internet di thread terpisah.
    Emit sinyal True/False tiap kali cek selesai.
    """
    status_changed = pyqtSignal(bool)

    def __init__(self, test_url="http://www.google.com", timeout=2, interval=1000):
        super().__init__()
        self.test_url = test_url
        self.timeout = timeout
        self.interval = interval  # ms
        self._running = True

        self._last_connection_status = None

        self.db_general_connection = BackConnectionDatabase()

    def run(self):
        while self._running:
            status = self.check_connection()
            if (
                self._last_connection_status is None
                or status != self._last_connection_status
            ):
                if self.update_signal(status=status):
                    self._last_connection_status = status
            self.status_changed.emit(status)
            self.msleep(self.interval) 

    def stop(self):
        self._running = False
        self.wait()

    def check_connection(self):
        try:
            response = requests.get(self.test_url, timeout=self.timeout)
            return response.status_code == 200
        except requests.RequestException:
            return False
        
    def update_signal(self,
            status=None,
            signal_table=None,
            signal_field="FSIGNAL",
            device_field="FDEVICES",
            device_name=None,
        ):
        """ Update signal status to database """
        if status is None:
            status = self.check_connection()

        signal_value = 1 if status else 0
        conn = None
        cursor = None
        
        try:
            if signal_table is None:
                signal_table = get_table_config("table_signal")
            if device_name is None:
                device_name = get_signal_device("internet_smtp")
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
            return True
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating signal for device '{device_name}': {error}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()