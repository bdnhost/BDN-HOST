import os
import logging
import requests
from urllib.parse import urlencode
from datetime import datetime

from config import Config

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
        # Ensure phone number is in the correct format
        if not phone_number.startswith('+'):
            # Add default country code if not present
            if not phone_number.startswith(Config.DEFAULT_COUNTRY_CODE):
                phone_number = Config.DEFAULT_COUNTRY_CODE + phone_number
                
        # Remove any + prefix as the API might not accept it
        phone_number = phone_number.replace('+', '')
        
        # Prepare API parameters
        params = {
            'user': Config.SMS4FREE_USERNAME,
            'password': Config.SMS4FREE_PASSWORD,
            'from': 'SMS Dashboard',  # Sender name
            'recipient': phone_number,
            'message': message
        }
        
        # Make the API request
        response = requests.post(
            Config.SMS4FREE_API_URL,
            data=urlencode(params),
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        logger.debug(f"SMS API response: {response.status_code} - {response.text}")
        
        # Check if the request was successful
        if response.status_code == 200:
            response_data = response.json()
            
            # Check for API-specific success indicators
            # Note: Adjust this based on the actual sms4free API response format
            if 'success' in response_data and response_data['success']:
                return {
                    'success': True,
                    'id': response_data.get('message_id', str(datetime.now().timestamp())),
                    'status': 'sent'
                }
        
        # If we reach here, something went wrong
        logger.error(f"Failed to send SMS: {response.text}")
        return {
            'success': False,
            'error': response.text
        }
        
    except Exception as e:
        logger.error(f"Error sending SMS: {str(e)}", exc_info=True)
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
        logger.debug(f"Parsing webhook data: {webhook_data}")
        
        # Note: This implementation is based on typical webhook structures
        # You may need to adjust this based on the actual sms4free webhook format
        
        if not webhook_data:
            return None
            
        # Extract relevant fields from the webhook
        # Adjust these based on actual sms4free.co.il webhook format
        parsed_data = {
            'id': webhook_data.get('message_id', str(datetime.now().timestamp())),
            'from': webhook_data.get('from') or webhook_data.get('sender'),
            'message': webhook_data.get('message') or webhook_data.get('text') or webhook_data.get('content'),
            'timestamp': webhook_data.get('timestamp', datetime.now().isoformat()),
            'to': webhook_data.get('to') or webhook_data.get('recipient'),
            'raw': webhook_data  # Store the complete raw data for reference
        }
        
        # Validate required fields
        if not parsed_data['from'] or not parsed_data['message']:
            logger.error(f"Missing required fields in webhook data: {webhook_data}")
            return None
            
        return parsed_data
        
    except Exception as e:
        logger.error(f"Error parsing webhook data: {str(e)}", exc_info=True)
        return None
