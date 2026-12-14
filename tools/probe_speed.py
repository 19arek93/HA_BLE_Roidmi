"""Test writing the default low-speed power (FFD2 command A2 51)."""
from __future__ import annotations

import argparse
import asyncio
import os
from datetime import UTC, datetime
from pathlib import Path

from bleak import BleakClient
from roidmi_protocol import RoidmiState, apply_frame, format_state

FFD1 = "0000ffd1-0000-1000-8000-00805f9b34fb"
FFD2 = "0000ffd2-0000-1000-8000-00805f9b34fb"
FFD3 = "0000ffd3-0000-1000-8000-00805f9b34fb"
FFD6 = "0000ffd6-0000-1000-8000-00805f9b34fb"


async def read(client: BleakClient, state: RoidmiState, out) -> None:
    for short, uuid in (("FFD1", FFD1), ("FFD2", FFD2), ("FFD3", FFD3), ("FFD6", FFD6)):
        value = bytes(await client.read_gatt_char(uuid))
        out(f"READ {short}: {value.hex(' ')}")
        for change in apply_frame(state, short, value):
            out(f"  -> {change}")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--address", default=os.environ.get("ROIDMI_ADDRESS", ""))
    parser.add_argument("--yes", action="store_true", help="confirm the write to the vacuum")
    args = parser.parse_args()
    if not args.address:
        parser.error("provide --address or set ROIDMI_ADDRESS")
    if not args.yes:
        parser.error("this script writes to the vacuum; re-run with --yes to confirm")

    out_dir = Path("logs")
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    path = out_dir / f"speed_test_{stamp}.log"
    fh = path.open("w", encoding="utf-8")

    def out(line: str = "") -> None:
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()

    client = BleakClient(args.address, timeout=20.0)
    state = RoidmiState()
    try:
        await client.connect()
        out("connected=True")
        out("\n## BEFORE")
        await read(client, state, out)
        out(format_state(state))

        for power in (3300, 2550):
            out(f"\n## WRITE FFD2: A2 51 {power >> 8:02X} {power & 0xff:02X} ({power})")
            await client.write_gatt_char(
                FFD2, bytes([0xA2, 0x51, power >> 8, power & 0xFF]), response=False
            )
            out("write sent")
            await asyncio.sleep(1.5)
            probe = RoidmiState()
            try:
                await read(client, probe, out)
            except Exception as exc:
                out(f"read after write failed: {type(exc).__name__}: {exc}")
            await asyncio.sleep(0.5)
    finally:
        if client.is_connected:
            await client.disconnect()
        out(f"Log: {path}")
        fh.close()


if __name__ == "__main__":
    asyncio.run(main())
