import json
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Import the webhook forwarding function
from services.integration_service import forward_event_to_webhook

# Create a test message data payload
test_data = {
    'message_id': str(datetime.now().timestamp()),
    'phone_number': '0501234567',
    'message': 'זוהי הודעת בדיקה לווידוא שהווהבוק עובד',
    'direction': 'outbound',
    'status': 'sent',
    'sent_at': datetime.utcnow().isoformat(),
    'template_id': None,
    'template_name': None,
    'message_type': 'test',
    'business_category': 'real_estate'
}

def test_webhook():
    # Forward the event
    print(f"Forwarding test message event to webhook...")
    result = forward_event_to_webhook('message_sent', test_data)
    
    # Print the result
    print(f"Webhook result: {json.dumps(result, indent=2)}")
    
    return result

if __name__ == "__main__":
    test_webhook()
