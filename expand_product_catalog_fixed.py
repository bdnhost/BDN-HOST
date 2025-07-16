#!/usr/bin/env python3
"""
הרחבת קטלוג המוצרים והשירותים באופן דרמטי - גרסה מתוקנת
"""

import os
import sys
from datetime import datetime

# הוספת נתיב הפרויקט
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Brand, Product

def create_product_with_defaults(name, price, description, brand_id, **kwargs):
    """יצירת מוצר עם ברירות מחדל"""
    return Product(
        name=name,
        price=price,
        description=description,
        brand_id=brand_id,
        is_active=True,
        duration=kwargs.get("duration", 7),
        complexity=kwargs.get("complexity", "medium"),
        delivery_time=kwargs.get("delivery_time", 7),
        currency="ILS",
        pricing_type="fixed",
        tax_rate=17.0,
        is_service=True,
        sort_order=0
    )

def expand_bdnhost_products():
    """הרחבת מוצרי BDNHOST - פתרונות AI ואוטומציה"""
    brand = Brand.query.filter_by(name='BDNHOST פתרונות AI ואוטומציה').first()
    if not brand:
        print("❌ מותג BDNHOST לא נמצא")
        return
    
    # נבטל את המוצרים הישנים במקום למחוק אותם
    Product.query.filter_by(brand_id=brand.id).update({'is_active': False})
    
    # מוצרי AI ואוטומציה מתקדמים
    products = [
        {"name": "צ'אטבוט AI לאתר", "price": 1500, "description": "בוט חכם לשיחות עם לקוחות באתר", "duration": 5, "complexity": "medium"},
        {"name": "מערכת AI לניתוח נתונים", "price": 8000, "description": "ניתוח נתונים מתקדם עם בינה מלאכותית", "duration": 14, "complexity": "high"},
        {"name": "אפליקציית AI מותאמת אישית", "price": 15000, "description": "פתרון AI מותאם לצרכים עסקיים", "duration": 30, "complexity": "high"},
        {"name": "מערכת זיהוי תמונות", "price": 12000, "description": "זיהוי אוטומטי של תמונות ותכנים", "duration": 21, "complexity": "high"},
        {"name": "מערכת עיבוד שפה טבעית", "price": 10000, "description": "עיבוד וניתוח טקסט אוטומטי", "duration": 18, "complexity": "high"},
        {"name": "מערכת המלצות AI", "price": 6000, "description": "מערכת המלצות מותאמת אישית", "duration": 10, "complexity": "medium"},
        {"name": "מערכת חיזוי AI", "price": 9000, "description": "חיזוי מגמות ועסקיות", "duration": 15, "complexity": "high"},
        
        # פיתוח אתרים ואפליקציות
        {"name": "אתר תדמית בסיסי", "price": 2500, "description": "אתר תדמית מקצועי עם עיצוב מותאם", "duration": 7, "complexity": "low"},
        {"name": "אתר מתקדם עם CMS", "price": 5000, "description": "אתר מלא עם ניהול תוכן", "duration": 14, "complexity": "medium"},
        {"name": "חנות מקוונת", "price": 8000, "description": "חנות מקוונת מלאה עם תשלומים", "duration": 21, "complexity": "medium"},
        {"name": "אפליקציית מובייל", "price": 12000, "description": "אפליקציה למכשירים ניידים", "duration": 30, "complexity": "high"},
        {"name": "מערכת ניהול לקוחות CRM", "price": 10000, "description": "מערכת ניהול לקוחות מתקדמת", "duration": 21, "complexity": "medium"},
        {"name": "מערכת ERP עסקית", "price": 20000, "description": "מערכת ניהול משאבים עסקיים", "duration": 60, "complexity": "high"},
        {"name": "אתר רב-לשוני", "price": 7000, "description": "אתר תומך במספר שפות", "duration": 14, "complexity": "medium"},
        
        # אוטומציה ואינטגרציה
        {"name": "אוטומציה עסקית N8N", "price": 4000, "description": "אוטומציה של תהליכים עסקיים", "duration": 10, "complexity": "medium"},
        {"name": "אינטגרציה עם מערכות חיצוניות", "price": 6000, "description": "חיבור למערכות קיימות", "duration": 14, "complexity": "medium"},
        {"name": "מערכת דיווחים אוטומטית", "price": 5000, "description": "דיווחים אוטומטיים ולוחות בקרה", "duration": 12, "complexity": "medium"},
        {"name": "מערכת גיבוי אוטומטית", "price": 3000, "description": "גיבוי אוטומטי לנתונים", "duration": 5, "complexity": "low"},
        {"name": "מערכת ניטור ובקרה", "price": 4500, "description": "ניטור ביצועים בזמן אמת", "duration": 8, "complexity": "medium"},
        
        # אבטחה ותחזוקה
        {"name": "אבטחת מידע מתקדמת", "price": 8000, "description": "הגנה מתקדמת על מידע ומערכות", "duration": 14, "complexity": "high"},
        {"name": "תחזוקת מערכות שנתית", "price": 6000, "description": "תחזוקה ועדכונים שנתיים", "duration": 365, "complexity": "medium"},
        {"name": "בדיקות אבטחה", "price": 4000, "description": "בדיקות חדירה ואבטחה", "duration": 7, "complexity": "medium"},
        {"name": "הגנה מפני מתקפות", "price": 5000, "description": "הגנה מפני מתקפות סייבר", "duration": 10, "complexity": "high"},
        
        # שירותים מקצועיים
        {"name": "ייעוץ טכנולוגי", "price": 800, "description": "ייעוץ מקצועי בטכנולוגיות", "duration": 1, "complexity": "low"},
        {"name": "הדרכה טכנית", "price": 1200, "description": "הדרכה על מערכות וטכנולוגיות", "duration": 2, "complexity": "low"},
        {"name": "תמיכה טכנית שנתית", "price": 3600, "description": "תמיכה טכנית מלאה לשנה", "duration": 365, "complexity": "medium"},
        {"name": "אופטימיזציה לביצועים", "price": 3000, "description": "שיפור ביצועי מערכות", "duration": 5, "complexity": "medium"},
        {"name": "מיגרציה למערכות חדשות", "price": 7000, "description": "מעבר למערכות מתקדמות", "duration": 14, "complexity": "medium"},
        
        # מוצרים מתקדמים
        {"name": "מערכת blockchain", "price": 25000, "description": "פתרונות blockchain מותאמים", "duration": 60, "complexity": "high"},
        {"name": "מערכת IoT", "price": 15000, "description": "מערכת אינטרנט של הדברים", "duration": 30, "complexity": "high"},
        {"name": "מערכת VR/AR", "price": 18000, "description": "מציאות רבודה ווירטואלית", "duration": 40, "complexity": "high"},
        {"name": "מערכת machine learning", "price": 20000, "description": "מערכת למידת מכונה מתקדמת", "duration": 45, "complexity": "high"}
    ]
    
    for product_data in products:
        product = create_product_with_defaults(
            name=product_data["name"],
            price=product_data["price"],
            description=product_data["description"],
            brand_id=brand.id,
            duration=product_data.get("duration", 7),
            complexity=product_data.get("complexity", "medium")
        )
        db.session.add(product)
    
    db.session.commit()
    print(f"✅ הוספו {len(products)} מוצרים למותג BDNHOST")

