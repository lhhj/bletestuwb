#!/usr/bin/env python3
"""
Test which commands return responses via notifications
"""

import asyncio
import sys
from bleak import BleakScanner, BleakClient

CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"
CLI_READ_UUID = "2e93941c-6a61-11ed-a1eb-0242ac120002"  # Also try reading

# Commands that might return responses
TEST_COMMANDS = [
    "help",
    "?",
    "status",
    "get",
    "info",
    "version",
    "read",
    "Update",  # From cmd.txt
    "beacon_payload_len",  # From main.py
    "beacon_timestamp_dtu",  # From main.py
]

async def test_command_with_response(address, command, wait_time=3.0):
    """Test a command and capture any responses"""
    print(f"\n{'='*60}")
    print(f"Testing: '{command}'")
    print('='*60)
    
    notifications = []
    notification_event = asyncio.Event()
    
    def notification_handler(sender, data):
        try:
            text = data.decode('utf-8', errors='ignore')
        except:
            text = f"[HEX: {data.hex()}]"
        
        notifications.append(text)
        print(f"  📥 RESPONSE: {text}")
        notification_event.set()
    
    try:
        async with BleakClient(address, timeout=15.0) as client:
            print(f"  ✓ Connected")
            
            # Subscribe to notifications
            await client.start_notify(CLI_NOTIFY_UUID, notification_handler)
            print(f"  ✓ Subscribed to notifications")
            
            # Also try reading the read characteristic
            try:
                read_data = await client.read_gatt_char(CLI_READ_UUID)
                read_text = read_data.decode('utf-8', errors='ignore')
                print(f"  📖 Read characteristic: {read_text}")
            except Exception as e:
                print(f"  ℹ️  Could not read characteristic: {e}")
            
            # Send command
            payload = command.encode('utf-8') + b'\n'
            await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
            print(f"  ✓ Command sent")
            
            # Wait for responses
            print(f"  ⏳ Waiting {wait_time}s for response...")
            try:
                await asyncio.wait_for(notification_event.wait(), timeout=wait_time)
            except asyncio.TimeoutError:
                pass
            
            # Give a bit more time for multiple notifications
            await asyncio.sleep(0.5)
            
            # Stop notifications
            await client.stop_notify(CLI_NOTIFY_UUID)
            
        if notifications:
            print(f"  ✅ SUCCESS: Received {len(notifications)} notification(s)")
            return True, notifications
        else:
            print(f"  ⚠️  No response received")
            return False, []
            
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        return False, []

async def main():
    print("="*60)
    print("Response Detection Test")
    print("="*60)
    
    # Find device
    print("\nScanning for K4W_UWB device...")
    devices = await BleakScanner.discover(timeout=8.0)
    
    device = None
    for d in devices:
        if d.name and "K4W_UWB" in d.name:
            device = d
            break
    
    if not device:
        print("❌ No K4W_UWB device found")
        return 1
    
    print(f"✓ Found: {device.name} ({device.address})")
    
    # Test each command
    results = {}
    for cmd in TEST_COMMANDS:
        success, responses = await test_command_with_response(device.address, cmd, wait_time=3.0)
        results[cmd] = (success, responses)
        await asyncio.sleep(0.5)  # Small delay between tests
    
    # Summary
    print("\n" + "="*60)
    print("Summary - Commands That Returned Responses")
    print("="*60)
    
    commands_with_responses = [(cmd, resp) for cmd, (success, resp) in results.items() if success]
    
    if commands_with_responses:
        for cmd, responses in commands_with_responses:
            print(f"\n✅ '{cmd}':")
            for resp in responses:
                print(f"   → {resp}")
    else:
        print("\n⚠️  None of the tested commands returned responses via notifications")
        print("\nPossibilities:")
        print("  1. The device may not send responses for these commands")
        print("  2. Responses might come through a different mechanism")
        print("  3. The device might need specific commands not in our test list")
        print("\nYou can try other commands interactively:")
        print("  python main.py --name 'K4W_UWB' --char-uuid '2e93998a-6a61-11ed-a1eb-0242ac120002'")
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(130)
