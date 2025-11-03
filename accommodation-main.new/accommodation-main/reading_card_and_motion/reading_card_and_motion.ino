/*
 * ESP32 Multi-Biometric Security System with Web API Integration
 * Author: Professional IoT Developer
 * Description: Concurrent multi-sensor system with Dual RFID, Fingerprint, Motion, AND Fire detection.
 * Hardware: ESP32 DevKitC, 2x MFRC522, AS608, HC-SR501, Digital Flame Sensor
 */

#include <SPI.h>
#include <MFRC522.h>
#include <Adafruit_Fingerprint.h>
#include <HardwareSerial.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>


// =============================================================================
// WIFI AND API CONFIGURATION
// =============================================================================

// WiFi Credentials (MODIFY THESE)
#define WIFI_SSID       "k4z3"
#define WIFI_PASSWORD   "kkkkkkkk#"

// API Configuration (MODIFY THESE)
#define API_ENDPOINT            "http://192.168.137.17:5000/api/access_check"  // Your API endpoint
#define API_SECURE_REMOVAL      "http://192.168.137.17:5000/api/secure_removal"  // Secure removal endpoint
#define API_TIMEOUT             5000    // API request timeout (ms)
#define API_KEY                 "your-api-key"  // Optional: API key for authentication
#define SECURE_REMOVAL_HOLD_TIME 3000   // Hold card for 3 seconds to trigger secure removal

// =============================================================================
// HARDWARE CONFIGURATION
// =============================================================================

// RFID Reader 1 Pin Definitions (Entry Scanner)
#define RFID1_SS_PIN     5
#define RFID1_RST_PIN    27

// RFID Reader 2 Pin Definitions (Exit Scanner)
#define RFID2_SS_PIN     15
#define RFID2_RST_PIN    4

// Motion Sensor Pin Definition  
#define MOTION_PIN       34

// Fire Sensor Pin Definition
#define FIRE_PIN         32  // Digital pin for flame detection (HIGH/LOW)

// Fingerprint Sensor Pin Definitions (UART2)
#define FP_RX_PIN        16  // Connect to AS608 TX
#define FP_TX_PIN        17  // Connect to AS608 RX

// Servo Motor Pin Definition (Door Lock)
#define SERVO_PIN        25  // PWM capable pin for servo control

#define BUZZER_PIN       26 // GPIO26 connected to SFM-27 positive pin

// =============================================================================
// SYSTEM CONSTANTS
// =============================================================================

// Timing Constants
#define RFID_SCAN_INTERVAL      200     // RFID scan interval (ms) - Increased to reduce CPU load
#define FP_SCAN_INTERVAL        200     // Fingerprint scan interval (ms)
#define MOTION_CHECK_INTERVAL   100     // Motion check interval (ms)
#define FIRE_CHECK_INTERVAL     100     // Fire check interval (ms)
#define MOTION_DEBOUNCE_TIME    1000    // Motion debounce time (ms)
#define FIRE_DEBOUNCE_TIME      5000    // Fire debounce time (ms)
#define RFID_IGNORE_TIME        3000    // RFID duplicate ignore time (ms)
#define FP_IGNORE_TIME          3000    // Fingerprint duplicate ignore time (ms)
#define WIFI_RECONNECT_INTERVAL 30000   // WiFi reconnect attempt interval (ms)

// Task Stack Sizes (Increased to prevent stack overflow)
#define RFID_TASK_STACK         8192    // Increased from 4096
#define FP_TASK_STACK           4096
#define MOTION_TASK_STACK       2048
#define FIRE_TASK_STACK         2048
#define WIFI_TASK_STACK         8192    // Increased from 4096

// Task Priorities
#define FP_TASK_PRIORITY        3       // Highest
#define FIRE_TASK_PRIORITY      4       // CRITICAL (Higher than FP)
#define RFID_TASK_PRIORITY      2       // Medium
#define MOTION_TASK_PRIORITY    1       // Lowest
#define WIFI_TASK_PRIORITY      2       // Medium

// RFID Configuration
#define RFID_BLOCK_NUMBER       2
#define RFID_BUFFER_SIZE        18
#define MAX_RFID_READERS        2

// Motion Detection Configuration
#define STABLE_READINGS_REQ     3       // Required consecutive HIGH readings

// Servo Configuration (Using LEDC PWM directly for ESP32 compatibility)
#define SERVO_LOCKED_ANGLE      0       // Angle when door is locked (degrees)
#define SERVO_UNLOCKED_ANGLE    90      // Angle when door is unlocked (degrees)
#define SERVO_HOLD_TIME         5000    // Time to keep door unlocked (ms)

// ===== Lock status polling configuration =====
#define LOCK_STATUS_URL "http://192.168.137.17:5000/api/lock_status"  // <-- Your Flask server URL
#define LOCK_POLL_INTERVAL_MS 5000


// LEDC PWM Configuration for Servo Control
#define SERVO_PWM_FREQ          50      // Standard servo frequency 50Hz
#define MIN_PULSE_US            500     // Minimum pulse width for 0 degrees (microseconds)
#define MAX_PULSE_US            2500    // Maximum pulse width for 180 degrees (microseconds)

// =============================================================================
// GLOBAL OBJECTS AND VARIABLES
// =============================================================================

// Hardware Objects
MFRC522 rfidReader1(RFID1_SS_PIN, RFID1_RST_PIN);
MFRC522 rfidReader2(RFID2_SS_PIN, RFID2_RST_PIN);
HardwareSerial fpSerial(2);
Adafruit_Fingerprint fingerSensor = Adafruit_Fingerprint(&fpSerial);

// RFID Key Configuration
MFRC522::MIFARE_Key rfidKey;

// Task Handles
TaskHandle_t hRfidTask = NULL;
TaskHandle_t hFingerprintTask = NULL;
TaskHandle_t hMotionTask = NULL;
TaskHandle_t hFireTask = NULL;
TaskHandle_t hWiFiTask = NULL;

// Synchronization Objects
SemaphoreHandle_t serialMutex = NULL;
SemaphoreHandle_t spiMutex = NULL;
SemaphoreHandle_t servoMutex = NULL;

// Buzzer task handle
TaskHandle_t buzzerTaskHandle = NULL;

// Queue to send beep commands
QueueHandle_t buzzerQueue = NULL;

struct BuzzerCommand {
  int times;
  int duration;
  int delayBetween;
};


// WiFi State
bool wifiConnected = false;
unsigned long lastWiFiCheck = 0;

// Servo State
bool servoInitialized = false;

// RFID Reader State Structure
struct RfidReaderState {
    MFRC522* reader;
    const char* name;
    String lastDetectedUID;
    unsigned long lastUIDTime;
    byte buffer[RFID_BUFFER_SIZE];
    bool isActive;
    String currentHeldUID;          // UID of card currently being held
    unsigned long cardHeldStartTime; // When card was first detected
    bool secureRemovalTriggered;    // Flag to prevent multiple triggers
};

// System State Variables
struct SystemState {
    // RFID State (Multiple Readers)
    RfidReaderState rfidReaders[MAX_RFID_READERS];
    unsigned long lastRfidScan;
    
    // Fingerprint State  
    unsigned long lastFpScan;
    unsigned long lastFpDetection;
    bool fpSensorReady;
    
