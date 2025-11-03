# Testing Guide - ESP32 Exit Scanner & Motion Detection

## 🎯 Quick Start Testing

### Prerequisites

1. ✅ ESP32 with updated code uploaded
2. ✅ Serial Monitor open (9600 baud)
3. ✅ Flask backend running on `http://192.168.137.12:5000`
4. ✅ WiFi connected

---

## Test 1: Exit Scanner Functionality

### Step 1: Verify RFID Readers Initialization

**Watch Serial Monitor during startup:**

```
✓ Entry Scanner initialized (v0x92)
✓ Exit Scanner initialized (v0x92)
```

**❌ If you see:**
```
⚠ Exit Scanner initialization failed
```

**Fix:** Check Exit Scanner wiring:
- SS Pin → GPIO 15
- RST Pin → GPIO 4
- MOSI → GPIO 23
- MISO → GPIO 19
- SCK → GPIO 18
- VCC → 3.3V
- GND → GND

---

### Step 2: Test Exit Card Scan

**Action:** Scan a registered RFID card on Exit Scanner (Reader 2)

**Expected Serial Output:**

```
╔═══════════════════════════════════════════╗
║ RFID CARD DETECTED - Exit Scanner
║ Reader Index: 1
║ UID: AB CD EF 12
║ Type: EXIT SCAN
╚═══════════════════════════════════════════╝

🚪 ═══════════ EXIT PROCESS INITIATED ═══════════
🔍 VERIFYING EXIT ACCESS...
📍 Exit Scanner (Reader 1)
🆔 Card UID: AB CD EF 12

📡 Sending verification request to API...
✓ Motion API Response (200): {...}

✓✓✓ EXIT AUTHORIZED ✓✓✓
✓ User checked out successfully
✓ Occupancy decremented
✓ Opening exit door...

🔓 UNLOCKING DOOR...
✓ Door UNLOCKED
🔒 LOCKING DOOR...
✓ Door LOCKED
═══════════════════════════════════════════════
```

