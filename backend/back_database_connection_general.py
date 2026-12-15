import hashlib

from imports import *
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_signal_config import get_signal_device, get_table_config

class BackConnectionDatabase(QThread):
    status_changed = pyqtSignal(bool)

    def __init__(self, server=None, database=None, user=None, password=None, port=None, driver="{SQL Server}", interval=1000):
        super().__init__()
        self.server = server
        self.database = database
        self.user = user
        self.password = password
        self.port = port
        self.driver = driver
        self.interval = interval  # ms
        self._running = True
        self._last_connection_status = None

        self.load_config_database()  # Load konfigurasi database dari file JSON

    def run(self):
        while self._running and not self.isInterruptionRequested():
            self.load_config_database()
            status = self.check_connection()
            if self._last_connection_status is None or status != self._last_connection_status:
                self.update_signal(status=status)
                self._last_connection_status = status
            self.status_changed.emit(status)
            self.msleep(max(200, int(self.interval)))

    def stop(self):
        self._running = False
        self.requestInterruption()
        self.wait()

    def load_config_database(self, config_path=""):
        """ Load konfigurasi database dari file JSON."""
        self.config_path = config_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "configs",
            "config_database.json"
        )
        try:
            with open(self.config_path, "r") as _f:
                _db_cfg = json.load(_f)
        except (FileNotFoundError, json.JSONDecodeError):
            _db_cfg = {}

        self.server = _db_cfg.get("host") or _db_cfg.get("db_host") or self.server or "127.0.0.1"
        self.database = _db_cfg.get("database") or _db_cfg.get("db_name") or self.database or "DB_DENSO2_SAFETY_FORKLIFT_BUS_AC"
        self.user = _db_cfg.get("user") or _db_cfg.get("db_user") or self.user or "sa"
        self.password = _db_cfg.get("password") or _db_cfg.get("db_password") or self.password or ""
        self.port = _db_cfg.get("port") or _db_cfg.get("db_port") or self.port
        self.interval = int(_db_cfg.get("interval", self.interval))
        

    def check_connection(self):
        """
        Coba koneksi ke database SQL Server.
        Return True jika terkoneksi, False jika gagal.
        """
        try:
            conn_str = self._build_connection_string()
            conn = pyodbc.connect(conn_str, timeout=2)
            conn.close()
            return True
        except Exception:
            return False

    def _build_connection_string(self):
        server_target = self.server
        if self.port and "," not in str(self.server):
            server_target = f"{self.server},{self.port}"

        if self.user and self.password:
            return (
                f"DRIVER={self.driver};"
                f"SERVER={server_target};"
                f"DATABASE={self.database};"
                f"UID={self.user};PWD={self.password}"
            )

        return (
            f"DRIVER={self.driver};"
            f"SERVER={server_target};"
            f"DATABASE={self.database};"
            f"Trusted_Connection=yes;"
        )

    def execute_query(self, query):
        conn = None
        cursor = None
        try:
            self.load_config_database()
            conn = pyodbc.connect(self._build_connection_string(), timeout=2)
            cursor = conn.cursor()
            cursor.execute(query)
            return cursor.fetchall()
        except Exception:
            return []
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def execute_non_query(self, query, params=()):
        """Execute INSERT/UPDATE/DELETE with parameters. Return True on success."""
        conn = None
        cursor = None
        try:
            self.load_config_database()
            # The legacy "{SQL Server}" driver fails on binary parameters (error 7125),
            # so writes use a modern driver when one is installed.
            conn_str = self._build_connection_string()
            for modern in ("ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server"):
                if modern in pyodbc.drivers():
                    conn_str = conn_str.replace(self.driver, "{" + modern + "}", 1)
                    if modern.endswith("18 for SQL Server"):
                        conn_str += "Encrypt=no;"
                    break
            conn = pyodbc.connect(conn_str, timeout=5)
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return True
        except Exception as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Database execute failed: {e}"
            )
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def fetch_rows(self, query, params=()):
        """Run a parameterized SELECT using a modern driver (reliable for binary columns).
        Return a list of rows, or None on failure."""
        conn = None
        cursor = None
        try:
            self.load_config_database()
            conn_str = self._build_connection_string()
            for modern in ("ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server"):
                if modern in pyodbc.drivers():
                    conn_str = conn_str.replace(self.driver, "{" + modern + "}", 1)
                    if modern.endswith("18 for SQL Server"):
                        conn_str += "Encrypt=no;"
                    break
            conn = pyodbc.connect(conn_str, timeout=5)
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
        except Exception as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Database fetch failed: {e}"
            )
            return None
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    # Update database connection status in the signal table.
    def update_signal(
        self,
        status=None,
        signal_table=None,
        signal_field="FSIGNAL",
        device_field="FDEVICES",
        device_name=None,
    ):
        if status is None:
            status = self.check_connection()

        signal_value = 1 if status else 0
        conn = None
        cursor = None

        try:
            if signal_table is None:
                signal_table = get_table_config("table_signal")
            if device_name is None:
                device_name = get_signal_device("db_general")
            conn = pyodbc.connect(self._build_connection_string(), timeout=2)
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
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating database general signal: {error}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()
                
    def update_user(self, username, name, role, leader_name, status, barcode=None):
        """UPDATE a user in TB_USER_REGISTRATION, keyed by FUSERNAME. The barcode is only changed when provided."""
        query = f"UPDATE {get_table_config('table_user_registration')} SET FNAME = ?, FROLE = ?, FLEADER = ?, FSTATUS = ?, FUPDATED_AT = ?"
        params = [name, role, leader_name, status, datetime.now()]
        if barcode:
            query += ", FBARCODE = ?"
            params.append(hashlib.sha224(str(barcode).strip().encode("utf-8")).hexdigest())
        query += " WHERE FUSERNAME = ?"
        params.append(username)
        return self.execute_non_query(query, tuple(params))

    def delete_user(self, username):
        """DELETE a user from TB_USER_REGISTRATION, keyed by FUSERNAME."""
        return self.execute_non_query(
            f"DELETE FROM {get_table_config('table_user_registration')} WHERE FUSERNAME = ?", (username,)
        )

    def register_user(self, name, username, barcode, leader_name, role, status):
        """ INSERT a new user into the database. to TB_USER_REGISTRATION """
        conn = None
        cursor = None
        try:
            conn = pyodbc.connect(self._build_connection_string(), timeout=5)
            cursor = conn.cursor()
            insert_query = (
                f"INSERT INTO {get_table_config('table_user_registration')} (FNAME, FUSERNAME, FBARCODE, FROLE, FLEADER, FSTATUS, FCREATED_AT, FUPDATED_AT, FLAST_LOGIN) "
                f"VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
            )
            cursor.execute(insert_query, (name, username, hashlib.sha224(str(barcode).strip().encode("utf-8")).hexdigest(), role, leader_name, status, datetime.now(), datetime.now(), datetime.now()))
            conn.commit()
            return True
        except Exception as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"User registration failed: {e}"
            )
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()
        