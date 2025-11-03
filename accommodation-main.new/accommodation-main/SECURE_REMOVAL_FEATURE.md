# 🔒 Secure Card Removal Feature

## Overview

A new security feature that allows **complete removal of users and their cards from the system** by simply holding an RFID card on the reader for 3+ seconds. This is perfect for:
- **Checkout procedures** - Remove students when they move out
- **Emergency deactivation** - Quick removal of compromised cards
- **Room liberation** - Immediately free up rooms for new occupants

---

## ✨ Features

### 🎯 What It Does

When a card is held on an RFID reader for **3 seconds**, the system will:
1. ✅ **Delete the user** completely from the database
2. ✅ **Delete the access card** permanently
3. ✅ **Free the allocated room** - marks as unoccupied and available
4. ✅ **Log the secure removal** in access logs
5. ✅ **Unlock the door** one final time for the user to exit
6. ✅ **Play 5 beeps** to confirm successful removal

### 🔐 Security Features

- **No admin required** - Can be triggered directly from ESP32
- **Immediate effect** - Room becomes available instantly
- **Audit trail** - All removals logged with timestamps
- **Works for both** - Card users (students) and visitors
- **Visual feedback** - Serial monitor shows detailed removal info

---

## 🚀 How to Use

### From ESP32 (Recommended)

1. **Place RFID card** on either Entry or Exit scanner
2. **Hold for 3 seconds** - Don't remove the card!
3. **Wait for confirmation**:
   - 📡 "TRIGGERING SECURE REMOVAL PROTOCOL" message
   - 5 short beeps (success)
   - Door unlocks one final time
4. **User is removed** - Room is now available

### From Admin Dashboard (Future Enhancement)

*(Can be added later if needed)*

---

## 📡 API Endpoint

### **POST** `/api/secure_removal`

Completely removes a user and their card from the system.

#### Request Body

```json
{
  "uid": "77 FF 24 6F",
  "device_id": "AA:BB:CC:DD:EE:FF",
  "timestamp": 123456
}
```

#### Response (Success - Card User)

```json
{
  "success": true,
  "message": "User removed securely",
  "user_type": "card_user",
  "name": "John Doe",
  "school_id": "S12345",
  "room_freed": 101,
  "card_deleted": true,
  "room_available": true
}
```

#### Response (Success - Visitor)

```json
{
  "success": true,
  "message": "Visitor removed securely",
  "user_type": "visitor",
  "name": "Jane Smith",
  "room_freed": 205,
  "card_deleted": true
}
```

#### Response (Error - Card Not Found)

```json
{
  "success": false,
  "message": "Card not registered"
}
```

---

## 🔄 System Flow

```
┌─────────────────────────────────────────┐
│  1. User holds card for 3+ seconds     │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  2. ESP32 detects hold duration         │
│     - Starts timer when card detected   │
│     - Monitors continuous presence      │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  3. Trigger secure removal API call     │
│     POST /api/secure_removal            │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  4. Backend processes removal           │
│     ✓ Find user by card UID             │
│     ✓ Delete user from database         │
│     ✓ Delete access card                │
│     ✓ Free allocated room               │
│     ✓ Log the action                    │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  5. ESP32 provides feedback             │
│     🔊 5 short beeps (success)          │
│     🚪 Unlock door one final time       │
│     📺 Show confirmation on Serial      │
└─────────────────────────────────────────┘
```

---

## 📊 Serial Monitor Output

### When Card is First Detected

```
╔═══════════════════════════════════════════╗
║ RFID CARD DETECTED - Entry Scanner
║ Reader Index: 0
║ UID: 77 FF 24 6F
║ HOLD FOR 3 SECONDS TO TRIGGER SECURE REMOVAL
╚═══════════════════════════════════════════╝
```

### After Holding for 3 Seconds

```
⚠⚠⚠ CARD HELD FOR 3 SECONDS ⚠⚠⚠
⚠ TRIGGERING SECURE REMOVAL PROTOCOL

╔════════════════════════════════════════════╗
║     🔒 SECURE REMOVAL INITIATED 🔒        ║
╚════════════════════════════════════════════╝
📡 Sending secure removal request to API...

✓ API Response (200): {"success":true, ...}

✓✓✓ SECURE REMOVAL SUCCESSFUL ✓✓✓
✓ User: John Doe
✓ Room freed: 101
✓ Room is now available for new occupant
✓ Card deleted from system
✓ User completely removed
```

### If Removal Fails

```
✗✗✗ SECURE REMOVAL API FAILED ✗✗✗
✗ HTTP Error Code: 404
```

---

## 🎛️ Configuration

### Arduino Configuration

Located in `reading_card_and_motion.ino`:

```cpp
// API endpoints
#define API_SECURE_REMOVAL      "http://192.168.137.12:5000/api/secure_removal"

// Hold time (milliseconds)
#define SECURE_REMOVAL_HOLD_TIME 3000   // 3 seconds
```

**To change hold duration:**
- Edit `SECURE_REMOVAL_HOLD_TIME` (e.g., `5000` for 5 seconds)
- Re-upload to ESP32

---

## 🔔 Buzzer Patterns

| Action | Pattern | Description |
|--------|---------|-------------|
| **Secure Removal Success** | 5 short beeps | 100ms on, 100ms off |
| **Removal API Failed** | 3 long beeps | 300ms on, 200ms off |
| **Normal Entry** | 2 short beeps | 100ms on, 100ms off |
| **Normal Exit** | 3 short beeps | 100ms on, 100ms off |

---

## ⚠️ Important Notes

### What Gets Deleted

