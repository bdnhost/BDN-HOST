#!/usr/bin/env python3
"""
Monitor telegram bot status and activity
"""

import os
import time
import subprocess

def monitor_bot():
    print("🔍 מעקב אחר פעילות הבוט...")
    
    while True:
        # Check if bot is running
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if 'telegram_bot_final.py' in result.stdout:
                print(f"✅ {time.strftime('%H:%M:%S')} - בוט פעיל")
            else:
                print(f"❌ {time.strftime('%H:%M:%S')} - בוט לא פעיל!")
                break
        except:
            print(f"⚠️ {time.strftime('%H:%M:%S')} - שגיאה בבדיקה")
        
        # Show recent activity
        try:
            with open('telegram_bot_activity.log', 'r', encoding='utf-8') as f:
                lines = f.readlines()
                if lines:
                    print(f"📱 פעילות אחרונה: {lines[-1].strip()}")
        except FileNotFoundError:
            print("📭 אין פעילות עדיין")
        except:
            pass
        
        time.sleep(5)

if __name__ == '__main__':
    try:
        monitor_bot()
    except KeyboardInterrupt:
        print("\n🛑 מעקב הופסק")