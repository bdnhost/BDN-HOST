#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMS AI Dashboard - Telegram Remote Control Bot (Fixed Version)
בוט טלגרם לשליטה מרחוק על מערכת SMS AI Dashboard
"""

import os
import asyncio
import logging
import json
import threading
import time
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
    level=logging.INFO,
    handlers=[
        logging.FileHandler('logs/telegram_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import our application models and services
FLASK_AVAILABLE = False
try:
    from models import db, Message, Lead, Campaign, Brand, Product
    from app import app
    from services.enhanced_llm_service import EnhancedLLMService
    FLASK_AVAILABLE = True
    logger.info("Flask components loaded successfully")
except ImportError as e:
    logger.warning(f"Flask app components not available: {e}")

class SMSTelegramBotFixed:
    """Enhanced SMS AI Dashboard Telegram Remote Control Bot"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")
        
        self.app = None
        self.authorized_users = self._load_authorized_users()
        self.llm_service = None
        self.is_running = False
        
        if FLASK_AVAILABLE:
            try:
                self.llm_service = EnhancedLLMService()
                logger.info("LLM service initialized")
            except Exception as e:
                logger.warning(f"LLM service not available: {e}")
    
    def _load_authorized_users(self) -> set:
        """Load authorized user IDs from admin config"""
        try:
            with open('admin_chat_ids.json', 'r') as f:
                admin_data = json.load(f)
                if isinstance(admin_data, list):
                    return set(admin_data)
                elif isinstance(admin_data, dict) and 'chat_ids' in admin_data:
                    return set(admin_data['chat_ids'])
                return set()
        except Exception as e:
            logger.warning(f"Could not load admin chat IDs: {e}")
            return set()
    
    async def initialize(self):
        """Initialize the bot application with improved error handling"""
        try:
            # Create application with better configuration
            self.app = (Application.builder()
                       .token(self.token)
                       .concurrent_updates(True)
                       .build())
            
            # Register all command handlers
            self._register_handlers()
            
            # Set bot commands menu
            await self._set_bot_commands()
            
            logger.info("SMS Telegram Bot initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize bot: {e}")
            raise
    
    def _register_handlers(self):
        """Register all command and callback handlers"""
        handlers = [
            # Basic commands
            CommandHandler("start", self.start_command),
            CommandHandler("help", self.help_command),
            
            # System monitoring
            CommandHandler("status", self.system_status),
            CommandHandler("stats", self.system_stats),
            CommandHandler("health", self.health_check),
            
            # Data management
            CommandHandler("messages", self.recent_messages),
            CommandHandler("leads", self.recent_leads),
            CommandHandler("newleads", self.new_leads_today),
            
            # Campaign management
            CommandHandler("campaigns", self.manage_campaigns),
            CommandHandler("brands", self.manage_brands),
            CommandHandler("products", self.manage_products),
            
            # Advanced features
            CommandHandler("scrape", self.start_scraping),
            CommandHandler("ai", self.ai_analysis),
            CommandHandler("api", self.api_status),
            CommandHandler("export", self.export_data),
            
            # Quick actions
            CommandHandler("quick", self.quick_actions),
            CommandHandler("search", self.search_system),
            
            # Callback query handler
            CallbackQueryHandler(self.handle_callback),
            
            # Text message handler
            MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text)
        ]
        
        for handler in handlers:
            self.app.add_handler(handler)
        
        logger.info(f"Registered {len(handlers)} command handlers")
    
    async def _set_bot_commands(self):
        """Set bot commands menu"""
        commands = [
            BotCommand("start", "התחל שימוש בבוט"),
            BotCommand("help", "עזרה ורשימת פקודות"),
            BotCommand("status", "סטטוס המערכת"),
            BotCommand("stats", "סטטיסטיקות מפורטות"),
            BotCommand("health", "בדיקת תקינות מערכת"),
            BotCommand("messages", "הודעות אחרונות"),
            BotCommand("leads", "לידים אחרונים"),
            BotCommand("newleads", "לידים חדשים היום"),
            BotCommand("campaigns", "ניהול קמפיינים"),
            BotCommand("brands", "ניהול מותגים"),
            BotCommand("products", "ניהול מוצרים"),
            BotCommand("api", "סטטוס API"),
            BotCommand("quick", "פעולות מהירות"),
            BotCommand("search", "חיפוש במערכת")
        ]
        await self.app.bot.set_my_commands(commands)
        logger.info("Bot commands menu set successfully")
    
    def check_authorization(self, user_id: int, username: str = None) -> bool:
        """Check if user is authorized to use the bot"""
        # If no authorized users configured, allow all (development mode)
        if not self.authorized_users:
            return True
        return user_id in self.authorized_users
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Enhanced /start command"""
        user = update.effective_user
        
        if not self.check_authorization(user.id, user.username):
            await update.message.reply_text(
                "❌ אין לך הרשאה להשתמש בבוט זה.\n"
                "פנה למנהל המערכת להרשאה.\n"
                f"User ID: {user.id}"
            )
            return
        
        welcome_text = f"""
