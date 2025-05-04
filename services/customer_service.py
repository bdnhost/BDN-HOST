from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from typing import Dict, List, Any, Tuple, Optional

from app import db
from models import Customer, Lead, PhoneNumber


def get_customer_by_id(customer_id: int) -> Optional[Customer]:
    """Get a customer by ID
    
    Args:
        customer_id (int): ID of the customer
        
    Returns:
        Customer: Customer object if found, None otherwise
    """
    return Customer.query.get(customer_id)


def get_customer_by_phone(phone_number: str) -> Optional[Customer]:
    """Get a customer by phone number
    
    Args:
        phone_number (str): Phone number to search for
        
    Returns:
        Customer: Customer object if found, None otherwise
    """
    phone = PhoneNumber.query.filter_by(number=phone_number).first()
    if phone and phone.customers:
        return phone.customers[0]
    return None


def get_all_customers(limit: int = None, offset: int = None) -> List[Customer]:
    """Get all customers
    
    Args:
        limit (int, optional): Maximum number of customers to return
        offset (int, optional): Number of customers to skip
        
    Returns:
        list: List of Customer objects
    """
    query = Customer.query.order_by(Customer.created_at.desc())
    
    if offset is not None:
        query = query.offset(offset)
    if limit is not None:
        query = query.limit(limit)
        
    return query.all()


def search_customers(query_text: str, business_category: str = None, limit: int = None) -> List[Customer]:
    """Search customers by name, email, or phone number
    
    Args:
        query_text (str): Text to search for
        business_category (str, optional): Filter by business category
        limit (int, optional): Maximum number of customers to return
        
    Returns:
        list: List of matching Customer objects
    """
    search = f"%{query_text}%"
    
    # Join with PhoneNumber to search by phone number as well
    query = Customer.query.join(PhoneNumber, Customer.phone_number_id == PhoneNumber.id)
    
    query = query.filter(
        (Customer.name.ilike(search)) | 
        (Customer.email.ilike(search)) |
        (PhoneNumber.number.ilike(search))
    )
    
    if business_category:
        query = query.filter(Customer.business_category == business_category)
    
    query = query.order_by(Customer.created_at.desc())
    
    if limit:
        query = query.limit(limit)
        
    return query.all()


