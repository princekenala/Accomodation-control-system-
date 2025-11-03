"""
Database Fix Script
Adds missing room_id column to card_users table
"""

from acom import app, db
from acom.models.models import CardUser, Room
import sqlite3

def fix_card_users_table():
    """Add room_id column to card_users table if it doesn't exist"""
    with app.app_context():
        try:
            # Get database file path
            db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
            
            print(f"Database: {db_path}")
            print("=" * 50)
            
            # Connect to SQLite database
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Check if column exists
            cursor.execute("PRAGMA table_info(card_users)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            print(f"Current columns in card_users: {column_names}")
            
            if 'room_id' not in column_names:
                print("\n⚠ room_id column is MISSING")
                print("Adding room_id column...")
                
                # Add the room_id column
                cursor.execute("""
                    ALTER TABLE card_users 
                    ADD COLUMN room_id INTEGER
                """)
                
                conn.commit()
                print("✓ room_id column added successfully!")
                
                # Verify it was added
                cursor.execute("PRAGMA table_info(card_users)")
                columns = cursor.fetchall()
                column_names = [col[1] for col in columns]
                print(f"Updated columns: {column_names}")
                
            else:
                print("\n✓ room_id column already exists!")
            
            conn.close()
            
            print("=" * 50)
            print("✓ Database schema fixed!")
            print("\nYou can now add card users with room allocation.")
            
        except Exception as e:
            print(f"✗ Error fixing database: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    print("=" * 50)
    print("DATABASE SCHEMA FIX SCRIPT")
    print("Adding room_id column to card_users table")
    print("=" * 50)
    
    fix_card_users_table()

