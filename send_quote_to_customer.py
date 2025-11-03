#!/usr/bin/env python3
"""
Send quote to customer who couldn't receive response due to SMS4FREE number support issue
"""

import os
import requests
import json


def send_quote_to_customer():
    """Send SMS to customer with quote Q20250717-EKAWKJ"""

    # Get base URL from environment or use local development URL
    base_url = os.environ.get("APP_BASE_URL", "http://localhost:5000")

    params = {
        "key": "iHXHOETxM",
        "user": "0544995151",
        "pass": "59505289",
        "sender": "0544995151",
        "recipient": "972544995151",
        "msg": f"""שלום! קיבלתי את הודעתך מהמספר 0584995151: "אני רוצה הצעת מחיר לאתר תדמית ואיחסון לשנה"

הכנתי עבורך הצעת מחיר מותאמת אישית 📋

💰 סה"כ: 1,170₪ (כולל מס ע"מ)
⏰ תוקף ההצעה: 16/08/2025

👀 לצפיה ואישור/דחיית ההצעה:
{base_url}/quote/Q20250717-EKAWKJ

ההצעה כוללת פירוט מלא של כל השירותים והעלויות.
המס ע"מ (17%) יתווסף לחשבון הסופי.

יש לך שאלות? אשמח לעזור! 😊

[הודעה זו נשלחה דרך מספר תקין כיוון שMMS4FREE לא תומך במספר 0584995151]""",
    }

    try:
        response = requests.post(
            "https://api.sms4free.co.il/ApiSMS/v2/SendSMS",
            json=params,
            headers={"Content-Type": "application/json"},
        )
        result = response.json()
        print(f"SMS API Response: {result}")

        if result.get("status", 0) > 0:
            print("✅ הודעה נשלחה בהצלחה ללקוח!")
            print(f"Quote URL: {base_url}/quote/Q20250717-EKAWKJ")
            return True
        else:
            print(f"❌ שגיאה בשליחת הודעה: {result.get('message', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"❌ שגיאה: {str(e)}")
        return False


if __name__ == "__main__":
    send_quote_to_customer()
