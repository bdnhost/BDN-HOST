"""
Test script to send a direct SMS via SMS4FREE API.
This script will help us check if the API is working properly.
"""
import requests
import json
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# SMS4FREE API configuration
API_URL = "https://api.sms4free.co.il/ApiSMS/v2/SendSMS"
API_KEY = os.environ.get("SMS4FREE_API_KEY", "iHXHOETxM")
USERNAME = os.environ.get("SMS4FREE_USERNAME")
PASSWORD = os.environ.get("SMS4FREE_PASSWORD")

def send_sms(recipient, message):
    """
    Send SMS using SMS4FREE API
    
    Args:
        recipient (str): Phone number to send the SMS to
        message (str): Message content
    
    Returns:
        dict: API response
    """
    # Check if credentials are available
    if not USERNAME or not PASSWORD:
        logger.error("SMS4FREE credentials not available. Please set SMS4FREE_USERNAME and SMS4FREE_PASSWORD environment variables.")
        return {"error": "Missing credentials"}
    
    # Prepare request data
    data = {
        "key": API_KEY,
        "user": USERNAME,
        "pass": PASSWORD,
        "sender": USERNAME,  # Using the username (should be a phone number) as sender
        "recipient": recipient,
        "msg": message
    }
    
    logger.info(f"Sending SMS to {recipient} with message: {message}")
    logger.info(f"Request data: {data}")
    
    try:
        # Send the request
        response = requests.post(
            API_URL,
            json=data,
            headers={"Content-Type": "application/json"}
        )
        
        logger.info(f"Response status code: {response.status_code}")
        logger.info(f"Response text: {response.text}")
        
        # Try to parse JSON response
        try:
            result = response.json()
            return result
        except json.JSONDecodeError:
            return {"text": response.text, "status_code": response.status_code}
            
    except Exception as e:
        logger.error(f"Error sending SMS: {str(e)}")
        return {"error": str(e)}

def main():
    """Main function to send a test SMS"""
    test_message = "בדיקת_SMS_ישירה_מסקריפט_פייתון_" + str(os.getpid())
    test_recipient = "0542577327"  # Replace with a valid phone number to test with
    
    logger.info("Starting SMS4FREE direct SMS test")
    result = send_sms(test_recipient, test_message)
    
    if isinstance(result, dict) and "error" in result:
        logger.error(f"Test failed with error: {result['error']}")
    else:
        logger.info(f"Test completed with result: {result}")
        
        # Interpret the result
        if isinstance(result, dict) and result.get("status") and int(result.get("status")) > 0:
            logger.info(f"SUCCESS: SMS sent to {result.get('status')} recipients")
        elif isinstance(result, dict) and result.get("status") == "-1":
            logger.error("ERROR: Invalid API key, username or password")
        elif isinstance(result, dict) and result.get("status") == "-2":
            logger.error("ERROR: Invalid sender")
        elif isinstance(result, dict) and result.get("status") == "-3":
            logger.error("ERROR: No recipients found")
        elif isinstance(result, dict) and result.get("status") == "-4":
            logger.error("ERROR: Insufficient credits")
        elif isinstance(result, dict) and result.get("status") == "-5":
            logger.error("ERROR: Invalid message")
        elif isinstance(result, dict) and result.get("status") == "-6":
            logger.error("ERROR: Sender number needs verification")
        else:
            logger.warning(f"UNKNOWN RESPONSE: {result}")

if __name__ == "__main__":
    main()