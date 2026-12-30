"""Config flow for the APSystems OpenAPI integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import APSystemsAPIAuthError, APSystemsAPIClient, APSystemsAPIError
from .const import (
    CONF_APP_ID,
    CONF_APP_SECRET,
    CONF_SYSTEM_ID,
    CONF_UPDATE_INTERVAL,
    DOMAIN,
    MIN_UPDATE_INTERVAL,
)
from .coordinator import recommended_update_interval

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_APP_ID): str,
        vol.Required(CONF_APP_SECRET): str,
        vol.Required(CONF_SYSTEM_ID): str,
    }
)


class APSystemsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for APSystems OpenAPI."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            app_id = user_input[CONF_APP_ID].strip()
            app_secret = user_input[CONF_APP_SECRET].strip()
            system_id = user_input[CONF_SYSTEM_ID].strip()
            client = APSystemsAPIClient(
                app_id,
                app_secret,
                system_id,
                async_get_clientsession(self.hass),
            )

            try:
                details = await client.get_system_details()
            except APSystemsAPIAuthError:
                errors["base"] = "invalid_auth"
            except APSystemsAPIError:
                errors["base"] = "cannot_connect"
            except Exception:  # pylint: disable=broad-except
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                if not details:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(system_id)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=f"APSystems {system_id}",
                        data={
                            CONF_APP_ID: app_id,
                            CONF_APP_SECRET: app_secret,
                            CONF_SYSTEM_ID: system_id,
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Return the options flow."""
        return APSystemsOptionsFlow()


class APSystemsOptionsFlow(config_entries.OptionsFlow):
    """Handle APSystems OpenAPI options."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Manage the update interval."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options.get(
            CONF_UPDATE_INTERVAL,
            recommended_update_interval(1, 0),
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_UPDATE_INTERVAL, default=current): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_UPDATE_INTERVAL)
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
