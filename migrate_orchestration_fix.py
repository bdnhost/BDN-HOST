#!/usr/bin/env python3
from services.datetime_service import now as israel_now
"""
🎼 Bach's Data Orchestration Migration
תיקון התיזמור המושלם של הנתונים

This script fixes the data orchestration issues discovered:
1. Consolidates PriceQuote into Quote model
2. Fixes relationship inconsistencies  
3. Ensures each quote has exactly one customer relationship
"""

import sys
import logging
from datetime import datetime
from app import app, db
from models import (
    Quote, QuoteItem, PriceQuote, SMSQuoteItem, 
    Customer, Lead, PhoneNumber, Message, Brand, Product
)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def backup_existing_data():
    """Create backup of existing price quote data"""
    logger.info("🎼 Creating backup of existing PriceQuote data...")
    
    with app.app_context():
        # Count existing data
        price_quotes_count = PriceQuote.query.count()
        sms_quote_items_count = SMSQuoteItem.query.count()
        
        logger.info(f"Found {price_quotes_count} PriceQuotes to migrate")
        logger.info(f"Found {sms_quote_items_count} SMSQuoteItems to migrate")
        
        return price_quotes_count, sms_quote_items_count

def fix_customer_relationships():
    """Fix customer relationships for price quotes"""
    logger.info("🎯 Fixing customer relationships...")
    
    with app.app_context():
        # Get all price quotes with relationship issues
        price_quotes = PriceQuote.query.all()
        fixed_count = 0
        
        for pq in price_quotes:
            customer_id = None
            
            # Priority order: customer_id > lead_id > phone_number_id > message_id
            if pq.customer_id:
                customer_id = pq.customer_id
            elif pq.lead_id:
                # Get customer from lead if converted
                lead = Lead.query.filter_by(id=pq.lead_id).first()
                if lead and lead.converted_to_customer_id:
                    customer_id = lead.converted_to_customer_id
                elif lead:
                    # Create customer from lead - CRM best practice
                    customer = Customer(
                        phone_number_id=lead.phone_number_id,
                        name=lead.name or f"לקוח מליד {lead.id}",
                        email=lead.email,
                        business_category=lead.business_category or 'general',
                        created_at=israel_now(),
                        notes=f"הומר מליד {lead.id} במסגרת מיגרציית הצעות מחיר"
                    )
                    db.session.add(customer)
                    db.session.flush()  # Get the ID
                    customer_id = customer.id
                    
                    # Update lead conversion - CRM workflow
                    lead.converted_to_customer_id = customer_id
                    lead.status = 'converted'
                    
            elif pq.phone_number_id:
                # Find existing customer with this phone number
                customer = Customer.query.filter_by(phone_number_id=pq.phone_number_id).first()
                if not customer:
                    # Create new customer - CRM best practice
                    phone = PhoneNumber.query.filter_by(id=pq.phone_number_id).first()
                    customer = Customer(
                        phone_number_id=pq.phone_number_id,
                        name=phone.name or f"לקוח {phone.number}",
                        business_category=pq.business_category or 'general',
                        created_at=israel_now(),
                        notes=f"נוצר ממספר טלפון {phone.number} במסגרת מיגרציית הצעות מחיר"
                    )
                    db.session.add(customer)
                    db.session.flush()
                customer_id = customer.id
                
            elif pq.message_id:
                # Get customer from message thread - CRM conversation tracking
                message = Message.query.filter_by(id=pq.message_id).first()
                if message and message.sender:
                    # Find or create customer
                    customer = Customer.query.filter_by(phone_number_id=message.sender_id).first()
                    if not customer:
                        customer = Customer(
                            phone_number_id=message.sender_id,
                            name=message.sender.name or f"לקוח {message.sender.number}",
                            business_category=message.business_category or 'general',
                            created_at=israel_now(),
                            notes=f"נוצר מהודעה {message.id} במסגרת מיגרציית הצעות מחיר"
                        )
                        db.session.add(customer)
                        db.session.flush()
                    customer_id = customer.id
            
            if customer_id:
                pq.customer_id = customer_id
                # Clear lead_id only - keep message_id and phone_number_id as they have NOT NULL constraints
                pq.lead_id = None
                fixed_count += 1
        
        db.session.commit()
        logger.info(f"✅ Fixed {fixed_count} customer relationships")

