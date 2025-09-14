import json
import logging
from datetime import datetime, timedelta, date
from sqlalchemy import or_, and_

from app import db
from config import Config
from models import (
    Campaign, CampaignMessage, CampaignRecipient, SentCampaignMessage,
    CampaignStatus, CampaignType, CampaignMessageType,
    Lead, Customer, PhoneNumber, Message, Template
)
from services.sms_service import send_sms

logger = logging.getLogger(__name__)


def safe_json_data(data):
    """
    Safely prepare data for JSON column storage (returns dict/list, not string)
    
    Args:
        data: Data to prepare for JSON column (dict, list, str, or None)
        
    Returns:
        dict/list/None: Data ready for db.JSON column
    """
    if data is None:
        return None
    
    # If it's already a dict or list, return as is
    if isinstance(data, (dict, list)):
        return data
    
    # If it's a string, try to parse it as JSON
    if isinstance(data, str):
        try:
            # Try to parse it as JSON
            return json.loads(data)
        except (json.JSONDecodeError, ValueError):
            # If it fails, wrap it in a dict
            return {"value": data}
    
    # For other types, wrap in a dict
    return {"value": data}


def create_campaign(name, campaign_type, template_id, sender_number=None, description=None):
    """
    Create a new campaign
    
    Args:
        name (str): Campaign name
        campaign_type (str): Campaign type (from CampaignType enum)
        template_id (int): ID of the template to use for initial message
        sender_number (str, optional): Number to send from, uses default if not specified
        description (str, optional): Campaign description
        
    Returns:
        Campaign: The created campaign
    """
    # Use default sender number if not provided
    if not sender_number:
        sender_number = Config.DEFAULT_SENDER_NUMBER
    
    campaign = Campaign(
        name=name,
        description=description,
        campaign_type=campaign_type,
        status=CampaignStatus.DRAFT,
        template_id=template_id,
        sender_number=sender_number,
        audience_filter=json.dumps({}),  # Empty filter by default
        tracking_data=json.dumps({
            "total_recipients": 0,
            "messages_sent": 0,
            "responses_received": 0,
            "open_rate": 0,
            "response_rate": 0
        })
    )
    
    db.session.add(campaign)
    db.session.commit()
    
    # Create initial campaign message
    initial_message = CampaignMessage(
        campaign_id=campaign.id,
        template_id=template_id,
        message_type=CampaignMessageType.INITIAL,
        sequence_order=0,
        delay_hours=0
    )
    
    db.session.add(initial_message)
    db.session.commit()
    
    logger.info(f"Created new campaign: {name} (ID: {campaign.id})")
    return campaign


def add_campaign_message(campaign_id, template_id, message_type, sequence_order, delay_hours=0, condition=None):
    """
    Add a new message to a campaign sequence
    
    Args:
        campaign_id (int): The campaign ID
        template_id (int): The template ID to use
        message_type (str): Type of message from CampaignMessageType enum
        sequence_order (int): Order in the sequence (0 is first)
        delay_hours (int, optional): Hours to wait after previous message
        condition (dict, optional): Conditions for sending this message
        
    Returns:
        CampaignMessage: The created message
    """
    message = CampaignMessage(
        campaign_id=campaign_id,
        template_id=template_id,
        message_type=message_type,
        sequence_order=sequence_order,
        delay_hours=delay_hours,
        condition=json.dumps(condition) if condition else None
    )
    
    db.session.add(message)
    db.session.commit()
    
    logger.info(f"Added message to campaign {campaign_id}: sequence {sequence_order}")
    return message


