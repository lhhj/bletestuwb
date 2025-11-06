# K4W_UWB BLE CLI Client

A Python-based BLE CLI client for communicating with K4W_UWB devices via Bluetooth Low Energy.

## Quick Start

### Send a Command (Easiest)

```powershell
python quick_send.py "set uwb -15dbm send"
```

### Send with Response Monitoring (Recommended)

```powershell
python send_with_response.py "set uwb -15dbm send"
```

### Interactive Mode with Live Monitoring

```powershell
python send_with_response.py interactive
```

### Test Connection

```powershell
python simple_test.py
```

## Available Scripts

| Script | Purpose | Response Monitoring |
|--------|---------|---------------------|
| `send_with_response.py` | 🌟 Enhanced with live monitoring | ✅ Real-time |
| `quick_send.py` | 🚀 Quick command sender | ✅ Yes |
| `main.py` | Full-featured CLI client | ✅ Yes |
| `simple_test.py` | Connection diagnostics | - |
| `test_all_commands.py` | Test all commands from cmd.txt | ✅ Yes |
| `test_responses.py` | Find which commands respond | ✅ Yes |

## Available Commands

From `cmd.txt`:

```
set uwb 0dbm send
set uwb -5dbm send
set uwb -10dbm send
set uwb -15dbm send
set uwb -20dbm send
set uwb -25dbm send
set uwb -30dbm send
start ble adv
stop ble adv
```

## Examples

### Example 1: Set UWB Power

```powershell
python quick_send.py "set uwb -10dbm send"
```

### Example 2: Start BLE Advertising

```powershell
python quick_send.py "start ble adv"
```

### Example 3: Test Connection

```powershell
python simple_test.py
```

### Example 4: Scan for Devices

```powershell
python main.py --discover
```

### Example 5: Interactive Session

```powershell
python main.py --name "K4W_UWB" --char-uuid "2e93998a-6a61-11ed-a1eb-0242ac120002"
```

Then type commands interactively:
```
Enter command: set uwb -15dbm send
Enter command: start ble adv
Enter command: q
```

## Installation

```powershell
pip install bleak
```

## Device Information

- **Device Name**: K4W_UWB
- **CLI Write Characteristic**: `2e93998a-6a61-11ed-a1eb-0242ac120002`
- **CLI Notify Characteristic**: `2e939af2-6a61-11ed-a1eb-0242ac120002` ✅
- **CLI Read Characteristic**: `2e93941c-6a61-11ed-a1eb-0242ac120002` (requires auth)

### About Responses

⚠️ **Note**: The K4W_UWB device does NOT send responses for most "set" commands via BLE notifications. This is normal firmware behavior. Commands are still being executed successfully.

See `RESPONSES_GUIDE.md` for detailed information about notification monitoring.

## Troubleshooting

### Device Not Found
- Make sure device is powered on and in range
- Ensure device is not connected to another device

### Connection Timeout
- Try moving closer to the device
- Restart the device
- Wait a few seconds between commands

### "Access Denied" Error
- Make sure you're using the correct characteristic UUID
- Try pairing the device in Windows Bluetooth settings

## Test Results

✅ Successfully tested with 3 K4W_UWB devices  
✅ 6/9 commands confirmed working  
✅ Connection and discovery working  

See `TEST_RESULTS.md` for detailed test results.

## Files

- `main.py` - Main BLE CLI client
- `quick_send.py` - Quick command sender
- `simple_test.py` - Connection test
- `test_all_commands.py` - Command suite test
- `cmd.txt` - Command reference
- `TEST_RESULTS.md` - Detailed test results
- `README.md` - This file

## Requirements

- Python 3.13+ (or 3.8+)
- Windows 10/11 with Bluetooth LE support
- `bleak` library

## License

Free to use and modify.
