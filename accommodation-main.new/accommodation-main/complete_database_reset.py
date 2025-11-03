"""
COMPLETE DATABASE RESET
Removes EVERYTHING from the system:
- All card users
- All visitors
- All access cards
- All access logs
- All daily reports
Leaves all 20 rooms vacant and ready for fresh entries
"""

from acom import app, db
from acom.models.models import AccessCard, CardUser, Visitor, Room, AccessLog, DailyReport, User
from datetime import datetime

def complete_database_reset():
    """
    Complete database cleanup - removes EVERYTHING
    Leaves system ready for fresh card registration
    """
    
    with app.app_context():
        print("=" * 70)
        print("🔥 COMPLETE DATABASE RESET - REMOVING EVERYTHING")
        print("=" * 70)
        print("⚠️  This will delete:")
        print("   - All card users")
        print("   - All visitors")
        print("   - All access cards")
        print("   - All access logs")
        print("   - All daily reports")
        print("\n✅ This will preserve:")
        print("   - Admin accounts (for login)")
        print("   - Room records (set to vacant)")
        print("=" * 70)
        
        try:
            # Step 1: Count what we're about to delete
            users_count = CardUser.query.count()
            visitors_count = Visitor.query.count()
            cards_count = AccessCard.query.count()
            logs_count = AccessLog.query.count()
            reports_count = DailyReport.query.count()
            
            print(f"\n📊 Current Database:")
            print(f"   Card Users: {users_count}")
            print(f"   Visitors: {visitors_count}")
            print(f"   Access Cards: {cards_count}")
            print(f"   Access Logs: {logs_count}")
            print(f"   Daily Reports: {reports_count}")
            
            # Step 2: Delete all visitors
            print("\n🗑️  Deleting all visitors...")
            Visitor.query.delete()
            print(f"   ✓ Deleted {visitors_count} visitors")
            
            # Step 3: Delete all card users
            print("\n🗑️  Deleting all card users...")
            CardUser.query.delete()
            print(f"   ✓ Deleted {users_count} card users")
            
            # Step 4: Delete all access cards
            print("\n🗑️  Deleting all access cards...")
            AccessCard.query.delete()
            print(f"   ✓ Deleted {cards_count} access cards")
            
            # Step 5: Delete all access logs
            print("\n🗑️  Deleting all access logs...")
            AccessLog.query.delete()
            print(f"   ✓ Deleted {logs_count} access logs")
            
            # Step 6: Delete all daily reports
            print("\n🗑️  Deleting all daily reports...")
            DailyReport.query.delete()
            print(f"   ✓ Deleted {reports_count} daily reports")
            
            # Step 7: Reset all rooms to vacant
            print("\n🔄 Resetting all rooms to vacant...")
            all_rooms = Room.query.all()
            
            for room in all_rooms:
                room.occupied = False
                room.occupant_status = 'out'
                room.locked = False
                room.door_open = False
                room.last_activity = datetime.utcnow()
            
            print(f"   ✓ Reset {len(all_rooms)} rooms to vacant")
            
            # Step 8: Verify we have 20 rooms (create if needed)
            room_count = Room.query.count()
            
            if room_count < 20:
                print(f"\n📍 Creating additional rooms (current: {room_count}, target: 20)...")
                for i in range(room_count + 1, 21):
                    new_room = Room(
                        number=i,
                        occupied=False,
                        locked=False,
                        door_open=False,
                        occupant_status='out',
                        last_activity=datetime.utcnow()
                    )
                    db.session.add(new_room)
                    print(f"   ✓ Created Room {i}")
                
                print(f"   ✓ Total rooms now: 20")
            else:
                print(f"\n📍 All {room_count} rooms verified")
            
            # Commit all changes
            db.session.commit()
            
            print("\n" + "=" * 70)
            print("✅ COMPLETE DATABASE RESET SUCCESSFUL!")
            print("=" * 70)
            
            # Final verification
            print("\n📊 FINAL DATABASE STATE:")
            print(f"   Card Users: {CardUser.query.count()}")
            print(f"   Visitors: {Visitor.query.count()}")
            print(f"   Access Cards: {AccessCard.query.count()}")
            print(f"   Access Logs: {AccessLog.query.count()}")
            print(f"   Daily Reports: {DailyReport.query.count()}")
            print(f"   Total Rooms: {Room.query.count()}")
            print(f"   Available Rooms: {Room.query.filter_by(occupied=False).count()}")
            print(f"   Occupied Rooms: {Room.query.filter_by(occupied=True).count()}")
            print(f"   Admin Accounts: {User.query.count()} (preserved)")
            
            print("\n✅ System is completely clean and ready!")
            print("✅ All 20 rooms are available for new entries!")
            print("✅ You can now register cards fresh!")
            print("=" * 70)
            
        except Exception as e:
            db.session.rollback()
            print("\n❌ ERROR occurred:")
            print(f"  {str(e)}")
            import traceback
            traceback.print_exc()
            print("\n⚠️  Database rolled back - no changes made")
            return False
        
        return True


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("⚠️⚠️⚠️  COMPLETE DATABASE RESET  ⚠️⚠️⚠️")
    print("=" * 70)
    print("\nThis will DELETE:")
    print("  ✗ ALL card users")
    print("  ✗ ALL visitors")
    print("  ✗ ALL access cards")
    print("  ✗ ALL access logs")
    print("  ✗ ALL daily reports")
    print("\nThis will KEEP:")
    print("  ✓ Admin accounts (for login)")
    print("  ✓ 20 room records (set to vacant)")
    print("\n⚠️  THIS ACTION CANNOT BE UNDONE!")
    print("=" * 70)
    
    confirm = input("\nType 'DELETE EVERYTHING' to confirm: ")
    
    if confirm == "DELETE EVERYTHING":
        success = complete_database_reset()
        
        if success:
            print("\n✅ Database reset complete!")
            print("✅ All 20 rooms are vacant and available!")
            print("✅ Ready to register new cards!")
            print("\n📋 Next Steps:")
            print("  1. Restart Flask server: python app.py")
            print("  2. Go to dashboard and add new card users")
            print("  3. Test entry/exit with new cards")
        else:
            print("\n❌ Reset failed. Check the error message above.")
    else:
        print("\n❌ Reset cancelled. No changes made.")
        print("   (You need to type exactly: DELETE EVERYTHING)")







