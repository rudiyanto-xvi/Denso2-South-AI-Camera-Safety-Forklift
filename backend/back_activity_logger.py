import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime


class ActivityLogger:
    """
    Logger helper for recording application activities, particularly login attempts,
    into 'logs/activity.log'.
    """
    _logger = None

    @classmethod
    def get_log_file_path(cls):
        """Get the absolute path to logs/activity.log."""
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(backend_dir)
        log_dir = os.path.join(project_root, "logs")
        os.makedirs(log_dir, exist_ok=True)
        return os.path.join(log_dir, "activity.log")

    @classmethod
    def get_logger(cls):
        """Get or initialize the activity logger instance."""
        if cls._logger is not None:
            return cls._logger

        log_file = cls.get_log_file_path()

        logger = logging.getLogger("ai_camera_activity_logger")
        logger.setLevel(logging.INFO)
        logger.propagate = False

        if not logger.handlers:
            handler = RotatingFileHandler(
                log_file,
                maxBytes=10 * 1024 * 1024,  # 10 MB per log file
                backupCount=5,
                encoding="utf-8",
            )
            formatter = logging.Formatter(
                "%(asctime)s [%(levelname)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        cls._logger = logger
        return cls._logger

    @classmethod
    def log_login_success(cls, barcode, user=None, role=None, message="Access Granted for Function Test", action="LOGIN SUCCESS"):
        """Record a successful login event in logs/activity.log."""
        logger = cls.get_logger()
        user_name = (user.get("name") if isinstance(user, dict) else None) or "Unknown"
        username = (user.get("username") if isinstance(user, dict) else None) or "Unknown"
        user_role = role or (user.get("frole") if isinstance(user, dict) else "Unknown")

        log_msg = (
            f"{action} - Barcode: {barcode} - Username: {username} - "
            f"Name: {user_name} - Role: {user_role} - Message: {message}"
        )
        logger.info(log_msg)

    @classmethod
    def log_login_failed(cls, barcode, reason, user=None, role=None, is_error=False, action="LOGIN FAILED"):
        """Record a failed login event in logs/activity.log."""
        logger = cls.get_logger()
        parts = [f"{action} - Barcode: {barcode}"]

        if user and isinstance(user, dict):
            username = user.get("username")
            user_name = user.get("name")
            if username:
                parts.append(f"Username: {username}")
            if user_name:
                parts.append(f"Name: {user_name}")

        if role:
            parts.append(f"Role: {role}")
        elif user and isinstance(user, dict) and user.get("frole"):
            parts.append(f"Role: {user.get('frole')}")

        parts.append(f"Reason: {reason}")
        log_msg = " - ".join(parts)

        if is_error:
            logger.error(log_msg)
        else:
            logger.warning(log_msg)

    @classmethod
    def log_activity(cls, level, message):
        """Generic activity log entry."""
        logger = cls.get_logger()
        lvl = getattr(logging, str(level).upper(), logging.INFO)
        logger.log(lvl, message)
