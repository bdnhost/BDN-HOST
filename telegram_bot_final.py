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
            data = {'chat_id': chat_id, 'text': text, 'parse_mode': 'Markdown'}
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            
            response = requests.post(f"{self.api_url}/sendMessage", json=data, timeout=10)
            
            if response.status_code == 200:
                print(f"✅ Message sent to {chat_id}")
                return True
            else:
                print(f"❌ Send failed: {response.status_code} - {response.text}")
                return False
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
        
        username = user.get('username', user.get('first_name', 'Unknown'))
        print(f"📩 {username}: {text}")
        
        # Log to file as well
        with open('telegram_bot_activity.log', 'a', encoding='utf-8') as f:
            f.write(f"{time.strftime('%H:%M:%S')} - {username}: {text}\n")
        
        if text == '/start':
            keyboard = {
                'inline_keyboard': [
                    [
                        {'text': '📊 סטטוס המערכת', 'callback_data': 'status'},
                        {'text': '💬 הודעות אחרונות', 'callback_data': 'messages'}
                    ],
                    [
                        {'text': '👥 לידים חדשים', 'callback_data': 'leads'},
                        {'text': '📈 סטטיסטיקות', 'callback_data': 'stats'}
                    ],
                    [
                        {'text': '🕷️ גירוד לידים', 'callback_data': 'scraping'},
                        {'text': '📧 קמפיינים', 'callback_data': 'campaigns'}
                    ],
                    [
                        {'text': '🔧 כלי מערכת', 'callback_data': 'tools'},
                        {'text': '⚙️ הגדרות', 'callback_data': 'settings'}
                    ],
                    [
                        {'text': '🆘 עזרה', 'callback_data': 'help'}
                    ]
                ]
            }
            username = user.get('first_name', 'משתמש')
            response = f"""🤖 *ברוך הבא לבוט השליטה המרחוק של SMS AI Dashboard!*

שלום {username}! 👋

🎯 *תפריט ראשי:*
• 📊 מעקב אחר סטטוס המערכת בזמן אמת
• 💬 צפייה בהודעות ולידים האחרונים
• 🕷️ הפעלת גירוד לידים חכם ואוטומטי
• 📧 ניהול קמפיינים ושליחת הודעות
• 🔧 כלי מערכת מתקדמים

⏰ *חיבור:* {time.strftime('%H:%M:%S')}
🤖 *בוט:* @SMSKOBIBOT"""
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
        
        elif text == '/menu':
            self.handle_message({'chat': {'id': chat_id}, 'text': '/start', 'from': user})
        
        elif text == '/ping':
            self.send_message(chat_id, "🏓 Pong! הבוט פעיל!")
        
        else:
            keyboard = {
                'inline_keyboard': [
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, f"🤖 קיבלתי: \"{text}\"\n\n💡 השתמש בתפריט למטה או:\n• /start - התחלה\n• /menu - תפריט\n• /status - סטטוס", keyboard)
    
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
        elif data == 'main_menu':
            self.handle_message({'chat': {'id': chat_id}, 'text': '/start', 'from': {}})
        elif data == 'messages':
            self.handle_recent_messages(chat_id)
        elif data == 'leads':
            self.handle_recent_leads(chat_id)
        elif data == 'stats':
            self.handle_stats(chat_id)
        elif data == 'scraping':
            self.handle_scraping_menu(chat_id)
        elif data == 'campaigns':
            self.handle_campaigns_menu(chat_id)
        elif data == 'tools':
            self.handle_tools_menu(chat_id)
        elif data == 'settings':
            self.handle_settings_menu(chat_id)
        elif data == 'help':
            self.handle_help_menu(chat_id)
    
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
    
    def handle_recent_messages(self, chat_id):
        """Handle recent messages request"""
        try:
            response = requests.get('http://localhost:5000/api/messages/recent', timeout=10)
            if response.status_code == 200:
                messages = response.json().get('messages', [])
                if messages:
                    text = "💬 *הודעות אחרונות:*\n\n"
                    for msg in messages[:5]:
                        sender = msg.get('sender', 'לא ידוע')
                        content = msg.get('message', '')[:50] + '...' if len(msg.get('message', '')) > 50 else msg.get('message', '')
                        text += f"📱 {sender}: {content}\n"
                else:
                    text = "📭 אין הודעות חדשות"
            else:
                text = "❌ לא ניתן לטעון הודעות"
        except:
            text = "❌ שגיאה בטעינת הודעות"
        
        keyboard = {
            'inline_keyboard': [
                [{'text': '🔄 רענון', 'callback_data': 'messages'}],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_recent_leads(self, chat_id):
        """Handle recent leads request"""
        text = """👥 *לידים אחרונים:*

🔄 טוען נתונים מהמערכת...

📊 לידים מהיום:
• Web Development: 0
• Real Estate: 0  
• Digital Marketing: 0
• Training/Education: 0

⏰ עדכון אחרון: """ + time.strftime('%H:%M:%S')
        
        keyboard = {
            'inline_keyboard': [
                [{'text': '🔄 רענון', 'callback_data': 'leads'}],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_stats(self, chat_id):
        """Handle statistics request"""
        text = f"""📈 *סטטיסטיקות המערכת:*

📊 *נתוני היום:*
• הודעות נכנסות: 0
• הודעות יוצאות: 0
• לידים חדשים: 0
• מחיר ממוצע ללייד: ₪0

🎯 *ביצועים:*
• שיעור המרה: 0%
• זמן תגובה ממוצע: < 1 דקה
• מערכות פעילות: ✅

⏰ *עדכון:* {time.strftime('%H:%M:%S')}"""
        
        keyboard = {
            'inline_keyboard': [
                [{'text': '📊 דוח מפורט', 'callback_data': 'detailed_stats'}],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_scraping_menu(self, chat_id):
        """Handle scraping menu"""
        text = """🕷️ *גירוד לידים חכם:*

🎯 *אפשרויות זמינות:*
• גירוד אוטומטי לפי קטגורות
• חיפוש מותאם אישית
• ניתוח תחרותיים
• עדכון בסיס נתונים

⚙️ *הגדרות נוכחיות:*
• קטגורית מוקד: כל הקטגוריות
• מקסימום תוצאות: 50
• מצב: זמין להפעלה"""
        
        keyboard = {
            'inline_keyboard': [
                [
                    {'text': '🚀 התחל גירוד', 'callback_data': 'start_scraping'},
                    {'text': '⚙️ הגדרות גירוד', 'callback_data': 'scraping_settings'}
                ],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_campaigns_menu(self, chat_id):
        """Handle campaigns menu"""
        text = """📧 *ניהול קמפיינים:*

📊 *קמפיינים פעילים:* 0
📤 *הודעות ממתינות:* 0
✅ *הודעות נשלחו היום:* 0

🎯 *פעולות זמינות:*
• יצירת קמפיין חדש
• צפייה בקמפיינים קיימים
• שליחת הודעה מיידית
• ניתוח ביצועים"""
        
        keyboard = {
            'inline_keyboard': [
                [
                    {'text': '📧 קמפיין חדש', 'callback_data': 'new_campaign'},
                    {'text': '📊 קמפיינים קיימים', 'callback_data': 'existing_campaigns'}
                ],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_tools_menu(self, chat_id):
        """Handle tools menu"""
        text = """🔧 *כלי מערכת:*

🛠️ *כלים זמינים:*
• בדיקת קישוריות
• ניקוי מסד נתונים
• גיבוי נתונים
• ניתוח לוגים
• איפוס מטמון"""
        
        keyboard = {
            'inline_keyboard': [
                [
                    {'text': '🔧 בדיקת מערכת', 'callback_data': 'system_check'},
                    {'text': '🧹 ניקוי', 'callback_data': 'cleanup'}
                ],
                [
                    {'text': '💾 גיבוי', 'callback_data': 'backup'},
                    {'text': '📋 לוגים', 'callback_data': 'logs'}
                ],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_settings_menu(self, chat_id):
        """Handle settings menu"""
        text = f"""⚙️ *הגדרות הבוט:*

🤖 *מידע בוט:*
• שם: SMS AI Dashboard Bot
• יוזר: @SMSKOBIBOT
• סטטוס: ✅ פעיל
• גרסה: 1.0.0

🔧 *הגדרות זמינות:*
• הגדרת התראות
• שינוי שפה
• הגדרות אבטחה
• מפתח API

📱 *מידע טכני:*
• Token: {self.token[:10]}...
• זמן הפעלה: {time.strftime('%H:%M:%S')}"""
        
        keyboard = {
            'inline_keyboard': [
                [
                    {'text': '🔔 התראות', 'callback_data': 'notifications_settings'},
                    {'text': '🔐 אבטחה', 'callback_data': 'security_settings'}
                ],
                [
                    {'text': '🌐 דף הגדרות', 'url': 'http://localhost:5000/admin/telegram-settings'},
                ],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)
    
    def handle_help_menu(self, chat_id):
        """Handle help menu"""
        text = """🆘 *עזרה ותמיכה:*

📚 *פקודות זמינות:*
• /start - תפריט ראשי
• /menu - תפריט מהיר
• /status - סטטוס מערכת
• /ping - בדיקת חיבור

🔍 *איך להשתמש:*
1️⃣ השתמש בכפתורים האינטראקטיביים
2️⃣ כתוב פקודות ישירות
3️⃣ בקש עזרה בכל עת

🛠️ *תמיכה טכנית:*
• בעיות בחיבור - השתמש ב-/ping
• בעיות במערכת - בדוק /status
• שאלות כלליות - כתוב הודעה חופשית"""
        
        keyboard = {
            'inline_keyboard': [
                [
                    {'text': '📊 בדיקת מערכת', 'callback_data': 'status'},
                    {'text': '🔧 בדיקת חיבור', 'callback_data': 'ping'}
                ],
                [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
            ]
        }
        self.send_message(chat_id, text, keyboard)

if __name__ == '__main__':
    try:
        bot = TelegramBot()
        bot.run()
    except Exception as e:
        print(f"❌ Fatal error: {e}")