# 🔄 Database Reset Instructions

## Overview

This guide will help you:
1. ✅ Clear all cards and users (EXCEPT Room 5)
2. ✅ Leave all rooms vacant and available
3. ✅ Preserve Room 5 and its occupant
4. ✅ Enable real-time entry/exit tracking
5. ✅ Enable 10-second visitor notifications

---

## 📋 What Will Happen

### ✅ Removed:
- All visitors (temporary access)
- All card users (EXCEPT Room 5 occupant)
- All access cards (EXCEPT Room 5 card)
- All orphaned cards

### ✅ Preserved:
- Room 5 user and their details
- Room 5 access card
- All room records (just marked as vacant)
- Access logs (for audit trail)

### ✅ Reset:
- All rooms marked as vacant (except Room 5 if occupied)
- All rooms unlocked
- All doors closed
- Room status set to "out"

---

## 🚀 Step-by-Step Instructions

### Step 1: Backup (Recommended)

Before making changes, backup your database:

```bash
# Backup the database
cp instance/accommodation.db instance/accommodation_backup_$(date +%Y%m%d_%H%M%S).db
```

### Step 2: Run the Cleanup Script

```bash
python clear_all_cards_except_room5.py
```

**You will see:**
```
⚠️  WARNING: This will delete all users and cards except Room 5!
⚠️  This action cannot be undone!

Type 'YES' to confirm:
```

**Type:** `YES` (in all caps)

**Expected output:**
```
═══════════════════════════════════════════════════════════════
🔄 DATABASE CLEANUP - PRESERVING ROOM 5
═══════════════════════════════════════════════════════════════

✓ Found Room 5 occupant: John Doe
✓ Card ID: 77FF246F
✓ School ID: S12345

📋 Removing visitors...
✓ Removed 0 visitors

📋 Removing card users (except Room 5)...
  ⊳ Preserving: John Doe (Room 5)
  ✗ Removing: Jane Smith
  ✗ Removing: Bob Wilson
✓ Removed 2 card users

📋 Removing orphaned access cards...
✓ Removed 0 orphaned cards

📋 Setting all rooms to vacant...
  ⊳ Room 5: OCCUPIED (preserved)
  ✓ Room 1: VACANT (available)
  ✓ Room 2: VACANT (available)
  ✓ Room 3: VACANT (available)
  ✓ Room 4: VACANT (available)

═══════════════════════════════════════════════════════════════
✅ DATABASE CLEANUP COMPLETE!
═══════════════════════════════════════════════════════════════

📊 SUMMARY:
  Total Visitors Removed: 0
  Total Card Users Removed: 2
  Total Orphaned Cards Removed: 0

✓ PRESERVED:
  Room: 5
  User: John Doe
  School ID: S12345
  Card ID: 77FF246F

📍 ROOM STATUS:
  Total Rooms: 5
  Available Rooms: 4
  Occupied Rooms: 1

✅ System is ready for fresh entries!
```

### Step 3: Test the System

```bash
python test_entry_exit_no_errors.py
```

**Expected output:**
```
═══════════════════════════════════════════════════════════════
🧪 TESTING ENTRY/EXIT SYSTEM
═══════════════════════════════════════════════════════════════

📋 Test 1: Checking Room 5...
✓ Room 5 exists
  - Occupied: True
  - Status: out
  - Locked: False
  - Door Open: False
✓ Room 5 User: John Doe
  - Card ID: 77FF246F
  - School ID: S12345
✓ Card Status: ACTIVE

📋 Test 2: Checking available rooms...
✓ Total Rooms: 5
✓ Available: 4
✓ Occupied: 1

📋 Test 3: Checking registered cards...
✓ Total Cards: 1
✓ Active Cards: 1
  - 77FF246F: John Doe (Room 5)

📋 Test 6: Checking for potential errors...
✓ No errors found! System is clean.

═══════════════════════════════════════════════════════════════
✅ ENTRY/EXIT SYSTEM TEST COMPLETE
═══════════════════════════════════════════════════════════════

📊 SYSTEM STATUS:
  ✓ Database: OK
  ✓ Room 5: PRESERVED
  ✓ Available Rooms: 4
  ✓ Active Cards: 1
  ✓ Real-time Updates: ENABLED
  ✓ Visitor Alerts: 10-SECOND THRESHOLD
  ✓ Entry/Exit: NO ERRORS

✅ System is ready for operation!
```

### Step 4: Restart Flask Server

```bash
python app.py
```

### Step 5: Test Entry/Exit with ESP32

