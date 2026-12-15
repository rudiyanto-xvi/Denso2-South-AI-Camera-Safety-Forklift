from imports import *
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_database_connection_moxa import BackConnectionDatabaseMoxa
from backend.back_signal_config import get_table_config

class BackUpdatetoZero(QThread):
    """ Update TB_SIGNAL.FSIGNAL to 0  """
    def __init__(self):
        super().__init__()
        self._running = True

        self.db_general_connection = BackConnectionDatabase()   # Instance of BackConnectionDatabase for general database connection
        self.db_moxa_connection = BackConnectionDatabaseMoxa()  # Instance of BackConnectionDatabaseMoxa for MOXA database connection

    def update_signal_to_zero(self):
        """ Update TB_SIGNAL.FSIGNAL to 0 """
        conn = None
        cursor = None
        try:
            seatbelt_fids = (
                get_table_config("fid_signal_seatbelt_flt_A"),
                get_table_config("fid_signal_seatbelt_flt_B"),
            )
            conn_str = self.db_general_connection._build_connection_string()
            conn = pyodbc.connect(conn_str, timeout=2)
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE {get_table_config('table_signal')} SET FSIGNAL = 0 WHERE FID NOT IN (?, ?)",
                seatbelt_fids,
            )
            conn.commit()
            print(
                f"{GetTimestampColor.get_colored_timestamp('INFO')} "
                f"Updated signal status to 0 except seatbelt FIDs {seatbelt_fids}"
            )
        except Exception as e:
            print(
                f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                f"Failed to reset signal status except seatbelt FIDs: {e}"
            )
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    # Update TB_OUTPUT_FLT_A_R and TB_OUTPUT_FLT_B_R and TB_OUTPUT_MOXA_ZONE_R
    def update_output_to_zero(self):
        """ Update TB_OUTPUT_FLT_A_M and TB_OUTPUT_FLT_B_M and TB_OUTPUT_MOXA_ZONE_M WHERE FBIT_STATUS = 0 """
        conn = None
        cursor = None
        try:
            conn_str = self.db_moxa_connection._build_connection_string()
            conn = pyodbc.connect(conn_str, timeout=2)
            cursor = conn.cursor()
            for key in ("table_moxa_output_flt_A", "table_moxa_output_flt_B", "table_moxa_output_zone"):
                cursor.execute(f"UPDATE {get_table_config(key)} SET FBIT_STATUS = 0")
            conn.commit()
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Updated forklift and zone outputs to FBIT_STATUS = 0")
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to reset forklift and zone outputs: {e}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()