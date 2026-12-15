import sys
import os
path = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(path)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from imports import *
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_database_connection_moxa import BackConnectionDatabaseMoxa
from backend.back_get_timestamp_color import GetTimestampColor
from backend.back_signal_config import get_signal_device, get_table_config

# ==========================================================================
# FLOW FUNCTION TEST
# ==========================================================================
""" 
1. Sound Speech "Function test akan dilakukan, hentikan forklift terlebih dahulu"
2. Checking database general
3. Checking database moxa
4. Checking connection moxa zone
5. Checking connection moxa forklift A
6. Checking connection moxa forklift B
7. Checking rotary zone A
8. Rotary zone B not used
9. Checking rotary leader 
10. Checking seat belt forklift A
11. Checking rotary forklift A
12. Checking stopping forklift A
13. Checking seat belt forklift B
14. Checking rotary forklift B
15. Checking stopping forklift B
16. Checking connection camera [1,.. 8]
17. Checking internet connection for smtp
18. UNLOCKED Function Test (Sound Speech "Function test Finish, forklift dapat beroperasi kembali")
19. To page main menu
"""

class BackStatusSignals(QThread):
    checking_db_general_signal             = pyqtSignal(int)
    checking_db_moxa_signal                = pyqtSignal(int)
    checking_conn_moxa_zone_signal         = pyqtSignal(int)
    checking_conn_moxa_flt_A_signal        = pyqtSignal(int)
    checking_conn_moxa_flt_B_signal        = pyqtSignal(int)
    checking_rotary_zone_A_signal          = pyqtSignal(int)
    checking_rotary_leader_signal          = pyqtSignal(int)
    checking_seatbelt_flt_A_signal         = pyqtSignal(int)
    checking_rotary_flt_A_signal           = pyqtSignal(int)
    checking_stopping_flt_A_signal         = pyqtSignal(int)
    checking_seatbelt_flt_B_signal         = pyqtSignal(int)
    checking_rotary_flt_B_signal           = pyqtSignal(int)
    checking_stopping_flt_B_signal         = pyqtSignal(int)
    checking_all_cameras_signal            = pyqtSignal(int)
    checking_internet_smtp_signal          = pyqtSignal(int)

    def __init__(self, parent=None, interval_ms=1000):
        super().__init__(parent)
        self._running = True
        self.interval_ms = interval_ms
        self.checking_db_general = 0
        self.checking_db_moxa = 0
        self.checking_conn_moxa_zone = 0
        self.checking_conn_moxa_flt_A = 0
        self.checking_conn_moxa_flt_B = 0
        self.checking_rotary_zone_A = 0
        self.checking_rotary_leader = 0
        self.checking_seatbelt_flt_A = 0
        self.checking_rotary_flt_A = 0
        self.checking_stopping_flt_A = 0
        self.checking_seatbelt_flt_B = 0
        self.checking_rotary_flt_B = 0
        self.checking_stopping_flt_B = 0
        self.checking_all_cameras = 0
        self.checking_internet_stmp = 0
        self._last_emitted_statuses = {}

        self._status_checks = (
            ("checking_db_general", self.checking_db_general_signal, self.get_signal_db_general_status),
            ("checking_db_moxa", self.checking_db_moxa_signal, self.get_signal_db_moxa_status),
            ("checking_conn_moxa_zone", self.checking_conn_moxa_zone_signal, self.get_signal_conn_moxa_zone_status),
            ("checking_conn_moxa_flt_A", self.checking_conn_moxa_flt_A_signal, self.get_signal_conn_moxa_flt_A_status),
            ("checking_conn_moxa_flt_B", self.checking_conn_moxa_flt_B_signal, self.get_signal_conn_moxa_flt_B_status),
            ("checking_rotary_zone_A", self.checking_rotary_zone_A_signal, self.get_signal_rotary_zone_A_status),
            ("checking_rotary_leader", self.checking_rotary_leader_signal, self.get_signal_rotary_leader_status),
            ("checking_seatbelt_flt_A", self.checking_seatbelt_flt_A_signal, self.get_signal_seatbelt_flt_A_status),
            ("checking_rotary_flt_A", self.checking_rotary_flt_A_signal, self.get_signal_rotary_flt_A_status),
            ("checking_stopping_flt_A", self.checking_stopping_flt_A_signal, self.get_signal_stopping_flt_A_status),
            ("checking_seatbelt_flt_B", self.checking_seatbelt_flt_B_signal, self.get_signal_seatbelt_flt_B_status),
            ("checking_rotary_flt_B", self.checking_rotary_flt_B_signal, self.get_signal_rotary_flt_B_status),
            ("checking_stopping_flt_B", self.checking_stopping_flt_B_signal, self.get_signal_stopping_flt_B_status),
            ("checking_all_cameras", self.checking_all_cameras_signal, self.get_signal_all_cameras_status),
            ("checking_internet_stmp", self.checking_internet_smtp_signal, self.get_signal_internet_stmp_status),
        )

    def run(self):
        while self._running and not self.isInterruptionRequested():
            for status_name, signal, check_status in self._status_checks:
                status = int(check_status())
                if self._last_emitted_statuses.get(status_name) != status:
                    signal.emit(status)
                    self._last_emitted_statuses[status_name] = status

            self.msleep(max(200, int(self.interval_ms)))

    def stop(self):
        self._running = False
        self.requestInterruption()
        self.wait()

    def _read_signal(self, key):
        try:
            device_name = get_signal_device(key)
            signal_table = get_table_config("table_signal")
        except ValueError as error:
            logging.error("%s", error)
            return None
        result = BackConnectionDatabase().fetch_rows(
            f"SELECT FSIGNAL FROM {signal_table} WHERE [FDEVICES] = ?",
            (device_name,),
        )
        if result is None:
            logging.error("Failed to query signal device %s.", device_name)
        elif not result:
            logging.error("Signal device %s was not found in %s.", device_name, signal_table)
        return result
        
    # ==========================================================================
    # checking_db_general
    # ==========================================================================
    def get_signal_db_general_status(self):
        try:
            result = self._read_signal("db_general")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_db_general = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No database general status found in the database.")
                self.checking_db_general = 0

            return self.checking_db_general
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting database general status")
            return 0
        
    # ==========================================================================
    # checking_db_moxa
    # ==========================================================================
    def get_signal_db_moxa_status(self):
        try:
            result = self._read_signal("db_moxa")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_db_moxa = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No database moxa status found in the database.")
                self.checking_db_moxa = 0

            return self.checking_db_moxa
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting database moxa status")
            return 0
        
    # ==========================================================================
    # Checking connection moxa zone
    # ==========================================================================
    def get_signal_conn_moxa_zone_status(self):
        try:
            result = self._read_signal("conn_moxa_zone")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_conn_moxa_zone = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No moxa zone status found in the database.")
                self.checking_conn_moxa_zone = 0

            return self.checking_conn_moxa_zone
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting moxa zone status")
            return 0

    # ==========================================================================
    # Checking connection moxa forklift A
    # ==========================================================================
    def get_signal_conn_moxa_flt_A_status(self):
        try:
            result = self._read_signal("conn_moxa_flt_A")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_conn_moxa_flt_A = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No moxa forklift A status found in the database.")
                self.checking_conn_moxa_flt_A = 0

            return self.checking_conn_moxa_flt_A
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting moxa forklift A status")
            return 0
        
    # ==========================================================================
    # Checking connection moxa forklift B
    # ==========================================================================
    def get_signal_conn_moxa_flt_B_status(self):
        try:
            result = self._read_signal("conn_moxa_flt_B")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_conn_moxa_flt_B = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No moxa forklift B status found in the database.")
                self.checking_conn_moxa_flt_B = 0

            return self.checking_conn_moxa_flt_B
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting moxa forklift B status")
            return 0
        
    # ==========================================================================
    # Checking rotary zone A
    # ==========================================================================
    def get_signal_rotary_zone_A_status(self):
        try:
            result = self._read_signal("rotary_zone_A")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_rotary_zone_A = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal rotary zone A status found in the database.")
                self.checking_rotary_zone_A = 0

            return self.checking_rotary_zone_A
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting rotary zone A status")
            return 0
        
    # ==========================================================================
    # Checking rotary leader 
    # ==========================================================================
    def get_signal_rotary_leader_status(self):
        try:
            result = self._read_signal("rotary_leader")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_rotary_leader = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal rotary leader status found in the database.")
                self.checking_rotary_leader = 0

            return self.checking_rotary_leader
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting rotary leader status")
            return 0
        
    # ==========================================================================
    # Checking seat belt forklift A
    # ==========================================================================
    def get_signal_seatbelt_flt_A_status(self):
        try:
            result = self._read_signal("seatbelt_flt_A")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_seatbelt_flt_A = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal seatbelt FLT A status found in the database.")
                self.checking_seatbelt_flt_A = 0

            return self.checking_seatbelt_flt_A
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting seatbelt FLT A status")
            return 0
        
    # ==========================================================================
    # Checking rotary forklift A
    # ==========================================================================
    def get_signal_rotary_flt_A_status(self):
        try:
            result = self._read_signal("rotary_flt_A")
            if result is None:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to read rotary FLT A status from the database.")
                return self.checking_rotary_flt_A
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_rotary_flt_A = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal rotary FLT A status found in the database.")

            return self.checking_rotary_flt_A
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting rotary FLT A status")
            return self.checking_rotary_flt_A
        
    # ==========================================================================
    # Checking stopping forklift A
    # ==========================================================================
    def get_signal_stopping_flt_A_status(self):
        try:
            result = self._read_signal("stopping_flt_A")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_stopping_flt_A = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal stopping FLT A status found in the database.")
                self.checking_stopping_flt_A = 0

            return self.checking_stopping_flt_A
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting stopping FLT A status")
            return 0
        
    # ==========================================================================
    # Checking seat belt forklift B
    # ==========================================================================
    def get_signal_seatbelt_flt_B_status(self):
        try:
            result = self._read_signal("seatbelt_flt_B")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_seatbelt_flt_B = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal seatbelt FLT B status found in the database.")
                self.checking_seatbelt_flt_B = 0

            return self.checking_seatbelt_flt_B
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting seatbelt FLT B status")
            return 0
        
    # ==========================================================================
    # Checking rotary forklift B
    # ==========================================================================
    def get_signal_rotary_flt_B_status(self):
        try:
            result = self._read_signal("rotary_flt_B")
            if result is None:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Failed to read rotary FLT B status from the database.")
                return self.checking_rotary_flt_B
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_rotary_flt_B = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal rotary FLT B status found in the database.")

            return self.checking_rotary_flt_B
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting rotary FLT B status")
            return self.checking_rotary_flt_B
        
    # ==========================================================================
    # Checking stopping forklift B
    # ==========================================================================
    def get_signal_stopping_flt_B_status(self):
        try:
            result = self._read_signal("stopping_flt_B")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_stopping_flt_B = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal stopping FLT B status found in the database.")
                self.checking_stopping_flt_B = 0

            return self.checking_stopping_flt_B
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting stopping FLT B status")
            return 0
        
    # ==========================================================================
    # Checking connection camera [1,.. 8]
    # ==========================================================================
    def get_signal_all_cameras_status(self):
        try:
            result = self._read_signal("all_cameras")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.camera_status = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No camera status found in the database.")
                self.camera_status = 0

            return self.camera_status
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting camera status")
            return 0
        
        
    # ==========================================================================
    # Checking internet connection for smtp
    # ==========================================================================
    def get_signal_internet_stmp_status(self):
        try:
            result = self._read_signal("internet_smtp")
            if result:
                raw_value = result[0][0]
                try:
                    fsignals = int(raw_value)
                except (TypeError, ValueError):
                    fsignals = 1 if str(raw_value).strip().lower() in ("true", "on", "active", "yes") else 0

                self.checking_internet_smtp = 1 if fsignals == 1 else 0
            else:
                print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} No signal internet status found in the database.")
                self.checking_internet_smtp = 0

            return self.checking_internet_smtp
        except Exception:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error getting signal internet status")
            return 0

    """ UPDATE SIGNAL WHEN VIOLATION DETECTED """
    # =========================================================================
    # Update signal rotary forklift A in signal table database moxa, tabel TB_OUTPUT_FLT_A_M
    # =========================================================================
    def update_signal_rotary_flt_A(self, status=True):
        conn = None
        cursor = None
        try:
            device_fid = get_table_config("fid_rotary_flt_A")
            db_connection_moxa = BackConnectionDatabaseMoxa()
            conn = pyodbc.connect(
                db_connection_moxa._build_connection_string(),
                timeout=2,
            )
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE {get_table_config('table_moxa_output_flt_A')} SET FBIT_STATUS = ? WHERE FID = ?",
                (1 if status else 0, device_fid),
            )
            if cursor.rowcount == 0:
                print(
                    f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                    f"No rotary FLT A signal row found for FID {device_fid}"
                )
                return False

            conn.commit()
            return True
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating rotary FLT A signal: {error}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    # =========================================================================
    # Update FLT A stop output (FID 2) and all three MOXA zone outputs (FIDs 1-3).
    # =========================================================================
    def update_rotary_violation_zone_A(self, status):
        signal_value = 1 if status else 0
        conn = None
        cursor = None

        try:
            output_rows = (
                (get_table_config("table_moxa_output_flt_A"), get_table_config("fid_stopping_flt_A")),
                (get_table_config("table_moxa_output_zone"), get_table_config("fid_rotary_zone")),
                (get_table_config("table_moxa_output_zone"), get_table_config("fid_rotary_leader")),
            )
            db_connection_moxa = BackConnectionDatabaseMoxa()
            conn = pyodbc.connect(
                db_connection_moxa._build_connection_string(),
                timeout=2,
            )
            cursor = conn.cursor()
            for signal_table, device_fid in output_rows:
                cursor.execute(
                    f"UPDATE {signal_table} SET FBIT_STATUS = ? WHERE FID = ?",
                    (signal_value, device_fid),
                )
                if cursor.rowcount == 0:
                    print(
                        f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                        f"No {signal_table} row found for FID {device_fid}"
                    )
                    conn.rollback()
                    return False

            conn.commit()
            return True
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating zone A signals: {error}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    # =========================================================================
    # Update signal rotary forklift B in signal table database moxa, tabel TB_OUTPUT_FLT_B_M
    # =========================================================================
    def update_signal_rotary_flt_B(self, status=True):
        conn = None
        cursor = None
        try:
            device_fid = get_table_config("fid_rotary_flt_B")
            db_connection_moxa = BackConnectionDatabaseMoxa()
            conn = pyodbc.connect(
                db_connection_moxa._build_connection_string(),
                timeout=2,
            )
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE {get_table_config('table_moxa_output_flt_B')} SET FBIT_STATUS = ? WHERE FID = ?",
                (1 if status else 0, device_fid),
            )
            if cursor.rowcount == 0:
                print(
                    f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                    f"No rotary FLT B signal row found for FID {device_fid}"
                )
                return False

            conn.commit()
            return True
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating rotary FLT B signal: {error}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    # =========================================================================
    # Update FLT B stop output (FID 2) and all three MOXA zone outputs (FIDs 1-3).
    # =========================================================================
    def update_rotary_violation_zone_B(self, status):
        signal_value = 1 if status else 0
        conn = None
        cursor = None

        try:
            output_rows = (
                (get_table_config("table_moxa_output_flt_B"), get_table_config("fid_stopping_flt_B")),
                (get_table_config("table_moxa_output_zone"), get_table_config("fid_rotary_zone")),
                (get_table_config("table_moxa_output_zone"), get_table_config("fid_rotary_leader")),
            )
            db_connection_moxa = BackConnectionDatabaseMoxa()
            conn = pyodbc.connect(
                db_connection_moxa._build_connection_string(),
                timeout=2,
            )
            cursor = conn.cursor()
            for signal_table, device_fid in output_rows:
                cursor.execute(
                    f"UPDATE {signal_table} SET FBIT_STATUS = ? WHERE FID = ?",
                    (signal_value, device_fid),
                )
                if cursor.rowcount == 0:
                    print(
                        f"{GetTimestampColor.get_colored_timestamp('ERROR')} "
                        f"No {signal_table} row found for FID {device_fid}"
                    )
                    conn.rollback()
                    return False

            conn.commit()
            return True
        except Exception as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error updating zone B signals: {error}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    def reset_all_moxa_signals(self):
        results = (
            self.update_signal_rotary_flt_A(status=False),
            self.update_rotary_violation_zone_A(status=False),
            self.update_signal_rotary_flt_B(status=False),
            self.update_rotary_violation_zone_B(status=False),
        )
        return all(results)

# if __name__ == "__main__":
#     update_signal_moxa = BackStatusSignals()
    # update_signal_moxa.update_signal_rotary_flt_A()
    # update_signal_moxa.update_signal_zone_A(status=True)
    # update_signal_moxa.update_signal_rotary_flt_B()
    # update_signal_moxa.update_signal_zone_B(status=True)