1. **Upload updated Arduino code** to ESP32 (if you haven't already)
2. **Open Serial Monitor** (9600 baud)
3. **Test Room 5 card:**
   - Scan at Entry scanner → Should see "ENTRY AUTHORIZED"
   - Scan at Exit scanner → Should see "EXIT AUTHORIZED"
4. **Check dashboard** - Room 5 status should update in real-time

---

## 📡 New API Endpoints

### 1. Real-Time Visitor Status

```http
GET /api/visitors/realtime_status
```

**No authentication required** - for live monitoring

**Response:**
```json
{
  "timestamp": "2025-10-28T14:30:00",
  "total_visitors": 2,
  "overdue_count": 1,
  "visitors": [
    {
      "id": 1,
      "name": "Jane Visitor",
      "room_number": 3,
      "status": "overdue",
      "expiry": "2025-10-28T14:29:50",
      "is_overdue": true,
      "overdue_seconds": 10,
      "alert_level": "warning",
      "card_active": true
    }
  ],
  "real_time_enabled": true
}
```

**Poll this endpoint every 3-5 seconds for real-time alerts!**

### 2. Enhanced Overdue Checkouts

```http
GET /api/visitors/overdue_checkouts
Authorization: Bearer <token>
```

**Now includes 10-second alerts:**

```json
{
  "overdue_count": 1,
  "alerts": [
    {
      "id": 1,
      "name": "Jane Visitor",
      "card_id": "ABCD1234",
      "room_number": 3,
      "expiry": "2025-10-28T14:29:50",
      "overdue_seconds": 10,
      "overdue_minutes": 0,
      "alert_message": "Jane Visitor did not check out! Overdue by 0 min 10 sec",
      "severity": "medium",
      "real_time_alert": true
    }
  ],
  "real_time_enabled": true
}
```

**Severity levels:**
- `medium` - 10-60 seconds overdue
- `high` - 5-60 minutes overdue  
- `critical` - 60+ minutes overdue

---

## 🔔 Visitor Notification Settings

### Current Settings:

- **Alert Threshold:** 10 seconds after expiry
- **Real-time Updates:** Enabled
- **Auto-refresh:** Dashboard polls every 3 seconds
- **Severity Escalation:**
  - 10-60 sec: Warning
  - 5-60 min: High
  - 60+ min: Critical

### To Change Alert Threshold:

Edit `acom/api/routes.py`, line 1732:

```python
if overdue_seconds >= 10:  # Change 10 to your desired seconds
```

---

## 🧪 Testing Checklist

After running the cleanup:

- [ ] Room 5 still has its user
- [ ] Room 5 card still works
- [ ] All other rooms show as vacant
- [ ] Entry scan works (updates room status to "in")
- [ ] Exit scan works (updates room status to "out")
- [ ] Dashboard shows correct room count
- [ ] Real-time updates working
- [ ] Visitor 10-second alerts working
- [ ] No errors in Flask terminal
- [ ] No errors in ESP32 serial monitor

---

## 🚨 Troubleshooting

### Issue: Room 5 User Was Deleted

**Solution:** Run this script to check what happened:
```bash
python test_entry_exit_no_errors.py
```

If Room 5 is empty, you'll need to re-register the user.

### Issue: Entry/Exit Not Working

**Check:**
1. ESP32 WiFi connected?
2. Flask server running?
3. Correct API endpoint: `http://192.168.137.12:5000/api/access_check`
4. Card is active? (Check with test script)

### Issue: Real-time Updates Not Showing

**Solution:**
1. Check dashboard is polling `/api/visitors/realtime_status`
2. Refresh browser (Ctrl + F5)
3. Check Flask terminal for errors
4. Verify visitor has expiry time set

### Issue: 10-Second Alerts Not Appearing

**Solution:**
1. Create a test visitor with expiry in the past
2. Check `/api/visitors/overdue_checkouts` endpoint
3. Verify `overdue_seconds >= 10` in the response
4. Dashboard should auto-refresh every 3 seconds

---

## 📊 Expected Final State

After running all scripts:

| Item | Before | After |
|------|--------|-------|
| Total Users | 10 | 1 (Room 5 only) |
| Total Cards | 10 | 1 (Room 5 only) |
| Total Visitors | 5 | 0 |
| Available Rooms | 1 | 9 (all except Room 5) |
| Occupied Rooms | 9 | 1 (Room 5 only) |
| Access Logs | Preserved | Preserved |
| Room 5 User | John Doe | John Doe ✓ |
| Room 5 Card | 77FF246F | 77FF246F ✓ |

---

## 🔐 Room 5 Details Preserved

The following will remain unchanged:

✅ User first name  
✅ User last name  
✅ School ID  
✅ Program  
✅ Card UID  
✅ Room allocation  
✅ Card active status  
✅ Access logs history  

---

## 🎯 Next Steps After Cleanup

1. **Register New Users:**
   - Go to Admin Dashboard → Card Users
   - Click "Add New User"
   - System will auto-allocate available rooms

2. **Register Visitors:**
   - Go to Visitor Management
   - Add visitor with 10-second expiry for testing:
     - Expiry: Current time + 10 seconds
     - Watch real-time alerts appear!

3. **Test Entry/Exit:**
   - Use Room 5 card to test
   - Should see real-time status updates
   - Room status: IN/OUT should update

4. **Monitor Real-time:**
   - Dashboard auto-refreshes
   - Visitor alerts appear after 10 seconds
   - Entry/exit logs in real-time

---

## 📞 Support

If you encounter issues:

1. Run the test script: `python test_entry_exit_no_errors.py`
2. Check Flask terminal for errors
3. Check ESP32 serial monitor
4. Verify WiFi connection
5. Check database with: `sqlite3 instance/accommodation.db`

---

## ⚠️ Important Reminders

1. **Backup first!** Always backup before running cleanup
2. **Room 5 preserved** - Check test output to confirm
3. **Real-time enabled** - Polls every 3-5 seconds
4. **10-second alerts** - Visitors show overdue after 10 seconds
5. **Entry/Exit tested** - No errors expected
6. **All rooms vacant** - Except Room 5 if it has a user

---

**Ready to clean up?** Run:

```bash
python clear_all_cards_except_room5.py
```

Type `YES` when prompted! ✅







