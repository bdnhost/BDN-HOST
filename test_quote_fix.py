#!/usr/bin/env python3
"""
Test script to fix the quote system
"""
import os
import sqlite3
import json
from datetime import datetime, timedelta

# Create a test database
def create_test_db():
    conn = sqlite3.connect('test_quotes.db')
    cursor = conn.cursor()
    
    # Create the price_quote table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS price_quote (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quote_id TEXT UNIQUE NOT NULL,
        phone_number TEXT NOT NULL,
        message_id INTEGER,
        business_category TEXT,
        content TEXT,
        total_amount REAL,
        currency TEXT DEFAULT 'ILS',
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        valid_until TIMESTAMP,
        customer_id INTEGER,
        lead_id INTEGER
    )
    ''')
    
    # Insert the test quote
    valid_until = datetime.now() + timedelta(days=30)
    cursor.execute('''
    INSERT OR REPLACE INTO price_quote 
    (quote_id, phone_number, message_id, business_category, content, total_amount, currency, status, valid_until)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        'Q20250715-Q1583O',
        '0544995151',
        344,
        'education',
        'הצעת מחיר עבור הדרכה פרטית',
        2200.0,
        'ILS',
        'pending',
        valid_until
    ))
    
    conn.commit()
    conn.close()
    print("Test database created with quote Q20250715-Q1583O")

def test_quote_retrieval():
    """Test if we can retrieve the quote"""
    conn = sqlite3.connect('test_quotes.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM price_quote WHERE quote_id = ?', ('Q20250715-Q1583O',))
    quote = cursor.fetchone()
    
    if quote:
        print(f"Quote found: {quote}")
        return True
    else:
        print("Quote not found")
        return False
    
    conn.close()

if __name__ == "__main__":
    create_test_db()
    test_quote_retrieval()