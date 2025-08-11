import os
import logging
import requests
from urllib.parse import urlencode
from datetime import datetime

from config import Config
from services.log_service import log_sms_event
from services.timezone_service import get_current_local_time

logger = logging.getLogger(__name__)

def save_outgoing_message(phone_number, message_content, sms_id=None, thread_id=None):
    """
    Save outgoing SMS message to database
    
    Args:
        phone_number (str): The recipient phone number
        message_content (str): The message content
        sms_id (str): The SMS ID from the API response
        thread_id (int): Thread ID if available
    """
    try:
        from models import Message, Thread, PhoneNumber, db
        from app import app
        
        with app.app_context():
            # Find or create phone number record
            phone_obj = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone_obj:
                phone_obj = PhoneNumber(number=phone_number)
                db.session.add(phone_obj)
                db.session.commit()
            
            # Find or create thread
            if not thread_id:
                thread = Thread.query.filter_by(phone_number_id=phone_obj.id).first()
                if not thread:
                    thread = Thread(phone_number_id=phone_obj.id)
                    db.session.add(thread)
                    db.session.commit()
                thread_id = thread.id
            
            # Create outgoing message record
            # For outbound messages, sender_id should be the system/admin user
            # We'll use a default sender ID or find/create a system user
            sender_id = 1  # Default system user ID
            
            message = Message(
                thread_id=thread_id,
                sender_id=sender_id,
                content=message_content,
                direction='outbound',
                status='sent',
                sent_at=get_current_local_time(),
                external_id=sms_id
            )
            
            db.session.add(message)
            db.session.commit()
            
            logger.info(f"Saved outgoing message {message.id} to database")
            return message.id
            
    except Exception as e:
        logger.error(f"Error saving outgoing message to database: {str(e)}")
        return None

