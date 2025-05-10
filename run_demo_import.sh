#!/bin/bash
# Script to test the SMS4FREE import functionality

# Go to project directory
cd "$(dirname "$0")"

# Make sure logs directory exists
mkdir -p logs

# Check if required environment variables are set
if [ -z "$SMS4FREE_API_KEY" ] || [ -z "$SMS4FREE_USERNAME" ] || [ -z "$SMS4FREE_PASSWORD" ]; then
  echo "חסרים משתני סביבה. יש להגדיר:"
  echo "SMS4FREE_API_KEY, SMS4FREE_USERNAME, SMS4FREE_PASSWORD"
  exit 1
fi

echo "מפעיל בדיקת חיבור ל-SMS4FREE API..."
python demo_sms4free_import.py

echo ""
echo "הבדיקה הסתיימה. ראה לוגים מפורטים בקובץ:"
echo "logs/sms4free_to_sheets.log"