# הוראות התקנה והרצה מקומיות - BDN-HOST SMS Dashboard

## סקירה כללית

היישום שלך הוא מערכת מתקדמת לניהול SMS, לקוחות וקמפיינים שפותחה עבור Flask עם SQLAlchemy. המערכת כוללת הרבה תכונות מתקדמות כולל:

- ניהול SMS (SMS4FREE, Twilio)
- ניתוח AI של הודעות
- ניהול לקוחות ולידים
- קמפיינים אוטומטיים
- ניהול מותגים
- חשבוניות והזמנות
- אינטגרציות (WordPress, Google Sheets)
- נחיל AI לטיפול אוטונומי

## דרישות מערכת

- **מערכת הפעלה**: Windows 10/11
- **Python**: גרסה 3.11 או גרסה חדשה יותר
- **תמיכה ב-Visual C++ Build Tools** (לחבילות Python)
- **זיכרון**: מינימום 4GB RAM
- **דיסק**: מינימום 2GB מקום פנוי

## שלבי ההתקנה

### שלב 1: הכנת סביבת Python

```cmd
# ודא שיש לך Python 3.11+ מותקן
python --version

# אם אין לך Python, הורד מ:
# https://www.python.org/downloads/windows/
```

### שלב 2: יצירת סביבה וירטואלית

```cmd
# צור תיקיית הפרויקט
cd c:\Users\User\Desktop\BDN-HOST

# צור סביבה וירטואלית
python -m venv venv

# הפעל את הסביבה הווירטואלית
venv\Scripts\activate
```

### שלב 3: התקנת dependencies

```cmd
# התקן את כל החבילות הנדרשות
pip install -r pyproject.toml

# או התקן בנפרד אם יש בעיות
pip install flask flask-sqlalchemy flask-login flask-wtf flask-cors
pip install sqlalchemy alembic
pip install psycopg2-binary
pip install gunicorn
pip install pandas openpyxl requests
pip install python-dotenv beautifulsoup4 lxml
pip install twilio openai sendgrid
pip install python-telegram-bot
```

### שלב 4: יצירת קובץ .env

צור קובץ `.env` בתיקיית הבסיס של הפרויקט:

```env
# Database Configuration
DATABASE_URL=sqlite:///instance/sms_dashboard.db

# Flask Configuration
SESSION_SECRET=your-super-secret-key-change-this-in-production
DEBUG=True
ALLOWED_ORIGINS=http://localhost:5000,http://127.0.0.1:5000

# SMS4FREE Configuration (אופציונלי)
SMS4FREE_API_KEY=your-api-key
SMS4FREE_USERNAME=your-username
SMS4FREE_PASSWORD=your-password
SMS4FREE_API_URL=https://api.sms4free.co.il/ApiSMS/v2/SendSMS

# Twilio Configuration (אופציונלי)
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=your-phone-number

# AI Providers (אופציונלי)
DEEPSEEK_API_KEY=your-deepseek-key
OPENROUTER_API_KEY=your-openrouter-key

# Google Sheets Integration (אופציונלי)
GOOGLE_SHEETS_API_KEY=your-google-sheets-key

# Email Configuration (אופציונלי)
SENDGRID_API_KEY=your-sendgrid-key

# Timezone Configuration
TIMEZONE=Asia/Jerusalem
DEFAULT_COUNTRY_CODE=972

# Application Settings
AUTO_RESPONSE_ENABLED=true
DEFAULT_SENDER_NUMBER=0532062346
```

### שלב 5: הכנת מסד הנתונים

```cmd
# יצירת טבלאות מסד הנתונים
python -c "from app import app; from models import db; app.app_context().push(); db.create_all(); print('Database tables created successfully')"

# או הפעל את migration אם קיים
python run_migration.py
```

### שלב 6: יצירת משתמש אדמין (אופציונלי)

```cmd
# יצירת משתמש אדמין ראשון
python -c "from app import app; from models import User, db; app.app_context().push(); user = User(username='admin', email='admin@example.com', is_admin=True); user.set_password('admin123'); db.session.add(user); db.session.commit(); print('Admin user created: admin/admin123')"
```

