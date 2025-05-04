#!/usr/bin/env python
"""Check if the real estate alerts campaign exists and create it if needed"""

from app import app, db
from models import Campaign, CampaignStatus
from create_alerts_campaign import create_property_alerts_campaign

with app.app_context():
    # Check if campaign exists
    campaign = Campaign.query.filter_by(campaign_type="real_estate_alerts").first()
    
    if campaign:
        print(f"Real estate alerts campaign exists with ID: {campaign.id}")
        print(f"Status: {campaign.status}")
        print(f"Name: {campaign.name}")
        print(f"Description: {campaign.description}")
        
        # Make sure it's active
        if campaign.status != CampaignStatus.ACTIVE:
            print(f"Campaign status is {campaign.status}, updating to ACTIVE")
            campaign.status = CampaignStatus.ACTIVE
            db.session.commit()
            print("Campaign activated successfully")
    else:
        print("No real estate alerts campaign found. Creating one...")
        new_campaign = create_property_alerts_campaign()
        if new_campaign:
            print(f"Created new alerts campaign with ID: {new_campaign.id}")
        else:
            print("Failed to create alerts campaign")
