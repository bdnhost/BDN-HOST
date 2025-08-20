#!/usr/bin/env python3
import sys
sys.path.append('.')

from app import app, db
from models import Lead, Customer, PhoneNumber, Campaign, CampaignRecipient

with app.app_context():
    print("📊 בדיקת מידע לידים והוספת נמענים")
    
    # לידים עם טלפון
    leads = Lead.query.join(PhoneNumber).filter(Lead.phone_number_id == PhoneNumber.id).limit(5).all()
    print(f"לידים עם טלפון: {len(leads)}")
    
    for lead in leads:
        print(f"  ליד {lead.id}: {lead.name} | {lead.phone_number.number}")
    
    # לקוחות עם טלפון  
    customers = Customer.query.join(PhoneNumber).filter(Customer.phone_number_id == PhoneNumber.id).limit(5).all()
    print(f"לקוחות עם טלפון: {len(customers)}")
    
    for customer in customers:
        print(f"  לקוח {customer.id}: {customer.name} | {customer.phone_number.number}")
    
    # קמפיין 33
    campaign = Campaign.query.get(33)
    if campaign:
        recipients = CampaignRecipient.query.filter_by(campaign_id=33).count()
        print(f"קמפיין 33: {recipients} נמענים")
    
    print("✅ בדיקה הושלמה")