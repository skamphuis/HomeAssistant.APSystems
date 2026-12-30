"""API client for the APSystems OpenAPI."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import logging
import time
import uuid
from typing import Any

import aiohttp

from .const import API_BASE_URL, API_TIMEOUT, SIGNATURE_METHOD

_LOGGER = logging.getLogger(__name__)

AUTH_ERROR_CODES = {2001, 2002, 2003, 2004}
RATE_LIMIT_CODES = {2005, 7001, 7002, 7003}
NO_DATA_CODES = {1001}

ERROR_MESSAGES = {
    1000: "Data exception",
    1001: "No data",
    2000: "Application account exception",
    2001: "Invalid application account",
    2002: "Application account is not authorized",
    2003: "Application account authorization expired",
    2004: "Application account has no permission",
    2005: "Access limit of the application account exceeded",
    4000: "Request parameter exception",
    4001: "Invalid request parameter",
    5000: "Internal server exception",
    6000: "Communication exception",
    7001: "Server access limit exceeded",
    7002: "Too many requests",
    7003: "The system is busy",
}


class APSystemsAPIError(Exception):
    """Exception to indicate a general API error."""


class APSystemsAPIAuthError(APSystemsAPIError):
    """Exception to indicate an authentication error."""


class APSystemsAPIRateLimitError(APSystemsAPIError):
    """Exception to indicate the OpenAPI quota was exceeded."""


def last_path_segment(path: str) -> str:
    """Return the last URL path segment used in the OpenAPI signature."""
    return path.rstrip("/").rsplit("/", 1)[-1]


def query_ecu_id(ecu_id: str) -> str:
    """Return the ECU id that data endpoints expect.

    Shared sub-user systems report ids as '<main>-<virtual>'. Data queries
    must use the virtual ECU id after the hyphen.
    """
    if "-" in ecu_id:
        return ecu_id.split("-", 1)[1]
    return ecu_id


def build_signature(
    app_id: str,
    app_secret: str,
    method: str,
    path: str,
    timestamp: str,
    nonce: str,
    signature_method: str = SIGNATURE_METHOD,
) -> str:
    """Build the Base64 HMAC signature required by the OpenAPI."""
    string_to_sign = "/".join(
        [
            timestamp,
            nonce,
            app_id,
            last_path_segment(path),
            method.upper(),
            signature_method,
        ]
    )
    digestmod = hashlib.sha256 if signature_method == "HmacSHA256" else hashlib.sha1
    digest = hmac.new(
        app_secret.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        digestmod,
    ).digest()
    return base64.b64encode(digest).decode("utf-8")


def parse_float(value: Any) -> float | None:
    """Parse an API numeric value that may arrive as a string."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def latest_power_watts(payload: dict[str, Any]) -> float | None:
    """Return the newest minutely power sample in watts."""
    power = payload.get("power")
    if not isinstance(power, list) or not power:
        return None
    return parse_float(power[-1])


def parse_hourly_energy(payload: Any) -> list[float | None]:
    """Parse the 24-value hourly energy list."""
    if not isinstance(payload, list):
        return []
    return [parse_float(item) for item in payload]


def parse_batch_power(payload: dict[str, Any]) -> dict[str, dict[int, float | None]]:
    """Parse ECU batch power telemetry into inverter/channel latest watts."""
    power_map = payload.get("power")
    if not isinstance(power_map, dict):
        return {}

    parsed: dict[str, dict[int, float | None]] = {}
    for key, values in power_map.items():
        if not isinstance(key, str) or "-" not in key:
            continue
        uid, channel_text = key.rsplit("-", 1)
        try:
            channel = int(channel_text)
        except ValueError:
            continue
        latest = None
        if isinstance(values, list) and values:
            latest = parse_float(values[-1])
        parsed.setdefault(uid, {})[channel] = latest
    return parsed


def parse_batch_energy(payload: dict[str, Any]) -> dict[str, dict[int, float | None]]:
    """Parse ECU batch daily energy into inverter/channel kWh."""
    energy_list = payload.get("energy")
    if not isinstance(energy_list, list):
        return {}

    parsed: dict[str, dict[int, float | None]] = {}
    for item in energy_list:
        if not isinstance(item, str):
            continue
        parts = item.split("-")
        if len(parts) < 3:
            continue
        energy = parse_float(parts[-1])
        try:
            channel = int(parts[-2])
        except ValueError:
            continue
        uid = "-".join(parts[:-2])
        parsed.setdefault(uid, {})[channel] = energy
    return parsed


def parse_inverter_summary(payload: dict[str, Any]) -> dict[str, Any]:
    """Parse per-channel inverter summary energy values."""
    channels: dict[int, dict[str, float | None]] = {}
    for channel in range(1, 5):
        today = parse_float(payload.get(f"d{channel}"))
        month = parse_float(payload.get(f"m{channel}"))
        year = parse_float(payload.get(f"y{channel}"))
        lifetime = parse_float(payload.get(f"t{channel}"))
        if any(value is not None for value in (today, month, year, lifetime)):
            channels[channel] = {
                "today": today,
                "month": month,
                "year": year,
                "lifetime": lifetime,
            }

    def _sum(field: str) -> float | None:
        values = [
            channel[field]
            for channel in channels.values()
            if channel[field] is not None
        ]
        if not values:
            return None
        return float(sum(values))

    return {
        "channels": channels,
        "today": _sum("today"),
        "month": _sum("month"),
        "year": _sum("year"),
        "lifetime": _sum("lifetime"),
    }


