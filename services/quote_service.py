import os
import uuid
from datetime import datetime, timedelta
from sqlalchemy.exc import SQLAlchemyError

from app import db
from models import Quote, QuoteItem, Product, QuoteStatus
from services.customer_service import get_customer_by_id


def generate_quote_number():
    """Generate a unique quote number"""
    prefix = "Q"
    timestamp = datetime.now().strftime('%Y%m%d')
    random_suffix = str(uuid.uuid4())[:8].upper()
    return f"{prefix}-{timestamp}-{random_suffix}"


def create_quote(customer_id, title, items=None, valid_days=30, notes=None, terms=None, business_category=None):
    """Create a new quote for a customer
    
    Args:
        customer_id (int): ID of the customer
        title (str): Title/subject of the quote
        items (list): List of items to add to the quote, each as dict with product_id, 
                     description, quantity, unit_price
        valid_days (int): Number of days the quote is valid for
        notes (str): Additional notes for the quote
        terms (str): Terms and conditions
        business_category (str): Which business domain this quote belongs to
        
    Returns:
        Quote: Newly created quote object, or None if creation failed
    """
    try:
        # Check if customer exists
        customer = get_customer_by_id(customer_id)
        if not customer:
            return None, "Customer not found"
        
        # Create quote
        quote = Quote(
            customer_id=customer_id,
            title=title,
            quote_number=generate_quote_number(),
            created_at=datetime.utcnow(),
            valid_until=datetime.utcnow() + timedelta(days=valid_days),
            notes=notes,
            terms_conditions=terms,
            business_category=business_category or customer.business_category,
            status=QuoteStatus.DRAFT
        )
        
        db.session.add(quote)
        db.session.flush()  # Get quote ID without committing
        
        # Add items to quote
        if items:
            add_items_to_quote(quote, items)
        
        # Calculate totals
        calculate_quote_totals(quote)
        
        db.session.commit()
        return quote, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def add_items_to_quote(quote, items):
    """Add items to a quote
    
    Args:
        quote (Quote): Quote object
        items (list): List of items to add, each as dict with details
    """
    for i, item in enumerate(items):
        product = None
        if 'product_id' in item and item['product_id']:
            product = Product.query.get(item['product_id'])
        
        quote_item = QuoteItem(
            quote_id=quote.id,
            product_id=item.get('product_id'),
            description=item.get('description', '') or (product.name if product else ''),
            quantity=item.get('quantity', 1.0),
            unit_price=item.get('unit_price', 0.0) or (product.price if product else 0.0),
            discount_percentage=item.get('discount_percentage', 0.0),
            notes=item.get('notes'),
            sort_order=i
        )
        
        # Calculate item total
        quote_item.item_total = quote_item.quantity * quote_item.unit_price
        if quote_item.discount_percentage > 0:
            discount = quote_item.item_total * (quote_item.discount_percentage / 100)
            quote_item.item_total -= discount
        
        db.session.add(quote_item)


def calculate_quote_totals(quote):
    """Calculate subtotal, tax, and total for a quote
    
    Args:
        quote (Quote): Quote object to update with totals
    """
    # Calculate subtotal from items
    subtotal = sum([item.item_total for item in quote.items])
    quote.subtotal = subtotal
    
    # Apply discount if any
    total_after_discount = subtotal
    if quote.discount_percentage > 0:
        quote.discount_amount = subtotal * (quote.discount_percentage / 100)
        total_after_discount = subtotal - quote.discount_amount
    elif quote.discount_amount > 0:
        total_after_discount = subtotal - quote.discount_amount
    
    # Calculate tax
    quote.tax_amount = total_after_discount * (quote.tax_rate / 100)
    
    # Calculate total
    quote.total = total_after_discount + quote.tax_amount


def update_quote_status(quote_id, new_status):
    """Update the status of a quote
    
    Args:
        quote_id (int): ID of the quote
        new_status (str): New status value
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        quote = Quote.query.get(quote_id)
        if not quote:
            return False, "Quote not found"
        
        quote.status = new_status
        quote.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def get_quote_by_id(quote_id):
    """Get a quote by ID
    
    Args:
        quote_id (int): ID of the quote
        
    Returns:
        Quote: Quote object if found, None otherwise
    """
    return Quote.query.get(quote_id)


def get_quotes_for_customer(customer_id, limit=None):
    """Get all quotes for a specific customer
    
    Args:
        customer_id (int): ID of the customer
        limit (int, optional): Maximum number of quotes to return
        
    Returns:
        list: List of Quote objects
    """
    query = Quote.query.filter_by(customer_id=customer_id).order_by(Quote.created_at.desc())
    if limit:
        query = query.limit(limit)
    return query.all()


def delete_quote(quote_id):
    """Delete a quote
    
    Args:
        quote_id (int): ID of the quote to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        quote = Quote.query.get(quote_id)
        if not quote:
            return False, "Quote not found"
        
        db.session.delete(quote)
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)
