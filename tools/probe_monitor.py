"""Repeated read-only snapshots of the Roidmi X20 Lite (survives its idle disconnect)."""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime

from bleak import BleakClient

from roidmi_protocol import RoidmiState, apply_frame

CHARS = {
    "FFD1": "0000ffd1-0000-1000-8000-00805f9b34fb",
    "FFD2": "0000ffd2-0000-1000-8000-00805f9b34fb",
    "FFD3": "0000ffd3-0000-1000-8000-00805f9b34fb",
    "FFD4": "0000ffd4-0000-1000-8000-00805f9b34fb",
    "FFD6": "0000ffd6-0000-1000-8000-00805f9b34fb",
}


async def snapshot(address: str) -> RoidmiState:
    state = RoidmiState()
    client = BleakClient(address, timeout=20.0)
    try:
        await client.connect()
        for short, uuid in CHARS.items():
            try:
                value = bytes(await client.read_gatt_char(uuid))
                for _ in apply_frame(state, short, value):
                    pass
            except Exception as exc:  # noqa: BLE001
                print(f"  READ {short} failed: {type(exc).__name__}: {exc}", flush=True)
    finally:
        if client.is_connected:
            try:
                await client.disconnect()
            except Exception:  # noqa: BLE001
                pass
    return state


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default="44:23:7C:98:3E:54")
    ap.add_argument("--interval", type=float, default=10.0)
    ap.add_argument("--count", type=int, default=6)
    args = ap.parse_args()

    for i in range(args.count):
        now = datetime.now().strftime("%H:%M:%S")
        try:
            s = await snapshot(args.address)
            print(
                f"{now} #{i + 1}: state={s.work_state} battery={s.battery}% voltage={s.voltage} "
                f"speed={s.speed} low_power={s.low_speed_power_label} filter_left={s.filter_remaining_pct}% "
                f"hepa={s.hepa_used_seconds}s errors={s.dust_error}/{s.brush_error}/{s.dust_full_error}/{s.temp_error}",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"{now} #{i + 1}: FAILED {type(exc).__name__}: {exc}", flush=True)
        if i + 1 < args.count:
            await asyncio.sleep(args.interval)


if __name__ == "__main__":
    asyncio.run(main())
