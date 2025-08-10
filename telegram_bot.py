#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMS AI Dashboard - Telegram Remote Control Bot
בוט טלגרם לשליטה מרחוק על מערכת SMS AI Dashboard
"""

import os
import asyncio
import logging
import json
from datetime import datetime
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

# Import our application models and services
try:
    from models import db, Message, Lead, Campaign, Brand, Product
    from app import app
    from services.enhanced_llm_service import EnhancedLLMService
    FLASK_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Flask app components not available: {e}")
    FLASK_AVAILABLE = False

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class SMSTelegramBot:
    """SMS AI Dashboard Telegram Remote Control Bot"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")
        
        self.app = None
        self.authorized_users = set()  # Will be populated from admin users
        self.llm_service = None
        if FLASK_AVAILABLE:
            try:
                self.llm_service = EnhancedLLMService()
            except Exception as e:
                logger.warning(f"LLM service not available: {e}")
        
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
        self.app.add_handler(CommandHandler("campaigns", self.manage_campaigns))
        self.app.add_handler(CommandHandler("brands", self.manage_brands))
        self.app.add_handler(CommandHandler("products", self.manage_products))
        self.app.add_handler(CommandHandler("scrape", self.start_scraping))
        self.app.add_handler(CommandHandler("ai", self.ai_analysis))
        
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
            BotCommand("campaigns", "ניהול קמפיינים"),
            BotCommand("brands", "ניהול מותגים"),
            BotCommand("products", "ניהול מוצרים"),
            BotCommand("scrape", "התחל גירוד לידים"),
            BotCommand("ai", "ניתוח AI מתקדם")
        ]
        await self.app.bot.set_my_commands(commands)
        
        logger.info("SMS Telegram Bot initialized successfully")
    
    def check_authorization(self, user_id: int, username: str = None) -> bool:
        """Check if user is authorized to use the bot"""
        # For now, allow all users - in production you'd want to restrict this
        # You can add admin user IDs to authorized_users set
        return True
    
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
• 📊 צפייה בסטטיסטיקות המערכת
• 💬 ניהול הודעות ולידים
• 📈 ניהול קמפיינים
• 🏷️ ניהול מותגים ומוצרים
• 🕷️ הפעלת גירוד לידים
• 🧠 ניתוח AI מתקדם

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
                InlineKeyboardButton("📢 קמפיינים", callback_data="campaigns"),
                InlineKeyboardButton("🏷️ מותגים", callback_data="brands")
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

*💬 ניהול תוכן:*
/messages - הודעות SMS אחרונות
/leads - לידים שהתקבלו לאחרונה

*📈 ניהול קמפיינים:*
/campaigns - צפייה וניהול קמפיינים
/brands - ניהול מותגים
/products - ניהול מוצרים

*🕷️ גירוד ואיסוף נתונים:*
/scrape - התחל גירוד לידים חכם
/ai - ניתוח AI מתקדם של הנתונים

