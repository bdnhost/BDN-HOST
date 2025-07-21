"""
📋 מערכת מיפוי טריגרים מתקדמת לשיפור דיוק התגובות האוטומטיות
=================================================================

המערכת מספקת מיפוי מפורט של מילות מפתח, תבניות הודעות וטריגרים
לשיפור הדיוק בזיהוי כוונת הלקוח ויצירת תגובות מותאמות.

Created: 2025-01-17
Author: SMS AI Dashboard System
"""

import re
import json
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class TriggerMappingSystem:
    """
    מערכת מיפוי טריגרים מתקדמת לשיפור דיוק התגובות
    """
    
    def __init__(self):
        self.trigger_maps = self._initialize_trigger_maps()
        self.context_patterns = self._initialize_context_patterns()
        self.response_templates = self._initialize_response_templates()
        
    def _initialize_trigger_maps(self) -> Dict:
        """
        מיפוי מפורט של טריגרים לכל תחום עסקי
        """
        return {
            "unsubscribe": {
                "high_intent": {
                    "stop_messages": [
                        "stop", "STOP", "עצור", "הפסק", "לא רוצה עוד",
                        "הסר אותי", "הסר מהרשימה", "לא מעוניין עוד",
                        "אל תשלח לי יותר", "מבטל", "לא רוצה הודעות",
                        "הסר מהמערכת", "לא רוצה SMS", "בטל מנוי",
                        "אל תפריע לי", "לא רוצה עוד הודעות"
                    ],
                    "unsubscribe_variations": [
                        "unsubscribe", "UNSUBSCRIBE", "בטל מנוי",
                        "לא רוצה להיות ברשימה", "מספיק",
                        "תמחק אותי", "לא רוצה יותר",
                        "הסר מהרשימות", "לא מעוניין בעוד הודעות"
                    ],
                    "angry_unsubscribe": [
                        "די כבר", "מה הקטע", "למה אתם מציקים",
                        "לא רוצה עוד ספאם", "זה מעצבן",
                        "בס עם ההודעות", "די להציק"
                    ]
                },
                "medium_intent": {
                    "maybe_unsubscribe": [
                        "אולי כדאי להסיר", "לא בטוח שאני רוצה",
                        "מתחיל להציק", "יותר מדי הודעות",
                        "אתם שולחים הרבה", "קצת יותר מדי"
                    ]
                }
            },
            "real_estate": {
                "high_intent": {
                    "purchase": [
                        "רוצה לקנות", "מעוניין לקנות", "לקנות דירה", "לקנות בית",
                        "להשקיע בנדלן", "רוצה להשקיע", "בוחן קניה", "מחפש לקנות",
                        "באמת אשמח לקנות", "איך קונים", "מה צריך לקנות"
                    ],
                    "sale": [
                        "רוצה למכור", "מעוניין למכור", "למכור דירה", "למכור בית",
                        "רוצה להפוך דירה", "בוחן מכירה", "מה שווה הדירה",
                        "הערכת שווי", "שמאי", "מחיר מכירה"
                    ],
                    "rent": [
                        "רוצה לשכור", "מעוניין לשכור", "דירה להשכרה",
                        "בוחן שכירות", "מחפש דירה", "דירה חופשית",
                        "מתי פנויה", "שכר דירה", "דמי שכירות"
                    ],
                    "rental_property": [
                        "רוצה להשכיר", "מעוניין להשכיר", "להשכיר דירה",
                        "לשים דירה להשכרה", "איך משכירים", "מחיר השכרה"
                    ]
                },
                "medium_intent": {
                    "inquiry": [
                        "מה המצב בשוק", "איך השוק", "מחירים", "מה קורה בנדלן",
                        "שווה להשקיע", "מה האופציות", "רוצה לבדוק", "מה יש",
                        "מה המחירים", "איזור טוב", "מה מומלץ"
                    ],
                    "information": [
                        "מה זה עולה", "כמה זה עולה", "מה המחיר", "מה זה יעלה",
                        "מה הקטע", "איך זה עובד", "מה התהליך", "מה צריך",
                        "איך מתחילים", "מה הכי חשוב", "מה לשים לב"
                    ]
                },
                "low_intent": {
                    "general": [
                        "מה נשמע", "מה המצב", "היי", "שלום", "תודה",
                        "בסדר", "נהדר", "מעניין", "אוקיי", "טוב"
                    ]
                },
                "locations": [
                    "גליל", "גליל מערבי", "עכו", "נהריה", "שלומי", "מעלות",
                    "כפר", "יישוב", "מושב", "קיבוץ", "חוף", "הר", "עמק"
                ]
            },
            
            "web_development": {
                "high_intent": {
                    "website_build": [
                        "רוצה אתר", "מעוניין באתר", "לבנות אתר", "אתר חדש",
                        "צריך אתר", "פיתוח אתר", "עיצוב אתר", "אתר מקצועי",
                        "איך בונים אתר", "מה זה עולה אתר", "אתר לעסק"
                    ],
                    "ai_development": [
                        "בינה מלאכותית", "AI", "צ'אט בוט", "chatbot", "אוטומציה",
                        "מערכת אוטומטית", "בוט", "מערכת חכמה", "AI לעסק",
                        "אוטומטיקה", "מכונת לימוד"
                    ],
                    "mobile_app": [
                        "אפליקציה", "אפליקציה לטלפון", "אפליקציה לנייד",
                        "Android", "iOS", "אפליקציה מובילה", "פיתוח אפליקציה"
                    ]
                },
                "medium_intent": {
                    "hosting": [
                        "אירוח", "hosting", "שרת", "דומיין", "domain",
                        "SSL", "אבטחת אתר", "גיבוי", "backup"
                    ],
                    "maintenance": [
                        "תחזוקה", "עדכון", "שיפור", "בעיה באתר", "תיקון",
                        "אתר לא עובד", "בעיות", "אתר איטי", "מהירות"
                    ]
                },
                "low_intent": {
                    "general": [
                        "מה אתם עושים", "מה השירותים", "מה הקטע",
                        "מה זה BDNHOST", "מי אתם", "מה זה כולל"
                    ]
                }
            },
            
            "education": {
                "high_intent": {
                    "private_lessons": [
                        "הדרכה פרטית", "שיעור פרטי", "מורה פרטי",
                        "הדרכה אישית", "שיעורים פרטיים", "אחד על אחד",
                        "רוצה ללמוד", "מעוניין ללמוד", "הדרכה בבית"
                    ],
                    "courses": [
                        "קורס", "סדנה", "workshop", "קורס מתקדם",
                        "קורס למתחילים", "קורס מקצועי", "הכשרה",
                        "הכשרה מקצועית", "לימודים"
                    ],
                    "technical_training": [
                        "הדרכה טכנית", "תכנות", "programming", "קוד",
                        "פיתוח", "אוטומציה", "בינה מלאכותית",
                        "AI", "מכונות", "אלגוריתמים"
                    ]
                },
                "medium_intent": {
                    "schedule": [
                        "מתי", "איזה זמן", "איך בונים לוח זמנים",
                        "איך הזמנים", "מה השעות", "מתי פנוי",
                        "מתי אפשר", "מתי מתחילים"
                    ],
                    "pricing": [
                        "מה זה עולה", "כמה זה עולה", "מה המחיר",
                        "מה זה יעלה", "מחיר הדרכה", "עלות"
                    ]
                },
                "low_intent": {
                    "general": [
                        "מה אתם מלמדים", "מה השירותים", "מה הקטע",
                        "איך זה עובד", "מה כלול", "מה מקבלים"
                    ]
                }
            },
            
            "digital_marketing": {
                "high_intent": {
                    "seo_services": [
                        "SEO", "אופטימיזציה", "מנועי חיפוש", "גוגל", "דירוג באתר",
                        "לעלות בגוגל", "לשפר דירוג", "אינדוקס", "מילות מפתח",
                        "קידום אורגני", "תיקון SEO", "אופטימיזציה טכנית"
                    ],
                    "social_media": [
                        "ניהול רשתות", "פייסבוק", "אינסטגרם", "פוסטים", "תוכן",
                        "רשתות חברתיות", "תדמית דיגיטלית", "נוכחות דיגיטלית",
                        "פוסטים שבועיים", "ניהול עמודים", "תוכן שיווקי"
                    ],
                    "content_creation": [
                        "יצירת תוכן", "כתיבת תוכן", "בלוג", "מאמרים", "כתיבה",
                        "תוכן שיווקי", "טקסטים", "כתיבת פוסטים", "תוכן דיגיטלי",
                        "פיתוח תוכן", "כתיבה מקצועית", "עריכה"
                    ],
                    "website_maintenance": [
                        "תחזוקת אתר", "ניהול אתר", "עדכון אתר", "בדיקת אתר",
                        "מהירות אתר", "אבטחת אתר", "גיבוי אתר", "עדכוני תוכנה",
                        "תיקון באגים", "אופטימיזציה", "ביצועי אתר"
                    ],
                    "advertising": [
                        "פרסום", "קמפיין", "באנר", "פרסום דיגיטלי", "מודעות",
                        "פרסום בפורטל", "קמפיין שיווקי", "פרסום ממוקד",
                        "יצירת באנר", "עיצוב מודעות", "מיקום פרסומי"
                    ]
                },
                "medium_intent": {
                    "analytics": [
                        "דוחות", "נתונים", "אנליטיקס", "מעקב", "ביצועים",
                        "סטטיסטיקות", "ניתוח נתונים", "מדידה", "ROI",
                        "תוצאות", "מטריקות", "דוח חודשי"
                    ],
                    "consultation": [
                        "ייעוץ", "התייעצות", "הכוונה", "אסטרטגיה", "תכנון",
                        "מה מומלץ", "איך לשפר", "מה לעשות", "איך מתחילים",
                        "מה הצעד הבא", "ייעוץ דיגיטלי"
                    ]
                },
                "low_intent": {
                    "general": [
                        "מה זה שיווק דיגיטלי", "מה אתם עושים", "איך זה עובד",
                        "מה השירותים", "מה כלול", "מה מקבלים", "מה הקטע",
                        "איך אתם עובדים", "מה הסוד"
                    ]
                }
            }
        }
    
    def _initialize_context_patterns(self) -> Dict:
        """
        דפוסי הקשר להעמקת הבנת הכוונה
        """
        return {
            "urgency_indicators": {
                "high": [
                    "דחוף", "מהיר", "בדחיפות", "מיד", "היום", "בהקדם",
                    "עכשיו", "כרגע", "לא יכול לחכות", "צריך עכשיו"
                ],
                "medium": [
                    "בקרוב", "בימים הקרובים", "השבוע", "בשבוע הבא",
                    "חודש הזה", "עד סוף החודש", "בחודש הבא"
                ],
                "low": [
                    "לא דחוף", "בעתיד", "מתישהו", "אולי", "רק בודק",
                    "מתעניין", "מתאים", "בהזדמנות"
                ]
            },
            
            "emotional_state": {
                "frustrated": [
                    "זה לא עובד", "בעיות", "כעס", "מתעצבן", "מתוסכל",
                    "לא מבין", "מה הבעיה", "למה לא", "איך אפשר",
                    "זה מעצבן", "זה קשה"
                ],
                "excited": [
                    "נהדר", "מעולה", "מדהים", "חלום", "בדיוק מה שחיפשתי",
                    "מושלם", "אהבתי", "זה מה שרציתי", "בדיוק"
                ],
                "skeptical": [
                    "זה נשמע טוב מדי", "אני לא בטוח", "מה הקטע",
                    "איך זה עובד", "זה חינם", "יש איזה חתך", "מה החבילה",
                    "מה המחיר האמיתי"
                ]
            },
            
            "decision_stage": {
                "early_research": [
                    "מה הקטע", "איך זה עובד", "מה השירותים", "מה כלול",
                    "רק מתעניין", "בודק אפשרויות", "מה יש", "מה האופציות"
                ],
                "comparison": [
                    "מה יותר טוב", "מה ההבדל", "מה מומלץ", "מה הכי טוב",
                    "איך בוחרים", "מה לעשות", "מה מתאים", "מה שווה"
                ],
                "ready_to_buy": [
                    "רוצה להתחיל", "מתי מתחילים", "בוא נתחיל",
                    "איך מתחילים", "מה הצעד הבא", "מה צריך עכשיו",
                    "בוא נתקדם", "מוכן להתחיל"
                ]
            }
        }
    
    def _initialize_response_templates(self) -> Dict:
        """
        תבניות תגובה מותאמות לכל טריגר
        """
        return {
            "unsubscribe": {
                "high_intent": {
                    "stop_messages": """
                    מצטערים שהבקשת להפסיק לקבל הודעות מאיתנו. 😔
                    
                    הסרנו אותך מכל הרשימות שלנו באופן מיידי.
                    לא תקבל יותר הודעות SMS מהמערכת שלנו.
                    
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
                    
                    הסרנו אותך מיד מכל הרשימות.
                    לא תקבל יותר הודעות מאיתנו.
                    
                    אנחנו מבינים שזה יכול להיות מעצבן ונעשה הכל כדי לשפר.
                    
                    תודה על הסבלנות והמשוב! 🙏
                    """
                },
                "medium_intent": {
                    "maybe_unsubscribe": """
                    הבנו שאתה מרגיש שאתה מקבל יותר מדי הודעות.
                    
                    יש לנו כמה אפשרויות:
                    📱 להפחית את תדירות ההודעות
                    🎯 לקבל רק הודעות חשובות
                    🛑 להפסיק לגמרי
                    
                    מה תעדיף? כתב לנו בחזרה ואנחנו נתאים בשבילך.
                    
                    אנחנו רוצים שתרגיש נוח עם השירות שלנו! 😊
                    """
                }
            },
            "real_estate": {
                "high_intent": {
                    "purchase": """
                    שלום! 🏡 נהדר לשמוע שאתה מעוניין לקנות נכס!
                    
                    אני כאן לעזור לך למצוא את הנכס המושלם באזור הגליל המערבי.
                    
                    כדי לתת לך את השירות הטוב ביותר, אשמח לדעת:
                    📍 איזה אזור מעניין אותך?
                    🏠 איזה סוג נכס? (דירה/בית/קרקע)
                    💰 מה התקציב שלך?
                    
                    אוכל להכין עבורך הצעת מחיר מפורטת עם כל הפרטים הרלוונטיים.
                    
                    📞 נדל"ן בכפר - המומחים שלך לנכסים בגליל
                    """,
                    
                    "rent": """
                    שלום! 🏠 מעולה, יש לנו מבחר נכסים להשכרה באזור!
                    
                    כדי למצוא לך את הדירה המושלמת:
                    📍 איזה אזור מעניין אותך?
                    🔢 כמה חדרים?
                    💰 מה התקציב החודשי שלך?
                    📅 מתי אתה צריך לעבור?
                    
                    אכין עבורך רשימה מותאמת של הדירות הזמינות.
                    
                    📞 נדל"ן בכפר - הכתובת שלך לשכירות בגליל
                    """
                }
            },
            
            "web_development": {
                "high_intent": {
                    "website_build": """
                    שלום! 💻 נהדר לשמוע שאתה מעוניין באתר!
                    
                    ב-BDNHOST אנחנו מתמחים בפיתוח אתרים מקצועיים עם בינה מלאכותית.
                    
                    כדי להכין עבורך הצעה מדויקת:
                    🏢 איזה סוג עסק?
                    🎯 מה המטרה של האתר?
                    📱 צריך גם אפליקציה?
                    🤖 מעוניין בפתרונות AI?
                    
                    אוכל להכין עבורך הצעת מחיר מפורטת עם כל הפתרונות הטכנולוגיים החדישים.
                    
                    💻 BDNHOST - הכתובת שלך לפתרונות AI מתקדמים
                    """
                }
            },
            
            "education": {
                "high_intent": {
                    "private_lessons": """
                    שלום! 📚 אהבתי לשמוע שאתה מעוניין בהדרכה!
                    
                    אנחנו מספקים הדרכות מקצועיות בתחומי הטכנולוgia והבינה המלאכותית.
                    
                    כדי להתאים לך את ההדרכה המושלמת:
                    🎯 באיזה תחום מעוניין? (תכנות/AI/אוטומציה)
                    📊 מה רמת הידע שלך?
                    📅 מתי נוח לך להתחיל?
                    🏠 מעדיף אונליין או פרונטלי?
                    
                    אכין עבורך תוכנית לימודים מותאמת אישית.
                    
                    📖 ההדרכות שלנו - למידה מקצועית ומתקדמת
                    """
                }
            }
        }
    
    def analyze_message_triggers(self, message: str, context: Dict = None) -> Dict:
        """
        ניתוח מתקדם של טריגרים בהודעה
        
        Args:
            message: תוכן הההודעה
            context: הקשר נוסף (הודעות קודמות וכו')
            
        Returns:
            Dict: תוצאות ניתוח מפורטות
        """
        message_lower = message.lower()
        
        # זיהוי קטגוריה עסקית
        business_category = self._detect_business_category(message_lower)
        
        # זיהוי רמת כוונה
        intent_level = self._detect_intent_level(message_lower, business_category)
        
        # זיהוי דחיפות
        urgency = self._detect_urgency(message_lower)
        
        # זיהוי מצב רגשי
        emotional_state = self._detect_emotional_state(message_lower)
        
        # זיהוי שלב החלטה
        decision_stage = self._detect_decision_stage(message_lower)
        
        # זיהוי טריגרים ספציפיים
        specific_triggers = self._detect_specific_triggers(message_lower, business_category)
        
        return {
            "business_category": business_category,
            "intent_level": intent_level,
            "urgency": urgency,
            "emotional_state": emotional_state,
            "decision_stage": decision_stage,
            "specific_triggers": specific_triggers,
            "confidence_score": self._calculate_confidence(message_lower, business_category),
            "suggested_response_template": self._get_suggested_template(
                business_category, intent_level, specific_triggers
            )
        }
    
    def _detect_business_category(self, message: str) -> str:
        """זיהוי קטגוריה עסקית מבוססת על מילות מפתח"""
        category_scores = {}
        
        for category, triggers in self.trigger_maps.items():
            score = 0
            for level, trigger_dict in triggers.items():
                if level == "locations":
                    for location in trigger_dict:
                        if location in message:
                            score += 5
                else:
                    for trigger_type, trigger_list in trigger_dict.items():
                        for trigger in trigger_list:
                            if trigger in message:
                                # ציון יותר גבוה לטריגרים של כוונה גבוהה
                                if level == "high_intent":
                                    score += 10
                                elif level == "medium_intent":
                                    score += 5
                                else:
                                    score += 2
            
            category_scores[category] = score
        
        # החזרת הקטגוריה עם הציון הגבוה ביותר
        return max(category_scores, key=category_scores.get) if max(category_scores.values()) > 0 else "general"
    
    def _detect_intent_level(self, message: str, business_category: str) -> str:
        """זיהוי רמת כוונה"""
        if business_category not in self.trigger_maps:
            return "low"
        
        category_triggers = self.trigger_maps[business_category]
        
        # בדיקת כוונה גבוהה
        if "high_intent" in category_triggers:
            for trigger_type, triggers in category_triggers["high_intent"].items():
                for trigger in triggers:
                    if trigger in message:
                        return "high"
        
        # בדיקת כוונה בינונית
        if "medium_intent" in category_triggers:
            for trigger_type, triggers in category_triggers["medium_intent"].items():
                for trigger in triggers:
                    if trigger in message:
                        return "medium"
        
        return "low"
    
    def _detect_urgency(self, message: str) -> str:
        """זיהוי דחיפות"""
        urgency_patterns = self.context_patterns["urgency_indicators"]
        
        for level, indicators in urgency_patterns.items():
            for indicator in indicators:
                if indicator in message:
                    return level
        
        return "low"
    
    def _detect_emotional_state(self, message: str) -> str:
        """זיהוי מצב רגשי"""
        emotional_patterns = self.context_patterns["emotional_state"]
        
        for state, indicators in emotional_patterns.items():
            for indicator in indicators:
                if indicator in message:
                    return state
        
        return "neutral"
    
    def _detect_decision_stage(self, message: str) -> str:
        """זיהוי שלב החלטה"""
        decision_patterns = self.context_patterns["decision_stage"]
        
        for stage, indicators in decision_patterns.items():
            for indicator in indicators:
                if indicator in message:
                    return stage
        
        return "early_research"
    
    def _detect_specific_triggers(self, message: str, business_category: str) -> List[str]:
        """זיהוי טריגרים ספציפיים"""
        triggers = []
        
        if business_category in self.trigger_maps:
            category_triggers = self.trigger_maps[business_category]
            
            for level, trigger_dict in category_triggers.items():
                if level == "locations":
                    for location in trigger_dict:
                        if location in message:
                            triggers.append(f"location_{location}")
                else:
                    for trigger_type, trigger_list in trigger_dict.items():
                        for trigger in trigger_list:
                            if trigger in message:
                                triggers.append(f"{level}_{trigger_type}_{trigger}")
        
        return triggers
    
    def _calculate_confidence(self, message: str, business_category: str) -> float:
        """חישוב רמת ביטחון בסיווג"""
        if business_category == "general":
            return 0.3
        
        # חישוב מבוסס על מספר הטריגרים שנמצאו
        trigger_count = len(self._detect_specific_triggers(message, business_category))
        
        if trigger_count >= 3:
            return 0.9
        elif trigger_count >= 2:
            return 0.7
        elif trigger_count >= 1:
            return 0.5
        else:
            return 0.3
    
    def _get_suggested_template(self, business_category: str, intent_level: str, 
                               specific_triggers: List[str]) -> Optional[str]:
        """קבלת תבנית תגובה מוצעת"""
        templates = self.response_templates.get(business_category, {})
        
        if intent_level in templates:
            level_templates = templates[intent_level]
            
            # חיפוש תבנית מתאימה בהתבסס על הטריגרים
            for trigger in specific_triggers:
                trigger_parts = trigger.split('_')
                if len(trigger_parts) >= 3:
                    trigger_type = trigger_parts[1]
                    if trigger_type in level_templates:
                        return level_templates[trigger_type]
        
        return None


# יצירת מופע גלובלי
trigger_system = TriggerMappingSystem()

def get_enhanced_analysis(message: str, context: Dict = None) -> Dict:
    """
    פונקציה עטיפה לניתוח משופר
    
    Args:
        message: תוכן ההודעה
        context: הקשר נוסף
        
    Returns:
        Dict: תוצאות ניתוח מפורטות
    """
    return trigger_system.analyze_message_triggers(message, context)

def get_suggested_response(analysis: Dict) -> Optional[str]:
    """
    קבלת תגובה מוצעת בהתבסס על ניתוח
    
    Args:
        analysis: תוצאות ניתוח
        
    Returns:
        Optional[str]: תגובה מוצעת או None
    """
    return analysis.get("suggested_response_template")