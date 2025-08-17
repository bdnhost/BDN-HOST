from app import db
import sqlalchemy.exc
from datetime import datetime, timedelta
from urllib.parse import quote
from models import Appointment, Customer
import os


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


def get_all_appointments():
    """Get all appointments in the system
    
    Returns:
        list: List of all Appointment objects ordered by start_time
    """
    return Appointment.query.order_by(Appointment.start_time.desc()).all()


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


def send_appointment_notification(appointment_id, notification_type="confirmation"):
    """Send SMS notification for appointment
    
    Args:
        appointment_id (int): Appointment ID
        notification_type (str): Type of notification - 'confirmation', 'reminder', 'change', 'cancellation'
    
    Returns:
        tuple: (success, error)
    """
    try:
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            return False, "פגישה לא נמצאה"
        
        customer = appointment.customer
        if not customer or not customer.phone_number:
            return False, "לא נמצא מספר טלפון ללקוח"
        
        # Import SMS service function
        from services.sms_service import send_sms
        
        # Format date and time for Hebrew
        date_str = appointment.start_time.strftime('%d/%m/%Y')
        time_str = appointment.start_time.strftime('%H:%M')
        
        # Create base URL for appointment viewing
        base_url = os.environ.get('APP_BASE_URL', 'https://sms4bizz.top')
        appointment_url = f"{base_url}/appointment/{appointment_id}"
        
        # Create notification message based on type
        if notification_type == "confirmation":
            message = f"""שלום {customer.name}! 👋

הפגישה שלך אושרה בהצלחה:

📅 {appointment.title}
📆 תאריך: {date_str}
🕐 שעה: {time_str}

{f"📍 מיקום: {appointment.location}" if appointment.location else ""}
{f"💻 קישור: {appointment.meeting_link}" if appointment.meeting_link else ""}

👀 לצפיה בפרטים מלאים:
{appointment_url}

📝 להוספה ליומן גוגל:
{generate_google_calendar_url(appointment)}

נשמח לראותך! 😊"""
        
        elif notification_type == "reminder":
            message = f"""תזכורת: פגישה מחר! ⏰

שלום {customer.name},

תזכורת לפגישה שלך:

📅 {appointment.title}
📆 תאריך: {date_str}
🕐 שעה: {time_str}

{f"📍 מיקום: {appointment.location}" if appointment.location else ""}
{f"💻 קישור: {appointment.meeting_link}" if appointment.meeting_link else ""}

👀 לצפיה בפרטים:
{appointment_url}

נשמח לראותך! 😊"""
        
        elif notification_type == "change":
            message = f"""עדכון בפגישה! 📝

שלום {customer.name},

הפגישה שלך עודכנה:

📅 {appointment.title}
📆 תאריך חדש: {date_str}
🕐 שעה חדשה: {time_str}

{f"📍 מיקום: {appointment.location}" if appointment.location else ""}
{f"💻 קישור: {appointment.meeting_link}" if appointment.meeting_link else ""}

👀 לצפיה בפרטים:
{appointment_url}

תודה על הגמישות! 😊"""
        
        elif notification_type == "cancellation":
            message = f"""ביטול פגישה 😔

שלום {customer.name},

הפגישה שלך בוטלה:

📅 {appointment.title}
📆 תאריך: {date_str}
🕐 שעה: {time_str}

נשמח לתאם פגישה חדשה בזמן אחר.
צור קשר אם אתה מעוניין בתיאום מחדש.

תודה על ההבנה! 🙏"""
        
        # Send SMS
        success, error = send_sms(customer.phone_number.number, message)
        
        if success and notification_type == "reminder":
            # Mark reminder as sent
            appointment.reminder_sent = True
            appointment.updated_at = datetime.utcnow()
            db.session.commit()
        
        return success, error
    
    except Exception as e:
        db.session.rollback()
        return False, str(e)


