import hashlib

from imports import *
from backend.back_signal_config import get_table_config


class BackLogin:
    def __init__(self):
        config = self._load_config()
        self.server = config.get("host") or config.get("db_host", "127.0.0.1")
        self.port = config.get("port") or config.get("db_port", 1433)
        self.database = config.get("database") or config.get("db_name", "DB_DENSO2_SAFETY_FORKLIFT_BUS_AC")
        self.username = config.get("user") or config.get("db_user", "sa")
        self.password = config.get("password") or config.get("db_password", "aas")
        self.trusted_connection = config.get("trusted_connection", False)
        self.connection = None
        self.last_error = None
        
    def _load_config(self):
        """Load database configuration from configs/config_database.json"""
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs", "config_database.json")
        try:
            with open(config_path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logging.error(f"Failed to load database general config: {e}")
            return {}
        
    def get_connection_string(self):
        """Get SQL Server connection string"""
        base = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={self.server},{self.port};"
            f"DATABASE={self.database};"
        )
        if self.trusted_connection:
            return base + "Trusted_Connection=yes;"
        return base + f"UID={self.username};PWD={self.password};"
    
    def connect(self):
        """Establish connection to SQL Server database"""
        try:
            self.connection = pyodbc.connect(self.get_connection_string())
            self.last_error = None
            # print("Koneksi ke database BERHASIL.")
            return True
        except pyodbc.Error as e:
            self.last_error = "connection_error"
            logging.error(f"Database connection error: {e}")
            # print(f"Koneksi ke database GAGAL: {e}")
            return False
        
    def check_connection(self):
        """Check the general database without changing an existing connection."""
        return self._check_connection(
            connection=self.connection,
            connect_method=self.connect,
            connection_name="general",
        )
        
    def disconnect(self):
        """Close the general database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
            
    def execute_query(self, query, params=None):
        """Execute a SELECT query on the general database."""
        return self._execute_query(
            connection_attribute="connection",
            connect_method=self.connect,
            query=query,
            params=params,
            database_name="general",
        )
        
    def _execute_query(self, connection_attribute, connect_method, query, params, database_name):
        """Execute a SELECT query using one of the managed connections."""
        cursor = None
        try:
            if getattr(self, connection_attribute) is None and not connect_method():
                return None

            connection = getattr(self, connection_attribute)
            cursor = connection.cursor()
            cursor.execute(query, params) if params is not None else cursor.execute(query)
            result = cursor.fetchall()
            self.last_error = None
            return result
        except pyodbc.Error as error:
            self.last_error = "query_error"
            logging.error(f"{database_name} query execution error: {error}")
            return None
        finally:
            if cursor is not None:
                cursor.close()
    
    def execute_non_query(self, query, params=None):
        """Execute INSERT, UPDATE, or DELETE on the general database."""
        return self._execute_non_query(
            connection_attribute="connection",
            connect_method=self.connect,
            query=query,
            params=params,
            database_name="general",
        )

    def _execute_non_query(self, connection_attribute, connect_method, query, params, database_name):
        """Execute a write query using the managed general database connection."""
        connection = None
        cursor = None
        try:
            if getattr(self, connection_attribute) is None and not connect_method():
                return False

            connection = getattr(self, connection_attribute)
            cursor = connection.cursor()
            cursor.execute(query, params) if params is not None else cursor.execute(query)
            connection.commit()
            self.last_error = None
            return True
        except pyodbc.Error as error:
            self.last_error = "query_error"
            logging.error(f"{database_name} non-query execution error: {error}")
            if connection is not None:
                connection.rollback()
            return False
        finally:
            if cursor is not None:
                cursor.close()
        
    @staticmethod
    def hash_barcode(barcode_data):
        """Return the SHA-224 hex digest used to store barcodes."""
        return hashlib.sha224(str(barcode_data).strip().encode("utf-8")).hexdigest()

    def get_user_barcode(self, barcode_data, include_inactive=False):
        barcode_data = self.hash_barcode(barcode_data)
        query = f"""
                SELECT [FUSERNAME], [FBARCODE], [FNAME], [FROLE], [FLEADER], [FSTATUS]
                FROM {get_table_config('table_user_registration')}
                WHERE LTRIM(RTRIM(CAST([FBARCODE] AS NVARCHAR(128)))) = LTRIM(RTRIM(CAST(? AS NVARCHAR(128))))
                """
        if not include_inactive:
            query += " AND [FSTATUS] = 1"
        result = self.execute_query(query, (barcode_data,))
        if not result:
            return None

        username, barcode, name, role, leader, active_flag = result[0]
        role_value = str(role).strip().lower() if role is not None else ""
        role_map = {
            "1": "superadmin",
            "2": "admin",
            "3": "operator",
            "superadmin": "superadmin",
            "admin": "admin",
            "operator": "operator",
            "leader": "leader",
        }
        mapped_role = role_map.get(role_value, role_value or "unknown")
        try:
            role_code = int(role)
        except (TypeError, ValueError):
            role_code = role

        # Keep legacy keys for compatibility with existing frontend/logger flows.
        return {
            "username": username,
            "name": name,
            "short_name": leader,
            "role": role_code,
            "safety_forklift_role": role_code,
            "active_flag": active_flag,
            "fbarcode_data": barcode,
            "fusername": name,
            "fname": name,
            "frole": mapped_role,
            "fstatus": active_flag,
        }

    def update_last_login(self, username):
        if not username:
            return False

        query = f"""
            UPDATE {get_table_config('table_user_registration')}
            SET [FLAST_LOGIN] = GETDATE()
            WHERE [FUSERNAME] = ?
        """
        return self.execute_non_query(query, (username,))