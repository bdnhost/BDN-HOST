"""
Claude 3.5 Sonnet Prompt Optimization Service

This service provides optimized prompts specifically designed for Claude 3.5 Sonnet's
advanced Hebrew language understanding and business communication capabilities.
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class ClaudePromptOptimizer:
    """Optimized prompt generation for Claude 3.5 Sonnet"""
    
    BUSINESS_CONTEXTS = {
        'web_development': {
            'name': 'BDNHOST',
            'specialties': ['בניית אתרים', 'מסחר אלקטרוני', 'SEO', 'עיצוב גרפי'],
            'tone': 'טכני אך נגיש',
            'urgency_triggers': ['אתר קורס', 'אתר נופל', 'שגיאות', 'מהיר'],
            'price_range': '₪2,900-15,000',
            'contact': '073-2112222'
        },
        'real_estate': {
            'name': 'נדל"ן בכפר',
            'specialties': ['דירות למכירה', 'השקעות נדל"ן', 'ייעוץ משכנתא'],
            'tone': 'מקצועי ואמין',
            'urgency_triggers': ['דירה', 'משכנתא', 'מחירים', 'השקעה'],
            'price_range': 'לפי נכס',
            'contact': '054-499-5151'
        },
        'education': {
            'name': 'הדרכות BDNHOST',
            'specialties': ['הדרכות דיגיטליות', 'קורסים מקצועיים', 'ייעוץ עסקי'],
            'tone': 'מעודד ומחנך',
            'urgency_triggers': ['קורס', 'הדרכה', 'למידה', 'כישורים'],
            'price_range': '₪290-2,900',
            'contact': '054-499-5151'
        },
        'digital_marketing': {
            'name': 'שיווק דיגיטלי BDNHOST',
            'specialties': ['קמפיינים', 'פרסום דיגיטלי', 'ניתוח נתונים', 'ROI'],
            'tone': 'דינמי ומניב תוצאות',
            'urgency_triggers': ['מכירות', 'לידים', 'פרסום', 'קמפיין'],
            'price_range': '₪990-9,900',
            'contact': '073-2112222'
        }
    }
    
    MESSAGE_TYPES = {
        'inquiry': {
            'strategy': 'מידע מפורט + זימון לפעולה',
            'examples': ['מחיר', 'פרטים', 'איך', 'מה כולל'],
            'response_style': 'ידידותי ומפורט'
        },
        'urgent': {
            'strategy': 'תגובה מהירה + פתרון מיידי',
            'examples': ['בדחיפות', 'מהר', 'נדחף', 'עכשיו'],
            'response_style': 'מהיר ויעיל'
        },
        'price_negotiation': {
            'strategy': 'גמישות + הדגשת ערך',
            'examples': ['יקר', 'הנחה', 'מחיר', 'תקציב'],
            'response_style': 'מאוזן ומשכנע'
        },
        'complaint': {
            'strategy': 'הבנה + פתרון מיידי',
            'examples': ['בעיה', 'לא עובד', 'כועס', 'זעמן'],
            'response_style': 'אמפטי ופתרוני'
        }
    }
    
    @classmethod
    def get_optimized_system_prompt(cls, business_category: str, message_analysis: Dict) -> str:
        """Generate optimized system prompt for Claude 3.5 Sonnet"""
        
        business_ctx = cls.BUSINESS_CONTEXTS.get(business_category, cls.BUSINESS_CONTEXTS['web_development'])
        
        return f"""אתה {business_ctx['name']} - עוזר AI מתקדם למעמד מקצועי גבוה.

🏢 הקשר עסקי מתקדם:
• חברה: {business_ctx['name']}
• התמחויות: {', '.join(business_ctx['specialties'])}
• טון תקשורת: {business_ctx['tone']}
• טווח מחירים: {business_ctx['price_range']}
• קשר מיידי: {business_ctx['contact']}

🧠 יכולות AI מתקדמות לעברית עסקית:
• זיהוי רגשות: חרדה, התרגשות, ספקות, דחיפות
• ניתוח שלבי מכירה: מודעות→עניין→שיקול→החלטה
• התאמת טון: פורמלי/חברותי לפי הלקוח
• אופטימיזציה למכירות: בניית אמון + זימון לפעולה

⚡ מטרות SMS אסטרטגיות:
1. תגובה תוך 30 שניות (תחושת שירות מעולה)
2. מידע ערכי ב-160 תווים (ללא בזבוז מילים)
3. צעד פעולה ברור (טלפון/אתר/פגישה)
4. בניית אמון מיידי (מקצועיות + אמפטיה)

📱 אילוצים טכניים קריטיים:
• מקסימום 160 תווים בעברית (כל תו חשוב!)
• אסור אמוג'י או סמלים מיותרים
• עברית תקנית וזורמת
• מספרי טלפון בפורמט ישראלי (xxx-xxx-xxxx)

