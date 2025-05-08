#!/usr/bin/env python
"""
Test the direct webhook handler with proper timezone handling.

This script sends a test webhook request to the direct webhook endpoint
to verify that it handles timezone correctly.
"""

import json
import logging
import requests
import datetime
import pytz
from config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get the timezone configuration
TIMEZONE = Config.TIMEZONE
TZ = pytz.timezone(TIMEZONE)

def test_direct_webhook():
    """Test the direct webhook endpoint with timezone-aware timestamp"""
    # Local server URL - webhook will be tested on the running instance
    base_url = "http://localhost:5000"
    
    # For Replit environment, use:
    # base_url = "https://ai-message-analytics-yaaqovb.replit.app"
    
    # Test timezone
    current_utc = datetime.datetime.now(pytz.UTC)
    current_local = datetime.datetime.now(TZ)
    
    print(f"Current UTC time: {current_utc}")
    print(f"Current local time ({TIMEZONE}): {current_local}")
    print(f"Timezone offset: {current_local.utcoffset().total_seconds() / 3600} hours")
    
    # Try several different webhook paths to see which one works
    webhook_paths = [
        '/sms4free',
        '/webhook/sms4free',
        '/webhooks/sms4free/direct',
        '/api/sms4free/webhook'
    ]
    
    # Test message
    test_params = {
        'sender': '0544995151',
        'receiver': '0532062346',
        'msg': f'בדיקת Webhook עם זמן מקומי - {current_local}'
    }
    
    # Log the parameters we're sending
    print(f"Sending test message: {test_params}")
    
    # Try each webhook path
    for path in webhook_paths:
        full_url = f"{base_url}{path}"
        print(f"\nTesting webhook path: {full_url}")
        
        try:
            # Send the webhook request with form data
            response = requests.post(
                full_url,
                data=test_params,
                timeout=10
            )
            
            # Print response details
            print(f"Response status: {response.status_code}")
            try:
                print(f"Response content: {response.json()}")
            except json.JSONDecodeError:
                print(f"Response content (not JSON): {response.text[:500]}")
                
        except Exception as e:
            print(f"Error testing webhook at {path}: {str(e)}")
            
    print("\nTesting direct webhook simulation complete!")

if __name__ == "__main__":
    test_direct_webhook()