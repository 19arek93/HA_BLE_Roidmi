# Development guide

This document explains how to work on the Roidmi Cordless Vacuum Home Assistant
integration, run the protocol tools, and test changes safely.

## Repository layout

```text
custom_components/roidmi_cordless_vacuum/
  __init__.py          config entry setup/unload and card resource registration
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
  frontend/            bundled Lovelace card (vanilla ES module) and default photo
  brand/icon.png       256x256 PNG integration/brand icon shown by Home Assistant
  translations/        English and Polish UI strings
examples/custom-card.yaml  bundled card example
examples/dashboard.yaml    built-in Lovelace cards example
tests/test_protocol.py     parser unit tests
tests/test_frontend.py     frontend asset/version consistency tests
tools/                 BLE investigation and maintenance scripts
docs/                  compatibility, protocol, development, testing, release docs
```

## Requirements

- Python **3.12+** for the integration code (`type` alias, `asyncio.timeout`).
- Home Assistant current release (the integration was validated on the 2026.12
  release line; older versions are not tested).
- A working Bluetooth adapter or ESPHome Bluetooth proxy with active GATT
  support.
- For local development: `bleak` and `ruff`.
- Node.js 20+ (optional) to check the frontend card syntax with `node --check`.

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
node --check custom_components/roidmi_cordless_vacuum/frontend/ha-roidmi-cordless-vacuum-card.js
```

On Linux/macOS use `.venv/bin/python` and `.venv/bin/ruff`.

The tests are pure Python and do not require Home Assistant or a Bluetooth
adapter. They validate the frame checksum, state/counter parsing, filter reset
frames, raw counter semantics, battery curve endpoints and command constants.
`tests/test_frontend.py` additionally checks that the bundled card assets exist,
that `CARD_VERSION` in the card script matches `manifest.json`, and that the
frontend module/static path are registered.

## BLE investigation tools

All scripts are read-only by default. The two write tools require `--yes` and
should only be used on hardware you own. They use the Roidmi cleaner protocol
and are useful for collecting data for new models.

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
Use `--all` to see weak or unnamed devices. Candidate devices advertise the
Roidmi cleaner service `0xFFD0`; the advertised name varies by model.

### GATT dump

```powershell
.\.venv\Scripts\python.exe tools\probe_gatt.py --listen 10
```

Connects, prints the full GATT tree, reads every readable characteristic, and
subscribes to notifications. This is the quickest way to confirm whether a
model exposes `FFD1`–`FFD6` (and optional `FFD7`/`FFD8`).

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

These help reproduce and document the idle disconnect behavior.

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
`custom_components/roidmi_cordless_vacuum/protocol.py`. If you change frame
parsing, update both copies and add a test.

## Model support and compatibility reports

- The integration is model-agnostic: it stores the advertised Bluetooth name as
  the model, does not special-case a model name, and accepts any device that
  returns valid Roidmi frames during the read-only probe. The user can rename
  the device/entities in Home Assistant.
- `docs/COMPATIBILITY.md` is the source of truth for tested, partially tested,
  untested and unsupported models. Every new model report should update its
  matrix when the result is confirmed.
- New model support starts from a report following
  `docs/COMPATIBILITY.md#how-to-report-a-new-model-or-a-bug`: model name,
  advertised name, firmware/MCU, probe results (`FFD1`–`FFD6`), behavior and a
  sanitized debug log. Only after reviewing that evidence should a protocol or
  parser change be made.
- Treat observations from the X20 Lite as tested evidence for that model, not
  as guaranteed behavior for every Roidmi/Xiaomi vacuum. Document model-specific
  differences in the compatibility matrix and, when needed, make optional
  characteristics/commands tolerant (missing `FFD1`–`FFD6` frames should leave
  the related entities unknown rather than fail the whole setup).

## Integration architecture

- `config_flow.py` auto-discovers devices advertising `0xFFD0` and also offers
  a manual flow listing all discovered connectable Bluetooth devices. Devices
  advertising `0xFFD0` are sorted first and marked `✅`. After confirmation it
  runs a read-only probe (`probe.py`) against `FFD1`–`FFD6`, rejects a device
  only when no valid Roidmi frame is returned, and shows which characteristics
  are supported. Partial matches are allowed and recorded in entry data
  (`supported_characteristics`, device name, model and a best-effort
  manufacturer). The options flow edits the four polling intervals (not
  charging, charging, working and unavailable), each configurable from 1 to 360
  minutes.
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
  the BLE address and uses the stored device name, model and manufacturer from
  the config flow (older entries without metadata fall back to generic
  defaults).
- The Compatibility diagnostic sensor reports which characteristics answered
  the setup probe; raw diagnostic sensors remain disabled by default and can be
  enabled manually in Home Assistant.

### Bundled Lovelace card

- `__init__.async_setup` registers the static directory
  `/roidmi_cordless_vacuum/frontend` and adds
  `frontend/ha-roidmi-cordless-vacuum-card.js?v=<manifest version>` via
  `add_extra_js_url`. Registration happens once per Home Assistant run, so
  multiple config entries and reloads do not duplicate the resource. `frontend`
  is listed as a manifest dependency to guarantee it is loaded first.
