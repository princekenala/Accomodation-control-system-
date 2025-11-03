"""
Migration script to add room_id column to card_users table
"""
from acom import app, db
from sqlalchemy import text

def add_room_id_column():
    with app.app_context():
        try:
            # Check if column exists
            result = db.session.execute(text("PRAGMA table_info(card_users)"))
            columns = [row[1] for row in result]
            
            if 'room_id' not in columns:
                print("Adding room_id column to card_users table...")
                db.session.execute(text("ALTER TABLE card_users ADD COLUMN room_id INTEGER"))
                db.session.commit()
                print("[SUCCESS] Successfully added room_id column to card_users table")
            else:
                print("[INFO] room_id column already exists in card_users table")
                
        except Exception as e:
            print(f"[ERROR] Error: {e}")
            db.session.rollback()

if __name__ == "__main__":
    add_room_id_column()

