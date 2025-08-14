import datetime
from datetime import datetime as dt, timedelta, date
from typing import Optional, Union
import pytz
from config import Config


def get_israel_timezone():
    """Get the Israel timezone info"""
    return pytz.timezone('Asia/Jerusalem')


def get_local_time(utc_time: Optional[Union[dt, str]] = None) -> dt:
    """
    Convert UTC time to local time (Israel time).
    
    Args:
        utc_time: The UTC datetime to convert. If None, uses current time.
    
    Returns:
        datetime: The local time (Israel time)
    """
    israel_tz = get_israel_timezone()
    
    if utc_time is None:
        # Get current time in Israel timezone directly
        return dt.now(israel_tz).replace(tzinfo=None)
    
    # Handle date objects - convert to datetime at midnight
    if isinstance(utc_time, date) and not isinstance(utc_time, dt):
        utc_time = dt.combine(utc_time, dt.min.time())
    
    # Handle string input
    if isinstance(utc_time, str):
        try:
            utc_time = dt.fromisoformat(utc_time.replace('Z', '+00:00'))
        except ValueError:
            try:
                utc_time = dt.strptime(utc_time, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                return dt.now(israel_tz).replace(tzinfo=None)
    
    # If utc_time is naive, assume it's UTC
    if utc_time.tzinfo is None:
        utc_time = pytz.UTC.localize(utc_time)
    
    # Convert to Israel timezone and remove timezone info for consistency
    return utc_time.astimezone(israel_tz).replace(tzinfo=None)


def get_utc_time(local_time: Optional[dt] = None) -> dt:
    """
    Convert local time (Israel time) to UTC time.
    
    Args:
        local_time: The local datetime to convert. If None, uses current time.
    
    Returns:
        datetime: The UTC time
    """
    israel_tz = get_israel_timezone()
    
    if local_time is None:
        # Get current time in Israel timezone and convert to UTC
        local_time = dt.now(israel_tz)
        return local_time.astimezone(pytz.UTC).replace(tzinfo=None)
    
    # If local_time is naive, assume it's Israel time
    if local_time.tzinfo is None:
        local_time = israel_tz.localize(local_time)
    
    # Convert to UTC and remove timezone info
    return local_time.astimezone(pytz.UTC).replace(tzinfo=None)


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
    israel_tz = get_israel_timezone()
    return dt.now(israel_tz).replace(tzinfo=None)


def today() -> datetime.date:
    """
    Get the current date in local timezone (Israel)
    
    Returns:
        date: Current date in Israel timezone
    """
    return now().date()
