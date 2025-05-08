#!/usr/bin/env python
"""
Standalone webhook server for SMS4FREE

This is a completely standalone webhook server that stores incoming SMS messages
in a local file for later processing by the main application. It does not try
to import the main application, which avoids potential import issues.
"""

import os
import sys
import json
import logging
import time
from datetime import datetime
from flask import Flask, request, jsonify

# Configure logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/standalone_webhook.log')
    ]
)
logger = logging.getLogger(__name__)

# Create storage directory
STORAGE_DIR = 'logs/incoming_messages'
os.makedirs(STORAGE_DIR, exist_ok=True)

# Create the Flask app
app = Flask(__name__)

@app.route('/', methods=['GET', 'POST'])
@app.route('/status', methods=['GET'])
@app.route('/sms', methods=['GET', 'POST'])
@app.route('/sms4free', methods=['GET', 'POST'])
@app.route('/webhook/sms4free', methods=['GET', 'POST'])
def webhook_handler():
    """Handle webhook requests and store them for later processing"""
    try:
        client_ip = request.remote_addr
        path = request.path
        
        logger.info(f"WEBHOOK REQUEST - Method: {request.method}, Path: {path}, IP: {client_ip}")
        
        # Handle GET requests for verification/status
        if request.method == 'GET' or path == '/status':
            return jsonify({
                'service': 'Standalone SMS Webhook Server',
                'status': 'up',
                'timestamp': datetime.utcnow().isoformat(),
                'stored_messages': len(os.listdir(STORAGE_DIR)),
                'endpoints': ['/', '/status', '/sms', '/sms4free', '/webhook/sms4free']
            })
        
        # Handle POST requests (incoming messages)
        # Get raw data
        raw_data = request.get_data(as_text=True)
        logger.info(f"RAW DATA: {raw_data[:1000]}")
        
        # Parse data from different possible formats
        parsed_data = {}
        
        # Check if it's form data
        if request.form:
            parsed_data = request.form.to_dict()
            logger.info(f"Parsed as form data: {parsed_data}")
        
        # Check if it's JSON
        elif request.is_json:
            try:
                parsed_data = request.json
                logger.info(f"Parsed as JSON: {parsed_data}")
            except Exception as e:
                logger.error(f"Error parsing JSON: {str(e)}")
        
        # Try parsing as query string
        elif '=' in raw_data:
            try:
                # Simple parsing for URL-encoded data
                pairs = raw_data.split('&')
                for pair in pairs:
                    if '=' in pair:
                        key, value = pair.split('=', 1)
                        # URL decode
                        from urllib.parse import unquote
                        parsed_data[key] = unquote(value)
                
                logger.info(f"Parsed as query string: {parsed_data}")
            except Exception as e:
                logger.error(f"Error parsing query string: {str(e)}")
        
        # Extract message parameters with fallbacks
        sender = (parsed_data.get('sender', '') or 
                 parsed_data.get('from', '') or 
                 parsed_data.get('phone', ''))
        
        message = (parsed_data.get('msg', '') or 
                  parsed_data.get('message', '') or 
                  parsed_data.get('text', '') or 
                  parsed_data.get('content', ''))
        
        receiver = (parsed_data.get('receiver', '') or 
                   parsed_data.get('to', '') or 
                   parsed_data.get('recipient', ''))
        
        # Log extracted data
        logger.info(f"EXTRACTED - Sender: {sender}, Message: {message[:50]}..., Receiver: {receiver}")
        
        # Check if we have the minimum required data
        if not sender or not message:
            logger.warning(f"Missing required parameters: sender={sender}, message={message}")
            return jsonify({
                'status': 'error',
                'message': 'Missing required parameters (sender, message)',
                'received_data': {
                    'sender': sender,
                    'message': message[:50] if message else '',
                    'receiver': receiver
                }
            }), 400
        
        # Store the message in a file for later processing
        message_data = {
            'sender': sender,
            'message': message,
            'receiver': receiver,
            'timestamp': datetime.now().isoformat(),
            'path': path,
            'raw_data': raw_data[:1000],  # Limit size for safety
            'parsed_data': parsed_data
        }
        
        # Create a unique filename based on timestamp and sender
        timestamp = int(time.time())
        filename = f"{timestamp}_{sender.replace('+', '')}.json"
        filepath = os.path.join(STORAGE_DIR, filename)
        
        # Save to file
        with open(filepath, 'w') as f:
            json.dump(message_data, f)
        
        logger.info(f"Stored message as {filename}")
        
        # Return success response
        return jsonify({
            'status': 'success',
            'message': 'SMS message received and stored for processing',
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        # Return a success response to prevent retries
        return jsonify({
            'status': 'error',
            'message': f'Error processing webhook: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

def start_server(port=5555):
    """Start the webhook server"""
    logger.info(f"Starting standalone webhook server on port {port}")
    
    # Write PID file
    with open('logs/standalone_webhook.pid', 'w') as f:
        f.write(str(os.getpid()))
    
    # Start the server
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)

if __name__ == "__main__":
    # Get port from command line or environment or use default
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get('WEBHOOK_PORT', 5555))
    start_server(port=port)