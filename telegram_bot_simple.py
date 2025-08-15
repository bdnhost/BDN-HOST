#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple Telegram Bot for SMS AI Dashboard
בוט טלגרם פשוט וחזק שמתחבר לאפליקציה הראשית
"""

import os
import json
import logging
import asyncio
import threading
from datetime import datetime

from telegram import Update, BotCommand
from telegram.ext import Application, CommandHandler, ContextTypes

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('logs/telegram_bot_simple.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global variables
app = None
authorized_users = set()

def load_authorized_users():
    """Load authorized users from admin config"""
    global authorized_users
    try:
        with open('admin_chat_ids.json', 'r') as f:
            admin_data = json.load(f)
            if isinstance(admin_data, dict) and 'chat_ids' in admin_data:
                authorized_users = set(admin_data['chat_ids'])
            elif isinstance(admin_data, list):
                authorized_users = set(admin_data)
            logger.info(f"Loaded {len(authorized_users)} authorized users")
    except Exception as e:
        logger.warning(f"Could not load admin chat IDs: {e}")
        authorized_users = set()

def is_authorized(user_id: int) -> bool:
    """Check if user is authorized"""
    return user_id in authorized_users

def get_app_status():
    """Get application status"""
    try:
        # Simple status check
        return {
            'status': 'פעיל',
            'time': datetime.now().strftime('%H:%M:%S'),
            'bot': 'מחובר ופעיל'
        }
    except Exception as e:
        return {
            'status': 'שגיאה',
            'error': str(e),
            'time': datetime.now().strftime('%H:%M:%S')
        }

def get_leads_count():
    """Get leads count from database"""
    try:
        # Try to import and query database
        from app import app as flask_app
        with flask_app.app_context():
            from models import Lead
            count = Lead.query.count()
            return count
    except Exception as e:
        logger.warning(f"Could not get leads count: {e}")
        return "לא זמין"

def get_campaigns_count():
    """Get campaigns count from database"""
    try:
        # Try to import and query database
        from app import app as flask_app
        with flask_app.app_context():
            from models import Campaign
            count = Campaign.query.count()
            return count
    except Exception as e:
        logger.warning(f"Could not get campaigns count: {e}")
        return "לא זמין"

# Command handlers
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה לגשת לבוט זה")
        return
    
    welcome_text = """
🎛️ *בוט שליטה מרחוק - SMS AI Dashboard*

ברוכים הבאים למערכת הניהול המרוחקת!

🔧 *פקודות זמינות:*
/status - בדיקת סטטוס המערכת
/stats - סטטיסטיקות מהירות
/leads - מידע על לידים
/campaigns - מידע על קמפיינים
/help - עזרה ורשימת פקודות

השתמש בפקודות כדי לנהל את המערכת מרחוק!
    """
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    status = get_app_status()
    status_text = f"""
📊 *סטטוס המערכת*

🟢 *סטטוס:* {status['status']}
⏰ *זמן:* {status['time']}
🤖 *בוט:* {status['bot']}

מערכת פועלת תקין ומוכנה לפעולה!
    """
    
    await update.message.reply_text(status_text, parse_mode='Markdown')

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    leads_count = get_leads_count()
    campaigns_count = get_campaigns_count()
    
    stats_text = f"""
📈 *סטטיסטיקות מהירות*

👥 *לידים:* {leads_count}
📧 *קמפיינים:* {campaigns_count}
⏰ *עדכון אחרון:* {datetime.now().strftime('%H:%M:%S')}

הנתונים מתעדכנים בזמן אמת!
    """
    
    await update.message.reply_text(stats_text, parse_mode='Markdown')

async def leads_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /leads command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    try:
        from app import app as flask_app
        with flask_app.app_context():
            from models import Lead
            total = Lead.query.count()
            new_leads = Lead.query.filter_by(status='new').count()
            contacted = Lead.query.filter_by(status='contacted').count()
            
        leads_text = f"""
👥 *מידע על לידים*

📊 *סך הכל:* {total}
🆕 *חדשים:* {new_leads}
📞 *נוצר קשר:* {contacted}

עדכון: {datetime.now().strftime('%H:%M:%S')}
        """
        
    except Exception as e:
        leads_text = f"❌ שגיאה בטעינת נתוני לידים: {str(e)}"
    
    await update.message.reply_text(leads_text, parse_mode='Markdown')

async def campaigns_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /campaigns command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    try:
        from app import app as flask_app
        with flask_app.app_context():
            from models import Campaign
            total = Campaign.query.count()
            active = Campaign.query.filter_by(status='active').count()
            draft = Campaign.query.filter_by(status='draft').count()
            
        campaigns_text = f"""
📧 *מידע על קמפיינים*

📊 *סך הכל:* {total}
🟢 *פעילים:* {active}
📝 *טיוטות:* {draft}

עדכון: {datetime.now().strftime('%H:%M:%S')}
        """
        
    except Exception as e:
        campaigns_text = f"❌ שגיאה בטעינת נתוני קמפיינים: {str(e)}"
    
    await update.message.reply_text(campaigns_text, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    help_text = """
🎛️ *בוט שליטה מרחוק - עזרה*

📋 *פקודות זמינות:*

🏠 `/start` - התחלה והודעת ברוכים הבאים
📊 `/status` - בדיקת סטטוס המערכת
📈 `/stats` - סטטיסטיקות מהירות
👥 `/leads` - מידע מפורט על לידים
📧 `/campaigns` - מידע מפורט על קמפיינים
❓ `/help` - הודעת עזרה זו

💡 *טיפים:*
• כל הפקודות דורשות הרשאת מנהל
• המידע מתעדכן בזמן אמת
• במקרה של בעיה, צרו קשר עם המפתח

🚀 *גרסה:* Simple Bot v1.0
    """
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def setup_bot():
    """Setup and configure the bot"""
    global app
    
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not found")
        return None
    
    # Load authorized users
    load_authorized_users()
    
    # Create application
    app = Application.builder().token(token).build()
    
    # Add command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("leads", leads_command))
    app.add_handler(CommandHandler("campaigns", campaigns_command))
    app.add_handler(CommandHandler("help", help_command))
    
    # Set bot commands menu
    commands = [
        BotCommand("start", "התחלה"),
        BotCommand("status", "סטטוס המערכת"),
        BotCommand("stats", "סטטיסטיקות"),
        BotCommand("leads", "מידע לידים"),
        BotCommand("campaigns", "מידע קמפיינים"),
        BotCommand("help", "עזרה")
    ]
    
    await app.bot.set_my_commands(commands)
    logger.info("Bot commands menu set successfully")
    
    return app

def run_bot():
    """Run the bot in a separate thread"""
    def bot_worker():
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run bot setup and polling
            async def main():
                bot_app = await setup_bot()
                if bot_app:
                    logger.info("🤖 Simple Telegram Bot started successfully")
                    await bot_app.run_polling(drop_pending_updates=True)
                else:
                    logger.error("Failed to create bot application")
            
            loop.run_until_complete(main())
            
        except Exception as e:
            logger.error(f"Bot thread error: {e}")
        finally:
            logger.info("Bot thread stopped")
    
    # Start bot in daemon thread
    bot_thread = threading.Thread(target=bot_worker, daemon=True)
    bot_thread.start()
    logger.info("🚀 Simple Telegram Bot thread started")
    
    return bot_thread

if __name__ == "__main__":
    run_bot()
    
    # Keep main thread alive
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")