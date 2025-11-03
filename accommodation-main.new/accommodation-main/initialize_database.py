"""
Database Initialization Script
Creates all tables with proper schema including room_id
"""

from acom import app, db
from acom.models.models import User, Room, AccessLog, DailyReport, BlockedRFIDCard, AccessCard, CardUser, Visitor, LockStatus
import bcrypt

def initialize_database():
    """Initialize the database with all tables"""
    with app.app_context():
        try:
            print("=" * 60)
            print("DATABASE INITIALIZATION")
            print("=" * 60)
            
            # Drop all existing tables (fresh start)
            print("\n⚠ Dropping all existing tables...")
            db.drop_all()
            print("✓ All tables dropped")
            
            # Create all tables from models
            print("\n📦 Creating all tables from models...")
            db.create_all()
            print("✓ All tables created")
            
            # Verify tables were created
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            
            print(f"\n📋 Tables in database: {tables}")
            
            # Verify card_users has room_id
            if 'card_users' in tables:
                columns = [col['name'] for col in inspector.get_columns('card_users')]
                print(f"\n✓ card_users columns: {columns}")
                
                if 'room_id' in columns:
                    print("✓ room_id column exists in card_users!")
                else:
                    print("✗ room_id column MISSING from card_users!")
            
            # Verify rooms has In/Out status columns
            if 'rooms' in tables:
                room_columns = [col['name'] for col in inspector.get_columns('rooms')]
                print(f"\n✓ rooms columns: {room_columns}")
                
                if 'occupant_status' in room_columns and 'last_activity' in room_columns:
                    print("✓ In/Out status tracking columns exist!")
                else:
                    print("✗ In/Out status tracking columns MISSING!")
            
            # Create default admin user
            print("\n👤 Creating default admin user...")
            existing_admin = User.query.filter_by(user_name='admin').first()
            if not existing_admin:
                hashed_password = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                admin = User(user_name='admin', _password_hash=hashed_password, role='admin')
                db.session.add(admin)
                print("✓ Admin user created (username: admin, password: admin123)")
            else:
                print("✓ Admin user already exists")
            
            # Create default rooms (1-20)
            print("\n🚪 Creating default rooms...")
            existing_rooms = Room.query.count()
            if existing_rooms == 0:
                for i in range(1, 21):
                    room = Room(number=i, occupied=False, locked=False, door_open=False)
                    db.session.add(room)
                print("✓ Created 20 default rooms (1-20)")
            else:
                print(f"✓ {existing_rooms} rooms already exist")
            
            db.session.commit()
            
            print("\n" + "=" * 60)
            print("✅ DATABASE INITIALIZED SUCCESSFULLY!")
            print("=" * 60)
            print("\nYou can now:")
            print("1. Login with: admin / admin123")
            print("2. Add card users with room allocation")
            print("3. Add visitors")
            print("4. Test access control system")
            print("\n⚠ Note: All previous data has been cleared!")
            
        except Exception as e:
            print(f"\n✗ Error initializing database: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()

if __name__ == "__main__":
    initialize_database()

