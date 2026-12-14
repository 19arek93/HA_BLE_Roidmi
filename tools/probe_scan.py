"""Passive BLE scan used to locate the Roidmi X20 Lite.

Read-only: this script never connects to or writes to any device.
"""
from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from bleak import BleakScanner


def hex_or_none(value: bytes | bytearray | None) -> str | None:
    if value is None:
        return None
    return bytes(value).hex()


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=float, default=15.0)
    parser.add_argument("--all", action="store_true", help="show every device, even unnamed/weak")
    parser.add_argument("--out", default="logs")
    args = parser.parse_args()

    print(f"Scanning BLE for {args.duration:.0f}s ...", flush=True)
    discovered = await BleakScanner.discover(timeout=args.duration, return_adv=True)

    rows = []
    for address, (device, adv) in discovered.items():
        name = adv.local_name or device.name
        rows.append(
            {
                "name": name,
                "address": address,
                "rssi": adv.rssi,
                "service_uuids": list(adv.service_uuids or []),
                "manufacturer_data": {
                    str(k): hex_or_none(v) for k, v in (adv.manufacturer_data or {}).items()
                },
                "service_data": {
                    str(k): hex_or_none(v) for k, v in (adv.service_data or {}).items()
                },
                "tx_power": adv.tx_power,
            }
        )
    rows.sort(key=lambda r: r["rssi"], reverse=True)

    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_file = out_dir / f"scan_{stamp}.json"
    out_file.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nFound {len(rows)} devices (saved to {out_file}):\n")
    for row in rows:
        interesting = (
            args.all
            or row["name"]
            or row["rssi"] >= -85
            or "0000ffd0" in [u.lower() for u in row["service_uuids"]]
        )
        if not interesting:
            continue
        marker = ""
        n = (row["name"] or "").lower()
        if "roidmi" in n or "roimi" in n or "vc" in n or row["rssi"] > -70:
            marker = "  <--"
        print(
            f"{row['rssi']:>5} dBm  {row['address']}  {row['name']!r}  "
            f"services={row['service_uuids']}  mfg={row['manufacturer_data']}  "
            f"sdata={row['service_data']}{marker}"
        )


if __name__ == "__main__":
    asyncio.run(main())
