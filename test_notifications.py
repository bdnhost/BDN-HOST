import json
import logging
from app import app
from datetime import datetime
from services.notification_service import notify_new_message, notify_new_lead

# Configure logging
logging.basicConfig(level=logging.DEBUG)

def test_notification_system():
    # Create test message data
    message_data = {
        'id': 99999,
        'from': '0501234567',
        'content': 'בדיקה באה התראה עבור הודעה חדשה',
        'thread_id': 5000,
        'direction': 'inbound',
        'created_at': datetime.utcnow().isoformat(),
        'business_category': 'real_estate',
        'ticket_id': 'TEST-1234'
    }
    
    # Create test lead data
    lead_data = {
        'id': 99999,
        'name': 'יעקב בדיקה',
        'phone_number': '0501234567',
        'email': 'test@example.com',
        'status': 'new',
        'business_category': 'training',
        'source': 'test',
        'created_at': datetime.utcnow().isoformat()
    }
    
    # Use application context
    with app.app_context():
        # Send test notifications
        print("\nSending test message notification...")
        notify_new_message(message_data)
        
        print("\nWaiting 2 seconds before sending lead notification...")
        import time
        time.sleep(2)
        
        print("\nSending test lead notification...")
        notify_new_lead(lead_data)
        
        print("\nNotifications sent. Check your browser for notifications.")
        
if __name__ == "__main__":
    test_notification_system()