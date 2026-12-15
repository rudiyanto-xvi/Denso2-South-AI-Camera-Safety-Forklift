import hashlib

from imports import *
from backend.back_signal_config import get_table_config

class BackLoginFunctionTest:
    def __init__(self):
        config = self._load_config()
        self.server = config.get("host") or config.get("db_host", "127.0.0.1")
        self.port = config.get("port") or config.get("db_port", 1433)
        self.database = config.get("database") or config.get("db_name", "DB_DENSO2_SAFETY_FORKLIFT_BUS_AC")
        self.username = config.get("user") or config.get("db_user", "sa")
        self.password = config.get("password") or config.get("db_password", "aas")
        self.trusted_connection = config.get("trusted_connection", False)
        self.connection = None
        
        config_database_moxa = self.load_database_moxa()
        self.server_db_moxa = config_database_moxa.get("host") or config_database_moxa.get("db_host", "127.0.0.1")
        self.port_db_moxa = config_database_moxa.get("port") or config_database_moxa.get("db_port", 1433)
        self.database_db_moxa = config_database_moxa.get("database") or config_database_moxa.get("db_name", "DB_DENSO2_MOXA_BUS_AC")
        self.username_db_moxa = config_database_moxa.get("user") or config_database_moxa.get("db_user", "sa")
        self.password_db_moxa = config_database_moxa.get("password") or config_database_moxa.get("db_password", "aas")
        self.trusted_connection_db_moxa = config_database_moxa.get("trusted_connection", False)
        self.connection_db_moxa = None
        

    def _load_config(self):
        """Load database configuration from configs/config_database.json"""
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs", "config_database.json")
        try:
            with open(config_path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logging.error(f"Failed to load database general config: {e}")
            return {}
        
    def load_database_moxa(self):
        """ Load database configuration from configs/config_database_moxa.json """
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs", "config_database_moxa.json")
        try:
            with open(config_path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logging.error(f"Failed to load database moxa config: {e}")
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
    
    def get_connection_string_db_moxa(self):
        """Build the SQL Server connection string for the Moxa database."""
        base = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={self.server_db_moxa},{self.port_db_moxa};"
            f"DATABASE={self.database_db_moxa};"
        )
        if self.trusted_connection_db_moxa:
            return base + "Trusted_Connection=yes;"
        return base + f"UID={self.username_db_moxa};PWD={self.password_db_moxa};"
    
    def connect(self):
        """Establish connection to SQL Server database"""
        try:
            self.connection = pyodbc.connect(self.get_connection_string())
            # print("Koneksi ke database BERHASIL.")
            return True
        except pyodbc.Error as e:
            logging.error(f"Database connection error: {e}")
            # print(f"Koneksi ke database GAGAL: {e}")
            return False
        
    def connect_db_moxa(self):
        """Establish a connection to the Moxa database."""
        try:
            self.connection_db_moxa = pyodbc.connect(self.get_connection_string_db_moxa())
            return True
        except pyodbc.Error as e:
            logging.error(f"Moxa database connection error: {e}")
            return False

    def check_connection(self):
        """Check the general database without changing an existing connection."""
        return self._check_connection(
            connection=self.connection,
            connect_method=self.connect,
            connection_name="general",
        )
    
    def check_connection_db_moxa(self):
        """Check the Moxa database without changing an existing connection."""
        return self._check_connection(
            connection=self.connection_db_moxa,
            connect_method=self.connect_db_moxa,
            connection_name="Moxa",
        )

    def _check_connection(self, connection, connect_method, connection_name):
        """Run a lightweight connectivity check and close temporary connections."""
        had_connection = connection is not None
        if had_connection:
            try:
                cursor = connection.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
                return True
            except pyodbc.Error as error:
                logging.error(f"{connection_name} database check failed: {error}")
                if connection_name == "Moxa":
                    self.disconnect_db_moxa()
                else:
                    self.disconnect()

        if not connect_method():
            return False

        if not had_connection:
            if connection_name == "Moxa":
                self.disconnect_db_moxa()
            else:
                self.disconnect()
        return True
    
    def disconnect(self):
        """Close the general database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None

    def disconnect_db_moxa(self):
        """Close the Moxa database connection."""
        if self.connection_db_moxa:
            self.connection_db_moxa.close()
            self.connection_db_moxa = None
    
    def execute_query(self, query, params=None):
        """Execute a SELECT query on the general database."""
        return self._execute_query(
            connection_attribute="connection",
            connect_method=self.connect,
            query=query,
            params=params,
            database_name="general",
        )
        
    def execute_query_db_moxa(self, query, params=None):
        """Execute a SELECT query on the Moxa database."""
        return self._execute_query(
            connection_attribute="connection_db_moxa",
            connect_method=self.connect_db_moxa,
            query=query,
            params=params,
            database_name="Moxa",
        )

    def _execute_query(self, connection_attribute, connect_method, query, params, database_name):
        """Execute a SELECT query using one of the managed connections."""
        try:
            if getattr(self, connection_attribute) is None and not connect_method():
                return None

            connection = getattr(self, connection_attribute)
            cursor = connection.cursor()
            cursor.execute(query, params) if params is not None else cursor.execute(query)
            result = cursor.fetchall()
            cursor.close()
            return result
        except pyodbc.Error as error:
            logging.error(f"{database_name} query execution error: {error}")
            return None
    
    def execute_non_query(self, query, params=None):
        """Execute INSERT, UPDATE, or DELETE on the general database."""
        return self._execute_non_query(
            connection_attribute="connection",
            connect_method=self.connect,
            query=query,
            params=params,
            database_name="general",
        )

    def execute_non_query_db_moxa(self, query, params=None):
        """Execute INSERT, UPDATE, or DELETE on the Moxa database."""
        return self._execute_non_query(
            connection_attribute="connection_db_moxa",
            connect_method=self.connect_db_moxa,
            query=query,
            params=params,
            database_name="Moxa",
        )

    def _execute_non_query(self, connection_attribute, connect_method, query, params, database_name):
        """Execute a write query using one of the managed connections."""
        connection = None
        cursor = None
        try:
            if getattr(self, connection_attribute) is None and not connect_method():
                return False

            connection = getattr(self, connection_attribute)
            cursor = connection.cursor()
            cursor.execute(query, params) if params is not None else cursor.execute(query)
            connection.commit()
            return True
        except pyodbc.Error as error:
            logging.error(f"{database_name} non-query execution error: {error}")
            if connection is not None:
                connection.rollback()
            return False
        finally:
            if cursor is not None:
                cursor.close()

    def get_user_barcode(self, barcode_data):
        barcode_hash = hashlib.sha224(
            str(barcode_data).strip().encode("utf-8")
        ).hexdigest()
        query = f"""
                SELECT [FUSERNAME], [FBARCODE], [FNAME], [FROLE], [FLEADER], [FSTATUS]
                FROM {get_table_config('table_user_registration')}
                WHERE LTRIM(RTRIM(CAST([FBARCODE] AS NVARCHAR(128)))) = LTRIM(RTRIM(CAST(? AS NVARCHAR(128))))
                  AND [FSTATUS] = 1
                """
        result = self.execute_query(query, (barcode_hash,))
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

    # ================================================================
    #                       LOGIN DENSO VERSION
    # ================================================================


    # # GET USER BARCODE FROM DATABASE on table master_login
    # def get_user_barcode(self, barcode_data):
    #     """
    #     Fetch user data from master_login by barcode_data (used as password).
    #     Only allow access if active_flag is active (Y).
    #     Returns dict or None.
    #     """
    #     query = """
    #         SELECT [username], [password], [name], [short_name], [safety_forklift_role], [active_flag]
    #         FROM master_login
    #                     WHERE CAST([password] AS NVARCHAR(MAX)) = CAST(? AS NVARCHAR(MAX))
    #           AND (
    #                 UPPER(LTRIM(RTRIM(CAST([active_flag] AS NVARCHAR(10))))) = 'Y'
    #              OR LTRIM(RTRIM(CAST([active_flag] AS NVARCHAR(10)))) = '1'
    #           )
    #     """
    #     result = self.execute_query(query, (barcode_data,))
    #     if not result:
    #         return None

    #     username, password, name, short_name, role_code, active_flag = result[0]
    #     role_map = {
    #         1: "superadmin",
    #         2: "admin",
    #         3: "operator",
    #     }

    #     try:
    #         role_code_int = int(role_code)
    #     except (TypeError, ValueError):
    #         role_code_int = 0

    #     mapped_role = role_map.get(role_code_int, "unknown")

    #     # Keep legacy keys for compatibility with existing frontend/logger flows.
    #     return {
    #         "username": username,
    #         "name": name,
    #         "short_name": short_name,
    #         "role": role_code_int,
    #         "safety_forklift_role": role_code_int,
    #         "active_flag": active_flag,
    #         "fbarcode_data": password,
    #         "fusername": name,
    #         "fname": name,
    #         "frole": mapped_role,
    #     }

    # # UPDATE LAST LOGIN TIME IN DATABASE on table master_login
    # def update_last_login(self, username):
    #     """Update safety_forklift_last_login in master_login."""
    #     if not username:
    #         return False

    #     query = """
    #         UPDATE master_login
    #         SET [safety_forklift_last_login] = GETDATE(),
    #             [update_date] = GETDATE()
    #         WHERE [username] = ?
    #     """
    #     return self.execute_non_query(query, (username,))