"""
Test the integrated SMS webhook receiver

This script sends a test SMS message to the integrated webhook
endpoint to verify that it's functioning correctly.
"""

import requests
import logging
import os
import time
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "http://localhost:5000"  # The main application URL
TEST_SENDER = "0544995151"  # The sender number
TEST_RECEIVER = "0532062346"  # The receiver number
TEST_MESSAGE = f"בדיקה N{int(time.time())%1000}"  # Dynamic test message with timestamp

def test_integrated_webhook():
    """Test the integrated webhook endpoint"""
    logger.info(f"Testing integrated webhook with message: {TEST_MESSAGE}")
    
    endpoints = [
        "/receive_sms",
        "/webhook/receive_sms",
        "/api/receive_sms",
        "/sms4free",
        "/webhook/sms4free",
        "/api/sms4free"
    ]
    
    for endpoint in endpoints:
        full_url = f"{BASE_URL}{endpoint}"
        
        # Form data for POST request
        data = {
            "sender": TEST_SENDER,
            "receiver": TEST_RECEIVER,
            "msg": TEST_MESSAGE
        }
        
        try:
            # Send POST request
            logger.info(f"Sending test message to: {full_url}")
            response = requests.post(full_url, data=data, timeout=10)
            
            # Log response
            logger.info(f"Response from {endpoint}: {response.status_code}")
            logger.info(f"Response body: {response.text[:500]}")
            
            if response.status_code < 300:
                logger.info(f"✅ Successfully sent test message to {endpoint}")
                return True
                
        except Exception as e:
            logger.error(f"Error sending request to {endpoint}: {str(e)}")
    
    logger.error("❌ Failed to send test message to any endpoint")
    return False

if __name__ == "__main__":
    logger.info("Starting webhook test...")
    success = test_integrated_webhook()
    
    if success:
        logger.info("✅ Test completed successfully!")
        print("---")
        print(f"Successfully sent test message: {TEST_MESSAGE}")
        print("Check the dashboard to see if the message was processed correctly.")
        print("---")
    else:
        logger.error("❌ Test failed!")
        print("---")
        print("Failed to send test message. Check the logs for details.")
        print("---")