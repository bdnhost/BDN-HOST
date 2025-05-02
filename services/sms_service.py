import os
import logging
import requests
from urllib.parse import urlencode
from datetime import datetime

from config import Config
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)

def send_sms(phone_number, message):
    """
    Send an SMS message using sms4free.co.il API
    
    Args:
        phone_number (str): The recipient's phone number
        message (str): The message content to send
        
    Returns:
        dict: Result containing success status and message id
    """
    try:
        # Log outgoing SMS attempt
        log_sms_event('outgoing_attempt', {
            'phone_number': phone_number,
            'message_length': len(message)
        }, f"Attempting to send SMS to {phone_number}")
        
        # Ensure phone number is in the correct format
        original_number = phone_number  # Save for logging
        if not phone_number.startswith('+'):
            # Add default country code if not present
            if not phone_number.startswith(Config.DEFAULT_COUNTRY_CODE):
                phone_number = Config.DEFAULT_COUNTRY_CODE + phone_number
                
        # Remove any + prefix as the API might not accept it
        phone_number = phone_number.replace('+', '')
        
        if original_number != phone_number:
            log_sms_event('number_formatted', {
                'original': original_number,
                'formatted': phone_number
            }, f"Formatted phone number from {original_number} to {phone_number}")
        
        # Prepare API parameters
        params = {
            'user': Config.SMS4FREE_USERNAME,
            'password': Config.SMS4FREE_PASSWORD,
            'from': 'SMS Dashboard',  # Sender name
            'recipient': phone_number,
            'message': message
        }
        
        # Log API call (without sensitive data)
        log_sms_event('api_request', {
            'api_url': Config.SMS4FREE_API_URL,
            'recipient': phone_number,
            'message_length': len(message)
        }, f"Calling SMS4FREE API")
        
        # For testing purposes, simulate the API response if credentials are not set
        if not Config.SMS4FREE_USERNAME or not Config.SMS4FREE_PASSWORD:
            log_sms_event('api_simulation', {
                'recipient': phone_number,
                'message_length': len(message)
            }, f"Simulating SMS API call due to missing credentials")
            
            # Create a simulated response for testing
            import time
            from types import SimpleNamespace
            
            # Simulate network delay
            time.sleep(0.5)
            
            # Create a mock response object with essential attributes
            response = SimpleNamespace(
                status_code=200,
                text='{"success":true,"message_id":"test_' + str(int(time.time())) + '"}',
                json=lambda: {'success': True, 'message_id': 'test_' + str(int(time.time()))}
            )
        else:
            # Make the real API request
            response = requests.post(
                Config.SMS4FREE_API_URL,
                data=urlencode(params),
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
        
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
                
                # Check for API-specific success indicators
                # Note: Adjust this based on the actual sms4free API response format
                if 'success' in response_data and response_data['success']:
                    message_id = response_data.get('message_id', str(datetime.now().timestamp()))
                    
                    # Log successful SMS
                    log_sms_event('outgoing_success', {
                        'message_id': message_id,
                        'recipient': phone_number
                    }, f"Successfully sent SMS to {phone_number} (ID: {message_id})")
                    
                    return {
                        'success': True,
                        'id': message_id,
                        'status': 'sent'
                    }
            except ValueError:
                # Could not parse JSON
                log_sms_event('parsing_error', {
                    'response_text': response.text[:100],  # Truncate for logging
                }, "Could not parse API response as JSON")
        
        
        # If we reach here, something went wrong
        error_message = f"Failed to send SMS: {response.text}"
        logger.error(error_message)
        
        # Log error
        log_sms_event('outgoing_failure', {
            'status_code': response.status_code,
            'response_text': response.text,
            'recipient': phone_number
        }, f"Failed to send SMS to {phone_number}")
        
        return {
            'success': False,
            'error': response.text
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
        
        logger.debug(f"Parsing webhook data: {webhook_data}")
        
        # Note: This implementation is based on typical webhook structures
        # You may need to adjust this based on the actual sms4free webhook format
        
        if not webhook_data:
            log_sms_event('webhook_error', {}, "Empty webhook data received")
            return None
            
        # Extract relevant fields from the webhook
        # Adjust these based on actual sms4free.co.il webhook format
        parsed_data = {
            'id': webhook_data.get('message_id', str(datetime.now().timestamp())),
            'from': webhook_data.get('from') or webhook_data.get('sender'),
            'message': webhook_data.get('message') or webhook_data.get('text') or 
                      webhook_data.get('content') or webhook_data.get('msg'),
            'timestamp': webhook_data.get('timestamp', datetime.now().isoformat()),
            'to': webhook_data.get('to') or webhook_data.get('recipient') or webhook_data.get('receiver'),
            'raw': webhook_data  # Store the complete raw data for reference
        }
        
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
