# External Leads API Documentation
## נקודות קצה לקבלת לידים ממקורות חיצוניים

### אימות (Authentication)
כל הבקשות דורשות API Key בכותרת הבקשה:
```
X-API-Key: your_api_key_here
```

### API Keys זמינים:
- `facebook_leads`: לקבלת לידים מפייסבוק
- `google_ads`: לקבלת לידים מגוגל אדס
- `website_forms`: לקבלת לידים מטפסים באתרים
- `landing_pages`: לקבלת לידים מדפי נחיתה
- `general_api_2024_secure_key`: מפתח כללי

## Endpoints

### 1. יצירת ליד בודד
**POST** `/api/leads/create`

#### Headers:
```
Content-Type: application/json
X-API-Key: your_api_key_here
```

#### Request Body:
```json
{
  "name": "שם הליד",
  "phone": "0521234567",
  "email": "email@example.com",
  "source": "facebook_leads",
  "notes": "הערות נוספות",
  "business_category": "external_api",
  "status": "new",
  "brand": "שם המותג",
  "custom_field1": "ערך נוסף 1",
  "custom_field2": "ערך נוסף 2"
}
```

#### Required Fields:
- `source`: מקור הליד (חובה)
- לפחות אחד מהשדות: `name`, `phone`, `email`

#### Response:
```json
{
  "success": true,
  "message": "Lead created successfully",
  "lead_id": 532,
  "lead_name": "שם הליד",
  "source": "facebook_leads"
}
```

### 2. יצירת מספר לידים בבת אחת
**POST** `/api/leads/bulk`

#### Request Body:
```json
{
  "leads": [
    {
      "name": "ליד ראשון",
      "phone": "0521111111",
      "source": "facebook_leads"
    },
    {
      "name": "ליד שני",
      "email": "second@example.com",
      "source": "google_ads"
    }
  ]
}
```

#### Limitations:
- מקסימום 100 לידים בבת אחת

#### Response:
```json
{
  "success": true,
  "message": "Processed 2 leads",
  "created_count": 2,
  "failed_count": 0,
  "created_leads": [
    {
      "index": 0,
      "lead_id": 533,
      "name": "ליד ראשון",
      "source": "facebook_leads"
    }
  ],
  "failed_leads": []
}
```

### 3. סטטוס API
**GET** `/api/leads/status`

#### Response:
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
    "total_leads": 531,
    "external_api_leads": 15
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

## Error Responses

### 401 Unauthorized:
```json
{
  "success": false,
  "error": "API key required"
}
```

### 400 Bad Request:
```json
{
  "success": false,
  "error": "Missing required field: source"
}
```

### 500 Internal Server Error:
```json
{
  "success": false,
  "error": "Internal server error"
}
```

## דוגמאות שימוש

### cURL Examples:

#### יצירת ליד בודד:
```bash
curl -X POST -H "Content-Type: application/json" \
     -H "X-API-Key: general_api_2024_secure_key" \
     -d '{
       "name": "דוד לוי",
       "phone": "0501234567",
       "email": "david@example.com",
       "source": "facebook_leads",
       "notes": "מעוניין בשירותי שיווק דיגיטלי"
     }' \
     http://your-domain.com/api/leads/create
```

#### בדיקת סטטוס:
```bash
curl -X GET -H "X-API-Key: general_api_2024_secure_key" \
     http://your-domain.com/api/leads/status
```

### Python Example:
```python
import requests

headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'general_api_2024_secure_key'
}

data = {
    'name': 'רחל כהן',
    'phone': '0521234567',
    'email': 'rachel@example.com',
    'source': 'google_ads',
    'notes': 'מעוניינת בקורס הדרכות'
}

response = requests.post(
    'http://your-domain.com/api/leads/create',
    json=data,
    headers=headers
)

if response.status_code == 200:
    result = response.json()
    print(f"נוצר ליד #{result['lead_id']}")
```

## הערות חשובות

1. **אבטחה**: כל ה-API Keys צריכים להיות מוגנים ולא לחשוף ברכיבים ציבוריים
2. **Rate Limiting**: במצב בודק - אין הגבלה. בייצור יש להוסיף הגבלה
3. **Validation**: המערכת מוודאת פורמט טלפון ואימייל בסיסי
4. **Custom Fields**: כל שדה שאינו מוכר נשמר ב-custom_fields
5. **Brand Mapping**: המערכת מנסה לשייך לידים למותגים לפי השם או brand_id

## תמיכה טכנית
לבעיות ושאלות טכניות, צור קשר עם מפתח המערכת.