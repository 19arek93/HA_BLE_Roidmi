"""The Roidmi / Xiaomi cordless vacuum integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CONF_ADDRESS, DOMAIN
from .coordinator import RoidmiCoordinator

FRONTEND_DIR = Path(__file__).parent / "frontend"
FRONTEND_URL_PATH = "/roidmi_cordless_vacuum/frontend"
CARD_FILENAME = "ha-roidmi-cordless-vacuum-card.js"
DATA_FRONTEND_REGISTERED = f"{DOMAIN}_frontend_registered"

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.NUMBER,
]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled Lovelace card once per Home Assistant run."""
    if hass.data.get(DATA_FRONTEND_REGISTERED):
        return True

    integration = await async_get_integration(hass, DOMAIN)
    version = integration.version or "0"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                FRONTEND_URL_PATH,
                str(FRONTEND_DIR),
                cache_headers=False,
            )
        ]
    )
    add_extra_js_url(hass, f"{FRONTEND_URL_PATH}/{CARD_FILENAME}?v={version}")
    hass.data[DATA_FRONTEND_REGISTERED] = True
    return True


async def _async_update_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply updated options to the running coordinator."""
    coordinator: RoidmiCoordinator = entry.runtime_data
    coordinator.apply_options(entry.options)
    coordinator.async_update_listeners()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the Roidmi / Xiaomi cordless vacuum from a config entry."""
    address = entry.data[CONF_ADDRESS]
    coordinator = RoidmiCoordinator(hass, entry, address)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_options))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
