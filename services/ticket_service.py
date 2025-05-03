import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

# Regex pattern to match ticket IDs like "SMS-1234" or just "1234"
# This will match patterns with or without "SMS-" prefix and can handle spaces, dashes, etc.
TICKET_ID_PATTERN = r'\b(?:SMS[ -]*)?([0-9]{4,})\b'

def extract_ticket_ids(text):
    """
    Extract potential ticket IDs from message text
    
    Args:
        text (str): Message text to analyze
        
    Returns:
        list: List of extracted ticket IDs
    """
    if not text:
        return []
        
    # Find all matches of the pattern in the text
    matches = re.findall(TICKET_ID_PATTERN, text)
    
    # Format all the matches consistently
    formatted_ids = [f"SMS-{match}" for match in matches if match]
    
    if formatted_ids:
        logger.debug(f"Found {len(formatted_ids)} ticket IDs in message: {formatted_ids}")
    
    return formatted_ids

def get_ticket_info(ticket_id, db):
    """
    Get information about a ticket (SMS thread) from the database
    
    Args:
        ticket_id (str): The ticket ID to look up
        db: The database session
        
    Returns:
        dict: Information about the ticket or None if not found
    """
    from models import Message, Thread
    
    try:
        # Clean the ticket ID format
        if ticket_id.startswith('SMS-'):
            numeric_id = ticket_id[4:]
        else:
            numeric_id = ticket_id
            ticket_id = f"SMS-{numeric_id}"
        
        # Search for threads with this ticket ID
        thread = db.session.query(Thread).filter_by(ticket_id=ticket_id).first()
        
        if not thread:
            # If not found by ticket_id, try looking for messages that contain this ticket ID
            message = db.session.query(Message).filter(Message.content.contains(ticket_id)).first()
            if message and message.thread:
                thread = message.thread
            else:
                return None
                
        # Get all messages in this thread
        messages = db.session.query(Message).filter_by(
            thread_id=thread.id
        ).order_by(Message.sent_at).all()
        
        # Build ticket info structure
        ticket_info = {
            'ticket_id': thread.ticket_id,
            'thread_id': thread.id,
            'status': thread.status,
            'created_at': thread.created_at,
            'updated_at': thread.updated_at,
            'business_category': thread.business_category or 'general',
            'message_count': len(messages),
            'last_message_at': messages[-1].sent_at if messages else None,
            'phone_number': messages[0].phone_number.number if messages and messages[0].phone_number else None,
            'summary': thread.summary
        }
        
        return ticket_info
        
    except Exception as e:
        logger.error(f"Error getting ticket info for {ticket_id}: {str(e)}", exc_info=True)
        return None
        
def create_followup_response(ticket_info):
    """
    Create a response for a follow-up message referring to an existing ticket
    
    Args:
        ticket_info (dict): Information about the ticket
        
    Returns:
        str: Appropriate response text
    """
    if not ticket_info:
        return None
        
    # Get ticket status to customize response
    status = ticket_info.get('status', 'open')
    ticket_id = ticket_info.get('ticket_id')
    business_category = ticket_info.get('business_category', 'general')
    
    # Build appropriate response based on status
    if status == 'closed':
        return f"פנייתך מספר {ticket_id} סגורה. נפתחה פנייה חדשה, ונטפל בה בהקדם."
    elif status == 'resolved':
        return f"פנייתך מספר {ticket_id} טופלה וסומנה כפתורה. האם ברצונך לפתוח פנייה חדשה?"
    else:  # open or in_progress
        # Customize by business category
        if business_category == 'real_estate':
            return f"פנייתך מספר {ticket_id} בנושא נדל\"ן נמצאת בטיפול. נחזור אליך בהקדם. לפרטים: 054-4995151 או באתר nadlanbkfar.top"
        elif business_category == 'web_development':
            return f"פנייתך מספר {ticket_id} בנושא פיתוח אתרים עדיין בטיפול. נחזור אליך בהקדם. לפרטים: 054-4995151 או באתר bdnhost.net"
        elif business_category == 'education':
            return f"פנייתך מספר {ticket_id} בנושא הדרכות נמצאת בטיפול. נחזור אליך בהקדם. לפרטים: 054-4995151 או באתר yaaqovbaydani.top"
        else:
            return f"פנייתך מספר {ticket_id} עדיין בטיפול. אנו נחזור אליך בהקדם האפשרי. לפרטים: 054-4995151"
