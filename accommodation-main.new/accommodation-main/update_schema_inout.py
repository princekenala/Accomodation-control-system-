"""
Database Schema Update
Adds occupant_status and last_activity columns to rooms table
"""

from acom import app, db
from datetime import datetime
import sqlite3

def update_schema():
    """Add new columns to rooms table"""
    with app.app_context():
        try:
            # Get database file path
            db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
            
            print("=" * 60)
            print("DATABASE SCHEMA UPDATE")
            print("Adding In/Out status tracking to rooms")
            print("=" * 60)
            print(f"\nDatabase: {db_path}")
            
            # Connect to SQLite database
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Check current columns
            cursor.execute("PRAGMA table_info(rooms)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            print(f"\nCurrent columns: {column_names}")
            
            # Add occupant_status column if not exists
            if 'occupant_status' not in column_names:
                print("\n➕ Adding 'occupant_status' column...")
                cursor.execute("""
                    ALTER TABLE rooms 
                    ADD COLUMN occupant_status VARCHAR(10) DEFAULT 'out'
                """)
                print("✓ occupant_status column added")
            else:
                print("\n✓ occupant_status column already exists")
            
            # Add last_activity column if not exists
            if 'last_activity' not in column_names:
                print("➕ Adding 'last_activity' column...")
                cursor.execute("""
                    ALTER TABLE rooms 
                    ADD COLUMN last_activity DATETIME
                """)
                # Set default timestamp for existing rows
                cursor.execute("""
                    UPDATE rooms 
                    SET last_activity = CURRENT_TIMESTAMP 
                    WHERE last_activity IS NULL
                """)
                print("✓ last_activity column added")
            else:
                print("✓ last_activity column already exists")
            
            conn.commit()
            
            # Verify columns were added
            cursor.execute("PRAGMA table_info(rooms)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            print(f"\n✅ Updated columns: {column_names}")
            
            conn.close()
            
            print("\n" + "=" * 60)
            print("✅ SCHEMA UPDATE COMPLETE!")
            print("=" * 60)
            print("\nNew features enabled:")
            print("✓ In/Out status tracking per room")
            print("✓ Last activity timestamps")
            print("✓ Real-time occupancy monitoring")
            
        except Exception as e:
            print(f"\n✗ Error updating schema: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    update_schema()

