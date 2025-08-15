#!/usr/bin/env python3
"""
הגדרה מלאה של מערכת המייל לSMS4BIZZ
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def quick_gmail_setup():
    """הגדרה מהירה של Gmail"""
    
    print("⚡ הגדרה מהירה של Gmail עבור SMS4BIZZ")
    print("=" * 50)
    print()
    
    # קבלת פרטים בסיסיים
    gmail_address = input("כתובת Gmail שלך: ").strip()
    if not gmail_address.endswith('@gmail.com'):
        if '@' not in gmail_address:
            gmail_address += '@gmail.com'
    
    app_password = input("App Password (16 תווים, ללא רווחים): ").strip().replace(' ', '')
    
    if not gmail_address or len(app_password) != 16:
        print("❌ פרטים לא תקינים")
        return False
    
    # שמירה במסד הנתונים
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            # הגדרות Gmail
            settings.smtp_server = 'smtp.gmail.com'
            settings.smtp_port = 587
            settings.smtp_use_tls = True
            settings.smtp_username = gmail_address
            settings.smtp_password = app_password
            settings.smtp_from_email = gmail_address
            settings.smtp_from_name = 'SMS4BIZZ'
            settings.daily_send_limit = 500
            settings.hourly_send_limit = 50
            
            db.session.commit()
            
            print(f"\n✅ הגדרות נשמרו!")
            print(f"📧 שולח: SMS4BIZZ <{gmail_address}>")
            
            return True
            
        except Exception as e:
            print(f"❌ שגיאה: {e}")
            return False

def test_email_system():
    """בדיקת מערכת המייל"""
    
    print("\n🧪 בודק מערכת מייל...")
    
    with app.app_context():
        try:
            from services.email_service import EmailService
            
            service = EmailService()
            
            if service.is_available():
                print("✅ שירות זמין")
                
                # שליחת מייל בדיקה
                test_email = input("כתובת לבדיקה (או Enter לדילוג): ").strip()
                
                if test_email:
                    success, msg = service.send_email(
                        recipient_email=test_email,
                        subject="✅ SMS4BIZZ Email System Active!",
                        html_content="""
                        <div dir="rtl" style="font-family: Arial;">
                        <h2 style="color: #4CAF50;">🎉 מערכת פועלת!</h2>
                        <p>מערכת המייל של SMS4BIZZ כעת פעילה ומוכנה לשימוש.</p>
                        <hr>
                        <p><small>נשלח מהמערכת החדשה</small></p>
                        </div>
                        """,
                        text_content="מערכת המייל של SMS4BIZZ פועלת!\n\nהמערכת מוכנה לשימוש."
                    )
                    
                    if success:
                        print("✅ מייל נשלח בהצלחה!")
                        return True
                    else:
                        print(f"❌ שליחה נכשלה: {msg}")
                
                else:
                    print("✅ המערכת מוכנה (לא נשלח מייל)")
                    return True
            else:
                print("❌ שירות לא זמין")
                
        except Exception as e:
            print(f"❌ שגיאה בבדיקה: {e}")
            
        return False

def show_final_status():
    """הצגת סטטוס סופי"""
    
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            print("\n" + "="*50)
            print("📊 סטטוס מערכת המייל")
            print("="*50)
            
            if settings.smtp_username:
                print(f"📧 שרת: {settings.smtp_server}:{settings.smtp_port}")
                print(f"👤 שולח: {settings.smtp_from_name} <{settings.smtp_from_email}>")
                print(f"🔒 אבטחה: {'TLS' if settings.smtp_use_tls else 'None'}")
                print(f"📊 מגבלות: {settings.daily_send_limit}/יום, {settings.hourly_send_limit}/שעה")
                print("\n✅ המערכת מוגדרת ומוכנה!")
            else:
                print("⚠️ חסרים פרטי SMTP")
                
        except Exception as e:
            print(f"❌ שגיאה בקריאת הגדרות: {e}")

def main():
    """תהליך הגדרה מלא"""
    
    print("🚀 הגדרת מערכת מייל SMS4BIZZ")
    print("=" * 50)
    
    # בדיקת OAuth (אופציונלי)
    client_id = os.environ.get('GOOGLE_OAUTH_CLIENT_ID')
    if client_id:
        print(f"✅ Google OAuth מוגדר: ...{client_id[-20:]}")
    
    print("\nשלב 1: הגדרת Gmail SMTP")
    if quick_gmail_setup():
        
        print("\nשלב 2: בדיקת המערכת")
        if test_email_system():
            
            print("\nשלב 3: סיכום")
            show_final_status()
            
            print("\n🎉 הגדרה הושלמה בהצלחה!")
            print("🔄 המערכת מוכנה לשימוש")
            
        else:
            print("\n⚠️ יש בעיה במערכת - בדוק את ההגדרות")
    else:
        print("\n❌ הגדרה נכשלה")

if __name__ == "__main__":
    main()