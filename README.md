# Roidmi X20 Lite — Home Assistant integration

A local Bluetooth LE integration for the **Roidmi X20 Lite** cordless vacuum,
advertised over BLE as **ROIDMI NEX Vacuum**. It does not require the vendor
app, a Xiaomi account, or cloud access.

## What it does

- Connects directly to the vacuum over Bluetooth LE (service `0xFFD0`).
- Reads battery, voltage, working state, charging state, HEPA filter status,
  errors, usage counters and firmware versions.
- Allows **resetting the HEPA filter counter** from Home Assistant.
- Allows changing the **default low-speed power** (the mode used when the
  vacuum starts) from Home Assistant.
- Exposes everything as standard HA entities — a normal Lovelace card is enough.

## Requirements

- Home Assistant with working Bluetooth or an ESPHome Bluetooth proxy
  (GATT connections are required, not just passive advertisements).
- The vacuum must be within range of the adapter/proxy — ideally at its
  charging spot.
- The vacuum accepts only one BLE connection at a time. While HA is connected,
  the vendor app cannot connect at the same time.
- The vacuum drops idle BLE connections after roughly four seconds. The
  integration therefore connects periodically (60 seconds by default), reads
  the data, and disconnects.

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
always `0`). The raw value is still available as a diagnostic entity. Full
charge was observed at approximately 32.6–33.6 V.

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

## Installation

### HACS (recommended)

1. HACS → Integrations → menu → **Custom repositories**.
2. Add `https://github.com/19arek93/HA_BLE_Roidmi` as an **Integration**.
3. Install **Roidmi X20 Lite** and restart Home Assistant.
4. Place the vacuum within range of HA Bluetooth (for example, on its charger).
5. Settings → Devices & services → **Add integration** → “Roidmi X20 Lite”.
   The device should be discovered automatically; confirm it to finish setup.

### Manual

Copy the `custom_components/roidmi_x20lite` directory to
`config/custom_components/` in Home Assistant and restart HA.

## Entities

- `sensor.*_battery` — battery % (estimated from voltage; attributes include the raw percentage and voltage)
- `sensor.*_battery_voltage` — pack voltage (V)
- `sensor.*_state` — state: `working`, `standby`, `charging`, `closed`
- `binary_sensor.*_charging` — charging
- `sensor.*_filter_remaining` — remaining HEPA filter life (%)
- `sensor.*_filter_used` — filter usage time (h)
- `sensor.*_error` — active error or `OK`
- `binary_sensor.*_problem` — problem (device class `problem`)
- `button.*_reset_filter` — reset the HEPA filter counter
- `select.*_low_speed_power` — default low-speed power used when the vacuum starts
- diagnostic entities: voltage, raw battery percentage, raw use counter,
  cleaning time, versions

## Home Assistant card

Example: [`examples/dashboard.yaml`](examples/dashboard.yaml).
Paste it into the Lovelace card editor and adjust the entity IDs if your device
has a different name.

## Limitations

- The battery percentage is **estimated**, not measured; voltage sags under
  load, so the result may differ from the LED indication.
- Filter reset was confirmed on the X20 Lite (after the reset
  `hepa_used_seconds` = 0 and the filter shows 100%).
- The default low-speed power is written with `A2 51` on `FFD2`; 60 W and 80 W
  were confirmed on the device. Not every protocol value is necessarily
  accepted by every X20 Lite firmware.
- If the vacuum is out of range, the entities become unavailable; this is
  normal for BLE.
- If HA is far from the charger, add an ESPHome Bluetooth proxy nearby.

## Versioning

- `0.1.0` — first release: data polling, HEPA filter reset, Lovelace card.
- `0.2.0` — add default low-speed power select, clarify the two usage counters.

## Diagnostic tools

The `tools/` directory contains the scripts used to investigate the protocol
(BLE scan, GATT read, frame decoder, charging logger, filter reset test). They
require Python and the `bleak` package; they are not needed for the integration
itself.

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
