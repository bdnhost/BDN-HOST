#!/usr/bin/env python3
"""
הגדרת שרת SMTP עבור דומיין SMS4BIZZ.TOP
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def setup_sms4bizz_smtp():
    """הגדרת SMTP עבור SMS4BIZZ.TOP"""
    
    print("📧 הגדרת שרת מייל SMS4BIZZ.TOP")
    print("=" * 40)
    
    # אפשרויות שרת
    smtp_options = [
        ("mail.sms4bizz.top", 587, "TLS"),
        ("mail.sms4bizz.top", 465, "SSL"),
        ("smtp.sms4bizz.top", 587, "TLS")
    ]
    
    print("אפשרויות שרת זמינות:")
    for i, (server, port, protocol) in enumerate(smtp_options, 1):
        print(f"{i}. {server}:{port} ({protocol})")
    
    print("\nהגדרות מומלצות:")
    print("• שרת: mail.sms4bizz.top:587 (TLS)")
    print("• כתובת משלח: info@sms4bizz.top")
    print("• או: noreply@sms4bizz.top")
    
    # קבלת פרטים מהמשתמש
    server_choice = input("\nבחר שרת (1-3) או הכנס שרת מותאם: ").strip()
    
    if server_choice in ['1', '2', '3']:
        server, port, protocol = smtp_options[int(server_choice) - 1]
        use_tls = protocol == "TLS"
    else:
        # שרת מותאם
        server = input("כתובת שרת SMTP: ").strip() or "mail.sms4bizz.top"
        port = int(input("פורט (587/465): ").strip() or "587")
        use_tls = port == 587
    
    # פרטי התחברות
    username = input(f"כתובת מייל (לדוגמה info@sms4bizz.top): ").strip()
    password = input("סיסמה: ").strip()
    
    if not username or not password:
        print("❌ חסרים פרטי התחברות")
        return
    
    # שמירה במסד הנתונים
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            # עדכון הגדרות
            settings.smtp_server = server
            settings.smtp_port = port
            settings.smtp_use_tls = use_tls
            settings.smtp_username = username
            settings.smtp_password = password
            settings.smtp_from_email = username
            settings.smtp_from_name = 'SMS4BIZZ'
            settings.daily_send_limit = 200  # מגבלה יומית גבוהה יותר
            settings.hourly_send_limit = 20
            
            db.session.commit()
            
            print("\n✅ הגדרות SMS4BIZZ.TOP נשמרו בהצלחה!")
            print(f"📧 שרת: {server}:{port}")
            print(f"👤 שולח: SMS4BIZZ <{username}>")
            print(f"🔒 הגנה: {'TLS' if use_tls else 'SSL'}")
            print("\n🔄 יש לאתחל את השרת כדי שההגדרות ייכנסו לתוקף")
            
        except Exception as e:
            print(f"❌ שגיאה בשמירת ההגדרות: {e}")

def test_sms4bizz_connection():
    """בדיקת חיבור לשרת SMS4BIZZ"""
    
    print("🧪 בדיקת חיבור לשרת SMS4BIZZ.TOP")
    print("=" * 40)
    
    with app.app_context():
        try:
            from services.email_service import EmailService
            
            email_service = EmailService()
            
            if not email_service.is_available():
                print("❌ שירות המייל לא זמין")
                return
            
            print("✅ שירות המייל זמין")
            print(f"📧 שרת: {email_service.smtp_settings['smtp_server']}:{email_service.smtp_settings['smtp_port']}")
            
            # בדיקת שליחה (אופציונלי)
            test_send = input("\nלשלוח מייל בדיקה? (y/n): ").strip().lower()
            
            if test_send == 'y':
                test_email = input("כתובת מייל לבדיקה: ").strip()
                
                if test_email:
                    print("📤 שולח מייל בדיקה...")
                    
                    success, message = email_service.send_email(
                        recipient_email=test_email,
                        subject="בדיקת מערכת מייל - SMS4BIZZ.TOP",
                        html_content="""
                        <div dir="rtl">
                        <h2>בדיקת מערכת מייל SMS4BIZZ</h2>
                        <p>שלום,</p>
                        <p>זהו מייל בדיקה ממערכת SMS AI Dashboard של SMS4BIZZ.TOP.</p>
                        <p>אם אתה רואה את המייל הזה, החיבור לשרת עובד בהצלחה!</p>
                        <hr>
                        <p><strong>פרטים טכניים:</strong></p>
                        <ul>
                            <li>דומיין: SMS4BIZZ.TOP</li>
                            <li>מערכת: SMS AI Dashboard</li>
                            <li>זמן שליחה: """ + str(__import__('datetime').datetime.now()) + """</li>
                        </ul>
                        <br>
                        <p>בהצלחה,<br>מערכת SMS4BIZZ</p>
                        </div>
                        """,
                        text_content="בדיקת מערכת מייל SMS4BIZZ.TOP\n\nשלום!\n\nזהו מייל בדיקה ממערכת SMS AI Dashboard של SMS4BIZZ.TOP.\nאם אתה רואה את המייל הזה, החיבור לשרת עובד בהצלחה!\n\nבהצלחה,\nמערכת SMS4BIZZ"
                    )
                    
                    if success:
                        print(f"✅ מייל נשלח בהצלחה!")
                        print("בדוק את תיבת המייל שלך")
                    else:
                        print(f"❌ שליחה נכשלה: {message}")
            
        except Exception as e:
            print(f"❌ שגיאה בבדיקה: {e}")

def main():
    print("🔧 מנהל הגדרות SMS4BIZZ SMTP")
    print("=" * 40)
    print("1. הגדר שרת SMTP חדש")
    print("2. בדוק חיבור קיים")
    print("3. יציאה")
    
    choice = input("\nבחר פעולה (1-3): ").strip()
    
    if choice == "1":
        setup_sms4bizz_smtp()
    elif choice == "2":
        test_sms4bizz_connection()
    elif choice == "3":
        print("👋 להתראות!")
    else:
        print("❌ בחירה לא תקינה")

if __name__ == "__main__":
    main()