def add_recipients_by_filter(campaign_id, audience_filter):
    """
    Add recipients to a campaign based on filter criteria
    
    Args:
        campaign_id (int): The campaign ID
        audience_filter (dict): Filter criteria for selecting recipients
        
    Returns:
        int: Number of recipients added
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return 0
    
    # Save the filter criteria to the campaign
    campaign.audience_filter = json.dumps(audience_filter)
    
    # Extract filter criteria
    business_category = audience_filter.get('business_category')
    recipient_type = audience_filter.get('recipient_type', 'all')  # 'leads', 'customers', 'all'
    status = audience_filter.get('status')
    days_since_contact = audience_filter.get('days_since_contact')
    
    # Build the base queries
    leads_query = Lead.query
    customers_query = Customer.query
    
    # Apply filters
    if business_category:
        leads_query = leads_query.filter_by(business_category=business_category)
        customers_query = customers_query.filter_by(business_category=business_category)
    
    if status and recipient_type != 'customers':
        leads_query = leads_query.filter_by(status=status)
    
    if status and recipient_type != 'leads':
        customers_query = customers_query.filter_by(status=status)
    
    if days_since_contact:
        cutoff_date = datetime.utcnow() - timedelta(days=int(days_since_contact))
        if recipient_type != 'customers':
            leads_query = leads_query.filter(Lead.updated_at >= cutoff_date)
        if recipient_type != 'leads':
            customers_query = customers_query.filter(Customer.last_contact >= cutoff_date)
    
    # Execute queries based on recipient type
    leads = []
    customers = []
    
    if recipient_type in ['leads', 'all']:
        leads = leads_query.all()
        
    if recipient_type in ['customers', 'all']:
        customers = customers_query.all()
    
    # Add recipients to campaign
    recipients_added = 0
    
    # Add leads as recipients
    for lead in leads:
        existing = CampaignRecipient.query.filter_by(
            campaign_id=campaign_id,
            phone_number_id=lead.phone_number_id
        ).first()
        
        if not existing:
            recipient = CampaignRecipient(
                campaign_id=campaign_id,
                phone_number_id=lead.phone_number_id,
                lead_id=lead.id,
                customer_id=None,
                status='pending',
                current_sequence=0
            )
            db.session.add(recipient)
            recipients_added += 1
    
    # Add customers as recipients
    for customer in customers:
        existing = CampaignRecipient.query.filter_by(
            campaign_id=campaign_id,
            phone_number_id=customer.phone_number_id
        ).first()
        
        if not existing:
            recipient = CampaignRecipient(
                campaign_id=campaign_id,
                phone_number_id=customer.phone_number_id,
                lead_id=None,
                customer_id=customer.id,
                status='pending',
                current_sequence=0
            )
            db.session.add(recipient)
            recipients_added += 1
    
    # Update campaign tracking data
    if isinstance(campaign.tracking_data, str):
        tracking_data = json.loads(campaign.tracking_data)
    elif isinstance(campaign.tracking_data, dict):
        tracking_data = campaign.tracking_data
    else:
        tracking_data = {}
    
    tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + recipients_added
    campaign.tracking_data = tracking_data
    
    db.session.commit()
    logger.info(f"Added {recipients_added} recipients to campaign {campaign_id}")
    return recipients_added


def add_individual_recipients(campaign_id, phone_numbers, custom_fields=None):
    """
    Add specific individual recipients to a campaign
    
    Args:
        campaign_id (int): The campaign ID
        phone_numbers (list): List of phone numbers to add
        custom_fields (dict, optional): Custom fields for personalization by phone number
        
    Returns:
        int: Number of recipients added
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return 0
    
    recipients_added = 0
    
    for number in phone_numbers:
        # Find or create the phone number
        phone = PhoneNumber.query.filter_by(number=number).first()
        if not phone:
            phone = PhoneNumber(
                number=number,
                country_code=Config.DEFAULT_COUNTRY_CODE
            )
            db.session.add(phone)
            db.session.flush()
        
        # Check if recipient already exists for this campaign
        existing = CampaignRecipient.query.filter_by(
            campaign_id=campaign_id,
            phone_number_id=phone.id
        ).first()
        
        if not existing:
            # Find lead or customer
            lead = Lead.query.filter_by(phone_number_id=phone.id).first()
            customer = Customer.query.filter_by(phone_number_id=phone.id).first()
            
            recipient = CampaignRecipient(
                campaign_id=campaign_id,
                phone_number_id=phone.id,
                lead_id=lead.id if lead else None,
                customer_id=customer.id if customer else None,
                status='pending',
                current_sequence=0,
                custom_fields=safe_json_data(custom_fields.get(number, {})) if custom_fields and isinstance(custom_fields, dict) else safe_json_data({})
            )
            db.session.add(recipient)
            recipients_added += 1
    
    # Update campaign tracking data
    if isinstance(campaign.tracking_data, str):
        tracking_data = json.loads(campaign.tracking_data)
    elif isinstance(campaign.tracking_data, dict):
        tracking_data = campaign.tracking_data
    else:
        tracking_data = {}
    
    tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + recipients_added
    campaign.tracking_data = tracking_data
    
    db.session.commit()
    logger.info(f"Added {recipients_added} individual recipients to campaign {campaign_id}")
    return recipients_added


def schedule_campaign(campaign_id, start_date, end_date=None):
    """
    Schedule a campaign for sending
    
    Args:
        campaign_id (int): The campaign ID
        start_date (datetime): When to start sending
        end_date (datetime, optional): When to stop sending (if applicable)
        
    Returns:
        Campaign: The updated campaign
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return None
    
    campaign.status = CampaignStatus.SCHEDULED
    campaign.scheduled_start = start_date
    campaign.scheduled_end = end_date
    
    db.session.commit()
    logger.info(f"Scheduled campaign {campaign_id} to start on {start_date}")
    return campaign


def activate_campaign(campaign_id):
    """
    Activate a scheduled campaign immediately
    
    Args:
        campaign_id (int): The campaign ID
        
    Returns:
        Campaign: The updated campaign
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return None
    
    campaign.status = CampaignStatus.ACTIVE
    campaign.scheduled_start = datetime.utcnow()
    
    db.session.commit()
    logger.info(f"Activated campaign {campaign_id}")
    return campaign


def pause_campaign(campaign_id):
    """
    Pause an active campaign
    
    Args:
        campaign_id (int): The campaign ID
        
    Returns:
        Campaign: The updated campaign
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return None
    
    campaign.status = CampaignStatus.PAUSED
    
    db.session.commit()
    logger.info(f"Paused campaign {campaign_id}")
    return campaign


def complete_campaign(campaign_id):
    """
    Mark a campaign as completed
    
    Args:
        campaign_id (int): The campaign ID
        
    Returns:
        Campaign: The updated campaign
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return None
    
    campaign.status = CampaignStatus.COMPLETED
    
    db.session.commit()
    logger.info(f"Completed campaign {campaign_id}")
    return campaign


