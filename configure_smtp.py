#!/usr/bin/env python3
"""
הגדרת שרת SMTP למערכת המייל
סקריפט להגדרת פרטי שרת המייל הפרטי שלך
"""

import os
import sys

# הוסף את הנתיב הנוכחי לנתיב הייבוא
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def configure_smtp_server():
    """הגדרת שרת SMTP"""
    
    print("🔧 הגדרת שרת SMTP ל-BDNHOST")
    print("=" * 50)
    
    # קבלת פרטי השרת מהמשתמש
    print("\nהכנס את פרטי שרת ה-SMTP שלך:")
    
    smtp_server = input("כתובת שרת SMTP (ברירת מחדל: localhost): ").strip() or "localhost"
    
    # בחירת פורט
    print("\nבחר פורט:")
    print("1. 587 (TLS/STARTTLS - מומלץ)")
    print("2. 25 (רגיל)")
    print("3. 465 (SSL)")
    port_choice = input("בחר (1-3, ברירת מחדל: 1): ").strip() or "1"
    
    port_map = {"1": 587, "2": 25, "3": 465}
    smtp_port = port_map.get(port_choice, 587)
    use_tls = port_choice == "1"
    
    smtp_username = input("שם משתמש (ברירת מחדל: info@bdnhost.net): ").strip() or "info@bdnhost.net"
    smtp_password = input("סיסמה (אם נדרש, אחרת השאר ריק): ").strip()
    
    from_email = input("כתובת שולח (ברירת מחדל: info@bdnhost.net): ").strip() or "info@bdnhost.net"
    from_name = input("שם שולח (ברירת מחדל: BDNHOST): ").strip() or "BDNHOST"
    
    # הגדרות מגבלות
    daily_limit = input("מגבלה יומית (ברירת מחדל: 100): ").strip()
    daily_limit = int(daily_limit) if daily_limit.isdigit() else 100
    
    hourly_limit = input("מגבלה שעתית (ברירת מחדל: 10): ").strip()
    hourly_limit = int(hourly_limit) if hourly_limit.isdigit() else 10
    
    # שמירה במסד הנתונים
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            # עדכון הגדרות
            settings.smtp_server = smtp_server
            settings.smtp_port = smtp_port
            settings.smtp_username = smtp_username
            settings.smtp_password = smtp_password if smtp_password else None
            settings.smtp_use_tls = use_tls
            settings.smtp_from_email = from_email
            settings.smtp_from_name = from_name
            settings.daily_send_limit = daily_limit
            settings.hourly_send_limit = hourly_limit
            
            db.session.commit()
            
            print("\n✅ הגדרות SMTP נשמרו בהצלחה!")
            print("\nסיכום ההגדרות:")
            print(f"📧 שרת: {smtp_server}:{smtp_port}")
            print(f"🔒 TLS: {'כן' if use_tls else 'לא'}")
            print(f"👤 שם משתמש: {smtp_username}")
            print(f"📤 שולח: {from_name} <{from_email}>")
            print(f"📊 מגבלות: {daily_limit} ביום, {hourly_limit} בשעה")
            
            # אופציה לבדיקת השרת
            test_email = input("\nרוצה לבדוק את השרת עם מייל בדיקה? (y/n): ").strip().lower()
            if test_email == 'y':
                test_recipient = input("הכנס כתובת מייל לבדיקה: ").strip()
                if test_recipient:
                    test_email_sending(test_recipient)
            
        except Exception as e:
            print(f"\n❌ שגיאה בשמירת ההגדרות: {str(e)}")
            return False
    
    return True

def test_email_sending(recipient_email):
    """בדיקת שליחת מייל"""
    try:
        from services.email_service import email_service
        
        print(f"\n🧪 שולח מייל בדיקה ל-{recipient_email}...")
        
        success, message = email_service.send_email(
            recipient_email=recipient_email,
            subject="בדיקת מערכת מייל - BDNHOST",
            text_content="""שלום!

זהו מייל בדיקה ממערכת המייל החדשה של BDNHOST.

אם קיבלת מייל זה, המערכת מוגדרת נכון ועובדת בהצלחה! 🎉

בברכה,
צוות BDNHOST

---
מייל זה נשלח באופן אוטומטי במסגרת בדיקת תקינות המערכת.""",
            html_content="""
            <html dir="rtl">
            <body style="font-family: Arial, sans-serif; direction: rtl; text-align: right;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; text-align: center; padding: 30px; border-radius: 10px;">
                        <h1>🎉 בדיקת מערכת מייל</h1>
                        <p>BDNHOST</p>
                    </div>
                    
                    <div style="background: white; padding: 30px; border-radius: 10px; margin-top: 20px;">
                        <p>שלום!</p>
                        
                        <p>זהו מייל בדיקה ממערכת המייל החדשה של BDNHOST.</p>
                        
                        <div style="background: #e8f5e8; padding: 20px; border-radius: 8px; margin: 20px 0; border-right: 4px solid #4caf50;">
                            <strong>✅ אם קיבלת מייל זה, המערכת מוגדרת נכון ועובדת בהצלחה!</strong>
                        </div>
                        
                        <p>בברכה,<br>
                        <strong>צוות BDNHOST</strong></p>
                        
                        <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
                        <small style="color: #666;">מייל זה נשלח באופן אוטומטי במסגרת בדיקת תקינות המערכת.</small>
                    </div>
                </div>
            </body>
            </html>
            """
        )
        
        if success:
            print(f"✅ {message}")
            print("בדוק את תיבת המייל שלך!")
        else:
            print(f"❌ שגיאה בשליחת מייל הבדיקה: {message}")
            
    except Exception as e:
        print(f"❌ שגיאה בבדיקת המייל: {str(e)}")

def show_current_settings():
    """הצגת הגדרות נוכחיות"""
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            print("\n📋 הגדרות SMTP נוכחיות:")
            print("=" * 40)
            print(f"שרת: {settings.smtp_server}:{settings.smtp_port}")
            print(f"TLS: {'כן' if settings.smtp_use_tls else 'לא'}")
            print(f"שם משתמש: {settings.smtp_username}")
            print(f"כתובת שולח: {settings.smtp_from_email}")
            print(f"שם שולח: {settings.smtp_from_name}")
            print(f"מגבלה יומית: {settings.daily_send_limit}")
            print(f"מגבלה שעתית: {settings.hourly_send_limit}")
            print("=" * 40)
            
        except Exception as e:
            print(f"❌ שגיאה בטעינת ההגדרות: {str(e)}")

if __name__ == "__main__":
    print("🚀 כלי הגדרת SMTP ל-BDNHOST")
    print("=" * 50)
    
    while True:
        print("\nבחר פעולה:")
        print("1. הצג הגדרות נוכחיות")
        print("2. הגדר שרת SMTP חדש")
        print("3. שלח מייל בדיקה")
        print("4. יציאה")
        
        choice = input("\nבחר (1-4): ").strip()
        
        if choice == "1":
            show_current_settings()
        elif choice == "2":
            configure_smtp_server()
        elif choice == "3":
            email = input("הכנס כתובת מייל לבדיקה: ").strip()
            if email:
                test_email_sending(email)
        elif choice == "4":
            print("👋 להתראות!")
            break
        else:
            print("❌ בחירה לא תקינה")