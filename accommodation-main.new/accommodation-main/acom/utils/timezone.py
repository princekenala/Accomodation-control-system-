"""
Timezone Utility - GMT+2 (Central Africa Time / South Africa Time)
All datetime operations should use this module for consistency
"""

from datetime import datetime, timedelta
import pytz

# Define GMT+2 timezone (Central Africa Time / South Africa Time)
GMT_PLUS_2 = pytz.timezone('Africa/Johannesburg')  # GMT+2 (SAST)

def now_gmt2():
    """
    Get current datetime in GMT+2
    Returns timezone-aware datetime
    """
    return datetime.now(GMT_PLUS_2)

def now_gmt2_naive():
    """
    Get current datetime in GMT+2 (timezone-naive)
    Use this for database storage
    """
    return datetime.now(GMT_PLUS_2).replace(tzinfo=None)

def to_gmt2(dt):
    """
    Convert any datetime to GMT+2
    """
    if dt is None:
        return None
    
    # If timezone-naive, assume it's UTC and convert
    if dt.tzinfo is None:
        utc_dt = pytz.UTC.localize(dt)
        return utc_dt.astimezone(GMT_PLUS_2)
    
    # If already has timezone, convert to GMT+2
    return dt.astimezone(GMT_PLUS_2)

def format_gmt2(dt, format='%Y-%m-%d %H:%M:%S'):
    """
    Format datetime in GMT+2
    """
    if dt is None:
        return None
    
    gmt2_dt = to_gmt2(dt)
    return gmt2_dt.strftime(format)

def utc_to_gmt2_naive(utc_dt):
    """
    Convert UTC datetime to GMT+2 naive datetime
    Used for backward compatibility with existing database
    """
    if utc_dt is None:
        return None
    
    # Add 2 hours
    return utc_dt + timedelta(hours=2)

def gmt2_to_utc_naive(gmt2_dt):
    """
    Convert GMT+2 datetime to UTC naive datetime
    Used when sending to systems that expect UTC
    """
    if gmt2_dt is None:
        return None
    
    # Subtract 2 hours
    return gmt2_dt - timedelta(hours=2)