def process_campaigns():
    """
    Process all active campaigns and send due messages
    
    This function should be called regularly by a scheduler
    
    Returns:
        int: Number of messages sent
    """
    now = datetime.utcnow()
    
    # Get all active campaigns
    active_campaigns = Campaign.query.filter_by(status=CampaignStatus.ACTIVE).all()
    
    # Get scheduled campaigns that should now be active
    scheduled_campaigns = Campaign.query.filter(
        Campaign.status == CampaignStatus.SCHEDULED,
        Campaign.scheduled_start <= now
    ).all()
    
    # Activate scheduled campaigns
    for campaign in scheduled_campaigns:
        campaign.status = CampaignStatus.ACTIVE
        logger.info(f"Activating scheduled campaign {campaign.id}")
    
    db.session.commit()
    
    # Add newly activated campaigns to processing list
    active_campaigns.extend(scheduled_campaigns)

def add_individual_leads_to_campaign(campaign_id, lead_ids):
    """Add specific leads to campaign by their IDs"""
    try:
        campaign = Campaign.query.get(campaign_id)
        if not campaign:
            return 0
        
        added_count = 0
        
        for lead_id in lead_ids:
            lead = Lead.query.get(lead_id)
            if not lead or not lead.phone_number_id:
                continue
            
            # Check if lead is already in campaign
            existing = CampaignRecipient.query.filter_by(
                campaign_id=campaign_id,
                phone_number_id=lead.phone_number_id
            ).first()
            
            if not existing:
                recipient = CampaignRecipient(
                    campaign_id=campaign_id,
                    phone_number_id=lead.phone_number_id,
                    recipient_type='lead',
                    lead_id=lead.id
                )
                db.session.add(recipient)
                added_count += 1
        
        db.session.commit()
        return added_count
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding individual leads to campaign {campaign_id}: {str(e)}")
        return 0

