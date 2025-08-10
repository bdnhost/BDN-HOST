"""
מחולל חיפוש חכם - Intelligent Search Generator
יוצר פרמטרי חיפוש אוטומטיים על בסיס המותגים, המוצרים והשירותים הקיימים במערכת
"""

import logging
from typing import List, Dict, Any
from models import Product, Brand, LandingPage, db
from sqlalchemy import text

logger = logging.getLogger(__name__)

class IntelligentSearchGenerator:
    """מחולל חיפושים חכם המבוסס על הנתונים הקיימים במערכת"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_search_queries_for_category(self, business_category: str) -> List[str]:
        """יוצר שאילתות חיפוש מותאמות לקטגוריה עסקית ספציפית"""
        queries = []
        
        try:
            # חיפוש מותגים ומוצרים לקטגוריה זו
            brand = Brand.query.filter_by(code=business_category).first()
            products = Product.query.filter_by(business_category=business_category, is_active=True).all()
            
            if brand:
                # שאילתות מבוססות מותג
                queries.extend(self._generate_brand_based_queries(brand))
            
            if products:
                # שאילתות מבוססות מוצרים
                queries.extend(self._generate_product_based_queries(products))
            
            # שאילתות כלליות לקטגוריה
            queries.extend(self._generate_category_queries(business_category))
            
        except Exception as e:
            self.logger.error(f"Error generating queries for category {business_category}: {str(e)}")
            
        return list(set(queries))  # הסרת כפילויות
    
    def generate_comprehensive_search_queries(self) -> Dict[str, List[str]]:
        """יוצר שאילתות חיפוש מקיפות לכל הקטגוריות"""
        all_queries = {}
        
        # קטגוריות עסקיות עיקריות
        categories = ['bdnhost', 'real_estate', 'education', 'digital_marketing']
        
        for category in categories:
            all_queries[category] = self.generate_search_queries_for_category(category)
            
        return all_queries
    
    def _generate_brand_based_queries(self, brand: Brand) -> List[str]:
        """יוצר שאילתות מבוססות מותג"""
        queries = []
        
        # שאילתות בסיס
        if brand.name:
            queries.append(f"{brand.name}")
            queries.append(f"חברת {brand.name}")
        
        # שאילתות מבוססות התמחויות
        if brand.specialties:
            for specialty in brand.specialties:
                queries.append(f"{specialty}")
                queries.append(f"שירותי {specialty}")
        
        # שאילתות מבוססות מילות מפתח
        if brand.keywords:
            queries.extend(brand.keywords)
        
        # שאילתות מבוססות תעשיה
        if brand.industry:
            queries.append(f"{brand.industry}")
            queries.append(f"חברות {brand.industry}")
        
        return queries
    
    def _generate_product_based_queries(self, products: List[Product]) -> List[str]:
        """יוצר שאילתות מבוססות מוצרים"""
        queries = []
        
        for product in products:
            # שאילתות מבוססות שם מוצר
            queries.append(product.name)
            queries.append(f"שירותי {product.name}")
            
            # שאילתות מבוססות תגיות
            if product.tags:
                queries.extend(product.tags)
            
            # שאילתות מבוססות מילות מפתח
            if product.keywords:
                queries.extend(product.keywords)
            
            # שאילתות מבוססות תכונות
            if product.features:
                for feature in product.features:
                    if isinstance(feature, str):
                        queries.append(feature)
        
        return queries
    
    def _generate_category_queries(self, business_category: str) -> List[str]:
        """יוצר שאילתות כלליות לקטגוריה"""
        category_queries = {
            'bdnhost': [
                'פיתוח אתרים',
                'בניית אתר אינטרנט',
                'חברת פיתוח',
                'מפתח אתרים',
                'עיצוב אתרים',
                'אתר וורדפרס',
                'אתר למכירה',
                'אתר לעסק',
                'דומיין ואחסון',
                'שירותי אינטרנט'
            ],
            'real_estate': [
                'נדל"ן',
                'מתווך נדל"ן',
                'קניית דירה',
                'השכרת נכסים',
                'יזם נדל"ן',
                'השקעות נדל"ן',
                'שיווק נכסים',
                'מכירת דירה',
                'ניהול נכסים',
                'הערכת שווי'
            ],
            'education': [
                'הדרכות',
                'קורסים מקצועיים',
                'הכשרה',
                'ייעוץ עסקי',
                'הדרכת צוותים',
                'פיתוח מקצועי',
                'ליווי עסקי',
                'מנטורינג',
                'הדרכות טכנולוגיה',
                'קורס פיתוח'
            ],
            'digital_marketing': [
                'שיווק דיגיטלי',
                'פרסום בגוגל',
                'ניהול מדיה חברתית',
                'קידום אתרים',
                'פייסבוק אדס',
                'גוגל אדס',
                'שיווק ברשתות',
                'יצירת תוכן',
                'מומחה שיווק',
                'אסטרטגיית שיווק'
            ]
        }
        
        return category_queries.get(business_category, [])
    
    def get_target_audience_queries(self, business_category: str) -> List[str]:
        """יוצר שאילתות ממוקדות קהל יעד"""
        audience_queries = {
            'bdnhost': [
                'סטארטאפ צריך אתר',
                'עסק חדש אתר אינטרנט',
                'חנות אונליין',
                'עורך דין צריך אתר',
                'רופא פרטי אתר',
                'מסעדה אתר הזמנות'
            ],
            'real_estate': [
                'רוצה לקנות דירה',
                'מחפש דירה להשכרה',
                'משקיע נדל"ן',
                'זוג צעיר דירה ראשונה',
                'משפחה מחפשת בית'
            ],
            'education': [
                'רוצה ללמוד פיתוח',
                'הכשרה טכנולוגית',
                'שדרוג מקצועי',
                'קורס למתחילים',
                'ייעוץ קריירה'
            ],
            'digital_marketing': [
                'עסק צריך יותר לקוחות',
                'משיכת קהל ברשת',
                'הגדלת מכירות',
                'בניית מותג',
                'פרסום יעיל'
            ]
        }
        
        return audience_queries.get(business_category, [])
    
    def generate_smart_search_suggestions(self, selected_categories: List[str]) -> Dict[str, Any]:
        """יוצר הצעות חיפוש חכמות על בסיס הקטגוריות שנבחרו"""
        suggestions = {
            'primary_queries': [],
            'audience_queries': [],
            'competitive_queries': [],
            'trending_queries': [],
            'estimated_results': 0
        }
        
        for category in selected_categories:
            # שאילתות עיקריות
            primary = self.generate_search_queries_for_category(category)
            suggestions['primary_queries'].extend(primary[:5])  # 5 הטובות ביותר
            
            # שאילתות קהל יעד
            audience = self.get_target_audience_queries(category)
            suggestions['audience_queries'].extend(audience[:3])  # 3 הטובות ביותר
            
            # הערכת תוצאות
            suggestions['estimated_results'] += len(primary) * 10  # הערכה גסה
        
        # הוספת שאילתות תחרותיות
        suggestions['competitive_queries'] = self._generate_competitive_queries(selected_categories)
        
        # שאילתות טרנדיות
        suggestions['trending_queries'] = self._generate_trending_queries(selected_categories)
        
        return suggestions
    
    def _generate_competitive_queries(self, categories: List[str]) -> List[str]:
        """יוצר שאילתות לניתוח תחרות"""
        competitive = []
        
        for category in categories:
            if category == 'bdnhost':
                competitive.extend(['מתחרה פיתוח אתרים', 'חברת אינטרנט מקומית'])
            elif category == 'real_estate':
                competitive.extend(['מתווכי נדל"ן באזור', 'חברת נדל"ן מקומית'])
            elif category == 'education':
                competitive.extend(['מרכז הדרכה', 'יועץ עסקי באזור'])
            elif category == 'digital_marketing':
                competitive.extend(['משרד פרסום', 'מומחה שיווק דיגיטלי'])
                
        return competitive
    
    def _generate_trending_queries(self, categories: List[str]) -> List[str]:
        """יוצר שאילתות טרנדיות ומעודכנות"""
        trending = []
        
        for category in categories:
            if category == 'bdnhost':
                trending.extend(['בינה מלאכותית לעסק', 'אתר רספונסיבי', 'אתר עם צ\'אטבוט'])
            elif category == 'real_estate':
                trending.extend(['נדל"ן דיגיטלי', 'השקעה חכמה', 'נדל"ן ירוק'])
            elif category == 'education':
                trending.extend(['למידה דיגיטלית', 'הדרכה מרחוק', 'סקילים חדשים'])
            elif category == 'digital_marketing':
                trending.extend(['שיווק בטיקטוק', 'AI בשיווק', 'וידאו מרקטינג'])
                
        return trending