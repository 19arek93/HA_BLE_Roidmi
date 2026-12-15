# Development guide

This document explains how to work on the Roidmi X20 Lite Home Assistant
integration, run the protocol tools, and test changes safely.

## Repository layout

```text
custom_components/roidmi_x20lite/
  __init__.py          config entry setup/unload
  manifest.json        HACS/HA manifest (Bluetooth matcher lives here)
  config_flow.py       discovery, manual device selection, options and probe flow
  coordinator.py       short-lived BLE polling and write commands
  probe.py             read-only FFD1-FFD6 compatibility probe
  entity.py            shared device info and availability
  protocol.py          frame parser and battery curve
  sensor.py            battery/voltage/state/filter/diagnostic sensors
  binary_sensor.py     charging and problem sensors
  button.py            HEPA filter reset and Refresh now buttons
  select.py            default low-speed power selector
  number.py            polling-interval configuration entities
  translations/        English and Polish UI strings
examples/dashboard.yaml
tests/test_protocol.py
tools/                 BLE investigation and maintenance scripts
docs/                  protocol, development, testing, release docs
```

## Requirements

- Python **3.12+** for the integration code (`type` alias, `asyncio.timeout`).
- Home Assistant current release (the integration was validated on the 2026.12
  release line; older versions are not tested).
- A working Bluetooth adapter or ESPHome Bluetooth proxy with active GATT
  support.
- For local development: `bleak` and `ruff`.

Set up a virtual environment from the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

On Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

## Tests and linting

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\ruff.exe check .
```

On Linux/macOS use `.venv/bin/python` and `.venv/bin/ruff`.

The tests are pure Python and do not require Home Assistant or a Bluetooth
adapter. They validate the frame checksum, state/counter parsing, filter reset
frames, raw counter semantics, battery curve endpoints, and command constants.

## BLE investigation tools

All scripts are read-only by default. The two write tools require `--yes` and
should only be used on hardware you own.

Set the device address once per shell. Use the Bluetooth MAC on Windows/Linux
(for example `AA:BB:CC:DD:EE:FF`); do not commit your own MAC or logs.

```powershell
$env:ROIDMI_ADDRESS = "AA:BB:CC:DD:EE:FF"
```

### Scan

```powershell
.\.venv\Scripts\python.exe tools\probe_scan.py --duration 15
```

Lists advertisements, names, service UUIDs and RSSI; writes `logs/scan_*.json`.
Use `--all` to see weak or unnamed devices. The vacuum advertises as
`ROIDMI NEX Vacuum` and exposes service `0xFFD0`.

### GATT dump

```powershell
.\.venv\Scripts\python.exe tools\probe_gatt.py --listen 10
```

Connects, prints the full GATT tree, reads every readable characteristic, and
subscribes to notifications. This is the quickest way to confirm a new firmware
still exposes `FFD1`–`FFD6`.

### Live decoder

```powershell
.\.venv\Scripts\python.exe tools\probe_live.py --listen 10
```

Reads FFD1–FFD6, decodes frames, prints notifications and logs a snapshot. Use it
to compare device behavior with the Home Assistant entities.

### Connection experiments

```powershell
.\.venv\Scripts\python.exe tools\probe_conn.py noop --duration 15
.\.venv\Scripts\python.exe tools\probe_conn.py read --duration 20
.\.venv\Scripts\python.exe tools\probe_conn.py notifyall --duration 20
```

These help reproduce and document the vacuum's idle disconnect behavior.

### Repeated snapshots and charging log

```powershell
.\.venv\Scripts\python.exe tools\probe_monitor.py --interval 10 --count 6
.\.venv\Scripts\python.exe tools\probe_charge_log.py --interval 30 --duration 3600
```

`probe_charge_log.py` writes `logs/charge_monitor.csv` and is useful for
checking battery voltage and the raw percentage byte over a charge cycle.

### Filter reset (write)

```powershell
.\.venv\Scripts\python.exe tools\probe_filter_reset.py --yes
```

Sends `A2 52` to FFD2, waits, then reads FFD3/FFD6. Expected result: HEPA used
time becomes 0, remaining filter becomes 100%, and no filter-expired state is
reported. This changes the filter counter, so run it only when intentional.

### Low-speed power test (write)

```powershell
.\.venv\Scripts\python.exe tools\probe_speed.py --yes
```

By default writes 80 W, reads it back, then restores 60 W. Use `--powers`,
`--variant 4|5`, and `--delay` to test other raw values or command variants
when validating a new firmware's handling of `A2 51 HH LL`.

### Standalone protocol decoder

`tools/roidmi_protocol.py` is a copy of the parser used for scripts and manual
experiments. The integration uses
`custom_components/roidmi_x20lite/protocol.py`. If you change frame parsing,
update both copies and add a test.

## Integration architecture

- `config_flow.py` auto-discovers devices advertising `0xFFD0` and also offers
  a manual flow listing all discovered connectable Bluetooth devices. After
  confirmation it runs a read-only probe (`probe.py`) against `FFD1–FFD6`,
  rejects a device only when no valid Roidmi frame is returned, and shows which
  characteristics are supported. Partial matches are allowed and recorded in
  entry data (`supported_characteristics`, device name and model). Known
  compatible Roidmi devices advertising `FFD0` are sorted first and marked ✅
  in the manual selection list. The options flow edits the four polling
  intervals (not charging, charging, working and unavailable), each
  configurable from 1 to 360 minutes.
- `number.py` exposes the same four polling intervals as configuration
  entities on the device page, stored in `entry.options`.
- `coordinator.py` resolves the HA Bluetooth device with
  `async_ble_device_from_address`, connects with
  `bleak_retry_connector.establish_connection` (`BleakClientWithServiceCache`),
  reads FFD1/FFD2/FFD3/FFD4/FFD6, and disconnects. Defaults are 5 minutes when
  not charging, 1 minute when charging, 1 minute when working and 5 minutes
  after failed polls. FFD4 firmware versions are cached after the first
  successful read. Option changes are applied live to the coordinator without
  reloading the entry.
- The **Refresh now** button calls `async_refresh()` for an immediate poll and
  remains available after failed polls so the user can retry immediately.
  Coordinator errors distinguish timeouts from BLE errors and include the
  underlying error or exception type.
- Invalid frames (for example the short FFD2 command echo) do not overwrite the
  last valid state.
- `async_reset_filter` writes `A2 52` and polls FFD3 until `hepa_used_seconds`
  is 0 (resending once after 1.5 s if needed), then refreshes FFD6.
- `async_set_low_speed_power` writes `A2 51 HH LL` and polls FFD2 for up to
  3 seconds until a valid state frame contains the requested value. If the
  vacuum does not confirm within 1.5 s, the command is resent once. This handles
  the transient 4-byte command echo returned right after a write.
- All entities inherit from `RoidmiEntity`; the device registry entry is keyed by
  the BLE address and uses the stored device name/model from the probe flow
  (older entries without this metadata fall back to the X20 Lite defaults).
- The Compatibility diagnostic sensor reports which characteristics answered
  the setup probe; raw diagnostic sensors remain disabled by default and can be
  enabled manually in Home Assistant.

### Adding or changing an entity

1. Add the field/property to `protocol.py` and a test frame to
   `tests/test_protocol.py`.
2. Add a sensor/binary sensor/select/number/button description.
3. Add the translation key to `translations/en.json` and `translations/pl.json`.
4. Update `README.md`, `CHANGELOG.md` and the dashboard example if user-facing.
5. Run Ruff and the unit tests.

## Testing on Home Assistant

For a quick test without HACS, copy `custom_components/roidmi_x20lite` into the
HA `config/custom_components/` directory and restart HA. For HACS, add the
repository as a custom **Integration** repository, install it, and restart HA.

If discovery does not find the vacuum:

- Make sure the vacuum is advertising and within range; bring it near the HA
  host or add an ESPHome Bluetooth proxy.
- Check Settings → Devices & services → Bluetooth for the device.
- In **Add integration → Roidmi X20 Lite**, the manual flow lists all
  discovered connectable Bluetooth devices; known compatible Roidmi devices
  are at the top and marked `✅`.
- Enable debug logging:

```yaml
logger:
  default: warning
  logs:
    custom_components.roidmi_x20lite: debug
