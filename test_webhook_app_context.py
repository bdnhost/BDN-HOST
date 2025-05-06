import json
import logging
from datetime import datetime
from app import app
from services.webhook_service import direct_n8n_webhook

# Configure logging
logging.basicConfig(level=logging.DEBUG)

def test_n8n_webhook():
    # Create test data
    test_data = {
        'message_id': str(datetime.now().timestamp()),
        'phone_number': '0501234567',
        'message': 'בדיקת חיבור ל-N8N עם נתיב מעודכן ובאפליקציה',
        'direction': 'outbound',
        'status': 'sent',
        'sent_at': datetime.utcnow().isoformat(),
        'business_category': 'real_estate',
        'template_name': None,
        'message_type': 'test'
    }
    
    # Use application context
    with app.app_context():
        # Try to send directly to N8N webhook
        print(f"Sending test webhook to N8N...")
        result = direct_n8n_webhook('message_sent', test_data)
        
        # Print the result
        print(f"Result:\n{json.dumps(result, indent=2)}")
        
        return result

if __name__ == "__main__":
    test_n8n_webhook()
