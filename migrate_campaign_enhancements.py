#!/usr/bin/env python

"""
Migration script to enhance campaign tables with new fields

This script adds the new fields to the Template, Campaign, CampaignMessage, 
CampaignRecipient, and SentCampaignMessage tables to support improved campaign functionality.

Usage:
    python migrate_campaign_enhancements.py
"""

import os
import json
import logging
from datetime import datetime
from sqlalchemy import inspect, text

from app import app, db
from models import (
    Template, Campaign, CampaignMessage, CampaignRecipient, 
    SentCampaignMessage, Lead, Customer, Message
)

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
            db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {type_def}"))
            logger.info(f"Added column {column} to {table}")
            return True
        except Exception as e:
            logger.error(f"Error adding column {column} to {table}: {str(e)}")
            return False
    else:
        logger.info(f"Column {column} already exists in {table}")
        return True


def migrate_templates():
    """Add new columns to Template table"""
    add_column('template', 'business_category', 'VARCHAR(50) DEFAULT \'general\'')
    add_column('template', 'is_campaign_template', 'BOOLEAN DEFAULT false')
    add_column('template', 'template_type', 'VARCHAR(50) DEFAULT \'sms\'')
    add_column('template', 'max_message_length', 'INTEGER DEFAULT 160')
    add_column('template', 'description', 'TEXT')
    
    # Update existing templates
    templates = Template.query.all()
    for tmpl in templates:
        # Auto-detect template variables if not set
        if not tmpl.variables:
            detected = []
            try:
                # Simple regex-like detection for {{var}} patterns
                content = tmpl.content or ""
                start_idx = 0
                while True:
                    start_idx = content.find('{{', start_idx)
                    if start_idx == -1:
                        break
                    end_idx = content.find('}}', start_idx)
                    if end_idx == -1:
                        break
                    var_name = content[start_idx+2:end_idx].strip()
                    if var_name and var_name not in detected:
                        detected.append(var_name)
                    start_idx = end_idx + 2
                
                # Create variables dictionary
                if detected:
                    tmpl.variables = {var: "" for var in detected}
                    logger.info(f"Detected variables in template {tmpl.id}: {detected}")
            except Exception as e:
                logger.error(f"Error detecting variables for template {tmpl.id}: {str(e)}")
        
        # Set template type based on category if exists
        if tmpl.category and not tmpl.template_type:
            if tmpl.category in ['real_estate', 'web_development', 'education', 'general']:
                tmpl.business_category = tmpl.category
                
    db.session.commit()
    logger.info(f"Migrated {len(templates)} templates")


def migrate_campaigns():
    """Add new columns to Campaign table"""
    add_column('campaign', 'frequency_type', 'VARCHAR(20) DEFAULT \'one_time\'')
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
    
    # Update tracking data in existing campaigns
    campaigns = Campaign.query.all()
    for campaign in campaigns:
        if not campaign.tracking_data:
            campaign.tracking_data = {
                "messages_sent": 0,
                "delivered": 0,
                "failed": 0,
                "responses_received": 0,
                "conversion_rate": 0,
                "recipient_segments": {
                    "leads": 0,
                    "customers": 0
                },
                "status_history": []
            }
        elif isinstance(campaign.tracking_data, str):
            try:
                # Convert string JSON to dict if needed
                campaign.tracking_data = json.loads(campaign.tracking_data)
            except Exception:
                campaign.tracking_data = {
                    "messages_sent": 0,
                    "delivered": 0,
                    "failed": 0,
                    "responses_received": 0
                }
    
    db.session.commit()
    logger.info(f"Migrated {len(campaigns)} campaigns")


def migrate_campaign_messages():
    """Add new columns to CampaignMessage table"""
    add_column('campaign_message', 'is_active', 'BOOLEAN DEFAULT true')
    add_column('campaign_message', 'target_audience', 'VARCHAR(20) DEFAULT \'all\'')
    add_column('campaign_message', 'response_required', 'BOOLEAN DEFAULT false')
    add_column('campaign_message', 'max_retries', 'INTEGER DEFAULT 1')
    add_column('campaign_message', 'scheduled_time', 'TIMESTAMP')
    add_column('campaign_message', 'custom_variables', 'JSON')
    add_column('campaign_message', 'track_link_clicks', 'BOOLEAN DEFAULT false')
    add_column('campaign_message', 'notes', 'TEXT')
    
    db.session.commit()
    logger.info("Migrated campaign_message table")


