#!/usr/bin/env python

"""
Fix the campaigns table to match the current database schema.

This script adds the recurring_days column to the campaigns table
and converts any existing data in recurring_day (if it exists)
to the new format.
"""

import logging
import json
from app import app, db
from sqlalchemy import inspect, text
from models import Campaign

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def has_column(table, column):
    """Check if a column exists in a table"""
    inspector = inspect(db.engine)
    columns = [c['name'] for c in inspector.get_columns(table)]
    return column in columns


def add_column(table, column, type_def):
    """Add a column to a table if it doesn't exist"""
    if not has_column(table, column):
        try:
            # Use an SQL query to add the column
            query = f"ALTER TABLE {table} ADD COLUMN {column} {type_def}"
            db.session.execute(text(query))
            db.session.commit()
            logger.info(f"Added column {column} to {table}")
            return True
        except Exception as e:
            logger.error(f"Error adding column {column} to {table}: {str(e)}")
            return False
    else:
        logger.info(f"Column {column} already exists in {table}")
        return True


def migrate_data():
    """Migrate data from recurring_day to recurring_days if needed"""
    if has_column('campaign', 'recurring_day') and has_column('campaign', 'recurring_days'):
        logger.info("Converting recurring_day to recurring_days")
        try:
            # Get campaigns with recurring_day set
            result = db.session.execute(text("SELECT id, recurring_day FROM campaign WHERE recurring_day IS NOT NULL"))
            for row in result:
                campaign_id = row[0]
                recurring_day = row[1]
                
                # Convert to JSON array format
                recurring_days_json = json.dumps([recurring_day])
                
                # Update the campaign
                db.session.execute(
                    text("UPDATE campaign SET recurring_days = :days WHERE id = :id"),
                    {"days": recurring_days_json, "id": campaign_id}
                )
            
            db.session.commit()
            logger.info("Data migration completed successfully")
            
            # Drop the old column
            db.session.execute(text("ALTER TABLE campaign DROP COLUMN recurring_day"))
            db.session.commit()
            logger.info("Dropped old recurring_day column")
            
            return True
        except Exception as e:
            logger.error(f"Error migrating data: {str(e)}")
            return False
    elif has_column('campaign', 'recurring_days'):
        logger.info("recurring_days column already exists, no data migration needed")
        return True
    else:
        logger.warning("Neither recurring_day nor recurring_days column exists")
        add_column('campaign', 'recurring_days', 'JSON')
        return True


def run_fix():
    """Run database fixes for campaigns"""
    with app.app_context():
        try:
            logger.info("Starting campaign database fixes")
            
            # Check/add required columns
            add_column('campaign', 'recurring_days', 'JSON')
            add_column('campaign', 'time_of_day', 'VARCHAR(5)')
            add_column('campaign', 'max_recipients_per_batch', 'INTEGER DEFAULT 100')
            add_column('campaign', 'min_delay_between_messages', 'INTEGER DEFAULT 1')
            add_column('campaign', 'active_hours_start', 'INTEGER DEFAULT 9')
            add_column('campaign', 'active_hours_end', 'INTEGER DEFAULT 21')
            add_column('campaign', 'target_segment', 'VARCHAR(50)')
            add_column('campaign', 'lead_status_filter', 'JSON')
            add_column('campaign', 'interest_level_filter', 'JSON')
            add_column('campaign', 'is_test', 'BOOLEAN DEFAULT false')
            add_column('campaign', 'test_recipients', 'JSON')
            add_column('campaign', 'send_test_message', 'BOOLEAN DEFAULT false')
            
            # Migrate data from old format to new format if needed
            migrate_data()
            
            logger.info("Campaign database fixes completed successfully")
            return True
        except Exception as e:
            logger.error(f"Campaign database fixes failed: {str(e)}")
            return False


if __name__ == '__main__':
    run_fix()
