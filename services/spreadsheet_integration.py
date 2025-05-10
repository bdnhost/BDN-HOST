"""
Spreadsheet Integration Service

This service provides functionality to receive messages from external sources
like Google Sheets through N8N workflow integration.
"""

import logging
from datetime import datetime
import pytz

from services.integration_service import receive_external_message
from config import Config

# Configure logging
logger = logging.getLogger(__name__)

# Configure timezone
TIMEZONE = pytz.timezone(Config.TIMEZONE)

def process_spreadsheet_message(sender, message, metadata=None):
    """
    Process a message received from a spreadsheet integration.
    
    Args:
        sender (str): The phone number of the sender
        message (str): The content of the message
        metadata (dict, optional): Additional metadata about the message
        
    Returns:
        dict: Result of the message processing
    """
    if metadata is None:
        metadata = {}
    
    # Get the current time in the correct timezone
    local_now = datetime.now(TIMEZONE)
    local_timestamp = local_now.isoformat()
    
    # Add timestamp to metadata
    metadata.update({
        'timestamp': local_timestamp,
        'timezone': str(TIMEZONE),
        'source_type': 'spreadsheet',
        'integration_type': 'n8n_spreadsheet'
    })
    
    logger.info(f"Processing spreadsheet message from {sender}: {message[:30]}...")
    
    # Process the message using the integration service
    result = receive_external_message(
        phone_number=sender,
        message_content=message,
        source="n8n_spreadsheet",
        metadata=metadata
    )
    
    return result