#!/usr/bin/env python3
"""
Test sms4bizz.top domain for webhook functionality
"""

import requests
import json
from datetime import datetime

def test_sms4bizz_domain():
    """Test sms4bizz.top domain"""
    
    base_url = "https://sms4bizz.top"
    
    # Test endpoints
    endpoints = [
        "/",
        "/webhooks/sms4free/direct",
        "/sms",
        "/sms4free"
    ]
    
    print("Testing sms4bizz.top domain:")
    print("=" * 50)
    
    for endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        print(f"\nTesting: {url}")
        
        try:
            # Test GET request
            response = requests.get(url, timeout=10)
            print(f"  GET Status: {response.status_code}")
            
            if response.status_code == 200:
                print(f"  ✓ GET Working: {response.text[:100]}...")
            else:
                print(f"  GET Response: {response.text[:100]}...")
                
        except Exception as e:
            print(f"  GET Error: {e}")
        
        # Test POST for webhook endpoints
        if endpoint in ["/webhooks/sms4free/direct", "/sms", "/sms4free"]:
            try:
                test_data = {
                    "sender": "0544995151",
                    "receiver": "0532062346",
                    "msg": f"בדיקת webhook sms4bizz.top {endpoint} - {datetime.now().strftime('%H:%M:%S')}"
                }
                
                response = requests.post(url, json=test_data, timeout=10)
                print(f"  POST Status: {response.status_code}")
                
                if response.status_code == 200:
                    print(f"  ✓ POST Working: {response.text[:100]}...")
                else:
                    print(f"  POST Response: {response.text[:100]}...")
                    
            except Exception as e:
                print(f"  POST Error: {e}")
    
    print(f"\n" + "=" * 50)
    print("המלצה לכתובת webhook עבור SMS4FREE:")
    print(f"{base_url}/webhooks/sms4free/direct")
    print(f"או חלופה: {base_url}/sms")

if __name__ == "__main__":
    test_sms4bizz_domain()