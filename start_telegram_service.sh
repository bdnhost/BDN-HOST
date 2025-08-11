#!/bin/bash
# Start Telegram Bot Service
# הפעלת שירות בוט טלגרם

echo "🚀 Starting Telegram Bot Service..."

# Kill any existing telegram processes
pkill -f telegram_bot_service.py 2>/dev/null || echo "No existing service to stop"
pkill -f stable_telegram_bot.py 2>/dev/null || echo "No existing bot to stop"

# Wait a moment for processes to stop
sleep 2

# Start the service
nohup python telegram_bot_service.py > telegram_service.log 2>&1 &
SERVICE_PID=$!

echo "✅ Telegram Bot Service started with PID: $SERVICE_PID"
echo "📋 Log file: telegram_service.log"
echo "🔍 Check status with: ps aux | grep telegram"

# Verify it's running
sleep 3
if ps -p $SERVICE_PID > /dev/null; then
    echo "🟢 Service is running successfully!"
else
    echo "❌ Service failed to start, check telegram_service.log"
fi