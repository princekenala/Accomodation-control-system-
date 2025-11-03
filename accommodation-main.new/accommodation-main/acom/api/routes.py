import jwt
from acom import app, db
from flask import jsonify, request, url_for, redirect, session
from datetime import datetime, timedelta
from acom.models.models import User,LockStatus, AccessCard, BlockedRFIDCard, AccessLog, Room, Visitor, CardUser, DailyReport
from acom.auth.token import token_required
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

# Import GMT+2 timezone utility
from acom.utils.timezone import now_gmt2_naive

import requests
import os
import secrets
import hashlib
import time
import bcrypt


@app.route("/api/status", methods = ['GET'])
def status():
    
    return jsonify({
        "status": "Online",
        "message": "Acomo API is running"
    }), 200






blocked_rfid_cards = ['1234567890', '0987654321']  # Example list




@app.route("/api/signup", methods=['POST'])
def signup():
    data = request.get_json()
    user_name = data.get('user_name')
    password = data.get('password')
    role = data.get('role', 'guard')  # Default role is 'guard'

    if not user_name or not password:
        return jsonify({"message": "Username and password are required"}), 400

    # Check if the username already exists
    existing_user = User.query.filter_by(user_name=user_name).first()
    if existing_user:
        return jsonify({"message": "Username already exists"}), 400

    # Hash the password
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    # Create a new user
    new_user = User(user_name=user_name, _password_hash=hashed_password, role=role)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User created successfully"}), 201

# Login route
@app.route("/api/login", methods=['POST'])
def login():
    data = request.get_json()
    user_name = data.get('user_name')
    password = data.get('password')

    if not user_name or not password:
        return jsonify({"message": "Username and password are required"}), 400

    user = User.query.filter_by(user_name=user_name).first()

    if user and bcrypt.checkpw(password.encode('utf-8'), user._password_hash.encode('utf-8')):
        # Generate a token
        token = jwt.encode({
            'user_id': user.id,
            'exp': now_gmt2_naive() + timedelta(hours=24)  # Token expires in 24 hours
        }, app.config['SECRET_KEY'], algorithm="HS256")

        return jsonify({"token": token}), 200
    else:
        return jsonify({"message": "Invalid credentials"}), 401
    

