# ESP32 System Updates - Exit Scanner & Motion Detection

## 🎯 Summary of Changes

This document outlines the fixes and enhancements made to your ESP32 accommodation monitoring system.

---

## ✅ Problem 1: Exit Scanner Not Responding - FIXED

### What Was Changed:

1. **Enhanced Debugging Output** - Added detailed logging to identify which RFID reader is scanning
2. **Improved Exit Handler** - Added clear visual feedback for exit scans
3. **Different Beep Patterns** - Exit gets 3 beeps vs Entry gets 2 beeps

### New Features:

When a card is scanned on the **Exit Scanner (Reader 1)**, you'll now see:

```
╔═══════════════════════════════════════════╗
║ RFID CARD DETECTED - Exit Scanner
║ Reader Index: 1
║ UID: XX XX XX XX
║ Type: EXIT SCAN
╚═══════════════════════════════════════════╝

🚪 ═══════════ EXIT PROCESS INITIATED ═══════════
🔍 VERIFYING EXIT ACCESS...
📍 Exit Scanner (Reader 1)
🆔 Card UID: XX XX XX XX

✓✓✓ EXIT AUTHORIZED ✓✓✓
✓ User checked out successfully
✓ Occupancy decremented
✓ Opening exit door...
═══════════════════════════════════════════════
```

### How to Test:

1. **Upload the updated code** to your ESP32
2. **Open Serial Monitor** at 9600 baud
3. **Scan a card on Exit Scanner (Reader 2)** - you should see detailed output
4. **Check for**:
   - "EXIT SCAN" message
   - Reader Index: 1
   - Exit Scanner name
   - 3 short beeps (instead of 2)

### Troubleshooting if Exit Still Doesn't Work:

**Check Serial Monitor for these messages:**

1. **If you see NO detection at all:**
   - ❌ Hardware issue - Check RFID Reader 2 wiring
   - ❌ SPI connection problem
   - Look for: `⚠ Exit Scanner initialization failed` during startup

2. **If you see detection but no API response:**
   - ❌ Backend API not handling exit requests properly
   - ❌ WiFi connection issue
   - Check: API response in Serial Monitor

3. **If you see "EXIT DENIED":**
   - ❌ Card not registered in database
   - ❌ Backend logic rejecting exit request

---

## ✅ Problem 2: PIR Motion Detection for Presence Monitoring - IMPLEMENTED

### What Was Added:

1. **New API Endpoint Function**: `sendMotionDetectionToAPI()`
2. **Real-Time Motion Reporting** - Sends data to backend when motion detected
3. **Occupancy Monitoring** - Enables dashboard to show room presence

### How It Works:

```
Person Moves in Room
        ↓
PIR Sensor Detects Motion
        ↓
ESP32 Sends API Request to:
http://192.168.137.12:5000/api/motion_detected
        ↓
Backend Updates Room Status
        ↓
Dashboard Shows "OCCUPIED"
```

### Data Sent to API:

```json
{
  "device_id": "AA:BB:CC:DD:EE:FF",
  "room_id": "room_1",
  "motion_detected": true,
  "timestamp": 123456,
  "sensor_type": "PIR_HC-SR501"
}
```

### Serial Output When Motion Detected:

```
═══════════════════════════════════════
🚶 MOTION DETECTED - PRESENCE CONFIRMED!
═══════════════════════════════════════
📡 Sending motion detection to API...
✓ Motion API Response (200): {"success": true, "message": "Motion recorded"}
✓ Presence data sent to monitoring system
✓ Room status updated: OCCUPIED
```

---

## 🔧 Backend API Requirements

### You MUST Add This Endpoint to Your Flask Server:

Create or update your Flask API file with this endpoint:

```python
# Add this to your Flask app (e.g., app.py or routes.py)

from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

# Store motion detection data (in production, use a database)
room_motion_status = {}

@app.route('/api/motion_detected', methods=['POST'])
def motion_detected():
    """
    Receives PIR motion detection events from ESP32
    Updates room occupancy status in real-time
    """
    try:
        data = request.get_json()
        
        # Extract data from request
        device_id = data.get('device_id')
        room_id = data.get('room_id', 'room_1')
        motion = data.get('motion_detected', False)
        sensor_type = data.get('sensor_type', 'PIR')
        timestamp = data.get('timestamp', 0)
        
        # Update room status
        room_motion_status[room_id] = {
            'motion_detected': motion,
            'last_motion_time': datetime.now().isoformat(),
            'device_id': device_id,
            'sensor_type': sensor_type,
            'esp32_timestamp': timestamp,
            'status': 'OCCUPIED' if motion else 'VACANT'
        }
        
        # TODO: Save to database
        # db.session.add(MotionEvent(...))
        # db.session.commit()
        
        print(f"🚶 Motion detected in {room_id} from device {device_id}")
        
        return jsonify({
            'success': True,
            'message': 'Motion recorded',
            'room_status': room_motion_status[room_id]['status']
        }), 200
        
    except Exception as e:
        print(f"Error processing motion: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/room/<room_id>/status', methods=['GET'])
def get_room_status(room_id):
    """
    Get current room occupancy status based on motion detection
    Used by dashboard to show presence
    """
    if room_id in room_motion_status:
        room_data = room_motion_status[room_id]
        
        # Check if motion was detected recently (within last 5 minutes)
        from datetime import datetime, timedelta
        last_motion = datetime.fromisoformat(room_data['last_motion_time'])
        is_recent = (datetime.now() - last_motion) < timedelta(minutes=5)
        
        return jsonify({
            'room_id': room_id,
            'status': 'OCCUPIED' if is_recent else 'VACANT',
            'last_motion': room_data['last_motion_time'],
            'motion_detected': is_recent,
            'sensor_type': room_data['sensor_type']
        }), 200
    else:
        return jsonify({
            'room_id': room_id,
            'status': 'UNKNOWN',
            'message': 'No motion data available'
        }), 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
```

