import logging
import sys
from datetime import datetime
from app import app, db
from models import Message, Lead, PhoneNumber, LeadStatus
from services.lead_service import create_lead_from_message, update_lead_from_message

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def migrate_leads():
    """
    Process all existing messages to create leads if they don't exist already.
    This is a one-time migration script to ensure all messages have associated leads.
    """
    try:
        # Get all inbound messages
        with app.app_context():
            # Get count of messages to process
            total_messages = Message.query.filter_by(direction='inbound').count()
            logger.info(f"Found {total_messages} inbound messages to process")
            
            # Get all inbound messages
            messages = Message.query.filter_by(direction='inbound').order_by(Message.sent_at).all()
            
            counter = 0
            leads_created = 0
            leads_updated = 0
            
            for message in messages:
                counter += 1
                if counter % 10 == 0 or counter == total_messages:
                    logger.info(f"Processing message {counter}/{total_messages}")
                
                try:
                    # Get the phone number record
                    phone = PhoneNumber.query.get(message.sender_id)
                    if not phone:
                        logger.warning(f"Phone record not found for message {message.id}, skipping")
                        continue
                        
                    # Check if a lead already exists for this phone
                    lead = Lead.query.filter_by(phone_number_id=phone.id).first()
                    
                    if lead:
                        # For optimization, just update some fields directly without calling update_lead_from_message
                        if not lead.business_category and message.business_category:
                            lead.business_category = message.business_category
                        lead.updated_at = datetime.utcnow()
                        db.session.commit()
                        leads_updated += 1
                    else:
                        # Create a simple lead record without complex processing
                        lead = Lead(
                            phone_number_id=phone.id,
                            name=phone.name,
                            business_category=message.business_category or 'general',
                            status=LeadStatus.NEW,
                            source="sms",
                            notes=f"Created from migration: {message.content[:50]}...",
                            created_at=datetime.utcnow(),
                            interest_level=message.priority_level if message.priority_level else 3
                        )
                        db.session.add(lead)
                        db.session.commit()
                        leads_created += 1
                        logger.info(f"Created new lead #{lead.id} from message #{message.id}")
                        
                except Exception as e:
                    logger.error(f"Error processing message {message.id}: {str(e)}")
                    continue
                    
            logger.info(f"Migration complete. Created {leads_created} new leads, updated {leads_updated} existing leads")
            return {
                'total_messages': total_messages,
                'leads_created': leads_created,
                'leads_updated': leads_updated
            }
                
    except Exception as e:
        logger.error(f"Error in lead migration: {str(e)}")
        return None

# Run the migration if the script is executed directly
if __name__ == "__main__":
    logger.info("Starting lead migration from existing messages...")
    result = migrate_leads()
    if result:
        logger.info(f"Migration summary: {result}")
        sys.exit(0)
    else:
        logger.error("Migration failed")
        sys.exit(1)
