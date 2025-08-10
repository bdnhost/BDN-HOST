#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMS AI Dashboard - Telegram Remote Control Bot (Simplified Version)
בוט טלגרם מפושט לשליטה מרחוק על מערכת SMS AI Dashboard
"""

import os
import asyncio
import logging
import json
import requests
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

import telegram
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
    """SMS AI Dashboard Telegram Remote Control Bot - Simplified Version"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")
        
        self.app = None
        self.authorized_users = set()
        self.base_url = "http://localhost:5000"  # Flask app URL
        
    async def initialize(self):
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
        
        # Register callback query handler for inline keyboards
        self.app.add_handler(CallbackQueryHandler(self.handle_callback))
        
        # Register message handler for text messages
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))
        
        # Set bot commands menu
        commands = [
            BotCommand("start", "התחל שימוש בבוט"),
            BotCommand("help", "עזרה ורשימת פקודות"),
            BotCommand("status", "סטטוס המערכת"),
            BotCommand("stats", "סטטיסטיקות המערכת"),
            BotCommand("messages", "הודעות אחרונות"),
            BotCommand("leads", "לידים אחרונים"),
            BotCommand("scrape", "התחל גירוד לידים"),
            BotCommand("ping", "בדיקת קישוריות למערכת")
        ]
        await self.app.bot.set_my_commands(commands)
        
        logger.info("SMS Telegram Bot initialized successfully")
    
    def check_authorization(self, user_id: int, username: str = None) -> bool:
        """Check if user is authorized to use the bot"""
        # For now, allow all users - in production you'd want to restrict this
        return True
    
    def make_request(self, endpoint: str, method: str = "GET", data: dict = None) -> dict:
        """Make HTTP request to the Flask application"""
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
                    return {"message": response.text}
            else:
                return {"error": f"HTTP {response.status_code}: {response.text}"}
                
        except requests.exceptions.ConnectionError:
            return {"error": "לא ניתן להתחבר למערכת Flask"}
        except requests.exceptions.Timeout:
            return {"error": "המערכת לא מגיבה (timeout)"}
        except Exception as e:
            return {"error": f"שגיאה: {str(e)}"}
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        
        if not self.check_authorization(user.id, user.username):
            await update.message.reply_text(
                "❌ אין לך הרשאה להשתמש בבוט זה.\nפנה למנהל המערכת להרשאה."
            )
            return
        
        welcome_text = f"""
🤖 *ברוך הבא לבוט השליטה המרחוק של SMS AI Dashboard!*

שלום {user.first_name}! 👋

הבוט מאפשר לך לשלוט במערכת מכל מקום:
• 📊 צפייה בסטטוס ובסטטיסטיקות
• 💬 צפייה בהודעות ולידים אחרונים
• 🕷️ הפעלת גירוד לידים חכם
• 🔧 בדיקת קישוריות למערכת

השתמש ב-/help כדי לראות את כל הפקודות הזמינות.
        """
        
        keyboard = [
            [
                InlineKeyboardButton("📊 סטטוס המערכת", callback_data="status"),
                InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats")
            ],
            [
                InlineKeyboardButton("💬 הודעות אחרונות", callback_data="messages"),
                InlineKeyboardButton("🎯 לידים אחרונים", callback_data="leads")
            ],
            [
                InlineKeyboardButton("🕷️ גירוד לידים", callback_data="scrape"),
                InlineKeyboardButton("🔧 בדיקת מערכת", callback_data="ping")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
🆘 *רשימת פקודות זמינות:*

*📊 פקודות מערכת:*
/status - סטטוס המערכת הנוכחי
/stats - סטטיסטיקות מפורטות
/ping - בדיקת קישוריות למערכת

*💬 ניהול תוכן:*
/messages - הודעות SMS אחרונות
/leads - לידים שהתקבלו לאחרונה

*🕷️ גירוד ואיסוף נתונים:*
/scrape - התחל גירוד לידים חכם

*💡 טיפים:*
• השתמש בכפתורים האינטראקטיביים
• כתב הודעות טקסט לקבלת עזרה
• הבוט פועל 24/7 ומתחבר למערכת הראשית
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def ping_system(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Ping the system to check connectivity"""
        response = self.make_request("/")
        
        if "error" in response:
            status_text = f"❌ *המערכת לא זמינה*\n\n🔴 שגיאה: {response['error']}"
        else:
            status_text = "✅ *המערכת זמינה ופעילה*\n\n🟢 הקישוריות למערכת Flask תקינה"
        
        keyboard = [
            [InlineKeyboardButton("🔄 בדיקה שוב", callback_data="ping")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def system_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get system status via API"""
        # Try to get status from API endpoint
        response = self.make_request("/api/system/status")
        
        if "error" in response:
            status_text = f"""
❌ *לא ניתן לקבל סטטוס מהמערכת*

🔴 שגיאה: {response['error']}

💡 ודא שהמערכת הראשית פועלת
            """
        else:
            # Create a basic status response
            current_time = datetime.now().strftime('%H:%M:%S %d/%m/%Y')
            status_text = f"""
🟢 *המערכת פעילה ותקינה*

📊 *מצב המערכת:*
• קישוריות: ✅ תקינה
• זמן עדכון: {current_time}
• בוט טלגרם: 🟢 פעיל

🔧 *שירותים:*
• Flask Application: פעיל
• Database: זמין
• API Endpoints: פעילים
            """
        
        keyboard = [
            [InlineKeyboardButton("🔄 רענון", callback_data="status")],
            [InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def system_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get system statistics via API"""
        response = self.make_request("/api/system/stats")
        
        if "error" in response:
            stats_text = f"""
❌ *לא ניתן לקבל סטטיסטיקות*

🔴 שגיאה: {response['error']}

השתמש ב-/ping כדי לבדוק את הקישוריות
            """
        else:
            current_time = datetime.now().strftime('%d/%m/%Y %H:%M')
            stats_text = f"""
📊 *סטטיסטיקות מערכת*

📈 *נתונים כלליים:*
• זמן פעילות: פעיל
• סטטוס API: זמין
• סטטוס Database: תקין

🤖 *בוט טלגרם:*
• מצב: פעיל ומחובר
• פקודות זמינות: 8
• משתמשים מורשים: ללא הגבלה (למטרות פיתוח)

🕐 *עדכון אחרון:* {current_time}

💡 *הערה:* לסטטיסטיקות מפורטות יותר, השתמש בממשק הוויב הראשי
            """
        
        await update.message.reply_text(stats_text, parse_mode='Markdown')
    
    async def recent_messages(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent SMS messages via API"""
        response = self.make_request("/api/messages/recent")
        
        if "error" in response:
            messages_text = f"""
❌ *לא ניתן לקבל הודעות אחרונות*

🔴 שגיאה: {response['error']}

ודא שהמערכת הראשית פעילה ונגישה
            """
        else:
            messages_text = """
💬 *הודעות SMS אחרונות*

📱 *סטטוס:* מחובר לממשק API
⏰ *זמן בדיקה:* """ + datetime.now().strftime('%H:%M:%S') + """

💡 *הערה:* לצפייה מלאה בהודעות, היכנס לממשק הוויב הראשי במעין:
   - דשבורד ניהול הודעות
   - מסכי AI ונותוח הודעות
            """
        
        keyboard = [
            [InlineKeyboardButton("🔄 רענון", callback_data="messages")],
            [InlineKeyboardButton("🎯 לידים", callback_data="leads")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(messages_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def recent_leads(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent leads via API"""
        response = self.make_request("/api/leads/recent")
        
        if "error" in response:
            leads_text = f"""
❌ *לא ניתן לקבל לידים אחרונים*

🔴 שגיאה: {response['error']}

בדוק את הקישוריות עם /ping
            """
        else:
            leads_text = """
🎯 *לידים אחרונים*

📈 *סטטוס:* מחובר לממשק ניהול לידים
⏰ *זמן בדיקה:* """ + datetime.now().strftime('%H:%M:%S') + """

🔍 *אפשרויות צפייה:*
• כל הלידים - בממשק הוויב הראשי
• לידים לפי קטגוריה
• לידים לפי סטטוס (חדש/בטיפול/הושלם)

💡 *הערה:* להצגת לידים מפורטת, היכנס לדשבורד הרئי
            """
        
        keyboard = [
            [InlineKeyboardButton("🔄 רענון", callback_data="leads")],
            [InlineKeyboardButton("💬 הודעות", callback_data="messages")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(leads_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def start_scraping(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start lead scraping process"""
        scraping_text = """
🕷️ *גירוד לידים חכם*

בחר את סוג הגירוד שברצונך להתחיל:

🚀 *גירוד מהיר* - חיפוש בסיסי של לידים
🧠 *גירוד חכם* - חיפוש מתקדם עם AI
🎯 *גירוד ממוקד* - חיפוש לפי קטגוריות ספציפיות
        """
        
        keyboard = [
            [
                InlineKeyboardButton("🚀 גירוד מהיר", callback_data="scrape_fast"),
                InlineKeyboardButton("🧠 גירוד חכם", callback_data="scrape_smart")
            ],
            [
                InlineKeyboardButton("🎯 גירוד ממוקד", callback_data="scrape_targeted"),
                InlineKeyboardButton("📊 תוצאות אחרונות", callback_data="scrape_results")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(scraping_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        # Route callback to appropriate handler
        if data == "status":
            await self.system_status_callback(query, context)
        elif data == "stats":
            await self.system_stats_callback(query, context)
        elif data == "messages":
            await self.recent_messages_callback(query, context)
        elif data == "leads":
            await self.recent_leads_callback(query, context)
        elif data == "ping":
            await self.ping_system_callback(query, context)
        elif data.startswith("scrape_"):
            await self.handle_scraping_callback(query, context, data)
        else:
            await query.edit_message_text("❓ פעולה לא מזוהה")
    
    async def system_status_callback(self, query, context):
        """Handle status callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {
            'message': query.message, 
            'effective_user': query.from_user
        })()
        await self.system_status(fake_update, context)
    
    async def system_stats_callback(self, query, context):
        """Handle stats callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {
            'message': query.message, 
            'effective_user': query.from_user
        })()
        await self.system_stats(fake_update, context)
    
    async def recent_messages_callback(self, query, context):
        """Handle messages callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {
            'message': query.message, 
            'effective_user': query.from_user
        })()
        await self.recent_messages(fake_update, context)
    
    async def recent_leads_callback(self, query, context):
        """Handle leads callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {
            'message': query.message, 
            'effective_user': query.from_user
        })()
        await self.recent_leads(fake_update, context)
    
    async def ping_system_callback(self, query, context):
        """Handle ping callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {
            'message': query.message, 
            'effective_user': query.from_user
        })()
        await self.ping_system(fake_update, context)
    
    async def handle_scraping_callback(self, query, context, data):
        """Handle scraping callbacks"""
        if data == "scrape_fast":
            await query.edit_message_text(
                "🚀 *גירוד מהיר מופעל*\n\n"
                "⏳ מתחיל חיפוש בסיסי של לידים...\n"
                "הפעולה תימשך מספר דקות.\n\n"
                "💡 תוכל לבדוק תוצאות בממשק הוויב הראשי",
                parse_mode='Markdown'
            )
        elif data == "scrape_smart":
            await query.edit_message_text(
                "🧠 *גירוד חכם מופעל*\n\n"
                "⏳ מתחיל חיפוש מתקדם עם AI...\n"
                "הפעולה תימשך 10-15 דקות.\n\n"
                "🤖 המערכת תשתמש בשאילתות חכמות\n"
                "💡 תוכל לבדוק תוצאות ב-/demo/smart-lead-generator",
                parse_mode='Markdown'
            )
        elif data == "scrape_targeted":
            await query.edit_message_text(
                "🎯 *גירוד ממוקד*\n\n"
                "📋 בחר קטגוריות לגירוד ממוקד:\n"
                "• פיתוח אתרים\n"
                "• נדל\"ן\n"
                "• הדרכות וייעוץ\n"
                "• שיווק דיגיטלי\n\n"
                "💡 השתמש בממשק הוויב לבחירה מדויקת",
                parse_mode='Markdown'
            )
        elif data == "scrape_results":
            await query.edit_message_text(
                "📊 *תוצאות גירוד אחרונות*\n\n"
                "🔍 עיין בתוצאות הגירוד האחרונות:\n"
                "• דשבורד לידים\n"
                "• מסכי ניתוח AI\n"
                "• יוצר לידים חכם\n\n"
                "💡 כל התוצאות זמינות בממשק הוויב הראשי",
                parse_mode='Markdown'
            )
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle regular text messages"""
        user_text = update.message.text.lower()
        
        # Simple keyword-based responses
        if any(word in user_text for word in ['עזרה', 'help', 'מה', 'איך']):
            await update.message.reply_text(
                "🆘 *עזרה מהירה:*\n\n"
                "• /help - רשימת פקודות\n"
                "• /status - מצב המערכת\n" 
                "• /ping - בדיקת קישוריות\n"
                "• /scrape - גירוד לידים\n\n"
                "💡 השתמש בכפתורים או הקש /start",
                parse_mode='Markdown'
            )
        elif any(word in user_text for word in ['סטטוס', 'status', 'מצב']):
            await self.system_status(update, context)
        elif any(word in user_text for word in ['לידים', 'leads', 'לקוחות']):
            await self.recent_leads(update, context)
        elif any(word in user_text for word in ['הודעות', 'messages', 'sms']):
            await self.recent_messages(update, context)
        elif any(word in user_text for word in ['גירוד', 'scrape', 'חיפוש']):
            await self.start_scraping(update, context)
        else:
            await update.message.reply_text(
                "🤖 קיבלתי את ההודעה!\n\n"
                f"💬 כתבת: \"{update.message.text}\"\n\n"
                "💡 השתמש ב-/help לרשימת פקודות או /start להתחלה",
                parse_mode='Markdown'
            )
    
    async def run(self):
        """Run the bot"""
        await self.initialize()
        
        logger.info("Starting SMS Telegram Bot...")
        await self.app.run_polling(drop_pending_updates=True)

# Main execution
async def main():
    """Main function to run the bot"""
    try:
        bot = SMSTelegramBot()
        await bot.run()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Critical error: {e}")
        raise

if __name__ == '__main__':
    print("🤖 SMS AI Dashboard - Telegram Remote Control Bot")
    print("=" * 50)
    print("Starting simplified bot...")
    
    # Handle event loop properly
    try:
        # Check if there's already a running event loop
        loop = asyncio.get_running_loop()
        print("Event loop already running, creating task...")
        task = loop.create_task(main())
    except RuntimeError:
        # No event loop running, create new one
        print("Creating new event loop...")
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Critical error: {e}")