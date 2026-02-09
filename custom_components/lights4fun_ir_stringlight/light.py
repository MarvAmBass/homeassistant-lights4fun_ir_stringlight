"""Light platform for Lights4fun IR String Light."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .const import (
    CODE_BRIGHTER,
    CODE_DARKER,
    CODE_OFF,
    CODE_ON,
    CONF_IR_TEXT_ENTITY_ID,
    CONF_NAME,
    LEVEL_HIGH,
    LEVEL_LOW,
    LEVEL_MEDIUM_HIGH,
    LEVEL_MEDIUM_LOW,
    LEVEL_TO_NAME,
    NAME_TO_LEVEL,
    POST_SEND_DELAY_MS,
    REARM_DELAY_MS,
    STALE_AFTER_HOURS,
    STEP_DELAY_MS,
    brightness_to_level,
    level_to_brightness,
)

_LOGGER = logging.getLogger(__name__)
ATTR_LAST_CONTROL_AT = "last_control_at"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Lights4fun IR String Light entity."""
    config = {**entry.data, **entry.options}
    async_add_entities([Lights4funIrStringLight(hass, entry, config)])


class Lights4funIrStringLight(LightEntity, RestoreEntity):
    """IR controlled Lights4fun string light."""

    _attr_should_poll = False
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        config: dict[str, Any],
    ) -> None:
        self.hass = hass
        self._entry = entry

        self._attr_name = config[CONF_NAME]
        self._attr_unique_id = f"{entry.entry_id}_light"

        self._ir_text_entity_id: str = config[CONF_IR_TEXT_ENTITY_ID]

        self._attr_is_on = False
        self._current_level = LEVEL_HIGH
        self._last_control_at: datetime | None = None

        self._lock = asyncio.Lock()

    @property
    def color_mode(self) -> ColorMode | None:
        """Return active color mode when on."""
        return ColorMode.BRIGHTNESS if self._attr_is_on else None

    @property
    def brightness(self) -> int:
        """Return brightness in HA scale."""
        return level_to_brightness(self._current_level)

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Return additional state attributes."""
        return {
            "brightness_level": LEVEL_TO_NAME[self._current_level],
            "ir_text_entity_id": self._ir_text_entity_id,
            ATTR_LAST_CONTROL_AT: self._last_control_at.isoformat()
            if self._last_control_at
            else None,
        }

    async def async_added_to_hass(self) -> None:
        """Restore previous state after restart without sending IR."""
        await super().async_added_to_hass()

        last_state = await self.async_get_last_state()
        if last_state is None:
            self._attr_is_on = False
            self._current_level = LEVEL_HIGH
            self.async_write_ha_state()
            return

        self._attr_is_on = last_state.state not in {
            STATE_OFF,
            STATE_UNAVAILABLE,
            STATE_UNKNOWN,
        }

        attr_level = last_state.attributes.get("brightness_level")
        if isinstance(attr_level, str):
            restored_level = NAME_TO_LEVEL.get(attr_level.lower())
            if restored_level is not None:
                self._current_level = restored_level
                self._restore_last_control_at(last_state.attributes.get(ATTR_LAST_CONTROL_AT))
                self.async_write_ha_state()
                return

        restored_brightness = last_state.attributes.get(ATTR_BRIGHTNESS)
        if isinstance(restored_brightness, (int, float)):
            self._current_level = brightness_to_level(int(restored_brightness))
        else:
            self._current_level = LEVEL_HIGH
        self._restore_last_control_at(last_state.attributes.get(ATTR_LAST_CONTROL_AT))

        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on and optionally adjust brightness."""
        async with self._lock:
            if not self._attr_is_on:
                await self._send_ir(CODE_ON)
                self._attr_is_on = True

            if ATTR_BRIGHTNESS in kwargs:
                target_level = brightness_to_level(
                    kwargs.get(ATTR_BRIGHTNESS),
                    self._current_level,
                )
                await self._set_level(target_level)
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        async with self._lock:
            await self._send_ir(CODE_OFF)
            self._attr_is_on = False
            self.async_write_ha_state()

    async def _send_ir(self, code: str) -> None:
        """Send raw IR code through configured text entity.

        The text transport needs a value change to reliably resend the same code,
        so we clear first, then wait briefly, then set the desired code.
        """
        rearm_seconds = REARM_DELAY_MS / 1000.0
        await self.hass.services.async_call(
            "text",
            "set_value",
            {
                "entity_id": self._ir_text_entity_id,
                "value": "",
            },
            blocking=True,
        )
        if rearm_seconds > 0:
            await asyncio.sleep(rearm_seconds)

        _LOGGER.debug(
            "Sending IR via %s (prefix=%s..., len=%d)",
            self._ir_text_entity_id,
            code[:10],
            len(code),
        )
        await self.hass.services.async_call(
            "text",
            "set_value",
            {
                "entity_id": self._ir_text_entity_id,
                "value": code,
            },
            blocking=True,
        )
        self._last_control_at = dt_util.utcnow()
        post_send_seconds = POST_SEND_DELAY_MS / 1000.0
        if post_send_seconds > 0:
            await asyncio.sleep(post_send_seconds)

    async def _set_level(self, target_level: int) -> None:
        """Set brightness using relative steps when fresh, explicit resync when stale."""
        target = max(LEVEL_LOW, min(LEVEL_HIGH, target_level))
        is_stale = self._is_state_stale()

        # Always overshoot explicit extremes to guarantee known hard endpoints.
        if target == LEVEL_LOW:
            _LOGGER.debug("Using explicit minimum overshoot sequence")
            sequence = [CODE_DARKER, CODE_DARKER, CODE_DARKER]
        elif target == LEVEL_HIGH:
            _LOGGER.debug("Using explicit maximum overshoot sequence")
            sequence = [CODE_BRIGHTER, CODE_BRIGHTER, CODE_BRIGHTER]
        elif not is_stale and target == self._current_level:
            return
        elif is_stale:
            _LOGGER.debug(
                "Using explicit brightness sequence (state stale, last_control_at=%s)",
                self._last_control_at.isoformat() if self._last_control_at else "none",
            )
            # Re-sync from known minimum and then step up to desired middle level.
            if target == LEVEL_MEDIUM_LOW:
                sequence = [CODE_DARKER, CODE_DARKER, CODE_DARKER, CODE_BRIGHTER]
            else:
                sequence = [
                    CODE_DARKER,
                    CODE_DARKER,
                    CODE_DARKER,
                    CODE_BRIGHTER,
                    CODE_BRIGHTER,
                ]
        else:
            _LOGGER.debug(
                "Using relative brightness sequence (fresh state, current=%d target=%d)",
                self._current_level,
                target,
            )
            if target > self._current_level:
                sequence = [CODE_BRIGHTER] * (target - self._current_level)
            else:
                sequence = [CODE_DARKER] * (self._current_level - target)

        delay_seconds = STEP_DELAY_MS / 1000.0
        for index, code in enumerate(sequence):
            await self._send_ir(code)
            if delay_seconds > 0 and index < len(sequence) - 1:
                await asyncio.sleep(delay_seconds)

        self._current_level = target

    def _restore_last_control_at(self, value: Any) -> None:
        """Restore last control timestamp from entity attributes."""
        if not isinstance(value, str) or not value:
            self._last_control_at = None
            return

        parsed = dt_util.parse_datetime(value)
        if parsed is None:
            self._last_control_at = None
            return

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.UTC)
        self._last_control_at = parsed

    def _is_state_stale(self) -> bool:
        """Return True when our assumed level is too old to trust."""
        if self._last_control_at is None:
            return True
        return dt_util.utcnow() - self._last_control_at >= timedelta(hours=STALE_AFTER_HOURS)
