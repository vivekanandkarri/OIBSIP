"""
Date and time formatting utilities for the Weather Application.
Uses datetime objects with timezone offsets to render accurate local times.
"""

from datetime import datetime, timezone, timedelta

def get_local_datetime(timestamp: int, offset_seconds: int) -> datetime:
    """
    Get a timezone-aware datetime object adjusted for the location's offset.
    
    Args:
        timestamp (int): Unix UTC timestamp.
        offset_seconds (int): Timezone offset from UTC in seconds.
        
    Returns:
        datetime: Timezone-aware datetime object.
    """
    # Create timezone based on the offset in seconds
    tz = timezone(timedelta(seconds=offset_seconds))
    return datetime.fromtimestamp(timestamp, tz=tz)

def format_unix_time(timestamp: int, offset_seconds: int = 0, date_format: str = "%I:%M %p") -> str:
    """Format Unix timestamp to local time string."""
    dt = get_local_datetime(timestamp, offset_seconds)
    return dt.strftime(date_format)

def format_to_weekday(timestamp: int, offset_seconds: int = 0) -> str:
    """Format Unix timestamp to weekday name (e.g. 'Monday')."""
    dt = get_local_datetime(timestamp, offset_seconds)
    # Check if the day is today, tomorrow, etc.
    # To compare properly, compare their dates in local time
    local_today = datetime.now(timezone(timedelta(seconds=offset_seconds))).date()
    dt_date = dt.date()
    
    if dt_date == local_today:
        return "Today"
    elif dt_date == local_today + timedelta(days=1):
        return "Tomorrow"
    return dt.strftime("%A")

def format_to_hour(timestamp: int, offset_seconds: int = 0) -> str:
    """Format Unix timestamp to hour string (e.g. '04:00 PM' or 'Now')."""
    dt = get_local_datetime(timestamp, offset_seconds)
    current_time = datetime.now(timezone(timedelta(seconds=offset_seconds)))
    
    # If the difference is less than 30 mins, display 'Now'
    if abs((dt - current_time).total_seconds()) < 1800:
        return "Now"
        
    return dt.strftime("%I %p").lstrip('0')  # 4 PM instead of 04 PM

def format_date_long(timestamp: int, offset_seconds: int = 0) -> str:
    """Format Unix timestamp to long human-readable date (e.g. 'Monday, Jun 8, 2026')."""
    dt = get_local_datetime(timestamp, offset_seconds)
    return dt.strftime("%A, %b %d, %Y")
