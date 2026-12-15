"""Protocol decoder for Roidmi / Xiaomi cordless vacuums using service FFD0.

The frames and behavior were verified on a tested Roidmi unit (BLE firmware
V0.0.6, MCU V0.1.3) and are based on the publicly documented Roidmi cleaner
family protocol (devbis/ble2mqtt, MIT; Xiaomi Home plugin roidmi.cleaner.v382
used as reference only). Other models may differ and are tracked in
docs/COMPATIBILITY.md.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace

STATE_NAMES = {
    0x51: "working",
    0x52: "closed",
    0x53: "standby",
    0x54: "charging",
    0x55: "charging",
}
SPEED_NAMES = {0x51: "Low", 0x52: "Medium", 0x53: "High"}
LOW_SPEED_POWER_OPTIONS = {
    2550: "60 W",
    3300: "80 W",
    4200: "100 W",
    4600: "110 W",
    4950: "130 W",
    5600: "150 W",
    6450: "180 W",
    7250: "200 W",
    9500: "280 W",
    10400: "300 W",
    14000: "400 W",
}
LOW_SPEED_POWER_VALUES = {label: raw for raw, label in LOW_SPEED_POWER_OPTIONS.items()}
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
# Filter lifetime used by the vendor app (10 hours).
FILTER_MAX_SECONDS = 36000

# Estimated 8S Li-ion pack voltage -> state of charge (%).
# The tested unit does not report a usable state-of-charge byte (FFD1 byte 3
# was always 0x00), so the percentage is estimated from the pack voltage. The
# curve is empirical, based on the public Gadgetbridge Roidmi F8 curve and
# adjusted for the full-charge voltage observed on the tested unit (~33.6 V).
# It is an estimate, not a measurement - especially under motor load.
BATTERY_CURVE: tuple[tuple[float, float], ...] = (
    (28.58, 0.0),
    (29.08, 20.0),
    (29.60, 38.0),
    (30.00, 45.0),
    (30.40, 50.0),
    (30.80, 58.0),
    (31.20, 64.0),
    (31.60, 72.0),
    (32.00, 82.0),
    (32.40, 92.0),
    (32.80, 97.0),
    (33.60, 100.0),
)


def verify_frame(frame: bytes) -> bool:
    """Validate the additive checksum of a Roidmi FFD0 frame."""
    if len(frame) < 4:
        return False
    expected = (frame[-2] << 8) | frame[-1]
    total = (len(frame) - 2) + sum(frame[:-2])
    return (total & 0xFFFF) == expected


def estimate_battery_percent(voltage_v: float | None) -> int | None:
    """Estimate the state of charge from the pack voltage."""
    if voltage_v is None or voltage_v <= 0:
        return None
    if voltage_v <= BATTERY_CURVE[0][0]:
        return 0
    if voltage_v >= BATTERY_CURVE[-1][0]:
        return 100
    for (v0, p0), (v1, p1) in itertools.pairwise(BATTERY_CURVE):
        if voltage_v < v1:
            return round(p0 + (voltage_v - v0) / (v1 - v0) * (p1 - p0))
    return 100


def error_name(code: int | None) -> str | None:
    """Return the human-readable name of an error code."""
    if code is None:
        return None
    if code == 0x54:
        # The vendor app reports 0x54 in the brush slot as MotorAbnormal.
        return "MotorAbnormal"
    return ERROR_NAMES.get(code, f"Unknown(0x{code:02x})")


@dataclass
class RoidmiData:
    """Decoded state of one Roidmi-family cordless vacuum cleaner."""

    voltage_raw: int | None = None
    raw_battery_percent: int | None = None
    screen_light_duration: int | None = None
    work_state_code: int | None = None
    speed_code: int | None = None
    numeric_display_type: int | None = None
    low_speed_power: int | None = None
    # Raw counter from FFD3 bytes 1..3. The vendor code calls this
    # "deviceTotalUseSeconds", but on the tested unit it advanced roughly one
    # unit per three seconds of motor run, so it is kept as a raw counter.
    total_use_counter: int | None = None
    total_clean_seconds: int | None = None
    hepa_used_seconds: int | None = None
    mcu_version: str | None = None
    firmware_version: str | None = None
    ui_version: str | None = None
    dust_error_code: int | None = None
    brush_error_code: int | None = None
    dust_full_error_code: int | None = None
    temp_error_code: int | None = None
    supported_characteristics: tuple[str, ...] | None = None

    def apply_frame(self, short_uuid: str, frame: bytes) -> bool:
        """Apply a raw frame; return True when it contained valid data."""
        if not frame:
            return False

        if short_uuid == "FFD4":
            if frame[0] != 0xA4:
                return False
            data = frame
            self.mcu_version = data[1:7].decode("ascii", errors="replace").strip("\x00 ")
            self.firmware_version = (
                data[7:13].decode("ascii", errors="replace").strip("\x00 ")
            )
            if len(data) >= 19:
                self.ui_version = (
                    data[13:19].decode("ascii", errors="replace").strip("\x00 ")
                )
            return True

        if not verify_frame(frame):
            # FFD2 can contain a short echo of the last command (e.g. a2 52)
            # after a write; ignore it and keep the last known state.
            return False

        data = frame[:-2]
        tag = data[0]

        if tag == 0x42 and short_uuid == "FFD1" and len(data) >= 4:
            self.voltage_raw = (data[1] << 8) | data[2]
            self.raw_battery_percent = data[3]
            if len(data) >= 5:
                self.screen_light_duration = data[4]
            return True

        if tag == 0xA2 and short_uuid == "FFD2" and len(data) >= 6:
            self.work_state_code = data[1]
            self.speed_code = data[2]
            self.numeric_display_type = data[3]
            self.low_speed_power = (data[4] << 8) | data[5]
            return True

        if tag == 0xA3 and short_uuid == "FFD3" and len(data) >= 10:
            self.total_use_counter = (data[1] << 16) | (data[2] << 8) | data[3]
            self.total_clean_seconds = (data[4] << 16) | (data[5] << 8) | data[6]
            self.hepa_used_seconds = (data[7] << 16) | (data[8] << 8) | data[9]
            return True

        if tag == 0xA6 and short_uuid == "FFD6" and len(data) >= 5:
            self.dust_error_code = data[1]
            self.brush_error_code = data[2]
            self.dust_full_error_code = data[3]
            self.temp_error_code = data[4]
            return True

        return False

    def copy(self) -> RoidmiData:
        """Return a shallow copy of the current state."""
        return replace(self)

    @property
    def voltage_v(self) -> float | None:
        """Pack voltage in volts."""
        if self.voltage_raw is None:
            return None
        return round(self.voltage_raw / 100, 2)

    @property
    def work_state(self) -> str | None:
        """Human-readable working state."""
        if self.work_state_code is None:
            return None
        return STATE_NAMES.get(self.work_state_code, f"unknown(0x{self.work_state_code:02x})")

    @property
    def speed(self) -> str | None:
        """Human-readable suction speed."""
        if self.speed_code is None:
            return None
        return SPEED_NAMES.get(self.speed_code, f"unknown(0x{self.speed_code:02x})")

    @property
    def low_speed_power_label(self) -> str | None:
        """Low-speed power as shown by the vendor app."""
        if self.low_speed_power is None:
            return None
        return LOW_SPEED_POWER_OPTIONS.get(self.low_speed_power, f"{self.low_speed_power}")

    @property
    def is_charging(self) -> bool | None:
        """Whether the vacuum reports charging."""
        if self.work_state_code is None:
            return None
        return self.work_state_code in (0x54, 0x55)

    @property
    def battery_percent(self) -> int | None:
        """Battery percentage: reported value when sane, else voltage estimate."""
        if self.raw_battery_percent is not None and self.raw_battery_percent > 0:
            return min(self.raw_battery_percent, 100)
        return estimate_battery_percent(self.voltage_v)

    @property
    def battery_is_estimated(self) -> bool:
        """Whether the battery percentage is derived from voltage."""
        return self.raw_battery_percent is None or self.raw_battery_percent <= 0

    @property
    def filter_remaining_percent(self) -> int | None:
        """Remaining HEPA filter life in percent."""
        if self.hepa_used_seconds is None:
            return None
        if self.hepa_used_seconds < 0:
            return 0
        if self.hepa_used_seconds == 0:
            return 100
        remaining = 100 - (self.hepa_used_seconds / FILTER_MAX_SECONDS * 100)
        return int(max(0, min(100, round(remaining))))

    @property
    def filter_used_hours(self) -> float | None:
        """HEPA filter usage in hours."""
        if self.hepa_used_seconds is None:
            return None
        return round(self.hepa_used_seconds / 3600, 2)

    @property
    def total_clean_hours(self) -> float | None:
        """Total motor/cleaning time in hours (shown by the vendor app)."""
        if self.total_clean_seconds is None:
            return None
        return round(self.total_clean_seconds / 3600, 2)

    @property
    def cleaned_area_m2_estimate(self) -> int | None:
        """Estimated cleaned area in m² (vendor app: 0.8 m² per cleaning minute)."""
        if self.total_clean_seconds is None:
            return None
        return int(self.total_clean_seconds / 60 * 0.8)

    @property
    def active_errors(self) -> list[str]:
        """List of active device errors, including filter expiry."""
        errors: list[str] = []
        for code in (
            self.dust_error_code,
            self.brush_error_code,
            self.dust_full_error_code,
            self.temp_error_code,
        ):
            name = error_name(code)
            if name is not None and name != "OK" and name not in errors:
                errors.append(name)
        if self.filter_remaining_percent == 0:
            errors.append("FilterExpired")
        return errors

    @property
    def has_error(self) -> bool | None:
        """Whether any error is active; None when no status is known yet."""
        if self.dust_error_code is None and self.hepa_used_seconds is None:
            return None
        return bool(self.active_errors)

    @property
    def error_summary(self) -> str | None:
        """Comma-separated active errors or OK."""
        if self.has_error is None:
            return None
        return ", ".join(self.active_errors) if self.active_errors else "OK"
