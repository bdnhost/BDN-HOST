#!/usr/bin/env python
"""
Test notifications directly with the main application
"""

import os
import sys
import json
import time
from datetime import datetime

# Add the current directory to Python path
sys.path.insert(0, os.getcwd())

from app import app
from services.integration_service import receive_external_message

def test_notifications():
    """Test notifications directly with the main application"""
    print("Testing notifications...")
    
    with app.app_context():
        # Test message
        result = receive_external_message(
            phone_number="0544995151",
            message_content="בדיקת התראות בזמן אמת - האם זה עובד עכשיו?",
            source="direct_test",
            metadata={
                'test_timestamp': datetime.now().isoformat(),
                'receiver': "0532062346",
                'test_type': 'notification_test'
            }
        )
        
        print(f"Test result: {result}")
        
        # Wait a moment
        time.sleep(1)
        
        # Test another message
        result2 = receive_external_message(
            phone_number="0544995151",
            message_content="הודעה שנייה לבדיקת התראות",
            source="direct_test",
            metadata={
                'test_timestamp': datetime.now().isoformat(),
                'receiver': "0532062346",
                'test_type': 'notification_test_2'
            }
        )
        
        print(f"Test 2 result: {result2}")
        
        return result, result2

if __name__ == "__main__":
    test_notifications()
    print("Test complete!")