"""Roidmi cleaner BLE frame decoding (read-only helpers).

Frame layout observed on a tested Roidmi X20 Lite / ROIDMI NEX Vacuum (fw V0.0.6):
  data bytes followed by a 16-bit big-endian checksum:
    checksum = (len(frame) - 2) + sum(data bytes)
"""
from __future__ import annotations

from dataclasses import dataclass

STATE_NAMES = {
    0x51: "working",
    0x52: "closed",
    0x53: "standby",
    0x54: "charging",
    0x55: "charging",
}
SPEED_NAMES = {0x51: "Low", 0x52: "Medium", 0x53: "High"}
ERROR_NAMES = {
    0x51: "OK",
    0x52: "BrushBlocked",
    0x53: "BrushDischarge",
    0x54: "DustUnInstall",
    0x55: "DustFull",
    0x56: "TemperatureHigh",
    0xF9: "FilterExpired",
    0x3857: "MotorAbnormal",
}
# Low-speed power values from the vendor app (byte -> watts label)
LOW_SPEED_POWER_OPTIONS = {
    2550: "60W",
    3300: "80W",
    4200: "100W",
    4600: "110W",
    4950: "130W",
    5600: "150W",
    6450: "180W",
    7250: "200W",
    9500: "280W",
    10400: "300W",
    14000: "400W",
}
MIF_MAX_WORK_DURATION = 36000


def verify_frame(frame: bytes) -> bool:
    if len(frame) < 3:
        return False
    expected = (frame[-2] << 8) | frame[-1]
    total = (len(frame) - 2) + sum(frame[:-2])
    return (total & 0xFFFF) == expected


def err_name(code: int) -> str:
    if code == 0x54:
        # JS remaps brush==0x54 to MotorAbnormal
        return "MotorAbnormal"
    return ERROR_NAMES.get(code, f"Unknown(0x{code:02x})")


@dataclass
class RoidmiState:
    voltage: int | None = None
    battery: int | None = None
    screen_light_dur: int | None = None
    work_state: str | None = None
    speed: str | None = None
    numeric_display_type: int | None = None
    low_speed_power: int | None = None
    total_use_seconds: int | None = None
    total_clean_seconds: int | None = None
    hepa_used_seconds: int | None = None
    mcu_version: str | None = None
    firmware_version: str | None = None
    ui_version: str | None = None
    ui_theme_version: int | None = None
    dust_error: str | None = None
    brush_error: str | None = None
    dust_full_error: str | None = None
    temp_error: str | None = None

    @property
    def low_speed_power_label(self) -> str | None:
        if self.low_speed_power is None:
            return None
        return LOW_SPEED_POWER_OPTIONS.get(self.low_speed_power, f"{self.low_speed_power}")

    @property
    def filter_remaining_pct(self) -> int | None:
        if self.hepa_used_seconds is None:
            return None
        if self.hepa_used_seconds < 0:
            return 0
        if self.hepa_used_seconds == 0:
            return 100
        return int(max(0.0, 1.0 - self.hepa_used_seconds / MIF_MAX_WORK_DURATION) * 100)

    @property
    def error(self) -> str | None:
        codes = [c for c in (self.dust_error, self.brush_error, self.dust_full_error, self.temp_error) if c]
        if not codes:
            return None
        for c in codes:
            if c != "OK":
                return c
        if self.filter_remaining_pct == 0:
            return "FilterExpired"
        return "OK"


