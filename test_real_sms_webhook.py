#!/usr/bin/env python3
"""
Test sending real SMS to verify webhook is working
"""

import requests
import json
import time
from datetime import datetime

def simulate_sms4free_webhook():
    """Simulate real SMS4FREE webhook call"""
    
    webhooks_to_test = [
        "https://sms4bizz.top/webhooks/sms4free/direct",
        "https://sms4bizz.top/sms",
        "https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev/webhooks/sms4free/direct"
    ]
    
    print("Testing webhook endpoints after SMS4FREE configuration change:")
    print("=" * 70)
    
    for webhook_url in webhooks_to_test:
        print(f"\nTesting: {webhook_url}")
        
        # Test typical SMS4FREE webhook format
        test_data = {
            "sender": "0544995151",
            "receiver": "0532062346", 
            "msg": f"בדיקת webhook לאחר שינוי כתובת - {datetime.now().strftime('%H:%M:%S')}"
        }
        
        try:
            response = requests.post(webhook_url, json=test_data, timeout=15)
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                print(f"  ✅ SUCCESS: {response.text[:100]}...")
            else:
                print(f"  ❌ FAILED: {response.text[:100]}...")
                
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
    
    print(f"\n" + "=" * 70)
    print("אם הבדיקה עברה בהצלחה, הכתובת החדשה תעבוד עבור SMS4FREE")

if __name__ == "__main__":
    simulate_sms4free_webhook()