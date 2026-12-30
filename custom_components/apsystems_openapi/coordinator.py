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
    parse_batch_energy,
    parse_batch_power,
    parse_float,
    parse_hourly_energy,
    parse_inverter_summary,
    query_ecu_id,
)
from .const import (
    ATTR_CAPACITY,
    ATTR_CHANNELS,
    ATTR_ECU_ID,
    ATTR_HOURLY,
    ATTR_INVERTERS,
    ATTR_LIFETIME,
    ATTR_MODEL,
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


def calls_per_poll(ecu_count: int) -> int:
    """Return OpenAPI calls used by one coordinator refresh."""
    ecu_count = max(ecu_count, 1)
    # system summary + hourly + ECU minutely + batch power + batch energy
    return 2 + (3 * ecu_count)


def recommended_update_interval(ecu_count: int, inverter_count: int = 0) -> int:
    """Return a poll interval that stays inside the free monthly quota."""
    monthly_lifetime_calls = max(inverter_count, 0) * 30
    budget = max(int(FREE_MONTHLY_CALLS * 0.9) - monthly_lifetime_calls, 1)
    polls_per_month = max(budget // calls_per_poll(ecu_count), 1)
    seconds = int((30 * 24 * 3600) / polls_per_month)
    return max(seconds, MIN_UPDATE_INTERVAL)


def _sum_values(values: list[float | None]) -> float | None:
    """Sum present numeric values."""
    present = [value for value in values if value is not None]
    if not present:
        return None
    return float(sum(present))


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
        self.ecu_inventory: list[dict[str, Any]] = []
        self._lifetime_date: str | None = None
        self._lifetime_cache: dict[str, dict[str, Any]] = {}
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

    def _inverter_count(self) -> int:
        """Return the number of discovered inverters."""
        return sum(len(ecu.get("inverters", [])) for ecu in self.ecu_inventory)

    def _ecu_ids(self) -> list[str]:
        """Return ECU ids from inventory or system details."""
        if self.ecu_inventory:
            return [str(ecu["eid"]) for ecu in self.ecu_inventory if ecu.get("eid")]
        return [str(ecu_id) for ecu_id in (self.system_details.get("ecu") or [])]

    async def async_load_details(self) -> dict[str, Any]:
        """Load system details and inverter inventory once."""
        self.system_details = await self.client.get_system_details()
        await self._async_load_inventory()
        if CONF_UPDATE_INTERVAL not in self.entry.options:
            self.update_interval = timedelta(
                seconds=recommended_update_interval(
                    len(self._ecu_ids()) or 1,
                    self._inverter_count(),
                )
            )
        return self.system_details

    async def _async_load_inventory(self) -> None:
        """Discover ECUs and inverters."""
        inventory: list[dict[str, Any]] = []
        try:
            raw_ecus = await self.client.get_system_inverters()
        except APSystemsAPIError as err:
            _LOGGER.warning("Unable to load inverter inventory: %s", err)
            raw_ecus = []

        for ecu in raw_ecus:
            if not isinstance(ecu, dict) or not ecu.get("eid"):
                continue
            inverters = []
            for inverter in ecu.get("inverter") or []:
                if isinstance(inverter, dict) and inverter.get("uid"):
                    inverters.append(
                        {
                            "uid": str(inverter["uid"]),
                            ATTR_MODEL: inverter.get("type"),
                        }
                    )
            inventory.append(
                {
                    "eid": str(ecu["eid"]),
                    "query_eid": query_ecu_id(str(ecu["eid"])),
                    "type": ecu.get("type"),
                    "inverters": inverters,
                }
            )

        if not inventory:
            for ecu_id in self.system_details.get("ecu") or []:
                inventory.append(
                    {
                        "eid": str(ecu_id),
                        "query_eid": query_ecu_id(str(ecu_id)),
                        "type": None,
                        "inverters": [],
                    }
                )
        self.ecu_inventory = inventory

    async def _async_refresh_lifetime(self, today: str) -> None:
        """Refresh inverter lifetime energy at most once per day."""
        if self._lifetime_date == today and self._lifetime_cache:
            return

        cache: dict[str, dict[str, Any]] = {}
        for ecu in self.ecu_inventory:
            for inverter in ecu.get("inverters", []):
                uid = inverter["uid"]
                try:
                    summary = parse_inverter_summary(
                        await self.client.get_inverter_summary(uid)
                    )
                except APSystemsAPIError as err:
                    _LOGGER.debug("Lifetime refresh failed for %s: %s", uid, err)
                    summary = self._lifetime_cache.get(uid, {})
                cache[uid] = summary
        self._lifetime_cache = cache
        self._lifetime_date = today

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch system, inverter, and channel solar data."""
        try:
            if not self.system_details:
                await self.async_load_details()

            today = self._today()
            await self._async_refresh_lifetime(today)

            summary = await self.client.get_system_summary()
            hourly = parse_hourly_energy(await self.client.get_system_hourly(today))

            power_total = 0.0
            power_samples = 0
            batch_power: dict[str, dict[int, float | None]] = {}
            batch_energy: dict[str, dict[int, float | None]] = {}

            for ecu_id in self._ecu_ids():
                minutely = await self.client.get_ecu_minutely(ecu_id, today)
                sample = latest_power_watts(minutely)
                if sample is not None:
                    power_total += sample
                    power_samples += 1

                batch_power.update(
                    parse_batch_power(
                        await self.client.get_ecu_batch(ecu_id, today, "power")
                    )
                )
                batch_energy.update(
                    parse_batch_energy(
                        await self.client.get_ecu_batch(ecu_id, today, "energy")
                    )
                )

            inverters: dict[str, dict[str, Any]] = {}
            for ecu in self.ecu_inventory:
                for inverter in ecu.get("inverters", []):
                    uid = inverter["uid"]
                    lifetime = self._lifetime_cache.get(uid, {})
                    channel_ids = set(lifetime.get("channels", {}))
                    channel_ids.update(batch_power.get(uid, {}))
                    channel_ids.update(batch_energy.get(uid, {}))

                    channels: dict[int, dict[str, float | None]] = {}
                    for channel in sorted(channel_ids):
                        channels[channel] = {
                            ATTR_POWER: batch_power.get(uid, {}).get(channel),
                            ATTR_TODAY: batch_energy.get(uid, {}).get(channel),
                            ATTR_LIFETIME: (
                                lifetime.get("channels", {})
                                .get(channel, {})
                                .get("lifetime")
                            ),
                        }

                    inverters[uid] = {
                        ATTR_ECU_ID: ecu["eid"],
                        ATTR_MODEL: inverter.get(ATTR_MODEL),
                        ATTR_POWER: _sum_values(
                            [channel[ATTR_POWER] for channel in channels.values()]
                        ),
                        ATTR_TODAY: _sum_values(
                            [channel[ATTR_TODAY] for channel in channels.values()]
                        )
                        or lifetime.get("today"),
                        ATTR_LIFETIME: lifetime.get("lifetime"),
                        ATTR_CHANNELS: channels,
                    }

            capacity_kw = parse_float(self.system_details.get("capacity"))
            light = self.system_details.get("light")
            try:
                light_int = int(light) if light is not None else None
            except (TypeError, ValueError):
                light_int = None

            current_hour = None
            if hourly:
                hour_index = datetime.now().hour
                timezone_name = self.system_details.get("timezone")
                if isinstance(timezone_name, str) and timezone_name:
                    try:
                        hour_index = datetime.now(ZoneInfo(timezone_name)).hour
                    except ZoneInfoNotFoundError:
                        pass
                if 0 <= hour_index < len(hourly):
                    current_hour = hourly[hour_index]

            return {
                ATTR_POWER: power_total if power_samples else None,
                ATTR_TODAY: parse_float(summary.get("today")),
                ATTR_MONTH: parse_float(summary.get("month")),
                ATTR_YEAR: parse_float(summary.get("year")),
                ATTR_LIFETIME: parse_float(summary.get("lifetime")),
                ATTR_CAPACITY: capacity_kw,
                ATTR_STATUS: STATUS_LIGHT.get(light_int, None),
                ATTR_HOURLY: hourly,
                "current_hour": current_hour,
                ATTR_INVERTERS: inverters,
            }
        except APSystemsAPIAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except APSystemsAPIRateLimitError as err:
            raise UpdateFailed(
                f"APSystems OpenAPI quota exceeded: {err}"
            ) from err
        except APSystemsAPIError as err:
            raise UpdateFailed(f"Error communicating with API: {err}") from err
