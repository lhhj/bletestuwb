#!/usr/bin/env python3
"""
Enhanced command sender with live notification monitoring
Shows all responses from the device in real-time
"""

import asyncio
import sys
from datetime import datetime
from bleak import BleakScanner, BleakClient

CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"

class ResponseMonitor:
    """Monitor and display responses from the device"""
    
    def __init__(self):
        self.responses = []
        self.response_count = 0
    
    def notification_handler(self, sender, data):
        """Handle incoming notifications"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        try:
            text = data.decode('utf-8', errors='replace')
            is_text = True
        except:
            text = data.hex()
            is_text = False
        
        self.response_count += 1
        self.responses.append((timestamp, text, is_text, data))
        
        # Display immediately
        if is_text:
            print(f"  📥 [{timestamp}] Response: {text}")
        else:
            print(f"  📥 [{timestamp}] Response (hex): {text} (raw: {data})")

async def send_with_monitoring(address, command, monitor_time=5.0):
    """Send command and monitor for responses"""
    
    monitor = ResponseMonitor()
    
    try:
        async with BleakClient(address, timeout=15.0) as client:
            print(f"✓ Connected to {address}")
            
            # Subscribe to notifications BEFORE sending command
            await client.start_notify(CLI_NOTIFY_UUID, monitor.notification_handler)
            print(f"✓ Monitoring notifications on {CLI_NOTIFY_UUID}")
            
            # Send command
            payload = command.encode('utf-8') + b'\n'
            print(f"📤 Sending: {command}")
            await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
            print(f"✓ Command sent, monitoring for {monitor_time}s...")
            print()
            
            # Monitor for responses
            await asyncio.sleep(monitor_time)
            
            # Unsubscribe
            await client.stop_notify(CLI_NOTIFY_UUID)
            
        # Summary
        print()
        if monitor.response_count > 0:
            print(f"✅ Received {monitor.response_count} notification(s)")
            return True, monitor.responses
        else:
            print(f"⚠️  No notifications received")
            print()
            print("Note: The device may not send responses for all commands,")
            print("or responses might only be sent for query/read commands.")
            return False, []
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False, []

async def interactive_mode(device_address):
    """Interactive mode with continuous monitoring"""
    print("\n" + "="*60)
    print("Interactive Mode - Enter commands to send")
    print("="*60)
    print("Commands are sent immediately and responses monitored.")
    print("Type 'quit' or 'q' to exit\n")
    
    monitor = ResponseMonitor()
    
    try:
        async with BleakClient(device_address, timeout=15.0) as client:
            print(f"✓ Connected to {device_address}")
            
            # Subscribe to notifications
            await client.start_notify(CLI_NOTIFY_UUID, monitor.notification_handler)
            print(f"✓ Monitoring notifications continuously")
            print()
            
            # Interactive loop
            while True:
                try:
                    command = input("Command> ").strip()
                    
                    if command.lower() in ('quit', 'q', 'exit'):
                        break
                    
                    if not command:
                        continue
                    
                    # Send command
                    payload = command.encode('utf-8') + b'\n'
                    await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
                    print(f"✓ Sent: {command}")
                    
                    # Give time for response
                    await asyncio.sleep(1.0)
                    
                except EOFError:
                    break
                except Exception as e:
                    print(f"Error: {e}")
            
            # Unsubscribe
            await client.stop_notify(CLI_NOTIFY_UUID)
            
        print(f"\n✓ Session ended. Total notifications received: {monitor.response_count}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

async def main():
    if len(sys.argv) < 2:
        print("Enhanced Command Sender with Response Monitoring")
        print("\nUsage:")
        print('  python send_with_response.py "command"        - Send single command')
        print('  python send_with_response.py interactive      - Interactive mode')
        print("\nExamples:")
        print('  python send_with_response.py "set uwb -15dbm send"')
        print('  python send_with_response.py "help"')
        print('  python send_with_response.py interactive')
        return 1
    
    # Find device
    print("Scanning for K4W_UWB device...")
    devices = await BleakScanner.discover(timeout=8.0)
    
    device = None
    for d in devices:
        if d.name and "K4W_UWB" in d.name:
            device = d
            break
    
    if not device:
        print("❌ No K4W_UWB device found")
        return 1
    
    print(f"✓ Found: {device.name} ({device.address})\n")
    
    # Interactive or single command mode
    if sys.argv[1].lower() == 'interactive':
        await interactive_mode(device.address)
    else:
        command = " ".join(sys.argv[1:])
        success, responses = await send_with_monitoring(device.address, command, monitor_time=5.0)
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(130)
