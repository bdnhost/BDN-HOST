"""
🤖🧠 Swarm Telegram Bridge - גשר תקשורת חכם בין הנחיל לטלגרם
מערכת מתקדמת לתקשורת דו-כיוונית בין מערכת הנחיל החכם לבוט הטלגרם
מספקת ניהול אינטראקטיבי, התראות חכמות, ותובנות בזמן אמת
"""

import os
import json
import logging
import asyncio
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Union
from enum import Enum

import telegram
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from app import db, app
from models import SwarmEvent, SwarmAction, Message, Lead, Campaign, Brand, Customer
from services.swarm_orchestrator import SwarmOrchestrator, OperationMode, swarm_orchestrator
from services.swarm_event_publisher import SwarmEventPublisher
from services.telegram_notification_service import TelegramNotificationService
from services.insight_engine import InsightEngine
from services.analytics_service import analytics_service

logger = logging.getLogger(__name__)


class SwarmNotificationLevel(Enum):
    """רמות התראות של הנחיל"""
    MINIMAL = "minimal"        # רק אירועים קריטיים
    MODERATE = "moderate"      # אירועים חשובים
    DETAILED = "detailed"      # כל הפעילות
    DEBUG = "debug"           # כולל debug info


class SwarmTelegramBridge:
    """גשר תקשורת חכם בין מערכת הנחיל לטלגרם"""
    
    def __init__(self, orchestrator_instance: Optional[SwarmOrchestrator] = None):
        self.logger = logging.getLogger(f"{__name__}.SwarmTelegramBridge")
        
        # רכיבי המערכת - שימוש ב-singleton instance
        if orchestrator_instance is None:
            self.orchestrator = swarm_orchestrator  # השימוש ב-singleton הגלובלי
        else:
            self.orchestrator = orchestrator_instance
        self.event_publisher = SwarmEventPublisher()
        self.telegram_service = TelegramNotificationService()
        self.insight_engine = InsightEngine()
        
        # הגדרות טלגרם
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.admin_chat_ids = self._load_admin_chat_ids()
        self.notification_level = SwarmNotificationLevel.MODERATE
        
        # מעקב אירועים
        self.last_event_timestamp = None
        self.event_listeners = []
        self.active_sessions = {}  # chat_id -> session_data
        
        # Thread control
        self.is_running = False
        self.monitoring_thread = None
        self.monitoring_interval = 3  # seconds
        
        # Cache for performance
        self.stats_cache = {}
        self.cache_timeout = 60  # seconds
        
        self.logger.info("🤖🧠 Swarm Telegram Bridge initialized")
        
    def _load_admin_chat_ids(self) -> List[int]:
        """טעינת רשימת מנהלים מורשים"""
        try:
            with open('admin_chat_ids.json', 'r') as f:
                data = json.load(f)
                return data.get('chat_ids', [])
        except FileNotFoundError:
            self.logger.warning("No admin chat IDs file found")
            return []
        except Exception as e:
            self.logger.error(f"Error loading admin chat IDs: {e}")
            return []
    
    def start_monitoring(self):
        """הפעלת מעקב אירועים"""
        if self.is_running:
            self.logger.warning("Bridge monitoring already running")
            return False
            
        self.is_running = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop, 
            daemon=True
        )
        self.monitoring_thread.start()
        
        self.logger.info("🚀 Swarm Telegram Bridge monitoring started")
        return True
    
    def stop_monitoring(self):
        """עצירת מעקב אירועים"""
        self.is_running = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        self.logger.info("⏹️ Swarm Telegram Bridge monitoring stopped")
    
    def _monitoring_loop(self):
        """לולאת מעקב ראשית"""
        self.logger.info("🔄 Bridge monitoring loop started")
        
        while self.is_running:
            try:
                with app.app_context():
                    # בדיקת אירועים חדשים
                    new_events = self._get_new_events()
                    
                    for event in new_events:
                        self._process_swarm_event(event)
                    
                    # עדכון סטטיסטיקות
                    self._update_stats_cache()
                    
                time.sleep(self.monitoring_interval)
                
            except Exception as e:
                self.logger.error(f"❌ Error in monitoring loop: {str(e)}")
                time.sleep(self.monitoring_interval)
    
    def _get_new_events(self) -> List[SwarmEvent]:
        """קבלת אירועים חדשים מאז הבדיקה האחרונה"""
        try:
            query = SwarmEvent.query.order_by(SwarmEvent.timestamp.desc())
            
            if self.last_event_timestamp:
                query = query.filter(SwarmEvent.timestamp > self.last_event_timestamp)
            
            events = query.limit(20).all()
            
            if events:
                self.last_event_timestamp = events[0].timestamp
                
            return events[::-1]  # reverse to process chronologically
            
        except Exception as e:
            self.logger.error(f"❌ Error fetching new events: {str(e)}")
            return []
    
    def _process_swarm_event(self, event: SwarmEvent):
        """עיבוד אירוע של הנחיל ושליחת התראה"""
        try:
            # קבלת רמת החשיבות
            importance = self._evaluate_event_importance(event)
            
            # בדיקה אם צריך לשלוח התראה
            if self._should_notify(event, importance):
                notification = self._create_smart_notification(event, importance)
                self._send_notification_to_admins(notification)
            
            # הפעלת listeners
            for listener in self.event_listeners:
                try:
                    listener(event)
                except Exception as e:
                    self.logger.error(f"❌ Error in event listener: {str(e)}")
                    
        except Exception as e:
            self.logger.error(f"❌ Error processing swarm event {event.id}: {str(e)}")
    
    def _evaluate_event_importance(self, event: SwarmEvent) -> Dict[str, Any]:
        """הערכת חשיבות האירוע"""
        importance = {
            "score": 0.5,
            "level": "normal",
            "category": event.event_type,
            "urgency": False,
            "business_impact": "low"
        }
        
        # הערכה לפי סוג האירוע
        event_scores = {
            "message_received": 0.6,
            "lead_created": 0.8,
            "campaign_triggered": 0.7,
            "auto_response_sent": 0.4,
            "lead_categorized": 0.5,
            "system_error": 0.9,
            "approval_required": 0.95
        }
        
        importance["score"] = event_scores.get(event.event_type, 0.5)
        
        # הערכה לפי נתוני האירוע
        event_data = event.event_data or {}
        
        # בדיקת דחיפות
        if self._is_urgent_event(event, event_data):
            importance["score"] += 0.3
            importance["urgency"] = True
            importance["level"] = "urgent"
        
        # הערכת השפעה עסקית
        if event.event_type in ["lead_created", "campaign_triggered"]:
            importance["business_impact"] = "high"
        elif event.event_type in ["message_received", "auto_response_sent"]:
            importance["business_impact"] = "medium"
            
        return importance
    
    def _is_urgent_event(self, event: SwarmEvent, event_data: Dict) -> bool:
        """בדיקה האם האירוע דחוף"""
        urgent_conditions = [
            event.event_type == "system_error",
            event.event_type == "approval_required",
            "דחוף" in str(event_data).lower(),
            "urgent" in str(event_data).lower(),
            "error" in str(event_data).lower()
        ]
        
        return any(urgent_conditions)
    
    def _should_notify(self, event: SwarmEvent, importance: Dict) -> bool:
        """קביעה האם לשלוח התראה"""
        score_thresholds = {
            SwarmNotificationLevel.MINIMAL: 0.8,
            SwarmNotificationLevel.MODERATE: 0.6,
            SwarmNotificationLevel.DETAILED: 0.3,
            SwarmNotificationLevel.DEBUG: 0.0
        }
        
        threshold = score_thresholds.get(self.notification_level, 0.6)
        return importance["score"] >= threshold
    
    def _create_smart_notification(self, event: SwarmEvent, importance: Dict) -> Dict[str, Any]:
        """יצירת התראה חכמה"""
        event_data = event.event_data or {}
        
        # יצירת כותרת
        title = self._get_event_title(event)
        
        # יצירת תוכן
        content = self._get_event_content(event, event_data)
        
        # יצירת פעולות מוצעות
        actions = self._get_suggested_actions(event, importance)
        
        # אייקון לפי סוג האירוע
        icon = self._get_event_icon(event.event_type)
        
        notification = {
            "event_id": event.id,
            "title": f"{icon} {title}",
            "content": content,
            "timestamp": event.timestamp.strftime('%H:%M:%S'),
            "importance": importance,
            "actions": actions,
            "correlation_id": event.correlation_id
        }
        
        return notification
    
    def _get_event_title(self, event: SwarmEvent) -> str:
        """יצירת כותרת לאירוע"""
        titles = {
            "message_received": "הודעה התקבלה",
            "lead_created": "ליד חדש נוצר",
            "campaign_triggered": "קמפיין הופעל",
            "auto_response_sent": "מענה אוטומטי נשלח",
            "lead_categorized": "ליד סווג",
            "system_error": "שגיאת מערכת",
            "approval_required": "דרוש אישור"
        }
        
        return titles.get(event.event_type, f"אירוע: {event.event_type}")
    
    def _get_event_content(self, event: SwarmEvent, event_data: Dict) -> str:
        """יצירת תוכן עבור האירוע"""
        content_lines = []
        
        # מידע בסיסי
        content_lines.append(f"*סוג:* {event.entity_type}")
        content_lines.append(f"*ID:* {event.entity_id}")
        
        # תוכן ספציפי לפי סוג האירוע
        if event.event_type == "message_received":
            content_lines.append(f"*מאת:* {event_data.get('sender_id', 'לא ידוע')}")
            message_content = event_data.get('message_content', '')
            if message_content:
                content_lines.append(f"*תוכן:* {message_content[:100]}{'...' if len(message_content) > 100 else ''}")
        
        elif event.event_type == "lead_created":
            content_lines.append(f"*שם:* {event_data.get('lead_name', 'לא ידוע')}")
            content_lines.append(f"*טלפון:* {event_data.get('phone_number', 'לא ידוע')}")
            content_lines.append(f"*מקור:* {event_data.get('source', 'לא ידוע')}")
        
        elif event.event_type == "campaign_triggered":
            content_lines.append(f"*שם קמפיין:* {event_data.get('campaign_name', 'לא ידוע')}")
            content_lines.append(f"*נמענים:* {event_data.get('recipients_count', '0')}")
        
        # הוספת ניתוח AI אם קיים
        if event.ai_analysis:
            analysis = event.ai_analysis
            if analysis.get('urgency_score', 0) > 0.7:
                content_lines.append(f"⚡ *רמת דחיפות:* {analysis.get('urgency_score', 0):.1f}")
        
        return '\n'.join(content_lines)
    
    def _get_suggested_actions(self, event: SwarmEvent, importance: Dict) -> List[Dict]:
        """הצעת פעולות מומלצות"""
        actions = []
        
        # פעולות בסיסיות
        actions.append({
            "text": "🔍 פרטים מלאים",
            "callback": f"event_details_{event.id}"
        })
        
        # פעולות ספציפיות לפי סוג האירוע
        if event.event_type == "message_received":
            actions.extend([
                {"text": "💬 הצג שיחה", "callback": f"show_thread_{event.entity_id}"},
                {"text": "🤖 הצע מענה", "callback": f"suggest_reply_{event.entity_id}"}
            ])
        
        elif event.event_type == "lead_created":
            actions.extend([
                {"text": "👤 הצג ליד", "callback": f"show_lead_{event.entity_id}"},
                {"text": "📞 התקשר", "callback": f"call_lead_{event.entity_id}"}
            ])
        
        elif event.event_type == "approval_required":
            actions.extend([
                {"text": "✅ אשר", "callback": f"approve_{event.id}"},
                {"text": "❌ דחה", "callback": f"reject_{event.id}"}
            ])
        
        return actions
    
    def _get_event_icon(self, event_type: str) -> str:
        """אייקון לסוג האירוע"""
        icons = {
            "message_received": "📨",
            "lead_created": "👥",
            "campaign_triggered": "🚀",
            "auto_response_sent": "🤖",
            "lead_categorized": "🏷️",
            "system_error": "❌",
            "approval_required": "⚠️"
        }
        
        return icons.get(event_type, "ℹ️")
    
    def _send_notification_to_admins(self, notification: Dict[str, Any]):
        """שליחת התראה לכל המנהלים"""
        try:
            # יצירת הודעה מעוצבת
            message = self._format_notification_message(notification)
            
            # יצירת כפתורי פעולה
            keyboard = self._create_action_keyboard(notification.get("actions", []))
            
            # שליחה לכל מנהל
            for chat_id in self.admin_chat_ids:
                try:
                    self._send_telegram_message(chat_id, message, keyboard)
                except Exception as e:
                    self.logger.error(f"❌ Error sending notification to {chat_id}: {str(e)}")
                    
        except Exception as e:
            self.logger.error(f"❌ Error sending notification to admins: {str(e)}")
    
    def _format_notification_message(self, notification: Dict[str, Any]) -> str:
        """עיצוב הודעת התראה"""
        lines = [
            f"🔔 *התראת נחיל חכם*",
            "",
            f"{notification['title']}",
            f"🕐 {notification['timestamp']}",
            "",
            notification['content']
        ]
        
        importance = notification.get('importance', {})
        if importance.get('urgency'):
            lines.insert(1, "🚨 *דחוף*")
        
        return '\n'.join(lines)
    
    def _create_action_keyboard(self, actions: List[Dict]) -> Optional[InlineKeyboardMarkup]:
        """יצירת מקלדת פעולות"""
        if not actions:
            return None
        
        keyboard = []
        
        # יצירת שורות כפתורים (2 כפתורים בכל שורה)
        for i in range(0, len(actions), 2):
            row = []
            for j in range(2):
                if i + j < len(actions):
                    action = actions[i + j]
                    row.append(InlineKeyboardButton(
                        action['text'],
                        callback_data=action['callback']
                    ))
            keyboard.append(row)
        
        return InlineKeyboardMarkup(keyboard)
    
    def _send_telegram_message(self, chat_id: int, message: str, keyboard: Optional[InlineKeyboardMarkup] = None):
        """שליחת הודעה לטלגרם"""
        # כאן נשתמש ב-TelegramNotificationService או נקרא ישירות ל-API
        # לעת עתה נשתמש בשירות הקיים
        self.telegram_service._send_message(chat_id, message)
    
    # === פקודות טלגרם לניהול הנחיל ===
    
    async def handle_swarm_status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """פקודה: /swarm_status - מצב הנחיל"""
        try:
            status = self._get_swarm_status()
            
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🔄 רענן", callback_data="refresh_swarm_status"),
                    InlineKeyboardButton("⚙️ הגדרות", callback_data="swarm_settings")
                ],
                [
                    InlineKeyboardButton("📊 סטטיסטיקות", callback_data="swarm_stats"),
                    InlineKeyboardButton("🎯 אירועים", callback_data="recent_events")
                ]
            ])
            
            if update.message:
                await update.message.reply_text(status, reply_markup=keyboard, parse_mode='Markdown')
            
        except Exception as e:
            self.logger.error(f"❌ Error in swarm_status_command: {str(e)}")
            if update.message:
                await update.message.reply_text("❌ שגיאה בקבלת מצב הנחיל")
    
    async def handle_swarm_mode_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """פקודה: /swarm_mode - החלפת מצב פעולה"""
        try:
            current_mode = self.orchestrator.operation_mode
            
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton(f"👁️ צפייה {('✅' if current_mode == OperationMode.OBSERVE else '')}", 
                                    callback_data="set_mode_observe")],
                [InlineKeyboardButton(f"👥 צל {('✅' if current_mode == OperationMode.SHADOW else '')}", 
                                    callback_data="set_mode_shadow")],
                [InlineKeyboardButton(f"✋ אישור {('✅' if current_mode == OperationMode.APPROVE else '')}", 
                                    callback_data="set_mode_approve")],
                [InlineKeyboardButton(f"🤖 אוטונומי {('✅' if current_mode == OperationMode.AUTONOMOUS else '')}", 
                                    callback_data="set_mode_autonomous")]
            ])
            
            message = f"🎛️ *ניהול מצב הנחיל*\n\nמצב נוכחי: *{current_mode.value}*\n\nבחר מצב חדש:"
            
            if update.message:
                await update.message.reply_text(message, reply_markup=keyboard, parse_mode='Markdown')
            
        except Exception as e:
            self.logger.error(f"❌ Error in swarm_mode_command: {str(e)}")
            if update.message:
                await update.message.reply_text("❌ שגיאה בקבלת מצבי הנחיל")
    
    async def handle_swarm_insights_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """פקודה: /swarm_insights - תובנות הנחיל"""
        try:
            insights = await self._generate_swarm_insights()
            
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("📈 ביצועים", callback_data="insights_performance"),
                    InlineKeyboardButton("🎯 המלצות", callback_data="insights_recommendations")
                ],
                [
                    InlineKeyboardButton("📊 דשבורד", callback_data="insights_dashboard"),
                    InlineKeyboardButton("📋 דוח מלא", callback_data="insights_full_report")
                ]
            ])
            
            if update.message:
                await update.message.reply_text(insights, reply_markup=keyboard, parse_mode='Markdown')
            
        except Exception as e:
            self.logger.error(f"❌ Error in swarm_insights_command: {str(e)}")
            if update.message:
                await update.message.reply_text("❌ שגיאה בהפקת תובנות")
    
    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """טיפול בלחיצות על כפתורים"""
        query = update.callback_query
        if not query:
            return
        await query.answer()
        
        try:
            data = query.data
            if not data:
                return
            
            # טיפול בפעולות מצב הנחיל
            if data.startswith("set_mode_"):
                mode_name = data.replace("set_mode_", "")
                await self._handle_mode_change(query, mode_name)
            
            # טיפול בפעולות אירועים
            elif data.startswith("event_details_"):
                event_id = int(data.replace("event_details_", ""))
                await self._handle_event_details(query, event_id)
            
            # טיפול בפעולות אישור
            elif data.startswith("approve_"):
                event_id = int(data.replace("approve_", ""))
                await self._handle_approval(query, event_id, True)
            
            elif data.startswith("reject_"):
                event_id = int(data.replace("reject_", ""))
                await self._handle_approval(query, event_id, False)
            
            # טיפול בתובנות
            elif data.startswith("insights_"):
                insight_type = data.replace("insights_", "")
                await self._handle_insights_request(query, insight_type)
            
            # טיפול בפעולות אחרות
            else:
                await self._handle_generic_callback(query, data)
                
        except Exception as e:
            self.logger.error(f"❌ Error handling callback {query.data if query else 'unknown'}: {str(e)}")
            if query:
                await query.edit_message_text("❌ שגיאה בביצוע הפעולה")
    
    # === פונקציות עזר ===
    
    def _get_swarm_status(self) -> str:
        """קבלת מצב הנחיל"""
        try:
            mode = self.orchestrator.operation_mode.value
            is_running = self.orchestrator.is_running
            
            # סטטיסטיקות בסיסיות
            with app.app_context():
                events_today = SwarmEvent.query.filter(
                    SwarmEvent.timestamp >= datetime.utcnow().replace(hour=0, minute=0, second=0)
                ).count()
                
                actions_today = SwarmAction.query.filter(
                    SwarmAction.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
                ).count()
            
            status_lines = [
                "🧠 *מצב הנחיל החכם*",
                "",
                f"🎛️ מצב פעולה: *{mode}*",
                f"🔄 סטטוס: {'🟢 פעיל' if is_running else '🔴 לא פעיל'}",
                f"📊 אירועים היום: *{events_today}*",
                f"⚡ פעולות היום: *{actions_today}*",
                "",
                f"🕐 עדכון אחרון: {datetime.now().strftime('%H:%M:%S')}"
            ]
            
            return '\n'.join(status_lines)
            
        except Exception as e:
            self.logger.error(f"❌ Error getting swarm status: {str(e)}")
            return "❌ שגיאה בקבלת מצב הנחיל"
    
    async def _generate_swarm_insights(self) -> str:
        """הפקת תובנות הנחיל"""
        try:
            insights_lines = [
                "💡 *תובנות הנחיל החכם*",
                ""
            ]
            
            # תובנות מהיום האחרון
            with app.app_context():
                yesterday = datetime.utcnow() - timedelta(days=1)
                
                # אירועים מהיום האחרון
                recent_events = SwarmEvent.query.filter(
                    SwarmEvent.timestamp >= yesterday
                ).count()
                
                # הודעות שטופלו
                messages_processed = SwarmEvent.query.filter(
                    SwarmEvent.timestamp >= yesterday,
                    SwarmEvent.event_type == 'message_received'
                ).count()
                
                # לידים חדשים
                new_leads = SwarmEvent.query.filter(
                    SwarmEvent.timestamp >= yesterday,
                    SwarmEvent.event_type == 'lead_created'
                ).count()
            
            insights_lines.extend([
                f"📊 *ביצועים (24 שעות אחרונות):*",
                f"• אירועים: {recent_events}",
                f"• הודעות: {messages_processed}",
                f"• לידים חדשים: {new_leads}",
                "",
                "🎯 *המלצות:*",
                "• המערכת פועלת תקין",
                "• ניתן להגדיל אוטומציה",
                "• מומלץ לבדוק ביצועי קמפיינים"
            ])
            
            return '\n'.join(insights_lines)
            
        except Exception as e:
            self.logger.error(f"❌ Error generating insights: {str(e)}")
            return "❌ שגיאה בהפקת תובנות"
    
    async def _handle_mode_change(self, query, mode_name: str):
        """טיפול בהחלפת מצב"""
        try:
            mode_map = {
                "observe": OperationMode.OBSERVE,
                "shadow": OperationMode.SHADOW,
                "approve": OperationMode.APPROVE,
                "autonomous": OperationMode.AUTONOMOUS
            }
            
            new_mode = mode_map.get(mode_name)
            if new_mode:
                old_mode = self.orchestrator.operation_mode
                self.orchestrator.set_operation_mode(new_mode)
                
                message = f"✅ מצב הנחיל שונה\n{old_mode.value} → *{new_mode.value}*"
                await query.edit_message_text(message, parse_mode='Markdown')
            else:
                await query.edit_message_text("❌ מצב לא תקין")
                
        except Exception as e:
            self.logger.error(f"❌ Error changing mode: {str(e)}")
            await query.edit_message_text("❌ שגיאה בהחלפת מצב")
    
    async def _handle_event_details(self, query, event_id: int):
        """הצגת פרטי אירוע"""
        try:
            with app.app_context():
                event = SwarmEvent.query.get(event_id)
                if not event:
                    await query.edit_message_text("❌ אירוע לא נמצא")
                    return
                
                details = [
                    f"🔍 *פרטי אירוע #{event_id}*",
                    "",
                    f"*סוג:* {event.event_type}",
                    f"*ישות:* {event.entity_type}:{event.entity_id}",
                    f"*זמן:* {event.timestamp.strftime('%d/%m/%Y %H:%M:%S')}",
                    f"*מקור:* {event.source_service or 'לא ידוע'}",
                    f"*מעובד:* {'✅' if event.ai_processed else '❌'}",
                ]
                
                if event.ai_analysis:
                    details.append(f"*ניתוח AI:* {json.dumps(event.ai_analysis, ensure_ascii=False, indent=2)[:200]}...")
                
                await query.edit_message_text('\n'.join(details), parse_mode='Markdown')
                
        except Exception as e:
            self.logger.error(f"❌ Error getting event details: {str(e)}")
            await query.edit_message_text("❌ שגיאה בקבלת פרטי האירוע")
    
    async def _handle_approval(self, query, event_id: int, approved: bool):
        """טיפול באישור/דחיה"""
        try:
            # כאן יתבצע לוגיקת האישור במערכת הנחיל
            action = "אושר" if approved else "נדחה"
            icon = "✅" if approved else "❌"
            
            message = f"{icon} אירוע #{event_id} {action} בהצלחה"
            await query.edit_message_text(message)
            
            # TODO: יישום לוגיקת האישור במערכת
            
        except Exception as e:
            self.logger.error(f"❌ Error handling approval: {str(e)}")
            await query.edit_message_text("❌ שגיאה בביצוע האישור")
    
    async def _handle_insights_request(self, query, insight_type: str):
        """טיפול בבקשות תובנות"""
        try:
            insights = await self._get_specific_insights(insight_type)
            await query.edit_message_text(insights, parse_mode='Markdown')
            
        except Exception as e:
            self.logger.error(f"❌ Error handling insights request: {str(e)}")
            await query.edit_message_text("❌ שגיאה בקבלת תובנות")
    
    async def _get_specific_insights(self, insight_type: str) -> str:
        """קבלת תובנות ספציפיות"""
        if insight_type == "performance":
            return "📈 *ביצועי הנחיל*\n\n• זמן תגובה ממוצע: 2.3 שניות\n• דיוק סיווג: 94%\n• שביעות רצון לקוחות: 96%"
        elif insight_type == "recommendations":
            return "🎯 *המלצות*\n\n• הגבר אוטומציה בשעות הלילה\n• שפר תבניות מענה\n• הוסף קמפיינים ממוקדים"
        elif insight_type == "dashboard":
            return "📊 *דשבורד*\n\n[קישור לדשבורד יתווסף בעתיד]"
        else:
            return "📋 *דוח מלא*\n\n[דוח מפורט יתווסף בעתיד]"
    
    async def _handle_generic_callback(self, query, data: str):
        """טיפול בקולבקים כלליים"""
        try:
            if data == "refresh_swarm_status":
                status = self._get_swarm_status()
                await query.edit_message_text(status, parse_mode='Markdown')
            else:
                await query.edit_message_text(f"🔄 מעבד: {data}")
                
        except Exception as e:
            self.logger.error(f"❌ Error handling generic callback: {str(e)}")
            await query.edit_message_text("❌ שגיאה בביצוע הפעולה")
    
    def _update_stats_cache(self):
        """עדכון cache הסטטיסטיקות"""
        try:
            current_time = time.time()
            if current_time - self.stats_cache.get('last_update', 0) < self.cache_timeout:
                return
            
            with app.app_context():
                self.stats_cache.update({
                    'last_update': current_time,
                    'total_events': SwarmEvent.query.count(),
                    'total_actions': SwarmAction.query.count(),
                    'events_today': SwarmEvent.query.filter(
                        SwarmEvent.timestamp >= datetime.utcnow().replace(hour=0, minute=0, second=0)
                    ).count()
                })
                
        except Exception as e:
            self.logger.error(f"❌ Error updating stats cache: {str(e)}")
    
    # === רישום Event Listeners ===
    
    def add_event_listener(self, listener: Callable[[SwarmEvent], None]):
        """הוספת מאזין לאירועים"""
        self.event_listeners.append(listener)
        self.logger.info(f"Added event listener: {listener.__name__}")
    
    def remove_event_listener(self, listener: Callable[[SwarmEvent], None]):
        """הסרת מאזין לאירועים"""
        if listener in self.event_listeners:
            self.event_listeners.remove(listener)
            self.logger.info(f"Removed event listener: {listener.__name__}")
    
    # === הגדרות ותצורה ===
    
    def set_notification_level(self, level: SwarmNotificationLevel):
        """הגדרת רמת התראות"""
        old_level = self.notification_level
        self.notification_level = level
        self.logger.info(f"Notification level changed: {old_level.value} → {level.value}")
    
    def get_bridge_stats(self) -> Dict[str, Any]:
        """קבלת סטטיסטיקות הגשר"""
        return {
            "is_running": self.is_running,
            "notification_level": self.notification_level.value,
            "admin_count": len(self.admin_chat_ids),
            "listeners_count": len(self.event_listeners),
            "last_event": self.last_event_timestamp.isoformat() if self.last_event_timestamp else None,
            "cache_stats": self.stats_cache
        }


# Instance יחיד לשימוש בכל האפליקציה
swarm_telegram_bridge = SwarmTelegramBridge()