def add_individual_customers_to_campaign(campaign_id, customer_ids):
    """Add specific customers to campaign by their IDs"""
    try:
        campaign = Campaign.query.get(campaign_id)
        if not campaign:
            return 0
        
        added_count = 0
        
        for customer_id in customer_ids:
            customer = Customer.query.get(customer_id)
            if not customer or not customer.phone_number_id:
                continue
            
            # Check if customer is already in campaign
            existing = CampaignRecipient.query.filter_by(
                campaign_id=campaign_id,
                phone_number_id=customer.phone_number_id
            ).first()
            
            if not existing:
                recipient = CampaignRecipient(
                    campaign_id=campaign_id,
                    phone_number_id=customer.phone_number_id,
                    recipient_type='customer',
                    customer_id=customer.id
                )
                db.session.add(recipient)
                added_count += 1
        
        db.session.commit()
        return added_count
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding individual customers to campaign {campaign_id}: {str(e)}")
        return 0
    
    messages_sent = 0
    
    # Process each active campaign
    for campaign in active_campaigns:
        # Skip campaigns that have ended
        if campaign.scheduled_end and campaign.scheduled_end < now:
            campaign.status = CampaignStatus.COMPLETED
            logger.info(f"Campaign {campaign.id} has reached end date, marking as completed")
            continue
        
        # Get recipients that need messages sent
        # Using or_ imported at the top of the file
        recipients = CampaignRecipient.query.filter(
            CampaignRecipient.campaign_id == campaign.id,
            CampaignRecipient.status.in_(['pending', 'active', 'responded']),
            or_(CampaignRecipient.next_message_scheduled <= now, 
                CampaignRecipient.next_message_scheduled == None)
        ).all()
        
        for recipient in recipients:
            logger.info(f"Processing recipient {recipient.id} (phone_id: {recipient.phone_number_id}, status: {recipient.status})")
            
            # Find the appropriate message in the sequence
            campaign_message = CampaignMessage.query.filter_by(
                campaign_id=campaign.id,
                sequence_order=recipient.current_sequence
            ).first()
            
            if not campaign_message:
                # No more messages in sequence, mark as completed
                recipient.status = 'completed'
                continue
            
            # Get recipient's phone number
            phone = PhoneNumber.query.get(recipient.phone_number_id)
            if not phone:
                logger.error(f"Phone number not found for recipient {recipient.id}")
                continue
            
            # Get the template
            template = Template.query.get(campaign_message.template_id)
            if not template:
                logger.error(f"Template not found for campaign message {campaign_message.id}")
                continue
            
            # Prepare context for template rendering
            context = {}
            
            # Add recipient's custom fields to context
            if recipient.custom_fields:
                try:
                    # Handle both dict and string custom fields
                    if isinstance(recipient.custom_fields, dict):
                        context.update(recipient.custom_fields)
                    elif isinstance(recipient.custom_fields, str):
                        context.update(json.loads(recipient.custom_fields))
                    else:
                        logger.warning(f"Unexpected custom_fields type for recipient {recipient.id}: {type(recipient.custom_fields)}")
                except Exception as e:
                    logger.error(f"Invalid custom fields for recipient {recipient.id}: {str(e)}")
            
            # Add lead or customer data to context
            if recipient.lead_id:
                lead = Lead.query.get(recipient.lead_id)
                if lead:
                    context['name'] = lead.name or 'לקוח יקר'
                    context['שם'] = lead.name or 'לקוח יקר'
                    context['lead_name'] = lead.name or 'לקוח יקר'
                    context['business_name'] = 'BDNHOST'
                    context['subject'] = 'שירותי פיתוח'
                    context['ticket_id'] = f'TK{recipient.id}'
                    # Add business category specific variables
                    if lead.business_category == CampaignType.REAL_ESTATE:
                        context['property_type'] = 'apartment'  # Default value, should be replaced with actual data
                    elif lead.business_category == CampaignType.WEB_DEVELOPMENT:
                        context['website_type'] = 'business site'  # Default value
                    elif lead.business_category == CampaignType.EDUCATION:
                        context['course_type'] = 'training'  # Default value
            
            if recipient.customer_id:
                customer = Customer.query.get(recipient.customer_id)
                if customer:
                    context['name'] = customer.name or 'לקוח יקר'
                    context['שם'] = customer.name or 'לקוח יקר'
                    context['customer_name'] = customer.name or 'לקוח יקר'
                    context['company'] = customer.company_name or 'החברה'
                    context['business_name'] = 'BDNHOST'
                    context['subject'] = 'שירותי פיתוח'
                    context['ticket_id'] = f'TK{recipient.id}'
            
            # Render the template
            message_content = template.render(context)
            
            # Send the message
            message_result = send_sms(
                phone.number,
                message_content
            )
            
            if message_result and message_result.get('success'):
                # Record the sent message
                sent_record = SentCampaignMessage(
                    campaign_id=campaign.id,
                    campaign_message_id=campaign_message.id,
                    recipient_id=recipient.id,
                    message_id=None,  # Don't link to message table
                    status='sent',
                    tracking_id=message_result.get('id'),  # Store SMS ID as tracking_id
                    sent_at=datetime.utcnow(),
                    delivery_attempts=1,
                    rendered_content=message_content
                )
                db.session.add(sent_record)
                
                # Update recipient status
                recipient.status = 'active'
                recipient.last_message_sent = now
                recipient.current_sequence += 1
                
                # Schedule next message if there is one
                next_message = CampaignMessage.query.filter_by(
                    campaign_id=campaign.id,
                    sequence_order=recipient.current_sequence
                ).first()
                
                if next_message:
                    recipient.next_message_scheduled = now + timedelta(hours=next_message.delay_hours)
                else:
                    recipient.status = 'completed'
                
                # Update campaign tracking data
                tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data
                tracking_data['messages_sent'] += 1
                campaign.tracking_data = json.dumps(tracking_data)
                
                messages_sent += 1
                logger.info(f"Sent campaign message to {phone.number} for campaign {campaign.id}")
                
                # 🤖 SWARM: Publish campaign_message_sent event
                try:
                    from services.swarm_event_publisher import swarm_event_publisher
                    swarm_event_publisher.publish_campaign_message_sent(
                        campaign_id=campaign.id,
                        campaign_data={
                            "campaign_name": campaign.name,
                            "campaign_type": campaign.type.value if hasattr(campaign.type, 'value') else str(campaign.type),
                            "recipient_phone": phone.number,
                            "message_content": message_content[:100] + "..." if len(message_content) > 100 else message_content,
                            "sequence_order": campaign_message.sequence_order,
                            "business_category": campaign.business_category if hasattr(campaign, 'business_category') else "general"
                        }
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish swarm event for campaign message: {str(e)}")
    
    db.session.commit()
    return messages_sent


def get_campaign_stats(campaign_id):
    """
    Get statistics for a campaign
    
    Args:
        campaign_id (int): The campaign ID
        
    Returns:
        dict: Campaign statistics
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        logger.error(f"Campaign {campaign_id} not found")
        return None
    
    # Get tracking data
    stats = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if campaign.tracking_data else {}
    
    # Count recipients by status
    recipients = CampaignRecipient.query.filter_by(campaign_id=campaign_id).all()
    recipient_stats = {
        'total': len(recipients),
        'pending': sum(1 for r in recipients if r.status == 'pending'),
        'active': sum(1 for r in recipients if r.status == 'active'),
        'completed': sum(1 for r in recipients if r.status == 'completed'),
        'opted_out': sum(1 for r in recipients if r.status == 'opted_out')
    }
    
    stats.update(recipient_stats)
    
    # Count sent messages
    sent_messages = SentCampaignMessage.query.filter_by(campaign_id=campaign_id).all()
    message_stats = {
        'messages_sent': len(sent_messages),
        'delivered': sum(1 for m in sent_messages if m.status == 'delivered'),
        'failed': sum(1 for m in sent_messages if m.status == 'failed'),
        'responses': sum(1 for m in sent_messages if m.response_received)
    }
    
    stats.update(message_stats)
    
    # Calculate rates
    if stats['messages_sent'] > 0:
        stats['delivery_rate'] = round((stats['delivered'] / stats['messages_sent']) * 100, 2)
        stats['response_rate'] = round((stats['responses'] / stats['messages_sent']) * 100, 2)
    else:
        stats['delivery_rate'] = 0
        stats['response_rate'] = 0
    
    return stats


def add_filtered_recipients_to_campaign(campaign_id, recipient_type='leads', business_categories=None, statuses=None, interest_min=None, interest_max=None, tags=None, max_recipients=None):
    """
    Add recipients to a campaign based on filters
    
    Args:
        campaign_id (int): The campaign ID
        recipient_type (str): Type of recipients - 'leads', 'customers', or 'all'
        business_categories (list): Optional list of business categories to filter by
        statuses (list): Optional list of statuses to filter by
        interest_min (int): Optional minimum interest level
        interest_max (int): Optional maximum interest level
        tags (list): Optional list of tags to filter by
        max_recipients (int): Optional maximum number of recipients to add
        
    Returns:
        int: Number of recipients added
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        raise ValueError(f"Campaign {campaign_id} not found")
    
    # Start with base query for leads and/or customers
    lead_query = Lead.query
    customer_query = Customer.query
    
    # Apply business category filter if provided
    if business_categories:
        if recipient_type in ['leads', 'all']:
            lead_query = lead_query.filter(Lead.business_category.in_(business_categories))
        if recipient_type in ['customers', 'all']:
            customer_query = customer_query.filter(Customer.business_category.in_(business_categories))
    
    # Apply status filter if provided
    if statuses:
        if recipient_type in ['leads', 'all']:
            lead_query = lead_query.filter(Lead.status.in_(statuses))
        if recipient_type in ['customers', 'all']:
            customer_query = customer_query.filter(Customer.status.in_(statuses))
    
    # Apply interest level filter if provided
    if interest_min is not None and interest_min != '':
        if recipient_type in ['leads', 'all']:
            lead_query = lead_query.filter(Lead.interest_level >= interest_min)
    
    if interest_max is not None and interest_max != '':
        if recipient_type in ['leads', 'all']:
            lead_query = lead_query.filter(Lead.interest_level <= interest_max)
    
    # Get existing recipient phone numbers to avoid duplicates
    existing_recipients = CampaignRecipient.query.filter_by(campaign_id=campaign_id).all()
    existing_phone_ids = [r.phone_number_id for r in existing_recipients]
    
    added_count = 0
    leads = []
    customers = []
    
    # Get filtered leads if needed
    if recipient_type in ['leads', 'all']:
        leads = lead_query.all()
    
    # Get filtered customers if needed
    if recipient_type in ['customers', 'all']:
        customers = customer_query.all()
    
    # Apply maximum recipients if specified
    all_recipients = leads + customers
    if max_recipients:
        all_recipients = all_recipients[:max_recipients]
    
    # Add recipients to campaign
    for entity in all_recipients:
        # Skip if phone number is already in the campaign
        if entity.phone_number_id in existing_phone_ids:
            continue
        
        # Create a new recipient
        recipient = CampaignRecipient(
            campaign_id=campaign_id,
            phone_number_id=entity.phone_number_id,
            status='pending',
            current_sequence=0
        )
        
        # Set lead or customer ID based on entity type
        if isinstance(entity, Lead):
            recipient.lead_id = entity.id
            # Add custom fields for template rendering
            custom_fields = {
                'name': entity.name,
                'lead_name': entity.name,
                'business_category': entity.business_category
            }
            recipient.custom_fields = safe_json_data(custom_fields)
        elif isinstance(entity, Customer):
            recipient.customer_id = entity.id
            # Add custom fields for template rendering
            custom_fields = {
                'name': entity.name,
                'customer_name': entity.name,
                'company': entity.company_name,
                'business_category': entity.business_category
            }
            recipient.custom_fields = safe_json_data(custom_fields)
        
        db.session.add(recipient)
        added_count += 1
    
    # Update campaign tracking data
    tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if campaign.tracking_data else {}
    tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + added_count
    campaign.tracking_data = json.dumps(tracking_data)
    
    db.session.commit()
    logger.info(f"Added {added_count} recipients to campaign {campaign_id}")
    return added_count


def add_individual_leads_to_campaign(campaign_id, lead_ids):
    """
    Add specific leads to a campaign by their IDs
    
    Args:
        campaign_id (int): The campaign ID
        lead_ids (list): List of lead IDs to add
        
    Returns:
        int: Number of recipients added
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        raise ValueError(f"Campaign {campaign_id} not found")
    
    # Get existing recipient phone numbers to avoid duplicates
    existing_recipients = CampaignRecipient.query.filter_by(campaign_id=campaign_id).all()
    existing_phone_ids = [r.phone_number_id for r in existing_recipients]
    
    # OPTIMIZED: Get all leads in one query instead of loop
    leads = db.session.query(Lead).filter(
        Lead.id.in_(lead_ids),
        Lead.phone_number_id.isnot(None)
    ).all()
    
    # Create recipients list for bulk insert
    new_recipients = []
    added_count = 0
    
    for lead in leads:
        # Skip if this phone is already a recipient
        if lead.phone_number_id in existing_phone_ids:
            continue
        
        # Create a new recipient
        recipient = CampaignRecipient(
            campaign_id=campaign_id,
            phone_number_id=lead.phone_number_id,
            lead_id=lead.id,
            status='pending',
            current_sequence=0
        )
        
        # Add custom fields for template rendering
        custom_fields = {
            'name': lead.name,
            'lead_name': lead.name,
            'business_category': lead.business_category
        }
        recipient.custom_fields = safe_json_data(custom_fields)
        
        new_recipients.append(recipient)
        existing_phone_ids.append(lead.phone_number_id)  # Add to list to prevent duplicates within this batch
        added_count += 1
    
    # Bulk insert all recipients at once
    if new_recipients:
        db.session.bulk_save_objects(new_recipients)
    
    # Update campaign tracking data
    tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if campaign.tracking_data else {}
    tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + added_count
    campaign.tracking_data = json.dumps(tracking_data)
    
    db.session.commit()
    logger.info(f"Added {added_count} individual leads to campaign {campaign_id}")
    return added_count


def add_individual_customers_to_campaign(campaign_id, customer_ids):
    """
    Add specific customers to a campaign by their IDs
    
    Args:
        campaign_id (int): The campaign ID
        customer_ids (list): List of customer IDs to add
        
    Returns:
        int: Number of recipients added
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        raise ValueError(f"Campaign {campaign_id} not found")
    
    # Get existing recipient phone numbers to avoid duplicates
    existing_recipients = CampaignRecipient.query.filter_by(campaign_id=campaign_id).all()
    existing_phone_ids = [r.phone_number_id for r in existing_recipients]
    
    added_count = 0
    
    for customer_id in customer_ids:
        customer = Customer.query.get(customer_id)
        if not customer or not customer.phone_number_id:
            continue
        
        # Skip if this phone is already a recipient
        if customer.phone_number_id in existing_phone_ids:
            continue
        
        # Create a new recipient
        recipient = CampaignRecipient(
            campaign_id=campaign_id,
            phone_number_id=customer.phone_number_id,
            customer_id=customer.id,
            status='pending',
            current_sequence=0
        )
        
        # Add custom fields for template rendering
        custom_fields = {
            'name': customer.name,
            'customer_name': customer.name,
            'company': customer.company_name,
            'business_category': customer.business_category
        }
        recipient.custom_fields = safe_json_data(custom_fields)
        
        db.session.add(recipient)
        added_count += 1
    
    # Update campaign tracking data
    tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if campaign.tracking_data else {}
    tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + added_count
    campaign.tracking_data = json.dumps(tracking_data)
    
    db.session.commit()
    logger.info(f"Added {added_count} individual customers to campaign {campaign_id}")
    return added_count


def add_manual_recipients_to_campaign(campaign_id, phone_numbers, custom_fields=None):
    """
    Add recipients to a campaign by manually entering phone numbers
    
    Args:
        campaign_id (int): The campaign ID
        phone_numbers (list): List of phone numbers to add as recipients
        custom_fields (dict): Optional custom fields for template rendering
        
    Returns:
        int: Number of recipients added
    """
    campaign = Campaign.query.get(campaign_id)
    if not campaign:
        raise ValueError(f"Campaign {campaign_id} not found")
    
    # Get existing recipient phone numbers to avoid duplicates
    existing_recipients = CampaignRecipient.query.filter_by(campaign_id=campaign_id).all()
    existing_phone_ids = [r.phone_number_id for r in existing_recipients]
    
    added_count = 0
    
    for phone_number in phone_numbers:
        # Normalize the phone number
        phone_number = phone_number.strip()
        
        # Skip empty numbers
        if not phone_number:
            continue
        
        # Find or create phone number record
        phone_record = PhoneNumber.query.filter_by(number=phone_number).first()
        if not phone_record:
            # Create new phone record
            phone_record = PhoneNumber(
                number=phone_number,
                provider='manual',
                is_verified=True,
                created_at=datetime.utcnow()
            )
            db.session.add(phone_record)
            db.session.flush()  # Get the ID of the newly created record
        
        # Skip if this phone is already a recipient
        if phone_record.id in existing_phone_ids:
            continue
        
        # Try to find a lead or customer for this phone number
        lead = Lead.query.filter_by(phone_number_id=phone_record.id).first()
        customer = Customer.query.filter_by(phone_number_id=phone_record.id).first()
        
        # Create a new recipient
        recipient = CampaignRecipient(
            campaign_id=campaign_id,
            phone_number_id=phone_record.id,
            status='pending',
            current_sequence=0
        )
        
        # Set entity references
        if lead:
            recipient.lead_id = lead.id
        if customer:
            recipient.customer_id = customer.id
        
        # Apply custom fields
        if custom_fields:
            # Use safe_json_data to handle both string and dict inputs
            recipient.custom_fields = safe_json_data(custom_fields)
        elif lead or customer:
            # Default custom fields from lead or customer
            cf = {}
            if lead:
                cf['name'] = lead.name
                cf['lead_name'] = lead.name
                cf['business_category'] = lead.business_category
            if customer:
                cf['name'] = customer.name
                cf['customer_name'] = customer.name
                cf['company'] = customer.company_name
                cf['business_category'] = customer.business_category
            recipient.custom_fields = safe_json_data(cf)
        
        db.session.add(recipient)
        added_count += 1
    
    # Update campaign tracking data
    tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if campaign.tracking_data else {}
    tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + added_count
    campaign.tracking_data = json.dumps(tracking_data)
    
    db.session.commit()
    logger.info(f"Added {added_count} manual recipients to campaign {campaign_id}")
    return added_count


def run_campaign_batch(campaign, batch_size=None):
    """
    Run a batch of campaign messages immediately
    
    Args:
        campaign: Campaign object to run
        batch_size: Optional override for batch size
        
    Returns:
        dict: Results of the batch run
    """
    if not campaign:
        return {"success": False, "error": "Campaign not found"}
    
    if campaign.status not in ['active', 'scheduled']:
        logger.warning(f"Cannot run campaign {campaign.id} with status {campaign.status}")
        return {"success": False, "error": f"Campaign status must be active or scheduled, not {campaign.status}"}
    
    # Get the batch size (either from parameter or campaign settings)
    max_recipients = batch_size or campaign.max_recipients_per_batch or 25
    
    # Get pending recipients
    recipients = CampaignRecipient.query.filter_by(
        campaign_id=campaign.id,
        status='pending'
    ).limit(max_recipients).all()
    
    if not recipients:
        logger.info(f"No pending recipients found for campaign {campaign.id}")
        return {"success": True, "sent": 0, "message": "No pending recipients"}
    
    # Get the initial message for the campaign
    initial_message = CampaignMessage.query.filter_by(
        campaign_id=campaign.id, 
        sequence_order=0
    ).first()
    
    if not initial_message:
        logger.error(f"No initial message found for campaign {campaign.id}")
        return {"success": False, "error": "No initial message found for campaign"}
    
    sent_count = 0
    error_count = 0
    
    # Initialize tracking data if missing
    if not campaign.tracking_data:
        campaign.initialize_tracking_data()
    
    try:
        # Parse the tracking data
        tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if isinstance(campaign.tracking_data, str) else campaign.tracking_data
    except (json.JSONDecodeError, TypeError):
        tracking_data = {
            "messages_sent": 0,
            "delivered": 0,
            "failed": 0
        }
    
    try:
        # Send messages to each recipient
        for recipient in recipients:
            if not recipient.phone_number:
                logger.warning(f"Recipient {recipient.id} has no phone number")
                continue
            
            # Render the message with recipient context
            try:
                message_text = initial_message.render_for_recipient(recipient)
            except Exception as e:
                logger.error(f"Error rendering message for recipient {recipient.id}: {str(e)}")
                error_count += 1
                continue
            
            # Send the SMS
            try:
                result = send_sms(
                    recipient.phone_number.number,
                    message_text,
                    campaign.sender_number
                )
                
                is_success = result and result.get('status') == 'success'
                message_id = result.get('message_id', 'unknown')
                
                # Create a record of the sent message
                sent_message = SentCampaignMessage(
                    campaign_id=campaign.id,
                    campaign_message_id=initial_message.id,
                    sequence_order=0,
                    recipient_id=recipient.id,
                    sent_at=datetime.utcnow(),
                    status='delivered' if is_success else 'failed',
                    tracking_id=message_id,
                    rendered_content=message_text
                )
                db.session.add(sent_message)
                
                # Update recipient status
                recipient.status = 'active'
                recipient.current_sequence = 1
                recipient.last_message_sent = datetime.utcnow()
                recipient.total_messages_sent = (recipient.total_messages_sent or 0) + 1
                recipient.last_activity = datetime.utcnow()
                
                # Update tracking counts
                tracking_data["messages_sent"] = tracking_data.get("messages_sent", 0) + 1
                if is_success:
                    tracking_data["delivered"] = tracking_data.get("delivered", 0) + 1
                    sent_count += 1
                else:
                    tracking_data["failed"] = tracking_data.get("failed", 0) + 1
                    error_count += 1
                
            except Exception as e:
                logger.error(f"Error sending SMS to {recipient.phone_number.number}: {str(e)}")
                error_count += 1
                continue
        
        # Update campaign tracking data with current values
        tracking_data.update({
            "messages_sent": sent_count + error_count,
            "delivered": sent_count,
            "failed": error_count,
            "responses_received": tracking_data.get("responses_received", 0)
        })
        
        # Add response rate calculation if we have messages sent
        messages_sent = tracking_data.get("messages_sent", 0)
        if messages_sent > 0:
            responses_received = tracking_data.get("responses_received", 0)
            tracking_data["response_rate"] = int(round((responses_received / messages_sent) * 100))
        
        campaign.tracking_data = tracking_data
        db.session.commit()
        
        # Log update for debugging
        logger.info(f"Updated campaign tracking data: {tracking_data}")
        
        # Also count existing sent messages and responses for this campaign
        # to make sure the campaign view page shows accurate counts
        try:
            all_sent = SentCampaignMessage.query.filter_by(campaign_id=campaign.id).all()
            all_responses = [m for m in all_sent if m.response_received]
            
            logger.info(f"Campaign {campaign.id} now has {len(all_sent)} sent messages and {len(all_responses)} responses")
        except Exception as e:
            logger.warning(f"Could not count sent messages and responses: {str(e)}")
            
        db.session.commit()
        
        return {
            "success": True,
            "sent": sent_count,
            "errors": error_count,
            "total": len(recipients)
        }
        
    except Exception as e:
        logger.error(f"Error running campaign batch: {str(e)}", exc_info=True)
        db.session.rollback()
        return {"success": False, "error": str(e)}


def handle_campaign_response(message):
    """
    Process a response to a campaign message
    
    Args:
        message (Message): The incoming message
        
    Returns:
        bool: Whether this was a campaign response
    """
    # Find the phone number
    phone = PhoneNumber.query.get(message.sender_id)
    if not phone:
        return False
    
    # Find active campaign recipients for this phone number
    recipients = CampaignRecipient.query.filter_by(
        phone_number_id=phone.id
    ).all()  # Check all recipients, not just active ones
    
    if not recipients:
        return False
    
    # Find the most recent campaign message sent to this recipient
    was_campaign_response = False
    
    for recipient in recipients:
        # Query all sent messages for this recipient (not just the latest one)
        sent_messages = SentCampaignMessage.query.filter_by(
            recipient_id=recipient.id
        ).order_by(SentCampaignMessage.sent_at.desc()).all()
        
        # Check each sent message to see if this could be a response to it
        for sent_message in sent_messages:
            # Skip messages that already have responses
            if sent_message.response_received:
                continue
                
            # Mark this as a response to the campaign message
            sent_message.response_received = True
            sent_message.response_message_id = message.id
            # Update response received time
            delta = datetime.utcnow() - sent_message.sent_at
            sent_message.response_time = int(delta.total_seconds())
            
            # Set business category on the message based on campaign type
            if not message.business_category or message.business_category == 'general':
                campaign = Campaign.query.get(recipient.campaign_id)
                if campaign and campaign.campaign_type:
                    message.business_category = campaign.campaign_type
            
            # Update campaign tracking data
            campaign = Campaign.query.get(recipient.campaign_id)
            if campaign:
                try:
                    if isinstance(campaign.tracking_data, str):
                        tracking_data = json.loads(campaign.tracking_data)
                    elif isinstance(campaign.tracking_data, dict):
                        tracking_data = campaign.tracking_data
                    else:
                        tracking_data = {}
                    
                    tracking_data['responses_received'] = tracking_data.get('responses_received', 0) + 1
                    
                    # Calculate response rate
                    messages_sent = tracking_data.get('messages_sent', 0) 
                    if messages_sent > 0:
                        tracking_data['response_rate'] = int(round((tracking_data.get('responses_received', 0) / messages_sent) * 100))
                    
                    campaign.tracking_data = tracking_data
                    
                    # Also update the recipient status to indicate engagement
                    recipient.last_activity = datetime.utcnow()
                    recipient.status = 'responded'  # Add a new status to track responses
                    
                except Exception as e:
                    logger.error(f"Error updating campaign tracking data: {str(e)}", exc_info=True)
            
            was_campaign_response = True
            logger.info(f"Received response to campaign {recipient.campaign_id} from {phone.number} for message {sent_message.id}")
            
            # Exit the inner loop after marking the first matching message
            break
    
    if was_campaign_response:
        try:
            db.session.commit()
            logger.info("Successfully updated campaign response data")
        except Exception as e:
            logger.error(f"Error committing campaign response updates: {str(e)}", exc_info=True)
            db.session.rollback()
    
    return was_campaign_response


def get_campaigns_by_type(campaign_type, include_draft=False):
    """
    Get campaigns filtered by type
    
    Args:
        campaign_type (str): Campaign type to filter by
        include_draft (bool): Whether to include draft campaigns
        
    Returns:
        list: List of Campaign objects
    """
    query = Campaign.query.filter_by(campaign_type=campaign_type)
    
    if not include_draft:
        query = query.filter(Campaign.status != CampaignStatus.DRAFT)
    
    return query.order_by(Campaign.created_at.desc()).all()


def get_active_campaigns():
    """
    Get all currently active campaigns
    
    Returns:
        list: List of active Campaign objects
    """
    return Campaign.query.filter_by(status=CampaignStatus.ACTIVE).all()


def get_campaign_templates(campaign_type):
    """
    Get templates suitable for a specific campaign type
    
    Args:
        campaign_type (str): The campaign type
        
    Returns:
        list: List of Template objects
    """
    # Look for templates with matching category
    return Template.query.filter_by(category=campaign_type, is_active=True).all()


def add_recipient_to_campaign_by_type(campaign_type, lead_id=None, customer_id=None):
    """
    Add a recipient to a campaign based on the campaign type
    Useful for external integrations that need to add leads to specific campaigns
    
    Args:
        campaign_type (str): The type of campaign to add to (e.g., 'real_estate_alerts')
        lead_id (int): ID of the lead to add (optional)
        customer_id (int): ID of the customer to add (optional)
        
    Returns:
        bool: True if added successfully, False otherwise
    """
    try:
        # Either lead_id or customer_id must be provided
        if not lead_id and not customer_id:
            logger.error("Either lead_id or customer_id must be provided")
            return False
            
        # Find active campaigns of the specified type
        campaigns = Campaign.query.filter_by(
            campaign_type=campaign_type,
            status=CampaignStatus.ACTIVE
        ).all()
        
        if not campaigns:
            # Look for scheduled campaigns if no active ones found
            campaigns = Campaign.query.filter_by(
                campaign_type=campaign_type,
                status=CampaignStatus.SCHEDULED
            ).all()
            
        if not campaigns:
            logger.warning(f"No active or scheduled campaigns found for type: {campaign_type}")
            return False
            
        # Use the first matching campaign
        campaign = campaigns[0]
        
        # Get the phone number ID
        phone_number_id = None
        recipient_name = None
        
        if lead_id:
            lead = Lead.query.get(lead_id)
            if not lead:
                logger.error(f"Lead {lead_id} not found")
                return False
                
            phone_number_id = lead.phone_number_id
            recipient_name = lead.name or 'Recipient'
            
        elif customer_id:
            customer = Customer.query.get(customer_id)
            if not customer:
                logger.error(f"Customer {customer_id} not found")
                return False
                
            phone_number_id = customer.phone_number_id
            recipient_name = customer.name
            
        # Check if already in the campaign
        existing = CampaignRecipient.query.filter_by(
            campaign_id=campaign.id,
            phone_number_id=phone_number_id
        ).first()
        
        if existing:
            logger.info(f"Recipient already in campaign {campaign.id}")
            return True
            
        # Custom fields for template variables
        cf = {'name': recipient_name}
        
        # Create the recipient
        recipient = CampaignRecipient(
            campaign_id=campaign.id,
            phone_number_id=phone_number_id,
            lead_id=lead_id,
            customer_id=customer_id,
            status='pending',
            current_sequence=0,
            custom_fields=safe_json_data(cf)
        )
        
        db.session.add(recipient)
        
        # Update campaign tracking data
        tracking_data = json.loads(campaign.tracking_data) if isinstance(campaign.tracking_data, str) else campaign.tracking_data if campaign.tracking_data else {}
        tracking_data['total_recipients'] = tracking_data.get('total_recipients', 0) + 1
        campaign.tracking_data = json.dumps(tracking_data)
        
        db.session.commit()
        logger.info(f"Added recipient to campaign {campaign.id} ({campaign_type})")
        return True
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding recipient to campaign by type {campaign_type}: {str(e)}")
        return False
