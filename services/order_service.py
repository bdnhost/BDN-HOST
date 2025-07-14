from app import db
import sqlalchemy.exc
from datetime import datetime
import string
import random
from models import Order, OrderItem, Customer, Quote, QuoteItem


def generate_order_number():
    """Generate a unique order number"""
    prefix = "ORD-"
    chars = string.digits
    random_chars = ''.join(random.choice(chars) for _ in range(6))
    return f"{prefix}{random_chars}"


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
        return None, str(e)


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
        quote = Quote.query.get(quote_id)
        if not quote:
            return None, "הצעת מחיר לא נמצאה"
        
        # Generate order number
        order_number = generate_order_number()
        
        # Create order
        order = Order(
            customer_id=quote.customer_id,
            quote_id=quote.id,
            order_number=order_number,
            subtotal=quote.subtotal,
            tax_amount=quote.tax_amount,
            total=quote.total,
            status="pending",
            payment_status=payment_status,
            payment_method=payment_method,
            shipping_address=shipping_address,
            business_category=quote.business_category,
            notes=quote.notes,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(order)
        db.session.flush()  # Get order ID without committing
        
        # Copy items from quote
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
        quote.updated_at = datetime.utcnow()
        
        db.session.commit()
        return order, None
    
    except sqlalchemy.exc.IntegrityError as e:
        db.session.rollback()
        return None, "שגיאת יוניקיות בבסיס הנתונים"
    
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
            quote = Quote.query.get(order.quote_id)
            if quote and quote.status == "accepted":
                quote.status = "sent"
                quote.updated_at = datetime.utcnow()
        
        db.session.delete(order)
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)