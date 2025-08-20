#!/usr/bin/env python3
"""
Test Duplicate Phone Detection
בדיקת זיהוי כפולי טלפון
"""

import sys
sys.path.append('.')

from app import app, db
from models import Lead, Customer, PhoneNumber
from collections import Counter

with app.app_context():
    print("🔍 בדיקת מספרי טלפון כפולים")
    print("="*50)
    
    # Get all phone numbers from leads and customers
    all_phones = []
    
    leads = Lead.query.join(PhoneNumber).filter(Lead.phone_number_id == PhoneNumber.id).all()
    customers = Customer.query.join(PhoneNumber).filter(Customer.phone_number_id == PhoneNumber.id).all()
    
    print(f"📱 לידים עם טלפון: {len(leads)}")
    print(f"📱 לקוחות עם טלפון: {len(customers)}")
    
    # Collect phone numbers
    for lead in leads:
        if lead.phone_number:
            all_phones.append(lead.phone_number.number)
    
    for customer in customers:
        if customer.phone_number:
            all_phones.append(customer.phone_number.number)
    
    # Count duplicates
    phone_counts = Counter(all_phones)
    duplicates = {phone: count for phone, count in phone_counts.items() if count > 1}
    
    print(f"📊 סך הכל מספרי טלפון: {len(all_phones)}")
    print(f"🔴 מספרים כפולים: {len(duplicates)}")
    
    if duplicates:
        print("\n🔍 מספרים כפולים:")
        for phone, count in sorted(duplicates.items()):
            print(f"  {phone}: {count} פעמים")
            
            # Show which entities have this phone
            leads_with_phone = [l for l in leads if l.phone_number and l.phone_number.number == phone]
            customers_with_phone = [c for c in customers if c.phone_number and c.phone_number.number == phone]
            
            if leads_with_phone:
                print(f"    לידים: {[f'{l.id}({l.name})' for l in leads_with_phone]}")
            if customers_with_phone:
                print(f"    לקוחות: {[f'{c.id}({c.name})' for c in customers_with_phone]}")
    else:
        print("✅ לא נמצאו מספרי טלפון כפולים")
    
    print("\n" + "="*50)
    print("✅ בדיקה הושלמה")