def create_customer(name: str, phone_number: str, email: str = None, 
                  business_category: str = None, customer_type: str = 'individual',
                  company_name: str = None, address: str = None, notes: str = None) -> Tuple[Optional[Customer], Optional[str]]:
    """Create a new customer
    
    Args:
        name (str): Customer name
        phone_number (str): Phone number
        email (str, optional): Email address
        business_category (str, optional): Business category
        customer_type (str, optional): Customer type
        company_name (str, optional): Company name
        address (str, optional): Address
        notes (str, optional): Additional notes
        
    Returns:
        tuple: (Customer, error_message) - Customer object if successful, None and error message otherwise
    """
    try:
        # Check if phone number exists
        phone = PhoneNumber.query.filter_by(number=phone_number).first()
        if not phone:
            phone = PhoneNumber(number=phone_number)
            db.session.add(phone)
            db.session.flush()
        
        # Check if customer already exists with this phone number
        existing_customer = Customer.query.filter_by(phone_number_id=phone.id).first()
        if existing_customer:
            return None, "Customer with this phone number already exists"
        
        customer = Customer(
            name=name,
            phone_number_id=phone.id,
            email=email,
            business_category=business_category,
            customer_type=customer_type,
            company_name=company_name,
            address=address,
            notes=notes,
            created_at=datetime.utcnow(),
            last_contact=datetime.utcnow()
        )
        
        db.session.add(customer)
        db.session.commit()
        return customer, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def convert_lead_to_customer(lead_id: int) -> Tuple[Optional[Customer], Optional[str]]:
    """Convert a lead to a customer
    
    Args:
        lead_id (int): ID of the lead to convert
        
    Returns:
        tuple: (Customer, error_message) - Customer object if successful, None and error message otherwise
    """
    try:
        lead = Lead.query.get(lead_id)
        if not lead:
            return None, "Lead not found"
        
        # Check if a customer already exists with this phone number
        existing_customer = Customer.query.filter_by(phone_number_id=lead.phone_number_id).first()
        if existing_customer:
            return None, "Customer with this phone number already exists"
        
        # Create new customer from lead
        customer = Customer(
            name=lead.name,
            phone_number_id=lead.phone_number_id,
            email=lead.email,
            business_category=lead.business_category,
            notes=lead.notes,
            created_at=datetime.utcnow(),
            last_contact=datetime.utcnow()
        )
        
        db.session.add(customer)
        
        # Update lead status to converted
        lead.status = 'converted'
        lead.updated_at = datetime.utcnow()
        
        db.session.commit()
        return customer, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def update_customer(customer_id: int, **kwargs) -> Tuple[bool, Optional[str]]:
    """Update a customer
    
    Args:
        customer_id (int): ID of the customer to update
        **kwargs: Fields to update
        
    Returns:
        tuple: (success, error_message) - True and None if successful, False and error message otherwise
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(customer, key):
                setattr(customer, key, value)
        
        customer.updated_at = datetime.utcnow()
        db.session.commit()
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def update_customer_preferences(customer_id: int, preferences: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Update a customer's preferences
    
    Args:
        customer_id (int): ID of the customer
        preferences (dict): Dictionary of preferences to update
        
    Returns:
        tuple: (success, error_message) - True and None if successful, False and error message otherwise
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
        
        # Initialize preferences if it doesn't exist
        if not customer.preferences:
            customer.preferences = {}
        
        # Update preferences
        customer.preferences.update(preferences)
        customer.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def add_customer_tag(customer_id: int, tag: str) -> Tuple[bool, Optional[str]]:
    """Add a tag to a customer
    
    Args:
        customer_id (int): ID of the customer
        tag (str): Tag to add
        
    Returns:
        tuple: (success, error_message) - True and None if successful, False and error message otherwise
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
        
        # Initialize tags if it doesn't exist
        if not customer.tags:
            customer.tags = []
        
        # Add tag if it doesn't already exist
        if tag not in customer.tags:
            customer.tags.append(tag)
            customer.updated_at = datetime.utcnow()
            db.session.commit()
        
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def remove_customer_tag(customer_id: int, tag: str) -> Tuple[bool, Optional[str]]:
    """Remove a tag from a customer
    
    Args:
        customer_id (int): ID of the customer
        tag (str): Tag to remove
        
    Returns:
        tuple: (success, error_message) - True and None if successful, False and error message otherwise
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
        
        # Skip if tags doesn't exist or tag not in tags
        if not customer.tags or tag not in customer.tags:
            return True, None
        
        # Remove tag
        customer.tags.remove(tag)
        customer.updated_at = datetime.utcnow()
        db.session.commit()
        
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def update_customer_lifetime_value(customer_id: int, amount: float) -> Tuple[bool, Optional[str]]:
    """Update a customer's lifetime value by adding the specified amount
    
    Args:
        customer_id (int): ID of the customer
        amount (float): Amount to add to lifetime value
        
    Returns:
        tuple: (success, error_message) - True and None if successful, False and error message otherwise
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
        
        customer.lifetime_value = (customer.lifetime_value or 0) + amount
        customer.updated_at = datetime.utcnow()
        db.session.commit()
        
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def delete_customer(customer_id: int) -> Tuple[bool, Optional[str]]:
    """Delete a customer
    
    Args:
        customer_id (int): ID of the customer to delete
        
    Returns:
        tuple: (success, error_message) - True and None if successful, False and error message otherwise
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
        
        db.session.delete(customer)
        db.session.commit()
        return True, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)
