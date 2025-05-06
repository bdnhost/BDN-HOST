"""Test SMS webhook integration directly.

This script sends a test SMS message and verifies the webhook is forwarded correctly.
"""

import json
import logging
import os
import time
from datetime import datetime

from services.sms_service import send_sms, process_incoming_sms

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_incoming_sms():
    """Test processing an incoming SMS message."""
    # Create a test SMS payload
    test_sms = {
        'from': '0501234567',
        'message': 'This is a test incoming SMS to verify webhook integration',
        'id': str(datetime.now().timestamp())
    }
    
    logger.info(f"Processing test incoming SMS from {test_sms['from']}")
    
    # Process the incoming SMS
    result = process_incoming_sms(test_sms)
    
    logger.info(f"SMS processing result: {json.dumps(result, indent=2) if isinstance(result, dict) else result}")
    return result

def test_outgoing_sms():
    """Test sending an outgoing SMS message."""
    # Number to send to
    test_number = '0501234567'
    test_message = 'This is a test outgoing SMS to verify webhook integration'
    
    logger.info(f"Sending test SMS to {test_number}")
    
    # Send the SMS
    result = send_sms(test_number, test_message)
    
    logger.info(f"SMS sending result: {json.dumps(result, indent=2) if isinstance(result, dict) else result}")
    return result

def run_tests():
    """Run all integration tests."""
    logger.info("=== Starting SMS Integration Tests ===\n")
    
    results = {}
    
    try:
        # Test incoming SMS
        logger.info("\n1. Testing incoming SMS processing...")
        results['incoming'] = test_incoming_sms()
        
        # Brief pause between tests
        time.sleep(1)
        
        # Test outgoing SMS
        logger.info("\n2. Testing outgoing SMS sending...")
        results['outgoing'] = test_outgoing_sms()
        
        logger.info("\n=== Tests completed successfully ===\n")
        return {
            'success': True,
            'results': results
        }
    except Exception as e:
        logger.error(f"Error in tests: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'results': results
        }

if __name__ == "__main__":
    print("\n=== SMS INTEGRATION TEST ===\n")
    result = run_tests()
    print(f"\nTests completed: {'SUCCESS' if result.get('success', False) else 'FAILURE'}")
    
    # Check for error
    if 'error' in result:
        print(f"Error: {result['error']}")
    
    print("\nSee logs above for detailed results")