**Expected Hardware:**
- 🔊 **3 short beeps** (different from entry's 2 beeps)
- 🔓 **Servo motor unlocks door**
- 🔒 **Door locks after 5 seconds**

---

### Step 3: Compare Entry vs Exit

| Feature | Entry Scanner (Reader 0) | Exit Scanner (Reader 1) |
|---------|-------------------------|------------------------|
| Message | "ENTRY PROCESS INITIATED" | "EXIT PROCESS INITIATED" |
| Reader Index | 0 | 1 |
| Type | "ENTRY SCAN" | "EXIT SCAN" |
| Beeps | 2 short beeps | **3 short beeps** |
| Occupancy | Incremented | Decremented |

---

## Test 2: Motion Detection & API Integration

### Step 1: Verify PIR Sensor Active

**Watch Serial Monitor:**
```
✓ Motion Detector (HC-SR501)
Motion Detector Task started on Core 1
```

---

### Step 2: Trigger Motion Detection

**Action:** Wave hand in front of PIR sensor

**Expected Serial Output:**

```
═══════════════════════════════════════
🚶 MOTION DETECTED - PRESENCE CONFIRMED!
═══════════════════════════════════════
📡 Sending motion detection to API...
✓ Motion API Response (200): {"success":true,"message":"Motion recorded"}
✓ Presence data sent to monitoring system
✓ Room status updated: OCCUPIED
🔒 LOCKING DOOR...
✓ Door LOCKED
```

**Expected Hardware:**
- 🚪 Door locks (security feature)

---

### Step 3: Check Flask Backend Logs

**Expected in Flask console:**

```
🚶 [14:23:45] Motion detected in room_1
   Device: AA:BB:CC:DD:EE:FF
   Sensor: PIR_HC-SR501
127.0.0.1 - - [27/Oct/2025 14:23:45] "POST /api/motion_detected HTTP/1.1" 200 -
```

---

### Step 4: Query Room Status from Dashboard

**Method 1: Using Browser**

Navigate to:
```
http://192.168.137.12:5000/api/room/room_1/status
```

**Expected Response:**
```json
{
  "room_id": "room_1",
  "status": "OCCUPIED",
  "last_motion": "2025-10-27T14:23:45.123456",
  "time_since_motion_seconds": 12,
  "motion_recently_detected": true,
  "sensor_type": "PIR_HC-SR501",
  "device_id": "AA:BB:CC:DD:EE:FF"
}
```

**Method 2: Using cURL**

```bash
curl http://192.168.137.12:5000/api/room/room_1/status
```

**Method 3: Using JavaScript in Dashboard**

```javascript
async function checkPresence() {
    const response = await fetch('http://192.168.137.12:5000/api/room/room_1/status');
    const data = await response.json();
    
    if (data.status === 'OCCUPIED') {
        alert('✓ Person detected in room!');
    } else {
        alert('Room is vacant');
    }
}
```

---

## Test 3: Complete Entry → Motion → Exit Flow

### Full User Journey Test

**1. User Enters (Entry Scanner)**

```bash
# Scan card on Entry Scanner (Reader 0)
# Expected: 2 beeps, door unlocks
# Occupancy: 0 → 1
```

**2. User Moves Around Room**

```bash
# Wave in front of PIR sensor
# Expected: Motion sent to API
# Status: OCCUPIED
```

**3. User Exits (Exit Scanner)**

```bash
# Scan card on Exit Scanner (Reader 1)
# Expected: 3 beeps, door unlocks
# Occupancy: 1 → 0
```

**4. Verify in Dashboard**

```bash
# Check room status
GET /api/room/room_1/status

# Expected if within 5 min of motion:
{
  "status": "OCCUPIED",  # Due to recent motion
  "motion_recently_detected": true
}

# Expected after 5 min with no motion:
{
  "status": "VACANT",
  "motion_recently_detected": false
}
```

---

## 📊 Verification Checklist

### Exit Scanner
- [ ] Exit Scanner initializes successfully at startup
- [ ] Card scan detected on Reader 1
- [ ] Serial shows "EXIT SCAN" message
- [ ] Serial shows "EXIT PROCESS INITIATED"
- [ ] API receives exit request
- [ ] Flask logs show exit event
- [ ] 3 beeps sound (not 2)
- [ ] Door unlocks
- [ ] Door re-locks after 5 seconds

### Motion Detection
- [ ] PIR sensor task starts
- [ ] Motion triggers detection
- [ ] Serial shows "MOTION DETECTED - PRESENCE CONFIRMED"
- [ ] API request sent to `/api/motion_detected`
- [ ] Flask receives motion event
- [ ] Room status shows "OCCUPIED"
- [ ] Dashboard can query presence
- [ ] Status changes to "VACANT" after 5 min

### API Integration
- [ ] WiFi connects successfully
- [ ] Entry API calls work
- [ ] Exit API calls work
- [ ] Motion API calls work
- [ ] Lock status polling works
- [ ] Room status queries work

---

## 🐛 Troubleshooting

### Problem: Exit Scanner Not Detecting Cards

**Diagnosis Steps:**

1. **Check Serial Monitor during startup:**
   - Look for: `✓ Exit Scanner initialized (v0x92)`
   - If shows `⚠ Exit Scanner initialization failed` → Hardware issue

2. **Test SPI Connection:**
   - Swap cables between Entry and Exit readers
   - If Exit still fails → RFID module defective
   - If Entry fails → Wiring issue

3. **Verify Pin Connections:**
   ```cpp
   // Exit Scanner Pins (from code)
   #define RFID2_SS_PIN     15
   #define RFID2_RST_PIN    4
   ```

4. **Check Reader Status:**
   - Serial Monitor shows: `RFID Readers Active: X/2`
   - Should show `2/2` if both work

---

### Problem: Motion Detection Not Sending to API

**Diagnosis Steps:**

1. **Check WiFi:**
   ```
   Serial: WiFi Status: Connected
   ```

2. **Verify Motion Detected:**
   ```
   Serial: 🚶 MOTION DETECTED - PRESENCE CONFIRMED!
   ```

3. **Check API Request:**
   ```
   Serial: 📡 Sending motion detection to API...
   ```

4. **Look for Response:**
   ```
   Serial: ✓ Motion API Response (200): {...}
   ```

5. **If "WiFi not connected":**
   - Check WiFi credentials in code
   - Verify router is accessible

6. **If "Motion API Request Failed":**
   - Check Flask server is running
   - Verify URL: `http://192.168.137.12:5000/api/motion_detected`
   - Test endpoint manually with cURL

---

### Problem: Exit Card Scanned but No Response

**Check Serial Monitor for:**

1. **Card Detection:**
   - Should see: `╔═══ RFID CARD DETECTED - Exit Scanner`
   - If **NOT seen** → Hardware problem
   - If **seen** → Continue to step 2

2. **API Call:**
   - Should see: `📡 Sending verification request to API...`
   - If **NOT seen** → Check WiFi
   - If **seen** → Continue to step 3

3. **API Response:**
   - Should see: `✓ Motion API Response (200): {...}`
   - If **404** → Backend missing endpoint
   - If **403** → Card not authorized in database
   - If **500** → Backend error (check Flask logs)

4. **Door Unlock:**
   - Should see: `🔓 UNLOCKING DOOR...`
   - If **NOT seen** → Check servo wiring

---

### Problem: Dashboard Shows "No Motion Data"

**Fix Steps:**

1. **Trigger motion** by waving at PIR sensor
2. **Check Serial** for motion event
3. **Verify API call** succeeded
4. **Check Flask** backend has endpoint
5. **Query status** from browser:
   ```
   http://192.168.137.12:5000/api/room/room_1/status
   ```

---

## 🔧 Manual API Testing

### Test Motion Endpoint

```bash
# Using cURL
curl -X POST http://192.168.137.12:5000/api/motion_detected \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "TEST:DEVICE",
    "room_id": "room_1",
    "motion_detected": true,
    "timestamp": 12345,
    "sensor_type": "PIR_HC-SR501"
  }'

# Expected Response:
# {"success": true, "message": "Motion recorded successfully", ...}
```

### Test Access Check (Exit)

```bash
# Using cURL
curl -X POST http://192.168.137.12:5000/api/access_check \
  -H "Content-Type: application/json" \
  -d '{
    "uid": "AB CD EF 12",
    "type": "rfid",
    "reader_index": 1,
    "reader_name": "Exit Scanner",
    "timestamp": 12345,
    "device_id": "TEST:DEVICE"
  }'

# Expected Response:
# {"access_granted": true, "action": "EXIT", ...}
```

### Test Room Status

```bash
curl http://192.168.137.12:5000/api/room/room_1/status

# Expected Response:
# {"room_id": "room_1", "status": "OCCUPIED", ...}
```

---

## 📈 Expected Performance

### Timing
- RFID scan to door unlock: **< 1 second**
- Motion detection to API: **< 500ms**
- PIR sensor debounce: **1 second** (prevents false triggers)
- Door unlock duration: **5 seconds**

### Network
- API timeout: **5000ms** (5 seconds)
- WiFi reconnect interval: **30 seconds**

### Motion Detection
- Cooldown between detections: **1 second**
- Status validity: **5 minutes** (configurable in Flask)

---

## 📞 Quick Reference

### Serial Monitor Messages

| Message | Meaning |
|---------|---------|
| `✓ Exit Scanner initialized` | Exit reader OK |
| `⚠ Exit Scanner initialization failed` | Hardware problem |
| `EXIT SCAN` | Exit reader detected card |
| `ENTRY SCAN` | Entry reader detected card |
| `MOTION DETECTED - PRESENCE CONFIRMED` | PIR triggered |
| `✓ Presence data sent` | Motion API success |
| `⚠ WiFi not connected` | Check network |
| `EXIT AUTHORIZED` | Card approved for exit |
| `EXIT DENIED` | Card rejected |

### Beep Codes

| Beeps | Meaning |
|-------|---------|
| 2 short | Entry authorized |
| **3 short** | **Exit authorized** |
| 3 very short | Fingerprint authorized |
| 1 long | Access denied |
| 10 long | Fire emergency |

---

## ✅ Success Criteria

**Exit Scanner Working:**
- ✅ Shows "EXIT SCAN" in serial
- ✅ Makes 3 beeps (not 2)
- ✅ Unlocks door
- ✅ Flask logs show exit event

**Motion Detection Working:**
- ✅ Detects movement
- ✅ Sends to API
- ✅ Dashboard shows "OCCUPIED"
- ✅ Updates in real-time

---

*Happy Testing! 🚀*


