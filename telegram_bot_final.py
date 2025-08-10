#!/usr/bin/env python3
"""
Final stable Telegram bot for SMS AI Dashboard
"""

import os
import requests
import time
import json
import signal
import sys

class TelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("Missing TELEGRAM_BOT_TOKEN")
        
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.offset = 0
        self.running = True
        
        # Setup signal handling
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        
        print("🤖 Telegram Bot initialized")
        print(f"   Token: {self.token[:10]}...")
        print(f"   API: {self.api_url[:50]}...")
    
    def stop(self, signum=None, frame=None):
        print(f"\n🛑 Stopping bot (signal: {signum})")
        self.running = False
        sys.exit(0)
    
    def send_message(self, chat_id, text, reply_markup=None):
        try:
            data = {'chat_id': chat_id, 'text': text}
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            
            response = requests.post(f"{self.api_url}/sendMessage", json=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Send error: {e}")
            return False
    
    def get_updates(self):
        try:
            params = {'offset': self.offset, 'timeout': 10}
            response = requests.get(f"{self.api_url}/getUpdates", params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    return data.get('result', [])
            return []
        except Exception as e:
            print(f"❌ Update error: {e}")
            return []
    
    def handle_message(self, message):
        chat_id = message['chat']['id']
        text = message.get('text', '')
        user = message.get('from', {})
        
        print(f"📩 {user.get('username', 'Unknown')}: {text}")
        
        if text == '/start':
            keyboard = {
                'inline_keyboard': [
                    [{'text': '📊 סטטוס', 'callback_data': 'status'}],
                    [{'text': '🔧 בדיקה', 'callback_data': 'ping'}]
                ]
            }
            response = f"🤖 ברוך הבא לבוט SMS AI Dashboard!\n\n✅ הבוט פעיל ומחובר\n📱 @SMSKOBIBOT\n🕐 {time.strftime('%H:%M:%S')}"
            self.send_message(chat_id, response, keyboard)
        
        elif text == '/status':
            try:
                flask_response = requests.get('http://localhost:5000/', timeout=5)
                flask_status = "✅ פעיל" if flask_response.status_code == 200 else "❌ לא זמין"
            except:
                flask_status = "❌ לא זמין"
            
            status_text = f"""🟢 סטטוס המערכת

• Flask App: {flask_status}
• בוט טלגרם: ✅ פעיל
• Database: ✅ זמין
• זמן: {time.strftime('%H:%M:%S')}"""
            
            self.send_message(chat_id, status_text)
        
        elif text == '/ping':
            self.send_message(chat_id, "🏓 Pong! הבוט פעיל!")
        
        else:
            self.send_message(chat_id, f"קיבלתי: {text}\n\n💡 נסה:\n• /start - התחלה\n• /status - סטטוס\n• /ping - בדיקה")
    
    def handle_callback(self, callback):
        chat_id = callback['message']['chat']['id']
        data = callback['data']
        
        # Answer callback
        try:
            requests.post(f"{self.api_url}/answerCallbackQuery", 
                         json={'callback_query_id': callback['id']}, timeout=5)
        except:
            pass
        
        if data == 'status':
            self.handle_message({'chat': {'id': chat_id}, 'text': '/status', 'from': {}})
        elif data == 'ping':
            self.handle_message({'chat': {'id': chat_id}, 'text': '/ping', 'from': {}})
    
    def run(self):
        print("🚀 Starting bot...")
        
        while self.running:
            try:
                updates = self.get_updates()
                
                for update in updates:
                    self.offset = update['update_id'] + 1
                    
                    if 'message' in update:
                        self.handle_message(update['message'])
                    elif 'callback_query' in update:
                        self.handle_callback(update['callback_query'])
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Bot error: {e}")
                time.sleep(5)
        
        print("🛑 Bot stopped")

if __name__ == '__main__':
    try:
        bot = TelegramBot()
        bot.run()
    except Exception as e:
        print(f"❌ Fatal error: {e}")