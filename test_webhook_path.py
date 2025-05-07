#!/usr/bin/env python
"""
קובץ בדיקה לנתיב ה-webhook
"""

import requests
import json

def test_webhook_path():
    """בדיקת נתיב ה-webhook"""
    # נבדוק נתיבים שונים
    urls = [
        "https://ai-message-analytics-yaaqovb.replit.app/sms",
        "https://ai-message-analytics-yaaqovb.replit.app/sms4free",
        "https://ai-message-analytics-yaaqovb.replit.app/webhook/sms4free"
    ]
    
    working_url = None
    
    for url in urls:
        print(f"\nבדיקת נתיב: {url}")
        
        # בקשת GET לבדיקת זמינות
        try:
            response = requests.get(url)
            print(f"GET Status: {response.status_code}")
            print(f"Response: {response.text[:200]}")
            
            if response.status_code == 200:
                print(f"נתיב {url} נגיש!")
                working_url = url
                break
            else:
                print(f"נתיב {url} לא נגיש.")
        except Exception as e:
            print(f"שגיאה בבדיקת נתיב {url}: {str(e)}")
    
    # אם מצאנו נתיב עובד, נבדוק אותו ב-POST
    if working_url:
        print(f"\nנמצא נתיב webhook עובד: {working_url}")
        print("בודק שליחת נתונים באמצעות POST...")
        
        # בדיקת POST עם נתונים
        test_data = {
            "sender": "0501234567",
            "receiver": "0532062346",
            "msg": "זוהי הודעת בדיקה מסקריפט הבדיקה"
        }
        
        try:
            post_response = requests.post(working_url, json=test_data)
            print(f"POST Status: {post_response.status_code}")
            print(f"Response: {post_response.text[:200]}")
            
            if post_response.status_code == 200:
                print("\nבדיקת POST הצליחה! ה-webhook עובד כראוי!")
                return True
            else:
                print("\nבדיקת POST נכשלה. יש בעיה בעיבוד הבקשה.")
                return False
        except Exception as e:
            print(f"שגיאה בבדיקת POST: {str(e)}")
            return False
    else:
        print("\nלא נמצא נתיב webhook עובד. יש לבדוק את ההגדרות בשרת.")
        return False

if __name__ == "__main__":
    test_webhook_path()