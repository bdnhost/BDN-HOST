#!/usr/bin/env python3
"""
הגדרת חלופות SMTP עבור Replit
כאשר שרתי SMTP רגילים חסומים
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def setup_alternative_smtp():
    """הגדרת שרת SMTP חלופי"""
    
    print("🔧 הגדרת שרת SMTP חלופי עבור Replit")
    print("=" * 50)
    
    alternatives = {
        "1": {
            "name": "Gmail",
            "server": "smtp.gmail.com",
            "port": 587,
            "note": "דרוש App Password מ-Google"
        },
        "2": {
            "name": "Outlook/Hotmail",
            "server": "smtp-mail.outlook.com", 
            "port": 587,
            "note": "כתובת Outlook או Hotmail"
        },
        "3": {
            "name": "Zoho Mail",
            "server": "smtp.zoho.com",
            "port": 587,
            "note": "חשבון Zoho Mail"
        },
        "4": {
            "name": "שימוש בשירות SendGrid (מומלץ לייצור)",
            "server": "sendgrid",
            "port": 0,
            "note": "דרוש API key של SendGrid"
        }
    }
    
    print("אפשרויות זמינות:")
    for key, alt in alternatives.items():
        print(f"{key}. {alt['name']} - {alt['note']}")
    
    print("\nהערה: בReplit, שרתי SMTP פרטיים לעיתים חסומים.")
    print("המלצה: השתמש בGmail עם App Password או SendGrid API.")
    
    choice = input("\nבחר אפשרות (1-4): ").strip()
    
    if choice in alternatives:
        alt = alternatives[choice]
        
        if choice == "4":  # SendGrid
            print("\n📧 הגדרת SendGrid:")
            print("1. הירשם לSendGrid (sendgrid.com)")
            print("2. צור API Key")
            print("3. הגדר את המשתנה SENDGRID_API_KEY")
            print("4. המערכת תשתמש ב-SendGrid במקום SMTP")
            return
        
        print(f"\n📧 מגדיר {alt['name']}...")
        
        username = input(f"כתובת מייל עבור {alt['name']}: ").strip()
        password = input("סיסמה (או App Password לGmail): ").strip()
        
        if not username or not password:
            print("❌ חסרים פרטים")
            return
        
        # עדכון במסד הנתונים
        with app.app_context():
            try:
                settings = EmailSettings.get_settings()
                
                settings.smtp_server = alt['server']
                settings.smtp_port = alt['port']
                settings.smtp_use_tls = True
                settings.smtp_username = username
                settings.smtp_password = password
                settings.smtp_from_email = username
                settings.smtp_from_name = 'BDNHOST'
                
                db.session.commit()
                
                print(f"\n✅ {alt['name']} הוגדר בהצלחה!")
                print(f"📧 שולח: BDNHOST <{username}>")
                print("\n🔄 יש לאתחל את השרת")
                
            except Exception as e:
                print(f"❌ שגיאה: {e}")
    
    else:
        print("❌ בחירה לא תקינה")

if __name__ == "__main__":
    setup_alternative_smtp()