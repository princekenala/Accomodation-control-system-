"""
Database Cleanup Script
Removes all cards and users EXCEPT Room 5
Leaves all rooms vacant and available for new occupants
"""

from acom import app, db
from acom.models.models import AccessCard, CardUser, Visitor, Room, AccessLog
from datetime import datetime

def clear_database_except_room5():
    """
    Clear all cards, users, and visitors from the system
    EXCEPT the user in Room 5
    Leave all rooms vacant and available
    """
    
    with app.app_context():
        print("=" * 70)
        print("🔄 DATABASE CLEANUP - PRESERVING ROOM 5")
        print("=" * 70)
        
        try:
            # Step 1: Find Room 5 and its occupant
            room5 = Room.query.filter_by(number=5).first()
            
            if not room5:
                print("⚠️  Room 5 not found! Creating it...")
                room5 = Room(number=5, occupied=False, locked=False)
                db.session.add(room5)
                db.session.commit()
            
            # Find user in Room 5 (if any)
            room5_user = CardUser.query.filter_by(room_id=room5.id).first()
            room5_card_id = None
            
            if room5_user:
                room5_card_id = room5_user.card_id
                print(f"✓ Found Room 5 occupant: {room5_user.firstname} {room5_user.lastname}")
                print(f"✓ Card ID: {room5_card_id}")
                print(f"✓ School ID: {room5_user.schoolId}")
            else:
                print("⚠️  No occupant in Room 5 - will preserve room only")
            
            # Step 2: Delete all visitors
            print("\n📋 Removing visitors...")
            visitors = Visitor.query.all()
            visitor_count = len(visitors)
            
            for visitor in visitors:
                # Delete visitor's card
                if visitor.card_id:
                    visitor_card = AccessCard.query.filter_by(card_id=visitor.card_id).first()
                    if visitor_card:
                        db.session.delete(visitor_card)
                
                db.session.delete(visitor)
            
            print(f"✓ Removed {visitor_count} visitors")
            
            # Step 3: Delete all card users EXCEPT Room 5
            print("\n📋 Removing card users (except Room 5)...")
            all_users = CardUser.query.all()
            removed_users = 0
            
            for user in all_users:
                # Skip Room 5 user
                if room5_user and user.id == room5_user.id:
                    print(f"  ⊳ Preserving: {user.firstname} {user.lastname} (Room 5)")
                    continue
                
                # Delete user's card
                if user.card_id:
                    user_card = AccessCard.query.filter_by(card_id=user.card_id).first()
                    if user_card:
                        db.session.delete(user_card)
                
                print(f"  ✗ Removing: {user.firstname} {user.lastname}")
                db.session.delete(user)
                removed_users += 1
            
            print(f"✓ Removed {removed_users} card users")
            
            # Step 4: Remove orphaned access cards (cards not belonging to anyone)
            print("\n📋 Removing orphaned access cards...")
            all_cards = AccessCard.query.all()
            orphaned_cards = 0
            
            for card in all_cards:
                # Skip Room 5 card
                if room5_card_id and card.card_id == room5_card_id:
                    print(f"  ⊳ Preserving: {card.card_id} (Room 5)")
                    continue
                
                # Check if card belongs to any user or visitor
                has_user = CardUser.query.filter_by(card_id=card.card_id).first()
                has_visitor = Visitor.query.filter_by(card_id=card.card_id).first()
                
                if not has_user and not has_visitor:
                    print(f"  ✗ Removing orphaned card: {card.card_id}")
                    db.session.delete(card)
                    orphaned_cards += 1
            
            print(f"✓ Removed {orphaned_cards} orphaned cards")
            
            # Step 5: Set all rooms to vacant (except Room 5 if it has occupant)
            print("\n📋 Setting all rooms to vacant...")
            all_rooms = Room.query.all()
            
            for room in all_rooms:
                if room5_user and room.id == room5.id:
                    # Keep Room 5 occupied if it has a user
                    room.occupied = True
                    room.occupant_status = 'out'
                    room.locked = False
                    room.door_open = False
                    room.last_activity = datetime.utcnow()
                    print(f"  ⊳ Room {room.number}: OCCUPIED (preserved)")
                else:
                    # Set all other rooms to vacant
                    room.occupied = False
                    room.occupant_status = 'out'
                    room.locked = False
                    room.door_open = False
                    room.last_activity = datetime.utcnow()
                    print(f"  ✓ Room {room.number}: VACANT (available)")
            
            # Step 6: Clear access logs (optional - comment out if you want to keep history)
            # print("\n📋 Clearing access logs...")
            # AccessLog.query.delete()
            # print("✓ Access logs cleared")
            
            # Commit all changes
            db.session.commit()
            
            print("\n" + "=" * 70)
            print("✅ DATABASE CLEANUP COMPLETE!")
            print("=" * 70)
            
            # Summary
            print("\n📊 SUMMARY:")
            print(f"  Total Visitors Removed: {visitor_count}")
            print(f"  Total Card Users Removed: {removed_users}")
            print(f"  Total Orphaned Cards Removed: {orphaned_cards}")
            
            if room5_user:
                print(f"\n✓ PRESERVED:")
                print(f"  Room: 5")
                print(f"  User: {room5_user.firstname} {room5_user.lastname}")
                print(f"  School ID: {room5_user.schoolId}")
                print(f"  Card ID: {room5_card_id}")
            
            # Count available rooms
            available_rooms = Room.query.filter_by(occupied=False).count()
            total_rooms = Room.query.count()
            
            print(f"\n📍 ROOM STATUS:")
            print(f"  Total Rooms: {total_rooms}")
            print(f"  Available Rooms: {available_rooms}")
            print(f"  Occupied Rooms: {total_rooms - available_rooms}")
            
            print("\n✅ System is ready for fresh entries!")
            print("=" * 70)
            
        except Exception as e:
            db.session.rollback()
            print("\n❌ ERROR occurred:")
            print(f"  {str(e)}")
            print("\n⚠️  Database rolled back - no changes made")
            return False
        
        return True


if __name__ == "__main__":
    print("\n⚠️  WARNING: This will delete all users and cards except Room 5!")
    print("⚠️  This action cannot be undone!\n")
    
    confirm = input("Type 'YES' to confirm: ")
    
    if confirm == "YES":
        success = clear_database_except_room5()
        
        if success:
            print("\n✅ Done! You can now start fresh with new entries.")
            print("✅ Room 5 and its occupant have been preserved.")
        else:
            print("\n❌ Cleanup failed. Check the error message above.")
    else:
        print("\n❌ Cleanup cancelled. No changes made.")







