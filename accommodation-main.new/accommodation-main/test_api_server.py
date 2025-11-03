"""
Quick Test API Server - Port 5001
Run this to test ESP32 without modifying your existing server
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Track room occupancy (in-memory for testing)
room_occupancy = {}
room_status = {}
access_logs = []

@app.route('/api/access_check', methods=['POST'])
def access_check():
    """Accept ALL cards for testing AND track occupancy"""
    try:
        data = request.get_json()
        uid = data.get('uid')
        reader_index = data.get('reader_index')
        reader_name = data.get('reader_name', 'Unknown')
        room_id = 'room_1'  # Default room for testing
        
        # Determine if this is entry or exit
        is_entry = (reader_index == 0)
        is_exit = (reader_index == 1)
        
        print(f"\n{'='*50}")
        print(f"📋 ACCESS CHECK REQUEST")
        print(f"{'='*50}")
        print(f"UID: {uid}")
        print(f"Reader: {reader_name} (Index: {reader_index})")
        print(f"Type: {'ENTRY' if is_entry else 'EXIT'}")
        print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
        
        # Initialize room if not exists
        if room_id not in room_occupancy:
            room_occupancy[room_id] = 0
        
        # Update occupancy based on entry/exit
        old_occupancy = room_occupancy[room_id]
        
        if is_entry:
            room_occupancy[room_id] += 1
            action = "ENTRY"
            print(f"➕ ENTRY - Occupancy: {old_occupancy} → {room_occupancy[room_id]}")
        elif is_exit:
            room_occupancy[room_id] = max(0, room_occupancy[room_id] - 1)
            action = "EXIT"
            print(f"➖ EXIT - Occupancy: {old_occupancy} → {room_occupancy[room_id]}")
        else:
            action = "UNKNOWN"
        
        # Update room status
        room_status[room_id] = {
            'occupancy': room_occupancy[room_id],
            'status': 'OCCUPIED' if room_occupancy[room_id] > 0 else 'VACANT',
            'last_update': datetime.now().isoformat()
        }
        
        # Log the access
        access_logs.append({
            'uid': uid,
            'action': action,
            'reader': reader_name,
            'room_id': room_id,
            'occupancy_after': room_occupancy[room_id],
            'timestamp': datetime.now().isoformat()
        })
        
        print(f"📊 Current Status: {room_status[room_id]['status']}")
        print(f"{'='*50}\n")
        
        # ACCEPT ALL CARDS (for testing)
        return jsonify({
            'access_granted': True,
            'authorized': True,
            'success': True,
            'action': action,
            'room_id': room_id,
            'occupancy': room_occupancy[room_id],
            'status': room_status[room_id]['status'],
            'message': f'{action} authorized',
            'uid': uid,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({
            'access_granted': False,
            'error': str(e)
        }), 500


@app.route('/api/motion_detected', methods=['POST'])
def motion_detected():
    """Handle motion detection"""
    try:
        data = request.get_json()
        print(f"\n🚶 MOTION DETECTED in {data.get('room_id')}")
        print(f"   Device: {data.get('device_id')}")
        print(f"   Time: {datetime.now().strftime('%H:%M:%S')}\n")
        
        return jsonify({
            'success': True,
            'message': 'Motion recorded'
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/lock_status', methods=['GET'])
def lock_status():
    """Lock status polling"""
    return jsonify({'status': 'false'}), 200


@app.route('/api/room/<room_id>/status', methods=['GET'])
def get_room_status(room_id):
    """Get current room status with occupancy data"""
    if room_id in room_status:
        data = room_status[room_id]
        return jsonify({
            'room_id': room_id,
            'status': data['status'],
            'occupancy': data['occupancy'],
            'occupancy_count': data['occupancy'],
            'last_update': data['last_update'],
            'motion_recently_detected': False
        }), 200
    else:
        # Room not initialized yet
        return jsonify({
            'room_id': room_id,
            'status': 'VACANT',
            'occupancy': 0,
            'occupancy_count': 0,
            'last_update': None,
            'motion_recently_detected': False,
            'message': 'No access events yet'
        }), 200


@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({
        'status': 'healthy',
        'message': 'Test API Server Running',
        'time': datetime.now().isoformat()
    }), 200


@app.route('/api/dashboard/stats', methods=['GET'])
def dashboard_stats():
    """Get dashboard statistics"""
    total_rooms = len(room_occupancy)
    total_occupancy = sum(room_occupancy.values())
    occupied_rooms = sum(1 for count in room_occupancy.values() if count > 0)
    
    return jsonify({
        'total_rooms': total_rooms,
        'total_occupancy': total_occupancy,
        'occupied_rooms': occupied_rooms,
        'vacant_rooms': total_rooms - occupied_rooms,
        'recent_access_logs': access_logs[-10:] if access_logs else [],
        'room_details': room_status,
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/api/rooms', methods=['GET'])
def get_all_rooms():
    """Get all rooms status"""
    rooms_list = []
    for room_id, occupancy in room_occupancy.items():
        rooms_list.append({
            'room_id': room_id,
            'occupancy': occupancy,
            'status': 'OCCUPIED' if occupancy > 0 else 'VACANT',
            'last_update': room_status.get(room_id, {}).get('last_update')
        })
    
    return jsonify({
        'rooms': rooms_list,
        'count': len(rooms_list)
    }), 200


@app.route('/', methods=['GET'])
def index():
    """Root endpoint - Shows current system status"""
    return jsonify({
        'message': 'ESP32 Test API Server',
        'note': 'This server accepts ALL cards for testing',
        'port': 5001,
        'current_stats': {
            'total_rooms': len(room_occupancy),
            'total_occupancy': sum(room_occupancy.values()),
            'total_access_events': len(access_logs)
        },
        'room_status': room_status,
        'recent_logs': access_logs[-5:] if access_logs else [],
        'endpoints': [
            'POST /api/access_check',
            'POST /api/motion_detected',
            'GET /api/lock_status',
            'GET /api/room/<room_id>/status',
            'GET /api/dashboard/stats',
            'GET /api/rooms',
            'GET /api/health'
        ]
    }), 200


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🧪 ESP32 TEST API SERVER - PORT 5001")
    print("="*60)
    print("⚠️  This server ACCEPTS ALL CARDS for testing")
    print("📡 Access at: http://192.168.137.12:5001")
    print("="*60 + "\n")
    
    app.run(
        host='0.0.0.0',
        port=5001,  # Different port!
        debug=True
    )

