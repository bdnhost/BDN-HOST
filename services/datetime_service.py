import datetime
from datetime import datetime as dt, timedelta
from typing import Optional, Union
from config import Config


def get_israel_timezone():
    """Get the Israel timezone info"""
    return Config.TIMEZONE


def get_local_time(utc_time: Optional[Union[dt, str]] = None) -> dt:
    """
    Convert UTC time to local time (Israel time).
    
    Args:
        utc_time: The UTC datetime to convert. If None, uses current time.
    
    Returns:
        datetime: The local time (Israel time)
    """
    if utc_time is None:
        utc_time = dt.utcnow()
    
    # Handle string input
    if isinstance(utc_time, str):
        try:
            utc_time = dt.fromisoformat(utc_time.replace('Z', '+00:00'))
        except ValueError:
            try:
                utc_time = dt.strptime(utc_time, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                utc_time = dt.utcnow()
    
    # Add offset for Israel time (UTC+3)
    return utc_time + timedelta(hours=Config.TIMEZONE_OFFSET)


def get_utc_time(local_time: Optional[dt] = None) -> dt:
    """
    Convert local time (Israel time) to UTC time.
    
    Args:
        local_time: The local datetime to convert. If None, uses current time.
    
    Returns:
        datetime: The UTC time
    """
    if local_time is None:
        # Get current time in local timezone and convert back to UTC
        local_time = get_local_time()
    
    # Subtract offset for Israel time (UTC+3)
    return local_time - timedelta(hours=Config.TIMEZONE_OFFSET)


def format_timestamp(timestamp: Union[dt, str], format_str: str = "%Y-%m-%d %H:%M") -> str:
    """
    Format a timestamp for display in the local timezone.
    
    Args:
        timestamp: The timestamp to format (UTC)
        format_str: The format string to use
    
    Returns:
        str: The formatted timestamp string in local time
    """
    if isinstance(timestamp, str):
        try:
            timestamp = dt.fromisoformat(timestamp)
        except ValueError:
            # Try to parse as different format if isoformat fails
            timestamp = dt.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    
    # Convert to local time
    local_time = get_local_time(timestamp)
    
    return local_time.strftime(format_str)


def now() -> dt:
    """
    Get the current time in local timezone (Israel)
    
    Returns:
        datetime: Current time in Israel timezone
    """
    return get_local_time()


def today() -> datetime.date:
    """
    Get the current date in local timezone (Israel)
    
    Returns:
        date: Current date in Israel timezone
    """
    return now().date()
