#!/usr/bin/env python3
"""
Telegram Bot Thread - Optimized for Background Threading
בוט טלגרם מותאם לריצה בתהליכון רקע
"""

import os
import requests
import time
import json
import threading
from datetime import datetime

class TelegramBotThread:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise Exception("Missing TELEGRAM_BOT_TOKEN")
        
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.offset = 0
        self.running = True
        self.last_activity = time.time()
        
        print(f"🤖 Bot Thread initialized: @SMSKOBIBOT")
        self.log_activity("🚀 Bot thread started")
    
    def stop(self):
        """Stop the bot thread"""
        print("🛑 Stopping bot thread...")
        self.running = False
    
    def log_activity(self, message):
        """Log activity with timestamp"""
        try:
            with open('bot_activity.log', 'a', encoding='utf-8') as f:
                timestamp = time.strftime('%H:%M:%S')
                f.write(f"{timestamp} - {message}\n")
            print(f"[BOT] {timestamp} - {message}")
        except Exception as e:
            print(f"[BOT] Log error: {e}")
    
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
            if not success:
                self.log_activity(f"❌ Send failed: {response.status_code} - {response.text[:100]}")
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
                    {'text': '🔔 התראות', 'callback_data': 'notifications'},
                    {'text': '🔧 כלים', 'callback_data': 'tools'}
                ],
                [
                    {'text': '💡 עזרה', 'callback_data': 'help'}
                ]
            ]
        }
    
    def handle_message(self, message):
        """Handle incoming message"""
        try:
            chat_id = message['chat']['id']
            text = message.get('text', '')
            user = message.get('from', {})
            username = user.get('username', 'Unknown')
            
            self.log_activity(f"📨 {username}: {text}")
            self.last_activity = time.time()
            
            # רישום המשתמש כמנהל במערכת ההתראות
            try:
                from services.telegram_notification_service import add_admin_chat_id
                add_admin_chat_id(chat_id)
            except Exception as e:
                self.log_activity(f"⚠️ Failed to register admin: {e}")
            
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
• *התראות בזמן אמת על כל פעילות במערכת!*

📱 *להתחיל - בחר מהתפריט למטה או שלח פקודה:*
/status - מצב המערכת
/notifications - הפעל/כבה התראות
/help - עזרה

⏰ {time.strftime('%H:%M:%S')}"""
                    self.send_message(chat_id, welcome_msg, self.get_main_menu())
                
                elif text == '/status':
                    uptime_minutes = int((time.time() - self.last_activity) / 60)
                    status_msg = f"""🟢 *סטטוס המערכת*

• Flask App: ✅ פעיל
• בוט טלגרם: ✅ פעיל  
• מעבד הודעות: ✅ רץ
• מפענח לידים: ✅ פעיל
• מערכת התראות: ✅ פעילה

📊 *פעילות:*
• זמן עדכון: {time.strftime('%H:%M:%S')}
• בוט פעיל זה: {uptime_minutes} דקות
• החשבון שלך מוגדר לקבלת התראות

🔄 *הכל תקין!*"""
                    self.send_message(chat_id, status_msg, self.get_main_menu())
                
                elif text == '/notifications':
                    notif_msg = f"""🔔 *מערכת התראות פעילה!*

אתה כעת מוגדר לקבל התראות על:
• הודעות SMS נכנסות ויוצאות
• לידים חדשים שנמצאים
• בקשות הצעת מחיר
• קמפיינים חדשים
• שגיאות מערכת
• כניסות למערכת
• פעילות webhook

🤖 *ההתראות מגיעות אוטומטית!*

⏰ {time.strftime('%H:%M:%S')}"""
                    self.send_message(chat_id, notif_msg, self.get_main_menu())
                
                elif text == '/help':
                    help_msg = f"""🆘 *עזרה ותמיכה*

📚 *פקודות זמינות:*
/start - התחל מחדש
/menu - תפריט ראשי
/status - בדוק מצב המערכת
/notifications - מידע על התראות
/help - עזרה זו

💡 *טיפים:*
• השתמש בכפתורים במובייל
• שלח פקודות טקסט במחשב  
• הבוט עובד 24/7
• מקבל התראות על כל פעילות במערכת!

