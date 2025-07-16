#!/usr/bin/env python3
"""
Test webhook status and send test message
"""

import requests
import json
from datetime import datetime

def test_webhook_status():
    """Test webhook endpoints"""
    base_url = "https://ai-message-analytics-yaaqovb.replit.app"
    
    endpoints = [
        "/webhooks/sms4free/direct",
        "/sms",
        "/sms4free"
    ]
    
    print("Testing webhook endpoints:")
    print("=" * 50)
    
    for endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        print(f"\nTesting: {url}")
        
        # Test GET request
        try:
            response = requests.get(url, timeout=10)
            print(f"  GET Status: {response.status_code}")
            if response.status_code == 200:
                print(f"  GET Response: {response.text[:200]}...")
        except Exception as e:
            print(f"  GET Error: {e}")
        
        # Test POST request
        try:
            test_data = {
                "sender": "0544995151",
                "receiver": "0532062346", 
                "msg": f"בדיקת webhook {endpoint} - {datetime.now().strftime('%H:%M:%S')}"
            }
            
            response = requests.post(url, json=test_data, timeout=10)
            print(f"  POST Status: {response.status_code}")
            if response.status_code == 200:
                print(f"  POST Response: {response.text[:200]}...")
        except Exception as e:
            print(f"  POST Error: {e}")

if __name__ == "__main__":
    test_webhook_status()