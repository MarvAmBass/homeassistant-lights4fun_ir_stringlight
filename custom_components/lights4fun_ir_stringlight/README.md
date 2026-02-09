# Lights4fun IR String Light

Home Assistant custom integration for the **Lights4fun IR Lichterkette**.

The integration creates one light entity and sends fixed IR base64 codes via a configured `text.*` entity (for example Zigbee2MQTT `text.kinderzimmer_ir_ir_code_to_send`).

## Features

- On/Off via IR
- Brightness support with 4 internal levels
- Smart brightness mode switching:
  - relative stepping while state is fresh
  - deterministic re-sync after stale periods
- RestoreEntity state restore across Home Assistant restarts
- No IR send during startup restore

## Installation

1. Copy `custom_components/lights4fun_ir_stringlight` into your Home Assistant config directory.
2. Restart Home Assistant.
3. Add integration: **Settings -> Devices & Services -> Add Integration**.
4. Search for **Lights4fun IR String Light**.
5. Configure:
   - `name`
   - `ir_text_entity_id` (picked via entity selector, must be a `text.*` entity)

## How IR sending works

For each IR command the integration does:

1. `text.set_value` with empty string (`""`) to force a state change
2. re-arm delay (`250ms`)
3. `text.set_value` with the IR code
4. post-send delay (`1500ms`)

This ensures repeated identical IR codes are detected and sent reliably.

## Brightness model

Internal levels:

- `0 = low`
- `1 = medium_low`
- `2 = medium_high`
- `3 = high`

Exposed to Home Assistant as brightness values:

- `0 -> 64`
- `1 -> 128`
- `2 -> 192`
- `3 -> 255`

### Fresh vs stale mode

The integration stores `last_control_at` and uses a 12-hour confidence window:

- If the last control action is newer than 12 hours: relative stepping is used
  (for example 50% -> 75% becomes a single `BRIGHTER` step).
- If state is older than 12 hours (or unknown): deterministic explicit sequences
  are used to re-sync the lamp.
- Brightness targets at hard extremes are always explicit:
  - `low` always sends `DARKER x3`
  - `high` always sends `BRIGHTER x3`

### Explicit target sequences (stale mode)

- Target `low`: `DARKER x3`
- Target `medium_low`: `DARKER x3`, then `BRIGHTER x1`
- Target `medium_high`: `DARKER x3`, then `BRIGHTER x2`
- Target `high`: `BRIGHTER x3`

These sequences intentionally overshoot from edge-clamped behavior to set explicit brightness regardless of unknown actual lamp level.

## Notes

- The integration uses fixed IR codes for this lamp model.
- If the lamp is controlled outside Home Assistant, temporary state drift is possible until the next explicit brightness command.
