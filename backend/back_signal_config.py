import json
import os
import re


TABLE_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "configs",
    "config_tables.json",
)

SIGNAL_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "configs",
    "config_signals.json",
)
INT_MAX = 2147483647
_IDENTIFIER_PATTERN = r"[A-Za-z_][A-Za-z0-9_]{0,127}(?:\.[A-Za-z_][A-Za-z0-9_]{0,127})?"

def get_signal_device(key):
    devices = get_table_config("devices")
    device = devices.get(key) if isinstance(devices, dict) else None
    if not isinstance(device, str) or not device.strip():
        raise ValueError(f"Missing or invalid devices.{key} in {TABLE_CONFIG_PATH}")
    return device.strip()

def validate_config_value(key, value):
    """Raise ValueError when a table_* or fid_* value is not safe to use."""
    if value is None:
        raise ValueError(f"Missing or invalid {key}")
    if key.startswith("table_") and (
        not isinstance(value, str) or not re.fullmatch(_IDENTIFIER_PATTERN, value)
    ):
        raise ValueError(f"Missing or invalid {key}")
    if key.startswith("fid_") and (
        isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= INT_MAX
    ):
        raise ValueError(f"Missing or invalid {key}")

def validate_devices(devices):
    if not isinstance(devices, dict):
        raise ValueError("devices must be an object")
    for name, device in devices.items():
        if not isinstance(device, str) or not device.strip():
            raise ValueError(f"Missing or invalid devices.{name}")

def read_json_config(path):
    with open(path, "r", encoding="utf-8-sig") as config_file:
        config = json.load(config_file)
    if not isinstance(config, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return config

def write_json_config(path, config):
    """Write the config atomically so a failed save never truncates the file."""
    temp_path = f"{path}.tmp"
    with open(temp_path, "w", encoding="utf-8") as config_file:
        json.dump(config, config_file, indent=4)
        config_file.write("\n")
    os.replace(temp_path, path)

def get_table_config(key):
    try:
        with open(TABLE_CONFIG_PATH, "r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot load table config {TABLE_CONFIG_PATH}: {error}") from error

    value = config.get(key) if isinstance(config, dict) else None
    try:
        validate_config_value(key, value)
    except ValueError as error:
        raise ValueError(f"{error} in {TABLE_CONFIG_PATH}") from error
    return value