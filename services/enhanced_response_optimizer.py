"""
⚡ אופטימיזטור תגובות משופר עם יכולות AI מתקדמות
==========================================================

מערכת לאופטימיזציה של תגובות שנוצרו על ידי AI, כולל הערכת איכות,
שיפור תוכן ותאמה לקהל היעד.

Features:
- אופטימיזציה מותאמת לסוג עסק
- הערכת איכות תגובה
- התאמה טונלית ותוכנית
- אופטימיזציה לאורך SMS
- שיפור בהירות וקריאות

Created: 2025-08-10
Author: SMS AI Dashboard System
"""

import logging
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

def optimize_message_response(message: str, analysis: Dict, response: str, 
                            context: Dict = None) -> Dict:
    """
    אופטימיזציה מתקדמת של תגובת AI
    
    Args:
        message: ההודעה המקורית
        analysis: תוצאות ניתוח ההודעה
        response: התגובה הבסיסית
        context: הקשר נוסף
        
    Returns:
        Dict: תגובה מאופטמת עם מטדטה
    """
    try:
        if not response or not response.strip():
            logger.warning("Empty response provided for optimization")
            return _create_fallback_optimization(message, analysis)
        
        # שלב 1: ניתוח התגובה הנוכחית
        response_analysis = _analyze_response_quality(response, analysis)
        
        # שלב 2: אופטימיזציה בסיסית
        optimized_response = _apply_basic_optimizations(response, analysis)
        
        # שלב 3: אופטימיזציה לפי קטגוריה עסקית
        business_category = analysis.get('business_category', 'general')
        optimized_response = _apply_business_specific_optimizations(
            optimized_response, business_category, analysis
        )
        
        # שלב 4: אופטימיזציה לאורך SMS
        optimized_response = _optimize_for_sms_length(optimized_response, analysis)
        
        # שלב 5: שיפור בהירות וקריאות
        optimized_response = _improve_clarity_and_readability(optimized_response, analysis)
        
        # שלב 6: הערכת איכות סופית
        final_quality_score = _calculate_quality_score(
            optimized_response, message, analysis
        )
        
        # שלב 7: התאמה טונלית
        optimized_response = _adjust_tone(optimized_response, analysis)
        
        return {
            'optimized_response': optimized_response,
            'original_response': response,
            'quality_score': final_quality_score,
            'optimization_applied': True,
            'optimizations_count': len([
                opt for opt in [
                    'basic', 'business_specific', 'sms_length', 
                    'clarity', 'tone_adjustment'
                ] if opt
            ]),
            'strategy_used': _determine_optimization_strategy(analysis),
            'response_analysis': response_analysis,
            'length_change': len(optimized_response) - len(response),
            'improvements': _identify_improvements(response, optimized_response)
        }
        
    except Exception as e:
        logger.error(f"Error in response optimization: {str(e)}")
        return _create_fallback_optimization(message, analysis)

def _analyze_response_quality(response: str, analysis: Dict) -> Dict:
    """ניתוח איכות התגובה הנוכחית"""
    
    quality_metrics = {
        'length_appropriate': _check_length_appropriateness(response),
        'tone_match': _check_tone_match(response, analysis),
        'relevance_score': _check_relevance(response, analysis),
        'clarity_score': _check_clarity(response),
        'hebrew_quality': _check_hebrew_quality(response),
        'professional_level': _check_professionalism(response),
        'call_to_action': _check_call_to_action(response),
        'contact_info_included': _check_contact_info(response)
    }
    
    overall_score = sum(quality_metrics.values()) / len(quality_metrics)
    
    return {
        'metrics': quality_metrics,
        'overall_score': overall_score,
        'needs_improvement': overall_score < 0.7,
        'strengths': [k for k, v in quality_metrics.items() if v > 0.8],
        'weaknesses': [k for k, v in quality_metrics.items() if v < 0.5]
    }

def _apply_basic_optimizations(response: str, analysis: Dict) -> str:
    """אופטימיזציות בסיסיות"""
    
    optimized = response.strip()
    
    # הסרת ביטויים מיותרים
    redundant_phrases = [
        "תודה על פנייתך",
        "אשמח לעזור",
        "נשמח לעזור",
        "ברור שאוכל לעזור",
        "בוודאי שאוכל לעזור"
    ]
    
    for phrase in redundant_phrases:
        if phrase in optimized and len(optimized) > 100:
            optimized = optimized.replace(phrase, "").strip()
    
    # שיפור פיסוק
    optimized = re.sub(r'\s+', ' ', optimized)  # הסרת רווחים מיותרים
    optimized = re.sub(r'\.+', '.', optimized)  # הסרת נקודות מיותרות
    optimized = re.sub(r'\!+', '!', optimized)  # הסרת סימני קריאה מיותרים
    
    # ווידוא סיום נכון
    if optimized and not optimized.endswith(('.', '!', '?', '😊')):
        if analysis.get('sentiment') in ['positive', 'neutral']:
            optimized += " 😊"
        else:
            optimized += "."
    
    return optimized