*💡 טיפים:*
• השתמש בכפתורים האינטראקטיביים
• כתב הודעות טקסט לניתוח AI
• הבוט פועל 24/7 ומעודכן בזמן אמת
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def system_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get system status"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                # Get basic system statistics
                total_messages = db.session.query(Message).count()
                total_leads = db.session.query(Lead).count()
                total_campaigns = db.session.query(Campaign).count()
                total_brands = db.session.query(Brand).count()
                total_products = db.session.query(Product).count()
                
                # Get recent activity (last 24 hours)
                recent_messages = db.session.query(Message).filter(
                    Message.created_at >= datetime.now().replace(hour=0, minute=0, second=0)
                ).count()
                
                recent_leads = db.session.query(Lead).filter(
                    Lead.created_at >= datetime.now().replace(hour=0, minute=0, second=0)
                ).count()
                
                status_text = f"""
🟢 *המערכת פעילה ותקינה*

📊 *סטטיסטיקות כלליות:*
• סך הכל הודעות: {total_messages:,}
• סך הכל לידים: {total_leads:,}  
• קמפיינים פעילים: {total_campaigns}
• מותגים במערכת: {total_brands}
• מוצרים בקטלוג: {total_products}

📈 *פעילות היום:*
• הודעות חדשות: {recent_messages}
• לידים חדשים: {recent_leads}

🕐 *עדכון אחרון:* {datetime.now().strftime('%H:%M:%S')}
                """
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="status")],
                    [InlineKeyboardButton("📈 סטטיסטיקות מפורטות", callback_data="stats")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(status_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            await update.message.reply_text("❌ שגיאה בקבלת סטטוס המערכת")
    
    async def system_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get detailed system statistics"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                # Get comprehensive statistics
                total_messages = db.session.query(Message).count()
                total_leads = db.session.query(Lead).count()
                
                # Messages by status
                processed_messages = db.session.query(Message).filter(Message.ai_processed == True).count()
                pending_messages = total_messages - processed_messages
                
                # Leads by status (handle missing status field gracefully)
                try:
                    new_leads = db.session.query(Lead).filter(Lead.status == 'new').count()
                    contacted_leads = db.session.query(Lead).filter(Lead.status == 'contacted').count()
                    converted_leads = db.session.query(Lead).filter(Lead.status == 'converted').count()
                except:
                    new_leads = contacted_leads = converted_leads = 0
                
                # Recent activity (last 7 days)
                week_messages = db.session.query(Message).filter(
                    Message.created_at >= datetime.now().replace(day=datetime.now().day-7)
                ).count()
                
                stats_text = f"""
📊 *סטטיסטיקות מערכת מפורטות*

💬 *הודעות SMS:*
• סך הכל: {total_messages:,}
• מעובדות AI: {processed_messages:,}
• ממתינות לעיבוד: {pending_messages:,}
• השבוע האחרון: {week_messages:,}

🎯 *לידים:*
• סך הכל: {total_leads:,}
• חדשים: {new_leads:,}
• בטיפול: {contacted_leads:,}
• הומרו: {converted_leads:,}

📈 *שיעור הצלחה:*
• עיבוד הודעות: {(processed_messages/total_messages*100):.1f}% (אם יש הודעות)
• המרת לידים: {(converted_leads/total_leads*100):.1f}% (אם יש לידים)

🕐 *עדכון:* {datetime.now().strftime('%d/%m/%Y %H:%M')}
                """
                
                await update.message.reply_text(stats_text, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            await update.message.reply_text("❌ שגיאה בקבלת הסטטיסטיקות")
    
    async def recent_messages(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent SMS messages"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                # Get latest 10 messages
                messages = db.session.query(Message).order_by(
                    Message.created_at.desc()
                ).limit(10).all()
                
                if not messages:
                    await update.message.reply_text("📭 אין הודעות אחרונות")
                    return
                
                messages_text = "💬 *הודעות SMS אחרונות:*\n\n"
                
                for msg in messages:
                    status_emoji = "✅" if msg.ai_processed else "⏳"
                    timestamp = msg.created_at.strftime('%d/%m %H:%M')
                    sender = msg.sender_phone[-4:] if msg.sender_phone else "לא ידוע"
                    content = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                    
                    messages_text += f"{status_emoji} `{timestamp}` - {sender}\n_{content}_\n\n"
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="messages")],
                    [InlineKeyboardButton("🧠 ניתוח AI", callback_data="ai_messages")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(messages_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error getting recent messages: {e}")
            await update.message.reply_text("❌ שגיאה בקבלת ההודעות האחרונות")
    
    async def recent_leads(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent leads"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                # Get latest 10 leads
                leads = db.session.query(Lead).order_by(
                    Lead.created_at.desc()
                ).limit(10).all()
                
                if not leads:
                    await update.message.reply_text("📭 אין לידים אחרונים")
                    return
                
                leads_text = "🎯 *לידים אחרונים:*\n\n"
                
                for lead in leads:
                    try:
                        status_emoji = {"new": "🆕", "contacted": "📞", "converted": "✅"}.get(getattr(lead, 'status', None), "❓")
                    except:
                        status_emoji = "❓"
                    timestamp = lead.created_at.strftime('%d/%m %H:%M')
                    phone = getattr(lead, 'phone_number', '')
                    phone = phone[-4:] if phone else "לא ידוע"
                    name = getattr(lead, 'name', '') or "לא ידוע"
                    name = name[:20] if name else "לא ידוע"
                    
                    leads_text += f"{status_emoji} `{timestamp}` - {name} ({phone})\n"
                    business_category = getattr(lead, 'business_category', None)
                    if business_category:
                        leads_text += f"   📂 {business_category}\n"
                    leads_text += "\n"
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="leads")],
                    [InlineKeyboardButton("📊 ניתוח לידים", callback_data="leads_analysis")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(leads_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error getting recent leads: {e}")
            await update.message.reply_text("❌ שגיאה בקבלת הלידים האחרונים")
    
    async def manage_campaigns(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Campaign management interface"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                try:
                    campaigns = db.session.query(Campaign).filter(
                        Campaign.status.in_(['active', 'scheduled'])
                    ).limit(10).all()
                except:
                    campaigns = db.session.query(Campaign).limit(10).all()
                
                if not campaigns:
                    await update.message.reply_text("📢 אין קמפיינים פעילים כרגע")
                    return
                
                campaigns_text = "📢 *קמפיינים פעילים:*\n\n"
                
                for campaign in campaigns:
                    try:
                        status = getattr(campaign, 'status', 'unknown')
                        status_emoji = {"active": "🟢", "scheduled": "⏰", "completed": "✅"}.get(status, "❓")
                        created = campaign.created_at.strftime('%d/%m')
                        name = getattr(campaign, 'name', 'ללא שם')
                        
                        campaigns_text += f"{status_emoji} *{name}*\n"
                        campaigns_text += f"   📅 נוצר: {created}\n"
                        campaigns_text += f"   📊 סטטוס: {status}\n\n"
                    except Exception as e:
                        logger.error(f"Error processing campaign: {e}")
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="campaigns")],
                    [InlineKeyboardButton("📊 סטטיסטיקות קמפיינים", callback_data="campaign_stats")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(campaigns_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error managing campaigns: {e}")
            await update.message.reply_text("❌ שגיאה בניהול הקמפיינים")
    
    async def manage_brands(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Brand management interface"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                brands = db.session.query(Brand).order_by(Brand.name).limit(20).all()
                
                if not brands:
                    await update.message.reply_text("🏷️ אין מותגים במערכת")
                    return
                
                brands_text = f"🏷️ *מותגים במערכת ({len(brands)}):*\n\n"
                
                for brand in brands:
                    try:
                        active = getattr(brand, 'is_active', True)
                        active_emoji = "🟢" if active else "⚫"
                        name = getattr(brand, 'name', 'ללא שם')
                        description = getattr(brand, 'description', '')
                        
                        brands_text += f"{active_emoji} *{name}*\n"
                        if description:
                            desc = description[:40] + "..." if len(description) > 40 else description
                            brands_text += f"   📝 {desc}\n"
                        brands_text += "\n"
                    except Exception as e:
                        logger.error(f"Error processing brand: {e}")
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="brands")],
                    [InlineKeyboardButton("➕ הוסף מותג", callback_data="add_brand")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(brands_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error managing brands: {e}")
            await update.message.reply_text("❌ שגיאה בניהול המותגים")
    
    async def manage_products(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Product management interface"""
        try:
            if not FLASK_AVAILABLE:
                await update.message.reply_text("❌ מערכת Flask לא זמינה")
                return
                
            with app.app_context():
                products = db.session.query(Product).order_by(Product.name).limit(20).all()
                
                if not products:
                    await update.message.reply_text("📦 אין מוצרים במערכת")
                    return
                
                products_text = f"📦 *מוצרים בקטלוג ({len(products)}):*\n\n"
                
                for product in products:
                    try:
                        active = getattr(product, 'is_active', True)
                        active_emoji = "🟢" if active else "⚫"
                        name = getattr(product, 'name', 'ללא שם')
                        price_val = getattr(product, 'price', None)
                        price = f"₪{price_val}" if price_val else "ללא מחיר"
                        category = getattr(product, 'category', '')
                        
                        products_text += f"{active_emoji} *{name}*\n"
                        products_text += f"   💰 {price}\n"
                        if category:
                            products_text += f"   📂 {category}\n"
                        products_text += "\n"
                    except Exception as e:
                        logger.error(f"Error processing product: {e}")
                
                keyboard = [
                    [InlineKeyboardButton("🔄 רענון", callback_data="products")],
                    [InlineKeyboardButton("➕ הוסף מוצר", callback_data="add_product")]
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(products_text, reply_markup=reply_markup, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error managing products: {e}")
            await update.message.reply_text("❌ שגיאה בניהול המוצרים")
    
    async def start_scraping(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start lead scraping process"""
        scraping_text = """
🕷️ *גירוד לידים חכם*

בחר את סוג הגירוד שברצונך להתחיל:
        """
        
        keyboard = [
            [
                InlineKeyboardButton("🚀 גירוד מהיר", callback_data="scrape_fast"),
                InlineKeyboardButton("🧠 גירוד חכם", callback_data="scrape_smart")
            ],
            [
                InlineKeyboardButton("🎯 גירוד ממוקד", callback_data="scrape_targeted"),
                InlineKeyboardButton("📊 צפה בתוצאות אחרונות", callback_data="scrape_results")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(scraping_text, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def ai_analysis(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """AI analysis interface"""
        ai_text = """
🧠 *ניתוח AI מתקדם*

בחר את סוג הניתוח שברצונך:
        """
        
        keyboard = [
            [
                InlineKeyboardButton("💬 ניתוח הודעות", callback_data="ai_messages"),
                InlineKeyboardButton("🎯 ניתוח לידים", callback_data="ai_leads")
            ],
            [
                InlineKeyboardButton("📈 ניתוח טרנדים", callback_data="ai_trends"),
                InlineKeyboardButton("🔮 חיזוי ביצועים", callback_data="ai_predict")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(ai_text, reply_markup=reply_markup, parse_mode='Markdown')
    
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
        elif data == "campaigns":
            await self.manage_campaigns_callback(query, context)
        elif data == "brands":
            await self.manage_brands_callback(query, context)
        elif data == "products":
            await self.manage_products_callback(query, context)
        elif data.startswith("scrape_"):
            await self.handle_scraping_callback(query, context, data)
        elif data.startswith("ai_"):
            await self.handle_ai_callback(query, context, data)
        else:
            await query.edit_message_text("❓ פעולה לא מזוהה")
    
    async def system_status_callback(self, query, context):
        """Handle status callback"""
        # Reuse the system_status logic but for callback
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.system_status(fake_update, context)
    
    async def system_stats_callback(self, query, context):
        """Handle stats callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.system_stats(fake_update, context)
    
    async def recent_messages_callback(self, query, context):
        """Handle messages callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.recent_messages(fake_update, context)
    
    async def recent_leads_callback(self, query, context):
        """Handle leads callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.recent_leads(fake_update, context)
    
    async def manage_campaigns_callback(self, query, context):
        """Handle campaigns callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.manage_campaigns(fake_update, context)
    
    async def manage_brands_callback(self, query, context):
        """Handle brands callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.manage_brands(fake_update, context)
    
    async def manage_products_callback(self, query, context):
        """Handle products callback"""
        await query.message.delete()
        fake_update = type('obj', (object,), {'message': query.message, 'effective_user': query.from_user})
        await self.manage_products(fake_update, context)
    
    async def handle_scraping_callback(self, query, context, data):
        """Handle scraping callbacks"""
        if data == "scrape_fast":
            await query.edit_message_text("🚀 מתחיל גירוד מהיר...\nהפעולה תימשך מספר דקות.")
            # TODO: Trigger fast scraping
        elif data == "scrape_smart":
            await query.edit_message_text("🧠 מתחיל גירוד חכם...\nהפעולה תימשך 10-15 דקות.")
            # TODO: Trigger smart scraping
        elif data == "scrape_targeted":
            await query.edit_message_text("🎯 הכנס קטגוריות לגירוד ממוקד:")
            # TODO: Request categories
        elif data == "scrape_results":
            await query.edit_message_text("📊 טוען תוצאות גירוד אחרונות...")
            # TODO: Show recent scraping results
    
    async def handle_ai_callback(self, query, context, data):
        """Handle AI analysis callbacks"""
        if data == "ai_messages":
            await query.edit_message_text("🧠 מבצע ניתוח AI של ההודעות האחרונות...")
            # TODO: Perform AI message analysis
        elif data == "ai_leads":
            await query.edit_message_text("🎯 מבצע ניתוח AI של הלידים...")
            # TODO: Perform AI lead analysis
        elif data == "ai_trends":
            await query.edit_message_text("📈 מנתח טרנדים במערכת...")
            # TODO: Perform trend analysis
        elif data == "ai_predict":
            await query.edit_message_text("🔮 מבצע חיזוי ביצועים...")
            # TODO: Perform performance prediction
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle regular text messages for AI analysis"""
        user_text = update.message.text
        
        # Use AI to analyze the user's message and provide insights
        try:
            if not self.llm_service:
                await update.message.reply_text(
                    "🤖 קיבלתי את ההודעה שלך!\n\nהשתמש ב-/help כדי לראות את כל הפקודות הזמינות."
                )
                return
            
            analysis_prompt = f"""
            המשתמש שלח הודעה לבוט השליטה של מערכת SMS AI Dashboard:
            "{user_text}"
            
            אנא נתח את הבקשה וספק תשובה מועילה או הנחייה איך להשתמש בבוט.
            תשובתך צריכה להיות בעברית, קצרה ומועילة.
            """
            
            response = await self.llm_service.process_message_async(analysis_prompt)
            
            await update.message.reply_text(
                f"🧠 *ניתוח AI:*\n\n{response}",
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error in AI text analysis: {e}")
            await update.message.reply_text(
                "🤖 קיבלתי את ההודעה שלך!\n\nהשתמש ב-/help כדי לראות את כל הפקודות הזמינות."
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
    print("Starting bot...")
    
    asyncio.run(main())