#!/bin/bash

# Create logs directory
mkdir -p logs

# Run pre-startup checks to verify and fix database schema
echo "Running database schema checks..."
python pre_startup_check.py

# Start the application with gunicorn
echo "Starting application..."
exec gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
