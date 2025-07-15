#!/usr/bin/env python3
"""
Send a test webhook message to check the notification indicator
"""
import requests
import json

def send_test_webhook():
    """Send a test webhook message"""
    url = "https://ai-message-analytics-yaaqovb.replit.app/webhooks/sms4free/direct"
    
    data = {
        "sender": "0544995151",
        "receiver": "0532062346", 
        "msg": "בדיקה של המחוון החדש - הודעה מספר 1"
    }
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded"
    }
    
    try:
        response = requests.post(url, data=data, headers=headers)
        print(f"Response status: {response.status_code}")
        print(f"Response text: {response.text}")
        
        if response.status_code == 200:
            print("✓ Test webhook sent successfully!")
        else:
            print(f"✗ Test webhook failed with status {response.status_code}")
            
    except Exception as e:
        print(f"✗ Error sending test webhook: {e}")

if __name__ == "__main__":
    send_test_webhook()