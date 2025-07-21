from app import db
import sqlalchemy.exc
from datetime import datetime, timedelta
import string
import random
from models import Quote, QuoteItem, Customer, Product, PriceQuote


def generate_quote_number():
    """Generate a unique quote number"""
    prefix = "Q-"
    chars = string.digits
    random_chars = ''.join(random.choice(chars) for _ in range(6))
    return f"{prefix}{random_chars}"


def create_quote(customer_id, title, items, valid_days=30, notes=None, terms=None, business_category=None, status="draft"):
    """Create a new quote for a customer
    
    Args:
        customer_id (int): Customer ID
        title (str): Quote title
        items (list): List of items with quantity, unit_price and description
        valid_days (int): Number of days the quote is valid
        notes (str): Additional notes
        terms (str): Terms and conditions
        business_category (str): Business category
        status (str): Quote status (draft, pending, sent, accepted, rejected, expired)
    
    Returns:
        tuple: (Quote object, error message)
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return None, "לקוח לא נמצא"
        
        # Generate quote number
        quote_number = generate_quote_number()
        
        # Calculate valid until date
        valid_until = datetime.utcnow() + timedelta(days=valid_days)
        
        # Create quote
        quote = Quote(
            customer_id=customer_id,
            title=title,
            quote_number=quote_number,
            valid_until=valid_until,
            notes=notes,
            terms_conditions=terms,
            business_category=business_category or customer.business_category,
            status=status,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(quote)
        db.session.flush()  # Get quote ID without committing
        
        # Calculate totals
        subtotal = 0.0
        tax_rate = 17.0  # Israel VAT
        
        # Add items to quote
        for item_data in items:
            description = item_data.get('description')
            quantity = float(item_data.get('quantity', 1.0))
            unit_price = float(item_data.get('unit_price', 0.0))
            product_id = item_data.get('product_id')
            
            # Validate item data
            if not description:
                continue  # Skip items without description
            
            item = QuoteItem(
                quote_id=quote.id,
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                product_id=product_id,
                item_total=quantity * unit_price
            )
            
            db.session.add(item)
            
            # Update subtotal
            subtotal += item.item_total
        
        # Calculate tax and total
        tax_amount = subtotal * (tax_rate / 100.0)
        total = subtotal + tax_amount
        
        # Update quote with calculated values
        quote.subtotal = subtotal
        quote.tax_rate = tax_rate
        quote.tax_amount = tax_amount
        quote.total = total
        
        db.session.commit()
        return quote, None
    
    except sqlalchemy.exc.IntegrityError as e:
        db.session.rollback()
        return None, "שגיאת יוניקיות בבסיס הנתונים"
    
    except Exception as e:
        db.session.rollback()
        return None, str(e)


def get_quotes_for_customer(customer_id):
    """Get all quotes for a customer (including PriceQuote)
    
    Args:
        customer_id (int): Customer ID
    
    Returns:
        list: List of Quote and PriceQuote objects
    """
    # Get traditional quotes
    traditional_quotes = Quote.query.filter_by(customer_id=customer_id).order_by(Quote.created_at.desc()).all()
    
    # Get price quotes and convert to compatible format
    price_quotes = PriceQuote.query.filter_by(customer_id=customer_id).order_by(PriceQuote.created_at.desc()).all()
    
    # Convert PriceQuote objects to have compatible attributes for the template
    for pq in price_quotes:
        # Add missing attributes for template compatibility
        pq.quote_number = pq.quote_id
        pq.title = f"הצעת מחיר אוטומטית - {pq.business_category}"
        # valid_until already exists in PriceQuote model
        pq.subtotal = pq.total_amount
        pq.tax_amount = 0.0
        pq.tax_rate = 0.0
        pq.total = pq.total_amount  # Add total attribute for template compatibility
    
    # Combine and sort by creation date
    all_quotes = traditional_quotes + price_quotes
    all_quotes.sort(key=lambda x: x.created_at, reverse=True)
    
    return all_quotes


def get_quote_by_id(quote_id):
    """Get quote by ID
    
    Args:
        quote_id (int): Quote ID
    
    Returns:
        Quote: Quote object or None
    """
    return Quote.query.get(quote_id)


def update_quote_status(quote_id, status):
    """Update quote status
    
    Args:
        quote_id (int): Quote ID
        status (str): New status
    
    Returns:
        tuple: (success, error)
    """
    try:
        quote = get_quote_by_id(quote_id)
        if not quote:
            return False, "הצעת מחיר לא נמצאה"
        
        quote.status = status
        quote.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def delete_quote(quote_id):
    """Delete a quote
    
    Args:
        quote_id (int): Quote ID
    
    Returns:
        tuple: (success, error)
    """
    try:
        quote = get_quote_by_id(quote_id)
        if not quote:
            return False, "הצעת מחיר לא נמצאה"
        
        # Check if quote has orders
        if quote.orders.count() > 0:
            return False, "לא ניתן למחוק הצעת מחיר שיש לה הזמנות"
        
        db.session.delete(quote)
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)