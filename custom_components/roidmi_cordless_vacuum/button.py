"""Button platform for the Roidmi / Xiaomi cordless vacuum integration."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import RoidmiConfigEntry, RoidmiCoordinator
from .entity import RoidmiEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RoidmiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Roidmi buttons."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            RoidmiResetFilterButton(coordinator),
            RoidmiRefreshNowButton(coordinator),
        ]
    )


class RoidmiRefreshNowButton(RoidmiEntity, ButtonEntity):
    """Request an immediate poll of the vacuum."""

    _attr_translation_key = "refresh_now"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the refresh button."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_refresh_now"

    @property
    def available(self) -> bool:
        """Keep the manual retry button available after failed polls."""
        return True

    async def async_press(self) -> None:
        """Refresh the coordinator data immediately."""
        await self.coordinator.async_refresh()


class RoidmiResetFilterButton(RoidmiEntity, ButtonEntity):
    """Reset the HEPA filter usage counter."""

    _attr_translation_key = "reset_filter"
    _attr_icon = "mdi:filter-remove"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the reset button."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_reset_filter"

    async def async_press(self) -> None:
        """Send the filter reset command to the vacuum."""
        try:
            await self.coordinator.async_reset_filter()
        except Exception as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="cannot_reset_filter",
                translation_placeholders={"error": str(err) or type(err).__name__},
            ) from err
