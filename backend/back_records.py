from imports import *
from backend.back_database_connection_general import BackConnectionDatabase
from backend.back_signal_config import get_table_config

class BackRecords:
    """Database operations for the violation history (TB_H_HISTORY)."""

    RECORDS_QUERY = (
        "SELECT FID, FDATETIME_OCCURANCE, FDATETIME_UNLOCK, FDURATION, FCAMERAS, "
        "CASE WHEN FBLOOB_IMAGES IS NULL THEN 0 ELSE 1 END, "
        "CASE WHEN FBLOOB_VIDEOS IS NULL THEN 0 ELSE 1 END, "
        "FIMAGES, FVIDEOS, "
        "FVIOLATION_CODE, FZONE, FUNLOCKED_BY, FREASON, FDESCRIPTION "
        "FROM {table} {where} "
        "ORDER BY FDATETIME_UNLOCK DESC, FDATETIME_OCCURANCE DESC, FCAMERAS, FID"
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
    
    def fetch_records(self, filters=None):
        """Return TB_H_HISTORY rows (without blobs), or None on failure."""
        where, params = self._build_where(filters)
        query = self.RECORDS_QUERY.format(
            table=get_table_config("table_history"), where=where
        )
        return self.connection.fetch_rows(query, params)

    @staticmethod
    def _build_where(filters):
        """Build a parameterized WHERE clause from the filter dict.

        Supported keys: zone, camera, code, unlocked_by (exact match), keyword
        (reason/description contains), occurance_from/to and unlocked_from/to
        (datetime bounds, inclusive). Empty values are ignored.
        """
        filters = filters or {}
        conditions, params = [], []

        for key, column in (
            ("zone", "FZONE"),
            ("camera", "FCAMERAS"),
            ("code", "FVIOLATION_CODE"),
            ("unlocked_by", "FUNLOCKED_BY"),
        ):
            if filters.get(key):
                conditions.append(f"{column} = ?")
                params.append(filters[key])

        keyword = (filters.get("keyword") or "").strip()
        if keyword:
            escaped = keyword.replace("[", "[[]").replace("%", "[%]").replace("_", "[_]")
            conditions.append("(FREASON LIKE ? OR FDESCRIPTION LIKE ?)")
            params.extend([f"%{escaped}%"] * 2)

        for key, column, operator in (
            ("occurance_from", "FDATETIME_OCCURANCE", ">="),
            ("occurance_to", "FDATETIME_OCCURANCE", "<="),
            ("unlocked_from", "FDATETIME_UNLOCK", ">="),
            ("unlocked_to", "FDATETIME_UNLOCK", "<="),
        ):
            if filters.get(key) is not None:
                conditions.append(f"{column} {operator} ?")
                params.append(filters[key])

        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        return where, tuple(params)

    def fetch_filter_options(self):
        """Return distinct values for the filter choices, or None on failure."""
        options = {}
        for key, column in (
            ("zones", "FZONE"),
            ("cameras", "FCAMERAS"),
            ("codes", "FVIOLATION_CODE"),
            ("users", "FUNLOCKED_BY"),
        ):
            rows = self.connection.fetch_rows(
                f"SELECT DISTINCT {column} FROM {get_table_config('table_history')} "
                f"WHERE {column} IS NOT NULL ORDER BY {column}"
            )
            if rows is None:
                return None
            options[key] = [r[0] for r in rows]
        return options

    def fetch_cases(self, filters=None):
        """Return history grouped into cases, or None on failure.

        One case = violations that share the same zone and unlock time. Each case
        is a dict with zone, unlocked, occurance (earliest), duration (longest,
        seconds) and cameras (list of per-record dicts, each with its own
        occurance and duration).
        """
        rows = self.fetch_records(filters)
        if rows is None:
            return None

        cases = {}
        for (fid, occurred, unlocked, duration, camera, has_image, has_video,
             image_path, video_path, code, zone, unlocked_by, reason, description) in rows:
            key = (zone, unlocked)
            case = cases.get(key)
            if case is None:
                case = cases[key] = {
                    "zone": zone,
                    "occurance": occurred,
                    "unlocked": unlocked,
                    "duration": duration,
                    "cameras": [],
                }
            if occurred is not None and (case["occurance"] is None or occurred < case["occurance"]):
                case["occurance"] = occurred
            if duration is not None and (case["duration"] is None or duration > case["duration"]):
                case["duration"] = duration
            case["cameras"].append({
                "fid": fid,
                "occurance": occurred,
                "duration": duration,
                "camera": camera,
                "image_path": image_path,
                "video_path": video_path,
                "has_image": bool(has_image) or self._media_file_exists(image_path),
                "has_video": bool(has_video) or self._media_file_exists(video_path),
                "code": code,
                "zone": zone,
                "unlocked_by": unlocked_by,
                "reason": reason,
                "description": description,
            })
        return list(cases.values())

    @staticmethod
    def _chunks(ids, size=1000):
        """Split ids to stay under the SQL Server 2100 parameter limit."""
        ids = list(ids)
        for start in range(0, len(ids), size):
            yield ids[start:start + size]

    def delete_records(self, record_ids):
        """Delete TB_H_HISTORY rows by FID in one transaction. Return True on success."""
        record_ids = list(record_ids)
        if not record_ids:
            return True
        statements = []
        params = []
        table = get_table_config("table_history")
        for chunk in self._chunks(record_ids):
            statements.append(f"DELETE FROM {table} WHERE FID IN ({','.join('?' * len(chunk))});")
            params.extend(chunk)
        query = "SET XACT_ABORT ON; BEGIN TRAN; " + " ".join(statements) + " COMMIT;"
        return self.connection.execute_non_query(query, tuple(params))

    def update_reason(self, record_ids, reason):
        """Set FREASON on the given TB_H_HISTORY rows in one transaction. Return True on success."""
        record_ids = list(record_ids)
        if not record_ids:
            return True
        statements = []
        params = []
        table = get_table_config("table_history")
        for chunk in self._chunks(record_ids):
            statements.append(
                f"UPDATE {table} SET FREASON = ? WHERE FID IN ({','.join('?' * len(chunk))});"
            )
            params.append(reason)
            params.extend(chunk)
        query = "SET XACT_ABORT ON; BEGIN TRAN; " + " ".join(statements) + " COMMIT;"
        return self.connection.execute_non_query(query, tuple(params))

    EXPORT_HEADERS = [
        "CASE", "DATE & TIME (OCCURANCE)", "DATE & TIME (UN-LOCKED)", "DURATION (HH:MM:SS)",
        "CAMERAS", "IMAGES", "VIDEOS", "VIOLATION CODE", "ZONE", "UNLOCKED BY", "REASON", "DESCRIPTION",
    ]
    EXPORT_COLUMN_WIDTHS = (14, 22, 22, 18, 12, 36, 60, 16, 8, 16, 50, 40)
    IMAGE_COLUMN = 5
    EXPORT_ROW_HEIGHT = 120  # points; the image is scaled to fit the cell on screen only

    @staticmethod
    def _format_case(zone):
        zone = str(zone or "-").strip()
        if zone.lower().startswith("zone"):
            zone = zone[4:].strip() or "-"
        return f"Zone {zone.upper()}"

    @staticmethod
    def _format_duration(seconds):
        if seconds is None:
            return ""
        hours, rem = divmod(max(0, int(seconds)), 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    @staticmethod
    def _format_datetime(value):
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        return "" if value is None else str(value)

    def fetch_video_paths(self, record_ids):
        """Return {FID: FVIDEOS path} exactly as stored in the database."""
        paths = {}
        for chunk in self._chunks(record_ids):
            rows = self.connection.fetch_rows(
                f"SELECT FID, FVIDEOS FROM {get_table_config('table_history')} WHERE FID IN ({','.join('?' * len(chunk))})",
                tuple(chunk),
            )
            for fid, path in rows or []:
                paths[fid] = path or ""
        return paths

    def export_cases_xlsx(self, cases, file_path):
        """Write the given cases (as returned by fetch_cases) to a .xlsx file, one row per camera record.

        The IMAGES column embeds the original image bytes with Excel's "Place in Cell";
        VIDEOS holds the full path stored in the database. Return the number of exported records.
        """
        import io
        import xlsxwriter

        record_ids = [cam["fid"] for case in cases for cam in case["cameras"]]
        video_paths = self.fetch_video_paths(record_ids)

        workbook = xlsxwriter.Workbook(file_path)
        try:
            sheet = workbook.add_worksheet("History")
            header_fmt = workbook.add_format({"bold": True, "align": "center", "bg_color": "#D9D9D9", "border": 1})
            cell_fmt = workbook.add_format({"valign": "vcenter", "border": 1})
            for col, title in enumerate(self.EXPORT_HEADERS):
                sheet.write(0, col, title, header_fmt)
            for col, width in enumerate(self.EXPORT_COLUMN_WIDTHS):
                sheet.set_column(col, col, width)

            row = 1
            for case in cases:
                for cam in case["cameras"]:
                    data = self.fetch_record_blob(cam["fid"], "image") if cam["has_image"] else None
                    values = [
                        self._format_case(case["zone"]),
                        self._format_datetime(cam["occurance"]),
                        self._format_datetime(case["unlocked"]),
                        self._format_duration(cam["duration"]),
                        cam["camera"] or "",
                        None if data else "No image",
                        video_paths.get(cam["fid"], ""),
                        cam["code"] or "",
                        cam["zone"] or "",
                        cam["unlocked_by"] or "",
                        cam["reason"] or "",
                        cam["description"] or "",
                    ]
                    for col, value in enumerate(values):
                        if value is not None:
                            sheet.write(row, col, value, cell_fmt)
                    sheet.set_row(row, self.EXPORT_ROW_HEIGHT)
                    if data:
                        # Original bytes, no resize or recompression.
                        sheet.embed_image(
                            row, self.IMAGE_COLUMN, f"record_{cam['fid']}.jpg",
                            {"image_data": io.BytesIO(bytes(data)), "cell_format": cell_fmt},
                        )
                    row += 1
        finally:
            workbook.close()
        return row - 1
    def fetch_record_blob(self, record_id, media_type):
        """Fetch media bytes from the history blob, or its stored file path."""
        column = self.BLOB_COLUMNS.get(media_type)
        if column is None:
            raise ValueError(f"Unsupported history media type: {media_type}")

        path_column = "FIMAGES" if media_type == "image" else "FVIDEOS"
        rows = self.connection.fetch_rows(
            f"SELECT {column}, {path_column} FROM {get_table_config('table_history')} WHERE FID = ?",
            (record_id,),
        )
        if not rows:
            return None
        media_blob, media_path = rows[0]
        if media_blob:
            return bytes(media_blob)

        resolved_path = self._resolve_media_path(media_path)
        if resolved_path is None or not os.path.isfile(resolved_path):
            return None
        with open(resolved_path, "rb") as media_file:
            return media_file.read()

    @staticmethod
    def _resolve_media_path(media_path):
        if not media_path:
            return None
        path = os.fsdecode(media_path).strip()
        if not path:
            return None
        if os.path.isabs(path):
            return path
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(project_root, path)

    @classmethod
    def _media_file_exists(cls, media_path):
        path = cls._resolve_media_path(media_path)
        return path is not None and os.path.isfile(path)
