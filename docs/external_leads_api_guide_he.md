# מדריך שימוש ב-API לקבלת לידים חיצוניים
## SMS AI Dashboard - External Leads API

### סקירה כללית
ה-API שלנו מאפשר לך לקבל לידים מכל מקור חיצוני ישירות למערכת ניהול הלידים. זה כולל פייסבוק, גוגל אדס, טפסים באתרים, ועוד.

---

## 🔑 קבלת מפתח API

### מפתחות זמינים:
- `facebook_leads` - לקבלת לידים מפייסבוק
- `google_ads` - לקבלת לידים מגוגל אדס  
- `website_forms` - לקבלת לידים מטפסים באתרים
- `landing_pages` - לקבלת לידים מדפי נחיתה
- `general_api_2024_secure_key` - מפתח כללי לכל המקורות

**חשוב:** שמור את המפתחות במקום בטוח ואל תחשוף אותם.

---

## 📋 נקודות קצה זמינות

### 1. יצירת ליד בודד
**כתובת:** `POST /api/leads/create`

### 2. יצירת מספר לידים בבת אחת 
**כתובת:** `POST /api/leads/bulk`

### 3. בדיקת סטטוס המערכת
**כתובת:** `GET /api/leads/status`

---

## 🚀 דוגמאות מעשיות

### דוגמה 1: הוספת ליד מפייסבוק

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -H "X-API-Key: facebook_leads" \
  -d '{
    "name": "דוד כהן",
    "phone": "0521234567",
    "email": "david@example.com", 
    "source": "facebook_leads",
    "notes": "מעוניין בפיתוח אתר לעסק",
    "business_category": "web_development"
  }' \
  https://your-domain.com/api/leads/create
```

**תגובה מצופה:**
```json
{
  "success": true,
  "message": "Lead created successfully", 
  "lead_id": 534,
  "lead_name": "דוד כהן",
  "source": "facebook_leads"
}
```

### דוגמה 2: הוספת לידים מגוגל אדס (כמויות)

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -H "X-API-Key: google_ads" \
  -d '{
    "leads": [
      {
        "name": "שרה לוי",
        "phone": "0525555555", 
        "source": "google_ads",
        "notes": "חיפשה 'עיצוב לוגו'",
        "campaign": "עיצוב גרפי 2024"
      },
      {
        "name": "מיכל רוזן",
        "email": "michal@test.com",
        "source": "google_ads", 
        "notes": "לחצה על מודעה לקורס שיווק",
        "campaign": "קורסי שיווק דיגיטלי"
      }
    ]
  }' \
  https://your-domain.com/api/leads/create/bulk
```

### דוגמה 3: בדיקת סטטוס המערכת

```bash
curl -X GET \
  -H "X-API-Key: general_api_2024_secure_key" \
  https://your-domain.com/api/leads/status
```

---

## 📝 שדות נתונים

### שדות חובה:
- `source` - מקור הליד (חובה)
- לפחות אחד מ: `name`, `phone`, `email`

### שדות אופציונליים:
- `name` - שם הליד
- `phone` - מספר טלפון (פורמט: 05XXXXXXXX)
- `email` - כתובת אימייל
- `notes` - הערות או הודעה
- `business_category` - קטגוריית עסק
- `status` - סטטוס הליד (new, contacted, qualified, converted)
- `brand` - שם המותג
- `brand_id` - מזהה המותג במערכת

### שדות נוספים:
כל שדה אחר שתשלח יישמר אוטומטית ב-`custom_fields`

---

## 💻 דוגמאות קוד

### Python
```python
import requests
import json

# הגדרות חיבור
API_URL = "https://your-domain.com/api/leads"
API_KEY = "facebook_leads"

headers = {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY
}

# יצירת ליד בודד
def create_single_lead():
    data = {
        "name": "אבי נכון",
        "phone": "0501234567",
        "email": "avi@example.com",
        "source": "facebook_leads",
        "notes": "התעניין בשירותי קידום אתרים",
        "age": "35",
        "location": "תל אביב"
    }
    
    response = requests.post(
        f"{API_URL}/create",
        headers=headers,
        json=data
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"נוצר ליד #{result['lead_id']} - {result['lead_name']}")
        return result
    else:
        print(f"שגיאה: {response.text}")
        return None

# יצירת מספר לידים
def create_bulk_leads():
    leads_data = {
        "leads": [
            {
                "name": "רחל כהן", 
                "phone": "0521111111",
                "source": "facebook_leads",
                "interest": "עיצוב גרפי"
            },
            {
                "name": "יוסי לוי",
                "email": "yossi@test.com", 
                "source": "facebook_leads",
                "interest": "פיתוח אפליקציות"
            }
        ]
    }
    
    response = requests.post(
        f"{API_URL}/bulk",
        headers=headers,
        json=leads_data
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"נוצרו {result['created_count']} לידים מתוך {len(leads_data['leads'])}")
        return result
    else:
        print(f"שגיאה: {response.text}")
        return None

# בדיקת סטטוס
def check_api_status():
    response = requests.get(
        f"{API_URL}/status",
        headers=headers
    )
    
    if response.status_code == 200:
        status = response.json()
        print(f"API פעיל - סה\"כ לידים: {status['statistics']['total_leads']}")
        return status
    else:
        print(f"שגיאה בבדיקת סטטוס: {response.text}")
        return None

# הרצת הדוגמאות
if __name__ == "__main__":
    # בדיקת סטטוס
    check_api_status()
    
    # יצירת ליד בודד
    create_single_lead()
    
    # יצירת מספר לידים
    create_bulk_leads()
```

