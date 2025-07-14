from app import db
import sqlalchemy.exc
from datetime import datetime, timedelta
from models import Appointment, Customer


def create_appointment(customer_id, title, start_time, end_time=None, duration_minutes=60, description=None, location=None, meeting_link=None, business_category=None, notes=None, status="scheduled"):
    """Create a new appointment for a customer
    
    Args:
        customer_id (int): Customer ID
        title (str): Appointment title
        start_time (datetime): Start time
        end_time (datetime): End time (optional, will calculate from duration_minutes if not provided)
        duration_minutes (int): Duration in minutes (used if end_time not provided)
        description (str): Description
        location (str): Physical location
        meeting_link (str): Virtual meeting link
        business_category (str): Business category
        notes (str): Internal notes
        status (str): Appointment status
    
    Returns:
        tuple: (Appointment object, error message)
    """
    try:
        customer = Customer.query.get(customer_id)
        if not customer:
            return None, "לקוח לא נמצא"
        
        # Calculate end time if not provided
        if end_time is None:
            end_time = start_time + timedelta(minutes=duration_minutes)
        
        appointment = Appointment(
            customer_id=customer_id,
            title=title,
            description=description,
            start_time=start_time,
            end_time=end_time,
            location=location,
            meeting_link=meeting_link,
            status=status,
            notes=notes,
            business_category=business_category or customer.business_category,
            reminder_sent=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.session.add(appointment)
        db.session.commit()
        return appointment, None
    
    except Exception as e:
        db.session.rollback()
        return None, str(e)


def get_appointments_for_customer(customer_id, include_past=False):
    """Get appointments for a customer
    
    Args:
        customer_id (int): Customer ID
        include_past (bool): Whether to include past appointments
        
    Returns:
        list: List of Appointment objects
    """
    query = Appointment.query.filter_by(customer_id=customer_id)
    
    if not include_past:
        query = query.filter(Appointment.start_time >= datetime.utcnow())
        
    return query.order_by(Appointment.start_time).all()


def get_appointment_by_id(appointment_id):
    """Get appointment by ID
    
    Args:
        appointment_id (int): Appointment ID
    
    Returns:
        Appointment: Appointment object or None
    """
    return Appointment.query.get(appointment_id)


def update_appointment_status(appointment_id, status):
    """Update appointment status
    
    Args:
        appointment_id (int): Appointment ID
        status (str): New status
    
    Returns:
        tuple: (success, error)
    """
    try:
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            return False, "פגישה לא נמצאה"
        
        appointment.status = status
        appointment.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def reschedule_appointment(appointment_id, new_start_time, new_duration_minutes=None):
    """Reschedule an appointment
    
    Args:
        appointment_id (int): Appointment ID
        new_start_time (datetime): New start time
        new_duration_minutes (int): New duration in minutes
    
    Returns:
        tuple: (success, error)
    """
    try:
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            return False, "פגישה לא נמצאה"
        
        # Calculate new end time
        if new_duration_minutes is None:
            # Keep the same duration
            original_duration = (appointment.end_time - appointment.start_time).total_seconds() / 60
            new_duration_minutes = int(original_duration)
        
        new_end_time = new_start_time + timedelta(minutes=new_duration_minutes)
        
        # Update appointment
        appointment.start_time = new_start_time
        appointment.end_time = new_end_time
        appointment.status = "rescheduled"
        appointment.updated_at = datetime.utcnow()
        
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def delete_appointment(appointment_id):
    """Delete an appointment
    
    Args:
        appointment_id (int): Appointment ID
    
    Returns:
        tuple: (success, error)
    """
    try:
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            return False, "פגישה לא נמצאה"
        
        # Check if appointment is in the past
        if appointment.start_time < datetime.utcnow() and appointment.status in ("completed", "no_show"):
            return False, "לא ניתן למחוק פגישה שהתקיימה בעבר"
        
        db.session.delete(appointment)
        db.session.commit()
        return True, None
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)