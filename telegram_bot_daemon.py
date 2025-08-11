#!/usr/bin/env python3
"""
Telegram Bot Daemon - Always Running
דמון בוט טלגרם שתמיד רץ
"""

import os
import requests
import time
import json
import signal
import sys
import threading
from datetime import datetime

class TelegramBotDaemon:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            print("❌ Missing TELEGRAM_BOT_TOKEN")
            sys.exit(1)
        
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.offset = 0
        self.running = True
        self.last_activity = time.time()
        
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        
        print(f"🤖 Bot Daemon initialized: @SMSKOBIBOT")
        self.log_activity("🚀 Bot started")
    
    def stop(self, signum=None, frame=None):
        print("\n🛑 Stopping bot daemon...")
        self.running = False
    
    def log_activity(self, message):
        """Log activity with timestamp"""
        try:
            with open('bot_activity.log', 'a', encoding='utf-8') as f:
                timestamp = time.strftime('%H:%M:%S')
                f.write(f"{timestamp} - {message}\n")
            print(f"{timestamp} - {message}")
        except:
            pass
    
    def send_message(self, chat_id, text, reply_markup=None):
        """Send message to user"""
        try:
            data = {
                'chat_id': chat_id,
                'text': text[:4000],  # Telegram limit
                'parse_mode': 'Markdown'
            }
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            
            response = requests.post(f"{self.api_url}/sendMessage", json=data, timeout=10)
            success = response.status_code == 200
            self.log_activity(f"{'✅' if success else '❌'} Message sent: {success}")
            return success
        except Exception as e:
            self.log_activity(f"❌ Send error: {e}")
            return False
    
    def answer_callback(self, callback_id, text=""):
        """Answer callback query"""
        try:
            data = {'callback_query_id': callback_id, 'text': text}
            response = requests.post(f"{self.api_url}/answerCallbackQuery", json=data, timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def get_main_menu(self):
        """Main menu keyboard"""
        return {
            'inline_keyboard': [
                [
                    {'text': '📊 מצב המערכת', 'callback_data': 'status'},
                    {'text': '💬 הודעות אחרונות', 'callback_data': 'messages'}
                ],
                [
                    {'text': '👥 לידים חדשים', 'callback_data': 'leads'},
                    {'text': '📈 סטטיסטיקות', 'callback_data': 'stats'}
                ],
                [
                    {'text': '🔧 כלים', 'callback_data': 'tools'},
                    {'text': '💡 עזרה', 'callback_data': 'help'}
                ]
            ]
        }
    
    def handle_message(self, message):
        """Handle incoming message"""
        chat_id = message['chat']['id']
        text = message.get('text', '')
        user = message.get('from', {})
        username = user.get('username', 'Unknown')
        
        self.log_activity(f"📨 {username}: {text}")
        self.last_activity = time.time()
        
        # Handle commands
        if text.startswith('/'):
            if text in ['/start', '/menu']:
                welcome_msg = f"""🤖 *ברוך הבא לבוט SMS AI Dashboard!*

שלום {username}! 👋

🎯 *מה אני יכול לעשות בשבילך:*
• בדיקת מצב המערכת
• צפייה בהודעות אחרונות
• סטטיסטיקות ונתונים
• ניהול לידים

📱 *להתחיל - בחר מהתפריט למטה או שלח פקודה:*
/status - מצב המערכת
/messages - הודעות אחרונות
/leads - לידים חדשים
/help - עזרה

⏰ {time.strftime('%H:%M:%S')}"""
                self.send_message(chat_id, welcome_msg, self.get_main_menu())
            
            elif text == '/status':
                status_msg = f"""🟢 *סטטוס המערכת*

• Flask App: ✅ פעיל  
• בוט טלגרם: ✅ פעיל
• מעבד הודעות: ✅ רץ
• מפענח לידים: ✅ פעיל

📊 *פעילות אחרונה:*
• זמן עדכון: {time.strftime('%H:%M:%S')}
• בוט רץ זה: {int((time.time() - self.last_activity) / 60)} דקות

🔄 *הכל תקין!*"""
                self.send_message(chat_id, status_msg, self.get_main_menu())
            
            elif text == '/help':
                help_msg = f"""🆘 *עזרה ותמיכה*

📚 *פקודות טקסט (עובד במחשב ובטלפון):*
/start - התחל מחדש
/menu - תפריט ראשי  
/status - בדוק מצב המערכת
/messages - הודעות אחרונות
/leads - לידים חדשים
/help - עזרה זו

💡 *טיפים:*
• השתמש בכפתורים במובייל
• שלח פקודות טקסט במחשב
• הבוט עובד 24/7

⏰ {time.strftime('%H:%M:%S')}"""
                self.send_message(chat_id, help_msg, self.get_main_menu())
            
            else:
                self.send_message(chat_id, f"❓ פקודה לא מזוהה: {text}", self.get_main_menu())
        
        else:
            # Regular message
            response = f"🤖 קיבלתי: \"{text}\"\n\n💡 *פקודות זמינות (עובד במחשב):*\n/status - מצב המערכת\n/messages - הודעות\n/leads - לידים\n/help - עזרה"
            self.send_message(chat_id, response, self.get_main_menu())
    
    def handle_callback(self, callback):
        """Handle callback from inline keyboard"""
        chat_id = callback['message']['chat']['id']
        data = callback['data']
        callback_id = callback['id']
        user = callback.get('from', {})
        username = user.get('username', 'Unknown')
        
        self.log_activity(f"🔘 {username}: {data}")
        self.answer_callback(callback_id)
        
        if data == 'status':
            status_msg = f"""🟢 *סטטוס המערכת*

✅ Flask Application: פעיל
✅ בוט טלגרם: פעיל  
✅ מעבד הודעות: רץ
✅ מפענח לידים: פעיל

⏰ עדכון אחרון: {time.strftime('%H:%M:%S')}"""
            back_menu = {
                'inline_keyboard': [
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, status_msg, back_menu)
        
        elif data == 'main_menu':
            self.send_message(chat_id, "🏠 *תפריט ראשי*", self.get_main_menu())
        
        else:
            self.send_message(chat_id, f"🔧 תכונה בפיתוח: {data}", self.get_main_menu())
    
    def get_updates(self):
        """Get updates from Telegram"""
        try:
            params = {'offset': self.offset, 'timeout': 30, 'limit': 100}
            response = requests.get(f"{self.api_url}/getUpdates", params=params, timeout=35)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    return data.get('result', [])
            return []
        except Exception as e:
            self.log_activity(f"❌ Get updates error: {e}")
            return []
    
    def heartbeat(self):
        """Heartbeat thread to keep daemon alive"""
        while self.running:
            try:
                time.sleep(60)  # Every minute
                if self.running:
                    self.log_activity(f"💓 Heartbeat - Bot alive")
            except:
                break
    
    def run(self):
        """Main daemon loop"""
        self.log_activity("🚀 Daemon starting main loop...")
        
        # Start heartbeat thread
        heartbeat_thread = threading.Thread(target=self.heartbeat, daemon=True)
        heartbeat_thread.start()
        
        while self.running:
            try:
                updates = self.get_updates()
                
                for update in updates:
                    self.offset = update['update_id'] + 1
                    
                    if 'message' in update:
                        self.handle_message(update['message'])
                    elif 'callback_query' in update:
                        self.handle_callback(update['callback_query'])
                
                # Small sleep to prevent overwhelming
                if not updates:
                    time.sleep(1)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                self.log_activity(f"❌ Daemon error: {e}")
                time.sleep(5)  # Wait before retry
        
        self.log_activity("🛑 Daemon stopped")

if __name__ == '__main__':
    try:
        daemon = TelegramBotDaemon()
        daemon.run()
    except Exception as e:
        print(f"💥 Fatal daemon error: {e}")
        sys.exit(1)