#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Working Telegram Bot for SMS AI Dashboard
בוט טלגרם עובד שמתחבר לאפליקציה הראשית ללא שגיאות
"""

import os
import json
import logging
import asyncio
import threading
from datetime import datetime, timedelta

from telegram import Update, BotCommand, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('logs/telegram_bot_working.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global variables
app_instance = None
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

def get_database_stats():
    """Get database statistics safely"""
    try:
        from app import app as flask_app
        with flask_app.app_context():
            from models import Message, Lead, Campaign, Brand
            
            # Count records safely
            total_messages = Message.query.count()
            total_leads = Lead.query.count()
            total_campaigns = Campaign.query.count()
            total_brands = Brand.query.count()
            
            # Get today's activity
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            # Count today's records safely
            today_messages = Message.query.filter(
                Message.sent_at >= today
            ).count() if hasattr(Message, 'sent_at') else 0
            
            today_leads = Lead.query.filter(
                Lead.created_at >= today
            ).count() if hasattr(Lead, 'created_at') else 0
            
            return {
                'total_messages': total_messages,
                'total_leads': total_leads, 
                'total_campaigns': total_campaigns,
                'total_brands': total_brands,
                'today_messages': today_messages,
                'today_leads': today_leads
            }
    except Exception as e:
        logger.warning(f"Could not get database stats: {e}")
        return {
            'total_messages': 'N/A',
            'total_leads': 'N/A',
            'total_campaigns': 'N/A', 
            'total_brands': 'N/A',
            'today_messages': 'N/A',
            'today_leads': 'N/A'
        }

def get_recent_leads():
    """Get recent leads safely"""
    try:
        from app import app as flask_app
        with flask_app.app_context():
            from models import Lead
            
            leads = Lead.query.order_by(
                Lead.created_at.desc() if hasattr(Lead, 'created_at') else Lead.id.desc()
            ).limit(5).all()
            
            return [{
                'id': lead.id,
                'name': lead.name or 'ללא שם',
                'phone': getattr(lead, 'phone_number', getattr(lead, 'phone', 'ללא טלפון')),
                'email': getattr(lead, 'email', 'ללא אימייל'),
                'source': getattr(lead, 'source', 'לא ידוע'),
                'created_at': lead.created_at.strftime('%d/%m %H:%M') if hasattr(lead, 'created_at') and lead.created_at else 'לא ידוע'
            } for lead in leads]
            
    except Exception as e:
        logger.warning(f"Could not get recent leads: {e}")
        return []

def get_recent_messages():
    """Get recent messages safely"""
    try:
        from app import app as flask_app
        with flask_app.app_context():
            from models import Message
            
            messages = Message.query.order_by(
                Message.sent_at.desc() if hasattr(Message, 'sent_at') else Message.id.desc()
            ).limit(5).all()
            
            return [{
                'id': msg.id,
                'sender': getattr(msg, 'sender', getattr(msg, 'sender_phone', 'לא ידוע')),
                'content': (msg.content or 'ללא תוכן')[:50] + ('...' if len(msg.content or '') > 50 else ''),
                'sent_at': msg.sent_at.strftime('%d/%m %H:%M') if hasattr(msg, 'sent_at') and msg.sent_at else 'לא ידוע'
            } for msg in messages]
            
    except Exception as e:
        logger.warning(f"Could not get recent messages: {e}")
        return []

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
/messages - הודעות אחרונות
/help - עזרה ורשימת פקודות

השתמש בפקודות כדי לנהל את המערכת מרחוק!
    """
    
    keyboard = [
        [
            InlineKeyboardButton("📊 סטטוס", callback_data="status"),
            InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats")
        ],
        [
            InlineKeyboardButton("🎯 לידים", callback_data="leads"),
            InlineKeyboardButton("💬 הודעות", callback_data="messages")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    try:
        # Test database connection
        from sqlalchemy import text
        from app import app as flask_app, db
        
        with flask_app.app_context():
            db.session.execute(text('SELECT 1'))
            db_status = "✅ מחובר"
    except Exception as e:
        db_status = f"❌ שגיאה: {str(e)[:50]}"
    
    stats = get_database_stats()
    
    status_text = f"""
📊 *סטטוס המערכת*

🗄️ *מסד נתונים:* {db_status}
⏰ *זמן:* {datetime.now().strftime('%H:%M:%S')}
🤖 *בוט:* מחובר ופעיל

📈 *נתונים:*
• הודעות: {stats['total_messages']}
• לידים: {stats['total_leads']}
• קמפיינים: {stats['total_campaigns']}

🗓️ *היום:*
• הודעות חדשות: {stats['today_messages']}
• לידים חדשים: {stats['today_leads']}

מערכת פועלת תקין ומוכנה לפעולה!
    """
    
    keyboard = [[InlineKeyboardButton("🔄 רענון", callback_data="status")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    stats = get_database_stats()
    
    stats_text = f"""
📈 *סטטיסטיקות מהירות*

📊 *נתונים כלליים:*
• סך הכל הודעות: {stats['total_messages']}
• סך הכל לידים: {stats['total_leads']}
• קמפיינים: {stats['total_campaigns']}
• מותגים: {stats['total_brands']}

🗓️ *פעילות היום:*
• הודעות חדשות: {stats['today_messages']}
• לידים חדשים: {stats['today_leads']}

⏰ *עדכון אחרון:* {datetime.now().strftime('%H:%M:%S')}

הנתונים מתעדכנים בזמן אמת!
    """
    
    keyboard = [[InlineKeyboardButton("🔄 רענון", callback_data="stats")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(stats_text, reply_markup=reply_markup, parse_mode='Markdown')

async def leads_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /leads command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    leads = get_recent_leads()
    
    if not leads:
        await update.message.reply_text("📭 אין לידים במערכת או שגיאה בטעינה")
        return
    
    leads_text = f"🎯 *לידים אחרונים ({len(leads)}):*\n\n"
    
    for i, lead in enumerate(leads, 1):
        leads_text += f"*{i}.* {lead['name']}\n"
        leads_text += f"📱 {lead['phone']}\n"
        leads_text += f"📧 {lead['email']}\n"
        leads_text += f"📍 {lead['source']}\n"
        leads_text += f"🕐 {lead['created_at']}\n\n"
    
    keyboard = [[InlineKeyboardButton("🔄 רענון", callback_data="leads")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(leads_text, reply_markup=reply_markup, parse_mode='Markdown')

async def messages_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /messages command"""
    user_id = update.effective_user.id
    
    if not is_authorized(user_id):
        await update.message.reply_text("🚫 לא מורשה")
        return
    
    messages = get_recent_messages()
    
    if not messages:
        await update.message.reply_text("📭 אין הודעות במערכת או שגיאה בטעינה")
        return
    
    messages_text = f"💬 *הודעות אחרונות ({len(messages)}):*\n\n"
    
    for i, msg in enumerate(messages, 1):
        messages_text += f"*{i}.* מ-{msg['sender']}\n"
        messages_text += f"💬 {msg['content']}\n"
        messages_text += f"🕐 {msg['sent_at']}\n\n"
    
    keyboard = [[InlineKeyboardButton("🔄 רענון", callback_data="messages")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(messages_text, reply_markup=reply_markup, parse_mode='Markdown')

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
    
    keyboard = [[InlineKeyboardButton("🔄 רענון", callback_data="campaigns")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(campaigns_text, reply_markup=reply_markup, parse_mode='Markdown')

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
🎯 `/leads` - מידע מפורט על לידים
📧 `/campaigns` - מידע מפורט על קמפיינים
💬 `/messages` - הודעות SMS אחרונות
❓ `/help` - הודעת עזרה זו

💡 *טיפים:*
• כל הפקודות דורשות הרשאת מנהל
• המידע מתעדכן בזמן אמת
• השתמש בכפתורים האינטראקטיביים

🚀 *גרסה:* Working Bot v1.0
    """
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard callbacks"""
    query = update.callback_query
    await query.answer()
    
    callback_map = {
        "status": status_command,
        "stats": stats_command,
        "leads": leads_command,
        "messages": messages_command,
        "campaigns": campaigns_command
    }
    
    if query.data in callback_map:
        # Create a pseudo update object for the callback
        pseudo_update = Update(
            update_id=update.update_id,
            message=query.message,
            callback_query=query
        )
        await callback_map[query.data](pseudo_update, context)

async def setup_bot():
    """Setup and configure the bot"""
    global app_instance
    
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not found")
        return None
    
    # Load authorized users
    load_authorized_users()
    
    # Create application
    app_instance = Application.builder().token(token).build()
    
    # Add command handlers
    app_instance.add_handler(CommandHandler("start", start_command))
    app_instance.add_handler(CommandHandler("status", status_command))
    app_instance.add_handler(CommandHandler("stats", stats_command))
    app_instance.add_handler(CommandHandler("leads", leads_command))
    app_instance.add_handler(CommandHandler("campaigns", campaigns_command))
    app_instance.add_handler(CommandHandler("messages", messages_command))
    app_instance.add_handler(CommandHandler("help", help_command))
    
    # Add callback handler
    from telegram.ext import CallbackQueryHandler
    app_instance.add_handler(CallbackQueryHandler(handle_callback))
    
    # Set bot commands menu
    commands = [
        BotCommand("start", "התחלה"),
        BotCommand("status", "סטטוס המערכת"),
        BotCommand("stats", "סטטיסטיקות"),
        BotCommand("leads", "מידע לידים"),
        BotCommand("campaigns", "מידע קמפיינים"),
        BotCommand("messages", "הודעות אחרונות"),
        BotCommand("help", "עזרה")
    ]
    
    await app_instance.bot.set_my_commands(commands)
    logger.info("Bot commands menu set successfully")
    
    return app_instance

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
                    logger.info("🤖 Working Telegram Bot started successfully")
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
    logger.info("🚀 Working Telegram Bot thread started")
    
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