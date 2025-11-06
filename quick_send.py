#!/usr/bin/env python3
"""
Quick command sender - simplified interface for sending commands to K4W_UWB
Usage: python quick_send.py "set uwb -15dbm send"
"""

import asyncio
import sys
from bleak import BleakScanner, BleakClient

CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"

async def send_command(command):
    """Find K4W_UWB device and send command"""
    
    # Scan for device
    print("Scanning for K4W_UWB device...")
    devices = await BleakScanner.discover(timeout=8.0)
    
    device = None
    for d in devices:
        if d.name and "K4W_UWB" in d.name:
            device = d
            break
    
    if not device:
        print("❌ No K4W_UWB device found")
        return False
    
    print(f"📱 Found: {device.name} ({device.address})")
    
    # Connect and send command
    print(f"📤 Sending: {command}")
    
    responses = []
    response_count = 0
    
    def notification_handler(sender, data):
        nonlocal response_count
        try:
            text = data.decode('utf-8', errors='ignore')
            responses.append(text)
            response_count += 1
            print(f"📥 Response #{response_count}: {text}")
        except:
            # Try hex if not text
            hex_data = data.hex()
            responses.append(hex_data)
            response_count += 1
            print(f"📥 Response #{response_count} (hex): {hex_data}")
    
    try:
        async with BleakClient(device.address, timeout=15.0) as client:
            # Subscribe to notifications
            try:
                await client.start_notify(CLI_NOTIFY_UUID, notification_handler)
            except:
                pass  # Notifications optional
            
            # Send command
            payload = command.encode('utf-8') + b'\n'
            await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
            
            # Wait for response with progress indicator
            await asyncio.sleep(2.0)
            
            # Stop notifications
            try:
                await client.stop_notify(CLI_NOTIFY_UUID)
            except:
                pass
        
        if response_count > 0:
            print(f"✅ Command sent successfully ({response_count} response(s) received)")
        else:
            print("✅ Command sent (no response received)")
            print("   Note: Device may not respond to all commands")
        return True
        
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False

async def main():
    if len(sys.argv) < 2:
        print("K4W_UWB Quick Command Sender")
        print("\nUsage:")
        print('  python quick_send.py "set uwb -15dbm send"')
        print("\nAvailable commands:")
        print("  set uwb 0dbm send")
        print("  set uwb -5dbm send")
        print("  set uwb -10dbm send")
        print("  set uwb -15dbm send")
        print("  set uwb -20dbm send")
        print("  set uwb -25dbm send")
        print("  set uwb -30dbm send")
        print("  start ble adv")
        print("  stop ble adv")
        return 1
    
    command = " ".join(sys.argv[1:])
    success = await send_command(command)
    return 0 if success else 1

if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(130)
