#!/usr/bin/env python3
"""
Test timezone settings to ensure they're correctly applied.

This script outputs current time in both UTC and local timezone for verification.
"""

import os
import time
import datetime
import pytz

# Get the current timezone from environment, or use Jerusalem as default
tz_name = os.environ.get('TZ', 'Asia/Jerusalem')
print(f"Environment timezone setting: {tz_name}")

# Get current time in different formats
utc_now = datetime.datetime.now(pytz.UTC)
local_now = datetime.datetime.now()
local_tz = pytz.timezone(tz_name)
local_now_with_tz = local_tz.localize(datetime.datetime.now())

print("\nCurrent time in different formats:")
print(f"UTC time: {utc_now}")
print(f"Local time (timezone naive): {local_now}")
print(f"Local time with timezone: {local_now_with_tz}")
print(f"UTC converted to local: {utc_now.astimezone(local_tz)}")

# Check system timezone
print("\nSystem timezone information:")
print(f"time.tzname: {time.tzname}")
try:
    print(f"System timezone: {datetime.datetime.now().astimezone().tzinfo}")
except:
    print("Couldn't determine system timezone")

# Compare with timezone offset from UTC
utc_offset = datetime.datetime.now(pytz.timezone(tz_name)).utcoffset()
utc_offset_hours = utc_offset.total_seconds() / 3600
print(f"\nCurrent UTC offset for {tz_name}: {utc_offset_hours} hours")

# Show time difference for verification
print(f"\nTime difference test:")
print(f"If local TZ is Jerusalem (UTC+3):")
print(f"UTC time:          {utc_now.strftime('%H:%M:%S')}")
print(f"Expected local:    {(utc_now + datetime.timedelta(hours=3)).strftime('%H:%M:%S')}")
print(f"Actual local time: {local_now.strftime('%H:%M:%S')}")

# Import our timezone service
try:
    from services.timezone_service import get_current_local_time, format_current_local_time
    print("\nUsing our application's timezone service:")
    print(f"Current local time: {get_current_local_time()}")
    print(f"Formatted local time: {format_current_local_time()}")
except ImportError:
    print("\nApplication timezone service not available")

print("\nTimezone test complete!")