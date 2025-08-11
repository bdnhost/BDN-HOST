"""
🧠 שירות זיכרון שיחה משופר
=============================

שירות מתקדם לניהול זיכרון השיחה, מעקב אחר הקשר ומניעת חזרה על תגובות.
מטרה: שיפור איכות התגובות האוטומטיות על ידי שמירת הקשר השיחה.

Features:
- ניתוח והבנת הקשר השיחה
- מעקב אחר בקשות לקוח ופעולות ממתינות
- זיהוי חזרה על שאלות וטיפול חכם
- סיכום דינמי של השיחה
- זיהוי שלב השיחה הנוכחי

Created: 2025-08-11
Author: SMS AI Dashboard System
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from models import Thread, Message, db
from services.enhanced_llm_service import EnhancedLLMService
from services.ai_provider_manager import get_ai_response, TaskType

logger = logging.getLogger(__name__)

class ConversationMemoryService:
    """
    שירות זיכרון שיחה משופר
    """
    
    def __init__(self):
        self.llm_service = EnhancedLLMService()
        logger.info("Conversation Memory Service initialized")
    
    def update_conversation_context(self, thread_id: int, new_message: str, 
                                  analysis: Dict, direction: str = 'inbound') -> Dict:
        """
        עדכון הקשר השיחה עם הודעה חדשה
        
        Args:
            thread_id: מזהה השיחה
            new_message: תוכן ההודעה החדשה
            analysis: ניתוח ההודעה
            direction: כיוון ההודעה (inbound/outbound)
            
        Returns:
            Dict: הקשר השיחה המעודכן
        """
        try:
            thread = Thread.query.get(thread_id)
            if not thread:
                logger.error(f"Thread {thread_id} not found")
                return {}
            
            # שלב 1: קבלת הקשר נוכחי
            current_context = self._get_current_context(thread)
            
            # שלב 2: ניתוח השינוי בהקשר עם ההודעה החדשה
            context_update = self._analyze_context_update(
                new_message, analysis, current_context, direction
            )
            
            # שלב 3: עדכון הקשר השיחה
            updated_context = self._merge_context_updates(current_context, context_update)
            
            # שלב 4: זיהוי פעולות ממתינות ובקשות חוזרות
            updated_context = self._track_pending_actions(
                updated_context, new_message, analysis, direction
            )
            
            # שלב 5: עדכון שלב השיחה
            updated_context['conversation_stage'] = self._determine_conversation_stage(
                updated_context, new_message, analysis
            )
            
            # שלב 6: יצירת סיכום משודרג
            updated_context['conversation_summary'] = self._generate_conversation_summary(
                thread_id, updated_context
            )
            
            # שלב 7: שמירה במסד הנתונים
            self._save_context_to_thread(thread, updated_context)
            
            logger.info(f"Updated conversation context for thread {thread_id}. Stage: {updated_context.get('conversation_stage')}")
            return updated_context
            
        except Exception as e:
            logger.error(f"Error updating conversation context: {str(e)}")
            return {}
    
    def get_smart_context_for_response(self, thread_id: int, current_message: str) -> Dict:
        """
        קבלת הקשר חכם לייצור תגובה
        
        Args:
            thread_id: מזהה השיחה
            current_message: ההודעה הנוכחית
            
        Returns:
            Dict: הקשר מותאם לייצור תגובה
        """
        try:
            thread = Thread.query.get(thread_id)
            if not thread:
                return {}
            
            context = self._get_current_context(thread)
            
            # הוספת מידע על היסטוריית תגובות
            context['response_guidelines'] = self._generate_response_guidelines(
                context, current_message
            )
            
            # זיהוי אם זו חזרה על שאלה
            context['is_repeated_question'] = self._detect_repeated_question(
                thread_id, current_message
            )
            
            # הכנת קונטקסט ספציפי לתגובה
            context['suggested_response_strategy'] = self._suggest_response_strategy(
                context, current_message
            )
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting smart context: {str(e)}")
            return {}
    
    def _get_current_context(self, thread: Thread) -> Dict:
        """קבלת הקשר נוכחי של השיחה"""
        try:
            context = {
                'conversation_summary': thread.conversation_summary or '',
                'conversation_stage': thread.conversation_stage or 'initial_contact',
                'customer_needs': thread.customer_needs or [],
                'pending_actions': thread.pending_actions or [],
                'previous_requests': thread.previous_requests or [],
                'conversation_context': thread.conversation_context or {},
                'response_history': thread.response_history or []
            }
            
            # הוספת מידע על הודעות אחרונות
            recent_messages = Message.query.filter_by(
                thread_id=thread.id
            ).order_by(Message.sent_at.desc()).limit(10).all()
            
            context['recent_messages'] = [
                {
                    'content': msg.content,
                    'direction': msg.direction,
                    'sent_at': msg.sent_at.isoformat(),
                    'intent': msg.intent,
                    'business_category': msg.business_category
                } for msg in recent_messages
            ]
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting current context: {str(e)}")
            return {}
    
    def _analyze_context_update(self, message: str, analysis: Dict, 
                              current_context: Dict, direction: str) -> Dict:
        """ניתוח איך ההודעה החדשה משנה את הקשר השיחה"""
        try:
            # אם זו הודעה יצאת, לא צריך לנתח שינוי הקשר
            if direction == 'outbound':
                return {'last_response_sent': message}
            
            update = {}
            
            # זיהוי צרכים חדשים של הלקוח
            if analysis.get('intent') in ['inquiry', 'question', 'request']:
                update['new_customer_needs'] = self._extract_customer_needs(message, analysis)
            
            # זיהוי בקשות ספציפיות
            if any(keyword in message.lower() for keyword in ['סילבוס', 'מחיר', 'פגישה', 'תאריך']):
                update['new_specific_requests'] = self._extract_specific_requests(message, analysis)
            
            # זיהוי שינוי ברגש או טון
            if analysis.get('sentiment') != current_context.get('last_sentiment'):
                update['sentiment_change'] = {
                    'from': current_context.get('last_sentiment'),
                    'to': analysis.get('sentiment'),
                    'message': message
                }
            
            update['last_sentiment'] = analysis.get('sentiment')
            update['last_intent'] = analysis.get('intent')
            update['last_business_category'] = analysis.get('business_category')
            
            return update
            
        except Exception as e:
            logger.error(f"Error analyzing context update: {str(e)}")
            return {}
    
    def _merge_context_updates(self, current_context: Dict, update: Dict) -> Dict:
        """מיזוג עדכוני הקשר עם הקשר נוכחי"""
        try:
            merged = current_context.copy()
            
            # עדכון צרכים חדשים
            if 'new_customer_needs' in update:
                existing_needs = merged.get('customer_needs', [])
                new_needs = update['new_customer_needs']
                
                # הוספת צרכים חדשים בלבד
                for need in new_needs:
                    if need not in existing_needs:
                        existing_needs.append(need)
                
                merged['customer_needs'] = existing_needs
            
            # עדכון בקשות ספציפיות
            if 'new_specific_requests' in update:
                existing_requests = merged.get('previous_requests', [])
                new_requests = update['new_specific_requests']
                
                for request in new_requests:
                    request['timestamp'] = datetime.now().isoformat()
                    existing_requests.append(request)
                
                merged['previous_requests'] = existing_requests
            
            # עדכון שינויי רגש
            if 'sentiment_change' in update:
                changes = merged.get('sentiment_changes', [])
                changes.append(update['sentiment_change'])
                merged['sentiment_changes'] = changes[-5:]  # שמור רק 5 שינויים אחרונים
            
            # עדכון מטדטה
            for key in ['last_sentiment', 'last_intent', 'last_business_category', 'last_response_sent']:
                if key in update:
                    merged[key] = update[key]
            
            return merged
            
        except Exception as e:
            logger.error(f"Error merging context updates: {str(e)}")
            return current_context
    
    def _track_pending_actions(self, context: Dict, message: str, 
                             analysis: Dict, direction: str) -> Dict:
        """מעקב אחר פעולות ממתינות ובקשות חוזרות"""
        try:
            if direction == 'outbound':
                return context
            
            pending_actions = context.get('pending_actions', [])
            
            # זיהוי בקשות אקטיביות
            message_lower = message.lower()
            
            # בקשת סילבוס
            if any(word in message_lower for word in ['סילבוס', 'תוכנית', 'תכנים']):
                action = {
                    'type': 'send_syllabus',
                    'course': self._extract_course_name(message, analysis),
                    'requested_at': datetime.now().isoformat(),
                    'urgency': 'high' if 'מיידי' in message_lower else 'normal'
                }
                
                # בדיקה אם כבר נתבקש
                if not any(a.get('type') == 'send_syllabus' for a in pending_actions):
                    pending_actions.append(action)
                else:
                    # עדכון רמת דחיפות אם זו בקשה חוזרת
                    for a in pending_actions:
                        if a.get('type') == 'send_syllabus':
                            a['urgency'] = 'high'
                            a['repeated_requests'] = a.get('repeated_requests', 0) + 1
            
            # בקשת הצעת מחיר
            if any(word in message_lower for word in ['מחיר', 'עלות', 'כמה', 'הצעה']):
                action = {
                    'type': 'send_quote',
                    'service': analysis.get('business_category', 'general'),
                    'requested_at': datetime.now().isoformat(),
                    'urgency': 'high' if any(word in message_lower for word in ['דחוף', 'מיידי']) else 'normal'
                }
                
                if not any(a.get('type') == 'send_quote' for a in pending_actions):
                    pending_actions.append(action)
            
            # בקשת פגישה או יעוץ
            if any(word in message_lower for word in ['פגישה', 'יעוץ', 'שיחה', 'נפגש']):
                action = {
                    'type': 'schedule_meeting',
                    'preferred_time': self._extract_time_preference(message),
                    'requested_at': datetime.now().isoformat()
                }
                
                if not any(a.get('type') == 'schedule_meeting' for a in pending_actions):
                    pending_actions.append(action)
            
            context['pending_actions'] = pending_actions
            return context
            
        except Exception as e:
            logger.error(f"Error tracking pending actions: {str(e)}")
            return context
    
    def _determine_conversation_stage(self, context: Dict, message: str, analysis: Dict) -> str:
        """קביעת שלב השיחה הנוכחי"""
        try:
            current_stage = context.get('conversation_stage', 'initial_contact')
            intent = analysis.get('intent', '')
            message_lower = message.lower()
            
            # שלב התקשרות ראשונית
            if current_stage == 'initial_contact':
                if intent in ['inquiry', 'question']:
                    return 'inquiry'
                return 'initial_contact'
            
            # שלב בירור
            elif current_stage == 'inquiry':
                if any(word in message_lower for word in ['מחיר', 'עלות', 'הצעה']):
                    return 'negotiation'
                elif any(word in message_lower for word in ['פגישה', 'נפגש', 'קבע']):
                    return 'closing'
                return 'inquiry'
            
            # שלב משא ומתן
            elif current_stage == 'negotiation':
                if any(word in message_lower for word in ['מתאים', 'בסדר', 'כן', 'אישור']):
                    return 'closing'
                elif any(word in message_lower for word in ['יקר', 'הנחה', 'פחות']):
                    return 'negotiation'
                return 'negotiation'
            
            # שלב סגירה
            elif current_stage == 'closing':
                if any(word in message_lower for word in ['תודה', 'נתחיל', 'בוא נתקדם']):
                    return 'follow_up'
                return 'closing'
            
            return current_stage
            
        except Exception as e:
            logger.error(f"Error determining conversation stage: {str(e)}")
            return 'initial_contact'
    
    def _generate_conversation_summary(self, thread_id: int, context: Dict) -> str:
        """יצירת סיכום משודרג של השיחה"""
        try:
            # קבלת הודעות אחרונות
            recent_messages = Message.query.filter_by(
                thread_id=thread_id
            ).order_by(Message.sent_at.desc()).limit(8).all()
            
            if not recent_messages:
                return "שיחה חדשה - עדיין לא התחילה."
            
            # הכנת prompt לסיכום
            messages_text = "\n".join([
                f"{'לקוח' if msg.direction == 'inbound' else 'מערכת'}: {msg.content}"
                for msg in reversed(recent_messages)
            ])
            
            customer_needs = context.get('customer_needs', [])
            pending_actions = context.get('pending_actions', [])
            conversation_stage = context.get('conversation_stage', 'initial_contact')
            
            prompt = f"""
            צור סיכום קצר ומדויק של השיחה הבאה:
            
            הודעות השיחה:
            {messages_text}
            
            צרכים מזוהים: {', '.join(customer_needs) if customer_needs else 'לא זוהו עדיין'}
            פעולות ממתינות: {', '.join([a.get('type', '') for a in pending_actions]) if pending_actions else 'אין'}
            שלב השיחה: {conversation_stage}
            
            סכם בקצרה (עד 150 תווים) מה קרה בשיחה ומה הלקוח רוצה.
            """
            
            # קריאה ל-AI לסיכום
            ai_response = get_ai_response(
                prompt=prompt,
                task_type=TaskType.TEXT_GENERATION,
                preferences={'hebrew_support': True, 'quality': True}
            )
            
            if ai_response and ai_response.get('content'):
                summary = ai_response['content'].strip()
                return summary[:150]  # הגבלת אורך
            
            # סיכום fallback
            stage_text = {
                'initial_contact': 'התקשרות ראשונית',
                'inquiry': 'בירור צרכים',
                'negotiation': 'משא ומתן',
                'closing': 'סגירת עסקה',
                'follow_up': 'מעקב'
            }.get(conversation_stage, 'שיחה פעילה')
            
            return f"{stage_text}. צרכים: {', '.join(customer_needs[:2]) if customer_needs else 'לא ברורים עדיין'}"
            
        except Exception as e:
            logger.error(f"Error generating conversation summary: {str(e)}")
            return "שיחה פעילה"
    
    def _save_context_to_thread(self, thread: Thread, context: Dict):
        """שמירת הקשר השיחה במסד הנתונים"""
        try:
            thread.conversation_summary = context.get('conversation_summary', '')
            thread.conversation_stage = context.get('conversation_stage', 'initial_contact')
            thread.customer_needs = context.get('customer_needs', [])
            thread.pending_actions = context.get('pending_actions', [])
            thread.previous_requests = context.get('previous_requests', [])
            thread.conversation_context = context.get('conversation_context', {})
            thread.response_history = context.get('response_history', [])
            thread.updated_at = datetime.utcnow()
            
            db.session.commit()
            logger.info(f"Conversation context saved for thread {thread.id}")
            
        except Exception as e:
            logger.error(f"Error saving context to thread: {str(e)}")
            try:
                db.session.rollback()
            except:
                pass
    
    def _extract_customer_needs(self, message: str, analysis: Dict) -> List[str]:
        """חילוץ צרכים של הלקוח מההודעה"""
        needs = []
        message_lower = message.lower()
        
        # זיהוי צרכים בהתבסס על מילות מפתח
        if any(word in message_lower for word in ['ai', 'בינה מלאכותית', 'אוטומציה']):
            needs.append('AI ואוטומציה')
        
        if any(word in message_lower for word in ['אתר', 'website', 'אינטרנט']):
            needs.append('פיתוח אתרים')
        
        if any(word in message_lower for word in ['הדרכה', 'קורס', 'למידה', 'הכשרה']):
            needs.append('הדרכות וקורסים')
        
        if any(word in message_lower for word in ['נדלן', 'דירה', 'בית', 'נכס']):
            needs.append('נדלן')
        
        if any(word in message_lower for word in ['שיווק', 'פרסום', 'מכירות']):
            needs.append('שיווק דיגיטלי')
        
        return needs
    
    def _extract_specific_requests(self, message: str, analysis: Dict) -> List[Dict]:
        """חילוץ בקשות ספציפיות מההודעה"""
        requests = []
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['סילבוס', 'תוכנית', 'תכנים']):
            requests.append({
                'type': 'syllabus',
                'course': self._extract_course_name(message, analysis),
                'urgency': 'high' if 'מיידי' in message_lower else 'normal'
            })
        
        if any(word in message_lower for word in ['מחיר', 'עלות', 'כמה']):
            requests.append({
                'type': 'price_quote',
                'service': analysis.get('business_category', 'general')
            })
        
        return requests
    
    def _extract_course_name(self, message: str, analysis: Dict) -> str:
        """חילוץ שם הקורס מההודעה"""
        message_lower = message.lower()
        
        if 'ai' in message_lower or 'בינה מלאכותית' in message_lower:
            return 'AI לעסקים'
        elif 'אתר' in message_lower:
            return 'פיתוח אתרים'
        elif 'שיווק' in message_lower:
            return 'שיווק דיגיטלי'
        
        return analysis.get('business_category', 'כללי')
    
    def _extract_time_preference(self, message: str) -> Optional[str]:
        """חילוץ העדפת זמן מההודעה"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['היום', 'מיידי', 'עכשיו']):
            return 'urgent'
        elif any(word in message_lower for word in ['מחר', 'завтра']):
            return 'tomorrow'
        elif any(word in message_lower for word in ['השבוע', 'השבוע הקרוב']):
            return 'this_week'
        
        return None
    
    def _generate_response_guidelines(self, context: Dict, message: str) -> Dict:
        """יצירת הנחיות לתגובה על בסיס ההקשר"""
        guidelines = {
            'avoid_repetition': [],
            'address_pending_actions': [],
            'tone_suggestions': [],
            'content_focus': []
        }
        
        # הימנעות מחזרה על תגובות
        response_history = context.get('response_history', [])
        if response_history:
            guidelines['avoid_repetition'] = [
                "אל תחזור על התגובות שכבר נשלחו",
                "התמקד במידע חדש ומועיל"
            ]
        
        # טיפול בפעולות ממתינות
        pending_actions = context.get('pending_actions', [])
        for action in pending_actions:
            if action.get('type') == 'send_syllabus':
                guidelines['address_pending_actions'].append(
                    f"הלקוח חיכה לסילבוס {action.get('course', '')} - פעל להשגתו"
                )
            elif action.get('type') == 'send_quote':
                guidelines['address_pending_actions'].append(
                    "הלקוח חיכה להצעת מחיר - ספק מידע קונקרטי"
                )
        
        # המלצות טון
        stage = context.get('conversation_stage', 'initial_contact')
        if stage == 'negotiation':
            guidelines['tone_suggestions'].append("טון עסקי ומקצועי")
        elif stage == 'closing':
            guidelines['tone_suggestions'].append("טון מעודד ותומך")
        
        return guidelines
    
    def _detect_repeated_question(self, thread_id: int, current_message: str) -> bool:
        """זיהוי אם זו שאלה חוזרת"""
        try:
            # חיפוש הודעות דומות בהיסטוריה
            recent_messages = Message.query.filter_by(
                thread_id=thread_id,
                direction='inbound'
            ).order_by(Message.sent_at.desc()).limit(5).all()
            
            current_lower = current_message.lower().strip()
            
            for msg in recent_messages:
                msg_lower = msg.content.lower().strip()
                
                # בדיקת דמיון בתוכן
                if len(current_lower) > 5 and len(msg_lower) > 5:
                    # חישוב דמיון פשוט
                    common_words = set(current_lower.split()) & set(msg_lower.split())
                    if len(common_words) >= 2:
                        similarity = len(common_words) / max(len(current_lower.split()), len(msg_lower.split()))
                        if similarity > 0.6:
                            return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting repeated question: {str(e)}")
            return False
    
    def _suggest_response_strategy(self, context: Dict, message: str) -> Dict:
        """הצעת אסטרטגיית תגובה מותאמת"""
        strategy = {
            'type': 'standard',
            'focus': 'general',
            'special_instructions': []
        }
        
        # אם זו שאלה חוזרת
        if context.get('is_repeated_question'):
            strategy['type'] = 'escalated'
            strategy['special_instructions'].append(
                "לקוח שואל שוב - ספק תגובה מפורטת ומעמיקה יותר"
            )
        
        # אם יש פעולות ממתינות דחופות
        pending_actions = context.get('pending_actions', [])
        urgent_actions = [a for a in pending_actions if a.get('urgency') == 'high']
        if urgent_actions:
            strategy['type'] = 'action_focused'
            strategy['focus'] = 'immediate_action'
            strategy['special_instructions'].append(
                "יש פעולות דחופות ממתינות - התמקד בביצוען"
            )
        
        # התאמה לשלב השיחה
        stage = context.get('conversation_stage', 'initial_contact')
        if stage == 'negotiation':
            strategy['focus'] = 'value_proposition'
        elif stage == 'closing':
            strategy['focus'] = 'next_steps'
        
        return strategy

# יצירת instance גלובלי
conversation_memory_service = ConversationMemoryService()