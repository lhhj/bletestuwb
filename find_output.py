#!/usr/bin/env python3
"""
Try to find hidden serial/debug output from the device
Tests all readable characteristics and monitors all notification sources
"""

import asyncio
from bleak import BleakScanner, BleakClient

async def find_all_output_sources(address):
    """Check all characteristics for possible output"""
    
    print("="*70)
    print("Searching for Device Output Sources")
    print("="*70)
    
    all_notifications = {}
    
    def make_handler(char_uuid):
        """Create notification handler for specific characteristic"""
        notifications = []
        
        def handler(sender, data):
            try:
                text = data.decode('utf-8', errors='replace')
                print(f"  📥 [{char_uuid}] Text: {text}")
            except:
                print(f"  📥 [{char_uuid}] Hex: {data.hex()}")
            notifications.append(data)
        
        all_notifications[char_uuid] = notifications
        return handler
    
    try:
        async with BleakClient(address, timeout=15.0) as client:
            print(f"✓ Connected to {address}\n")
            
            services = client.services
            
            # 1. Try reading ALL characteristics
            print("="*70)
            print("READING All Readable Characteristics:")
            print("="*70)
            
            for service in services:
                for char in service.characteristics:
                    props = char.properties
                    
                    if 'read' in props:
                        print(f"\n📖 {char.uuid} ({char.description})")
                        try:
                            data = await client.read_gatt_char(char.uuid)
                            try:
                                text = data.decode('utf-8', errors='replace')
                                print(f"   Text: {text}")
                            except:
                                pass
                            print(f"   Hex: {data.hex()}")
                            print(f"   Raw bytes: {data}")
                        except Exception as e:
                            print(f"   ❌ Cannot read: {e}")
            
            # 2. Subscribe to ALL notify/indicate characteristics
            print("\n" + "="*70)
            print("SUBSCRIBING to All Notify/Indicate Characteristics:")
            print("="*70)
            
            subscribed = []
            for service in services:
                for char in service.characteristics:
                    props = char.properties
                    
                    if 'notify' in props or 'indicate' in props:
                        print(f"\n📢 {char.uuid} ({char.description})")
                        try:
                            handler = make_handler(char.uuid)
                            await client.start_notify(char.uuid, handler)
                            subscribed.append(char.uuid)
                            print(f"   ✓ Subscribed ({props})")
                        except Exception as e:
                            print(f"   ❌ Cannot subscribe: {e}")
            
            print(f"\n✓ Subscribed to {len(subscribed)} characteristic(s)")
            
            # 3. Send a command and monitor ALL sources
            print("\n" + "="*70)
            print("SENDING Test Command and Monitoring All Sources:")
            print("="*70)
            
            CLI_WRITE = "2e93998a-6a61-11ed-a1eb-0242ac120002"
            
            commands = ["Update", "set uwb -15dbm send", "help", "status"]
            
            for cmd in commands:
                print(f"\n📤 Sending: {cmd}")
                payload = cmd.encode('utf-8') + b'\n'
                try:
                    await client.write_gatt_char(CLI_WRITE, payload, response=False)
                    print(f"   ✓ Sent, waiting 3s for responses...")
                    await asyncio.sleep(3)
                except Exception as e:
                    print(f"   ❌ Error: {e}")
            
            # 4. Check for any notifications received
            print("\n" + "="*70)
            print("NOTIFICATION SUMMARY:")
            print("="*70)
            
            total = sum(len(msgs) for msgs in all_notifications.values())
            if total > 0:
                print(f"✅ Received {total} notification(s):")
                for uuid, msgs in all_notifications.items():
                    if msgs:
                        print(f"\n  {uuid}: {len(msgs)} message(s)")
            else:
                print("⚠️  No notifications received from any characteristic")
            
            # Cleanup
            for uuid in subscribed:
                try:
                    await client.stop_notify(uuid)
                except:
                    pass
            
            # 5. Try vendor-specific characteristics
            print("\n" + "="*70)
            print("CHECKING Vendor-Specific Service (0000fff0):")
            print("="*70)
            
            for service in services:
                if "fff0" in service.uuid.lower():
                    print(f"\nFound vendor service: {service.uuid}")
                    for char in service.characteristics:
                        print(f"\n  Characteristic: {char.uuid}")
                        print(f"  Properties: {char.properties}")
                        
                        if 'read' in char.properties:
                            try:
                                data = await client.read_gatt_char(char.uuid)
                                print(f"  Read value: {data.hex()} ({data})")
                            except Exception as e:
                                print(f"  Read failed: {e}")
            
            # 6. Check the mysterious service 2e938fd0
            print("\n" + "="*70)
            print("CHECKING CLI Service (2e938fd0):")
            print("="*70)
            
            for service in services:
                if "2e938fd0" in service.uuid.lower():
                    print(f"\nFound CLI service: {service.uuid}")
                    for char in service.characteristics:
                        print(f"\n  Characteristic: {char.uuid}")
                        print(f"  Properties: {char.properties}")
                        print(f"  Description: {char.description}")
                        
                        # Try to read it again with different approaches
                        if 'read' in char.properties:
                            print(f"  Attempting read...")
                            try:
                                data = await client.read_gatt_char(char.uuid)
                                print(f"  ✓ Read value (hex): {data.hex()}")
                                print(f"  ✓ Read value (raw): {data}")
                                try:
                                    print(f"  ✓ As text: {data.decode('utf-8', errors='replace')}")
                                except:
                                    pass
                            except Exception as e:
                                print(f"  ❌ Read failed: {e}")
                                print(f"     This may require pairing/bonding first")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

async def main():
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
    
    await find_all_output_sources(device.address)
    
    print("\n" + "="*70)
    print("CONCLUSIONS:")
    print("="*70)
    print("""
If no output was found:
1. The device may truly not send responses via BLE
2. Responses may only be on UART/serial (physical connection)
3. Device might need pairing/bonding in Windows Bluetooth settings
4. Some commands might be disabled in production firmware
5. Try using nRF Connect app to compare behavior

To enable pairing:
1. Open Windows Settings > Bluetooth & devices
2. Find K4W_UWB device
3. Click "Connect" or "Pair"
4. Then run this script again
    """)
    
    return 0

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
