# 🛠️ ESP32 Crash Fix - Stack Corruption

## ⚠️ Error You Saw

```
EXCCAUSE: 0x00000001  - Illegal Instruction
EXCVADDR: 0x00000000  - NULL pointer or bad address
Backtrace: CORRUPTED  - Stack overflow/corruption
```

This indicates **stack overflow** or **memory corruption**.

---

## ✅ Fixes Applied

### **1. Increased Stack Sizes** ⭐

**Changed:**
```cpp
// OLD:
#define RFID_TASK_STACK  4096
#define WIFI_TASK_STACK  4096

// NEW:
#define RFID_TASK_STACK  8192  // Doubled
#define WIFI_TASK_STACK  8192  // Doubled
```

**Why:** The new card hold detection code uses more stack memory.

---

### **2. Added Stack Monitoring**

**Added to loop():**
- RFID Task stack monitoring
- WiFi Task stack monitoring
- Shows remaining stack every 30 seconds

**You'll see:**
```
System Heartbeat - Free Heap: 234568 bytes
RFID Task Stack Free: 4096 bytes  ← Should be > 1000
WiFi Task Stack Free: 5120 bytes  ← Should be > 1000
```

**If stack goes below 500 bytes → Increase stack size more!**

---

### **3. Added Safety Checks**

**Added to `processRfidCard()`:**
```cpp
// Safety check: ensure reader is valid
if (reader.reader == NULL || !reader.isActive) {
    return;
}
```

**Why:** Prevents crashes from accessing invalid readers.

---

### **4. Reduced CPU Load**

**Changed:**
```cpp
// OLD:
#define RFID_SCAN_INTERVAL  100  // Scan every 100ms

// NEW:
#define RFID_SCAN_INTERVAL  200  // Scan every 200ms
```

**Why:** Less frequent scanning = more CPU time for other tasks.

---

## 📋 What to Do Now

### **Step 1: Upload Fixed Code**

1. **Open Arduino IDE**
2. **Click Upload** (or Ctrl+U)
3. **Wait for upload to complete**
4. **Open Serial Monitor** (9600 baud)

---

### **Step 2: Watch Serial Monitor**

**Look for successful startup:**

```
✓ Entry Scanner initialized (v0x92)
✓ Exit Scanner initialized (v0x92)
✓ AS608 fingerprint sensor initialized
✓ Servo motor initialized
✓ All system tasks created successfully

System Initialization Complete
Multi-sensor monitoring active...
```

**Every 30 seconds, you should see:**
```
System Heartbeat - Free Heap: 234568 bytes
RFID Task Stack Free: 4096 bytes
WiFi Task Stack Free: 5120 bytes
RFID Readers Active: 2/2
WiFi Status: Connected
```

---

### **Step 3: Test System**

1. **Scan a card** at Entry scanner
   - Should work normally
   - No crashes

2. **Hold card for 3 seconds**
   - Should trigger secure removal
   - No crashes

3. **Watch stack values**
   - If "Stack Free" goes below 1000 bytes → Tell me!

---

## 🔍 Monitoring Stack Health

### **Good Stack Usage:**
```
RFID Task Stack Free: 4096 bytes  ✅ Healthy
WiFi Task Stack Free: 5120 bytes  ✅ Healthy
```

### **Warning - Low Stack:**
```
RFID Task Stack Free: 800 bytes   ⚠️ Getting low
WiFi Task Stack Free: 512 bytes   ⚠️ Getting low
```

### **Critical - About to Crash:**
```
RFID Task Stack Free: 200 bytes   🔴 CRITICAL!
WiFi Task Stack Free: 100 bytes   🔴 CRITICAL!
```

If you see **critical** values → Tell me and I'll increase stack sizes more!

---

## 🐛 If Still Crashes

### **Symptom 1: Crashes when scanning card**

**Fix:** Increase RFID stack more:
```cpp
#define RFID_TASK_STACK  12288  // Even more
```

### **Symptom 2: Crashes during WiFi API calls**

**Fix:** Increase WiFi stack more:
```cpp
#define WIFI_TASK_STACK  12288  // Even more
```

### **Symptom 3: Random crashes**

**Possible causes:**
1. Exit scanner wiring issue (loose connection)
2. Power supply insufficient
3. Heap fragmentation

**Try:**
- Check all wiring connections
- Use better power supply (2A minimum)
- Add delay between API calls

---

## ✅ What Changed

| Item | Before | After | Why |
|------|--------|-------|-----|
| RFID Stack | 4096 bytes | 8192 bytes | Prevent overflow |
| WiFi Stack | 4096 bytes | 8192 bytes | Prevent overflow |
| RFID Scan Rate | 100ms | 200ms | Reduce CPU load |
| Stack Monitoring | None | Added | Early warning |
| Safety Checks | None | Added | Prevent crashes |

---

## 📊 Expected Behavior After Fix

### **Startup (Serial Monitor):**
```
ESP32 Multi-Sensor Security System
✓ WiFi Connected
✓ Entry Scanner initialized (v0x92)
✓ Exit Scanner initialized (v0x92)
✓ All system tasks created successfully
```

### **Every 30 Seconds:**
```
System Heartbeat - Free Heap: 234568 bytes
RFID Task Stack Free: 4096 bytes
WiFi Task Stack Free: 5120 bytes
RFID Readers Active: 2/2
```

### **When Scanning Card:**
```
RFID CARD DETECTED - Entry Scanner
UID: 77 FF 24 6F
HOLD FOR 3 SECONDS TO TRIGGER SECURE REMOVAL
[No crash] ✅
```

---

## 🚨 Emergency: Still Crashing?

If it still crashes after these fixes:

### **1. Disable Exit Scanner Temporarily**

In Arduino code, comment out Reader 2:
```cpp
// systemState.rfidReaders[1].reader = &rfidReader2;
// systemState.rfidReaders[1].isActive = false;
```

### **2. Disable Secure Removal**

Set hold time to very high value:
```cpp
#define SECURE_REMOVAL_HOLD_TIME 999999  // Effectively disabled
```

### **3. Check Power Supply**

- Use USB cable rated for 2A
- Use powered USB hub
- Check 3.3V regulator on ESP32

### **4. Check Wiring**

- Look for loose connections
- Check for shorts
- Verify all ground connections

---

## 📞 What to Tell Me If Still Crashing

1. **Copy full error message** from Serial Monitor
2. **Copy last few lines before crash**
3. **Copy stack values** (if you saw them)
4. **Which action caused crash:**
   - Startup?
   - Scanning card?
   - Holding card?
   - Random?

---

## ✅ Success Indicators

You'll know it's fixed when:

✅ ESP32 boots without crash  
✅ Both RFID readers initialized  
✅ Can scan cards repeatedly  
✅ Can hold card for 3 seconds  
✅ Stack values stay above 1000 bytes  
✅ No "Backtrace: CORRUPTED" errors  

---

**Upload the fixed code now and test!** 🚀