@app.route("/api/add/user", methods=['POST'])
@token_required
def add_user(current_user):
    # Adds a new user (admin only) and automatically allocates a room.
    # if current_user.role != 'admin':
    #     return jsonify({"message": "Unauthorized"}), 403

    try:
        data = request.get_json()
        firstname = data.get('firstName')
        lastname = data.get('lastName')
        program = data.get('program')
        schoolId = data.get('schoolId')
        cardId = data.get('cardUid')

        if not all([firstname, lastname, schoolId, cardId]):
            return jsonify({"message": "Missing required fields"}), 400

        cardId = cardId.strip().replace(" ", "")

        # Check if card already exists
        existing_card = AccessCard.query.filter_by(card_id=cardId).first()
        if existing_card:
            return jsonify({"message": "Card already registered"}), 400

        # Check if school ID already exists
        existing_user = CardUser.query.filter_by(schoolId=schoolId).first()
        if existing_user:
            return jsonify({"message": "School ID already registered"}), 400

        # Find an available room (not occupied)
        available_room = Room.query.filter_by(occupied=False).first()
        
        if not available_room:
            return jsonify({"message": "No available rooms. Cannot register user."}), 400

        # Create access card
        card = AccessCard(card_id=cardId)
        db.session.add(card)
        db.session.flush()  # Flush to get the card ID

        # Create card user with allocated room
        user = CardUser(
            firstname=firstname,
            lastname=lastname,
            prgram=program,
            schoolId=schoolId,
            card=card,
            room_id=available_room.id
        )
        db.session.add(user)

        # Mark the room as occupied
        available_room.occupied = True

        db.session.commit()

        return jsonify({
            "message": "User registered successfully",
            "roomNumber": available_room.number,
            "userId": user.id,
            "details": {
                "name": f"{firstname} {lastname}",
                "program": program,
                "schoolId": schoolId,
                "cardId": cardId,
                "allocatedRoom": available_room.number
            }
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error registering user: {str(e)}"}), 500


@app.route("/api/card_users", methods=['GET'])
@token_required
def card_users(current_user):
    # Returns all card users with their allocated room information.
    users = CardUser.query.all()
    output = []
    for user in users:
        user_data = {
            "id": user.id,
            "firstName": user.firstname,
            "lastName": user.lastname,    
            "program": user.prgram,
            "schoolId": user.schoolId,
            "cardUid": user.card.card_id if user.card else None,
            "roomNumber": user.room.number if user.room else None,
            "roomId": user.room_id
        }
        output.append(user_data)

    return jsonify({"users": output}), 200 


@app.route("/api/delete_user/<int:user_id>", methods=['DELETE'])
@token_required
def delete_user(current_user, user_id):
    # Deletes a system user (admin only).
    # if current_user.role != 'admin':
    #     return jsonify({"message": "Unauthorized"}), 403
    
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found"}), 404
        
        # Prevent deleting yourself
        if user.id == current_user.id:
            return jsonify({"message": "Cannot delete your own account"}), 400
        
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({"message": "User deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error deleting user: {str(e)}"}), 500


@app.route("/api/remove/user/<int:user_id>", methods=['DELETE'])
@token_required
def remove_card_user(current_user, user_id):
    # Removes a card user and frees their allocated room.
    try:
        card_user = CardUser.query.get(user_id)
        if not card_user:
            return jsonify({"message": "Card user not found"}), 404
        
        # Free the allocated room
        if card_user.room_id:
            room = Room.query.get(card_user.room_id)
            if room:
                room.occupied = False
        
        # Get the access card before deleting the user
        access_card = card_user.card
        
        # Delete the card user
        db.session.delete(card_user)
        
        # Delete the access card
        if access_card:
            db.session.delete(access_card)
        
        db.session.commit()
        
        return jsonify({
            "message": "Card user removed successfully",
            "freedRoom": room.number if card_user.room_id and room else None
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error removing card user: {str(e)}"}), 500


@app.route("/api/visitors", methods=['GET'])
@token_required
def get_visitors(current_user):
    """Returns all active visitors with their room and card information."""
    visitors = Visitor.query.all()
    output = []
    for visitor in visitors:
        # Check if expired
        is_expired = visitor.expiry < now_gmt2_naive()
        
        visitor_data = {
            "id": visitor.id,
            "name": visitor.name,
            "purpose": visitor.purpose,
            "cardUid": visitor.card_id,
            "roomNumber": visitor.room.number if visitor.room else None,
            "expiry": visitor.expiry.isoformat() if visitor.expiry else None,
            "expired": is_expired,
            "room": visitor.room.number if visitor.room else None
        }
        output.append(visitor_data)
    
    return jsonify({"visitors": output}), 200


@app.route("/api/add/visitor", methods=['POST'])
@token_required
def add_visitor(current_user):
    """
    Registers a new visitor with temporary card access.
    Card is automatically disabled when visitor exits.
    """
    try:
        data = request.get_json()
        name = data.get('name')
        purpose = data.get('purpose', '')  # Optional field
        card_uid = data.get('cardUid')
        room_number = data.get('room')
        expiry = data.get('expiry')

        if not all([name, card_uid, room_number, expiry]):
            return jsonify({"message": "Missing required fields"}), 400

        # Clean card UID
        card_uid = card_uid.strip().replace(" ", "")

        # Check if card already exists
        existing_card = AccessCard.query.filter_by(card_id=card_uid).first()
        if existing_card and existing_card.active:
            return jsonify({"message": "Card already in use"}), 400

        # Find the room
        room = Room.query.filter_by(number=room_number).first()
        if not room:
            return jsonify({"message": f"Room {room_number} not found"}), 404

        # Parse expiry datetime
        try:
            expiry_datetime = datetime.fromisoformat(expiry.replace('Z', '+00:00'))
        except:
            # Try alternative format
            expiry_datetime = datetime.strptime(expiry, '%Y-%m-%dT%H:%M')

        # Create or reactivate access card
        if existing_card:
            # Reactivate existing card
            card = existing_card
            card.active = True
        else:
            # Create new access card
            card = AccessCard(card_id=card_uid, active=True)
            db.session.add(card)
            db.session.flush()

        # Create visitor record
        visitor = Visitor(
            name=name,
            purpose=purpose,
            card_id=card_uid,
            room_id=room.id,
            expiry=expiry_datetime
        )
        
        db.session.add(visitor)
        
        # Mark room as occupied
        room.occupied = True
        
        db.session.commit()

        print(f"[VISITOR REGISTERED] {name} -> Room {room.number} (Card: {card_uid})")

        return jsonify({
            "message": "Visitor registered successfully",
            "visitor": {
                "name": name,
                "room": room.number,
                "card": card_uid,
                "expiry": expiry_datetime.isoformat()
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Failed to register visitor: {str(e)}")
        return jsonify({"message": f"Error adding visitor: {str(e)}"}), 500


@app.route("/api/remove/visitor/<int:visitor_id>", methods=['DELETE'])
@token_required
def remove_visitor(current_user, visitor_id):
    # Removes a visitor and revokes their access.
    try:
        visitor = Visitor.query.get(visitor_id)
        if not visitor:
            return jsonify({"message": "Visitor not found"}), 404
        
        db.session.delete(visitor)
        db.session.commit()
        
        return jsonify({"message": "Visitor removed successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error removing visitor: {str(e)}"}), 500
    


@app.route("/api/rooms", methods=['GET'])
@token_required
def get_rooms(current_user):
    # Returns the status of all rooms (occupied, locked) with occupant names.

    if request.method == 'GET':
        rooms = []
        get_rooms = Room.query.all()
        for room in get_rooms:
            # Find occupant (visitor or card user)
            occupant_name = None
            is_visitor = False
            
            # Check for visitor first
            visitor = Visitor.query.filter_by(room_id=room.id).first()
            if visitor:
                occupant_name = visitor.name
                is_visitor = True
            else:
                # Check for card user
                card_user = CardUser.query.filter_by(room_id=room.id).first()
                if card_user:
                    occupant_name = f"{card_user.firstname} {card_user.lastname}"
            
            rooms.append(
                {
                    "id": room.id,
                    "number": room.number,
                    "roomNumber": room.number,
                    "occupied": room.occupied,
                    "locked": room.locked,
                    "door_open": room.door_open,
                    "occupant_name": occupant_name,  # Occupant name
                    "is_visitor": is_visitor,  # True if occupant is a visitor
                    "occupant_status": room.occupant_status,  # 'in' or 'out'
                    "last_activity": room.last_activity.isoformat() if room.last_activity else None
                }
            )
        return jsonify(rooms), 200
    
    elif request.method == 'POST':
        data = request.get_json()
        number = data['room_number']
        room = Room(
            number = number
        )

        try:
            db.session.add(room)
            db.session.commit()
        except Exception as error:
            db.session.rollback()
            print("Error while adding room")
            print("Error:", error)
            return jsonify({"message":"Failed to add room","reason":f"{error}",}), 500
        
        return jsonify({"message":"room aaded"}), 200
    
    elif request.method == 'DELETE':
        data = request.get_json()

        number = data['room_number']

        room = Room.query.filter_by(number = number).first()

        if room:

            db.session.delete(room)
            db.session.commit()

            return jsonify({"message":"room deleted"})
        else:

            return jsonify({"message":"No such room found"}), 422


@app.route("/api/lock_door/<int:room_number>", methods=['POST'])
@token_required
def lock_door(current_user, room_number):
    """Lock a specific door by room number"""
    try:
        room = Room.query.filter_by(number=room_number).first()
        if not room:
            return jsonify({"message": f"Room {room_number} not found."}), 404
        
        room.locked = True
        room.door_open = False  # Close when locking
        db.session.commit()
        
        print(f"[ADMIN] Room {room_number} locked")
        return jsonify({
            "message": f"Door for room {room_number} locked.",
            "locked": True,
            "door_open": False
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error locking door: {str(e)}"}), 500


@app.route("/api/unlock_door/<int:room_number>", methods=['POST'])
@token_required
def unlock_door(current_user, room_number):
    """Unlock a specific door by room number"""
    try:
        room = Room.query.filter_by(number=room_number).first()
        if not room:
            return jsonify({"message": f"Room {room_number} not found."}), 404
        
        room.locked = False
        db.session.commit()
        
        print(f"[ADMIN] Room {room_number} unlocked")
        return jsonify({
            "message": f"Door for room {room_number} unlocked.",
            "locked": False
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error unlocking door: {str(e)}"}), 500

def handle_visitor_access(visitor, reader_name, uid):
    """
    Handles visitor card access.
    - On entry: Log access and update room status
    - On exit: Auto-disable card and remove visitor from system
    """
    try:
        # Check if visitor access has expired
        if visitor.expiry < now_gmt2_naive():
            print(f"[ACCESS DENIED] Visitor {visitor.name} access expired")
            log = AccessLog(
                user_name=f"{visitor.name} (EXPIRED)",
                method="RFID",
                status="denied",
                room_id=visitor.room_id
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "Visitor access expired"
            }), 403
        
        # Get visitor's room
        room = Room.query.get(visitor.room_id)
        if not room:
            print(f"[ERROR] Visitor's room {visitor.room_id} not found")
            return jsonify({
                "success": False,
                "message": "Room not found"
            }), 404
        
        # Check if door is locked (admin lock)
        if room.locked:
            print(f"[ACCESS DENIED] Room {room.number} is LOCKED by admin (Visitor: {visitor.name})")
            log = AccessLog(
                user_name=f"{visitor.name} (VISITOR)",
                method="RFID",
                status="denied",
                room_id=room.id
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "Door is locked by administrator"
            }), 403
        
        # Handle based on reader type
        if "Exit" in reader_name:
            # VISITOR EXITING - Auto-disable card and remove visitor
            print(f"[VISITOR EXIT] {visitor.name} exiting Room {room.number}")
            print(f"[AUTO-DISABLE] Disabling visitor card: {uid}")
            
            # Disable the access card
            card = AccessCard.query.filter_by(card_id=visitor.card_id).first()
            if card:
                card.active = False
            
            # Free the room and update status
            room.occupied = False
            room.occupant_status = 'out'
            room.last_activity = now_gmt2_naive()
            
            # Log the exit
            log = AccessLog(
                user_name=f"{visitor.name} (VISITOR-EXIT)",
                method="RFID",
                status="granted",
                room_id=room.id
            )
            db.session.add(log)
            
            # Remove visitor from system
            visitor_name = visitor.name
            room_number = room.number
            db.session.delete(visitor)
            
            db.session.commit()
            
            print(f"[VISITOR CHECKOUT] {visitor_name} checked out. Card disabled. Room {room_number} freed.")
            
            return jsonify({
                'success': True,
                'message': 'Visitor checked out successfully',
                'visitor': {
                    'name': visitor_name,
                    'status': 'checked_out',
                    'card_disabled': True
                },
                'room': {
                    'id': room.id,
                    'number': room_number,
                    'occupied': False
                },
                'access_type': 'exit'
            }), 200
            
        elif "Entry" in reader_name or "Entrance" in reader_name:
            # VISITOR ENTERING - Log and update status
            print(f"[VISITOR ENTRY] {visitor.name} entering Room {room.number}")
            
            # Mark room as occupied with IN status
            room.occupied = True
            room.occupant_status = 'in'
            room.last_activity = now_gmt2_naive()
            
            # Log the entry
            log = AccessLog(
                user_name=f"{visitor.name} (VISITOR-ENTRY)",
                method="RFID",
                status="granted",
                room_id=room.id
            )
            db.session.add(log)
            db.session.commit()
            
            print(f"[ACCESS GRANTED] Visitor {visitor.name} -> Room {room.number}")
            
            return jsonify({
                'success': True,
                'message': 'Visitor access granted',
                'visitor': {
                    'name': visitor.name,
                    'expiry': visitor.expiry.isoformat()
                },
                'room': {
                    'id': room.id,
                    'number': room.number,
                    'occupied': True
                },
                'access_type': 'entry'
            }), 200
        
        # Unknown reader type
        return jsonify({
            "success": False,
            "message": "Unknown reader type"
        }), 400
        
    except Exception as e:
        print(f"[ERROR] Visitor access handling failed: {str(e)}")
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Error processing visitor access: {str(e)}"
        }), 500


@app.route("/api/access_check", methods=['POST'])
def access_check():
    """
    Handles card scan for access control with real-time room status updates.
    ESP32 sends card UID and reader name to verify access.
    Supports both permanent residents (CardUser) and temporary visitors (Visitor).
    """
    try:
        data = request.get_json()
        
        # Extract and clean the card UID
        uid = data.get('uid', '').strip().replace(" ", "")
        reader_name = data.get('reader_name', '')
        
        print("=" * 50)
        print(f"[ACCESS CHECK] Card UID: {uid}")
        print(f"[ACCESS CHECK] Reader: {reader_name}")
        print("=" * 50)
        
        # Find the access card
        card = AccessCard.query.filter_by(card_id=uid).first()
        
        if not card:
            # Card not registered - DENY ACCESS
            print(f"[ACCESS DENIED] Card {uid} not registered")
            log = AccessLog(
                user_name="UNKNOWN CARD",
                method="RFID",
                status="denied",
                room_id=None
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False, 
                "message": "Card not registered"
            }), 403
        
        # Check if card is active
        if not card.active:
            print(f"[ACCESS DENIED] Card {uid} is deactivated")
            log = AccessLog(
                user_name="DEACTIVATED CARD",
                method="RFID",
                status="denied",
                room_id=None
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "Card is deactivated"
            }), 403
        
        # Check if card belongs to a visitor first
        visitor = Visitor.query.filter_by(card_id=card.card_id).first()
        
        if visitor:
            # VISITOR ACCESS - Handle differently
            return handle_visitor_access(visitor, reader_name, uid)
        
        # Check if card belongs to a card user (student/permanent resident)
        user = CardUser.query.filter_by(card_id=card.card_id).first()
        
        if not user:
            # Card exists but not assigned to anyone - DENY ACCESS
            print(f"[ACCESS DENIED] Card {uid} not assigned to any user or visitor")
            log = AccessLog(
                user_name="UNASSIGNED CARD",
                method="RFID",
                status="denied",
                room_id=None
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "Card not assigned"
            }), 403
        
        # Check if user has an allocated room
        if not user.room_id:
            print(f"[ACCESS DENIED] User {user.firstname} has no allocated room")
            log = AccessLog(
                user_name=f"{user.firstname} {user.lastname}",
                method="RFID",
                status="denied",
                room_id=None
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "No room allocated"
            }), 403
        
        # Get the user's allocated room
        room = Room.query.get(user.room_id)
        
        if not room:
            print(f"[ACCESS DENIED] Room {user.room_id} not found")
            log = AccessLog(
                user_name=f"{user.firstname} {user.lastname}",
                method="RFID",
                status="denied",
                room_id=user.room_id
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "Room not found"
            }), 403
        
        # Check if door is locked (admin lock)
        if room.locked:
            print(f"[ACCESS DENIED] Room {room.number} is LOCKED by admin")
            log = AccessLog(
                user_name=f"{user.firstname} {user.lastname}",
                method="RFID",
                status="denied",
                room_id=room.id
            )
            db.session.add(log)
            db.session.commit()
            return jsonify({
                "success": False,
                "message": "Door is locked by administrator"
            }), 403
        
        # ACCESS GRANTED - Update room status based on reader
        user_full_name = f"{user.firstname} {user.lastname}"
        access_type = 'exit'
        
        if "Exit" in reader_name:
            # User is LEAVING - mark as OUT
            print(f"[EXIT] {user_full_name} leaving Room {room.number}")
            room.occupant_status = 'out'
            room.last_activity = now_gmt2_naive()
            # Keep room.occupied = True (it's still their allocated room)
            access_type = 'exit'
            
        elif "Entrance" in reader_name or "Entry" in reader_name:
            # User is ENTERING - mark as IN
            print(f"[ENTRY] {user_full_name} entering Room {room.number}")
            room.occupied = True
            room.occupant_status = 'in'
            room.last_activity = now_gmt2_naive()
            access_type = 'entry'
        
        # Log the successful access
        log = AccessLog(
            user_name=f"{user_full_name} ({access_type.upper()})",
            method="RFID",
            status="granted",
            room_id=room.id
        )
        db.session.add(log)
        db.session.commit()
        
        print(f"[ACCESS GRANTED] {user_full_name} -> Room {room.number} ({room.occupant_status.upper()})")
        
        return jsonify({
            'success': True,
            'message': f'Access granted - {access_type}',
            'user': {
                'name': user_full_name,
                'schoolId': user.schoolId,
                'program': user.prgram
            },
            'room': {
                'id': room.id,
                'number': room.number,
                'occupied': room.occupied,
                'status': room.occupant_status,
                'last_activity': room.last_activity.isoformat()
            },
            'access_type': access_type
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Access check failed: {str(e)}")
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Server error: {str(e)}"
        }), 500

@app.route("/api/emergency_unlock_all", methods=['POST'])
@token_required
def emergency_unlock_all(current_user):
    # Unlocks all doors in case of an emergency.
    states = request.get_json()
    state = states['status']
    if len(LockStatus.query.all()) < 1:
        lock_status = LockStatus(status=state)
        db.session.add(lock_status)
        db.session.commit()
    else:
        lock_status = LockStatus.query.first()
        lock_status.status = state
        db.session.commit()
        
    rooms_data = Room.query.all()
    for room in rooms_data:
        room.locked = state
    db.session.commit()
    return jsonify({"message": "All doors unlocked in emergency."}), 200

@app.route("/api/block_user_by_school_id", methods=['POST'])
@token_required
def block_user_by_school_id(current_user):
    """
    Block a user by their school ID.
    This will:
    1. Find the user by school ID
    2. Deactivate their access card
    3. Free up their allocated room
    4. Mark user as inactive (NOT deleted - can be reactivated)
    5. Log the blocking action
    """
    try:
        data = request.json
        school_id = data.get('school_id', '').strip()
        
        if not school_id:
            return jsonify({"message": "School ID is required"}), 400
        
        # Find the card user by school ID
        user = CardUser.query.filter_by(schoolId=school_id).first()
        
        if not user:
            return jsonify({"message": f"No user found with School ID: {school_id}"}), 404
        
        # Check if already blocked
        if user.card_id:
            card = AccessCard.query.filter_by(card_id=user.card_id).first()
            if card and not card.active:
                return jsonify({
                    "success": False,
                    "message": f"User {user.firstname} {user.lastname} is already blocked"
                }), 400
        
        # Free up the user's room
        if user.room_id:
            room = Room.query.get(user.room_id)
            if room:
                room.occupied = False
                room.occupant_status = 'out'
                room.last_activity = now_gmt2_naive()
                print(f"[SECURITY] Room {room.number} freed (was occupied by {user.firstname} {user.lastname})")
        
        # Deactivate their access card
        if user.card_id:
            card = AccessCard.query.filter_by(card_id=user.card_id).first()
            if card:
                card.active = False
                print(f"[SECURITY] Deactivated card {card.card_id} for user {user.firstname} {user.lastname}")
        
        # Log the blocking action
        log = AccessLog(
            user_name=f"BLOCKED: {user.firstname} {user.lastname} (ID: {school_id})",
            method="ADMIN_ACTION",
            status="blocked",
            room_id=user.room_id
        )
        db.session.add(log)
        
        user_name = f"{user.firstname} {user.lastname}"
        room_number = room.number if user.room_id and room else None
        
        db.session.commit()
        
        print(f"[SECURITY] User {user_name} (School ID: {school_id}) has been blocked")
        
        return jsonify({
            "success": True,
            "message": f"User {user_name} has been blocked",
            "user": {
                "name": user_name,
                "schoolId": school_id,
                "cardDeactivated": True,
                "roomFreed": room_number,
                "canBeReactivated": True
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Failed to block user: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"Error blocking user: {str(e)}"
        }), 500


@app.route("/api/secure_removal", methods=['POST'])
def secure_card_removal():
    """
    Secure card removal endpoint - called by ESP32 when card is held for 3+ seconds.
    This will:
    1. Find the card user by card UID
    2. Delete the user from the system
    3. Delete the access card
    4. Free up the allocated room for new occupants
    5. Log the secure removal action
    """
    try:
        data = request.get_json()
        uid = data.get('uid', '').strip().replace(" ", "")
        
        if not uid:
            return jsonify({"success": False, "message": "Card UID is required"}), 400
        
        print("=" * 60)
        print(f"[SECURE REMOVAL] Initiated for card: {uid}")
        print("=" * 60)
        
        # Find the access card
        card = AccessCard.query.filter_by(card_id=uid).first()
        
        if not card:
            print(f"[SECURE REMOVAL] Card {uid} not found")
            return jsonify({
                "success": False,
                "message": "Card not registered"
            }), 404
        
        # Check if it's a visitor card
        visitor = Visitor.query.filter_by(card_id=uid).first()
        if visitor:
            room_number = visitor.room.number if visitor.room else None
            visitor_name = visitor.name
            
            # Free the room
            if visitor.room:
                visitor.room.occupied = False
                visitor.room.occupant_status = 'out'
            
            # Delete visitor
            db.session.delete(visitor)
            
            # Delete card
            db.session.delete(card)
            
            # Log the secure removal
            log = AccessLog(
                user_name=f"SECURE REMOVAL: {visitor_name} (VISITOR)",
                method="SECURE_REMOVAL",
                status="removed",
                room_id=visitor.room_id if visitor.room else None
            )
            db.session.add(log)
            db.session.commit()
            
            print(f"[SECURE REMOVAL] Visitor {visitor_name} removed successfully")
            print(f"[SECURE REMOVAL] Room {room_number} is now available")
            
            return jsonify({
                "success": True,
                "message": "Visitor removed securely",
                "user_type": "visitor",
                "name": visitor_name,
                "room_freed": room_number,
                "card_deleted": True
            }), 200
        
        # Check if it's a card user
        user = CardUser.query.filter_by(card_id=uid).first()
        
        if not user:
            print(f"[SECURE REMOVAL] Card {uid} not assigned to any user")
            return jsonify({
                "success": False,
                "message": "Card not assigned to any user"
            }), 404
        
        # Get user and room details before deletion
        user_name = f"{user.firstname} {user.lastname}"
        school_id = user.schoolId
        room_number = user.room.number if user.room else None
        room_id = user.room_id
        
        # Free the allocated room
        if user.room:
            user.room.occupied = False
            user.room.occupant_status = 'out'
            user.room.last_activity = now_gmt2_naive()
            print(f"[SECURE REMOVAL] Room {user.room.number} freed")
        
        # Delete the card user
        db.session.delete(user)
        
        # Delete the access card
        db.session.delete(card)
        
        # Log the secure removal
        log = AccessLog(
            user_name=f"SECURE REMOVAL: {user_name} (ID: {school_id})",
            method="SECURE_REMOVAL",
            status="removed",
            room_id=room_id
        )
        db.session.add(log)
        
        db.session.commit()
        
        print(f"[SECURE REMOVAL] User {user_name} removed successfully")
        print(f"[SECURE REMOVAL] Card {uid} deleted")
        print(f"[SECURE REMOVAL] Room {room_number} is now available for new occupants")
        print("=" * 60)
        
        return jsonify({
            "success": True,
            "message": "User removed securely",
            "user_type": "card_user",
            "name": user_name,
            "school_id": school_id,
            "room_freed": room_number,
            "card_deleted": True,
            "room_available": True
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Secure removal failed: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"Error during secure removal: {str(e)}"
        }), 500


@app.route("/api/activate_user_by_school_id", methods=['POST'])
@token_required
def activate_user_by_school_id(current_user):
    """
    Activate a blocked user by their school ID.
    This will:
    1. Find the user by school ID
    2. Reactivate their access card
    3. Log the activation action
    """
    try:
        data = request.json
        school_id = data.get('school_id', '').strip()
        
        if not school_id:
            return jsonify({"message": "School ID is required"}), 400
        
        # Find the card user by school ID
        user = CardUser.query.filter_by(schoolId=school_id).first()
        
        if not user:
            return jsonify({"message": f"No user found with School ID: {school_id}"}), 404
        
        # Check if already active
        if user.card_id:
            card = AccessCard.query.filter_by(card_id=user.card_id).first()
            if card and card.active:
                return jsonify({
                    "success": False,
                    "message": f"User {user.firstname} {user.lastname} is already active"
                }), 400
        
        # Reactivate their access card
        if user.card_id:
            card = AccessCard.query.filter_by(card_id=user.card_id).first()
            if card:
                card.active = True
                print(f"[SECURITY] Reactivated card {card.card_id} for user {user.firstname} {user.lastname}")
            else:
                return jsonify({
                    "success": False,
                    "message": "User has no card assigned"
                }), 404
        else:
            return jsonify({
                "success": False,
                "message": "User has no card assigned"
            }), 404
        
        # Log the activation action
        log = AccessLog(
            user_name=f"ACTIVATED: {user.firstname} {user.lastname} (ID: {school_id})",
            method="ADMIN_ACTION",
            status="activated",
            room_id=user.room_id
        )
        db.session.add(log)
        
        user_name = f"{user.firstname} {user.lastname}"
        
        db.session.commit()
        
        print(f"[SECURITY] User {user_name} (School ID: {school_id}) has been activated")
        
        return jsonify({
            "success": True,
            "message": f"User {user_name} has been activated",
            "user": {
                "name": user_name,
                "schoolId": school_id,
                "cardActivated": True,
                "canAccessNow": True
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"[ERROR] Failed to activate user: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"Error activating user: {str(e)}"
        }), 500


@app.route("/api/blocked_users", methods=['GET'])
@token_required
def get_blocked_users(current_user):
    """
    Get list of blocked users (users with inactive cards).
    """
    try:
        # Get all card users with inactive cards
        blocked_users = CardUser.query.join(
            AccessCard, CardUser.card_id == AccessCard.card_id
        ).filter(AccessCard.active == False).all()
        
        blocked_list = []
        for user in blocked_users:
            blocked_list.append({
                "id": user.id,
                "name": f"{user.firstname} {user.lastname}",
                "schoolId": user.schoolId,
                "cardUid": user.card_id,
                "program": user.prgram,
                "room": user.room.number if user.room else None,
                "status": "Blocked (Inactive)"
            })
        
        return jsonify({"blockedUsers": blocked_list}), 200
        
    except Exception as e:
        return jsonify({"message": f"Error fetching blocked users: {str(e)}"}), 500


@app.route("/api/block_rfid", methods=['POST'])
@token_required
def block_rfid(current_user):
    # Blocks an RFID card.
    data = request.json
    rfid_card = data.get('rfid_card')
    if rfid_card and rfid_card not in blocked_rfid_cards:
        blocked_rfid_cards.append(rfid_card)
        return jsonify({"message": f"RFID card {rfid_card} blocked."}), 200
    return jsonify({"message": "Invalid or already blocked RFID card."}), 400

@app.route("/api/blocked_rfids", methods=['GET'])
@token_required
def get_blocked_rfids(current_user):
    # Returns a list of blocked RFID cards.

    blocked_cards = BlockedRFIDCard.query.all()
    return jsonify(blocked_rfid_cards), 200

@app.route("/api/dashboard_stats", methods=['GET'])
@token_required
def get_dashboard_stats(current_user):
    # Returns statistics for the dashboard.

    rooms = Room.query.all()
    visitors = Visitor.query.all()
    get_logs = AccessLog.query.order_by(AccessLog.time.desc()).all()
    total_rooms = len(rooms)
    occupied_rooms = 0
    visitors_today = len(visitors)

    occupied_rooms = Room.query.filter_by(occupied=True).count()
    logs = []

    for log in get_logs:
        logs.append(
            {
                "name": log.user_name,
                "method":log.method,
                "time":log.time,
                "status":log.status
            }
        )
    stats = {
        "totalRooms": total_rooms,
        "occupied": occupied_rooms,
        "visitors": visitors_today,
        "accessLogs": logs
    }

    return jsonify(stats), 200

@app.route("/api/daily_reports", methods=['GET'])
@token_required
def get_daily_reports(current_user):
    # Returns daily reports.
    reports = []
    get_reports = DailyReport.query.all()

    for report in get_reports:
        reports.append(
            {
                "date": report.date.isoformat() if report.date else None,
                "status": report.status,
                "accessAttempts": report.access_attempts,
                "newVisitors": report.new_visitors,
                "occupiedRooms": report.occupied_rooms,
                "totalRooms": report.total_rooms,
            }
        )
    
    return jsonify(reports), 200

@app.route("/api/access_logs", methods=['GET'])
@token_required
def access_logs(current_user):

    get_logs = AccessLog.query.order_by(AccessLog.time.desc()).all()
    logs = []

    for log in get_logs:
        logs.append(
            {
                "name": log.user_name,
                "method":log.method,
                "time":log.time,
                "status":log.status
            }
        )

    return jsonify(logs)


@app.route("/api/lock_status", methods=['GET','POST','DELETE'])
def lock_status():
    
    if request.method == 'GET':
        status = LockStatus.query.first()

        if status:
            status = {"status":status.status}

            return jsonify(status), 200
        else:
            return jsonify({"status":False}), 200
        
    elif request.method == 'POST':
        data = request.get_json()
        status = data['status']

        lock_status = LockStatus.query.first()

        if lock_status:
            lock_status.status = status
        else:
            lock_status = LockStatus(status=status)
            db.session.add(lock_status)

        db.session.commit()
        status = lock_status.status

        return jsonify({"message":"Lock status updated","status":status}), 200


# ---- ROOM DETAILS API ENDPOINTS ----

@app.route("/api/room/<int:room_id>/occupant", methods=['GET'])
@token_required
def get_room_occupant(current_user, room_id):
    """Get the current occupant of a specific room"""
    try:
        # Get the room
        room = Room.query.get(room_id)
        if not room:
            return jsonify({"message": "Room not found"}), 404
        
        # If room is not occupied, return null
        if not room.occupied:
            return jsonify({"occupant": None}), 200
        
        # Find the current occupant (visitor or card user)
        occupant = None
        
        # Check if there's a visitor in this room
        visitor = Visitor.query.filter_by(room_id=room_id).first()
        if visitor:
            occupant = {
                "name": visitor.name,
                "type": "visitor",
                "expiry": visitor.expiry.isoformat() if visitor.expiry else None,
                "cardId": visitor.card_id
            }
        else:
            # Check if there's a card user assigned to this room
            card_user = CardUser.query.filter_by(room_id=room_id).first()
            if card_user:
                occupant = {
                    "name": f"{card_user.firstname} {card_user.lastname}",
                    "type": "student",
                    "program": card_user.prgram,
                    "schoolId": card_user.schoolId,
                    "cardId": card_user.card_id
                }
        
        return jsonify({"occupant": occupant}), 200
        
    except Exception as e:
        return jsonify({"message": f"Error fetching room occupant: {str(e)}"}), 500


@app.route("/api/room/<int:room_id>/access_logs", methods=['GET'])
@token_required
def get_room_access_logs(current_user, room_id):
    """Get recent access logs for a specific room"""
    try:
        # Get the room
        room = Room.query.get(room_id)
        if not room:
            return jsonify({"message": "Room not found"}), 404
        
        # Get recent access logs for this room (last 50 entries)
        access_logs = AccessLog.query.filter_by(room_id=room_id)\
            .order_by(AccessLog.time.desc())\
            .limit(50)\
            .all()
        
        # Format the logs
        formatted_logs = []
        for log in access_logs:
            formatted_logs.append({
                "id": log.id,
                "user_name": log.user_name,
                "method": log.method,
                "time": log.time.isoformat(),
                "status": log.status
            })
        
        return jsonify({"accessLogs": formatted_logs}), 200
        
    except Exception as e:
        return jsonify({"message": f"Error fetching room access logs: {str(e)}"}), 500


# ---- ANALYTICS API ENDPOINTS ----

@app.route("/api/analytics", methods=['GET'])
@token_required
def get_analytics_data(current_user):
    """Get comprehensive analytics data for dashboard charts"""
    try:
        from datetime import datetime, timedelta
        from sqlalchemy import func, extract
        
        # Get date range (last 30 days)
        end_date = now_gmt2_naive()
        start_date = end_date - timedelta(days=30)
        
        # 1. Occupancy Trend (last 7 days)
        occupancy_trend = []
        for i in range(7):
            date = (end_date - timedelta(days=i)).date()
            total_rooms = Room.query.count()
            occupied_rooms = Room.query.filter_by(occupied=True).count()
            
            occupancy_trend.append({
                "date": date.strftime('%Y-%m-%d'),
                "total": total_rooms,
                "occupied": occupied_rooms,
                "vacant": total_rooms - occupied_rooms
            })
        occupancy_trend.reverse()  # Oldest to newest
        
        # 2. Access Methods Distribution
        access_methods = {}
        method_counts = db.session.query(
            AccessLog.method, 
            func.count(AccessLog.id)
        ).group_by(AccessLog.method).all()
        
        for method, count in method_counts:
            access_methods[method] = count
        
        # 3. Room Utilization (percentage of time occupied)
        room_utilization = []
        rooms = Room.query.all()
        for room in rooms:
            # Calculate utilization based on occupancy status
            utilization = 100 if room.occupied else 0
            room_utilization.append({
                "roomNumber": room.number,
                "utilization": utilization,
                "occupied": room.occupied,
                "locked": room.locked
            })
        
        # 4. Daily Activity (access attempts by hour for today)
        daily_activity = []
        today = now_gmt2_naive().date()
        
        for hour in range(24):
            hour_start = datetime.combine(today, datetime.min.time()) + timedelta(hours=hour)
            hour_end = hour_start + timedelta(hours=1)
            
            attempts = AccessLog.query.filter(
                AccessLog.time >= hour_start,
                AccessLog.time < hour_end
            ).count()
            
            daily_activity.append({
                "hour": hour,
                "attempts": attempts
            })
        
        # 5. Visitor Statistics
        total_visitors = Visitor.query.count()
        active_visitors = Visitor.query.filter(Visitor.expiry > now_gmt2_naive()).count()
        expired_visitors = total_visitors - active_visitors
        
        visitor_stats = {
            "total": total_visitors,
            "active": active_visitors,
            "expired": expired_visitors,
            "expiring_soon": Visitor.query.filter(
                Visitor.expiry > now_gmt2_naive(),
                Visitor.expiry <= now_gmt2_naive() + timedelta(days=1)
            ).count()
        }
        
        # 6. Access Trends (successful vs failed attempts)
        access_trends = []
        for i in range(7):
            date = (end_date - timedelta(days=i)).date()
            date_start = datetime.combine(date, datetime.min.time())
            date_end = date_start + timedelta(days=1)
            
            successful = AccessLog.query.filter(
                AccessLog.time >= date_start,
                AccessLog.time < date_end,
                AccessLog.status == 'granted'
            ).count()
            
            failed = AccessLog.query.filter(
                AccessLog.time >= date_start,
                AccessLog.time < date_end,
                AccessLog.status == 'denied'
            ).count()
            
            access_trends.append({
                "date": date.strftime('%Y-%m-%d'),
                "successful": successful,
                "failed": failed,
                "total": successful + failed
            })
        access_trends.reverse()
        
        analytics_data = {
            "occupancyTrend": occupancy_trend,
            "accessTrends": access_trends,
            "visitorStats": visitor_stats,
            "roomUtilization": room_utilization,
            "accessMethods": access_methods,
            "dailyActivity": daily_activity
        }
        
        return jsonify(analytics_data), 200
        
    except Exception as e:
        return jsonify({"message": f"Error fetching analytics data: {str(e)}"}), 500


# ---- DOOR CONTROL API ENDPOINTS ----

@app.route("/api/doors/lock_all", methods=['POST'])
@token_required
def lock_all_doors(current_user):
    """Lock all doors and close them"""
    try:
        rooms = Room.query.all()
        for room in rooms:
            room.locked = True
            room.door_open = False
        
        db.session.commit()
        return jsonify({"message": "All doors locked successfully"}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error locking all doors: {str(e)}"}), 500


@app.route("/api/doors/unlock_all", methods=['POST'])
@token_required
def unlock_all_doors(current_user):
    """Unlock all doors and open them"""
    try:
        rooms = Room.query.all()
        for room in rooms:
            room.locked = False
            room.door_open = True
        
        db.session.commit()
        return jsonify({"message": "All doors unlocked successfully"}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error unlocking all doors: {str(e)}"}), 500


@app.route("/api/doors/bulk_operation", methods=['POST'])
@token_required
def bulk_door_operation(current_user):
    """Perform bulk door operations on selected rooms"""
    try:
        data = request.get_json()
        room_ids = data.get('room_ids', [])
        operation = data.get('operation')  # 'lock' or 'unlock'
        
        if not room_ids or not operation:
            return jsonify({"message": "Missing room_ids or operation"}), 400
        
        rooms = Room.query.filter(Room.id.in_(room_ids)).all()
        
        for room in rooms:
            if operation == 'lock':
                room.locked = True
                room.door_open = False
            elif operation == 'unlock':
                room.locked = False
                room.door_open = True
        
        db.session.commit()
        return jsonify({"message": f"Bulk {operation} operation completed successfully"}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error in bulk door operation: {str(e)}"}), 500


@app.route("/api/doors/toggle/<int:room_id>", methods=['POST'])
@token_required
def toggle_door_status(current_user, room_id):
    """Toggle door status (open/close) for a specific room"""
    try:
        room = Room.query.get(room_id)
        if not room:
            return jsonify({"message": "Room not found"}), 404
        
        # Toggle door status
        room.door_open = not room.door_open
        # If door is open, it should be unlocked
        if room.door_open:
            room.locked = False
        
        db.session.commit()
        return jsonify({
            "message": f"Door {'opened' if room.door_open else 'closed'} successfully",
            "door_open": room.door_open,
            "locked": room.locked
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Error toggling door status: {str(e)}"}), 500


# ---- FIRE EMERGENCY ENDPOINTS ----

@app.route("/api/emergency/fire_evacuation", methods=['POST'])
def fire_evacuation():
    """
    Emergency fire evacuation protocol:
    - Unlocks and opens all doors
    - Resets all room occupancy to vacant (assumes everyone evacuated)
    - Logs the emergency event
    """
    try:
        print("=" * 60)
        print("🔥 FIRE EMERGENCY EVACUATION INITIATED 🔥")
        print("=" * 60)
        
        # Get all rooms
        rooms = Room.query.all()
        
        # Open and unlock all doors, reset occupancy
        from datetime import datetime
        for room in rooms:
            room.locked = False
            room.door_open = True
            room.occupied = False  # Assume everyone evacuated
            room.occupant_status = 'out'  # Everyone is out
            room.last_activity = now_gmt2_naive()  # Mark evacuation time
            print(f"🚪 Room {room.number}: Door OPENED, Occupancy RESET to OUT")
        
        # Log the emergency event
        emergency_log = AccessLog(
            user_name="FIRE EMERGENCY SYSTEM",
            method="FIRE_SENSOR",
            status="emergency_evacuation",
            room_id=None
        )
        db.session.add(emergency_log)
        
        db.session.commit()
        
        # Verify occupancy reset
        occupied_count = Room.query.filter_by(occupied=True).count()
        
        print("✓ All doors opened for evacuation")
        print("✓ All occupancy reset - assuming full evacuation")
        print(f"✓ Current occupied rooms: {occupied_count} (should be 0)")
        print("=" * 60)
        
        return jsonify({
            "success": True,
            "message": "Fire evacuation protocol executed",
            "doors_opened": len(rooms),
            "occupancy_reset": True,
            "current_occupied": occupied_count,
            "all_rooms_vacant": occupied_count == 0
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"✗ Fire evacuation protocol failed: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"Error executing fire evacuation: {str(e)}"
        }), 500


@app.route("/api/emergency/reset_occupancy", methods=['POST'])
def reset_all_occupancy():
    """
    Reset all room occupancy to vacant.
    Used after fire evacuation or system reset.
    """
    try:
        rooms = Room.query.all()
        
        for room in rooms:
            room.occupied = False
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "All room occupancy reset to vacant",
            "rooms_reset": len(rooms)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Error resetting occupancy: {str(e)}"
        }), 500


# ---- VISITOR ALERTS & MONITORING ----

@app.route("/api/visitors/overdue_checkouts", methods=['GET'])
@token_required
def get_overdue_checkouts(current_user):
    """
    Get visitors who haven't checked out and their expiry has passed.
    These are visitors who should have left but didn't scan out.
    NOW WITH 10-SECOND ALERT: Shows alert if visitor hasn't checked in/out within 10 seconds.
    """
    try:
        now = now_gmt2_naive()
        
        # Find all visitors whose expiry has passed
        overdue_visitors = Visitor.query.filter(Visitor.expiry < now).all()
        
        alerts = []
        for visitor in overdue_visitors:
            # Calculate how long they're overdue
            overdue_duration = now - visitor.expiry
            overdue_seconds = int(overdue_duration.total_seconds())
            overdue_minutes = int(overdue_seconds / 60)
            
            room = Room.query.get(visitor.room_id) if visitor.room_id else None
            
            # Determine severity based on time
            if overdue_seconds >= 10:  # 10+ seconds overdue
                severity = "critical" if overdue_minutes > 60 else "high" if overdue_minutes > 5 else "medium"
                
                alerts.append({
                    "id": visitor.id,
                    "name": visitor.name,
                    "card_id": visitor.card_id,
                    "room_number": room.number if room else None,
                    "expiry": visitor.expiry.isoformat(),
                    "overdue_seconds": overdue_seconds,
                    "overdue_minutes": overdue_minutes,
                    "alert_message": f"{visitor.name} did not check out! Overdue by {overdue_minutes} min {overdue_seconds % 60} sec",
                    "severity": severity,
                    "real_time_alert": overdue_seconds < 60  # Real-time flag for first minute
                })
        
        return jsonify({
            "overdue_count": len(alerts),
            "alerts": alerts,
            "real_time_enabled": True
        }), 200
        
    except Exception as e:
        return jsonify({
            "message": f"Error fetching overdue checkouts: {str(e)}"
        }), 500


# ---- MINUTE-BY-MINUTE ACTIVITY REPORTS ----

@app.route("/api/visitors/realtime_status", methods=['GET'])
def get_realtime_visitor_status():
    """
    Real-time visitor status - can be called without authentication for live monitoring.
    Shows all visitors and their current status (in/out/overdue).
    Updates every few seconds for real-time alerts.
    """
    try:
        now = now_gmt2_naive()
        all_visitors = Visitor.query.all()
        
        visitor_statuses = []
        overdue_count = 0
        
        for visitor in all_visitors:
            room = Room.query.get(visitor.room_id) if visitor.room_id else None
            
            # Calculate time since registration
            time_remaining = visitor.expiry - now
            is_overdue = time_remaining.total_seconds() < 0
            
            if is_overdue:
                overdue_seconds = abs(int(time_remaining.total_seconds()))
                overdue_count += 1
                status = "overdue"
                alert_level = "critical" if overdue_seconds > 60 else "warning"
            else:
                overdue_seconds = 0
                remaining_seconds = int(time_remaining.total_seconds())
                
                # Check if visitor is in the room or out
                if room:
                    status = room.occupant_status  # 'in' or 'out'
                else:
                    status = "unknown"
                
                alert_level = "info"
            
            visitor_statuses.append({
                "id": visitor.id,
                "name": visitor.name,
                "room_number": room.number if room else None,
                "status": status,  # 'in', 'out', 'overdue', 'unknown'
                "expiry": visitor.expiry.isoformat(),
                "is_overdue": is_overdue,
                "overdue_seconds": overdue_seconds,
                "alert_level": alert_level,
                "card_active": AccessCard.query.filter_by(card_id=visitor.card_id, active=True).first() is not None
            })
        
        return jsonify({
            "timestamp": now.isoformat(),
            "total_visitors": len(all_visitors),
            "overdue_count": overdue_count,
            "visitors": visitor_statuses,
            "real_time_enabled": True
        }), 200
        
    except Exception as e:
        return jsonify({
            "error": f"Error fetching real-time status: {str(e)}"
        }), 500


@app.route("/api/reports/minute_activity", methods=['GET'])
@token_required
def get_minute_activity_report(current_user):
    """
    Get activity report for the last N minutes (default: last 60 minutes).
    Shows all entries and exits with timestamps.
    """
    try:
        from datetime import timedelta
        
        # Get minutes parameter (default to 60)
        minutes = request.args.get('minutes', 60, type=int)
        
        # Calculate time range
        end_time = now_gmt2_naive()
        start_time = end_time - timedelta(minutes=minutes)
        
        # Get all access logs in this time range
        logs = AccessLog.query.filter(
            AccessLog.time >= start_time,
            AccessLog.time <= end_time
        ).order_by(AccessLog.time.desc()).all()
        
        # Convert logs to activity list
        activities = []
        for log in logs:
            activity = {
                "id": log.id,
                "name": log.user_name,
                "method": log.method,
                "status": log.status,
                "time": log.time.strftime('%H:%M:%S'),
                "full_time": log.time.strftime('%Y-%m-%d %H:%M:%S'),
                "room_number": log.room.number if log.room else None,
                "room_id": log.room_id
            }
            activities.append(activity)
        
        return jsonify({
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
                "minutes": minutes
            },
            "total_activities": len(activities),
            "activities": activities
        }), 200
        
    except Exception as e:
        return jsonify({
            "message": f"Error generating activity report: {str(e)}"
        }), 500
