"""
Timezone service for handling timezone conversions throughout the application.

This service provides utilities for working with timezones, particularly
for handling the conversion between UTC (system time) and local time (Asia/Jerusalem).
"""

import datetime
import logging
import pytz
from config import Config

# Configure logging
logger = logging.getLogger(__name__)

# Get timezone settings from config
TIMEZONE = Config.TIMEZONE  # 'Asia/Jerusalem'
TIMEZONE_OFFSET = Config.TIMEZONE_OFFSET  # 3 (hours)

# Initialize timezone objects
local_tz = pytz.timezone(TIMEZONE)
utc_tz = pytz.UTC


def get_current_local_time():
    """
    Get the current local time with timezone information.
    
    Returns:
        datetime: Current time in the local timezone (Asia/Jerusalem)
    """
    return datetime.datetime.now(local_tz)

def israel_now():
    """
    Get the current time in Israel timezone (Asia/Jerusalem).
    
    Returns:
        datetime: Current time in Israel timezone
    """
    return datetime.datetime.now(local_tz)


def get_current_utc_time():
    """
    Get the current UTC time with timezone information.
    
    Returns:
        datetime: Current time in UTC
    """
    return datetime.datetime.now(utc_tz)


def convert_utc_to_local(utc_time):
    """
    Convert a UTC datetime to local timezone.
    
    Args:
        utc_time (datetime): A datetime object in UTC
        
    Returns:
        datetime: The converted datetime in local timezone
    """
    # Ensure the input time has UTC timezone
    if utc_time.tzinfo is None:
        utc_time = utc_tz.localize(utc_time)
    elif utc_time.tzinfo != utc_tz:
        utc_time = utc_time.replace(tzinfo=utc_tz)
        
    # Convert to local timezone
    return utc_time.astimezone(local_tz)


def convert_local_to_utc(local_time):
    """
    Convert a local timezone datetime to UTC.
    
    Args:
        local_time (datetime): A datetime object in local timezone
        
    Returns:
        datetime: The converted datetime in UTC
    """
    # Ensure the input time has local timezone
    if local_time.tzinfo is None:
        local_time = local_tz.localize(local_time)
    elif local_time.tzinfo != local_tz:
        local_time = local_time.replace(tzinfo=local_tz)
        
    # Convert to UTC
    return local_time.astimezone(utc_tz)


def format_datetime(dt, format_str=None):
    """
    Format a datetime object according to the specified format.
    
    Args:
        dt (datetime): The datetime to format
        format_str (str, optional): Format string. Defaults to '%Y-%m-%d %H:%M:%S'.
        
    Returns:
        str: Formatted datetime string
    """
    if format_str is None:
        format_str = '%Y-%m-%d %H:%M:%S'
        
    # Make sure we have a datetime object
    if not isinstance(dt, datetime.datetime):
        logger.warning(f"Non-datetime object passed to format_datetime: {dt}")
        return str(dt)
        
    return dt.strftime(format_str)


def format_current_local_time(format_str=None):
    """
    Get and format current local time.
    
    Args:
        format_str (str, optional): Format string. Defaults to '%Y-%m-%d %H:%M:%S'.
        
    Returns:
        str: Formatted current local time string
    """
    return format_datetime(get_current_local_time(), format_str)


def format_timestamp_for_display(timestamp, format_str=None):
    """
    Format a timestamp (string or datetime) for display in local timezone.
    
    Args:
        timestamp: Timestamp to format (can be string or datetime)
        format_str (str, optional): Format string. Defaults to '%Y-%m-%d %H:%M:%S'.
        
    Returns:
        str: Formatted timestamp string in local timezone
    """
    # Handle None
    if timestamp is None:
        return None
        
    # Convert string timestamp to datetime
    if isinstance(timestamp, str):
        try:
            # Try to parse ISO format first
            timestamp = datetime.datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        except ValueError:
            try:
                # Fall back to other common formats
                formats = [
                    '%Y-%m-%d %H:%M:%S',
                    '%Y-%m-%d %H:%M:%S.%f',
                    '%Y-%m-%dT%H:%M:%S',
                    '%Y-%m-%dT%H:%M:%S.%f'
                ]
                for fmt in formats:
                    try:
                        timestamp = datetime.datetime.strptime(timestamp, fmt)
                        break
                    except ValueError:
                        continue
            except:
                logger.warning(f"Could not parse timestamp: {timestamp}")
                return timestamp
                
    # At this point, timestamp should be a datetime object
    if not isinstance(timestamp, datetime.datetime):
        logger.warning(f"Timestamp is not a datetime: {timestamp}")
        return str(timestamp)
        
    # If the timestamp doesn't have timezone info, assume it's UTC
    if timestamp.tzinfo is None:
        timestamp = utc_tz.localize(timestamp)
        
    # Convert to local time
    local_time = timestamp.astimezone(local_tz)
    
    # Format
    return format_datetime(local_time, format_str)