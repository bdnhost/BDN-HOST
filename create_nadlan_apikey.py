# Script to create a new API key for the Nadlan BaKfar website
import sys
from datetime import datetime, timedelta
import uuid
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import Flask app and models
from app import db, app
from models import APIKey

# Prepare the flask context
with app.app_context():
    try:
        # Generate a unique API key
        api_key = str(uuid.uuid4())
        
        # Define permissions
        permissions = ['create_lead', 'send_sms', 'register_alerts', 'property_alerts']
        
        # Set expiration (1 year from now)
        expires_at = datetime.utcnow() + timedelta(days=365)
        
        # Create the API key record
        key = APIKey(
            key=api_key,
            name="אתר נדל\"ן בכפר", 
            source="website",
            type="client",
            permissions=permissions,
            business_category="real_estate",
            created_at=datetime.utcnow(),
            expires_at=expires_at,
            last_used_at=None,
            is_active=True
        )
        
        db.session.add(key)
        db.session.commit()
        
        # Print API key details
        print("\n=== API Key Created Successfully ===\n")
        print(f"Key ID: {key.id}")
        print(f"API Key: {api_key}")
        print(f"Name: {key.name}")
        print(f"Permissions: {permissions}")
        print(f"Expires: {expires_at.strftime('%Y-%m-%d')}")
        print(f"Base URL: https://ai-message-analytics-yaaqovb.replit.app/api/integration")
        print("\nIMPORTANT: This is the only time the API key will be shown. Please save it securely.\n")
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating API key: {str(e)}")
        print(f"Error: {str(e)}")
        sys.exit(1)
