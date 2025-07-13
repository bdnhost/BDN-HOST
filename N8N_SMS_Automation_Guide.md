# מדריך הקמת אוטומציה ב-N8N למערכת SMS AI

## סקירה כללית

המדריך הזה מספק הדרכה מלאה להקמת אוטומציה ב-N8N שמקבלת הודעות SMS מהמערכת שלנו, מבצעת ניתוח מתקדם, ומחזירה תוצאות למערכת.

## מה האוטומציה עושה

1. **קבלת הודעות** - מקבלת כל הודעה SMS חדשה מהמערכת
2. **ניתוח AI מתקדם** - מבצעת ניתוח מעמיק עם DeepSeek
3. **הקצאת קוד הודעה** - יוצרת קוד ייחודי לכל הודעה
4. **ניהול דחיפות** - מזהה הודעות דחופות ושולחת התראות
5. **יצירת/עדכון Leads** - מנהלת את מאגר הלידים אוטומטית
6. **תגובות אוטומטיות** - יוצרת ושולחת תגובות מותאמות
7. **סינכרון חזרה** - מעדכנת את המערכת עם כל התוצאות

## שלב 1: הכנת N8N

### 1.1 יצירת Workflow חדש
1. פתח את N8N
2. צור Workflow חדש
3. תן לו שם: "SMS AI Automation System"

### 1.2 ייבוא הWorkflow
1. העתק את התוכן מהקובץ `n8n_automation_workflow.json`
2. ב-N8N לחץ על "Import" 
3. הדבק את הJSON
4. לחץ על "Import workflow"

## שלב 2: הגדרת Keys וCredentials

### 2.1 DeepSeek API Key
1. עבור לכל צומת DeepSeek (יש 2)
2. במקום `YOUR_DEEPSEEK_API_KEY` הכנס את המפתח האמיתי
3. או הגדר Credential של N8N עם Header Auth

### 2.2 API Key של המערכת שלנו
1. צור API Key חדש במערכת שלנו (דף האינטגרציות)
2. החלף את `YOUR_API_KEY` בכל הצמתים
3. החלף את `YOUR_REPLIT_APP_URL` עם הURL האמיתי

### 2.3 Slack Webhook (אופציונלי)
1. אם רוצה התראות ב-Slack, הכנס את ה-webhook URL
2. אחרת, תוכל לכבות את הצומת הזה

## שלב 3: הגדרת Webhook במערכת שלנו

### 3.1 רישום ה-Webhook
1. בדף האינטגרציות של המערכת שלנו
2. הוסף webhook חדש:
   - **שם**: "N8N SMS Automation"
   - **URL**: `YOUR_N8N_URL/webhook/sms-analysis`
   - **Events**: `message_received`, `message_sent`, `message_analyzed`
   - **Enabled**: כן

### 3.2 בדיקת החיבור
1. בN8N, הפעל את הWebhook node
2. שלח הודעה בדיקה מהמערכת שלנו
3. וודא שהנתונים מגיעים ל-N8N

## שלב 4: הגדרת הצמתים

### 4.1 Webhook Trigger
```json
{
  "path": "webhook/sms-analysis",
  "options": {
    "rawBody": true
  }
}
```

### 4.2 מיבנה הנתונים
הצומת הזה מכין את הנתונים לעיבוד:
- יוצר message_id ייחודי
- מנקה ומסדר את הנתונים
- מכין לניתוח AI

### 4.3 ניתוח AI מתקדם
```javascript
// דוגמה לפרמטרים
{
  "model": "deepseek-chat",
  "messages": [
    {
      "role": "system",
      "content": "אתה מנתח מתקדם של הודעות SMS בעברית..."
    },
    {
      "role": "user", 
      "content": "הודעה לניתוח: " + message_content
    }
  ],
  "temperature": 0.3
}
```

### 4.4 יצירת קוד הודעה
הצומת יוצר קוד בפורמט:
```
RE-H-20241213-1430-ABC
```
כאשר:
- `RE` = Real Estate (או WD/ED/GN)
- `H` = High urgency (או L/M/C)
- `20241213` = תאריך
- `1430` = שעה
- `ABC` = קוד אקראי

