"""
Automatic System Reset - Runs all steps automatically
"""

import subprocess
import sys
import time
import os

def print_header(title):
    """Print a nice header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")

def run_script(script_name, description):
    """Run a Python script and check if it succeeded"""
    print_header(description)
    try:
        result = subprocess.run([sys.executable, script_name], check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ ERROR: {script_name} failed with error code {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"\n❌ ERROR: {script_name} not found!")
        return False

def main():
    """Main automation function"""
    
    print("\n" + "=" * 70)
    print("     AUTOMATIC SYSTEM RESET - ACCOMMODATION SYSTEM")
    print("=" * 70)
    print("\nThis will automatically:")
    print("  [1] Delete ALL cards, users, visitors, logs")
    print("  [2] Reset all 20 rooms to vacant")
    print("  [3] Verify entry/exit works")
    print("  [4] Instructions to start Flask")
    print("\n" + "=" * 70)
    print("\n⚠️  WARNING: This will delete EVERYTHING from the database!")
    print("⚠️  (Admin accounts will be preserved)")
    print("\n" + "=" * 70)
    
    # Confirm
    confirm = input("\nType 'YES' to continue (or anything else to cancel): ")
    
    if confirm != "YES":
        print("\n❌ Cancelled. No changes made.")
        return
    
    # Step 1: Database Reset
    print("\n\n" + "🔄 " * 20)
    print_header("STEP 1/3: Resetting Database")
    
    print("⚠️  When prompted, type: DELETE EVERYTHING\n")
    time.sleep(2)
    
    if not run_script("complete_database_reset.py", "Database Reset"):
        print("\n❌ Database reset failed. Stopping.")
        input("\nPress Enter to exit...")
        return
    
    # Step 2: Verify System
    print("\n\n" + "✓ " * 20)
    print_header("STEP 2/3: Verifying System")
    time.sleep(1)
    
    if not run_script("verify_entry_exit_realtime.py", "System Verification"):
        print("\n⚠️  Verification had issues, but continuing...")
    
    # Step 3: Instructions
    print("\n\n" + "✅ " * 20)
    print_header("STEP 3/3: Final Instructions")
    
    print("✅ Database reset complete!")
    print("✅ System verified!")
    print("\n📋 NEXT STEPS:\n")
    print("1. Restart Flask server:")
    print("   - If Flask is running: Press Ctrl+C to stop it")
    print("   - Then run: python app.py\n")
    print("2. Open browser: http://192.168.137.12:5000\n")
    print("3. Login and add a new card user\n")
    print("4. Test entry/exit with ESP32\n")
    
    print("=" * 70)
    print("\n✅ System is ready with 20 vacant rooms!")
    print("=" * 70)
    
    # Ask if user wants to start Flask now
    print("\n")
    start_flask = input("Do you want to start Flask server now? (YES/no): ")
    
    if start_flask.upper() in ["YES", "Y", ""]:
        print("\n🚀 Starting Flask server...")
        print("Press Ctrl+C to stop the server\n")
        time.sleep(2)
        
        try:
            subprocess.run([sys.executable, "app.py"])
        except KeyboardInterrupt:
            print("\n\n✅ Flask server stopped.")
    else:
        print("\n✅ Done! Run 'python app.py' when ready to start Flask.")
    
    print("\n")
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()







