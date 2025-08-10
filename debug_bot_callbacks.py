#!/usr/bin/env python3
"""
Debug bot callback queries
"""

import os
import requests
import time

def check_recent_updates():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    try:
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        params = {'limit': 10}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                updates = data.get('result', [])
                print(f"📬 Found {len(updates)} recent updates:")
                
                for update in updates[-5:]:  # Show last 5
                    update_id = update['update_id']
                    
                    if 'message' in update:
                        msg = update['message']
                        user = msg.get('from', {})
                        text = msg.get('text', '')
                        print(f"  📱 Message {update_id}: {user.get('first_name', 'Unknown')}: {text}")
                    
                    elif 'callback_query' in update:
                        callback = update['callback_query']
                        user = callback.get('from', {})
                        data = callback.get('data', '')
                        print(f"  🔘 Callback {update_id}: {user.get('first_name', 'Unknown')}: {data}")
                        
                        # Check if this callback was answered
                        callback_id = callback.get('id')
                        print(f"    Callback ID: {callback_id}")
                
                return True
            else:
                print(f"❌ API error: {data}")
        else:
            print(f"❌ HTTP error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    return False

if __name__ == '__main__':
    print("🔍 Checking recent Telegram updates...")
    check_recent_updates()