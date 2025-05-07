#!/usr/bin/env python
"""
Test receiving SMS through the webhook.

This script simulates an incoming webhook request from SMS4FREE
to verify that the webhook handler is working correctly.
"""

import os
import sys
import requests
import json
from app import app

# Test phone number (use your actual phone to test receiving a response)
test_phone = "0544995151"  # Example test phone number

# Test message
test_message = "הודעת בדיקה -קוד 9999999"

# Create webhook payload in SMS4FREE format
webhook_data = {
    'sender': test_phone,
    'receiver': '0532062346',  # Our system number
    'msg': test_message
}

print(f"Testing webhook with data: {webhook_data}")

# Make a request to our webhook endpoint - try a different path
url = 'https://ai-message-analytics-yaaqovb.replit.app/sms4free'
print(f"Posting to webhook URL: {url}")
response = requests.post(
    url,  # Our webhook URL
    data=webhook_data
)

# Print the response
print(f"Response status: {response.status_code}")
print(f"Response body: {response.text}")

if response.status_code == 200:
    print("Webhook test successful!")
    print("Check the database to see if the message was recorded correctly.")
else:
    print(f"Webhook test failed with status code: {response.status_code}")
