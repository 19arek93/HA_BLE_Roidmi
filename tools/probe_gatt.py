"""Read-only GATT probe for Roidmi / Xiaomi cordless vacuums.

Connects, lists all services/characteristics, reads every readable
characteristic and optionally listens to notifications. It does not write
anything to the device.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from bleak import BleakClient

TARGET_NAME_HINTS = ("roidmi", "nex", "vacuum")


def log(line: str) -> None:
    print(line, flush=True)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default=os.environ.get("ROIDMI_ADDRESS", ""))
    parser.add_argument("--listen", type=float, default=20.0, help="seconds to listen for notifications")
    parser.add_argument("--out", default="logs")
    args = parser.parse_args()
    if not args.address:
        parser.error("provide --address or set ROIDMI_ADDRESS")

    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out_file = out_dir / f"gatt_{stamp}.txt"
    fh = out_file.open("w", encoding="utf-8")

    def out(line: str) -> None:
        log(line)
        fh.write(line + "\n")
        fh.flush()

    out(f"# GATT probe {stamp} target={args.address}")
    client = BleakClient(args.address, timeout=25.0)
    try:
        await client.connect()
        out(f"connected={client.is_connected} mtu={getattr(client, 'mtu_size', '?')}")

        services = list(client.services)
        readable = []
        notifiable = []
        out("\n## Services / characteristics")
        for service in services:
            out(f"[service] {service.uuid}  {service.description}")
            for char in service.characteristics:
                out(
                    f"  [char] {char.uuid}  handle={char.handle}  "
                    f"props={','.join(char.properties)}  {char.description}"
                )
                for desc in char.descriptors:
                    out(f"    [desc] {desc.uuid} handle={desc.handle}")
                if "read" in char.properties:
                    readable.append(char)
                if "notify" in char.properties or "indicate" in char.properties:
                    notifiable.append(char)

        out("\n## Readable characteristics")
        for char in readable:
            try:
                value = bytes(await client.read_gatt_char(char))
                out(f"READ {char.uuid} ({char.handle}) len={len(value)}: {value.hex(' ')}")
            except Exception as exc:
                out(f"READ {char.uuid} ({char.handle}) FAILED: {type(exc).__name__}: {exc}")

        def make_cb(uuid: str):
            def cb(_sender, data: bytearray) -> None:
                ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                out(f"NOTIFY {ts} {uuid}: {bytes(data).hex(' ')}")

            return cb

        out("\n## Notifications")
        subscribed = []
        for char in notifiable:
            try:
                await client.start_notify(char.uuid, make_cb(char.uuid))
                subscribed.append(char.uuid)
                out(f"SUBSCRIBED {char.uuid}")
            except Exception as exc:
                out(f"SUBSCRIBE {char.uuid} FAILED: {type(exc).__name__}: {exc}")

        out(f"\nListening for {args.listen:.0f}s ...")
        await asyncio.sleep(args.listen)

        for uuid in subscribed:
            try:
                await client.stop_notify(uuid)
            except Exception:
                pass

        out("Done.")
    finally:
        if client.is_connected:
            await client.disconnect()
        fh.close()
        log(f"Log saved to {out_file}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(130)
