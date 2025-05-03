import logging
import secrets
from datetime import datetime, timedelta

from app import db
from models import APIKey

logger = logging.getLogger(__name__)


def generate_api_key(name, source, business_category=None, permissions=None, expiry_days=None, key_type='client'):
    """
    Generate a new API key for integration
    
    Args:
        name (str): Descriptive name for the API key
        source (str): Source system (website, mobile_app, etc)
        business_category (str, optional): Business category restriction
        permissions (list, optional): List of allowed operations
        expiry_days (int, optional): Number of days until key expires
        key_type (str): Type of key (client, admin, etc)
        
    Returns:
        tuple: (APIKey object, key_string)
    """
    # Generate a secure random key
    key_string = APIKey.generate_key()
    
    # Calculate expiry date if provided
    expires_at = None
    if expiry_days:
        expires_at = datetime.utcnow() + timedelta(days=expiry_days)
    
    # Create default permissions if not provided
    if not permissions:
        permissions = ['send_sms', 'receive_sms', 'create_lead']
    
    # Create the API key record
    api_key = APIKey(
        key=key_string,
        name=name,
        source=source,
        type=key_type,
        permissions=permissions,
        business_category=business_category,
        expires_at=expires_at,
        is_active=True
    )
    
    try:
        db.session.add(api_key)
        db.session.commit()
        logger.info(f"Created new API key: {name} for {source}")
        return api_key, key_string
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create API key: {str(e)}")
        raise


def validate_api_key(key_string):
    """
    Validate an API key and update its last_used_at timestamp
    
    Args:
        key_string (str): The API key to validate
        
    Returns:
        APIKey or None: The validated APIKey object or None if invalid
    """
    if not key_string:
        return None
        
    try:
        api_key = APIKey.query.filter_by(key=key_string, is_active=True).first()
        
        if not api_key:
            logger.warning(f"Invalid API key attempted: {key_string[:8]}...")
            return None
            
        # Check if expired
        if api_key.expires_at and api_key.expires_at < datetime.utcnow():
            logger.warning(f"Expired API key used: {api_key.name}")
            return None
            
        # Update last used timestamp
        api_key.last_used_at = datetime.utcnow()
        db.session.commit()
        
        return api_key
    except Exception as e:
        logger.error(f"Error validating API key: {str(e)}")
        db.session.rollback()
        return None


def get_api_key_permissions(key_string):
    """
    Get the permissions associated with an API key
    
    Args:
        key_string (str): The API key
        
    Returns:
        list or None: List of permissions or None if key is invalid
    """
    api_key = validate_api_key(key_string)
    if not api_key:
        return None
    
    return api_key.permissions


def revoke_api_key(key_id):
    """
    Revoke (deactivate) an API key
    
    Args:
        key_id (int): The ID of the API key to revoke
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        api_key = APIKey.query.get(key_id)
        if not api_key:
            logger.warning(f"Attempt to revoke non-existent API key ID: {key_id}")
            return False
            
        api_key.is_active = False
        db.session.commit()
        logger.info(f"Revoked API key: {api_key.name}")
        return True
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to revoke API key: {str(e)}")
        return False


def regenerate_api_key(key_id):
    """
    Regenerate an API key while preserving its settings
    
    Args:
        key_id (int): The ID of the API key to regenerate
        
    Returns:
        tuple or None: (APIKey object, new_key_string) or None if failed
    """
    try:
        api_key = APIKey.query.get(key_id)
        if not api_key:
            logger.warning(f"Attempt to regenerate non-existent API key ID: {key_id}")
            return None
            
        # Generate a new key string
        new_key_string = APIKey.generate_key()
        
        # Update the key
        api_key.key = new_key_string
        api_key.last_used_at = None  # Reset last used timestamp
        
        db.session.commit()
        logger.info(f"Regenerated API key: {api_key.name}")
        return api_key, new_key_string
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to regenerate API key: {str(e)}")
        return None


def list_active_api_keys(source=None, business_category=None):
    """
    List all active API keys, optionally filtered
    
    Args:
        source (str, optional): Filter by source
        business_category (str, optional): Filter by business category
        
    Returns:
        list: List of active APIKey objects
    """
    query = APIKey.query.filter_by(is_active=True)
    
    if source:
        query = query.filter_by(source=source)
    
    if business_category:
        query = query.filter_by(business_category=business_category)
    
    return query.all()
