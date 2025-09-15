"""
🚀 שירות LLM משופר עם תמיכה במספר ספקים ובחירת מודלים
==============================================================

שירות מתקדם המשלב את הספקים השונים (DeepSeek, OpenRouter) עם
מערכת בחירת מודלים חכמה ואופטימיזציה מתקדמת.

Features:
- ניתוח הודעות משופר עם מודלים מרובים
- יצירת תגובות מותאמות אישית
- בחירת מודל אוטומטית לפי סוג המשימה
- מעקב ביצועים ועלויות
- אופטימיזציה מתמדת

Created: 2025-08-10
Author: SMS AI Dashboard System
"""

import logging
import json
from typing import Dict, List, Optional, Any
from services.ai_provider_manager import (
    ai_provider_manager, get_ai_response, TaskType, ProviderType
)
from services.enhanced_response_optimizer import optimize_message_response
from trigger_mapping_system import get_enhanced_analysis, get_suggested_response

logger = logging.getLogger(__name__)

class EnhancedLLMService:
    """
    שירות LLM משופר עם תמיכה במספר ספקים
    """
    
    def __init__(self):
        self.ai_manager = ai_provider_manager
        self.analysis_cache = {}
        self.response_cache = {}
        logger.info("Enhanced LLM Service initialized")
    
    def analyze_message(self, message: str, context: Optional[Dict] = None, 
                       model_preferences: Optional[Dict] = None) -> Dict:
        """
        ניתוח הודעה משופר עם מספר ספקים ומודלים
        
        Args:
            message: תוכן ההודעה
            context: הקשר נוסף (שיחות קודמות וכו')
            model_preferences: העדפות למודל (מהירות, איכות, עלות)
            
        Returns:
            Dict: תוצאות ניתוח מפורטות
        """
        try:
            # שלב 1: ניתוח טריגרים מתקדם (מהיר וללא עלות)
            logger.info("Starting enhanced trigger analysis")
            context = context or {}
            trigger_analysis = get_enhanced_analysis(message, context)
            
            # שלב 2: בחירת מודל מתאים לניתוח
            analysis_preferences = model_preferences or {
                "hebrew_support": True,
                "quality": True,
                "speed": False  # איכות על פני מהירות לניתוח
            }
            
            # שלב 3: הכנת prompt מתקדם לניתוח
            analysis_prompt = self._create_analysis_prompt(message, context, trigger_analysis)
            system_prompt = self._create_analysis_system_prompt()
            
            # שלב 4: קריאה ל-AI עם המודל הטוב ביותר
            logger.info("Calling AI for message analysis")
            ai_response = get_ai_response(
                prompt=analysis_prompt,
                task_type=TaskType.MESSAGE_ANALYSIS,
                preferences=analysis_preferences,
                system_prompt=system_prompt
            )
            
            if not ai_response:
                logger.warning("AI analysis failed, using enhanced trigger analysis only")
                return self._create_fallback_analysis(message, trigger_analysis)
            
            # שלב 5: עיבוד ושילוב התוצאות
            analysis_result = self._process_ai_analysis(ai_response, trigger_analysis, message)
            
            # שלב 6: אימות ושיפור התוצאות
            validated_analysis = self._validate_and_enhance_analysis(
                analysis_result, message, trigger_analysis
            )
            
            logger.info(f"Message analysis completed. Business category: {validated_analysis.get('business_category')}")
            return validated_analysis
            
        except Exception as e:
            logger.error(f"Error in enhanced message analysis: {str(e)}")
            trigger_analysis = trigger_analysis if 'trigger_analysis' in locals() else {}
            return self._create_fallback_analysis(message, trigger_analysis)
    
    def generate_response(self, message: str, analysis: Optional[Dict] = None, 
                         context: Optional[Dict] = None, brand_context: Optional[Dict] = None,
                         model_preferences: Optional[Dict] = None) -> Dict:
        """
        יצירת תגובה משופרת עם מודלים מתקדמים
        
        Args:
            message: ההודעה המקורית
            analysis: תוצאות ניתוח ההודעה
            context: הקשר השיחה
            brand_context: הקשר המותג
            model_preferences: העדפות מודל
            
        Returns:
            Dict: תגובה מאופטמת עם מטדטה
        """
        try:
            # שלב 1: הכנת ניתוח אם לא קיים
            if not analysis:
                analysis = self.analyze_message(message, context, model_preferences)
            
            # שלב 2: בחירת מודל לייצור תגובה
            response_preferences = model_preferences or {
                "hebrew_support": True,
                "quality": True,
                "cost_effective": False
            }
            
            # שלב 3: יצירת תגובה בסיסית עם trigger system
            suggested_response_raw = get_suggested_response(
                analysis.get('trigger_analysis', {})
            )
            suggested_response = self._normalize_suggested_response(suggested_response_raw)
            
            # שלב 4: שיפור התגובה עם AI מתקדם
            if suggested_response.get('needs_ai_enhancement', True):
                enhanced_response = self._generate_ai_enhanced_response(
                    message, analysis, context or {}, brand_context or {}, response_preferences
                )
                
                if enhanced_response:
                    suggested_response['content'] = enhanced_response['content']
                    suggested_response['ai_enhanced'] = True
                    suggested_response['model_used'] = enhanced_response.get('model_used')
                    suggested_response['provider'] = enhanced_response.get('provider')
            
            # שלב 5: אופטימיזציה סופית של התגובה
            optimized_response = optimize_message_response(
                message, analysis, suggested_response.get('content', ''), context or {}
            )
            
            # שלב 6: הכנת תוצאה מלאה
            final_response = {
                "response_text": optimized_response.get('optimized_response', suggested_response.get('content', '')),
                "confidence_score": optimized_response.get('quality_score', 0.8),
                "response_type": suggested_response.get('type', 'automated'),
                "strategy_used": optimized_response.get('strategy_used', 'general'),
                "ai_enhanced": suggested_response.get('ai_enhanced', False),
                "model_used": suggested_response.get('model_used'),
                "provider": suggested_response.get('provider'),
                "optimization_applied": optimized_response.get('optimization_applied', False),
                "trigger_analysis": analysis.get('trigger_analysis', {}),
                "business_category": analysis.get('business_category', 'general'),
                "metadata": {
                    "response_length": len(optimized_response.get('optimized_response', '')),
                    "processing_time": None,  # יתווסף אם נדרש
                    "cost_estimate": self._estimate_cost(suggested_response.get('model_used')),
                    "fallback_used": not suggested_response.get('ai_enhanced', False)
                }
            }
            
            logger.info(f"Enhanced response generated. Type: {final_response['response_type']}, AI Enhanced: {final_response['ai_enhanced']}")
            return final_response
            
        except Exception as e:
            logger.error(f"Error in enhanced response generation: {str(e)}")
            return self._create_fallback_response(message, analysis)
    
    def _create_analysis_prompt(self, message: str, context: Dict, 
                               trigger_analysis: Dict) -> str:
        """יצירת prompt מתקדם לניתוח הודעות"""
        
        context_info = ""
        if context and context.get('previous_messages'):
            previous_msgs = context['previous_messages'][:3]
            if previous_msgs:
                context_lines = []
                for msg in previous_msgs:
                    if isinstance(msg, dict):
                        direction = "👤 לקוח" if msg.get('direction') == 'inbound' else "🤖 מערכת"
                        content = msg.get('content', '')
                        if content:
                            context_lines.append(f"{direction}: {content}")
                
                if context_lines:
                    context_info = f"""
היסטוריית שיחה (האחרונה ראשונה):
{chr(10).join(context_lines)}

היסטוריה זו עוזרת להבין את הקשר ההודעה הנוכחית.
"""
        
        trigger_context = f"""
ניתוח טריגרים מתקדם (כבר בוצע):
- קטגוריה עסקית: {trigger_analysis.get('business_category', 'לא זוהה')}
- רמת כוונה: {trigger_analysis.get('intent_level', 'לא זוהה')}
- דחיפות: {trigger_analysis.get('urgency', 'לא זוהה')}
- מצב רגשי: {trigger_analysis.get('emotional_state', 'לא זוהה')}
- שלב החלטה: {trigger_analysis.get('decision_stage', 'לא זוהה')}
- ציון ביטחון: {trigger_analysis.get('confidence_score', 0.0)}
- טריגרים ספציפיים: {', '.join(trigger_analysis.get('specific_triggers', []))}

השתמש בניתוח זה לשיפור הדיוק שלך.
"""
        
        return f"""
נתח את ההודעה הבאה עם ההקשר והניתוח הטריגרים המתקדם:

{context_info}

{trigger_context}

ההודעה לניתוח: "{message}"

ספק ניתוח עם השדות הבאים:
- sentiment: (positive, negative, neutral, mixed) - קח בחשבון את זרימת השיחה
- primary_intent: (question, complaint, inquiry, feedback, request, response, follow_up וכו')
- secondary_intent: (כוונה נוספת אם יש, או null)
- category: (support, sales, billing, technical, personal, general וכו')
- topics: (מערך נושאים ספציפיים שמוזכרים בהודעה)
- entities: (מערך ישויות שמות ספציפיות כמו מוצרים, שירותים, תאריכים וכו')
- is_urgent: (true או false על בסיס סמני דחיפות והקשר השיחה)
- priority_level: (סולם 1-5, כאשר 5 זה עדיפות גבוהה ביותר - קח בחשבון היסטוריית שיחה)
- suggested_response_type: (automated, template, personal_follow_up) - על בסיס מורכבות והקשר
- tone: (formal, casual, angry, satisfied, confused וכו')
- language: (שפה מזוהה של ההודעה - השתמש 'he' לעברית)
- summary: (סיכום קצר 1-2 משפטים כולל הקשר שיחה אם רלוונטי)
- conversation_stage: (first_contact, follow_up, ongoing, closing, complaint_escalation)
- business_category: סווג הודעה זו לאחת מהקטגוריות הבאות, תוך תשומת לב קפדנית לקריטריונים:

  1. "real_estate" - הקצה קטגוריה זו כאשר ההודעה מזכירה את הנושאים הבאים:
     - הביטוי "נדלן בכפר" או "נדל\"ן בכפר"
     - נכסים בגליל או בגליל המערבי
     - בתים, דירות (דירה, דירות), קרקע, מגרשים למכירה או השכרה (להשכרה, למכירה)
     - אזכור מקומות ספציפיים כמו עכו, נהריה וכו'
     - השקעות נדלן, קנייה או מכירה של נדלן
     - סוכני נדלן, צפיות בנכסים, שוק הנדלן
     - נכסים כפריים, דיור כפרי
     - מחירי קרקע, הערכות נכסים, ערכי בתים
     - נכסי השכרה, השכרה לנופש
     - שירותי ייעוץ נדלן
     - מיסוי או תקנות נכסים
     - כל שאלה על דירות, בתים או נכסים בכל מקום

  2. "web_development" - הקצה קטגוריה זו כאשר ההודעה מזכירה את הנושאים הבאים:
     - השם "BDNHOST" או שירותי אירוח אתרים
     - פיתוח אתרים, עיצוב אתרים, תכנות
     - שמות דומיין, DNS, תחזוקת אתרים
     - פיתוח תוכנה, אפליקציות סלולר
     - מערכות AI, צ'אט בוטים, למידת מכונה
     - ניתוח נתונים, אלגוריתמים, אוטומציה
     - ראייה ממוחשבת, זיהוי תמונה או קול
     - תוכנה מותאמת אישית, אפליקציות אינטרנט
     - פתרונות ענן, APIs, יישומים טכניים
     - SEO, שיווק דיגיטלי לאתרים

  3. "education" - הקצה קטגוריה זו כאשר ההודעה מזכירה את הנושאים הבאים:
     - תוכניות הדרכה, קורסים, סדנאות
     - הדרכות, תוכן חינוכי
     - למידה, פיתוח כישורים, פיתוח מקצועי
     - הדרכת AI, חינוך טכנולוגיה
     - הרצאות, שיעורים, עבודות קורס
     - קורסים מקוונים, הסמכות מקצועיות
     - סדנאות טכניות, חומרי למידה
     - תמחור קורסים, לוחות זמנים של שיעורים
     - ייעוץ חינוכי, חונכות
     - רישום לקורסים, מסלולי למידה

  4. "general" - הקצה זאת רק אם ההודעה בהחלט לא יכולה להיות מסווגת לאף אחת מהקטגוריות למעלה.

{context_info}

ההודעה לניתוח: "{message}"

נתח בעומק, תוך התחשבות בתוכן עברי ואנגלי, אבל השב רק עם אובייקט JSON תקף המכיל את כל השדות האלה.
ודא שסיווג business_category שלך מדויק על בסיס הקריטריונים הספציפיים למעלה, והוא אחד מ: "real_estate", "web_development", "education", או "general".
שים לב מיוחד למונחים בעברית שעשויים להצביע על הקטגוריה העסקית.
זכור, הסיווג הזה חשוב מאוד לניתוב נכון של ההודעות.
אם ההודעה מכילה מספר מחוונים של קטגוריות, בחר את הבולט ביותר.
תמיד החזר את הניתוח שלך כ-JSON תקף וניתן לפיענוח.
"""
    
    def _normalize_suggested_response(self, response_raw) -> Dict:
        """תקינה של תגובה מוצעת לפורמט dict עקבי"""
        if isinstance(response_raw, dict):
            # אם זה כבר dict, נוודא שיש לו את כל השדות הדרושים
            content = response_raw.get('content') or response_raw.get('template') or response_raw.get('text', '')
            return {
                'content': content,
                'type': response_raw.get('type', 'template' if content else 'automated'),
                'needs_ai_enhancement': response_raw.get('needs_ai_enhancement', True),
                'ai_enhanced': response_raw.get('ai_enhanced', False),
                'model_used': response_raw.get('model_used'),
                'provider': response_raw.get('provider')
            }
        elif isinstance(response_raw, str) and response_raw.strip():
            # אם זה string, נעטוף אותו ב-dict
            return {
                'content': response_raw,
                'type': 'template',
                'needs_ai_enhancement': True,
                'ai_enhanced': False,
                'model_used': None,
                'provider': None
            }
        else:
            # אם זה None או ריק, נחזיר dict ריק עם defaults
            return {
                'content': '',
                'type': 'automated',
                'needs_ai_enhancement': True,
                'ai_enhanced': False,
                'model_used': None,
                'provider': None
            }
    
    def _create_analysis_system_prompt(self) -> str:
        """יצירת system prompt לניתוח"""
        return """אתה מנתח הודעות SMS מתקדם לעסקים ישראליים.
המטרה שלך היא לספק ניתוח מדויק ומפורט של הודעות לקוחים.

כישורים מיוחדים:
- זיהוי עברית ואנגלית
- הבנת הקשר תרבותי ישראלי
- זיהוי כוונות עסקיות
- ניתוח רגשות ודחיפות
- סיווג לפי תחומים עסקיים

תמיד החזר JSON תקף בלבד, ללא הסברים נוספים."""
    
    def _generate_ai_enhanced_response(self, message: str, analysis: Dict,
                                     context: Dict, brand_context: Dict,
                                     preferences: Dict) -> Optional[Dict]:
        """יצירת תגובה משופרת עם AI"""
        
        try:
            # הכנת prompt לייצור תגובה
            response_prompt = self._create_response_prompt(
                message, analysis, context, brand_context
            )
            system_prompt = self._create_response_system_prompt(analysis.get('business_category', 'general'))
            
            # קריאה ל-AI
            ai_response = get_ai_response(
                prompt=response_prompt,
                task_type=TaskType.RESPONSE_GENERATION,
                preferences=preferences,
                system_prompt=system_prompt
            )
            
            if ai_response and ai_response.get('content'):
                return {
                    'content': ai_response['content'],
                    'model_used': ai_response.get('model_used'),
                    'provider': ai_response.get('provider'),
                    'response_time': ai_response.get('response_time')
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error in AI enhanced response generation: {str(e)}")
            return None
    
    def _create_response_prompt(self, message: str, analysis: Dict,
                               context: Dict, brand_context: Dict) -> str:
        """יצירת prompt לייצור תגובה"""
        
        business_category = analysis.get('business_category', 'general')
        sentiment = analysis.get('sentiment', 'neutral')
        urgency = analysis.get('urgency', 'normal')
        
        # הקשר המותג
        brand_info = ""
        if brand_context:
            brand_info = f"""
מידע על המותג:
- שם: {brand_context.get('name', 'לא זמין')}
- תחום: {brand_context.get('category', business_category)}
- תיאור: {brand_context.get('description', 'לא זמין')}
- טון תקשורת: {brand_context.get('tone', 'מקצועי')}
"""
        
        # הקשר שיחה
        conversation_context = ""
        if context and context.get('previous_messages'):
            conversation_context = "זה חלק משיחה מתמשכת. התאם התגובה להקשר."
        
        return f"""
צור תגובה מקצועית ומותאמת אישית להודעת הלקוח הבאה:

הודעת הלקוח: "{message}"

ניתוח ההודעה:
- רגש: {sentiment}
- קטגוריה עסקית: {business_category}
- דחיפות: {urgency}
- כוונה עיקרית: {analysis.get('primary_intent', 'לא זוהה')}

{brand_info}

{conversation_context}

הנחיות לתגובה:
1. השב בעברית (אלא אם הלקוח כתב באנגלית)
2. התאם את הטון לרגש הלקוח
3. ספק מידע מועיל ורלוונטי לתחום העסקי
4. הוסף קריאה לפעולה מתאימה
5. שמור על אורך של 100-200 מילים
6. היה מקצועי אך חם וידידותי

אם הקטגוריה העסקית היא:
- real_estate: דגש על הניסיון באזור הגליל והמומחיות בנדלן
- web_development: דגש על יכולות טכניות ופתרונות AI
- education: דגש על הניסיון בהדרכה והתאמה אישית

החזר רק את התגובה, ללא הסברים נוספים.
"""
    
    def _create_response_system_prompt(self, business_category: str = 'general') -> str:
        """יצירת system prompt לייצור תגובות"""
        
        category_context = {
            'real_estate': "אתה נציג של 'נדלן בכפר' - מתמחה בנדלן באזור הגליל המערבי",
            'web_development': "אתה נציג של 'BDNHOST' - מתמחה בפיתוח אתרים ופתרונות AI",
            'education': "אתה נציג של 'הדרכות BDNHOST' - מתמחה בהדרכות טכנולוגיה",
            'general': "אתה נציג שירותי לקוחות מקצועי"
        }
        
        context = category_context.get(business_category, category_context['general'])
        
        return f"""{context}.

המטרה שלך היא לספק שירות לקוחות מעולה באמצעות:
- תגובות מהירות ומקצועיות
- הבנה עמוקה של צרכי הלקוח
- מתן מידע מועיל ורלוונטי
- יצירת חוויה חיובית

תמיד היה מנומס, מועיל ומקצועי."""
    
    def _process_ai_analysis(self, ai_response: Dict, trigger_analysis: Dict, 
                           message: str) -> Dict:
        """עיבוד ושילוב תוצאות הניתוח"""
        
        try:
            # ניסיון לחלץ JSON מהתגובה
            content = ai_response.get('content', '')
            json_str = content.strip()
            
            # ניקוי markdown אם יש
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
            
            # פיענוח JSON
            ai_analysis = json.loads(json_str)
            
            # שילוב עם ניתוח הטריגרים
            combined_analysis = {
                # מהדיוק הגבוה של הטריגרים
                'trigger_analysis': trigger_analysis,
                'enhanced_confidence': trigger_analysis.get('confidence_score', 0.0),
                
                # מה-AI המתקדם
                'sentiment': ai_analysis.get('sentiment', 'neutral'),
                'intent': ai_analysis.get('primary_intent', 'general_inquiry'),
                'secondary_intent': ai_analysis.get('secondary_intent'),
                'category': ai_analysis.get('category', 'general'),
                'topics': ai_analysis.get('topics', []),
                'entities': ai_analysis.get('entities', []),
                'is_urgent': ai_analysis.get('is_urgent', False),
                'priority_level': ai_analysis.get('priority_level', 3),
                'tone': ai_analysis.get('tone', 'neutral'),
                'language': ai_analysis.get('language', 'he'),
                'summary': ai_analysis.get('summary', message[:100] + '...'),
                'conversation_stage': ai_analysis.get('conversation_stage', 'first_contact'),
                'response_type': ai_analysis.get('suggested_response_type', 'automated'),
                
                # קטגוריה עסקית - עדיפות לטריגרים אם ביטחון גבוה
                'business_category': self._determine_business_category(
                    ai_analysis, trigger_analysis
                ),
                
                # מטדטה
                'ai_provider': ai_response.get('provider'),
                'model_used': ai_response.get('model_used'),
                'response_time': ai_response.get('response_time')
            }
            
            return combined_analysis
            
        except Exception as e:
            logger.error(f"Error processing AI analysis: {str(e)}")
            return self._create_fallback_analysis(message, trigger_analysis)
    
    def _determine_business_category(self, ai_analysis: Dict, 
                                   trigger_analysis: Dict) -> str:
        """קביעת קטגוריה עסקית מדויקת"""
        
        trigger_category = trigger_analysis.get('business_category', 'general')
        trigger_confidence = trigger_analysis.get('confidence_score', 0.0)
        ai_category = ai_analysis.get('business_category', 'general')
        
        # אם ביטחון הטריגרים גבוה, העדף אותם
        if trigger_confidence > 0.7:
            logger.info(f"Using trigger analysis category: {trigger_category} (confidence: {trigger_confidence})")
            return trigger_category
        
        # אחרת, העדף AI אם הוא לא general
        if ai_category != 'general':
            logger.info(f"Using AI analysis category: {ai_category}")
            return ai_category
        
        # fallback לטריגרים
        logger.info(f"Using trigger analysis as fallback: {trigger_category}")
        return trigger_category
    
    def _validate_and_enhance_analysis(self, analysis: Dict, message: str,
                                     trigger_analysis: Dict) -> Dict:
        """אימות ושיפור תוצאות הניתוח"""
        
        # וידוא שדות חיוניים
        required_fields = {
            'sentiment': 'neutral',
            'intent': 'general_inquiry',
            'category': 'general',
            'is_urgent': False,
            'priority_level': 3,
            'language': 'he' if any('\u0590' <= c <= '\u05FF' for c in message) else 'en',
            'business_category': 'general',
            'summary': message[:100] + '...' if len(message) > 100 else message
        }
        
        for field, default_value in required_fields.items():
            if field not in analysis or analysis[field] is None:
                analysis[field] = default_value
        
        # תיקון סוגי נתונים
        if not isinstance(analysis.get('topics'), list):
            analysis['topics'] = []
        
        if not isinstance(analysis.get('entities'), list):
            analysis['entities'] = []
        
        # וידוא קטגוריה עסקית תקינה
        valid_categories = ['real_estate', 'web_development', 'education', 'general']
        if analysis.get('business_category') not in valid_categories:
            analysis['business_category'] = 'general'
        
        # וידוא רמת עדיפות
        try:
            priority = int(analysis.get('priority_level', 3))
            analysis['priority_level'] = max(1, min(5, priority))
        except (ValueError, TypeError):
            analysis['priority_level'] = 3
        
        return analysis
    
    def _create_fallback_analysis(self, message: str, trigger_analysis: Dict) -> Dict:
        """יצירת ניתוח fallback בעת כשל"""
        
        is_hebrew = any('\u0590' <= c <= '\u05FF' for c in message)
        
        return {
            'sentiment': 'neutral',
            'intent': 'general_inquiry',
            'category': 'general',
            'is_urgent': False,
            'priority_level': 3,
            'language': 'he' if is_hebrew else 'en',
            'topics': [],
            'entities': [],
            'summary': message[:100] + '...' if len(message) > 100 else message,
            'business_category': trigger_analysis.get('business_category', 'general'),
            'tone': 'neutral',
            'conversation_stage': 'first_contact',
            'response_type': 'automated',
            'trigger_analysis': trigger_analysis,
            'enhanced_confidence': trigger_analysis.get('confidence_score', 0.5),
            'fallback_used': True
        }
    
    def _create_fallback_response(self, message: str, analysis: Dict) -> Dict:
        """יצירת תגובה fallback בעת כשל"""
        
        business_category = analysis.get('business_category', 'general') if analysis else 'general'
        
        fallback_responses = {
            'real_estate': "שלום! תודה על פנייתך לגבי נדלן. אשמח לעזור לך. אוכל לחזור אליך בהקדם עם פרטים נוספים. 📞",
            'web_development': "שלום! תודה על פנייתך לגבי פתרונות טכנולוגיים. נשמח לעזור לך עם פיתוח אתרים ופתרונות AI. נחזור אליך בהקדם! 💻",
            'education': "שלום! תודה על עניינך בהדרכות שלנו. נשמח לספק לך פרטים על הקורסים והסדנאות הזמינות. נחזור אליך בהקדם! 📚",
            'general': "שלום! תודה על פנייתך. קיבלנו את הודעתך ונחזור אליך בהקדם. 😊"
        }
        
        return {
            "response_text": fallback_responses.get(business_category, fallback_responses['general']),
            "confidence_score": 0.6,
            "response_type": "automated_fallback",
            "strategy_used": "fallback",
            "ai_enhanced": False,
            "model_used": None,
            "provider": None,
            "optimization_applied": False,
            "business_category": business_category,
            "metadata": {
                "fallback_used": True,
                "response_length": len(fallback_responses.get(business_category, fallback_responses['general'])),
                "cost_estimate": 0.0
            }
        }
    
    def _estimate_cost(self, model_id: str) -> float:
        """הערכת עלות בהתבסס על מודל"""
        if not model_id:
            return 0.0
        
        if model_id in self.ai_manager.model_catalog:
            model_config = self.ai_manager.model_catalog[model_id]
            # הערכה גסה - 100 טוקנים ממוצע לתגובה
            return model_config.cost_per_1k_tokens * 0.1
        
        return 0.001  # הערכה ברירת מחדל
    
    def get_available_models(self) -> List[Dict]:
        """קבלת מודלים זמינים לממשק המשתמש"""
        return self.ai_manager.get_available_models()
    
    def get_performance_stats(self) -> Dict:
        """קבלת סטטיסטיקות ביצועים"""
        return self.ai_manager.get_performance_report()
    
    def set_preferred_model(self, task_type: str, model_id: str):
        """הגדרת מודל מועדף למשימה"""
        # TODO: יישום שמירת העדפות משתמש
        logger.info(f"Preferred model for {task_type} set to {model_id}")


# יצירת מופע גלובלי
enhanced_llm_service = EnhancedLLMService()