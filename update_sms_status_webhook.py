#!/usr/bin/env python3
"""
עדכון הגדרות SMS4FREE עבור webhook סטטוס
"""
import requests
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def update_sms_status_webhook():
    """
    עדכון הגדרות SMS4FREE עבור webhook סטטוס
    """
    # SMS4FREE API credentials
    API_KEY = "iHXHOETxM"
    USERNAME = "0544995151"
    PASSWORD = "59505289"
    
    # Webhook URL for status updates
    WEBHOOK_URL = "https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev/sms/status"
    
    print(f"🔧 עדכון הגדרות SMS4FREE עבור webhook סטטוס")
    print(f"📍 URL: {WEBHOOK_URL}")
    print(f"🔑 API Key: {API_KEY}")
    print(f"👤 Username: {USERNAME}")
    print("\n" + "="*50 + "\n")
    
    print("📋 כדי לעדכן את ההגדרות, יש לבצע את הפעולות הבאות:")
    print("\n1. היכנס לאתר SMS4FREE:")
    print("   https://sms4free.co.il/")
    print(f"   שם משתמש: {USERNAME}")
    print(f"   סיסמה: {PASSWORD}")
    
    print("\n2. עבור לדף הגדרות API:")
    print("   חפש את האזור 'API לקבלת סטטוסים של הודעות יוצאות'")
    
    print("\n3. הזן את כתובת הwebhook:")
    print(f"   {WEBHOOK_URL}")
    
    print("\n4. שמור את ההגדרות")
    
    print("\n" + "="*50 + "\n")
    print("📊 לאחר השמירה, תקבל בwebhook את הפרמטרים הבאים:")
    print("   • to - הנמען")
    print("   • status - הסטטוס של ההודעה")
    print("\n🔍 פירוט הסטטוסים:")
    print("   1 - הגיע ליעד")
    print("   5 - לא הגיע ליעד")
    print("   6 - מספר כשר")
    
    print("\n✅ בדיקת webhook:")
    print(f"   GET {WEBHOOK_URL.replace('/sms/status', '/sms/status/test')}")
    
    # Test the webhook endpoint
    try:
        test_url = WEBHOOK_URL.replace('/sms/status', '/sms/status/test')
        response = requests.get(test_url, timeout=10)
        if response.status_code == 200:
            print("✅ Webhook endpoint is accessible")
        else:
            print(f"❌ Webhook endpoint returned: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing webhook: {str(e)}")

if __name__ == "__main__":
    update_sms_status_webhook()