def _apply_business_specific_optimizations(response: str, business_category: str, 
                                         analysis: Dict) -> str:
    """אופטימיזציה לפי קטגוריה עסקית"""
    
    if business_category == 'real_estate':
        return _optimize_for_real_estate(response, analysis)
    elif business_category == 'web_development':
        return _optimize_for_web_development(response, analysis)
    elif business_category == 'education':
        return _optimize_for_education(response, analysis)
    else:
        return _optimize_for_general(response, analysis)

def _optimize_for_real_estate(response: str, analysis: Dict) -> str:
    """אופטימיזציה לנדלן"""
    
    # הוספת מינוח מקצועי לנדלן
    if 'דירה' in analysis.get('entities', []) or 'בית' in analysis.get('entities', []):
        if 'הערכת שווי' not in response and len(response) < 120:
            response += " נוכל לעזור בהערכת שווי ללא עלות."
    
    # הוספת מידע על האזור
    if any(location in analysis.get('entities', []) for location in ['גליל', 'עכו', 'נהריה']):
        if 'מומחיות' not in response and len(response) < 100:
            response += " יש לנו מומחיות מיוחדת באזור הגליל."
    
    return response

def _optimize_for_web_development(response: str, analysis: Dict) -> str:
    """אופטימיזציה לפיתוח אתרים"""
    
    # הוספת מינוח טכני מתאים
    tech_terms = ['אתר', 'אפליקציה', 'AI', 'בוט', 'מערכת']
    if any(term in analysis.get('entities', []) for term in tech_terms):
        if 'פתרון' not in response and len(response) < 120:
            response += " נבנה פתרון מותאם בדיוק לצרכים שלך."
    
    return response

def _optimize_for_education(response: str, analysis: Dict) -> str:
    """אופטימיזציה להדרכות"""
    
    # הוספת מינוח חינוכי
    if 'קורס' in analysis.get('entities', []) or 'הדרכה' in analysis.get('entities', []):
        if 'למידה' not in response and len(response) < 120:
            response += " נתאים את תוכנית הלמידה לרמה ולקצב שלך."
    
    return response

def _optimize_for_general(response: str, analysis: Dict) -> str:
    """אופטימיזציה כללית"""
    
    # הוספת קריאה לפעולה אם חסרה
    if not _check_call_to_action(response) and len(response) < 130:
        if analysis.get('intent') == 'inquiry':
            response += " נשמח לשוחח ולספק פרטים נוספים."
    
    return response

def _optimize_for_sms_length(response: str, analysis: Dict) -> str:
    """אופטימיזציה לאורך SMS"""
    
    if len(response) <= 160:
        return response
    
    # קיצור מדורג
    if len(response) > 160:
        # שלב 1: הסרת מילות מילוי
        filler_words = ['בעצם', 'כמובן', 'בוודאי', 'בטח', 'כמו כן']
        for word in filler_words:
            response = response.replace(word, '')
    
    if len(response) > 160:
        # שלב 2: קיצור ביטויים נפוצים
        replacements = {
            'נשמח לעזור לך': 'נעזור לך',
            'אשמח לעזור לך': 'אעזור לך',
            'בהקדם האפשרי': 'בהקדם',
            'נחזור אליך בהקדם': 'נחזור בהקדם',
            'לפרטים נוספים': 'לפרטים',
            'מידע נוסף': 'פרטים'
        }
        
        for old, new in replacements.items():
            response = response.replace(old, new)
    
    if len(response) > 160:
        # שלב 3: קיצור דרסטי
        sentences = response.split('.')
        if len(sentences) > 1:
            # שמור רק את המשפט הראשון והחשוב ביותר
            response = sentences[0].strip() + '.'
    
    # אם עדיין ארוך מדי, קצץ עם אליפסיס
    if len(response) > 160:
        response = response[:157] + "..."
    
    return response

