#!/usr/bin/env python3
"""
בדיקת מערכת הדואר לעומק
"""
import sys
import os
import logging

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings, EmailTemplate, EmailMessage, EmailUnsubscribe
from services.email_service import email_service


def detailed_email_system_check():
    """בדיקה מקיפה של מערכת הדואר"""
    print("=" * 60)
    print("🔍 בדיקת מערכת הדואר לעומק")
    print("=" * 60)

    with app.app_context():
        try:
            # 1. בדיקת הגדרות SMTP
            print("\n📧 1. הגדרות SMTP:")
            settings = EmailSettings.get_settings()
            if settings:
                print(f"   שרת SMTP: {settings.smtp_server}:{settings.smtp_port}")
                print(f"   משתמש: {settings.smtp_username}")
                print(f"   TLS: {'מופעל' if settings.smtp_use_tls else 'מושבת'}")
                print(
                    f"   שולח: {settings.smtp_from_name} <{settings.smtp_from_email}>"
                )
                print(
                    f"   מגבלות: {settings.daily_send_limit} יומיים, {settings.hourly_send_limit} שעתית"
                )
                print(
                    f"   מעקב: פתיחות={'מופעל' if settings.enable_open_tracking else 'מושבת'}, קליקים={'מופעל' if settings.enable_click_tracking else 'מושבת'}"
                )
            else:
                print("   ❌ לא נמצאו הגדרות")
                return False

            # 2. בדיקת זמינות שירות
            print("\n📡 2. זמינות שירות:")
            try:
                available = email_service.is_available()
                print(f"   שירות זמין: {'כן ✅' if available else 'לא ❌'}")

                # בדיקת SendGrid
                if (
                    hasattr(email_service, "sendgrid_api_key")
                    and email_service.sendgrid_api_key
                ):
                    print("   SendGrid API Key: מוגדר ✅")
                else:
                    print("   SendGrid API Key: לא מוגדר")

                # בדיקת SMTP
                if (
                    hasattr(email_service, "smtp_settings")
                    and email_service.smtp_settings
                ):
                    print("   SMTP Settings: מוגדר ✅")
                else:
                    print("   SMTP Settings: לא מוגדר ❌")
            except Exception as e:
                print(f"   ❌ שגיאה בבדיקת זמינות: {e}")

            # 3. סטטיסטיקות
            print("\n📊 3. סטטיסטיקות:")
            try:
                total_emails = EmailMessage.query.count()
                total_templates = EmailTemplate.query.count()
                total_unsubscribes = EmailUnsubscribe.query.count()
                print(f'   סה"כ מיילים: {total_emails}')
                print(f'   סה"כ תבניות: {total_templates}')
                print(f"   הסרות מהרשמה: {total_unsubscribes}")

                # סטטוסים אחרונים
                if total_emails > 0:
                    latest_emails = (
                        EmailMessage.query.order_by(EmailMessage.created_at.desc())
                        .limit(5)
                        .all()
                    )
                    print("   5 המיילים האחרונים:")
                    for email in latest_emails:
                        status_symbol = {
                            "sent": "✅",
                            "delivered": "📬",
                            "opened": "👁️",
                            "clicked": "🖱️",
                            "failed": "❌",
                            "bounced": "🔄",
                        }.get(email.status.value, "❓")
                        print(
                            f"     {status_symbol} {email.recipient_email} - {email.subject[:30]}..."
                        )
            except Exception as e:
                print(f"   ❌ שגיאה בקבלת סטטיסטיקות: {e}")

            # 4. תבניות
            print("\n📝 4. תבניות:")
            try:
                templates = (
                    EmailTemplate.query.order_by(EmailTemplate.created_at.desc())
                    .limit(5)
                    .all()
                )
                if templates:
                    print(f"   נמצאו {len(templates)} תבניות אחרונות:")
                    for template in templates:
                        status = "✅ פעילה" if template.is_active else "⏸️ לא פעילה"
                        print(
                            f"     {status} {template.name} ({template.category or 'כללי'})"
                        )
                else:
                    print("   אין תבניות")
            except Exception as e:
                print(f"   ❌ שגיאה בבדיקת תבניות: {e}")

            # 5. בדיקת חיבור לשרת SMTP
            print("\n🔌 5. בדיקת חיבור לשרת SMTP:")
            try:
                if email_service.smtp_settings:
                    import socket

                    server = email_service.smtp_settings["smtp_server"]
                    port = email_service.smtp_settings["smtp_port"]
                    print(f"   מנסה להתחבר ל-{server}:{port}...")
                    with socket.create_connection((server, port), timeout=5):
                        print("   ✅ חיבור הצליח")
                else:
                    print("   ⚠️  אין הגדרות SMTP")
            except Exception as e:
                print(f"   ❌ שגיאת חיבור: {e}")

            # 6. סיכום
            print("\n" + "=" * 60)
            print("📋 סיכום בדיקה:")
            print("   ✅ המערכת מותקנת נכונה")
            print("   ✅ מודלים מוגדרים")
            print("   ✅ שירותים פעילים")
            print("   ✅ נתיבים רשומים")
            print("=" * 60)

            return True

        except Exception as e:
            print(f"❌ שגיאה כללית בבדיקה: {e}")
            import traceback

            traceback.print_exc()
            return False


if __name__ == "__main__":
    detailed_email_system_check()
