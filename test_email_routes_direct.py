#!/usr/bin/env python3
"""
בדיקה ישירה של נתיבי המייל ושמירת הגדרות
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings
from services.email_service import email_service
from services.datetime_service import now as local_now


def test_email_routes_registration():
    """בדיקה שנתיבי המייל נרשמים"""
    with app.app_context():
        print("🔍 בודק רישום נתיבי המייל...")

        # בדיקה שה-BLUEPRINT נרשם
        email_blueprint = None
        for rule in app.url_map.iter_rules():
            if "email" in rule.endpoint:
                print(f"✅ נתיב מייל נמצא: {rule.endpoint} -> {rule.rule}")
                email_blueprint = rule.endpoint

        if not email_blueprint:
            print("❌ לא נמצאו נתיבי מייל!")
            return False
        else:
            print("✅ נתיבי המייל נרשמים בהצלחה")
            return True


def test_settings_save():
    """בדיקת שמירת הגדרות ישירה"""
    with app.app_context():
        print("\n💾 בודק שמירת הגדרות...")

        try:
            # קבלת הגדרות קיימות
            settings = EmailSettings.get_settings()
            print(f"📧 הגדרות נוכחיות:")
            print(f"  SMTP Server: {settings.smtp_server}")
            print(f"  Username: {settings.smtp_username}")
            print(
                f"  Password: {'*' * len(settings.smtp_password) if settings.smtp_password else 'ריק'}"
            )

            # עדכון סיסמה
            test_password = "test_password_123"
            settings.smtp_password = test_password
            settings.updated_at = local_now()

            # שמירה
            db.session.commit()
            print(f"✅ הגדרות נשמרו עם סיסמה חדשה")

            # בדיקה שהשמירה עבדה
            settings_check = EmailSettings.query.first()
            if settings_check.smtp_password == test_password:
                print(f"✅ הגדרות נשמרו בהצלחה - הסיסמה נכונה")
                return True
            else:
                print(f"❌ הגדרות לא נשמרו - הסיסמה לא נכונה")
                return False

        except Exception as e:
            print(f"❌ שגיאה בשמירת הגדרות: {e}")
            db.session.rollback()
            return False


def test_form_submission():
    """בדיקה של שליחת טופס הגדרות (מומלץ)"""
    with app.app_context():
        print("\n📝 בודק שליחת טופס...")

        try:
            # יצירת בקשה חיקויה
            with app.test_client() as client:
                # נסיון לגשת לדף ההגדרות
                response = client.get("/email/settings")
                if response.status_code == 200:
                    print("✅ דף ההגדרות נגיש")
                elif response.status_code == 302:
                    print("⚠️ דף ההגדרות מפנה לכניסה (צריך התחברות)")
                else:
                    print(f"❌ בעיה בגישה לדף ההגדרות: {response.status_code}")
                    return False

                # נסיון לשלוח טופס (ללא login)
                test_data = {
                    "from_email": "test@example.com",
                    "from_name": "Test User",
                    "smtp_server": "smtp.gmail.com",
                    "smtp_port": "587",
                    "smtp_username": "test@gmail.com",
                    "smtp_password": "test123",
                    "daily_limit": "100",
                    "hourly_limit": "10",
                    "use_tls": "on",
                    "open_tracking": "on",
                    "click_tracking": "on",
                }

                response = client.post(
                    "/email/settings", data=test_data, follow_redirects=True
                )
                print(f"📤 תגובת שליחת טופס: {response.status_code}")

                return True

        except Exception as e:
            print(f"❌ שגיאה בבדיקת טופס: {e}")
            return False


def main():
    """בדיקות מלאות"""
    print("🔧 בדיקת נתיבי מייל ושמירת הגדרות")
    print("=" * 60)

    # בדיקת רישום נתיבים
    routes_ok = test_email_routes_registration()

    # בדיקת שמירה ישירה
    save_ok = test_settings_save()

    # בדיקת טופס (אם נתיבים עובדים)
    if routes_ok:
        form_ok = test_form_submission()
    else:
        form_ok = False

    print("\n" + "=" * 60)
    print("📊 תוצאות הבדיקה:")
    print(f"✅ רישום נתיבים: {'עבר' if routes_ok else 'נכשל'}")
    print(f"✅ שמירת הגדרות: {'עבר' if save_ok else 'נכשל'}")
    print(f"✅ טופס הגדרות: {'עבר' if form_ok else 'נכשל'}")

    if routes_ok and save_ok:
        print("\n🎉 המערכת עובדת! נתיבי המייל נרשמים והגדרות נשמרות")
    else:
        print("\n⚠️ יש בעיות שצריך לתקן")


if __name__ == "__main__":
    main()