## הרצת היישום

### אפשרות 1: הרצה ישירה

```cmd
# ודא שהסביבה הווירטואלית מופעלת
venv\Scripts\activate

# הפעל את היישום
python main.py
```

### אפשרות 2: הרצה עם Gunicorn (מומלץ לפרודקשן)

```cmd
# התקן Gunicorn
pip install gunicorn

# הפעל את היישום
gunicorn --bind 0.0.0.0:5000 --workers 4 main:app
```

### אפשרות 3: הרצה במצב פיתוח

```cmd
# הפעל עם Flask development server
export FLASK_APP=main.py
export FLASK_ENV=development
python main.py
```

## בדיקת ההתקנה

1. **פתח דפדפן** ועבור לכתובת: http://localhost:5000
2. **בדוק את נתיבי ה-API**:
   - http://localhost:5000/api/notifications
   - http://localhost:5000/api/messages
   - http://localhost:5000/webhooks/sms4free/direct

3. **בדוק את מסד הנתונים**: התיקיה `instance/` צריכה להכיל את הקובץ `sms_dashboard.db`

## תכונות עיקריות לבדיקה

### 1. ניהול SMS

- **נתיבי Webhook**: `/sms`, `/sms4free`, `/webhook/sms4free/direct`
- **שליחת SMS**: דרך הממשק האדמיני

### 2. ניהול לקוחות ולידים

- **API**: `/api/leads`, `/api/customers`
- **ממשק**: ברשימה ללקוחות בחלק האדמיני

### 3. קמפיינים

- **API**: `/api/campaigns`
- **ממשק**: ברשימה לקמפיינים

### 4. ניתוח AI

- **שירותי AI**: ניתוח הודעות אוטומטי
- **נחיל AI**: טיפול אוטונומי בהודעות

## פתרון בעיות נפוצות

### בעיה: ModuleNotFoundError

```cmd
# פתרון: התקן dependencies נוספים
pip install --upgrade pip
pip install -r pyproject.toml --no-cache-dir
```

### בעיה: Database Error

```cmd
# פתרון: צור מחדש את מסד הנתונים
rm instance/sms_dashboard.db
python -c "from app import app; from models import db; app.app_context().push(); db.create_all()"
```

### בעיה: Port Already in Use

```cmd
# פתרון: הפעל על פורט אחר
python main.py --port 5001
```

### בעיה: CORS Error

```cmd
# פתרון: ודא ש-ALLOWED_ORIGINS מוגדר נכון ב-.env
ALLOWED_ORIGINS=http://localhost:5000
```

## הגדרות לפרודקשן

### 1. משתני סביבה לפרודקשן

```env
DEBUG=False
SESSION_SECRET=generate-a-strong-secret-key-here
DATABASE_URL=postgresql://user:password@localhost/dbname
ALLOWED_ORIGINS=https://yourdomain.com
```

### 2. הגדרות אבטחה

- החלף את `SESSION_SECRET` במפתח חזק
- השתמש ב-HTTPS
- הגדר CORS לדומיין הנכון
- עדכן הרשאות משתמשים

### 3. מסד נתונים לפרודקשן

- השתמש ב-PostgreSQL במקום SQLite
- הגדר backup אוטומטי
- הגדר connection pooling

## תמיכה ומידע נוסף

- **לוגים**: התיקיה `logs/` מכילה לוגים מפורטים
- **מסד נתונים**: התיקיה `instance/` מכילה את מסד הנתונים
- **תמיכה**: בדוק את הלוגים לבעיות

## הערות חשובות

1. **הסביבה הווירטואלית**: תמיד הפעל את `venv\Scripts\activate` לפני הרצה
2. **קובץ .env**: חשוב ליצור אותו עם הגדרות נכונות
3. **מפתחות API**: רובם אופציונליים להתחלה, אבל נדרשים לפונקציונליות מלאה
4. **הרשאות**: בדוק שהמשתמש הנוכחי יכול לכתוב לתיקיית הפרויקט

---

_הוראות אלה מתאימות לWindows. למשתמשי Mac/Linux, התאם את הפקודות בהתאם._
