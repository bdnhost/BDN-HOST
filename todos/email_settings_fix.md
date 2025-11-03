# תיקון בעיית הגדרות תיבת דואר

## מטרה

לתקן את השגיאה "Method Not Allowed" בעת שמירת הגדרות תיבת דואר

## הבעיה

```
Method Not Allowed
The method is not allowed for the requested URL.
http://localhost:5000/email/settings
```

## רשימת משימות

- [ ] בדוק את routes_email.py לטיפול בהגדרות
- [ ] בדוק את templates/email/settings.html לטופס
- [ ] זהה את הבעיה עם HTTP method
- [ ] תקן את השיטה (GET/POST)
- [ ] בדוק CSRF tokens
- [ ] בדוק שהטופס נשלח נכון
- [ ] בדוק את השמירה למסד נתונים
- [ ] בדיקת תיקון מלאה

## קבצים רלוונטיים

- routes_email.py
- templates/email/settings.html
- models_email.py (אם קיים)
