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
test_phone = input("Enter your phone number (e.g., 0544123456): ")

# Test message
test_message = "זאת הודעת בדיקה נכנסת למערכת"

# Create webhook payload in SMS4FREE format
webhook_data = {
    'sender': test_phone,
    'receiver': '0532062346',  # Our system number
    'msg': test_message
}

print(f"Testing webhook with data: {webhook_data}")

# Make a request to our webhook endpoint
response = requests.post(
    'http://localhost:5000/sms',  # Our webhook URL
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