def send_sms(phone_number, message, sender=None):
    """
    Send an SMS message using sms4free.co.il API
    
    Args:
        phone_number (str): The recipient's phone number
        message (str): The message content to send
        sender (str, optional): Custom sender ID (can be a phone number or alphanumeric name up to 6 chars)
        
    Returns:
        dict: Result containing success status and message id
    """
    try:
        # Handle PhoneNumber object conversion
        if hasattr(phone_number, 'number'):
            phone_number = phone_number.number
        elif not isinstance(phone_number, str):
            phone_number = str(phone_number)
        
        # Log outgoing SMS attempt
        log_sms_event('outgoing_attempt', {
            'phone_number': phone_number,
            'message_length': len(message)
        }, f"Attempting to send SMS to {phone_number}")
        
        # Save original format for logging
        original_number = phone_number
        
        # Format phone number correctly for SMS4FREE API
        # Remove any non-digits first
        phone_number = ''.join(filter(str.isdigit, phone_number))
        
        # Handle Israeli phone numbers correctly
        if phone_number.startswith('972'):
            # International format - keep as is
            pass
        elif phone_number.startswith('0'):
            # Local format - remove leading 0 and add country code
            phone_number = '972' + phone_number[1:]
        elif len(phone_number) == 9 and phone_number[0] in '5':
            # Mobile number without 0 prefix - add country code
            phone_number = '972' + phone_number
        elif len(phone_number) == 10 and phone_number.startswith('05'):
            # Full local format - remove 0 and add country code
            phone_number = '972' + phone_number[1:]
        
        if original_number != phone_number:
            log_sms_event('number_formatted', {
                'original': original_number,
                'formatted': phone_number
            }, f"Formatted phone number from {original_number} to {phone_number}")
        
        # Prepare API parameters for SMS4FREE
        # Always use the fixed sender number 0532062346 as requested
        sender = "0532062346"  # Fixed sender number as per user requirement
            
        # Log sender information
        log_sms_event('sender_info', {
            'sender': sender
        }, f"Using sender ID: {sender}")
            
        params = {
            'key': Config.SMS4FREE_API_KEY,  # מפתח ה-API
            'user': Config.SMS4FREE_USERNAME,  # מספר הטלפון לחיבור
            'pass': Config.SMS4FREE_PASSWORD,  # הסיסמה לחיבור
            'sender': sender,  # מספר או שם השולח (יכול להיות אלפאנומרי עד 6 תווים)
            'recipient': phone_number,  # מספר הנמען
            'msg': message  # תוכן ההודעה
        }
        
        # Log the parameters (without the password)
        log_params = params.copy()
        if 'pass' in log_params:
            log_params['pass'] = '********'
        logger.debug(f"Sending SMS with params: {log_params}")
        
        # Log API call (without sensitive data)
        log_sms_event('api_request', {
            'api_url': Config.SMS4FREE_API_URL,
            'recipient': phone_number,
            'message_length': len(message)
        }, f"Calling SMS4FREE API")
        
        # Check if credentials are set
        if not Config.SMS4FREE_USERNAME or not Config.SMS4FREE_PASSWORD:
            error_message = "Missing SMS credentials - cannot send SMS"
            logger.error(error_message)
            log_sms_event('credential_error', {
                'recipient': phone_number,
                'message_length': len(message)
            }, "Cannot send SMS: Missing SMS4FREE credentials")
            return {
                'success': False,
                'error': error_message
            }
            
        # Make the API call using JSON format (as per SMS4FREE documentation)
        try:
            # Use the correct API URL with v2 and JSON format as documented
            api_url = "https://api.sms4free.co.il/ApiSMS/v2/SendSMS"
            response = requests.post(
                api_url,
                json=params,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
        except requests.exceptions.RequestException as e:
            error_message = f"Network error while sending SMS: {str(e)}"
            logger.error(error_message)
            log_sms_event('network_error', {
                'error': str(e),
                'recipient': phone_number
            }, error_message)
            return {
                'success': False,
                'error': error_message
            }
        
        logger.debug(f"SMS API response: {response.status_code} - {response.text}")
        
        # Log API response
        log_sms_event('api_response', {
            'status_code': response.status_code,
            'response_text': response.text
        }, f"Received API response with status code {response.status_code}")
        
        # Check if the request was successful
        if response.status_code == 200:
            try:
                response_data = response.json()
                logger.debug(f"SMS API JSON response: {response_data}")
                
                # Check for API-specific success indicators
                # SMS4FREE API returns status > 0 for success 
                # (number of recipients the message was sent to)
                if 'status' in response_data and response_data['status'] > 0:
                    message_id = str(int(get_current_local_time().timestamp()))
                    
                    # Log successful SMS
                    log_sms_event('outgoing_success', {
                        'message_id': message_id,
                        'recipient': phone_number,
                        'response': response_data
                    }, f"Successfully sent SMS to {phone_number} (ID: {message_id})")
                    
                    # Save outgoing message to database
                    try:
                        db_message_id = save_outgoing_message(original_number, message, message_id)
                        if db_message_id:
                            logger.info(f"Outgoing SMS saved to database with ID: {db_message_id}")
                    except Exception as e:
                        logger.error(f"Failed to save outgoing SMS to database: {str(e)}")
                    
                    # Send Telegram notification about successful SMS
                    try:
                        from services.telegram_notification_service import notify_sms_sent
                        notify_sms_sent(original_number, message, success=True)
                    except Exception as e:
                        logger.error(f"Failed to send Telegram notification for SMS sent: {e}")
                    
                    return {
                        'success': True,
                        'id': message_id,
                        'status': 'sent',
                        'recipients_count': response_data['status']
                    }
                elif 'status' in response_data and response_data['status'] <= 0:
                    # API returned an error code
                    error_code = response_data['status']
                    error_message = response_data.get('message', 'Unknown API error')
                    
                    # Log API-specific error
                    log_sms_event('api_error', {
                        'error_code': error_code,
                        'error_message': error_message,
                        'recipient': phone_number
                    }, f"SMS4FREE API error: {error_message} (code: {error_code})")
                    
                    # Check if this is a recipient error (code -3)
                    if error_code == -3:
                        logger.warning(f"SMS4FREE doesn't support number {original_number}, trying fallback methods")
                        
                        # Log that this number is not supported by SMS4FREE
                        logger.warning(f"מספר {original_number} לא נתמך על ידי SMS4FREE - שמירה לטיפול ידני")
                    
                    # Send Telegram notification about failed SMS
                    try:
                        from services.telegram_notification_service import notify_sms_sent
                        notify_sms_sent(original_number, message, success=False)
                    except Exception as e:
                        logger.error(f"Failed to send Telegram notification for SMS failure: {e}")
                    
                    return {
                        'success': False,
                        'error': f"API Error: {error_message} (code: {error_code})"
                    }
                else:
                    # Unknown response format
                    log_sms_event('unknown_response', {
                        'response': response_data,
                        'recipient': phone_number
                    }, "Unknown response format from SMS4FREE API")
                    
                    return {
                        'success': False,
                        'error': f"Unknown response format: {response_data}"
                    }
            except ValueError:
                # Could not parse JSON - try to handle as plain text
                response_text = response.text.strip()
                logger.debug(f"SMS API non-JSON response: {response_text}")
                
                # Check if response is a simple number (message ID)
                if response_text.isdigit():
                    message_id = response_text
                    log_sms_event('outgoing_success', {
                        'message_id': message_id,
                        'recipient': phone_number,
                        'response': response_text
                    }, f"Successfully sent SMS to {phone_number} (ID: {message_id})")
                    
                    # Save outgoing message to database
                    try:
                        db_message_id = save_outgoing_message(original_number, message, message_id)
                        if db_message_id:
                            logger.info(f"Outgoing SMS saved to database with ID: {db_message_id}")
                    except Exception as e:
                        logger.error(f"Failed to save outgoing SMS to database: {str(e)}")
                    
                    # Send Telegram notification about successful SMS
                    try:
                        from services.telegram_notification_service import notify_sms_sent
                        notify_sms_sent(original_number, message, success=True)
                    except Exception as e:
                        logger.error(f"Failed to send Telegram notification for SMS sent: {e}")
                    
                    return {
                        'success': True,
                        'id': message_id,
                        'status': 'sent',
                        'response': response_text
                    }
                else:
                    # Could not parse response
                    log_sms_event('parsing_error', {
                        'response_text': response.text[:100],
                    }, "Could not parse API response")
                    
                    return {
                        'success': False,
                        'error': f"Could not parse response: {response.text[:100]}"
                    }
        
        
        # If we reach here, something went wrong with SMS4FREE
        error_message = f"SMS4FREE API failed with status {response.status_code}: {response.text}"
        logger.error(error_message)
        
        log_sms_event('sms4free_failure', {
            'status_code': response.status_code,
            'response_text': response.text,
            'recipient': phone_number
        }, f"SMS4FREE failed for {phone_number}")
        
        return {
            'success': False,
            'error': error_message
        }
        
    except Exception as e:
        error_message = f"Error sending SMS: {str(e)}"
        logger.error(error_message, exc_info=True)
        
        # Log exception
        log_sms_event('exception', {
            'exception': str(e),
            'recipient': phone_number if 'phone_number' in locals() else 'unknown'
        }, f"Exception while sending SMS: {str(e)[:100]}")
        
        return {
            'success': False,
            'error': str(e)
        }


def parse_incoming_sms(webhook_data):
    """
    Parse incoming SMS webhook data from sms4free.co.il
    
    Args:
        webhook_data (dict): The webhook payload from the SMS provider
        
    Returns:
        dict: Parsed message data with standardized fields
    """
    try:
        # Log webhook receipt
        log_sms_event('webhook_received', {
            'data_size': len(str(webhook_data)) if webhook_data else 0
        }, "Received incoming SMS webhook data")
        
        logger.info(f"Parsing webhook data: {webhook_data}")
        
        # Note: This implementation is based on typical webhook structures
        # You may need to adjust this based on the actual sms4free webhook format
        
        if not webhook_data:
            log_sms_event('webhook_error', {}, "Empty webhook data received")
            return None
            
        # Extract relevant fields from the webhook
        # Adjust these based on actual sms4free.co.il webhook format
        # Parse according to SMS4FREE standard parameters: sender, receiver, msg
        parsed_data = {
            'id': webhook_data.get('message_id', str(get_current_local_time().timestamp())),
            'from': webhook_data.get('sender', ''),  # SMS4FREE uses 'sender'
            'message': webhook_data.get('msg', ''),  # SMS4FREE uses 'msg'
            'timestamp': webhook_data.get('timestamp', get_current_local_time().isoformat()),
            'to': webhook_data.get('receiver', ''),  # SMS4FREE uses 'receiver'
            'raw': webhook_data  # Store the complete raw data for reference
        }
        
        # Legacy and fallback options
        if not parsed_data['from']:
            parsed_data['from'] = webhook_data.get('from', '')
            
        if not parsed_data['message']:
            parsed_data['message'] = (webhook_data.get('message', '') or 
                                    webhook_data.get('text', '') or 
                                    webhook_data.get('content', ''))
            
        if not parsed_data['to']:
            parsed_data['to'] = (webhook_data.get('to', '') or 
                               webhook_data.get('recipient', ''))
        
        # Validate required fields
        if not parsed_data['from'] or not parsed_data['message']:
            log_sms_event('webhook_error', {
                'reason': 'missing_fields',
                'data': webhook_data
            }, "Missing required fields in webhook data")
            logger.error(f"Missing required fields in webhook data: {webhook_data}")
            return None
        
        # Log successful parsing
        log_sms_event('incoming_sms', {
            'from': parsed_data['from'],
            'message_length': len(parsed_data['message']),
            'id': parsed_data['id']
        }, f"Successfully parsed incoming SMS from {parsed_data['from']}")
            
        return parsed_data
        
    except Exception as e:
        error_message = f"Error parsing webhook data: {str(e)}"
        logger.error(error_message, exc_info=True)
        
        # Log exception
        log_sms_event('webhook_exception', {
            'exception': str(e),
            'webhook_data_type': type(webhook_data).__name__ if webhook_data else 'None'
        }, f"Exception while parsing webhook: {str(e)[:100]}")
        
        return None
