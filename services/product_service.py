from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from app import db
from models import Product, ProductCategory


def create_product(name, description=None, price=0.0, category=ProductCategory.GENERAL, 
                 business_category=None, is_service=False, sku=None):
    """Create a new product or service
    
    Args:
        name (str): Name of the product/service
        description (str, optional): Description
        price (float, optional): Price
        category (str, optional): Product category
        business_category (str, optional): Business domain
        is_service (bool, optional): Whether this is a service
        sku (str, optional): Stock keeping unit
        
    Returns:
        Product: Newly created product object, or None if creation failed
    """
    try:
        # Generate SKU if not provided
        if not sku:
            sku = f"{category[:3].upper()}-{datetime.now().strftime('%y%m%d')}-{str(abs(hash(name)))[:5]}"
        
        product = Product(
            name=name,
            description=description,
            sku=sku,
            price=price,
            category=category,
            business_category=business_category,
            is_service=is_service,
            created_at=datetime.utcnow()
        )
        
        db.session.add(product)
        db.session.commit()
        return product, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def update_product(product_id, **kwargs):
    """Update a product or service
    
    Args:
        product_id (int): ID of the product
        **kwargs: Fields to update
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        product = Product.query.get(product_id)
        if not product:
            return False, "Product not found"
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(product, key):
                setattr(product, key, value)
        
        product.updated_at = datetime.utcnow()
        db.session.commit()
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def get_product_by_id(product_id):
    """Get a product by ID
    
    Args:
        product_id (int): ID of the product
        
    Returns:
        Product: Product object if found, None otherwise
    """
    return Product.query.get(product_id)


def get_products_by_category(category, active_only=True):
    """Get products by category
    
    Args:
        category (str): Product category to filter by
        active_only (bool, optional): Only include active products
        
    Returns:
        list: List of Product objects
    """
    query = Product.query.filter_by(category=category)
    if active_only:
        query = query.filter_by(is_active=True)
    return query.all()


def get_products_by_business_category(business_category, active_only=True):
    """Get products by business category
    
    Args:
        business_category (str): Business category to filter by
        active_only (bool, optional): Only include active products
        
    Returns:
        list: List of Product objects
    """
    query = Product.query.filter_by(business_category=business_category)
    if active_only:
        query = query.filter_by(is_active=True)
    return query.all()


def search_products(query_text, active_only=True):
    """Search products by name or description
    
    Args:
        query_text (str): Text to search for
        active_only (bool, optional): Only include active products
        
    Returns:
        list: List of matching Product objects
    """
    search = f"%{query_text}%"
    query = Product.query.filter(
        (Product.name.ilike(search)) | 
        (Product.description.ilike(search)) |
        (Product.sku.ilike(search))
    )
    
    if active_only:
        query = query.filter_by(is_active=True)
        
    return query.all()


def delete_product(product_id):
    """Delete a product
    
    Args:
        product_id (int): ID of the product to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        product = Product.query.get(product_id)
        if not product:
            return False, "Product not found"
        
        db.session.delete(product)
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)
