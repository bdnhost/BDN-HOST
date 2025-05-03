import sys
import os
import json
import requests

def test_realestate_contact():
    """Test the realestate contact endpoint"""
    api_key = "356aa738-5edc-47df-ae92-9e685f167721"
    api_url = "https://ai-message-analytics-yaaqovb.replit.app/api/integration/realestate/contact"
    
    # Test data
    data = {
        "phone_number": "0544995151",
        "name": "משה כהן",
        "email": "test@example.com",
        "message": "זוהי הודעת בדיקה חדשה מנקודת הקצה של נדל\"ן בכפר - בדיקת צד שרת. אנא התעלם."
    }
    
    # Send request
    print(f"Sending request to {api_url}")
    print(f"API Key: {api_key[:6]}...")
    print(f"Data: {json.dumps(data, ensure_ascii=False)}")
    
    try:
        response = requests.post(
            api_url,
            headers={
                "Content-Type": "application/json",
                "X-API-Key": api_key
            },
            json=data
        )
        
        print(f"\nStatus code: {response.status_code}")
        try:
            print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        except:
            print(f"Response text: {response.text}")
            
    except Exception as e:
        print(f"Error: {str(e)}")
        
# Alternative test for local endpoints
def test_local_realestate_contact():
    """Test the realestate contact endpoint on localhost"""
    api_key = "356aa738-5edc-47df-ae92-9e685f167721"
    api_url = "http://localhost:5000/api/integration/realestate/contact"
    
    # Test data
    data = {
        "phone_number": "0544995151",
        "name": "משה כהן",
        "email": "test@example.com",
        "message": "זוהי הודעת בדיקה חדשה מנקודת הקצה של נדל\"ן בכפר - בדיקת לוקל. אנא התעלם."
    }
    
    # Send request
    print(f"Sending request to {api_url}")
    print(f"API Key: {api_key[:6]}...")
    print(f"Data: {json.dumps(data, ensure_ascii=False)}")
    
    try:
        response = requests.post(
            api_url,
            headers={
                "Content-Type": "application/json",
                "X-API-Key": api_key
            },
            json=data
        )
        
        print(f"\nStatus code: {response.status_code}")
        try:
            print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        except:
            print(f"Response text: {response.text}")
            
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    print("Running integration test for realestate contact endpoint...")
    print("-" * 50)
    
    # Choose test type
    if len(sys.argv) > 1 and sys.argv[1] == "local":
        test_local_realestate_contact()
    else:
        test_realestate_contact()
