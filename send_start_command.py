#!/usr/bin/env python3
"""
Send /start command to test the simple bot
"""

import os
import requests
import json

def send_start():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = "7467677359"  # Ko's chat ID
    
    message = "/start"
    
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': message
        }
        
        response = requests.post(url, json=data, timeout=10)
        
        if response.status_code == 200:
            print("✅ /start command sent!")
            return True
        else:
            print(f"❌ Failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == '__main__':
    send_start()