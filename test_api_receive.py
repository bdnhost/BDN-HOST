#!/usr/bin/env python
"""
Test receiving an SMS via the external API

This script uses the integration API to inject a message into the system
"""

import requests
import json

# Test parameters
test_phone = "0544995151"
test_message = "הודעת בדיקה API -קוד 9999999"
api_key = "356aa738-5edc-47df-ae92-9e685f167721"  # Example API key - replace with real one

# API endpoint for external message receiving
url = "https://ai-message-analytics-yaaqovb.replit.app/api/integration/receive-external-message"

# Prepare the payload
payload = {
    "phone_number": test_phone,
    "message": test_message,
    "api_key": api_key
}

print(f"Testing API endpoint with data: {payload}")
print(f"Posting to API URL: {url}")

# Send the request
try:
    response = requests.post(url, json=payload)
    
    # Print response details
    print(f"Response status: {response.status_code}")
    print(f"Response body: {response.text[:500]}")  # Truncate to first 500 chars
    
    if response.status_code == 200:
        print("API test successful!")
        print("Check the database to see if the message was recorded")
    else:
        print(f"API test failed with status code {response.status_code}")
        
except Exception as e:
    print(f"Error during API test: {str(e)}")