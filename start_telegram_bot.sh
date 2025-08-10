#!/bin/bash
# SMS AI Dashboard - Telegram Bot Startup Script
# בוט טלגרם לשליטה מרחוק על מערכת SMS AI Dashboard

echo "🤖 Starting SMS Telegram Remote Control Bot..."
echo "=" * 50

# Check if TELEGRAM_BOT_TOKEN is set
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "❌ Error: TELEGRAM_BOT_TOKEN environment variable is not set"
    echo "Please set your Telegram bot token in Replit Secrets"
    exit 1
fi

echo "✅ Bot token found"
echo "🚀 Launching Telegram bot..."

# Run the working bot (tested and stable)
echo "🚀 Starting working Telegram bot..."
python3 telegram_bot_working.py

echo "🛑 Telegram bot stopped"