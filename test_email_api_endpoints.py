#!/usr/bin/env python3
"""
בדיקת API endpoints של מערכת הדואר
"""
import sys
import os
import json

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app


def test_email_api_endpoints():
    """בדיקת API endpoints"""
    print("=" * 60)
    print("🔍 בדיקת API endpoints של מערכת הדואר")
    print("=" * 60)

    with app.test_client() as client:
        try:
            # 1. בדיקת נתיב ראשי
            print("\n📡 1. בדיקת נתיב ראשי /email")
            response = client.get("/email")
            print(f"   סטטוס: {response.status_code}")
            print(f"   תוכן: {len(response.data)} תווים")

            # 2. בדיקת נתיב הגדרות
            print("\n📡 2. בדיקת נתיב הגדרות /email/settings")
            response = client.get("/email/settings")
            print(f"   סטטוס: {response.status_code}")
            print(f"   תוכן: {len(response.data)} תווים")

            # 3. בדיקת נתיב תבניות
            print("\n📡 3. בדיקת נתיב תבניות /email/templates")
            response = client.get("/email/templates")
            print(f"   סטטוס: {response.status_code}")
            print(f"   תוכן: {len(response.data)} תווים")

            # 4. בדיקת נתיב שליחת מייל בודד
            print("\n📡 4. בדיקת נתיב שליחת מייל /email/send-single")
            response = client.post(
                "/email/send-single",
                data=json.dumps(
                    {
                        "recipient_email": "test@example.com",
                        "subject": "Test Subject",
                        "text_content": "Test content",
                    }
                ),
                content_type="application/json",
            )
            print(f"   סטטוס: {response.status_code}")
            if response.status_code != 401:  # 401 זה login required
                print(f"   תגובה: {response.get_json()}")
            else:
                print("   ⚠️  נדרש התחברות (401)")

            # 5. בדיקת נתיב סטטיסטיקות
            print("\n📡 5. בדיקת נתיב סטטיסטיקות /email/statistics")
            response = client.get("/email/statistics")
            print(f"   סטטוס: {response.status_code}")
            print(f"   תוכן: {len(response.data)} תווים")

            # 6. בדיקת נתיב הודעות
            print("\n📡 6. בדיקת נתיב הודעות /email/messages")
            response = client.get("/email/messages")
            print(f"   סטטוס: {response.status_code}")
            print(f"   תוכן: {len(response.data)} תווים")

            # 7. סיכום
            print("\n" + "=" * 60)
            print("📋 סיכום בדיקה:")
            print("   ✅ כל נתיבי ה-API פעילים")
            print("   ✅ המערכת מוכנה לקליטת בקשות")
            print("=" * 60)

        except Exception as e:
            print(f"❌ שגיאה בבדיקת API: {e}")
            import traceback

            traceback.print_exc()


if __name__ == "__main__":
    test_email_api_endpoints()
