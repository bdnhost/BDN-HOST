"""
דוגמאות לשימוש ב-API החיצוני
מדריך מעשי לחיבור למערכת הלידים
"""

import requests
import json

# כתובת הבסיס
BASE_URL = "https://sms4bizz.top"

# מפתחות API זמינים (תלוי במקור הלידים שלך)
API_KEYS = {
    'general': 'general_api_2024_secure_key',
    'facebook_leads': 'fb_leads_2024_secure_key',
    'google_ads': 'ga_leads_2024_secure_key', 
    'website_forms': 'web_forms_2024_secure_key',
    'landing_pages': 'lp_forms_2024_secure_key'
}

def test_api_status():
    """בדיקת סטטוס API"""
    print("🔍 בדיקת סטטוס API...")
    
    headers = {
        'X-API-Key': API_KEYS['general'],
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(f"{BASE_URL}/api/leads/status", headers=headers)
        print(f"📊 סטטוס תגובה: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ ה-API פעיל!")
            print(f"📈 סטטיסטיקות: {data.get('statistics', {})}")
            print(f"🔗 נקודות קצה זמינות: {data.get('endpoints', [])}")
        elif response.status_code == 401:
            print("❌ שגיאת אימות - בדוק את מפתח ה-API")
        else:
            print(f"❌ שגיאה: {response.text}")
            
    except Exception as e:
        print(f"❌ שגיאת חיבור: {str(e)}")

def create_single_lead():
    """יצירת ליד בודד"""
    print("\n📝 יצירת ליד בודד...")
    
    headers = {
        'X-API-Key': API_KEYS['general'],
        'Content-Type': 'application/json'
    }
    
    # נתוני הליד
    lead_data = {
        "name": "יוסי כהן",
        "phone": "0501234567",
        "email": "yossi@example.com",
        "source": "website_contact_form",
        "business_category": "web_development",
        "notes": "מעוניין באתר חדש לעסק",
        "brand": "הדרכות BDNHOST"  # או brand_id: 1
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/leads/create", 
                               headers=headers, 
                               json=lead_data)
        
        print(f"📊 סטטוס תגובה: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ ליד נוצר בהצלחה!")
            print(f"🆔 מזהה ליד: {data.get('lead_id')}")
            print(f"👤 שם: {data.get('lead_name')}")
        else:
            print(f"❌ שגיאה: {response.text}")
            
    except Exception as e:
        print(f"❌ שגיאת חיבור: {str(e)}")

def create_bulk_leads():
    """יצירת מספר לידים בבת אחת"""
    print("\n📝 יצירת לידים מרובים...")
    
    headers = {
        'X-API-Key': API_KEYS['general'],
        'Content-Type': 'application/json'
    }
    
    # מערך של לידים
    bulk_data = {
        "leads": [
            {
                "name": "שרה לוי",
                "phone": "0507654321",
                "email": "sara@example.com",
                "source": "facebook_ads",
                "notes": "מעוניינת בהדרכות שיווק דיגיטלי"
            },
            {
                "name": "דוד ישראלי",
                "phone": "0521112233",
                "source": "google_ads",
                "business_category": "real_estate",
                "notes": "חיפוש נכס למכירה"
            },
            {
                "name": "מרים גולד",
                "email": "miriam@example.com",
                "source": "newsletter_signup",
                "notes": "הרשמה לניוזלטר"
            }
        ]
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/leads/bulk", 
                               headers=headers, 
                               json=bulk_data)
        
        print(f"📊 סטטוס תגובה: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ עיבוד לידים הושלם!")
            print(f"✅ נוצרו: {data.get('created_count', 0)} לידים")
            print(f"❌ נכשלו: {data.get('failed_count', 0)} לידים")
            
            if data.get('failed_leads'):
                print("❌ לידים שנכשלו:")
                for failed in data['failed_leads']:
                    print(f"   - מקום {failed['index']}: {failed['error']}")
        else:
            print(f"❌ שגיאה: {response.text}")
            
    except Exception as e:
        print(f"❌ שגיאת חיבור: {str(e)}")

def test_wrong_api_key():
    """בדיקה עם מפתח שגוי - להדגמת שגיאת 401"""
    print("\n🔍 בדיקה עם מפתח API שגוי...")
    
    headers = {
        'X-API-Key': 'wrong_key_example',  # מפתח שגוי במכוון
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(f"{BASE_URL}/api/leads/status", headers=headers)
        print(f"📊 סטטוס תגובה: {response.status_code}")
        
        if response.status_code == 401:
            print("❌ שגיאת 401: מפתח API לא תקין (כפי שצפוי)")
            print(f"📄 הודעה: {response.json()}")
        else:
            print(f"🤔 תגובה לא צפויה: {response.text}")
            
    except Exception as e:
        print(f"❌ שגיאת חיבור: {str(e)}")

def test_missing_api_key():
    """בדיקה ללא מפתח API"""
    print("\n🔍 בדיקה ללא מפתח API...")
    
    headers = {
        'Content-Type': 'application/json'
        # בכוון לא כוללים X-API-Key
    }
    
    try:
        response = requests.get(f"{BASE_URL}/api/leads/status", headers=headers)
        print(f"📊 סטטוס תגובה: {response.status_code}")
        
        if response.status_code == 401:
            print("❌ שגיאת 401: חסר מפתח API (כפי שצפוי)")
            print(f"📄 הודעה: {response.json()}")
        else:
            print(f"🤔 תגובה לא צפויה: {response.text}")
            
    except Exception as e:
        print(f"❌ שגיאת חיבור: {str(e)}")

if __name__ == "__main__":
    print("🚀 בדיקת API החיצוני לקבלת לידים")
    print("=" * 50)
    
    # בדיקות שונות
    test_api_status()
    test_wrong_api_key() 
    test_missing_api_key()
    create_single_lead()
    create_bulk_leads()
    
    print("\n" + "=" * 50)
    print("🎯 סיכום:")
    print("✅ אם קיבלת 200 - המערכת עובדת תקין")
    print("❌ אם קיבלת 401 - בדוק את מפתח ה-API")
    print("❌ אם יש שגיאות חיבור - בדוק את כתובת השרת")