#!/usr/bin/env python3
"""
Test script to verify tax calculation in price quotes
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Message, PhoneNumber, Customer, Brand
from services.price_quote_service import PriceQuoteService
from datetime import datetime
import json

def test_tax_calculation():
    """Test tax calculation for a simple quote"""
    
    with app.app_context():
        # Create test phone number
        phone = PhoneNumber.query.filter_by(number="0544995151").first()
        if not phone:
            phone = PhoneNumber(number="0544995151", is_active=True)
            db.session.add(phone)
            db.session.commit()
        
        # Create test message
        message = Message(
            sender_id=phone.id,
            content="תן לי הצעת מחיר להערכת שווי דירה",
            business_category="real_estate",
            intent="price_inquiry"
        )
        db.session.add(message)
        db.session.commit()
        
        # Create quote service
        quote_service = PriceQuoteService()
        
        # Generate quote
        quote_id = quote_service.create_quote(message)
        print(f"Created quote: {quote_id}")
        
        # Get quote details
        if quote_id:
            from models import PriceQuote
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if quote:
                print(f"Quote content: {json.dumps(quote.content, indent=2, ensure_ascii=False)}")
                print(f"Total amount: {quote.total_amount}")
                
                # Calculate expected values
                if quote.content:
                    subtotal = quote.content.get('subtotal', 0)
                    tax_rate = quote.content.get('tax_rate', 17)
                    tax_amount = quote.content.get('tax_amount', 0)
                    discount = quote.content.get('discount', 0)
                    
                    print(f"Subtotal: {subtotal}")
                    print(f"Tax rate: {tax_rate}%")
                    print(f"Tax amount: {tax_amount}")
                    print(f"Discount: {discount}")
                    
                    # Check calculations
                    if discount > 0:
                        expected_tax = (subtotal - discount) * (tax_rate / 100.0)
                        expected_total = (subtotal - discount) + expected_tax
                    else:
                        expected_tax = subtotal * (tax_rate / 100.0)
                        expected_total = subtotal + expected_tax
                    
                    print(f"Expected tax: {expected_tax}")
                    print(f"Expected total: {expected_total}")
                    print(f"Actual total: {quote.total_amount}")
                    
                    # Verify calculations
                    if abs(tax_amount - expected_tax) < 0.01:
                        print("✅ Tax calculation is correct!")
                    else:
                        print("❌ Tax calculation is incorrect!")
                    
                    if abs(quote.total_amount - expected_total) < 0.01:
                        print("✅ Total calculation is correct!")
                    else:
                        print("❌ Total calculation is incorrect!")
        
        return quote_id

if __name__ == '__main__':
    quote_id = test_tax_calculation()
    print(f"\nTest completed. Quote ID: {quote_id}")