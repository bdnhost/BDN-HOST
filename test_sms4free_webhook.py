#!/usr/bin/env python
"""
Test script for SMS4FREE webhook

This script simulates an incoming SMS by sending a webhook to our endpoint
using the SMS4FREE webhook format.
"""

import requests
import json
import sys
from datetime import datetime

# Target webhook URL - using our specialized endpoint
WEBHOOK_URL = "https://ai-message-analytics-yaaqovb.replit.app/api/sms4free/incoming"

# Default test message data
phone_number = "0544995151"  # Default phone number
message = "זוהי הודעת בדיקה 测试消息 Test Message"  # Default test message
sender = "0544111222"  # Default sender

def send_webhook(sender, receiver, msg):
    """
    Send a test webhook to the SMS service with SMS4FREE parameters
    """
    # Prepare webhook data in SMS4FREE format with both sets of parameters
    # First using the documented SMS4FREE parameters
    webhook_data = {
        "sender": sender,         # SMS4FREE parameter for sender
        "receiver": receiver,    # SMS4FREE parameter for receiver
        "msg": msg,             # SMS4FREE parameter for message
        
        # Add alternative parameters that our system might look for
        "from": sender,         # Alternative parameter
        "message": msg          # Alternative parameter
    }
    
    # Print what we're sending
    print(f"Sending webhook to: {WEBHOOK_URL}")
    print(f"Data: {json.dumps(webhook_data, indent=2, ensure_ascii=False)}")
    
    # Send the webhook as form data as most SMS services expect
    try:
        response = requests.post(WEBHOOK_URL, data=webhook_data)
        
        # Print the response
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending webhook: {str(e)}")
        return False

def main():
    # Get command line args if available
    global phone_number, message, sender
    
    if len(sys.argv) > 1:
        sender = sys.argv[1]
    if len(sys.argv) > 2:
        phone_number = sys.argv[2]
    if len(sys.argv) > 3:
        message = sys.argv[3]
    
    print("=== SMS4FREE Webhook Tester ===")
    print(f"Time: {datetime.now().isoformat()}")
    
    # Send the webhook
    success = send_webhook(sender, phone_number, message)
    
    if success:
        print("\n✓ Webhook sent successfully!")
    else:
        print("\n✗ Failed to send webhook.")

if __name__ == "__main__":
    main()
