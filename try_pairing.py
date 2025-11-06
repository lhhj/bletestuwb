#!/usr/bin/env python3
"""
Try to pair/bond with device and read the protected characteristic
"""

import asyncio
from bleak import BleakScanner, BleakClient

CLI_READ_UUID = "2e93941c-6a61-11ed-a1eb-0242ac120002"
CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"

async def try_with_pairing(address):
    """Try to access device with pairing enabled"""
    
    print("="*70)
    print("Attempting to Access Protected Characteristics")
    print("="*70)
    print()
    print("⚠️  NOTE: Windows may show a pairing dialog - please accept it!")
    print()
    
    notifications = []
    
    def notification_handler(sender, data):
        try:
            text = data.decode('utf-8', errors='replace')
            print(f"📥 NOTIFICATION: {text}")
        except:
            print(f"📥 NOTIFICATION (hex): {data.hex()}")
        notifications.append(data)
    
    try:
        # Try to connect WITH pairing
        print("Connecting to device...")
        async with BleakClient(address, timeout=20.0) as client:
            print(f"✓ Connected\n")
            
            # Check if we're paired
            is_paired = client.is_connected
            print(f"Connection status: {is_paired}")
            
            # Try to read the protected characteristic
            print("\n" + "="*70)
            print("Attempting to READ protected characteristic:")
            print(f"UUID: {CLI_READ_UUID}")
            print("="*70)
            
            try:
                data = await client.read_gatt_char(CLI_READ_UUID)
                print(f"✅ SUCCESS! Read {len(data)} bytes:")
                print(f"   Hex: {data.hex()}")
                print(f"   Raw: {data}")
                try:
                    text = data.decode('utf-8', errors='replace')
                    print(f"   Text: {text}")
                except:
                    pass
            except Exception as e:
                print(f"❌ Still cannot read: {e}")
                print()
                print("The characteristic requires pairing/bonding.")
                print("Please try:")
                print("1. Open Windows Settings > Bluetooth & devices")
                print("2. Look for 'K4W_UWB' device")
                print("3. Click 'Connect' or 'Pair'")
                print("4. Accept any pairing prompts")
                print("5. Run this script again")
                return False
            
            # Now try sending commands and monitoring
            print("\n" + "="*70)
            print("Sending commands and monitoring output:")
            print("="*70)
            
            # Subscribe to notifications
            await client.start_notify(CLI_NOTIFY_UUID, notification_handler)
            print(f"✓ Subscribed to notifications\n")
            
            commands = [
                "Update",
                "help", 
                "?",
                "status",
                "set uwb -15dbm send",
            ]
            
            for cmd in commands:
                print(f"📤 Sending: {cmd}")
                payload = cmd.encode('utf-8') + b'\n'
                await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
                
                # Wait and check read characteristic
                await asyncio.sleep(2)
                
                # Try reading the read characteristic after command
                try:
                    data = await client.read_gatt_char(CLI_READ_UUID)
                    if data:
                        print(f"   📖 Read response: {data.decode('utf-8', errors='replace')}")
                except Exception as e:
                    pass  # Already warned about pairing
                
                print()
            
            await client.stop_notify(CLI_NOTIFY_UUID)
            
            print("="*70)
            print(f"Total notifications received: {len(notifications)}")
            print("="*70)
            
            return True
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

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
    
    success = await try_with_pairing(device.address)
    
    if not success:
        print("\n" + "="*70)
        print("ALTERNATIVE: Check for UART/Serial Output")
        print("="*70)
        print("""
The device likely has a physical UART/serial interface that provides
debug output. This is common for development/debugging.

To access it, you would need:
1. Physical access to the device
2. UART pins (TX/RX/GND) exposed or via debug connector
3. USB-to-UART adapter (like FTDI, CP2102, etc.)
4. Terminal program (PuTTY, Tera Term, or 'screen' on Linux)

Common UART settings for Nordic nRF52:
- Baud rate: 115200
- Data bits: 8
- Parity: None
- Stop bits: 1

Ask your hardware team where the UART pins are located!
        """)
    
    return 0

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
