#!/usr/bin/env python3
"""
Debug script to check Telegram bot updates
"""
import os
import requests
import json
import time

def debug_bot():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ No bot token found")
        return
    
    print("🔍 Debugging Telegram Bot...")
    
    # Get recent updates
    try:
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                updates = data.get('result', [])
                print(f"📬 Found {len(updates)} updates")
                
                if updates:
                    print("\n📋 Recent Updates:")
                    for update in updates[-5:]:  # Show last 5 updates
                        update_id = update.get('update_id')
                        message = update.get('message', {})
                        if message:
                            text = message.get('text', 'No text')
                            user = message.get('from', {})
                            username = user.get('username', 'Unknown')
                            date = message.get('date', 0)
                            
                            print(f"  ID: {update_id}")
                            print(f"  User: @{username}")
                            print(f"  Text: {text}")
                            print(f"  Time: {time.ctime(date)}")
                            print("  ---")
                else:
                    print("📭 No recent updates found")
                
                return True
            else:
                print(f"❌ Bot API error: {data.get('description', 'Unknown error')}")
        else:
            print(f"❌ HTTP error: {response.status_code}")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    return False

if __name__ == "__main__":
    debug_bot()