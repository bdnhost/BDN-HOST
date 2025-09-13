# -*- coding: utf-8 -*-
"""
Telegram Notification Service
שירות התראות טלגרם - מדווח על כל פעילות במערכת
"""

import os
import requests
import json
import logging
import threading
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class TelegramNotificationService:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.enabled = bool(self.token)
        self.admin_chat_ids = []  # רשימת chat_id של מנהלים
        self.api_url = f"https://api.telegram.org/bot{self.token}" if self.token else None
        
        # מחזיקת ההודעות האחרונות למניעת דוח כפול
        self.recent_notifications = []
        self.max_recent = 50
        
        if self.enabled:
            logger.info("🤖 Telegram Notification Service initialized")
            self._load_admin_chat_ids()
        else:
            logger.warning("⚠️ Telegram Notification Service disabled - no token")
    
    def _load_admin_chat_ids(self):
        """טוען רשימת chat_id של מנהלים מקובץ או מהגדרות"""
        try:
            # כרגע נשמור רק chat_id אחד - בעתיד אפשר להרחיב
            # נוכל לשמור את זה בקובץ JSON או במסד הנתונים
            with open('admin_chat_ids.json', 'r') as f:
                data = json.load(f)
                self.admin_chat_ids = data.get('chat_ids', [])
        except FileNotFoundError:
            # אם אין קובץ, ננסה להשיג chat_id מההודעות האחרונות
            self.admin_chat_ids = []
            logger.info("No admin chat IDs file found - will learn from incoming messages")
        except Exception as e:
            logger.error(f"Error loading admin chat IDs: {e}")
            self.admin_chat_ids = []
    
    def add_admin_chat_id(self, chat_id: int):
        """הוספת chat_id של מנהל לרשימה"""
        if chat_id not in self.admin_chat_ids:
            self.admin_chat_ids.append(chat_id)
            self._save_admin_chat_ids()
            logger.info(f"Added admin chat ID: {chat_id}")
    
    def _save_admin_chat_ids(self):
        """שמירת רשימת chat_id של מנהלים"""
        try:
            with open('admin_chat_ids.json', 'w') as f:
                json.dump({'chat_ids': self.admin_chat_ids}, f)
        except Exception as e:
            logger.error(f"Error saving admin chat IDs: {e}")
    
    def send_notification(self, message: str, category: str = "info", urgent: bool = False):
        """שליחת התראה לכל המנהלים"""
        if not self.enabled or not self.admin_chat_ids:
            return False
        
        # מניעת הודעות כפולות
        message_hash = hash(f"{category}:{message}")
        if message_hash in self.recent_notifications:
            return True
        
        # הוספה לרשימת ההודעות האחרונות
        self.recent_notifications.append(message_hash)
        if len(self.recent_notifications) > self.max_recent:
            self.recent_notifications.pop(0)
        
        # עיצוב ההודעה לפי קטגוריה
        icon_map = {
            'sms_incoming': '📨',
            'sms_outgoing': '📤',
            'lead_new': '👥',
            'campaign_started': '🚀',
            'campaign_completed': '✅',
            'quote_request': '💰',
            'order_new': '🛒',
            'system_error': '❌',
            'system_warning': '⚠️',
            'system_info': 'ℹ️',
            'login': '🔐',
            'database': '💾',
            'api': '🔌',
            'webhook': '🎯',
            'scraping': '🕸️',
            'info': 'ℹ️'
        }
        
        icon = icon_map.get(category, 'ℹ️')
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        formatted_message = f"{icon} *{timestamp}*\n{message}"
        
        if urgent:
            formatted_message = f"🚨 *דחוף* {formatted_message}"
        
        # שליחה בthread נפרד כדי לא לחסום
        thread = threading.Thread(
            target=self._send_to_admins, 
            args=(formatted_message,),
            daemon=True
        )
        thread.start()
        
        return True
    
    def _send_to_admins(self, message: str):
        """שליחת הודעה לכל המנהלים"""
        for chat_id in self.admin_chat_ids:
            try:
                self._send_message(chat_id, message)
            except Exception as e:
                logger.error(f"Error sending notification to {chat_id}: {e}")
    
    def _send_message(self, chat_id: int, text: str):
        """שליחת הודעה ספציפית"""
        if not self.api_url:
            return False
        
        data = {
            'chat_id': chat_id,
            'text': text[:4000],  # הגבלת Telegram
            'parse_mode': 'Markdown'
        }
        
        try:
            response = requests.post(f"{self.api_url}/sendMessage", json=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Error sending telegram message: {e}")
            return False
    
    # התראות ספציפיות לפעילויות שונות
    
    def notify_sms_received(self, phone: str, message: str, lead_info: Optional[Dict] = None):
        """התראה על הודעת SMS שהתקבלה"""
        text = f"הודעה חדשה התקבלה:\n📱 מ: {phone}\n💬 תוכן: {message[:100]}{'...' if len(message) > 100 else ''}"
        
        if lead_info:
            text += f"\n👤 ליד: {lead_info.get('name', 'לא ידוע')}"
            text += f"\n📊 ציון: {lead_info.get('lead_score', 'לא ידוע')}"
        
        self.send_notification(text, 'sms_incoming')
    
    def notify_sms_sent(self, phone: str, message: str, success: bool = True):
        """התראה על הודעת SMS שנשלחה"""
        status = "✅ נשלחה בהצלחה" if success else "❌ שגיאה בשליחה"
        text = f"הודעה יוצאת:\n📱 אל: {phone}\n💬 תוכן: {message[:100]}{'...' if len(message) > 100 else ''}\n{status}"
        
        category = 'sms_outgoing' if success else 'system_error'
        self.send_notification(text, category, urgent=not success)
    
    def notify_new_lead(self, lead_data: Dict):
        """התראה על ליד חדש"""
        text = f"ליד חדש נמצא!\n👤 שם: {lead_data.get('name', 'לא ידוע')}\n📞 טלפון: {lead_data.get('phone', 'לא ידוע')}\n📧 מייל: {lead_data.get('email', 'לא ידוע')}"
        
        if 'business_category' in lead_data:
            text += f"\n🏢 תחום: {lead_data['business_category']}"
        
        if 'lead_score' in lead_data:
            text += f"\n📊 ציון איכות: {lead_data['lead_score']}"
        
        if 'source_url' in lead_data:
            text += f"\n🔗 מקור: {lead_data['source_url'][:50]}{'...' if len(lead_data['source_url']) > 50 else ''}"
        
        self.send_notification(text, 'lead_new')
    
    def notify_quote_request(self, customer_name: str, products: list, total_amount: float):
        """התראה על בקשת הצעת מחיר"""
        products_text = ', '.join(products[:3]) + ('...' if len(products) > 3 else '')
        text = f"בקשת הצעת מחיר חדשה!\n👤 לקוח: {customer_name}\n🛍️ מוצרים: {products_text}\n💰 סכום: ₪{total_amount:,.2f}"
        
        self.send_notification(text, 'quote_request')
    
    def notify_campaign_started(self, campaign_name: str, recipient_count: int):
        """התראה על תחילת קמפיין"""
        text = f"קמפיין החל!\n📢 שם: {campaign_name}\n👥 מספר נמענים: {recipient_count}"
        
        self.send_notification(text, 'campaign_started')
    
    def notify_system_error(self, error_type: str, error_message: str):
        """התראה על שגיאת מערכת"""
        text = f"שגיאת מערכת!\n🔥 סוג: {error_type}\n📝 פרטים: {error_message[:200]}{'...' if len(error_message) > 200 else ''}"
        
        self.send_notification(text, 'system_error', urgent=True)
    
    def notify_login(self, username: str, success: bool = True):
        """התראה על כניסה למערכת"""
        status = "✅ הצליח" if success else "❌ נכשל"
        text = f"ניסיון התחברות:\n👤 משתמש: {username}\n🔐 סטטוס: {status}"
        
        category = 'login' if success else 'system_warning'
        self.send_notification(text, category, urgent=not success)
    
    def notify_scraping_results(self, query: str, leads_found: int, execution_time: str):
        """התראה על תוצאות גירוד"""
        text = f"גירוד הושלם!\n🔍 שאילתה: {query[:50]}{'...' if len(query) > 50 else ''}\n👥 לידים נמצאו: {leads_found}\n⏱️ זמן ביצוע: {execution_time}"
        
        self.send_notification(text, 'scraping')
    
    def notify_webhook_activity(self, endpoint: str, method: str, success: bool = True):
        """התראה על פעילות webhook"""
        status = "✅ הצליח" if success else "❌ נכשל"
        text = f"Webhook התקבל:\n🎯 נתיב: {endpoint}\n📡 Method: {method}\n📊 סטטוס: {status}"
        
        category = 'webhook' if success else 'system_error'
        self.send_notification(text, category)
    
    def set_enabled(self, enabled: bool):
        """הפעלה/כיבוי של השירות"""
        self.enabled = enabled and bool(self.token)
        logger.info(f"Telegram notifications {'enabled' if self.enabled else 'disabled'}")

# יצירת instance גלובלי
telegram_notifier = TelegramNotificationService()

# פונקציות עזר לשימוש קל
def notify_sms_received(phone: str, message: str, lead_info: Optional[Dict] = None):
    telegram_notifier.notify_sms_received(phone, message, lead_info)

def notify_sms_sent(phone: str, message: str, success: bool = True):
    telegram_notifier.notify_sms_sent(phone, message, success)

def notify_new_lead(lead_data: Dict):
    telegram_notifier.notify_new_lead(lead_data)

def notify_quote_request(customer_name: str, products: list, total_amount: float):
    telegram_notifier.notify_quote_request(customer_name, products, total_amount)

def notify_campaign_started(campaign_name: str, recipient_count: int):
    telegram_notifier.notify_campaign_started(campaign_name, recipient_count)

def notify_system_error(error_type: str, error_message: str):
    telegram_notifier.notify_system_error(error_type, error_message)

def notify_login(username: str, success: bool = True):
    telegram_notifier.notify_login(username, success)

def notify_scraping_results(query: str, leads_found: int, execution_time: str):
    telegram_notifier.notify_scraping_results(query, leads_found, execution_time)

def notify_webhook_activity(endpoint: str, method: str, success: bool = True):
    telegram_notifier.notify_webhook_activity(endpoint, method, success)

def add_admin_chat_id(chat_id: int):
    telegram_notifier.add_admin_chat_id(chat_id)

# 🤖 Swarm Integration - הרחבה של המערכת הקיימת
def notify_swarm_event(event_type: str, entity_type: str, entity_id: int, event_data: dict):
    """התראה חכמה על אירוע Swarm - משתמש במערכת הקיימת"""
    event_icons = {
        'message_received': '📨',
        'lead_created': '👥', 
        'quote_created': '💰',
        'quote_approved': '✅',
        'order_created': '🛒',
        'invoice_issued': '📄',
        'campaign_started': '🚀',
        'ai_response_generated': '🤖'
    }
    
    icon = event_icons.get(event_type, '🎯')
    text = f"{icon} *אירוע נחיל*\n🔥 סוג: {event_type}\n📋 ישות: {entity_type} #{entity_id}"
    
    # הוספת פרטים מותאמים לפי סוג האירוע
    if event_type == 'message_received' and 'phone' in event_data:
        text += f"\n📱 מאת: {event_data['phone']}"
    elif event_type == 'lead_created' and 'lead_score' in event_data:
        text += f"\n📊 ציון: {event_data['lead_score']}"
    elif event_type in ['quote_created', 'quote_approved'] and 'amount' in event_data:
        text += f"\n💰 סכום: ₪{event_data['amount']:,.2f}"
    
    telegram_notifier.send_notification(text, 'api')

def notify_swarm_insights(insights: list, business_category: str = None):
    """התראה על תובנות Swarm חכמות - משתמש במערכת הקיימת"""
    category_text = f" - {business_category}" if business_category else ""
    text = f"🧠 *תובנות נחיל חכמות*{category_text}\n"
    
    for i, insight in enumerate(insights[:3], 1):  # רק 3 תובנות ראשונות
        insight_text = insight.get('message', str(insight))[:80]
        text += f"\n{i}. {insight_text}..."
    
    if len(insights) > 3:
        text += f"\n\n📊 +{len(insights) - 3} תובנות נוספות"
        
    telegram_notifier.send_notification(text, 'info')

def notify_swarm_action_required(action_type: str, description: str, priority: str = 'medium'):
    """התראה על פעולה נדרשת מהנחיל - משתמש במערכת הקיימת"""
    priority_icons = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}
    icon = priority_icons.get(priority, '🟡')
    
    text = f"{icon} *נדרשת פעולה*\n⚡ סוג: {action_type}\n📝 תיאור: {description}"
    
    urgent = priority == 'high'
    telegram_notifier.send_notification(text, 'system_warning', urgent=urgent)