import logging
import uuid
from datetime import datetime, timedelta

from app import db
from models import APIKey

logger = logging.getLogger(__name__)


def generate_api_key(description, permissions=None, expires_at=None):
    """
    Generate a new API key for external website integration
    
    Args:
        description (str): Description of what this key is for
        permissions (list, optional): List of permissions this key has
        expires_at (datetime, optional): Expiration date, defaults to 1 year if not specified
        
    Returns:
        tuple: (api_key, api_key_object)
    """
    if not expires_at:
        expires_at = datetime.utcnow() + timedelta(days=365)  # Default to 1 year
        
    if not permissions:
        permissions = ['read']
        
    # Generate a unique API key
    api_key = str(uuid.uuid4())
    
    # Create the API key record
    key = APIKey(
        key=api_key,
        description=description,
        permissions=permissions,
        expires_at=expires_at,
        created_at=datetime.utcnow(),
        last_used_at=None,
        is_active=True
    )
    
    db.session.add(key)
    db.session.commit()
    
    logger.info(f"Generated new API key: {key.id} for {description}")
    return api_key, key


def validate_api_key(api_key, required_permission=None):
    """
    Validate an API key and check if it has the required permission
    
    Args:
        api_key (str): The API key to validate
        required_permission (str, optional): Permission to check for
        
    Returns:
        APIKey: The key object if valid, None otherwise
    """
    if not api_key:
        return None
        
    # Find the key
    key = APIKey.query.filter_by(key=api_key, is_active=True).first()
    
    if not key:
        logger.warning(f"Invalid API key attempted: {api_key[:8]}...")
        return None
        
    # Check if expired
    if key.expires_at and key.expires_at < datetime.utcnow():
        logger.warning(f"Expired API key used: {key.id}")
        return None
        
    # Check permission if required
    if required_permission and required_permission not in key.permissions:
        logger.warning(f"API key {key.id} lacks permission: {required_permission}")
        return None
        
    # Update last used timestamp
    key.last_used_at = datetime.utcnow()
    db.session.commit()
    
    return key


def revoke_api_key(key_id):
    """
    Revoke an API key
    
    Args:
        key_id (int): The ID of the key to revoke
        
    Returns:
        bool: True if successful, False otherwise
    """
    key = APIKey.query.get(key_id)
    
    if not key:
        return False
        
    key.is_active = False
    db.session.commit()
    
    logger.info(f"Revoked API key: {key.id}")
    return True


def list_active_api_keys():
    """
    List all active API keys
    
    Returns:
        list: List of active APIKey objects
    """
    return APIKey.query.filter_by(is_active=True).all()
