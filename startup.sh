#!/bin/bash

# Create logs directory
mkdir -p logs

# Run pre-startup checks to verify and fix database schema
echo "Running database schema checks..."
python pre_startup_check.py

# Start the application with gunicorn
echo "Starting application with webhook-optimized settings..."

# Use our gunicorn config file for optimal settings
exec gunicorn -c gunicorn_config.py main:app
