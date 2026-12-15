from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_signal_config import get_table_config


class BackDataViolation:
    """Database operations used by the violation dialog."""

    VIOLATIONS_QUERY = (
        "SELECT FID, FDATETIME_OCCURANCE, FCAMERAS, FZONE, "
        "FVIOLATION_CODE, FDESCRIPTION "
        "FROM {table} "
        "ORDER BY FZONE, FDATETIME_OCCURANCE DESC, FID DESC"
    )
    BLOB_COLUMNS = {
        "image": "FBLOOB_IMAGES",
        "video": "FBLOOB_VIDEOS",
    }

    def __init__(self, host=None, user=None, password=None, database=None, port=None):
        self.connection = BackConnectionDatabase(
            server=host,
            user=user,
            password=password,
            database=database,
            port=port,
        )

    def connection_db_general(self):
        return self.connection.check_connection()

    def disconnect_db_general(self):
        if self.connection.isRunning():
            self.connection.stop()
        return True

    def fetch_violations(self):
        return self.connection.fetch_rows(
            self.VIOLATIONS_QUERY.format(table=get_table_config("table_violation"))
        )

    def fetch_violation_blob(self, violation_id, media_type):
        """Fetch image/video bytes for a violation using a fixed column allowlist."""
        column = self.BLOB_COLUMNS.get(media_type)
        if column is None:
            raise ValueError(f"Unsupported violation media type: {media_type}")

        rows = self.connection.fetch_rows(
            f"SELECT {column} FROM {get_table_config('table_violation')} WHERE FID = ?",
            (violation_id,),
        )
        if not rows or rows[0][0] is None:
            return None
        return bytes(rows[0][0])
    
    
    # Move TB_H_VIOLATION data to TB_H_HISTORY
    def move_to_history(self, reason, unlocked_by, violation_ids=None):
        """Move violations to TB_H_HISTORY in one transaction.

        FDATETIME_UNLOCK = now, FDURATION = seconds from occurrence to unlock,
        FUNLOCKED_BY = unlocked_by, FREASON = reason; the other columns are copied.
        violation_ids limits the move to those FIDs (None moves every violation).
        Return True on success.
        """
        if violation_ids is not None:
            violation_ids = list(violation_ids)
            if not violation_ids:
                return True
            where = "WHERE FID IN ({})".format(",".join("?" * len(violation_ids)))
            id_params = tuple(violation_ids)
        else:
            where, id_params = "", ()

        history_table = get_table_config("table_history")
        violation_table = get_table_config("table_violation")
        query = f"""
            SET XACT_ABORT ON;
            SET NOCOUNT ON;
            DECLARE @now DATETIME = GETDATE();
            BEGIN TRAN;
            INSERT INTO {history_table} (
                FDATETIME_OCCURANCE, FDATETIME_UNLOCK, FDURATION, FCAMERAS, FIMAGES, FVIDEOS,
                FBLOOB_IMAGES, FBLOOB_VIDEOS, FVIOLATION_CODE, FZONE, FUNLOCKED_BY, FREASON, FDESCRIPTION
            )
            SELECT
                FDATETIME_OCCURANCE, @now, DATEDIFF(SECOND, FDATETIME_OCCURANCE, @now), FCAMERAS, FIMAGES, FVIDEOS,
                FBLOOB_IMAGES, FBLOOB_VIDEOS, FVIOLATION_CODE, FZONE, ?, ?, FDESCRIPTION
            FROM {violation_table} {where};
            DELETE FROM {violation_table} {where};
            COMMIT;
        """
        params = (unlocked_by, reason) + id_params + id_params
        return self.connection.execute_non_query(query, params)


# Keep imports from older code working while callers migrate to the clearer name.
BackSaveViolation = BackDataViolation
