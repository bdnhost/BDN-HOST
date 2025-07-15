#!/usr/bin/env python3
"""
Emergency quote server to handle quote viewing when PostgreSQL is down
"""
import os
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

def create_emergency_db():
    """Create emergency SQLite database with quote data"""
    conn = sqlite3.connect('emergency_quotes.db')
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
    (quote_id, phone_number, message_id, business_category, content, total_amount, currency, status, valid_until, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        'Q20250715-Q1583O',
        '0544995151',
        344,
        'education',
        '''הצעת מחיר עבור הדרכות וחינוך:

• הדרכה פרטית - 200 ש"ח
• סדנה קבוצתית - 800 ש"ח  
• חבילת קורס מלאה - 1200 ש"ח

סה"כ: 2200 ש"ח
תוקף: 30 יום

ההצעה כוללת:
✓ חומרי לימוד
✓ תמיכה טכנית
✓ תעודת השלמה''',
        2200.0,
        'ILS',
        'pending',
        valid_until,
        datetime.now()
    ))
    
    conn.commit()
    conn.close()
    logger.info("Emergency database created with quote Q20250715-Q1583O")

class EmergencyQuote:
    """Simple quote class for emergency use"""
    def __init__(self, quote_data):
        self.quote_id = quote_data[1]
        self.phone_number = quote_data[2]
        self.message_id = quote_data[3]
        self.business_category = quote_data[4]
        self.content = quote_data[5]
        self.total_amount = quote_data[6]
        self.currency = quote_data[7]
        self.status = quote_data[8]
        self.created_at = datetime.fromisoformat(quote_data[9]) if quote_data[9] else datetime.now()
        self.valid_until = datetime.fromisoformat(quote_data[10]) if quote_data[10] else datetime.now() + timedelta(days=30)
        
    def is_expired(self):
        return datetime.now() > self.valid_until

@app.route('/quote/<quote_id>')
def view_quote(quote_id):
    """View quote with emergency database"""
    try:
        conn = sqlite3.connect('emergency_quotes.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM price_quote WHERE quote_id = ?', (quote_id,))
        quote_data = cursor.fetchone()
        
        if not quote_data:
            return jsonify({
                'status': 'not_found',
                'message': f'Path quote/{quote_id} not found',
                'timestamp': datetime.utcnow().isoformat()
            }), 404
        
        quote = EmergencyQuote(quote_data)
        
        # Check if expired
        if quote.is_expired():
            cursor.execute('UPDATE price_quote SET status = ? WHERE quote_id = ?', ('expired', quote_id))
            conn.commit()
            quote.status = 'expired'
        
        conn.close()
        
        return render_template('view_quote.html', quote=quote)
        
    except Exception as e:
        logger.error(f"Error viewing quote {quote_id}: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error loading quote: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

@app.route('/quote/<quote_id>/approve', methods=['POST'])
def approve_quote(quote_id):
    """Approve quote"""
    try:
        conn = sqlite3.connect('emergency_quotes.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM price_quote WHERE quote_id = ?', (quote_id,))
        quote_data = cursor.fetchone()
        
        if not quote_data:
            return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
        
        cursor.execute('UPDATE price_quote SET status = ? WHERE quote_id = ?', ('approved', quote_id))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'הצעת המחיר אושרה בהצלחה!'})
        
    except Exception as e:
        logger.error(f"Error approving quote {quote_id}: {str(e)}")
        return jsonify({'success': False, 'message': f'שגיאה באישור הצעת המחיר: {str(e)}'})

@app.route('/quote/<quote_id>/decline', methods=['POST'])
def decline_quote(quote_id):
    """Decline quote"""
    try:
        conn = sqlite3.connect('emergency_quotes.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM price_quote WHERE quote_id = ?', (quote_id,))
        quote_data = cursor.fetchone()
        
        if not quote_data:
            return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
        
        cursor.execute('UPDATE price_quote SET status = ? WHERE quote_id = ?', ('declined', quote_id))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'הצעת המחיר נדחתה.'})
        
    except Exception as e:
        logger.error(f"Error declining quote {quote_id}: {str(e)}")
        return jsonify({'success': False, 'message': f'שגיאה בדחיית הצעת המחיר: {str(e)}'})

@app.route('/status')
def status():
    """Status check"""
    return jsonify({
        'status': 'emergency_active',
        'message': 'Emergency quote server is running',
        'timestamp': datetime.utcnow().isoformat()
    })

if __name__ == '__main__':
    create_emergency_db()
    app.run(host='0.0.0.0', port=5001, debug=True)