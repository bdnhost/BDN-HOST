#!/usr/bin/env python

"""
Simple migration script to add basic campaign tables and columns
"""

import logging
from sqlalchemy import text
from app import app, db

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_migration():
    """Run the simplified migration process"""
    with app.app_context():
        try:
            # Add missing columns to Template table
            db.session.execute(text("ALTER TABLE template ADD COLUMN IF NOT EXISTS business_category VARCHAR(50) DEFAULT 'general'"))
            db.session.execute(text("ALTER TABLE template ADD COLUMN IF NOT EXISTS is_campaign_template BOOLEAN DEFAULT false"))
            db.session.execute(text("ALTER TABLE template ADD COLUMN IF NOT EXISTS template_type VARCHAR(50) DEFAULT 'sms'"))
            db.session.execute(text("ALTER TABLE template ADD COLUMN IF NOT EXISTS max_message_length INTEGER DEFAULT 160"))
            db.session.execute(text("ALTER TABLE template ADD COLUMN IF NOT EXISTS description TEXT"))
            db.session.commit()
            logger.info("Added columns to template table")
            
            # Handle Campaign table improvements
            db.session.execute(text("ALTER TABLE campaign ADD COLUMN IF NOT EXISTS tracking_data JSON DEFAULT '{}'"))
            db.session.execute(text("ALTER TABLE campaign ADD COLUMN IF NOT EXISTS frequency_type VARCHAR(20) DEFAULT 'one_time'"))
            db.session.execute(text("ALTER TABLE campaign ADD COLUMN IF NOT EXISTS target_segment VARCHAR(50)"))
            db.session.execute(text("ALTER TABLE campaign ADD COLUMN IF NOT EXISTS is_test BOOLEAN DEFAULT false"))
            db.session.commit()
            logger.info("Added columns to campaign table")
            
            # Add some improvements to campaign messages
            db.session.execute(text("ALTER TABLE campaign_message ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT true"))
            db.session.execute(text("ALTER TABLE campaign_message ADD COLUMN IF NOT EXISTS custom_variables JSON"))
            db.session.execute(text("ALTER TABLE campaign_message ADD COLUMN IF NOT EXISTS notes TEXT"))
            db.session.commit()
            logger.info("Added columns to campaign_message table")
            
            # Handle recipient improvements
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS total_messages_sent INTEGER DEFAULT 0"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS total_responses INTEGER DEFAULT 0"))
            db.session.execute(text("ALTER TABLE campaign_recipient ADD COLUMN IF NOT EXISTS bounce_count INTEGER DEFAULT 0"))
            db.session.commit()
            logger.info("Added columns to campaign_recipient table")
            
            # Handle sent message improvements
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS sequence_order INTEGER"))
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS message_metadata JSON"))
            db.session.execute(text("ALTER TABLE sent_campaign_message ADD COLUMN IF NOT EXISTS is_test BOOLEAN DEFAULT false"))
            db.session.commit()
            logger.info("Added columns to sent_campaign_message table")
            
            # Create some default templates for each business category
            insert_templates()
            
            logger.info("Migration completed successfully")
            return True
        except Exception as e:
            logger.error(f"Migration failed: {str(e)}")
            return False

# Templates for each business category
def insert_templates():
    """Insert default campaign templates for each business category"""
    from models import Template
    from datetime import datetime
    
    templates_count = Template.query.filter_by(is_campaign_template=True).count()
    if templates_count > 0:
        logger.info(f"Skipping template creation, found {templates_count} existing campaign templates")
        return
        
    templates = [
        {
            "name": "נדל\"ן - ברוכים הבאים",
            "content": "שלום {{name}}, תודה שיצרת קשר עם נדל\"ן בכפר! נשמח לסייע לך בכל שאלה. טלפון: 054-4995151",
            "category": "welcome",
            "business_category": "real_estate",
            "is_campaign_template": True
        },
        {
            "name": "פיתוח אתרים - ברוכים הבאים",
            "content": "שלום {{name}}, תודה שיצרת קשר עם BDNHOST! נשמח לסייע בבניית האתר. טלפון: 054-4995151",
            "category": "welcome",
            "business_category": "web_development",
            "is_campaign_template": True
        },
        {
            "name": "הדרכות - ברוכים הבאים",
            "content": "שלום {{name}}, תודה שהתעניינת בקורסים! נשמח לספק מידע על הקורס {{course}}. טלפון: 054-4995151",
            "category": "welcome",
            "business_category": "education",
            "is_campaign_template": True
        }
    ]
    
    for tmpl_data in templates:
        template = Template(
            name=tmpl_data["name"],
            content=tmpl_data["content"],
            category=tmpl_data["category"],
            business_category=tmpl_data["business_category"],
            is_campaign_template=tmpl_data["is_campaign_template"],
            variables={"name": "שם הלקוח", "course": "שם הקורס"} if "course" in tmpl_data["content"] else {"name": "שם הלקוח"},
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.session.add(template)
    
    db.session.commit()
    logger.info(f"Created {len(templates)} campaign templates")

if __name__ == '__main__':
    run_migration()
