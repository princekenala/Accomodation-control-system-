# ⚡ Quick Reset Guide

## 🎯 What You Asked For

✅ Remove all cards from the system  
✅ Leave all rooms vacant  
✅ **KEEP Room 5 and all its details**  
✅ No errors on entry and exit  
✅ Real-time updates available  
✅ Visitor 10-second notifications  

---

## 🚀 Quick Start (3 Steps)

### Step 1: Clean Database
```bash
python clear_all_cards_except_room5.py
```
Type `YES` when asked.

### Step 2: Test System
```bash
python test_entry_exit_no_errors.py
```
Should show "NO ERRORS"

### Step 3: Restart Flask
```bash
python app.py
```

**Done!** ✅

---

## 📊 What Happens

### Before:
```
Users: 10
Cards: 10
Available Rooms: 1
```

### After:
```
Users: 1 (Room 5 only)
Cards: 1 (Room 5 only)
Available Rooms: 9 (all except Room 5)
```

### Room 5 Preserved:
```
✓ User name
✓ School ID
✓ Card UID
✓ Program
✓ Room allocation
✓ All details intact
```

---

## 🔔 New Features Enabled

### 1. Real-Time Entry/Exit ✅

Every scan updates instantly:
- **Entry scan** → Room status: IN
- **Exit scan** → Room status: OUT
- Dashboard auto-refreshes every 3 seconds

### 2. 10-Second Visitor Alerts ✅

```
Visitor registered → 10 seconds pass → Alert shows!
```

**Alert API:**
```http
GET /api/visitors/realtime_status
```

Poll every 3-5 seconds for live updates!

---

## 🧪 Test Room 5

1. **Scan Room 5 card at Entry scanner**
   ```
   Expected: ✓ ENTRY AUTHORIZED
   Expected: Room 5 status → IN
   ```

2. **Scan Room 5 card at Exit scanner**
   ```
   Expected: ✓ EXIT AUTHORIZED
   Expected: Room 5 status → OUT
   ```

3. **Check Dashboard**
   ```
   Expected: Real-time update
   Expected: No errors
   ```

---

## 📡 API Endpoints Added

### Real-Time Visitor Status (No Auth)
```http
GET /api/visitors/realtime_status
```

Returns visitor status with 10-second alerts.

### Enhanced Overdue Alerts
```http
GET /api/visitors/overdue_checkouts
```

Now shows overdue in **seconds** (not just minutes).

---

## ⚠️ Important Notes

1. **Backup first!** (Optional but recommended)
   ```bash
   cp instance/accommodation.db instance/backup.db
   ```

2. **Room 5 preserved** - Check test output to confirm

3. **Cannot undo** - Deleted users are gone forever

4. **Access logs kept** - History preserved for audit

---

## 🐛 If Something Goes Wrong

**Check Room 5:**
```bash
python test_entry_exit_no_errors.py
```

**Restore from backup:**
```bash
cp instance/backup.db instance/accommodation.db
```

**Check Flask logs:**
- Look for errors in terminal
- Entry/exit should work with no errors

---

## ✅ Success Indicators

After running scripts, you should see:

- ✅ Room 5 user preserved
- ✅ 9 rooms available (all except Room 5)
- ✅ 1 active card (Room 5)
- ✅ Entry/exit works with no errors
- ✅ Real-time updates enabled
- ✅ 10-second visitor alerts active

---

## 🎯 Ready?

Run this command to start:

```bash
python clear_all_cards_except_room5.py
```

Type **`YES`** to confirm!

---

**See full instructions:** `DATABASE_RESET_INSTRUCTIONS.md`







