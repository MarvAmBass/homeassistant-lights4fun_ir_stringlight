"""Constants for the Lights4fun IR String Light integration."""

from __future__ import annotations

DOMAIN = "lights4fun_ir_stringlight"

CONF_NAME = "name"
CONF_IR_TEXT_ENTITY_ID = "ir_text_entity_id"

DEFAULT_NAME = "Lights4fun IR String Light"
STEP_DELAY_MS = 250
REARM_DELAY_MS = 250
POST_SEND_DELAY_MS = 1500
STALE_AFTER_HOURS = 12

LEVEL_LOW = 0
LEVEL_MEDIUM_LOW = 1
LEVEL_MEDIUM_HIGH = 2
LEVEL_HIGH = 3

BRIGHTNESS_LOW = 64
BRIGHTNESS_MEDIUM_LOW = 128
BRIGHTNESS_MEDIUM_HIGH = 192
BRIGHTNESS_HIGH = 255

BRIGHTNESS_LEVELS = {
    LEVEL_LOW: BRIGHTNESS_LOW,
    LEVEL_MEDIUM_LOW: BRIGHTNESS_MEDIUM_LOW,
    LEVEL_MEDIUM_HIGH: BRIGHTNESS_MEDIUM_HIGH,
    LEVEL_HIGH: BRIGHTNESS_HIGH,
}

LEVEL_TO_NAME = {
    LEVEL_LOW: "low",
    LEVEL_MEDIUM_LOW: "medium_low",
    LEVEL_MEDIUM_HIGH: "medium_high",
    LEVEL_HIGH: "high",
}

NAME_TO_LEVEL = {
    "low": LEVEL_LOW,
    # Keep legacy labels to restore old entity state cleanly.
    "medium": LEVEL_MEDIUM_HIGH,
    "medium_low": LEVEL_MEDIUM_LOW,
    "medium_high": LEVEL_MEDIUM_HIGH,
    "high": LEVEL_HIGH,
}

CODE_ON = (
    "B3MjdhF0Ah0C4A8DQAEDdAJiBuAZA8AnQAcAHaABQDcAHaABwAtAB8ADAx0CdAJACwlcmnMjoQh0Av//4AIHAgh0Ag=="
)
CODE_OFF = (
    "BpAjZBFsAidgAeADB0ALQANAAQRsAmwGbOAgA0AvACegAQBsIDcAJ+AEAQJsAmwgEwBsoAPADw9UmpAjhQhsAv//kCOFCGwC"
)
CODE_DARKER = (
    "B4cjURFwAhAC4BUDAWQG4BUDQD/AI8ALQAcAEGABAXACQBsAEKABgAsBcAJAB8ADD2KahyOiCHAC//+HI6IIcAI="
)
CODE_BRIGHTER = (
    "B4wjTxFyAiwCQAPAAUALwAOAAQJnBnLgGAMALCABwCcALOAKAUAbACxgAQFyAkAL4AMDD0CajCOhCHIC//+MI6EIcgI="
)

PLATFORMS = ["light"]


def level_to_brightness(level: int) -> int:
    """Map internal 4-level brightness to Home Assistant brightness."""
    return BRIGHTNESS_LEVELS.get(level, BRIGHTNESS_MEDIUM_HIGH)


def brightness_to_level(brightness: int | None, current_level: int | None = None) -> int:
    """Map Home Assistant brightness to internal 4-level brightness."""
    if brightness is None:
        return current_level if current_level is not None else LEVEL_HIGH

    value = max(0, min(255, int(brightness)))
    if value <= 63:
        return LEVEL_LOW
    if value <= 127:
        return LEVEL_MEDIUM_LOW
    if value <= 191:
        return LEVEL_MEDIUM_HIGH
    return LEVEL_HIGH