def expand_training_products():
    """הרחבת מוצרי ההדרכות"""
    brand = Brand.query.filter_by(name='הדרכות').first()
    if not brand:
        print("❌ מותג הדרכות לא נמצא")
        return
    
    # נבטל את המוצרים הישנים במקום למחוק אותם
    Product.query.filter_by(brand_id=brand.id).update({'is_active': False})
    
    products = [
        # הדרכות טכנולוגיה
        {"name": "הדרכה פרטית בתכנות", "price": 200, "description": "הדרכה אישית בתכנות", "duration": 1, "complexity": "low"},
        {"name": "קורס Python מתחילים", "price": 800, "description": "קורס Python למתחילים", "duration": 30, "complexity": "medium"},
        {"name": "קורס JavaScript מתקדמים", "price": 1200, "description": "קורס JavaScript מתקדם", "duration": 45, "complexity": "medium"},
        {"name": "קורס בינה מלאכותית", "price": 1500, "description": "קורס מקיף בבינה מלאכותית", "duration": 60, "complexity": "high"},
        {"name": "קורס פיתוח אתרים", "price": 1000, "description": "קורס פיתוח אתרים מלא", "duration": 45, "complexity": "medium"},
        {"name": "קורס אפליקציות מובייל", "price": 1400, "description": "קורס פיתוח אפליקציות", "duration": 60, "complexity": "high"},
        {"name": "קורס אבטחת מידע", "price": 1600, "description": "קורס מקיף באבטחת מידע", "duration": 50, "complexity": "high"},
        {"name": "קורס DevOps", "price": 1800, "description": "קורס DevOps מתקדם", "duration": 55, "complexity": "high"},
        
        # הדרכות עסקיות
        {"name": "הדרכה בניהול פרויקטים", "price": 600, "description": "הדרכה בניהול פרויקטים", "duration": 14, "complexity": "medium"},
        {"name": "סדנת מנהיגות", "price": 800, "description": "סדנה לפיתוח מנהיגות", "duration": 21, "complexity": "medium"},
        {"name": "קורס שיווק דיגיטלי", "price": 900, "description": "קורס שיווק דיגיטלי מקיף", "duration": 30, "complexity": "medium"},
        {"name": "הדרכה בשירות לקוחות", "price": 500, "description": "הדרכה בשירות לקוחות מעולה", "duration": 7, "complexity": "low"},
        {"name": "סדנת מכירות", "price": 700, "description": "סדנה לשיפור מכירות", "duration": 14, "complexity": "medium"},
        {"name": "קורס יזמות", "price": 1100, "description": "קורס יזמות ויצירת עסקים", "duration": 40, "complexity": "medium"},
        
        # הדרכות מקצועיות
        {"name": "הדרכה בחשבונאות", "price": 600, "description": "הדרכה בחשבונאות בסיסית", "duration": 21, "complexity": "medium"},
        {"name": "קורס משאבי אנוש", "price": 800, "description": "קורס ניהול משאבי אנוש", "duration": 30, "complexity": "medium"},
        {"name": "הדרכה בלוגיסטיקה", "price": 700, "description": "הדרכה בניהול לוגיסטיקה", "duration": 21, "complexity": "medium"},
        {"name": "סדנת תקשורת", "price": 400, "description": "סדנה לשיפור תקשורת", "duration": 5, "complexity": "low"},
        {"name": "קורס ניהול זמן", "price": 350, "description": "קורס ניהול זמן יעיל", "duration": 3, "complexity": "low"},
        
        # הדרכות יצירתיות
        {"name": "קורס עיצוב גרפי", "price": 900, "description": "קורס עיצוב גרפי מקיף", "duration": 30, "complexity": "medium"},
        {"name": "סדנת כתיבה יצירתית", "price": 500, "description": "סדנה לכתיבה יצירתית", "duration": 10, "complexity": "low"},
        {"name": "קורס צילום", "price": 700, "description": "קורס צילום מקצועי", "duration": 14, "complexity": "medium"},
        {"name": "הדרכה בעריכת וידאו", "price": 800, "description": "הדרכה בעריכת וידאו", "duration": 21, "complexity": "medium"},
        {"name": "סדנת אמנות דיגיטלית", "price": 600, "description": "סדנה לאמנות דיגיטלית", "duration": 14, "complexity": "medium"},
        
        # הדרכות מתקדמות
        {"name": "מנטורינג אישי", "price": 300, "description": "מנטורינג אישי מקצועי", "duration": 1, "complexity": "low"},
        {"name": "קורס הכשרת מדריכים", "price": 1200, "description": "קורס הכשרת מדריכים", "duration": 60, "complexity": "high"},
        {"name": "סדנת חדשנות", "price": 1000, "description": "סדנה לפיתוח חדשנות", "duration": 21, "complexity": "medium"},
        {"name": "קורס ניהול שינויים", "price": 900, "description": "קורס ניהול שינויים ארגוניים", "duration": 30, "complexity": "medium"},
        
        # חבילות מיוחדות
        {"name": "חבילת קורסים שנתית", "price": 5000, "description": "חבילת קורסים מלאה לשנה", "duration": 365, "complexity": "medium"},
        {"name": "הדרכה קבוצתית מותאמת", "price": 1500, "description": "הדרכה מותאמת לארגון", "duration": 5, "complexity": "medium"},
        {"name": "יום העשרה מקצועי", "price": 2000, "description": "יום העשרה מקצועי מלא", "duration": 1, "complexity": "medium"},
        {"name": "כנס מקצועי", "price": 3000, "description": "ארגון כנס מקצועי", "duration": 7, "complexity": "high"}
    ]
    
    for product_data in products:
        product = create_product_with_defaults(
            name=product_data["name"],
            price=product_data["price"],
            description=product_data["description"],
            brand_id=brand.id,
            duration=product_data.get("duration", 7),
            complexity=product_data.get("complexity", "medium")
        )
        db.session.add(product)
    
    db.session.commit()
    print(f"✅ הוספו {len(products)} מוצרים למותג הדרכות")

