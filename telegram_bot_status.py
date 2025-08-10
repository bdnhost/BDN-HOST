#!/usr/bin/env python3
"""
Check Telegram bot status and functionality
"""

import os
import subprocess
import requests

def check_bot_status():
    """Check if Telegram bot is running and functional"""
    print("🤖 Telegram Bot Status Check")
    print("=" * 40)
    
    # Check if bot process is running
    try:
        result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
        if 'simple_telegram_test.py' in result.stdout or 'python3 simple_telegram_test.py' in result.stdout:
            print("✅ Bot process is running")
            lines = result.stdout.split('\n')
            for line in lines:
                if ('simple_telegram_test.py' in line or 'python3 simple_telegram_test.py' in line) and 'grep' not in line:
                    pid = line.split()[1]
                    print(f"   PID: {pid}")
                    break
        else:
            print("❌ Bot process not found")
            return False
    except Exception as e:
        print(f"❌ Error checking process: {e}")
        return False
    
    # Check bot API connection
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if token:
        try:
            url = f"https://api.telegram.org/bot{token}/getMe"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    bot_info = data['result']
                    print(f"✅ Bot API connected")
                    print(f"   Username: @{bot_info['username']}")
                    print(f"   Name: {bot_info['first_name']}")
                else:
                    print(f"❌ Bot API error: {data.get('description')}")
                    return False
            else:
                print(f"❌ HTTP error: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Error connecting to bot API: {e}")
            return False
    else:
        print("❌ No bot token found")
        return False
    
    # Check log file
    try:
        with open('telegram_active.log', 'r') as f:
            logs = f.readlines()
            if logs:
                print(f"✅ Log file exists with {len(logs)} lines")
                recent_logs = logs[-3:]
                print("   Recent activity:")
                for log in recent_logs:
                    print(f"   {log.strip()}")
            else:
                print("⚠️ Log file is empty")
    except FileNotFoundError:
        print("⚠️ Log file not found")
    except Exception as e:
        print(f"❌ Error reading log: {e}")
    
    print("\n🎉 Bot is operational and ready for use!")
    print("📱 Send /start to @SMSKOBIBOT to test it")
    return True

if __name__ == '__main__':
    check_bot_status()