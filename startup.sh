#!/bin/bash

# Create logs directory
mkdir -p logs

# Run pre-startup checks to verify and fix database schema
echo "Running database schema checks..."
python pre_startup_check.py

# Start the application with gunicorn
echo "Starting application with optimized SSE settings..."
python -m run_with_config.py
# In case the custom script fails, fall back to standard settings
exec gunicorn --bind 0.0.0.0:5000 --timeout 120 --workers 1 --threads 4 --reuse-port --reload main:app
