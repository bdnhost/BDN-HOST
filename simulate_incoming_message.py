#!/usr/bin/env python
"""
Script to simulate incoming messages and test notification system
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

def simulate_message(sender="0544995151", message="בדיקת התראות בזמן אמת", receiver="0532062346"):
    """
    Simulate an incoming message to test notifications
    """
    print(f"Simulating message from {sender}: {message}")
    
    with app.app_context():
        result = receive_external_message(
            phone_number=sender,
            message_content=message,
            source="simulation_test",
            metadata={
                'simulation_timestamp': datetime.now().isoformat(),
                'receiver': receiver,
                'test_type': 'notification_test'
            }
        )
        
        print(f"Result: {result}")
        return result

if __name__ == "__main__":
    print("Starting message simulation...")
    
    # Test different messages
    test_messages = [
        "בדיקת התראות בזמן אמת",
        "שלום, אני מעוניין לקבל מידע על השירותים שלכם",
        "תודה על התשובה המהירה!"
    ]
    
    for i, msg in enumerate(test_messages):
        print(f"\nTest {i+1}: {msg}")
        result = simulate_message(message=msg)
        
        if result.get('success'):
            print("✓ Message processed successfully")
        else:
            print(f"✗ Message failed: {result.get('error')}")
        
        # Wait a moment between messages
        time.sleep(2)
    
    print("\nSimulation complete!")