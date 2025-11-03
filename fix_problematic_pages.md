# תיקון דפים בעייתיים במערכת BDN-HOST

## בעיות שנמצאו

### דפים עם שגיאת 500 (Server Error)

- [ ] `/integrations` - UndefinedError: 'integrations_status' is undefined

### דפים עם שגיאת 404 (Not Found)

- [ ] `/admin/ai-settings` - ראוט לא קיים

### בעיות CSRF

- [ ] POST forms בטמפלטים שונים

## תיקונים לביצוע

### 1. תיקון דף `/integrations`

- לבדוק את קובץ templates/integrations.html
- לבדוק את routes.py פונקציית integrations
- לתקן את הבעיה עם integrations_status

### 2. תיקון דף `/admin/ai-settings`

- לבדוק אם יש route מתאים בקבצי routes_ai_management.py
- לוודא שהבלופרינט רשום ב-app.py

### 3. תיקון בעיות CSRF

- לבדוק את templates עם טפסים
- לוודא שיש CSRF token בכל הטפסים

## מצב נוכחי

- [ ] דף `/invoices` - תוקן (הוספתי בלופרינט)
- [ ] דף `/email/settings` - תוקן (הוספתי בלופרינט)
- [x] favicon.ico - לא חשוב למשתמש
