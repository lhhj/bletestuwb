#!/usr/bin/env python3
"""
Try to authenticate with device using password/PIN
Based on KBeacon protocol from https://github.com/kkmhogen/KBeaconProDemo_Ios
"""

import asyncio
from bleak import BleakScanner, BleakClient

# Characteristics
CLI_READ_UUID = "2e93941c-6a61-11ed-a1eb-0242ac120002"
CLI_WRITE_UUID = "2e93998a-6a61-11ed-a1eb-0242ac120002"
CLI_NOTIFY_UUID = "2e939af2-6a61-11ed-a1eb-0242ac120002"

# Common default passwords for KKM/KBeacon devices
PASSWORDS_TO_TRY = [
    "0000000000000000",  # From GitHub issue
    "00000000",          # 8 zeros
    "123456",            # Common default
    "000000",            # 6 zeros
    b'\x00\x00\x00\x00\x00\x00\x00\x00',  # Binary zeros
]

async def try_authenticate(client, password):
    """Try to authenticate with given password"""
    
    print(f"\nTrying password: {password}")
    
    # Method 1: Send as text command
    try:
        if isinstance(password, str):
            auth_cmd = f"auth {password}\n"
            payload = auth_cmd.encode('utf-8')
        else:
            payload = password
        
        await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
        await asyncio.sleep(1)
        print(f"  ✓ Sent auth command")
    except Exception as e:
        print(f"  ❌ Failed to send: {e}")
        return False
    
    # Try to read the protected characteristic
    try:
        data = await client.read_gatt_char(CLI_READ_UUID)
        print(f"  ✅ SUCCESS! Read {len(data)} bytes after auth:")
        print(f"     Hex: {data.hex()}")
        try:
            text = data.decode('utf-8', errors='replace')
            print(f"     Text: {text}")
        except:
            pass
        return True
    except Exception as e:
        print(f"  ❌ Still can't read: {e}")
        return False

async def try_all_passwords(address):
    """Try multiple password approaches"""
    
    print("="*70)
    print("Attempting Authentication with Various Passwords")
    print("="*70)
    
    notifications = []
    
    def notification_handler(sender, data):
        try:
            text = data.decode('utf-8', errors='replace')
            print(f"  📥 NOTIFICATION: {text}")
        except:
            print(f"  📥 NOTIFICATION (hex): {data.hex()}")
        notifications.append(data)
    
    try:
        async with BleakClient(address, timeout=20.0) as client:
            print(f"✓ Connected to {address}\n")
            
            # Subscribe to notifications to see auth responses
            await client.start_notify(CLI_NOTIFY_UUID, notification_handler)
            print("✓ Subscribed to notifications\n")
            
            # Try each password
            for password in PASSWORDS_TO_TRY:
                if await try_authenticate(client, password):
                    print(f"\n🎉 Authentication successful with: {password}")
                    
                    # Now try sending commands
                    print("\n" + "="*70)
                    print("Trying commands after authentication:")
                    print("="*70)
                    
                    test_commands = [
                        "Update",
                        "help",
                        "status",
                        "set uwb -15dbm send",
                    ]
                    
                    for cmd in test_commands:
                        print(f"\n📤 Sending: {cmd}")
                        payload = cmd.encode('utf-8') + b'\n'
                        await client.write_gatt_char(CLI_WRITE_UUID, payload, response=False)
                        await asyncio.sleep(2)
                        
                        # Try reading response
                        try:
                            data = await client.read_gatt_char(CLI_READ_UUID)
                            if data:
                                try:
                                    text = data.decode('utf-8', errors='replace')
                                    print(f"  📖 Response: {text}")
                                except:
                                    print(f"  📖 Response (hex): {data.hex()}")
                        except Exception as e:
                            print(f"  ℹ️  No readable response: {e}")
                    
                    await client.stop_notify(CLI_NOTIFY_UUID)
                    return True
                
                await asyncio.sleep(0.5)
            
            await client.stop_notify(CLI_NOTIFY_UUID)
            
            print("\n❌ None of the passwords worked")
            print("\nOther authentication methods to try:")
            print("1. Check if KBeacon app is available and see what it sends")
            print("2. Look for authentication sequence in KBeacon protocol docs")
            print("3. Try using nRF Connect to monitor authentication")
            print("4. Contact KKM support for authentication details")
            
            return False
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def try_kbeacon_protocol(address):
    """Try KBeacon-specific authentication protocol"""
    
    print("\n" + "="*70)
    print("Trying KBeacon Protocol Authentication")
    print("="*70)
    
    try:
        async with BleakClient(address, timeout=20.0) as client:
            print(f"✓ Connected\n")
            
            # In KBeacon protocol, there might be specific auth commands
            # Try variations based on the GitHub repo
            
            auth_attempts = [
                # Text-based auth
                b'PASSWORD:0000000000000000\n',
                b'AUTH:0000000000000000\n',
                b'0000000000000000\n',
                # Hex-based auth (16 bytes of zeros)
                bytes(16),
                # Other common patterns
                b'\x30' * 16,  # ASCII '0' repeated
            ]
            
            for i, auth_data in enumerate(auth_attempts, 1):
                print(f"\nAttempt {i}: Sending auth data")
                print(f"  Data: {auth_data}")
                print(f"  Hex: {auth_data.hex()}")
                
                try:
                    await client.write_gatt_char(CLI_WRITE_UUID, auth_data, response=False)
                    await asyncio.sleep(1.5)
                    
                    # Try to read
                    try:
                        data = await client.read_gatt_char(CLI_READ_UUID)
                        print(f"  ✅ SUCCESS! Can now read!")
                        print(f"     Data: {data.hex()}")
                        try:
                            print(f"     Text: {data.decode('utf-8', errors='replace')}")
                        except:
                            pass
                        return True
                    except Exception as e:
                        print(f"  ❌ Still protected: {e}")
                        
                except Exception as e:
                    print(f"  ❌ Write failed: {e}")
            
            return False
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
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
    
    # Try standard passwords first
    success = await try_all_passwords(device.address)
    
    if not success:
        # Try KBeacon protocol
        success = await try_kbeacon_protocol(device.address)
    
    if success:
        print("\n" + "="*70)
        print("✅ AUTHENTICATION SUCCESSFUL!")
        print("="*70)
        print("\nYou can now access the device with authentication.")
        print("Update your scripts to include the authentication step.")
    else:
        print("\n" + "="*70)
        print("Authentication Failed")
        print("="*70)
        print("\nThe authentication mechanism might be:")
        print("1. Different than expected")
        print("2. Handled at pairing level (not command level)")
        print("3. Requires specific protocol sequence")
        print("4. Only available via official KBeacon app")
        print("\nCheck the KBeacon GitHub repo for more details:")
        print("https://github.com/kkmhogen/KBeaconProDemo_Ios")
    
    return 0

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
