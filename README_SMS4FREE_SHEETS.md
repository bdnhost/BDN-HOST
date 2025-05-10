# פתרון קליטת הודעות מ-SMS4FREE לגיליון גוגל

מסמך זה מתאר את הפתרון שפיתחנו לקליטת הודעות SMS מספק השירות SMS4FREE והעברתן לגיליון גוגל שיט, מהגיליון למערכת הודעות ה-SMS AI DASHBOARD.

## סקירה כללית

המערכת פועלת בשני שלבים:

1. **קליטת הודעות מ-SMS4FREE לגיליון גוגל**:
   - סקריפט Python אוסף הודעות חדשות מ-SMS4FREE API
   - הסקריפט מכניס את ההודעות לגיליון גוגל עם סטטוס "new"

2. **עיבוד הודעות מהגיליון למערכת ה-SMS AI**:
   - N8N workflow קורא את ההודעות החדשות מהגיליון
   - שולח אותן ל-API של מערכת SMS AI DASHBOARD
   - מעדכן את הסטטוס ומספר הפנייה בגיליון

## קבצים בפתרון

1. **`sms4free_to_sheets.py`** - סקריפט Python שמושך הודעות מ-SMS4FREE לגיליון גוגל
2. **`start_sms4free_importer.sh`** - סקריפט bash להפעלת הייבוא
3. **`google_sheets_setup_instructions.md`** - הוראות להגדרת הרשאות גוגל
4. **`sms4free_import_flow.json`** - קובץ הגדרות N8N לייבוא הודעות מהגיליון למערכת

## הגדרה ראשונית

### 1. הגדרת הרשאות Google Sheets

עקוב אחר ההוראות בקובץ `google_sheets_setup_instructions.md` כדי ליצור מפתח שירות ולהגדיר את ההרשאות הנדרשות לגישה לגוגל שיטס.

### 2. הכנת הגיליון

וודא שהגיליון כולל את העמודות הבאות:
- `sender` - מספר הטלפון של השולח
- `message` - תוכן ההודעה
- `status` - הסטטוס (new, processed, failed)
- `message_id` - המזהה שמתקבל מהמערכת
- `received_at` - מועד קבלת ההודעה ב-SMS4FREE
- `ticket_id` - מספר הפנייה שמתקבל מהמערכת
- `imported_at` - זמן עיבוד ההודעה

### 3. הגדרת API של SMS4FREE

וודא שיש לך את הפרטים הבאים:
- מפתח API של SMS4FREE
- שם משתמש וסיסמה של SMS4FREE

הגדר את פרטי ההתחברות כמשתני סביבה:
```bash
export SMS4FREE_API_KEY="your_api_key"
export SMS4FREE_USERNAME="your_username"
export SMS4FREE_PASSWORD="your_password"
```

## הפעלה

### אפשרות 1: הפעלה ידנית

הפעל את הסקריפט באופן ידני:
```bash
# Make the script executable
chmod +x start_sms4free_importer.sh

# Run the script
./start_sms4free_importer.sh
```

### אפשרות 2: הפעלה מתוזמנת עם Cron

הוסף את השורה הבאה לקובץ crontab:
```
*/15 * * * * /path/to/start_sms4free_importer.sh
```
זה יפעיל את הסקריפט כל 15 דקות.

### אפשרות 3: הפעלה דרך N8N

1. פתח את N8N
2. ייבא את הקובץ `sms4free_import_flow.json`
3. הפעל את ה-workflow

## הגדרות נוספות

### כוונון תדירות בדיקת הודעות

בקובץ `sms4free_to_sheets.py`, שנה את הפרמטר:
```python
HOURS_LOOKBACK = 24  # Look back 24 hours for messages
```

### התאמת גיליון הגוגל

בקובץ `sms4free_to_sheets.py`, שנה את ההגדרות:
```python
SPREADSHEET_ID = "your_spreadsheet_id"
SHEET_NAME = "your_sheet_name"
```

## פתרון בעיות

### בדיקת לוגים

לוגים של התהליך נשמרים ב:
```
logs/sms4free_importer.log
logs/sms4free_to_sheets.log
```

### בעיות נפוצות

1. **בעיות הרשאה בגוגל שיטס**: וודא ששיתפת את הגיליון עם כתובת המייל של חשבון השירות.
2. **בעיות התחברות ל-SMS4FREE**: וודא שפרטי ההתחברות נכונים ושה-API פעיל.
3. **כשל בעדכון הגיליון**: בדוק את ההרשאות והמבנה של הגיליון.

## הערות נוספות

- המערכת נועדה לעקוף את מגבלות ה-webhook של SMS4FREE
- אין צורך בהגדרות נוספות בצד של SMS4FREE
- הסקריפט בודק דיווחים כפולים ולא יוסיף את אותה הודעה פעמיים

## מבנה הפתרון השלם

```
SMS4FREE API -> Python Script -> Google Sheets -> N8N Workflow -> SMS AI Dashboard
```