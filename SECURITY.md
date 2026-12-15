# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.7.x | Yes |
| < 0.7.0 | No |

## Reporting a vulnerability

Please **do not** open a public issue for security problems. Use GitHub's
private vulnerability reporting on the repository:

1. Open the repository's **Security** tab on GitHub.
2. Select **Report a vulnerability** (GitHub Security Advisories).
3. Describe the issue, affected version, and steps to reproduce.

This project is maintained on a best-effort basis; you will receive a response
when the report has been reviewed.

## Scope

This integration communicates only locally with the vacuum over Bluetooth LE.
It does not use a Xiaomi/Roidmi account, cloud service or network sockets, and it
does not store credentials. The bundled Lovelace card and its photo are served
locally by Home Assistant and load no external scripts or CDN resources.
Relevant security concerns include:

- unintended BLE writes or commands sent to the vacuum;
- handling of malformed or unexpected frames from a device;
- exposure of personal data (for example BLE MAC addresses) in logs or
  diagnostics.

Logs, raw captures and real device addresses should never be committed to the
repository. When sharing debug information, redact the MAC address and any
other personal data. The `tools/check_privacy.py` script and CI privacy job
block common secrets, personal paths, addresses and identifiers in committed
files; never bypass them, and scan repository descriptions, release notes and
issue/PR text manually as well.
