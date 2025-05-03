import requests
import json
from datetime import datetime

# Test the Nadlan BaKfar property alerts endpoint
api_url = "http://localhost:5000/api/integration/realestate/alerts"
api_key = "356aa738-5edc-47df-ae92-9e685f167721"

# Prepare test data with property search criteria
test_data = {
    "phone_number": "0544995151",
    "name": "יעקב בידני",
    "email": "yaakov@example.com",
    "frequency": "daily",  # Options: immediate, daily, weekly
    "property_criteria": {
        "property_type": "דירה",
        "min_price": 1500000,
        "max_price": 3000000,
        "min_rooms": 3,
        "max_rooms": 5,
        "locations": ["ירושלים", "מבשרת ציון"],
        "features": ["מעלית", "מרפסת", "חניה"]
    }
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
