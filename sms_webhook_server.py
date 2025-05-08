#!/usr/bin/env python
"""
Dedicated SMS Webhook Server

This is a lightweight Flask application specifically designed to handle
incoming SMS webhook requests from SMS4FREE. It is meant to be deployed
as a standalone service, separate from the main application.

Usage:
    python sms_webhook_server.py
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime
from flask import Flask, request, jsonify
from urllib.parse import unquote, parse_qs

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/sms_webhook_server.log')
    ]
)
logger = logging.getLogger(__name__)

# Make sure logs directory exists
os.makedirs('logs', exist_ok=True)

# Create the application
app = Flask(__name__)

@app.route('/')
@app.route('/sms4free')
@app.route('/sms')
@app.route('/webhook/sms4free')
@app.route('/webhook/sms')
def index():
    """Health check endpoint"""
    logger.info(f"Health check requested from {request.remote_addr} - Path: {request.path}")
    return jsonify({
        'status': 'up',
        'service': 'SMS Webhook Server',
        'timestamp': datetime.now().isoformat(),
        'path': request.path
    })

@app.route('/', methods=['POST'])
@app.route('/sms4free', methods=['POST'])
@app.route('/sms', methods=['POST'])
@app.route('/webhook/sms4free', methods=['POST'])
@app.route('/webhook/sms', methods=['POST'])
def webhook_handler():
    """Handle SMS webhook requests from SMS4FREE"""
    try:
        # Log request details
        logger.info(f"Webhook received - IP: {request.remote_addr}, Path: {request.path}")
        logger.info(f"Headers: {dict(request.headers)}")
        
        # Get raw data
        raw_data = request.get_data(as_text=True)
        logger.info(f"Raw data: {raw_data[:1000]}")
        
        # Try to parse data
        parsed_data = {}
        
        # Check for form data
        if request.form:
            parsed_data = request.form.to_dict()
            logger.info(f"Form data: {parsed_data}")
        # Check for JSON data
        elif request.is_json:
            parsed_data = request.json
            logger.info(f"JSON data: {parsed_data}")
        # Try parsing as query string
        elif '=' in raw_data:
            # Simple parsing for URL-encoded form data
            try:
                # Handle basic URL-encoded data
                params = parse_qs(raw_data)
                parsed_data = {k: v[0] if len(v)==1 else v for k, v in params.items()}
                logger.info(f"Parsed as query string: {parsed_data}")
            except Exception as e:
                logger.error(f"Error parsing query string: {str(e)}")
                # Manual parsing as fallback
                try:
                    pairs = raw_data.split('&')
                    for pair in pairs:
                        if '=' in pair:
                            key, value = pair.split('=', 1)
                            parsed_data[key] = unquote(value)
                    logger.info(f"Manually parsed: {parsed_data}")
                except Exception as e2:
                    logger.error(f"Manual parsing failed: {str(e2)}")
        
        # Extract SMS parameters
        sender = parsed_data.get('sender', '') or parsed_data.get('from', '')
        message = parsed_data.get('msg', '') or parsed_data.get('message', '') or parsed_data.get('text', '')
        receiver = parsed_data.get('receiver', '') or parsed_data.get('to', '')
        
        logger.info(f"Extracted - Sender: {sender}, Message: {message[:50]}..., Receiver: {receiver}")
        
        # Now we need to forward this to the main application
        # Add the current directory to the path if not already there
        if os.path.abspath('.') not in sys.path:
            sys.path.insert(0, os.path.abspath('.'))
        
        # Import the app and service
        try:
            # Import within a try block to handle potential import errors
            from app import app as main_app
            from services.integration_service import receive_external_message
            
            # Use the main app's context to access the database
            with main_app.app_context():
                # Process the message
                result = receive_external_message(
                    phone_number=sender,
                    message_content=message,
                    source="standalone_webhook_server",
                    metadata={
                        'webhook_timestamp': datetime.now().isoformat(),
                        'to_number': receiver,
                        'raw_data': str(parsed_data)
                    }
                )
                
                # Send notification
                try:
                    from services.notification_service import notify_system_event
                    notify_system_event(f"התקבלה הודעה חדשה מ{sender}")
                except Exception as notify_error:
                    logger.warning(f"Failed to send notification: {str(notify_error)}")
                
                logger.info(f"Message processed successfully: {result}")
                return jsonify({
                    'success': True,
                    'message': 'Message processed successfully',
                    'message_id': result.get('message_id'),
                    'webhook_server': 'standalone'
                })
                
        except Exception as import_error:
            logger.error(f"Error importing main application: {str(import_error)}")
            logger.error(traceback.format_exc())
            
            # Store the message in a file for later processing
            with open('logs/pending_sms_webhooks.log', 'a') as f:
                f.write(f"\n===== {datetime.now().isoformat()} =====\n")
                f.write(f"Sender: {sender}\n")
                f.write(f"Receiver: {receiver}\n")
                f.write(f"Message: {message}\n")
                f.write(f"Raw data: {raw_data}\n")
                f.write(f"Path: {request.path}\n\n")
            
            # Return success even if we couldn't process it through the main app
            # This prevents the sender from retrying, and we can process the message later
            return jsonify({
                'success': True,
                'message': 'Message received and queued for processing',
                'sender': sender,
                'saved_to_log': True
            })
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        logger.error(traceback.format_exc())
        
        # Still return a 200 status to prevent retries
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Error occurred but webhook received'
        }), 200  # Using 200 instead of error code to prevent retries

@app.route('/webhook/status')
def status():
    """Health check endpoint with detailed status"""
    # Count messages in the pending log
    pending_count = 0
    if os.path.exists('logs/pending_sms_webhooks.log'):
        with open('logs/pending_sms_webhooks.log', 'r') as f:
            pending_count = f.read().count('=====')
    
    # Check if we can import from the main application
    main_app_available = False
    try:
        from app import app as main_app
        main_app_available = True
    except:
        pass
    
    return jsonify({
        'status': 'up',
        'service': 'SMS Webhook Server',
        'timestamp': datetime.now().isoformat(),
        'pending_messages': pending_count,
        'main_app_available': main_app_available,
        'routes': [
            '/', '/sms4free', '/sms', 
            '/webhook/sms4free', '/webhook/sms'
        ]
    })

if __name__ == '__main__':
    # Run on port 5555
    port = int(os.environ.get('SMS_WEBHOOK_PORT', 5555))
    logger.info(f"Starting SMS Webhook Server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)