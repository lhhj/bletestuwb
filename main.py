#!/usr/bin/env python3
"""
ble_cli_client.py
Scan for a BLE device (by name substring or address), discover writable characteristics,
and send CLI commands (UTF-8). Uses bleak.

Usage examples:
  python ble_cli_client.py --name "MyTag" --cmd "help"
  python ble_cli_client.py --addr "AA:BB:CC:DD:EE:FF" --cmd "set uwb -15dbm send"
  python ble_cli_client.py --discover
"""

import asyncio
import argparse
from bleak import BleakScanner, BleakClient
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ble_cli")

# Common sample commands observed in the firmware strings (examples):
SAMPLE_COMMANDS = [
    "help",
    "version",
    "reset",
    "reboot",
    "set uwb -5dbm send",
    "set uwb -10dbm send",
    "set uwb -15dbm send",
    "set uwb -20dbm send",
    "set uwb -25dbm send",
    "set uwb -30dbm send",
    "beacon_payload_len",
    "beacon_timestamp_dtu",
    # add more commands you found in strings.txt
]

# Adjust these defaults if you know something about the device:
DEFAULT_TIMEOUT = 10.0
NOTIFY_TIMEOUT = 5.0

async def scan_for_device(name_substring=None, address=None, timeout=8.0):
    logger.info("Scanning for BLE devices (%.1fs)...", timeout)
    devices = await BleakScanner.discover(timeout=timeout)
    if address:
        for d in devices:
            if d.address.lower() == address.lower():
                logger.info("Found device by address: %s (%s)", d.name, d.address)
                return d
    if name_substring:
        for d in devices:
            if d.name and name_substring.lower() in d.name.lower():
                logger.info("Found device by name: %s (%s)", d.name, d.address)
                return d
    # fallback: return first device if none matched
    logger.info("No device matched name/address. Devices found:")
    for d in devices:
        logger.info("  %s  %s", d.address, d.name)
    return None

def pick_writable_characteristic(services):
    """
    Heuristic: choose a characteristic that advertises 'write' or 'write_without_response'
    and isn't obviously a battery or read-only char.
    services: bleak client's services object
    """
    for service in services:
        for char in service.characteristics:
            props = char.properties or []
            # prefer writeable characteristics
            if "write" in props or "write-without-response" in props or "write_without_response" in props:
                # skip very common read-only characteristics by name/uuid heuristics (optional)
                if char.uuid and ("2a19" in char.uuid.lower()):  # battery level
                    continue
                return char
    return None

async def discover_and_print(client):
    svcs = client.services
    logger.info("Services & characteristics:")
    for s in svcs:
        logger.info("Service %s", s.uuid)
        for c in s.characteristics:
            logger.info("  Char %s  props=%s", c.uuid, c.properties)
    return svcs

