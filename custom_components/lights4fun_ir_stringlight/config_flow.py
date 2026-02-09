"""Config flow for Lights4fun IR String Light."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.selector import selector

from .const import (
    CONF_IR_TEXT_ENTITY_ID,
    CONF_NAME,
    DEFAULT_NAME,
    DOMAIN,
)


class Lights4funConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow for Lights4fun IR String Light."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            text_entity_id = user_input[CONF_IR_TEXT_ENTITY_ID].strip()
            user_input[CONF_IR_TEXT_ENTITY_ID] = text_entity_id

            if not text_entity_id.startswith("text."):
                errors[CONF_IR_TEXT_ENTITY_ID] = "invalid_text_entity"
            else:
                await self.async_set_unique_id(text_entity_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data=user_input,
                )

        default_name = user_input.get(CONF_NAME, DEFAULT_NAME) if user_input else DEFAULT_NAME
        default_text = user_input.get(CONF_IR_TEXT_ENTITY_ID) if user_input else None

        schema: dict[Any, Any] = {
            vol.Required(CONF_NAME, default=default_name): str,
        }
        if default_text:
            schema[vol.Required(CONF_IR_TEXT_ENTITY_ID, default=default_text)] = selector(
                {
                    "entity": {
                        "domain": "text",
                    }
                }
            )
        else:
            schema[vol.Required(CONF_IR_TEXT_ENTITY_ID)] = selector(
                {
                    "entity": {
                        "domain": "text",
                    }
                }
            )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(schema),
            errors=errors,
        )
