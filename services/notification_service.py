import logging
import json
import time
from queue import Queue, Empty, Full
from threading import Lock, Thread
from datetime import datetime

logger = logging.getLogger(__name__)

# Notification queue for each client
clients = {}
clients_lock = Lock()

# Global notification queue for broadcasting to all clients
# This prevents individual client queues from blocking
global_notification_queue = Queue(maxsize=100)  # Limit queue size to prevent memory issues

# Counter for client IDs
client_id_counter = 0
id_lock = Lock()


def get_client_id():
    """
    Generate a unique client ID
    
    Returns:
        int: A unique client ID
    """
    global client_id_counter
    with id_lock:
        client_id_counter += 1
        return client_id_counter


def register_client():
    """
    Register a new SSE client
    
    Returns:
        int: The client ID
    """
    client_id = get_client_id()
    with clients_lock:
        clients[client_id] = Queue()
    logger.info(f"Registered SSE client: {client_id}")
    return client_id


def unregister_client(client_id):
    """
    Unregister an SSE client
    
    Args:
        client_id (int): The client ID to unregister
    """
    with clients_lock:
        if client_id in clients:
            del clients[client_id]
    logger.info(f"Unregistered SSE client: {client_id}")


def format_sse_event(data, event=None):
    """
    Format data for SSE
    
    Args:
        data (dict): The data to send
        event (str, optional): The event name
    
    Returns:
        str: Formatted SSE data
    """
    message = f"data: {json.dumps(data)}\n"
    if event is not None:
        message = f"event: {event}\n{message}"
    return f"{message}\n"


def format_sse_ping():
    """
    Format a ping event for SSE to keep the connection alive
    
    Returns:
        str: Formatted SSE ping
    """
    return f"event: ping\ndata: {json.dumps({'time': time.time()})}\n\n"


def process_global_notifications():
    """
    Process notifications from the global queue and distribute to client queues
    This runs in a separate thread to prevent blocking
    """
    while True:
        try:
            # Get a notification from the global queue (non-blocking)
            try:
                notification = global_notification_queue.get(block=True, timeout=1)
            except Empty:
                # No notifications in queue, continue loop
                time.sleep(0.1)
                continue
                
            # Send to all clients
            with clients_lock:
                for client_id, queue in list(clients.items()):
                    try:
                        # Use non-blocking put to prevent deadlock
                        queue.put(notification, block=False)
                    except Full:
                        # Client queue is full, log and continue
                        logger.warning(f"Client {client_id} queue is full, dropping notification")
            
            # Mark task as done
            global_notification_queue.task_done()
            
        except Exception as e:
            logger.error(f"Error processing notification: {str(e)}")
            time.sleep(0.5)  # Sleep to prevent CPU spike on error


def send_notification(data, event=None):
    """
    Send a notification to all connected clients
    
    Args:
        data (dict): The notification data
        event (str, optional): The event name
    """
    if not clients:
        return
    
    formatted_data = format_sse_event(data, event)
    
    try:
        # Add to global queue with timeout to prevent blocking
        global_notification_queue.put(formatted_data, block=True, timeout=0.5)
        logger.debug(f"Queued notification for {len(clients)} clients: {event if event else 'message'}")
    except Full:
        logger.warning("Global notification queue is full, dropping notification")
    except Exception as e:
        logger.error(f"Error queuing notification: {str(e)}")
        # Fallback to direct client queuing (old method) if global queue fails
        with clients_lock:
            for client_id, queue in list(clients.items()):
                try:
                    queue.put(formatted_data, block=False)
                except Full:
                    # Skip if client queue is full
                    pass


def notify_new_message(message_data):
    """
    Send a notification for a new message
    
    Args:
        message_data (dict): Data about the new message
    """
    notification = {
        'type': 'new_message',
        'payload': message_data,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    # Send as both a generic notification and a specific event
    send_notification(notification)
    send_notification(message_data, 'new_message')


def notify_new_lead(lead_data):
    """
    Send a notification for a new lead
    
    Args:
        lead_data (dict): Data about the new lead
    """
    notification = {
        'type': 'new_lead',
        'payload': lead_data,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    # Send as both a generic notification and a specific event
    send_notification(notification)
    send_notification(lead_data, 'new_lead')


def notify_system_event(message):
    """
    Send a system notification
    
    Args:
        message (str): The notification message
    """
    notification = {
        'type': 'system',
        'message': message,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    send_notification(notification)


def get_message_notification_data(message):
    """
    Format a Message object for notification
    
    Args:
        message (Message): The message object
    
    Returns:
        dict: Formatted message data for notification
    """
    # Get phone number using sender_id which is a foreign key
    from models import PhoneNumber
    phone_number_obj = PhoneNumber.query.get(message.sender_id) if message.sender_id else None
    phone_number = phone_number_obj.number if phone_number_obj else 'Unknown'
    
    data = {
        'id': message.id,
        'from': phone_number,
        'content': message.content,
        'thread_id': message.thread_id,
        'direction': message.direction,
        'created_at': message.sent_at.isoformat() if message.sent_at else None,
    }
    
    # Add additional fields if available
    if hasattr(message, 'business_category') and message.business_category:
        data['business_category'] = message.business_category
        
    if hasattr(message, 'ticket_id') and message.ticket_id:
        data['ticket_id'] = message.ticket_id
    
    return data


def get_lead_notification_data(lead):
    """
    Format a Lead object for notification
    
    Args:
        lead (Lead): The lead object
    
    Returns:
        dict: Formatted lead data for notification
    """
    data = {
        'id': lead.id,
        'name': lead.name,
        'phone_number': lead.phone_number.number if lead.phone_number else None,
        'email': lead.email,
        'status': lead.status,
        'business_category': lead.business_category,
        'source': lead.source,
        'created_at': lead.created_at.isoformat() if lead.created_at else None,
    }
    
    return data


def notify_lead_update(lead_data):
    """
    Send a notification for a lead update
    
    Args:
        lead_data (dict): Data about the updated lead
    """
    notification = {
        'type': 'lead_update',
        'payload': lead_data,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    # Send as both a generic notification and a specific event
    send_notification(notification)
    send_notification(lead_data, 'lead_update')


def notify_message_status_change(message, status):
    """
    Send a notification for a message status change
    
    Args:
        message (Message): The message object
        status (str): The new status ('read' or 'unread')
    """
    notification = {
        'type': 'message_status_change',
        'payload': {
            'id': message.id,
            'status': status,
            'message_content': message.content[:50] + '...' if len(message.content) > 50 else message.content,
            'timestamp': datetime.utcnow().isoformat()
        },
        'timestamp': datetime.utcnow().isoformat()
    }
    
    # Send as both a generic notification and a specific event
    send_notification(notification)
    send_notification(notification['payload'], 'message_status_change')
