"""Select platform for the Roidmi / Xiaomi cordless vacuum integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import RoidmiConfigEntry, RoidmiCoordinator
from .entity import RoidmiEntity
from .protocol import LOW_SPEED_POWER_OPTIONS, LOW_SPEED_POWER_VALUES

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RoidmiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Roidmi select entities."""
    coordinator = entry.runtime_data
    async_add_entities([RoidmiLowSpeedPowerSelect(coordinator)])


class RoidmiLowSpeedPowerSelect(RoidmiEntity, SelectEntity):
    """Select the default low-speed power used when the vacuum starts."""

    _attr_translation_key = "low_speed_power"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:speedometer"

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the select entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_low_speed_power"

    @property
    def options(self) -> list[str]:
        """Return the known low-speed power options."""
        known = list(LOW_SPEED_POWER_OPTIONS.values())
        current = self.current_option
        if current is not None and current not in known:
            known.append(current)
        return known

    @property
    def current_option(self) -> str | None:
        """Return the current low-speed power as reported by the vacuum."""
        return self.coordinator.data.low_speed_power_label

    async def async_select_option(self, option: str) -> None:
        """Write the new default low-speed power to the vacuum."""
        power = LOW_SPEED_POWER_VALUES.get(option)
        if power is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="unsupported_power_option",
                translation_placeholders={"option": option},
            )
        try:
            await self.coordinator.async_set_low_speed_power(power)
        except Exception as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="cannot_set_power",
                translation_placeholders={"error": str(err) or type(err).__name__},
            ) from err
