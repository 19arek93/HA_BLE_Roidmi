"""One-off test: reset the HEPA filter counter and verify the change (write test)."""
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


async def read_state(client: BleakClient, state: RoidmiState, out) -> None:
    for name, uuid in (("FFD1", FFD1), ("FFD2", FFD2), ("FFD3", FFD3), ("FFD6", FFD6)):
        value = bytes(await client.read_gatt_char(uuid))
        out(f"READ {name}: {value.hex(' ')}")
        for change in apply_frame(state, name, value):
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
    log_path = out_dir / f"filter_reset_{stamp}.log"
    fh = log_path.open("w", encoding="utf-8")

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
        await read_state(client, state, out)
        out(format_state(state))

        out("\n## WRITE FFD2: a2 52 (reset filter counter)")
        await client.write_gatt_char(FFD2, bytes([0xA2, 0x52]), response=False)
        out("write sent")

        await asyncio.sleep(1.5)

        out("\n## AFTER")
        after = RoidmiState()
        await read_state(client, after, out)
        out(format_state(after))

        out("\n## RESULT")
        out(
            f"hepa_used before={state.hepa_used_seconds}s after={after.hepa_used_seconds}s; "
            f"filter before={state.filter_remaining_pct}% after={after.filter_remaining_pct}%"
        )
    finally:
        if client.is_connected:
            await client.disconnect()
        out(f"Log: {log_path}")
        fh.close()


if __name__ == "__main__":
    asyncio.run(main())