def _improve_clarity_and_readability(response: str, analysis: Dict) -> str:
    """שיפור בהירות וקריאות"""
    
    # פיצול משפטים ארוכים
    sentences = response.split('.')
    improved_sentences = []
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        # פיצול משפטים ארוכים (מעל 50 תווים)
        if len(sentence) > 50 and ',' in sentence:
            parts = sentence.split(',', 1)
            if len(parts) == 2:
                improved_sentences.append(parts[0].strip())
                improved_sentences.append(parts[1].strip())
            else:
                improved_sentences.append(sentence)
        else:
            improved_sentences.append(sentence)
    
    # חיבור מחדש
    result = '. '.join([s for s in improved_sentences if s])
    
    # ווידוא סיום נכון
    if result and not result.endswith(('.', '!', '?', '😊')):
        result += '.'
    
    return result

def _adjust_tone(response: str, analysis: Dict) -> str:
    """התאמה טונלית"""
    
    sentiment = analysis.get('sentiment', 'neutral')
    urgency = analysis.get('urgency', 'normal')
    
    # התאמה לרגש הלקוח
    if sentiment == 'negative' or sentiment == 'angry':
        # הוספת אמפתיה
        if not any(word in response for word in ['מבין', 'מצטער', 'נפתור']):
            response = "אני מבין את החשש. " + response
    
    elif sentiment == 'positive':
        # הוספת התלהבות מדודה
        if '😊' not in response and len(response) < 155:
            response = response.rstrip('.!') + ' 😊'
    
    # התאמה לדחיפות
    if urgency == 'high' or analysis.get('is_urgent', False):
        # הוספת דחיפות מתאימה
        if 'מיידי' not in response and 'בהקדם' not in response:
            response = response.replace('נחזור', 'נחזור מיידית')
            response = response.replace('ניצור קשר', 'ניצור קשר בהקדם')
    
    return response

def _calculate_quality_score(response: str, original_message: str, analysis: Dict) -> float:
    """חישוב ציון איכות התגובה"""
    
    scores = []
    
    # ציון אורך (0.0-1.0)
    length_score = 1.0 if 50 <= len(response) <= 160 else 0.5
    scores.append(length_score)
    
    # ציון רלוונטיות (0.0-1.0)
    relevance_score = _check_relevance(response, analysis)
    scores.append(relevance_score)
    
    # ציון בהירות (0.0-1.0)
    clarity_score = _check_clarity(response)
    scores.append(clarity_score)
    
    # ציון מקצועיות (0.0-1.0)
    professional_score = _check_professionalism(response)
    scores.append(professional_score)
    
    # ציון עברית (0.0-1.0)
    hebrew_score = _check_hebrew_quality(response)
    scores.append(hebrew_score)
    
    return sum(scores) / len(scores)

def _check_length_appropriateness(response: str) -> float:
    """בדיקת התאמת אורך"""
    length = len(response)
    if 50 <= length <= 160:
        return 1.0
    elif 30 <= length <= 200:
        return 0.8
    elif length <= 30:
        return 0.3
    else:
        return 0.5

def _check_tone_match(response: str, analysis: Dict) -> float:
    """בדיקת התאמת טון"""
    sentiment = analysis.get('sentiment', 'neutral')
    
    if sentiment == 'positive':
        return 1.0 if any(word in response for word in ['שמח', 'נהדר', '😊']) else 0.7
    elif sentiment == 'negative':
        return 1.0 if any(word in response for word in ['מבין', 'מצטער', 'נפתור']) else 0.5
    else:
        return 0.8  # ניטרלי תמיד בסדר

def _check_relevance(response: str, analysis: Dict) -> float:
    """בדיקת רלוונטיות התגובה"""
    business_category = analysis.get('business_category', 'general')
    entities = analysis.get('entities', [])
    
    relevance_score = 0.5  # בסיס
    
    # בדיקת התאמה לקטגוריה עסקית
    category_keywords = {
        'real_estate': ['נדלן', 'דירה', 'בית', 'קרקע', 'נכס'],
        'web_development': ['אתר', 'פיתוח', 'טכנולוגיה', 'AI', 'מערכת'],
        'education': ['קורס', 'הדרכה', 'למידה', 'סדנה']
    }
    
    if business_category in category_keywords:
        keywords = category_keywords[business_category]
        if any(keyword in response for keyword in keywords):
            relevance_score += 0.3
    
    # בדיקת התייחסות לישויות שזוהו
    if entities and any(entity in response for entity in entities):
        relevance_score += 0.2
    
    return min(relevance_score, 1.0)

