#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
מיגרציה להקצאת מותגים ללידים, לקוחות וקמפיינים קיימים
עדכון שדות brand_id על סמך business_category הקיים
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Brand, Lead, Customer, Campaign
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_brand_mapping():
    """מיפוי בין business_category לבין brand_id"""
    mapping = {}
    
    with app.app_context():
        try:
            brands = Brand.query.all()
            
            # יצירת מיפוי לפי קודי המותגים
            category_to_brand = {
                'bdnhost': None,
                'web_development': None,
                'education': None,
                'real_estate': None,
                'digital_marketing': None,
                'general': None
            }
            
            # מיפוי המותגים
            for brand in brands:
                if brand.code == 'bdnhost':
                    category_to_brand['bdnhost'] = brand.id
                    category_to_brand['web_development'] = brand.id  # BDNHOST עושה גם פיתוח אתרים
                    category_to_brand['general'] = brand.id  # ברירת מחדל ל-BDNHOST
                elif brand.code == 'education':
                    category_to_brand['education'] = brand.id
                elif brand.code == 'real_estate':
                    category_to_brand['real_estate'] = brand.id
                elif brand.code == 'digital_marketing':
                    category_to_brand['digital_marketing'] = brand.id
            
            logger.info(f"מיפוי מותגים: {category_to_brand}")
            return category_to_brand
            
        except Exception as e:
            logger.error(f"שגיאה ביצירת מיפוי מותגים: {str(e)}")
            return {}

def migrate_leads_brands():
    """הקצאת מותגים ללידים קיימים"""
    
    brand_mapping = get_brand_mapping()
    if not brand_mapping:
        logger.error("לא ניתן ליצור מיפוי מותגים")
        return False
    
    try:
        leads = Lead.query.filter(Lead.brand_id.is_(None)).all()
        updated_count = 0
        
        logger.info(f"מתחיל מיגרציה של {len(leads)} לידים")
        
        for lead in leads:
            brand_id = None
            
            # נסה להקצות מותג לפי business_category
            if lead.business_category and lead.business_category in brand_mapping:
                brand_id = brand_mapping[lead.business_category]
            
            # אם לא נמצא, תן ברירת מחדל ל-BDNHOST
            if not brand_id:
                brand_id = brand_mapping.get('general')
            
            if brand_id:
                lead.brand_id = brand_id
                updated_count += 1
                logger.info(f"ליד #{lead.id} ({lead.name or 'ללא שם'}) הוקצה למותג #{brand_id}")
        
        db.session.commit()
        logger.info(f"✅ הסתיים עדכון {updated_count} לידים")
        return True
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"שגיאה במיגרציית לידים: {str(e)}")
        return False

def migrate_customers_brands():
    """הקצאת מותגים ללקוחות קיימים"""
    
    brand_mapping = get_brand_mapping()
    if not brand_mapping:
        logger.error("לא ניתן ליצור מיפוי מותגים")
        return False
    
    try:
        customers = Customer.query.filter(Customer.brand_id.is_(None)).all()
        updated_count = 0
        
        logger.info(f"מתחיל מיגרציה של {len(customers)} לקוחות")
        
        for customer in customers:
            brand_id = None
            
            # נסה להקצות מותג לפי business_category
            if customer.business_category and customer.business_category in brand_mapping:
                brand_id = brand_mapping[customer.business_category]
            
            # אם לא נמצא, תן ברירת מחדל ל-BDNHOST
            if not brand_id:
                brand_id = brand_mapping.get('general')
            
            if brand_id:
                customer.brand_id = brand_id
                updated_count += 1
                logger.info(f"לקוח #{customer.id} ({customer.name}) הוקצה למותג #{brand_id}")
        
        db.session.commit()
        logger.info(f"✅ הסתיים עדכון {updated_count} לקוחות")
        return True
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"שגיאה במיגרציית לקוחות: {str(e)}")
        return False

def migrate_campaigns_brands():
    """הקצאת מותגים לקמפיינים קיימים"""
    
    brand_mapping = get_brand_mapping()
    if not brand_mapping:
        logger.error("לא ניתן ליצור מיפוי מותגים")
        return False
    
    try:
        campaigns = Campaign.query.filter(Campaign.brand_id.is_(None)).all()
        updated_count = 0
        
        logger.info(f"מתחיל מיגרציה של {len(campaigns)} קמפיינים")
        
        for campaign in campaigns:
            brand_id = None
            
            # נסה להקצות מותג לפי campaign_type
            if campaign.campaign_type and campaign.campaign_type in brand_mapping:
                brand_id = brand_mapping[campaign.campaign_type]
            
            # אם לא נמצא, תן ברירת מחדל ל-BDNHOST
            if not brand_id:
                brand_id = brand_mapping.get('general')
            
            if brand_id:
                campaign.brand_id = brand_id
                updated_count += 1
                logger.info(f"קמפיין #{campaign.id} ({campaign.name}) הוקצה למותג #{brand_id}")
        
        db.session.commit()
        logger.info(f"✅ הסתיים עדכון {updated_count} קמפיינים")
        return True
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"שגיאה במיגרציית קמפיינים: {str(e)}")
        return False

def main():
    """הפעלת המיגרציה המלאה"""
    
    with app.app_context():
        print("🚀 מתחיל מיגרציה של קשרי מותגים")
        print("="*50)
        
        success_count = 0
        
        # מיגרציית לידים
        print("📋 מיגרציית לידים...")
        if migrate_leads_brands():
            success_count += 1
            print("✅ מיגרציית לידים הושלמה בהצלחה")
        else:
            print("❌ מיגרציית לידים נכשלה")
        
        print()
        
        # מיגרציית לקוחות
        print("👥 מיגרציית לקוחות...")
        if migrate_customers_brands():
            success_count += 1
            print("✅ מיגרציית לקוחות הושלמה בהצלחה")
        else:
            print("❌ מיגרציית לקוחות נכשלה")
        
        print()
        
        # מיגרציית קמפיינים
        print("📢 מיגרציית קמפיינים...")
        if migrate_campaigns_brands():
            success_count += 1
            print("✅ מיגרציית קמפיינים הושלמה בהצלחה")
        else:
            print("❌ מיגרציית קמפיינים נכשלה")
        
        print()
        print("="*50)
        print(f"🎯 סיכום: {success_count}/3 מיגרציות הושלמו בהצלחה")
        
        if success_count == 3:
            print("🎉 המיגרציה הושלמה בהצלחה! כל הרשומות מקושרות למותגים.")
            return 0
        else:
            print("⚠️  חלק מהמיגרציות נכשלו. בדוק את הלוגים לפרטים.")
            return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)