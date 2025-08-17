# gunicorn_config.py
# Configuration for Gunicorn server

# Import the application with webhook support
import sys
import os
# Add the current directory to path if not already there
if os.path.abspath('.') not in sys.path:
    sys.path.insert(0, os.path.abspath('.'))

# Use the custom WSGI application from wsgi_app.py
# This application combines both the main app and webhook handling
# without authentication requirements
wsgi_app = 'wsgi_app:application'

# Worker settings - optimized for performance
workers = 2  # Reduced workers to prevent resource competition
threads = 4  # Optimized threads per worker
worker_class = 'sync'  # Use standard sync workers for compatibility
worker_connections = 500  # Reduced connections per worker
max_requests = 2000  # Increased before restart for better performance
max_requests_jitter = 200  # Add jitter to prevent all workers restarting at once

# Special settings for webhook handling
raw_env = ['ENABLE_EMERGENCY_WEBHOOK=True']

# Timeout settings - optimized
timeout = 120  # Reduced timeout for better responsiveness
keepalive = 60  # Shorter keepalive for quicker connection cycling
worker_timeout = 120  # Consistent with main timeout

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