def generate_google_calendar_url(appointment):
    """Generate Google Calendar URL for appointment
    
    Args:
        appointment (Appointment): Appointment object
    
    Returns:
        str: Google Calendar URL
    """
    try:
        # Format dates for Google Calendar (YYYYMMDDTHHMMSSZ)
        start_time = appointment.start_time.strftime('%Y%m%dT%H%M%SZ')
        end_time = appointment.end_time.strftime('%Y%m%dT%H%M%SZ')
        
        # Create event details
        title = quote(appointment.title)
        details = []
        
        if appointment.description:
            details.append(f"תיאור: {appointment.description}")
        
        if appointment.location:
            details.append(f"מיקום: {appointment.location}")
        
        if appointment.meeting_link:
            details.append(f"קישור לפגישה: {appointment.meeting_link}")
        
        if appointment.customer:
            details.append(f"לקוח: {appointment.customer.name}")
            if appointment.customer.phone_number:
                details.append(f"טלפון: {appointment.customer.phone_number.number}")
        
        details_text = quote('\n'.join(details))
        location = quote(appointment.location or "")
        
        # Build Google Calendar URL
        url = f"https://calendar.google.com/calendar/render?action=TEMPLATE"
        url += f"&text={title}"
        url += f"&dates={start_time}/{end_time}"
        url += f"&details={details_text}"
        url += f"&location={location}"
        url += "&sf=true&output=xml"
        
        return url
    
    except Exception as e:
        print(f"Error generating Google Calendar URL: {e}")
        return "#"


def generate_ics_content(appointment):
    """Generate ICS calendar file content for appointment
    
    Args:
        appointment (Appointment): Appointment object
    
    Returns:
        str: ICS file content
    """
    try:
        # Format dates for ICS (YYYYMMDDTHHMMSSZ)
        start_time = appointment.start_time.strftime('%Y%m%dT%H%M%SZ')
        end_time = appointment.end_time.strftime('%Y%m%dT%H%M%SZ')
        created_time = appointment.created_at.strftime('%Y%m%dT%H%M%SZ')
        
        # Create unique ID for the event
        uid = f"appointment-{appointment.id}@sms4bizz.top"
        
        # Build ICS content
        ics_content = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//SMS4BIZZ//Appointment System//EN
BEGIN:VEVENT
UID:{uid}
DTSTART:{start_time}
DTEND:{end_time}
DTSTAMP:{created_time}
SUMMARY:{appointment.title}
DESCRIPTION:{appointment.description or ''}
LOCATION:{appointment.location or ''}
STATUS:CONFIRMED
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:תזכורת לפגישה
TRIGGER:-PT15M
END:VALARM
END:VEVENT
END:VCALENDAR"""
        
        return ics_content
    
    except Exception as e:
        print(f"Error generating ICS content: {e}")
        return None


def send_appointment_reminder(appointment_id, days_before=1):
    """Send appointment reminder SMS
    
    Args:
        appointment_id (int): Appointment ID
        days_before (int): Days before appointment to send reminder
    
    Returns:
        tuple: (success, error)
    """
    try:
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            return False, "פגישה לא נמצאה"
        
        # Check if reminder already sent
        if appointment.reminder_sent:
            return False, "תזכורת כבר נשלחה"
        
        # Check if appointment is in the future
        if appointment.start_time <= datetime.utcnow():
            return False, "לא ניתן לשלוח תזכורת לפגישה שכבר התקיימה"
        
        # Send reminder notification
        return send_appointment_notification(appointment_id, "reminder")
    
    except Exception as e:
        return False, str(e)


def get_upcoming_appointments(days_ahead=7):
    """Get upcoming appointments for reminder system
    
    Args:
        days_ahead (int): Number of days to look ahead
    
    Returns:
        list: List of upcoming appointments
    """
    try:
        end_date = datetime.utcnow() + timedelta(days=days_ahead)
        
        appointments = Appointment.query.filter(
            Appointment.start_time.between(datetime.utcnow(), end_date),
            Appointment.status.in_(['scheduled', 'confirmed']),
            Appointment.reminder_sent == False
        ).order_by(Appointment.start_time).all()
        
        return appointments
    
    except Exception as e:
        print(f"Error getting upcoming appointments: {e}")
        return []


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