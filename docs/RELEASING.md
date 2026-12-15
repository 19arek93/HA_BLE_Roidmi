# Releasing and publishing

This document describes how versions are managed, how releases are published,
and how the project can be shared with the Home Assistant community.

## Versioning policy

The integration follows [Semantic Versioning](https://semver.org/):

| Change | Bump | Example |
|---|---|---|
| bug fix, documentation, translation, typo | patch | `1.0.0` -> `1.0.1` |
| new feature, new entity, new command, new card UI | minor | `1.0.0` -> `1.1.0` |
| breaking change or major redesign | major | `1.0.0` -> `2.0.0` |

A new project starts at `0.1.0`. Every release needs a 2–5 line summary that
describes what changed and why. The summary is used in three places:

1. the GitHub Release body;
2. the release commit message (`vX.Y.Z: short description`);
3. `CHANGELOG.md`.

The version in `custom_components/roidmi_cordless_vacuum/manifest.json` must
match the Git tag and GitHub Release.

## Before releasing

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\ruff.exe check .
node --check custom_components/roidmi_cordless_vacuum/frontend/ha-roidmi-cordless-vacuum-card.js
.\.venv\Scripts\python.exe tools/check_privacy.py
```

Checklist:

- [ ] Unit tests, Ruff and the frontend syntax check pass.
- [ ] `CARD_VERSION` in `frontend/ha-roidmi-cordless-vacuum-card.js` matches `manifest.json`.
- [ ] `docs/COMPATIBILITY.md` is updated when a model is newly tested or a
      report changes its status.
- [ ] The change was verified on real hardware, or the PR states that it was not.
- [ ] `docs/PROTOCOL.md` and `docs/TESTING.md` are updated if behavior changed.
- [ ] `manifest.json` version is bumped.
- [ ] `CHANGELOG.md` has the new entry.
- [ ] `README.md` entity/limitation/version sections are current.
- [ ] Translations exist for every new `translation_key`.
- [ ] No logs, MAC addresses, APKs or vendor code are staged.
- [ ] `tools/check_privacy.py` passes.
- [ ] Repository description, topics, release notes and linked issues/PRs
      contain no tokens, credentials, personal data or device identifiers.

## Release procedure

1. Update the version in `manifest.json`, `CHANGELOG.md` and the README version
   list.
2. Commit and tag:

```powershell
git add .
git commit -m "v1.0.1: short description of the change"
git tag -a v1.0.1 -m "v1.0.1: short description of the change"
git push origin main --follow-tags
```

3. Create a **GitHub Release** from the tag. HACS consumes releases, so a tag
   without a GitHub Release is not enough for HACS update detection. GitHub
   marks the most recently published release as Latest; when backfilling an
   older version, explicitly set the newest version as Latest.

With the GitHub CLI:

```powershell
gh release create v1.0.1 --title "v1.0.1" --notes @release-notes.md
```

Or in the GitHub UI: **Releases → Draft a new release → choose tag `v1.0.1` →
paste the release notes → Publish release**.

### Release notes template

```markdown
- <what changed and why>
- <user-visible effect>
- <hardware/firmware tested>
```

Examples from the existing history:

- **v0.1.0** — initial local BLE integration: polling, HEPA filter reset,
  Lovelace card, PL/EN UI translations.
- **v0.2.0** — default low-speed power select (`A2 51`), raw use counter
  clarification, estimated cleaned-area attribute.
- **v0.3.0** — privacy checks, confirmed power writes, localized UI messages,
  raw diagnostics disabled by default.
- **v0.4.0** — adaptive polling intervals, unavailable backoff, cached firmware
  reads and the Refresh now button.
- **v0.5.0** — device-page interval entities, untested-device selection and
  compatibility probe, confirmed filter reset, retry-capable BLE connections.
- **v0.6.0** — separate working interval, 1–360 minute limits, retryable
  Refresh now button, clearer timeout errors and highlighted known devices.
- **v0.7.0** — bundled Lovelace card with vacuum photo, readings, quick
  controls, collapsible polling settings, entity-picker editor, PL/EN labels
  and automatic entity lookup by device.
- **v0.7.1** — readable power dropdown options in dark and light themes.
- **v0.8.0** — card renamed to Roidmi Vacuum with photo thumbnails; filter
  reset and Refresh now moved to small icon buttons inline with FILTR and the
  device name.
- **v1.0.0** — generic Roidmi / Xiaomi cordless vacuum integration and
  repository rename to `ha-roidmi-cordless-vacuum`; removed model-specific
  defaults; added compatibility matrix, model-report guide and custom card
  photo; breaking domain/card type rename with migration notes.
- **v1.0.1** — integration brand icon (`brand/icon.png`) for the Home Assistant
  integration tile.
- **v1.0.2** — project credits and source links moved before Compatibility in
  the README.
- **v1.0.3** — default Home Assistant card click behavior: opens the standard
  more-info dialog with history and device information while keeping controls
  interactive.

## HACS distribution

### Custom repository (current)

Users add `https://github.com/19arek93/ha-roidmi-cordless-vacuum` in HACS as a
**Custom repository → Integration**. HACS downloads the latest GitHub Release
and installs `custom_components/roidmi_cordless_vacuum`, including the bundled
Lovelace card; no separate frontend plugin installation is needed.

### HACS default repository (optional later)

To include the integration in HACS default repositories:

1. Publish at least one GitHub Release and keep the repository public.
2. Add a short repository description and topics such as `home-assistant`,
   `hacs`, `integration`, `roidmi`, `xiaomi`, `cordless-vacuum`, `bluetooth`,
   `vacuum`.
3. Provide brand assets (icon/logo) and, if required by reviewers, an `info.md`
   with screenshots.
4. Make sure the HACS validation checks pass (license, hacs.json, manifest,
   issues enabled, no archived repository).
5. Open a pull request against `hacs/default` adding the repository to the
   integration list.

The HACS validation action documentation is available at
<https://hacs.xyz/docs/publish/action/>.

## Contributing findings upstream

The protocol work can be shared with related open-source projects:

- [`devbis/ble2mqtt`](https://github.com/devbis/ble2mqtt) — open an issue or PR
  documenting the tested model behavior: product ID 1108, FFD1 battery byte
  always 0, idle disconnect after ~4 s, filter-reset command, low-speed power
  write.
- [Gadgetbridge](https://codeberg.org/Freeyourgadget/Gadgetbridge) — the F8
  device uses a different protocol (D1FF–DBFF and Xiaomi auth), so the tested
  Roidmi cleaner findings are reference material rather than a direct patch.
- Home Assistant Core — a custom integration is the recommended first step for
  a protocol family that still depends on community model reports. Core
  inclusion would require a PR to `home-assistant/core` with tests,
  documentation, a code owner, and acceptance by the maintainers; there is no
  separate "submit device data" form.