⏰ {time.strftime('%H:%M:%S')}"""
                    self.send_message(chat_id, help_msg, self.get_main_menu())
                
                else:
                    self.send_message(chat_id, f"❓ פקודה לא מזוהה: {text}", self.get_main_menu())
            
            else:
                # Regular message
                response = f"🤖 קיבלתי: \"{text}\"\n\n💡 *להמשיך:*\n/status - מצב המערכת\n/notifications - התראות\n/help - עזרה"
                self.send_message(chat_id, response, self.get_main_menu())
                
        except Exception as e:
            self.log_activity(f"❌ Message handling error: {e}")
    
    def handle_callback(self, callback):
        """Handle callback from inline keyboard"""
        try:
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
✅ מערכת התראות: פעילה

⏰ עדכון אחרון: {time.strftime('%H:%M:%S')}"""
                back_menu = {
                    'inline_keyboard': [
                        [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                    ]
                }
                self.send_message(chat_id, status_msg, back_menu)
            
            elif data == 'notifications':
                notif_msg = f"""🔔 *מערכת התראות*

החשבון שלך מוגדר לקבל התראות בזמן אמת על:

📨 הודעות SMS נכנסות ויוצאות
👥 לידים חדשים שנמצאים
💰 בקשות הצעת מחיר
🚀 קמפיינים שמתחילים
❌ שגיאות מערכת
🔐 כניסות למערכת
🎯 פעילות webhook
🕸️ תוצאות גירוד

*ההתראות מגיעות אוטומטית!*

⏰ {time.strftime('%H:%M:%S')}"""
                back_menu = {
                    'inline_keyboard': [
                        [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                    ]
                }
                self.send_message(chat_id, notif_msg, back_menu)
            
            elif data == 'main_menu':
                self.send_message(chat_id, "🏠 *תפריט ראשי*", self.get_main_menu())
            
            else:
                self.send_message(chat_id, f"🔧 תכונה בפיתוח: {data}", self.get_main_menu())
                
        except Exception as e:
            self.log_activity(f"❌ Callback handling error: {e}")
    
    def get_updates(self):
        """Get updates from Telegram"""
        try:
            params = {'offset': self.offset, 'timeout': 10, 'limit': 50}
            response = requests.get(f"{self.api_url}/getUpdates", params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    return data.get('result', [])
            return []
        except Exception as e:
            self.log_activity(f"❌ Get updates error: {e}")
            return []
    
    def run(self):
        """Main bot loop for threading"""
        self.log_activity("🚀 Bot thread starting main loop...")
        
        # Heartbeat counter
        heartbeat_counter = 0
        
        while self.running:
            try:
                updates = self.get_updates()
                
                for update in updates:
                    if not self.running:
                        break
                        
                    self.offset = update['update_id'] + 1
                    
                    if 'message' in update:
                        self.handle_message(update['message'])
                    elif 'callback_query' in update:
                        self.handle_callback(update['callback_query'])
                
                # Heartbeat every 60 cycles (roughly 10 minutes)
                heartbeat_counter += 1
                if heartbeat_counter >= 60:
                    heartbeat_counter = 0
                    self.log_activity("💓 Bot thread heartbeat")
                
                # Small sleep to prevent overwhelming
                if not updates and self.running:
                    time.sleep(1)
                
            except Exception as e:
                if self.running:
                    self.log_activity(f"❌ Bot thread error: {e}")
                    time.sleep(5)  # Wait before retry
                break
        
        self.log_activity("🛑 Bot thread stopped")

# Global bot instance for the thread
_bot_instance = None
_bot_thread = None

def start_telegram_bot_thread():
    """Start telegram bot in a background thread"""
    global _bot_instance, _bot_thread
    
    try:
        if not os.getenv('TELEGRAM_BOT_TOKEN'):
            print("⚠️ No TELEGRAM_BOT_TOKEN - Bot disabled")
            return False
        
        # Stop existing bot if running
        stop_telegram_bot_thread()
        
        # Create new bot instance
        _bot_instance = TelegramBotThread()
        
        # Start bot in thread
        _bot_thread = threading.Thread(target=_bot_instance.run, daemon=True)
        _bot_thread.name = "TelegramBot"
        _bot_thread.start()
        
        print("✅ Telegram bot thread started successfully")
        return True
        
    except Exception as e:
        print(f"❌ Failed to start telegram bot thread: {e}")
        return False

def stop_telegram_bot_thread():
    """Stop telegram bot thread"""
    global _bot_instance, _bot_thread
    
    try:
        if _bot_instance:
            _bot_instance.stop()
            _bot_instance = None
        
        if _bot_thread and _bot_thread.is_alive():
            _bot_thread.join(timeout=5)
            _bot_thread = None
        
        print("🛑 Telegram bot thread stopped")
        return True
        
    except Exception as e:
        print(f"❌ Error stopping telegram bot thread: {e}")
        return False

def is_telegram_bot_running():
    """Check if telegram bot thread is running"""
    global _bot_thread
    return _bot_thread and _bot_thread.is_alive()

if __name__ == '__main__':
    # Test run
    if start_telegram_bot_thread():
        try:
            while True:
                time.sleep(60)
                if not is_telegram_bot_running():
                    print("⚠️ Bot thread died, restarting...")
                    start_telegram_bot_thread()
        except KeyboardInterrupt:
            stop_telegram_bot_thread()
    else:
        print("❌ Failed to start bot")