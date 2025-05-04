#!/usr/bin/env python
"""Check message attributes"""

from app import app, db
from models import Message

def check_message_attributes():
    """Check message attributes to determine sorting field"""
    with app.app_context():
        message = Message.query.first()
        if message:
            print("Message attributes:")
            for attr in dir(message):
                if not attr.startswith('_') and attr != 'metadata':
                    print(f"  {attr}")
        else:
            print("No messages found in database")

if __name__ == '__main__':
    check_message_attributes()