#!/usr/bin/env python3
"""
בדיקת שליחת מיילים
"""
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from services.email_service import email_service


def test_email_sending():
    """בדיקת שליחת מייל"""
    print("=" * 60)
    print("🔍 בדיקת שליחת מיילים")
    print("=" * 60)

    with app.app_context():
        try:
            print("\n📧 מנסה לשלוח מייל בדיקה...")

            # שליחת מייל בדיקה
            success, message = email_service.send_email(
                recipient_email="bdnhost@gmail.com",
                subject="בדיקת מערכת דואר - BDNHOST",
                text_content="זהו מייל בדיקה ממערכת הדואר של BDNHOST. אם קיבלת את זה, המערכת עובדת!",
                html_content='<div style="direction: rtl; font-family: Arial; text-align: right;"><h2>בדיקת מערכת דואר</h2><p>זהו מייל בדיקה ממערכת הדואר של BDNHOST.</p><p style="color: green;">אם קיבלת את זה, המערכת עובדת!</p></div>',
            )

            if success:
                print("✅ המייל נשלח בהצלחה!")
                print(f"   הודעה: {message}")
            else:
                print("❌ שליחת המייל נכשלה")
                print(f"   שגיאה: {message}")

                # נסה ללא HTML
                print("\n📧 מנסה ללא HTML...")
                success2, message2 = email_service.send_email(
                    recipient_email="bdnhost@gmail.com",
                    subject="בדיקת מערכת דואר - BDNHOST (ללא HTML)",
                    text_content="זהו מייל בדיקה ללא HTML. אם קיבלת את זה, המערכת עובדת!",
                )

                if success2:
                    print("✅ המייל נשלח בהצלחה ללא HTML!")
                    print(f"   הודעה: {message2}")
                else:
                    print("❌ גם שליחת המייל ללא HTML נכשלה")
                    print(f"   שגיאה: {message2}")

        except Exception as e:
            print(f"❌ שגיאה כללית בשליחת מייל: {e}")
            import traceback

            traceback.print_exc()


if __name__ == "__main__":
    test_email_sending()