- ✅ **CardUser** record (student/resident)
- ✅ **AccessCard** record
- ✅ **Visitor** record (if visitor)
- ❌ **AccessLogs** remain (for audit trail)
- ❌ **Room** remains (just marked as unoccupied)

### Room Status After Removal

- `occupied`: `false` (room is vacant)
- `occupant_status`: `out`
- `last_activity`: Updated to removal time
- **Room becomes available** for new user registration

### Database Transactions

All operations are wrapped in a transaction:
- If ANY step fails, EVERYTHING is rolled back
- Database remains consistent
- No partial deletions

---

## 🧪 Testing

### Test Case 1: Remove Card User

1. Register a card user with UID `77 FF 24 6F`
2. Allocate them to Room 101
3. Hold the card on scanner for 3 seconds
4. **Expected**: User deleted, Room 101 freed

### Test Case 2: Remove Visitor

1. Register a visitor with temporary card
2. Hold visitor card for 3 seconds
3. **Expected**: Visitor deleted, card deactivated, room freed

### Test Case 3: Quick Tap (Normal Access)

1. Tap card quickly (< 3 seconds)
2. **Expected**: Normal entry/exit processed
3. User NOT removed

### Test Case 4: Unregistered Card

1. Hold unregistered card for 3 seconds
2. **Expected**: Error message "Card not registered"

---

## 🔧 Troubleshooting

### Issue: Removal Triggered Too Quickly

**Solution**: Increase `SECURE_REMOVAL_HOLD_TIME` in Arduino code

```cpp
#define SECURE_REMOVAL_HOLD_TIME 5000   // 5 seconds instead of 3
```

### Issue: Removal Not Triggering

**Check:**
1. WiFi connected? (LED indicator or serial monitor)
2. Flask server running?
3. Correct API endpoint IP address?
4. Card held continuously for full 3 seconds?

### Issue: Door Doesn't Unlock After Removal

**Check:**
- Servo initialized properly?
- Mutex not deadlocked?
- Check serial monitor for servo errors

### Issue: Room Still Shows as Occupied

**Solution**: 
- Check Flask terminal for confirmation
- Refresh dashboard (Ctrl+F5)
- Verify API response was 200

---

## 📝 Access Logs

All secure removals are logged with:

```python
{
  "user_name": "SECURE REMOVAL: John Doe (ID: S12345)",
  "method": "SECURE_REMOVAL",
  "status": "removed",
  "room_id": 101,
  "timestamp": "2025-01-15T14:30:00"
}
```

View logs in:
- Admin Dashboard → Access Logs
- Flask API: `GET /api/access_logs`

---

## 🎯 Use Cases

### 1. Student Checkout (End of Semester)

**Scenario**: Student moving out at end of academic year

**Steps**:
1. Student comes to security desk
2. Security guard asks them to hold card on scanner
3. After 3 seconds: Student removed, room freed
4. Room immediately available for next student

### 2. Emergency Card Revocation

**Scenario**: Lost or stolen card needs immediate deactivation

**Steps**:
1. User reports card lost
2. Admin retrieves the card from found items
3. Hold card for 3 seconds
4. Card and user access immediately revoked

### 3. Visitor Departure

**Scenario**: Visitor leaving earlier than expected

**Steps**:
1. Visitor comes to exit
2. Hold visitor card for 3 seconds
3. Visitor removed, temporary access revoked
4. Room freed for new visitor

---

## 🔐 Security Considerations

### Pros ✅

- **Fast response**: Immediate removal without admin login
- **No internet required**: Works offline (with WiFi to server)
- **Audit trail**: All actions logged
- **Physical security**: Requires physical card possession

### Cons ⚠️

- **No confirmation dialog**: Once triggered, cannot undo
- **Physical access**: Anyone with card can trigger removal
- **No authentication**: Doesn't verify admin privileges

### Recommendations

For production use, consider adding:
1. **Admin PIN verification** after 3-second hold
2. **Double confirmation** (hold + button press)
3. **Admin-only reader** for secure removal
4. **Email notifications** when removal occurs

---

## 🚀 Future Enhancements

### Possible Additions

1. **Admin Dashboard Button**: Web UI to trigger removal
2. **Bulk Removal**: Remove multiple users at once
3. **Soft Delete**: Keep user data but deactivate
4. **Restore Function**: Undo accidental removals
5. **SMS/Email Alerts**: Notify user when removed
6. **Removal Confirmation**: Require button press after hold

---

## 📚 Related Files

### Backend
- `acom/api/routes.py` - Secure removal endpoint (lines 938-1072)

### Frontend  
- *(No frontend changes yet - can add button in future)*

### ESP32
- `reading_card_and_motion.ino` - Main Arduino code
  - Lines 26-30: Configuration
  - Lines 157-167: RFID state structure
  - Lines 639-726: Secure removal API call
  - Lines 1108-1210: Card hold detection logic
  - Lines 970-989: Initialization

---

## 📞 Support

If you encounter issues:

1. Check serial monitor for error messages
2. Verify API endpoint IP address matches Flask server
3. Ensure WiFi connection is stable
4. Check Flask terminal for backend errors
5. Review access logs for audit trail

---

## ✅ Testing Checklist

- [ ] Card user removal works
- [ ] Visitor removal works
- [ ] Room freed correctly
- [ ] Access logs created
- [ ] Door unlocks after removal
- [ ] 5 beeps play on success
- [ ] Error beeps on failure
- [ ] Unregistered card shows error
- [ ] Quick tap still works normally
- [ ] WiFi disconnection handled gracefully

---

**Version**: 1.0  
**Last Updated**: October 28, 2025  
**Author**: AI Assistant


