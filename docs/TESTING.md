# Testing and verification

This page records what was actually verified on real hardware and what is only
inferred from the vendor protocol. Update it whenever new behavior is confirmed
or a new firmware/model is tested. The per-model summary lives in
[docs/COMPATIBILITY.md](COMPATIBILITY.md).

## Test environment

| Item | Value |
|---|---|
| Tested device | Roidmi X20 Lite (advertised as `ROIDMI NEX Vacuum`) |
| BLE firmware | `V0.0.6` |
| MCU firmware | `V0.1.3` |
| UI version | empty / not present on this model |
| Development host | Windows 11, Python 3.13, bleak 3.1.0 |
| Home Assistant | current official release, VM with host Bluetooth adapter |

The device address is intentionally not recorded in the repository. The MAC
address observed during development is not needed to reproduce the tests.
Other Roidmi/Xiaomi cordless models are currently untested; follow
[the model report guide](COMPATIBILITY.md#how-to-report-a-new-model-or-a-bug)
to contribute data.

## Automated tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\ruff.exe check .
node --check custom_components/roidmi_cordless_vacuum/frontend/ha-roidmi-cordless-vacuum-card.js
```

`tests/test_protocol.py` covers:

- checksum validation for FFD1, FFD2 and FFD3, and rejection of the short FFD2
  echo (`a2 52`);
- voltage parsing (`0x0cc0` -> 32.64 V), raw battery byte and estimation flag;
- state/speed/power parsing for charging, standby and working frames;
- preservation of the last valid state when an invalid FFD2 frame is received;
- before/after filter-reset FFD3 frames (HEPA 44545 s -> 0 s, filter 0% -> 100%);
- raw counter values and estimated cleaned area;
- version parsing from FFD4;
- error frame parsing (`OK`);
- battery curve endpoints;
- low-speed power label -> raw value mapping.

`tests/test_frontend.py` checks that the bundled card script and photo exist,
that `CARD_VERSION` matches `manifest.json`, and that the frontend module and
static path are registered in the integration setup. CI also runs
`node --check` on the card script. The card layout and interactions were
verified in Chromium against a mocked Home Assistant state (normal, error,
offline, narrow and dark variants, reset confirmation/cancel, busy states,
polling section, 44 px thumbnail preview and custom image configuration);
verification inside a live Home Assistant instance is still listed in the
manual checklist below.

## Hardware verification matrix (tested Roidmi X20 Lite)

| Behavior | Status | Evidence / notes |
|---|---|---|
| Discover `ROIDMI NEX Vacuum`, service `0xFFD0` | Verified | BLE scan and GATT dump |
| FFD1 voltage and battery byte | Verified | 29–33.6 V observed; byte 3 always `0x00` |
| FFD2 state standby / charging / working | Verified | `0x53`, `0x54`, `0x51` frames |
| FFD3 counters and HEPA time | Verified | counters advance only while motor runs |
| FFD4 firmware versions | Verified | `V0.1.3` / `V0.0.6` |
| FFD6 error frame `OK` | Verified | `a6 51 51 51 51 00 01 f0` |
| HEPA filter reset (`A2 52`) | Verified | HEPA 44545 s -> 0 s; filter 0% -> 100%; errors `OK`; integration polls FFD3 and resends once if unconfirmed |
| Untested-device read-only compatibility probe | Implemented | Reads FFD1–FFD6 without writes and records supported characteristics; only the X20 Lite frames and direct BLE tools were tested, other models are untested |
| BLE retry connector | Implemented | Connections use `bleak_retry_connector.establish_connection`; the `BleakClient.connect()` warning should disappear after updating |
| Low-speed power 60–400 W (`A2 51`) | Verified readback | All 11 values in `docs/PROTOCOL.md` confirmed in valid FFD2 state frames; 4-byte and 5-byte commands both work |
| Vacuum starts in the configured power | Not measured independently | FFD2 setting readback is verified; startup behavior was not bench-measured |
| Idle BLE disconnect | Verified | dropped after ~2–4 s without activity |
| No pairing / auth required | Verified on test unit | direct reads and writes succeeded |
| Battery percentage from device | Not available | raw byte stays 0; integration estimates from voltage |
| Battery voltage curve | Estimated | based on Gadgetbridge F8 curve, adjusted for X20 Lite full voltage |
| Logical filter expiry at 0% | Verified via formula / vendor code | plugin uses 36000 s max filter life |
| Other error codes (0x52–0x56, 0xF9, 0x3857) | Not reproduced | mapping taken from vendor plugin |
| State `closed` (`0x52`) | Not observed | mapping from vendor plugin |
| Display type / screen-light commands | Not applicable / untested | X20 Lite has no screen; FFD2 byte 3 = 0; FFD7 absent |
| Other low-speed values (100–400 W) | Verified readback | Accepted and stored by firmware; vendor app UI only offers 60/80/100 W for default low speed; actual motor response not measured |
| Firmware update / OTA | Not implemented | FFD5/FEF5/FFD8 out of scope |
| Bundled Lovelace card | Implemented | Registered as `custom:ha-roidmi-cordless-vacuum-card`; syntax checked in CI, layout and interactions checked against mocked Home Assistant data in Chromium; live Home Assistant verification is in the manual checklist |

## Observed counter behavior

Frames captured during development:

```text
before filter reset: a3 02 f4 36 07 33 9a 00 ae 01 03 5c
after filter reset:  a3 02 f4 45 07 33 c7 00 00 00 02 e9
```

- Total cleaning time: 471962 s (130.99 h) -> 472007 s (131.11 h)
- HEPA time: 44545 s -> 0 s
- Raw use counter: 193590 -> 193605 (+15 while cleaning increased by 45)
- During a motor run: raw use +45, cleaning +135 s, HEPA +135 s.

This is why the raw use counter is exposed as a raw number (one increment per
roughly three seconds of motor run) and only total cleaning time is converted
to hours. Charging and standby do not advance any of these counters.

## Charging observations

During one charge cycle the pack voltage rose from approximately 29.5 V to
33.4–33.6 V; the raw percentage byte stayed at `0x00` throughout. A full charge
was indicated by the device LEDs and by the voltage level, not by a BLE
percentage. The integration's default curve treats 33.6 V as 100% and clamps
anything above it to 100%; treat values under load as approximate.

## Manual test checklist

Use this checklist after changing the parser, coordinator, card or testing a
new firmware/model. Put the vacuum next to the development host and close any
vendor app.

1. **Scan**: `tools/probe_scan.py --duration 15` finds the device advertising
   `0xFFD0`.
2. **GATT**: `tools/probe_gatt.py --listen 10` shows `FFD1`–`FFD6` (and whether
   optional `FFD7`/`FFD8` exist on this model).
3. **Read**: `tools/probe_live.py --listen 5` decodes the current state and
   prints the firmware versions.
4. **Charging**: plug in the charger; state changes to `charging` and voltage
   rises. Unplug; state returns to standby/working as appropriate.
5. **Filter reset**: note HEPA used time; in HA press **Reset filter**; confirm
   HEPA used time becomes 0 and filter shows 100%, then press **Refresh now**
   and confirm it stays 0. Only do this if you intend to reset the filter
   counter.
6. **Low-speed power**: in HA select `80 W`, confirm the select updates (or press
   **Refresh now**), then restore `60 W`. If you want to verify startup
   behavior, start the vacuum after each setting and observe the power LEDs.
7. **Options**: open **Configure** and the device-page configuration entities;
   check that the four polling intervals default to 5/1/1/5 minutes, can be
   changed between 1 and 360 minutes, and stay synchronized in both places.
8. **Untested device flow**: in **Add integration → Roidmi Cordless Vacuum**,
   select a discovered device manually; confirm the read-only probe reports
   `FFD1`–`FFD6` results and that an unrelated Bluetooth device without valid
   Roidmi frames is rejected. Devices advertising `0xFFD0` are sorted first and
   marked `✅`.
9. **Out of range**: move the vacuum away; entities become unavailable; confirm
   the unavailable retry interval is used, that the **Refresh now** button
   stays clickable, and that the error log contains a descriptive timeout/BLE
   message. Bring it back and press **Refresh now** or wait for the next poll
   to recover.
10. **Log check**: confirm no `BleakClient.connect() called without
    bleak-retry-connector` warning appears in the Home Assistant log.
11. **Bundled card**: after restarting Home Assistant, open a dashboard and use
    **Add card → By card → Roidmi Vacuum**. Confirm the picker name and that
    its thumbnail shows the vacuum photo. Pick the Battery sensor and save the
    card. Confirm the photo, battery/voltage, state, filter and error are
    shown, the small filter-reset icon is inline with **FILTR**, **Refresh now**
    is next to the vacuum name and both show a busy state; **Reset filter**
    asks for confirmation; **Refresh now** works while the vacuum is
    unavailable; the polling section expands and edits the four intervals; the
    card fits a narrow column and dark theme. Click the card background, photo
    or readings and confirm Home Assistant opens the standard more-info dialog
    with the battery history graph and a link to the device information; confirm
    clicks on buttons, the power dropdown and polling controls do not open it.
    Check both Polish and English UI languages.
12. **Card image**: upload a test photo to `config/www/`, set
    `/local/<file>` in the card editor or `image:` in YAML, and confirm the
    card uses it; clear the field and confirm it returns to the bundled photo.
    An invalid path may hide the photo without breaking the rest of the card.
13. **Integration icon**: after restarting Home Assistant (and hard-refreshing
    the browser if needed), confirm the **Roidmi Cordless Vacuum** integration
    tile shows the vacuum image from `brand/icon.png` instead of "icon not
    available". HA caches brand images for a while; a restart is required after
    installing the release that adds the `brand/` folder.

## Reporting results

When reporting a new firmware, model or regression, follow
[the model report guide](COMPATIBILITY.md#how-to-report-a-new-model-or-a-bug)
and include:

- firmware / MCU version from the FFD4 frame (or the Firmware sensor);
- exact model / region / variant if known;
- probe results and which entities/commands work;
- raw FFD1–FFD6 frames before and after the action (with MAC removed);
- sanitized Home Assistant debug log lines if the failure is in HA;
- whether an ESPHome Bluetooth proxy or a local adapter was used.

Do not paste real MAC addresses, tokens, local paths or other personal data.
