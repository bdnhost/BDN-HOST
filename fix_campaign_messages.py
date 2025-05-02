#!/usr/bin/env python

"""
Fix the campaign_message table to match the current database schema.

This script adds missing columns to the campaign_message table.
"""

import logging
from app import app, db
from sqlalchemy import inspect, text
from models import CampaignMessage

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


def run_fix():
    """Run database fixes for campaign_message table"""
    with app.app_context():
        try:
            logger.info("Starting campaign_message table fixes")
            
            # Add missing columns based on the model definition
            add_column('campaign_message', 'scheduled_time', 'TIMESTAMP')
            add_column('campaign_message', 'track_link_clicks', 'BOOLEAN DEFAULT false')
            add_column('campaign_message', 'target_audience', 'VARCHAR(100)')
            add_column('campaign_message', 'max_retries', 'INTEGER DEFAULT 3')
            add_column('campaign_message', 'response_required', 'BOOLEAN DEFAULT false')
            
            logger.info("Campaign_message table fixes completed successfully")
            return True
        except Exception as e:
            logger.error(f"Campaign_message table fixes failed: {str(e)}")
            return False


if __name__ == '__main__':
    run_fix()
