"""Number platform for configurable Roidmi polling intervals."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_INTERVAL_CHARGING,
    CONF_INTERVAL_NOT_CHARGING,
    CONF_INTERVAL_UNAVAILABLE,
    CONF_INTERVAL_WORKING,
    MAX_INTERVAL_MINUTES,
    MIN_INTERVAL_MINUTES,
)
from .coordinator import RoidmiConfigEntry, RoidmiCoordinator
from .entity import RoidmiEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RoidmiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Roidmi polling interval number entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            RoidmiNotChargingIntervalNumber(coordinator),
            RoidmiChargingIntervalNumber(coordinator),
            RoidmiWorkingIntervalNumber(coordinator),
            RoidmiUnavailableIntervalNumber(coordinator),
        ]
    )


class RoidmiIntervalNumber(RoidmiEntity, NumberEntity):
    """Configurable polling interval stored in config entry options."""

    _option_key: str
    _attr_native_min_value = MIN_INTERVAL_MINUTES
    _attr_native_max_value = MAX_INTERVAL_MINUTES
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:timer-cog-outline"

    def __init__(
        self,
        coordinator: RoidmiCoordinator,
        translation_key: str,
        option_key: str,
    ) -> None:
        """Initialize the interval entity."""
        super().__init__(coordinator)
        self._attr_translation_key = translation_key
        self._option_key = option_key
        self._attr_unique_id = f"{coordinator.address}_{option_key}"

    @property
    def native_value(self) -> float:
        """Return the current interval in minutes."""
        return self.coordinator.interval_minutes(self._option_key)

    async def async_set_native_value(self, value: float) -> None:
        """Persist the new polling interval and apply it immediately."""
        minutes = round(value)
        minutes = max(MIN_INTERVAL_MINUTES, min(MAX_INTERVAL_MINUTES, minutes))
        entry = self.coordinator.config_entry
        options = {**entry.options, self._option_key: minutes}
        self.coordinator.apply_options(options)
        self.hass.config_entries.async_update_entry(entry, options=options)
        self.async_write_ha_state()


class RoidmiNotChargingIntervalNumber(RoidmiIntervalNumber):
    """Polling interval when the vacuum is not charging."""

    _attr_translation_key = "interval_not_charging"

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the not-charging interval entity."""
        super().__init__(
            coordinator,
            "interval_not_charging",
            CONF_INTERVAL_NOT_CHARGING,
        )


class RoidmiChargingIntervalNumber(RoidmiIntervalNumber):
    """Polling interval when the vacuum is charging."""

    _attr_translation_key = "interval_charging"

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the charging interval entity."""
        super().__init__(
            coordinator,
            "interval_charging",
            CONF_INTERVAL_CHARGING,
        )


class RoidmiWorkingIntervalNumber(RoidmiIntervalNumber):
    """Polling interval when the vacuum is working."""

    _attr_translation_key = "interval_working"

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the working interval entity."""
        super().__init__(
            coordinator,
            "interval_working",
            CONF_INTERVAL_WORKING,
        )


class RoidmiUnavailableIntervalNumber(RoidmiIntervalNumber):
    """Polling retry interval when the vacuum is unavailable."""

    _attr_translation_key = "interval_unavailable"

    def __init__(self, coordinator: RoidmiCoordinator) -> None:
        """Initialize the unavailable interval entity."""
        super().__init__(
            coordinator,
            "interval_unavailable",
            CONF_INTERVAL_UNAVAILABLE,
        )
