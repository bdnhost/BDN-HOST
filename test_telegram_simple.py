#!/usr/bin/env python3
"""
Simple telegram bot test to verify connection
"""

import os
import requests
import time

def test_bot():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ No TELEGRAM_BOT_TOKEN found")
        return False
    
    print(f"🔍 Testing bot with token: {token[:10]}...")
    
    # Test getMe
    try:
        url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                bot_info = data['result']
                print(f"✅ Bot active: @{bot_info['username']}")
                print(f"   Name: {bot_info['first_name']}")
                print(f"   ID: {bot_info['id']}")
                return True
            else:
                print(f"❌ Bot API error: {data}")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return False

def get_updates():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    try:
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                updates = data.get('result', [])
                print(f"📬 Found {len(updates)} updates")
                for update in updates[-3:]:  # Show last 3
                    if 'message' in update:
                        msg = update['message']
                        user = msg.get('from', {})
                        text = msg.get('text', '')
                        print(f"   📱 {user.get('first_name', 'Unknown')}: {text}")
                return True
            else:
                print(f"❌ Updates error: {data}")
        else:
            print(f"❌ HTTP error: {response.status_code}")
    except Exception as e:
        print(f"❌ Error getting updates: {e}")
    
    return False

if __name__ == '__main__':
    print("🤖 Testing Telegram Bot...")
    
    if test_bot():
        print("🤖 Polling mode (no webhook)")
        get_updates()
        print("\n📋 Bot ready to receive messages!")
        print("   Send /start to your bot to test it")
    else:
        print("❌ Bot test failed")