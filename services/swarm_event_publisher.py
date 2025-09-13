"""
🤖 Swarm Event Publisher - מפרסם אירועי הנחיל החכם
מערכת לפרסום אירועים מהמערכות הקיימות ללא שינוי בקוד הקיים
"""

import json
import logging
import secrets
from datetime import datetime
from typing import Dict, Any, Optional, List

# Import models but keep db import lazy to avoid circular imports
from models import SwarmEvent, SwarmAction, UserJourney

logger = logging.getLogger(__name__)


class SwarmEventPublisher:
    """מפרסם אירועים למערכת הנחיל החכם"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.SwarmEventPublisher")
        
    def generate_correlation_id(self) -> str:
        """יצירת מזהה ייחודי לעקיבה"""
        return f"swarm_{secrets.token_hex(8)}_{int(datetime.utcnow().timestamp())}"
        
    def publish_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: int,
        event_data: Dict[str, Any],
        source_service: str = "unknown",
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """
        פרסום אירוע חדש למערכת הנחיל
        
        Args:
            event_type: סוג האירוע (message_received, lead_created, etc.)
            entity_type: סוג הישות (Message, Lead, Campaign, etc.)
            entity_id: מזהה הישות
            event_data: נתוני האירוע
            source_service: שירות המקור
            correlation_id: מזהה עקיבה (יווצר אוטומטית אם לא סופק)
            
        Returns:
            SwarmEvent: האירוע שנוצר
        """
        try:
            # Lazy import of db to avoid circular dependencies
            from app import db
            
            if not correlation_id:
                correlation_id = self.generate_correlation_id()
                
            # יצירת אירוע חדש
            swarm_event = SwarmEvent(
                event_type=event_type,
                correlation_id=correlation_id,
                entity_type=entity_type,
                entity_id=entity_id,
                event_data=event_data,
                source_service=source_service,
                timestamp=datetime.utcnow()
            )
            
            # שמירה במסד נתונים
            db.session.add(swarm_event)
            db.session.commit()
            
            self.logger.info(
                f"🎯 Published swarm event: {event_type} for {entity_type}:{entity_id} "
                f"(correlation: {correlation_id})"
            )
            
            # 🤖 שליחת התראה לטלגרם - שימוש במערכת הקיימת (ללא כפילויות!)
            try:
                from services.telegram_notification_service import notify_swarm_event
                notify_swarm_event(event_type, entity_type, entity_id, event_data)
            except Exception as e:
                self.logger.warning(f"Failed to send telegram notification: {e}")
            
            return swarm_event
            
        except Exception as e:
            self.logger.error(f"❌ Failed to publish swarm event: {str(e)}")
            db.session.rollback()
            raise
            
    def publish_message_received(
        self, 
        message_id: int, 
        message_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע קבלת הודעה"""
        return self.publish_event(
            event_type="message_received",
            entity_type="Message",
            entity_id=message_id,
            event_data={
                "message_content": message_data.get("content", ""),
                "direction": message_data.get("direction", ""),
                "sender_id": message_data.get("sender_id"),
                "thread_id": message_data.get("thread_id"),
                "business_category": message_data.get("business_category"),
                "timestamp": datetime.utcnow().isoformat()
            },
            source_service="sms_service",
            correlation_id=correlation_id
        )
        
    def publish_lead_created(
        self,
        lead_id: int,
        lead_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע יצירת ליד"""
        return self.publish_event(
            event_type="lead_created",
            entity_type="Lead",
            entity_id=lead_id,
            event_data={
                "lead_name": lead_data.get("name", ""),
                "phone_number": lead_data.get("phone_number", ""),
                "source": lead_data.get("source", ""),
                "business_category": lead_data.get("business_category"),
                "created_at": datetime.utcnow().isoformat()
            },
            source_service="lead_service",
            correlation_id=correlation_id
        )
        
    def publish_campaign_triggered(
        self,
        campaign_id: int,
        campaign_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע הפעלת קמפיין"""
        return self.publish_event(
            event_type="campaign_triggered",
            entity_type="Campaign", 
            entity_id=campaign_id,
            event_data={
                "campaign_name": campaign_data.get("name", ""),
                "campaign_type": campaign_data.get("campaign_type", ""),
                "status": campaign_data.get("status", ""),
                "recipients_count": campaign_data.get("recipients_count", 0),
                "triggered_at": datetime.utcnow().isoformat()
            },
            source_service="campaign_service",
            correlation_id=correlation_id
        )
        
    def publish_lead_categorized(
        self,
        lead_id: int,
        categorization_data: Dict[str, Any], 
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע סיווג ליד"""
        return self.publish_event(
            event_type="lead_categorized",
            entity_type="Lead",
            entity_id=lead_id,
            event_data={
                "business_category": categorization_data.get("business_category"),
                "interest_level": categorization_data.get("interest_level"),
                "ai_score": categorization_data.get("ai_score"),
                "categorized_at": datetime.utcnow().isoformat()
            },
            source_service="lead_categorization",
            correlation_id=correlation_id
        )
        
    def publish_auto_response_sent(
        self,
        message_id: int,
        response_data: Dict[str, Any],
        correlation_id: Optional[str] = None  
    ) -> SwarmEvent:
        """פרסום אירוע שליחת מענה אוטומטי"""
        return self.publish_event(
            event_type="auto_response_sent",
            entity_type="Message",
            entity_id=message_id,
            event_data={
                "response_content": response_data.get("content", ""),
                "response_type": response_data.get("response_type", ""),
                "ai_confidence": response_data.get("confidence", 0.0),
                "sent_at": datetime.utcnow().isoformat()
            },
            source_service="auto_response",
            correlation_id=correlation_id
        )
    
    def publish_quote_created(
        self, 
        quote_id: str, 
        quote_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע יצירת הצעת מחיר"""
        return self.publish_event(
            event_type="quote_created",
            entity_type="Quote",
            entity_id=quote_id,
            event_data={
                "quote_id": quote_id,
                "customer_phone": quote_data.get("customer_phone", ""),
                "total_amount": quote_data.get("total_amount", 0),
                "business_category": quote_data.get("business_category", "general"),
                "products_count": quote_data.get("products_count", 0),
                "timestamp": datetime.utcnow().isoformat()
            },
            source_service="price_quote_service",
            correlation_id=correlation_id
        )
    
    def publish_quote_approved(
        self, 
        quote_id: str, 
        approval_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע אישור הצעת מחיר"""
        return self.publish_event(
            event_type="quote_approved",
            entity_type="Quote",
            entity_id=quote_id,
            event_data={
                "quote_id": quote_id,
                "customer_phone": approval_data.get("customer_phone", ""),
                "total_amount": approval_data.get("total_amount", 0),
                "approved_at": datetime.utcnow().isoformat(),
                "business_category": approval_data.get("business_category", "general")
            },
            source_service="price_quote_service",
            correlation_id=correlation_id
        )
    
    def publish_order_created(
        self, 
        order_id: str, 
        order_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוע יצירת הזמנה"""
        return self.publish_event(
            event_type="order_created",
            entity_type="Order", 
            entity_id=order_id,
            event_data={
                "order_id": order_id,
                "customer_phone": order_data.get("customer_phone", ""),
                "total_amount": order_data.get("total_amount", 0),
                "quote_id": order_data.get("quote_id", ""),
                "business_category": order_data.get("business_category", "general"),
                "timestamp": datetime.utcnow().isoformat()
            },
            source_service="order_service",
            correlation_id=correlation_id
        )
    
    def publish_invoice_issued(
        self, 
        invoice_id: str, 
        invoice_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> SwarmEvent:
        """פרסום אירוع הנפקת חשבונית"""
        return self.publish_event(
            event_type="invoice_issued",
            entity_type="Invoice",
            entity_id=invoice_id,
            event_data={
                "invoice_id": invoice_id,
                "order_id": invoice_data.get("order_id", ""),
                "customer_phone": invoice_data.get("customer_phone", ""),
                "total_amount": invoice_data.get("total_amount", 0),
                "business_category": invoice_data.get("business_category", "general"),
                "timestamp": datetime.utcnow().isoformat()
            },
            source_service="invoice_service",
            correlation_id=correlation_id
        )


# יצירת instance גלובלי
swarm_event_publisher = SwarmEventPublisher()


def publish_swarm_event(
    event_type: str,
    entity_type: str, 
    entity_id: int,
    event_data: Dict[str, Any],
    source_service: str = "unknown",
    correlation_id: Optional[str] = None
) -> Optional[SwarmEvent]:
    """
    פונקציה נוחה לפרסום אירועים
    משמשת להשתלבות קלה במערכות קיימות
    """
    try:
        return swarm_event_publisher.publish_event(
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            event_data=event_data,
            source_service=source_service,
            correlation_id=correlation_id
        )
    except Exception as e:
        logger.error(f"❌ Failed to publish swarm event: {str(e)}")
        return None