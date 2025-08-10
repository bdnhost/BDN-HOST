#!/usr/bin/env python3
"""
Simple working Telegram bot that handles both messages and callbacks
"""

import os
import requests
import time
import json
import signal
import sys

class SimpleTelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            print("❌ Missing TELEGRAM_BOT_TOKEN")
            sys.exit(1)
        
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.offset = 0
        self.running = True
        
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        
        print(f"🤖 Simple Bot initialized")
    
    def stop(self, signum=None, frame=None):
        print("\n🛑 Stopping bot")
        self.running = False
    
    def send_message(self, chat_id, text, reply_markup=None):
        try:
            data = {'chat_id': chat_id, 'text': text, 'parse_mode': 'Markdown'}
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            
            response = requests.post(f"{self.api_url}/sendMessage", json=data, timeout=10)
            success = response.status_code == 200
            print(f"{'✅' if success else '❌'} Message sent: {success}")
            return success
        except Exception as e:
            print(f"❌ Send error: {e}")
            return False
    
    def answer_callback(self, callback_id, text=""):
        try:
            data = {'callback_query_id': callback_id, 'text': text}
            response = requests.post(f"{self.api_url}/answerCallbackQuery", json=data, timeout=5)
            success = response.status_code == 200
            print(f"{'✅' if success else '❌'} Callback answered: {success}")
            return success
        except Exception as e:
            print(f"❌ Callback answer error: {e}")
            return False
    
    def get_main_menu(self):
        return {
            'inline_keyboard': [
                [
                    {'text': '💬 הודעות', 'callback_data': 'messages'},
                    {'text': '👥 לידים', 'callback_data': 'leads'}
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
    
    def handle_message(self, message):
        chat_id = message['chat']['id']
        text = message.get('text', '').strip()
        user = message.get('from', {})
        username = user.get('first_name', 'Unknown')
        
        print(f"📨 {username}: {text}")
        
        if text in ['/start', '/menu']:
            welcome = f"""🤖 *שלום {username}!*

בוט SMS AI Dashboard
🔧 גרסה פשוטה ויציבה

⏰ {time.strftime('%H:%M:%S')}

💡 לחץ על הכפתורים או כתוב:
• /ping - בדיקה
• /help - עזרה"""
            
            self.send_message(chat_id, welcome, self.get_main_menu())
        
        elif text == '/ping':
            self.send_message(chat_id, f"🏓 Pong! {time.strftime('%H:%M:%S')}")
        
        elif text == '/help':
            help_text = """🆘 *עזרה*

פקודות זמינות:
• /start - התחלה
• /ping - בדיקה
• /help - עזרה

הכפתורים אמורים לעבוד עכשיו!"""
            self.send_message(chat_id, help_text, self.get_main_menu())
        
        else:
            reply = f"קיבלתי: {text}\nהכפתורים אמורים לעבוד!"
            self.send_message(chat_id, reply, self.get_main_menu())
    
    def handle_callback(self, callback):
        chat_id = callback['message']['chat']['id']
        data = callback['data']
        callback_id = callback['id']
        user = callback.get('from', {})
        username = user.get('first_name', 'Unknown')
        
        print(f"🔘 {username} clicked: {data}")
        
        # Answer callback immediately
        self.answer_callback(callback_id, f"מעבד {data}...")
        
        if data == 'main_menu':
            self.send_message(chat_id, "🏠 חזרה לתפריט ראשי", self.get_main_menu())
        
        elif data == 'messages':
            msg = f"""💬 *הודעות*

📊 נתונים:
• הודעות היום: 5
• הודעות השבוע: 23
• ממוצע יומי: 3.2

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [{'text': '🔄 רענון', 'callback_data': 'messages'}],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'leads':
            msg = f"""👥 *לידים*

📊 נתונים:
• לידים היום: 3
• לידים השבוע: 12
• המרה: 25%

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [{'text': '🔄 רענון', 'callback_data': 'leads'}],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'stats':
            msg = f"""📈 *סטטיסטיקות*

📊 ביצועים:
• הודעות: 23
• לידים: 12  
• קמפיינים: 2

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'tools':
            msg = f"""🔧 *כלים*

🛠️ כלים זמינים:
• בדיקת מערכת
• ניקוי נתונים
• גיבוי

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        else:
            self.send_message(chat_id, f"❓ לא מכיר: {data}", self.get_main_menu())
    
    def get_updates(self):
        try:
            params = {'offset': self.offset, 'timeout': 20, 'limit': 100}
            response = requests.get(f"{self.api_url}/getUpdates", params=params, timeout=25)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    return data.get('result', [])
            return []
        except Exception as e:
            print(f"❌ Get updates error: {e}")
            return []
    
    def run(self):
        print("🚀 Starting simple bot...")
        
        while self.running:
            try:
                updates = self.get_updates()
                
                if updates:
                    print(f"📬 Got {len(updates)} updates")
                
                for update in updates:
                    self.offset = update['update_id'] + 1
                    
                    if 'message' in update:
                        self.handle_message(update['message'])
                    elif 'callback_query' in update:
                        self.handle_callback(update['callback_query'])
                    else:
                        print(f"❓ Unknown update type: {list(update.keys())}")
                
                # Short sleep to prevent hammering
                if not updates:
                    time.sleep(0.5)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Bot error: {e}")
                time.sleep(2)
        
        print("🛑 Bot stopped")

if __name__ == '__main__':
    try:
        bot = SimpleTelegramBot()
        bot.run()
    except Exception as e:
        print(f"💥 Fatal error: {e}")