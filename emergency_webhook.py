#!/usr/bin/env python
"""
Emergency webhook handler for SMS4FREE

This file provides a simplified Flask application that can be quickly
deployed to handle incoming SMS webhooks without authentication.
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime

from flask import Flask, request, jsonify

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/emergency_webhook.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

# Create a simple Flask app
app = Flask(__name__)

@app.route('/', methods=['GET', 'POST'])
@app.route('/sms4free', methods=['GET', 'POST'])
@app.route('/sms', methods=['GET', 'POST'])
def emergency_webhook():
    """Emergency webhook handler for SMS4FREE"""
    try:
        # Get client IP for logging
        client_ip = request.remote_addr
        path = request.path
        
        # Log the request
        logger.info(f"EMERGENCY WEBHOOK REQUEST - Method: {request.method}, Path: {path}, IP: {client_ip}")
        logger.info(f"Headers: {dict(request.headers)}")
        
        # Handle GET requests for verification
        if request.method == 'GET':
            logger.info(f"EMERGENCY WEBHOOK GET REQUEST - Path: {path}")
            return jsonify({
                'status': 'success',
                'message': 'Emergency webhook endpoint is accessible',
                'timestamp': datetime.utcnow().isoformat()
            })
        
        # Handle POST requests for incoming messages
        # Get raw data
        raw_data = request.get_data(as_text=True)
        logger.info(f"RAW DATA: {raw_data[:1000]}")
        
        # Try to parse data in various formats
        parsed_data = {}
        
        # First check if it's JSON
        if request.is_json:
            parsed_data = request.json
            logger.info(f"Parsed as JSON: {parsed_data}")
        # Then check if it's form data
        elif request.form:
            parsed_data = request.form.to_dict()
            logger.info(f"Parsed as form data: {parsed_data}")
        # Then try parsing as query string
        else:
            try:
                from urllib.parse import parse_qs
                # Check if the data looks like a query string
                if '=' in raw_data and ('&' in raw_data or len(raw_data.split('=')) == 2):
                    params = parse_qs(raw_data)
                    parsed_data = {k: v[0] if len(v)==1 else v for k, v in params.items()}
                    logger.info(f"Parsed as query string: {parsed_data}")
            except Exception as e:
                logger.warning(f"Failed to parse as query string: {str(e)}")
        
        # Extract message parameters with more fallbacks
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
        
        # Process the message if we have the basic info
        if sender and message:
            # Import what we need from the main application
            # This ensures we use the same database
            try:
                # Add the current directory to path if not already there
                if os.path.abspath('.') not in sys.path:
                    sys.path.insert(0, os.path.abspath('.'))
                
                # Import with the main app's context
                from app import app as main_app
                from services.integration_service import receive_external_message
                
                # Use the main app's context to work with the database
                with main_app.app_context():
                    result = receive_external_message(
                        phone_number=sender,
                        message_content=message,
                        source="emergency_webhook_direct",
                        metadata={
                            'webhook_timestamp': datetime.now().isoformat(),
                            'to_number': receiver,
                            'raw_data': str(parsed_data)
                        }
                    )
                    
                    logger.info(f"Message processed: {result}")
                    return jsonify(result)
            except Exception as main_err:
                logger.error(f"Error using main app: {str(main_err)}")
                logger.error(traceback.format_exc())
                # Continue with the fallback approach
        
        # If we get here, either we're missing data or the main app integration failed
        return jsonify({
            'status': 'error',
            'message': 'Missing sender or message parameter or main app integration failed',
            'parsed_data': parsed_data,
            'extracted': {
                'sender': sender,
                'message': message,
                'receiver': receiver
            }
        }), 400
        
    except Exception as e:
        logger.error(f"EMERGENCY WEBHOOK ERROR: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({
            'status': 'error',
            'message': f'Error in emergency webhook: {str(e)}'
        }), 500

if __name__ == '__main__':
    # Run on port 5555 to avoid conflict with the main app
    logger.info("Starting emergency webhook server on port 5555")
    app.run(host='0.0.0.0', port=5555, debug=True)