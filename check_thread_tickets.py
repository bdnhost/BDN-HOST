#!/usr/bin/env python
"""Check thread ticket IDs in the database"""

import sys
from app import app, db
from models import Thread, Message

def check_thread_tickets():
    """Check thread ticket IDs in the database"""
    with app.app_context():
        # Get all threads with ticket IDs
        threads = Thread.query.filter(Thread.ticket_id != None).all()
        
        print(f"Found {len(threads)} threads with ticket IDs:")
        for thread in threads:
            print(f"\nThread #{thread.id}")
            print(f"  Ticket ID: {thread.ticket_id}")
            print(f"  Phone: {thread.phone_number.number if thread.phone_number else 'unknown'}")
            print(f"  Status: {thread.status}")
            
            # Get messages for this thread
            messages = Message.query.filter_by(thread_id=thread.id).order_by(Message.id.desc()).limit(3).all()
            print(f"  Recent messages ({len(messages)}):")  
            for msg in messages:
                print(f"    - {msg.direction}: {msg.content[:50]}{'...' if len(msg.content) > 50 else ''}")
                print(f"      Business category: {msg.business_category or 'None'}")

if __name__ == '__main__':
    check_thread_tickets()