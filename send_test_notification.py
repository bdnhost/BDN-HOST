#!/usr/bin/env python
"""
Send a test notification to verify the notification system works
"""

import sys
import os
sys.path.insert(0, os.getcwd())

from app import app
from services.notification_service import notify_new_message, get_message_notification_data
from models import Message, db
from datetime import datetime

def send_test_notification():
    """Send a test notification"""
    with app.app_context():
        # Create a test message data
        test_message_data = {
            'id': 999999,
            'sender_number': '0544995151',
            'content': 'בדיקת התראות בזמן אמת - האם זה עובד?',
            'timestamp': datetime.now().isoformat(),
            'type': 'new_message'
        }
        
        print("Sending test notification...")
        
        # Send notification
        notify_new_message(test_message_data)
        
        print("Test notification sent!")
        return True

if __name__ == "__main__":
    send_test_notification()