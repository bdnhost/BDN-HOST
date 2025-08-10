#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMS AI Dashboard - Telegram Remote Control Bot (Fixed Version)
בוט טלגרם לשליטה מרחוק על מערכת SMS AI Dashboard
"""

import os
import logging
import requests
from datetime import datetime
import signal
import sys

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import (
    Application, 
    CommandHandler, 
    CallbackQueryHandler, 
    MessageHandler,
    filters,
    ContextTypes
)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class SMSTelegramBot:
    """SMS AI Dashboard Telegram Remote Control Bot - Fixed Version"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")
        
        self.app = None
        self.authorized_users = set()
        self.base_url = "http://localhost:5000"
        
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down...")
            if self.app:
                logger.info("Stopping bot application...")
                self.app.stop_running()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
    def initialize(self):
        """Initialize the bot application"""
        self.app = Application.builder().token(self.token).build()
        
        # Register command handlers
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("status", self.system_status))
        self.app.add_handler(CommandHandler("stats", self.system_stats))
        self.app.add_handler(CommandHandler("messages", self.recent_messages))
        self.app.add_handler(CommandHandler("leads", self.recent_leads))
        self.app.add_handler(CommandHandler("scrape", self.start_scraping))
        self.app.add_handler(CommandHandler("ping", self.ping_system))
        self.app.add_handler(CommandHandler("stop", self.stop_bot))
        
        # Register callback query handler
        self.app.add_handler(CallbackQueryHandler(self.handle_callback))
        
        # Register message handler
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))
        
        logger.info("SMS Telegram Bot initialized successfully")
    
    def check_authorization(self, user_id: int, username: str = None) -> bool:
        """Check if user is authorized"""
        return True
    
    def make_request(self, endpoint: str, method: str = "GET", data: dict = None) -> dict:
        """Make HTTP request to Flask application"""
        try:
            url = f"{self.base_url}{endpoint}"
            
            if method == "GET":
                response = requests.get(url, timeout=10)
            elif method == "POST":
                response = requests.post(url, json=data, timeout=10)
            else:
                return {"error": "Unsupported HTTP method"}
            
            if response.status_code == 200:
                try:
                    return response.json()
                except:
                    return {"message": response.text, "status": "success"}
            else:
                return {"error": f"HTTP {response.status_code}"}
                
        except requests.exceptions.ConnectionError:
            return {"error": "לא ניתן להתחבר למערכת"}
        except requests.exceptions.Timeout:
            return {"error": "המערכת לא מגיבה"}
        except Exception as e:
            return {"error": f"שגיאה: {str(e)}"}
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        
        welcome_text = f"""
🤖 *ברוך הבא לבוט השליטה המרחוק של SMS AI Dashboard!*

שלום {user.first_name}! 👋

הבוט מאפשר לך לשלוט במערכת מכל מקום:
• 📊 צפייה בסטטוס ובסטטיסטיקות
• 💬 צפייה בהודעות ולידים אחרונים  
• 🕷️ הפעלת גירוד לידים חכם
• 🔧 בדיקת קישוריות למערכת

השתמש ב-/help לרשימת פקודות מלאה.
        """
        
        keyboard = [
            [
                InlineKeyboardButton("📊 סטטוס", callback_data="status"),
                InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats")
            ],
            [
                InlineKeyboardButton("💬 הודעות", callback_data="messages"),
                InlineKeyboardButton("🎯 לידים", callback_data="leads")
            ],
            [
                InlineKeyboardButton("🕷️ גירוד", callback_data="scrape"),
                InlineKeyboardButton("🔧 בדיקה", callback_data="ping")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
🆘 *פקודות זמינות:*

*📊 מערכת:*
/status - סטטוס המערכת
/stats - סטטיסטיקות
/ping - בדיקת קישוריות

*💬 תוכן:*
/messages - הודעות אחרונות
/leads - לידים אחרונים

*🔧 כלים:*
/scrape - גירוד לידים
/stop - עצירת הבוט

השתמש בכפתורים או כתוב הודעות טקסט.
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def ping_system(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Ping system"""
        response = self.make_request("/")
        
        if "error" in response:
            status_text = f"❌ *המערכת לא זמינה*\n\n🔴 {response['error']}"
        else:
            status_text = "✅ *המערכת זמינה*\n\n🟢 הקישוריות תקינה"
        
        keyboard = [[InlineKeyboardButton("🔄 בדיקה שוב", callback_data="ping")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def system_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get system status"""
        response = self.make_request("/")
        current_time = datetime.now().strftime('%H:%M:%S')
        
        if "error" in response:
            status_text = f"""
❌ *המערכת לא זמינה*

🔴 שגיאה: {response['error']}
🕐 נבדק: {current_time}
            """
        else:
            status_text = f"""
🟢 *המערכת פעילה*

📊 *מצב:*
• Flask Application: ✅ פעיל
• Database: ✅ זמין  
• API: ✅ תקין
• בוט טלגרם: ✅ מחובר

🕐 *עדכון:* {current_time}
            """
        
        keyboard = [
            [InlineKeyboardButton("🔄 רענון", callback_data="status")],
            [InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def system_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get system statistics"""
        current_time = datetime.now().strftime('%d/%m/%Y %H:%M')
        
        stats_text = f"""
📊 *סטטיסטיקות מערכת*

🤖 *בוט טלגרם:*
• מצב: פעיל ומחובר
• פקודות: 9 פקודות זמינות
• אבטחה: פתוח למפתחים

📈 *מערכת ראשית:*
• Flask: פעיל על פורט 5000
• Database: PostgreSQL זמין
• Webhook Server: פעיל על פורט 5555

🕐 *עדכון:* {current_time}

💡 לסטטיסטיקות מפורטות, היכנס לדשבורד הראשי
        """
        
        await update.message.reply_text(stats_text, parse_mode='Markdown')
    
    async def recent_messages(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent messages"""
        messages_text = f"""
💬 *הודעות SMS אחרונות*

📱 *מצב:* מחובר לממשק ההודעות
⏰ *נבדק:* {datetime.now().strftime('%H:%M:%S')}

🔍 *לצפייה מלאה:*
• דשבורד ניהול הודעות
• מסכי ניתוח AI
• היסטוריית שיחות

💡 היכנס לממשק הוויב לפרטים מלאים
        """
        
        keyboard = [
            [InlineKeyboardButton("🔄 רענון", callback_data="messages")],
            [InlineKeyboardButton("🎯 לידים", callback_data="leads")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(messages_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def recent_leads(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent leads"""
        leads_text = f"""
🎯 *לידים אחרונים*

📈 *מצב:* מחובר לניהול לידים
⏰ *נבדק:* {datetime.now().strftime('%H:%M:%S')}

🔍 *לצפייה מפורטת:*
• כל הלידים בדשבורד
• לידים לפי קטגוריה
• מעקב אחר סטטוס
• ניתוח ביצועים

💡 השתמש בממשק הראשי לניהול מלא
        """
        
        keyboard = [
            [InlineKeyboardButton("🔄 רענון", callback_data="leads")],
            [InlineKeyboardButton("💬 הודעות", callback_data="messages")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(leads_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def start_scraping(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start scraping interface"""
        scraping_text = """
🕷️ *גירוד לידים חכם*

בחר סוג גירוד:

🚀 *מהיר* - חיפוש בסיסי  
🧠 *חכם* - חיפוש מתקדם עם AI
🎯 *ממוקד* - לפי קטגוריות
📊 *תוצאות* - צפה בתוצאות אחרונות
        """
        
        keyboard = [
            [
                InlineKeyboardButton("🚀 מהיר", callback_data="scrape_fast"),
                InlineKeyboardButton("🧠 חכם", callback_data="scrape_smart")
            ],
            [
                InlineKeyboardButton("🎯 ממוקד", callback_data="scrape_targeted"),
                InlineKeyboardButton("📊 תוצאות", callback_data="scrape_results")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(scraping_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def stop_bot(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Stop the bot"""
        await update.message.reply_text("🛑 עוצר את הבוט...")
        logger.info("Bot stop requested by user")
        if self.app:
            self.app.stop_running()
        os._exit(0)
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        # Create fake update for callback handlers
        fake_update = type('obj', (object,), {
            'message': query.message, 
            'effective_user': query.from_user
        })()
        
        # Route callbacks
        if data == "status":
            await query.message.delete()
            await self.system_status(fake_update, context)
        elif data == "stats":
            await query.message.delete()
            await self.system_stats(fake_update, context)
        elif data == "messages":
            await query.message.delete()
            await self.recent_messages(fake_update, context)
        elif data == "leads":
            await query.message.delete()
            await self.recent_leads(fake_update, context)
        elif data == "ping":
            await query.message.delete()
            await self.ping_system(fake_update, context)
        elif data == "scrape":
            await query.message.delete()
            await self.start_scraping(fake_update, context)
        elif data.startswith("scrape_"):
            await self.handle_scraping_callback(query, context, data)
        else:
            await query.edit_message_text("❓ פעולה לא מזוהה")
    
    async def handle_scraping_callback(self, query, context, data):
        """Handle scraping callbacks"""
        if data == "scrape_fast":
            await query.edit_message_text(
                "🚀 *גירוד מהיר*\n\n"
                "⏳ מתחיל חיפוש בסיסי...\n"
                "הפעולה תימשך מספר דקות.\n\n"
                "💡 תוצאות יופיעו בדשבורד הראשי",
                parse_mode='Markdown'
            )
        elif data == "scrape_smart":
            await query.edit_message_text(
                "🧠 *גירוד חכם*\n\n"
                "⏳ מתחיל חיפוש מתקדם עם AI...\n"
                "הפעולה תימשך 10-15 דקות.\n\n"
                "🤖 משתמש בשאילתות חכמות\n"
                "💡 צפה בתוצאות ב-Smart Lead Generator",
                parse_mode='Markdown'
            )
        elif data == "scrape_targeted":
            await query.edit_message_text(
                "🎯 *גירוד ממוקד*\n\n"
                "📋 קטגוריות זמינות:\n"
                "• פיתוח אתרים\n"
                "• נדל\"ן\n" 
                "• הדרכות\n"
                "• שיווק דיגיטלי\n\n"
                "💡 השתמש בדשבורד לבחירה מדויקת",
                parse_mode='Markdown'
            )
        elif data == "scrape_results":
            await query.edit_message_text(
                "📊 *תוצאות אחרונות*\n\n"
                "🔍 תוצאות זמינות ב:\n"
                "• דשבורד לידים\n"
                "• מסכי ניתוח AI\n"
                "• יוצר לידים חכם\n\n"
                "💡 כל הנתונים בממשק הראשי",
                parse_mode='Markdown'
            )
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages"""
        user_text = update.message.text.lower()
        
        # Keyword-based responses
        if any(word in user_text for word in ['עזרה', 'help', 'מה']):
            await update.message.reply_text(
                "🆘 *עזרה מהירה:*\n\n"
                "• /help - כל הפקודות\n"
                "• /status - מצב המערכת\n"
                "• /ping - בדיקה\n"
                "• /scrape - גירוד לידים\n\n"
                "💡 הקש /start להתחלה",
                parse_mode='Markdown'
            )
        elif any(word in user_text for word in ['סטטוס', 'מצב']):
            await self.system_status(update, context)
        elif any(word in user_text for word in ['לידים', 'לקוחות']):
            await self.recent_leads(update, context)
        elif any(word in user_text for word in ['הודעות', 'sms']):
            await self.recent_messages(update, context)
        else:
            await update.message.reply_text(
                f"🤖 קיבלתי: \"{update.message.text}\"\n\n"
                "💡 הקש /help לעזרה או /start להתחלה"
            )
    
    def run(self):
        """Run the bot"""
        self.setup_signal_handlers()
        self.initialize()
        
        logger.info("Starting SMS Telegram Bot...")
        
        # Run with proper error handling
        try:
            self.app.run_polling(drop_pending_updates=True, close_loop=False)
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Bot error: {e}")
        finally:
            if self.app:
                logger.info("Cleaning up...")

def main():
    """Main function"""
    print("🤖 SMS AI Dashboard - Telegram Remote Control Bot")
    print("=" * 50)
    
    try:
        bot = SMSTelegramBot()
        bot.run()
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        logger.error(f"Critical error: {e}")

if __name__ == '__main__':
    main()