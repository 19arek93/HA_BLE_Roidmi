# Roidmi Cordless Vacuum — Home Assistant integration

[![CI](https://github.com/19arek93/ha-roidmi-cordless-vacuum/actions/workflows/ci.yml/badge.svg)](https://github.com/19arek93/ha-roidmi-cordless-vacuum/actions/workflows/ci.yml)
[![Validate HACS](https://github.com/19arek93/ha-roidmi-cordless-vacuum/actions/workflows/validate.yml/badge.svg)](https://github.com/19arek93/ha-roidmi-cordless-vacuum/actions/workflows/validate.yml)
[![GitHub release](https://img.shields.io/github/v/release/19arek93/ha-roidmi-cordless-vacuum)](https://github.com/19arek93/ha-roidmi-cordless-vacuum/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A local Bluetooth LE integration for **Roidmi and Xiaomi cordless vacuums** that
use the Roidmi cleaner service `0xFFD0`. It does not require the vendor app, a
Xiaomi account, or cloud access. The integration is generic: the model and
name come from the Bluetooth advertisement and can be changed in Home
Assistant.

> This is an independent community project. It is not affiliated with or
> endorsed by Roidmi or Xiaomi.

## Based on and credits

This integration is an independent implementation built on the work of the
open-source community and publicly documented protocol knowledge:

- [`devbis/ble2mqtt`](https://github.com/devbis/ble2mqtt) (MIT) — open-source
  implementation of the Roidmi cleaner protocol, used as the main reference for
  BLE frames and commands; see also
  [issue #82](https://github.com/devbis/ble2mqtt/issues/82) (“Support for
  Roidmi NEX2 Pro”).
- Xiaomi Home plugin `roidmi.cleaner.v382` — vendor plugin used only as
  protocol documentation; no vendor code is copied or bundled.
- [Gadgetbridge PR #6674](https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/6674)
  — support for the older Roidmi F8; the voltage-based battery percentage
  approach comes from there.
- [Home Assistant Bluetooth](https://www.home-assistant.io/integrations/bluetooth/),
  [`bleak`](https://github.com/hbldh/bleak) and
  [`bleak-retry-connector`](https://github.com/Bluetooth-Devices/bleak-retry-connector)
  — the Bluetooth LE communication and connection-retry foundation.
- Our own BLE captures from a tested Roidmi X20 Lite (service `0xFFD0`,
  `FFD1`–`FFD6`) and future model reports from the community.

## Compatibility

Only the **Roidmi X20 Lite** (`ROIDMI NEX Vacuum`, BLE `V0.0.6`, MCU `V0.1.3`)
has been fully tested on real hardware so far. Other Roidmi and Xiaomi cordless
vacuums advertising `0xFFD0` can be selected manually and tested with a
read-only probe, but they are currently **untested**. Models without `0xFFD0`
or valid Roidmi frames need a different protocol/integration.

See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the tested/untested
model matrix, status legend and the step-by-step
[instructions for reporting a new model](docs/COMPATIBILITY.md#how-to-report-a-new-model-or-a-bug).
The report guide explains how to collect debug logs, probe results and model
details and how to remove MAC addresses and personal data first.

## What it does

- Connects directly to the vacuum over Bluetooth LE (service `0xFFD0`).
- Reads battery, voltage, working state, charging state, HEPA filter status,
  errors, usage counters and firmware versions when the model supports them.
- Allows **resetting the HEPA filter counter** from Home Assistant when the
  model supports the command.
- Allows changing the **default low-speed power** (the mode used when the
  vacuum starts) from Home Assistant when the model supports the command.
- Supports manual selection of untested Bluetooth devices with a read-only
  compatibility probe (reads `FFD1–FFD6`; never sends commands during setup).
  Partial compatibility is allowed and shown in the **Compatibility** entity.
- Exposes everything as standard HA entities and bundles a ready-to-use
  Lovelace card with a vacuum photo, key readings and quick controls. The card
  is registered automatically and appears in the dashboard card picker as
  **Roidmi Vacuum** after Home Assistant restarts.

## Requirements

- Home Assistant with working Bluetooth or an ESPHome Bluetooth proxy
  (GATT connections are required, not just passive advertisements).
- The vacuum must be within range of the adapter/proxy — ideally at its
  charging spot.
- The vacuum accepts only one BLE connection at a time. While HA is connected,
  the vendor app cannot connect at the same time.
- The vacuum drops idle BLE connections after roughly four seconds on the
  tested unit. The integration therefore connects periodically, reads the data,
  and disconnects. Polling intervals are configurable in the integration
  options or directly on the device page with configuration entities (defaults:
  5 minutes when not charging and when unavailable, 1 minute when charging and
  when working, range 1–360 minutes). The **Refresh now** button requests an
  immediate poll and stays available after a failed poll so it can be used to
  retry. The integration uses Home Assistant's `bleak-retry-connector` for
  reliable connection establishment.

## How it works

The protocol was established from the public Roidmi cleaner family code
(`devbis/ble2mqtt`, MIT license), the Xiaomi Home plugin
`roidmi.cleaner.v382` (used as documentation only), and our own captures from
a Roidmi X20 Lite (firmware V0.0.6, MCU V0.1.3). Values observed on that unit
may differ on other models; reports are tracked in
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

| Characteristic | Contents |
|---|---|
| `FFD1` | pack voltage (centivolts), reported battery byte (always `0` on the tested unit), screen-light duration |
| `FFD2` | working state (`0x51` working, `0x53` standby, `0x54/0x55` charging), speed mode, low-speed power; filter reset (`A2 52`) is written here |
| `FFD3` | counters: total use (raw), cleaning time, HEPA filter usage time |
| `FFD4` | MCU / BLE / UI versions |
| `FFD6` | error codes (brush, dust bin, temperature, filter) |

**Battery percentage** is estimated from the 8S Li-ion pack voltage because the
tested unit does not report a usable percentage over BLE (the raw battery byte
is `0`). The raw value is still available as a diagnostic entity (disabled by
default). Full charge was observed at approximately 32.6–33.6 V.

### Understanding the two usage counters

- **Total cleaning time** (the value the vendor app displays, e.g. ~131 h)
  comes from `FFD3` bytes 4–6. It advances one second per second of motor run
  and matches the HEPA filter counter. The vendor app also estimates cleaned
  area from it (0.8 m² per cleaning minute); this estimate is available as an
  attribute.
- **Total use counter (raw)** comes from `FFD3` bytes 1–3. The vendor code
  names it `deviceTotalUseSeconds`, but on the tested unit it does **not**
  behave like seconds: during motor run it advances about one unit per three
  seconds, and it stays unchanged while charging or in standby. Its exact
  definition is undocumented, so the integration exposes it as a raw counter
  instead of converting it to hours.

## Documentation

- [Compatibility and model reports](docs/COMPATIBILITY.md) — tested/untested
  models, status legend and how to report data for a new model.
- [Protocol notes](docs/PROTOCOL.md) — BLE services, frame layouts, commands,
  counter semantics, battery estimation and unknowns.
- [Development guide](docs/DEVELOPMENT.md) — local setup, tests, architecture,
  card image handling and the BLE investigation tools.
- [Testing](docs/TESTING.md) — what was verified on real hardware and what is
  still inferred from the vendor protocol.
- [Releasing](docs/RELEASING.md) — versioning, GitHub releases and HACS.
- [Changelog](CHANGELOG.md) — release history.
- [Contributing](CONTRIBUTING.md) — how to report issues and send pull requests.
- [Security policy](SECURITY.md).
- [Code of conduct](CODE_OF_CONDUCT.md).

Documentation and code comments are maintained in English. User-facing UI
strings are available in English and Polish.

## Installation

### HACS (recommended)

1. HACS → Integrations → menu → **Custom repositories**.
2. Add `https://github.com/19arek93/ha-roidmi-cordless-vacuum` as an
   **Integration**.
3. Install **Roidmi Cordless Vacuum** and restart Home Assistant.
4. Place the vacuum within range of HA Bluetooth (for example, on its charger).
5. Settings → Devices & services → **Add integration** → **Roidmi Cordless
   Vacuum**. Devices advertising `0xFFD0` are discovered automatically;
   alternatively, the manual flow lists all discovered connectable Bluetooth
   devices for selection, with devices advertising `0xFFD0` sorted at the top
   and marked `✅`. A read-only probe checks which `FFD1–FFD6` characteristics
   return valid Roidmi frames before the entry is created. You can rename the
   device and its entities in Home Assistant after setup.

### Upgrading from 0.8.x / `HA_BLE_Roidmi`

Version `1.0.0` is a breaking cleanup: the integration folder/domain changed
from `roidmi_x20lite` to `roidmi_cordless_vacuum` and the card type changed from
`custom:roidmi-x20lite-card` to `custom:ha-roidmi-cordless-vacuum-card`. Old
config entries and entity IDs are not migrated automatically.

1. Note your existing entity IDs and automations if you need to recreate them.
2. Remove the old **Roidmi X20 Lite** integration entry and, if it remains, the
   old `custom_components/roidmi_x20lite` folder.
3. Update the HACS custom repository URL to
   `https://github.com/19arek93/ha-roidmi-cordless-vacuum` (or remove and
   re-add it), install the update and restart Home Assistant.
4. Add the integration again (**Roidmi Cordless Vacuum**) and select your
   vacuum. Rename the device/entities in HA to keep your preferred names.
5. Replace the old card with the new **Roidmi Vacuum** card (card picker or
   YAML type above). Your old card configuration will not load the new type.

### Manual

Copy the `custom_components/roidmi_cordless_vacuum` directory to
`config/custom_components/` in Home Assistant and restart HA.

## Options

Open **Settings → Devices & services → Roidmi Cordless Vacuum → Configure**, or
use the four configuration number entities on the device page / Lovelace card,
to choose the polling intervals (1–360 minutes each):

- **Poll when not charging** (default 5 minutes) — standby or other non-charging,
  non-working state;
- **Poll when charging** (default 1 minute);
- **Poll when working** (default 1 minute) — while the vacuum reports cleaning;
- **Poll when unavailable** (default 5 minutes) — retry interval after failed
  connection attempts until the vacuum responds again.

Both places edit the same config entry options and apply changes immediately
without reloading the integration.

## Entities

- `sensor.*_battery` — battery % (estimated from voltage; attributes include the raw percentage and voltage)
- `sensor.*_battery_voltage` — pack voltage (V)
- `sensor.*_state` — state: `working`, `standby`, `charging`, `closed`
- `binary_sensor.*_charging` — charging
- `sensor.*_filter_remaining` — remaining HEPA filter life (%)
- `sensor.*_filter_used` — filter usage time (h)
- `sensor.*_error` — active error or `OK`
- `binary_sensor.*_problem` — problem (device class `problem`)
- `button.*_reset_filter` — reset the HEPA filter counter (confirmed by polling `FFD3`)
- `button.*_refresh_now` — request an immediate poll; remains available for retry after failed polls
- `select.*_low_speed_power` — **Power**: default low-speed power used when the
  vacuum starts
- `number.*_interval_not_charging`, `number.*_interval_charging`,
  `number.*_interval_working`, `number.*_interval_unavailable` — configuration
  entities for polling intervals (1–360 minutes)
- diagnostic entities: voltage, filter used time, total cleaning time,
  compatibility (which characteristics answered the read-only probe)
- diagnostic entities disabled by default (can be enabled in HA): reported raw
  battery percentage, raw use counter, firmware/software versions

`sensor.*_error` and `binary_sensor.*_problem` are intentionally based on the
same error state: the sensor gives a readable text summary (`OK`, error names)
with raw code attributes, while the binary sensor has the Home Assistant
`problem` device class for dashboards, automations and device triggers.

## Home Assistant card

The integration bundles a Lovelace card that appears in the dashboard card
picker as **Roidmi Vacuum** after Home Assistant restarts.

### Add the card to a dashboard

1. Open the dashboard and choose **Edit dashboard** (pencil icon).
2. Choose **Add card** (bottom-right button).
3. Select **By card** / **Według karty**, search for **Roidmi**, and select the
   **Roidmi Vacuum** card. Its thumbnail shows the bundled vacuum photo.
4. Pick any entity of your vacuum (the Battery sensor is listed first); the
   card finds the remaining entities automatically.
5. Optionally enter your own **Image URL or path** (see below).
6. Save the card and close the editor.

The card shows the vacuum photo, battery level, estimated voltage (when
available), working/charging state, filter life, active error, default
low-speed power selector, confirmed filter reset and **Refresh now**. The small
filter reset icon sits in the Filter tile next to the **FILTR** label, and the
**Refresh now** icon sits next to the vacuum name in the header. Clicking the
card outside a control opens Home Assistant's standard more-info dialog with
the battery history graph and a link to the device information. Polling
intervals are available in the collapsible section at the bottom and can be
hidden with `show_polling: false`. `show_image: false` hides the photo. The
interface follows the Home Assistant language (English/Polish).

### Use your own vacuum photo

1. Upload your photo to Home Assistant's `config/www/` folder (create `www` if
   it does not exist) using Samba, the File editor/Studio Code Server add-on or
   another file method. For example:
   `config/www/my-vacuum.webp`.
2. In the card editor enter `/local/my-vacuum.webp` in **Image URL or path**
   (or set `image: /local/my-vacuum.webp` in YAML). `/local/` maps to
   `config/www/`.
3. Leave the field empty to use the bundled photo. A portrait image works best;
   the card crops it to fit.

The image is loaded locally from your Home Assistant instance; no cloud upload
or external service is involved. PNG, JPG and WebP images supported by your
browser can be used.

Equivalent YAML (replace the entity with any entity of your vacuum):

```yaml
type: custom:ha-roidmi-cordless-vacuum-card
entity: sensor.roidmi_vacuum_battery
# title: My Vacuum
# image: /local/my-vacuum.webp
# show_image: true
# show_polling: true
```

Example with options: [`examples/custom-card.yaml`](examples/custom-card.yaml).
Alternative without the custom card: [`examples/dashboard.yaml`](examples/dashboard.yaml)
uses only built-in Home Assistant cards; paste it into the Lovelace card
editor and adjust the entity IDs if needed.

## Limitations

- Only the Roidmi X20 Lite has been completely verified on hardware. Other
  Roidmi / Xiaomi models can be selected manually and are tracked as untested
  in [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md); unsupported entities stay
  unknown and commands may be rejected.
- The battery percentage is **estimated**, not measured; voltage sags under
  load, so the result may differ from the LED indication. The curve is based on
  the tested unit and may need adjustment for other models.
- Filter reset and low-speed power writes were confirmed on the tested unit.
  Other models may use different commands or value ranges.
- The default low-speed power is written with `A2 51` on `FFD2`; all listed
  60–400 W values were confirmed by readback on the tested unit. The vendor
  app only exposes 60/80/100 W for the default low-speed setting, and actual
  suction/startup behavior was not measured independently. Not every protocol
  value is necessarily accepted by every firmware.
- If the vacuum is out of range, the entities become unavailable; this is
  normal for BLE.
- If HA is far from the charger, add an ESPHome Bluetooth proxy nearby.
- Models that do not advertise `0xFFD0` or return valid Roidmi frames need a
  different integration.

## Versioning

Semantic Versioning is used; see [CHANGELOG.md](CHANGELOG.md) and
[docs/RELEASING.md](docs/RELEASING.md). Every version is published as a GitHub
Release so HACS can detect updates.

- `0.1.0` — first release: data polling, HEPA filter reset, Lovelace card.
- `0.2.0` — default low-speed power select, clarified raw use counter.
- `0.3.0` — reliable low-speed power confirmation, privacy checks, localized
  UI messages and raw diagnostics disabled by default.
- `0.4.0` — configurable adaptive polling intervals, unavailable backoff,
  cached firmware reads and a Refresh now button.
- `0.5.0` — device-page polling interval entities, untested-device selection
  and compatibility probe, confirmed filter reset, retry-capable BLE
  connections.
- `0.6.0` — separate working/cleaning polling interval, 1–360 minute limits,
  retryable Refresh now button and clearer timeout errors, known compatible
  devices highlighted in the setup list.
- `0.6.1` — documentation audit and updates for the 0.6.x feature set.
- `0.7.0` — bundled Lovelace card with photo, readings, quick controls,
  collapsible polling settings and an entity-picker editor.
- `0.7.1` — readable power dropdown options in dark and light themes.
- `0.8.0` — card renamed to Roidmi Vacuum with photo thumbnails; filter reset
  and Refresh now moved to small icon buttons in the card body and header.
- `1.0.0` — generic Roidmi / Xiaomi cordless vacuum integration and repository
  rename to `ha-roidmi-cordless-vacuum`; removed model-specific defaults;
  compatibility matrix and model-report guide; card type/domain renamed and
  custom vacuum photo option added.
- `1.0.1` — integration brand icon (`brand/icon.png`) shown in Home Assistant
  instead of the missing-icon placeholder.
- `1.0.2` — expanded and moved project credits with source links before the
  Compatibility section.
- `1.0.3` — clicking the card opens the standard Home Assistant more-info
  dialog with history and device information.

## Diagnostic tools

The `tools/` directory contains the scripts used to investigate the protocol
(BLE scan, GATT read, frame decoder, charging logger, filter reset test,
low-speed power test). They require Python and the `bleak` package and read the
device address from `--address` or `ROIDMI_ADDRESS`; they are not needed for the
integration itself. Write tools require `--yes`. See
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for usage.

## Repository structure

```text
custom_components/roidmi_cordless_vacuum/   Home Assistant integration
  frontend/                                  bundled Lovelace card and photo
docs/COMPATIBILITY.md                       tested/untested model matrix and reporting guide
docs/                                       protocol, development, testing, releasing
examples/custom-card.yaml                    bundled card example
examples/dashboard.yaml                      built-in Lovelace cards example
tests/                                       parser and frontend consistency tests
tools/                                       BLE investigation / maintenance scripts
```

## Roadmap and known issues

- Collect user reports for other Roidmi / Xiaomi cordless vacuums and update
  [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).
- Collect more voltage/SOC points to improve the estimated battery curve,
  especially under load, and verify whether other models report a raw battery
  percentage.
- Verify startup/suction behavior of all 11 low-speed power values and more
  error codes on real hardware, including other models.
- Report the protocol quirks upstream to `devbis/ble2mqtt` (product ID 1108,
  raw battery byte, idle disconnect, filter reset, default power command).
- Consider HACS default repository submission once a few GitHub Releases exist
  and repository metadata/brand assets are in place.
- Firmware updates via the vendor OTA characteristics are out of scope.

## Data and privacy

The integration is fully local and does not store credentials. Do not commit
real BLE MAC addresses, raw captures or vendor application code; `logs/`,
`references/`, APK/XAPK files and the virtual environment are ignored by Git.
When reporting a model or bug, follow the redaction steps in
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md#6-remove-personal-data-before-posting)
and never post raw logs containing real addresses or tokens.

## License

MIT — see [LICENSE](LICENSE).
