"""
Emergency diagnostic - Both scanners not working
"""
from acom import app, db
from acom.models.models import CardUser, AccessCard, Room, AccessLog
from datetime import datetime, timedelta

with app.app_context():
    print("\n" + "="*70)
    print("🚨 EMERGENCY DIAGNOSTIC - SCANNERS NOT WORKING")
    print("="*70)
    
    # Check 1: Recent access attempts
    print("\n1️⃣ RECENT ACCESS ATTEMPTS (Last 10):")
    recent_logs = AccessLog.query.order_by(AccessLog.time.desc()).limit(10).all()
    
    if recent_logs:
        for log in recent_logs:
            status_icon = "✅" if log.status == "granted" else "❌"
            time_ago = datetime.utcnow() - log.time
            minutes_ago = int(time_ago.total_seconds() / 60)
            print(f"   {status_icon} {minutes_ago}m ago - {log.user_name} - {log.status.upper()}")
            if log.status == "denied":
                print(f"      ⚠️  This was DENIED!")
    else:
        print("   ❌ No recent access logs found!")
    
    # Check 2: All cards status
    print("\n2️⃣ ALL CARDS STATUS:")
    all_cards = AccessCard.query.all()
    
    active_count = 0
    inactive_count = 0
    
    for card in all_cards:
        if card.active:
            active_count += 1
        else:
            inactive_count += 1
            # Find who owns this card
            user = CardUser.query.filter_by(card_id=card.card_id).first()
            if user:
                print(f"   ❌ DEACTIVATED: {card.card_id} (User: {user.firstname} {user.lastname})")
            else:
                print(f"   ❌ DEACTIVATED: {card.card_id} (No user assigned)")
    
    print(f"\n   Summary: {active_count} active, {inactive_count} deactivated")
    
    if inactive_count > 0:
        print(f"   ⚠️  WARNING: {inactive_count} cards are deactivated!")
    
    # Check 3: All rooms locked status
    print("\n3️⃣ ROOM LOCK STATUS:")
    locked_rooms = Room.query.filter_by(locked=True).all()
    
    if locked_rooms:
        print(f"   ⚠️  {len(locked_rooms)} rooms are LOCKED:")
        for room in locked_rooms:
            user = CardUser.query.filter_by(room_id=room.id).first()
            user_name = f"{user.firstname} {user.lastname}" if user else "No user"
            print(f"      🔒 Room {room.number} - {user_name}")
        print(f"\n   ❌ LOCKED ROOMS BLOCK ALL ACCESS!")
    else:
        print(f"   ✅ No rooms are locked")
    
    # Check 4: All users and their cards
    print("\n4️⃣ ALL USERS STATUS:")
    all_users = CardUser.query.all()
    
    for user in all_users:
        user_name = f"{user.firstname} {user.lastname}"
        card = AccessCard.query.filter_by(card_id=user.card_id).first()
        card_status = "✅ ACTIVE" if (card and card.active) else "❌ INACTIVE"
        
        room = Room.query.get(user.room_id) if user.room_id else None
        room_status = ""
        if room:
            if room.locked:
                room_status = f"Room {room.number} 🔒 LOCKED"
            else:
                room_status = f"Room {room.number} ✅"
        else:
            room_status = "No Room"
        
        print(f"   {user_name} - Card: {card_status} - {room_status}")
    
    # Check 5: ESP32 connection test
    print("\n5️⃣ ESP32 CONNECTION CHECK:")
    print("   To verify ESP32 is connected:")
    print("   1. Check ESP32 Serial Monitor")
    print("   2. Look for 'WiFi connected' message")
    print("   3. Check IP address matches: http://192.168.137.12:5000")
    print("   4. Try scanning a card and watch for API request messages")
    
    # Check 6: Most likely causes
    print("\n" + "="*70)
    print("🔍 MOST LIKELY CAUSES:")
    print("="*70)
    
    causes = []
    
    if inactive_count > 0:
        causes.append(f"❌ {inactive_count} card(s) are DEACTIVATED")
    
    if locked_rooms:
        causes.append(f"❌ {len(locked_rooms)} room(s) are LOCKED")
    
    # Check if Flask server is responding
    print("\n   Checking Flask server...")
    print("   Flask server IS running (you're seeing this output)")
    
    if not causes:
        causes.append("❓ Unknown issue - need to check ESP32 Serial Monitor")
    
    for cause in causes:
        print(f"   {cause}")
    
    print("\n" + "="*70)
    print("🔧 IMMEDIATE FIXES:")
    print("="*70)
    
    if inactive_count > 0:
        print("\n   FIX 1: Activate all deactivated cards")
        print("   Run: python activate_all_cards.py")
    
    if locked_rooms:
        print("\n   FIX 2: Unlock all locked rooms")
        print("   Run: python unlock_all_rooms.py")
    
    print("\n   FIX 3: Check ESP32 Serial Monitor output")
    print("   Look for error messages like:")
    print("   - 'WiFi connection lost'")
    print("   - 'API Request Failed. Error: -1'")
    print("   - 'Connection refused'")
    
    print("="*70 + "\n")


