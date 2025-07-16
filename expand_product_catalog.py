#!/usr/bin/env python3
"""
הרחבת קטלוג המוצרים והשירותים באופן דרמטי
"""

import os
import sys
from datetime import datetime

# הוספת נתיב הפרויקט
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Brand, Product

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
        # פתרונות AI
        {"name": "צ'אטבוט AI לאתר", "price": 1500, "description": "בוט חכם לשיחות עם לקוחות באתר"},
        {"name": "מערכת AI לניתוח נתונים", "price": 8000, "description": "ניתוח נתונים מתקדם עם בינה מלאכותית"},
        {"name": "אפליקציית AI מותאמת אישית", "price": 15000, "description": "פתרון AI מותאם לצרכים עסקיים"},
        {"name": "מערכת זיהוי תמונות", "price": 12000, "description": "זיהוי אוטומטי של תמונות ותכנים"},
        {"name": "מערכת עיבוד שפה טבעית", "price": 10000, "description": "עיבוד וניתוח טקסט אוטומטי"},
        {"name": "מערכת המלצות AI", "price": 6000, "description": "מערכת המלצות מותאמת אישית"},
        {"name": "מערכת חיזוי AI", "price": 9000, "description": "חיזוי מגמות ועסקיות"},
        
        # פיתוח אתרים ואפליקציות
        {"name": "אתר תדמית בסיסי", "price": 2500, "description": "אתר תדמית מקצועי עם עיצוב מותאם"},
        {"name": "אתר מתקדם עם CMS", "price": 5000, "description": "אתר מלא עם ניהול תוכן"},
        {"name": "חנות מקוונת", "price": 8000, "description": "חנות מקוונת מלאה עם תשלומים"},
        {"name": "אפליקציית מובייל", "price": 12000, "description": "אפליקציה למכשירים ניידים"},
        {"name": "מערכת ניהול לקוחות CRM", "price": 10000, "description": "מערכת ניהול לקוחות מתקדמת"},
        {"name": "מערכת ERP עסקית", "price": 20000, "description": "מערכת ניהול משאבים עסקיים"},
        {"name": "אתר רב-לשוני", "price": 7000, "description": "אתר תומך במספר שפות"},
        
        # אוטומציה ואינטגרציה
        {"name": "אוטומציה עסקית N8N", "price": 4000, "description": "אוטומציה של תהליכים עסקיים"},
        {"name": "אינטגרציה עם מערכות חיצוניות", "price": 6000, "description": "חיבור למערכות קיימות"},
        {"name": "מערכת דיווחים אוטומטית", "price": 5000, "description": "דיווחים אוטומטיים ולוחות בקרה"},
        {"name": "מערכת גיבוי אוטומטית", "price": 3000, "description": "גיבוי אוטומטי לנתונים"},
        {"name": "מערכת ניטור ובקרה", "price": 4500, "description": "ניטור ביצועים בזמן אמת"},
        
        # אבטחה ותחזוקה
        {"name": "אבטחת מידע מתקדמת", "price": 8000, "description": "הגנה מתקדמת על מידע ומערכות"},
        {"name": "תחזוקת מערכות שנתית", "price": 6000, "description": "תחזוקה ועדכונים שנתיים"},
        {"name": "בדיקות אבטחה", "price": 4000, "description": "בדיקות חדירה ואבטחה"},
        {"name": "הגנה מפני מתקפות", "price": 5000, "description": "הגנה מפני מתקפות סייבר"},
        
        # שירותים מקצועיים
        {"name": "ייעוץ טכנולוגי", "price": 800, "description": "ייעוץ מקצועי בטכנולוגיות"},
        {"name": "הדרכה טכנית", "price": 1200, "description": "הדרכה על מערכות וטכנולוגיות"},
        {"name": "תמיכה טכנית שנתית", "price": 3600, "description": "תמיכה טכנית מלאה לשנה"},
        {"name": "אופטימיזציה לביצועים", "price": 3000, "description": "שיפור ביצועי מערכות"},
        {"name": "מיגרציה למערכות חדשות", "price": 7000, "description": "מעבר למערכות מתקדמות"},
        
        # מוצרים מתקדמים
        {"name": "מערכת blockchain", "price": 25000, "description": "פתרונות blockchain מותאמים"},
        {"name": "מערכת IoT", "price": 15000, "description": "מערכת אינטרנט של הדברים"},
        {"name": "מערכת VR/AR", "price": 18000, "description": "מציאות רבודה ווירטואלית"},
        {"name": "מערכת machine learning", "price": 20000, "description": "מערכת למידת מכונה מתקדמת"}
    ]
    
    for product_data in products:
        product = Product(
            name=product_data["name"],
            price=product_data["price"],
            description=product_data["description"],
            brand_id=brand.id,
            is_active=True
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
        {"name": "הדרכה פרטית בתכנות", "price": 200, "description": "הדרכה אישית בתכנות"},
        {"name": "קורס Python מתחילים", "price": 800, "description": "קורס Python למתחילים"},
        {"name": "קורס JavaScript מתקדמים", "price": 1200, "description": "קורס JavaScript מתקדם"},
        {"name": "קורס בינה מלאכותית", "price": 1500, "description": "קורס מקיף בבינה מלאכותית"},
        {"name": "קורס פיתוח אתרים", "price": 1000, "description": "קורס פיתוח אתרים מלא"},
        {"name": "קורס אפליקציות מובייל", "price": 1400, "description": "קורס פיתוח אפליקציות"},
        {"name": "קורס אבטחת מידע", "price": 1600, "description": "קורס מקיף באבטחת מידע"},
        {"name": "קורס DevOps", "price": 1800, "description": "קורס DevOps מתקדם"},
        
        # הדרכות עסקיות
        {"name": "הדרכה בניהול פרויקטים", "price": 600, "description": "הדרכה בניהול פרויקטים"},
        {"name": "סדנת מנהיגות", "price": 800, "description": "סדנה לפיתוח מנהיגות"},
        {"name": "קורס שיווק דיגיטלי", "price": 900, "description": "קורס שיווק דיגיטלי מקיף"},
        {"name": "הדרכה בשירות לקוחות", "price": 500, "description": "הדרכה בשירות לקוחות מעולה"},
        {"name": "סדנת מכירות", "price": 700, "description": "סדנה לשיפור מכירות"},
        {"name": "קורס יזמות", "price": 1100, "description": "קורס יזמות ויצירת עסקים"},
        
        # הדרכות מקצועיות
        {"name": "הדרכה בחשבונאות", "price": 600, "description": "הדרכה בחשבונאות בסיסית"},
        {"name": "קורס משאבי אנוש", "price": 800, "description": "קורס ניהול משאבי אנוש"},
        {"name": "הדרכה בלוגיסטיקה", "price": 700, "description": "הדרכה בניהול לוגיסטיקה"},
        {"name": "סדנת תקשורת", "price": 400, "description": "סדנה לשיפור תקשורת"},
        {"name": "קורס ניהול זמן", "price": 350, "description": "קורס ניהול זמן יעיל"},
        
        # הדרכות יצירתיות
        {"name": "קורס עיצוב גרפי", "price": 900, "description": "קורס עיצוב גרפי מקיף"},
        {"name": "סדנת כתיבה יצירתית", "price": 500, "description": "סדנה לכתיבה יצירתית"},
        {"name": "קורס צילום", "price": 700, "description": "קורס צילום מקצועי"},
        {"name": "הדרכה בעריכת וידאו", "price": 800, "description": "הדרכה בעריכת וידאו"},
        {"name": "סדנת אמנות דיגיטלית", "price": 600, "description": "סדנה לאמנות דיגיטלית"},
        
        # הדרכות מתקדמות
        {"name": "מנטורינג אישי", "price": 300, "description": "מנטורינג אישי מקצועי"},
        {"name": "קורס הכשרת מדריכים", "price": 1200, "description": "קורס הכשרת מדריכים"},
        {"name": "סדנת חדשנות", "price": 1000, "description": "סדנה לפיתוח חדשנות"},
        {"name": "קורס ניהול שינויים", "price": 900, "description": "קורס ניהול שינויים ארגוניים"},
        
        # חבילות מיוחדות
        {"name": "חבילת קורסים שנתית", "price": 5000, "description": "חבילת קורסים מלאה לשנה"},
        {"name": "הדרכה קבוצתית מותאמת", "price": 1500, "description": "הדרכה מותאמת לארגון"},
        {"name": "יום העשרה מקצועי", "price": 2000, "description": "יום העשרה מקצועי מלא"},
        {"name": "כנס מקצועי", "price": 3000, "description": "ארגון כנס מקצועי"}
    ]
    
    for product_data in products:
        product = Product(
            name=product_data["name"],
            price=product_data["price"],
            description=product_data["description"],
            brand_id=brand.id,
            is_active=True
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
        {"name": "שירותי מכירת דירה", "price": 15000, "description": "שירותי מכירת דירה מלאים"},
        {"name": "שירותי מכירת בית", "price": 20000, "description": "שירותי מכירת בית פרטי"},
        {"name": "שירותי מכירת מגרש", "price": 12000, "description": "שירותי מכירת מגרש בנייה"},
        {"name": "שירותי מכירת משרד", "price": 18000, "description": "שירותי מכירת משרד מסחרי"},
        {"name": "שירותי מכירת מחסן", "price": 10000, "description": "שירותי מכירת מחסן תעשייתי"},
        {"name": "שירותי מכירת חנות", "price": 16000, "description": "שירותי מכירת חנות מסחרית"},
        
        # שירותי השכרה
        {"name": "שירותי השכרת דירה", "price": 2500, "description": "שירותי השכרת דירה מלאים"},
        {"name": "שירותי השכרת בית", "price": 3500, "description": "שירותי השכרת בית פרטי"},
        {"name": "שירותי השכרת משרד", "price": 3000, "description": "שירותי השכרת משרד מסחרי"},
        {"name": "שירותי השכרת חנות", "price": 4000, "description": "שירותי השכרת חנות מסחרית"},
        {"name": "שירותי השכרת מחסן", "price": 2000, "description": "שירותי השכרת מחסן"},
        {"name": "ניהול נכסים להשכרה", "price": 1500, "description": "ניהול נכסים להשכרה חודשי"},
        
        # שירותי הערכה
        {"name": "הערכת שווי דירה", "price": 800, "description": "הערכת שווי דירה מקצועית"},
        {"name": "הערכת שווי בית", "price": 1200, "description": "הערכת שווי בית פרטי"},
        {"name": "הערכת שווי מגרש", "price": 1000, "description": "הערכת שווי מגרש בנייה"},
        {"name": "הערכת שווי נכס מסחרי", "price": 1500, "description": "הערכת שווי נכס מסחרי"},
        {"name": "דוח הערכת שווי מפורט", "price": 2000, "description": "דוח הערכת שווי מפורט"},
        
        # שירותי ייעוץ
        {"name": "ייעוץ להשקעות נדל\"ן", "price": 1000, "description": "ייעוץ מקצועי להשקעות"},
        {"name": "ייעוץ משפטי נדל\"ן", "price": 1500, "description": "ייעוץ משפטי בנדל\"ן"},
        {"name": "ייעוץ מיסוי נדל\"ן", "price": 800, "description": "ייעוץ מיסוי בנדל\"ן"},
        {"name": "ייעוץ תכנון בנייה", "price": 1200, "description": "ייעוץ תכנון ובנייה"},
        {"name": "ייעוץ עיצוב ושדרוג", "price": 600, "description": "ייעוץ עיצוב ושדרוג נכסים"},
        
        # שירותי שיווק
        {"name": "צילום מקצועי לנכס", "price": 800, "description": "צילום מקצועי לנכס"},
        {"name": "סיור וירטואלי", "price": 1500, "description": "סיור וירטואלי באיכות גבוהה"},
        {"name": "שיווק דיגיטלי לנכס", "price": 2000, "description": "שיווק דיגיטלי מקיף"},
        {"name": "פרסום בעיתונים", "price": 1200, "description": "פרסום בעיתונים מקומיים"},
        {"name": "שלטי פרסום", "price": 500, "description": "שלטי פרסום לנכס"},
        
        # שירותי ניהול
        {"name": "ניהול תיק נכסים", "price": 3000, "description": "ניהול תיק נכסים מקצועי"},
        {"name": "ניהול קבלני שיפוצים", "price": 1000, "description": "ניהול קבלני שיפוצים"},
        {"name": "ניהול מסמכים משפטיים", "price": 800, "description": "ניהול מסמכים משפטיים"},
        {"name": "ניהול תשלומים", "price": 600, "description": "ניהול תשלומים ודמי ניהול"},
        
        # שירותים מתקדמים
        {"name": "בדיקת זכויות בנייה", "price": 1500, "description": "בדיקת זכויות בנייה מקצועית"},
        {"name": "ליווי בהליכי תכנון", "price": 2500, "description": "ליווי בהליכי תכנון ובנייה"},
        {"name": "בדיקת תשתיות", "price": 1000, "description": "בדיקת תשתיות ומערכות"},
        {"name": "דוח מצב הנכס", "price": 1200, "description": "דוח מצב הנכס המפורט"},
        
        # חבילות מיוחדות
        {"name": "חבילת שירותים מלאה", "price": 25000, "description": "חבילת שירותים מלאה למכירה"},
        {"name": "חבילת שירותים להשכרה", "price": 8000, "description": "חבילת שירותים מלאה להשכרה"},
        {"name": "חבילת השקעות", "price": 5000, "description": "חבילת ייעוץ השקעות מקיפה"},
        {"name": "חבילת ניהול נכסים", "price": 4000, "description": "חבילת ניהול נכסים שנתית"}
    ]
    
    for product_data in products:
        product = Product(
            name=product_data["name"],
            price=product_data["price"],
            description=product_data["description"],
            brand_id=brand.id,
            is_active=True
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
                count = Product.query.filter_by(brand_id=brand.id).count()
                total_products += count
                print(f"• {brand.name}: {count} מוצרים")
            
            print(f"\nסה\"כ מוצרים במערכת: {total_products}")
            
        except Exception as e:
            print(f"❌ שגיאה: {str(e)}")
            db.session.rollback()

if __name__ == "__main__":
    main()