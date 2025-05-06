#!/usr/bin/env python
"""
Test sending SMS directly through the SMS service.

This script tests sending an SMS message directly through the SMS4FREE service
to verify that the configuration is correct and the service is working.
"""

import os
import sys
from app import app
from services.sms_service import send_sms

# Set up Flask application context for database access
with app.app_context():
    # Test phone number
    test_phone = input("Enter test phone number (e.g., 0544123456): ")
    
    # Test message
    test_message = "This is a test message from the SMS AI Dashboard."
    
    print(f"Sending test SMS to {test_phone}...")
    
    # Send the test message
    result = send_sms(test_phone, test_message)
    
    # Print the result
    print(f"SMS send result: {result}")
    
    if result.get('success'):
        print("SMS sent successfully!")
    else:
        print(f"Failed to send SMS: {result.get('error')}")
