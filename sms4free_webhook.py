#!/usr/bin/env python
"""
SMS4FREE Webhook Handler

This module provides a dedicated webhook handler for SMS4FREE service.
It parses the incoming webhook data according to SMS4FREE format and processes the messages.
"""

import json
import logging
from datetime import datetime

from flask import request, jsonify

logger = logging.getLogger(__name__)

def register_sms4free_webhook(app):
    """Register a dedicated webhook endpoint for SMS4FREE"""
    
    # Register multiple webhook endpoints to ensure at least one is reachable
    @app.route('/api/sms4free/webhook', methods=['POST', 'GET'])
    @app.route('/sms4free', methods=['POST', 'GET'])
    @app.route('/webhook/sms4free', methods=['POST', 'GET'])
    def sms4free_webhook():
        """Direct webhook endpoint just for SMS4FREE"""
        try:
            # Log detailed information about the incoming request
            logger.info(f"SMS4FREE WEBHOOK RECEIVED - Method: {request.method}, Content-Type: {request.content_type}")
            
            # Handle GET requests for webhook verification
            if request.method == 'GET':
                return jsonify({
                    'status': 'success',
                    'message': 'SMS4FREE webhook endpoint is valid and accessible',
                    'timestamp': datetime.utcnow().isoformat()
                })
            
            # Get data from the request
            if request.is_json:
                data = request.json
                logger.info(f"Received JSON data: {data}")
            else:
                data = request.form.to_dict() if request.form else {}
                logger.info(f"Received form data: {data}")
                
                # If no form data, try to parse raw data
                if not data:
                    raw_data = request.get_data(as_text=True)
                    logger.info(f"Received raw data: {raw_data[:500]}")
                    
                    # Try to parse as JSON
                    try:
                        data = json.loads(raw_data)
                        logger.info(f"Parsed raw data as JSON: {data}")
                    except:
                        # Try as query string
                        if '=' in raw_data:
                            try:
                                from urllib.parse import parse_qs
                                params = parse_qs(raw_data)
                                data = {k: v[0] if len(v)==1 else v for k, v in params.items()}
                                logger.info(f"Parsed raw data as query string: {data}")
                            except Exception as e:
                                logger.warning(f"Failed to parse as query string: {e}")
                                
            # Extract the required parameters from SMS4FREE format
            sender = data.get('sender', '')
            receiver = data.get('receiver', '')
            message = data.get('msg', '')
            
            # Fallback to alternative parameter names
            if not sender:
                sender = data.get('from', '')
            if not message:
                message = data.get('message', '') or data.get('text', '')
            if not receiver:
                receiver = data.get('to', '') or data.get('recipient', '')
                
            logger.info(f"Extracted parameters: sender={sender}, receiver={receiver}, message={message[:50]}...")
            
            # Validate required parameters
            if not sender or not message:
                logger.error(f"Missing required parameters - sender={sender}, message={message}")
                return jsonify({
                    'status': 'error',
                    'message': 'Missing required parameters: sender and/or message',
                }), 400
            
            # Process the message
            # Import here to avoid circular imports
            from services.integration_service import receive_external_message
            
            result = receive_external_message(
                phone_number=sender,
                message_content=message,
                source="sms4free_webhook",
                metadata={
                    'webhook_timestamp': datetime.now().isoformat(),
                    'receiver': receiver,
                    'raw_data': str(data)
                }
            )
            
            # Send notification
            try:
                from services.notification_service import notify_system_event
                notify_system_event(f"התקבלה הודעה חדשה מ{sender}")
            except Exception as notify_error:
                logger.warning(f"Failed to send notification: {notify_error}")
            
            # Return result
            logger.info(f"Successfully processed message from {sender}")
            return jsonify(result), 200 if result.get('success') else 400
            
        except Exception as e:
            import traceback
            logger.error(f"SMS4FREE WEBHOOK ERROR: {str(e)}")
            logger.error(traceback.format_exc())
            return jsonify({
                'status': 'error',
                'message': f'Error processing webhook: {str(e)}'
            }), 500
    
    # Return the function reference
    return sms4free_webhook
