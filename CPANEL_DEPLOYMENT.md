# מדריך פריסה ל-cPanel - BDN-HOST

## סקירה כללית

מדריך זה מסביר כיצד לפרוס את מערכת BDN-HOST על שרת שיתופי עם cPanel.

---

## דרישות מקדימות

- חשבון אחסון עם cPanel
- תמיכה ב-Python 3.11 ומעלה
- גישה ל-SSH (מומלץ) או File Manager
- תמיכה ב-Passenger (רוב שרתי cPanel)

---

## שלב 1: הכנת השרת

### 1.1 יצירת סביבה וירטואלית

התחבר ל-SSH ובצע:

```bash
# כניסה לתיקיית הבית
cd ~

# יצירת תיקיית סביבות וירטואליות
mkdir -p virtualenv

# יצירת סביבה וירטואלית עם Python 3.11
cd virtualenv
python3.11 -m venv bdn-host
```

או דרך cPanel:
1. לך ל "Setup Python App" בקפנל
2. צור אפליקציה חדשה עם Python 3.11
3. שמור את הנתיב לסביבה הוירטואלית

### 1.2 העלאת קבצי האפליקציה

העלה את כל הקבצים לתיקייה (בחר אחת מהאפשרויות):

**אפשרות א' - בתיקיית public_html:**
```
/home/YOUR_USERNAME/public_html/bdn-host/
```

**אפשרות ב' - בתיקייה נפרדת עם subdomain:**
```
/home/YOUR_USERNAME/bdn-host/
```

### 1.3 התקנת תלויות

```bash
# הפעלת הסביבה הוירטואלית
source ~/virtualenv/bdn-host/bin/activate

# כניסה לתיקיית האפליקציה
cd ~/public_html/bdn-host

# התקנת התלויות
pip install -r requirements.txt
```

---

## שלב 2: הגדרת קבצי קונפיגורציה

### 2.1 יצירת קובץ .env

```bash
# העתקת קובץ הדוגמא
cp .env.production .env

# עריכת הקובץ
nano .env
```

**חובה לשנות:**
- `SESSION_SECRET` - מפתח סודי ייחודי (32+ תווים)
- `DATABASE_URL` - כתובת מסד הנתונים
- מפתחות API לשירותים שבשימוש

### 2.2 עדכון קובץ .htaccess

ערוך את קובץ `.htaccess` והחלף:
```
YOUR_USERNAME -> שם המשתמש שלך בשרת
```

### 2.3 עדכון passenger_wsgi.py

ערוך את הנתיב לסביבה הוירטואלית:
```python
INTERP = os.path.expanduser("~/virtualenv/bdn-host/3.11/bin/python")
```

---

## שלב 3: הגדרת מסד הנתונים

### אפשרות א' - SQLite (פשוט)

SQLite יעבוד אוטומטית. ודא שתיקיית `instance` קיימת:
```bash
mkdir -p instance
chmod 755 instance
```

### אפשרות ב' - MySQL (מומלץ)

1. צור מסד נתונים ב-cPanel (MySQL Databases)
2. צור משתמש וסיסמא
3. עדכן את `.env`:
```
DATABASE_URL=mysql://user:password@localhost/database_name
```

### הרצת מיגרציות

```bash
source ~/virtualenv/bdn-host/bin/activate
cd ~/public_html/bdn-host
flask db upgrade
```

---

## שלב 4: הגדרת Python App ב-cPanel

### דרך ממשק cPanel:

1. לך ל "Setup Python App"
2. לחץ "Create Application"
3. הגדר:
   - **Python version:** 3.11
   - **Application root:** /home/USERNAME/public_html/bdn-host
   - **Application URL:** your-domain.com
   - **Application startup file:** passenger_wsgi.py
   - **Application Entry point:** application

4. לחץ "Create"
5. לחץ "Run Pip Install" והזן: `-r requirements.txt`

---

## שלב 5: הגדרת הרשאות

```bash
# הרשאות לתיקיות
chmod 755 ~/public_html/bdn-host
chmod 755 ~/public_html/bdn-host/static
chmod 755 ~/public_html/bdn-host/templates

# הרשאות מוגבלות לקבצים רגישים
chmod 600 ~/public_html/bdn-host/.env
chmod 700 ~/public_html/bdn-host/instance
chmod 700 ~/public_html/bdn-host/logs

# הרשאות לקבצי מסד נתונים
chmod 600 ~/public_html/bdn-host/instance/*.db
```

---

## שלב 6: בדיקה

### 6.1 בדיקת האפליקציה

גש לכתובת האתר שלך בדפדפן. אם הכל תקין, תראה את דף הבית.

### 6.2 בדיקת לוגים

```bash
# בדיקת לוג Passenger
tail -f ~/public_html/bdn-host/logs/passenger.log

# בדיקת לוג האפליקציה
tail -f ~/public_html/bdn-host/logs/app.log
```

### 6.3 פתרון בעיות נפוצות

**שגיאה 500:**
- בדוק לוגים
- ודא שכל התלויות הותקנו
- ודא ש-.env מוגדר נכון

**שגיאה 403:**
- בדוק הרשאות קבצים
- ודא ש-.htaccess תקין

**האפליקציה לא עולה:**
- הפעל מחדש את האפליקציה ב-cPanel
- בדוק את נתיב הסביבה הוירטואלית

---

## שלב 7: הגדרות נוספות

### 7.1 הגדרת SSL

1. לך ל "SSL/TLS" ב-cPanel
2. הפעל Let's Encrypt או העלה תעודה
3. הפעל HTTPS בלבד

### 7.2 הגדרת Cron Jobs

לבוט טלגרם ומשימות רקע:
```bash
# הוסף ל-Cron Jobs ב-cPanel:
*/5 * * * * cd ~/public_html/bdn-host && ~/virtualenv/bdn-host/bin/python background_tasks.py
```

### 7.3 גיבויים

הגדר גיבוי יומי ב-cPanel עבור:
- תיקיית האפליקציה
- מסד הנתונים

---

## מבנה הקבצים הסופי

```
/home/YOUR_USERNAME/
├── virtualenv/
│   └── bdn-host/           # סביבה וירטואלית
│       └── bin/
│           └── python
└── public_html/
    └── bdn-host/           # קבצי האפליקציה
        ├── passenger_wsgi.py
        ├── .htaccess
        ├── .env
        ├── app.py
        ├── main.py
        ├── config.py
        ├── requirements.txt
        ├── static/
        ├── templates/
        ├── services/
        ├── instance/
        │   └── sms_dashboard.db
        └── logs/
```

---

## תמיכה

אם נתקלת בבעיות:
1. בדוק את הלוגים
2. ודא שכל ההגדרות נכונות
3. הפעל מחדש את האפליקציה ב-cPanel

---

## רשימת בדיקה לפני עליה לאוויר

- [ ] קובץ `.env` מוגדר עם ערכים אמיתיים
- [ ] `SESSION_SECRET` שונה לערך ייחודי
- [ ] `DEBUG=False` בסביבת ייצור
- [ ] הרשאות קבצים מוגדרות נכון
- [ ] SSL/HTTPS פעיל
- [ ] מסד נתונים מוגדר ועובד
- [ ] לוגים נכתבים כראוי
- [ ] גיבויים מוגדרים
