# gunicorn_config.py
# Configuration for Gunicorn server

# Import the application with webhook support
import sys
import os
# Add the current directory to path if not already there
if os.path.abspath('.') not in sys.path:
    sys.path.insert(0, os.path.abspath('.'))

# Import our middleware app
from webhook_only import webhook_app
from app import app
from werkzeug.middleware.dispatcher import DispatcherMiddleware

# Create the combined application
def create_combined_app():
    """Create the combined application with webhook support"""
    # Routes to dispatch to the webhook app
    webhook_paths = {
        '/': webhook_app,
        '/webhook': webhook_app,
        '/webhook_api': webhook_app,
        '/sms4free': webhook_app,
        '/sms': webhook_app,
        '/webhook/sms': webhook_app,
        '/webhook/sms4free': webhook_app,
        '/webhooks/sms4free/direct': webhook_app
    }
    
    # Create the combined app with the DispatcherMiddleware
    return DispatcherMiddleware(app, webhook_paths)

# Set the combined app as our wsgi application
wsgi_app = 'gunicorn_config:create_combined_app()'

# Worker settings
workers = 4  # More workers to handle parallel connections
threads = 6  # More threads per worker for concurrent processing
worker_class = 'sync'  # Use standard sync workers for compatibility
worker_connections = 1000
max_requests = 1000  # Restart workers after handling 1000 requests for memory cleanup
max_requests_jitter = 100  # Add jitter to prevent all workers restarting at once

# Special settings for webhook handling
raw_env = ['ENABLE_EMERGENCY_WEBHOOK=True']

# Timeout settings
timeout = 300  # 5 minutes timeout for workers (needed for SSE connections)
keepalive = 120  # Keep connections alive for 2 minutes
worker_timeout = 300  # Explicit worker timeout setting

# Server settings
bind = '0.0.0.0:5000'
backlog = 2048

# Logging settings
accesslog = '-'  # Log to stdout
errorlog = '-'   # Log to stderr
loglevel = 'info'
access_log_format = '%({X-Forwarded-For}i)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'

# Process naming
proc_name = 'sms-dashboard'

# Graceful server restart
graceful_timeout = 30

# Debug
debug = True
reload = True
reload_engine = 'auto'
