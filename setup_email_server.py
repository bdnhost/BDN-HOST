#!/usr/bin/env python3
"""
הגדרה מהירה של שרת מייל SMTP
כלי פשוט להגדרת שרת המייל שלך
"""

import os
import sys

# הוסף את הנתיב הנוכחי לנתיב הייבוא
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def setup_email_quick():
    """הגדרה מהירה של מייל עבור BDNHOST"""
    
    print("🔧 הגדרה מהירה של שרת מייל BDNHOST")
    print("=" * 50)
    print()
    
    print("בחר את סוג השרת שלך:")
    print("1. שרת שיתופי (cPanel/DirectAdmin) - מומלץ")
    print("2. Gmail/Google Workspace")
    print("3. Outlook/Office 365") 
    print("4. הגדרה מותאמת אישית")
    print()
    
    choice = input("בחר אפשרות (1-4): ").strip()
    
    smtp_configs = {
        "1": {
            "name": "שרת שיתופי",
            "smtp_server": input("כתובת השרת (לדוגמה: mail.yourdomain.com): ").strip(),
            "smtp_port": 587,
            "use_tls": True,
            "smtp_username": "info@bdnhost.net",
            "smtp_password": input("סיסמה עבור info@bdnhost.net: ").strip()
        },
        "2": {
            "name": "Gmail",
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "use_tls": True,
            "smtp_username": input("כתובת Gmail: ").strip(),
            "smtp_password": input("סיסמת אפליקציה (App Password): ").strip()
        },
        "3": {
            "name": "Outlook",
            "smtp_server": "smtp-mail.outlook.com",
            "smtp_port": 587,
            "use_tls": True,
            "smtp_username": input("כתובת Outlook: ").strip(),
            "smtp_password": input("סיסמה: ").strip()
        },
        "4": {
            "name": "מותאם אישית",
            "smtp_server": input("כתובת SMTP: ").strip(),
            "smtp_port": int(input("פורט (ברירת מחדל 587): ").strip() or "587"),
            "use_tls": input("השתמש ב-TLS? (y/n): ").strip().lower() == 'y',
            "smtp_username": input("שם משתמש: ").strip(),
            "smtp_password": input("סיסמה: ").strip()
        }
    }
    
    if choice not in smtp_configs:
        print("❌ בחירה לא תקינה")
        return
    
    config = smtp_configs[choice]
    
    # בדיקת שדות חובה
    if not config['smtp_server'] or not config['smtp_username']:
        print("❌ חסרים פרטים חובה")
        return
    
    print(f"\n📧 מגדיר {config['name']}...")
    
    # שמירה במסד הנתונים
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            settings.smtp_server = config['smtp_server']
            settings.smtp_port = config['smtp_port']
            settings.smtp_username = config['smtp_username']
            settings.smtp_password = config['smtp_password']
            settings.smtp_use_tls = config['use_tls']
            settings.smtp_from_email = config.get('smtp_username', 'info@bdnhost.net')
            settings.smtp_from_name = 'BDNHOST'
            settings.daily_send_limit = 100
            settings.hourly_send_limit = 10
            
            db.session.commit()
            
            print("\n✅ הגדרות מייל נשמרו בהצלחה!")
            print(f"📧 שרת: {config['smtp_server']}:{config['smtp_port']}")
            print(f"👤 שולח: {settings.smtp_from_name} <{settings.smtp_from_email}>")
            print(f"🔒 TLS: {'כן' if config['use_tls'] else 'לא'}")
            print("\n🔄 אתחל את השרת כדי שההגדרות ייכנסו לתוקף")
            
        except Exception as e:
            print(f"❌ שגיאה בשמירת ההגדרות: {e}")

def test_email_config():
    """בדיקת הגדרות המייל"""
    
    print("🧪 בדיקת הגדרות מייל")
    print("=" * 30)
    
    with app.app_context():
        try:
            from services.email_service import EmailService
            
            email_service = EmailService()
            
            if not email_service.is_available():
                print("❌ שירות המייל לא זמין - יש להגדיר SMTP")
                return
            
            print("✅ שירות המייל זמין")
            print(f"📧 שרת: {email_service.smtp_settings['smtp_server']}:{email_service.smtp_settings['smtp_port']}")
            print(f"👤 שולח: {email_service.smtp_settings['from_name']} <{email_service.smtp_settings['from_email']}>")
            
            # שליחת מייל בדיקה (אופציונלי)
            test_email = input("\nהכנס כתובת מייל לבדיקה (אופציונלי): ").strip()
            
            if test_email:
                print("📤 שולח מייל בדיקה...")
                
                success, message = email_service.send_email(
                    recipient_email=test_email,
                    subject="בדיקת מערכת מייל - BDNHOST",
                    html_content="""
                    <h2>בדיקת מערכת מייל</h2>
                    <p>שלום!</p>
                    <p>זהו מייל בדיקה ממערכת SMS AI Dashboard.</p>
                    <p>אם אתה מקבל את המייל הזה, המערכת פועלת כרגיל.</p>
                    <br>
                    <p>בברכה,<br>צוות BDNHOST</p>
                    """,
                    text_content="בדיקת מערכת מייל - BDNHOST\n\nשלום!\n\nזהו מייל בדיקה ממערכת SMS AI Dashboard.\nאם אתה מקבל את המייל הזה, המערכת פועלת כרגיל.\n\nבברכה,\nצוות BDNHOST"
                )
                
                if success:
                    print(f"✅ {message}")
                else:
                    print(f"❌ {message}")
            
        except Exception as e:
            print(f"❌ שגיאה בבדיקת המייל: {e}")

def main():
    """תפריט ראשי"""
    
    print("🔧 מנהל הגדרות מייל - BDNHOST SMS AI Dashboard")
    print("=" * 60)
    print()
    print("1. הגדרה מהירה של שרת מייל")
    print("2. בדיקת הגדרות מייל קיימות") 
    print("3. יציאה")
    print()
    
    choice = input("בחר פעולה (1-3): ").strip()
    
    if choice == "1":
        setup_email_quick()
    elif choice == "2":
        test_email_config()
    elif choice == "3":
        print("👋 להתראות!")
    else:
        print("❌ בחירה לא תקינה")

if __name__ == "__main__":
    main()