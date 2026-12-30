"""Sensors for the APSystems OpenAPI integration."""

from __future__ import annotations

from typing import Any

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
    ATTR_CHANNELS,
    ATTR_HOURLY,
    ATTR_INVERTERS,
    ATTR_LIFETIME,
    ATTR_MODEL,
    ATTR_MONTH,
    ATTR_POWER,
    ATTR_STATUS,
    ATTR_TODAY,
    ATTR_YEAR,
    CONF_SYSTEM_ID,
    DOMAIN,
)
from .coordinator import APSystemsDataUpdateCoordinator

SENSOR_TYPES: dict[str, dict[str, Any]] = {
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
    "current_hour": {
        "name": "Current Hour Energy",
        "icon": "mdi:chart-bar",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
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

    entities: list[SensorEntity] = [
        APSystemsSensor(coordinator, system_id, sensor_type)
        for sensor_type in SENSOR_TYPES
    ]

    for ecu in coordinator.ecu_inventory:
        ecu_id = str(ecu["eid"])
        entities.append(APSystemsEcuSensor(coordinator, system_id, ecu_id))
        for inverter in ecu.get("inverters", []):
            uid = inverter["uid"]
            entities.extend(
                [
                    APSystemsInverterSensor(
                        coordinator, system_id, ecu_id, uid, ATTR_POWER
                    ),
                    APSystemsInverterSensor(
                        coordinator, system_id, ecu_id, uid, ATTR_TODAY
                    ),
                    APSystemsInverterSensor(
                        coordinator, system_id, ecu_id, uid, ATTR_LIFETIME
                    ),
                ]
            )
            channels = (
                coordinator.data.get(ATTR_INVERTERS, {})
                .get(uid, {})
                .get(ATTR_CHANNELS, {})
            )
            for channel in channels:
                entities.extend(
                    [
                        APSystemsChannelSensor(
                            coordinator,
                            system_id,
                            ecu_id,
                            uid,
                            int(channel),
                            ATTR_POWER,
                        ),
                        APSystemsChannelSensor(
                            coordinator,
                            system_id,
                            ecu_id,
                            uid,
                            int(channel),
                            ATTR_TODAY,
                        ),
                    ]
                )

    async_add_entities(entities)


class APSystemsSensor(CoordinatorEntity[APSystemsDataUpdateCoordinator], SensorEntity):
    """Representation of an APSystems system sensor."""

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
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose hourly production on the today-energy sensor."""
        if self._sensor_type != ATTR_TODAY or not self.coordinator.data:
            return None
        hourly = self.coordinator.data.get(ATTR_HOURLY) or []
        return {
            "hourly_kwh": hourly,
            "hours": [f"{hour:02d}:00" for hour in range(len(hourly))],
        }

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


class APSystemsEcuSensor(CoordinatorEntity[APSystemsDataUpdateCoordinator], SensorEntity):
    """Identify the ECU gateway used by the solar system."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:router-wireless"

    def __init__(
        self,
        coordinator: APSystemsDataUpdateCoordinator,
        system_id: str,
        ecu_id: str,
    ) -> None:
        """Initialize the ECU sensor."""
        super().__init__(coordinator)
        self._system_id = system_id
        self._ecu_id = ecu_id
        self._attr_name = "ECU"
        self._attr_unique_id = f"{system_id}_{ecu_id}_ecu"

    @property
    def native_value(self) -> str:
        """Return the ECU id."""
        return self._ecu_id

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return inverter membership for this ECU."""
        inverters = [
            inverter["uid"]
            for ecu in self.coordinator.ecu_inventory
            if str(ecu.get("eid")) == self._ecu_id
            for inverter in ecu.get("inverters", [])
        ]
        return {"inverters": inverters, "inverter_count": len(inverters)}

    @property
    def device_info(self) -> DeviceInfo:
        """Return ECU device information."""
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self._system_id}_{self._ecu_id}")},
            name=f"APSystems ECU {self._ecu_id}",
            manufacturer="APSystems",
            model="ECU",
            via_device=(DOMAIN, self._system_id),
        )


class APSystemsInverterSensor(
    CoordinatorEntity[APSystemsDataUpdateCoordinator], SensorEntity
):
    """Inverter-level solar sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APSystemsDataUpdateCoordinator,
        system_id: str,
        ecu_id: str,
        inverter_id: str,
        sensor_type: str,
    ) -> None:
        """Initialize the inverter sensor."""
        super().__init__(coordinator)
        self._system_id = system_id
        self._ecu_id = ecu_id
        self._inverter_id = inverter_id
        self._sensor_type = sensor_type
        description = SENSOR_TYPES[sensor_type]
        self._attr_name = description["name"]
        self._attr_unique_id = f"{system_id}_{inverter_id}_{sensor_type}"
        self._attr_icon = description["icon"]
        self._attr_device_class = description.get("device_class")
        self._attr_state_class = description.get("state_class")
        self._attr_native_unit_of_measurement = description.get("unit")

    def _inverter(self) -> dict[str, Any]:
        """Return coordinator data for this inverter."""
        if not self.coordinator.data:
            return {}
        return self.coordinator.data.get(ATTR_INVERTERS, {}).get(self._inverter_id, {})

    @property
    def native_value(self):
        """Return the inverter sensor value."""
        return self._inverter().get(self._sensor_type)

    @property
    def device_info(self) -> DeviceInfo:
        """Return inverter device information."""
        model = self._inverter().get(ATTR_MODEL) or "Inverter"
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self._system_id}_{self._inverter_id}")},
            name=f"APSystems Inverter {self._inverter_id}",
            manufacturer="APSystems",
            model=str(model),
            via_device=(DOMAIN, f"{self._system_id}_{self._ecu_id}"),
        )


class APSystemsChannelSensor(
    CoordinatorEntity[APSystemsDataUpdateCoordinator], SensorEntity
):
    """DC channel sensor for one inverter input."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APSystemsDataUpdateCoordinator,
        system_id: str,
        ecu_id: str,
        inverter_id: str,
        channel: int,
        sensor_type: str,
    ) -> None:
        """Initialize the channel sensor."""
        super().__init__(coordinator)
        self._system_id = system_id
        self._ecu_id = ecu_id
        self._inverter_id = inverter_id
        self._channel = channel
        self._sensor_type = sensor_type
        description = SENSOR_TYPES[sensor_type]
        label = "Power" if sensor_type == ATTR_POWER else "Today Energy"
        self._attr_name = f"Channel {channel} {label}"
        self._attr_unique_id = (
            f"{system_id}_{inverter_id}_ch{channel}_{sensor_type}"
        )
        self._attr_icon = "mdi:solar-panel"
        self._attr_device_class = description.get("device_class")
        self._attr_state_class = description.get("state_class")
        self._attr_native_unit_of_measurement = description.get("unit")

    @property
    def native_value(self):
        """Return the channel sensor value."""
        if not self.coordinator.data:
            return None
        channels = (
            self.coordinator.data.get(ATTR_INVERTERS, {})
            .get(self._inverter_id, {})
            .get(ATTR_CHANNELS, {})
        )
        channel = channels.get(self._channel) or channels.get(str(self._channel))
        if not channel:
            return None
        return channel.get(self._sensor_type)

    @property
    def device_info(self) -> DeviceInfo:
        """Return the parent inverter device."""
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self._system_id}_{self._inverter_id}")},
            name=f"APSystems Inverter {self._inverter_id}",
            manufacturer="APSystems",
            via_device=(DOMAIN, f"{self._system_id}_{self._ecu_id}"),
        )
