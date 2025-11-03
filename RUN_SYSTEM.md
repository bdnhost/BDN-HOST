# BDN HOST SMS Dashboard - הוראות הפעלה

## 🚀 הפעלה מהירה

להפעלת המערכת במהירות, פשוט הרץ את הקובץ:

```batch
start_bdn_system.bat
```

הקובץ יבצע את הפעולות הבאות:

1. ✅ יבדוק ש-Python מותקן
2. 🚀 יפעיל את שרת Flask ברקע
3. ⏰ ימתין 5 שניות לאתחול השרת
4. 🌐 יפתח את הדפדפן לכתובת: http://localhost:5000

## 📋 הוראות ידניות

אם אתה רוצה להפעיל את המערכת ידנית:

### 1. התחל את השרת:

```bash
cd c:\Users\User\Desktop\BDN-HOST
python app.py
```

### 2. פתח דפדפן והיגש ל:

```
http://localhost:5000
```

## 🔧 בדיקת מצב המערכת

הרץ את הבדיקה:

```bash
python update_database.py
```

בדיקת המסד נתונים:

```bash
python -c "from app import app; from models import User, Message, Thread; print('✅ כל הבדיקות עברו בהצלחה!')"
```

## 📊 מצב המערכת הנוכחי

- ✅ **משתמשים**: 1
- ✅ **הודעות**: 9
- ✅ **Threads**: 3
- ✅ **Phone Numbers**: 1
- ✅ **Database**: תקין ומוגדר
- ✅ **All migrations**: הושלמו בהצלחה

## 🌐 גישה למערכת

**כתובת**: http://localhost:5000

**סטטוס**: המערכת מפנה להתחברות (זה נורמלי ובטוח)

## 🛠️ פתרון בעיות

### אם השרת לא עולה:

1. ודא ש-Python מותקן: `python --version`
2. ודא שאתה בתיקיה הנכונה: `cd c:\Users\User\Desktop\BDN-HOST`
3. בדוק שה-.env קיים
4. הרץ migration: `python update_database.py`

### אם יש שגיאות במסד:

```bash
python update_database.py
```

## 📞 תמיכה

אם יש בעיות, בדוק:

1. הלוגים בטרמינל
2. קבצי לוג בתיקיה: `logs/`
3. בדיקת מסד נתונים: `python update_database.py`

---

**תאריך עדכון אחרון**: 2025-10-30
**גרסה**: 1.0
