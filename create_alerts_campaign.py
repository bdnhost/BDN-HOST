#!/usr/bin/env python
"""
Create a real estate alerts campaign for property alerts.

This script creates a campaign specifically for property alerts to complete
the integration with the real estate website.
"""
import os
import sys
from datetime import datetime, timedelta
import json

from app import app, db
from models import (
    Campaign, CampaignMessage, Template, Lead, Customer, PhoneNumber,
    CampaignRecipient, CampaignType, CampaignStatus, CampaignMessageType
)

def create_property_alerts_campaign():
    """Create an active real estate alerts campaign"""
    print("Creating Real Estate Alerts Campaign...")
    
    # Find the appropriate template
    template = Template.query.filter_by(
        business_category='real_estate',
        is_campaign_template=True
    ).first()
    
    if not template:
        print("Warning: No real estate campaign template found. Using a generic one.")
        template = Template.query.filter_by(name="נדל\"ן - ברוכים הבאים").first() 
        if not template:
            template = Template.query.filter_by(category='real_estate').first()
        if not template:
            print("Error: No suitable template found for real estate alerts campaign")
            return None
    
    # Create the campaign
    campaign = Campaign(
        name="התראות נכסים חדשים",
        description="קמפיין לשליחת התראות על נכסים חדשים לפי העדפות הלקוח",
        campaign_type="real_estate_alerts",  # Special type for property alerts
        status=CampaignStatus.ACTIVE,
        scheduled_start=datetime.now(),
        scheduled_end=datetime.now() + timedelta(days=365),  # Long-running campaign
        template_id=template.id,
        sender_number="0532062346",  # Use the correct sender number
        audience_filter={"alert_subscriptions": ["new_properties"]},
        frequency_type="immediate",  # Send immediately when triggered
        time_of_day="10:00",  # Default time for scheduled alerts
        max_recipients_per_batch=50,
        min_delay_between_messages=1,
        active_hours_start=8,
        active_hours_end=22,  # Wider window for alerts
        target_segment="both",  # Send to both leads and customers
        is_test=False
    )
    
    # Initialize tracking data
    campaign.tracking_data = json.dumps({
        "messages_sent": 0,
        "delivered": 0,
        "failed": 0,
        "responses_received": 0,
        "conversion_rate": 0,
        "opt_outs": 0,
        "opens": 0,
        "clicks": 0,
        "recipient_segments": {
            "leads": 0,
            "customers": 0,
            "real_estate": 0,
            "web_development": 0,
            "education": 0,
            "general": 0
        },
        "status_history": []
    })
    
    # Save the campaign
    db.session.add(campaign)
    db.session.flush()  # Get the ID without committing
    
    # Create campaign messages
    initial_message = CampaignMessage(
        campaign_id=campaign.id,
        template_id=template.id,
        message_type=CampaignMessageType.INITIAL,
        sequence_order=0,
        delay_hours=0,
        is_active=True,
        target_audience="all",
        custom_variables=json.dumps({
            "website_url": "https://nadlanbkfar.top",
            "contact_phone": "0544995151"
        })
    )
    db.session.add(initial_message)
    
    db.session.commit()
    print(f"Created Real Estate Alerts Campaign with ID: {campaign.id}")
    return campaign

def main():
    """Main function to create the campaign"""
    with app.app_context():
        try:
            # Check if the campaign already exists
            existing = Campaign.query.filter_by(campaign_type="real_estate_alerts").first()
            if existing:
                print(f"Real Estate Alerts campaign already exists with ID: {existing.id}")
                return
                
            # Create the campaign
            campaign = create_property_alerts_campaign()
            if campaign:
                print("Successfully created the real estate alerts campaign.")
            else:
                print("Failed to create the campaign.")
        except Exception as e:
            print(f"Error creating campaigns: {str(e)}")
            db.session.rollback()
            raise

if __name__ == "__main__":
    main()
