from imports import *
# from datetime import datetime

class GetTimestampColor:
    def __init__(self):
        pass

    @staticmethod
    def get_timestamp():
        """Get current timestamp in 'YYYY-MM-DD HH:MM:SS' format"""
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    @staticmethod
    def text_info_color(log_level):
        """
        Get color code for different log levels
        
        Args:
            log_level (str): Log level (ERROR, INFO, WARNING, DEBUG, CRITICAL)
            
        Returns:
            str: ANSI color code for the log level
        """
        colors = {
            'ERROR': '\033[91m',    # Red
            'INFO': '\033[92m',     # Green
            'WARNING': '\033[93m',  # Yellow
            'RESET': '\033[0m',      # Reset to default
            'DEBUG': '\033[94m',    # Blue
            'CRITICAL': '\033[95m'  # Magenta
        }
        
        return colors.get(log_level.upper(), colors['RESET'])
    
    @staticmethod
    def get_colored_timestamp(log_level="INFO"):
        """Get colored timestamp with log level"""
        color = GetTimestampColor.text_info_color(log_level)
        reset = GetTimestampColor.text_info_color('RESET')
        timestamp = GetTimestampColor.get_timestamp()
        return f"{color}{timestamp} [{log_level}]{reset}"
    
    # for log message in log box with timestamp and color
    @staticmethod
    def get_colored_log_message(message, log_level="INFO"):
        """Get colored log message with timestamp and log level"""
        colored_timestamp = GetTimestampColor.get_colored_timestamp(log_level)
        return f"{colored_timestamp} {message}"