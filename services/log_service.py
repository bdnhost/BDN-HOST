import os
import logging
from datetime import datetime
import json
from collections import deque

# Configure module logger
logger = logging.getLogger(__name__)

# Define max log entries to keep in memory
MAX_LOG_ENTRIES = 100

# In-memory log store
sms_log_entries = deque(maxlen=MAX_LOG_ENTRIES)

# Log file path
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
SMS_LOG_FILE = os.path.join(LOG_DIR, 'sms.log')


def serialize_for_json(obj):
    """
    Convert objects to JSON-serializable format
    """
    if hasattr(obj, '__dict__'):
        # For model objects, extract basic attributes
        if hasattr(obj, 'id'):
            return {'id': obj.id, 'type': obj.__class__.__name__}
        return str(obj)
    elif hasattr(obj, '__iter__') and not isinstance(obj, (str, bytes)):
        # For iterables (except strings), convert each item
        return [serialize_for_json(item) for item in obj]
    else:
        return obj


def log_sms_event(event_type, data, description=None):
    """
    Log an SMS event to both file and memory store
    
    Args:
        event_type (str): Type of event (incoming, outgoing, error, etc.)
        data (dict): Event data
        description (str, optional): Human-readable description
    
    Returns:
        None
    """
    timestamp = datetime.now().isoformat()
    
    # Create log entry
    log_entry = {
        'timestamp': timestamp,
        'event_type': event_type,
        'data': data,
        'description': description or ''
    }
    
    # Add to memory store
    sms_log_entries.append(log_entry)
    
    # Format for file logging with safe JSON serialization
    try:
        serialized_data = serialize_for_json(data)
        data_str = json.dumps(serialized_data, ensure_ascii=False)
    except Exception as e:
        data_str = str(data)
        logger.warning(f"Could not serialize data for logging: {e}")
    
    log_line = f"[{timestamp}] {event_type}: {description or ''} - {data_str}"
    
    # Log to console
    if event_type == 'error':
        logger.error(log_line)
    else:
        logger.info(log_line)
    
    # Write to log file
    try:
        with open(SMS_LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(log_line + '\n')
    except Exception as e:
        logger.error(f"Failed to write to SMS log file: {str(e)}")


def get_recent_logs(limit=50):
    """
    Get recent log entries from memory store
    
    Args:
        limit (int): Maximum number of entries to return
        
    Returns:
        list: Recent log entries
    """
    return list(sms_log_entries)[-limit:]


def get_file_logs(limit=50):
    """
    Get recent log entries from file
    
    Args:
        limit (int): Maximum number of lines to return
        
    Returns:
        list: Recent log lines
    """
    try:
        if not os.path.exists(SMS_LOG_FILE):
            return ["No log file found - will be created when events occur"]
            
        with open(SMS_LOG_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            return lines[-limit:]
    except Exception as e:
        logger.error(f"Error reading SMS log file: {str(e)}")
        return [f"Error reading log file: {str(e)}"]
