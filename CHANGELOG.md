# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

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

[Unreleased]: https://github.com/19arek93/HA_BLE_Roidmi/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/19arek93/HA_BLE_Roidmi/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/19arek93/HA_BLE_Roidmi/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/19arek93/HA_BLE_Roidmi/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/19arek93/HA_BLE_Roidmi/releases/tag/v0.1.0
