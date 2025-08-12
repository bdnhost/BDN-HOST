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
    from sqlalchemy import inspect
    
    try:
        # Clean the ticket ID format
        if ticket_id.startswith('SMS-'):
            numeric_id = ticket_id[4:]
        else:
            numeric_id = ticket_id
            ticket_id = f"SMS-{numeric_id}"
        
        thread = None
        # Check if Thread has ticket_id column
        has_ticket_id = 'ticket_id' in inspect(Thread).columns
        has_business_category = 'business_category' in inspect(Thread).columns
        has_summary = 'summary' in inspect(Thread).columns
        
        if has_ticket_id:
            # Search for threads with this ticket ID
            thread = db.session.query(Thread).filter_by(ticket_id=ticket_id).first()
        
        if not thread:
            # If not found by ticket_id or ticket_id column doesn't exist,
            # try looking for messages that contain this ticket ID
            message = db.session.query(Message).filter(Message.content.contains(ticket_id)).first()
            if message and message.thread_id:
                thread = db.session.query(Thread).get(message.thread_id)
            
        if not thread:
            # If no thread found by either method
            return None
                
        # Get all messages in this thread
        messages = db.session.query(Message).filter_by(
            thread_id=thread.id
        ).order_by(Message.sent_at).all()
        
        # Get business category from thread or messages
        business_category = 'general'
        if has_business_category and thread.business_category:
            business_category = thread.business_category
        else:
            # Try to get business category from the most recent message
            for msg in reversed(messages):
                if msg.business_category:
                    business_category = msg.business_category
                    break
        
        # Build ticket info structure based on available columns
        ticket_info = {
            'ticket_id': getattr(thread, 'ticket_id', ticket_id) if has_ticket_id else ticket_id,
            'thread_id': thread.id,
            'status': thread.status,
            'created_at': thread.created_at,
            'updated_at': thread.updated_at,
            'business_category': business_category,
            'message_count': len(messages),
            'last_message_at': messages[-1].sent_at if messages else None,
            'phone_number': messages[0].phone_number.number if messages and hasattr(messages[0], 'phone_number') and messages[0].phone_number else None,
            'summary': getattr(thread, 'summary', None) if has_summary else None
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
    message_count = ticket_info.get('message_count', 0)
    
    # Treat business categories consistently
    if business_category in ['real_estate', 'nadlan', 'realestate', 'נדלן']:
        business_category = 'real_estate'
    elif business_category in ['webdev', 'development', 'web', 'אתרים', 'פיתוח']:
        business_category = 'web_development'
    elif business_category in ['training', 'course', 'הדרכה', 'לימוד', 'קורס']:
        business_category = 'education'
    
    # Build appropriate response based on status
    if status == 'closed':
        return f"שלום, ראיתי שאתה מתייחס לפנייה מספר {ticket_id} שכבר נסגרה. פתחתי פנייה חדשה עבורך ואטפל בבקשתך בהקדם. תוכל להתייחס למספר הפנייה החדש בהמשך."
    elif status == 'resolved':
        return f"שלום, פנייתך מספר {ticket_id} סומנה בעבר כפתורה. האם יש משהו נוסף שאוכל לעזור לך בו? אשמח לסייע."
    else:  # open or in_progress
        # Customize by business category
        if business_category == 'real_estate':
            return f"שלום, פנייתך מספר {ticket_id} בנושא נדל\"ן נמצאת עדיין בטיפול. מומחה הנדל\"ן שלנו ייצור איתך קשר בהקדם. לשאלות נוספות: 0544995151 או באתר https://nadlan-bakfar.top"
        elif business_category == 'web_development':
            return f"שלום, פנייתך מספר {ticket_id} בנושא פיתוח אתרים רשומה במערכת וממתינה לטיפול. מפתח האתרים שלנו ייצור איתך קשר. לפרטים נוספים: 0544995151 או באתר https://bdnhost.net"
        elif business_category == 'education':
            if message_count > 5:  # הודעה מותאמת לשיחות ארוכות
                return f"שלום, אני רואה שהשיחה {ticket_id} בנושא הדרכות היא ארוכה. האם תרצה שנתקשר במקום? המומחה שלנו זמין עבורך. לפרטים: 0544995151 או באתר https://bdnhost.net/tech-training-html/"
            else:
                return f"שלום, פנייתך מספר {ticket_id} בנושא הדרכות נמצאת בטיפול. המדריך שלנו ייצור איתך קשר בהקדם. לפרטים: 0544995151 או באתר https://bdnhost.net/tech-training-html/"
        else:
            return f"שלום, פנייתך מספר {ticket_id} עדיין בטיפול במערכת שלנו. אנו נחזור אליך בהקדם האפשרי. לפרטים: 0544995151"
