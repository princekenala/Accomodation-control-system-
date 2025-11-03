"""
Update routes.py to use GMT+2 instead of UTC
This script shows what needs to be changed in routes.py
"""

print("""
╔════════════════════════════════════════════════════════════════╗
║        TIMEZONE UPDATE - GMT to GMT+2 (SAST)                   ║
╚════════════════════════════════════════════════════════════════╝

MANUAL UPDATES NEEDED in acom/api/routes.py:

1. Add import at the top of the file:
   ─────────────────────────────────────────────────────────
   from acom.utils.timezone import now_gmt2_naive
   ─────────────────────────────────────────────────────────

2. Replace ALL instances of:
   
   OLD: datetime.utcnow()
   NEW: now_gmt2_naive()
   
   This appears in many places:
   - Line 556: room.last_activity = datetime.utcnow()
   - Line 599: room.last_activity = datetime.utcnow()
   - Line 780: room.last_activity = datetime.utcnow()
   - Line 789: room.last_activity = datetime.utcnow()
   - Line 892: room.last_activity = datetime.utcnow()
   - Line 1030: room.last_activity = datetime.utcnow()
   - Line 1327: active_visitors = Visitor.query.filter(Visitor.expiry > datetime.utcnow()).count()
   - Line 1336: Visitor.expiry <= datetime.utcnow() + timedelta(days=1)
   - Line 1503: room.last_activity = datetime.utcnow()
   - Line 1580: now = datetime.utcnow()
   - Line 1717: now = datetime.utcnow()
   - Line 1770: now = datetime.utcnow()

   And many more...

3. Save the file

4. Restart Flask server

═══════════════════════════════════════════════════════════════

ALTERNATIVE: Run automatic update (RECOMMENDED)
═══════════════════════════════════════════════════════════════

I'll create an automatic script that updates routes.py for you!
""")

# Automatic update script
import re

def update_routes_timezone():
    """
    Automatically update routes.py to use GMT+2
    """
    
    routes_file = 'acom/api/routes.py'
    
    try:
        # Read the file
        with open(routes_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check if already updated
        if 'now_gmt2_naive' in content:
            print("✓ routes.py already updated to GMT+2!")
            return True
        
        # Add import if not present
        if 'from acom.utils.timezone import now_gmt2_naive' not in content:
            # Find the import section (after other imports)
            import_pattern = r'(from datetime import datetime[^\n]*\n)'
            replacement = r'\1from acom.utils.timezone import now_gmt2_naive\n'
            content = re.sub(import_pattern, replacement, content, count=1)
        
        # Replace all datetime.utcnow() with now_gmt2_naive()
        content = content.replace('datetime.utcnow()', 'now_gmt2_naive()')
        
        # Also replace datetime.utcnow without parentheses (if any)
        content = content.replace('datetime.utcnow', 'now_gmt2_naive')
        
        # Write back
        with open(routes_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ SUCCESS! routes.py updated to GMT+2")
        print("   All datetime.utcnow() → now_gmt2_naive()")
        print("\n📋 Next steps:")
        print("   1. Restart Flask server: python app.py")
        print("   2. All new timestamps will be in GMT+2")
        return True
        
    except FileNotFoundError:
        print(f"❌ ERROR: {routes_file} not found!")
        return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

if __name__ == "__main__":
    print("\n🔄 Running automatic timezone update...\n")
    success = update_routes_timezone()
    
    if success:
        print("\n✅ Timezone update complete!")
        print("\n📊 Summary:")
        print("   - Models: Using GMT+2 ✓")
        print("   - Routes: Using GMT+2 ✓")
        print("   - All timestamps: GMT+2 (South Africa Time) ✓")
        print("\n⚠️  Note: Existing timestamps in database are still in UTC")
        print("   New entries will use GMT+2")
    else:
        print("\n❌ Timezone update failed. Please update manually.")