🤖 *ברוך הבא לבוט השליטה המרחוק של SMS AI Dashboard!*

שלום {user.first_name}! 👋

🚀 *הבוט מאפשר לך לשלוט במערכת מכל מקום:*

📊 *ניטור מערכת:*
• בדיקת סטטוס וביצועים
• צפייה בנתונים בזמן אמת
• בדיקת תקינות מערכת

💬 *ניהול תוכן:*
• צפייה בהודעות ולידים
• ניהול קמפיינים
• חיפוש וסינון נתונים

🔧 *כלים מתקדמים:*
• בדיקת סטטוס API
• ניתוח AI חכם
• ייצוא נתונים

השתמש ב-/help לרשימה מלאה של פקודות או בחר מהתפריט:
        """
        
        keyboard = [
            [
                InlineKeyboardButton("📊 סטטוס מערכת", callback_data="status"),
                InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats")
            ],
            [
                InlineKeyboardButton("💬 הודעות חדשות", callback_data="messages"),
                InlineKeyboardButton("🎯 לידים חדשים", callback_data="newleads")
            ],
            [
                InlineKeyboardButton("📢 קמפיינים", callback_data="campaigns"),
                InlineKeyboardButton("🏷️ מותגים", callback_data="brands")
            ],
            [
                InlineKeyboardButton("🔧 פעולות מהירות", callback_data="quick"),
                InlineKeyboardButton("🔍 חיפוש", callback_data="search")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Enhanced /help command"""
        help_text = """
🆘 *רשימת פקודות מלאה:*

*📊 ניטור מערכת:*
/status - סטטוס המערכת הנוכחי
/stats - סטטיסטיקות מפורטות
/health - בדיקת תקינות מלאה
/api - סטטוס External API

*💬 ניהול תוכן:*
/messages - הודעות SMS אחרונות
/leads - לידים שהתקבלו לאחרונה
/newleads - לידים חדשים מהיום
/search [טקסט] - חיפוש במערכת

*📈 ניהול עסקי:*
/campaigns - צפייה וניהול קמפיינים
/brands - ניהול מותגים
/products - ניהול מוצרים

*🔧 כלים מתקדמים:*
/quick - פעולות מהירות
/export - ייצוא נתונים
/ai [טקסט] - ניתוח AI מתקדם

*💡 טיפים לשימוש:*
• השתמש בכפתורים האינטראקטיביים
• כתוב הודעות טקסט לניתוח AI
• הבוט מעודכן בזמן אמת
• ניתן לחפש לידים לפי שם או טלפון
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def system_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Enhanced system status with real-time data"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                # Get comprehensive system statistics
                total_messages = db.session.query(Message).count()
                total_leads = db.session.query(Lead).count()
                total_campaigns = db.session.query(Campaign).count()
                total_brands = db.session.query(Brand).count()
                total_products = db.session.query(Product).count()
                
                # Get today's activity
                today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                today_messages = db.session.query(Message).filter(
                    Message.created_at >= today
                ).count()
                
                today_leads = db.session.query(Lead).filter(
                    Lead.created_at >= today
                ).count()
                
                # Get recent leads (last 2 hours)
                recent_time = datetime.now() - timedelta(hours=2)
                recent_leads = db.session.query(Lead).filter(
                    Lead.created_at >= recent_time
                ).count()
                
                # System health indicators
                health_status = "🟢 תקין"
                if total_messages == 0:
                    health_status = "🟡 אין הודעות"
                elif today_messages == 0 and datetime.now().hour > 6:
                    health_status = "🟡 אין פעילות היום"
                
                status_text = f"""
{health_status} *המערכת פעילה*

