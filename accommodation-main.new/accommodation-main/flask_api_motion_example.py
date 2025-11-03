"""
Flask API for ESP32 Accommodation Monitoring System
Handles: Motion Detection, Entry/Exit, and Room Status

Author: Auto-generated for ESP32 Integration
Date: 2025
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
import json

app = Flask(__name__)
CORS(app)  # Enable CORS for dashboard access

# In-memory storage (replace with database in production)
room_motion_status = {}
access_logs = []
room_occupancy = {}
room_status = {}

# =============================================================================
# MOTION DETECTION ENDPOINT
# =============================================================================

@app.route('/api/motion_detected', methods=['POST'])
def motion_detected():
    """
    Receives PIR motion detection events from ESP32
    
    Expected JSON payload:
    {
        "device_id": "AA:BB:CC:DD:EE:FF",
        "room_id": "room_1",
        "motion_detected": true,
        "timestamp": 123456,
        "sensor_type": "PIR_HC-SR501"
    }
    """
    try:
        data = request.get_json()
        
        # Extract data
        device_id = data.get('device_id')
        room_id = data.get('room_id', 'room_1')
        motion = data.get('motion_detected', False)
        sensor_type = data.get('sensor_type', 'PIR')
        esp32_timestamp = data.get('timestamp', 0)
        
        # Current server time
        current_time = datetime.now()
        
        # Update room motion status
        room_motion_status[room_id] = {
            'motion_detected': motion,
            'last_motion_time': current_time.isoformat(),
            'device_id': device_id,
            'sensor_type': sensor_type,
            'esp32_timestamp': esp32_timestamp,
            'status': 'OCCUPIED',
            'updated_at': current_time.isoformat()
        }
        
        # Log the event
        print(f"🚶 [{current_time.strftime('%H:%M:%S')}] Motion detected in {room_id}")
        print(f"   Device: {device_id}")
        print(f"   Sensor: {sensor_type}")
        
        # TODO: Save to database
        # motion_event = MotionEvent(
        #     room_id=room_id,
        #     device_id=device_id,
        #     detected_at=current_time
        # )
        # db.session.add(motion_event)
        # db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Motion recorded successfully',
            'room_id': room_id,
            'room_status': 'OCCUPIED',
            'timestamp': current_time.isoformat()
        }), 200
        
    except Exception as e:
        print(f"❌ Error processing motion: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# ROOM STATUS ENDPOINT (For Dashboard)
# =============================================================================

@app.route('/api/room/<room_id>/status', methods=['GET'])
def get_room_status(room_id):
    """
    Get current room occupancy status
    Used by dashboard to check presence
    
    Returns motion-based presence if available,
    otherwise returns occupancy count
    """
    response_data = {
        'room_id': room_id,
        'timestamp': datetime.now().isoformat()
    }
    
    # Get occupancy from entry/exit tracking
    occupancy_count = room_occupancy.get(room_id, 0)
    
    # Check if we have room status data
    if room_id in room_status:
        status_data = room_status[room_id]
        response_data.update({
            'status': status_data['status'],
            'occupancy': status_data['occupancy'],
            'occupancy_count': status_data['occupancy'],
            'last_update': status_data['last_update']
        })
    else:
        response_data.update({
            'status': 'OCCUPIED' if occupancy_count > 0 else 'VACANT',
            'occupancy': occupancy_count,
            'occupancy_count': occupancy_count,
            'last_update': None
        })
    
    # Check motion-based presence (if available)
    if room_id in room_motion_status:
        room_data = room_motion_status[room_id]
        last_motion = datetime.fromisoformat(room_data['last_motion_time'])
        
        # Consider occupied if motion detected within last 5 minutes
        time_since_motion = datetime.now() - last_motion
        is_recently_active = time_since_motion < timedelta(minutes=5)
        
        response_data.update({
            'last_motion': room_data['last_motion_time'],
            'time_since_motion_seconds': int(time_since_motion.total_seconds()),
            'motion_recently_detected': is_recently_active,
            'sensor_type': room_data['sensor_type'],
            'device_id': room_data['device_id']
        })
    else:
        # No motion data available
        response_data.update({
            'last_motion': None,
            'motion_recently_detected': False
        })
    
    return jsonify(response_data), 200


# =============================================================================
# ACCESS CHECK ENDPOINT (Entry/Exit)
# =============================================================================

@app.route('/api/access_check', methods=['POST'])
def access_check():
    """
    Handles RFID card scans for entry and exit
    
    Expected JSON payload:
    {
        "uid": "XX XX XX XX",
        "type": "rfid",
        "reader_index": 0 or 1,  # 0=Entry, 1=Exit
        "reader_name": "Entry Scanner" or "Exit Scanner",
        "timestamp": 123456,
        "device_id": "AA:BB:CC:DD:EE:FF"
    }
    """
    try:
        data = request.get_json()
        
        uid = data.get('uid')
        reader_index = data.get('reader_index')
        reader_name = data.get('reader_name', 'Unknown')
        device_id = data.get('device_id')
        
        # TODO: Check if UID is authorized in your database
        # user = User.query.filter_by(rfid_uid=uid).first()
        # if not user:
        #     return jsonify({'access_granted': False, 'message': 'Unauthorized'}), 403
        
        # For demo: Accept all cards (REPLACE WITH REAL AUTH)
        is_authorized = True  # Replace with real database check
        
        if not is_authorized:
            return jsonify({
                'access_granted': False,
                'authorized': False,
                'message': 'Card not authorized'
            }), 403
        
        # Determine if this is entry or exit
        is_entry = (reader_index == 0)
        is_exit = (reader_index == 1)
        
        # Get room_id from device (you might want to configure this)
        room_id = "room_1"  # TODO: Map device_id to room_id
        
        # Initialize room if not exists
        if room_id not in room_occupancy:
            room_occupancy[room_id] = 0
        
        # Track old occupancy
        old_occupancy = room_occupancy[room_id]
        
        if is_entry:
            # Increment occupancy
            room_occupancy[room_id] += 1
            action = "ENTRY"
            print(f"\n{'='*50}")
            print(f"✅ [{datetime.now().strftime('%H:%M:%S')}] ENTRY AUTHORIZED")
            print(f"   UID: {uid}")
            print(f"   Room: {room_id}")
            print(f"   ➕ Occupancy: {old_occupancy} → {room_occupancy[room_id]}")
            print(f"{'='*50}\n")
            
        elif is_exit:
            # Decrement occupancy (don't go below 0)
            room_occupancy[room_id] = max(0, room_occupancy[room_id] - 1)
            action = "EXIT"
            print(f"\n{'='*50}")
            print(f"🚪 [{datetime.now().strftime('%H:%M:%S')}] EXIT AUTHORIZED")
            print(f"   UID: {uid}")
            print(f"   Room: {room_id}")
            print(f"   ➖ Occupancy: {old_occupancy} → {room_occupancy[room_id]}")
            print(f"{'='*50}\n")
        else:
            action = "UNKNOWN"
        
        # Update room status
        room_status[room_id] = {
            'occupancy': room_occupancy[room_id],
            'status': 'OCCUPIED' if room_occupancy[room_id] > 0 else 'VACANT',
            'last_update': datetime.now().isoformat()
        }
        
        # Log the access event
        access_logs.append({
            'uid': uid,
            'action': action,
            'reader': reader_name,
            'reader_index': reader_index,
            'room_id': room_id,
            'occupancy_after': room_occupancy[room_id],
            'timestamp': datetime.now().isoformat(),
            'device_id': device_id
        })
        
        # TODO: Save to database
        # access_log = AccessLog(
        #     uid=uid,
        #     action=action,
        #     room_id=room_id,
        #     timestamp=datetime.now()
        # )
        # db.session.add(access_log)
        # db.session.commit()
        
        return jsonify({
            'access_granted': True,
            'authorized': True,
            'success': True,
            'action': action,
            'room_id': room_id,
            'occupancy': room_occupancy[room_id],
            'status': room_status[room_id]['status'],
            'message': f'{action} authorized',
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        print(f"❌ Error in access check: {str(e)}")
        return jsonify({
            'access_granted': False,
            'error': str(e)
        }), 500


# =============================================================================
# LOCK STATUS ENDPOINT (Remote Door Control)
# =============================================================================

# Global variable for lock control
door_unlock_requested = False

@app.route('/api/lock_status', methods=['GET'])
def lock_status():
    """
    Polled by ESP32 to check if door should be unlocked remotely
    """
    global door_unlock_requested
    
    status = "true" if door_unlock_requested else "false"
    
    # Auto-reset after sending (one-time unlock)
    if door_unlock_requested:
        door_unlock_requested = False
    
    return jsonify({
        'status': status
    }), 200


@app.route('/api/unlock_door', methods=['POST'])
def unlock_door():
    """
    Dashboard can call this to remotely unlock door
    """
    global door_unlock_requested
    
    door_unlock_requested = True
    
    print(f"🔓 [{datetime.now().strftime('%H:%M:%S')}] Remote unlock requested")
    
    return jsonify({
        'success': True,
        'message': 'Door will unlock on next status poll'
    }), 200


# =============================================================================
# FIRE EVACUATION ENDPOINT
# =============================================================================

@app.route('/api/emergency/fire_evacuation', methods=['POST'])
def fire_evacuation():
    """
    Handles fire emergency - opens all doors and resets occupancy
    """
    try:
        data = request.get_json()
        
        alert_type = data.get('alert_type', 'FIRE')
        device_id = data.get('device_id')
        
        print("\n" + "="*60)
        print("🔥🔥🔥 FIRE EMERGENCY PROTOCOL ACTIVATED 🔥🔥🔥")
        print(f"Device: {device_id}")
        print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        
        # Reset all room occupancy (assume full evacuation)
        for room_id in room_occupancy:
            room_occupancy[room_id] = 0
            print(f"   ✓ {room_id} occupancy reset to 0")
        
        # TODO: Open all doors, trigger alarms, etc.
        # Set all door locks to open
        global door_unlock_requested
        door_unlock_requested = True
        
        # TODO: Send notifications to all users
        # TODO: Log emergency event to database
        
        return jsonify({
            'success': True,
            'message': 'Fire evacuation protocol activated',
            'all_doors_opened': True,
            'occupancy_reset': True
        }), 200
        
    except Exception as e:
        print(f"❌ Error in fire evacuation: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# DASHBOARD ENDPOINTS
# =============================================================================

@app.route('/api/dashboard/stats', methods=['GET'])
def dashboard_stats():
    """
    Get overall system statistics for dashboard
    """
    total_rooms = len(room_occupancy)
    total_occupancy = sum(room_occupancy.values())
    occupied_rooms = sum(1 for count in room_occupancy.values() if count > 0)
    
    # Motion detection status
    active_motion_sensors = len(room_motion_status)
    
    return jsonify({
        'total_rooms': total_rooms,
        'total_occupancy': total_occupancy,
        'occupied_rooms': occupied_rooms,
        'vacant_rooms': total_rooms - occupied_rooms,
        'active_motion_sensors': active_motion_sensors,
        'recent_access_logs': access_logs[-10:] if access_logs else [],
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/api/rooms', methods=['GET'])
def get_all_rooms():
    """
    Get status of all rooms
    """
    rooms_data = []
    
    for room_id, occupancy_count in room_occupancy.items():
        room_info = {
            'room_id': room_id,
            'occupancy': occupancy_count,
            'status': 'OCCUPIED' if occupancy_count > 0 else 'VACANT'
        }
        
        # Add motion data if available
        if room_id in room_motion_status:
            motion_data = room_motion_status[room_id]
            last_motion = datetime.fromisoformat(motion_data['last_motion_time'])
            time_since = datetime.now() - last_motion
            
            room_info['last_motion'] = motion_data['last_motion_time']
            room_info['motion_recent'] = time_since < timedelta(minutes=5)
            room_info['motion_seconds_ago'] = int(time_since.total_seconds())
        
        rooms_data.append(room_info)
    
    return jsonify({
        'rooms': rooms_data,
        'count': len(rooms_data)
    }), 200


# =============================================================================
# HEALTH CHECK
# =============================================================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Simple health check endpoint
    """
    return jsonify({
        'status': 'healthy',
        'service': 'ESP32 Accommodation API',
        'timestamp': datetime.now().isoformat(),
        'endpoints': {
            'motion_detection': '/api/motion_detected',
            'access_check': '/api/access_check',
            'room_status': '/api/room/<room_id>/status',
            'dashboard_stats': '/api/dashboard/stats'
        }
    }), 200