---

## 📊 Dashboard Integration

### Example: Check Room Presence from Dashboard

**Frontend JavaScript Example:**

```javascript
// When user clicks on room details
async function checkRoomPresence(roomId) {
    try {
        const response = await fetch(`http://192.168.137.12:5000/api/room/${roomId}/status`);
        const data = await response.json();
        
        if (data.status === 'OCCUPIED') {
            showNotification('✓ Person detected in room!', 'success');
            displayMotionInfo(data.last_motion);
        } else {
            showNotification('No recent motion detected', 'info');
        }
        
        // Update UI
        document.getElementById('room-status').textContent = data.status;
        document.getElementById('last-motion').textContent = 
            new Date(data.last_motion).toLocaleString();
            
    } catch (error) {
        console.error('Error checking presence:', error);
        showNotification('Error checking room status', 'error');
    }
}
```

---

## 🔍 Testing Checklist

### Exit Scanner Test:
- [ ] Upload code to ESP32
- [ ] Open Serial Monitor (9600 baud)
- [ ] Scan card on Exit Scanner (Reader 2)
- [ ] Verify "EXIT SCAN" appears in output
- [ ] Listen for 3 beeps
- [ ] Check if door unlocks

### Motion Detection Test:
- [ ] Ensure Flask API has `/api/motion_detected` endpoint
- [ ] Wave hand in front of PIR sensor
- [ ] Check Serial Monitor for "MOTION DETECTED" message
- [ ] Verify API request sent (check Flask logs)
- [ ] Open room details in dashboard
- [ ] Verify presence notification appears

---

## 🐛 Common Issues & Solutions

### Issue: Exit Scanner Shows "initialization failed"
**Solution:** Check wiring for RFID Reader 2:
- SS Pin: GPIO 15
- RST Pin: GPIO 4
- SPI connections (MOSI, MISO, SCK)

### Issue: Motion API returns 404
**Solution:** Add the endpoint to your Flask server (see code above)

### Issue: Motion detected but no API call
**Solution:** Check WiFi connection in Serial Monitor

### Issue: Exit card works but doesn't decrement occupancy
**Solution:** Update your Flask API's `access_check` endpoint to handle `reader_index=1` for exits

---

## 📝 Configuration

### Important URLs to Verify:

1. **Motion Detection Endpoint**: `http://192.168.137.12:5000/api/motion_detected`
2. **Access Check Endpoint**: `http://192.168.137.12:5000/api/access_check`
3. **Room Status Check**: `http://192.168.137.12:5000/api/room/<room_id>/status`

### Customize Room ID:

In the code, line ~602, change `room_id`:

```cpp
jsonDoc["room_id"] = "room_1";  // Change to your room identifier
```

---

## 🚀 Next Steps

1. **Upload the updated Arduino code** to your ESP32
2. **Add the motion detection endpoint** to your Flask backend
3. **Test exit scanner** with Serial Monitor open
4. **Test motion detection** by waving in front of PIR
5. **Update your dashboard** to query motion status
6. **Implement presence notifications** in your UI

---

## 📞 Support Information

**Changed Files:**
- `reading_card_and_motion.ino` - Enhanced exit handling and motion API integration

**Key Functions Added:**
- `sendMotionDetectionToAPI()` - Sends motion events to backend
- Enhanced `handleExitCardScan()` - Better exit debugging
- Enhanced `handleEntryCardScan()` - Consistent formatting
- Enhanced `taskMotionDetector()` - API integration

**Beep Patterns:**
- Entry Success: 2 short beeps
- Exit Success: 3 short beeps  
- Denied: 1 long beep
- Fingerprint: 3 short beeps
- Fire: 10 long beeps

---

*Last Updated: Generated on code update*


