import os
import logging
from twilio.rest import Client
from config import Config
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)

def send_twilio_message(to_phone_number: str, message: str) -> dict:
    """
    Send an SMS message using Twilio API
    
    Args:
        to_phone_number (str): The recipient's phone number
        message (str): The message content to send
        
    Returns:
        dict: Result containing success status and message id
    """
    try:
        # Log outgoing SMS attempt
        log_sms_event('outgoing_attempt', {
            'phone_number': to_phone_number,
            'message_length': len(message)
        }, f"Attempting to send SMS to {to_phone_number} via Twilio")
        
        # Ensure phone number is in the correct format
        original_number = to_phone_number  # Save for logging
        if not to_phone_number.startswith('+'):
            # Add default country code if not present
            if not to_phone_number.startswith(Config.DEFAULT_COUNTRY_CODE):
                to_phone_number = Config.DEFAULT_COUNTRY_CODE + to_phone_number
                
        # Make sure we have the + prefix for Twilio
        if not to_phone_number.startswith('+'):
            to_phone_number = '+' + to_phone_number
        
        if original_number != to_phone_number:
            log_sms_event('number_formatted', {
                'original': original_number,
                'formatted': to_phone_number
            }, f"Formatted phone number from {original_number} to {to_phone_number} for Twilio")
        
        # Check for Twilio credentials
        if not Config.TWILIO_ACCOUNT_SID or not Config.TWILIO_AUTH_TOKEN or not Config.TWILIO_PHONE_NUMBER:
            error_message = "Missing Twilio credentials - cannot send SMS"
            logger.error(error_message)
            log_sms_event('credential_error', {
                'recipient': to_phone_number,
                'message_length': len(message)
            }, "Cannot send SMS: Missing Twilio credentials")
            return {
                'success': False,
                'error': error_message
            }
        
        # Initialize Twilio client
        client = Client(Config.TWILIO_ACCOUNT_SID, Config.TWILIO_AUTH_TOKEN)
        
        # Send the SMS message
        twilio_message = client.messages.create(
            body=message,
            from_=Config.TWILIO_PHONE_NUMBER,
            to=to_phone_number
        )
        
        logger.debug(f"Twilio API response: SID {twilio_message.sid}")
        
        # Log successful SMS
        log_sms_event('outgoing_success', {
            'message_id': twilio_message.sid,
            'recipient': to_phone_number
        }, f"Successfully sent SMS to {to_phone_number} (ID: {twilio_message.sid})")
        
        return {
            'success': True,
            'id': twilio_message.sid,
            'status': 'sent'
        }
        
    except Exception as e:
        error_message = f"Error sending SMS via Twilio: {str(e)}"
        logger.error(error_message, exc_info=True)
        
        # Log exception
        log_sms_event('exception', {
            'exception': str(e),
            'recipient': to_phone_number if 'to_phone_number' in locals() else 'unknown'
        }, f"Exception while sending SMS via Twilio: {str(e)[:100]}")
        
        return {
            'success': False,
            'error': str(e)
        }
