#!/usr/bin/env python3
"""
Send manual SMS to customer who couldn't receive response due to number format issues
"""

import requests
import json

def send_manual_sms():
    """Send SMS to customer 0544995151 with the quote response"""
    
    # SMS4FREE API configuration
    api_url = "https://api.sms4free.co.il/ApiSMS/v2/SendSMS"
    
    params = {
        "key": "iHXHOETxM",
        "user": "0544995151", 
        "pass": "59505289",
        "sender": "0544995151",
        "recipient": "972544995151",
        "msg": """שלום! קיבלתי את הודעתך: "אני רוצה הצעת מחיר לאתר תדמית ואיחסון לשנה"

הכנתי עבורך הצעת מחיר מותאמת אישית 📋

💰 סה"כ: 1,170₪ (כולל מס ע"מ)
⏰ תוקף ההצעה: 16/08/2025

👀 לצפיה ואישור/דחיית ההצעה:
https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev/quote/Q20250717-EKAWKJ

ההצעה כוללת פירוט מלא של כל השירותים והעלויות.
המס ע"מ (17%) יתווסף לחשבון הסופי.

יש לך שאלות? אשמח לעזור! 😊"""
    }
    
    try:
        response = requests.post(api_url, json=params, headers={'Content-Type': 'application/json'})
        result = response.json()
        print(f"SMS API Response: {result}")
        
        if result.get('status', 0) > 0:
            print("✅ SMS sent successfully!")
            return True
        else:
            print(f"❌ SMS failed: {result.get('message', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"❌ Error sending SMS: {str(e)}")
        return False

if __name__ == "__main__":
    send_manual_sms()