"""Bluetooth polling coordinator for Roidmi / Xiaomi cordless vacuums."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from bleak import BleakError
from bleak.backends.device import BLEDevice
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CHAR_STATE,
    CMD_RESET_FILTER,
    CMD_SET_LOW_SPEED_PREFIX,
    COMMAND_TIMEOUT,
    CONF_INTERVAL_CHARGING,
    CONF_INTERVAL_NOT_CHARGING,
    CONF_INTERVAL_UNAVAILABLE,
    CONF_INTERVAL_WORKING,
    CONF_SUPPORTED_CHARACTERISTICS,
    DEFAULT_INTERVAL_CHARGING_MINUTES,
    DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
    DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
    DEFAULT_INTERVAL_WORKING_MINUTES,
    MAX_INTERVAL_MINUTES,
    MIN_INTERVAL_MINUTES,
    READ_CHARACTERISTICS,
)
from .protocol import RoidmiData

_LOGGER = logging.getLogger(__name__)

type RoidmiConfigEntry = ConfigEntry[RoidmiCoordinator]


class RoidmiCoordinator(DataUpdateCoordinator[RoidmiData]):
    """Poll the vacuum over a short-lived BLE connection."""

    config_entry: RoidmiConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: RoidmiConfigEntry,
        address: str,
    ) -> None:
        """Initialize the coordinator."""
        options = config_entry.options
        self._not_charging_interval = self._interval_from_option(
            options.get(
                CONF_INTERVAL_NOT_CHARGING,
                DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
            ),
            DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
        )
        self._charging_interval = self._interval_from_option(
            options.get(CONF_INTERVAL_CHARGING, DEFAULT_INTERVAL_CHARGING_MINUTES),
            DEFAULT_INTERVAL_CHARGING_MINUTES,
        )
        self._working_interval = self._interval_from_option(
            options.get(CONF_INTERVAL_WORKING, DEFAULT_INTERVAL_WORKING_MINUTES),
            DEFAULT_INTERVAL_WORKING_MINUTES,
        )
        self._unavailable_interval = self._interval_from_option(
            options.get(
                CONF_INTERVAL_UNAVAILABLE,
                DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
            ),
            DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="Roidmi Cordless Vacuum",
            update_interval=self._not_charging_interval,
            always_update=False,
        )
        self.address = address.upper()
        self._connect_lock = asyncio.Lock()
        supported = config_entry.data.get(CONF_SUPPORTED_CHARACTERISTICS)
        self.supported_characteristics: tuple[str, ...] | None = (
            tuple(supported) if supported is not None else None
        )

    @staticmethod
    def _interval_from_option(value: object, default_minutes: int) -> timedelta:
        """Convert an option value in minutes to a timedelta."""
        try:
            minutes = int(value)
        except (TypeError, ValueError):
            minutes = default_minutes
        return timedelta(minutes=max(MIN_INTERVAL_MINUTES, min(MAX_INTERVAL_MINUTES, minutes)))

    def _copy_data(self) -> RoidmiData:
        """Return a copy of the current data, preserving device metadata."""
        if self.data is not None:
            return self.data.copy()
        return RoidmiData(supported_characteristics=self.supported_characteristics)

    def interval_minutes(self, key: str) -> int:
        """Return the configured interval in minutes for an option key."""
        if key == CONF_INTERVAL_NOT_CHARGING:
            interval = self._not_charging_interval
        elif key == CONF_INTERVAL_CHARGING:
            interval = self._charging_interval
        elif key == CONF_INTERVAL_WORKING:
            interval = self._working_interval
        else:
            interval = self._unavailable_interval
        return int(interval.total_seconds() // 60)

    def apply_options(self, options: Mapping[str, Any]) -> None:
        """Apply updated polling options without reloading the entry."""
        self._not_charging_interval = self._interval_from_option(
            options.get(
                CONF_INTERVAL_NOT_CHARGING,
                DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
            ),
            DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
        )
        self._charging_interval = self._interval_from_option(
            options.get(CONF_INTERVAL_CHARGING, DEFAULT_INTERVAL_CHARGING_MINUTES),
            DEFAULT_INTERVAL_CHARGING_MINUTES,
        )
        self._working_interval = self._interval_from_option(
            options.get(CONF_INTERVAL_WORKING, DEFAULT_INTERVAL_WORKING_MINUTES),
            DEFAULT_INTERVAL_WORKING_MINUTES,
        )
        self._unavailable_interval = self._interval_from_option(
            options.get(
                CONF_INTERVAL_UNAVAILABLE,
                DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
            ),
            DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
        )
        previous_interval = self.update_interval
        if self.last_update_success and self.data is not None:
            self._set_interval_for_data(self.data)
        elif not self.last_update_success:
            self.update_interval = self._unavailable_interval
        else:
            self.update_interval = self._not_charging_interval
        if self.update_interval != previous_interval:
            self._schedule_refresh()

    def _set_interval_for_data(self, data: RoidmiData) -> None:
        """Select the normal polling interval based on device state."""
        if data.is_charging:
            self.update_interval = self._charging_interval
        elif data.work_state == "working":
            self.update_interval = self._working_interval
        else:
            self.update_interval = self._not_charging_interval

    async def _async_connect(self, ble_device: BLEDevice) -> BleakClientWithServiceCache:
        """Connect using Home Assistant's retry-capable BLE connector."""
        return await establish_connection(
            BleakClientWithServiceCache,
            ble_device,
            self.address,
            max_attempts=2,
            use_services_cache=True,
        )

    async def _async_update_data(self) -> RoidmiData:
        """Read the current telemetry from the vacuum."""
        async with self._connect_lock:
            try:
                async with asyncio.timeout(COMMAND_TIMEOUT):
                    data, reads = await self._read_device()
            except UpdateFailed:
                self.update_interval = self._unavailable_interval
                raise
            except TimeoutError as err:
                self.update_interval = self._unavailable_interval
                raise UpdateFailed(
                    f"Timed out reading {self.address} after {COMMAND_TIMEOUT} s"
                ) from err
            except (BleakError, OSError) as err:
                self.update_interval = self._unavailable_interval
                detail = str(err) or type(err).__name__
                raise UpdateFailed(f"Could not read {self.address}: {detail}") from err
        if reads == 0:
            self.update_interval = self._unavailable_interval
            raise UpdateFailed(f"No data received from {self.address}")
        self._set_interval_for_data(data)
        return data

    async def _read_device(self) -> tuple[RoidmiData, int]:
        """Connect, read all telemetry characteristics and disconnect."""
        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if ble_device is None:
            raise UpdateFailed(
                f"{self.address} is not in range of an active Bluetooth adapter or proxy"
            )

        # Keep the last known values when a characteristic is missing or carries
        # an invalid frame (for example the short FFD2 command echo after a reset).
        data = self._copy_data()
        reads = 0
        client = await self._async_connect(ble_device)
        try:
            for short_uuid, char_uuid in READ_CHARACTERISTICS.items():
                if (
                    short_uuid == "FFD4"
                    and data.firmware_version is not None
                    and data.mcu_version is not None
                ):
                    # Firmware versions do not change during normal operation.
                    continue
                try:
                    value = bytes(await client.read_gatt_char(char_uuid))
                except BleakError as err:
                    if short_uuid == "FFD2":
                        # FFD2 may be temporarily invalid after a command write;
                        # other characteristics are still useful.
                        _LOGGER.debug("Roidmi FFD2 read failed: %s", err)
                        continue
                    raise
                if data.apply_frame(short_uuid, value):
                    reads += 1
                else:
                    _LOGGER.debug(
                        "Ignoring invalid %s frame from %s: %s",
                        short_uuid,
                        self.address,
                        value.hex(" "),
                    )
        finally:
            if client.is_connected:
                with contextlib.suppress(Exception):
                    await client.disconnect()
        return data, reads

    async def async_reset_filter(self) -> None:
        """Reset the HEPA filter usage counter and refresh the affected data."""
        async with self._connect_lock:
            ble_device = bluetooth.async_ble_device_from_address(
                self.hass, self.address, connectable=True
            )
            if ble_device is None:
                raise BleakError(
                    f"{self.address} is not in range of an active Bluetooth adapter or proxy"
                )

            async with asyncio.timeout(COMMAND_TIMEOUT):
                client = await self._async_connect(ble_device)
                try:
                    await client.write_gatt_char(
                        CHAR_STATE, CMD_RESET_FILTER, response=False
                    )
                    data = self._copy_data()
                    if not await self._wait_for_filter_reset(
                        client, CMD_RESET_FILTER, data
                    ):
                        raise BleakError("Vacuum did not confirm filter reset")
                    try:
                        value = bytes(
                            await client.read_gatt_char(READ_CHARACTERISTICS["FFD6"])
                        )
                        data.apply_frame("FFD6", value)
                    except (BleakError, OSError) as err:
                        _LOGGER.debug("Roidmi FFD6 read after filter reset failed: %s", err)
                    self._set_interval_for_data(data)
                    self.async_set_updated_data(data)
                finally:
                    if client.is_connected:
                        with contextlib.suppress(Exception):
                            await client.disconnect()

    async def _wait_for_filter_reset(
        self,
        client: BleakClientWithServiceCache,
        command: bytes,
        data: RoidmiData,
    ) -> bool:
        """Poll FFD3 until the HEPA counter is confirmed as reset."""
        loop = asyncio.get_running_loop()
        started = loop.time()
        deadline = started + 3.0
        resent = False
        while loop.time() < deadline:
            await asyncio.sleep(0.25)
            try:
                value = bytes(
                    await client.read_gatt_char(READ_CHARACTERISTICS["FFD3"])
                )
            except (BleakError, OSError) as err:
                _LOGGER.debug(
                    "Roidmi FFD3 read while confirming filter reset failed: %s", err
                )
                if not client.is_connected:
                    return False
                continue
            if data.apply_frame("FFD3", value) and data.hepa_used_seconds == 0:
                return True
            if not resent and loop.time() - started >= 1.5:
                await client.write_gatt_char(CHAR_STATE, command, response=False)
                resent = True
        return False

    async def async_set_low_speed_power(self, power: int) -> None:
        """Set the default low-speed power (the mode used when starting)."""
        command = CMD_SET_LOW_SPEED_PREFIX + power.to_bytes(2, "big")
        async with self._connect_lock:
            ble_device = bluetooth.async_ble_device_from_address(
                self.hass, self.address, connectable=True
            )
            if ble_device is None:
                raise BleakError(
                    f"{self.address} is not in range of an active Bluetooth adapter or proxy"
                )

            async with asyncio.timeout(COMMAND_TIMEOUT):
                client = await self._async_connect(ble_device)
                try:
                    await client.write_gatt_char(CHAR_STATE, command, response=False)
                    data = self._copy_data()
                    if not await self._wait_for_low_speed_power(client, command, data, power):
                        raise BleakError(
                            f"Vacuum did not confirm low-speed power {power}"
                        )
                    self._set_interval_for_data(data)
                    self.async_set_updated_data(data)
                finally:
                    if client.is_connected:
                        with contextlib.suppress(Exception):
                            await client.disconnect()

    async def _wait_for_low_speed_power(
        self,
        client: BleakClientWithServiceCache,
        command: bytes,
        data: RoidmiData,
        power: int,
    ) -> bool:
        """Poll FFD2 until the requested low-speed power is confirmed.

        Right after a write the vacuum can briefly return the 4-byte command
        echo (for example ``a2 51 0c e4``) or the previous state frame. Poll
        until a valid frame carries the requested value, resending the command
        once if it was not accepted within the first 1.5 seconds.
        """
        loop = asyncio.get_running_loop()
        started = loop.time()
        deadline = started + 3.0
        resent = False
        while loop.time() < deadline:
            await asyncio.sleep(0.25)
            try:
                value = bytes(await client.read_gatt_char(CHAR_STATE))
            except BleakError as err:
                _LOGGER.debug("Roidmi FFD2 read while confirming power failed: %s", err)
                if not client.is_connected:
                    return False
                continue
            if value and data.apply_frame("FFD2", value) and data.low_speed_power == power:
                return True
            if not resent and loop.time() - started >= 1.5:
                await client.write_gatt_char(CHAR_STATE, command, response=False)
                resent = True
        return False
