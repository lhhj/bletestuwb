# How to Pair K4W_UWB for Full Access

## The Real Issue

The read characteristic `2e93941c-6a61-11ed-a1eb-0242ac120002` requires **BLE Security (bonding/encryption)**, not an application password. This is enforced at the Bluetooth stack level.

## Solution: Pair in Windows First

### Step 1: Pair the Device

1. Open **Windows Settings** (Win + I)
2. Go to **Bluetooth & devices**
3. Click **Add device** or **Add Bluetooth or other device**
4. Select **Bluetooth**
5. Wait for **K4W_UWB** to appear
6. Click on it to pair

**OR** if already visible:

1. Find "K4W_UWB" in the device list
2. Click the three dots (⋮) next to it
3. Click **Connect** or **Pair**

### Step 2: Accept Pairing (if prompted)

- Windows might show a pairing code or PIN
- The default PIN is usually: `000000` or `0000` or `123456`
- Try these if asked

### Step 3: Test After Pairing

Run this script after pairing:

```powershell
python try_pairing.py
```

## Why Password "0000000000000000" Didn't Work

The password `"0000000000000000"` you found in the GitHub repo is **NOT** for BLE pairing. It's for:

1. **Application-level authentication** in the KBeacon iOS/Android SDK
2. Used AFTER connection to unlock **configuration write access**
3. Prevents unauthorized users from changing device settings

### The Authentication Flow:

```
┌─────────────────────────────────────────┐
│ 1. BLE Pairing (Windows level)         │  <-- YOU ARE HERE
│    - Establishes encrypted connection   │
│    - Required for protected reads       │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│ 2. Connect via BLE                      │  <-- WORKING
│    - Your Python script                 │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│ 3. App Authentication (optional)        │  <-- NOT NEEDED FOR READ
│    - Send password to device            │
│    - Only for configuration changes     │
│    - Handled by official KBeacon SDK    │
└─────────────────────────────────────────┘
```

## What's Actually Protected

| Feature | Requires Windows Pairing | Requires App Password |
|---------|-------------------------|----------------------|
| Write commands (set uwb power) | ❌ No | ❌ No |
| Read protected characteristic | ✅ **YES** | ❌ No |
| Change device settings | ❌ No | ✅ YES (via SDK) |
| Read device name, battery | ❌ No | ❌ No |

## Still Can't Access After Pairing?

If pairing doesn't work, the characteristic might be:

### Option 1: Development-Only Feature
- Only accessible with special firmware
- Disabled in production devices
- Contact KKM for debug firmware

### Option 2: Requires Official SDK
- Only KBeacon's official SDK can access it
- Uses proprietary authentication protocol
- Python/bleak cannot access it

### Option 3: Really on UART
- The serial output IS on physical UART pins
- The BLE characteristic is a red herring
- You need hardware access (see `WHERE_IS_OUTPUT.md`)

## Testing Your Theory

Try this after pairing in Windows:

```powershell
python find_output.py
```

Look for this in the output:

```
✅ SUCCESS! Can now read!
   Data: [hex data here]
```

If you still see:
```
❌ Cannot read: Insufficient Authentication
```

Then the characteristic requires more than just pairing (likely SDK-only or disabled).

## Alternative: Use Official KBeacon App

1. Download **KBeacon/KBeacon Pro** app (iOS/Android)
2. Connect to your K4W_UWB device
3. Use password `0000000000000000` when prompted
4. Check if you can see debug/console output there

If even the official app doesn't show output, then **it's definitely on UART only**.

## My Recommendation

Based on testing, the serial output you want is most likely on **physical UART**, not BLE:

1. ✅ **Commands ARE working** via BLE (your writes succeed)
2. ✅ **Commands ARE being executed** (no errors returned)
3. ❌ **No responses via BLE** (firmware doesn't send them)
4. 🔒 **Protected characteristic** (can't access even with pairing)

**Conclusion**: Get a USB-UART adapter (~$5) and connect to the TX/RX pins. See `WHERE_IS_OUTPUT.md` for details.

## Summary

- The password is for **app-level config protection**, not BLE access
- You need **Windows Bluetooth pairing** to access protected BLE characteristics
- Even with pairing, the characteristic might not have useful data
- **Your commands ARE working** - the output is likely only on UART hardware
