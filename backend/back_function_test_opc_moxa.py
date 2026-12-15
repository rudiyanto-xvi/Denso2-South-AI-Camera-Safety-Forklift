from imports import *

class BackFunctionTestOPCMoxa:
    def __init__(self):
        config = self._load_config()
        self.server = config.get("host") or config.get("db_host")
        self.port = config.get("port") or config.get("db_port")
        self.database = config.get("database") or config.get("db_name")
        self.username = config.get("user") or config.get("db_user")
        self.password = config.get("password") or config.get("db_password")
        self.trusted_connection = config.get("trusted_connection", False)
        self.connection = None

    def _load_config(self):
        """Load database configuration from configs/config_database_moxa.json"""
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs", "config_database_moxa.json")
        try:
            with open(config_path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logging.error(f"Failed to load database config: {e}")
            return {}
        
    def get_connection_string(self):
        """Get SQL Server connection string"""
        missing = []
        if not self.server:
            missing.append("host")
        if not self.database:
            missing.append("database")
        if not self.trusted_connection:
            if not self.username:
                missing.append("user")
            if not self.password:
                missing.append("password")
        if missing:
            raise ValueError(f"Missing MOXA database configuration: {', '.join(missing)}")

        server = self.server
        if self.port and "," not in str(server):
            server = f"{server},{self.port}"
        base = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={server};"
            f"DATABASE={self.database};"
        )
        if self.trusted_connection:
            return base + "Trusted_Connection=yes;"
        return base + f"UID={self.username};PWD={self.password};"
    
    def connect(self):
        """Establish connection to SQL Server database"""
        try:
            self.connection = pyodbc.connect(self.get_connection_string())
            # print("Koneksi ke database BERHASIL.")
            return True
        except (pyodbc.Error, ValueError) as e:
            logging.error(f"Database connection error: {e}")
            # print(f"Koneksi ke database GAGAL: {e}")
            return False
        
    def check_connection(self):
        """Check database connectivity and preserve previous connection state."""
        had_connection = self.connection is not None
        if had_connection:
            try:
                cursor = self.connection.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
                return True
            except pyodbc.Error:
                self.disconnect()

        ok = self.connect()
        if ok and not had_connection:
            # print("Koneksi ke database BERHASIL.")
            return True
        elif not ok and had_connection:
            # print("Koneksi ke database GAGAL.")
            return False
        
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def execute_query(self, query):
        """Execute SQL and return rows for SELECT; [] for non-SELECT."""
        if not self.connection:
            if not self.connect():
                return None
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)

            # pyodbc sets description only when the statement returns rows.
            if cursor.description is None:
                self.connection.commit()
                cursor.close()
                return []

            results = cursor.fetchall()
            cursor.close()
            return results
        except pyodbc.Error as e:
            logging.error(f"Query execution error: {e}")
            return None
        
    def execute_non_query(self, query):
        """Execute a SQL non-query (INSERT, UPDATE, DELETE)"""
        if not self.connection:
            if not self.connect():
                return False
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)
            self.connection.commit()
            cursor.close()
            return True
        except pyodbc.Error as e:
            logging.error(f"Non-query execution error: {e}")
            return False
        
    def execute_query_with_params(self, query, params): 
        """Execute SQL with params; rows for SELECT, [] for non-SELECT."""
        if not self.connection:
            if not self.connect():
                return None
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)

            if cursor.description is None:
                self.connection.commit()
                cursor.close()
                return []

            results = cursor.fetchall()
            cursor.close()
            return results
        except pyodbc.Error as e:
            logging.error(f"Query execution error: {e}")
            return None