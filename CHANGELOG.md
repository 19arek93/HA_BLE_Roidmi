# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.3] - 2026-12-15

### Fixed

- Clicking the Roidmi Vacuum card now opens Home Assistant's standard
  more-info dialog for the vacuum (history graph and link to the device
  information), matching the default behavior of built-in Home Assistant
  cards. Clicks on buttons, dropdowns, polling fields and the details section
  remain handled by those controls and do not open the dialog.

## [1.0.2] - 2026-12-15

### Changed

- Moved and expanded the project credits in `README.md` before the
  Compatibility section, with links to the open-source projects, protocol
  references and libraries the integration is based on.

## [1.0.1] - 2026-12-15

### Fixed

- Added the integration brand icon (`brand/icon.png`, 256×256 PNG) so the
  Roidmi Cordless Vacuum integration shows the vacuum image instead of the
  "icon not available" placeholder in Home Assistant.

## [1.0.0] - 2026-12-15

### Changed

- **Breaking:** repository renamed to `ha-roidmi-cordless-vacuum`, integration
  folder/domain renamed from `roidmi_x20lite` to `roidmi_cordless_vacuum`, and
  the bundled card type changed from `custom:roidmi-x20lite-card` to
  `custom:ha-roidmi-cordless-vacuum-card`. Old config entries, entity IDs and
  card YAML are not migrated automatically; migration steps are in the README.
- Made the integration generic for Roidmi / Xiaomi cordless vacuums using the
  `0xFFD0` cleaner service: removed model-specific defaults and hard-coded
  model detection. The advertised Bluetooth name is stored as the model and the
  user can rename the device/entities in Home Assistant.
- Devices advertising `0xFFD0` are sorted first and marked `✅` in the manual
  device selection; the read-only probe still accepts partial compatibility.
- Added a compatibility matrix (`docs/COMPATIBILITY.md`) with tested/untested
  status, model report issue template and a step-by-step guide for collecting
  and sanitizing logs, probe results and model details.
- Added a custom card image option (`image` / **Image URL or path** in the card
  editor) so users can upload their own model photo to `config/www/` and use
  `/local/<file>`; the bundled default photo and custom image are loaded
  locally.
- Added instructions for adding the **Roidmi Vacuum** card to a Home Assistant
  dashboard, including custom images.

## [0.8.0] - 2026-12-15

### Changed

- The bundled card is now listed in the Home Assistant card picker as
  **Roidmi Vacuum** (instead of Roidmi X20 Lite) and shows the bundled vacuum
  photo in compact preview thumbnails, including the card picker preview.
- **Reset filter** is now a small icon button placed in the header row of the
  Filter tile, inline with the **FILTR** label, with a confirmation prompt
  before resetting.
- **Refresh now** is now a small icon button next to the vacuum name in the
  card header. The bottom action row was removed so the card stays compact.

## [0.7.1] - 2026-12-15

### Fixed

- Power dropdown options are now readable in dark and light themes: option
  rows use the Home Assistant card background/text colors and the select
  follows the active theme color scheme, fixing light text on a white popup
  in dark mode.

## [0.7.0] - 2026-12-15

### Added

- Bundled Lovelace card (`custom:roidmi-x20lite-card`) registered
  automatically by the integration and available in the dashboard card picker
  as **Roidmi X20 Lite**.
- Card displays the bundled vacuum photo, battery and voltage, state, filter
  life, active error, low-speed power selector, confirmed filter reset,
  **Refresh now** and collapsible polling interval controls.
- Card editor with an entity picker; selecting any entity of the vacuum
  automatically finds the remaining entities through the entity registry.
  Labels follow Home Assistant's language (English/Polish), and the card
  resolves related entities even if entity IDs were renamed.
- CI checks the frontend JavaScript syntax and a new test verifies that the
  card version matches `manifest.json` and that the frontend assets are
  registered.

## [0.6.1] - 2026-12-15

### Changed

- Documentation audit for the 0.6.x feature set: updated repository layout,
  polling options and ranges, compatibility/probe behavior, refresh/error
  handling, protocol notes, release history, issue template version and
  supported security versions; clarified Error vs Problem entities and the
  release Latest behavior.

## [0.6.0] - 2026-12-15

### Added

- Separate working/cleaning polling interval (`interval_working`, default
  1 minute) in the options flow and as a device-page number entity.
- Polling interval limits expanded to 1–360 minutes for all four intervals.
- Known compatible Roidmi devices advertising `0xFFD0` are sorted first and
  marked with ✅ in the manual device selection list.

### Fixed

- **Refresh now** remains available after a failed poll, allowing immediate
  retries instead of becoming greyed out.
- BLE connection timeouts and errors now produce descriptive log messages
  instead of `Could not read <address>:` with an empty reason; retry attempts
  are capped and synchronized with the connection timeout.
