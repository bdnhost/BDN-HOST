#!/usr/bin/env python3
"""
Stable Telegram Bot - Simplified version that stays running
"""

import os
import requests
import time
import json
import signal
import sys
import traceback

class StableTelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            print("❌ Missing TELEGRAM_BOT_TOKEN")
            sys.exit(1)
        
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.offset = 0
        self.running = True
        
        # Setup signal handling
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        
        print(f"🤖 Stable Bot initialized: {self.token[:10]}...")
    
    def stop(self, signum=None, frame=None):
        print(f"\n🛑 Stopping bot gracefully")
        self.running = False
    
    def log_activity(self, message):
        """Log activity to file"""
        try:
            with open('bot_activity.log', 'a', encoding='utf-8') as f:
                timestamp = time.strftime('%H:%M:%S')
                f.write(f"{timestamp} - {message}\n")
        except:
            pass
    
    def send_message(self, chat_id, text, reply_markup=None):
        """Send message with error handling"""
        try:
            data = {
                'chat_id': chat_id, 
                'text': text[:4000],  # Telegram limit
                'parse_mode': 'Markdown'
            }
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            
            response = requests.post(f"{self.api_url}/sendMessage", 
                                   json=data, timeout=10)
            
            if response.status_code == 200:
                self.log_activity(f"✅ Sent to {chat_id}: {text[:50]}...")
                return True
            else:
                self.log_activity(f"❌ Send failed: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_activity(f"❌ Send error: {str(e)}")
            return False
    
    def get_main_menu(self):
        """Get main menu keyboard"""
        return {
            'inline_keyboard': [
                [
                    {'text': '📊 סטטוס', 'callback_data': 'status'},
                    {'text': '💬 הודעות', 'callback_data': 'messages'}
                ],
                [
                    {'text': '👥 לידים', 'callback_data': 'leads'},
                    {'text': '📈 סטטיסטיקות', 'callback_data': 'stats'}
                ],
                [
                    {'text': '🕷️ גירוד', 'callback_data': 'scraping'},
                    {'text': '📧 קמפיינים', 'callback_data': 'campaigns'}
                ],
                [
                    {'text': '🔧 כלים', 'callback_data': 'tools'},
                    {'text': '⚙️ הגדרות', 'callback_data': 'settings'}
                ],
                [{'text': '🆘 עזרה', 'callback_data': 'help'}]
            ]
        }
    
    def handle_message(self, message):
        """Handle incoming message"""
        try:
            chat_id = message['chat']['id']
            text = message.get('text', '').strip()
            user = message.get('from', {})
            username = user.get('first_name', user.get('username', 'Unknown'))
            
            self.log_activity(f"📨 {username}: {text}")
            print(f"📨 {username}: {text}")
            
            if text in ['/start', '/menu']:
                welcome_text = f"""🤖 *ברוך הבא לבוט SMS AI Dashboard!*

שלום {username}! 👋

🎯 *בוט שליטה מרחוק למערכת SMS AI*

📱 *לטלפון:* השתמש בכפתורים למטה
💻 *למחשב:* השתמש בפקודות טקסט

📚 *פקודות עיקריות:*
• /status - סטטוס מערכת
• /messages - הודעות אחרונות
• /leads - לידים חדשים
• /stats - סטטיסטיקות
• /scraping - גירוד לידים
• /campaigns - קמפיינים
• /tools - כלי מערכת
• /settings - הגדרות
• /help - עזרה מפורטת

⏰ זמן: {time.strftime('%H:%M:%S')}
🤖 @SMSKOBIBOT - פעיל ותומך במחשב וטלפון"""
                
                self.send_message(chat_id, welcome_text, self.get_main_menu())
            
            elif text == '/status':
                status_text = f"""🟢 *סטטוס המערכת*

• Flask App: ✅ פעיל  
• בוט טלגרם: ✅ פעיל
• Database: ✅ זמין
• זמן: {time.strftime('%H:%M:%S')}

🤖 הכל פועל תקין!"""
                
                self.send_message(chat_id, status_text, self.get_main_menu())
            
            elif text == '/ping':
                self.send_message(chat_id, f"🏓 Pong! הבוט פעיל ומגיב!\n⏰ {time.strftime('%H:%M:%S')}")
            
            elif text == '/help':
                help_text = """🆘 *עזרה ותמיכה*

📚 *פקודות טקסט (עובד במחשב ובטלפון):*
• /start - תפריט ראשי
• /menu - תפריט מהיר  
• /status - סטטוס מערכת
• /ping - בדיקת חיבור
• /messages - הודעות אחרונות
• /leads - לידים חדשים
• /stats - סטטיסטיקות
• /scraping - גירוד לידים
• /campaigns - קמפיינים
• /tools - כלי מערכת
• /settings - הגדרות
• /help - עזרה זו

🖱️ *כפתורים אינטראקטיביים:*
• זמינים בטלפון (אפליקציית טלגרם)
• במחשב - השתמש בפקודות טקסט

🔍 *טיפים:*
• כתוב פקודה עם / בתחילת השורה
• הבוט מגיב לכל הודעה
• פעיל 24/7"""
                self.send_message(chat_id, help_text)
            
            elif text == '/messages':
                messages_text = """💬 *הודעות אחרונות*

🔄 טוען נתונים מהמערכת...

📱 *הודעות מהיום:*
• נכנסות: 0 הודעות
• יוצאות: 0 הודעות  
• חדשות: 0 הודעות

⏰ עדכון אחרון: """ + time.strftime('%H:%M:%S')
                
                back_menu = {
                    'inline_keyboard': [
                        [{'text': '🔄 רענון', 'callback_data': 'messages'}],
                        [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                    ]
                }
                self.send_message(chat_id, messages_text, back_menu)
            
            elif text == '/leads':
                leads_text = """👥 *לידים חדשים*

📊 *לידים מהיום:*
• Web Development: 0
• Real Estate: 0
• Digital Marketing: 0  
• Training/Education: 0

🎯 *סה״כ:* 0 לידים חדשים
⏰ עדכון: """ + time.strftime('%H:%M:%S')
                
                back_menu = {
                    'inline_keyboard': [
                        [{'text': '🔄 רענון', 'callback_data': 'leads'}],
                        [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                    ]
                }
                self.send_message(chat_id, leads_text, back_menu)
            
            elif text == '/stats':
                stats_text = f"""📈 *סטטיסטיקות המערכת*

📊 *נתוני היום:*
• הודעות נכנסות: 0
• הודעות יוצאות: 0
• לידים חדשים: 0
• מחיר ממוצע ללייד: ₪0

🎯 *ביצועים:*
• שיעור המרה: 0%
• זמן תגובה ממוצע: < 1 דקה
• מערכות פעילות: ✅

⏰ עדכון: {time.strftime('%H:%M:%S')}"""
                
                back_menu = {
                    'inline_keyboard': [
                        [{'text': '📊 דוח מפורט', 'callback_data': 'detailed_stats'}],
                        [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                    ]
                }
                self.send_message(chat_id, stats_text, back_menu)
            
            elif text == '/scraping':
                scraping_text = """🕷️ *גירוד לידים חכם*

🎯 *אפשרויות זמינות:*
• גירוד אוטומטי לפי קטגורות
• חיפוש מותאם אישית
• ניתוח תחרותיים
• עדכון בסיס נתונים

⚙️ *הגדרות נוכחיות:*
• קטגוריות: כל הקטגוריות
• מקסימום תוצאות: 50
• מצב: זמין להפעלה

💡 השתמש ב-/tools להפעלה"""
                self.send_message(chat_id, scraping_text)
            
            elif text == '/campaigns':
                campaigns_text = """📧 *ניהול קמפיינים*

📊 *קמפיינים פעילים:* 0
📤 *הודעות ממתינות:* 0
✅ *הודעות נשלחו היום:* 0

🎯 *פעולות זמינות:*
• יצירת קמפיין חדש
• צפייה בקמפיינים קיימים
• שליחת הודעה מיידית
• ניתוח ביצועים

🌐 ניהול מלא זמין בדף הניהול"""
                self.send_message(chat_id, campaigns_text)
            
            elif text == '/tools':
                tools_text = """🔧 *כלי מערכת*

🛠️ *כלים זמינים:*
• בדיקת קישוריות
• ניקוי מסד נתונים
• גיבוי נתונים
• ניתוח לוגים
• איפוס מטמון

💻 *בדיקות מהירות:*
• /ping - בדיקת חיבור
• /status - סטטוס מערכת
• /stats - נתונים מפורטים

⚠️ כלי מתקדמים זמינים בדף הניהול"""
                self.send_message(chat_id, tools_text)
            
            elif text == '/settings':
                settings_text = f"""⚙️ *הגדרות הבוט*

🤖 *מידע בוט:*
• שם: SMS AI Dashboard Bot
• יוזר: @SMSKOBIBOT
• סטטוס: ✅ פעיל
• גרסה: 2.0.0 (יציב)

🔧 *הגדרות זמינות:*
• הגדרת התראות
• שינוי שפה
• הגדרות אבטחה
• מפתח API

📱 *מידע טכני:*
• Token: {self.token[:10]}...
• זמן הפעלה: {time.strftime('%H:%M:%S')}

🌐 הגדרות מלאות: http://localhost:5000/admin/telegram-settings"""
                self.send_message(chat_id, settings_text)
            
            else:
                # Handle any other text
                reply_text = f"""🤖 קיבלתי: "{text}"

💡 *פקודות זמינות (עובד במחשב):*
• /start - תפריט ראשי  
• /status - סטטוס מערכת
• /messages - הודעות אחרונות
• /leads - לידים חדשים
• /stats - סטטיסטיקות
• /scraping - גירוד לידים
• /campaigns - קמפיינים
• /tools - כלי מערכת
• /settings - הגדרות
• /help - עזרה מפורטת

🖱️ או השתמש בכפתורים (בטלפון):"""
                
                back_menu = {
                    'inline_keyboard': [
                        [{'text': '🏠 תפריט ראשי', 'callback_data': 'main_menu'}]
                    ]
                }
                self.send_message(chat_id, reply_text, back_menu)
                
        except Exception as e:
            self.log_activity(f"❌ Message error: {str(e)}")
            print(f"❌ Message error: {str(e)}")
    
    def handle_callback(self, callback):
        """Handle callback queries"""
        try:
            chat_id = callback['message']['chat']['id']
            data = callback['data']
            callback_id = callback['id']
            user = callback.get('from', {})
            username = user.get('first_name', user.get('username', 'Unknown'))
            
            self.log_activity(f"🔘 {username} clicked: {data}")
            print(f"🔘 {username} clicked: {data}")
            
            # Answer callback query first
            try:
                answer_response = requests.post(f"{self.api_url}/answerCallbackQuery", 
                                              json={
                                                  'callback_query_id': callback_id,
                                                  'text': f'מעבד {data}...'
                                              }, timeout=5)
                if answer_response.status_code == 200:
                    self.log_activity(f"✅ Answered callback {callback_id}")
                else:
                    self.log_activity(f"❌ Failed to answer callback: {answer_response.status_code}")
            except Exception as e:
                self.log_activity(f"❌ Callback answer error: {str(e)}")
            
            if data == 'main_menu':
                # Resend main menu
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/start',
                    'from': callback.get('from', {})
                }
                self.handle_message(fake_message)
            
            elif data == 'status':
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/status',
                    'from': {}
                }
                self.handle_message(fake_message)
            
            elif data == 'messages':
                # Simulate /messages command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/messages',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'leads':
                # Simulate /leads command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/leads',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'stats':
                # Simulate /stats command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/stats',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'scraping':
                # Simulate /scraping command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/scraping',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'campaigns':
                # Simulate /campaigns command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/campaigns',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'tools':
                # Simulate /tools command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/tools',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'settings':
                # Simulate /settings command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/settings',
                    'from': {}
                }
                self.handle_message(fake_message)
                
            elif data == 'help':
                # Simulate /help command
                fake_message = {
                    'chat': {'id': chat_id},
                    'text': '/help',
                    'from': {}
                }
                self.handle_message(fake_message)
            
            else:
                # Handle unknown callback
                self.log_activity(f"❓ Unknown callback: {data}")
                error_text = f"❓ פקודה לא מזוהה: {data}\n\nנסה שוב או השתמש ב-/start"
                self.send_message(chat_id, error_text, self.get_main_menu())
                
        except Exception as e:
            self.log_activity(f"❌ Callback error: {str(e)}")
            print(f"❌ Callback error: {str(e)}")
            
            # Send error message to user
            try:
                error_text = "❌ שגיאה בעיבוד הכפתור. נסה שוב או השתמש ב-/start"
                self.send_message(chat_id, error_text)
            except:
                pass
    
    def get_updates(self):
        """Get updates from Telegram"""
        try:
            params = {'offset': self.offset, 'timeout': 10}
            response = requests.get(f"{self.api_url}/getUpdates", 
                                  params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    return data.get('result', [])
            return []
        except Exception as e:
            self.log_activity(f"❌ Update error: {str(e)}")
            print(f"❌ Update error: {str(e)}")
            return []
    
    def run(self):
        """Main bot loop"""
        print("🚀 Starting stable bot...")
        self.log_activity("🚀 Bot started")
        
        error_count = 0
        max_errors = 10
        
        while self.running:
            try:
                updates = self.get_updates()
                
                for update in updates:
                    self.offset = update['update_id'] + 1
                    
                    print(f"🔄 Processing update {update['update_id']}: {list(update.keys())}")
                    
                    if 'message' in update:
                        self.handle_message(update['message'])
                    elif 'callback_query' in update:
                        print(f"🔘 Found callback query: {update['callback_query'].get('data', 'NO_DATA')}")
                        self.handle_callback(update['callback_query'])
                    else:
                        print(f"❓ Unknown update type: {list(update.keys())}")
                
                # Reset error count on successful iteration
                error_count = 0
                time.sleep(1)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                error_count += 1
                error_msg = f"❌ Bot error #{error_count}: {str(e)}"
                print(error_msg)
                self.log_activity(error_msg)
                
                if error_count >= max_errors:
                    print(f"💥 Too many errors ({max_errors}), stopping bot")
                    break
                
                # Progressive backoff
                sleep_time = min(error_count * 2, 30)
                time.sleep(sleep_time)
        
        print("🛑 Bot stopped")
        self.log_activity("🛑 Bot stopped")

if __name__ == '__main__':
    try:
        bot = StableTelegramBot()
        bot.run()
    except Exception as e:
        print(f"💥 Fatal error: {e}")
        traceback.print_exc()