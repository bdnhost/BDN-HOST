"""Test webhook endpoint server to verify webhook forwarding."""

import json
import logging
from datetime import datetime
import os
from flask import Flask, request, jsonify

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)

# In-memory store for received webhooks
received_webhooks = []

@app.route('/webhook', methods=['POST'])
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

@app.route('/webhooks', methods=['GET'])
def list_webhooks():
    """List all received webhooks."""
    return jsonify(received_webhooks)

@app.route('/', methods=['GET'])
def home():
    """Display basic info about the webhook server."""
    return jsonify({
        'name': 'Test Webhook Server',
        'endpoints': {
            '/webhook': 'POST - Receive webhooks',
            '/webhooks': 'GET - List received webhooks'
        },
        'received_count': len(received_webhooks)
    })

if __name__ == '__main__':
    # Set the webhook URL in environment for testing
    port = int(os.environ.get('PORT', 7000))
    logger.info(f"Starting test webhook server on port {port}")
    logger.info(f"Use http://localhost:{port}/webhook as your webhook endpoint")
    
    # Update environment variables for the main application to use this test endpoint
    os.environ['N8N_WEBHOOK_URL'] = f'http://localhost:{port}/webhook'
    
    app.run(host='0.0.0.0', port=port, debug=True)
