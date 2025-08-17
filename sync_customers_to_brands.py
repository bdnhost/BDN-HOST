#!/usr/bin/env python3
"""
סנכרון לקוחות למותגים - וידוא שכל לקוח מחובר למותג מתאים
"""

import logging
from app import app, db
from models import Customer, Brand

def sync_customers_to_brands():
    """סנכרון לקוחות למותגים על בסיס business_category"""
    
    with app.app_context():
        # בדיקה כמה לקוחות ללא מותג
        customers_without_brand = Customer.query.filter_by(brand_id=None).all()
        print(f"לקוחות ללא מותג: {len(customers_without_brand)}")
        
        # מיפוי קטגוריות עסקיות למותגים
        category_to_brand = {}
        
        # טען את כל המותגים
        brands = Brand.query.all()
        print(f"מותגים זמינים: {len(brands)}")
        
        for brand in brands:
            print(f"- {brand.name} (קוד: {brand.code})")
            
            # מיפוי לפי קטגוריות עסקיות נפוצות
            if brand.code == 'bdnhost':
                category_to_brand['web_development'] = brand.id
                category_to_brand['general'] = brand.id
            elif brand.code == 'real_estate':
                category_to_brand['real_estate'] = brand.id
                category_to_brand['נדל"ן'] = brand.id
            elif brand.code == 'education':
                category_to_brand['education'] = brand.id
                category_to_brand['הדרכות'] = brand.id
        
        print(f"מיפוי קטגוריות למותגים: {category_to_brand}")
        
        # עדכן לקוחות ללא מותג
        updated_count = 0
        for customer in customers_without_brand:
            brand_id = None
            
            # נסה לקשר לפי business_category
            if customer.business_category and customer.business_category in category_to_brand:
                brand_id = category_to_brand[customer.business_category]
            else:
                # ברירת מחדל - מותג ראשון (בדרך כלל BDNHOST)
                default_brand = Brand.query.first()
                if default_brand:
                    brand_id = default_brand.id
            
            if brand_id:
                customer.brand_id = brand_id
                updated_count += 1
                print(f"עודכן לקוח {customer.name} (ID: {customer.id}) למותג ID: {brand_id}")
        
        # שמור שינויים
        try:
            db.session.commit()
            print(f"✅ סנכרון הושלם בהצלחה! עודכנו {updated_count} לקוחות")
        except Exception as e:
            db.session.rollback()
            print(f"❌ שגיאה בשמירה: {str(e)}")
        
        # סטטיסטיקות סופיות
        customers_with_brand = Customer.query.filter(Customer.brand_id.isnot(None)).count()
        total_customers = Customer.query.count()
        print(f"לקוחות עם מותג: {customers_with_brand}/{total_customers}")
        
        # בדיקת דוגמאות
        print("\nדוגמאות לקוחות עם מותגים:")
        sample_customers = Customer.query.filter(Customer.brand_id.isnot(None)).limit(5).all()
        for customer in sample_customers:
            brand_name = customer.brand.name if customer.brand else "ללא מותג"
            print(f"- {customer.name} -> {brand_name}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sync_customers_to_brands()