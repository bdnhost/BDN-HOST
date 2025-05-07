#!/usr/bin/env python
"""
Check the latest messages in the database.

This script connects to the database and retrieves the most recent messages
to verify if new messages are being properly received.
"""

import os
import sys
from datetime import datetime, timedelta
from app import app, db
from models import Message, Thread, PhoneNumber

def check_latest_messages(hours=24):
    """
    Check messages received in the last specified hours.
    
    Args:
        hours (int): Number of hours to look back
    """
    # Get current time
    now = datetime.now()
    cutoff_time = now - timedelta(hours=hours)
    
    # Query recent messages
    with app.app_context():
        recent_messages = (Message.query
                          .filter(Message.sent_at >= cutoff_time)
                          .order_by(Message.sent_at.desc())
                          .limit(10)
                          .all())
        
        if not recent_messages:
            print(f"No messages found in the last {hours} hours.")
            return
        
        print(f"Found {len(recent_messages)} messages in the last {hours} hours:")
        print("\n" + "=" * 60)
        
        for msg in recent_messages:
            # Get thread and phone information
            thread = Thread.query.get(msg.thread_id)
            phone = None
            if thread:
                phone = PhoneNumber.query.get(thread.phone_number_id)
            
            phone_number = phone.number if phone else "Unknown"
            
            # Format and display message details
            print(f"TIME: {msg.sent_at.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"FROM: {phone_number}")
            print(f"TYPE: {'Incoming' if msg.direction == 'inbound' else 'Outgoing'}")
            print(f"CONTENT: {msg.content}")
            print(f"BUSINESS CATEGORY: {msg.business_category or 'Not categorized'}")
            print("=" * 60)

if __name__ == "__main__":
    # Default to 24 hours, but allow command line override
    hours = 24
    if len(sys.argv) > 1:
        try:
            hours = int(sys.argv[1])
        except ValueError:
            print(f"Invalid hours value: {sys.argv[1]}, using default of 24 hours")
    
    check_latest_messages(hours)