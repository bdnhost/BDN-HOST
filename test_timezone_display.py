#!/usr/bin/env python3
"""
Test script to verify timezone display in the dashboard
"""

from services.datetime_service import now, format_timestamp
from datetime import datetime
import pytz

def test_timezone_consistency():
    """Test that timezone handling is consistent"""
    
    print("🕐 בדיקת עקביות זמנים במערכת:")
    print("=" * 50)
    
    # Current times
    israel_time = now()
    utc_time = datetime.utcnow()
    
    print(f"⏰ זמן ירושלים (שירות מרכזי): {israel_time}")
    print(f"🌍 זמן UTC: {utc_time}")
    print(f"📅 זמן מעוצב לתצוגה: {format_timestamp(israel_time)}")
    
    # Calculate difference
    time_diff = israel_time - utc_time
    hours_diff = time_diff.total_seconds() / 3600
    
    print(f"⚡ הפרש זמן: {hours_diff:.1f} שעות")
    
    # Test formatting
    test_timestamp = datetime(2025, 8, 10, 14, 30, 0)  # 2:30 PM
    formatted = format_timestamp(test_timestamp)
    print(f"🎯 דוגמה לפורמט: {test_timestamp} → {formatted}")
    
    # Verify Israel timezone
    israel_tz = pytz.timezone('Asia/Jerusalem')
    now_with_tz = datetime.now(israel_tz)
    offset = now_with_tz.utcoffset()
    
    print(f"🏛️  אזור זמן: Asia/Jerusalem")
    print(f"📍 היסט מ-UTC: {offset}")
    
    # Check if times are reasonable
    if 2.5 <= hours_diff <= 3.5:  # Israel is UTC+2 or UTC+3 depending on DST
        print("✅ הפרש הזמן תקין (Israel Standard/Daylight Time)")
    else:
        print("❌ הפרש זמן לא תקין!")
    
    return israel_time, utc_time, hours_diff

if __name__ == "__main__":
    test_timezone_consistency()