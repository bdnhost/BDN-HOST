#!/usr/bin/env python
"""Check for recent alert registrations in the lead database"""

from app import app, db
from models import Lead, Customer, Campaign, CampaignRecipient
from datetime import datetime, timedelta
import json

with app.app_context():
    # Look for leads with property alerts in the last hour
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    
    # First check campaign recipients
    alerts_campaign = Campaign.query.filter_by(campaign_type="real_estate_alerts").first()
    if alerts_campaign:
        # Check if CampaignRecipient has created_at or added_at field
        recent_recipients = CampaignRecipient.query.filter(
            CampaignRecipient.campaign_id == alerts_campaign.id
        ).all()
        
        # Filter manually based on available timestamp field
        if recent_recipients and len(recent_recipients) > 0:
            if hasattr(recent_recipients[0], 'created_at'):
                recent_recipients = [r for r in recent_recipients if r.created_at >= one_hour_ago]
            elif hasattr(recent_recipients[0], 'added_at'):
                recent_recipients = [r for r in recent_recipients if r.added_at >= one_hour_ago]
            else:
                print("Warning: CampaignRecipient has no timestamp field, showing all recipients")
        
        if recent_recipients:
            print(f"Found {len(recent_recipients)} recent registrations for property alerts:")
            for recipient in recent_recipients:
                lead = Lead.query.get(recipient.lead_id) if recipient.lead_id else None
                customer = Customer.query.get(recipient.customer_id) if recipient.customer_id else None
                
                if lead:
                    phone = lead.phone_number.number if lead.phone_number else 'Unknown'
                    timestamp = getattr(recipient, 'created_at', None) or getattr(recipient, 'added_at', 'Unknown time')
                    print(f"- Lead: {lead.name} ({phone}) - added at {timestamp}")
                elif customer:
                    phone = customer.phone_number.number if customer.phone_number else 'Unknown'
                    timestamp = getattr(recipient, 'created_at', None) or getattr(recipient, 'added_at', 'Unknown time')
                    print(f"- Customer: {customer.name} ({phone}) - added at {timestamp}")
        else:
            print("No recent property alert registrations found in campaign recipients")
    else:
        print("No property alerts campaign found")
    
    # Also check leads directly - look at all leads from the last 3 days
    three_days_ago = datetime.utcnow() - timedelta(days=3)
    recent_leads = Lead.query.filter(
        Lead.created_at >= three_days_ago
    ).all()
    
    # Filter those with property alert sources or custom fields manually
    property_alert_leads = []
    for lead in recent_leads:
        if lead.source and 'alert' in lead.source.lower():
            property_alert_leads.append(lead)
            continue
            
        if lead.custom_fields:
            try:
                custom_fields = lead.custom_fields
                if isinstance(custom_fields, str):
                    custom_fields = json.loads(custom_fields)
                
                if custom_fields and isinstance(custom_fields, dict) and 'property_criteria' in custom_fields:
                    property_alert_leads.append(lead)
            except:
                pass
    
    recent_leads = property_alert_leads
    
    if recent_leads:
        print(f"\nFound {len(recent_leads)} recent leads from alerts:")
        for lead in recent_leads:
            phone = lead.phone_number.number if lead.phone_number else 'Unknown'
            print(f"- {lead.name} ({phone}) - created at {lead.created_at}")
            if lead.custom_fields:
                try:
                    custom_fields = lead.custom_fields
                    if isinstance(custom_fields, str):
                        custom_fields = json.loads(custom_fields)
                    
                    if 'property_criteria' in custom_fields:
                        print(f"  Property criteria: {json.dumps(custom_fields['property_criteria'], ensure_ascii=False)}")
                except Exception as e:
                    print(f"  Error parsing custom fields: {str(e)}")
    else:
        print("\nNo recent leads from property alerts found")
