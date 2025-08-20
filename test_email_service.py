#!/usr/bin/env python3
"""
בדיקת שירות האימייל וביצוע מייל בדיקה
Email Service Test and Test Email Sending
"""

import sys
import os
sys.path.append('.')

from app import app, db
from services.email_service import EmailService
from models_email import EmailSettings
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_email_settings():
    """בדיקת הגדרות האימייל"""
    print("🔍 בודק הגדרות אימייל נוכחיות...")
    
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            if settings:
                print("✅ הגדרות אימייל נמצאו במסד הנתונים:")
                print(f"   שרת SMTP: {settings.smtp_server}")
                print(f"   פורט SMTP: {settings.smtp_port}")
                print(f"   שם משתמש: {settings.smtp_username}")
                print(f"   מאימות TLS: {settings.smtp_use_tls}")
                print(f"   כתובת שולח: {settings.smtp_from_email}")
                print(f"   שם שולח: {settings.smtp_from_name}")
                return True
            else:
                print("❌ לא נמצאו הגדרות אימייל במסד הנתונים")
                return False
        except Exception as e:
            print(f"❌ שגיאה בבדיקת הגדרות: {e}")
            return False

def test_email_service():
    """בדיקת זמינות שירות האימייל"""
    print("\n🔍 בודק זמינות שירות האימייל...")
    
    with app.app_context():
        try:
            email_service = EmailService()
            
            if email_service.smtp_settings:
                print("✅ הגדרות SMTP נטענו בהצלחה:")
                print(f"   שרת: {email_service.smtp_settings['smtp_server']}")
                print(f"   פורט: {email_service.smtp_settings['smtp_port']}")
                print(f"   שולח: {email_service.smtp_settings['from_email']}")
                
                # בדיקת זמינות שרת
                is_available = email_service.is_available()
                if is_available:
                    print("✅ שרת SMTP נגיש")
                    return email_service
                else:
                    print("❌ שרת SMTP לא נגיש")
                    return None
            else:
                print("❌ לא נמצאו הגדרות SMTP תקינות")
                return None
                
        except Exception as e:
            print(f"❌ שגיאה באתחול שירות אימייל: {e}")
            return None

def send_test_email(email_service, recipient_email="yaaqovb@gmail.com"):
    """שליחת מייל בדיקה"""
    print(f"\n📧 שולח מייל בדיקה ל-{recipient_email}...")
    
    with app.app_context():
        try:
            subject = "בדיקת מערכת האימייל - SMS AI Dashboard"
            
            html_content = """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="text-align: center; margin-bottom: 30px;">
                    <h1 style="color: #2c5282;">בדיקת מערכת האימייל</h1>
                </div>
                
                <p>שלום,</p>
                
                <p>זהו מייל בדיקה ממערכת ה-SMS AI Dashboard.</p>
                
                <div style="background-color: #f0f8ff; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <h3 style="color: #2c5282; margin-top: 0;">פרטי הבדיקה:</h3>
                    <ul>
                        <li>תאריך שליחה: {current_date}</li>
                        <li>מערכת: SMS AI Dashboard</li>
                        <li>סטטוס: מערכת האימייל פועלת כראוי ✅</li>
                    </ul>
                </div>
                
                <p>אם קיבלת מייל זה, המערכת עובדת בהצלחה!</p>
                
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                
                <p style="font-size: 14px; color: #718096;">
                    מייל זה נשלח מ-BDNHOST SMS AI Dashboard<br>
                    📧 info@bdnhost.net<br>
                    📱 054-499-5151
                </p>
            </div>
            """
            
            text_content = """
            בדיקת מערכת האימייל
            ===================
            
            שלום,
            
            זהו מייל בדיקה ממערכת ה-SMS AI Dashboard.
            
            פרטי הבדיקה:
            - תאריך שליחה: {current_date}
            - מערכת: SMS AI Dashboard
            - סטטוס: מערכת האימייל פועלת כראוי ✅
            
            אם קיבלת מייל זה, המערכת עובדת בהצלחה!
            
            ---
            מייל זה נשלח מ-BDNHOST SMS AI Dashboard
            📧 info@bdnhost.net
            📱 054-499-5151
            """
            
            # הוספת תאריך נוכחי
            from datetime import datetime
            current_date = datetime.now().strftime("%d/%m/%Y %H:%M")
            html_content = html_content.replace("{current_date}", current_date)
            text_content = text_content.replace("{current_date}", current_date)
            
            # שליחת המייל
            success, message = email_service.send_email(
                recipient_email=recipient_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                sender_name="BDNHOST",
                sender_email="info@bdnhost.net"
            )
            
            if success:
                print(f"✅ {message}")
                return True
            else:
                print(f"❌ {message}")
                return False
                
        except Exception as e:
            print(f"❌ שגיאה בשליחת מייל בדיקה: {e}")
            return False

def create_default_settings():
    """יצירת הגדרות ברירת מחדל אם לא קיימות"""
    print("\n🔧 יוצר הגדרות אימייל ברירת מחדל...")
    
    with app.app_context():
        try:
            # בדיקה אם קיימות הגדרות
            existing_settings = EmailSettings.query.first()
            if existing_settings:
                print("✅ הגדרות אימייל כבר קיימות")
                return existing_settings
            
            # יצירת הגדרות ברירת מחדל
            default_settings = EmailSettings(
                smtp_server="smtp.gmail.com",
                smtp_port=587,
                smtp_username="info@bdnhost.net",
                smtp_password="",  # יש להגדיר את הסיסמה
                smtp_use_tls=True,
                smtp_from_email="info@bdnhost.net", 
                smtp_from_name="BDNHOST",
                is_active=True
            )
            
            db.session.add(default_settings)
            db.session.commit()
            
            print("✅ הגדרות ברירת מחדל נוצרו בהצלחה")
            print("⚠️ יש להגדיר סיסמת SMTP בהגדרות האימייל")
            
            return default_settings
            
        except Exception as e:
            print(f"❌ שגיאה ביצירת הגדרות ברירת מחדל: {e}")
            return None

def main():
    """פונקציה ראשית"""
    print("="*60)
    print("בדיקת מערכת האימייל - SMS AI Dashboard")
    print("Email System Test - SMS AI Dashboard")
    print("="*60)
    
    # בדיקת הגדרות
    if not test_email_settings():
        print("\n🔧 יוצר הגדרות ברירת מחדל...")
        if create_default_settings():
            print("✅ הגדרות נוצרו, עבר שוב על הבדיקה")
        else:
            print("❌ כשל ביצירת הגדרות")
            return
    
    # בדיקת שירות
    email_service = test_email_service()
    if not email_service:
        print("\n❌ שירות האימייל לא זמין")
        print("💡 ייתכן שיש צורך בהגדרת סיסמת SMTP או שרת חלופי")
        return
    
    # בדיקת שליחה
    print(f"\n{'='*60}")
    user_email = input("הכנס כתובת מייל לבדיקה [Enter לברירת מחדל yaaqovb@gmail.com]: ").strip()
    if not user_email:
        user_email = "yaaqovb@gmail.com"
    
    if send_test_email(email_service, user_email):
        print(f"\n🎉 מייל בדיקה נשלח בהצלחה ל-{user_email}!")
        print("✅ מערכת האימייל פועלת כראוי")
    else:
        print(f"\n❌ כשל בשליחת מייל ל-{user_email}")
        print("💡 בדוק את הגדרות ה-SMTP והרשאות השרת")

if __name__ == "__main__":
    main()