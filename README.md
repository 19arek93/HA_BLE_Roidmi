# Roidmi X20 Lite — Home Assistant integration

[![CI](https://github.com/19arek93/HA_BLE_Roidmi/actions/workflows/ci.yml/badge.svg)](https://github.com/19arek93/HA_BLE_Roidmi/actions/workflows/ci.yml)
[![Validate HACS](https://github.com/19arek93/HA_BLE_Roidmi/actions/workflows/validate.yml/badge.svg)](https://github.com/19arek93/HA_BLE_Roidmi/actions/workflows/validate.yml)
[![GitHub release](https://img.shields.io/github/v/release/19arek93/HA_BLE_Roidmi)](https://github.com/19arek93/HA_BLE_Roidmi/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A local Bluetooth LE integration for the **Roidmi X20 Lite** cordless vacuum,
advertised over BLE as **ROIDMI NEX Vacuum**. It does not require the vendor
app, a Xiaomi account, or cloud access.

> This is an independent community project. It is not affiliated with or
> endorsed by Roidmi or Xiaomi.

## What it does

- Connects directly to the vacuum over Bluetooth LE (service `0xFFD0`).
- Reads battery, voltage, working state, charging state, HEPA filter status,
  errors, usage counters and firmware versions.
- Allows **resetting the HEPA filter counter** from Home Assistant.
- Allows changing the **default low-speed power** (the mode used when the
  vacuum starts) from Home Assistant.
- Supports manual selection of untested Bluetooth devices with a read-only
  compatibility probe (reads `FFD1–FFD6`; never sends commands during setup).
- Exposes everything as standard HA entities and bundles a ready-to-use
  Lovelace card with the vacuum photo, key readings and quick controls.
  The card is registered automatically and appears in the dashboard card
  picker as **Roidmi Vacuum** after Home Assistant restarts.

## Requirements

- Home Assistant with working Bluetooth or an ESPHome Bluetooth proxy
  (GATT connections are required, not just passive advertisements).
- The vacuum must be within range of the adapter/proxy — ideally at its
  charging spot.
- The vacuum accepts only one BLE connection at a time. While HA is connected,
  the vendor app cannot connect at the same time.
- The vacuum drops idle BLE connections after roughly four seconds. The
  integration therefore connects periodically, reads the data, and disconnects.
  Polling intervals are configurable in the integration options or directly
  on the device page with configuration entities (defaults: 5 minutes when not
  charging and when unavailable, 1 minute when charging and when working,
  range 1–360 minutes). The **Refresh now** button requests an immediate poll
  and stays available after a failed poll so it can be used to retry. The
  integration uses Home Assistant's `bleak-retry-connector` for reliable
  connection establishment.

## How it works

The protocol was established from the public Roidmi cleaner family code
(`devbis/ble2mqtt`, MIT license), the Xiaomi Home plugin
`roidmi.cleaner.v382` (used as documentation only), and our own captures from
an X20 Lite (firmware V0.0.6, MCU V0.1.3).

| Characteristic | Contents |
|---|---|
| `FFD1` | pack voltage (centivolts), reported battery byte (always 0 on X20 Lite), screen-light duration |
| `FFD2` | working state (`0x51` working, `0x53` standby, `0x54/0x55` charging), speed mode, low-speed power; filter reset (`A2 52`) is written here |
| `FFD3` | counters: total use (raw), cleaning time, HEPA filter usage time |
| `FFD4` | MCU / BLE / UI versions |
| `FFD6` | error codes (brush, dust bin, temperature, filter) |

**Battery percentage** is estimated from the 8S Li-ion pack voltage because
the X20 Lite does not report a usable percentage over BLE (the `FFD1` byte is
always `0`). The raw value is still available as a diagnostic entity (disabled
by default). Full charge was observed at approximately 32.6–33.6 V.

### Understanding the two usage counters

- **Total cleaning time** (the value the vendor app displays, e.g. ~131 h)
  comes from `FFD3` bytes 4–6. It advances one second per second of motor run
  and matches the HEPA filter counter. The vendor app also estimates cleaned
  area from it (0.8 m² per cleaning minute); this estimate is available as an
  attribute.
- **Total use counter (raw)** comes from `FFD3` bytes 1–3. The vendor code
  names it `deviceTotalUseSeconds`, but on the X20 Lite it does **not** behave
  like seconds: during motor run it advances about one unit per three seconds,
  and it stays unchanged while charging or in standby. Its exact definition is
  undocumented, so the integration exposes it as a raw counter instead of
  converting it to hours.

## Documentation

- [Protocol notes](docs/PROTOCOL.md) — BLE services, frame layouts, commands,
  counter semantics, battery estimation and unknowns.
- [Development guide](docs/DEVELOPMENT.md) — local setup, tests, architecture
  and the BLE investigation tools.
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
2. Add `https://github.com/19arek93/HA_BLE_Roidmi` as an **Integration**.
3. Install **Roidmi X20 Lite** and restart Home Assistant.
4. Place the vacuum within range of HA Bluetooth (for example, on its charger).
5. Settings → Devices & services → **Add integration** → “Roidmi X20 Lite”.
   Devices advertising `0xFFD0` are discovered automatically; alternatively,
   the manual flow lists all discovered Bluetooth devices for selection, with
   known compatible Roidmi devices sorted at the top and marked `✅`. A
   read-only probe checks which `FFD1–FFD6` characteristics return valid
   Roidmi frames before the entry is created.

### Manual

Copy the `custom_components/roidmi_x20lite` directory to
`config/custom_components/` in Home Assistant and restart HA.

## Options

Open **Settings → Devices & services → Roidmi X20 Lite → Configure**, or use
the four configuration number entities on the device page / Lovelace card, to
choose the polling intervals (1–360 minutes each):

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
- diagnostic entities: battery voltage, filter used time, total cleaning time,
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

1. Edit the dashboard and choose **Add card**.
2. Search for **Roidmi Vacuum** and select the card; its thumbnail shows the
   bundled vacuum photo.
3. Pick any entity of the vacuum (the Battery sensor is listed first); the
   card finds the remaining entities automatically.
4. Save the dashboard.

The card shows the bundled vacuum photo, battery level, estimated voltage
(when available), working/charging state, filter life, active error, default
low-speed power selector, confirmed filter reset and **Refresh now**. The small
filter reset icon sits in the Filter tile next to the **FILTR** label, and the
**Refresh now** icon sits next to the vacuum name in the header. Polling
intervals are available in the collapsible section at the bottom and can be
hidden with `show_polling: false`. `show_image: false` hides the photo. The
interface follows the Home Assistant language (English/Polish).

Equivalent YAML (replace the entity with any entity of your vacuum):

```yaml
type: custom:roidmi-x20lite-card
entity: sensor.roidmi_x20_lite_battery
```

Example with options: [`examples/custom-card.yaml`](examples/custom-card.yaml).

Alternative without the custom card: [`examples/dashboard.yaml`](examples/dashboard.yaml)
uses only built-in Home Assistant cards; paste it into the Lovelace card
editor and adjust the entity IDs if needed.

## Limitations

- The battery percentage is **estimated**, not measured; voltage sags under
  load, so the result may differ from the LED indication.
- Filter reset was confirmed on the X20 Lite (after the reset
  `hepa_used_seconds` = 0 and the filter shows 100%). The integration now
  polls `FFD3` until the reset is confirmed and resends `A2 52` once if needed.
- Other Roidmi or Xiaomi models may be selected manually, but only the X20 Lite
  (`ROIDMI NEX Vacuum`, firmware V0.0.6 / MCU V0.1.3) has been tested. The
  read-only probe reports partial compatibility; unsupported entities stay
  unknown and commands may be rejected.
- The default low-speed power is written with `A2 51` on `FFD2`; all listed
  60–400 W values were confirmed by readback on the test X20 Lite. The vendor
  app only exposes 60/80/100 W for the default low-speed setting, and actual
  suction/startup behavior for the other values was not measured independently.
  Not every protocol value is necessarily accepted by every firmware.
- If the vacuum is out of range, the entities become unavailable; this is
  normal for BLE.
- If HA is far from the charger, add an ESPHome Bluetooth proxy nearby.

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

## Diagnostic tools

The `tools/` directory contains the scripts used to investigate the protocol
(BLE scan, GATT read, frame decoder, charging logger, filter reset test,
low-speed power test). They require Python and the `bleak` package and read the
device address from `--address` or `ROIDMI_ADDRESS`; they are not needed for the
integration itself. Write tools require `--yes`. See
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for usage.

## Repository structure

```text
custom_components/roidmi_x20lite/   Home Assistant integration
  frontend/                         bundled Lovelace card and photo
docs/                               protocol, development, testing, releasing
examples/custom-card.yaml           bundled card example
examples/dashboard.yaml             built-in Lovelace cards example
tests/                              parser and frontend consistency tests
tools/                              BLE investigation / maintenance scripts
```

## Roadmap and known issues

- Collect more voltage/SOC points to improve the estimated battery curve,
  especially under load.
- Verify startup/suction behavior of all 11 low-speed power values and more
  error codes on real hardware.
- Report the X20 Lite quirks upstream to `devbis/ble2mqtt` (product ID 1108,
  raw battery byte, idle disconnect, filter reset, default power command).
- Consider HACS default repository submission once a few GitHub Releases exist
  and repository metadata/brand assets are in place.
- Firmware updates via the vendor OTA characteristics are out of scope.

## Data and privacy

The integration is fully local and does not store credentials. Do not commit
real BLE MAC addresses, raw captures or vendor application code; `logs/`,
`references/`, APK/XAPK files and the virtual environment are ignored by Git.

## Sources and credits

- [`devbis/ble2mqtt`](https://github.com/devbis/ble2mqtt) — open-source (MIT)
  implementation of the Roidmi cleaner protocol; issue #82 “Support for Roidmi
  NEX2 Pro”.
- Xiaomi Home plugin `roidmi.cleaner.v382` — used as protocol documentation,
  without copying vendor code.
- [Gadgetbridge PR #6674](https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/6674)
  — support for the older Roidmi F8; the voltage-based percentage approach
  comes from there.
- Our own BLE captures from the X20 Lite (service 0xFFD0, FFD1–FFD6).

## License

MIT — see [LICENSE](LICENSE).
