from app import db
import sqlalchemy.exc
from datetime import datetime
from models import Product, OrderItem, QuoteItem


def create_product(name, price, category, business_category, description=None, sku=None, cost=None, is_service=False, is_active=True, notes=None, sale_price=None, tax_rate=17.0):
    """Create a new product
    
    Args:
        name (str): Product name
        price (float): Regular price
        category (str): Product category
        business_category (str): Business domain
        description (str): Description
        sku (str): Stock keeping unit
        cost (float): Cost price
        is_service (bool): Is this a service vs. physical product
        is_active (bool): Is product active
        notes (str): Additional notes
        sale_price (float): Optional sale price
        tax_rate (float): Tax rate percentage
    
    Returns:
        tuple: (Product object, error message)
    """
    try:
        product = Product(
            name=name,
            description=description,
            sku=sku,
            price=price,
            sale_price=sale_price,
            cost=cost,
            category=category,
            business_category=business_category,
            is_active=is_active,
            is_service=is_service,
            tax_rate=tax_rate,
            notes=notes,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(product)
        db.session.commit()
        return product, None
    
    except sqlalchemy.exc.IntegrityError as e:
        db.session.rollback()
        # Check if error is due to duplicate SKU
        if "unique constraint" in str(e).lower() and "sku" in str(e).lower():
            return None, "קוד מק""'ט כבר קיים במערכת"
        return None, "שגיאה בשמירת המוצר"
    
    except Exception as e:
        db.session.rollback()
        return None, str(e)


def get_all_products(active_only=True, business_category=None):
    """Get all products, optionally filtered
    
    Args:
        active_only (bool): Only return active products
        business_category (str): Filter by business category
    
    Returns:
        list: List of Product objects
    """
    query = Product.query
    
    if active_only:
        query = query.filter_by(is_active=True)
        
    if business_category:
        query = query.filter_by(business_category=business_category)
        
    return query.order_by(Product.name).all()


def get_products_by_business_category(business_category, active_only=True):
    """Get products by business category
    
    Args:
        business_category (str): Business category to filter by
        active_only (bool): Only return active products
    
    Returns:
        list: List of Product objects
    """
    query = Product.query
    
    if active_only:
        query = query.filter_by(is_active=True)
        
    if business_category:
        query = query.filter_by(business_category=business_category)
    
    return query.order_by(Product.name).all()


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
        sku (str): Stock keeping unit
    
    Returns:
        Product: Product object or None
    """
    return Product.query.filter_by(sku=sku).first()


def update_product(product_id, name=None, price=None, description=None, category=None, business_category=None, is_active=None, is_service=None, cost=None, sale_price=None, tax_rate=None, notes=None):
    """Update a product
    
    Args:
        product_id (int): Product ID
        name (str): Product name
        price (float): Regular price
        description (str): Description
        category (str): Product category
        business_category (str): Business domain
        is_active (bool): Is product active
        is_service (bool): Is this a service vs. physical product
        cost (float): Cost price
        sale_price (float): Sale price
        tax_rate (float): Tax rate percentage
        notes (str): Additional notes
    
    Returns:
        tuple: (success, error)
    """
    try:
        product = get_product_by_id(product_id)
        if not product:
            return False, "מוצר לא נמצא"
        
        # Update fields if provided
        if name is not None:
            product.name = name
            
        if price is not None:
            product.price = price
            
        if description is not None:
            product.description = description
            
        if category is not None:
            product.category = category
            
        if business_category is not None:
            product.business_category = business_category
            
        if is_active is not None:
            product.is_active = is_active
            
        if is_service is not None:
            product.is_service = is_service
            
        if cost is not None:
            product.cost = cost
            
        if sale_price is not None:
            product.sale_price = sale_price
            
        if tax_rate is not None:
            product.tax_rate = tax_rate
            
        if notes is not None:
            product.notes = notes
        
        product.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def delete_product(product_id):
    """Delete a product if not in use
    
    Args:
        product_id (int): Product ID
    
    Returns:
        tuple: (success, error)
    """
    try:
        product = get_product_by_id(product_id)
        if not product:
            return False, "מוצר לא נמצא"
        
        # Check if product is used in quotes or orders
        quote_items_count = QuoteItem.query.filter_by(product_id=product_id).count()
        order_items_count = OrderItem.query.filter_by(product_id=product_id).count()
        
        if quote_items_count > 0 or order_items_count > 0:
            # Instead of deleting, just mark as inactive
            product.is_active = False
            product.updated_at = datetime.utcnow()
            db.session.commit()
            return True, "מוצר משמש בהצעות מחיר או הזמנות קיימות, המוצר הועבר למצב לא פעיל"
        
        db.session.delete(product)
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)