```

- The vacuum accepts only one connection. Close the vendor app and disconnect
  other clients while testing.

## Data and privacy

- Never commit real MAC addresses, raw logs, APK files or vendor code.
- `logs/`, `logs2/`, `logs_current/`, `references/`, `.venv/`, secrets and
  caches are ignored by Git.
- Use `AA:BB:CC:DD:EE:FF` or `<MAC>` in documentation and examples.
- The integration has no cloud component; all communication is local BLE.
- Run the privacy check before every push:

```powershell
.\.venv\Scripts\python.exe tools\check_privacy.py
```

The check scans tracked files (or the staged snapshot with `--staged`) for real
MAC addresses, IPv4 addresses, email addresses, local filesystem paths and
common token, password and private-key formats. It prints only the file, line
and rule name, never the matching value. CI runs it on every push and pull
request.

Enable the bundled pre-commit hook once per clone:

```powershell
git config core.hooksPath .githooks
```

The hook runs `tools/check_privacy.py --staged` automatically before each
commit. The checker protects future commits; it does not rewrite existing Git
history. Repository descriptions, topics, release notes and issue/PR text must
also be checked manually before publishing.

## Code style and contribution rules

- Documentation, comments, commit messages and release notes are written in
  English. UI translations may be localized (Polish is included).
- Keep commits focused; use `vX.Y.Z: short description` for release commits.
- Do not copy proprietary vendor JavaScript or APK code into the repository.
  Use it only as protocol documentation and write original implementation code.
- Include tests for protocol changes and mention which hardware/firmware was
  used for verification.
