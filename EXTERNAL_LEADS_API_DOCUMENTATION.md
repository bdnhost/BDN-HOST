# 🔗 External Leads API - מסמך תיעוד טכני

## 📋 תקציר מנהלים

מערכת **External Leads API** מאפשרת לצוותי פיתוח חיצוניים לשלוח לידים למערכת באופן מאובטח ויעיל. המערכת תומכת ביצירת לידים בודדים ובכמויות גדולות (עד 100 בבת אחת), עם מערכת אימות מתקדמת וטיפול חכם בנתונים.

---

## 🛡️ אימות ומפתחות גישה

### מפתחות API זמינים:

| מקור | API Key | תיאור |
|------|---------|--------|
| Facebook Leads | `fb_leads_2024_secure_key` | לפייסבוק ומטא |
| Google Ads | `ga_leads_2024_secure_key` | לגוגל אדס וגוגל |
| Website Forms | `web_forms_2024_secure_key` | לטפסים מאתרים |
| Landing Pages | `lp_forms_2024_secure_key` | לדפי נחיתה |
| General API | `general_api_2024_secure_key` | לשימוש כללי |

### אופן שימוש במפתח:
```bash
# בכותרת HTTP
X-API-Key: general_api_2024_secure_key

# או בפרמטר URL (פחות מומלץ)
?api_key=general_api_2024_secure_key
```

---

## 📡 נקודות קצה (Endpoints)

### 1. יצירת ליד בודד
**`POST /api/leads/create`**

#### בקשה:
```json
{
    "name": "ישראל ישראלי",
    "phone": "0501234567",
    "email": "israel@example.com",
    "source": "facebook_ad",
    "notes": "מעוניין במוצר X",
    "business_category": "real_estate",
    "brand": "נדל״ן בכפר",
    "custom_fields": {
        "utm_source": "facebook",
        "utm_campaign": "summer_2024",
        "lead_score": 85
    }
}
```

#### תגובה מוצלחת:
```json
{
    "success": true,
    "message": "Lead created successfully",
    "lead_id": 12345,
    "lead_name": "ישראל ישראלי",
    "source": "facebook_ad"
}
```

### 2. יצירת מספר לידים בבת אחת
**`POST /api/leads/bulk`**

#### בקשה:
```json
{
    "leads": [
        {
            "name": "ליד ראשון",
            "phone": "0501111111",
            "source": "campaign_a",
            "notes": "הערה ראשונה"
        },
        {
            "name": "ליד שני", 
            "email": "second@example.com",
            "source": "campaign_b",
            "notes": "הערה שנייה"
        }
    ]
}
```

#### תגובה:
```json
{
    "success": true,
    "message": "Processed 2 leads",
    "created_count": 2,
    "failed_count": 0,
    "created_leads": [
        {
            "index": 0,
            "lead_id": 12346,
            "name": "ליד ראשון",
            "source": "campaign_a"
        },
        {
            "index": 1,
            "lead_id": 12347,
            "name": "ליד שני",
            "source": "campaign_b"
        }
    ],
    "failed_leads": []
}
```

### 3. בדיקת סטטוס המערכת
**`GET /api/leads/status`**

#### תגובה:
```json
{
    "success": true,
    "status": "active",
    "version": "1.0",
    "endpoints": [
        "/api/leads/create",
        "/api/leads/bulk", 
        "/api/leads/status"
    ],
    "statistics": {
        "total_leads": 15420,
        "external_api_leads": 3280
    },
    "supported_sources": [
        "facebook_leads",
        "google_ads",
        "website_forms",
        "landing_pages",
        "crm_import",
        "social_media",
        "email_campaigns",
        "referrals"
    ]
}
```

---

## 📋 שדות נתונים

### שדות חובה:
- **`source`** (string) - מקור הליד (חובה)
- **לפחות אחד מהבאים**: `name`, `phone`, או `email`

### שדות אופציונליים:
| שדה | סוג | תיאור | דוגמה |
|-----|-----|--------|--------|
| `name` | string | שם הליד | "יעקב כהן" |
| `phone` | string | מספר טלפון | "0501234567" |
| `email` | string | כתובת אימייל | "yaakov@example.com" |
| `notes` | string | הערות נוספות | "מעוניין במוצר X" |
| `business_category` | string | קטגוריה עסקית | "real_estate" |
| `status` | string | סטטוס הליד | "new", "contacted", "converted" |
| `brand` | string | שם המותג | "נדל״ן בכפר" |
| `brand_id` | integer | מזהה מותג | 123 |
| `custom_fields` | object | שדות מותאמים אישית | `{"utm_source": "facebook"}` |

### קטגוריות עסקיות נתמכות:
- `web_development` - פיתוח אתרים
- `real_estate` - נדל״ן
- `education` - חינוך והדרכות
- `digital_marketing` - שיווק דיגיטלי
- `external_api` - ליד חיצוני כללי
- `general` - כללי

---

## 🔧 דוגמאות קוד

### JavaScript (Node.js)
```javascript
const axios = require('axios');

async function createLead(leadData) {
    try {
        const response = await axios.post('https://your-domain.com/api/leads/create', 
            leadData,
            {
                headers: {
                    'Content-Type': 'application/json',
                    'X-API-Key': 'general_api_2024_secure_key'
                }
            }
        );
        
        console.log('Lead created:', response.data);
        return response.data;
    } catch (error) {
        console.error('Error creating lead:', error.response.data);
        throw error;
    }
}

// שימוש
createLead({
    name: "דוגמה לליד",
    phone: "0501234567",
    source: "website_form",
    notes: "נשלח מטופס האתר"
});
```

