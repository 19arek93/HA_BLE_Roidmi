"""Read-only live decoder for Roidmi / Xiaomi cordless vacuums.

Connects, reads FFD1-FFD6, subscribes to notifications and prints decoded
changes. Never writes to the vacuum.
"""
from __future__ import annotations

import argparse
import asyncio
import os
from datetime import UTC, datetime
from pathlib import Path

from bleak import BleakClient
from roidmi_protocol import RoidmiState, apply_frame, format_state

CHARS = {
    "FFD1": "0000ffd1-0000-1000-8000-00805f9b34fb",
    "FFD2": "0000ffd2-0000-1000-8000-00805f9b34fb",
    "FFD3": "0000ffd3-0000-1000-8000-00805f9b34fb",
    "FFD4": "0000ffd4-0000-1000-8000-00805f9b34fb",
    "FFD6": "0000ffd6-0000-1000-8000-00805f9b34fb",
}


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default=os.environ.get("ROIDMI_ADDRESS", ""))
    parser.add_argument("--listen", type=float, default=20.0)
    parser.add_argument("--out", default="logs")
    args = parser.parse_args()
    if not args.address:
        parser.error("provide --address or set ROIDMI_ADDRESS")

    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    log_path = out_dir / f"live_{stamp}.log"
    fh = log_path.open("w", encoding="utf-8")

    def out(line: str = "") -> None:
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()

    state = RoidmiState()
    out(f"# live probe {stamp} target={args.address}")

    def on_disconnect(_client) -> None:
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        out(f"{ts} DISCONNECTED callback")

    client = BleakClient(args.address, timeout=25.0, disconnected_callback=on_disconnect)
    try:
        await client.connect()
        out(f"connected={client.is_connected}")

        for short, uuid in CHARS.items():
            try:
                value = bytes(await client.read_gatt_char(uuid))
                out(f"READ {short}: {value.hex(' ')}")
                for change in apply_frame(state, short, value):
                    out(f"  -> {change}")
            except Exception as exc:
                out(f"READ {short} FAILED: {type(exc).__name__}: {exc}")
            await asyncio.sleep(0.15)

        out("\n## FULL STATE AFTER READ")
        out(format_state(state))

        def make_cb(short: str):
            def cb(_sender, data: bytearray) -> None:
                frame = bytes(data)
                ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                changes = apply_frame(state, short, frame)
                if changes:
                    for change in changes:
                        out(f"{ts} NOTIFY {short}: {frame.hex(' ')}\n  -> {change}")
                else:
                    out(f"{ts} NOTIFY {short}: {frame.hex(' ')}")

            return cb

        subscribed = []
        for short, uuid in CHARS.items():
            try:
                await client.start_notify(uuid, make_cb(short))
                subscribed.append(uuid)
                await asyncio.sleep(0.15)
            except Exception as exc:
                out(f"SUBSCRIBE {short} FAILED: {type(exc).__name__}: {exc}")
        out(f"\nListening {args.listen:.0f}s ...")
        deadline = asyncio.get_running_loop().time() + args.listen
        while asyncio.get_running_loop().time() < deadline and client.is_connected:
            await asyncio.sleep(0.5)
        if not client.is_connected:
            out("Connection lost during listen.")

        out("\n## FULL STATE AFTER LISTEN")
        out(format_state(state))
    finally:
        if client.is_connected:
            await client.disconnect()
        out(f"Log: {log_path}")
        fh.close()


if __name__ == "__main__":
    asyncio.run(main())