@app.route('/', methods=['GET'])
def index():
    """
    API root - show available endpoints
    """
    return jsonify({
        'message': 'ESP32 Accommodation Monitoring API',
        'version': '1.0',
        'endpoints': {
            'motion_detection': 'POST /api/motion_detected',
            'access_check': 'POST /api/access_check',
            'room_status': 'GET /api/room/<room_id>/status',
            'lock_status': 'GET /api/lock_status',
            'unlock_door': 'POST /api/unlock_door',
            'fire_evacuation': 'POST /api/emergency/fire_evacuation',
            'dashboard_stats': 'GET /api/dashboard/stats',
            'all_rooms': 'GET /api/rooms',
            'health': 'GET /api/health'
        }
    }), 200


# =============================================================================
# RUN SERVER
# =============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 ESP32 Accommodation Monitoring API Server")
    print("="*60)
    print("📡 Server running on: http://0.0.0.0:5000")
    print("📡 Local access: http://localhost:5000")
    print("📡 Network access: http://192.168.137.12:5000")
    print("\n✅ Available endpoints:")
    print("   - POST /api/motion_detected")
    print("   - POST /api/access_check")
    print("   - GET  /api/room/<room_id>/status")
    print("   - GET  /api/dashboard/stats")
    print("="*60 + "\n")
    
    app.run(
        host='0.0.0.0',  # Listen on all interfaces
        port=5000,
        debug=True
    )