### Python
```python
import requests
import json

def create_lead(lead_data):
    url = "https://your-domain.com/api/leads/create"
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": "general_api_2024_secure_key"
    }
    
    try:
        response = requests.post(url, json=lead_data, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error creating lead: {e}")
        raise

# שימוש
lead_data = {
    "name": "דוגמה לליד",
    "phone": "0501234567", 
    "source": "python_script",
    "notes": "נשלח מסקריפט פייתון"
}

result = create_lead(lead_data)
print(f"Lead created with ID: {result['lead_id']}")
```

### PHP
```php
<?php
function createLead($leadData) {
    $url = 'https://your-domain.com/api/leads/create';
    $headers = [
        'Content-Type: application/json',
        'X-API-Key: general_api_2024_secure_key'
    ];
    
    $ch = curl_init();
    curl_setopt($ch, CURLOPT_URL, $url);
    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($leadData));
    curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    
    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    
    if ($httpCode === 200) {
        return json_decode($response, true);
    } else {
        throw new Exception("Error creating lead: " . $response);
    }
}

// שימוש
$leadData = [
    'name' => 'דוגמה לליד',
    'phone' => '0501234567',
    'source' => 'php_form',
    'notes' => 'נשלח מטופס PHP'
];

$result = createLead($leadData);
echo "Lead created with ID: " . $result['lead_id'];
?>
```

### cURL
```bash
# ליד בודד
curl -X POST \
  https://your-domain.com/api/leads/create \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: general_api_2024_secure_key' \
  -d '{
    "name": "דוגמה ליד",
    "phone": "0501234567",
    "source": "curl_test",
    "notes": "בדיקה דרך cURL"
  }'

# בדיקת סטטוס
curl -X GET \
  https://your-domain.com/api/leads/status \
  -H 'X-API-Key: general_api_2024_secure_key'
```

---

## ❌ טיפול בשגיאות

### שגיאות נפוצות:

#### 401 - Unauthorized
```json
{
    "success": false,
    "error": "API key required"
}
```
**פתרון**: ודא שהמפתח נשלח בכותרת `X-API-Key`

#### 400 - Bad Request  
```json
{
    "success": false,
    "error": "Missing required field: source"
}
```
**פתרון**: ודא שכל השדות החובה קיימים

#### 400 - Invalid Data
```json
{
    "success": false,
    "error": "Invalid phone number format"
}
```
**פתרון**: ודא פורמט נכון של טלפון (רק ספרות, + ו -)

#### 500 - Server Error
```json
{
    "success": false,
    "error": "Internal server error"
}
```
**פתרון**: בדוק את הלוגים או צור קשר עם התמיכה

---

## 🧪 בדיקות ואימות

### סביבת בדיקה:
- URL: `https://test-domain.com/api/leads/`
- מפתח בדיקה: `test_api_key_2024`

### בדיקות מומלצות:

1. **בדיקת חיבור:**
```bash
curl -H "X-API-Key: general_api_2024_secure_key" \
     https://your-domain.com/api/leads/status
```

2. **בדיקת ליד בסיסי:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -H "X-API-Key: general_api_2024_secure_key" \
     -d '{"name":"בדיקה","phone":"0501234567","source":"test"}' \
     https://your-domain.com/api/leads/create
```

3. **בדיקת מספר לידים:**
```bash
curl -X POST -H "Content-Type: application/json" \
     -H "X-API-Key: general_api_2024_secure_key" \
     -d '{"leads":[{"name":"בדיקה 1","phone":"0501111111","source":"test"},{"name":"בדיקה 2","phone":"0502222222","source":"test"}]}' \
     https://your-domain.com/api/leads/bulk
```

---

## 🔒 אבטחה והנחיות

### מידע חשוב:
1. **מפתחות API** - שמור במקום מאובטח (environment variables)
2. **HTTPS בלבד** - השתמש תמיד בחיבור מאובטח
3. **Rate Limiting** - עד 100 לידים בבקשה אחת
4. **IP Whitelist** - ניתן להגביל לכתובות IP מסוימות
5. **לוגינג** - כל הבקשות נרשמות למעקב

### הנחיות פיתוח:
- השתמש בטיפול שגיאות מקיף
- הוסף retry logic לבקשות שנכשלות
- ודא validation של נתונים לפני שליחה
- שמור על format עקבי של מספרי טלפון
- השתמש בשדות custom_fields למטא-דאטה

---

## 📞 תמיכה וקשר

### בעיות טכניות:
- אימייל: support@your-domain.com  
- טלפון: 03-1234567
- Slack: #api-support

### בעיות אבטחה:
- אימייל: security@your-domain.com
- דיווח מיידי בטלפון: 03-1234567

### עדכונים ושינויים:
- ערוץ Telegram: @api_updates
- Webhook notifications: זמין עבור עדכונים אוטומטיים

---

## 📈 מעקב וניטור

### מדדים זמינים:
- סך בקשות API ביום/שבוע/חודש
- שיעור הצלחה של בקשות
- זמני תגובה ממוצעים
- התפלגות לפי מקורות

### דוחות זמינים:
- דוח יומי: סטטיסטיקות שימוש
- דוח שבועי: ניתוח מגמות
- התראות: בעיות או חריגות

---

**📅 תאריך עדכון:** 12/09/2025  
**🔢 גרסה:** 1.0  
**✍️ נוצר על ידי:** צוות הפיתוח SMS AI Dashboard

---

*מסמך זה מכיל את כל המידע הנדרש לשילוב מערכת External Leads API. לשאלות נוספות, אנא פנו לצוות התמיכה.*