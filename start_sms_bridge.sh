#!/bin/bash
#
# הפעלת שרת גישור SMS משופר
# 
# סקריפט זה מפעיל את שרת הגישור שמטפל בקבלת הודעות SMS4FREE
# ומעביר אותן למערכת הראשית
#

# הגדרת משתנים
BRIDGE_PORT=5555
MAIN_SYSTEM_URL="http://localhost:5000/api/external/receive-message"

# קבלת API key מהסביבה או שימוש בברירת מחדל שנמצאת בקובץ
API_KEY_FILE=".sms_bridge_api_key"
API_KEY=""

if [ -f "$API_KEY_FILE" ]; then
    API_KEY=$(cat "$API_KEY_FILE")
else
    # בדיקה האם יש API key מוגדר כמשתנה סביבה
    if [ -n "$MAIN_SYSTEM_API_KEY" ]; then
        API_KEY="$MAIN_SYSTEM_API_KEY"
        echo "$API_KEY" > "$API_KEY_FILE"
        echo "נשמר API key מהסביבה לקובץ $API_KEY_FILE"
    fi
fi

# יצירת תיקיית לוגים אם לא קיימת
mkdir -p logs

# קביעת שם קובץ הלוג
LOG_FILE="logs/sms_bridge_$(date +%Y%m%d_%H%M%S).log"

echo "================================================="
echo "   הפעלת שרת גישור SMS משופר"
echo "================================================="
echo ""
echo "פורט: $BRIDGE_PORT"
echo "כתובת מערכת ראשית: $MAIN_SYSTEM_URL"
echo "API key מוגדר: $([ -n "$API_KEY" ] && echo "כן" || echo "לא")"
echo "קובץ לוגים: $LOG_FILE"
echo ""

# הפעלת השרת
if [ -n "$API_KEY" ]; then
    echo "מפעיל שרת גישור עם API key..."
    python enhanced_sms_bridge.py --port $BRIDGE_PORT --url "$MAIN_SYSTEM_URL" --api-key "$API_KEY" 2>&1 | tee -a "$LOG_FILE"
else
    echo "מפעיל שרת גישור ללא API key..."
    python enhanced_sms_bridge.py --port $BRIDGE_PORT --url "$MAIN_SYSTEM_URL" 2>&1 | tee -a "$LOG_FILE"
fi

# שמירת קוד היציאה של הפקודה האחרונה
EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "שרת הגישור הסתיים בהצלחה."
else
    echo "שגיאה בהפעלת שרת הגישור. קוד יציאה: $EXIT_CODE"
    echo "בדוק את קובץ הלוג: $LOG_FILE"
fi