#!/usr/bin/env python
"""
New simplified direct webhook handler for SMS4FREE

This file provides a simplified webhook handler with clear logging
to help diagnose and fix issues with incoming SMS webhooks.
"""

import json
import logging
import traceback
import pytz
from datetime import datetime

from flask import request, jsonify
from config import Config

# Configure timezone
TIMEZONE = pytz.timezone(Config.TIMEZONE)
TIMEZONE_OFFSET = Config.TIMEZONE_OFFSET

logger = logging.getLogger(__name__)

def register_direct_webhook(app):
    """Register a dedicated webhook endpoint for SMS4FREE"""
    
    # Add multiple route decorators to catch various formats
    @app.route('/webhooks/sms4free/direct', methods=['POST', 'GET'])
    @app.route('/webhook/sms4free/direct', methods=['POST', 'GET'])  # Singular webhook
    def sms4free_direct_webhook():
        """Direct webhook endpoint just for SMS4FREE"""
        try:
            # Handle GET requests for webhook verification
            if request.method == 'GET':
                logger.info(f"SMS4FREE WEBHOOK VERIFICATION - Method: {request.method}, Source IP: {request.remote_addr}")
                # Return a simple success message for verification
                return jsonify({
                    'status': 'success',
                    'message': 'SMS4FREE webhook endpoint is valid and accessible',
                    'timestamp': datetime.utcnow().isoformat()
                })
                
            # Log detailed information about the incoming request
            logger.info(f"SMS4FREE WEBHOOK RECEIVED - Method: {request.method}, Content-Type: {request.content_type}, Source IP: {request.remote_addr}")
            logger.info(f"SMS4FREE WEBHOOK HEADERS: {dict(request.headers)}")
            
            # Get raw data for inspection
            raw_data = request.get_data(as_text=True)
            logger.info(f"SMS4FREE WEBHOOK RAW DATA: {raw_data[:500]}")
            
            # Parse the webhook data - try all possible formats
            parsed_data = {}
            
            # Try parsing as JSON first
            if request.is_json:
                parsed_data = request.json
                logger.info(f"SMS4FREE WEBHOOK: Parsed as JSON: {parsed_data}")
            # Then try as form data
            elif request.form:
                parsed_data = request.form.to_dict()
                logger.info(f"SMS4FREE WEBHOOK: Parsed as form data: {parsed_data}")
            # Finally try other formats
            else:
                try:
                    # Try as JSON string
                    parsed_data = json.loads(raw_data)
                    logger.info(f"SMS4FREE WEBHOOK: Parsed raw data as JSON: {parsed_data}")
                except:
                    # Try as query string
                    if '=' in raw_data:
                        try:
                            from urllib.parse import parse_qs
                            params = parse_qs(raw_data)
                            parsed_data = {k: v[0] if len(v)==1 else v for k, v in params.items()}
                            logger.info(f"SMS4FREE WEBHOOK: Parsed as query string: {parsed_data}")
                        except Exception as e:
                            logger.warning(f"SMS4FREE WEBHOOK: Failed to parse as query string: {str(e)}")
                    else:
                        logger.warning(f"SMS4FREE WEBHOOK: Could not parse data format: {raw_data}")
            
            # Log ALL parameters for debugging
            logger.info(f"SMS4FREE ALL PARSED PARAMETERS: {parsed_data}")
            
            # Extract message parameters from SMS4FREE format with more fallbacks
            phone_number = parsed_data.get('sender', '') or parsed_data.get('from', '') or parsed_data.get('phone', '') or parsed_data.get('phoneNumber', '')
            to_number = parsed_data.get('receiver', '') or parsed_data.get('to', '') or parsed_data.get('recipient', '') or parsed_data.get('destPhone', '')
            message_content = parsed_data.get('msg', '') or parsed_data.get('message', '') or parsed_data.get('text', '') or parsed_data.get('content', '') or parsed_data.get('sms', '')
            
            # Check for array/list format (some providers use arrays)
            if isinstance(phone_number, list) and phone_number:
                phone_number = phone_number[0]
            if isinstance(to_number, list) and to_number:
                to_number = to_number[0]
            if isinstance(message_content, list) and message_content:
                message_content = message_content[0]
                
            # Log what we found
            logger.info(f"SMS4FREE MESSAGE PARSED: From={phone_number}, To={to_number}, Content={message_content[:50]}...")
            
            # Check if we have the necessary data
            if not phone_number or not message_content:
                logger.error(f"SMS4FREE WEBHOOK ERROR: Missing required parameters - sender={phone_number}, msg={message_content}")
                return jsonify({
                    'status': 'error',
                    'message': 'Missing required parameters: sender and/or msg',
                    'parsed_data': parsed_data
                }), 400
                
            # Now that we've validated the data, process the message
            # Import here to avoid circular imports
            from services.integration_service import receive_external_message
            
            # Process the message with timezone-aware timestamp
            # Get current time in the local timezone
            local_now = datetime.now(TIMEZONE)
            local_timestamp = local_now.isoformat()
            
            logger.info(f"SMS4FREE USING LOCAL TIMESTAMP: {local_timestamp} ({TIMEZONE})")
            
            result = receive_external_message(
                phone_number=phone_number,
                message_content=message_content,
                source="sms4free_webhook",
                metadata={
                    'webhook_timestamp': local_timestamp,
                    'webhook_timezone': str(TIMEZONE),
                    'timezone_offset': TIMEZONE_OFFSET,
                    'to_number': to_number,
                    'raw_data': str(parsed_data)
                }
            )
            
            # Send Telegram notification for incoming SMS
            try:
                from services.telegram_notification_service import notify_sms_received
                notify_sms_received(phone_number, message_content)
                logger.info(f"Sent Telegram notification for incoming SMS from {phone_number}")
            except Exception as notify_error:
                # Just log the error but continue - notifications are not critical
                logger.warning(f"Failed to send Telegram notification for incoming SMS: {str(notify_error)}")
            
            # Return result
            logger.info(f"SMS4FREE WEBHOOK: Successfully processed message from {phone_number}")
            return jsonify(result), 200 if result.get('success') else 400
            
        except Exception as e:
            logger.error(f"SMS4FREE WEBHOOK ERROR: {str(e)}")
            logger.error(traceback.format_exc())
            return jsonify({
                'status': 'error',
                'message': f'Error processing webhook: {str(e)}'
            }), 500
    
    # Return the function in case we need it elsewhere
    return sms4free_direct_webhook