def _check_clarity(response: str) -> float:
    """בדיקת בהירות התגובה"""
    clarity_score = 1.0
    
    # משפטים ארוכים מדי
    sentences = response.split('.')
    for sentence in sentences:
        if len(sentence.strip()) > 60:
            clarity_score -= 0.1
    
    # מילים מסובכות
    complex_words = ['אופטימיזציה', 'אלגוריתמים', 'דיגיטלי']
    for word in complex_words:
        if word in response:
            clarity_score -= 0.05
    
    return max(clarity_score, 0.0)

def _check_hebrew_quality(response: str) -> float:
    """בדיקת איכות עברית"""
    hebrew_chars = sum(1 for char in response if '\u0590' <= char <= '\u05FF')
    total_chars = len([char for char in response if char.isalpha()])
    
    if total_chars == 0:
        return 0.5
    
    hebrew_ratio = hebrew_chars / total_chars
    return hebrew_ratio  # ציון גבוה יותר לטקסט עברי

def _check_professionalism(response: str) -> float:
    """בדיקת רמת מקצועיות"""
    professional_score = 1.0
    
    # ביטויים לא מקצועיים
    unprofessional = ['וואו', 'סבבה', 'בסדר גמור', 'מגניב']
    for phrase in unprofessional:
        if phrase in response:
            professional_score -= 0.2
    
    # ביטויים מקצועיים
    professional = ['נשמח', 'אשמח', 'בשירותכם', 'לרשותכם']
    for phrase in professional:
        if phrase in response:
            professional_score += 0.1
    
    return min(max(professional_score, 0.0), 1.0)

def _check_call_to_action(response: str) -> float:
    """בדיקת קיום קריאה לפעולה"""
    action_phrases = [
        'ניצור קשר', 'נחזור אליך', 'צרו קשר', 'התקשרו',
        'כתבו לנו', 'פנו אלינו', 'נשמח לעזור'
    ]
    
    return 1.0 if any(phrase in response for phrase in action_phrases) else 0.0

def _check_contact_info(response: str) -> float:
    """בדיקת מידע יצירת קשר"""
    contact_patterns = [
        r'\d{3}-\d{3}-\d{4}',  # טלפון
        r'\d{2}-\d{7}',        # טלפון ישראלי
        r'054-\d{7}',          # סלולרי
        r'www\.',              # אתר
        r'@.*\.com'            # אימייל
    ]
    
    import re
    for pattern in contact_patterns:
        if re.search(pattern, response):
            return 1.0
    
    return 0.0

def _determine_optimization_strategy(analysis: Dict) -> str:
    """קביעת אסטרטגיית אופטימיזציה"""
    
    business_category = analysis.get('business_category', 'general')
    urgency = analysis.get('urgency', 'normal')
    sentiment = analysis.get('sentiment', 'neutral')
    
    if urgency == 'high':
        return 'urgent_response'
    elif sentiment == 'negative':
        return 'empathetic_response'
    elif business_category != 'general':
        return f'{business_category}_specialized'
    else:
        return 'general_optimization'

def _identify_improvements(original: str, optimized: str) -> List[str]:
    """זיהוי השיפורים שבוצעו"""
    improvements = []
    
    if len(optimized) < len(original):
        improvements.append('length_reduction')
    
    if '😊' in optimized and '😊' not in original:
        improvements.append('emoji_added')
    
    if _check_call_to_action(optimized) > _check_call_to_action(original):
        improvements.append('call_to_action_improved')
    
    if _check_professionalism(optimized) > _check_professionalism(original):
        improvements.append('professionalism_enhanced')
    
    return improvements

def _create_fallback_optimization(message: str, analysis: Dict) -> Dict:
    """יצירת אופטימיזציה fallback בעת כשל"""
    
    business_category = analysis.get('business_category', 'general') if analysis else 'general'
    
    fallback_responses = {
        'real_estate': "תודה על הפנייה בנושא נדלן. נחזור אליך בהקדם עם כל הפרטים 📞",
        'web_development': "תודה על הפנייה לפתרונות טכנולוגיים. נחזור אליך בהקדם 💻",
        'education': "תודה על העניין בהדרכות. נחזור אליך עם פרטי הקורסים 📚",
        'general': "תודה על הפנייה. נחזור אליך בהקדם 😊"
    }
    
    fallback_response = fallback_responses.get(business_category, fallback_responses['general'])
    
    return {
        'optimized_response': fallback_response,
        'original_response': message[:50] + '...' if len(message) > 50 else message,
        'quality_score': 0.6,
        'optimization_applied': False,
        'optimizations_count': 0,
        'strategy_used': 'fallback',
        'response_analysis': {'fallback_used': True},
        'length_change': 0,
        'improvements': ['fallback_response_generated'],
        'fallback_reason': 'optimization_failed'
    }