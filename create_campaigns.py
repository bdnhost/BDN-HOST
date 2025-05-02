#!/usr/bin/env python
"""
Create three active campaigns for the three business domains:
1. Real Estate
2. Web Development
3. Training/Education

This script creates complete campaigns with messages and templates.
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

def create_real_estate_campaign():
    """Create an active real estate campaign"""
    print("Creating Real Estate Campaign...")
    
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
            print("Error: No suitable template found for real estate campaign")
            return None
    
    # Create the campaign
    campaign = Campaign(
        name="קמפיין נדל\"ן אביב 2025",
        description="קמפיין לשיווק נכסים בגליל המערבי - עונת האביב",
        campaign_type=CampaignType.REAL_ESTATE,
        status=CampaignStatus.ACTIVE,
        scheduled_start=datetime.now(),
        scheduled_end=datetime.now() + timedelta(days=30),
        template_id=template.id,
        sender_number="0532062346",  # Use the correct sender number
        audience_filter={"business_categories": ["real_estate", "general"]},
        frequency_type="weekly",
        recurring_days=json.dumps([0, 2, 4]),  # Monday, Wednesday, Friday
        time_of_day="10:00",
        max_recipients_per_batch=20,
        min_delay_between_messages=5,
        active_hours_start=9,
        active_hours_end=20,
        target_segment="both",  # Send to both leads and customers
        lead_status_filter=json.dumps(["new", "contacted", "qualified"]),
        interest_level_filter=json.dumps({"min": 3, "max": 5}),  # Higher interest leads
        is_test=False
    )
    
    # Initialize tracking data
    campaign.initialize_tracking_data()
    
    # Create follow-up message templates if needed
    follow_up_template = Template.query.filter_by(
        name="פרטי נכס נדל\"ן"
    ).first()
    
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
        custom_variables=json.dumps({"website_url": "https://nadlanbkfar.top"})
    )
    db.session.add(initial_message)
    
    # Add follow-up message
    if follow_up_template:
        follow_up = CampaignMessage(
            campaign_id=campaign.id,
            template_id=follow_up_template.id,
            message_type=CampaignMessageType.FOLLOW_UP,
            sequence_order=1,
            delay_hours=48,  # 2 days later
            is_active=True,
            target_audience="all",
            response_required=True,  # Wait for response before sending
            custom_variables=json.dumps({
                "מיקום": "כפר ורדים",
                "תיאור_נכס": "4 חדרים עם גינה",
                "מחיר": "1,650,000₪",
                "ticket_id": "RE-{{id}}"
            })
        )
        db.session.add(follow_up)
    
    # Add recipients by filtering leads and customers with matching business category
    leads = Lead.query.filter_by(business_category="real_estate").all()
    added_recipients = 0
    
    for lead in leads:
        if lead.phone_number_id:
            # Add as recipient
            recipient = CampaignRecipient(
                campaign_id=campaign.id,
                phone_number_id=lead.phone_number_id,
                lead_id=lead.id,
                status="pending",
                custom_fields=json.dumps({"name": lead.name or "לקוח"})
            )
            db.session.add(recipient)
            added_recipients += 1
    
    print(f"  Added {added_recipients} recipients to the real estate campaign")
    return campaign

def create_web_development_campaign():
    """Create an active web development campaign"""
    print("Creating Web Development Campaign...")
    
    # Find the appropriate template
    template = Template.query.filter_by(
        business_category='web_development',
        is_campaign_template=True
    ).first()
    
    if not template:
        print("Warning: No web development campaign template found. Using a generic one.")
        template = Template.query.filter_by(name="פיתוח אתרים - ברוכים הבאים").first() 
        if not template:
            template = Template.query.filter_by(category='web_development').first()
        if not template:
            print("Error: No suitable template found for web development campaign")
            return None
    
    # Create the campaign
    campaign = Campaign(
        name="קמפיין פיתוח אתרים - פתרונות AI",
        description="קמפיין לשיווק שירותי פיתוח אתרים משולבי בינה מלאכותית",
        campaign_type=CampaignType.WEB_DEVELOPMENT,
        status=CampaignStatus.ACTIVE,
        scheduled_start=datetime.now(),
        scheduled_end=datetime.now() + timedelta(days=45),  # 45-day campaign
        template_id=template.id,
        sender_number="0532062346",  # Use the correct sender number
        audience_filter={"business_categories": ["web_development", "general"]},
        frequency_type="weekly",
        recurring_days=json.dumps([1, 3]),  # Tuesday, Thursday
        time_of_day="12:30",
        max_recipients_per_batch=15,
        min_delay_between_messages=10,
        active_hours_start=10,
        active_hours_end=19,
        target_segment="both",  # Send to both leads and customers
        lead_status_filter=json.dumps(["new", "contacted"]), 
        interest_level_filter=json.dumps({"min": 2, "max": 5}),  # Include more potential leads
        is_test=False
    )
    
    # Initialize tracking data
    campaign.initialize_tracking_data()
    
    # Create follow-up message templates if needed
    follow_up_template = Template.query.filter_by(
        name="AI Project Response"
    ).first()
    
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
        custom_variables=json.dumps({"website_url": "https://bdnhost.net"})
    )
    db.session.add(initial_message)
    
    # Add follow-up message
    if follow_up_template:
        follow_up = CampaignMessage(
            campaign_id=campaign.id,
            template_id=follow_up_template.id,
            message_type=CampaignMessageType.FOLLOW_UP,
            sequence_order=1,
            delay_hours=72,  # 3 days later
            is_active=True,
            target_audience="all",
            response_required=False,  # Don't wait for response
            custom_variables=json.dumps({
                "specific_technology": "GPT & LLMs",
                "ticket_id": "WD-{{id}}"
            })
        )
        db.session.add(follow_up)
    
    # Add recipients by filtering leads and customers with matching business category
    leads = Lead.query.filter_by(business_category="web_development").all()
    added_recipients = 0
    
    for lead in leads:
        if lead.phone_number_id:
            # Add as recipient
            recipient = CampaignRecipient(
                campaign_id=campaign.id,
                phone_number_id=lead.phone_number_id,
                lead_id=lead.id,
                status="pending",
                custom_fields=json.dumps({"name": lead.name or "לקוח"})
            )
            db.session.add(recipient)
            added_recipients += 1
    
    print(f"  Added {added_recipients} recipients to the web development campaign")
    return campaign

def create_education_campaign():
    """Create an active education/training campaign"""
    print("Creating Education/Training Campaign...")
    
    # Find the appropriate template
    template = Template.query.filter_by(
        business_category='education',
        is_campaign_template=True
    ).first()
    
    if not template:
        print("Warning: No education campaign template found. Using a generic one.")
        template = Template.query.filter_by(name="הדרכות - ברוכים הבאים").first()
        if not template:
            template = Template.query.filter_by(category='education').first()
        if not template:
            print("Error: No suitable template found for education campaign")
            return None
    
    # Create the campaign
    campaign = Campaign(
        name="קמפיין קורסי בינה מלאכותית 2025",
        description="קמפיין לשיווק קורסי וסדנאות יצירה עם כלי בינה מלאכותית",
        campaign_type=CampaignType.EDUCATION,
        status=CampaignStatus.ACTIVE,
        scheduled_start=datetime.now(),
        scheduled_end=datetime.now() + timedelta(days=60),  # 60-day campaign
        template_id=template.id,
        sender_number="0532062346",  # Use the correct sender number
        audience_filter={"business_categories": ["education", "general"]},
        frequency_type="weekly",
        recurring_days=json.dumps([0, 4]),  # Monday, Friday
        time_of_day="16:00",
        max_recipients_per_batch=25,
        min_delay_between_messages=3,
        active_hours_start=10,
        active_hours_end=21,
        target_segment="both",  # Send to both leads and customers
        lead_status_filter=json.dumps(["new", "contacted", "qualified"]),
        interest_level_filter=json.dumps({"min": 2, "max": 5}),
        is_test=False
    )
    
    # Initialize tracking data
    campaign.initialize_tracking_data()
    
    # Create follow-up message templates if needed
    follow_up_template = Template.query.filter_by(
        name="מידע על קורס"
    ).first()
    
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
        custom_variables=json.dumps({"course": "כלי AI למתחילים", "website_url": "https://yaaqovbaydani.top"})
    )
    db.session.add(initial_message)
    
    # Add follow-up message
    if follow_up_template:
        follow_up = CampaignMessage(
            campaign_id=campaign.id,
            template_id=follow_up_template.id,
            message_type=CampaignMessageType.FOLLOW_UP,
            sequence_order=1,
            delay_hours=24,  # 1 day later
            is_active=True,
            target_audience="all",
            response_required=False,
            custom_variables=json.dumps({
                "קורס": "סדנת AI ליצירת תוכן ויזואלי",
                "תאריך": "15.06.2025",
                "מחיר": "750₪",
                "ticket_id": "EDU-{{id}}"
            })
        )
        db.session.add(follow_up)
    
    # Add a reminder message
    if follow_up_template:
        reminder = CampaignMessage(
            campaign_id=campaign.id,
            template_id=follow_up_template.id,
            message_type=CampaignMessageType.REMINDER,
            sequence_order=2,
            delay_hours=72,  # 3 days after follow-up
            is_active=True,
            target_audience="all",
            response_required=False,
            custom_variables=json.dumps({
                "קורס": "הדרכת שימוש ב-Midjourney ו-DALL-E",
                "תאריך": "10.07.2025",
                "מחיר": "550₪",
                "ticket_id": "EDU-MID-{{id}}"
            })
        )
        db.session.add(reminder)
    
    # Add recipients by filtering leads and customers with matching business category
    # First try with education specific
    leads = Lead.query.filter_by(business_category="education").all()
    added_recipients = 0
    
    # If no specific leads found, use general ones too
    if not leads:
        leads = Lead.query.filter_by(business_category="general").all()
    
    for lead in leads:
        if lead.phone_number_id:
            # Add as recipient
            recipient = CampaignRecipient(
                campaign_id=campaign.id,
                phone_number_id=lead.phone_number_id,
                lead_id=lead.id,
                status="pending",
                custom_fields=json.dumps({"name": lead.name or "לקוח"})
            )
            db.session.add(recipient)
            added_recipients += 1
    
    print(f"  Added {added_recipients} recipients to the education campaign")
    return campaign

def main():
    """Main function to create all three campaigns"""
    print("Starting campaign creation process")
    
    with app.app_context():
        try:
            # Create all three campaigns
            real_estate = create_real_estate_campaign()
            web_dev = create_web_development_campaign()
            education = create_education_campaign()
            
            # Commit all changes to the database
            db.session.commit()
            
            # Report successful creation
            print("\nCampaigns created successfully:")
            if real_estate:
                print(f"  - Real Estate: {real_estate.name} (ID: {real_estate.id})")
            if web_dev:
                print(f"  - Web Development: {web_dev.name} (ID: {web_dev.id})")
            if education:
                print(f"  - Education: {education.name} (ID: {education.id})")
            
            return 0
            
        except Exception as e:
            db.session.rollback()
            print(f"Error creating campaigns: {str(e)}")
            import traceback
            traceback.print_exc()
            return 1

if __name__ == "__main__":
    sys.exit(main())