## שלב 5: הגדרת נקודות הקצה במערכת

הנקודות הבאות נוספו למערכת שלנו:

### 5.1 עדכון ניתוח הודעה
```
POST /api/n8n/messages/update-analysis
```

### 5.2 יצירת/עדכון Lead
```
POST /api/n8n/leads/create-or-update
```

### 5.3 שליחת תגובה אוטומטית
```
POST /api/n8n/messages/send-response
```

### 5.4 טריגר לניתוח
```
POST /api/n8n/messages/trigger-analysis
```

### 5.5 סטטוס האינטגרציה
```
GET /api/n8n/status
```

## שלב 6: הפעלת האוטומציה

### 6.1 הפעלת הWorkflow
1. ב-N8N, הפעל את הWorkflow
2. וודא שכל הצמתים מוכנים
3. בדוק שהWebhook פעיל

### 6.2 בדיקת הזרם
1. שלח הודעה בדיקה למערכת
2. עקוב אחר העיבוד ב-N8N
3. וודא שהנתונים חוזרים למערכת

## שלב 7: ניטור והתאמות

### 7.1 לוגים
- בדוק לוגים ב-N8N
- בדוק לוגים במערכת שלנו
- מעקב אחר שגיאות

### 7.2 התאמות
- הותאם prompt לDeepSeek לפי הצרכים
- שנה הגדרות דחיפות
- התאם קטגוריות עסקיות

## שלב 8: מבני נתונים

### 8.1 נתונים נכנסים מהמערכת
```json
{
  "message_id": "12345",
  "phone_number": "0501234567",
  "message_content": "שלום, אני מעוניין בדירה",
  "direction": "inbound",
  "timestamp": "2024-12-13T14:30:00Z",
  "thread_id": "67890",
  "existing_analysis": {
    "sentiment": "positive",
    "intent": "inquiry",
    "business_category": "real_estate"
  }
}
```

### 8.2 נתונים יוצאים מהניתוח
```json
{
  "message_code": "RE-H-20241213-1430-ABC",
  "detailed_analysis": {
    "sentiment": "positive",
    "intent": "inquiry",
    "urgency": "high",
    "business_category": "real_estate",
    "confidence": 85,
    "suggested_action": "response"
  },
  "evaluation": {
    "requires_response": true,
    "is_urgent": true,
    "business_opportunity": true
  }
}
```

## שלב 9: אופטימיזציה

### 9.1 ביצועים
- הגדר timeout מתאים
- שלט בתדירות הבקשות
- אופטימיזציה של prompt

### 9.2 אמינות
- הוסף retry logic
- טיפול בשגיאות
- fallback mechanisms

## שלב 10: הרחבות אפשריות

### 10.1 אינטגרציות נוספות
- CRM systems
- Email marketing
- Calendar scheduling

### 10.2 אנליטיקה
- דשבורד ביצועים
- מדדי הצלחה
- דוחות אוטומטיים

## פתרון בעיות נפוצות

### בעיה: Webhook לא מקבל נתונים
**פתרון**: 
1. בדוק שהURL נכון
2. וודא שהAPI key תקין
3. בדוק firewall settings

### בעיה: DeepSeek לא מגיב
**פתרון**:
1. בדוק את הAPI key
2. וודא שיש credit באקאונט
3. בדוק rate limits

### בעיה: נתונים לא חוזרים למערכת
**פתרון**:
1. בדוק את הAPI endpoints
2. וודא שהמבנה נכון
3. בדוק את הלוגים

## תמיכה

אם יש בעיות או שאלות:
1. בדוק את הלוגים במערכת
2. בדוק את execution logs ב-N8N
3. השתמש בנקודת הקצה `/api/n8n/status` לבדיקה

---

**הערה חשובה**: זכור להחליף את כל הplaceholders (YOUR_API_KEY, YOUR_URL וכו') בערכים האמיתיים לפני ההפעלה.