def expand_realestate_products():
    """הרחבת מוצרי הנדל"ן"""
    brand = Brand.query.filter_by(name='נדל"ן בכפר').first()
    if not brand:
        print("❌ מותג נדל\"ן בכפר לא נמצא")
        return
    
    # נבטל את המוצרים הישנים במקום למחוק אותם
    Product.query.filter_by(brand_id=brand.id).update({'is_active': False})
    
    products = [
        # שירותי מכירה
        {"name": "שירותי מכירת דירה", "price": 15000, "description": "שירותי מכירת דירה מלאים", "duration": 60, "complexity": "high"},
        {"name": "שירותי מכירת בית", "price": 20000, "description": "שירותי מכירת בית פרטי", "duration": 90, "complexity": "high"},
        {"name": "שירותי מכירת מגרש", "price": 12000, "description": "שירותי מכירת מגרש בנייה", "duration": 45, "complexity": "medium"},
        {"name": "שירותי מכירת משרד", "price": 18000, "description": "שירותי מכירת משרד מסחרי", "duration": 75, "complexity": "high"},
        {"name": "שירותי מכירת מחסן", "price": 10000, "description": "שירותי מכירת מחסן תעשייתי", "duration": 30, "complexity": "medium"},
        {"name": "שירותי מכירת חנות", "price": 16000, "description": "שירותי מכירת חנות מסחרית", "duration": 60, "complexity": "high"},
        
        # שירותי השכרה
        {"name": "שירותי השכרת דירה", "price": 2500, "description": "שירותי השכרת דירה מלאים", "duration": 14, "complexity": "medium"},
        {"name": "שירותי השכרת בית", "price": 3500, "description": "שירותי השכרת בית פרטי", "duration": 21, "complexity": "medium"},
        {"name": "שירותי השכרת משרד", "price": 3000, "description": "שירותי השכרת משרד מסחרי", "duration": 21, "complexity": "medium"},
        {"name": "שירותי השכרת חנות", "price": 4000, "description": "שירותי השכרת חנות מסחרית", "duration": 30, "complexity": "medium"},
        {"name": "שירותי השכרת מחסן", "price": 2000, "description": "שירותי השכרת מחסן", "duration": 14, "complexity": "low"},
        {"name": "ניהול נכסים להשכרה", "price": 1500, "description": "ניהול נכסים להשכרה חודשי", "duration": 30, "complexity": "medium"},
        
        # שירותי הערכה
        {"name": "הערכת שווי דירה", "price": 800, "description": "הערכת שווי דירה מקצועית", "duration": 3, "complexity": "low"},
        {"name": "הערכת שווי בית", "price": 1200, "description": "הערכת שווי בית פרטי", "duration": 5, "complexity": "medium"},
        {"name": "הערכת שווי מגרש", "price": 1000, "description": "הערכת שווי מגרש בנייה", "duration": 3, "complexity": "low"},
        {"name": "הערכת שווי נכס מסחרי", "price": 1500, "description": "הערכת שווי נכס מסחרי", "duration": 7, "complexity": "medium"},
        {"name": "דוח הערכת שווי מפורט", "price": 2000, "description": "דוח הערכת שווי מפורט", "duration": 7, "complexity": "medium"},
        
        # שירותי ייעוץ
        {"name": "ייעוץ להשקעות נדל\"ן", "price": 1000, "description": "ייעוץ מקצועי להשקעות", "duration": 3, "complexity": "medium"},
        {"name": "ייעוץ משפטי נדל\"ן", "price": 1500, "description": "ייעוץ משפטי בנדל\"ן", "duration": 5, "complexity": "medium"},
        {"name": "ייעוץ מיסוי נדל\"ן", "price": 800, "description": "ייעוץ מיסוי בנדל\"ן", "duration": 3, "complexity": "medium"},
        {"name": "ייעוץ תכנון בנייה", "price": 1200, "description": "ייעוץ תכנון ובנייה", "duration": 7, "complexity": "medium"},
        {"name": "ייעוץ עיצוב ושדרוג", "price": 600, "description": "ייעוץ עיצוב ושדרוג נכסים", "duration": 3, "complexity": "low"},
        
        # שירותי שיווק
        {"name": "צילום מקצועי לנכס", "price": 800, "description": "צילום מקצועי לנכס", "duration": 1, "complexity": "low"},
        {"name": "סיור וירטואלי", "price": 1500, "description": "סיור וירטואלי באיכות גבוהה", "duration": 3, "complexity": "medium"},
        {"name": "שיווק דיגיטלי לנכס", "price": 2000, "description": "שיווק דיגיטלי מקיף", "duration": 30, "complexity": "medium"},
        {"name": "פרסום בעיתונים", "price": 1200, "description": "פרסום בעיתונים מקומיים", "duration": 7, "complexity": "low"},
        {"name": "שלטי פרסום", "price": 500, "description": "שלטי פרסום לנכס", "duration": 3, "complexity": "low"},
        
        # שירותי ניהול
        {"name": "ניהול תיק נכסים", "price": 3000, "description": "ניהול תיק נכסים מקצועי", "duration": 90, "complexity": "high"},
        {"name": "ניהול קבלני שיפוצים", "price": 1000, "description": "ניהול קבלני שיפוצים", "duration": 30, "complexity": "medium"},
        {"name": "ניהול מסמכים משפטיים", "price": 800, "description": "ניהול מסמכים משפטיים", "duration": 14, "complexity": "medium"},
        {"name": "ניהול תשלומים", "price": 600, "description": "ניהול תשלומים ודמי ניהול", "duration": 30, "complexity": "low"},
        
        # שירותים מתקדמים
        {"name": "בדיקת זכויות בנייה", "price": 1500, "description": "בדיקת זכויות בנייה מקצועית", "duration": 7, "complexity": "medium"},
        {"name": "ליווי בהליכי תכנון", "price": 2500, "description": "ליווי בהליכי תכנון ובנייה", "duration": 60, "complexity": "high"},
        {"name": "בדיקת תשתיות", "price": 1000, "description": "בדיקת תשתיות ומערכות", "duration": 3, "complexity": "medium"},
        {"name": "דוח מצב הנכס", "price": 1200, "description": "דוח מצב הנכס המפורט", "duration": 5, "complexity": "medium"},
        
        # חבילות מיוחדות
        {"name": "חבילת שירותים מלאה", "price": 25000, "description": "חבילת שירותים מלאה למכירה", "duration": 90, "complexity": "high"},
        {"name": "חבילת שירותים להשכרה", "price": 8000, "description": "חבילת שירותים מלאה להשכרה", "duration": 30, "complexity": "medium"},
        {"name": "חבילת השקעות", "price": 5000, "description": "חבילת ייעוץ השקעות מקיפה", "duration": 21, "complexity": "high"},
        {"name": "חבילת ניהול נכסים", "price": 4000, "description": "חבילת ניהול נכסים שנתית", "duration": 365, "complexity": "medium"}
    ]
    
    for product_data in products:
        product = create_product_with_defaults(
            name=product_data["name"],
            price=product_data["price"],
            description=product_data["description"],
            brand_id=brand.id,
            duration=product_data.get("duration", 7),
            complexity=product_data.get("complexity", "medium")
        )
        db.session.add(product)
    
    db.session.commit()
    print(f"✅ הוספו {len(products)} מוצרים למותג נדל\"ן בכפר")

def main():
    """הרחבת כל הקטלוגים"""
    with app.app_context():
        try:
            expand_bdnhost_products()
            expand_training_products()
            expand_realestate_products()
            
            print("\n🎉 הקטלוגים הורחבו בהצלחה!")
            
            # הצגת סיכום
            brands = Brand.query.all()
            total_products = 0
            for brand in brands:
                count = Product.query.filter_by(brand_id=brand.id, is_active=True).count()
                total_products += count
                print(f"• {brand.name}: {count} מוצרים פעילים")
            
            print(f"\nסה\"כ מוצרים פעילים במערכת: {total_products}")
            
        except Exception as e:
            print(f"❌ שגיאה: {str(e)}")
            db.session.rollback()

if __name__ == "__main__":
    main()