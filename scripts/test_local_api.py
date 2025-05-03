import requests
import json
from datetime import datetime

# Test the Nadlan BaKfar contact endpoint directly
api_url = "http://localhost:5000/api/integration/realestate/contact"
api_key = "356aa738-5edc-47df-ae92-9e685f167721"

# Prepare test data
test_data = {
    "phone_number": "0544995151",
    "name": "יעקב בידני",
    "email": "yaakov@example.com",
    "message": f"בדיקת האינטגרציה עם אתר נדל\"ן בכפר - זמן הבדיקה: {datetime.now().strftime('%H:%M:%S')}"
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
