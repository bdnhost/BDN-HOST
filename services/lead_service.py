import json
import logging
from datetime import datetime

from app import db
from models import Lead, PhoneNumber, Message, LeadStatus, Customer, CustomerType

logger = logging.getLogger(__name__)


def process_incoming_message(message, phone_number):
    """
    Process an incoming message to extract lead information or update existing lead
    
    Args:
        message (Message): The incoming message object
        phone_number (PhoneNumber): The phone number object
        
    Returns:
        Lead: The created or updated lead object
    """
    # Check if a lead exists for this phone number
    lead = Lead.query.filter_by(phone_number_id=phone_number.id).first()
    
    if lead:
        # Update existing lead with any new information
        logger.info(f"Updating existing lead for {phone_number.number}")
        update_lead_from_message(lead, message)
    else:
        # Create a new lead
        logger.info(f"Creating new lead for {phone_number.number}")
        lead = create_lead_from_message(message, phone_number)
    
    return lead


def create_lead_from_message(message, phone_number):
    """
    Create a new lead from an incoming message
    
    Args:
        message (Message): The incoming message
        phone_number (PhoneNumber): The phone number object
        
    Returns:
        Lead: The newly created lead
    """
    # Extract name from phone number if available
    name = phone_number.name if phone_number.name else None
    
    # Create a new lead
    lead = Lead(
        phone_number_id=phone_number.id,
        name=name,
        business_category=message.business_category,  # Use the AI-detected business category
        status=LeadStatus.NEW,
        source="sms",
        notes=f"Created from SMS: {message.content[:100]}..." if len(message.content) > 100 else f"Created from SMS: {message.content}",
        created_at=datetime.utcnow(),
        interest_level=message.priority_level if message.priority_level else 3,  # Use AI-detected priority
        custom_fields=json.dumps({
            "initial_intent": message.intent,
            "initial_topics": message.topics,
            "language": message.language
        }) if (message.intent or message.topics or message.language) else None
    )
    
    db.session.add(lead)
    db.session.commit()
    
    logger.info(f"Created new lead #{lead.id} from message #{message.id}")
    return lead


def update_lead_from_message(lead, message):
    """
    Update an existing lead with information from a new message
    
    Args:
        lead (Lead): The existing lead
        message (Message): The new message
        
    Returns:
        Lead: The updated lead
    """
    # Update business category if not set and now available
    if not lead.business_category and message.business_category:
        lead.business_category = message.business_category
    
    # Update interest level based on priority if it's higher
    if message.priority_level and message.priority_level > lead.interest_level:
        lead.interest_level = message.priority_level
    
    # Update last contacted timestamp
    lead.updated_at = datetime.utcnow()
    
    # Add to notes
    if lead.notes:
        lead.notes += f"\n\n{datetime.utcnow().strftime('%Y-%m-%d %H:%M')} - New message: {message.content[:100]}..." if len(message.content) > 100 else f"\n\n{datetime.utcnow().strftime('%Y-%m-%d %H:%M')} - New message: {message.content}"
    else:
        lead.notes = f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M')} - Message: {message.content[:100]}..." if len(message.content) > 100 else f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M')} - Message: {message.content}"
    
    # Update custom fields with any new information
    custom_fields = json.loads(lead.custom_fields) if lead.custom_fields else {}
    
    if message.intent and message.intent not in custom_fields.get("intents", []):
        if "intents" not in custom_fields:
            custom_fields["intents"] = []
        custom_fields["intents"].append(message.intent)
    
    if message.topics and isinstance(message.topics, list):
        if "topics" not in custom_fields:
            custom_fields["topics"] = []
        for topic in message.topics:
            if topic not in custom_fields["topics"]:
                custom_fields["topics"].append(topic)
    
    lead.custom_fields = json.dumps(custom_fields)
    
    # Update status to CONTACTED if it was NEW
    if lead.status == LeadStatus.NEW:
        lead.status = LeadStatus.CONTACTED
    
    db.session.commit()
    logger.info(f"Updated lead #{lead.id} from message #{message.id}")
    return lead


def convert_lead_to_customer(lead_id, name=None, email=None, customer_type=CustomerType.INDIVIDUAL, company_name=None):
    """
    Convert a lead to a customer
    
    Args:
        lead_id (int): The lead ID to convert
        name (str, optional): Name for the customer
        email (str, optional): Email for the customer
        customer_type (CustomerType): Type of customer
        company_name (str, optional): Company name if applicable
        
    Returns:
        Customer: The newly created customer
    """
    lead = Lead.query.get(lead_id)
    if not lead:
        logger.error(f"Lead #{lead_id} not found for conversion")
        return None
    
    # Create a new customer from the lead
    customer = Customer(
        phone_number_id=lead.phone_number_id,
        name=name or lead.name or "New Customer",
        email=email or lead.email,
        business_category=lead.business_category,
        customer_type=customer_type,
        company_name=company_name,
        notes=lead.notes,
        created_at=datetime.utcnow(),
        last_contact=datetime.utcnow(),
        custom_fields=lead.custom_fields
    )
    
    db.session.add(customer)
    db.session.flush()  # Get ID without committing
    
    # Update the lead status and link to the customer
    lead.status = LeadStatus.CONVERTED
    lead.converted_to_customer_id = customer.id
    
    db.session.commit()
    logger.info(f"Converted lead #{lead_id} to customer #{customer.id}")
    return customer


def get_leads_by_business_category(category, limit=20):
    """
    Get leads filtered by business category
    
    Args:
        category (str): Business category to filter by
        limit (int): Maximum number of leads to return
        
    Returns:
        list: List of Lead objects
    """
    return Lead.query.filter_by(business_category=category).order_by(Lead.created_at.desc()).limit(limit).all()


def get_leads_by_status(status, limit=20):
    """
    Get leads filtered by status
    
    Args:
        status (LeadStatus): Status to filter by
        limit (int): Maximum number of leads to return
        
    Returns:
        list: List of Lead objects
    """
    return Lead.query.filter_by(status=status).order_by(Lead.created_at.desc()).limit(limit).all()


def get_leads_for_follow_up(limit=20):
    """
    Get leads that need follow-up
    
    Args:
        limit (int): Maximum number of leads to return
        
    Returns:
        list: List of Lead objects
    """
    today = datetime.utcnow().date()
    return Lead.query.filter(
        Lead.follow_up_date <= today,
        Lead.status.in_([LeadStatus.CONTACTED, LeadStatus.QUALIFIED])
    ).order_by(Lead.follow_up_date.asc()).limit(limit).all()


def get_customer_by_phone_number(phone_number):
    """
    Find a customer by their phone number
    
    Args:
        phone_number (str): The phone number to look for
        
    Returns:
        Customer: The customer object or None if not found
    """
    phone = PhoneNumber.query.filter_by(number=phone_number).first()
    if not phone:
        return None
    
    return Customer.query.filter_by(phone_number_id=phone.id).first()
