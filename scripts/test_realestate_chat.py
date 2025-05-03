import requests
import json
from datetime import datetime

# Test the Nadlan BaKfar chat endpoint directly
api_url = "http://localhost:5000/api/integration/realestate/chat"
api_key = "356aa738-5edc-47df-ae92-9e685f167721"

# Prepare test data
test_data = {
    "phone_number": "0544995151",
    "name": "יעקב בידני",
    "property_id": "NB-12345",  # Optional property ID reference
    "message": f"אני מתעניין במידע נוסף על הנכס - שיחת צ'אט {datetime.now().strftime('%H:%M:%S')}"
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
