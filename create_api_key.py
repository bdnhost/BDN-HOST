#!/usr/bin/env python
"""Create a new API key with permissions for testing"""

import sys
from app import app, db
from models import APIKey

def create_test_api_key():
    """Create a new API key for testing with full permissions"""
    with app.app_context():
        # Check if test key already exists
        existing = APIKey.query.filter_by(name='Test API Key').first()
        if existing:
            print(f"Test API key already exists: {existing.key}")
            return existing.key
            
        # Create new key with all permissions
        api_key = APIKey(
            name='Test API Key',
            key='test_api_key_12345',
            permissions='send_sms,receive_sms,view_templates,webhook_management'
        )
        db.session.add(api_key)
        db.session.commit()
        
        print(f"Created new API key: {api_key.key}")
        return api_key.key

if __name__ == '__main__':
    create_test_api_key()