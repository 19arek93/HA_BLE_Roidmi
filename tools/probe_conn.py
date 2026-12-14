"""Connection stability experiments (read-only; no writes to the vacuum)."""
from __future__ import annotations

import argparse
import asyncio
import os
import time

from bleak import BleakClient

FFD1 = "0000ffd1-0000-1000-8000-00805f9b34fb"
FFD2 = "0000ffd2-0000-1000-8000-00805f9b34fb"
FFD3 = "0000ffd3-0000-1000-8000-00805f9b34fb"
FFD4 = "0000ffd4-0000-1000-8000-00805f9b34fb"
FFD6 = "0000ffd6-0000-1000-8000-00805f9b34fb"


async def run(mode: str, duration: float, address: str) -> None:
    t0 = time.monotonic()

    def ts() -> str:
        return f"{time.monotonic() - t0:6.2f}s"

    disconnected = asyncio.Event()

    def on_disc(_c) -> None:
        print(f"{ts()} DISCONNECTED", flush=True)
        disconnected.set()

    def cb(name: str):
        def _cb(_s, data: bytearray) -> None:
            print(f"{ts()} NOTIFY {name}: {bytes(data).hex(' ')}", flush=True)

        return _cb

    client = BleakClient(address, timeout=20.0, disconnected_callback=on_disc)
    await client.connect()
    print(f"{ts()} connected", flush=True)

    if mode == "read":
        while not disconnected.is_set() and time.monotonic() - t0 < duration:
            for name, uuid in (("FFD1", FFD1), ("FFD2", FFD2)):
                try:
                    v = bytes(await client.read_gatt_char(uuid))
                    print(f"{ts()} READ {name}: {v.hex(' ')}", flush=True)
                except Exception as exc:
                    print(f"{ts()} READ {name} failed: {type(exc).__name__}: {exc}", flush=True)
            try:
                await asyncio.wait_for(disconnected.wait(), timeout=3.0)
            except TimeoutError:
                pass
    elif mode == "noop":
        try:
            await asyncio.wait_for(disconnected.wait(), timeout=duration)
        except TimeoutError:
            pass
    else:
        subs = {"FFD1": FFD1} if mode == "notify1" else {
            "FFD1": FFD1, "FFD2": FFD2, "FFD3": FFD3, "FFD4": FFD4, "FFD6": FFD6
        }
        for name, uuid in subs.items():
            try:
                await client.start_notify(uuid, cb(name))
                print(f"{ts()} subscribed {name}", flush=True)
            except Exception as exc:
                print(f"{ts()} subscribe {name} failed: {type(exc).__name__}: {exc}", flush=True)
        try:
            await asyncio.wait_for(disconnected.wait(), timeout=duration)
        except TimeoutError:
            pass

    print(f"{ts()} end, is_connected={client.is_connected}", flush=True)
    if client.is_connected:
        await client.disconnect()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["read", "noop", "notify1", "notifyall"])
    ap.add_argument("--duration", type=float, default=20.0)
    ap.add_argument("--address", default=os.environ.get("ROIDMI_ADDRESS", ""))
    a = ap.parse_args()
    if not a.address:
        ap.error("provide --address or set ROIDMI_ADDRESS")
    asyncio.run(run(a.mode, a.duration, a.address))