def migrate_campaign_recipients():
    """Add new columns to CampaignRecipient table"""
    add_column('campaign_recipient', 'total_messages_sent', 'INTEGER DEFAULT 0')
    add_column('campaign_recipient', 'total_responses', 'INTEGER DEFAULT 0')
    add_column('campaign_recipient', 'added_at', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
    add_column('campaign_recipient', 'is_test_recipient', 'BOOLEAN DEFAULT false')
    add_column('campaign_recipient', 'last_activity', 'TIMESTAMP')
    add_column('campaign_recipient', 'engagement_score', 'FLOAT DEFAULT 0.0')
    add_column('campaign_recipient', 'bounce_count', 'INTEGER DEFAULT 0')
    add_column('campaign_recipient', 'last_response_at', 'TIMESTAMP')
    add_column('campaign_recipient', 'custom_tags', 'JSON')
    add_column('campaign_recipient', 'unsubscribed', 'BOOLEAN DEFAULT false')
    add_column('campaign_recipient', 'unsubscribe_reason', 'VARCHAR(255)')
    
    db.session.commit()
    logger.info("Migrated campaign_recipient table")


def migrate_sent_campaign_messages():
    """Add new columns to SentCampaignMessage table"""
    add_column('sent_campaign_message', 'sequence_order', 'INTEGER')
    add_column('sent_campaign_message', 'delivery_attempts', 'INTEGER DEFAULT 1')
    add_column('sent_campaign_message', 'delivered_at', 'TIMESTAMP')
    add_column('sent_campaign_message', 'response_time', 'INTEGER')
    add_column('sent_campaign_message', 'tracking_id', 'VARCHAR(100)')
    add_column('sent_campaign_message', 'rendered_content', 'TEXT')
    add_column('sent_campaign_message', 'is_test', 'BOOLEAN DEFAULT false')
    add_column('sent_campaign_message', 'message_metadata', 'JSON')
    
    db.session.commit()
    logger.info("Migrated sent_campaign_message table")


def create_campaign_templates():
    """Create default templates for campaigns if none exist"""
    # Check if we have any campaign templates
    campaign_templates = Template.query.filter_by(is_campaign_template=True).count()
    if campaign_templates > 0:
        logger.info(f"Found {campaign_templates} existing campaign templates")
        return
    
    # Create default welcome templates for each business category
    templates = [
        # Real Estate templates
        {
            "name": "נדל\"ן - הודעת ברוכים הבאים",
            "content": "שלום {{name}}, תודה שיצרת קשר עם נדל\"ן בכפר! נשמח לסייע לך בכל שאלה בנושא נדל\"ן. ניתן לפנות אלינו בטלפון 054-4995151 או באתר nadlan-bakfar.top",
            "category": "welcome",
            "business_category": "real_estate",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        },
        {
            "name": "נדל\"ן - תזכורת פגישה",
            "content": "תזכורת: הפגישה שלך בנושא נדל\"ן בכפר נקבעה ל-{{date}} בשעה {{time}}. לשאלות ניתן לפנות לטלפון 054-4995151. להתראות!",
            "category": "reminder",
            "business_category": "real_estate",
            "is_campaign_template": True,
            "variables": {"date": "תאריך הפגישה", "time": "שעת הפגישה"}
        },
        {
            "name": "נדל\"ן - הצעה מיוחדת",
            "content": "{{name}} שלום, מבצע בלעדי ללקוחות נדל\"ן בכפר: הערכת שווי נכס חינם! לפרטים ותיאום: 054-4995151 או באתר nadlanbkfar.top",
            "category": "promo",
            "business_category": "real_estate",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        },
        
        # Web Development templates
        {
            "name": "פיתוח אתרים - הודעת ברוכים הבאים",
            "content": "שלום {{name}}, תודה שיצרת קשר עם BDNHOST! נשמח לסייע בבניית האתר האידיאלי עבורך. ניתן לפנות אלינו בטלפון 054-4995151 או באתר bdnhost.net",
            "category": "welcome",
            "business_category": "web_development",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        },
        {
            "name": "פיתוח אתרים - הצעת מחיר",
            "content": "שלום {{name}}, הצעת המחיר עבור פרויקט {{project_name}} מוכנה! אנו מציעים {{package_type}} במחיר מיוחד. לפרטים נוספים: 054-4995151 או באתר bdnhost.net",
            "category": "follow_up",
            "business_category": "web_development",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח", "project_name": "שם הפרויקט", "package_type": "סוג החבילה"}
        },
        {
            "name": "פיתוח אתרים - עדכון אתר",
            "content": "{{name}} שלום, האתר שלך זקוק לעדכון! אנו מציעים שדרוג מערכות ואבטחה במחיר מיוחד. לפרטים נוספים: 054-4995151 או באתר bdnhost.net",
            "category": "promo",
            "business_category": "web_development",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        },
        
        # Education templates
        {
            "name": "הדרכות - הודעת ברוכים הבאים",
            "content": "שלום {{name}}, תודה שהתעניינת בקורסים שלנו! נשמח לספק מידע נוסף על הקורס {{course_name}}. לפרטים: 054-4995151 או באתר yaaqovbaydani.top",
            "category": "welcome",
            "business_category": "education",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח", "course_name": "שם הקורס"}
        },
        {
            "name": "הדרכות - תזכורת קורס",
            "content": "תזכורת: הקורס {{course_name}} מתחיל בתאריך {{date}} בשעה {{time}}. מצפים לראותך! לשאלות: 054-4995151",
            "category": "reminder",
            "business_category": "education",
            "is_campaign_template": True,
            "variables": {"course_name": "שם הקורס", "date": "תאריך הקורס", "time": "שעת הקורס"}
        },
        {
            "name": "הדרכות - הנחה מיוחדת",
            "content": "{{name}} שלום, מבצע מיוחד: {{discount}}% הנחה ברישום לקורס {{course_name}} עד לתאריך {{expiry_date}}! לפרטים והרשמה: 054-4995151",
            "category": "promo",
            "business_category": "education",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח", "discount": "אחוז ההנחה", "course_name": "שם הקורס", "expiry_date": "תאריך תפוגה"}
        },
        
        # General templates
        {
            "name": "כללי - הודעת ברוכים הבאים",
            "content": "שלום {{name}}, תודה שיצרת איתנו קשר! נחזור אליך בהקדם. לשאלות נוספות ניתן לפנות בטלפון 054-4995151",
            "category": "welcome",
            "business_category": "general",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        },
        {
            "name": "כללי - בקשת משוב",
            "content": "שלום {{name}}, אנו מעוניינים לשמוע על חווייתך! אנא ענה להודעה זו עם משוב קצר או דרג את השירות שלנו מ-1 עד 5. תודה!",
            "category": "follow_up",
            "business_category": "general",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        },
        {
            "name": "כללי - יום הולדת",
            "content": "{{name}} יקר/ה, ברכות ליום הולדתך! מאחלים לך שנה נפלאה, בריאות ואושר. צוות השירות.",
            "category": "event",
            "business_category": "general",
            "is_campaign_template": True,
            "variables": {"name": "שם הלקוח"}
        }
    ]
    
    for tmpl_data in templates:
        template = Template(
            name=tmpl_data["name"],
            content=tmpl_data["content"],
            category=tmpl_data["category"],
            business_category=tmpl_data["business_category"],
            is_campaign_template=tmpl_data["is_campaign_template"],
            variables=tmpl_data["variables"],
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.session.add(template)
    
    db.session.commit()
    logger.info(f"Created {len(templates)} campaign templates")


def run_migration():
    """Run the migration process"""
    with app.app_context():
        try:
            # Migrate the tables
            migrate_templates()
            migrate_campaigns()
            migrate_campaign_messages()
            migrate_campaign_recipients()
            migrate_sent_campaign_messages()
            
            # Create default templates
            create_campaign_templates()
            
            logger.info("Migration completed successfully")
            return True
        except Exception as e:
            logger.error(f"Migration failed: {str(e)}")
            return False


if __name__ == '__main__':
    run_migration()
