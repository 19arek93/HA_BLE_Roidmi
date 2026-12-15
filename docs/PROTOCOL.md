# Roidmi cleaner BLE protocol (cordless vacuums)

This document records the Bluetooth LE protocol used by Roidmi and some Xiaomi
cordless vacuums that expose the Roidmi cleaner service `0xFFD0` (`FFD1`–`FFD8`).
It is based on live captures from a tested Roidmi X20 Lite unit with firmware
`V0.0.6` / MCU `V0.1.3`, plus the public Roidmi cleaner family code listed in
[Sources](#sources). Model names, frames and behavior below describe that tested
unit unless marked otherwise; other models are tracked in
[docs/COMPATIBILITY.md](COMPATIBILITY.md) and may differ.

The information is provided as-is. The vendor never published this protocol.
Values that were not confirmed on hardware are explicitly marked as unverified.
To report protocol behavior for another model, follow the
[model report guide](COMPATIBILITY.md#how-to-report-a-new-model-or-a-bug).

## Device identification

The tested X20 Lite advertises as **`ROIDMI NEX Vacuum`** and exposes two
vendor services (other models may use a different advertised name but the same
`0xFFD0` service):

- `0000ffd0-0000-1000-8000-00805f9b34fb` — the Roidmi cleaner service used by
  this integration.
- `0000fef5-0000-1000-8000-00805f9b34fb` — Dialog Semiconductor OTA service
  (not used).

Other advertisement data observed on the test unit:

| Item | Observed value |
|---|---|
| Manufacturer data | company ID `0x6000` (24576), payload `52 57 2d 42 4c 45` = ASCII `RW-BLE` |
| Xiaomi service data (`0xFE95`) | MiBeacon frame; product ID `0x0454` = **1108** (`roidmi.cleaner.v1` in the MIoT spec database) |
| TX power | not reported |
| Pairing / bonding | none required for the FFD0 service on the tested firmware |
| Authentication | none required; FFD0 is readable/writable without a Xiaomi token |

The MIoT database describes product ID 1108 as `roidmi.cleaner.v1` (marketed as
NEX S). The same GATT protocol is used by newer Roidmi cleaner models, including
the NEX2 Pro (`roidmi.cleaner.v382`).

## GATT layout

The standard GAP/GATT services (`0x1800`, `0x1801`) and the Xiaomi `0xFE95`
service are present but are not needed by the integration.

| Service | Characteristic | Properties | Used |
|---|---|---|---|
| `0xFFD0` | `FFD1` | read, notify | battery voltage and reported percentage |
| | `FFD2` | read, write without response, notify | state, speed, default power; command channel |
| | `FFD3` | read, notify | usage counters and HEPA filter time |
| | `FFD4` | read, notify | firmware versions |
| | `FFD5` | read, write without response, notify | OTA/unknown; not parsed |
| | `FFD6` | read, notify | error codes |

`FFD7` and `FFD8` are **not present** on the X20 Lite. They exist on NEX2-class
devices and are used there for display/key settings and OTA. Commands that target
those characteristics are not applicable to this model.

Key properties on the test unit:

- Notifications arrive on `FFD1` and `FFD4` shortly after subscribing.
- The device accepts only one BLE connection at a time.
- An idle connection is dropped by the vacuum after roughly **4 seconds**. The
  integration therefore polls periodically, reads the characteristics, and
  disconnects.

## Frame checksum

Most FFD0 frames end with a two-byte big-endian checksum:

```text
checksum = (len(frame) - 2) + sum(frame[0:-2])   (modulo 0x10000)
```

Examples:

```text
42 0c c0 00 00 00 01 14
len = 8; 6 + 0x42 + 0x0c + 0xc0 = 0x0114  -> valid
```

`FFD4` (versions) does not use this checksum. After a command write, `FFD2` can
temporarily contain a short echo of the command (for example `a2 52` or
`a2 51 HH LL`), which is not a valid state frame. The integration ignores
invalid frames, keeps the last known state, and polls after writes until the
command result is confirmed.

## FFD1 — battery voltage

Observed layout (8 bytes):

```text
42 VV VV PP LL 00 CS CS
```

| Byte | Meaning |
|---|---|
| 0 | tag `0x42` |
| 1–2 | pack voltage in **centivolts**, big-endian (e.g. `0x0cc0` = 32.64 V) |
| 3 | reported battery percentage; **always `0x00` on the X20 Lite** |
| 4 | screen-light duration; `0x00` on X20 Lite (no screen) |
| 5 | reserved / zero |
| 6–7 | checksum |

Examples:

```text
42 0b 88 00 00 00 00 db   -> 29.52 V, reported 0%
42 0d 08 00 00 00 00 5d   -> 33.36 V, reported 0%
```

The device is an 8S Li-ion pack (nominal 29.6 V, full charge around 33.6 V).
The voltage value is reliable; the percentage byte is not usable on this model.
See [Battery estimation](#battery-estimation).

## FFD2 — state, speed, default power

Observed layout (8 bytes):

```text
A2 SS MM DD PP PP CS CS
```

| Byte | Meaning |
|---|---|
| 0 | tag `0xA2` |
| 1 | state code |
| 2 | speed code |
| 3 | numeric display type (`0x00` on X20 Lite; `0x55` = percent, `0x56` = last time on NEX2) |
| 4–5 | default low-speed power, big-endian |
| 6–7 | checksum |

State codes:

| Code | State |
|---|---|
| `0x51` | working |
| `0x52` | closed (from vendor code; not observed) |
| `0x53` | standby |
| `0x54` | charging |
| `0x55` | charging |

Speed codes:

| Code | Speed |
|---|---|
| `0x51` | Low |
| `0x52` | Medium |
| `0x53` | High |

Examples:

```text
a2 54 51 00 09 f6 02 4c   -> charging, Low, display type 0, 2550 (60 W)
a2 53 51 00 0c e4 02 3c   -> standby,  Low, display type 0, 3300 (80 W)
a2 51 51 00 09 f6 02 49   -> working,  Low, display type 0, 2550 (60 W)
```

### Low-speed power values

The value in bytes 4–5 selects the power used by the low-speed/default mode.
Known values from the vendor code:

| Raw | Label |
|---:|---|
| 2550 | 60 W |
| 3300 | 80 W |
| 4200 | 100 W |
| 4600 | 110 W |
| 4950 | 130 W |
| 5600 | 150 W |
| 6450 | 180 W |
| 7250 | 200 W |
| 9500 | 280 W |
| 10400 | 300 W |
| 14000 | 400 W |

On the tested X20 Lite (BLE `V0.0.6`, MCU `V0.1.3`), all 11 values in the table
were written and confirmed by a subsequent valid `FFD2` state frame, using both
the 4-byte and 5-byte command variants. The vendor app's default low-speed UI
only offers the three values 60 W, 80 W and 100 W; the remaining constants are
also used elsewhere in the vendor code (for example for high/super speed battery
estimates), and this firmware accepts and stores them as well. Physical suction
or power draw at startup was not measured independently, so a value outside
60/80/100 W should be treated as experimental.

## FFD3 — usage counters

Observed layout (12 bytes):

```text
A3 UU UU UU CC CC CC HH HH HH CS CS
```

| Bytes | Meaning |
|---|---|
| 0 | tag `0xA3` |
| 1–3 | raw "use" counter (vendor name: `deviceTotalUseSeconds`) |
| 4–6 | total cleaning time in seconds |
| 7–9 | HEPA filter used time in seconds |
| 10–11 | checksum |

### Counter semantics

- **Total cleaning time** (bytes 4–6) is the value the vendor app displays. It
  advances **one second per second of motor run** and matches the HEPA filter
  counter. The vendor app estimates cleaned area as `0.8 m²` per cleaning minute.
  This is the only meaningful "time" counter for users.
- **Raw use counter** (bytes 1–3): the vendor code calls it
  `deviceTotalUseSeconds`, but on the X20 Lite it advances about **one unit per
  three seconds of motor run** and does not change while charging or in standby.
  Its exact definition is undocumented; the integration exposes it as a raw
  counter rather than converting it to hours.
- **HEPA filter time** (bytes 7–9) starts at 0 after a filter reset and advances
  one second per second of motor run.

Examples:

```text
before reset:
a3 02 f4 36 07 33 9a 00 ae 01 03 5c
raw use = 193590, cleaning = 471962 s (131.1 h), HEPA = 44545 s (12.4 h)

after reset:
a3 02 f4 45 07 33 c7 00 00 00 02 e9
raw use = 193605, cleaning = 472007 s (131.1 h), HEPA = 0 s
```

Observed deltas during a run: `raw use +45`, `cleaning +135 s`, `HEPA +135 s`
over the same interval — confirming the 1:3:3 relationship.

### Filter remaining

The vendor app uses a maximum HEPA life of **36000 seconds (10 h)**:

```text
remaining = 100 * (1 - hepa_used / 36000), clamped to 0..100
hepa_used == 0 -> 100%
```

When `remaining` reaches 0, the vendor app reports a logical `FilterExpired`
(`MIFDateout`) state. This is not a raw FFD6 error code. The integration adds
`FilterExpired` to its error sensor when the calculated filter life is 0.

Resetting the filter writes `A2 52` and results in `hepa_used = 0`; the total
cleaning counter is not reset. The integration polls `FFD3` until
`hepa_used_seconds == 0` and resends `A2 52` once after 1.5 s if the reset is
not confirmed yet.

## FFD4 — versions

Observed layout (20 bytes, no checksum):

```text
A4 MMMMMM BBBBBB UUUUUU T
```

| Bytes | Meaning |
|---|---|
| 0 | tag `0xA4` |
| 1–6 | MCU version, ASCII, NUL-padded (`V0.1.3`) |
| 7–12 | BLE firmware version, ASCII, NUL-padded (`V0.0.6`) |
| 13–18 | UI version, ASCII, NUL-padded (empty on X20 Lite) |
| 19 | UI theme version (`0` on X20 Lite) |

Example:

```text
a4 56 30 2e 31 2e 33 56 30 2e 30 2e 36 00 00 00 00 00 00 00
```

## FFD6 — errors

Observed layout (8 bytes):

```text
A6 D B F T 00 CS CS
```

| Byte | Meaning |
|---|---|
| 0 | tag `0xA6` |
| 1 | dust/dust-bin error code |
| 2 | brush error code |
| 3 | dust-full error code |
| 4 | temperature-high error code |
| 5 | reserved (`0`) |
| 6–7 | checksum |

Error codes known from the vendor code:

| Code | Name |
|---|---|
| `0x51` | OK |
| `0x52` | BrushBlocked |
| `0x53` | BrushDischarge |
| `0x54` | DustUnInstall (the vendor app remaps `0x54` in the brush slot to MotorAbnormal) |
| `0x55` | DustFull |
| `0x56` | TemperatureHigh |
| `0xF9` | MIFDateout (logical filter expiry) |
| `0x3857` | MotorAbnormal |

Example (all OK):

```text
a6 51 51 51 51 00 01 f0
```

Only the OK state and filter-expiry logic were observed on the test unit; the
other error codes are taken from the vendor plugin and have not been reproduced
on hardware.

## FFD5 — OTA / unknown

Observed read value:

```text
e0 97 00 20 c1 00 00 00 0d 01 00 00 0d 01 00 00 00 00 00 00
```

The bytes did not change between standby and charging in our tests. The
characteristic is part of the OTA path on related models; it is not used by the
integration and firmware updates are out of scope.

## Commands (FFD2 writes)

Writes to `FFD2` use **Write Without Response**.

| Command | Frame | Status on X20 Lite |
|---|---|---|
| Reset HEPA filter counter | `A2 52` | **verified**: HEPA counter went to 0, filter 100% |
| Set default low-speed power | `A2 51 HH LL` | **verified** for all listed 60–400 W values (also with trailing `00`) |
| Set numeric display type | `A2 55` / `A2 56` | not applicable: X20 Lite has no screen and reports display type `0`; not tested |
| Screen light duration | `A2 57 XX` | not applicable / untested (no screen) |
| Screen luminance | `A7 80 XX` on FFD7 | not available: X20 Lite has no FFD7 |
| Filter type / filter time | FFD7 commands | not available: X20 Lite has no FFD7 |
| Firmware update | FFD5 / FFD8 / FEF5 | out of scope; not implemented |

Both command variants were verified on this device: the 4-byte `A2 51 HH LL`
used by the integration and the 5-byte `A2 51 HH LL 00` from some vendor code
paths. After a write, `FFD2` can briefly return the 4-byte command echo (for
example `a2 51 0c e4`) before switching to the valid 8-byte state frame after
roughly half a second. The integration polls `FFD2` until the requested value
appears in a valid state frame.

## Battery estimation

The X20 Lite does not expose a usable state-of-charge value:

- `FFD1` byte 3 is always `0x00` in every observed state (standby, charging,
  working, after full charge).
- No standard Battery Service (`0x180F`) is present.
- Other readable characteristics and the tested advertisement data do not
  contain a percentage.
- The vendor app for the older Roidmi F8 also calculates percentage from pack
  voltage (Gadgetbridge PR #6674); this is consistent with our observations.

The integration estimates the percentage from the 8S pack voltage using an
empirical piecewise curve. Current curve (also in `protocol.py`):

| Pack voltage (V) | Estimated % |
|---:|---:|
| 28.58 | 0 |
| 29.08 | 20 |
| 29.60 | 38 |
| 30.00 | 45 |
| 30.40 | 50 |
| 30.80 | 58 |
| 31.20 | 64 |
| 31.60 | 72 |
| 32.00 | 82 |
| 32.40 | 92 |
| 32.80 | 97 |
| 33.60 | 100 |

The curve is a starting point based on the Gadgetbridge F8 curve, shifted for
the X20 Lite full-charge voltage. It is **an estimate, not a measurement**,
especially under motor load where the voltage sags. The raw reported byte remains
available as a diagnostic entity. Full charge was observed around 33.4–33.6 V.

## Unknowns and ideas for future work

- Exact meaning/unit of the raw "use" counter (`FFD3` bytes 1–3).
- Whether all low-speed power values are accepted by every X20 Lite firmware.
- Error codes other than OK/filter-expired were not reproduced.
- Passive advertisement parsing for battery/state (not present in current data).
- Device authentication / Xiaomi cloud is not used and not required.
- Firmware updates via FFD5/FEF5 are not implemented.
- A dedicated ESPHome Bluetooth proxy is recommended when the vacuum is far from
  the Home Assistant host.

## Sources

- [`devbis/ble2mqtt`](https://github.com/devbis/ble2mqtt), MIT — Roidmi cleaner
  implementation and issue #82 (NEX2 Pro).
- Xiaomi Home plugin `roidmi.cleaner.v382`:
  `https://home.miot-spec.com/download-plugin/roidmi.cleaner.v382`; extracted
  JavaScript reference: <https://gist.github.com/devbis/8d43f97d1bf47831e38ed31d35f0529a>
- MIoT spec entry: <https://home.miot-spec.com/spec/roidmi.cleaner.v1>.
- Gadgetbridge PR #6674 (Roidmi F8, voltage-based battery estimate):
  <https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/6674>.
- Live BLE captures from the author's X20 Lite (firmware V0.0.6, MCU V0.1.3).