### JavaScript/Node.js
```javascript
const axios = require('axios');

const API_URL = 'https://your-domain.com/api/leads';
const API_KEY = 'facebook_leads';

const headers = {
    'Content-Type': 'application/json',
    'X-API-Key': API_KEY
};

// יצירת ליד בודד
async function createSingleLead() {
    try {
        const data = {
            name: 'מרים אברהם',
            phone: '0527777777',
            email: 'miriam@example.com',
            source: 'facebook_leads',
            notes: 'מעוניינת בקורס עיצוב אתרים',
            campaign_name: 'קורסי עיצוב 2024'
        };

        const response = await axios.post(`${API_URL}/create`, data, { headers });
        
        if (response.status === 200) {
            console.log(`נוצר ליד #${response.data.lead_id} - ${response.data.lead_name}`);
            return response.data;
        }
    } catch (error) {
        console.error('שגיאה ביצירת ליד:', error.response?.data || error.message);
        return null;
    }
}

// יצירת מספר לידים
async function createBulkLeads() {
    try {
        const leadsData = {
            leads: [
                {
                    name: 'אלון דוד',
                    phone: '0508888888',
                    source: 'facebook_leads',
                    service_interest: 'קידום אתרים'
                },
                {
                    name: 'נועה כהן',  
                    email: 'noa@test.com',
                    source: 'facebook_leads',
                    service_interest: 'ניהול מדיה חברתית'
                }
            ]
        };

        const response = await axios.post(`${API_URL}/bulk`, leadsData, { headers });
        
        if (response.status === 200) {
            const result = response.data;
            console.log(`נוצרו ${result.created_count} לידים מתוך ${leadsData.leads.length}`);
            return result;
        }
    } catch (error) {
        console.error('שגיאה ביצירת לידים:', error.response?.data || error.message);
        return null;
    }
}

// בדיקת סטטוס API
async function checkApiStatus() {
    try {
        const response = await axios.get(`${API_URL}/status`, { headers });
        
        if (response.status === 200) {
            const status = response.data;
            console.log(`API פעיל - סה"כ לידים: ${status.statistics.total_leads}`);
            return status;
        }
    } catch (error) {
        console.error('שגיאה בבדיקת סטטוס:', error.response?.data || error.message);
        return null;
    }
}

// הרצת הדוגמאות
async function runExamples() {
    await checkApiStatus();
    await createSingleLead();
    await createBulkLeads();
}

runExamples();
```

---

## ⚠️ טיפול בשגיאות

### שגיאות נפוצות:

#### 401 - אין הרשאה:
```json
{
  "success": false,
  "error": "API key required"
}
```
**פתרון:** וודא שהוספת את הכותרת `X-API-Key`

#### 400 - נתונים שגויים:
```json
{
  "success": false, 
  "error": "Missing required field: source"
}
```
**פתרון:** וודא שכל השדות הנדרשים קיימים

#### 500 - שגיאת שרת:
```json
{
  "success": false,
  "error": "Internal server error" 
}
```
**פתרון:** פנה לתמיכה טכנית

---

## 📊 מעקב ובקרה

### בדיקת לידים שנוצרו:
1. היכנס למערכת ניהול הלידים
2. סנן לפי `source` כדי לראות לידים מה-API
3. בדוק את השדה `custom_fields` לנתונים נוספים

### סטטיסטיקות:
ה-endpoint `/api/leads/status` מציג:
- סך הלידים במערכת
- כמות לידים מ-API חיצוני
- נקודות קצה זמינות
- מקורות נתמכים

---

## 🔧 הגדרות מתקדמות

### התאמת מותגים:
אם יש לך מספר מותגים, השתמש ב:
```json
{
  "brand": "הדרכות BDNHOST",
  "source": "facebook_leads"
}
```

### שדות מותאמים אישית:
```json
{
  "name": "חיים לוי",
  "source": "facebook_leads", 
  "campaign_id": "fb_123456",
  "ad_set_name": "קהל יעד תל אביב",
  "conversion_value": 150,
  "utm_source": "facebook",
  "utm_campaign": "winter_2024"
}
```

### הגבלות כמות:
- ליד בודד: ללא הגבלה
- לידים בכמויות: מקסימום 100 בבקשה אחת

---

## 📞 תמיכה טכנית

### בעיות נפוצות:
1. **API לא עובד** - בדוק חיבור לאינטרנט ונכונות הכתובת
2. **מפתח לא תקין** - וודא שהמפתח נכון ופעיל
3. **נתונים לא נשמרים** - בדוק פורמט JSON ושדות חובה

### יצירת קשר:
- אימייל טכני: yaaqovb@gmail.com
- טלפון: 0544995151

---

## 🔄 עדכונים עתידיים

המערכת תתעדכן בעתיד לכלול:
- Webhooks לעדכונים בזמן אמת
- דוחות מפורטים יותר
- תמיכה בפורמטים נוספים
- מערכת הרשאות מתקדמת

---

**הערה:** שמור מדריך זה לעזרה עתידית ועדכן את כתובות ה-API בהתאם לסביבה שלך.