#!/usr/bin/env python3
"""
Test webhook with correct domain
"""

import requests
import json

def test_webhook():
    """Test webhook with correct domain"""
    
    # הכתובת הנכונה
    base_url = 'https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev'
    
    # בדיקת webhook endpoints
    endpoints = [
        '/webhooks/sms4free/direct',
        '/sms',
        '/sms4free'
    ]
    
    print("Testing webhook endpoints with correct domain:")
    print("=" * 60)
    
    for endpoint in endpoints:
        url = f'{base_url}{endpoint}'
        print(f'\nTesting: {url}')
        
        try:
            # בדיקת GET
            response = requests.get(url, timeout=5)
            print(f'  GET Status: {response.status_code}')
            
            # בדיקת POST
            test_data = {
                'sender': '0544995151',
                'receiver': '0532062346',
                'msg': f'בדיקת webhook {endpoint} בכתובת הנכונה'
            }
            
            response = requests.post(url, json=test_data, timeout=5)
            print(f'  POST Status: {response.status_code}')
            
            if response.status_code == 200:
                print(f'  ✓ WORKING: {endpoint}')
                print(f'  Response: {response.text[:100]}...')
            else:
                print(f'  Response: {response.text[:100]}...')
            
        except Exception as e:
            print(f'  Error: {e}')
    
    print(f"\n" + "=" * 60)
    print("הכתובת הנכונה לעדכון אצל SMS4FREE:")
    print(f"{base_url}/webhooks/sms4free/direct")

if __name__ == "__main__":
    test_webhook()