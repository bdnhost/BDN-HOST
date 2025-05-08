"""
Test script to simulate an incoming SMS webhook from SMS4FREE directly.
This script will send a POST request to our webhook endpoint with the same format as SMS4FREE.
"""
import requests
import logging
import os
import urllib.parse

# Set up logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Test parameters
REPLIT_URL = "https://ai-message-analytics-yaaqovb.replit.app"  # External URL
# REPLIT_URL = "http://localhost:5000"  # Local server for testing internally
TEST_SENDER = "0544995151"  # המספר של השולח החיצוני - שממנו נשלחת ההודעה
TEST_RECEIVER = "0532062346"  # המספר של המערכת שלנו - שאליו נשלחת ההודעה
TEST_MESSAGE = "בדיקת_וובהוק_חדש_X98765432100000"  # Unique test message with ID

# SMS4FREE webhook parameters - these are the parameters they send to our webhook
# Based on documentation and debugging logs, SMS4FREE sends these specific parameters
webhook_params = {
    'sender': TEST_SENDER,      # The sender's phone number
    'receiver': TEST_RECEIVER,  # The receiver's phone number (our system)
    'msg': TEST_MESSAGE         # The message content
}

# Test multiple webhook endpoints to see which one works
webhook_paths = [
    '/',  # Root path - new addition
    '/sms4free',
    '/sms', 
    '/webhook/sms',
    '/webhook/sms4free',
    '/webhooks/sms4free/direct',
    '/api/sms4free/webhook'
]

def test_webhook(path):
    """Test a specific webhook path"""
    full_url = f"{REPLIT_URL}{path}"
    
    logger.info(f"Testing webhook at: {full_url}")
    logger.info(f"Sending parameters: {webhook_params}")
    
    try:
        # Send POST request with form data (url-encoded)
        response = requests.post(
            full_url,
            data=webhook_params,
            headers={
                'Content-Type': 'application/x-www-form-urlencoded',
                'User-Agent': 'SMS4FREE-WebhookTest'
            }
        )
        
        logger.info(f"Response status code: {response.status_code}")
        logger.info(f"Response text: {response.text[:200]}")  # Show first 200 chars
        
        return response.status_code == 200
    except Exception as e:
        logger.error(f"Error testing webhook: {str(e)}")
        return False

def main():
    """Test all webhook paths"""
    logger.info("Starting SMS4FREE webhook tests")
    
    success_count = 0
    
    for path in webhook_paths:
        if test_webhook(path):
            success_count += 1
            logger.info(f"✅ Webhook test succeeded for {path}")
        else:
            logger.warning(f"❌ Webhook test failed for {path}")
    
    logger.info(f"Test summary: {success_count}/{len(webhook_paths)} webhook paths succeeded")
    
    if success_count == 0:
        logger.error("All webhook tests failed. Please check your webhook configuration.")
    else:
        logger.info("Some webhook tests succeeded. Check the system for received messages.")

if __name__ == "__main__":
    main()