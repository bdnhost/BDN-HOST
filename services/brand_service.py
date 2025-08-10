"""
Brand Service - שירות ניהול מותגים
מספק פונקציות לניהול מותגים וקטגוריות שירותים
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional
from app import db
from models import Brand, ServiceCategory

logger = logging.getLogger(__name__)

class BrandService:
    """שירות ניהול מותגים"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def initialize_default_brands(self) -> bool:
        """אתחול מותגים ברירת מחדל"""
        try:
            # בדיקה אם המותגים כבר קיימים
            existing_brands = Brand.query.count()
            if existing_brands > 0:
                logger.info("Brands already exist, skipping initialization")
                return True
            
            # יצירת מותגים ברירת מחדל
            brands_data = [
                {
                    'name': 'BDNHOST',
                    'code': 'bdnhost',
                    'description': 'פיתוח אתרים ואפליקציות בינה מלאכותית',
                    'primary_color': '#1e3a8a',
                    'secondary_color': '#3b82f6',
                    'contact_email': 'info@bdnhost.net',
                    'contact_phone': '0532062346',
                    'website_url': 'https://bdnhost.net'
                },
                {
                    'name': 'הדרכות',
                    'code': 'education',
                    'description': 'הדרכות מקצועיות וקורסים',
                    'primary_color': '#059669',
                    'secondary_color': '#10b981',
                    'contact_email': 'info@training.co.il',
                    'contact_phone': '0532062346',
                    'website_url': 'https://training.co.il'
                },
                {
                    'name': 'נדל"ן בכפר',
                    'code': 'real_estate',
                    'description': 'שירותי נדל"ן וניהול נכסים',
                    'primary_color': '#dc2626',
                    'secondary_color': '#ef4444',
                    'contact_email': 'info@nadlan-bakfar.co.il',
                    'contact_phone': '0532062346',
                    'website_url': 'https://nadlan-bakfar.co.il'
                }
            ]
            
            created_brands = []
            for brand_data in brands_data:
                brand = Brand(**brand_data)
                db.session.add(brand)
                created_brands.append(brand)
            
            db.session.commit()
            
            # יצירת קטגוריות שירותים לכל מותג
            self._create_default_categories(created_brands)
            
            logger.info(f"Successfully created {len(created_brands)} default brands")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing default brands: {str(e)}")
            db.session.rollback()
            return False
    
    def _create_default_categories(self, brands: List[Brand]) -> None:
        """יצירת קטגוריות שירותים ברירת מחדל"""
        categories_by_brand = {
            'bdnhost': [
                {'name': 'אתרי אינטרנט', 'description': 'פיתוח אתרים רספונסיביים', 'icon': 'fa-globe', 'sort_order': 1},
                {'name': 'אפליקציות', 'description': 'פיתוח אפליקציות מובייל ודסקטופ', 'icon': 'fa-mobile', 'sort_order': 2},
                {'name': 'בינה מלאכותית', 'description': 'פתרונות AI ואוטומציה', 'icon': 'fa-brain', 'sort_order': 3},
                {'name': 'מסחר אלקטרוני', 'description': 'חנויות אונליין', 'icon': 'fa-shopping-cart', 'sort_order': 4},
                {'name': 'ייעוץ טכנולוגי', 'description': 'ייעוץ וליווי טכנולוגי', 'icon': 'fa-lightbulb', 'sort_order': 5}
            ],
            'education': [
                {'name': 'הדרכות פרטיות', 'description': 'הדרכות מותאמות אישית', 'icon': 'fa-user-graduate', 'sort_order': 1},
                {'name': 'קורסים קבוצתיים', 'description': 'קורסים לקבוצות וארגונים', 'icon': 'fa-users', 'sort_order': 2},
                {'name': 'סדנאות', 'description': 'סדנאות מקצועיות', 'icon': 'fa-tools', 'sort_order': 3},
                {'name': 'הדרכות אונליין', 'description': 'הדרכות מרחוק', 'icon': 'fa-video', 'sort_order': 4},
                {'name': 'חומרי הכשרה', 'description': 'הכנת חומרים לימודיים', 'icon': 'fa-book', 'sort_order': 5}
            ],
            'real_estate': [
                {'name': 'מכירת נכסים', 'description': 'שירותי מכירה', 'icon': 'fa-home', 'sort_order': 1},
                {'name': 'השכרת נכסים', 'description': 'שירותי השכרה', 'icon': 'fa-key', 'sort_order': 2},
                {'name': 'ניהול נכסים', 'description': 'ניהול וטיפוח נכסים', 'icon': 'fa-building', 'sort_order': 3},
                {'name': 'הערכת שווי', 'description': 'שירותי הערכה', 'icon': 'fa-calculator', 'sort_order': 4},
                {'name': 'ייעוץ נדל"ני', 'description': 'ייעוץ מקצועי', 'icon': 'fa-handshake', 'sort_order': 5}
            ]
        }
        
        try:
            for brand in brands:
                if brand.code in categories_by_brand:
                    for category_data in categories_by_brand[brand.code]:
                        category = ServiceCategory(
                            brand_id=brand.id,
                            **category_data
                        )
                        db.session.add(category)
            
            db.session.commit()
            logger.info("Successfully created default service categories")
            
        except Exception as e:
            logger.error(f"Error creating default categories: {str(e)}")
            db.session.rollback()
    
    def get_all_brands(self) -> List[Brand]:
        """מחזיר את כל המותגים הפעילים"""
        return Brand.query.filter_by(is_active=True).order_by(Brand.name).all()
    
    def get_brand_by_code(self, code: str) -> Optional[Brand]:
        """מחזיר מותג לפי קוד"""
        return Brand.query.filter_by(code=code, is_active=True).first()
    
    def get_brand_by_id(self, brand_id: int) -> Optional[Brand]:
        """מחזיר מותג לפי ID"""
        return Brand.query.filter_by(id=brand_id, is_active=True).first()
    
    def create_brand(self, brand_data: Dict) -> Optional[Brand]:
        """יצירת מותג חדש"""
        try:
            brand = Brand(**brand_data)
            db.session.add(brand)
            db.session.commit()
            
            logger.info(f"Brand {brand.name} created successfully")
            return brand
            
        except Exception as e:
            logger.error(f"Error creating brand: {str(e)}")
            db.session.rollback()
            return None
    
    def update_brand(self, brand_id: int, brand_data: Dict) -> Optional[Brand]:
        """עדכון מותג קיים"""
        try:
            brand = Brand.query.get(brand_id)
            if not brand:
                logger.error(f"Brand {brand_id} not found")
                return None
            
            for key, value in brand_data.items():
                if hasattr(brand, key):
                    setattr(brand, key, value)
            
            db.session.commit()
            
            logger.info(f"Brand {brand.name} updated successfully")
            return brand
            
        except Exception as e:
            logger.error(f"Error updating brand {brand_id}: {str(e)}")
            db.session.rollback()
            return None
    
    def delete_brand(self, brand_id: int) -> bool:
        """מחיקת מותג (soft delete)"""
        try:
            brand = Brand.query.get(brand_id)
            if not brand:
                logger.error(f"Brand {brand_id} not found")
                return False
            
            brand.is_active = False
            db.session.commit()
            
            logger.info(f"Brand {brand.name} deleted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting brand {brand_id}: {str(e)}")
            db.session.rollback()
            return False
    
    def get_brand_categories(self, brand_id: int) -> List[ServiceCategory]:
        """מחזיר קטגוריות שירותים עבור מותג"""
        return ServiceCategory.query.filter_by(
            brand_id=brand_id, 
            is_active=True
        ).order_by(ServiceCategory.sort_order, ServiceCategory.name).all()

# Global service instance
brand_service = BrandService()

# Export functions for backward compatibility
def get_all_brands():
    """מחזיר את כל המותגים הפעילים"""
    return brand_service.get_all_brands()

def get_brand_by_code(code: str):
    """מחזיר מותג לפי קוד"""
    return brand_service.get_brand_by_code(code)

def get_brand_by_id(brand_id: int):
    """מחזיר מותג לפי ID"""
    return brand_service.get_brand_by_id(brand_id)