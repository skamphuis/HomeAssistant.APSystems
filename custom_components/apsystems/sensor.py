"""Sensors for the APSystems OpenAPI integration."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_CAPACITY,
    ATTR_LIFETIME,
    ATTR_MONTH,
    ATTR_POWER,
    ATTR_STATUS,
    ATTR_TODAY,
    ATTR_YEAR,
    CONF_SYSTEM_ID,
    DOMAIN,
)
from .coordinator import APSystemsDataUpdateCoordinator

SENSOR_TYPES: dict[str, dict[str, str]] = {
    ATTR_POWER: {
        "name": "Current Power",
        "icon": "mdi:solar-power",
        "device_class": SensorDeviceClass.POWER,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": UnitOfPower.WATT,
    },
    ATTR_TODAY: {
        "name": "Today Energy",
        "icon": "mdi:solar-power",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
    },
    ATTR_MONTH: {
        "name": "Month Energy",
        "icon": "mdi:solar-power",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
    },
    ATTR_YEAR: {
        "name": "Year Energy",
        "icon": "mdi:solar-power",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
    },
    ATTR_LIFETIME: {
        "name": "Lifetime Energy",
        "icon": "mdi:counter",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
    },
    ATTR_CAPACITY: {
        "name": "System Capacity",
        "icon": "mdi:solar-panel",
        "unit": "kW",
    },
    ATTR_STATUS: {
        "name": "System Status",
        "icon": "mdi:information-outline",
    },
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up APSystems sensors from a config entry."""
    coordinator: APSystemsDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    system_id = entry.data[CONF_SYSTEM_ID]
    async_add_entities(
        APSystemsSensor(coordinator, system_id, sensor_type)
        for sensor_type in SENSOR_TYPES
    )


class APSystemsSensor(CoordinatorEntity[APSystemsDataUpdateCoordinator], SensorEntity):
    """Representation of an APSystems sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APSystemsDataUpdateCoordinator,
        system_id: str,
        sensor_type: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        description = SENSOR_TYPES[sensor_type]
        self._sensor_type = sensor_type
        self._system_id = system_id
        self._attr_name = description["name"]
        self._attr_unique_id = f"{system_id}_{sensor_type}"
        self._attr_icon = description["icon"]
        if "device_class" in description:
            self._attr_device_class = description["device_class"]
        if "state_class" in description:
            self._attr_state_class = description["state_class"]
        if "unit" in description:
            self._attr_native_unit_of_measurement = description["unit"]

    @property
    def native_value(self):
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self._sensor_type)

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        details = self.coordinator.system_details
        capacity = details.get("capacity")
        model = f"{capacity} kW" if capacity else "EMA"
        return DeviceInfo(
            identifiers={(DOMAIN, self._system_id)},
            name=f"APSystems {self._system_id}",
            manufacturer="APSystems",
            model=model,
        )
