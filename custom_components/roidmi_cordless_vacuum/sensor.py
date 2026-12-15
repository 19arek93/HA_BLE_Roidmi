"""Sensor platform for the Roidmi / Xiaomi cordless vacuum integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import RoidmiConfigEntry, RoidmiCoordinator
from .entity import RoidmiEntity
from .protocol import RoidmiData

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class RoidmiSensorDescription(SensorEntityDescription):
    """Describes a Roidmi sensor."""

    value_fn: Callable[[RoidmiData], Any]
    attributes_fn: Callable[[RoidmiData], dict[str, Any]] | None = None


def _state_icon(data: RoidmiData) -> str:
    return {
        "working": "mdi:vacuum",
        "charging": "mdi:battery-charging",
        "standby": "mdi:power-standby",
        "closed": "mdi:power-off",
    }.get(data.work_state or "", "mdi:help-circle-outline")


def _error_icon(data: RoidmiData) -> str:
    return "mdi:alert-circle-outline" if data.has_error else "mdi:check-circle-outline"


def _battery_attributes(data: RoidmiData) -> dict[str, Any]:
    return {
        "estimated": data.battery_is_estimated,
        "raw_reported_percent": data.raw_battery_percent,
        "voltage_v": data.voltage_v,
    }


def _error_attributes(data: RoidmiData) -> dict[str, Any]:
    return {
        "errors": data.active_errors,
        "raw_codes": {
            "dust": data.dust_error_code,
            "brush": data.brush_error_code,
            "dust_full": data.dust_full_error_code,
            "temperature": data.temp_error_code,
        },
    }


def _compatibility_value(data: RoidmiData) -> str | None:
    if data.supported_characteristics is None:
        return None
    return ", ".join(data.supported_characteristics) or "none"


SENSORS: tuple[RoidmiSensorDescription, ...] = (
    RoidmiSensorDescription(
        key="battery",
        translation_key="battery",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda data: data.battery_percent,
        attributes_fn=_battery_attributes,
    ),
    RoidmiSensorDescription(
        key="voltage",
        translation_key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.voltage_v,
    ),
    RoidmiSensorDescription(
        key="state",
        translation_key="state",
        value_fn=lambda data: data.work_state,
    ),
    RoidmiSensorDescription(
        key="filter_remaining",
        translation_key="filter_remaining",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:air-filter",
        value_fn=lambda data: data.filter_remaining_percent,
    ),
    RoidmiSensorDescription(
        key="error",
        translation_key="error",
        value_fn=lambda data: data.error_summary,
        attributes_fn=_error_attributes,
    ),
    RoidmiSensorDescription(
        key="filter_used",
        translation_key="filter_used",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=2,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:filter-variant",
        value_fn=lambda data: data.filter_used_hours,
    ),
    RoidmiSensorDescription(
        key="raw_battery",
        translation_key="raw_battery",
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:battery-alert",
        value_fn=lambda data: data.raw_battery_percent,
    ),
    RoidmiSensorDescription(
        key="total_use",
        translation_key="total_use",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:counter",
        value_fn=lambda data: data.total_use_counter,
    ),
    RoidmiSensorDescription(
        key="total_clean",
        translation_key="total_clean",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=2,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:timer-check-outline",
        value_fn=lambda data: data.total_clean_hours,
        attributes_fn=lambda data: {
            "estimated_cleaned_area_m2": data.cleaned_area_m2_estimate
        },
    ),
    RoidmiSensorDescription(
        key="firmware",
        translation_key="firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:chip",
        value_fn=lambda data: data.firmware_version,
        attributes_fn=lambda data: {"mcu_version": data.mcu_version, "ui_version": data.ui_version},
    ),
    RoidmiSensorDescription(
        key="compatibility",
        translation_key="compatibility",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:check-decagram-outline",
        value_fn=_compatibility_value,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RoidmiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Roidmi sensors."""
    coordinator = entry.runtime_data
    async_add_entities(RoidmiSensor(coordinator, description) for description in SENSORS)


class RoidmiSensor(RoidmiEntity, SensorEntity):
    """A sensor backed by a Roidmi sensor description."""

    entity_description: RoidmiSensorDescription

    def __init__(
        self,
        coordinator: RoidmiCoordinator,
        description: RoidmiSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}"

    @property
    def native_value(self) -> Any:
        """Return the current value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def icon(self) -> str | None:
        """Return a dynamic icon for state and error sensors."""
        data = self.coordinator.data
        if self.entity_description.key == "state":
            return _state_icon(data)
        if self.entity_description.key == "error":
            return _error_icon(data)
        return self.entity_description.icon

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes."""
        if self.entity_description.attributes_fn is None:
            return None
        return self.entity_description.attributes_fn(self.coordinator.data)
