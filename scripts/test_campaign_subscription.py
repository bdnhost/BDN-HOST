import requests
import json
from datetime import datetime

# Test the Nadlan BaKfar campaign subscription endpoint
api_url = "http://localhost:5000/api/integration/realestate/campaign"
api_key = "356aa738-5edc-47df-ae92-9e685f167721"

# Prepare test data
test_data = {
    "phone_number": "0544995151",
    "name": "יעקב בידני",
    "email": "yaakov@example.com",
    "campaign_type": "real_estate_alerts",  # This should match campaign types in your system
    "notes": "נרשם לקבלת עדכונים על נכסים חדשים"
}

# Send the request
print(f"Sending test request to: {api_url}")
print(f"Data: {json.dumps(test_data, ensure_ascii=False)}")

response = requests.post(
    api_url,
    headers={
        "Content-Type": "application/json",
        "X-API-Key": api_key
    },
    json=test_data
)

# Print the response
print(f"\nStatus: {response.status_code}")
try:
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
except:
    print(f"Response text: {response.text}")
