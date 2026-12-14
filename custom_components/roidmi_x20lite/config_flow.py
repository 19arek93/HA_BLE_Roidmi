"""Config flow for the Roidmi X20 Lite integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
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
)

from .const import (
    CONF_INTERVAL_CHARGING,
    CONF_INTERVAL_NOT_CHARGING,
    CONF_INTERVAL_UNAVAILABLE,
    DEFAULT_INTERVAL_CHARGING_MINUTES,
    DEFAULT_INTERVAL_NOT_CHARGING_MINUTES,
    DEFAULT_INTERVAL_UNAVAILABLE_MINUTES,
    DEFAULT_NAME,
    DEVICE_NAME_PREFIX,
    DOMAIN,
    MAX_INTERVAL_MINUTES,
    MIN_INTERVAL_MINUTES,
    SERVICE_UUID,
)

_LOGGER = logging.getLogger(__name__)


def _device_name(discovery_info: BluetoothServiceInfoBleak) -> str:
    """Return a display name for a discovered device."""
    return (
        getattr(discovery_info, "name", None)
        or getattr(discovery_info, "local_name", None)
        or discovery_info.device.name
        or DEFAULT_NAME
    )


def _is_supported(discovery_info: BluetoothServiceInfoBleak) -> bool:
    """Return True for the Roidmi X20 Lite / ROIDMI NEX Vacuum."""
    name = _device_name(discovery_info).upper()
    service_uuids = {uuid.lower() for uuid in discovery_info.service_uuids}
    return name.startswith(DEVICE_NAME_PREFIX) and SERVICE_UUID in service_uuids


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
    """Handle options for the Roidmi X20 Lite integration."""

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
    """Handle a config flow for Roidmi X20 Lite."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> RoidmiOptionsFlow:
        """Return the options flow handler."""
        return RoidmiOptionsFlow()

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None

    async def _async_confirm(self) -> ConfigFlowResult:
        """Show the confirmation form for the discovered device."""
        assert self._discovery_info is not None
        name = _device_name(self._discovery_info)
        placeholders = {
            "name": name,
            "address": self._discovery_info.address,
        }
        self.context["title_placeholders"] = placeholders
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders=placeholders,
        )

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle Bluetooth discovery."""
        await self.async_set_unique_id(discovery_info.address.upper())
        self._abort_if_unique_id_configured()

        if not _is_supported(discovery_info):
            return self.async_abort(reason="not_supported")

        self._discovery_info = discovery_info
        return await self._async_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm adding the discovered vacuum."""
        assert self._discovery_info is not None
        if user_input is not None:
            return self.async_create_entry(
                title=_device_name(self._discovery_info),
                data={CONF_ADDRESS: self._discovery_info.address},
            )
        return await self._async_confirm()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle manual setup by scanning for nearby devices."""
        await bluetooth.async_request_active_scan(self.hass)

        configured = self._async_current_ids(include_ignore=False)
        discovered: BluetoothServiceInfoBleak | None = None
        for discovery_info in async_discovered_service_info(self.hass, True):
            if discovery_info.address.upper() in configured:
                continue
            if _is_supported(discovery_info):
                discovered = discovery_info
                break

        if discovered is None:
            return self.async_abort(reason="no_devices_found")

        self._discovery_info = discovered
        await self.async_set_unique_id(discovered.address.upper(), raise_on_progress=False)
        self._abort_if_unique_id_configured()
        return await self._async_confirm()
