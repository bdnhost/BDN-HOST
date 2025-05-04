#!/usr/bin/env python
"""Test the property alerts registration endpoint"""

import os
import sys
import json
import requests

API_URL = "https://ai-message-analytics-yaaqovb.replit.app/api/integration/realestate/alerts"
API_KEY = "356aa738-5edc-47df-ae92-9e685f167721"

# Prepare test data
test_data = {
    "phone_number": "0532062346",  # Use your actual phone number
    "name": "יעקב בידני",
    "email": "yaakov@example.com",
    "frequency": "immediate",  # Options: immediate, daily, weekly
    "property_criteria": {
        "property_type": "דירה",
        "min_price": 1500000,
        "max_price": 3500000,
        "min_rooms": 3,
        "max_rooms": 5,
        "locations": ["ירושלים", "מבשרת ציון"],
        "features": ["מעלית", "מרפסת", "חניה"]
    }
}

# Send the request
print(f"Sending test request to: {API_URL}")
print(f"Data: {json.dumps(test_data, ensure_ascii=False)}")

response = requests.post(
    API_URL,
    headers={
        "Content-Type": "application/json",
        "X-API-Key": API_KEY
    },
    json=test_data
)

# Print the response
print(f"\nStatus code: {response.status_code}")
try:
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
except:
    print(f"Raw response: {response.text}")
