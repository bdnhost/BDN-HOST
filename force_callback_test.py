#!/usr/bin/env python3
"""
Force test callback by simulating it manually
"""

import os
import requests
import json

def simulate_callback():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    # Get recent updates to see the callback structure
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    params = {'limit': 3}
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        if data.get('ok'):
            updates = data.get('result', [])
            print(f"📬 Recent updates structure:")
            
            for update in updates[-2:]:
                print(f"\nUpdate ID: {update['update_id']}")
                print(f"Keys: {list(update.keys())}")
                
                if 'callback_query' in update:
                    callback = update['callback_query']
                    print(f"Callback keys: {list(callback.keys())}")
                    print(f"Callback data: {callback.get('data')}")
                    print(f"Callback ID: {callback.get('id')}")
                    
                    # Try to answer this callback manually
                    answer_url = f"https://api.telegram.org/bot{token}/answerCallbackQuery"
                    answer_data = {
                        'callback_query_id': callback['id'],
                        'text': 'בדיקה ידנית!'
                    }
                    
                    answer_response = requests.post(answer_url, json=answer_data, timeout=10)
                    print(f"Manual answer result: {answer_response.status_code}")
                    if answer_response.status_code == 200:
                        print("✅ Successfully answered callback manually")
                    else:
                        print(f"❌ Failed: {answer_response.text}")

if __name__ == '__main__':
    simulate_callback()