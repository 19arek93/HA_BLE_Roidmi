"""Constants for the Roidmi X20 Lite integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "roidmi_x20lite"
MANUFACTURER = "Roidmi"
MODEL = "X20 Lite"
DEFAULT_NAME = "Roidmi X20 Lite"

CONF_ADDRESS = "address"

DEFAULT_UPDATE_INTERVAL = timedelta(seconds=60)
COMMAND_TIMEOUT = 25

SERVICE_UUID = "0000ffd0-0000-1000-8000-00805f9b34fb"

CHAR_BATTERY = "0000ffd1-0000-1000-8000-00805f9b34fb"
CHAR_STATE = "0000ffd2-0000-1000-8000-00805f9b34fb"
CHAR_USAGE = "0000ffd3-0000-1000-8000-00805f9b34fb"
CHAR_VERSION = "0000ffd4-0000-1000-8000-00805f9b34fb"
CHAR_ERRORS = "0000ffd6-0000-1000-8000-00805f9b34fb"

READ_CHARACTERISTICS: dict[str, str] = {
    "FFD1": CHAR_BATTERY,
    "FFD2": CHAR_STATE,
    "FFD3": CHAR_USAGE,
    "FFD4": CHAR_VERSION,
    "FFD6": CHAR_ERRORS,
}

# FFD2 command frames (write without response)
CMD_RESET_FILTER = bytes([0xA2, 0x52])
CMD_SET_LOW_SPEED_PREFIX = bytes([0xA2, 0x51])

DEVICE_NAME_PREFIX = "ROIDMI"
