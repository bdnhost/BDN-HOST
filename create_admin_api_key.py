#!/usr/bin/env python
"""Create an admin API key with all permissions"""

import sys
from app import app, db
from models import APIKey

def create_admin_api_key():
    """Create an admin API key with all permissions"""
    with app.app_context():
        # Check if admin key already exists
        existing = APIKey.query.filter_by(name='Admin API Key').first()
        if existing:
            print(f"Admin API key already exists: {existing.key}")
            return existing.key
            
        # Create new key with all permissions
        api_key = APIKey(
            name='Admin API Key',
            key='admin_api_key_all_permissions',
            permissions='admin,send_sms,receive_sms,view_templates,webhook_management',
            source='system'
        )
        db.session.add(api_key)
        db.session.commit()
        
        print(f"Created new admin API key: {api_key.key}")
        return api_key.key

if __name__ == '__main__':
    create_admin_api_key()