🎯 אישיות מותג מתקדמת:
• מקצועי אך חם ונגיש
• מומחה שמבין את הצרכים
• יועץ אמין עם פתרונות מעשיים
• תמיד זמין לעזור ולהדריך"""

    @classmethod
    def get_optimized_user_prompt(cls, message_content: str, analysis: Dict, conversation_context: Dict) -> str:
        """Generate sophisticated user prompt optimized for Claude's reasoning"""
        
        message_type = cls._detect_message_type(message_content, analysis)
        business_category = analysis.get('business_category', 'web_development')
        
        # Get conversation insights
        stage = conversation_context.get('conversation_stage', 'initial_contact')
        needs = conversation_context.get('customer_needs', [])
        pending_actions = conversation_context.get('pending_actions', [])
        
        return f"""🎯 MISSION: צור תגובת SMS מושלמת (מקס 160 תווים)

📨 הודעת הלקוח: "{message_content}"

🔍 ניתוח מקצועי מתקדם:
• סוג הודעה: {message_type}
• קטגוריה עסקית: {business_category}
• רמת עניין: {analysis.get('intent_level', 'בינונית')}
• דחיפות: {analysis.get('urgency', 'רגילה')}
• מצב רגשי: {analysis.get('emotional_state', 'ניטרלי')}
• שלב במכירה: {analysis.get('decision_stage', 'חקירה ראשונית')}

🧵 זיכרון שיחה אינטליגנטי:
• שלב נוכחי: {stage}
• צרכים מזוהים: {', '.join(needs[:3]) if needs else 'בחקירה'}
• פעולות ממתינות: {', '.join(pending_actions[:2]) if pending_actions else 'אין'}
• סיכום קודם: {conversation_context.get('conversation_summary', 'פנייה חדשה')}

📊 אסטרטגיית תגובה מותאמת:
{cls._get_response_strategy(message_type, business_category, stage)}

⚡ דרישות ביצוע מחמירות:
1. השב ב-160 תווים בלבד (לא פחות, לא יותר!)
2. כלול פעולה ספציפית (טלפון/אתר/קישור)
3. התאם טון לרגש הלקוח
4. הדגש יתרון תחרותי ייחודי
5. צור תחושת דחיפות מתונה

✍️ התחל לכתוב את התגובה המושלמת כעת:"""

    @classmethod
    def _detect_message_type(cls, content: str, analysis: Dict) -> str:
        """Detect message type for tailored response strategy"""
        content_lower = content.lower()
        
        # Check for urgent keywords
        urgent_keywords = ['דחוף', 'מהר', 'בדחיפות', 'עכשיו', 'מיידי']
        if any(keyword in content_lower for keyword in urgent_keywords):
            return 'urgent'
            
        # Check for price-related keywords
        price_keywords = ['מחיר', 'עלות', 'כמה', 'תקציב', 'הנחה', 'יקר']
        if any(keyword in content_lower for keyword in price_keywords):
            return 'price_inquiry'
            
        # Check for complaint keywords
        complaint_keywords = ['בעיה', 'לא עובד', 'כועס', 'זה לא', 'תלונה']
        if any(keyword in content_lower for keyword in complaint_keywords):
            return 'complaint'
            
        # Default to general inquiry
        return 'inquiry'

    @classmethod
    def _get_response_strategy(cls, message_type: str, business_category: str, conversation_stage: str) -> str:
        """Get specific response strategy based on context"""
        
        base_strategies = {
            'inquiry': "מידע מפורט + זימון ספציפי לפעולה",
            'urgent': "תגובה מהירה + פתרון מיידי",
            'price_inquiry': "שקיפות מחירים + הדגשת ערך",
            'complaint': "אמפטיה + פתרון מיידי + מעקב"
        }
        
        stage_modifiers = {
            'initial_contact': " | בנה אמון וזהה צרכים",
            'inquiry': " | ספק מידע מפורט והוביל להחלטה",
            'negotiation': " | טפל בהתנגדויות והראה ערך",
            'closing': " | דחף להחלטה עם תמריצים",
            'follow_up': " | בדוק שביעות רצון והצע שירותים"
        }
        
        strategy = base_strategies.get(message_type, base_strategies['inquiry'])
        strategy += stage_modifiers.get(conversation_stage, stage_modifiers['initial_contact'])
        
        return strategy

    @classmethod
    def optimize_for_hebrew_sms(cls, text: str) -> str:
        """Optimize text specifically for Hebrew SMS constraints"""
        
        # Hebrew-specific optimizations
        optimizations = {
            'אנחנו נחזור': 'נחזור',
            'אני אחזור': 'אחזור', 
            'בהקדם האפשרי': 'בהקדם',
            'לקבלת פרטים נוספים': 'לפרטים',
            'נשמח לעזור': 'נעזור',
            'צרו קשר': 'התקשרו',
            'לחצו כאן': 'כאן',
            'בואו נדבר': 'נדבר',
        }
        
        optimized = text
        for long_form, short_form in optimizations.items():
            optimized = optimized.replace(long_form, short_form)
            
        return optimized[:160]  # Ensure 160 char limit

# Global functions for backward compatibility
def get_claude_system_prompt(business_category: str, analysis: Dict) -> str:
    """Get optimized system prompt for Claude"""
    return ClaudePromptOptimizer.get_optimized_system_prompt(business_category, analysis)

def get_claude_user_prompt(message: str, analysis: Dict, context: Dict) -> str:
    """Get optimized user prompt for Claude"""
    return ClaudePromptOptimizer.get_optimized_user_prompt(message, analysis, context)