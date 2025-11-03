import sqlite3
import os

db_path = os.path.join('instance', 'acomo.db')

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if column exists
    cursor.execute("PRAGMA table_info(rooms)")
    columns = [row[1] for row in cursor.fetchall()]
    
    if 'door_open' not in columns:
        print("Adding door_open column to rooms table...")
        cursor.execute("ALTER TABLE rooms ADD COLUMN door_open BOOLEAN DEFAULT 0")
        conn.commit()
        print("Successfully added door_open column!")
    else:
        print("Column door_open already exists in rooms table")
    
    conn.close()
    print("Database migration completed successfully!")
    
except Exception as e:
    print(f"Error: {e}")
    if conn:
        conn.rollback()
        conn.close()

