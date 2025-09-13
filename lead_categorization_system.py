#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
מערכת סיווג וקטגוריזציה חכמה של לידים
Lead Categorization and Organization System

מערכת מתקדמת לסיווג אוטומטי של לידים על בסיס מספר פרמטרים:
- תחום עסקי מזוהה אוטומטית
- מיקום גאוגרפי
- מקור הליד
- איכות המידע
- פוטנציאל עסקי
"""

import re
import logging
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

from app import db
from models import Lead, Brand, PhoneNumber

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Helper functions for safe data access
def _get_location_text(lead):
    """חלץ מידע מיקום מהשדות הקיימים"""
    location_parts = []
    
    # בדוק שדות שונים שעלולים להכיל מידע מיקום
    possible_fields = ['notes', 'source']
    
    for field_name in possible_fields:
        field_value = getattr(lead, field_name, None)
        if field_value:
            location_parts.append(str(field_value))
    
    # בדוק custom_fields למידע נוסף
    if hasattr(lead, 'custom_fields') and lead.custom_fields:
        if isinstance(lead.custom_fields, dict):
            for key in ['address', 'city', 'location', 'region']:
                if key in lead.custom_fields and lead.custom_fields[key]:
                    location_parts.append(str(lead.custom_fields[key]))
    
    return ' '.join(location_parts)

def _to_int(value, default=0):
    """המרה בטוחה לint"""
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default

class LeadQuality(Enum):
    """רמות איכות ליד"""
    PREMIUM = "premium"      # מידע מלא + פוטנציאל גבוה
    GOOD = "good"           # מידע טוב + פוטנציאל בינוני
    BASIC = "basic"         # מידע בסיסי
    POOR = "poor"           # מידע חסר/לא מהימן

class LeadPriority(Enum):
    """עדיפות טיפול בליד"""
    URGENT = "urgent"       # דורש תשומת לב מיידית
    HIGH = "high"          # עדיפות גבוהה
    MEDIUM = "medium"      # עדיפות רגילה
    LOW = "low"            # עדיפות נמוכה

@dataclass
class CategoryMatch:
    """התאמת קטגוריה"""
    category: str
    confidence: float
    keywords_matched: List[str]
    reasoning: str

class LeadCategorizationSystem:
    """מערכת סיווג לידים מתקדמת"""
    
    def __init__(self):
        """אתחול המערכת"""
        self.business_categories = {
            'web_development': {
                'keywords': [
                    'אתר', 'אתרים', 'תכנות', 'פיתוח', 'דיגיטל', 'אונליין', 'תוכנה',
                    'ווב', 'website', 'web', 'development', 'programming', 'digital',
                    'e-commerce', 'חנות אונליין', 'דומיין', 'הוסטינג', 'שרת',
                    'wordpress', 'wix', 'שופיפיי', 'מגנטו', 'ווקומרס', 'bdnhost'
                ],
                'title': 'פיתוח אתרים ודיגיטל',
                'brand_code': 'bdnhost',
                'priority_multiplier': 1.2
            },
            'real_estate': {
                'keywords': [
                    'נדלן', 'דירה', 'דירות', 'בית', 'בתים', 'מקרקעין', 'השקעה', 'קרקע',
                    'שכירות', 'מכירה', 'תיווך', 'נכס', 'נכסים', 'וילה', 'פנטהאוז',
                    'real estate', 'property', 'apartment', 'house', 'מתווך', 'רילטור',
                    'נדל״ן בכפר', 'בכפר'
                ],
                'title': 'נדל״ן ומקרקעין',
                'brand_code': 'real_estate',
                'priority_multiplier': 1.1
            },
            'education': {
                'keywords': [
                    'הדרכה', 'הדרכות', 'קורס', 'קורסים', 'לימוד', 'לימודים', 'חינוך',
                    'הוראה', 'מרצה', 'מדריך', 'סדנה', 'סדנאות', 'אוניברסיטה',
                    'מכללה', 'בית ספר', 'education', 'training', 'course', 'learning',
                    'הדרכות BDNHOST'
                ],
                'title': 'חינוך והדרכות',
                'brand_code': 'education',
                'priority_multiplier': 1.0
            },
            'digital_marketing': {
                'keywords': [
                    'שיווק', 'פרסום', 'קידום', 'גוגל', 'פייסבוק', 'digital marketing',
                    'קמפיין', 'לידים', 'קליקים', 'המרות', 'שיווק דיגיטלי', 'SEM', 'SEO',
                    'social media', 'רשתות חברתיות', 'תוכן', 'content marketing'
                ],
                'title': 'שיווק דיגיטלי',
                'brand_code': 'digital_marketing',
                'priority_multiplier': 1.1
            },
            'food_service': {
                'keywords': [
                    'מסעדה', 'מסעדות', 'בית קפה', 'קפה', 'מזון', 'אוכל', 'שף', 'מטבח',
                    'קייטרינג', 'משלוח', 'פיצה', 'המבורגר', 'restaurant', 'food', 'cafe',
                    'catering', 'delivery', 'מזון רחוב', 'פוד טראק', 'food truck'
                ],
                'title': 'מזון ומסעדנות',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.9
            },
            'health_beauty': {
                'keywords': [
                    'יופי', 'בריאות', 'קוסמטיקה', 'עיסוי', 'ספא', 'מספרה', 'יופי',
                    'רפואה', 'מרפאה', 'רופא', 'טיפול', 'health', 'beauty', 'spa',
                    'massage', 'cosmetics', 'clinic', 'medical'
                ],
                'title': 'בריאות ויופי',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.8
            },
            'retail_commerce': {
                'keywords': [
                    'חנות', 'חנויות', 'מכירה', 'מוצרים', 'קניות', 'שופינג', 'סחר',
                    'קמעונאות', 'סיטונאות', 'store', 'shop', 'retail', 'commerce',
                    'products', 'shopping', 'merchandise'
                ],
                'title': 'קמעונאות ומסחר',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.8
            },
            'professional_services': {
                'keywords': [
                    'עורך דין', 'רואה חשבון', 'יועץ', 'ייעוץ', 'שירות', 'שירותים',
                    'מקצועי', 'מקצועית', 'עצמאי', 'עצמאית', 'consultant', 'professional',
                    'service', 'advisor', 'lawyer', 'accountant'
                ],
                'title': 'שירותים מקצועיים',
                'brand_code': 'bdnhost',
                'priority_multiplier': 1.0
            },
            'automotive': {
                'keywords': [
                    'רכב', 'רכבים', 'מכונית', 'מכוניות', 'מוסך', 'מוסכים', 'צמיגים',
                    'שמן', 'תיקונים', 'מכירת רכב', 'יד שנייה', 'automotive', 'car', 'cars',
                    'garage', 'mechanic', 'vehicle', 'automobile', 'auto'
                ],
                'title': 'רכב ואוטומוטיב',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.9
            },
            'technology': {
                'keywords': [
                    'טכנולוגיה', 'חדשנות', 'הייטק', 'סטארטאפ', 'אפליקציה', 'אפליקציות',
                    'מובייל', 'טכנולוגי', 'technology', 'innovation', 'startup', 'app',
                    'mobile', 'tech', 'software', 'hitech', 'AI', 'בינה מלאכותית'
                ],
                'title': 'טכנולוגיה וחדשנות',
                'brand_code': 'bdnhost',
                'priority_multiplier': 1.3
            },
            'finance_insurance': {
                'keywords': [
                    'כספים', 'פיננסים', 'ביטוח', 'ביטוחים', 'הלוואה', 'הלוואות',
                    'בנק', 'בנקים', 'השקעות', 'פנסיה', 'finance', 'insurance',
                    'loan', 'bank', 'investment', 'pension', 'financial'
                ],
                'title': 'פיננסים וביטוח',
                'brand_code': 'bdnhost',
                'priority_multiplier': 1.1
            },
            'construction': {
                'keywords': [
                    'בנייה', 'בניין', 'קבלן', 'קבלנים', 'שיפוצים', 'שיפוץ', 'הקמה',
                    'אדריכל', 'אדריכלים', 'מהנדס', 'עבודות', 'construction', 'building',
                    'contractor', 'renovation', 'architect', 'engineer'
                ],
                'title': 'בנייה ושיפוצים',
                'brand_code': 'bdnhost',
                'priority_multiplier': 1.0
            },
            'agriculture': {
                'keywords': [
                    'חקלאות', 'חקלאי', 'חקלאים', 'חווה', 'חוות', 'גידולים', 'זרעים',
                    'הדברה', 'אורגני', 'agriculture', 'farming', 'farm', 'organic',
                    'crops', 'seeds', 'greenhouse', 'חממה', 'חממות'
                ],
                'title': 'חקלאות וגידולים',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.7
            },
            'entertainment_events': {
                'keywords': [
                    'בידור', 'אירועים', 'אירוע', 'חתונה', 'חתונות', 'בר מצווה',
                    'הפקה', 'הפקות', 'DJ', 'דיג׳יי', 'entertainment', 'events',
                    'wedding', 'party', 'celebration', 'production'
                ],
                'title': 'בידור ואירועים',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.8
            },
            'sports_fitness': {
                'keywords': [
                    'ספורט', 'כושר', 'חדר כושר', 'אימון', 'אימונים', 'מאמן',
                    'יוגה', 'פילאטיס', 'ריצה', 'sports', 'fitness', 'gym',
                    'training', 'coach', 'yoga', 'pilates', 'running'
                ],
                'title': 'ספורט וכושר',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.8
            },
            'travel_tourism': {
                'keywords': [
                    'תיירות', 'נסיעות', 'טיולים', 'מלון', 'מלונות', 'צימר', 'צימרים',
                    'טיסות', 'חופשה', 'travel', 'tourism', 'hotel', 'vacation',
                    'flight', 'trip', 'tours', 'holiday'
                ],
                'title': 'תיירות ונסיעות',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.9
            },
            'logistics_transportation': {
                'keywords': [
                    'הובלות', 'הובלה', 'משאיות', 'משאית', 'שילוח', 'מסירה',
                    'לוגיסטיקה', 'הפצה', 'logistics', 'transportation', 'delivery',
                    'shipping', 'freight', 'trucking', 'courier'
                ],
                'title': 'לוגיסטיקה והובלות',
                'brand_code': 'bdnhost',
                'priority_multiplier': 0.9
            }
        }
        
        self.geographic_regions = {
            'center': ['תל אביב', 'רמת גן', 'גבעתיים', 'בני ברק', 'פתח תקוה', 'רחובות', 'נס ציונה'],
            'north': ['חיפה', 'נהריה', 'עכו', 'טבריה', 'צפת', 'נצרת', 'קריית שמונה'],
            'south': ['באר שבע', 'אילת', 'אשדוד', 'אשקלון', 'קריית גת', 'נתיבות'],
            'jerusalem': ['ירושלים', 'בית שמש', 'מעלה אדומים', 'מודיעין']
        }
        
        self.source_weights = {
            'landing_page': 1.5,      # לידים מדפי נחיתה - איכות גבוהה
            'scraper': 0.8,          # לידים מסקרייפר - איכות נמוכה יותר
            'import': 1.0,           # יבוא ידני - איכות בסיסית
            'sms': 1.2,             # לידים מ-SMS - מעורבות גבוהה
            'external_api': 0.9      # API חיצוני - איכות בינונית
        }

    def categorize_lead(self, lead: Lead) -> Dict:
        """סיווג ליד בודד"""
        try:
            # ניתוח תחום עסקי
            business_match = self._analyze_business_category(lead)
            
            # ניתוח איכות
            quality_score = self._calculate_quality_score(lead)
            
            # ניתוח עדיפות
            priority = self._calculate_priority(lead, business_match, quality_score)
            
            # ניתוח גאוגרפי
            region = self._analyze_geographic_region(lead)
            
            # חישוב ציון פוטנציאל
            potential_score = self._calculate_potential_score(lead, business_match)
            
            return {
                'lead_id': lead.id,
                'business_category': business_match.category,
                'category_confidence': business_match.confidence,
                'matched_keywords': business_match.keywords_matched,
                'quality_level': quality_score['level'],
                'quality_score': quality_score['score'],
                'priority': priority,
                'region': region,
                'potential_score': potential_score,
                'reasoning': business_match.reasoning,
                'recommended_actions': self._get_recommended_actions(lead, business_match, quality_score)
            }
            
        except Exception as e:
            logger.error(f"Error categorizing lead {lead.id}: {str(e)}")
            return {
                'lead_id': lead.id,
                'error': str(e),
                'business_category': 'general',
                'quality_level': 'basic',
                'priority': 'medium'
            }

    def _analyze_business_category(self, lead: Lead) -> CategoryMatch:
        """ניתוח קטגוריית העסק"""
        # חילוץ בטוח של custom_fields
        custom_description = ''
        if lead.custom_fields:
            if isinstance(lead.custom_fields, dict):
                custom_description = lead.custom_fields.get('description', '')
            elif isinstance(lead.custom_fields, str):
                custom_description = lead.custom_fields
        
        text_to_analyze = ' '.join(filter(None, [
            lead.name or '',
            lead.notes or '',
            custom_description
        ])).lower()
        
        best_match = CategoryMatch(
            category='general',
            confidence=0.0,
            keywords_matched=[],
            reasoning='לא נמצאו מילות מפתח רלוונטיות'
        )
        
        for category, data in self.business_categories.items():
            matched_keywords = []
            for keyword in data['keywords']:
                if keyword in text_to_analyze:
                    matched_keywords.append(keyword)
            
            if matched_keywords:
                confidence = len(matched_keywords) / len(data['keywords'])
                confidence = min(confidence * 2, 1.0)  # נרמול
                
                if confidence > best_match.confidence:
                    best_match = CategoryMatch(
                        category=category,
                        confidence=confidence,
                        keywords_matched=matched_keywords,
                        reasoning=f"נמצאו {len(matched_keywords)} מילות מפתח: {', '.join(matched_keywords[:3])}"
                    )
        
        return best_match

    def _calculate_quality_score(self, lead: Lead) -> Dict:
        """חישוב ציון איכות"""
        score = 0
        factors = []
        
        # מידע בסיסי
        if lead.name:
            score += 20
            factors.append("שם עסק")
        
        if lead.phone_number_id and lead.phone_number:
            score += 25
            factors.append("טלפון")
        
        if lead.email:
            score += 15
            factors.append("אימייל")
        
        location_text = _get_location_text(lead)
        if location_text:
            score += 10
            factors.append("מידע מיקום")
        
        # מידע מתקדם
        if lead.custom_fields:
            score += 10
            factors.append("מידע נוסף")
        
        if lead.notes and len(lead.notes) > 20:
            score += 10
            factors.append("הערות מפורטות")
        
        # מקור הליד
        source_weight = self.source_weights.get(lead.source, 1.0)
        score = int(score * source_weight)
        
        # קביעת רמה
        if score >= 80:
            level = LeadQuality.PREMIUM.value
        elif score >= 60:
            level = LeadQuality.GOOD.value
        elif score >= 40:
            level = LeadQuality.BASIC.value
        else:
            level = LeadQuality.POOR.value
        
        return {
            'score': min(score, 100),
            'level': level,
            'factors': factors
        }

    def _calculate_priority(self, lead: Lead, business_match: CategoryMatch, quality_score: Dict) -> str:
        """חישוב עדיפות טיפול"""
        priority_score = 0
        
        # איכות הליד
        quality_weights = {
            'premium': 40,
            'good': 30,
            'basic': 20,
            'poor': 10
        }
        priority_score += quality_weights.get(quality_score['level'], 20)
        
        # קטגוריה עסקית
        category_data = self.business_categories.get(business_match.category, {})
        multiplier = category_data.get('priority_multiplier', 1.0)
        priority_score = int(priority_score * multiplier)
        
        # זמן יצירה (לידים חדשים יותר מקבלים עדיפות)
        if lead.created_at:
            days_old = (datetime.utcnow() - lead.created_at).days
            if days_old <= 1:
                priority_score += 20
            elif days_old <= 7:
                priority_score += 10
            elif days_old <= 30:
                priority_score += 5
        
        # קביעת רמת עדיפות
        if priority_score >= 70:
            return LeadPriority.URGENT.value
        elif priority_score >= 50:
            return LeadPriority.HIGH.value
        elif priority_score >= 30:
            return LeadPriority.MEDIUM.value
        else:
            return LeadPriority.LOW.value

    def _analyze_geographic_region(self, lead: Lead) -> str:
        """ניתוח אזור גאוגרפי"""
        location_text = _get_location_text(lead)
        if not location_text:
            return 'unknown'
        
        address_lower = location_text.lower()
        
        for region, cities in self.geographic_regions.items():
            for city in cities:
                if city.lower() in address_lower:
                    return region
        
        return 'other'

    def _calculate_potential_score(self, lead: Lead, business_match: CategoryMatch) -> int:
        """חישוב ציון פוטנציאל עסקי"""
        score = 50  # ציון בסיס
        
        # בטחון בסיווג
        score += int(business_match.confidence * 30)
        
        # מקור הליד
        source_bonus = {
            'landing_page': 20,
            'sms': 15,
            'external_api': 10,
            'import': 5,
            'scraper': 0
        }
        score += source_bonus.get(lead.source, 0)
        
        # מידע נוסף זמין
        if lead.custom_fields and len(lead.custom_fields) > 2:
            score += 10
        
        return min(score, 100)

    def _get_recommended_actions(self, lead: Lead, business_match: CategoryMatch, quality_score: Dict) -> List[str]:
        """המלצות לפעולות טיפול בליד"""
        actions = []
        
        # פעולות לפי איכות
        if quality_score['level'] == 'premium':
            actions.append('📞 התקשר מיד - ליד איכותי')
        elif quality_score['level'] == 'good':
            actions.append('📩 שלח SMS מותאם אישית')
        elif quality_score['level'] == 'basic':
            actions.append('📧 שלח אימייל מידע כללי')
        else:
            actions.append('🔍 אסוף מידע נוסף לפני פנייה')
        
        # פעולות לפי קטגוריה
        category_data = self.business_categories.get(business_match.category)
        if category_data:
            actions.append(f'🏷️ הקצה למותג: {category_data["title"]}')
        
        # פעולות נוספות
        if not lead.email:
            actions.append('📧 חפש כתובת אימייל')
        
        if not _get_location_text(lead):
            actions.append('📍 אתר כתובת מדויקת')
        
        return actions

    def categorize_all_leads(self, limit: Optional[int] = None) -> Dict:
        """סיווג לידים שצריכים סיווג (לא מסווגים או כלליים)"""
        # בחירת לידים שצריכים סיווג: business_category ריק, NULL או 'general'
        query = Lead.query.filter(
            db.or_(
                Lead.business_category.is_(None),
                Lead.business_category == '',
                Lead.business_category == 'general'
            )
        ).order_by(Lead.created_at.desc())  # חדשים ראשון
        
        if limit:
            query = query.limit(_to_int(limit))
        
        leads = query.all()
        results = []
        categories_summary = defaultdict(int)
        
        logger.info(f"מתחיל סיווג {len(leads)} לידים שטרם מסווגים...")
        
        for lead in leads:
            result = self.categorize_lead(lead)
            results.append(result)
            categories_summary[result['business_category']] += 1
        
        return {
            'total_leads': len(results),
            'categorized_leads': results,
            'categories_summary': dict(categories_summary),
            'timestamp': datetime.utcnow().isoformat()
        }

    def update_lead_categories(self, apply_changes: bool = False, batch_size: int = 25):
        """עדכון קטגוריות בבסיס הנתונים בבאצ'ים קטנים"""
        # עבודה בבאצ'ים קטנים כדי להימנע מטיימאאוט
        results = self.categorize_all_leads(limit=batch_size)
        updated_count = 0
        
        logger.info(f"מעדכן {len(results['categorized_leads'])} לידים בבאצ' של {batch_size}")
        
        for result in results['categorized_leads']:
            if 'error' in result:
                continue
            
            lead = Lead.query.get(result['lead_id'])
            if lead:
                # עדכון קטגוריה עסקית
                if result['category_confidence'] > 0.3:  # רף בטחון מינימלי
                    old_category = lead.business_category
                    lead.business_category = result['business_category']
                    
                    # עדכון brand_id לפי הקטגוריה החדשה
                    category_data = self.business_categories.get(result['business_category'])
                    if category_data and category_data.get('brand_code'):
                        brand_code = category_data['brand_code']
                        # חיפוש המותג לפי הקוד
                        brand = Brand.query.filter_by(code=brand_code, is_active=True).first()
                        if brand:
                            old_brand_id = lead.brand_id
                            lead.brand_id = brand.id
                            logger.info(f"ליד #{lead.id} הוקצה למותג '{brand.name}' (קוד: {brand_code})")
                    
                    # עדכון מידע נוסף ב-custom_fields
                    if not lead.custom_fields:
                        lead.custom_fields = {}
                    
                    lead.custom_fields.update({
                        'category_confidence': result['category_confidence'],
                        'quality_score': result['quality_score'],
                        'priority': result['priority'],
                        'region': result['region'],
                        'potential_score': result['potential_score'],
                        'categorized_at': datetime.utcnow().isoformat(),
                        'old_category': old_category,
                        'assigned_brand_code': category_data.get('brand_code') if category_data else None
                    })
                    
                    if apply_changes:
                        db.session.add(lead)
                        updated_count += 1
                        
                        if updated_count % 50 == 0:
                            db.session.commit()
                            logger.info(f"עודכנו {updated_count} לידים...")
        
        if apply_changes:
            db.session.commit()
            logger.info(f"סיום עדכון: {updated_count} לידים עודכנו")
        
        return {
            'analyzed': len(results['categorized_leads']),
            'updated': updated_count if apply_changes else 0,
            'preview_mode': not apply_changes
        }


