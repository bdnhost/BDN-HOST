#!/bin/bash

# Create logs directory if it doesn't exist
mkdir -p logs
mkdir -p logs/incoming_messages

# Kill any existing webhook processes
if [ -f logs/standalone_webhook.pid ]; then
  echo "Stopping existing webhook server..."
  kill -9 $(cat logs/standalone_webhook.pid) 2>/dev/null || true
  rm logs/standalone_webhook.pid
fi

# Set the webhook port
export WEBHOOK_PORT=5555

# Start the webhook server in the background
echo "Starting standalone webhook server on port $WEBHOOK_PORT..."
nohup python standalone_webhook.py > logs/standalone_webhook_output.log 2>&1 &

# Wait for the server to start
sleep 2

# Check if the server is running
if [ -f logs/standalone_webhook.pid ]; then
  echo "Webhook server started with PID: $(cat logs/standalone_webhook.pid)"
  echo "Logs are being saved to logs/standalone_webhook.log"
  
  # Test the server
  echo "Testing webhook server..."
  curl -s http://localhost:$WEBHOOK_PORT/status
else
  echo "Warning: PID file not found. Server may not have started correctly."
  # Look for the process
  PID=$(pgrep -f "python standalone_webhook.py")
  if [ -n "$PID" ]; then
    echo "Found server process with PID: $PID"
    echo $PID > logs/standalone_webhook.pid
  else
    echo "ERROR: Server process not found!"
  fi
fi

echo ""
echo "You can test the webhook by sending a request like this:"
echo "curl -X POST -d \"sender=0544995151&receiver=0532062346&msg=בדיקה\" http://localhost:$WEBHOOK_PORT/sms4free"