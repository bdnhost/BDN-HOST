#!/usr/bin/env python
"""
Test direct API integration for SMS4FREE

This script simulates an incoming message directly through the API endpoint
to avoid the webhook issues we're experiencing.
"""

import os
import requests
import json
import time
from datetime import datetime

# Constants
BASE_URL = "https://ai-message-analytics-yaaqovb.replit.app"
API_KEY = "356aa738-5edc-47df-ae92-9e685f167721"  # Test API key - you may need to use a real one
TEST_PHONE = "0544995151"  # Replace with your test phone number
TEST_MESSAGE = f"Test API message with timestamp {datetime.now().isoformat()} - code 9999999"

# API endpoint for receiving external messages
endpoint = f"{BASE_URL}/api/integration/receive-external-message"

# Prepare the payload
payload = {
    "api_key": API_KEY,
    "phone_number": TEST_PHONE,
    "message": TEST_MESSAGE,
    "source": "direct_api_test"
}

# Print what we're doing
print(f"Testing direct API integration at: {endpoint}")
print(f"With payload: {json.dumps(payload, indent=2, ensure_ascii=False)}")

# Send the request
try:
    response = requests.post(endpoint, json=payload)
    
    # Print the response
    print(f"\nResponse status code: {response.status_code}")
    print(f"Response body: {response.text[:500]}")
    
    if response.status_code == 200:
        print("\nAPI test successful! Message should be in the database.")
        
        # Optionally, check the database
        print("\nVerify the message appears in the database by running:")
        print('python -c "import requests; response = requests.get(\'https://ai-message-analytics-yaaqovb.replit.app/api/integration/messages?api_key=' + API_KEY + '\'); print(response.text)"')
    else:
        print("\nAPI test failed.")
        
except Exception as e:
    print(f"\nError during API test: {str(e)}")