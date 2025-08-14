# הפניה מהירה - External Leads API
## עזרה מהירה לפיתוח

### 🔑 API Keys:
```
facebook_leads
google_ads  
website_forms
landing_pages
general_api_2024_secure_key
```

### 📡 Endpoints:
```
POST /api/leads/create      - ליד בודד
POST /api/leads/bulk        - מספר לידים (עד 100)
GET  /api/leads/status      - סטטוס מערכת
```

### ⚡ דוגמה מהירה:
```bash
curl -X POST -H "Content-Type: application/json" \
     -H "X-API-Key: general_api_2024_secure_key" \
     -d '{"name":"דוגמה","phone":"0501234567","source":"test"}' \
     http://localhost:5000/api/leads/create
```

### 📋 שדות נדרשים:
- `source` (חובה)
- לפחות אחד מ: `name`, `phone`, `email`

### 🔍 Debug:
```bash
# בדיקת סטטוס
curl -H "X-API-Key: general_api_2024_secure_key" \
     http://localhost:5000/api/leads/status
```