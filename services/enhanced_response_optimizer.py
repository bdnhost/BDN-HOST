"""
🚀 מערכת אופטימיזציה מתקדמת לתגובות אוטומטיות
=================================================

מערכת המשלבת את כל הרכיבים הקיימים עם הניתוח המתקדם החדש
ליצירת תגובות מדויקות ומותאמות אישית לכל לקוח.

Created: 2025-01-17
Author: SMS AI Dashboard System
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from trigger_mapping_system import get_enhanced_analysis, get_suggested_response

logger = logging.getLogger(__name__)

class EnhancedResponseOptimizer:
    """
    מערכת אופטימיזציה מתקדמת לתגובות אוטומטיות
    """
    
    def __init__(self):
        self.optimization_rules = self._initialize_optimization_rules()
        self.quality_metrics = self._initialize_quality_metrics()
        
    def _initialize_optimization_rules(self) -> Dict:
        """
        כללי אופטימיזציה לתגובות
        """
        return {
            "response_length": {
                "min": 50,
                "max": 500,
                "optimal": 200
            },
            "personalization": {
                "use_name": True,
                "match_tone": True,
                "reflect_urgency": True
            },
            "business_rules": {
                "real_estate": {
                    "include_location": True,
                    "mention_expertise": True,
                    "add_cta": True
                },
                "web_development": {
                    "highlight_tech": True,
                    "mention_ai": True,
                    "add_portfolio": True
                },
                "education": {
                    "emphasize_experience": True,
                    "mention_customization": True,
                    "add_schedule": True
                }
            }
        }
    
    def _initialize_quality_metrics(self) -> Dict:
        """
        מדדי איכות לתגובות
        """
        return {
            "relevance": {"weight": 0.3, "threshold": 0.7},
            "tone_match": {"weight": 0.2, "threshold": 0.6},
            "completeness": {"weight": 0.25, "threshold": 0.8},
            "clarity": {"weight": 0.15, "threshold": 0.7},
            "actionability": {"weight": 0.1, "threshold": 0.6}
        }
    
    def optimize_response(self, message_content: str, analysis: Dict, 
                         base_response: str, context: Dict = None) -> Dict:
        """
        אופטימיזציה של תגובה בהתבסס על ניתוח מתקדם
        
        Args:
            message_content: תוכן ההודעה המקורית
            analysis: תוצאות ניתוח ההודעה
            base_response: תגובת בסיס
            context: הקשר נוסף
            
        Returns:
            Dict: תגובה מאופטמת עם מטריקות
        """
        # שלב 1: ניתוח מתקדם של הטריגרים
        trigger_analysis = analysis.get('trigger_analysis', {})
        
        # שלב 2: בחירת אסטרטגיית תגובה
        response_strategy = self._select_response_strategy(trigger_analysis)
        
        # שלב 3: אופטימיזציה של התגובה
        optimized_response = self._apply_optimization_rules(
            base_response, trigger_analysis, response_strategy
        )
        
        # שלב 4: הערכת איכות התגובה
        quality_score = self._evaluate_response_quality(
            optimized_response, message_content, trigger_analysis
        )
        
        # שלב 5: שיפורים נוספים אם נדרש
        if quality_score < 0.7:
            optimized_response = self._apply_quality_improvements(
                optimized_response, trigger_analysis, quality_score
            )
        
        return {
            "optimized_response": optimized_response,
            "quality_score": quality_score,
            "strategy_used": response_strategy,
            "trigger_analysis": trigger_analysis,
            "optimization_applied": True
        }
    
    def _select_response_strategy(self, trigger_analysis: Dict) -> str:
        """
        בחירת אסטרטגיית תגובה מתאימה
        """
        intent_level = trigger_analysis.get('intent_level', 'low')
        urgency = trigger_analysis.get('urgency', 'low')
        decision_stage = trigger_analysis.get('decision_stage', 'early_research')
        
        if intent_level == 'high' and urgency == 'high':
            return 'immediate_action'
        elif intent_level == 'high' and decision_stage == 'ready_to_buy':
            return 'conversion_focused'
        elif intent_level == 'medium' and decision_stage == 'comparison':
            return 'educational_nurturing'
        elif intent_level == 'low' or decision_stage == 'early_research':
            return 'awareness_building'
        else:
            return 'general_support'
    
    def _apply_optimization_rules(self, base_response: str, 
                                 trigger_analysis: Dict, strategy: str) -> str:
        """
        יישום כללי אופטימיזציה על התגובה
        """
        business_category = trigger_analysis.get('business_category', 'general')
        emotional_state = trigger_analysis.get('emotional_state', 'neutral')
        urgency = trigger_analysis.get('urgency', 'low')
        
        # התאמת טון לפי מצב רגשי
        if emotional_state == 'frustrated':
            base_response = self._adjust_tone_for_frustration(base_response)
        elif emotional_state == 'excited':
            base_response = self._adjust_tone_for_excitement(base_response)
        
        # התאמת דחיפות
        if urgency == 'high':
            base_response = self._add_urgency_elements(base_response)
        
        # יישום כללים לפי קטגוריה עסקית
        if business_category in self.optimization_rules["business_rules"]:
            rules = self.optimization_rules["business_rules"][business_category]
            base_response = self._apply_business_rules(base_response, rules)
        
        return base_response
    
    def _adjust_tone_for_frustration(self, response: str) -> str:
        """
        התאמת טון לתסכול
        """
        if "מצטער" not in response:
            response = "מצטער לשמוע על הבעיה. " + response
        
        # הוספת אלמנטים מרגיעים
        response = response.replace("נהדר", "אבין")
        response = response.replace("מעולה", "אשמח לעזור")
        
        return response
    
    def _adjust_tone_for_excitement(self, response: str) -> str:
        """
        התאמת טון לעניין חיובי
        """
        if "נהדר" not in response:
            response = "נהדר לשמוע! " + response
        
        # הוספת אלמנטים חיוביים
        response = response.replace("אוכל", "אשמח")
        response = response.replace("נדבר", "נתחיל")
        
        return response
    
    def _add_urgency_elements(self, response: str) -> str:
        """
        הוספת אלמנטים של דחיפות
        """
        urgency_phrases = [
            "אני זמין עכשיו לדבר",
            "יכול לטפל בזה מיד",
            "אתן עדיפות לפנייה שלך"
        ]
        
        # הוספת משפט דחיפות בתחילת התגובה
        return f"{urgency_phrases[0]}. {response}"
    
    def _apply_business_rules(self, response: str, rules: Dict) -> str:
        """
        יישום כללים לפי קטגוריה עסקית
        """
        if rules.get("include_location") and "גליל" not in response:
            response += "\n\n📍 מתמחים באזור הגליל המערבי"
        
        if rules.get("mention_expertise"):
            response += "\n\n✨ ניסיון של מעל 10 שנים בתחום"
        
        if rules.get("add_cta"):
            response += "\n\n📞 נשמח לשמוע ממך!"
        
        return response
    
    def _evaluate_response_quality(self, response: str, original_message: str, 
                                  trigger_analysis: Dict) -> float:
        """
        הערכת איכות התגובה
        """
        scores = {}
        
        # מדד רלוונטיות
        scores['relevance'] = self._calculate_relevance_score(
            response, original_message, trigger_analysis
        )
        
        # מדד התאמת טון
        scores['tone_match'] = self._calculate_tone_match_score(
            response, trigger_analysis
        )
        
        # מדד שלמות
        scores['completeness'] = self._calculate_completeness_score(response)
        
        # מדד בהירות
        scores['clarity'] = self._calculate_clarity_score(response)
        
        # מדד פעילות
        scores['actionability'] = self._calculate_actionability_score(response)
        
        # חישוב ציון משוקלל
        total_score = 0
        for metric, score in scores.items():
            weight = self.quality_metrics[metric]['weight']
            total_score += score * weight
        
        return total_score
    
    def _calculate_relevance_score(self, response: str, original_message: str, 
                                  trigger_analysis: Dict) -> float:
        """
        חישוב ציון רלוונטיות
        """
        business_category = trigger_analysis.get('business_category', 'general')
        
        # בדיקת התאמה לקטגוריה
        category_keywords = {
            'real_estate': ['נדלן', 'דירה', 'בית', 'נכס', 'גליל'],
            'web_development': ['אתר', 'פיתוח', 'AI', 'אוטומציה', 'טכנולוגיה'],
            'education': ['הדרכה', 'קורס', 'למידה', 'הכשרה', 'הדרכה']
        }
        
        if business_category in category_keywords:
            keywords = category_keywords[business_category]
            matches = sum(1 for keyword in keywords if keyword in response)
            return min(matches / len(keywords), 1.0)
        
        return 0.5
    
    def _calculate_tone_match_score(self, response: str, trigger_analysis: Dict) -> float:
        """
        חישוב ציון התאמת טון
        """
        emotional_state = trigger_analysis.get('emotional_state', 'neutral')
        
        tone_indicators = {
            'frustrated': ['מצטער', 'מבין', 'נפתור'],
            'excited': ['נהדר', 'מעולה', 'מושלם'],
            'neutral': ['שלום', 'אשמח', 'נדבר']
        }
        
        if emotional_state in tone_indicators:
            indicators = tone_indicators[emotional_state]
            matches = sum(1 for indicator in indicators if indicator in response)
            return min(matches / len(indicators), 1.0)
        
        return 0.7
    
    def _calculate_completeness_score(self, response: str) -> float:
        """
        חישוב ציון שלמות
        """
        # בדיקת אלמנטים חיוניים
        elements = [
            'שלום' in response or 'היי' in response,  # פתיחה
            '?' in response,  # שאלה
            'אשמח' in response or 'נשמח' in response,  # נכונות לעזור
            len(response) > 50  # אורך מספיק
        ]
        
        return sum(elements) / len(elements)
    
    def _calculate_clarity_score(self, response: str) -> float:
        """
        חישוב ציון בהירות
        """
        # בדיקת בהירות
        sentences = response.split('.')
        avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
        
        # משפטים קצרים יותר = בהירות טובה יותר
        if avg_sentence_length < 15:
            return 0.9
        elif avg_sentence_length < 25:
            return 0.7
        else:
            return 0.5
    
    def _calculate_actionability_score(self, response: str) -> float:
        """
        חישוב ציון פעילות
        """
        action_words = ['נדבר', 'התקשר', 'שלח', 'בוא', 'נתחיל', 'כתוב']
        actions = sum(1 for word in action_words if word in response)
        
        return min(actions / 2, 1.0)
    
    def _apply_quality_improvements(self, response: str, trigger_analysis: Dict, 
                                   quality_score: float) -> str:
        """
        יישום שיפורים לאיכות התגובה
        """
        if quality_score < 0.5:
            # שיפורים דרסטיים
            response = self._add_missing_elements(response, trigger_analysis)
        
        if quality_score < 0.7:
            # שיפורים קלים
            response = self._improve_clarity(response)
        
        return response
    
    def _add_missing_elements(self, response: str, trigger_analysis: Dict) -> str:
        """
        הוספת אלמנטים חסרים
        """
        if not any(greeting in response for greeting in ['שלום', 'היי']):
            response = "שלום! " + response
        
        if '?' not in response:
            response += "\n\nיש לך שאלות נוספות?"
        
        business_category = trigger_analysis.get('business_category', 'general')
        if business_category != 'general':
            response += f"\n\n📱 נשמח לעזור לך בתחום {business_category}"
        
        return response
    
    def _improve_clarity(self, response: str) -> str:
        """
        שיפור בהירות התגובה
        """
        # פיצול משפטים ארוכים
        if '. ' not in response and len(response) > 100:
            # חיפוש נקודות מתאימות לפיצול
            response = response.replace(', ', '.\n')
        
        # הוספת רווחים
        response = response.replace('!', '! ')
        response = response.replace('?', '? ')
        
        return response


# יצירת מופע גלובלי
response_optimizer = EnhancedResponseOptimizer()

def optimize_message_response(message_content: str, analysis: Dict, 
                             base_response: str, context: Dict = None) -> Dict:
    """
    פונקציה עטיפה לאופטימיזציה של תגובות
    
    Args:
        message_content: תוכן ההודעה
        analysis: תוצאות ניתוח
        base_response: תגובת בסיס
        context: הקשר נוסף
        
    Returns:
        Dict: תגובה מאופטמת
    """
    return response_optimizer.optimize_response(
        message_content, analysis, base_response, context
    )