async def run_cli_command(address=None, name=None, cmd=None, char_uuid=None, discover=False, timeout=DEFAULT_TIMEOUT):
    # find the device
    dev = await scan_for_device(name_substring=name, address=address, timeout=8.0)
    if dev is None:
        logger.error("Device not found. Specify --addr or ensure the device is advertising with a recognizable name.")
        return 1

    target_addr = dev.address

    async with BleakClient(target_addr, timeout=timeout) as client:
        connected = client.is_connected
        logger.info("Connected: %s (%s)", dev.name, target_addr)
        # discover services and characteristics
        services = await discover_and_print(client)

        # if user provided a particular char UUID, try to use it
        write_char = None
        if char_uuid:
            # normalize uuid
            uu = char_uuid.lower()
            for s in services:
                for c in s.characteristics:
                    if uu in c.uuid.lower():
                        write_char = c
                        break
                if write_char: break
            if not write_char:
                logger.warning("Requested characteristic UUID %s not found among discovered services.", char_uuid)

        # if not provided, pick one heuristically
        if not write_char:
            write_char = pick_writable_characteristic(services)
            if write_char:
                logger.info("Auto-selected writable characteristic: %s (props=%s)", write_char.uuid, write_char.properties)
            else:
                logger.error("No writable characteristic found automatically. Provide one with --char-uuid.")
                return 1

        # subscribe to notifications - look for any notify characteristic in the same service
        notify_char = None
        # First, try to find notify characteristic in the same service as write_char
        for s in services:
            service_has_write = any(c.uuid == write_char.uuid for c in s.characteristics)
            if service_has_write:
                # Look for notify characteristic in this service
                for c in s.characteristics:
                    if "notify" in (c.properties or []):
                        notify_char = c
                        break
            if notify_char: break
        
        # If not found, try any notify characteristic
        if not notify_char:
            for s in services:
                for c in s.characteristics:
                    if "notify" in (c.properties or []):
                        notify_char = c
                        break
                if notify_char: break

        notified_messages = []

        def handle_notification(sender, data):
            try:
                text = data.decode("utf-8", errors="ignore")
            except:
                text = data.hex()
            logger.info("Notification from %s: %s", sender, text)
            notified_messages.append((sender, text))

        if notify_char:
            logger.info("Subscribing to notifications on %s", notify_char.uuid)
            await client.start_notify(notify_char.uuid, handle_notification)

        # Many devices expect newline or carriage return; do both by default
        payload = (cmd if cmd is not None else "").encode("utf-8")
        # append newline if not present (safe for CLI)
        if payload and not payload.endswith(b"\n"):
            payload += b"\n"

        # choose write mode based on characteristic properties
        use_response = "write" in (write_char.properties or [])
        try:
            logger.info("Writing command to %s: %s", write_char.uuid, payload)
            await client.write_gatt_char(write_char.uuid, payload, response=use_response)
            logger.info("Write complete (response=%s). Waiting for notifications for %.1fs ...", use_response, NOTIFY_TIMEOUT)
            # give the device a short time to respond via notifications or other characteristics
            await asyncio.sleep(NOTIFY_TIMEOUT)
        except Exception as e:
            logger.exception("Failed to write command: %s", e)
            return 1
        finally:
            if notify_char:
                try:
                    await client.stop_notify(notify_char.uuid)
                except Exception:
                    pass

        # show any notification messages we received
        if notified_messages:
            logger.info("Received %d notification messages:", len(notified_messages))
            for sender, text in notified_messages:
                logger.info("  %s -> %s", sender, text)
        else:
            logger.info("No notifications received within timeout.")

    return 0

def parse_args():
    p = argparse.ArgumentParser(description="BLE CLI client for tag with CLI commands.")
    p.add_argument("--name", help="Device name (substring) to search for")
    p.add_argument("--addr", help="Device address (MAC) to connect to, e.g. AA:BB:CC:DD:EE:FF")
    p.add_argument("--char-uuid", help="Specific writable characteristic UUID to use")
    p.add_argument("--cmd", help="Command to send (quotes if contains spaces). If omitted, an interactive prompt is shown.")
    p.add_argument("--discover", action="store_true", help="Discover and print services/characteristics, then exit")
    return p.parse_args()

async def interactive_loop(args):
    # If cmd provided, send once. Otherwise interactive REPL.
    if args.cmd:
        return await run_cli_command(address=args.addr, name=args.name, cmd=args.cmd, char_uuid=args.char_uuid, discover=args.discover)
    # Interactive REPL: user chooses command and sends until exit
    while True:
        cmd = input("Enter command (or 'q' to quit, 'sample' to list examples): ").strip()
        if cmd.lower() in ("q", "quit", "exit"):
            break
        if cmd.strip() == "":
            continue
        if cmd.strip().lower() == "sample":
            print("Sample commands:")
            for c in SAMPLE_COMMANDS:
                print("  ", c)
            continue
        # send command
        await run_cli_command(address=args.addr, name=args.name, cmd=cmd, char_uuid=args.char_uuid, discover=args.discover)
    return 0

def main():
    args = parse_args()
    try:
        asyncio.run(interactive_loop(args))
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()
