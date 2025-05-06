"""Test script for webhook integration to verify fixes."""

import json
import logging
from datetime import datetime

from services.integration_service import forward_event_to_webhook

# Set up basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_webhook_forwarding():
    """Test webhook forwarding with the fixed integration service."""
    # Create a test payload for a message_received event
    test_data = {
        "phone_number": "0501234567",
        "message": "This is a test message for webhook integration",
        "timestamp": datetime.now().isoformat(),
        "business_category": "real_estate",
        "analysis": {
            "intent": "inquiry",
            "sentiment": "positive",
            "business_category": "real_estate",
            "priority": "medium"
        }
    }
    
    # Send the test event
    logger.info("Sending test webhook event...")
    result = forward_event_to_webhook("message_received", test_data)
    
    # Log the result
    logger.info(f"Webhook forwarding result: {json.dumps(result, indent=2)}")
    
    return result

if __name__ == "__main__":
    print("Testing webhook integration...")
    result = test_webhook_forwarding()
    print(f"\nTest completed successfully: {result.get('success', False)}")
    print(f"Results: {json.dumps(result, indent=2)}")
