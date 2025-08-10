#!/usr/bin/env python3
"""
Send a test message to verify bot is working
"""

import os
import requests
import json

def send_test_message():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ No token")
        return
    
    # Your chat ID (replace with actual)
    chat_id = "7467677359"  # Ko's chat ID from logs
    
    message = """🧪 *בדיקת בוט אוטומטית*

✅ הבוט פעיל ומחובר
🤖 @SMSKOBIBOT
⏰ זמן: """ + __import__('time').strftime('%H:%M:%S')
    
    keyboard = {
        'inline_keyboard': [
            [
                {'text': '📊 סטטוס', 'callback_data': 'status'},
                {'text': '🏠 תפריט', 'callback_data': 'main_menu'}
            ]
        ]
    }
    
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': message,
            'parse_mode': 'Markdown',
            'reply_markup': json.dumps(keyboard)
        }
        
        response = requests.post(url, json=data, timeout=10)
        
        if response.status_code == 200:
            print("✅ Test message sent successfully!")
            return True
        else:
            print(f"❌ Send failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == '__main__':
    send_test_message()