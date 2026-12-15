"""Binary sensors for the Roidmi / Xiaomi cordless vacuum integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import RoidmiConfigEntry, RoidmiCoordinator
from .entity import RoidmiEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RoidmiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Roidmi binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            RoidmiChargingBinarySensor(coordinator),
            RoidmiProblemBinarySensor(coordinator),
        ]
    )


class RoidmiChargingBinarySensor(RoidmiEntity, BinarySensorEntity):
    """Whether the vacuum is charging."""

    _attr_translation_key = "charging"
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the charging sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_charging"

    @property
    def is_on(self) -> bool | None:
        """Return True when the vacuum reports charging."""
        return self.coordinator.data.is_charging

    @property
    def icon(self) -> str:
        """Return the charging icon."""
        return "mdi:battery-charging" if self.is_on else "mdi:battery"


class RoidmiProblemBinarySensor(RoidmiEntity, BinarySensorEntity):
    """Whether the vacuum reports an error."""

    _attr_translation_key = "problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the problem sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_problem"

    @property
    def is_on(self) -> bool | None:
        """Return True when the vacuum reports an error."""
        return self.coordinator.data.has_error
