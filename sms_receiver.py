"""
SMS receiver module for handling incoming SMS messages

This module provides a function to register routes for receiving SMS messages
directly within the main Flask application, ensuring they're always available
when the main application is running.
"""

import os
import json
import logging
from datetime import datetime
from flask import request, jsonify

# Configure logging
logger = logging.getLogger(__name__)

# Create storage directory
STORAGE_DIR = 'logs/incoming_messages'
os.makedirs(STORAGE_DIR, exist_ok=True)

def register_sms_receiver(app):
    """
    Register SMS receiver routes within the main Flask application
    
    Args:
        app: The Flask application
    """
    @app.route('/receive_sms', methods=['GET', 'POST'])
    @app.route('/webhook/receive_sms', methods=['GET', 'POST'])
    @app.route('/api/receive_sms', methods=['GET', 'POST'])
    def receive_sms():
        """Handle incoming SMS webhook requests"""
        try:
            client_ip = request.remote_addr
            path = request.path
            
            logger.info(f"SMS WEBHOOK REQUEST - Method: {request.method}, Path: {path}, IP: {client_ip}")
            
            # Handle GET requests for verification/status
            if request.method == 'GET':
                return jsonify({
                    'service': 'SMS Receiver',
                    'status': 'up',
                    'timestamp': datetime.utcnow().isoformat(),
                    'endpoints': ['/receive_sms', '/webhook/receive_sms', '/api/receive_sms']
                })
            
            # Handle POST requests (incoming messages)
            # Get raw data
            raw_data = request.get_data(as_text=True)
            logger.info(f"SMS RAW DATA: {raw_data[:1000]}")
            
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
            sender = ''
            message = ''
            receiver = ''
            
            # Safely extract values
            if isinstance(parsed_data, dict):
                sender = parsed_data.get('sender', '') or parsed_data.get('from', '') or parsed_data.get('phone', '')
                message = parsed_data.get('msg', '') or parsed_data.get('message', '') or parsed_data.get('text', '') or parsed_data.get('content', '')
                receiver = parsed_data.get('receiver', '') or parsed_data.get('to', '') or parsed_data.get('recipient', '')
            
            # Log extracted data
            logger.info(f"EXTRACTED - Sender: {sender}, Message: {message[:50]}..., Receiver: {receiver}")
            
            # Process the message directly if we have the required data
            if sender and message:
                try:
                    # Direct processing in the main application context
                    from services.integration_service import receive_external_message
                    
                    result = receive_external_message(
                        phone_number=sender,
                        message_content=message,
                        source="integrated_webhook",
                        metadata={
                            'webhook_timestamp': datetime.utcnow().isoformat(),
                            'path': path,
                            'receiver': receiver,
                            'raw_data': raw_data[:500]
                        }
                    )
                    
                    logger.info(f"Message processed: {result}")
                    
                    # Return success response
                    return jsonify({
                        'status': 'success',
                        'message': 'Message processed successfully',
                        'timestamp': datetime.utcnow().isoformat(),
                        'result': result
                    })
                    
                except Exception as e:
                    logger.error(f"Error processing message: {str(e)}")
                    import traceback
                    logger.error(traceback.format_exc())
                    
                    # Store the message for later processing
                    message_data = {
                        'sender': sender,
                        'message': message,
                        'receiver': receiver,
                        'timestamp': datetime.utcnow().isoformat(),
                        'path': path,
                        'raw_data': raw_data[:500],
                        'parsed_data': parsed_data,
                        'error': str(e)
                    }
                    
                    # Create unique filename
                    filename = f"{int(datetime.utcnow().timestamp())}_{sender.replace('+', '')}.json"
                    filepath = os.path.join(STORAGE_DIR, filename)
                    
                    # Save to file
                    with open(filepath, 'w') as f:
                        json.dump(message_data, f)
                    
                    logger.info(f"Stored message as {filename} due to processing error")
                    
                    # Return partial success 
                    return jsonify({
                        'status': 'partial_success',
                        'message': 'Message received and stored for later processing',
                        'timestamp': datetime.utcnow().isoformat(),
                        'error': str(e)
                    }), 202
            
            # Missing required data
            return jsonify({
                'status': 'error',
                'message': 'Missing required parameters (sender, message)',
                'received_data': {
                    'sender': sender,
                    'message': message[:50] if message else '',
                    'receiver': receiver
                }
            }), 400
            
        except Exception as e:
            logger.error(f"Error in SMS receiver: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            # Return error response
            return jsonify({
                'status': 'error',
                'message': f'Error processing SMS webhook: {str(e)}',
                'timestamp': datetime.utcnow().isoformat()
            }), 500
    
    @app.route('/sms4free', methods=['GET', 'POST'])
    @app.route('/webhook/sms4free', methods=['GET', 'POST'])
    @app.route('/api/sms4free', methods=['GET', 'POST'])
    def receive_sms4free():
        """Special handler for SMS4FREE format"""
        # This is a wrapper around the main receive_sms handler
        # to ensure we catch all possible SMS4FREE webhook formats
        return receive_sms()
            
    # Log that the routes have been registered
    logger.info("SMS receiver routes registered in main application")
    
    return app