#!/usr/bin/env python
"""
Test webhook directly using Flask's test client

This script tests the webhook endpoint using Flask's test client
to simulate requests without making actual HTTP calls.
"""

import os
import sys
import json
from datetime import datetime
from flask import Flask

# Import app directly from app.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import app

def test_sms_webhook():
    """Test the SMS webhook endpoint with the Flask test client"""
    test_client = app.test_client()
    
    # Test data
    test_data = {
        'sender': '0544995151',
        'receiver': '0532062346',
        'msg': 'בדיקת_וובהוק_דרך_טסט_קליינט_' + datetime.now().strftime('%H%M%S')
    }
    
    print(f"Testing webhook with data: {test_data}")
    
    # Test POST to /sms
    response = test_client.post(
        '/sms',
        data=test_data
    )
    
    print(f"Response status: {response.status_code}")
    print(f"Response data: {response.data.decode('utf-8')}")
    
    # Test other webhook paths
    additional_paths = [
        '/sms4free',
        '/webhook/sms',
        '/webhook/sms4free',
        '/webhooks/sms4free/direct'
    ]
    
    for path in additional_paths:
        print(f"\nTesting path: {path}")
        response = test_client.post(
            path,
            data=test_data
        )
        print(f"Response status: {response.status_code}")
        print(f"Response data: {response.data.decode('utf-8')[:100]}...")

if __name__ == "__main__":
    print("Starting direct webhook test...")
    test_sms_webhook()
    print("Test completed!")