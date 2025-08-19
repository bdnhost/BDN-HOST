#!/bin/bash

# סקריפט להתחלת מערכת טיפול עצמאי בהודעות ברקע
# Background Message Handler Startup Script

set -e

echo "🚀 התחלת מערכת טיפול עצמאי בהודעות ברקע..."
echo "🚀 Starting Background Message Handler System..."

# יצירת תיקיית logs אם לא קיימת
mkdir -p logs

# בדיקה אם המערכת כבר פועלת
PID_FILE="logs/background_handler.pid"
LOG_FILE="logs/background_handler.log"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p $PID > /dev/null 2>&1; then
        echo "✅ מערכת טיפול הרקע כבר פועלת (PID: $PID)"
        echo "✅ Background handler already running (PID: $PID)"
        exit 0
    else
        echo "🧹 מנקה קובץ PID ישן..."
        rm -f "$PID_FILE"
    fi
fi

# התחלת המערכת ברקע
echo "🚀 מתחיל מערכת טיפול הרקע..."
nohup python3 simple_background_handler.py > "$LOG_FILE" 2>&1 &
PID=$!

# שמירת PID
echo $PID > "$PID_FILE"

echo "✅ מערכת טיפול הרקע הופעלה בהצלחה!"
echo "📋 PID: $PID"
echo "📋 קובץ לוג: $LOG_FILE"
echo ""
echo "✅ Background handler started successfully!"
echo "📋 PID: $PID"
echo "📋 Log file: $LOG_FILE"

# המתנה קצרה לוידוא שהמערכת התחילה
sleep 2

if ps -p $PID > /dev/null 2>&1; then
    echo "🎉 המערכת פועלת בהצלחה!"
    echo "🎉 System is running successfully!"
else
    echo "❌ שגיאה בהתחלת המערכת"
    echo "❌ Error starting the system"
    rm -f "$PID_FILE"
    exit 1
fi