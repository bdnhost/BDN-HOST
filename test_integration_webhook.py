import json
import logging
from datetime import datetime
from app import app
from services.integration_service import forward_event_to_webhook

# Configure logging
logging.basicConfig(level=logging.DEBUG)

def test_integration_webhook():
    # Create test data
    test_data = {
        'message_id': str(datetime.now().timestamp()),
        'phone_number': '0501234567',
        'message': 'בדיקת מערכת האינטגרציה המלאה',
        'direction': 'outbound',
        'status': 'sent',
        'sent_at': datetime.utcnow().isoformat(),
        'business_category': 'real_estate',
        'template_name': None,
        'message_type': 'test'
    }
    
    # Use application context
    with app.app_context():
        # Try to send via integration service
        print(f"Sending test webhook via integration service...")
        result = forward_event_to_webhook('message_sent', test_data)
        
        # Print the result
        print(f"Result:\n{json.dumps(result, indent=2)}")
        
        return result

if __name__ == "__main__":
    test_integration_webhook()