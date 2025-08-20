#!/usr/bin/env python3
"""
Test Simple Recipients Addition
בדיקת הוספת נמענים פשוטה
"""

import sys
import os
sys.path.append('.')

from app import app, db
from models import Lead, Customer, PhoneNumber, Campaign, CampaignRecipient
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def test_simple_recipients():
    """בדיקת הוספת נמענים פשוטה"""
    with app.app_context():
        try:
            print("="*70)
            print("🧪 בדיקת הוספת נמענים פשוטה")
            print("="*70)
            
            # בדיקת לידים עם מספרי טלפון
            leads_with_phones = Lead.query.join(PhoneNumber).filter(Lead.phone_number_id == PhoneNumber.id).limit(5).all()
            print(f"✅ לידים עם טלפונים: {len(leads_with_phones)}")
            
            for lead in leads_with_phones:
                print(f"  - ליד {lead.id}: {lead.name} | {lead.phone_number.number if lead.phone_number else 'אין טלפון'}")
            
            # בדיקת לקוחות עם מספרי טלפון
            customers_with_phones = Customer.query.join(PhoneNumber).filter(Customer.phone_number_id == PhoneNumber.id).limit(5).all()
            print(f"✅ לקוחות עם טלפונים: {len(customers_with_phones)}")
            
            for customer in customers_with_phones:
                print(f"  - לקוח {customer.id}: {customer.name} | {customer.phone_number.number if customer.phone_number else 'אין טלפון'}")
            
            # בדיקת קמפיין 33
            campaign = Campaign.query.get(33)
            if campaign:
                print(f"✅ קמפיין 33: {campaign.name}")
                recipients_count = CampaignRecipient.query.filter_by(campaign_id=33).count()
                print(f"  - נמענים קיימים: {recipients_count}")
            else:
                print("❌ קמפיין 33 לא נמצא")
            
            print("\n" + "="*70)
            print("✅ בדיקה הושלמה בהצלחה")
            print("="*70)
            
        except Exception as e:
            print(f"❌ שגיאה בבדיקה: {e}")
            logger.error(f"Error in test_simple_recipients: {str(e)}", exc_info=True)

def test_add_individual_leads():
    """בדיקת הוספת לידים בודדים"""
    with app.app_context():
        try:
            print("\n" + "="*70)
            print("🧪 בדיקת הוספת לידים בודדים")
            print("="*70)
            
            from services.campaign_service import add_individual_leads_to_campaign
            
            # קבלת לידים עם טלפון
            leads = Lead.query.join(PhoneNumber).filter(Lead.phone_number_id == PhoneNumber.id).limit(3).all()
            if not leads:
                print("❌ אין לידים עם טלפון לבדיקה")
                return
            
            lead_ids = [lead.id for lead in leads]
            print(f"📋 מנסה להוסיף לידים: {lead_ids}")
            
            # הוספה לקמפיין 33
            added_count = add_individual_leads_to_campaign(33, lead_ids)
            print(f"✅ נוספו {added_count} לידים לקמפיין 33")
            
        except Exception as e:
            print(f"❌ שגיאה בהוספת לידים: {e}")
            logger.error(f"Error in test_add_individual_leads: {str(e)}", exc_info=True)

def main():
    """פונקציה ראשית"""
    print("🚀 התחלת בדיקת הוספת נמענים פשוטה")
    test_simple_recipients()
    test_add_individual_leads()
    print("\n🏁 בדיקה הושלמה")

if __name__ == "__main__":
    main()