def apply_frame(state: RoidmiState, char_uuid_short: str, frame: bytes) -> list[str]:
    """Update state from a frame; return human-readable changes."""
    changes: list[str] = []
    if not frame:
        return changes
    if char_uuid_short == "FFD4":
        if frame[0] != 0xA4:
            return changes
        data = frame[:-2] if verify_frame(frame) else frame
        mcu = data[1:7].decode("ascii", errors="replace").strip("\x00 ")
        fw = data[7:13].decode("ascii", errors="replace").strip("\x00 ")
        ui = data[13:19].decode("ascii", errors="replace").strip("\x00 ") if len(data) >= 19 else ""
        state.mcu_version, state.firmware_version, state.ui_version = mcu, fw, ui
        if len(data) >= 20:
            state.ui_theme_version = data[19]
        changes.append(f"versions mcu={mcu!r} fw={fw!r} ui={ui!r} theme={state.ui_theme_version}")
        return changes

    if not verify_frame(frame):
        changes.append(f"CHECKSUM FAILED for {char_uuid_short}: {frame.hex(' ')}")
        return changes

    data = frame[:-2]
    tag = data[0]
    if tag == 0x42 and char_uuid_short == "FFD1" and len(data) >= 4:
        state.voltage = (data[1] << 8) | data[2]
        state.battery = data[3]
        if len(data) >= 5:
            state.screen_light_dur = data[4]
        changes.append(f"battery={state.battery}% voltage={state.voltage} (screen_light_dur={state.screen_light_dur})")
    elif tag == 0xA2 and char_uuid_short == "FFD2" and len(data) >= 6:
        state.work_state = STATE_NAMES.get(data[1], f"unknown(0x{data[1]:02x})")
        state.speed = SPEED_NAMES.get(data[2], f"unknown(0x{data[2]:02x})")
        state.numeric_display_type = data[3]
        state.low_speed_power = (data[4] << 8) | data[5]
        changes.append(
            f"state={state.work_state} speed={state.speed} display_type={state.numeric_display_type} "
            f"low_speed_power={state.low_speed_power} ({state.low_speed_power_label})"
        )
    elif tag == 0xA3 and char_uuid_short == "FFD3" and len(data) >= 10:
        state.total_use_seconds = (data[1] << 16) | (data[2] << 8) | data[3]
        state.total_clean_seconds = (data[4] << 16) | (data[5] << 8) | data[6]
        state.hepa_used_seconds = (data[7] << 16) | (data[8] << 8) | data[9]
        changes.append(
            f"total_use={state.total_use_seconds}s total_clean={state.total_clean_seconds}s "
            f"hepa_used={state.hepa_used_seconds}s filter_left={state.filter_remaining_pct}%"
        )
    elif tag == 0xA6 and char_uuid_short == "FFD6" and len(data) >= 5:
        state.dust_error = err_name(data[1])
        state.brush_error = err_name(data[2])
        state.dust_full_error = err_name(data[3])
        state.temp_error = err_name(data[4])
        changes.append(
            f"errors dust={state.dust_error} brush={state.brush_error} "
            f"dust_full={state.dust_full_error} temp={state.temp_error} -> {state.error}"
        )
    return changes


def format_state(state: RoidmiState) -> str:
    lines = [
        f"battery: {state.battery}%   voltage: {state.voltage}   state: {state.work_state}   speed: {state.speed}",
        f"low_speed_power: {state.low_speed_power} ({state.low_speed_power_label})   display_type: {state.numeric_display_type}   screen_light_dur: {state.screen_light_dur}",
        f"total_use: {state.total_use_seconds}s ({_hms(state.total_use_seconds)})   total_clean: {state.total_clean_seconds}s ({_hms(state.total_clean_seconds)})",
        f"filter_used: {state.hepa_used_seconds}s ({_hms(state.hepa_used_seconds)})   filter_left: {state.filter_remaining_pct}%",
        f"versions: mcu={state.mcu_version} firmware={state.firmware_version} ui={state.ui_version} theme={state.ui_theme_version}",
        f"errors: dust={state.dust_error} brush={state.brush_error} dust_full={state.dust_full_error} temp={state.temp_error} -> {state.error}",
    ]
    return "\n".join(lines)


def _hms(seconds: int | None) -> str:
    if seconds is None:
        return "-"
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h{m:02d}m{s:02d}s"
