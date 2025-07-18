"""
🛑 מערכת טיפול בבקשות הסרה מהרשימה
=====================================

מערכת מתמחה בזיהוי וטיפול בבקשות להסרה מהרשימה,
כולל עדכון מסד הנתונים והפסקת הודעות עתידיות.

Created: 2025-01-17
Author: SMS AI Dashboard System
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from trigger_mapping_system import get_enhanced_analysis
from services.timezone_service import get_current_local_time

logger = logging.getLogger(__name__)

class UnsubscribeHandler:
    """
    מטפל בבקשות להסרה מהרשימה
    """
    
    def __init__(self):
        self.unsubscribe_reasons = {
            "stop_messages": "בקשת הפסקת הודעות",
            "unsubscribe_variations": "בקשת הסרה מהרשימה",
            "angry_unsubscribe": "תלונה על הפרעה",
            "maybe_unsubscribe": "תלונה על תדירות גבוהה"
        }
    
    def handle_unsubscribe_request(self, phone_number: str, message_content: str, 
                                  analysis: Dict = None) -> Dict:
        """
        טיפול בבקשת הסרה מהרשימה
        
        Args:
            phone_number: מספר הטלפון
            message_content: תוכן ההודעה
            analysis: ניתוח ההודעה
            
        Returns:
            Dict: תוצאות הטיפול
        """
        try:
            # זיהוי סוג הבקשה
            unsubscribe_type = self._identify_unsubscribe_type(message_content, analysis)
            
            if not unsubscribe_type:
                return {
                    "is_unsubscribe": False,
                    "message": "לא זוהתה כבקשת הסרה",
                    "action_taken": None
                }
            
            # ביצוע הסרה מהרשימה
            result = self._process_unsubscribe(phone_number, unsubscribe_type, message_content)
            
            # יצירת תגובה מותאמת
            response_message = self._generate_unsubscribe_response(unsubscribe_type, result)
            
            return {
                "is_unsubscribe": True,
                "unsubscribe_type": unsubscribe_type,
                "action_taken": result,
                "response_message": response_message,
                "phone_number": phone_number,
                "timestamp": get_current_local_time().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error handling unsubscribe request: {str(e)}")
            return {
                "is_unsubscribe": False,
                "error": str(e),
                "message": "שגיאה בטיפול בבקשה"
            }
    
    def _identify_unsubscribe_type(self, message_content: str, analysis: Dict = None) -> Optional[str]:
        """
        זיהוי סוג בקשת ההסרה
        """
        if not analysis or analysis.get('business_category') != 'unsubscribe':
            return None
        
        # בדיקת טריגרים ספציפיים
        trigger_analysis = analysis.get('trigger_analysis', {})
        specific_triggers = trigger_analysis.get('specific_triggers', [])
        
        for trigger in specific_triggers:
            if "stop_messages" in trigger:
                return "stop_messages"
            elif "unsubscribe_variations" in trigger:
                return "unsubscribe_variations"
            elif "angry_unsubscribe" in trigger:
                return "angry_unsubscribe"
            elif "maybe_unsubscribe" in trigger:
                return "maybe_unsubscribe"
        
        return "stop_messages"  # ברירת מחדל
    
    def _process_unsubscribe(self, phone_number: str, unsubscribe_type: str, 
                           message_content: str) -> Dict:
        """
        ביצוע הסרה מהרשימה במסד הנתונים
        """
        try:
            # Import models inside the function to avoid circular import
            from models import db, PhoneNumber, CampaignRecipient, Lead, Customer
            
            actions_taken = []
            
            # 1. מציאת רשומת הטלפון
            phone_record = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone_record:
                # יצירת רשומה חדשה אם לא קיימת
                phone_record = PhoneNumber(
                    number=phone_number,
                    is_active=False,
                    created_at=get_current_local_time()
                )
                db.session.add(phone_record)
                actions_taken.append("נוצרה רשומת טלפון חדשה")
            
            # 2. סימון הטלפון כלא פעיל
            phone_record.is_active = False
            phone_record.updated_at = get_current_local_time()
            actions_taken.append("הטלפון סומן כלא פעיל")
            
            # 3. עדכון נמענים בקמפיינים
            campaign_recipients = CampaignRecipient.query.filter_by(
                phone_number_id=phone_record.id
            ).all()
            
            for recipient in campaign_recipients:
                recipient.unsubscribed = True
                recipient.unsubscribe_reason = self.unsubscribe_reasons.get(
                    unsubscribe_type, "בקשת הסרה מהרשימה"
                )
                recipient.updated_at = get_current_local_time()
            
            actions_taken.append(f"עודכנו {len(campaign_recipients)} נמענים בקמפיינים")
            
            # 4. עדכון לידים
            leads = Lead.query.filter_by(phone_number=phone_number).all()
            for lead in leads:
                lead.status = 'unsubscribed'
                lead.notes = f"הוסר מהרשימה: {message_content[:100]}"
                lead.updated_at = get_current_local_time()
            
            actions_taken.append(f"עודכנו {len(leads)} לידים")
            
            # 5. עדכון לקוחות
            customers = Customer.query.filter_by(phone_number=phone_number).all()
            for customer in customers:
                customer.is_active = False
                customer.updated_at = get_current_local_time()
            
            actions_taken.append(f"עודכנו {len(customers)} לקוחות")
            
            # שמירת שינויים
            db.session.commit()
            
            logger.info(f"Unsubscribe processed for {phone_number}: {actions_taken}")
            
            return {
                "success": True,
                "phone_number": phone_number,
                "actions_taken": actions_taken,
                "unsubscribe_type": unsubscribe_type,
                "processed_at": get_current_local_time().isoformat()
            }
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error processing unsubscribe: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "phone_number": phone_number
            }
    
    def _generate_unsubscribe_response(self, unsubscribe_type: str, result: Dict) -> str:
        """
        יצירת תגובה מותאמת לבקשת הסרה
        """
        if not result.get("success"):
            return """
            מצטערים, אירעה שגיאה בעיבוד הבקשה.
            אנא פנה אלינו ישירות לטיפול בבקשה.
            
            תודה על הסבלנות! 🙏
            """
        
        base_responses = {
            "stop_messages": """
            מצטערים שהבקשת להפסיק לקבל הודעות מאיתנו. 😔
            
            ✅ הסרנו אותך מכל הרשימות באופן מיידי
            ✅ לא תקבל יותר הודעות SMS מהמערכת שלנו
            ✅ הבקשה התבצעה בהצלחה
            
            אם בעתיד תרצה לחזור ולקבל עדכונים, תמיד תוכל לפנות אלינו.
            
            תודה שהיית חלק מהקהילה שלנו! 🙏
            """,
            
            "unsubscribe_variations": """
            הבנו שאתה מבקש להסיר את מספר הטלפון שלך מרשימת התפוצה.
            
            ✅ המספר הוסר מהמערכת
            ✅ לא תישלחנה עוד הודעות
            ✅ הבקשה התבצעה באופן מיידי
            
            אם זו היתה טעות, תוכל לכתוב לנו בכל עת.
            
            תודה על ההבנה! 🤝
            """,
            
            "angry_unsubscribe": """
            מצטערים מאוד שהפרענו לך עם ההודעות! 😓
            
            ✅ הסרנו אותך מיד מכל הרשימות
            ✅ לא תקבל יותר הודעות מאיתנו
            ✅ למדנו מהמשוב שלך
            
            אנחנו מבינים שזה יכול להיות מעצבן ונעשה הכל כדי לשפר.
            
            תודה על הסבלנות והמשוב! 🙏
            """,
            
            "maybe_unsubscribe": """
            הבנו שאתה מרגיש שאתה מקבל יותר מדי הודעות.
            
            ✅ הפחתנו את תדירות ההודעות
            ✅ תקבל רק הודעות חשובות
            ✅ תוכל לשנות הגדרות בכל עת
            
            אם עדיין תרצה להפסיק לגמרי, כתוב לנו "STOP".
            
            אנחנו רוצים שתרגיש נוח עם השירות שלנו! 😊
            """
        }
        
        return base_responses.get(unsubscribe_type, base_responses["stop_messages"])
    
    def check_if_unsubscribed(self, phone_number: str) -> bool:
        """
        בדיקה אם מספר הוסר מהרשימה
        """
        try:
            # Import models inside the function to avoid circular import
            from models import db, PhoneNumber, CampaignRecipient, Lead, Customer
            
            phone_record = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone_record:
                return False
            
            # בדיקה אם הטלפון לא פעיל
            if not phone_record.is_active:
                return True
            
            # בדיקה אם יש נמענים שהוסרו מהרשימה
            unsubscribed_recipients = CampaignRecipient.query.filter_by(
                phone_number_id=phone_record.id,
                unsubscribed=True
            ).count()
            
            return unsubscribed_recipients > 0
            
        except Exception as e:
            logger.error(f"Error checking unsubscribe status: {str(e)}")
            return False
    
    def get_unsubscribe_stats(self) -> Dict:
        """
        סטטיסטיקות הסרה מהרשימה
        """
        try:
            # Import models inside the function to avoid circular import
            from models import db, PhoneNumber, CampaignRecipient, Lead, Customer
            
            # מספר טלפונים לא פעילים
            inactive_phones = PhoneNumber.query.filter_by(is_active=False).count()
            
            # מספר נמענים שהוסרו מהרשימה
            unsubscribed_recipients = CampaignRecipient.query.filter_by(
                unsubscribed=True
            ).count()
            
            # מספר לידים שהוסרו
            unsubscribed_leads = Lead.query.filter_by(
                status='unsubscribed'
            ).count()
            
            # סיבות הסרה
            unsubscribe_reasons = db.session.query(
                CampaignRecipient.unsubscribe_reason
            ).filter(
                CampaignRecipient.unsubscribed == True
            ).all()
            
            reason_counts = {}
            for (reason,) in unsubscribe_reasons:
                if reason:
                    reason_counts[reason] = reason_counts.get(reason, 0) + 1
            
            return {
                "inactive_phones": inactive_phones,
                "unsubscribed_recipients": unsubscribed_recipients,
                "unsubscribed_leads": unsubscribed_leads,
                "unsubscribe_reasons": reason_counts,
                "total_unsubscribes": inactive_phones + unsubscribed_recipients,
                "timestamp": get_current_local_time().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting unsubscribe stats: {str(e)}")
            return {
                "error": str(e),
                "timestamp": get_current_local_time().isoformat()
            }


# יצירת מופע גלובלי
unsubscribe_handler = UnsubscribeHandler()

def handle_unsubscribe_message(phone_number: str, message_content: str, 
                              analysis: Dict = None) -> Dict:
    """
    פונקציה עטיפה לטיפול בבקשות הסרה
    
    Args:
        phone_number: מספר הטלפון
        message_content: תוכן ההודעה
        analysis: ניתוח ההודעה
        
    Returns:
        Dict: תוצאות הטיפול
    """
    return unsubscribe_handler.handle_unsubscribe_request(
        phone_number, message_content, analysis
    )

def is_phone_unsubscribed(phone_number: str) -> bool:
    """
    בדיקה אם מספר הוסר מהרשימה
    """
    return unsubscribe_handler.check_if_unsubscribed(phone_number)

def get_unsubscribe_statistics() -> Dict:
    """
    קבלת סטטיסטיקות הסרה מהרשימה
    """
    return unsubscribe_handler.get_unsubscribe_stats()