#!/bin/bash

# Create logs directory if it doesn't exist
mkdir -p logs

# Set the environment variables
export WEBHOOK_PORT=5555
export MAIN_APP_URL="http://localhost:5000"

# Kill any existing webhook processes
if [ -f logs/replit_webhook.pid ]; then
  echo "Stopping existing webhook server..."
  kill -9 $(cat logs/replit_webhook.pid) 2>/dev/null || true
  rm logs/replit_webhook.pid
fi

# Run the webhook server in the background with nohup to keep it running
echo "Starting Replit-optimized webhook server on port $WEBHOOK_PORT..."
nohup python replit_webhook_server.py > logs/replit_webhook_output.log 2>&1 &

# Give it a moment to start
sleep 2

# Check if it's running
if [ -f logs/replit_webhook.pid ]; then
  echo "Webhook server started with PID: $(cat logs/replit_webhook.pid)"
  echo "Logs are being saved to logs/replit_webhook_server.log"
  echo "Output is being saved to logs/replit_webhook_output.log"
  
  # Test the webhook server to verify it's running
  echo "Testing webhook server..."
  curl -s http://localhost:$WEBHOOK_PORT/status | jq .
else
  echo "Warning: PID file not found. Server may not have started correctly."
  # Try to find the process
  PID=$(pgrep -f "python replit_webhook_server.py")
  if [ -n "$PID" ]; then
    echo "Found server process with PID: $PID"
    echo $PID > logs/replit_webhook.pid
  else
    echo "ERROR: Server process not found!"
    echo "Check logs/replit_webhook_output.log for errors."
  fi
fi

echo ""
echo "You can test the webhook by sending a request like this:"
echo "curl -X POST -d \"sender=0544995151&receiver=0532062346&msg=בדיקה\" http://localhost:$WEBHOOK_PORT/sms4free"