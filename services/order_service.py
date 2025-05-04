import uuid
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from app import db
from models import Order, OrderItem, Quote, Product, OrderStatus
from services.customer_service import get_customer_by_id
from services.quote_service import get_quote_by_id


def generate_order_number():
    """Generate a unique order number"""
    prefix = "ORD"
    timestamp = datetime.now().strftime('%Y%m%d')
    random_suffix = str(uuid.uuid4())[:8].upper()
    return f"{prefix}-{timestamp}-{random_suffix}"


def create_order_from_quote(quote_id, payment_method=None, payment_status='unpaid', shipping_address=None):
    """Create a new order from an existing quote
    
    Args:
        quote_id (int): ID of the quote to convert to an order
        payment_method (str, optional): Payment method used
        payment_status (str, optional): Current payment status
        shipping_address (str, optional): Shipping address
        
    Returns:
        Order: Newly created order object, or None if creation failed
    """
    try:
        quote = get_quote_by_id(quote_id)
        if not quote:
            return None, "Quote not found"
        
        # Create order
        order = Order(
            customer_id=quote.customer_id,
            quote_id=quote_id,
            order_number=generate_order_number(),
            created_at=datetime.utcnow(),
            subtotal=quote.subtotal,
            discount_amount=quote.discount_amount,
            tax_amount=quote.tax_amount,
            total=quote.total,
            status=OrderStatus.PENDING,
            notes=quote.notes,
            business_category=quote.business_category,
            currency=quote.currency,
            payment_status=payment_status,
            payment_method=payment_method,
            shipping_address=shipping_address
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
                discount_percentage=quote_item.discount_percentage,
                item_total=quote_item.item_total,
                notes=quote_item.notes
            )
            db.session.add(order_item)
        
        # Update quote status to accepted
        quote.status = 'accepted'
        quote.updated_at = datetime.utcnow()
        
        db.session.commit()
        return order, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def create_order(customer_id, items=None, payment_method=None, payment_status='unpaid', 
                shipping_address=None, notes=None, business_category=None):
    """Create a new order directly (without a quote)
    
    Args:
        customer_id (int): ID of the customer
        items (list): List of items to add to the order, each as dict with details
        payment_method (str, optional): Payment method used
        payment_status (str, optional): Current payment status
        shipping_address (str, optional): Shipping address
        notes (str, optional): Additional notes for the order
        business_category (str, optional): Which business domain this order belongs to
        
    Returns:
        Order: Newly created order object, or None if creation failed
    """
    try:
        # Check if customer exists
        customer = get_customer_by_id(customer_id)
        if not customer:
            return None, "Customer not found"
        
        # Create order
        order = Order(
            customer_id=customer_id,
            order_number=generate_order_number(),
            created_at=datetime.utcnow(),
            status=OrderStatus.PENDING,
            notes=notes,
            business_category=business_category or customer.business_category,
            payment_status=payment_status,
            payment_method=payment_method,
            shipping_address=shipping_address
        )
        
        db.session.add(order)
        db.session.flush()  # Get order ID without committing
        
        # Add items to order
        if items:
            subtotal = 0.0
            for i, item in enumerate(items):
                product = None
                if 'product_id' in item and item['product_id']:
                    product = Product.query.get(item['product_id'])
                
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item.get('product_id'),
                    description=item.get('description', '') or (product.name if product else ''),
                    quantity=item.get('quantity', 1.0),
                    unit_price=item.get('unit_price', 0.0) or (product.price if product else 0.0),
                    discount_percentage=item.get('discount_percentage', 0.0)
                )
                
                # Calculate item total
                item_total = order_item.quantity * order_item.unit_price
                if order_item.discount_percentage > 0:
                    discount = item_total * (order_item.discount_percentage / 100)
                    item_total -= discount
                
                order_item.item_total = item_total
                subtotal += item_total
                
                db.session.add(order_item)
            
            # Update order totals
            order.subtotal = subtotal
            
            # Apply tax (assuming default rate of 17%)
            tax_rate = 17.0  # Israel VAT
            if product and hasattr(product, 'tax_rate'):
                tax_rate = product.tax_rate
            
            order.tax_amount = order.subtotal * (tax_rate / 100)
            order.total = order.subtotal + order.tax_amount
        
        db.session.commit()
        
        # Update customer's lifetime value
        if order.total > 0:
            customer.lifetime_value = customer.lifetime_value + order.total
            db.session.commit()
            
        return order, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def update_order_status(order_id, new_status):
    """Update the status of an order
    
    Args:
        order_id (int): ID of the order
        new_status (str): New status value
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        order = Order.query.get(order_id)
        if not order:
            return False, "Order not found"
        
        old_status = order.status
        order.status = new_status
        order.updated_at = datetime.utcnow()
        
        # If completing the order, set completed_at
        if new_status == OrderStatus.COMPLETED and old_status != OrderStatus.COMPLETED:
            order.completed_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def update_payment_status(order_id, payment_status, payment_method=None):
    """Update the payment status of an order
    
    Args:
        order_id (int): ID of the order
        payment_status (str): New payment status value
        payment_method (str, optional): Payment method used
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        order = Order.query.get(order_id)
        if not order:
            return False, "Order not found"
        
        order.payment_status = payment_status
        if payment_method:
            order.payment_method = payment_method
        order.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def get_order_by_id(order_id):
    """Get an order by ID
    
    Args:
        order_id (int): ID of the order
        
    Returns:
        Order: Order object if found, None otherwise
    """
    return Order.query.get(order_id)


def get_orders_for_customer(customer_id, limit=None):
    """Get all orders for a specific customer
    
    Args:
        customer_id (int): ID of the customer
        limit (int, optional): Maximum number of orders to return
        
    Returns:
        list: List of Order objects
    """
    query = Order.query.filter_by(customer_id=customer_id).order_by(Order.created_at.desc())
    if limit:
        query = query.limit(limit)
    return query.all()


def delete_order(order_id):
    """Delete an order
    
    Args:
        order_id (int): ID of the order to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        order = Order.query.get(order_id)
        if not order:
            return False, "Order not found"
        
        db.session.delete(order)
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)