class APSystemsAPIClient:
    """API client for the APSystems OpenAPI."""

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        system_id: str,
        session: aiohttp.ClientSession,
    ) -> None:
        """Initialize the API client."""
        self._app_id = app_id
        self._app_secret = app_secret
        self._system_id = system_id
        self._session = session
        self._base_url = API_BASE_URL

    def _headers(self, method: str, path: str) -> dict[str, str]:
        """Build signed request headers."""
        timestamp = str(int(time.time() * 1000))
        nonce = uuid.uuid4().hex
        return {
            "X-CA-AppId": self._app_id,
            "X-CA-Timestamp": timestamp,
            "X-CA-Nonce": nonce,
            "X-CA-Signature-Method": SIGNATURE_METHOD,
            "X-CA-Signature": build_signature(
                self._app_id,
                self._app_secret,
                method,
                path,
                timestamp,
                nonce,
            ),
            "Content-Type": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make a signed request to the API."""
        url = f"{self._base_url}{path}"
        timeout = aiohttp.ClientTimeout(total=API_TIMEOUT)

        try:
            async with asyncio.timeout(API_TIMEOUT):
                async with self._session.request(
                    method,
                    url,
                    headers=self._headers(method, path),
                    params=params,
                    timeout=timeout,
                ) as response:
                    if response.status in (401, 403):
                        raise APSystemsAPIAuthError(
                            f"Authentication failed with HTTP {response.status}"
                        )
                    response.raise_for_status()
                    payload = await response.json(content_type=None)
        except APSystemsAPIError:
            raise
        except TimeoutError as err:
            raise APSystemsAPIError("Request timeout") from err
        except aiohttp.ClientError as err:
            raise APSystemsAPIError(f"Connection error: {err}") from err
        except ValueError as err:
            raise APSystemsAPIError("API returned invalid JSON") from err

        if not isinstance(payload, dict):
            raise APSystemsAPIError("API returned an unexpected payload")

        code = payload.get("code")
        try:
            code_int = int(code)
        except (TypeError, ValueError) as err:
            raise APSystemsAPIError(f"API returned an invalid code: {code}") from err

        if code_int == 0:
            return payload

        message = payload.get("message") or ERROR_MESSAGES.get(
            code_int, f"API error {code_int}"
        )
        _LOGGER.debug("OpenAPI error %s: %s", code_int, message)
        if code_int in AUTH_ERROR_CODES:
            raise APSystemsAPIAuthError(message)
        if code_int in RATE_LIMIT_CODES:
            raise APSystemsAPIRateLimitError(message)
        if code_int in NO_DATA_CODES:
            return {"code": code_int, "data": {}}
        raise APSystemsAPIError(message)

    async def get_system_details(self) -> dict[str, Any]:
        """Get details for the configured system."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/details/{self._system_id}",
        )
        data = payload.get("data", {})
        return data if isinstance(data, dict) else {}

    async def get_system_summary(self) -> dict[str, Any]:
        """Get today/month/year/lifetime energy for the system."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/summary/{self._system_id}",
        )
        data = payload.get("data", {})
        return data if isinstance(data, dict) else {}

    async def get_ecu_minutely(self, ecu_id: str, date_range: str) -> dict[str, Any]:
        """Get minutely power telemetry for one ECU."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/{self._system_id}/devices/ecu/energy/{query_ecu_id(ecu_id)}",
            params={"energy_level": "minutely", "date_range": date_range},
        )
        data = payload.get("data", {})
        return data if isinstance(data, dict) else {}

    async def get_system_inverters(self) -> list[dict[str, Any]]:
        """Get ECUs and nested inverters for the system."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/inverters/{self._system_id}",
        )
        data = payload.get("data", [])
        return data if isinstance(data, list) else []

    async def get_system_hourly(self, date_range: str) -> list[Any]:
        """Get hourly system energy for one day."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/energy/{self._system_id}",
            params={"energy_level": "hourly", "date_range": date_range},
        )
        data = payload.get("data", [])
        return data if isinstance(data, list) else []

    async def get_ecu_batch(
        self,
        ecu_id: str,
        date_range: str,
        energy_level: str,
    ) -> dict[str, Any]:
        """Get batch inverter power or energy for one ECU."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/{self._system_id}/devices/inverter/batch/energy/{query_ecu_id(ecu_id)}",
            params={"energy_level": energy_level, "date_range": date_range},
        )
        data = payload.get("data", {})
        return data if isinstance(data, dict) else {}

    async def get_inverter_summary(self, inverter_id: str) -> dict[str, Any]:
        """Get today/month/year/lifetime energy for one inverter."""
        payload = await self._request(
            "GET",
            f"/user/api/v2/systems/{self._system_id}/devices/inverter/summary/{inverter_id}",
        )
        data = payload.get("data", {})
        return data if isinstance(data, dict) else {}
