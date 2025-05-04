#!/usr/bin/env python
"""Create or update N8N webhook configuration"""

import os
import json
from app import app, db
from models import Setting

def create_n8n_webhook():
    """Create or update N8N webhook in the database settings"""
    with app.app_context():
        # Default test N8N webhook URL if none is provided - restore the previous URL
        n8n_url = os.environ.get('N8N_WEBHOOK_URL') or 'https://841a-2a02-14f-177-c29b-3048-1222-2312-1fb9.ngrok-free.app/webhook/sms-test'
        
        # Check if setting exists
        setting = Setting.query.filter_by(key='sms_webhooks').first()
        
        # Current webhooks
        webhooks = {}
        if setting and setting.value:
            try:
                webhooks = json.loads(setting.value)
                print(f"Current webhooks: {json.dumps(webhooks, indent=2)}")
            except json.JSONDecodeError:
                print("Invalid JSON in webhook settings")
        
        # Add or update N8N webhook
        webhooks['n8n_integration'] = {
            "name": "N8N Integration",
            "url": n8n_url,
            "enabled": True,
            "events": ["message_received", "message_sent", "message_analyzed"],
            "auth_type": None
        }
        
        # Save setting
        if setting:
            setting.value = json.dumps(webhooks)
        else:
            setting = Setting(key='sms_webhooks', value=json.dumps(webhooks))
            db.session.add(setting)
            
        db.session.commit()
        print(f"N8N webhook configured with URL: {n8n_url}")
        print(f"Updated webhooks: {json.dumps(webhooks, indent=2)}")
        
        return webhooks

if __name__ == '__main__':
    create_n8n_webhook()