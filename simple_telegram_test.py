#!/usr/bin/env python3
"""
Simple Telegram bot test - just to verify basic functionality
"""

import os
import requests
import time
import json

def main():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ No token found")
        return
    
    bot_url = f"https://api.telegram.org/bot{token}"
    
    print("🤖 Starting simple bot test...")
    print(f"Token: {token[:10]}...")
    
    offset = 0
    
    while True:
        try:
            # Get updates
            response = requests.get(f"{bot_url}/getUpdates", params={'offset': offset, 'timeout': 10})
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    updates = data.get('result', [])
                    
                    for update in updates:
                        offset = update['update_id'] + 1
                        
                        if 'message' in update:
                            message = update['message']
                            chat_id = message['chat']['id']
                            text = message.get('text', '')
                            user = message.get('from', {})
                            username = user.get('username', 'Unknown')
                            
                            print(f"📬 Message from @{username}: {text}")
                            
                            # Send response
                            if text == '/start':
                                reply = f"🤖 שלום! הבוט עובד!\n\nהתוכן: @SMSKOBIBOT פעיל ומחובר"
                            elif text == '/status':
                                reply = "✅ הבוט פועל כרגע ומחובר לטלגרם"
                            else:
                                reply = f"קיבלתי: {text}\nהבוט עובד!"
                            
                            # Send reply
                            send_response = requests.post(f"{bot_url}/sendMessage", json={
                                'chat_id': chat_id,
                                'text': reply
                            })
                            
                            if send_response.status_code == 200:
                                print(f"✅ Reply sent to {chat_id}")
                            else:
                                print(f"❌ Failed to send reply: {send_response.status_code}")
            
            time.sleep(1)
            
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(3)

if __name__ == '__main__':
    main()