#!/usr/bin/env python

"""
A script to fix missing columns in campaign tables
"""

import logging
from sqlalchemy import text
from app import app, db

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_fix():
    """Run database fixes for campaign tables"""
    with app.app_context():
        try:
            # Fix missing columns in campaign_recipient table
            logger.info("Adding missing columns to campaign_recipient table...")
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS added_at TIMESTAMP DEFAULT NOW()"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS is_test_recipient BOOLEAN DEFAULT false"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS last_activity TIMESTAMP"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS engagement_score FLOAT DEFAULT 0.0"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS last_response_at TIMESTAMP"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS custom_tags JSON"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS unsubscribed BOOLEAN DEFAULT false"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS unsubscribe_reason VARCHAR(255)"))
            
            # Fix missing columns in sent_campaign_message table
            logger.info("Adding missing columns to sent_campaign_message table...")
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS delivery_attempts INTEGER DEFAULT 1"))
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS delivered_at TIMESTAMP"))
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS response_time INTEGER"))
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS tracking_id VARCHAR(100)"))
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS rendered_content TEXT"))
            
            # Commit all changes
            db.session.commit()
            logger.info("Database fixes completed successfully.")
            return True
        except Exception as e:
            logger.error(f"Database fix failed: {str(e)}")
            return False

if __name__ == '__main__':
    run_fix()
