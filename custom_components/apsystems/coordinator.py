"""Data update coordinator for the APSystems OpenAPI integration."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    APSystemsAPIAuthError,
    APSystemsAPIClient,
    APSystemsAPIError,
    APSystemsAPIRateLimitError,
    latest_power_watts,
    parse_float,
)
from .const import (
    ATTR_CAPACITY,
    ATTR_LIFETIME,
    ATTR_MONTH,
    ATTR_POWER,
    ATTR_STATUS,
    ATTR_TODAY,
    ATTR_YEAR,
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    FREE_MONTHLY_CALLS,
    MIN_UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

STATUS_LIGHT = {
    1: "normal",
    2: "alarm",
    3: "offline",
    4: "no_data",
}


def recommended_update_interval(ecu_count: int) -> int:
    """Return a poll interval that stays inside the free monthly quota."""
    calls_per_poll = 1 + max(ecu_count, 1)
    polls_per_month = max(int((FREE_MONTHLY_CALLS * 0.9) / calls_per_poll), 1)
    seconds = int((30 * 24 * 3600) / polls_per_month)
    return max(seconds, MIN_UPDATE_INTERVAL)


class APSystemsDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch APSystems data for all sensors."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: APSystemsAPIClient,
    ) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.client = client
        self.system_details: dict[str, Any] = {}
        interval = entry.options.get(CONF_UPDATE_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=int(interval) if interval else DEFAULT_UPDATE_INTERVAL
            ),
        )

    def _today(self) -> str:
        """Return today's date in the plant timezone when available."""
        timezone_name = self.system_details.get("timezone")
        tzinfo = None
        if isinstance(timezone_name, str) and timezone_name:
            try:
                tzinfo = ZoneInfo(timezone_name)
            except ZoneInfoNotFoundError:
                _LOGGER.debug("Unknown system timezone %s", timezone_name)
        return datetime.now(tzinfo).strftime("%Y-%m-%d")

    async def async_load_details(self) -> dict[str, Any]:
        """Load system details once and cache them."""
        self.system_details = await self.client.get_system_details()
        ecu_ids = self.system_details.get("ecu") or []
        if CONF_UPDATE_INTERVAL not in self.entry.options:
            self.update_interval = timedelta(
                seconds=recommended_update_interval(len(ecu_ids) or 1)
            )
        return self.system_details

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch summary energy and current power."""
        try:
            if not self.system_details:
                await self.async_load_details()

            summary = await self.client.get_system_summary()
            ecu_ids = self.system_details.get("ecu") or []
            power_total = 0.0
            power_samples = 0
            today = self._today()

            for ecu_id in ecu_ids:
                minutely = await self.client.get_ecu_minutely(str(ecu_id), today)
                sample = latest_power_watts(minutely)
                if sample is not None:
                    power_total += sample
                    power_samples += 1

            capacity_kw = parse_float(self.system_details.get("capacity"))
            light = self.system_details.get("light")
            try:
                light_int = int(light) if light is not None else None
            except (TypeError, ValueError):
                light_int = None

            return {
                ATTR_POWER: power_total if power_samples else None,
                ATTR_TODAY: parse_float(summary.get("today")),
                ATTR_MONTH: parse_float(summary.get("month")),
                ATTR_YEAR: parse_float(summary.get("year")),
                ATTR_LIFETIME: parse_float(summary.get("lifetime")),
                ATTR_CAPACITY: capacity_kw,
                ATTR_STATUS: STATUS_LIGHT.get(light_int, None),
            }
        except APSystemsAPIAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except APSystemsAPIRateLimitError as err:
            raise UpdateFailed(
                f"APSystems OpenAPI quota exceeded: {err}"
            ) from err
        except APSystemsAPIError as err:
            raise UpdateFailed(f"Error communicating with API: {err}") from err
