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
import sqlite3
from datetime import datetime, timedelta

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
    
    def get_real_stats(self):
        """קבלת סטטיסטיקות אמיתיות מהמערכת"""
        try:
            # נחבר למסד הנתונים ונקבל נתונים אמיתיים
            response = requests.get('http://localhost:5000/api/telegram/stats', timeout=5)
            if response.status_code == 200:
                return response.json()
        except:
            pass
        
        # אם אין גישה לAPI, ננסה לקרוא ישירות מהמסד
        try:
            import sqlite3
            db_path = 'instance/app.db'  # נתיב מסד הנתונים
            if os.path.exists(db_path):
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # ספירת הודעות
                cursor.execute("SELECT COUNT(*) FROM message WHERE DATE(sent_at) = DATE('now')")
                messages_today = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM message WHERE sent_at >= DATE('now', '-7 days')")
                messages_week = cursor.fetchone()[0]
                
                # ספירת לידים
                cursor.execute("SELECT COUNT(*) FROM lead WHERE DATE(created_at) = DATE('now')")
                leads_today = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM lead WHERE created_at >= DATE('now', '-7 days')")
                leads_week = cursor.fetchone()[0]
                
                # ספירת קמפיינים פעילים
                cursor.execute("SELECT COUNT(*) FROM campaign WHERE status = 'active'")
                active_campaigns = cursor.fetchone()[0]
                
                conn.close()
                
                return {
                    'messages_today': messages_today,
                    'messages_week': messages_week,
                    'leads_today': leads_today,
                    'leads_week': leads_week,
                    'active_campaigns': active_campaigns
                }
        except Exception as e:
            print(f"Database error: {e}")
        
        # אם הכל נכשל, נחזיר 0
        return {
            'messages_today': 0,
            'messages_week': 0,
            'leads_today': 0,
            'leads_week': 0,
            'active_campaigns': 0
        }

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
                    {'text': '⚙️ הגדרות', 'callback_data': 'settings'},
                    {'text': '🆘 עזרה', 'callback_data': 'help_menu'}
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
• /status - סטטוס מערכת
• /stats - נתונים מהירים

הכפתורים אמורים לעבוד עכשיו!"""
            self.send_message(chat_id, help_text, self.get_main_menu())
        
        elif text == '/status':
            # בדיקה מהירה של סטטוס המערכת
            try:
                response = requests.get('http://localhost:5000/', timeout=5)
                if response.status_code == 200:
                    status = "🟢 פעיל"
                else:
                    status = f"🟡 שגיאות (HTTP {response.status_code})"
            except:
                status = "🔴 לא פעיל"
            
            self.send_message(chat_id, f"📊 *סטטוס מערכת*\n\n{status}\n⏰ {time.strftime('%H:%M:%S')}")
        
        elif text == '/stats':
            # נתונים מהירים
            stats = self.get_real_stats()
            quick_stats = f"""📈 *נתונים מהירים*

💬 הודעות היום: {stats['messages_today']}
👥 לידים היום: {stats['leads_today']}
📋 קמפיינים פעילים: {stats['active_campaigns']}

⏰ {time.strftime('%H:%M:%S')}"""
            self.send_message(chat_id, quick_stats, self.get_main_menu())
        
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
            stats = self.get_real_stats()
            avg = round(stats['messages_week'] / 7, 1) if stats['messages_week'] > 0 else 0
            
            msg = f"""💬 *הודעות SMS*

