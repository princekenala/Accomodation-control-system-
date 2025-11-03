"""
Quick fix to extend all visitors' expiry times
"""

from acom import app, db
from acom.models.models import Visitor
from datetime import datetime, timedelta

def extend_visitor_expiry():
    """Extend all visitors' expiry by 24 hours"""
    with app.app_context():
        try:
            visitors = Visitor.query.all()
            
            if not visitors:
                print("No visitors found in database")
                return
            
            print(f"Found {len(visitors)} visitor(s)")
            print("=" * 50)
            
            for visitor in visitors:
                old_expiry = visitor.expiry
                # Extend expiry by 24 hours from now
                visitor.expiry = datetime.utcnow() + timedelta(hours=24)
                
                print(f"✓ {visitor.name}")
                print(f"  Old expiry: {old_expiry}")
                print(f"  New expiry: {visitor.expiry}")
                print()
            
            db.session.commit()
            
            print("=" * 50)
            print("✅ All visitor expiry times extended by 24 hours!")
            
        except Exception as e:
            print(f"✗ Error: {str(e)}")
            db.session.rollback()

if __name__ == "__main__":
    extend_visitor_expiry()