📊 *סטטיסטיקות כלליות:*
• סך הכל הודעות: {total_messages:,}
• סך הכל לידים: {total_leads:,}  
• קמפיינים פעילים: {total_campaigns}
• מותגים במערכת: {total_brands}
• מוצרים בקטלוג: {total_products}

📈 *פעילות היום:*
• הודעות חדשות: {today_messages}
• לידים חדשים: {today_leads}
• לידים אחרונים (2 שעות): {recent_leads}

🕐 *עדכון אחרון:* {datetime.now().strftime('%H:%M:%S')}
                """
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="status")],
                    [
                        InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats"),
                        InlineKeyboardButton("🔧 בדיקת תקינות", callback_data="health")
                    ],
                    [InlineKeyboardButton("🎯 לידים חדשים", callback_data="newleads")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error in system_status: {e}")
            await update.message.reply_text(f"❌ שגיאה בקבלת סטטוס: {str(e)}")
    
    async def new_leads_today(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show new leads from today"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                
                leads = db.session.query(Lead).filter(
                    Lead.created_at >= today
                ).order_by(Lead.created_at.desc()).limit(10).all()
                
                if not leads:
                    await update.message.reply_text("📭 אין לידים חדשים היום")
                    return
                
                leads_text = f"🎯 *לידים חדשים היום ({len(leads)}):*\n\n"
                
                for i, lead in enumerate(leads, 1):
                    created_time = lead.created_at.strftime('%H:%M')
                    source = lead.source or 'לא ידוע'
                    
                    leads_text += f"*{i}.* {lead.name or 'ללא שם'}\n"
                    leads_text += f"📱 {lead.phone or 'ללא טלפון'}\n"
                    leads_text += f"📧 {lead.email or 'ללא אימייל'}\n"
                    leads_text += f"🔗 מקור: {source}\n"
                    leads_text += f"🕐 {created_time}\n\n"
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="newleads")],
                    [InlineKeyboardButton("📊 כל הלידים", callback_data="leads")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(leads_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error in new_leads_today: {e}")
            await update.message.reply_text(f"❌ שגיאה בקבלת לידים: {str(e)}")
    
    async def api_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Check External API status"""
        try:
            import requests
            
            # Test external API endpoint
            api_url = "http://localhost:5000/api/leads/status"
            api_key = "general_api_2024_secure_key"
            
            headers = {
                'X-API-Key': api_key,
                'Content-Type': 'application/json'
            }
            
            response = requests.get(api_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                api_data = response.json()
                
                status_text = f"""
🟢 *External Leads API פעיל*

📊 *סטטיסטיקות API:*
• סך לידים במערכת: {api_data.get('statistics', {}).get('total_leads', 0)}
• לידים מ-API חיצוני: {api_data.get('statistics', {}).get('external_api_leads', 0)}

🔗 *נקודות קצה זמינות:*
• POST /api/leads/create
• POST /api/leads/bulk  
• GET /api/leads/status

📂 *מקורות נתמכים:*
{chr(10).join(['• ' + source for source in api_data.get('supported_sources', [])])}

🕐 *נבדק ב:* {datetime.now().strftime('%H:%M:%S')}
                """
            else:
                status_text = f"🔴 *External API לא זמין*\n\nStatus Code: {response.status_code}"
                
        except Exception as e:
            status_text = f"❌ *שגיאה בבדיקת API:*\n{str(e)}"
        
        keyboard = [[InlineKeyboardButton("🔄 בדוק שוב", callback_data="api_status")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def quick_actions(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Quick action menu"""
        text = "🔧 *פעולות מהירות:*\n\nבחר פעולה מהתפריט:"
        
        keyboard = [
            [
                InlineKeyboardButton("📊 סטטוס מהיר", callback_data="status"),
                InlineKeyboardButton("🎯 לידים היום", callback_data="newleads")
            ],
            [
                InlineKeyboardButton("🔗 בדיקת API", callback_data="api_status"),
                InlineKeyboardButton("💬 הודעות אחרונות", callback_data="messages")
            ],
            [
                InlineKeyboardButton("📈 סטטיסטיקות", callback_data="stats"),
                InlineKeyboardButton("🔧 בדיקת תקינות", callback_data="health")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        callback_map = {
            "status": self.system_status,
            "stats": self.system_stats,
            "health": self.health_check,
            "messages": self.recent_messages,
            "leads": self.recent_leads,
            "newleads": self.new_leads_today,
            "campaigns": self.manage_campaigns,
            "brands": self.manage_brands,
            "api_status": self.api_status,
            "quick": self.quick_actions
        }
        
        if query.data in callback_map:
            # Create a pseudo update object for the callback
            pseudo_update = Update(
                update_id=update.update_id,
                message=query.message,
                callback_query=query
            )
            await callback_map[query.data](pseudo_update, context)
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages for AI analysis or search"""
        text = update.message.text.strip()
        
        if text.startswith('/'):
            return  # Ignore commands
        
        # Check if it's a search query (contains phone number or looks like a name)
        if any(char.isdigit() for char in text) and len(text) >= 3:
            await self.search_leads(update, context, text)
        else:
            await self.ai_text_analysis(update, context, text)
    
    async def search_leads(self, update: Update, context: ContextTypes.DEFAULT_TYPE, query: str):
        """Search for leads by name or phone"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                # Search in leads
                leads = db.session.query(Lead).filter(
                    db.or_(
                        Lead.name.ilike(f'%{query}%'),
                        Lead.phone.ilike(f'%{query}%'),
                        Lead.email.ilike(f'%{query}%')
                    )
                ).limit(5).all()
                
                if not leads:
                    await update.message.reply_text(f"🔍 לא נמצאו תוצאות עבור: *{query}*", parse_mode='Markdown')
                    return
                
                results_text = f"🔍 *תוצאות חיפוש עבור: {query}*\n\n"
                
                for i, lead in enumerate(leads, 1):
                    created_date = lead.created_at.strftime('%d/%m/%Y')
                    source = lead.source or 'לא ידוע'
                    
                    results_text += f"*{i}.* {lead.name or 'ללא שם'}\n"
                    results_text += f"📱 {lead.phone or 'ללא טלפון'}\n"
                    results_text += f"📧 {lead.email or 'ללא אימייל'}\n"
                    results_text += f"🔗 מקור: {source}\n"
                    results_text += f"📅 {created_date}\n\n"
                
                await update.message.reply_text(results_text, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error in search_leads: {e}")
            await update.message.reply_text(f"❌ שגיאה בחיפוש: {str(e)}")
    
    async def ai_text_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
        """Analyze text with AI"""
        if not self.llm_service:
            await update.message.reply_text("❌ שירות AI לא זמין")
            return
        
        try:
            # Simple AI analysis
            analysis_text = f"""
🧠 *ניתוח AI לטקסט:*

📝 *הטקסט שלך:* {text}

💡 *הצעות:*
• אם זה שם ליד - השתמש בחיפוש
• אם זה מספר טלפון - בדוק בלידים
• אם זה שאלה - אני יכול לעזור

🔍 השתמש ב-/search כדי לחפש במערכת
            """
            
            await update.message.reply_text(analysis_text, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in ai_text_analysis: {e}")
            await update.message.reply_text(f"❌ שגיאה בניתוח AI: {str(e)}")
    
    # Placeholder methods for other commands (to be implemented)
    async def system_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📈 סטטיסטיקות מפורטות בפיתוח...")
    
    async def health_check(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("🔧 בדיקת תקינות מערכת בפיתוח...")
    
    async def recent_messages(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("💬 הודעות אחרונות בפיתוח...")
    
    async def recent_leads(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("🎯 לידים אחרונים בפיתוח...")
    
    async def manage_campaigns(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📢 ניהול קמפיינים בפיתוח...")
    
    async def manage_brands(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("🏷️ ניהול מותגים בפיתוח...")
    
    async def manage_products(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📦 ניהול מוצרים בפיתוח...")
    
    async def start_scraping(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("🕷️ גירוד לידים בפיתוח...")
    
    async def ai_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("🧠 ניתוח AI מתקדם בפיתוח...")
    
    async def export_data(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("📤 ייצוא נתונים בפיתוח...")
    
    async def search_system(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if context.args:
            query = ' '.join(context.args)
            await self.search_leads(update, context, query)
        else:
            await update.message.reply_text("🔍 שימוש: /search [טקסט לחיפוש]")

# Bot instance and running functions
bot_instance = None
bot_thread = None

def create_bot():
    """Create and initialize bot instance"""
    global bot_instance
    try:
        bot_instance = SMSTelegramBotFixed()
        return bot_instance
    except Exception as e:
        logger.error(f"Failed to create bot: {e}")
        return None

async def run_bot():
    """Run the bot asynchronously"""
    global bot_instance
    
    if not bot_instance:
        logger.error("Bot instance not created")
        return
    
    try:
        await bot_instance.initialize()
        logger.info("Starting bot polling...")
        
        # Use polling instead of webhook to avoid conflicts
        await bot_instance.app.run_polling(
            drop_pending_updates=True,  # Clear any pending updates
            stop_signals=None,  # Don't stop on signals in thread
            close_loop=False  # Don't close the event loop
        )
        
    except Exception as e:
        logger.error(f"Error running bot: {e}")
    finally:
        # Clean shutdown
        if bot_instance and bot_instance.app:
            try:
                await bot_instance.app.shutdown()
            except Exception as shutdown_e:
                logger.debug(f"Shutdown error (normal): {shutdown_e}")

def run_bot_in_thread():
    """Run bot in a separate thread"""
    def bot_worker():
        try:
            # Create a new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Run the bot
            loop.run_until_complete(run_bot())
            
        except Exception as e:
            logger.error(f"Bot thread error: {e}")
        finally:
            # Proper cleanup
            try:
                loop = asyncio.get_event_loop()
                if not loop.is_closed():
                    loop.close()
            except Exception as cleanup_e:
                logger.debug(f"Cleanup error (normal): {cleanup_e}")
            logger.info("Bot thread stopped")
    
    global bot_thread
    if bot_thread and bot_thread.is_alive():
        logger.warning("Bot thread already running")
        return False
    
    bot_thread = threading.Thread(target=bot_worker, daemon=True)
    bot_thread.name = "TelegramBotThread"
    bot_thread.start()
    logger.info("Bot thread started")
    return True

def stop_bot():
    """Stop the bot"""
    global bot_instance, bot_thread
    
    if bot_instance and bot_instance.app:
        try:
            bot_instance.app.stop()
            logger.info("Bot stopped")
        except Exception as e:
            logger.error(f"Error stopping bot: {e}")
    
    bot_instance = None

if __name__ == "__main__":
    # Direct run for testing
    bot = create_bot()
    if bot:
        asyncio.run(run_bot())