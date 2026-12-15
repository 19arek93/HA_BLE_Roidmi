"""Tests for the Roidmi cordless vacuum frame decoder using captured frames."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

_PROTOCOL_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "roidmi_cordless_vacuum"
    / "protocol.py"
)
_spec = importlib.util.spec_from_file_location("roidmi_protocol_under_test", _PROTOCOL_PATH)
assert _spec is not None and _spec.loader is not None
_protocol = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _protocol
_spec.loader.exec_module(_protocol)

RoidmiData = _protocol.RoidmiData
estimate_battery_percent = _protocol.estimate_battery_percent
verify_frame = _protocol.verify_frame


class RoidmiProtocolTests(unittest.TestCase):
    """Test parsing of frames captured from a real tested Roidmi vacuum."""

    def test_checksums(self) -> None:
        self.assertTrue(verify_frame(bytes.fromhex("42 0c c0 00 00 00 01 14")))
        self.assertTrue(verify_frame(bytes.fromhex("a2 54 51 00 09 f6 02 4c")))
        self.assertTrue(verify_frame(bytes.fromhex("a3 02 f4 45 07 33 c7 00 00 00 02 e9")))
        self.assertFalse(verify_frame(bytes.fromhex("a2 52")))

    def test_battery_voltage_and_estimate(self) -> None:
        data = RoidmiData()
        self.assertTrue(data.apply_frame("FFD1", bytes.fromhex("42 0c c0 00 00 00 01 14")))
        self.assertEqual(data.voltage_raw, 3264)
        self.assertEqual(data.voltage_v, 32.64)
        self.assertEqual(data.raw_battery_percent, 0)
        self.assertTrue(data.battery_is_estimated)
        self.assertGreaterEqual(data.battery_percent, 90)

    def test_state_and_command_echo(self) -> None:
        data = RoidmiData()
        state = bytes.fromhex("a2 54 51 00 09 f6 02 4c")
        self.assertTrue(data.apply_frame("FFD2", state))
        self.assertEqual(data.work_state, "charging")
        self.assertTrue(data.is_charging)
        self.assertEqual(data.speed, "Low")
        self.assertEqual(data.low_speed_power, 2550)

        # The device returns a short echo of the last FFD2 write. It must not
        # overwrite the last valid state.
        self.assertFalse(data.apply_frame("FFD2", bytes.fromhex("a2 52")))
        self.assertTrue(data.apply_frame("FFD2", bytes.fromhex("a2 53 51 00 09 f6 02 4b")))
        self.assertFalse(data.apply_frame("FFD2", bytes.fromhex("a2 51 0c e4")))
        self.assertEqual(data.work_state, "standby")
        self.assertEqual(data.low_speed_power, 2550)

    def test_filter_before_and_after_reset(self) -> None:
        data = RoidmiData()
        before = bytes.fromhex("a3 02 f4 36 07 33 9a 00 ae 01 03 5c")
        self.assertTrue(data.apply_frame("FFD3", before))
        self.assertEqual(data.hepa_used_seconds, 44545)
        self.assertEqual(data.filter_remaining_percent, 0)
        self.assertIn("FilterExpired", data.active_errors)

        after = bytes.fromhex("a3 02 f4 45 07 33 c7 00 00 00 02 e9")
        self.assertTrue(data.apply_frame("FFD3", after))
        self.assertEqual(data.hepa_used_seconds, 0)
        self.assertEqual(data.filter_remaining_percent, 100)
        self.assertNotIn("FilterExpired", data.active_errors)
        self.assertEqual(data.total_use_counter, 193605)
        self.assertEqual(data.total_clean_seconds, 472007)
        self.assertGreater(data.cleaned_area_m2_estimate, 6000)

    def test_low_speed_power_mapping(self) -> None:
        self.assertEqual(_protocol.LOW_SPEED_POWER_VALUES["60 W"], 2550)
        self.assertEqual(_protocol.LOW_SPEED_POWER_VALUES["80 W"], 3300)
        self.assertEqual(_protocol.LOW_SPEED_POWER_VALUES["100 W"], 4200)

    def test_versions(self) -> None:
        data = RoidmiData()
        frame = bytes.fromhex(
            "a4 56 30 2e 31 2e 33 56 30 2e 30 2e 36 00 00 00 00 00 00 00"
        )
        self.assertTrue(data.apply_frame("FFD4", frame))
        self.assertEqual(data.mcu_version, "V0.1.3")
        self.assertEqual(data.firmware_version, "V0.0.6")

    def test_errors(self) -> None:
        data = RoidmiData()
        self.assertTrue(data.apply_frame("FFD6", bytes.fromhex("a6 51 51 51 51 00 01 f0")))
        self.assertEqual(data.error_summary, "OK")
        self.assertFalse(data.has_error)

    def test_battery_curve_endpoints(self) -> None:
        self.assertEqual(estimate_battery_percent(28.0), 0)
        self.assertEqual(estimate_battery_percent(33.6), 100)
        self.assertGreaterEqual(estimate_battery_percent(32.64), 90)
        self.assertIsNone(estimate_battery_percent(None))


if __name__ == "__main__":
    unittest.main()
