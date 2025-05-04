from app import app, db
from models import Campaign, CampaignRecipient

with app.app_context():
    # Get any real estate alerts campaign
    alerts_campaign = db.session.query(Campaign).filter_by(campaign_type='real_estate_alerts').first()
    
    if alerts_campaign:
        print(f"\nProperty Alerts Campaign found:")
        print(f"ID: {alerts_campaign.id}, Name: {alerts_campaign.name}")
        print(f"Type: {alerts_campaign.campaign_type}, Status: {alerts_campaign.status}")
        
        # Get recipients in this campaign
        recipients = db.session.query(CampaignRecipient).filter_by(campaign_id=alerts_campaign.id).all()
        print(f"Recipients count: {len(recipients)}")
        
        # Show detailed recipient information
        for recipient in recipients:
            from models import Lead
            lead = db.session.query(Lead).filter_by(id=recipient.lead_id).first() if recipient.lead_id else None
            
            if lead:
                print(f"\nRecipient ID: {recipient.id}")
                print(f"Lead: {lead.name} ({lead.phone_number})")
                print(f"Added on: {recipient.created_at}")
                print(f"Source: {lead.source}")
    else:
        print("No property alerts campaign found.")
        
        # Show all campaigns for reference
        print("\nAvailable Campaigns:")
        campaigns = db.session.query(Campaign).all()
        for campaign in campaigns:
            print(f"ID: {campaign.id}, Name: {campaign.name}, Type: {campaign.campaign_type}")
