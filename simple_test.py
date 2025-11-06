#!/usr/bin/env python3
"""
Simple test to check BLE connectivity to K4W_UWB device
"""

import asyncio
from bleak import BleakScanner, BleakClient

async def simple_scan():
    """Scan for K4W_UWB devices"""
    print("Scanning for K4W_UWB devices...")
    devices = await BleakScanner.discover(timeout=10.0)
    
    uwb_devices = [d for d in devices if d.name and "K4W_UWB" in d.name]
    
    if not uwb_devices:
        print("No K4W_UWB devices found!")
        return None
    
    print(f"\nFound {len(uwb_devices)} K4W_UWB device(s):")
    for i, dev in enumerate(uwb_devices, 1):
        rssi = getattr(dev, 'rssi', 'N/A')
        print(f"  {i}. {dev.name} - {dev.address} (RSSI: {rssi})")
    
    return uwb_devices[0]  # Return the first one

async def try_connect(device):
    """Try to connect to the device and list services"""
    print(f"\nAttempting to connect to {device.name} ({device.address})...")
    
    try:
        async with BleakClient(device.address, timeout=20.0) as client:
            print(f"✓ Connected successfully!")
            print(f"  Is connected: {client.is_connected}")
            
            print("\nDiscovering services...")
            services = client.services
            
            service_list = list(services)
            print(f"\nFound {len(service_list)} service(s):")
            for service in service_list:
                print(f"\n  Service: {service.uuid}")
                print(f"  Description: {service.description}")
                
                for char in service.characteristics:
                    print(f"    Characteristic: {char.uuid}")
                    print(f"      Properties: {char.properties}")
                    print(f"      Description: {char.description}")
            
            return True
            
    except asyncio.TimeoutError:
        print("✗ Connection timeout - device might be sleeping or already connected")
        return False
    except Exception as e:
        print(f"✗ Connection failed: {type(e).__name__}: {e}")
        return False

async def main():
    print("=" * 60)
    print("Simple BLE Connection Test")
    print("=" * 60)
    
    # Scan for device
    device = await simple_scan()
    
    if not device:
        print("\n⚠️  No K4W_UWB device found. Please ensure:")
        print("  - Device is powered on")
        print("  - Device is in Bluetooth range")
        print("  - Device is not connected to another device")
        return 1
    
    # Try to connect
    success = await try_connect(device)
    
    if success:
        print("\n✓ Test completed successfully!")
        print("\nYou can now try sending commands using main.py")
        return 0
    else:
        print("\n✗ Test failed - unable to connect to device")
        print("\nTroubleshooting tips:")
        print("  1. Try restarting the device")
        print("  2. Make sure no other app is connected to it")
        print("  3. Try pairing the device in Windows Bluetooth settings first")
        return 1

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
