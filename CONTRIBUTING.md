# Contributing

Thanks for your interest in the Roidmi X20 Lite Home Assistant integration.
Contributions, bug reports and protocol findings are welcome.

## Reporting issues

Use the GitHub issue templates and include:

- Home Assistant version and installation type (HA OS, VM, container);
- integration version from HACS / `manifest.json`;
- vacuum firmware and MCU version (Firmware sensor attributes);
- whether a local Bluetooth adapter or an ESPHome Bluetooth proxy is used;
- steps to reproduce and what you expected to happen;
- relevant logs with **MAC addresses and personal data removed**.

Security issues must not be reported in public issues. See [SECURITY.md](SECURITY.md).

## Development setup

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for environment setup, the BLE
tools and architecture notes. In short:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\ruff.exe check .
node --check custom_components/roidmi_x20lite/frontend/roidmi-x20lite-card.js
.\.venv\Scripts\python.exe tools/check_privacy.py
```

Enable the repository's pre-commit hook once per clone so staged files are
checked automatically before every commit:

```powershell
git config core.hooksPath .githooks
```

## Pull requests

1. Keep each pull request focused on one change.
2. Add or update tests in `tests/test_protocol.py` for parser changes and in
   `tests/test_frontend.py` for bundled card/version changes.
3. Verify changes on real hardware when possible and say what firmware was used.
4. Update `docs/PROTOCOL.md`, `docs/TESTING.md`, `README.md` and `CHANGELOG.md`
   when behavior, entities or setup steps change.
5. Update `translations/en.json` and `translations/pl.json` for new entities,
   and the English/Polish labels in `frontend/roidmi-x20lite-card.js` if the
   card displays the new entity.
6. Make sure no real MAC addresses, raw logs, APK files or vendor code are
   committed. Run `python tools/check_privacy.py --staged` if the pre-commit
   hook is not enabled.
7. Run Ruff, the unit tests and `node --check` on the frontend card before
   pushing; keep `CARD_VERSION` in sync with `manifest.json`.
8. Keep repository descriptions, topics, release notes, issues and pull
   requests free of tokens, credentials, personal data and device identifiers.

## Coding and documentation style

- All documentation, comments, docstrings, commit messages and release notes are
  written in **English**. UI translations may be localized.
- Follow the existing Home Assistant patterns: coordinator-based entities,
  `translation_key` for names, `EntityCategory.DIAGNOSTIC` for diagnostic data.
- The integration has no third-party runtime requirements beyond what Home
  Assistant's Bluetooth and frontend integrations already provide (`bleak`,
  `bleak-retry-connector` and the built-in Lovelace frontend). The bundled card
  is plain JavaScript with no build step, external CDN or third-party library.
- Keep the protocol parser independent of Home Assistant imports so it remains
  unit-testable without HA installed.
- Do not copy code from the vendor application or plugin. Use vendor code only
  as protocol documentation and write original implementation code.

## Versioning and releases

Version numbers follow Semantic Versioning; see [docs/RELEASING.md](docs/RELEASING.md).
Release commits use `vX.Y.Z: short description`.

## Community expectations

By participating in this project you agree to the
[Code of Conduct](CODE_OF_CONDUCT.md). Be respectful, assume good intent, and
remember that hardware reverse engineering is iterative: clearly distinguish
verified behavior from hypotheses.
