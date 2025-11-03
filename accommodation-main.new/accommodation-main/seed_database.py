#!/usr/bin/env python3
"""
Database Seeder for Accommodation Control System
This script populates the database with sample data for testing and development.
"""

from acom import app, db
from acom.models.models import User, Room, AccessLog, DailyReport, BlockedRFIDCard, AccessCard, CardUser, Visitor, LockStatus
from datetime import datetime, timedelta
import bcrypt
import random

def hash_password(password):
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def create_sample_rooms():
    """Create sample rooms for the accommodation system"""
    print("Creating sample rooms...")
    
    # Check existing rooms
    existing_rooms = Room.query.count()
    if existing_rooms > 0:
        print(f"ℹ️  {existing_rooms} rooms already exist")
        return
    
    # Create 20 rooms (1-20)
    for room_num in range(1, 21):
        # Randomly assign some rooms as occupied
        is_occupied = random.choice([True, False, False, False])  # 25% chance of being occupied
        is_locked = random.choice([True, False]) if is_occupied else False
        
        room = Room(
            number=room_num,
            occupied=is_occupied,
            locked=is_locked
        )
        db.session.add(room)
    
    print("✅ Created 20 sample rooms")

def create_sample_users():
    """Create sample users for the system"""
    print("Creating sample users...")
    
    # Check if admin user already exists
    if not User.query.filter_by(user_name='admin').first():
        admin_user = User(
            user_name='admin',
            _password_hash=hash_password('admin123'),
            role='admin'
        )
        db.session.add(admin_user)
        print("✅ Created admin user")
    else:
        print("ℹ️  Admin user already exists")
    
    # Create guard users
    guard_users = [
        ('guard1', 'guard123', 'guard'),
        ('guard2', 'guard123', 'guard'),
        ('security', 'security123', 'guard')
    ]
    
    for username, password, role in guard_users:
        if not User.query.filter_by(user_name=username).first():
            user = User(
                user_name=username,
                _password_hash=hash_password(password),
                role=role
            )
            db.session.add(user)
    
    print("✅ Created sample users (admin, guards)")

def create_sample_access_cards():
    """Create sample access cards and card users"""
    print("Creating sample access cards and users...")
    
    # Check if cards already exist
    existing_cards = AccessCard.query.count()
    if existing_cards > 0:
        print(f"ℹ️  {existing_cards} access cards already exist")
        return
    
    # Sample card users data
    card_users_data = [
        {
            'card_id': 'CARD001',
            'firstname': 'John',
            'lastname': 'Doe',
            'program': 'Computer Science',
            'schoolId': '2023-001'
        },
        {
            'card_id': 'CARD002',
            'firstname': 'Jane',
            'lastname': 'Smith',
            'program': 'Engineering',
            'schoolId': '2023-002'
        },
        {
            'card_id': 'CARD003',
            'firstname': 'Mike',
            'lastname': 'Johnson',
            'program': 'Business',
            'schoolId': '2023-003'
        },
        {
            'card_id': 'CARD004',
            'firstname': 'Sarah',
            'lastname': 'Wilson',
            'program': 'Medicine',
            'schoolId': '2023-004'
        },
        {
            'card_id': 'CARD005',
            'firstname': 'David',
            'lastname': 'Brown',
            'program': 'Law',
            'schoolId': '2023-005'
        }
    ]
    
    for user_data in card_users_data:
        # Create access card
        access_card = AccessCard(
            card_id=user_data['card_id'],
            issued_at=datetime.utcnow() - timedelta(days=random.randint(1, 30)),
            active=True
        )
        db.session.add(access_card)
        
        # Create card user
        card_user = CardUser(
            card_id=user_data['card_id'],
            firstname=user_data['firstname'],
            lastname=user_data['lastname'],
            prgram=user_data['program'],
            schoolId=user_data['schoolId']
        )
        db.session.add(card_user)
    
    print("✅ Created sample access cards and users")

def create_sample_access_logs():
    """Create sample access logs"""
    print("Creating sample access logs...")
    
    # Check if access logs already exist
    existing_logs = AccessLog.query.count()
    if existing_logs > 0:
        print(f"ℹ️  {existing_logs} access logs already exist")
        return
    
    # Get some rooms for access logs
    rooms = Room.query.limit(10).all()
    card_users = CardUser.query.all()
    
    if not rooms or not card_users:
        print("⚠️  No rooms or card users found, skipping access logs")
        return
    
    methods = ['RFID', 'Fingerprint', 'Keypad']
    statuses = ['granted', 'denied']
    
    # Create access logs for the past 7 days
    for day in range(7):
        date = datetime.utcnow() - timedelta(days=day)
        
        # Create 3-8 access logs per day
        num_logs = random.randint(3, 8)
        for _ in range(num_logs):
            user = random.choice(card_users)
            room = random.choice(rooms)
            method = random.choice(methods)
            status = random.choice(statuses)
            
            # Add some time variation within the day
            log_time = date + timedelta(
                hours=random.randint(6, 22),
                minutes=random.randint(0, 59)
            )
            
            access_log = AccessLog(
                user_name=f"{user.firstname} {user.lastname}",
                method=method,
                time=log_time,
                status=status,
                room_id=room.id
            )
            db.session.add(access_log)
    
    print("✅ Created sample access logs")

