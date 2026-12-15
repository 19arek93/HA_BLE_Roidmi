"""Config flow for the Roidmi / Xiaomi cordless vacuum integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from bleak import BleakError
from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_DEVICE_NAME,
    CONF_INTERVAL_CHARGING,
    CONF_INTERVAL_NOT_CHARGING,
    CONF_INTERVAL_UNAVAILABLE,
    CONF_INTERVAL_WORKING,
    CONF_MANUFACTURER,
    CONF_MODEL,
    CONF_SUPPORTED_CHARACTERISTICS,
    DEFAULT_INTERVAL_CHARGING_MINUTES,
    DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
    DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
    DEFAULT_INTERVAL_WORKING_MINUTES,
    DEFAULT_NAME,
    DOMAIN,
    MANUFACTURER,
    MAX_INTERVAL_MINUTES,
    MIN_INTERVAL_MINUTES,
    SERVICE_UUID,
)
from .probe import async_probe_device

_LOGGER = logging.getLogger(__name__)


def _device_name(discovery_info: BluetoothServiceInfoBleak) -> str:
    """Return a display name for a discovered device."""
    return (
        getattr(discovery_info, "name", None)
        or getattr(discovery_info, "local_name", None)
        or discovery_info.device.name
        or DEFAULT_NAME
    )


def _device_label(discovery_info: BluetoothServiceInfoBleak) -> str:
    """Return a readable label for a config flow device selector."""
    name = _device_name(discovery_info)
    address = discovery_info.address.upper()
    if name.upper() == address:
        return address
    return f"{name} ({address})"


def _advertises_service(discovery_info: BluetoothServiceInfoBleak) -> bool:
    """Return True when the device advertises the Roidmi FFD0 service."""
    service_uuids = {uuid.lower() for uuid in discovery_info.service_uuids}
    return SERVICE_UUID in service_uuids


def _is_known_compatible(discovery_info: BluetoothServiceInfoBleak) -> bool:
    """Return True for devices advertising the Roidmi cleaner service."""
    return _advertises_service(discovery_info)


def _device_manufacturer(name: str) -> str:
    """Return a best-effort manufacturer label from the advertised name."""
    return "Xiaomi" if "XIAOMI" in name.upper() else MANUFACTURER


INTERVAL_SELECTOR = NumberSelector(
    NumberSelectorConfig(
        min=MIN_INTERVAL_MINUTES,
        max=MAX_INTERVAL_MINUTES,
        step=1,
        mode=NumberSelectorMode.BOX,
        unit_of_measurement="min",
    )
)


class RoidmiOptionsFlow(OptionsFlow):
    """Handle options for the Roidmi / Xiaomi cordless vacuum integration."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage polling interval options."""
        if user_input is not None:
            return self.async_create_entry(
                data={
                    key: round(float(user_input[key]))
                    for key in (
                        CONF_INTERVAL_NOT_CHARGING,
                        CONF_INTERVAL_CHARGING,
                        CONF_INTERVAL_WORKING,
                        CONF_INTERVAL_UNAVAILABLE,
                    )
                }
            )
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_INTERVAL_NOT_CHARGING,
                    default=options.get(
                        CONF_INTERVAL_NOT_CHARGING,
                        DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
                    ),
                ): INTERVAL_SELECTOR,
                vol.Required(
                    CONF_INTERVAL_CHARGING,
                    default=options.get(
                        CONF_INTERVAL_CHARGING,
                        DEFAULT_INTERVAL_CHARGING_MINUTES,
                    ),
                ): INTERVAL_SELECTOR,
                vol.Required(
                    CONF_INTERVAL_WORKING,
                    default=options.get(
                        CONF_INTERVAL_WORKING,
                        DEFAULT_INTERVAL_WORKING_MINUTES,
                    ),
                ): INTERVAL_SELECTOR,
                vol.Required(
                    CONF_INTERVAL_UNAVAILABLE,
                    default=options.get(
                        CONF_INTERVAL_UNAVAILABLE,
                        DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
                    ),
                ): INTERVAL_SELECTOR,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)


class RoidmiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Roidmi / Xiaomi cordless vacuums."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> RoidmiOptionsFlow:
        """Return the options flow handler."""
        return RoidmiOptionsFlow()

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._discovered_devices: dict[str, BluetoothServiceInfoBleak] = {}
        self._probe_results: dict[str, bool] | None = None
        self._selected_name = DEFAULT_NAME

    def _select_device(self, discovery_info: BluetoothServiceInfoBleak) -> None:
        """Store the device selected for the next flow step."""
        self._discovery_info = discovery_info
        name = _device_name(discovery_info) or DEFAULT_NAME
        if name.upper() == discovery_info.address.upper():
            name = DEFAULT_NAME
        self._selected_name = name

    def _show_confirm(
        self, errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        """Show the confirmation/probe step for the selected device."""
        assert self._discovery_info is not None
        placeholders = {
            "name": self._selected_name,
            "address": self._discovery_info.address,
        }
        self.context["title_placeholders"] = placeholders
        return self.async_show_form(
            step_id="confirm",
            description_placeholders=placeholders,
            errors=errors,
        )

    def _format_probe_results(self) -> str:
        """Format probe results for the compatibility step."""
        assert self._probe_results is not None
        missing = "brak" if self.hass.config.language.lower().startswith("pl") else "missing"
        return ", ".join(
            f"{short_uuid}: {'OK' if ok else missing}"
            for short_uuid, ok in self._probe_results.items()
        )

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle Bluetooth discovery for devices advertising FFD0."""
        address = discovery_info.address.upper()
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()

        if not _advertises_service(discovery_info):
            return self.async_abort(reason="not_supported")

        self._select_device(discovery_info)
        return self._show_confirm()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow manual selection of any discovered Bluetooth device."""
        if user_input is not None:
            address = str(user_input[CONF_ADDRESS]).upper()
            discovered = self._discovered_devices.get(address)
            if discovered is None:
                return self.async_abort(reason="no_devices_found")
            if address in self._async_current_ids(include_ignore=False):
                return self.async_abort(reason="already_configured")
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            self._select_device(discovered)
            return self._show_confirm()

        await bluetooth.async_request_active_scan(self.hass)
        configured = self._async_current_ids(include_ignore=False)
        devices: dict[str, BluetoothServiceInfoBleak] = {}
        for discovery_info in async_discovered_service_info(self.hass, True):
            address = discovery_info.address.upper()
            if address in configured or address in devices:
                continue
            devices[address] = discovery_info

        if not devices:
            return self.async_abort(reason="no_devices_found")

        self._discovered_devices = devices
        sorted_devices = sorted(
            devices.items(),
            key=lambda item: (
                0 if _is_known_compatible(item[1]) else 1,
                _device_label(item[1]).lower(),
            ),
        )
        options = [
            {
                "value": address,
                "label": (
                    f"✅ {_device_label(info)}"
                    if _is_known_compatible(info)
                    else _device_label(info)
                ),
            }
            for address, info in sorted_devices
        ]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_ADDRESS, default=options[0]["value"]
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm the selected device and run a read-only compatibility probe."""
        if self._discovery_info is None:
            return self.async_abort(reason="not_supported")
        if user_input is None:
            return self._show_confirm()

        address = self._discovery_info.address.upper()
        try:
            results = await async_probe_device(self.hass, address)
        except (TimeoutError, BleakError, OSError) as err:
            _LOGGER.debug("Compatibility probe failed for %s: %s", address, err)
            return self._show_confirm(errors={"base": "cannot_connect"})

        if not any(results.values()):
            return self._show_confirm(errors={"base": "not_supported"})

        self._probe_results = results
        return await self.async_step_compatibility()

    async def async_step_compatibility(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show probe results and let the user finish adding the device."""
        if self._discovery_info is None or self._probe_results is None:
            return self.async_abort(reason="not_supported")

        if user_input is not None:
            address = self._discovery_info.address.upper()
            name = self._selected_name
            supported = [key for key, ok in self._probe_results.items() if ok]
            return self.async_create_entry(
                title=name,
                data={
                    CONF_ADDRESS: address,
                    CONF_DEVICE_NAME: name,
                    CONF_MANUFACTURER: _device_manufacturer(name),
                    CONF_MODEL: name or "Unknown model",
                    CONF_SUPPORTED_CHARACTERISTICS: supported,
                },
            )

        return self.async_show_form(
            step_id="compatibility",
            data_schema=vol.Schema({}),
            description_placeholders={
                "name": self._selected_name,
                "address": self._discovery_info.address,
                "results": self._format_probe_results(),
            },
        )
