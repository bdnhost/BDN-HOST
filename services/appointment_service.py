from datetime import datetime, timedelta
from sqlalchemy.exc import SQLAlchemyError

from app import db
from models import Appointment, AppointmentStatus
from services.customer_service import get_customer_by_id


def create_appointment(customer_id, title, description=None, start_time=None, duration_minutes=60,
                      location=None, meeting_link=None, business_category=None, notes=None):
    """Create a new appointment for a customer
    
    Args:
        customer_id (int): ID of the customer
        title (str): Title of the appointment
        description (str, optional): Description
        start_time (datetime, optional): Start time, defaults to now + 1 day
        duration_minutes (int, optional): Duration in minutes
        location (str, optional): Physical meeting location
        meeting_link (str, optional): Virtual meeting link
        business_category (str, optional): Business domain
        notes (str, optional): Additional notes
        
    Returns:
        Appointment: Newly created appointment object, or None if creation failed
    """
    try:
        # Check if customer exists
        customer = get_customer_by_id(customer_id)
        if not customer:
            return None, "Customer not found"
        
        # Default start time to tomorrow same time if not provided
        if not start_time:
            start_time = datetime.utcnow() + timedelta(days=1)
            # Round to nearest hour
            start_time = start_time.replace(minute=0, second=0, microsecond=0)
        
        # Calculate end time
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        appointment = Appointment(
            customer_id=customer_id,
            title=title,
            description=description,
            start_time=start_time,
            end_time=end_time,
            location=location,
            meeting_link=meeting_link,
            status=AppointmentStatus.SCHEDULED,
            notes=notes,
            business_category=business_category or customer.business_category,
            created_at=datetime.utcnow()
        )
        
        db.session.add(appointment)
        db.session.commit()
        return appointment, None
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return None, str(e)


def update_appointment_status(appointment_id, new_status):
    """Update the status of an appointment
    
    Args:
        appointment_id (int): ID of the appointment
        new_status (str): New status value
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return False, "Appointment not found"
        
        appointment.status = new_status
        appointment.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def reschedule_appointment(appointment_id, new_start_time, duration_minutes=None):
    """Reschedule an appointment
    
    Args:
        appointment_id (int): ID of the appointment
        new_start_time (datetime): New start time
        duration_minutes (int, optional): New duration in minutes
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return False, "Appointment not found"
        
        # Calculate new end time
        if duration_minutes is None:
            # Keep same duration
            current_duration = (appointment.end_time - appointment.start_time).total_seconds() / 60
            duration_minutes = int(current_duration)
        
        new_end_time = new_start_time + timedelta(minutes=duration_minutes)
        
        appointment.start_time = new_start_time
        appointment.end_time = new_end_time
        appointment.status = AppointmentStatus.RESCHEDULED
        appointment.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)


def get_appointment_by_id(appointment_id):
    """Get an appointment by ID
    
    Args:
        appointment_id (int): ID of the appointment
        
    Returns:
        Appointment: Appointment object if found, None otherwise
    """
    return Appointment.query.get(appointment_id)


def get_appointments_for_customer(customer_id, include_past=False, limit=None):
    """Get appointments for a specific customer
    
    Args:
        customer_id (int): ID of the customer
        include_past (bool, optional): Whether to include past appointments
        limit (int, optional): Maximum number of appointments to return
        
    Returns:
        list: List of Appointment objects
    """
    query = Appointment.query.filter_by(customer_id=customer_id)
    
    if not include_past:
        query = query.filter(Appointment.end_time >= datetime.utcnow())
    
    query = query.order_by(Appointment.start_time)
    
    if limit:
        query = query.limit(limit)
        
    return query.all()


def get_upcoming_appointments(days=7, business_category=None):
    """Get upcoming appointments within a specified period
    
    Args:
        days (int, optional): Number of days to look ahead
        business_category (str, optional): Filter by business category
        
    Returns:
        list: List of Appointment objects
    """
    now = datetime.utcnow()
    end_date = now + timedelta(days=days)
    
    query = Appointment.query.filter(
        Appointment.start_time >= now,
        Appointment.start_time <= end_date
    )
    
    if business_category:
        query = query.filter_by(business_category=business_category)
    
    query = query.order_by(Appointment.start_time)
    return query.all()


def delete_appointment(appointment_id):
    """Delete an appointment
    
    Args:
        appointment_id (int): ID of the appointment to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return False, "Appointment not found"
        
        db.session.delete(appointment)
        db.session.commit()
        return True, None
    except SQLAlchemyError as e:
        db.session.rollback()
        return False, str(e)
