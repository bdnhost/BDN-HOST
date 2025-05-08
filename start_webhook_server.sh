#!/bin/bash

# Create logs directory if it doesn't exist
mkdir -p logs

# Start the webhook server
echo "Starting webhook server on port 5555..."
python webhook_api.py > logs/webhook_server.log 2>&1 &

# Save the PID for later
echo $! > logs/webhook_server.pid

echo "Webhook server started with PID: $(cat logs/webhook_server.pid)"
echo "Logs are being saved to logs/webhook_server.log"