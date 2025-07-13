#!/usr/bin/env python3
"""
סקריפט בדיקה לאינטגרציה עם N8N
מבצע בדיקות לכל נקודות הקצה החדשות
"""

import json
import requests
from datetime import datetime

# הגדרות
BASE_URL = "https://ai-message-analytics-yaaqovb.replit.app"
API_KEY = "YOUR_API_KEY_HERE"  # החלף עם המפתח האמיתי
N8N_WEBHOOK_URL = "YOUR_N8N_WEBHOOK_URL_HERE"  # החלף עם הURL של N8N

# Headers לבקשות
HEADERS = {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY
}

def test_n8n_status():
    """בדיקת סטטוס האינטגרציה"""
    print("🔍 בדיקת סטטוס N8N...")
    
    try:
        response = requests.get(f"{BASE_URL}/api/n8n/status")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ סטטוס: {data.get('success')}")
            print(f"📊 Webhooks: {data.get('webhook_count', 0)}")
            print(f"🔗 Endpoints: {len(data.get('endpoints', {}))}")
            return True
        else:
            print(f"❌ שגיאה: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ שגיאה: {str(e)}")
        return False

def test_webhook_to_n8n():
    """בדיקת שליחת webhook ל-N8N"""
    print("\n🔄 בדיקת שליחת webhook ל-N8N...")
    
    if not N8N_WEBHOOK_URL or N8N_WEBHOOK_URL == "YOUR_N8N_WEBHOOK_URL_HERE":
        print("⚠️  נדרש להגדיר N8N_WEBHOOK_URL")
        return False
    
    # נתוני בדיקה
    test_data = {
        "event_type": "message_received",
        "timestamp": datetime.now().isoformat(),
        "data": {
            "message_id": "TEST_123",
            "phone_number": "0501234567",
            "message_content": "שלום, זה הודעת בדיקה",
            "direction": "inbound",
            "timestamp": datetime.now().isoformat(),
            "thread_id": "test_thread",
            "sender_id": "test_sender",
            "existing_analysis": {
                "sentiment": "neutral",
                "intent": "test",
                "business_category": "general"
            }
        }
    }
    
    try:
        response = requests.post(N8N_WEBHOOK_URL, json=test_data, timeout=10)
        if response.status_code == 200:
            print("✅ Webhook נשלח בהצלחה ל-N8N")
            return True
        else:
            print(f"❌ שגיאה בשליחה: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ שגיאה בשליחה: {str(e)}")
        return False

def test_update_message_analysis():
    """בדיקת עדכון ניתוח הודעה"""
    print("\n📝 בדיקת עדכון ניתוח הודעה...")
    
    # נתוני בדיקה
    test_data = {
        "message_id": "1",  # ID של הודעה קיימת
        "message_code": "TEST-M-20241213-1430-ABC",
        "analysis": {
            "sentiment": "positive",
            "intent": "inquiry",
            "secondary_intent": "information_request",
            "business_category": "real_estate",
            "urgency": "medium",
            "confidence": 85.5,
            "topics": ["דירה", "מחיר", "תיאום פגישה"],
            "entities": ["תל אביב", "3 חדרים"]
        },
        "evaluation": {
            "requires_response": True,
            "is_urgent": False,
            "business_opportunity": True
        },
        "n8n_processed": True,
        "processing_timestamp": datetime.now().isoformat()
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/n8n/messages/update-analysis",
            json=test_data,
            headers=HEADERS
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ ניתוח עודכן: {data.get('message_code')}")
            return True
        else:
            print(f"❌ שגיאה: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ שגיאה: {str(e)}")
        return False

def test_create_lead():
    """בדיקת יצירת/עדכון Lead"""
    print("\n👤 בדיקת יצירת Lead...")
    
    # נתוני בדיקה
    test_data = {
        "phone_number": "0501234567",
        "message_code": "TEST-M-20241213-1430-ABC",
        "business_category": "real_estate",
        "lead_source": "n8n_automation_test",
        "lead_quality": "high",
        "urgency": "medium",
        "follow_up_priority": 4,
        "analysis_data": {
            "sentiment": "positive",
            "intent": "inquiry",
            "confidence": 85.5
        }
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/n8n/leads/create-or-update",
            json=test_data,
            headers=HEADERS
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Lead {data.get('action')}: {data.get('lead_id')}")
            return True
        else:
            print(f"❌ שגיאה: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ שגיאה: {str(e)}")
        return False

def test_send_response():
    """בדיקת שליחת תגובה אוטומטית"""
    print("\n💬 בדיקת שליחת תגובה...")
    
    # נתוני בדיקה
    test_data = {
        "phone_number": "0501234567",
        "message_content": "שלום! תודה על הפנייה. נציג יחזור אליך בהקדם.",
        "original_message_code": "TEST-M-20241213-1430-ABC",
        "response_type": "automated_n8n_test",
        "business_category": "real_estate"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/n8n/messages/send-response",
            json=test_data,
            headers=HEADERS
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ תגובה נשלחה: {data.get('success')}")
            return True
        else:
            print(f"❌ שגיאה: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ שגיאה: {str(e)}")
        return False

def test_webhook_endpoint():
    """בדיקת נקודת הקצה לבדיקת webhook"""
    print("\n🔗 בדיקת נקודת קצה webhook...")
    
    test_data = {
        "test": True,
        "timestamp": datetime.now().isoformat(),
        "message": "בדיקת חיבור N8N"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/n8n/webhook/test",
            json=test_data,
            headers=HEADERS
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ בדיקת webhook: {data.get('success')}")
            return True
        else:
            print(f"❌ שגיאה: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ שגיאה: {str(e)}")
        return False

def run_all_tests():
    """הרצת כל הבדיקות"""
    print("🚀 התחלת בדיקות אינטגרציה עם N8N\n")
    
    if API_KEY == "YOUR_API_KEY_HERE":
        print("⚠️  נדרש להגדיר API_KEY במשתנה API_KEY")
        return
    
    tests = [
        ("סטטוס N8N", test_n8n_status),
        ("Webhook ל-N8N", test_webhook_to_n8n),
        ("עדכון ניתוח", test_update_message_analysis),
        ("יצירת Lead", test_create_lead),
        ("שליחת תגובה", test_send_response),
        ("בדיקת Webhook", test_webhook_endpoint)
    ]
    
    results = []
    for name, test_func in tests:
        success = test_func()
        results.append((name, success))
    
    print("\n📊 סיכום תוצאות:")
    print("=" * 50)
    passed = 0
    for name, success in results:
        status = "✅ עבר" if success else "❌ נכשל"
        print(f"{name}: {status}")
        if success:
            passed += 1
    
    print(f"\n🎯 תוצאה כוללת: {passed}/{len(results)} בדיקות עברו")
    
    if passed == len(results):
        print("🎉 כל הבדיקות עברו בהצלחה!")
        print("✅ האינטגרציה עם N8N מוכנה לשימוש")
    else:
        print("⚠️  יש בעיות שצריך לתקן")
        print("🔧 בדוק את הלוגים והגדרות API")

if __name__ == "__main__":
    run_all_tests()