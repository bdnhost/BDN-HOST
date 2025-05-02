import logging
import sys
from datetime import datetime
from app import app, db
from models import Message, Lead, PhoneNumber, LeadStatus

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def migrate_leads_batched(batch_size=5, start_from=0):
    """
    Process existing messages in batches to create leads.
    
    Args:
        batch_size (int): Number of messages to process in one batch
        start_from (int): Message ID to start from (for resuming)
    """
    try:
        with app.app_context():
            # Get count of messages to process with ID >= start_from
            if start_from > 0:
                total_messages = Message.query.filter(Message.id >= start_from, Message.direction == 'inbound').count()
            else:
                total_messages = Message.query.filter_by(direction='inbound').count()
                
            logger.info(f"Found {total_messages} inbound messages to process")
            
            # Get messages in batches
            if start_from > 0:
                query = Message.query.filter(Message.id >= start_from, Message.direction == 'inbound')
            else:
                query = Message.query.filter_by(direction='inbound')
                
            # Order by ID instead of sent_at for efficient pagination
            query = query.order_by(Message.id)
            
            # Process in batches
            offset = 0
            leads_created = 0
            leads_updated = 0
            phone_lead_map = {}  # Cache to track which phone numbers already have leads
            
            while True:
                # Get a batch of messages
                messages = query.limit(batch_size).offset(offset).all()
                if not messages:
                    break  # No more messages to process
                    
                logger.info(f"Processing batch of {len(messages)} messages, offset {offset}")
                
                # Process this batch
                for message in messages:
                    try:
                        # Get phone record
                        phone = PhoneNumber.query.get(message.sender_id)
                        if not phone:
                            logger.warning(f"Phone record not found for message {message.id}, skipping")
                            continue
                            
                        # Check if we've seen this phone before in our processing
                        if phone.id in phone_lead_map:
                            # We already have a lead for this phone, just update the cached lead ID
                            lead_id = phone_lead_map[phone.id]
                            # Skip updating the lead to save time
                            leads_updated += 1
                        else:
                            # Check if a lead exists in the database
                            lead = Lead.query.filter_by(phone_number_id=phone.id).first()
                            
                            if lead:
                                # Found an existing lead, cache it
                                phone_lead_map[phone.id] = lead.id
                                # Very minimal update
                                lead.updated_at = datetime.utcnow()
                                leads_updated += 1
                            else:
                                # Create a new lead with minimal processing
                                new_lead = Lead(
                                    phone_number_id=phone.id,
                                    name=phone.name,
                                    business_category=message.business_category or 'general',
                                    status=LeadStatus.NEW,
                                    source="sms",
                                    notes=f"Created from migration",
                                    created_at=datetime.utcnow(),
                                    interest_level=3
                                )
                                db.session.add(new_lead)
                                db.session.commit()
                                # Cache the new lead
                                phone_lead_map[phone.id] = new_lead.id
                                leads_created += 1
                                logger.info(f"Created lead #{new_lead.id} for phone {phone.number}")
                                
                    except Exception as e:
                        logger.error(f"Error processing message {message.id}: {str(e)}")
                        continue
                
                # Commit any pending changes
                db.session.commit()
                
                # Move to next batch
                offset += batch_size
                
                # Log progress
                logger.info(f"Progress: processed {offset} messages, created {leads_created} leads, updated {leads_updated} leads")
                
                # If we've processed all messages in this batch, we're done
                if len(messages) < batch_size:
                    break
            
            logger.info(f"Migration complete. Created {leads_created} new leads, updated {leads_updated} existing leads")
            return {
                'total_messages': total_messages,
                'leads_created': leads_created,
                'leads_updated': leads_updated,
                'last_processed_offset': offset
            }
    
    except Exception as e:
        logger.error(f"Error in lead migration: {str(e)}")
        return None

# Run the migration if this script is executed directly
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate SMS messages to leads in batches")
    parser.add_argument("--batch-size", type=int, default=5, help="Batch size for processing")
    parser.add_argument("--start-from", type=int, default=0, help="Start from message ID")
    
    args = parser.parse_args()
    
    logger.info(f"Starting lead migration in batches of {args.batch_size} from message ID {args.start_from}")
    result = migrate_leads_batched(args.batch_size, args.start_from)
    
    if result:
        logger.info(f"Migration summary: {result}")
        sys.exit(0)
    else:
        logger.error("Migration failed")
        sys.exit(1)
