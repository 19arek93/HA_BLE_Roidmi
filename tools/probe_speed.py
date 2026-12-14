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


def parse_powers(value: str) -> list[int]:
    try:
        powers = [int(item.strip()) for item in value.split(",") if item.strip()]
    except ValueError as err:
        raise argparse.ArgumentTypeError("powers must be comma-separated integers") from err
    if not powers or any(not 0 <= power <= 0xFFFF for power in powers):
        raise argparse.ArgumentTypeError("powers must be integers between 0 and 65535")
    return powers


async def read(client: BleakClient, state: RoidmiState, out, chars=None) -> None:
    selected = chars or (("FFD1", FFD1), ("FFD2", FFD2), ("FFD3", FFD3), ("FFD6", FFD6))
    for short, uuid in selected:
        value = bytes(await client.read_gatt_char(uuid))
        out(f"READ {short}: {value.hex(' ')}")
        if short == "FFD2" and len(value) == 4 and value[:2] == b"\xa2\x51":
            echo_power = (value[2] << 8) | value[3]
            out(f"  -> command echo A2 51 {echo_power} (0x{echo_power:04x}); no state frame")
            continue
        for change in apply_frame(state, short, value):
            out(f"  -> {change}")


async def read_ffd2_with_retry(client: BleakClient, state: RoidmiState, out) -> None:
    for attempt in range(1, 4):
        try:
            await read(client, state, out, (("FFD2", FFD2),))
            return
        except Exception as exc:
            out(f"FFD2 read attempt {attempt} failed: {type(exc).__name__}: {exc}")
            if not client.is_connected:
                return
            await asyncio.sleep(0.4)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--address", default=os.environ.get("ROIDMI_ADDRESS", ""))
    parser.add_argument(
        "--powers",
        type=parse_powers,
        default=parse_powers("3300,2550"),
        help="comma-separated raw power values to test (default: 3300,2550)",
    )
    parser.add_argument(
        "--variant",
        choices=("4", "5"),
        default="4",
        help="4-byte A2 51 HH LL or 5-byte A2 51 HH LL 00 command",
    )
    parser.add_argument("--delay", type=float, default=1.0, help="wait after each write")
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

    state = RoidmiState()
    before = BleakClient(args.address, timeout=20.0)
    try:
        await before.connect()
        out("## BEFORE")
        out("connected=True")
        await read(before, state, out)
        out(format_state(state))
    except Exception as exc:
        out(f"initial read failed: {type(exc).__name__}: {exc}")
    finally:
        if before.is_connected:
            await before.disconnect()
        await asyncio.sleep(0.3)

    for power in args.powers:
        command = bytes([0xA2, 0x51, power >> 8, power & 0xFF])
        if args.variant == "5":
            command += b"\x00"
        out(f"\n## WRITE FFD2 ({args.variant}-byte): {command.hex(' ')} ({power})")
        client = BleakClient(args.address, timeout=20.0)
        probe = RoidmiState()
        try:
            await client.connect()
            await client.write_gatt_char(FFD2, command, response=False)
            out("write sent")
            await asyncio.sleep(args.delay)
            await read_ffd2_with_retry(client, probe, out)
        except Exception as exc:
            out(f"write/test failed: {type(exc).__name__}: {exc}")
        finally:
            if client.is_connected:
                await client.disconnect()
            await asyncio.sleep(0.3)

    out(f"Log: {path}")
    fh.close()


if __name__ == "__main__":
    asyncio.run(main())
