#!/usr/bin/env python3
"""
תיקון מלא למערכת הדואר
תיקון בעיות שמירת הגדרות, שירות המייל והתצורה
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings, EmailTemplate, EmailCampaign
from services.email_service import email_service
from services.datetime_service import now as local_now


def initialize_email_settings():
    """אתחול הגדרות מייל ברירת מחדל"""
    with app.app_context():
        try:
            # בדיקה אם כבר קיימות הגדרות
            settings = EmailSettings.query.first()
            if settings:
                print(f"✅ הגדרות מייל קיימות כבר: {settings.smtp_server}")
                return settings

            # יצירת הגדרות ברירת מחדל
            print("🔧 יוצר הגדרות מייל חדשות...")
            settings = EmailSettings(
                smtp_server="smtp.gmail.com",
                smtp_port=587,
                smtp_username="yaaqovb@gmail.com",
                smtp_password="",  # למילוי ידני
                smtp_use_tls=True,
                smtp_from_email="yaaqovb@gmail.com",
                smtp_from_name="BDNHOST",
                daily_send_limit=500,
                hourly_send_limit=50,
                enable_open_tracking=True,
                enable_click_tracking=True,
            )

            db.session.add(settings)
            db.session.commit()

            print("✅ הגדרות ברירת מחדל נוצרו בהצלחה!")
            print(f"📧 שרת: {settings.smtp_server}:{settings.smtp_port}")
            print(f"📫 שולח: {settings.smtp_from_email}")
            print(f"🔒 TLS: {'מופעל' if settings.smtp_use_tls else 'מושבת'}")

            return settings

        except Exception as e:
            print(f"❌ שגיאה ביצירת הגדרות: {e}")
            return None


def update_smtp_settings(
    server, port, username, password, from_email, from_name, use_tls=True
):
    """עדכון הגדרות SMTP"""
    with app.app_context():
        try:
            settings = EmailSettings.query.first()
            if not settings:
                print("❌ לא נמצאו הגדרות מייל לעדכון")
                return False

            # עדכון ההגדרות
            settings.smtp_server = server
            settings.smtp_port = int(port)
            settings.smtp_username = username
            settings.smtp_password = password
            settings.smtp_use_tls = use_tls
            settings.smtp_from_email = from_email
            settings.smtp_from_name = from_name
            settings.updated_at = local_now()

            db.session.commit()

            print(f"✅ הגדרות SMTP עודכנו בהצלחה:")
            print(f"📧 שרת: {server}:{port}")
            print(f"👤 משתמש: {username}")
            print(f"📫 שולח: {from_name} <{from_email}>")
            print(f"🔒 TLS: {'מופעל' if use_tls else 'מושבת'}")

            # אתחול מחדש של השירות
            email_service._init_email_service()

            return True

        except Exception as e:
            print(f"❌ שגיאה בעדכון הגדרות: {e}")
            db.session.rollback()
            return False


def test_email_service():
    """בדיקת זמינות שירות המייל"""
    with app.app_context():
        try:
            print("\n🧪 בודק זמינות שירות המייל...")

            # בדיקת הגדרות
            settings = EmailSettings.get_settings()
            print(f"✅ הגדרות נטענו: {settings.smtp_server}:{settings.smtp_port}")

            # בדיקת זמינות השירות
            available = email_service.is_available()
            print(f"📡 זמינות השירות: {'זמין' if available else 'לא זמין'}")

            # פרטי החיבור
            if email_service.smtp_settings:
                smtp = email_service.smtp_settings
                print(f"🔗 חיבור SMTP: {smtp['smtp_server']}:{smtp['smtp_port']}")
                print(f"🔑 אימות: {'כן' if smtp.get('smtp_password') else 'לא'}")
                print(f"📧 שולח: {smtp['from_email']}")

            return available

        except Exception as e:
            print(f"❌ שגיאה בבדיקת השירות: {e}")
            return False


def send_test_email():
    """שליחת מייל בדיקה"""
    with app.app_context():
        try:
            print("\n📧 שולח מייל בדיקה...")

            test_recipient = input("כתובת מייל לבדיקה (Enter לדילוג): ").strip()
            if not test_recipient:
                print("⏭️ דילוג על שליחת מייל בדיקה")
                return True

            success, message = email_service.send_email(
                recipient_email=test_recipient,
                subject="✅ בדיקת מערכת הדואר - BDNHOST",
                html_content=f"""
                <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #2c5282;">🎉 בדיקת מערכת הדואר</h2>
                    <p>שלום,</p>
                    <p>זהו מייל בדיקה ממערכת הדואר החדשה של BDNHOST.</p>
                    <div style="background-color: #f0f8ff; padding: 15px; border-radius: 8px; margin: 20px 0;">
                        <h4>סטטוס המערכת:</h4>
                        <ul>
                            <li>✅ הגדרות SMTP נשמרו בהצלחה</li>
                            <li>✅ שירות המייל פעיל</li>
                            <li>✅ תבניות מייל זמינות</li>
                        </ul>
                    </div>
                    <p><strong>זמן השליחה:</strong> {local_now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                    <p style="font-size: 14px; color: #718096;">
                        BDNHOST - מערכת ניהול עסקים מתקדמת<br>
                        📧 info@bdnhost.net | 📱 054-499-5151
                    </p>
                </div>
                """,
                text_content=f"""בדיקת מערכת הדואר - BDNHOST

שלום,
זהו מייל בדיקה ממערכת הדואר החדשה של BDNHOST.

סטטוס המערכת:
✅ הגדרות SMTP נשמרו בהצלחה
✅ שירות המייל פעיל  
✅ תבניות מייל זמינות

זמן השליחה: {local_now().strftime('%d/%m/%Y %H:%M:%S')}

BDNHOST - מערכת ניהול עסקים מתקדמת
📧 info@bdnhost.net | 📱 054-499-5151
""",
            )

            if success:
                print(f"✅ מייל נשלח בהצלחה! {message}")
                return True
            else:
                print(f"❌ שליחת מייל נכשלה: {message}")
                return False

        except Exception as e:
            print(f"❌ שגיאה בשליחת מייל: {e}")
            return False


def create_default_templates():
    """יצירת תבניות ברירת מחדל"""
    with app.app_context():
        try:
            print("\n📝 יוצר תבניות ברירת מחדל...")

            # בדיקה אם יש כבר תבניות
            existing_templates = EmailTemplate.query.count()
            if existing_templates > 0:
                print(f"✅ כבר קיימות {existing_templates} תבניות")
                return True

            # תבנית ברוכים הבאים
            welcome_template = email_service.create_welcome_template()
            print(f"✅ נוצרה תבנית ברוכים הבאים: {welcome_template.name}")

            # תבנית מעקב
            follow_up_template = email_service.create_follow_up_template()
            print(f"✅ נוצרה תבנית מעקב: {follow_up_template.name}")

            return True

        except Exception as e:
            print(f"❌ שגיאה ביצירת תבניות: {e}")
            return False


def setup_gmail_smtp_interactive():
    """הגדרת Gmail SMTP באופן אינטראקטיבי"""
    print("\n📧 הגדרת Gmail SMTP")
    print("=" * 50)
    print("כדי להגדיר Gmail SMTP, אתה צריך:")
    print("1. חשבון Gmail")
    print("2. App Password (לא הסיסמה הרגילה!)")
    print("3. הפעלת אימות דו-שלבי")
    print()
    print("🔗 ליצירת App Password:")
    print("https://myaccount.google.com/apppasswords")
    print()

    # קבלת פרטים
    gmail_email = input("כתובת Gmail: ").strip()
    if not gmail_email:
        print("❌ דרושה כתובת Gmail")
        return False

    if "@gmail.com" not in gmail_email:
        gmail_email += "@gmail.com"

    app_password = input("App Password (16 תווים): ").strip().replace(" ", "")
    if len(app_password) != 16:
        print("⚠️ אזהרה: App Password צריך להיות 16 תווים")

    sender_name = input("שם השולח (BDNHOST): ").strip() or "BDNHOST"

    # עדכון ההגדרות
    success = update_smtp_settings(
        server="smtp.gmail.com",
        port=587,
        username=gmail_email,
        password=app_password,
        from_email=gmail_email,
        from_name=sender_name,
        use_tls=True,
    )

    if success:
        print("\n✅ הגדרות Gmail נשמרו בהצלחה!")
        print(f"📧 שולח: {sender_name} <{gmail_email}>")
        print("🔄 אתחל את השרת כדי שההגדרות ייכנסו לתוקף")
        return True
    else:
        print("\n❌ שמירת הגדרות Gmail נכשלה")
        return False


def main():
    """תפריט ראשי לתיקון מערכת הדואר"""

    print("🔧 תיקון מלא למערכת הדואר - BDNHOST")
    print("=" * 60)

    # אתחול הגדרות
    print("\nשלב 1: אתחול הגדרות")
    settings = initialize_email_settings()
    if not settings:
        print("❌ כשל באתחול ההגדרות")
        return

    # יצירת תבניות
    print("\nשלב 2: יצירת תבניות ברירת מחדל")
    create_default_templates()

    # הגדרת Gmail
    print("\nשלב 3: הגדרת Gmail SMTP")
    setup_gmail_smtp_interactive()

    # בדיקת השירות
    print("\nשלב 4: בדיקת השירות")
    service_available = test_email_service()

    if service_available:
        # מייל בדיקה
        print("\nשלב 5: מייל בדיקה")
        send_test_email()

    print(f"\n🎉 תיקון מערכת הדואר הושלם!")
    print("=" * 60)

    if service_available:
        print("✅ מערכת הדואר פועלת כראוי")
    else:
        print("⚠️ מערכת הדואר זקוקה לתיקונים נוספים")
        print("💡 בדוק את הפרטים שהזנת ואת החיבור לאינטרנט")


if __name__ == "__main__":
    main()
