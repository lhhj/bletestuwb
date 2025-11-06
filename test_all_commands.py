#!/usr/bin/env python3
"""
Test all commands from cmd.txt on the K4W_UWB device
"""

import asyncio
import sys
import time
from bleak import BleakScanner, BleakClient

# CLI characteristic UUID discovered from the device
CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"

# Commands from cmd.txt
TEST_COMMANDS = [
    "set uwb 0dbm send",
    "set uwb -5dbm send",
    "set uwb -10dbm send",
    "set uwb -15dbm send",
    "set uwb -20dbm send",
    "set uwb -25dbm send",
    "set uwb -30dbm send",
    "start ble adv",
    "stop ble adv",
]

async def find_device(name_substring="K4W_UWB", timeout=10.0):
    """Find a K4W_UWB device"""
    print(f"Scanning for {name_substring} devices...")
    devices = await BleakScanner.discover(timeout=timeout)
    
    for d in devices:
        if d.name and name_substring in d.name:
            print(f"✓ Found: {d.name} ({d.address})")
            return d
    
    print(f"✗ No device found with name containing '{name_substring}'")
    return None

async def test_command(address, command, delay=1.0):
    """Test a single command"""
    print(f"\nTesting: {command}")
    
    notifications = []
    
    def notification_handler(sender, data):
        try:
            text = data.decode('utf-8', errors='ignore')
        except:
            text = data.hex()
        notifications.append(text)
        print(f"  Response: {text}")
    
    try:
        async with BleakClient(address, timeout=15.0) as client:
            # Subscribe to notifications
            try:
                await client.start_notify(CLI_NOTIFY_UUID, notification_handler)
            except Exception as e:
                print(f"  Note: Could not subscribe to notifications: {e}")
            
            # Send command
            payload = command.encode('utf-8') + b'\n'
            await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
            
            # Wait for response
            await asyncio.sleep(delay)
            
            # Stop notifications
            try:
                await client.stop_notify(CLI_NOTIFY_UUID)
            except:
                pass
            
        if notifications:
            print(f"  ✓ Command sent, received {len(notifications)} response(s)")
            return True
        else:
            print(f"  ✓ Command sent (no response)")
            return True
            
    except Exception as e:
        print(f"  ✗ Failed: {e}")
        return False

async def main():
    print("=" * 70)
    print("K4W_UWB Command Test Suite")
    print("=" * 70)
    
    # Find device
    device = await find_device()
    if not device:
        print("\n⚠️  Device not found!")
        return 1
    
    print(f"\n{'-' * 70}")
    print(f"Testing {len(TEST_COMMANDS)} commands on {device.name} ({device.address})")
    print('-' * 70)
    
    # Test each command
    results = {}
    for i, cmd in enumerate(TEST_COMMANDS, 1):
        print(f"\n[{i}/{len(TEST_COMMANDS)}]", end=" ")
        success = await test_command(device.address, cmd, delay=1.5)
        results[cmd] = success
        time.sleep(0.5)  # Small delay between tests
    
    # Summary
    print("\n" + "=" * 70)
    print("Test Summary")
    print("=" * 70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for cmd, success in results.items():
        status = "✓" if success else "✗"
        print(f"{status} {cmd}")
    
    print(f"\nResults: {passed}/{total} commands succeeded")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(130)
