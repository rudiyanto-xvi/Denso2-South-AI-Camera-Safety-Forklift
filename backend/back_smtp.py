import logging
import os
import re
import smtplib
import socket
from email.message import EmailMessage


class BackSMTP:
    """Validate SMTP connectivity and send a test message."""

    EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

    def __init__(self, env_path=None):
        self.env_path = env_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "configs/.env"
        )
        self.config = self._load_env()

        self.host = self.config.get("SMTP_SERVER", "smtp.gmail.com")
        self.port = self._get_int("SMTP_PORT", 587)
        self.sender_email = self.config.get("EMAIL_SENDER", "")
        self.password = self.config.get("EMAIL_PASSWORD", "")
        self.receiver_email = self.config.get("EMAIL_RECEIVER", "")
        self.timeout = self._get_int("SMTP_TIMEOUT", 60)
        self.use_tls = self.config.get("SMTP_USE_TLS", "true").lower() in {
            "1", "true", "yes", "on"
        }

    def _load_env(self):
        """Load simple KEY=VALUE entries without requiring python-dotenv."""
        values = {}
        try:
            with open(self.env_path, "r", encoding="utf-8") as env_file:
                for raw_line in env_file:
                    line = raw_line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    values[key.strip()] = value.strip().strip('"').strip("'")
        except OSError as error:
            logging.error("Unable to load SMTP .env file: %s", error)

        return {**values, **{key: value for key, value in os.environ.items() if key.startswith("SMTP_")}}

    def _get_int(self, key, default):
        try:
            return int(self.config.get(key, default))
        except (TypeError, ValueError):
            return default

    def _validate_config(self):
        if not self.sender_email or not self.is_valid_email(self.sender_email):
            return False, "SMTP sender email is missing or invalid"
        if not self.receiver_email or not self.is_valid_email(self.receiver_email):
            return False, "SMTP receiver email is missing or invalid"
        if not self.password:
            return False, "SMTP password is missing; use a Gmail App Password"
        if not self.host or self.port <= 0:
            return False, "SMTP host or port is invalid"
        return True, "SMTP configuration is valid"

    @classmethod
    def is_valid_email(cls, email):
        return bool(email and cls.EMAIL_PATTERN.fullmatch(email.strip()))

    def check_internet_connection(self):
        """Check whether the configured SMTP host is reachable."""
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout):
                return True, f"Internet connection to {self.host}:{self.port} is available"
        except (OSError, socket.timeout) as error:
            return False, f"Cannot reach SMTP server {self.host}:{self.port}: {error}"

    def test_connection(self):
        """Validate config, internet access, SMTP authentication, and email delivery."""
        return self.send_email()

    def send_email(self):
        """Authenticate with SMTP and send a test email to the configured receiver."""
        config_ok, config_message = self._validate_config()
        if not config_ok:
            return False, config_message

        internet_ok, internet_message = self.check_internet_connection()
        if not internet_ok:
            return False, internet_message

        message = EmailMessage()
        message["Subject"] = "SMTP Connection Test - AI Camera Safety Forklift"
        message["From"] = self.sender_email
        message["To"] = self.receiver_email
        message.set_content(
            "This is an automated SMTP connection test from AI Camera Safety Forklift."
        )

        try:
            with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as smtp:
                smtp.ehlo()
                if self.use_tls:
                    smtp.starttls()
                    smtp.ehlo()
                smtp.login(self.sender_email, self.password)
                smtp.send_message(message)
            return True, f"Test email sent to {self.receiver_email}"
        except (smtplib.SMTPException, OSError) as error:
            logging.error("SMTP test failed: %s", error)
            return False, f"SMTP test failed: {error}"

    def message_email_function_test(self, message, image_attachments=()):
        """Send a function-test report with optional JPEG image attachments."""
        config_ok, config_message = self._validate_config()
        if not config_ok:
            return False, config_message

        internet_ok, internet_message = self.check_internet_connection()
        if not internet_ok:
            return False, internet_message

        email = EmailMessage()
        email["Subject"] = "Function Test Report - AI Camera Safety Forklift"
        email["From"] = self.sender_email
        email["To"] = self.receiver_email
        email.set_content(str(message))
        for attachment in image_attachments:
            if (
                not isinstance(attachment, (tuple, list))
                or len(attachment) != 2
                or not isinstance(attachment[0], str)
                or not isinstance(attachment[1], bytes)
            ):
                return False, "Invalid function-test image attachment."
            filename, image_bytes = attachment
            email.add_attachment(
                image_bytes,
                maintype="image",
                subtype="jpeg",
                filename=filename,
            )

        try:
            with smtplib.SMTP(
                self.host, self.port, timeout=self.timeout
            ) as smtp:
                smtp.ehlo()
                if self.use_tls:
                    smtp.starttls()
                    smtp.ehlo()
                smtp.login(self.sender_email, self.password)
                smtp.send_message(email)
            return True, f"Function test report sent to {self.receiver_email}"
        except (smtplib.SMTPException, OSError) as error:
            logging.error("Function test report delivery failed: %s", error)
            return False, f"Function test report delivery failed: {error}"