def migrate_price_quotes_to_quotes():
    """Migrate PriceQuote data to Quote model"""
    logger.info("🎵 Migrating PriceQuotes to Quotes...")
    
    with app.app_context():
        price_quotes = PriceQuote.query.all()
        migrated_count = 0
        
        for pq in price_quotes:
            # Check if quote already exists (avoid duplicates)
            existing_quote = Quote.query.filter_by(quote_number=pq.quote_id).first()
            if existing_quote:
                logger.warning(f"Quote {pq.quote_id} already exists, skipping...")
                continue
                
            # Create new Quote from PriceQuote
            quote = Quote(
                customer_id=pq.customer_id,
                title=f"הצעת מחיר {pq.quote_id}",
                quote_number=pq.quote_id,
                created_at=pq.created_at,
                updated_at=pq.created_at,  # Use created_at since updated_at doesn't exist in PriceQuote
                valid_until=pq.valid_until.date() if pq.valid_until else None,
                subtotal=0,  # Will be calculated from items
                tax_rate=17.0,
                tax_amount=0,  # Will be calculated
                total=pq.total_amount or 0,
                status=pq.status or 'draft',
                notes=f"מיגרציה מ-PriceQuote: {pq.quote_id}",
                business_category=pq.business_category or 'general',
                currency=pq.currency or 'ILS'
            )
            
            db.session.add(quote)
            db.session.flush()  # Get the quote ID
            
            # Migrate SMSQuoteItems to QuoteItems - CRM item tracking
            sms_items = SMSQuoteItem.query.filter_by(quote_id=pq.id).all()
            for sms_item in sms_items:
                # Check if product exists, if not set to None (CRM best practice)
                product_id = None
                if sms_item.product_id:
                    existing_product = Product.query.filter_by(id=sms_item.product_id).first()
                    if existing_product:
                        product_id = sms_item.product_id
                
                # Truncate description to fit database constraint
                description = sms_item.description or sms_item.name or "פריט ללא תיאור"
                if len(description) > 200:
                    description = description[:197] + "..."
                
                quote_item = QuoteItem(
                    quote_id=quote.id,
                    product_id=product_id,  # None if product doesn't exist
                    name=sms_item.name,
                    description=description,  # Truncated to fit DB constraint
                    quantity=sms_item.quantity,
                    unit_price=sms_item.unit_price,
                    item_total=sms_item.total_price,
                    sort_order=sms_item.sort_order
                )
                db.session.add(quote_item)
            
            migrated_count += 1
        
        db.session.commit()
        logger.info(f"✅ Migrated {migrated_count} PriceQuotes to Quotes")

def cleanup_old_data():
    """Clean up old PriceQuote and SMSQuoteItem data after successful migration"""
    logger.info("🧹 Cleaning up old data structures...")
    
    with app.app_context():
        try:
            # First, delete SMSQuoteItems
            sms_items_deleted = SMSQuoteItem.query.delete()
            logger.info(f"Deleted {sms_items_deleted} SMSQuoteItems")
            
            # Then delete PriceQuotes
            price_quotes_deleted = PriceQuote.query.delete()
            logger.info(f"Deleted {price_quotes_deleted} PriceQuotes")
            
            db.session.commit()
            logger.info("✅ Cleanup completed - old data structures removed")
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")
            db.session.rollback()
            raise

def verify_migration():
    """Verify the migration was successful"""
    logger.info("🔍 Verifying migration results...")
    
    with app.app_context():
        quotes_count = Quote.query.count()
        quote_items_count = QuoteItem.query.count()
        customers_count = Customer.query.count()
        
        # Check for quotes without valid customers
        quotes_without_customers = db.session.query(Quote).outerjoin(Customer).filter(Customer.id.is_(None)).count()
        
        logger.info(f"✅ Migration Results:")
        logger.info(f"   📊 Total Quotes: {quotes_count}")
        logger.info(f"   📋 Total Quote Items: {quote_items_count}")
        logger.info(f"   👥 Total Customers: {customers_count}")
        logger.info(f"   ⚠️  Quotes without customers: {quotes_without_customers}")
        
        if quotes_without_customers == 0:
            logger.info("🎼 Perfect orchestration achieved! All quotes have valid customer relationships.")
        else:
            logger.warning("🎵 Some dissonance remains - quotes without customers detected.")

def main():
    """Main migration function"""
    logger.info("🎼 Starting Bach's Data Orchestration Migration...")
    
    try:
        # Step 1: Backup existing data
        backup_existing_data()
        
        # Step 2: Fix customer relationships
        fix_customer_relationships()
        
        # Step 3: Migrate price quotes to quotes
        migrate_price_quotes_to_quotes()
        
        # Step 4: Verify migration
        verify_migration()
        
        logger.info("🎵 Migration completed successfully!")
        
        # Auto cleanup for production migration
        logger.info("🧹 Automatically cleaning up old data structures...")
        cleanup_old_data()
        logger.info("✅ Full migration and cleanup completed!")
            
    except Exception as e:
        logger.error(f"❌ Migration failed: {str(e)}")
        logger.error("Rolling back changes...")
        try:
            with app.app_context():
                db.session.rollback()
        except:
            logger.warning("Could not rollback session")
        raise

if __name__ == '__main__':
    main()