# Compatibility and model reports

This integration targets cordless vacuums that expose the Roidmi cleaner
Bluetooth service `0xFFD0` and return valid Roidmi frames on `FFD1`–`FFD6`.
Roidmi models and some Xiaomi cordless vacuums use this protocol family; other
brands or models using a different BLE service/protocol need a separate
integration.

The code does not special-case any model name. During setup the integration
stores the advertised Bluetooth name as the model and uses a read-only probe
to detect which characteristics answer. You can rename the device and its
entities in Home Assistant at any time.

## Status legend

| Status | Meaning |
|---|---|
| ✅ Tested | Verified on a real device by a maintainer or a detailed user report. |
| 🟡 Partially tested | Connects and some frames work; missing entities or commands are documented. |
| ⚪ Untested | Protocol candidate (advertises `0xFFD0`), no verified hardware report yet. |
| ❌ Not supported | Different service/protocol or reports show the device is incompatible. |

## Model matrix

| Brand | Model / advertised BLE name | Reported firmware | Status | Verified features / notes |
|---|---|---|---|---|
| Roidmi | X20 Lite / `ROIDMI NEX Vacuum` | BLE `V0.0.6`, MCU `V0.1.3` | ✅ Tested | Telemetry on `FFD1`–`FFD4`, `FFD6`; HEPA filter reset; all 11 low-speed power values confirmed by readback; `FFD7`/`FFD8` absent; raw battery byte is `0` so percentage is estimated from voltage. |
| Roidmi | Other cordless models advertising `0xFFD0` (X20, NEX, F8 and similar families) | — | ⚪ Untested | May work partially. Probe results and user reports are needed. |
| Xiaomi | Cordless vacuums advertising `0xFFD0` | — | ⚪ Untested | May share the Roidmi cleaner protocol. Probe results and user reports are needed. |
| Roidmi / Xiaomi | Models without service `0xFFD0` or without valid Roidmi frames | — | ❌ Not supported | Different BLE protocol or authentication; out of scope. |
| Other brands | Any model | — | ❌ Not supported | Different protocol; needs a separate integration. |

When a report confirms a new model, add or update its row here (or open a pull
request with the change). Keep the evidence honest: mark features that were
not tried on that model as untested.

## How to report a new model or a bug

The goal is to give maintainers enough information to add or fix your model
without guessing. You do not need to be a developer.

### 1. Update and reproduce

1. Update the integration in HACS (or copy the latest
   `custom_components/roidmi_cordless_vacuum` folder) and restart Home
   Assistant.
2. If the device is not added yet, run **Settings → Devices & services → Add
   integration → Roidmi Cordless Vacuum** and select the device manually. The
   setup probe is strictly read-only.
3. Write down what works and what does not: which entities have values, which
   stay `unknown`/`unavailable`, and whether the used controls work.
   Do **not** try filter reset or power changes on an untested model unless you
   intend to test them and accept the risk.

### 2. Enable debug logging

In Home Assistant open **Settings → Devices & services → Roidmi Cordless
Vacuum → ⋮ → Enable debug logging** (the exact menu label may differ slightly
between Home Assistant versions).

Alternatively, add this to `configuration.yaml` and restart Home Assistant:

```yaml
logger:
  default: warning
  logs:
    custom_components.roidmi_cordless_vacuum: debug
```

Leave the vacuum awake or on the charger and wait for at least one or two
polling cycles (or press **Refresh now** in the integration/card).

### 3. Download the log

Open **Settings → System → Logs**, reproduce the issue once more if possible,
then use the top-right menu → **Download full log** (or open
`config/home-assistant.log`). Disable debug logging afterwards if you enabled
it in the UI.

You can paste only the relevant lines, but include the integration setup/probe
and at least one polling cycle. Never paste raw logs without cleaning them
first.

### 4. Collect model details

Include the following in the report:

- exact brand and model name from the label or vendor app;
- Bluetooth advertised name shown by Home Assistant;
- firmware / MCU versions from the Firmware diagnostic entity (enable it in
  the entity settings if it is hidden) or from the vendor app;
- **Compatibility** diagnostic entity value/attributes: which of `FFD1`–`FFD6`
  answered the read-only probe;
- the list of entities showing values vs `unknown`/`unavailable`;
- what you expected and what happened;
- whether a local Bluetooth adapter or an ESPHome Bluetooth proxy is used.

### 5. Optional: raw BLE captures for advanced users

If the maintainer asks for deeper protocol data, the diagnostic tools in
`tools/` can capture advertisements, the GATT tree and decoded frames. Run
these from the repository root with your own vacuum address (never commit it):

```powershell
$env:ROIDMI_ADDRESS = "AA:BB:CC:DD:EE:FF"
.\.venv\Scripts\python.exe tools\probe_scan.py --duration 15
.\.venv\Scripts\python.exe tools\probe_gatt.py --listen 10
.\.venv\Scripts\python.exe tools\probe_live.py --listen 10
```

Paste the relevant text output; the scripts write local captures under
`logs/` (ignored by Git). See `docs/DEVELOPMENT.md` for all tools.

### 6. Remove personal data before posting

Public GitHub issues are visible to everyone. Before posting or attaching a
log:

- replace every Bluetooth MAC address with `AA:BB:CC:DD:EE:FF` (including in
  log timestamps and messages);
- remove IP addresses, hostnames, usernames, local file paths, email
  addresses, tokens, passwords and any other personal data;
- remove serial numbers, order numbers or screenshots containing personal
  information;
- do not upload APK/XAPK files, vendor applications, proprietary code or raw
  captures containing real addresses.

### 7. Open the report

Open the repository's **Issues → New issue → Device compatibility report**
and fill in the form. If you cannot attach the sanitized log in the form, paste
the cleaned excerpt there or add the file to the created issue. A report that
describes the model, probe results and the redacted log is usually enough to
start a fix; maintainers may ask for one targeted capture for a missing
command.

If you are submitting a pull request that adds a tested model, update the
model matrix above and mention the issue/report used as evidence.
