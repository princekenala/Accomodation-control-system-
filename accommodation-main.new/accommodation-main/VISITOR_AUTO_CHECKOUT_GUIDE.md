# Visitor Auto-Checkout System Guide

## 🎯 Overview

Your accommodation system now features **automatic visitor management** with auto-checkout and card deactivation on exit.

---

## ✨ New Visitor Features

### 1. **Visitor Registration**
When you register a visitor:
- ✅ Creates temporary access card
- ✅ Allocates room automatically
- ✅ Sets expiry date/time
- ✅ Room marked as occupied
- ✅ Updates dashboard in real-time

### 2. **Visitor Entry (Card Scan at Entrance)**
When visitor scans card at entry:
- ✅ Validates card is active
- ✅ Checks if access has expired
- ✅ Grants entry if valid
- ✅ Logs access in dashboard
- ✅ Updates room status
- ✅ **Dashboard shows "VISITOR" label** in access logs

### 3. **Visitor Exit (Card Scan at Exit)** ⭐ **AUTO-CHECKOUT**
When visitor scans card at exit:
- ✅ **Automatically disables the card** (can't be used again)
- ✅ **Removes visitor from system**
- ✅ **Frees the room** (available for next guest)
- ✅ **Logs checkout** in access logs
- ✅ **Dashboard updates in real-time**

---

## 🔄 Complete Visitor Workflow

```
REGISTRATION
   ↓
1. Admin registers visitor
   - Name: John Visitor
   - Card: AB CD EF 12
   - Room: 5
   - Expiry: 2024-10-25 18:00
   ↓
2. System creates:
   - AccessCard (active=True)
   - Visitor record
   - Room 5 (occupied=True)
   ↓
   Dashboard shows: New visitor in visitor list
   ↓

ENTRY
   ↓
3. Visitor scans card at Entrance reader
   ↓
4. System validates:
   ✓ Card is registered
   ✓ Card is active
   ✓ Belongs to visitor
   ✓ Not expired
   ↓
5. Access GRANTED
   - Door unlocks
   - Logs: "John Visitor (VISITOR)"
   - Status: granted
   ↓
   Dashboard updates (within 3 seconds):
   - Recent Access Logs shows entry
   - Room 5 shows occupied
   ↓

EXIT (AUTO-CHECKOUT)
   ↓
6. Visitor scans card at Exit reader
   ↓
7. System auto-processes:
   🔒 Disables card (active=False)
   🗑️  Deletes visitor record
   🏠 Frees room (occupied=False)
   📝 Logs checkout
   ↓
8. Access GRANTED (one last time)
   - Door unlocks for exit
   - Logs: "John Visitor (VISITOR-EXIT)"
   ↓
   Dashboard updates (within 3 seconds):
   - Shows checkout in access logs
   - Visitor removed from visitor list
   - Room 5 shows vacant
   - Card is now inactive
   ↓

CARD DISABLED
   ↓
9. If card is scanned again:
   ❌ ACCESS DENIED
   - Card no longer active
   - Must register new visitor
```

---

## 📋 Visitor vs Card User Differences

| Feature | **Visitor** | **Card User (Student)** |
|---------|------------|------------------------|
| **Registration** | Temporary | Permanent |
| **Room Assignment** | Yes | Yes |
| **Expiry** | Yes | No |
| **Exit Behavior** | **Auto-disable & remove** | Keep active |
| **Room on Exit** | **Freed** | Stays occupied |
| **Card Reusability** | **No** (disabled) | Yes |
| **Dashboard Label** | "(VISITOR)" | Name only |

---

## 🎨 Dashboard Display

### Access Logs - Visitor Entry:
```
John Visitor (VISITOR)  [GRANTED]  2:30 PM  RFID
```

### Access Logs - Visitor Exit:
```
John Visitor (VISITOR-EXIT)  [GRANTED]  5:45 PM  RFID
```

### Visitor List:
Shows all active visitors with:
- Name
- Room number
- Card UID
- Expiry date/time
- **Expired indicator** (if past expiry)

---

## 🔧 Backend Implementation

### Visitor Registration Endpoint: `/api/add/visitor`

**Request:**
```json
{
  "name": "John Visitor",
  "cardUid": "AB CD EF 12",
  "room": 5,
  "expiry": "2024-10-25T18:00"
}
```

**Process:**
1. Validates all required fields
2. Checks card not already in use
3. Finds room by number
4. Creates or reactivates AccessCard
5. Creates Visitor record
6. Marks room as occupied

**Response (Success):**
```json
{
  "message": "Visitor registered successfully",
  "visitor": {
    "name": "John Visitor",
    "room": 5,
    "card": "ABCDEF12",
    "expiry": "2024-10-25T18:00:00"
  }
}
```

---

### Access Check - Visitor Handling

**Entry Reader:**
```python
# Check expiry
if visitor.expiry < now:
    DENY ACCESS ("Visitor access expired")

# Grant access
room.occupied = True
Log entry
Return success
```

**Exit Reader (AUTO-CHECKOUT):**
```python
# Disable card
card.active = False

# Free room
room.occupied = False

# Log exit
Log "VISITOR-EXIT"

# Remove visitor
delete(visitor)

# Return success
Return {
    "visitor": {
        "status": "checked_out",
        "card_disabled": True
    },
    "room": {
        "occupied": False
    }
}
```

---

## 🧪 Testing Visitor System

### Test 1: Register Visitor
1. Go to "Visitors" tab
2. Fill in form:
   - Name: Test Visitor
   - Card UID: TEST001
   - Room: 5
   - Expiry: (tomorrow at 6 PM)
3. Submit
4. **Expected:**
   - Success notification
   - Visitor appears in list
   - Room 5 shows occupied

### Test 2: Visitor Entry
1. Scan visitor card at Entrance reader
2. **Expected within 3 seconds:**
   - Dashboard shows "Test Visitor (VISITOR) [GRANTED]"
   - Room remains occupied
   - Access log updates

### Test 3: Visitor Exit (Auto-Checkout)
1. Scan same card at Exit reader
2. **Expected within 3 seconds:**
   - Dashboard shows "Test Visitor (VISITOR-EXIT) [GRANTED]"
   - **Visitor disappears from visitor list**
   - **Room 5 shows vacant**
   - Card is disabled

### Test 4: Card Disabled
1. Try scanning the same card again
2. **Expected:**
   - ACCESS DENIED
   - Card no longer in system or inactive

### Test 5: Expired Visitor
1. Register visitor with expiry in the past
2. Try to scan card
3. **Expected:**
   - ACCESS DENIED
   - Message: "Visitor access expired"

---

## 📊 Real-Time Dashboard Updates

All visitor activity updates the dashboard **within 3 seconds**:

✅ **Visitor Entry** → Shows in Recent Access Logs  
✅ **Visitor Exit** → Shows checkout + room freed  
✅ **Room Status** → Occupied/Vacant updates  
✅ **Visitor List** → Auto-removes on exit  

---

## 🔒 Security Features

### Access Validation:
1. **Card must exist** in database
2. **Card must be active** (not disabled)
3. **Must belong to visitor** (or card user)
4. **Must not be expired** (for visitors)
5. **Room must exist**

### Auto-Security on Exit:
- **Card immediately disabled** (can't re-enter)
- **Visitor data removed** (privacy)
- **Room freed** (availability)
- **Audit trail maintained** (access logs kept)

---

## ⚙️ Configuration

### Change Auto-Disable Behavior

In `acom/api/routes.py`, `handle_visitor_access()` function:

```python
# Current: Disable card on exit
if "Exit" in reader_name:
    card.active = False  # ← Disables card
    
# Alternative: Keep card active but remove visitor
if "Exit" in reader_name:
    # card.active = False  # ← Comment this line
    # Card stays active but visitor removed
```

---

## 💡 Use Cases

### Perfect For:

1. **Short-term guests**
   - Hotel visitors
   - Overnight guests
   - Temporary residents

2. **Day visitors**
   - Meeting rooms
   - Conference attendees
   - Scheduled appointments

3. **Delivery personnel**
   - Package delivery
   - Maintenance workers
   - Contractors

4. **Event participants**
   - One-time events
   - Workshops
   - Training sessions

---

## 🚨 Troubleshooting

### Problem: Visitor can still enter after exit

**Cause:** Auto-disable not working  
**Check:**
1. Was exit reader used? (must be "Exit" in reader name)
2. Check backend logs for "AUTO-DISABLE" message
3. Verify card.active is False in database

**Solution:** Check handle_visitor_access() function

---

### Problem: Room stays occupied after visitor exits

**Cause:** Room not freed on exit  
**Check:**
1. Backend logs should show "Room X freed"
2. Verify room.occupied = False after exit

**Solution:** Check exit handler in handle_visitor_access()

---

### Problem: Visitor appears expired but should be valid

**Cause:** Timezone mismatch  
**Check:**
1. Expiry datetime format
2. Server timezone vs client timezone

**Solution:** Use UTC times or adjust timezone in datetime parsing

---

## 📈 Database Changes

### Visitor Model:
```python
class Visitor(db.Model):
    id = Integer (Primary Key)
    name = String(100)
    expiry = DateTime  # When access expires
    room_id = Integer (Foreign Key → rooms)
    card_id = String(255) (Foreign Key → access_card)
```

### AccessCard Model:
```python
class AccessCard(db.Model):
    id = Integer (Primary Key)
    card_id = String(255) (Unique)
    issued_at = DateTime
    active = Boolean  # False = disabled
```

---

## 🎯 Summary

**Visitor Management Features:**
- ✅ Easy registration with expiry
- ✅ Automatic room allocation
- ✅ Real-time dashboard updates
- ✅ Entry access validation
- ✅ **Auto-checkout on exit**
- ✅ **Auto-card disable on exit**
- ✅ **Auto-room release on exit**
- ✅ Expiry checking
- ✅ Full audit trail

**Security Benefits:**
- 🔒 Cards auto-disabled (can't be reused)
- 🔒 Visitor data removed (privacy)
- 🔒 Access logs maintained (audit)
- 🔒 Expired access denied
- 🔒 Room tracking accurate

---

## 🚀 Ready to Use!

1. **Restart Flask backend:**
   ```bash
   python app.py
   ```

2. **Refresh browser** (Ctrl + Shift + R)

3. **Register a test visitor**

4. **Scan at entry** → See dashboard update

5. **Scan at exit** → Watch auto-checkout happen! ✨

---

**Status**: ✅ Visitor Auto-Checkout **ACTIVE**  
**Auto-Disable**: ✅ **ENABLED**  
**Real-Time Updates**: ✅ **WORKING**

