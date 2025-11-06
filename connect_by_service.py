#!/usr/bin/env python3
"""
Connect only to devices that advertise a specific service UUID
"""

import asyncio
from bleak import BleakScanner, BleakClient

# The CLI service UUID you want to filter by
TARGET_SERVICE_UUID = "2e938fd0-6a61-11ed-a1eb-0242ac120002"
CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"

async def scan_for_device_with_service(target_service_uuid, timeout=10.0):
    """Scan for devices that advertise the specific service UUID"""
    
    print(f"Scanning for devices with service UUID: {target_service_uuid}")
    print(f"Scanning for {timeout} seconds...\n")
    
    devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
    
    matching_devices = []
    
    for device, adv_data in devices.values():
        # Check if the service UUID is in the advertisement data
        if adv_data.service_uuids:
            # Normalize UUIDs for comparison (remove dashes, lowercase)
            normalized_target = target_service_uuid.lower().replace('-', '')
            
            for service_uuid in adv_data.service_uuids:
                normalized_service = service_uuid.lower().replace('-', '')
                
                if normalized_service == normalized_target:
                    print(f"✅ MATCH FOUND!")
                    print(f"   Name: {device.name}")
                    print(f"   Address: {device.address}")
                    print(f"   RSSI: {adv_data.rssi if hasattr(adv_data, 'rssi') else 'N/A'}")
                    print(f"   Advertised Services: {adv_data.service_uuids}")
                    print()
                    matching_devices.append(device)
                    break
    
    if not matching_devices:
        print("❌ No devices found advertising that service UUID")
        print("\nDevices found (without service filter):")
        for device, adv_data in devices.values():
            if device.name:
                print(f"  - {device.name} ({device.address})")
                if adv_data.service_uuids:
                    print(f"    Services: {adv_data.service_uuids}")
    
    return matching_devices

async def connect_to_service_device(target_service_uuid, command=None):
    """Connect to device advertising the target service and optionally send command"""
    
    # Scan for matching devices
    devices = await scan_for_device_with_service(target_service_uuid, timeout=10.0)
    
    if not devices:
        return False
    
    # Use the first matching device
    device = devices[0]
    
    print(f"Connecting to {device.name} ({device.address})...")
    
    try:
        async with BleakClient(device.address, timeout=15.0) as client:
            print(f"✅ Connected!\n")
            
            # Verify the service is actually present
            services = client.services
            service_found = False
            
            for service in services:
                if target_service_uuid.lower() in service.uuid.lower():
                    service_found = True
                    print(f"✅ Confirmed service {target_service_uuid} is present")
                    print(f"   Service UUID: {service.uuid}")
                    print(f"   Description: {service.description}")
                    print()
                    
                    # List characteristics
                    print("   Characteristics:")
                    for char in service.characteristics:
                        print(f"     - {char.uuid}")
                        print(f"       Properties: {char.properties}")
                        print(f"       Description: {char.description}")
                    print()
                    break
            
            if not service_found:
                print(f"⚠️  Service {target_service_uuid} not found after connection")
                print("   This might mean the service is only advertised, not actually present")
                return False
            
            # Send command if provided
            if command:
                print(f"📤 Sending command: {command}")
                
                # Subscribe to notifications
                notifications = []
                
                def notification_handler(sender, data):
                    try:
                        text = data.decode('utf-8', errors='replace')
                        print(f"📥 Response: {text}")
                    except:
                        print(f"📥 Response (hex): {data.hex()}")
                    notifications.append(data)
                
                try:
                    await client.start_notify(CLI_NOTIFY_UUID, notification_handler)
                    print("✓ Subscribed to notifications")
                except Exception as e:
                    print(f"⚠️  Could not subscribe to notifications: {e}")
                
                # Send command
                payload = command.encode('utf-8') + b'\n'
                await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
                print("✓ Command sent")
                
                # Wait for responses
                print("Waiting 3 seconds for responses...")
                await asyncio.sleep(3)
                
                if notifications:
                    print(f"✅ Received {len(notifications)} notification(s)")
                else:
                    print("⚠️  No notifications received")
                
                # Stop notifications
                try:
                    await client.stop_notify(CLI_NOTIFY_UUID)
                except:
                    pass
            
            return True
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

async def main():
    import sys
    
    print("="*70)
    print("Connect to Device by Service UUID")
    print("="*70)
    print()
    
    # Check if command was provided
    command = None
    if len(sys.argv) > 1:
        command = " ".join(sys.argv[1:])
        print(f"Command to send: {command}\n")
    
    success = await connect_to_service_device(TARGET_SERVICE_UUID, command)
    
    if success:
        print("\n✅ Successfully connected to device with target service UUID")
    else:
        print("\n❌ Could not connect to device with target service UUID")
        print("\nNote: The K4W_UWB device should advertise this service UUID.")
        print("      If it's not showing up, the device might:")
        print("      1. Not be advertising this service in scan response")
        print("      2. Be in a different mode")
        print("      3. Need to be reset/power cycled")
    
    return 0 if success else 1

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
