"""
Database Cleanup Script
Clears all access logs to restart monitoring
"""

from acom import app, db
from acom.models.models import AccessLog

def clear_access_logs():
    """Remove all access logs from the database"""
    with app.app_context():
        try:
            # Count existing logs
            log_count = AccessLog.query.count()
            
            print(f"Found {log_count} access logs in database")
            
            if log_count == 0:
                print("✓ No logs to delete")
                return
            
            # Delete all access logs
            deleted = AccessLog.query.delete()
            db.session.commit()
            
            print(f"✓ Successfully deleted {deleted} access logs")
            print("✓ Access log history cleared - Ready for fresh start!")
            
        except Exception as e:
            db.session.rollback()
            print(f"✗ Error clearing logs: {str(e)}")

if __name__ == "__main__":
    print("=" * 50)
    print("ACCESS LOG CLEANUP SCRIPT")
    print("=" * 50)
    
    confirmation = input("\n⚠ This will DELETE ALL access logs. Continue? (yes/no): ")
    
    if confirmation.lower() == 'yes':
        clear_access_logs()
    else:
        print("✗ Operation cancelled")