def create_sample_visitors():
    """Create sample visitors"""
    print("Creating sample visitors...")
    
    # Get some vacant rooms
    vacant_rooms = Room.query.filter_by(occupied=False).limit(5).all()
    
    visitor_names = [
        'Alice Johnson', 'Bob Miller', 'Carol Davis', 'Daniel Garcia', 'Emma Martinez'
    ]
    
    for i, name in enumerate(visitor_names):
        if i < len(vacant_rooms):
            # Create access card for visitor
            visitor_card_id = f'VISITOR{i+1:03d}'
            visitor_card = AccessCard(
                card_id=visitor_card_id,
                issued_at=datetime.utcnow(),
                active=True
            )
            db.session.add(visitor_card)
            
            # Create visitor
            visitor = Visitor(
                name=name,
                expiry=datetime.utcnow() + timedelta(days=random.randint(1, 7)),
                room_id=vacant_rooms[i].id,
                card_id=visitor_card_id
            )
            db.session.add(visitor)
            
            # Mark room as occupied
            vacant_rooms[i].occupied = True
    
    print("✅ Created sample visitors")

def create_sample_daily_reports():
    """Create sample daily reports"""
    print("Creating sample daily reports...")
    
    # Create reports for the past 7 days
    for day in range(7):
        report_date = datetime.utcnow() - timedelta(days=day)
        
        # Get room statistics for that day
        total_rooms = Room.query.count()
        occupied_rooms = Room.query.filter_by(occupied=True).count()
        
        # Count access logs for that day
        start_of_day = report_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        
        access_attempts = AccessLog.query.filter(
            AccessLog.time >= start_of_day,
            AccessLog.time < end_of_day
        ).count()
        
        # Count new visitors for that day
        new_visitors = Visitor.query.filter(
            Visitor.expiry >= start_of_day,
            Visitor.expiry < end_of_day
        ).count()
        
        daily_report = DailyReport(
            date=report_date,
            access_attempts=access_attempts,
            new_visitors=new_visitors,
            occupied_rooms=occupied_rooms,
            total_rooms=total_rooms,
            status='Completed'
        )
        db.session.add(daily_report)
    
    print("✅ Created sample daily reports")

def create_sample_blocked_cards():
    """Create sample blocked RFID cards"""
    print("Creating sample blocked RFID cards...")
    
    blocked_cards = ['BLOCKED001', 'BLOCKED002', 'EXPIRED001']
    
    for card_id in blocked_cards:
        blocked_card = BlockedRFIDCard(card_id=card_id)
        db.session.add(blocked_card)
    
    print("✅ Created sample blocked RFID cards")

def create_lock_status():
    """Create initial lock status"""
    print("Creating lock status...")
    
    lock_status = LockStatus(status=False)
    db.session.add(lock_status)
    
    print("✅ Created lock status")

def seed_database():
    """Main function to seed the database"""
    print("🌱 Starting database seeding...")
    
    with app.app_context():
        try:
            # Create all sample data
            create_sample_rooms()
            create_sample_users()
            create_sample_access_cards()
            create_sample_access_logs()
            create_sample_visitors()
            create_sample_daily_reports()
            create_sample_blocked_cards()
            create_lock_status()
            
            # Commit all changes
            db.session.commit()
            
            print("\n🎉 Database seeding completed successfully!")
            print("\n📊 Summary:")
            print(f"   • Rooms: {Room.query.count()}")
            print(f"   • Users: {User.query.count()}")
            print(f"   • Access Cards: {AccessCard.query.count()}")
            print(f"   • Card Users: {CardUser.query.count()}")
            print(f"   • Access Logs: {AccessLog.query.count()}")
            print(f"   • Visitors: {Visitor.query.count()}")
            print(f"   • Daily Reports: {DailyReport.query.count()}")
            print(f"   • Blocked Cards: {BlockedRFIDCard.query.count()}")
            
            print("\n🔑 Login Credentials:")
            print("   • Admin: admin / admin123")
            print("   • Guard: guard1 / guard123")
            print("   • Security: security / security123")
            
        except Exception as e:
            print(f"❌ Error during seeding: {e}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    seed_database()
