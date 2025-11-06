#!/usr/bin/env python3
"""
Test script for BLE CLI commands from cmd.txt
"""

import asyncio
import sys
from main import run_cli_command, scan_for_device

# Commands from cmd.txt to test
TEST_COMMANDS = [
    "set uwb -15dbm send",
    "set uwb -10dbm send", 
    "set uwb -5dbm send",
    "start ble adv",
    "stop ble adv",
]

async def test_device_connection(device_name="K4W_UWB"):
    """Test if we can find and connect to the device"""
    print(f"\n=== Testing connection to {device_name} ===")
    
    # First, just scan
    print("Scanning for device...")
    dev = await scan_for_device(name_substring=device_name, timeout=10.0)
    
    if dev:
        print(f"✓ Found device: {dev.name} ({dev.address})")
        return dev.address
    else:
        print(f"✗ Could not find device with name containing '{device_name}'")
        return None

async def test_command(device_name, command):
    """Test a single command"""
    print(f"\n--- Testing command: {command} ---")
    try:
        result = await run_cli_command(
            name=device_name,
            cmd=command,
            timeout=15.0
        )
        if result == 0:
            print(f"✓ Command succeeded: {command}")
        else:
            print(f"✗ Command failed with code {result}: {command}")
        return result
    except Exception as e:
        print(f"✗ Exception during command: {e}")
        return -1

async def main():
    print("=" * 60)
    print("BLE CLI Command Test Suite")
    print("=" * 60)
    
    device_name = "K4W_UWB"
    
    # First test: Can we find the device?
    addr = await test_device_connection(device_name)
    
    if not addr:
        print("\n⚠️  Device not found. Make sure:")
        print("  1. The device is powered on")
        print("  2. The device is in range")
        print("  3. The device is advertising (not already connected)")
        return 1
    
    print(f"\n=== Testing commands on device {device_name} ({addr}) ===")
    
    # Test each command
    results = {}
    for cmd in TEST_COMMANDS:
        result = await test_command(device_name, cmd)
        results[cmd] = result
        await asyncio.sleep(1)  # Small delay between commands
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    success_count = sum(1 for r in results.values() if r == 0)
    total_count = len(results)
    
    for cmd, result in results.items():
        status = "✓ PASS" if result == 0 else "✗ FAIL"
        print(f"{status}: {cmd}")
    
    print(f"\nTotal: {success_count}/{total_count} commands succeeded")
    
    return 0 if success_count == total_count else 1

if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(130)
