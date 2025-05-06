# gunicorn_config.py
# Configuration for Gunicorn server

# Worker settings
workers = 1
threads = 4
worker_class = 'sync'
worker_connections = 1000
max_requests = 0
max_requests_jitter = 0

# Timeout settings
timeout = 120  # 2 minutes timeout for workers (needed for SSE connections)
keepalive = 65  # Keep connections alive for 65 seconds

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
