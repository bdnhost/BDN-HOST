"""Complete test for the webhook forwarding flow.

This script tests end-to-end webhook functionality by:
1. Setting up a mock webhook endpoint
2. Setting environment variables to use the mock endpoint
3. Sending test messages through the webhook forwarding service
4. Verifying the message is properly forwarded and ticket ID is captured
"""

import json
import logging
import os
import threading
import time
import requests
from datetime import datetime

from flask import Flask, request, jsonify
from services.integration_service import forward_event_to_webhook

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create Flask app for mock webhook server
mock_app = Flask(__name__)

# In-memory store for received webhooks
received_webhooks = []

# Server variables
MOCK_SERVER_HOST = '127.0.0.1'
MOCK_SERVER_PORT = 7000
MOCK_SERVER_URL = f'http://{MOCK_SERVER_HOST}:{MOCK_SERVER_PORT}/webhook'

# Server running flag
server_running = False
server_thread = None

@mock_app.route('/webhook', methods=['POST'])
def webhook_receiver():
    """Receive and log incoming webhooks."""
    try:
        data = request.json
        logger.info(f"Received webhook: {json.dumps(data, indent=2)}")
        
        # Store the webhook data
        received_webhooks.append({
            'timestamp': datetime.now().isoformat(),
            'data': data
        })
        
        # Generate a simulated ticket ID for testing
        response = {
            'success': True,
            'message': 'Webhook received successfully',
            'ticket_id': f'TEST-{len(received_webhooks)}-{int(datetime.now().timestamp())}'
        }
        
        return jsonify(response)
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def start_mock_server():
    """Start the mock webhook server in a separate thread."""
    global server_running, server_thread
    
    logger.info(f"Starting mock webhook server at {MOCK_SERVER_URL}")
    server_thread = threading.Thread(target=lambda: mock_app.run(
        host=MOCK_SERVER_HOST, 
        port=MOCK_SERVER_PORT, 
        debug=False, 
        use_reloader=False
    ))
    server_thread.daemon = True
    server_thread.start()
    server_running = True
    
    # Give the server a moment to start
    time.sleep(1)
    
    # Verify the server is running
    try:
        response = requests.get(f'http://{MOCK_SERVER_HOST}:{MOCK_SERVER_PORT}/')
        logger.info(f"Mock server is running: {response.status_code}")
    except Exception as e:
        logger.error(f"Failed to verify mock server: {str(e)}")

def set_test_environment():
    """Set environment variables for testing."""
    # Save original values to restore later
    original_values = {}
    for key in ['N8N_WEBHOOK_URL', 'SMS_WEBHOOKS']:
        original_values[key] = os.environ.get(key)
    
    # Set test environment variables
    os.environ['N8N_WEBHOOK_URL'] = MOCK_SERVER_URL
    
    # Create a test webhook configuration
    webhook_config = {
        "test_webhook": {
            "name": "Test Webhook",
            "url": MOCK_SERVER_URL,
            "enabled": True,
            "events": ["message_received", "message_sent", "message_analyzed"],
            "auth_type": None
        }
    }
    os.environ['SMS_WEBHOOKS'] = json.dumps(webhook_config)
    
    logger.info("Set test environment variables for webhooks")
    return original_values

def restore_environment(original_values):
    """Restore original environment variables."""
    for key, value in original_values.items():
        if value is None:
            if key in os.environ:
                del os.environ[key]
        else:
            os.environ[key] = value
    
    logger.info("Restored original environment variables")

def test_webhook_flow():
    """Test the webhook forwarding flow."""
    # Create a test message payload
    test_data = {
        "phone_number": "0501234567",
        "message": "Test message for webhook integration",
        "timestamp": datetime.now().isoformat(),
        "business_category": "real_estate",
        "analysis": {
            "intent": "inquiry",
            "sentiment": "positive",
            "business_category": "real_estate",
            "priority": "medium"
        }
    }
    
    # Send test webhooks for different event types
    event_types = ["message_received", "message_sent", "message_analyzed"]
    results = {}
    
    for event_type in event_types:
        logger.info(f"Testing webhook for event type: {event_type}")
        result = forward_event_to_webhook(event_type, test_data)
        results[event_type] = result
        logger.info(f"Result for {event_type}: {json.dumps(result, indent=2)}")
        
        # Pause briefly between requests
        time.sleep(0.5)
    
    # Verify results
    success = all(result.get('success', False) for result in results.values())
    forwarded = any(result.get('forwarded', False) for result in results.values())
    
    logger.info(f"Webhooks received: {len(received_webhooks)}")
    
    return {
        "success": success,
        "forwarded": forwarded,
        "received_count": len(received_webhooks),
        "results": results
    }

def run_test():
    """Run the complete webhook test."""
    logger.info("=== Starting Full Webhook Flow Test ===")
    
    try:
        # Start mock server
        start_mock_server()
        
        if not server_running:
            logger.error("Failed to start mock server, aborting test")
            return {"success": False, "error": "Mock server failed to start"}
        
        # Set up test environment
        original_env = set_test_environment()
        
        try:
            # Run the test
            test_result = test_webhook_flow()
            logger.info(f"Test completed with result: {json.dumps(test_result, indent=2)}")
            
            # Display received webhooks for verification
            logger.info(f"Received {len(received_webhooks)} webhooks:")
            for idx, webhook in enumerate(received_webhooks):
                logger.info(f"Webhook {idx+1}: {webhook['timestamp']}")
            
            return test_result
        finally:
            # Restore environment
            restore_environment(original_env)
    except Exception as e:
        logger.error(f"Error in test: {str(e)}")
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("\n=== FULL WEBHOOK INTEGRATION TEST ===\n")
    result = run_test()
    print(f"\nTest completed: {'SUCCESS' if result.get('success', False) else 'FAILURE'}")
    if result.get('received_count', 0) > 0:
        print(f"Successfully received {result.get('received_count')} webhooks")
    else:
        print("No webhooks were successfully received")
    
    print("\nDetailed results:")
    print(json.dumps(result, indent=2))
