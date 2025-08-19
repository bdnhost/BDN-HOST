#!/bin/bash

# סקריפט לעצירת מערכת טיפול עצמאי בהודעות ברקע
# Background Message Handler Stop Script

set -e

echo "🛑 עוצר מערכת טיפול עצמאי בהודעות ברקע..."
echo "🛑 Stopping Background Message Handler System..."

PID_FILE="logs/background_handler.pid"

if [ ! -f "$PID_FILE" ]; then
    echo "ℹ️ מערכת טיפול הרקע לא פועלת (קובץ PID לא נמצא)"
    echo "ℹ️ Background handler is not running (PID file not found)"
    exit 0
fi

PID=$(cat "$PID_FILE")

if ! ps -p $PID > /dev/null 2>&1; then
    echo "ℹ️ מערכת טיפול הרקע לא פועלת"
    echo "ℹ️ Background handler is not running"
    rm -f "$PID_FILE"
    exit 0
fi

echo "🛑 עוצר תהליך $PID..."
echo "🛑 Stopping process $PID..."

# שליחת SIGTERM
kill -TERM $PID

# המתנה לעצירה חלקה
for i in {1..10}; do
    if ! ps -p $PID > /dev/null 2>&1; then
        echo "✅ המערכת נעצרה בהצלחה"
        echo "✅ System stopped successfully"
        rm -f "$PID_FILE"
        exit 0
    fi
    sleep 1
done

# אם התהליך עדיין פועל, כפה עצירה
echo "⚠️ כופה עצירה..."
echo "⚠️ Forcing stop..."
kill -KILL $PID

sleep 1

if ! ps -p $PID > /dev/null 2>&1; then
    echo "✅ המערכת נעצרה בהצלחה"
    echo "✅ System stopped successfully"
    rm -f "$PID_FILE"
else
    echo "❌ שגיאה בעצירת המערכת"
    echo "❌ Error stopping the system"
    exit 1
fi