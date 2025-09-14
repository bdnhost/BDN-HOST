"""
🧠 Swarm Orchestrator - המוח המרכזי של הנחיל החכם
מערכת מתקדמת לתיאום וניהול אוטונומי של פעילות האפליקציה
"""

import json
import logging
import threading
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, Any, List, Optional

from app import db
from models import SwarmEvent, SwarmAction, UserJourney, Message, Lead, Campaign

logger = logging.getLogger(__name__)


class OperationMode(Enum):
    """מצבי פעולה של הנחיל"""
    OBSERVE = "observe"      # רק צפייה וניטור
    SHADOW = "shadow"        # ניתוח וקבלת החלטות בלי ביצוע
    APPROVE = "approve"      # דורש אישור לפעולות
    AUTONOMOUS = "autonomous" # פעולה אוטונומית מלאה


class SwarmOrchestrator:
    """המוח המרכזי של הנחיל החכם"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.SwarmOrchestrator")
        self.operation_mode = OperationMode.SHADOW  # התחלה בטוחה
        self.is_running = False
        self.thread = None
        self.processing_interval = 5  # שניות בין בדיקות
        
        # Policy settings
        self.max_actions_per_minute = 10
        self.quiet_hours = (22, 7)  # 22:00-07:00
        self.actions_history = []
        
        self.logger.info("🧠 Swarm Orchestrator initialized in SHADOW mode")
        
    def start(self):
        """הפעלת המנהל האוטונומי"""
        if self.is_running:
            self.logger.warning("Orchestrator is already running")
            return False
            
        self.is_running = True
        self.thread = threading.Thread(target=self._orchestration_loop, daemon=True)
        self.thread.start()
        self.logger.info("🚀 Swarm Orchestrator started successfully")
        return True
        
    def stop(self):
        """עצירת המנהל האוטונומי"""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=10)
        self.logger.info("⏹️ Swarm Orchestrator stopped")
        
    def set_operation_mode(self, mode: OperationMode):
        """הגדרת מצב פעולה"""
        old_mode = self.operation_mode
        self.operation_mode = mode
        self.logger.info(f"🔄 Operation mode changed: {old_mode.value} → {mode.value}")
        
    def _orchestration_loop(self):
        """הלולאה הראשית של התיאום"""
        self.logger.info("🔄 Orchestration loop started")
        
        # ייבוא Flask app context
        from app import app
        
        while self.is_running:
            try:
                # יצירת application context לכל iteration
                with app.app_context():
                    # בדיקת אירועים חדשים
                    unprocessed_events = self._get_unprocessed_events()
                    
                    if unprocessed_events:
                        self.logger.info(f"📥 Processing {len(unprocessed_events)} new events")
                        
                    for event in unprocessed_events:
                        try:
                            self._process_event(event)
                        except Exception as e:
                            self.logger.error(f"❌ Error processing event {event.id}: {str(e)}")
                            
                # המתנה לפני הבדיקה הבאה        
                time.sleep(self.processing_interval)
                
            except Exception as e:
                self.logger.error(f"❌ Error in orchestration loop: {str(e)}")
                time.sleep(self.processing_interval)
                
    def _get_unprocessed_events(self) -> List[SwarmEvent]:
        """קבלת אירועים שלא עובדו"""
        try:
            return SwarmEvent.query.filter_by(ai_processed=False).order_by(SwarmEvent.timestamp).limit(20).all()
        except Exception as e:
            self.logger.error(f"❌ Error fetching unprocessed events: {str(e)}")
            return []
            
    def _process_event(self, event: SwarmEvent):
        """עיבוד אירוע בודד"""
        self.logger.info(f"🎯 Processing event: {event.event_type} for {event.entity_type}:{event.entity_id}")
        
        try:
            # ניתוח האירוע
            analysis = self._analyze_event(event)
            
            # עדכון מסלול משתמש
            self._update_user_journey(event, analysis)
            
            # קבלת החלטות
            recommended_actions = self._decide_actions(event, analysis)
            
            # ביצוע פעולות (בהתאם למצב הפעולה)
            if recommended_actions:
                self._execute_actions(event, recommended_actions)
            
            # סימון האירוע כמעובד
            event.ai_processed = True
            event.ai_analysis = analysis
            event.actions_triggered = [action.get('type') for action in recommended_actions]
            
            db.session.commit()
            
            self.logger.info(f"✅ Event {event.id} processed successfully")
            
        except Exception as e:
            self.logger.error(f"❌ Error processing event {event.id}: {str(e)}")
            db.session.rollback()
            
    def _analyze_event(self, event: SwarmEvent) -> Dict[str, Any]:
        """ניתוח מתקדם של האירוע"""
        analysis = {
            "event_id": event.id,
            "timestamp": datetime.utcnow().isoformat(),
            "event_context": {},
            "urgency_score": 0.5,
            "business_impact": "medium",
            "recommended_priority": "normal"
        }
        
        try:
            # ניתוח לפי סוג האירוע
            if event.event_type == "message_received":
                analysis.update(self._analyze_message_event(event))
            elif event.event_type == "lead_created":
                analysis.update(self._analyze_lead_event(event))
            elif event.event_type == "campaign_triggered":
                analysis.update(self._analyze_campaign_event(event))
                
        except Exception as e:
            self.logger.error(f"❌ Error analyzing event: {str(e)}")
            
        return analysis
        
    def _analyze_message_event(self, event: SwarmEvent) -> Dict[str, Any]:
        """ניתוח אירוע הודעה"""
        event_data = event.event_data or {}
        
        analysis = {
            "message_context": event_data,
            "requires_response": True,
            "business_category": event_data.get("business_category", "general"),
            "urgency_score": 0.7 if event_data.get("direction") == "inbound" else 0.3
        }
        
        # בדיקת דחיפות
        content = event_data.get("message_content", "").lower()
        urgent_keywords = ["דחוף", "בדחיפות", "חירום", "urgent", "asap"]
        
        if any(keyword in content for keyword in urgent_keywords):
            analysis["urgency_score"] = 0.9
            analysis["recommended_priority"] = "high"
            
        return analysis
        
    def _analyze_lead_event(self, event: SwarmEvent) -> Dict[str, Any]:
        """ניתוח אירוע ליד"""
        event_data = event.event_data or {}
        
        return {
            "lead_context": event_data,
            "requires_categorization": True,
            "potential_value": "medium",
            "follow_up_needed": True
        }
        
    def _analyze_campaign_event(self, event: SwarmEvent) -> Dict[str, Any]:
        """ניתוח אירוע קמפיין"""
        event_data = event.event_data or {}
        
        return {
            "campaign_context": event_data,
            "monitoring_required": True,
            "optimization_opportunity": True
        }
        
    def _update_user_journey(self, event: SwarmEvent, analysis: Dict[str, Any]):
        """עדכון מסלול המשתמש"""
        try:
            if event.event_type == "message_received":
                # חיפוש או יצירת מסלול משתמש
                event_data = event.event_data or {}
                phone_number = event_data.get("sender_id")
                
                if phone_number:
                    journey = self._get_or_create_user_journey(str(phone_number))
                    self._update_journey_stage(journey, event, analysis)
                    
        except Exception as e:
            self.logger.error(f"❌ Error updating user journey: {str(e)}")
            
    def _get_or_create_user_journey(self, actor_id: str) -> UserJourney:
        """קבלה או יצירה של מסלול משתמש"""
        journey = UserJourney.query.filter_by(actor_id=actor_id).first()
        
        if not journey:
            journey = UserJourney()
            journey.actor_id = actor_id
            journey.actor_type = "phone_number"
            journey.current_stage = "initial_contact"
            journey.journey_signals = []
            journey.conversation_context = {}
            journey.preferences = {}
            journey.interaction_history = []
            db.session.add(journey)
            
        return journey
        
    def _update_journey_stage(self, journey: UserJourney, event: SwarmEvent, analysis: Dict[str, Any]):
        """עדכון שלב המסלול"""
        # לוגיקה לעדכון שלב בהתאם לתוכן ההודעה
        journey.last_interaction_at = datetime.utcnow()
        journey.updated_at = datetime.utcnow()
        
        # הוספת האירוע להיסטוריה
        if not journey.interaction_history:
            journey.interaction_history = []
        
        journey.interaction_history.append({
            "event_id": event.id,
            "event_type": event.event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "analysis": analysis
        })
        
        # שמירה על ההיסטוריה מוגבלת
        journey.interaction_history = journey.interaction_history[-50:]
        
    def _decide_actions(self, event: SwarmEvent, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """קבלת החלטות על פעולות"""
        actions = []
        
        try:
            if event.event_type == "message_received":
                actions.extend(self._decide_message_actions(event, analysis))
            elif event.event_type == "lead_created":
                actions.extend(self._decide_lead_actions(event, analysis))
                
        except Exception as e:
            self.logger.error(f"❌ Error deciding actions: {str(e)}")
            
        return actions
        
    def _decide_message_actions(self, event: SwarmEvent, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """החלטות לאירועי הודעות"""
        actions = []
        
        # בדיקה אם נדרש מענה אוטומטי
        if analysis.get("requires_response", False):
            actions.append({
                "type": "auto_response",
                "priority": analysis.get("recommended_priority", "normal"),
                "params": {
                    "message_id": event.entity_id,
                    "business_category": analysis.get("business_category", "general")
                }
            })
            
        return actions
        
    def _decide_lead_actions(self, event: SwarmEvent, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """החלטות לאירועי לידים"""
        actions = []
        
        if analysis.get("requires_categorization", False):
            actions.append({
                "type": "categorize_lead",
                "priority": "normal",
                "params": {
                    "lead_id": event.entity_id
                }
            })
            
        return actions
        
    def _execute_actions(self, event: SwarmEvent, actions: List[Dict[str, Any]]):
        """ביצוע פעולות"""
        for action in actions:
            try:
                # יצירת רשומת פעולה
                swarm_action = SwarmAction()
                swarm_action.action_type = action["type"]
                swarm_action.correlation_id = event.correlation_id
                swarm_action.triggered_by_event_id = event.id
                swarm_action.target_entity_type = event.entity_type
                swarm_action.target_entity_id = event.entity_id
                swarm_action.execution_data = action.get("params", {})
                swarm_action.requires_approval = (self.operation_mode == OperationMode.APPROVE)
                
                # בדיקת מצב פעולה
                if self.operation_mode == OperationMode.OBSERVE:
                    swarm_action.status = "simulated"
                    self.logger.info(f"🔍 OBSERVE MODE: Would execute {action['type']}")
                    
                elif self.operation_mode == OperationMode.SHADOW:
                    swarm_action.status = "shadow_analyzed"
                    self.logger.info(f"👥 SHADOW MODE: Analyzed action {action['type']} - would execute in real mode")
                    
                elif self.operation_mode == OperationMode.APPROVE:
                    swarm_action.status = "pending_approval"
                    self.logger.info(f"⏳ APPROVE MODE: Action {action['type']} requires approval")
                    
                elif self.operation_mode == OperationMode.AUTONOMOUS:
                    if self._can_execute_action(action):
                        swarm_action.status = "executing"
                        # כאן נוסיף ביצוע אמיתי בעתיד
                        self.logger.info(f"🤖 AUTONOMOUS MODE: Executing {action['type']}")
                    else:
                        swarm_action.status = "blocked_by_policy"
                        self.logger.warning(f"🚫 Action {action['type']} blocked by policy")
                
                db.session.add(swarm_action)
                
            except Exception as e:
                self.logger.error(f"❌ Error executing action {action['type']}: {str(e)}")
                
    def _can_execute_action(self, action: Dict[str, Any]) -> bool:
        """בדיקת חוקי בטיחות"""
        # בדיקת מגבלת קצב
        recent_actions = [a for a in self.actions_history if a > datetime.utcnow() - timedelta(minutes=1)]
        if len(recent_actions) >= self.max_actions_per_minute:
            return False
            
        # בדיקת שעות שקט
        current_hour = datetime.now().hour
        if self.quiet_hours[0] <= current_hour or current_hour <= self.quiet_hours[1]:
            urgency = action.get("priority", "normal")
            if urgency not in ["high", "critical"]:
                return False
                
        return True
        
    def get_status(self) -> Dict[str, Any]:
        """קבלת סטטוס הנחיל"""
        try:
            from app import app
            with app.app_context():
                pending_events = SwarmEvent.query.filter_by(ai_processed=False).count()
                pending_actions = SwarmAction.query.filter_by(status="pending").count()
                
                return {
                    "is_running": self.is_running,
                    "operation_mode": self.operation_mode.value,
                    "pending_events": pending_events,
                    "pending_actions": pending_actions,
                    "uptime": "Active" if self.is_running else "Stopped",
                    "last_activity": datetime.utcnow().isoformat()
                }
        except Exception as e:
            self.logger.error(f"❌ Error getting status: {str(e)}")
            return {"error": str(e)}


# יצירת instance גלובלי
swarm_orchestrator = SwarmOrchestrator()