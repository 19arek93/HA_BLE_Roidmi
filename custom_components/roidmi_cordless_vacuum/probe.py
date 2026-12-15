"""Read-only Bluetooth compatibility probe for config and diagnostics."""

from __future__ import annotations

import asyncio
import contextlib

from bleak import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .const import COMMAND_TIMEOUT, READ_CHARACTERISTICS
from .protocol import RoidmiData


async def async_probe_device(hass: HomeAssistant, address: str) -> dict[str, bool]:
    """Connect and test which Roidmi characteristics return valid frames.

    The probe is strictly read-only; it never sends commands to the device.
    """
    normalized = address.upper()
    ble_device = bluetooth.async_ble_device_from_address(
        hass, normalized, connectable=True
    )
    if ble_device is None:
        raise BleakError(
            f"{normalized} is not in range of an active Bluetooth adapter or proxy"
        )

    async with asyncio.timeout(COMMAND_TIMEOUT):
        client = await establish_connection(
            BleakClientWithServiceCache,
            ble_device,
            normalized,
            max_attempts=2,
            use_services_cache=True,
        )
        try:
            data = RoidmiData()
            results: dict[str, bool] = {}
            for short_uuid, char_uuid in READ_CHARACTERISTICS.items():
                try:
                    value = bytes(await client.read_gatt_char(char_uuid))
                except (BleakError, OSError):
                    results[short_uuid] = False
                    continue
                results[short_uuid] = data.apply_frame(short_uuid, value)
            return results
        finally:
            if client.is_connected:
                with contextlib.suppress(Exception):
                    await client.disconnect()