    // Motion State
    bool motionDetected;
    unsigned long lastMotionTime;

    // Fire State
    bool fireDetected;
    unsigned long lastFireTime;
} systemState;

// =============================================================================
// FUNCTION DECLARATIONS
// =============================================================================

// Task Functions
void taskRfidScanner(void* parameter);
void taskFingerprintScanner(void* parameter);  
void taskMotionDetector(void* parameter);
void taskFireDetector(void* parameter);
void taskWiFiManager(void* parameter);

// RFID Functions
void processRfidCard(RfidReaderState& reader, int readerIndex);
bool readRfidBlock(MFRC522* reader, int blockNumber, byte* buffer);
String extractUID(MFRC522* reader);
void initializeRfidReaders();

// Fingerprint Functions
void processFingerprintScan();
bool enrollFingerprint(uint8_t id);

// Access Control Functions
void handleEntryCardScan(const String& uid, int readerIndex);
void handleExitCardScan(const String& uid, int readerIndex);
void handleFireAlert();

// WiFi and API Functions
void initializeWiFi();
bool connectToWiFi();
bool verifyAccessWithAPI(const String& uid, const String& type, int readerIndex);
bool verifyFingerprintWithAPI(uint8_t fingerprintID, uint16_t confidence);
bool sendFireAlertToAPI();
bool sendMotionDetectionToAPI();
bool triggerSecureRemoval(const String& uid);

// Servo Control Functions
void initializeServo();
void unlockDoor();
void lockDoor();
void setServoAngle(int angle);

// Utility Functions
void initializeHardware();
void createSystemTasks();
void printSystemInfo();
void safePrint(const String& message);
void safePrintln(const String& message);

// =============================================================================
// MAIN SETUP FUNCTION
// =============================================================================

void setup() {
    // Initialize Serial Communication
    Serial.begin(9600);
    delay(1000);
    pinMode(BUZZER_PIN, OUTPUT);
    digitalWrite(BUZZER_PIN, LOW);
    buzzerQueue = xQueueCreate(5, sizeof(BuzzerCommand));
    xTaskCreatePinnedToCore(
      buzzerTask,
      "BuzzerTask",
      2048,
      NULL,
      1,
      &buzzerTaskHandle,
      1  // run on core 1 (so it doesn't block main tasks)
    );
    
    Serial.println(F("\n╔═══════════════════════════════════════╗"));
    Serial.println(F("║   ESP32 Multi-Sensor Security System    ║"));
    Serial.println(F("║   (RFID, FP, Motion, Fire)            ║"));
    Serial.println(F("╚═══════════════════════════════════════╝"));
    
    // Initialize system state
    memset(&systemState, 0, sizeof(systemState));
    
    // Initialize WiFi
    initializeWiFi();
    
    // Initialize hardware components
    initializeHardware();
    
    // Create system tasks
    createSystemTasks();
    
    // Print system information
    printSystemInfo();
    
    Serial.println(F("\nSystem Initialization Complete"));
    Serial.println(F("Multi-sensor monitoring active...\n"));

    // Create lock status polling task (non-blocking)
    xTaskCreatePinnedToCore(
      lockStatusTask,
      "LockStatusTask",
      4096,
      NULL,
      1,
      NULL,
      1);
}

// =============================================================================
// MAIN LOOP (Watchdog and System Monitor)
// =============================================================================

void loop() {
    // Main loop used for system monitoring and watchdog
    static unsigned long lastHeartbeat = 0;
    
    if (millis() - lastHeartbeat > 30000) { // Every 30 seconds
        lastHeartbeat = millis();
        
        safePrint(F("System Heartbeat - Free Heap: "));
        safePrint(String(ESP.getFreeHeap()));
        safePrintln(F(" bytes"));
        
        // Stack usage monitoring (helps detect stack overflow before crash)
        if (hRfidTask != NULL) {
            UBaseType_t rfidStack = uxTaskGetStackHighWaterMark(hRfidTask);
            safePrint(F("RFID Task Stack Free: "));
            safePrint(String(rfidStack * 4));  // Convert to bytes
            safePrintln(F(" bytes"));
        }
        
        if (hWiFiTask != NULL) {
            UBaseType_t wifiStack = uxTaskGetStackHighWaterMark(hWiFiTask);
            safePrint(F("WiFi Task Stack Free: "));
            safePrint(String(wifiStack * 4));
            safePrintln(F(" bytes"));
        }
        
        // Reader status check
        safePrint(F("RFID Readers Active: "));
        int activeReaders = 0;
        for (int i = 0; i < MAX_RFID_READERS; i++) {
            if (systemState.rfidReaders[i].isActive) activeReaders++;
        }
        safePrint(String(activeReaders));
        safePrint(F("/"));
        safePrintln(String(MAX_RFID_READERS));
        
        // WiFi status
        safePrint(F("WiFi Status: "));
        safePrintln(wifiConnected ? F("Connected") : F("Disconnected"));

        // Fire Status
        safePrint(F("Fire Status: "));
        safePrintln(systemState.fireDetected ? F("🚨 ALERT") : F("Clear"));
    }
    
    // Watchdog delay
    vTaskDelay(pdMS_TO_TICKS(1000));
}

// =============================================================================
// WIFI MANAGER TASK
// =============================================================================

void initializeWiFi() {
    Serial.println(F("Initializing WiFi..."));
    WiFi.mode(WIFI_STA);
    WiFi.disconnect();
    delay(100);
    
    connectToWiFi();
}

void beepBuzzer(int times, int duration = 100, int delayBetween = 120) {
  for (int i = 0; i < times; i++) {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(duration);
    digitalWrite(BUZZER_PIN, LOW);
    delay(delayBetween);
  }
}
void buzzerTask(void *parameter) {
  BuzzerCommand cmd;

  for (;;) {
    if (xQueueReceive(buzzerQueue, &cmd, portMAX_DELAY)) {
      for (int i = 0; i < cmd.times; i++) {
        digitalWrite(BUZZER_PIN, HIGH);
        vTaskDelay(pdMS_TO_TICKS(cmd.duration));
        digitalWrite(BUZZER_PIN, LOW);
        vTaskDelay(pdMS_TO_TICKS(cmd.delayBetween));
      }
    }
  }
}


bool connectToWiFi() {
    Serial.print(F("Connecting to WiFi: "));
    Serial.println(WIFI_SSID);
    
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    
    int attempts = 0;
    while (WiFi.status() != WL_CONNECTED && attempts < 20) {
        delay(500);
        Serial.print(".");
        attempts++;
    }
    
    if (WiFi.status() == WL_CONNECTED) {
        wifiConnected = true;
        Serial.println(F("\n✓ WiFi Connected"));
        Serial.print(F("IP Address: "));
        Serial.println(WiFi.localIP());
        return true;
    } else {
        wifiConnected = false;
        Serial.println(F("\n✗ WiFi Connection Failed"));
        return false;
    }
}