- `frontend/ha-roidmi-cordless-vacuum-card.js` is a vanilla ES module with no
  build step. It defines the card (`ha-roidmi-cordless-vacuum-card`), the
  graphical editor (`ha-roidmi-cordless-vacuum-card-editor`) and registers the
  card in `window.customCards` as **Roidmi Vacuum** with `preview: true`, so the
  card picker renders a live preview; at compact thumbnail widths the card
  shows only the configured/bundled vacuum photo. The photo and script are
  served by Home Assistant; the card makes no external network requests.
- Entity lookup uses the Home Assistant entity registry: the editor lets the
  user pick any entity of the vacuum, the card resolves its `device_id`, and
  maps related entities by `platform`, `translation_key` and entity domain. It
  therefore survives renamed entity IDs. If the registry is unavailable, it
  falls back to the standard entity-ID suffixes.
- The card accepts `image: /local/<file>` (a photo uploaded to
  `config/www/`) in YAML and an **Image URL or path** field in the graphical
  editor. When empty it uses the bundled `frontend/vacuum.webp`; images are
  loaded by the browser from Home Assistant and never uploaded elsewhere.
  `show_image` and `show_polling` can be set to `false` in YAML; `title`
  overrides the card heading.
- The card only calls existing services (`select.select_option`,
  `button.press`, `number.set_value`). The filter reset icon sits inline with
  the **FILTR** label in its tile and asks for confirmation before resetting;
  the refresh icon sits next to the device name in the header. Actions show a
  busy state and inline error message, and **Refresh now** remains usable while
  the vacuum is unavailable.
- Clicking the card outside an interactive control dispatches the standard
  `hass-more-info` event with the primary vacuum entity (battery first, then
  state/filter/error or the configured entity), so Home Assistant opens its
  normal entity dialog with history and a device link. The click handler
  ignores events originating from buttons, selects, inputs, labels, details
  and summary elements, and does not fire while text is selected.
- UI labels are localized in the card script from `hass.language` (English and
  Polish). `CARD_VERSION` must match `manifest.json`; update it together with
  the manifest version on every release.
- Check the script syntax with
  `node --check custom_components/roidmi_cordless_vacuum/frontend/ha-roidmi-cordless-vacuum-card.js`
  and run `tests/test_frontend.py` after changing the card.

### Adding or changing an entity

1. Add the field/property to `protocol.py` and a test frame to
   `tests/test_protocol.py`.
2. Add a sensor/binary sensor/select/number/button description.
3. Add the translation key to `translations/en.json` and `translations/pl.json`.
4. Update `README.md`, `CHANGELOG.md` and the dashboard example if user-facing.
5. If the entity should appear in the bundled card, add its
   `domain:translation_key` mapping and UI text to
   `frontend/ha-roidmi-cordless-vacuum-card.js` (English and Polish).
6. Run Ruff, the unit tests and the frontend syntax check.

## Testing on Home Assistant

For a quick test without HACS, copy
`custom_components/roidmi_cordless_vacuum` into the HA
`config/custom_components/` directory and restart HA. For HACS, add
`https://github.com/19arek93/ha-roidmi-cordless-vacuum` as a custom
**Integration** repository, install it, and restart HA.

If discovery does not find the vacuum:

- Make sure the vacuum is advertising and within range; bring it near the HA
  host or add an ESPHome Bluetooth proxy.
- Check Settings → Devices & services → Bluetooth for the device.
- In **Add integration → Roidmi Cordless Vacuum**, the manual flow lists all
  discovered connectable Bluetooth devices; devices advertising `0xFFD0` are at
  the top and marked `✅`.
- After restarting Home Assistant, add the bundled card from the dashboard:
  **Add card → By card → Roidmi Vacuum → pick any vacuum entity**. If the card
  is not listed, confirm `async_setup` ran (the `frontend` dependency is
  installed and no error appears in the log) and hard-refresh the browser once.
- To test a custom image, upload a photo to `config/www/` and set
  `/local/<filename>` in the card editor.
- Enable debug logging:

```yaml
logger:
  default: warning
  logs:
    custom_components.roidmi_cordless_vacuum: debug
```

- The vacuum accepts only one connection. Close the vendor app and disconnect
  other clients while testing.
- To collect a sanitized log for a model report, follow
  [docs/COMPATIBILITY.md](COMPATIBILITY.md#how-to-report-a-new-model-or-a-bug).

## Data and privacy

- Never commit real MAC addresses, raw logs, APK files or vendor code.
- `logs/`, `logs2/`, `logs_current/`, `references/`, `Pictures/`, `.venv/`,
  secrets and caches are ignored by Git.
- Use `AA:BB:CC:DD:EE:FF` or `<MAC>` in documentation and examples.
- The integration has no cloud component; all communication is local BLE. The
  bundled card loads its script, bundled photo and user-selected local image
  from the Home Assistant instance only.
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
  used for verification. Update the compatibility matrix when a model is
  confirmed.
