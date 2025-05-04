from app import db
import sqlalchemy.exc
from datetime import datetime
from models import Product
import string
import random


def generate_sku(category, length=6):
    """Generate a random SKU if none is provided"""
    prefix = category[:2].upper()
    chars = string.ascii_uppercase + string.digits
    random_chars = ''.join(random.choice(chars) for _ in range(length))
    return f"{prefix}-{random_chars}"


def create_product(name, price, category, business_category, is_service=False, description=None, sku=None):
    """Create a new product or service
    
    Args:
        name (str): Product name
        price (float): Product price
        category (str): Product category (real_estate, web_development, etc.)
        business_category (str): Business domain
        is_service (bool): Whether it's a service or physical product
        description (str): Product description
        sku (str): Stock keeping unit (optional)
    
    Returns:
        tuple: (Product object, error message)
    """
    try:
        if not name or not price:
            return None, "שם ומחיר הם שדות חובה"
            
        # Generate SKU if not provided
        if not sku:
            sku = generate_sku(category)
        
        # Create product
        product = Product(
            name=name,
            description=description,
            price=price,
            sku=sku,
            category=category,
            business_category=business_category,
            is_service=is_service,
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(product)
        db.session.commit()
        
        return product, None
    
    except sqlalchemy.exc.IntegrityError as e:
        db.session.rollback()
        if 'unique constraint' in str(e).lower() and 'sku' in str(e).lower():
            return None, "ה-SKU כבר קיים במערכת"
        return None, "שגיאת יוניקיות בבסיס הנתונים"
    
    except Exception as e:
        db.session.rollback()
        return None, str(e)


def get_products(category=None, active_only=True, business_category=None):
    """Get all products, optionally filtered by category
    
    Args:
        category (str): Optional category filter
        active_only (bool): Get only active products
        business_category (str): Optional business domain filter
    
    Returns:
        list: List of Product objects
    """
    query = Product.query
    
    if category:
        query = query.filter(Product.category == category)
    
    if business_category:
        query = query.filter(Product.business_category == business_category)
    
    if active_only:
        query = query.filter(Product.is_active == True)
    
    return query.order_by(Product.name).all()


def get_products_by_business_category(business_category, active_only=True):
    """Get all products for a specific business category
    
    Args:
        business_category (str): Business domain filter
        active_only (bool): Get only active products
    
    Returns:
        list: List of Product objects
    """
    return get_products(business_category=business_category, active_only=active_only)


def get_product_by_id(product_id):
    """Get product by ID
    
    Args:
        product_id (int): Product ID
    
    Returns:
        Product: Product object or None
    """
    return Product.query.get(product_id)


def get_product_by_sku(sku):
    """Get product by SKU
    
    Args:
        sku (str): Product SKU
    
    Returns:
        Product: Product object or None
    """
    return Product.query.filter_by(sku=sku).first()


def update_product(product_id, **kwargs):
    """Update an existing product
    
    Args:
        product_id (int): Product ID
        **kwargs: Product attributes to update
    
    Returns:
        tuple: (success, error)
    """
    try:
        product = get_product_by_id(product_id)
        if not product:
            return False, "מוצר לא נמצא"
        
        # Update attributes
        for key, value in kwargs.items():
            if hasattr(product, key):
                setattr(product, key, value)
        
        # Always update the updated_at timestamp
        product.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    
    except sqlalchemy.exc.IntegrityError as e:
        db.session.rollback()
        if 'unique constraint' in str(e).lower() and 'sku' in str(e).lower():
            return False, "ה-SKU כבר קיים במערכת"
        return False, "שגיאת יוניקיות בבסיס הנתונים"
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def delete_product(product_id):
    """Delete a product
    
    Args:
        product_id (int): Product ID
    
    Returns:
        tuple: (success, error)
    """
    try:
        product = get_product_by_id(product_id)
        if not product:
            return False, "מוצר לא נמצא"
        
        db.session.delete(product)
        db.session.commit()
        return True, None
    
    except sqlalchemy.exc.IntegrityError:
        db.session.rollback()
        # Instead of deleting, mark as inactive
        product.is_active = False
        product.updated_at = datetime.utcnow()
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)
