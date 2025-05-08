#!/bin/bash

# Set environment variables for timezone
export TZ=Asia/Jerusalem

# Create logs directory if it doesn't exist
mkdir -p logs

# Start the webhook forwarder with direct URL to main app
export MAIN_APP_URL="https://ai-message-analytics-yaaqovb.replit.app"
export WEBHOOK_PORT=5555

echo "Starting webhook forwarder on port 5555, forwarding to $MAIN_APP_URL"
echo "Using timezone: $TZ"

# Start webhook forwarder in the background
python webhook_forwarder.py > logs/webhook_forwarder.log 2>&1 &

# Save the PID for later
echo $! > logs/webhook_forwarder.pid

echo "Webhook forwarder started with PID: $(cat logs/webhook_forwarder.pid)"
echo "Logs are being saved to logs/webhook_forwarder.log"

# Wait a moment for the server to start
sleep 3

# Test if the server is running
curl -s http://localhost:5555/status

echo ""
echo "Webhook forwarder is now running. Test it with:"
echo "curl -X POST -d \"sender=0544995151&receiver=0532062346&msg=בדיקה\" http://localhost:5555/sms4free"