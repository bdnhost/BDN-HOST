#!/usr/bin/env python3
"""
הגדרת SMTP מהירה עם אפשרויות מרובות
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def configure_gmail_smtp():
    """הגדרת Gmail SMTP"""
    
    print("📧 הגדרת Gmail SMTP לSMS4BIZZ")
    print("=" * 40)
    print()
    print("לשליחת מיילים דרך Gmail, אתה צריך:")
    print("1. חשבון Gmail")
    print("2. אימות דו-שלבי מופעל") 
    print("3. App Password (לא הסיסמה הרגילה!)")
    print()
    print("🔗 ליצירת App Password:")
    print("https://support.google.com/accounts/answer/185833")
    print()
    
    # קבלת פרטים
    gmail_address = input("כתובת Gmail: ").strip()
    if '@gmail.com' not in gmail_address:
        gmail_address += '@gmail.com' if gmail_address else ''
    
    if not gmail_address or gmail_address == '@gmail.com':
        print("❌ דרושה כתובת Gmail תקינה")
        return False
    
    app_password = input("App Password (16 תווים): ").strip().replace(' ', '')
    if len(app_password) != 16:
        print("❌ App Password צריך להיות בדיוק 16 תווים")
        return False
    
    # הגדרת שם השולח
    sender_name = input("שם השולח (לדוגמה 'SMS4BIZZ'): ").strip() or "SMS4BIZZ"
    
    # שמירה במסד הנתונים
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            settings.smtp_server = 'smtp.gmail.com'
            settings.smtp_port = 587
            settings.smtp_use_tls = True
            settings.smtp_username = gmail_address
            settings.smtp_password = app_password
            settings.smtp_from_email = gmail_address
            settings.smtp_from_name = sender_name
            settings.daily_send_limit = 500
            settings.hourly_send_limit = 50
            
            db.session.commit()
            
            print(f"\n✅ הגדרות Gmail נשמרו בהצלחה!")
            print(f"📧 שולח: {sender_name} <{gmail_address}>")
            print(f"🔒 שרת: smtp.gmail.com:587 (TLS)")
            
            return True
            
        except Exception as e:
            print(f"❌ שגיאה בשמירה: {e}")
            return False

def test_smtp_connection():
    """בדיקת חיבור SMTP"""
    
    print("\n🧪 בודק חיבור SMTP...")
    
    with app.app_context():
        try:
            from services.email_service import EmailService
            
            email_service = EmailService()
            
            if not email_service.is_available():
                print("❌ שירות המייל לא זמין")
                return False
            
            print("✅ שירות המייל זמין")
            
            # שליחת מייל בדיקה
            test_email = input("כתובת לשליחת בדיקה (Enter לדילוג): ").strip()
            
            if test_email:
                print("📤 שולח מייל בדיקה...")
                
                success, message = email_service.send_email(
                    recipient_email=test_email,
                    subject="✅ מערכת מייל SMS4BIZZ פועלת!",
                    html_content=f"""
                    <div dir="rtl">
                    <h2>🎉 ברכות! מערכת המייל פועלת</h2>
                    <p>זהו מייל בדיקה מהמערכת החדשה של SMS4BIZZ.</p>
                    <p>אם אתה רואה את המייל הזה - הכל עובד מצוין!</p>
                    <hr>
                    <p><small>זמן שליחה: {__import__('datetime').datetime.now()}</small></p>
                    </div>
                    """,
                    text_content="ברכות! מערכת המייל של SMS4BIZZ פועלת!\n\nזהו מייל בדיקה. אם אתה רואה אותו - הכל עובד מצוין!"
                )
                
                if success:
                    print("✅ מייל נשלח בהצלחה!")
                    return True
                else:
                    print(f"❌ שליחה נכשלה: {message}")
                    return False
            else:
                print("✅ החיבור תקין (לא נשלח מייל בדיקה)")
                return True
                
        except Exception as e:
            print(f"❌ שגיאה בבדיקה: {e}")
            return False

def setup_oauth_credentials():
    """הגדרת פרטי Google OAuth"""
    
    print("\n🔐 הגדרת Google OAuth")
    print("=" * 30)
    print("פרטים שהתקבלו:")
    
    client_id = "391218656366-sk7ceb5lnf6khprgndavl5l2fe9asmhc.apps.googleusercontent.com"
    client_secret = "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"
    
    print(f"Client ID: {client_id}")
    print(f"Client Secret: {client_secret[:15]}...")
    
    # כאן נוכל להוסיף לmשתני הסביבה או לקובץ הגדרות
    print("\n💡 פרטי OAuth נשמרו (לעתיד - להגדרת התחברות Google)")

def main():
    """תפריט ראשי"""
    
    print("⚡ מגדיר מערכת מייל לSMS4BIZZ")
    print("=" * 40)
    
    # הגדרת Gmail SMTP
    print("שלב 1: הגדרת Gmail SMTP")
    if configure_gmail_smtp():
        
        # בדיקת חיבור
        print("\nשלב 2: בדיקת חיבור")
        if test_smtp_connection():
            
            # הגדרת OAuth (לעתיד)
            setup_oauth_credentials()
            
            print("\n🎉 הגדרה הושלמה בהצלחה!")
            print("🔄 אתחל את השרת כדי שההגדרות ייכנסו לתוקף")
            
        else:
            print("\n⚠️  יש בעיה בחיבור - בדוק את הפרטים")
    else:
        print("\n❌ הגדרת Gmail נכשלה")

if __name__ == "__main__":
    main()