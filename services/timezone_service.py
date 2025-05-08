"""
Timezone service for the application.

This module provides functions to handle timezone conversions between UTC and local time.
"""

import os
import pytz
from datetime import datetime
from config import Config

# Use the timezone settings from Config
DEFAULT_TIMEZONE = pytz.timezone(Config.TIMEZONE)
TIMEZONE_OFFSET = Config.TIMEZONE_OFFSET  # Hours ahead of UTC


def get_current_local_time():
    """
    Get the current time in the local timezone (e.g., Asia/Jerusalem).
    
    Returns:
        datetime: Current datetime in local timezone
    """
    utc_now = datetime.now(pytz.UTC)
    return utc_now.astimezone(DEFAULT_TIMEZONE)


def convert_utc_to_local(utc_datetime):
    """
    Convert a UTC datetime to local timezone.
    
    Args:
        utc_datetime (datetime): Datetime in UTC
        
    Returns:
        datetime: Datetime in local timezone
    """
    if utc_datetime.tzinfo is None:
        # If datetime doesn't have timezone info, assume it's UTC
        utc_datetime = utc_datetime.replace(tzinfo=pytz.UTC)
    return utc_datetime.astimezone(DEFAULT_TIMEZONE)


def convert_local_to_utc(local_datetime):
    """
    Convert a local timezone datetime to UTC.
    
    Args:
        local_datetime (datetime): Datetime in local timezone
        
    Returns:
        datetime: Datetime in UTC
    """
    if local_datetime.tzinfo is None:
        # If datetime doesn't have timezone info, assume it's local time
        local_datetime = DEFAULT_TIMEZONE.localize(local_datetime)
    return local_datetime.astimezone(pytz.UTC)


def format_datetime(dt, format_str="%Y-%m-%d %H:%M:%S"):
    """
    Format a datetime object as a string.
    
    Args:
        dt (datetime): Datetime object to format
        format_str (str): Format string
        
    Returns:
        str: Formatted datetime string
    """
    return dt.strftime(format_str)


def format_current_local_time(format_str="%Y-%m-%d %H:%M:%S"):
    """
    Get the current local time as a formatted string.
    
    Args:
        format_str (str): Format string
        
    Returns:
        str: Formatted current local time
    """
    return format_datetime(get_current_local_time(), format_str)