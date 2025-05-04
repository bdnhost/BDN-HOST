from app import app, db
from models import Lead

with app.app_context():
    print('Recent leads:')
    recent_leads = db.session.query(Lead).order_by(Lead.created_at.desc()).limit(5).all()
    for lead in recent_leads:
        print(f'ID: {lead.id}, Name: {lead.name}, Phone: {lead.phone_number}, Created: {lead.created_at}, Source: {lead.source}, Category: {lead.business_category}')

    print('\nRecent property alert leads:')
    property_alert_leads = db.session.query(Lead).filter(Lead.source == 'website_property_alerts').order_by(Lead.created_at.desc()).limit(5).all()
    for lead in property_alert_leads:
        print(f'ID: {lead.id}, Name: {lead.name}, Phone: {lead.phone_number}, Created: {lead.created_at}, Source: {lead.source}, Category: {lead.business_category}')
        
        # Print custom fields if available
        if lead.custom_fields:
            try:
                if isinstance(lead.custom_fields, str):
                    import json
                    custom_fields = json.loads(lead.custom_fields)
                else:
                    custom_fields = lead.custom_fields
                print(f'  Property Criteria: {custom_fields.get("property_criteria", "None")}')
            except Exception as e:
                print(f'  Error parsing custom fields: {e}')