def run_categorization_analysis():
    """הפעלת ניתוח סיווג"""
    system = LeadCategorizationSystem()
    
    print("🔍 מתחיל ניתוח סיווג לידים...")
    results = system.categorize_all_leads(limit=20)  # בדיקה על 20 לידים ראשונים
    
    print(f"\n📊 סיכום ניתוח {results['total_leads']} לידים:")
    print("=" * 50)
    
    for category, count in results['categories_summary'].items():
        category_name = system.business_categories.get(category, {}).get('title', category)
        print(f"{category_name}: {count} לידים")
    
    print("\n🔎 דוגמאות מפורטות:")
    print("=" * 50)
    
    for result in results['categorized_leads'][:5]:  # 5 דוגמאות ראשונות
        if 'error' not in result:
            print(f"\nליד #{result['lead_id']}:")
            print(f"  קטגוריה: {result['business_category']} ({result['category_confidence']:.1%})")
            print(f"  איכות: {result['quality_level']} ({result['quality_score']}/100)")
            print(f"  עדיפות: {result['priority']}")
            print(f"  פוטנציאל: {result['potential_score']}/100")
            if result['matched_keywords']:
                print(f"  מילות מפתח: {', '.join(result['matched_keywords'][:3])}")
    
    return results


if __name__ == "__main__":
    run_categorization_analysis()