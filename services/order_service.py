from app import db
import sqlalchemy.exc
from datetime import datetime
import string
import random
from models import Order, OrderItem, Customer, Quote, QuoteItem


def generate_order_number():
    """Generate a unique order number"""
    # Try to generate a unique order number
    max_attempts = 10
    for attempt in range(max_attempts):
        # Generate a random 6-character string
        random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        # Format: ORD-YYYYMMDD-RANDOM
        date_str = datetime.utcnow().strftime('%Y%m%d')
        order_number = f"ORD-{date_str}-{random_chars}"
        
        # Check if this order number already exists
        existing_order = Order.query.filter_by(order_number=order_number).first()
        if not existing_order:
            return order_number
    
    # If we failed to generate a unique number, add timestamp
    timestamp = datetime.utcnow().strftime('%H%M%S')
    return f"ORD-{date_str}-{timestamp}"


def create_order(customer_id, items, payment_method=None, payment_status="unpaid", shipping_address=None, notes=None, business_category=None):
    """Create a new order directly
    
    Args:
        customer_id (int): Customer ID
        items (list): List of items with product_id, quantity, unit_price, description
        payment_method (str): Payment method
        payment_status (str): Payment status
        shipping_address (str): Shipping address
        notes (str): Order notes
        business_category (str): Business category
    
    Returns:
        tuple: (Order object, error message)
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return None, "לקוח לא נמצא"
        
        # Generate order number
        order_number = generate_order_number()
        
        # Calculate totals
        subtotal = 0.0
        tax_rate = 17.0  # Israel VAT
        
        # Create order
        order = Order(
            customer_id=customer_id,
            order_number=order_number,
            status="pending",
            payment_status=payment_status,
            payment_method=payment_method,
            shipping_address=shipping_address,
            business_category=business_category or customer.business_category,
            notes=notes,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(order)
        db.session.flush()  # Get order ID without committing
        
        # Add items to order
        for item_data in items:
            description = item_data.get('description')
            quantity = float(item_data.get('quantity', 1.0))
            unit_price = float(item_data.get('unit_price', 0.0))
            product_id = item_data.get('product_id')
            
            # Validate item data
            if not description:
                continue  # Skip items without description
            
            item = OrderItem(
                order_id=order.id,
                product_id=product_id,
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                item_total=quantity * unit_price
            )
            
            db.session.add(item)
            
            # Update subtotal
            subtotal += item.item_total
        
        # Calculate tax and total
        tax_amount = subtotal * (tax_rate / 100.0)
        total = subtotal + tax_amount
        
        # Update order with totals
        order.subtotal = subtotal
        order.tax_amount = tax_amount
        order.total = total
        
        db.session.commit()
        return order, None
    
    except Exception as e:
        db.session.rollback()
        import traceback
        error_msg = f"שגיאה ביצירת הזמנה: {str(e)}"
        print(f"Order creation error: {traceback.format_exc()}")
        
        # בדיקה אם זהו מפתח ייחודי
        if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
            # נסה עם מספר הזמנה אחר
            for attempt in range(5):
                try:
                    order.order_number = generate_order_number()
                    db.session.add(order)
                    db.session.commit()
                    return order, None
                except Exception as retry_error:
                    db.session.rollback()
                    if attempt == 4:  # Last attempt
                        return None, f"שגיאת יוניקיות - גם אחרי 5 נסיונות: {str(retry_error)}"
                    continue
        
        return None, error_msg


def create_order_from_quote(quote_id, payment_method=None, payment_status="unpaid", shipping_address=None):
    """Create a new order from an existing quote
    
    Args:
        quote_id (int): Quote ID to convert to order
        payment_method (str): Payment method
        payment_status (str): Payment status
        shipping_address (str): Shipping address
    
    Returns:
        tuple: (Order object, error message)
    """
    try:
        # Try to get PriceQuote first
        from models import PriceQuote
        quote = PriceQuote.query.get(quote_id)
        if not quote:
            # Fallback to Quote table
            quote = Quote.query.get(quote_id)
            if not quote:
                return None, "הצעת מחיר לא נמצאה"
        
        # Check if quote has customer
        if not quote.customer_id:
            return None, "הצעת מחיר לא מקושרת לקוח"
        
        # Generate order number
        order_number = generate_order_number()
        
        # Create order - handle both PriceQuote and Quote structures
        if hasattr(quote, 'total_amount'):  # PriceQuote structure
            subtotal = quote.total_amount * 0.85  # Calculate subtotal (total - 17% tax)
            tax_amount = quote.total_amount * 0.17  # 17% VAT
            total = quote.total_amount
        else:  # Quote structure
            subtotal = quote.subtotal
            tax_amount = quote.tax_amount
            total = quote.total
        
        order = Order(
            customer_id=quote.customer_id,
            quote_id=None,  # Don't set quote_id for PriceQuote since it's not compatible
            order_number=order_number,
            subtotal=subtotal,
            tax_amount=tax_amount,
            total=total,
            status="pending",
            payment_status=payment_status,
            payment_method=payment_method,
            shipping_address=shipping_address,
            business_category=quote.business_category,
            notes=getattr(quote, 'notes', ''),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(order)
        db.session.flush()  # Get order ID without committing
        
        # Copy items from quote - handle both PriceQuote and Quote structures
        if hasattr(quote, 'sms_quote_items'):  # PriceQuote structure
            from models import SMSQuoteItem
            items = SMSQuoteItem.query.filter_by(quote_id=quote.id).all()
            for quote_item in items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=getattr(quote_item, 'product_id', None),
                    description=quote_item.description or quote_item.name,
                    quantity=quote_item.quantity,
                    unit_price=quote_item.unit_price,
                    item_total=quote_item.total_price
                )
                db.session.add(order_item)
        else:  # Quote structure
            for quote_item in quote.items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=quote_item.product_id,
                    description=quote_item.description,
                    quantity=quote_item.quantity,
                    unit_price=quote_item.unit_price,
                    item_total=quote_item.item_total
                )
                db.session.add(order_item)
        
        # Update quote status to accepted
        quote.status = "accepted"
        if hasattr(quote, 'updated_at'):
            quote.updated_at = datetime.utcnow()
        if hasattr(quote, 'accepted_at'):
            quote.accepted_at = datetime.utcnow()
        
        db.session.commit()
        
        # 🤖 SWARM: Publish order_created event
        try:
            from services.swarm_event_publisher import swarm_event_publisher
            swarm_event_publisher.publish_order_created(
                order_id=order.order_number,
                order_data={
                    "customer_phone": order.customer.phone_number.number if order.customer and order.customer.phone_number else "לא זמין",
                    "total_amount": order.total,
                    "quote_id": getattr(quote, 'quote_id', str(quote_id)),
                    "business_category": order.business_category
                }
            )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Failed to publish swarm event for order creation: {str(e)}")
        
        return order, None
    
    except sqlalchemy.exc.IntegrityError as e:
        db.session.rollback()
        import traceback
        print(f"IntegrityError: {traceback.format_exc()}")
        return None, f"שגיאת יוניקיות בבסיס הנתונים: {str(e)}"
    
    except Exception as e:
        db.session.rollback()
        return None, str(e)


def get_orders_for_customer(customer_id):
    """Get all orders for a customer
    
    Args:
        customer_id (int): Customer ID
    
    Returns:
        list: List of Order objects
    """
    return Order.query.filter_by(customer_id=customer_id).order_by(Order.created_at.desc()).all()


def get_order_by_id(order_id):
    """Get order by ID
    
    Args:
        order_id (int): Order ID
    
    Returns:
        Order: Order object or None
    """
    return Order.query.get(order_id)


def update_order_status(order_id, status):
    """Update order status
    
    Args:
        order_id (int): Order ID
        status (str): New status
    
    Returns:
        tuple: (success, error)
    """
    try:
        order = get_order_by_id(order_id)
        if not order:
            return False, "הזמנה לא נמצאה"
        
        order.status = status
        order.updated_at = datetime.utcnow()
        
        # If order is completed, set the completion date
        if status == "completed":
            order.completed_at = datetime.utcnow()
            
            # Update customer lifetime value
            customer = order.customer
            if customer and order.payment_status == "paid":
                customer.lifetime_value = (customer.lifetime_value or 0) + order.total
        
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def update_payment_status(order_id, payment_status):
    """Update order payment status
    
    Args:
        order_id (int): Order ID
        payment_status (str): New payment status
    
    Returns:
        tuple: (success, error)
    """
    try:
        order = get_order_by_id(order_id)
        if not order:
            return False, "הזמנה לא נמצאה"
        
        order.payment_status = payment_status
        order.updated_at = datetime.utcnow()
        
        # Update customer lifetime value if payment is completed
        if payment_status == "paid" and order.status != "refunded":
            customer = order.customer
            if customer:
                customer.lifetime_value = (customer.lifetime_value or 0) + order.total
        
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def delete_order(order_id):
    """Delete an order
    
    Args:
        order_id (int): Order ID
    
    Returns:
        tuple: (success, error)
    """
    try:
        order = get_order_by_id(order_id)
        if not order:
            return False, "הזמנה לא נמצאה"
        
        # Can't delete completed or paid orders
        if order.status == "completed" or order.payment_status == "paid":
            return False, "לא ניתן למחוק הזמנה שהושלמה או ששולמה"
        
        # If order has a quote, update quote status back to sent
        if order.quote_id:
            # Try PriceQuote first
            from models import PriceQuote
            quote = PriceQuote.query.get(order.quote_id)
            if not quote:
                quote = Quote.query.get(order.quote_id)
            
            if quote and quote.status == "accepted":
                quote.status = "sent"
                if hasattr(quote, 'updated_at'):
                    quote.updated_at = datetime.utcnow()
        
        db.session.delete(order)
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)