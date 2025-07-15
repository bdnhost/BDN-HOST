#!/usr/bin/env python3
"""
אתחול מוצרים ושירותים ברירת מחדל
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from services.brand_service import brand_service
from services.product_service import product_service
from models import Brand, Product, ProductCategory

def init_default_products():
    """אתחול מוצרים ושירותים ברירת מחדל"""
    with app.app_context():
        try:
            # אתחול מותגים
            print("מאתחל מותגים...")
            brand_service.initialize_default_brands()
            
            # קבלת המותגים
            brands = brand_service.get_all_brands()
            print(f"נמצאו {len(brands)} מותגים")
            
            # יצירת מוצרים ברירת מחדל לכל מותג
            for brand in brands:
                print(f"יוצר מוצרים עבור {brand.name}...")
                
                if brand.code == 'bdnhost':
                    create_bdnhost_products(brand)
                elif brand.code == 'education':
                    create_education_products(brand)
                elif brand.code == 'real_estate':
                    create_real_estate_products(brand)
            
            print("✅ אתחול המוצרים הושלם בהצלחה")
            
        except Exception as e:
            print(f"❌ שגיאה באתחול המוצרים: {str(e)}")
            import traceback
            traceback.print_exc()

def create_bdnhost_products(brand):
    """יצירת מוצרים לBDNHOST"""
    products = [
        {
            'name': 'אתר תדמית בסיסי',
            'description': 'אתר תדמית מקצועי עם עמודי תוכן בסיסיים',
            'short_description': 'אתר תדמית מקצועי',
            'sku': 'BDN-BASIC-001',
            'price': 2500,
            'category': ProductCategory.WEB_DEVELOPMENT,
            'business_category': 'web_development',
            'brand_id': brand.id,
            'duration': '2-3 שבועות',
            'complexity': 'simple',
            'delivery_time': '14 ימי עבודה',
            'features': ['עיצוב רספונסיבי', 'SEO בסיסי', 'טופס יצירת קשר', 'גלריית תמונות'],
            'specifications': {'pages': 5, 'languages': 1, 'cms': 'WordPress'},
            'requirements': {'content': 'טקסטים ותמונות מהלקוח', 'domain': 'דרוש דומיין'},
            'tags': ['אתר', 'תדמית', 'בסיסי', 'wordpress'],
            'keywords': ['אתר תדמית', 'אתר בסיסי', 'עיצוב אתרים'],
            'is_service': True,
            'is_featured': True,
            'is_popular': True,
            'sort_order': 1
        },
        {
            'name': 'אתר מסחר אלקטרוני',
            'description': 'חנות אונליין מלאה עם מערכת תשלומים ומלאי',
            'short_description': 'חנות אונליין מלאה',
            'sku': 'BDN-ECOM-001',
            'price': 8000,
            'category': ProductCategory.WEB_DEVELOPMENT,
            'business_category': 'web_development',
            'brand_id': brand.id,
            'duration': '4-6 שבועות',
            'complexity': 'complex',
            'delivery_time': '28 ימי עבודה',
            'features': ['מערכת תשלומים', 'ניהול מלאי', 'עגלת קניות', 'פאנל ניהול'],
            'specifications': {'products': 'ללא הגבלה', 'payment': 'PayPal, אשראי', 'shipping': 'מוכן'},
            'requirements': {'products': 'קטלוג מוצרים', 'payment': 'חשבון תשלומים'},
            'tags': ['חנות', 'מסחר', 'אונליין', 'woocommerce'],
            'keywords': ['חנות אונליין', 'מסחר אלקטרוני', 'עגלת קניות'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 2
        },
        {
            'name': 'אפליקציה מותאמת אישית',
            'description': 'פיתוח אפליקציית ווב או מובייל לפי דרישות מיוחדות',
            'short_description': 'אפליקציה מותאמת אישית',
            'sku': 'BDN-APP-001',
            'price': 15000,
            'category': ProductCategory.WEB_DEVELOPMENT,
            'business_category': 'web_development',
            'brand_id': brand.id,
            'duration': '2-4 חודשים',
            'complexity': 'complex',
            'delivery_time': '60 ימי עבודה',
            'features': ['פיתוח מותאם', 'מסד נתונים', 'ממשק משתמש', 'API'],
            'specifications': {'platform': 'Web/Mobile', 'database': 'MySQL/PostgreSQL'},
            'requirements': {'specs': 'מפרט מפורט', 'design': 'עיצוב UI/UX'},
            'tags': ['אפליקציה', 'מותאמת', 'פיתוח', 'בינה מלאכותית'],
            'keywords': ['אפליקציה מותאמת', 'פיתוח תוכנה', 'AI'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 3
        },
        {
            'name': 'שילוב בינה מלאכותית',
            'description': 'הוספת יכולות AI לאתרים ואפליקציות קיימות',
            'short_description': 'שילוב AI באתרים',
            'sku': 'BDN-AI-001',
            'price': 12000,
            'category': ProductCategory.WEB_DEVELOPMENT,
            'business_category': 'web_development',
            'brand_id': brand.id,
            'duration': '3-5 שבועות',
            'complexity': 'complex',
            'delivery_time': '21 ימי עבודה',
            'features': ['ChatBot AI', 'עיבוד שפה טבעית', 'למידת מכונה', 'אוטומציה'],
            'specifications': {'ai_model': 'GPT/Custom', 'integration': 'API'},
            'requirements': {'data': 'נתונים לאימון', 'integration': 'גישה למערכת'},
            'tags': ['AI', 'בינה מלאכותית', 'chatbot', 'אוטומציה'],
            'keywords': ['בינה מלאכותית', 'AI', 'ChatBot', 'אוטומציה'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 4
        }
    ]
    
    for product_data in products:
        product = product_service.create_product(product_data)
        if product:
            print(f"  ✅ נוצר מוצר: {product.name}")
        else:
            print(f"  ❌ נכשל ביצירת מוצר: {product_data['name']}")

def create_education_products(brand):
    """יצירת מוצרים להדרכות"""
    products = [
        {
            'name': 'הדרכה פרטית',
            'description': 'הדרכה אישית מותאמת לצרכים ספציפיים',
            'short_description': 'הדרכה אישית מותאמת',
            'sku': 'EDU-PRIV-001',
            'price': 200,
            'pricing_type': 'hourly',
            'category': ProductCategory.EDUCATION,
            'business_category': 'education',
            'brand_id': brand.id,
            'duration': '1 שעה',
            'complexity': 'simple',
            'delivery_time': 'לפי תיאום',
            'features': ['הדרכה פרטית', 'תוכן מותאם', 'מעקב אישי', 'חומרי עזר'],
            'specifications': {'format': 'פרטי', 'duration': '60 דקות'},
            'requirements': {'level': 'כל הרמות', 'equipment': 'מחשב/סמארטפון'},
            'tags': ['הדרכה', 'פרטי', 'אישי', 'מותאם'],
            'keywords': ['הדרכה פרטית', 'שיעור פרטי', 'למידה אישית'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 1
        },
        {
            'name': 'קורס קבוצתי',
            'description': 'קורס מקצועי לקבוצה עד 15 משתתפים',
            'short_description': 'קורס מקצועי קבוצתי',
            'sku': 'EDU-GROUP-001',
            'price': 1200,
            'category': ProductCategory.EDUCATION,
            'business_category': 'education',
            'brand_id': brand.id,
            'duration': '8 מפגשים',
            'complexity': 'medium',
            'delivery_time': 'חודש',
            'features': ['קבוצה קטנה', 'חומרי לימוד', 'תעודה', 'תמיכה'],
            'specifications': {'participants': 'עד 15', 'sessions': 8},
            'requirements': {'min_participants': 5, 'equipment': 'מחשב'},
            'tags': ['קורס', 'קבוצה', 'מקצועי', 'תעודה'],
            'keywords': ['קורס קבוצתי', 'הכשרה מקצועית', 'קבוצה'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 2
        }
    ]
    
    for product_data in products:
        product = product_service.create_product(product_data)
        if product:
            print(f"  ✅ נוצר מוצר: {product.name}")
        else:
            print(f"  ❌ נכשל ביצירת מוצר: {product_data['name']}")

def create_real_estate_products(brand):
    """יצירת מוצרים לנדל"ן"""
    products = [
        {
            'name': 'שירותי מכירה',
            'description': 'שירות מכירת נכס מלא כולל שיווק ומו"מ',
            'short_description': 'שירות מכירת נכס',
            'sku': 'RE-SALE-001',
            'price': 15000,
            'pricing_type': 'custom',
            'category': ProductCategory.REAL_ESTATE,
            'business_category': 'real_estate',
            'brand_id': brand.id,
            'duration': '3-6 חודשים',
            'complexity': 'medium',
            'delivery_time': 'תלוי בשוק',
            'features': ['הערכת שווי', 'שיווק מקצועי', 'ליווי משפטי', 'מו"מ'],
            'specifications': {'commission': '2.5%', 'marketing': 'מלא'},
            'requirements': {'property': 'פרטי הנכס', 'docs': 'מסמכים'},
            'tags': ['מכירה', 'נכס', 'שיווק', 'מו"מ'],
            'keywords': ['מכירת נכס', 'שירותי מכירה', 'נדל"ן'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 1
        },
        {
            'name': 'ניהול נכסים',
            'description': 'ניהול מקצועי של נכסים להשכרה',
            'short_description': 'ניהול נכסים מקצועי',
            'sku': 'RE-MGMT-001',
            'price': 1500,
            'pricing_type': 'monthly',
            'category': ProductCategory.REAL_ESTATE,
            'business_category': 'real_estate',
            'brand_id': brand.id,
            'duration': 'חודשי',
            'complexity': 'medium',
            'delivery_time': 'מיידי',
            'features': ['גבייה', 'תחזוקה', 'ביטוחים', 'דיווחים'],
            'specifications': {'fee': '8% מהכנסות', 'response': '24/7'},
            'requirements': {'property': 'נכס מניב', 'insurance': 'ביטוח'},
            'tags': ['ניהול', 'נכסים', 'השכרה', 'תחזוקה'],
            'keywords': ['ניהול נכסים', 'נכסים מניבים', 'השכרה'],
            'is_service': True,
            'is_featured': True,
            'sort_order': 2
        }
    ]
    
    for product_data in products:
        product = product_service.create_product(product_data)
        if product:
            print(f"  ✅ נוצר מוצר: {product.name}")
        else:
            print(f"  ❌ נכשל ביצירת מוצר: {product_data['name']}")

if __name__ == '__main__':
    init_default_products()