- Documented the difference between the readable Error sensor and the Problem
  binary sensor.

## [0.5.0] - 2026-12-15

### Added

- Configuration number entities on the device page for the three polling
  intervals (not charging, charging and unavailable), synchronized with the
  options flow and applied live without reloading the integration.
- Manual selection of any discovered Bluetooth device in the add-integration
  flow, auto-discovery for any device advertising `0xFFD0`, and a read-only
  compatibility probe that reports which `FFD1–FFD6` characteristics return
  valid Roidmi frames. Partial compatibility is allowed and recorded in entry
  data and the diagnostic Compatibility sensor.
- Device registry uses the discovered device name/model stored by the probe
  flow (existing entries keep their previous defaults).

### Changed

- All BLE connections now use `bleak_retry_connector.establish_connection` with
  `BleakClientWithServiceCache`, removing the Home Assistant retry-connector
  warning and improving connection reliability.
- Filter reset now polls `FFD3` until `hepa_used_seconds == 0`, resends
  `A2 52` once after 1.5 s if needed, and reports an error when the reset is
  not confirmed, preventing stale values after pressing Refresh now.
- Polling option changes update the coordinator intervals and schedule without
  reloading the config entry.

## [0.4.0] - 2026-12-14

### Added

- Options flow to configure polling intervals from 1 to 10 minutes: not
  charging (default 5 minutes), charging (default 1 minute) and unavailable
  (default 5 minutes, used after failed connection attempts).
- **Refresh now** button for an immediate poll.
- Firmware versions (`FFD4`) are cached after the first successful read.

## [0.3.0] - 2026-12-14

### Added

- Protocol documentation (`docs/PROTOCOL.md`), development guide
  (`docs/DEVELOPMENT.md`), testing matrix (`docs/TESTING.md`) and release
  process (`docs/RELEASING.md`).
- Contributing, security, code of conduct, issue templates, pull request
  template and CI workflow.
- Privacy checker (`tools/check_privacy.py`) with a CI step and an optional
  pre-commit hook (`.githooks/pre-commit`) that block real MAC/IP addresses,
  local paths, email addresses and common secret formats without printing the
  matched value.

### Changed

- Repository documentation and code comments are maintained in English.
- Diagnostic tools read the device address from `--address` or
  `ROIDMI_ADDRESS` instead of a hard-coded MAC address.
- Write tools require `--yes` before sending a command to the vacuum.
- `.gitignore` now also excludes `.env` files, secrets directories and common
  key/token file extensions.
- Low-speed power writes now poll FFD2 until the requested value is confirmed,
  ignoring the transient `A2 51` command echo and stale reads; the command is
  resent once after 1.5 s without confirmation.
- Verified all 11 low-speed power values (60–400 W) on a real X20 Lite with both
  4-byte and 5-byte `A2 51` command variants; documented that the vendor app UI
  only offers 60/80/100 W for the default low-speed setting.
- Raw reported battery, raw use counter and firmware sensors are now disabled
  by default (diagnostic category); they can be enabled manually in Home
  Assistant.
- Renamed the power select entity to **Power** / **Moc** and localized its
  exception messages (and the filter-reset error) in English and Polish.

## [0.2.0] - 2026-12-14

### Added

- `select.*_low_speed_power` entity for the default low-speed power
  (`A2 51 HH LL` on FFD2); 60 W and 80 W verified on a real X20 Lite.
- Estimated cleaned area (`0.8 m²` per cleaning minute) as an attribute of the
  total cleaning time sensor.

### Changed

- Renamed the misleading "Total use time" diagnostic to
  "Total use counter (raw)". The vendor calls it `deviceTotalUseSeconds`, but on
  the X20 Lite it advances about one unit per three seconds of motor run.
- Documented that total cleaning time is the real motor runtime shown by the
  vendor app and that HEPA filter usage advances at the same rate.

## [0.1.0] - 2026-12-14

### Added

- Initial local BLE integration for Roidmi X20 Lite / `ROIDMI NEX Vacuum`.
- Polling of FFD0 characteristics FFD1–FFD6 over Home Assistant Bluetooth.
- Battery percentage estimated from 8S pack voltage (raw BLE percentage is
  always 0 on this model).
- Voltage, state, charging, HEPA filter, error, usage counter and firmware
  entities.
- HEPA filter reset button (`A2 52`, verified on hardware).
- Lovelace dashboard example and Polish/English UI translations.
- HACS metadata, MIT license and protocol unit tests.

[Unreleased]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v1.0.3...HEAD
[1.0.3]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v1.0.2...v1.0.3
[1.0.2]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.8.0...v1.0.0
[0.8.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.6.1...v0.7.0
[0.6.1]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/19arek93/ha-roidmi-cordless-vacuum/releases/tag/v0.1.0