void taskWiFiManager(void* parameter) {
    Serial.println(F("WiFi Manager Task started"));
    
    while (true) {
        unsigned long currentTime = millis();
        
        // Check WiFi connection periodically
        if (currentTime - lastWiFiCheck >= WIFI_RECONNECT_INTERVAL) {
            lastWiFiCheck = currentTime;
            
            if (WiFi.status() != WL_CONNECTED) {
                wifiConnected = false;
                safePrintln(F("⚠ WiFi disconnected. Attempting reconnection..."));
                connectToWiFi();
            } else if (!wifiConnected) {
                wifiConnected = true;
                safePrintln(F("✓ WiFi reconnected"));
            }
        }
        
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

// =============================================================================
// API VERIFICATION FUNCTIONS
// =============================================================================

bool verifyAccessWithAPI(const String& uid, const String& type, int readerIndex) {
    if (!wifiConnected) {
        safePrintln(F("⚠ WiFi not connected. Using offline mode."));
        return false;
    }
    
    HTTPClient http;
    http.begin(API_ENDPOINT);
    http.setTimeout(API_TIMEOUT);
    http.addHeader("Content-Type", "application/json");
    
    // Add API key if configured
    if (strlen(API_KEY) > 0) {
        http.addHeader("Authorization", String("Bearer ") + API_KEY);
    }
    
    // Create JSON payload
    StaticJsonDocument<256> jsonDoc;
    jsonDoc["uid"] = uid;
    jsonDoc["type"] = type;  // "rfid"
    jsonDoc["reader_index"] = readerIndex;
    jsonDoc["reader_name"] = systemState.rfidReaders[readerIndex].name;
    jsonDoc["timestamp"] = millis();
    jsonDoc["device_id"] = WiFi.macAddress();
    
    String jsonPayload;
    serializeJson(jsonDoc, jsonPayload);
    
    safePrintln(F("📡 Sending verification request to API..."));
    
    // Send POST request
    int httpResponseCode = http.POST(jsonPayload);
    
    bool accessGranted = false;
    
    if (httpResponseCode > 0) {
        String response = http.getString();
        
        safePrint(F("✓ API Response ("));
        safePrint(String(httpResponseCode));
        safePrint(F("): "));
        safePrintln(response);
        
        // Parse JSON response
        StaticJsonDocument<512> responseDoc;
        DeserializationError error = deserializeJson(responseDoc, response);
        
        if (!error) {
            if (responseDoc.containsKey("access_granted")) {
                accessGranted = responseDoc["access_granted"].as<bool>();
            } else if (responseDoc.containsKey("authorized")) {
                accessGranted = responseDoc["authorized"].as<bool>();
            } else if (responseDoc.containsKey("success")) {
                accessGranted = responseDoc["success"].as<bool>();
            }
        } else {
            safePrintln(F("⚠ Failed to parse API response"));
        }
    } else {
        safePrintln(F(""));
        safePrintln(F("✗✗✗ API CONNECTION FAILED ✗✗✗"));
        safePrint(F("✗ HTTP Error Code: "));
        safePrintln(String(httpResponseCode));
        safePrint(F("✗ API Endpoint: "));
        safePrintln(API_ENDPOINT);
        safePrint(F("✗ WiFi Status: "));
        safePrintln(WiFi.status() == WL_CONNECTED ? F("Connected") : F("Disconnected"));
        safePrint(F("✗ ESP32 IP: "));
        safePrintln(WiFi.localIP().toString());
        
        // Error code meanings
        if (httpResponseCode == -1) {
            safePrintln(F("✗ Error -1: Connection failed - Server unreachable"));
            safePrintln(F("  → Check if Flask server is running"));
            safePrintln(F("  → Verify IP address is correct"));
            safePrintln(F("  → Ensure both devices on same network"));
        } else if (httpResponseCode == -11) {
            safePrintln(F("✗ Error -11: Timeout - Server not responding"));
        }
    }
    
    http.end();
    return accessGranted;
}

bool verifyFingerprintWithAPI(uint8_t fingerprintID, uint16_t confidence) {
    if (!wifiConnected) {
        safePrintln(F("⚠ WiFi not connected. Using offline mode."));
        return false;
    }
    
    HTTPClient http;
    http.begin(API_ENDPOINT);
    http.setTimeout(API_TIMEOUT);
    http.addHeader("Content-Type", "application/json");
    
    // Add API key if configured
    if (strlen(API_KEY) > 0) {
        http.addHeader("Authorization", String("Bearer ") + API_KEY);
    }
    
    // Create JSON payload
    StaticJsonDocument<256> jsonDoc;
    jsonDoc["fingerprint_id"] = fingerprintID;
    jsonDoc["confidence"] = confidence;
    jsonDoc["type"] = "fingerprint";
    jsonDoc["timestamp"] = millis();
    jsonDoc["device_id"] = WiFi.macAddress();
    
    String jsonPayload;
    serializeJson(jsonDoc, jsonPayload);
    
    safePrintln(F("📡 Sending fingerprint verification to API..."));
    
    // Send POST request
    int httpResponseCode = http.POST(jsonPayload);
    
    bool accessGranted = false;
    
    if (httpResponseCode > 0) {
        String response = http.getString();
        
        safePrint(F("✓ API Response ("));
        safePrint(String(httpResponseCode));
        safePrint(F("): "));
        safePrintln(response);
        
        // Parse JSON response
        StaticJsonDocument<512> responseDoc;
        DeserializationError error = deserializeJson(responseDoc, response);
        
        if (!error) {
            if (responseDoc.containsKey("access_granted")) {
                accessGranted = responseDoc["access_granted"].as<bool>();
            } else if (responseDoc.containsKey("authorized")) {
                accessGranted = responseDoc["authorized"].as<bool>();
            } else if (responseDoc.containsKey("success")) {
                accessGranted = responseDoc["success"].as<bool>();
            }
        } else {
            safePrintln(F("⚠ Failed to parse API response"));
        }
    } else {
        safePrintln(F(""));
        safePrintln(F("✗✗✗ API CONNECTION FAILED ✗✗✗"));
        safePrint(F("✗ HTTP Error Code: "));
        safePrintln(String(httpResponseCode));
        safePrint(F("✗ API Endpoint: "));
        safePrintln(API_ENDPOINT);
        safePrint(F("✗ WiFi Status: "));
        safePrintln(WiFi.status() == WL_CONNECTED ? F("Connected") : F("Disconnected"));
        safePrint(F("✗ ESP32 IP: "));
        safePrintln(WiFi.localIP().toString());
        
        // Error code meanings
        if (httpResponseCode == -1) {
            safePrintln(F("✗ Error -1: Connection failed - Server unreachable"));
            safePrintln(F("  → Check if Flask server is running"));
            safePrintln(F("  → Verify IP address is correct"));
            safePrintln(F("  → Ensure both devices on same network"));
        } else if (httpResponseCode == -11) {
            safePrintln(F("✗ Error -11: Timeout - Server not responding"));
        }
    }
    
    http.end();
    return accessGranted;
}

// API call to trigger fire evacuation protocol
bool triggerFireEvacuationAPI() {
    if (!wifiConnected) {
        safePrintln(F("⚠ Cannot trigger evacuation: WiFi not connected."));
        return false;
    }
    
    HTTPClient http;
    // Fire evacuation endpoint
    String evacuationEndpoint = "http://10.130.29.116:5000/api/emergency/fire_evacuation";
    http.begin(evacuationEndpoint);
    http.setTimeout(API_TIMEOUT);
    http.addHeader("Content-Type", "application/json");
    
    StaticJsonDocument<256> jsonDoc;
    jsonDoc["alert_type"] = "CRITICAL_FIRE";
    jsonDoc["message"] = "FIRE DETECTED - EVACUATION INITIATED";
    jsonDoc["timestamp"] = millis();
    jsonDoc["device_id"] = WiFi.macAddress();
    
    String jsonPayload;
    serializeJson(jsonDoc, jsonPayload);
    
    safePrintln(F("📡 Triggering FIRE EVACUATION PROTOCOL via API..."));
    
    int httpResponseCode = http.POST(jsonPayload);
    
    if (httpResponseCode == 200) {
        safePrintln(F("✓ Fire Evacuation Protocol Activated"));
        safePrintln(F("✓ All doors opened, occupancy reset"));
        http.end();
        return true;
    } else {
        safePrint(F("✗ Fire Evacuation API Failed. Error: "));
        safePrintln(String(httpResponseCode));
        http.end();
        return false;
    }
}

// Legacy function - kept for compatibility
bool sendFireAlertToAPI() {
    return triggerFireEvacuationAPI();
}

// =============================================================================
// SECURE REMOVAL API COMMUNICATION
// =============================================================================

bool triggerSecureRemoval(const String& uid) {
    if (!wifiConnected) {
        safePrintln(F("⚠ WiFi not connected. Cannot trigger secure removal."));
        return false;
    }
    
    HTTPClient http;
    http.begin(API_SECURE_REMOVAL);
    http.setTimeout(API_TIMEOUT);
    http.addHeader("Content-Type", "application/json");
    
    // Create JSON payload
    StaticJsonDocument<256> jsonDoc;
    jsonDoc["uid"] = uid;
    jsonDoc["device_id"] = WiFi.macAddress();
    jsonDoc["timestamp"] = millis();
    
    String jsonPayload;
    serializeJson(jsonDoc, jsonPayload);
    
    safePrintln(F(""));
    safePrintln(F("╔════════════════════════════════════════════╗"));
    safePrintln(F("║     🔒 SECURE REMOVAL INITIATED 🔒        ║"));
    safePrintln(F("╚════════════════════════════════════════════╝"));
    safePrintln(F("📡 Sending secure removal request to API..."));
    
    // Send POST request
    int httpResponseCode = http.POST(jsonPayload);
    
    bool success = false;
    
    if (httpResponseCode == 200) {
        String response = http.getString();
        
        safePrint(F("✓ API Response ("));
        safePrint(String(httpResponseCode));
        safePrint(F("): "));
        safePrintln(response);
        
        // Parse JSON response
        StaticJsonDocument<512> responseDoc;
        DeserializationError error = deserializeJson(responseDoc, response);
        
        if (!error && responseDoc.containsKey("success")) {
            success = responseDoc["success"].as<bool>();
            
            if (success) {
                safePrintln(F(""));
                safePrintln(F("✓✓✓ SECURE REMOVAL SUCCESSFUL ✓✓✓"));
                
                if (responseDoc.containsKey("name")) {
                    safePrint(F("✓ User: "));
                    safePrintln(responseDoc["name"].as<String>());
                }
                
                if (responseDoc.containsKey("room_freed")) {
                    safePrint(F("✓ Room freed: "));
                    safePrintln(String(responseDoc["room_freed"].as<int>()));
                    safePrintln(F("✓ Room is now available for new occupant"));
                }
                
                safePrintln(F("✓ Card deleted from system"));
                safePrintln(F("✓ User completely removed"));
                
                // Success beep: 5 short beeps
                BuzzerCommand removalBeep = {5, 100, 100};
                xQueueSend(buzzerQueue, &removalBeep, 0);
                
                // Unlock door one last time
                unlockDoor();
            } else {
                safePrintln(F("✗ Secure removal failed - Check API response"));
            }
        }
    } else {
        safePrintln(F(""));
        safePrintln(F("✗✗✗ SECURE REMOVAL API FAILED ✗✗✗"));
        safePrint(F("✗ HTTP Error Code: "));
        safePrintln(String(httpResponseCode));
        
        // Error beep: 3 long beeps
        BuzzerCommand errorBeep = {3, 300, 200};
        xQueueSend(buzzerQueue, &errorBeep, 0);
    }
    
    http.end();
    return success;
}

// =============================================================================
// MOTION DETECTION API COMMUNICATION
// =============================================================================

bool sendMotionDetectionToAPI() {
    if (!wifiConnected) {
        safePrintln(F("⚠ WiFi not connected. Cannot send motion data."));
        return false;
    }
    
    HTTPClient http;
    String motionEndpoint = "http://10.130.29.116:5000/api/motion_detected";
    http.begin(motionEndpoint);
    http.setTimeout(API_TIMEOUT);
    http.addHeader("Content-Type", "application/json");
    
    // Create JSON payload
    StaticJsonDocument<256> jsonDoc;
    jsonDoc["device_id"] = WiFi.macAddress();
    jsonDoc["room_id"] = "room_1";  // Modify this based on your room configuration
    jsonDoc["motion_detected"] = true;
    jsonDoc["timestamp"] = millis();
    jsonDoc["sensor_type"] = "PIR_HC-SR501";
    
    String jsonPayload;
    serializeJson(jsonDoc, jsonPayload);
    
    safePrintln(F("📡 Sending motion detection to API..."));
    
    // Send POST request
    int httpResponseCode = http.POST(jsonPayload);
    
    bool success = false;
    
    if (httpResponseCode > 0) {
        String response = http.getString();
        
        safePrint(F("✓ Motion API Response ("));
        safePrint(String(httpResponseCode));
        safePrint(F("): "));
        safePrintln(response);
        
        // Parse JSON response
        StaticJsonDocument<512> responseDoc;
        DeserializationError error = deserializeJson(responseDoc, response);
        
        if (!error) {
            if (responseDoc.containsKey("success")) {
                success = responseDoc["success"].as<bool>();
            } else {
                success = (httpResponseCode == 200);
            }
        } else {
            success = (httpResponseCode == 200);
        }
    } else {
        safePrint(F("⚠ Motion API Request Failed. Error: "));
        safePrintln(String(httpResponseCode));
    }
    
    http.end();
    return success;
}

// =============================================================================
// SERVO MOTOR INITIALIZATION AND CONTROL (ESP32 Core 3.0+ Compatible)
// =============================================================================

void initializeServo() {
    Serial.println(F("Initializing servo motor with LEDC..."));
    
    // ESP32 Core 3.0+ uses ledcAttach() which combines setup and pin attachment
    // Returns the frequency that was actually set (or 0 on failure)
    int actualFreq = ledcAttach(SERVO_PIN, SERVO_PWM_FREQ, 10); // 10-bit resolution
    
    if (!actualFreq) {
        Serial.println(F("✗ Servo initialization failed!"));
        servoInitialized = false;
        return;
    }
    
    // Set to locked position initially
    lockDoor();
    
    servoInitialized = true;
    Serial.println(F("✓ Servo motor initialized (Locked position)"));
}

void setServoAngle(int angle) {
    if (!servoInitialized) {
        return;
    }
    
    // Constrain angle to valid range
    angle = constrain(angle, 0, 180);
    
    // Map angle (0-180) to pulse width (500-2500 microseconds)
    long pulseWidth = map(angle, 0, 180, MIN_PULSE_US, MAX_PULSE_US);
    
    // Calculate duty cycle percentage (0.0 to 100.0)
    // Period = 1/50Hz = 20ms = 20,000 microseconds
    const long periodUs = 1000000 / SERVO_PWM_FREQ; // 20,000 us
    double dutyCyclePercent = (pulseWidth * 1024) / periodUs;
    
    // Write the duty cycle (ESP32 Core 3.0+ accepts percentage 0-100)
    ledcWrite(SERVO_PIN, dutyCyclePercent);
}

// --------------------- Lock status polling task ---------------------
// Polls LOCK_STATUS_URL; if it returns "true" or "1" the door will be unlocked.
// Uses a simple edge-detect to avoid repeatedly triggering unlock while the endpoint stays true.
void lockStatusTask(void *pvParameters) {
    HTTPClient http;
    bool lastState = false;
    for (;;) {
        if (WiFi.status() == WL_CONNECTED) {
            http.begin(LOCK_STATUS_URL);
            int httpCode = http.GET();
            if (httpCode == 200) {
                String payload = http.getString();
                payload.trim();
                StaticJsonDocument<256> doc;
                DeserializationError error = deserializeJson(doc, payload);

                safePrintln(doc.as<String>());
                if(error){
                  safePrintln("Failed to parse JSON");
                } else {
                  bool current = (doc["status"].as<String>() == "true" || doc["status"].as<String>() == "1");
                  // Trigger only on rising edge
                  if (current && !lastState) {
                      safePrintln(F("🛰️ lock_status == true -> unlocking door"));
                      unlockDoor();
                  }
                  lastState = current;
                }      
            } else {
                // optionally print non-200 codes for debugging
                safePrint("lockStatusTask HTTP code: ");
                safePrintln(String(httpCode));
            }
            http.end();
        } else {
            safePrintln(F("lockStatusTask: WiFi not connected"));
        }
        vTaskDelay(pdMS_TO_TICKS(LOCK_POLL_INTERVAL_MS));
    }
    // never reached
    vTaskDelete(NULL);
}

void unlockDoor() {
    if (!servoInitialized) {
        safePrintln(F("⚠ Servo not initialized"));
        return;
    }
    
    if (xSemaphoreTake(servoMutex, pdMS_TO_TICKS(100)) == pdTRUE) {
        safePrintln(F("🔓 UNLOCKING DOOR..."));
    
        setServoAngle(SERVO_UNLOCKED_ANGLE);
        
        safePrintln(F("✓ Door UNLOCKED"));
        
        // Hold the unlocked position
        vTaskDelay(pdMS_TO_TICKS(SERVO_HOLD_TIME));
        
        // Lock door BEFORE releasing mutex (avoid nested locking)
        safePrintln(F("🔒 LOCKING DOOR..."));
        setServoAngle(SERVO_LOCKED_ANGLE);
        safePrintln(F("✓ Door LOCKED"));
        
        xSemaphoreGive(servoMutex);
    }
}

void lockDoor() {
    if (!servoInitialized) {
        return;
    }
    
    if (xSemaphoreTake(servoMutex, pdMS_TO_TICKS(100)) == pdTRUE) {
        safePrintln(F("🔒 LOCKING DOOR..."));
        
        setServoAngle(0);
        
        safePrintln(F("✓ Door LOCKED"));
        
        xSemaphoreGive(servoMutex);
    }
}


// =============================================================================
// HARDWARE INITIALIZATION
// =============================================================================

void initializeHardware() {
    Serial.println(F("Initializing hardware components..."));
    
    // Initialize SPI Bus
    SPI.begin();
    Serial.println(F("SPI bus initialized"));
    
    // Initialize RFID Readers
    initializeRfidReaders();
    
    // Initialize Motion Sensor
    pinMode(MOTION_PIN, INPUT_PULLDOWN);
    Serial.println(F("Motion sensor initialized with pull down"));

    // Initialize Fire Sensor
    pinMode(FIRE_PIN, INPUT_PULLUP); // Use PULLUP as most flame sensors output LOW on detection
    Serial.println(F("Fire sensor initialized with pull up on GPIO 32"));
    
    // Initialize Servo Motor
    initializeServo();
    
    // Initialize Fingerprint Sensor
    fpSerial.begin(57600, SERIAL_8N1, FP_RX_PIN, FP_TX_PIN);
    
    if (fingerSensor.verifyPassword()) {
        systemState.fpSensorReady = true;
        Serial.println(F("AS608 fingerprint sensor initialized"));
    } else {
        systemState.fpSensorReady = false;
        Serial.println(F("Fingerprint sensor initialization failed"));
    }
    
    // Create Synchronization Objects
    serialMutex = xSemaphoreCreateMutex();
    spiMutex = xSemaphoreCreateMutex();
    servoMutex = xSemaphoreCreateMutex();
    
    if (serialMutex == NULL || spiMutex == NULL || servoMutex == NULL) {
        Serial.println(F("Failed to create synchronization objects"));
        ESP.restart();
    }
    
    Serial.println(F("Synchronization objects created"));
}

void initializeRfidReaders() {
    // Configure RFID Reader 1 (Entry Scanner)
    systemState.rfidReaders[0].reader = &rfidReader1;
    systemState.rfidReaders[0].name = "Entry Scanner";
    systemState.rfidReaders[0].lastDetectedUID = "";
    systemState.rfidReaders[0].lastUIDTime = 0;
    systemState.rfidReaders[0].isActive = false;
    systemState.rfidReaders[0].currentHeldUID = "";
    systemState.rfidReaders[0].cardHeldStartTime = 0;
    systemState.rfidReaders[0].secureRemovalTriggered = false;
    
    // Configure RFID Reader 2 (Exit Scanner)
    systemState.rfidReaders[1].reader = &rfidReader2;
    systemState.rfidReaders[1].name = "Exit Scanner";
    systemState.rfidReaders[1].lastDetectedUID = "";
    systemState.rfidReaders[1].lastUIDTime = 0;
    systemState.rfidReaders[1].isActive = false;
    systemState.rfidReaders[1].currentHeldUID = "";
    systemState.rfidReaders[1].cardHeldStartTime = 0;
    systemState.rfidReaders[1].secureRemovalTriggered = false;
    
    // Initialize RFID Key (Default MIFARE key)
    for (byte i = 0; i < 6; i++) {
        rfidKey.keyByte[i] = 0xFF;
    }
    
    // Initialize each RFID reader
    for (int i = 0; i < MAX_RFID_READERS; i++) {
        systemState.rfidReaders[i].reader->PCD_Init();
        
        byte version = systemState.rfidReaders[i].reader->PCD_ReadRegister(MFRC522::VersionReg);
        if (version == 0x00 || version == 0xFF) {
            Serial.print(F("⚠ "));
            Serial.print(systemState.rfidReaders[i].name);
            Serial.println(F(" initialization failed"));
            systemState.rfidReaders[i].isActive = false;
        } else {
            Serial.print(F("✓ "));
            Serial.print(systemState.rfidReaders[i].name);
            Serial.print(F(" initialized (v0x"));
            Serial.print(version, HEX);
            Serial.println(F(")"));
            systemState.rfidReaders[i].isActive = true;
        }
    }
}

// =============================================================================
// TASK CREATION
// =============================================================================

void createSystemTasks() {
    Serial.println(F("🚀 Creating system tasks..."));

    // Create Critical Fire Task (Highest Priority)
    BaseType_t result4 = xTaskCreatePinnedToCore(
        taskFireDetector,
        "Fire_Detector",
        FIRE_TASK_STACK,
        NULL,
        FIRE_TASK_PRIORITY, // CRITICAL PRIORITY
        &hFireTask,
        1  // Core 1
    );
    
    // Create WiFi Manager Task
    BaseType_t result0 = xTaskCreatePinnedToCore(
        taskWiFiManager,
        "WiFi_Manager",
        WIFI_TASK_STACK,
        NULL,
        WIFI_TASK_PRIORITY,
        &hWiFiTask,
        1  // Core 1
    );
    
    // Create Fingerprint Task
    BaseType_t result1 = xTaskCreatePinnedToCore(
        taskFingerprintScanner,
        "FP_Scanner",
        FP_TASK_STACK,
        NULL,
        FP_TASK_PRIORITY,
        &hFingerprintTask,
        0  // Core 0
    );
    
    // Create RFID Task
    BaseType_t result2 = xTaskCreatePinnedToCore(
        taskRfidScanner,
        "RFID_Scanner", 
        RFID_TASK_STACK,
        NULL,
        RFID_TASK_PRIORITY,
        &hRfidTask,
        0  // Core 0
    );
    
    // Create Motion Task
    BaseType_t result3 = xTaskCreatePinnedToCore(
        taskMotionDetector,
        "Motion_Detector",
        MOTION_TASK_STACK, 
        NULL,
        MOTION_TASK_PRIORITY,
        &hMotionTask,
        1  // Core 1
    );
    
    if (result0 != pdPASS || result1 != pdPASS || result2 != pdPASS || result3 != pdPASS || result4 != pdPASS) {
        Serial.println(F("❌ Failed to create system tasks"));
        ESP.restart();
    }
    
    Serial.println(F("✅ All system tasks created successfully"));
}

// =============================================================================
// RFID SCANNER TASK 
// =============================================================================

void taskRfidScanner(void* parameter) {
    Serial.println(F("RFID Scanner Task started on Core 0"));
    
    while (true) {
        unsigned long currentTime = millis();
        
        if (currentTime - systemState.lastRfidScan >= RFID_SCAN_INTERVAL) {
            systemState.lastRfidScan = currentTime;
            
            if (xSemaphoreTake(spiMutex, pdMS_TO_TICKS(10)) == pdTRUE) {
                for (int i = 0; i < MAX_RFID_READERS; i++) {
                    if (systemState.rfidReaders[i].isActive) {
                        processRfidCard(systemState.rfidReaders[i], i);
                    }
                }
                xSemaphoreGive(spiMutex);
            }
        }
        
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}

void processRfidCard(RfidReaderState& reader, int readerIndex) {
    // Safety check: ensure reader is valid
    if (reader.reader == NULL || !reader.isActive) {
        return;
    }
    
    unsigned long currentTime = millis();
    
    // Check if card is present
    if (!reader.reader->PICC_IsNewCardPresent() || !reader.reader->PICC_ReadCardSerial()) {
        // No card detected - reset hold tracking
        if (reader.currentHeldUID != "") {
            reader.currentHeldUID = "";
            reader.cardHeldStartTime = 0;
            reader.secureRemovalTriggered = false;
        }
        return;
    }
    
    String currentUID = extractUID(reader.reader);
    
    // Check if this is a new card being held
    if (reader.currentHeldUID == "") {
        // Card just placed on reader
        reader.currentHeldUID = currentUID;
        reader.cardHeldStartTime = currentTime;
        reader.secureRemovalTriggered = false;
        
        safePrintln(F(""));
        safePrintln(F("╔═══════════════════════════════════════════╗"));
        safePrint(F("║ RFID CARD DETECTED - "));
        safePrintln(String(reader.name));
        safePrint(F("║ Reader Index: "));
        safePrintln(String(readerIndex));
        safePrint(F("║ UID: "));
        safePrintln(currentUID);
        safePrintln(F("║ HOLD FOR 3 SECONDS TO TRIGGER SECURE REMOVAL"));
        safePrintln(F("╚═══════════════════════════════════════════╝"));
    }
    
    // Check if card has been held long enough for secure removal
    if (reader.currentHeldUID == currentUID && !reader.secureRemovalTriggered) {
        unsigned long holdDuration = currentTime - reader.cardHeldStartTime;
        
        if (holdDuration >= SECURE_REMOVAL_HOLD_TIME) {
            // Card held for 3+ seconds - trigger secure removal
            reader.secureRemovalTriggered = true;
            
            safePrintln(F(""));
            safePrintln(F("⚠⚠⚠ CARD HELD FOR 3 SECONDS ⚠⚠⚠"));
            safePrintln(F("⚠ TRIGGERING SECURE REMOVAL PROTOCOL"));
            
            bool removalSuccess = triggerSecureRemoval(currentUID);
            
            if (removalSuccess) {
                safePrintln(F("═══════════════════════════════════════════════"));
            }
            
            // Reset tracking
            reader.currentHeldUID = "";
            reader.lastDetectedUID = currentUID;
            reader.lastUIDTime = currentTime;
            
            reader.reader->PICC_HaltA();
            reader.reader->PCD_StopCrypto1();
            return;
        }
    }
    
    // Normal card scan (less than 3 seconds, or different card)
    if (reader.currentHeldUID == currentUID) {
        unsigned long holdDuration = currentTime - reader.cardHeldStartTime;
        
        // If card is held less than 3 seconds, process as normal scan
        if (holdDuration < SECURE_REMOVAL_HOLD_TIME) {
            
            // Check for duplicate scan prevention
            if (currentUID == reader.lastDetectedUID && 
                (currentTime - reader.lastUIDTime) < RFID_IGNORE_TIME) {
                reader.reader->PICC_HaltA();
                reader.reader->PCD_StopCrypto1();
                return;
            }
            
            reader.lastDetectedUID = currentUID;
            reader.lastUIDTime = currentTime;
            
            safePrintln(F(""));
            safePrint(F("║ Type: "));
            safePrintln(readerIndex == 0 ? F("ENTRY SCAN") : F("EXIT SCAN"));
            
            if (readerIndex == 0) {
                handleEntryCardScan(currentUID, readerIndex);
            } else if (readerIndex == 1) {
                handleExitCardScan(currentUID, readerIndex);
            } else {
                safePrintln(F("⚠ WARNING: Unknown reader index!"));
            }
            
            // Reset hold tracking after processing
            reader.currentHeldUID = "";
        }
    }
    
    reader.reader->PICC_HaltA();
    reader.reader->PCD_StopCrypto1();
}

bool readRfidBlock(MFRC522* reader, int blockNumber, byte* buffer) {
    byte bufferSize = RFID_BUFFER_SIZE;
    
    MFRC522::StatusCode authStatus = reader->PCD_Authenticate(
        MFRC522::PICC_CMD_MF_AUTH_KEY_A,
        blockNumber,
        &rfidKey,
        &(reader->uid)
    );
    
    if (authStatus != MFRC522::STATUS_OK) {
        return false;
    }
    
    MFRC522::StatusCode readStatus = reader->MIFARE_Read(blockNumber, buffer, &bufferSize);
    return (readStatus == MFRC522::STATUS_OK);
}

String extractUID(MFRC522* reader) {
    String uid = "";
    for (byte i = 0; i < reader->uid.size; i++) {
        if (reader->uid.uidByte[i] < 0x10) {
            uid += "0";
        }
        uid += String(reader->uid.uidByte[i], HEX);
        if (i < reader->uid.size - 1) {
            uid += " ";
        }
    }
    uid.toUpperCase();
    return uid;
}

// =============================================================================
// ACCESS CONTROL FUNCTIONS
// =============================================================================

void handleEntryCardScan(const String& uid, int readerIndex) {
    safePrintln(F(""));
    safePrintln(F("🚪 ═══════════ ENTRY PROCESS INITIATED ═══════════"));
    safePrintln(F("🔍 VERIFYING ENTRY ACCESS..."));
    safePrint(F("📍 Entry Scanner (Reader "));
    safePrint(String(readerIndex));
    safePrintln(F(")"));
    safePrint(F("🆔 Card UID: "));
    safePrintln(uid);
    
    bool accessGranted = verifyAccessWithAPI(uid, "rfid", readerIndex);
    
    if (accessGranted) {
        safePrintln(F(""));
        safePrintln(F("✓✓✓ ENTRY AUTHORIZED ✓✓✓"));
        safePrintln(F("✓ User checked in successfully"));
        safePrintln(F("✓ Occupancy incremented"));
        safePrintln(F("✓ Opening entry door..."));
        // Success beep: 2 short beeps for entry
        BuzzerCommand successBeep = {2, 100, 100};
        xQueueSend(buzzerQueue, &successBeep, 0);
        unlockDoor();
        safePrintln(F("═══════════════════════════════════════════════"));
    } else {
        safePrintln(F(""));
        safePrintln(F("✗✗✗ ENTRY DENIED ✗✗✗"));
        safePrintln(F("✗ Card not recognized or not authorized"));
        safePrintln(F("✗ Please contact administration"));
        // Denied beep: 1 long beep
        BuzzerCommand deniedBeep = {1, 500, 0};
        xQueueSend(buzzerQueue, &deniedBeep, 0);
        safePrintln(F("═══════════════════════════════════════════════"));
    }
}

void handleExitCardScan(const String& uid, int readerIndex) {
    safePrintln(F(""));
    safePrintln(F("🚪 ═══════════ EXIT PROCESS INITIATED ═══════════"));
    safePrintln(F("🔍 VERIFYING EXIT ACCESS..."));
    safePrint(F("📍 Exit Scanner (Reader "));
    safePrint(String(readerIndex));
    safePrintln(F(")"));
    safePrint(F("🆔 Card UID: "));
    safePrintln(uid);
    
    bool accessGranted = verifyAccessWithAPI(uid, "rfid", readerIndex);
    
    if (accessGranted) {
        safePrintln(F(""));
        safePrintln(F("✓✓✓ EXIT AUTHORIZED ✓✓✓"));
        safePrintln(F("✓ User checked out successfully"));
        safePrintln(F("✓ Occupancy decremented"));
        safePrintln(F("✓ Opening exit door..."));
        // Success beep: 3 short beeps for exit (different from entry)
        BuzzerCommand successBeep = {3, 100, 100};
        xQueueSend(buzzerQueue, &successBeep, 0);
        unlockDoor();
        safePrintln(F("═══════════════════════════════════════════════"));
    } else {
        safePrintln(F(""));
        safePrintln(F("✗✗✗ EXIT DENIED ✗✗✗"));
        safePrintln(F("✗ Card not recognized or not authorized"));
        safePrintln(F("✗ Please contact administration"));
        // Denied beep: 1 long beep
        BuzzerCommand deniedBeep = {1, 500, 0};
        xQueueSend(buzzerQueue, &deniedBeep, 0);
        safePrintln(F("═══════════════════════════════════════════════"));
    }
}

// Fire Alert Handler
void handleFireAlert() {
    safePrintln(F("\n🔥🔥🔥🔥 CRITICAL FIRE ALERT! 🔥🔥🔥🔥"));
    safePrint(F("Timestamp: "));
    safePrintln(String(millis()));
    
    // Sound the alarm continuously (10 long beeps)
    BuzzerCommand fireAlert = {10, 300, 200};
    xQueueSend(buzzerQueue, &fireAlert, portMAX_DELAY);
    
    // IMMEDIATELY UNLOCK LOCAL DOOR
    safePrintln(F("🚪 UNLOCKING LOCAL DOOR IMMEDIATELY..."));
    unlockDoor();
    delay(500); // Ensure door has time to unlock
    
    // TRIGGER FIRE EVACUATION PROTOCOL
    safePrintln(F("🚨 INITIATING EMERGENCY EVACUATION PROTOCOL..."));
    
    // Call API to open ALL doors and reset ALL room occupancy
    bool apiSuccess = triggerFireEvacuationAPI();
    
    if (apiSuccess) {
        safePrintln(F(""));
        safePrintln(F("✓ EVACUATION PROTOCOL ACTIVATED"));
        safePrintln(F("✓ ALL DOORS OPENED"));
        safePrintln(F("✓ ALL OCCUPANCY RESET"));
        safePrintln(F("✓ System assumes full building evacuation"));
        safePrintln(F(""));
    } else {
        // If API fails, at least local door is already open
        safePrintln(F("⚠ API failed - But local door is OPEN"));
        safePrintln(F("⚠ Only this door opened, other doors may still be locked"));
    }
    
    safePrintln(F("🔥 FIRE EMERGENCY - EVACUATE IMMEDIATELY! 🔥"));
    safePrintln(F("🚪 All doors remain open for evacuation"));
    
    // Note: Doors remain open until manually reset after evacuation
}


// =============================================================================
// FINGERPRINT SCANNER TASK  
// =============================================================================

void taskFingerprintScanner(void* parameter) {
    Serial.println(F("Fingerprint Scanner Task started on Core 0"));
    
    if (!systemState.fpSensorReady) {
        Serial.println(F("Fingerprint sensor not ready - suspending task"));
        vTaskSuspend(NULL);
    }
    
    while (true) {
        unsigned long currentTime = millis();
        
        if (currentTime - systemState.lastFpScan >= FP_SCAN_INTERVAL) {
            systemState.lastFpScan = currentTime;
            
            if ((currentTime - systemState.lastFpDetection) > FP_IGNORE_TIME) {
                processFingerprintScan();
            }
        }
        
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

void processFingerprintScan() {
    uint8_t result = fingerSensor.getImage();
    
    if (result != FINGERPRINT_OK) {
        return; 
    }
    
    result = fingerSensor.image2Tz();
    if (result != FINGERPRINT_OK) {
        return;
    }
    
    result = fingerSensor.fingerFastSearch();
    systemState.lastFpDetection = millis();
    
    if (result == FINGERPRINT_OK) {
        safePrintln(F("\nFINGERPRINT MATCH"));
        
        //bool accessGranted = verifyFingerprintWithAPI(fingerSensor.fingerID, fingerSensor.confidence);
        
        //if (accessGranted) {
        safePrintln(F("✓ Biometric access granted"));
        // Success beep: 3 short beeps for fingerprint
        BuzzerCommand successBeep = {3, 80, 80};
        xQueueSend(buzzerQueue, &successBeep, 0);
        unlockDoor();
        // } else {
        //     safePrintln(F("✗ Biometric access denied"));
        // }
        
    } else if (result == FINGERPRINT_NOTFOUND) {
      // Fingerprint not recognized beep
      BuzzerCommand notFoundBeep = {1, 300, 0};
      xQueueSend(buzzerQueue, &notFoundBeep, 0);
      enrollFingerprint(0);
      //safePrintln(F("⚠ Fingerprint not recognized"));
    }
}


// =============================================================================
// MOTION DETECTOR TASK
// =============================================================================

void taskMotionDetector(void* parameter) {
    Serial.println(F("Motion Detector Task started on Core 1"));
    
    bool previousState = false;
    int stableReadings = 0;
    
    while (true) {
        bool currentState = digitalRead(MOTION_PIN);
        unsigned long currentTime = millis();
        
        if (currentState == HIGH) {
            stableReadings++;
            
            if (stableReadings >= STABLE_READINGS_REQ && 
                !previousState && 
                (currentTime - systemState.lastMotionTime) > MOTION_DEBOUNCE_TIME) {
                
                systemState.motionDetected = true;
                systemState.lastMotionTime = currentTime;
                previousState = true;
                
                safePrintln(F(""));
                safePrintln(F("═══════════════════════════════════════"));
                safePrintln(F("🚶 MOTION DETECTED - PRESENCE CONFIRMED!"));
                safePrintln(F("═══════════════════════════════════════"));
                
                // Send motion detection to API for real-time monitoring
                bool apiSuccess = sendMotionDetectionToAPI();
                
                if (apiSuccess) {
                    safePrintln(F("✓ Presence data sent to monitoring system"));
                    safePrintln(F("✓ Room status updated: OCCUPIED"));
                } else {
                    safePrintln(F("⚠ Failed to send presence data to API"));
                }
                
                vTaskDelay(pdMS_TO_TICKS(500));
                systemState.motionDetected = false;
                
                // Motion detected - ensure door is locked for security
                lockDoor();
            }
        } else {
            stableReadings = 0;
            previousState = false;
        }
        
        vTaskDelay(pdMS_TO_TICKS(MOTION_CHECK_INTERVAL));
    }
}


// =============================================================================
// FIRE DETECTOR TASK
// =============================================================================

void taskFireDetector(void* parameter) {
    Serial.println(F("Fire Detector Task started on Core 1 (CRITICAL)"));
    
    while (true) {
        unsigned long currentTime = millis();
        // A common digital flame sensor outputs LOW when flame is detected.
        bool isFlameDetected = (digitalRead(FIRE_PIN) == LOW);
        
        if (isFlameDetected) {
            if (!systemState.fireDetected || 
                (currentTime - systemState.lastFireTime) > FIRE_DEBOUNCE_TIME) {
                
                systemState.fireDetected = true;
                systemState.lastFireTime = currentTime;
                
                // Immediately handle the critical alert
                handleFireAlert();
                
            }
        } else {
            // After a debounce period, we can reset the state if needed, 
            // but the system stays on high alert until manually cleared or confirmed safe.
            // For now, only alert on the first detection.
        }
        
        vTaskDelay(pdMS_TO_TICKS(FIRE_CHECK_INTERVAL));
    }
}


// =============================================================================
// UTILITY FUNCTIONS
// =============================================================================

void printSystemInfo() {
    Serial.println(F("\nSYSTEM INFORMATION"));
    Serial.println(F("═══════════════════════"));
    Serial.print(F("CPU Frequency: ")); Serial.print(ESP.getCpuFreqMHz()); Serial.println(F(" MHz"));
    Serial.print(F("Free Heap: ")); Serial.print(ESP.getFreeHeap()); Serial.println(F(" bytes"));
    Serial.println(F("═══════════════════════"));
    
    Serial.println(F("\nACTIVE COMPONENTS"));
    Serial.println(F("═══════════════════"));
    
    // RFID Reader Status
    for (int i = 0; i < MAX_RFID_READERS; i++) {
        Serial.print(systemState.rfidReaders[i].isActive ? F("✓ ") : F("✗ "));
        Serial.print(systemState.rfidReaders[i].name);
        Serial.println(F(" (MFRC522)"));
    }
    
    // Fingerprint Sensor Status
    Serial.print(systemState.fpSensorReady ? F("✓ ") : F("✗ "));
    Serial.println(F("Fingerprint Sensor (AS608)"));
    
    // Other Sensor Status
    Serial.println(F("✓ Motion Detector (HC-SR501)"));
    Serial.println(F("✓ Fire Detector (GPIO 32)"));

    Serial.print(wifiConnected ? F("✓ ") : F("✗ "));
    Serial.println(F("WiFi Connection"));
    
    Serial.println(F("═══════════════════"));
}

void safePrint(const String& message) {
    if (xSemaphoreTake(serialMutex, pdMS_TO_TICKS(100)) == pdTRUE) {
        Serial.print(message);
        xSemaphoreGive(serialMutex);
    }
}

void safePrintln(const String& message) {
    if (xSemaphoreTake(serialMutex, pdMS_TO_TICKS(100)) == pdTRUE) {
        Serial.println(message);
        xSemaphoreGive(serialMutex);
    }
}

// =============================================================================
// FINGERPRINT ENROLLMENT FUNCTION (Optional)
// =============================================================================

bool enrollFingerprint(uint8_t id) {
    if (!systemState.fpSensorReady) {
        Serial.println(F("Fingerprint sensor not ready"));
        return false;
    }
    
    Serial.print(F("Enrolling ID #")); Serial.println(id);
    Serial.println(F("Place finger on sensor..."));
    
    // First image capture
    while (fingerSensor.getImage() != FINGERPRINT_OK) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    
    if (fingerSensor.image2Tz(1) != FINGERPRINT_OK) {
        Serial.println(F("Failed to convert first image"));
        return false;
    }
    
    Serial.println(F("Remove finger..."));
    vTaskDelay(pdMS_TO_TICKS(2000));
    
    Serial.println(F("Place same finger again..."));
    while (fingerSensor.getImage() != FINGERPRINT_OK) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    
    if (fingerSensor.image2Tz(2) != FINGERPRINT_OK) {
        Serial.println(F("Failed to convert second image"));
        return false;
    }
    
    if (fingerSensor.createModel() != FINGERPRINT_OK) {
        Serial.println(F("Failed to create model"));
        return false;
    }
    
    if (fingerSensor.storeModel(id) == FINGERPRINT_OK) {
        Serial.print(F("Fingerprint enrolled as ID #")); Serial.println(id);
        return true;
    }
    
    Serial.println(F("Failed to store model"));
    return false;
}