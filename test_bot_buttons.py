#!/usr/bin/env python3
"""
Test bot buttons functionality
"""

import os
import requests
import json

def test_callback_button():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = "7467677359"  # Ko's chat ID
    
    # Send a message with callback buttons to test
    message = """🧪 *בדיקת כפתורים*

לחץ על הכפתורים למטה לבדוק שהם עובדים:"""
    
    keyboard = {
        'inline_keyboard': [
            [
                {'text': '👥 לידים', 'callback_data': 'leads'},
                {'text': '💬 הודעות', 'callback_data': 'messages'}
            ],
            [
                {'text': '📈 סטטיסטיקות', 'callback_data': 'stats'},
                {'text': '🔧 כלים', 'callback_data': 'tools'}
            ],
            [
                {'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}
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
            print("✅ Button test message sent!")
            return True
        else:
            print(f"❌ Failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == '__main__':
    test_callback_button()