"""Long-running read-only charging logger for Roidmi / Xiaomi cordless vacuums.

Every <interval> seconds it reconnects, reads FFD1/FFD2/FFD3/FFD6, decodes
the frames and appends one CSV row. It never writes to the vacuum.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import os
import time
from datetime import datetime
from pathlib import Path

from bleak import BleakClient
from roidmi_protocol import RoidmiState, apply_frame

CHARS = {
    "FFD1": "0000ffd1-0000-1000-8000-00805f9b34fb",
    "FFD2": "0000ffd2-0000-1000-8000-00805f9b34fb",
    "FFD3": "0000ffd3-0000-1000-8000-00805f9b34fb",
    "FFD6": "0000ffd6-0000-1000-8000-00805f9b34fb",
}
FIELDS = [
    "timestamp",
    "ok",
    "state",
    "battery_pct",
    "voltage_raw",
    "voltage_v",
    "speed",
    "low_speed_power",
    "filter_left_pct",
    "hepa_used_s",
    "total_clean_s",
    "total_use_s",
    "errors",
    "raw_ffd1",
    "raw_ffd2",
    "note",
]


async def snapshot(address: str) -> tuple[RoidmiState, dict[str, bytes], str]:
    state = RoidmiState()
    raw: dict[str, bytes] = {}
    note = ""
    client = BleakClient(address, timeout=20.0)
    try:
        await client.connect()
        for short, uuid in CHARS.items():
            try:
                value = bytes(await client.read_gatt_char(uuid))
                raw[short] = value
                for _ in apply_frame(state, short, value):
                    pass
            except Exception as exc:
                note += f"{short}:{type(exc).__name__};"
    finally:
        if client.is_connected:
            try:
                await client.disconnect()
            except Exception:
                pass
    return state, raw, note


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=os.environ.get("ROIDMI_ADDRESS", ""))
    ap.add_argument("--interval", type=float, default=30.0)
    ap.add_argument("--duration", type=float, default=3600.0)
    ap.add_argument("--out", default="logs/charge_monitor.csv")
    args = ap.parse_args()
    if not args.address:
        ap.error("provide --address or set ROIDMI_ADDRESS")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not out_path.exists()
    fh = out_path.open("a", newline="", encoding="utf-8")
    writer = csv.DictWriter(fh, fieldnames=FIELDS)
    if is_new:
        writer.writeheader()
        fh.flush()

    start = time.monotonic()
    sample = 0
    while time.monotonic() - start < args.duration:
        sample += 1
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = {k: "" for k in FIELDS}
        row["timestamp"] = now
        try:
            try:
                st, raw, note = await snapshot(args.address)
            except asyncio.CancelledError as err:
                # WinRT occasionally cancels a connect attempt; retry on the next tick.
                raise TimeoutError(
                    "connect attempt cancelled by Windows BLE stack"
                ) from err
            row.update(
                ok="1",
                state=st.work_state,
                battery_pct=st.battery,
                voltage_raw=st.voltage,
                voltage_v=f"{st.voltage / 100:.2f}" if st.voltage else "",
                speed=st.speed,
                low_speed_power=st.low_speed_power,
                filter_left_pct=st.filter_remaining_pct,
                hepa_used_s=st.hepa_used_seconds,
                total_clean_s=st.total_clean_seconds,
                total_use_s=st.total_use_seconds,
                errors=f"{st.dust_error}/{st.brush_error}/{st.dust_full_error}/{st.temp_error}",
                raw_ffd1=raw.get("FFD1", b"").hex(" "),
                raw_ffd2=raw.get("FFD2", b"").hex(" "),
                note=note,
            )
        except Exception as exc:
            row["ok"] = "0"
            row["note"] = f"{type(exc).__name__}: {exc}"
        writer.writerow(row)
        fh.flush()
        print(
            f"{now} #{sample}: ok={row['ok']} state={row['state']} battery={row['battery_pct']}% "
            f"voltage={row['voltage_v']}V raw={row['voltage_raw']} note={row['note']}",
            flush=True,
        )
        elapsed = time.monotonic() - start
        remaining = args.duration - elapsed
        if remaining <= 0:
            break
        await asyncio.sleep(min(args.interval, remaining))
    fh.close()


if __name__ == "__main__":
    asyncio.run(main())
