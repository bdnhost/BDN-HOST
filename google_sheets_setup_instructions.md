# הגדרת הרשאות גוגל שיטס עבור סקריפט SMS4FREE

כדי לאפשר לסקריפט לכתוב לגיליון גוגל, יש להגדיר מפתח שירות (Service Account) בגוגל קלאוד. הנה ההוראות:

## 1. יצירת מפתח שירות (Service Account):

1. לך אל [Google Cloud Console](https://console.cloud.google.com/)
2. צור פרויקט חדש או בחר פרויקט קיים
3. בתפריט הצד, לחץ על "APIs & Services" -> "Credentials"
4. לחץ על "Create Credentials" ובחר "Service Account"
5. הזן שם עבור חשבון השירות ותיאור, ולחץ "Create"
6. בשלב הבא, אתה יכול לתת תפקיד או לדלג על כך, לחץ "Continue"
7. בשלב השלישי, אתה יכול לדלג על הענקת גישה נוספת, לחץ "Done"
8. כעת, לחץ על חשבון השירות שיצרת
9. עבור ללשונית "Keys" ולחץ "Add Key" -> "Create new key"
10. בחר בפורמט JSON ולחץ "Create"
11. מפתח ה-JSON יורד למחשב שלך

## 2. הפעלת Google Sheets API:

1. עדיין ב-Google Cloud Console, עבור ל"APIs & Services" -> "Library"
2. חפש "Google Sheets API" ולחץ עליו
3. לחץ על "Enable" להפעלת ה-API

## 3. שיתוף הגיליון עם חשבון השירות:

1. פתח את גיליון הגוגל שלך
2. לחץ על כפתור "Share" בפינה הימנית העליונה
3. הזן את כתובת האימייל של חשבון השירות (מופיע בקובץ ה-JSON שהורדת, בשדה `client_email`)
4. בחר הרשאת עריכה (Editor) ולחץ "Send"

## 4. העברת קובץ המפתח לפרויקט:

1. העתק את קובץ ה-JSON שהורדת
2. שנה את שמו ל-`google_credentials.json`
3. העלה אותו לתיקיית השורש של הפרויקט

## 5. עדכון הגדרות בסקריפט:

פתח את הקובץ `sms4free_to_sheets.py` ועדכן את הפרטים הבאים בקלאס Config:

```python
# Google Sheets configuration
GOOGLE_CREDENTIALS_PATH = "google_credentials.json"  # שם קובץ האישורים
SPREADSHEET_ID = "1_IQbVZIvvoYxy2HRHQIuSoKzg8FdlNopzQXwDEbLfv4"  # ID של הגיליון
SHEET_NAME = "גיליון1"  # שם הגיליון
```

את ID של הגיליון אפשר למצוא בכתובת ה-URL כאשר הגיליון פתוח:
```
https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
```

## 6. הפעלת הסקריפט:

הפעל את הסקריפט באמצעות הפקודה:

```bash
python sms4free_to_sheets.py
```

הסקריפט יפעל מיד וימשוך את כל ההודעות מ-24 השעות האחרונות. אתה יכול להגדיר את הסקריפט לרוץ באופן אוטומטי מדי תקופה באמצעות Cron Job או מתזמן אחר.

## הגדרת הפעלה תקופתית ב-N8N:

אם ברצונך להפעיל את הסקריפט באופן תקופתי באמצעות N8N:

1. צור workflow חדש ב-N8N
2. הוסף צומת "Schedule Trigger" שיפעל בתדירות הרצויה (למשל, כל 15 דקות)
3. הוסף צומת "Execute Command" שמפעיל את הפקודה:
   ```
   python /path/to/sms4free_to_sheets.py
   ```
4. שמור והפעל את ה-workflow