📊 נתונים אמיתיים:
• הודעות היום: {stats['messages_today']}
• הודעות השבוע: {stats['messages_week']}
• ממוצע יומי: {avg}

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [
                        {'text': '🔄 רענון', 'callback_data': 'messages'},
                        {'text': '📝 שלח SMS', 'callback_data': 'send_sms'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'leads':
            stats = self.get_real_stats()
            conversion = round((stats['leads_today'] / max(stats['messages_today'], 1)) * 100, 1)
            
            msg = f"""👥 *לידים*

📊 נתונים אמיתיים:
• לידים היום: {stats['leads_today']}
• לידים השבוע: {stats['leads_week']}
• המרה היום: {conversion}%

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [
                        {'text': '🔄 רענון', 'callback_data': 'leads'},
                        {'text': '🎯 יוצר לידים', 'callback_data': 'lead_generator'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'stats':
            stats = self.get_real_stats()
            
            msg = f"""📈 *סטטיסטיקות כוללות*

📊 ביצועים אמיתיים:
• הודעות השבוע: {stats['messages_week']}
• לידים השבוע: {stats['leads_week']}  
• קמפיינים פעילים: {stats['active_campaigns']}
• המרה שבועית: {round((stats['leads_week'] / max(stats['messages_week'], 1)) * 100, 1)}%

🗓️ תקופה: {(datetime.now() - timedelta(days=7)).strftime('%d/%m')} - {datetime.now().strftime('%d/%m')}
⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [
                        {'text': '🔄 רענון', 'callback_data': 'stats'},
                        {'text': '📊 פירוט', 'callback_data': 'detailed_stats'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'tools':
            msg = f"""🔧 *כלים ופעולות*

🛠️ כלים זמינים:
• בדיקת סטטוס מערכת
• הפעלה/השהיה של AI
• ניקוי מטמון
• בדיקת קישוריות

⏰ {time.strftime('%H:%M:%S')}"""
            
            tools_menu = {
                'inline_keyboard': [
                    [
                        {'text': '🏥 בדיקת מערכת', 'callback_data': 'system_check'},
                        {'text': '🤖 בקרת AI', 'callback_data': 'ai_control'}
                    ],
                    [
                        {'text': '🧹 ניקוי מטמון', 'callback_data': 'clear_cache'},
                        {'text': '🌐 בדיקת רשת', 'callback_data': 'network_test'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, tools_menu)
        
        elif data == 'settings':
            msg = f"""⚙️ *הגדרות מערכת*

🔧 הגדרות זמינות:
• הגדרות בוט טלגרם
• הגדרות SMS
• הגדרות AI
• הגדרות התראות

⏰ {time.strftime('%H:%M:%S')}"""
            
            settings_menu = {
                'inline_keyboard': [
                    [
                        {'text': '🤖 הגדרות בוט', 'callback_data': 'bot_settings'},
                        {'text': '📱 הגדרות SMS', 'callback_data': 'sms_settings'}
                    ],
                    [
                        {'text': '🧠 הגדרות AI', 'callback_data': 'ai_settings'},
                        {'text': '🔔 התראות', 'callback_data': 'notification_settings'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, settings_menu)
        
        elif data == 'help_menu':
            msg = f"""🆘 *מרכז עזרה*

📚 נושאי עזרה:
• פקודות בסיסיות
• איך להשתמש בבוט
• פתרון בעיות נפוצות
• צור קשר עם תמיכה

⏰ {time.strftime('%H:%M:%S')}"""
            
            help_menu = {
                'inline_keyboard': [
                    [
                        {'text': '📋 פקודות', 'callback_data': 'commands_help'},
                        {'text': '❓ איך להשתמש', 'callback_data': 'usage_help'}
                    ],
                    [
                        {'text': '🔧 פתרון בעיות', 'callback_data': 'troubleshoot'},
                        {'text': '☎️ צור קשר', 'callback_data': 'contact_support'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, help_menu)
        
        elif data == 'system_check':
            # בדיקת סטטוס מערכת אמיתית
            try:
                response = requests.get('http://localhost:5000/api/health', timeout=5)
                if response.status_code == 200:
                    status = "🟢 מערכת פעילה ותקינה"
                else:
                    status = f"🟡 מערכת פעילה עם שגיאות (HTTP {response.status_code})"
            except:
                status = "🔴 לא ניתן להתחבר למערכת"
            
            msg = f"""🏥 *בדיקת מערכת*

{status}

⏰ נבדק ב: {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [
                        {'text': '🔄 בדוק שוב', 'callback_data': 'system_check'},
                        {'text': '🔧 כלים', 'callback_data': 'tools'}
                    ],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        elif data == 'commands_help':
            msg = f"""📋 *פקודות זמינות*

**פקודות טקסט:**
• /start - התחלת שיחה
• /ping - בדיקת חיבור
• /help - עזרה מהירה
• /status - סטטוס מערכת

**כפתורי תפריט:**
• הודעות - הצגת נתוני SMS
• לידים - נתוני לידים ומכירות
• סטטיסטיקות - נתונים כלליים
• כלים - פעולות מערכת
• הגדרות - הגדרות מערכת

⏰ {time.strftime('%H:%M:%S')}"""
            
            back_menu = {
                'inline_keyboard': [
                    [{'text': '🆘 עזרה', 'callback_data': 'help_menu'}],
                    [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                ]
            }
            self.send_message(chat_id, msg, back_menu)
        
        else:
            self.send_message(chat_id, f"❓ פקודה לא מוכרת: {data}\nחזרה לתפריט הראשי.", self.get_main_menu())
    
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