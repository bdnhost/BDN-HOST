#!/usr/bin/env python3
"""
סקריפט לבדיקת מצב מערכת טיפול עצמאי בהודעות ברקע
Background Message Handler Status Check Script
"""

import os
import sys
import time
import subprocess
import json
from datetime import datetime
from pathlib import Path

def check_background_handler_status():
    """בדיקת מצב מערכת הרקע"""
    print("🔍 בודק מצב מערכת טיפול עצמאי בהודעות ברקע...")
    print("🔍 Checking Background Message Handler System Status...\n")
    
    pid_file = "logs/background_handler.pid"
    log_file = "logs/background_handler.log"
    
    # בדיקת קיום קבצים
    if not os.path.exists(pid_file):
        print("❌ קובץ PID לא נמצא - המערכת לא פועלת")
        print("❌ PID file not found - system is not running")
        return False
    
    # קריאת PID
    try:
        with open(pid_file, 'r') as f:
            pid = int(f.read().strip())
        print(f"📋 PID: {pid}")
    except (ValueError, FileNotFoundError):
        print("❌ שגיאה בקריאת קובץ PID")
        print("❌ Error reading PID file")
        return False
    
    # בדיקת אם התהליך פועל
    try:
        os.kill(pid, 0)  # Signal 0 - check if process exists
        print("✅ התהליך פועל")
        print("✅ Process is running")
    except ProcessLookupError:
        print("❌ התהליך לא פועל")
        print("❌ Process is not running")
        return False
    
    # בדיקת קובץ הלוגים
    if os.path.exists(log_file):
        # גודל קובץ הלוג
        log_size = os.path.getsize(log_file)
        print(f"📄 גודל קובץ לוג: {log_size} בתים")
        print(f"📄 Log file size: {log_size} bytes")
        
        # זמן שינוי אחרון
        last_modified = os.path.getmtime(log_file)
        last_modified_time = datetime.fromtimestamp(last_modified)
        print(f"🕒 עדכון אחרון: {last_modified_time}")
        print(f"🕒 Last modified: {last_modified_time}")
        
        # הצגת שורות אחרונות מהלוג
        try:
            result = subprocess.run(['tail', '-10', log_file], 
                                  capture_output=True, text=True)
            if result.returncode == 0 and result.stdout:
                print("\n📋 10 שורות אחרונות מהלוג:")
                print("📋 Last 10 lines from log:")
                print("-" * 50)
                print(result.stdout)
                print("-" * 50)
        except Exception as e:
            print(f"⚠️ שגיאה בקריאת לוג: {e}")
            print(f"⚠️ Error reading log: {e}")
    
    else:
        print("⚠️ קובץ לוג לא נמצא")
        print("⚠️ Log file not found")
    
    # בדיקת פרטי התהליך
    try:
        result = subprocess.run(['ps', '-p', str(pid), '-o', 'pid,ppid,cmd'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("\n📋 פרטי התהליך:")
            print("📋 Process details:")
            print(result.stdout)
    except Exception as e:
        print(f"⚠️ שגיאה בקבלת פרטי התהליך: {e}")
    
    print("\n✅ מערכת טיפול הרקע פועלת כראוי!")
    print("✅ Background handler system is working properly!")
    return True

def show_control_commands():
    """הצגת פקודות שליטה במערכת"""
    print("\n🛠️ פקודות שליטה במערכת:")
    print("🛠️ System control commands:")
    print("-" * 40)
    print("🚀 התחלה: ./start_background_service.sh")
    print("🚀 Start: ./start_background_service.sh")
    print("")
    print("🛑 עצירה: ./stop_background_service.sh")
    print("🛑 Stop: ./stop_background_service.sh")
    print("")
    print("🔄 הפעלה מחדש:")
    print("🔄 Restart:")
    print("   ./stop_background_service.sh && ./start_background_service.sh")
    print("")
    print("📋 בדיקת סטטוס: python3 check_background_status.py")
    print("📋 Check status: python3 check_background_status.py")

def main():
    """פונקציה ראשית"""
    print("="*60)
    print("מערכת בדיקת מצב טיפול עצמאי בהודעות SMS ברקע")
    print("Background SMS Message Handler Status Check System")
    print("="*60)
    
    try:
        status = check_background_handler_status()
        show_control_commands()
        
        return 0 if status else 1
        
    except Exception as e:
        print(f"❌ שגיאה כללית: {e}")
        print(f"❌ General error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())