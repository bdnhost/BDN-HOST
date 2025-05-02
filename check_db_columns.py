#!/usr/bin/env python

"""
Check for missing columns in database tables compared to models.

This script compares the columns defined in SQLAlchemy models
with the actual columns in the database tables.
"""

import logging
from app import app, db
from sqlalchemy import inspect
from models import Lead, Customer, Message, Campaign, Template, CampaignMessage, \
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber, \
    Analytics, Response

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# List of model classes to check
MODEL_CLASSES = [
    Lead, Customer, Message, Campaign, Template, CampaignMessage,
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber,
    Analytics, Response
]

def check_missing_columns():
    """
    Check for missing columns in database tables compared to models.
    
    Returns:
        dict: Dictionary mapping table names to lists of missing columns
    """
    with app.app_context():
        inspector = inspect(db.engine)
        missing_columns = {}
        
        for model_class in MODEL_CLASSES:
            table_name = model_class.__tablename__
            logger.info(f"Checking table {table_name}...")
            
            # Check if the table exists in the database
            if not inspector.has_table(table_name):
                logger.warning(f"Table {table_name} defined in model but not found in database!")
                missing_columns[table_name] = ['TABLE MISSING']
                continue
            
            # Get actual columns in the database
            db_columns = {c['name'] for c in inspector.get_columns(table_name)}
            
            # Get expected columns from the model
            model_columns = {c.name for c in model_class.__table__.columns}
            
            # Check for missing columns
            missing = model_columns - db_columns
            if missing:
                logger.warning(f"Missing columns in {table_name}: {missing}")
                missing_columns[table_name] = list(missing)
            else:
                logger.info(f"All columns present in {table_name}")
        
        return missing_columns

def main():
    logger.info("Starting database schema check...")
    missing_columns = check_missing_columns()
    
    if not missing_columns:
        logger.info("All tables and columns are in sync!")
    else:
        logger.warning("Found missing columns in database tables:")
        for table, columns in missing_columns.items():
            logger.warning(f"  {table}: {', '.join(columns)}")
        
        logger.info("\nRecommendation: Run fix_campaigns.py or create similar scripts for other tables.")
    
    logger.info("Database schema check completed")

if __name__ == '__main__':
    main()
