# הנחיות אינטגרציה לאתר נדל"ן בכפר עם מערכת SMS AI Dashboard

## מבוא

מסמך זה מפרט את הדרישות הטכניות והקוד הנדרש לאינטגרציה בין אתר נדל"ן בכפר למערכת SMS AI Dashboard. 
האינטגרציה מאפשרת:

1. **יצירת לידים חדשים** - כאשר משתמש שולח טופס יצירת קשר באתר
2. **רישום להתראות נכסים** - אפשרות לקבל התראות על נכסים חדשים העומדים בקריטריונים מסוימים
3. **ממשק צ'אט SMS** - לאפשר ללקוחות לשלוח הודעות SMS ישירות מהאתר
4. **הוספת לידים לקמפיינים** - אפשרות להוסיף לידים קיימים לקמפיינים שיווקיים

## התחברות והרשאות

לפני שתתחיל, יש צורך במפתח API שיונפק על ידי מנהל מערכת ה-SMS. מפתח זה יאפשר לך לבצע קריאות API בצורה מאובטחת.

### קבלת מפתח API

1. יש לפנות למנהל המערכת (יעקב) לקבלת מפתח API ייעודי לאתר נדל"ן בכפר
2. המפתח יכלול הרשאות ספציפיות לפעולות הנדרשות

### אימות מפתח API

בכל קריאה יש להוסיף את מפתח ה-API באחת משתי צורות:

1. **בראש HTTP** (מומלץ):
```
X-API-Key: YOUR_API_KEY_HERE
```

2. **כפרמטר שאילתה** (לשימוש במקרה הצורך בלבד):
```
?api_key=YOUR_API_KEY_HERE
```

## נקודות קצה זמינות באתר ה-SMS

### 1. יצירת ליד מטופס צור קשר

**נקודת קצה**: `https://ai-message-analytics-yaaqovb.replit.app/api/integration/realestate/contact`  
**שיטה**: POST  
**סוג תוכן**: application/json

**פרמטרים נדרשים**:
```json
{
  "phone_number": "0501234567",
  "name": "ישראל ישראלי",
  "email": "israel@example.com",
  "message": "מעוניין לקבל מידע על נכסים באזור השרון",
  "property_id": "P12345",  // אופציונלי - מזהה נכס ספציפי
  "property_notes": "דירת 4 חדרים בהרצליה",  // אופציונלי - פרטי נכס
  "notes": "לקוח VIP", // אופציונלי - הערות נוספות
  "source": "website_contact" // מקור הפנייה
}
```

**תגובת הצלחה**:
```json
{
  "status": "success",
  "message": "הליד נוצר בהצלחה",
  "lead_id": 12345
}
```

### 2. רישום להתראות נכסים

**נקודת קצה**: `https://ai-message-analytics-yaaqovb.replit.app/api/integration/realestate/alerts`  
**שיטה**: POST  
**סוג תוכן**: application/json

**פרמטרים נדרשים**:
```json
{
  "phone_number": "0501234567",
  "name": "ישראל ישראלי", // אופציונלי
  "email": "israel@example.com", // אופציונלי
  "property_criteria": {
    "area": "השרון",
    "property_type": "דירה",
    "rooms_min": 3,
    "rooms_max": 5,
    "price_min": 1500000,
    "price_max": 3000000,
    "features": ["מרפסת", "חניה", "מחסן"]
  },
  "frequency": "immediate" // אפשרויות: immediate, daily, weekly
}
```

**תגובת הצלחה**:
```json
{
  "status": "success",
  "message": "נרשם להתראות נכסים בהצלחה",
  "lead_id": 12345,
  "campaign_added": true
}
```

### 3. ממשק צ'אט SMS

**נקודת קצה**: `https://ai-message-analytics-yaaqovb.replit.app/api/integration/realestate/chat`  
**שיטה**: POST  
**סוג תוכן**: application/json

**פרמטרים נדרשים**:
```json
{
  "phone_number": "0501234567",
  "name": "ישראל ישראלי", // אופציונלי
  "message": "מתי אפשר לבוא לראות את הנכס?",
  "property_id": "P12345" // אופציונלי - מזהה נכס ספציפי
}
```

**תגובת הצלחה**:
```json
{
  "status": "success",
  "message": "הודעה נשלחה בהצלחה",
  "message_id": 6789,
  "thread_id": 12345
}
```

### 4. הוספת ליד לקמפיין

**נקודת קצה**: `https://ai-message-analytics-yaaqovb.replit.app/api/integration/realestate/campaign`  
**שיטה**: POST  
**סוג תוכן**: application/json

**פרמטרים נדרשים**:
```json
{
  "phone_number": "0501234567",
  "campaign_type": "real_estate_alerts"
}
```

**תגובת הצלחה**:
```json
{
  "status": "success",
  "message": "הליד נוסף לקמפיין בהצלחה",
  "campaign_id": 789
}
```

## דוגמאות קוד להטמעה באתר

### 1. פונקציית שירות לביצוע קריאות API

```javascript
// utils/smsApi.js

const API_BASE_URL = 'https://ai-message-analytics-yaaqovb.replit.app/api/integration';
const API_KEY = '356aa738-5edc-47df-ae92-9e685f167721'; // מפתח האינטגרציה של נדל"ן בכפר

async function callSmsApi(endpoint, data) {
  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': API_KEY
      },
      body: JSON.stringify(data)
    });
    
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || 'שגיאה בקריאת ה-API');
    }
    
    return await response.json();
  } catch (error) {
    console.error(`SMS API Error: ${error.message}`);
    throw error;
  }
}

// פונקציות ספציפיות לכל סוג קריאה
export async function createLeadFromContact(contactData) {
  return callSmsApi('/realestate/contact', contactData);
}

export async function registerForPropertyAlerts(alertData) {
  return callSmsApi('/realestate/alerts', alertData);
}

export async function sendChatMessage(chatData) {
  return callSmsApi('/realestate/chat', chatData);
}

export async function addToCampaign(campaignData) {
  return callSmsApi('/realestate/campaign', campaignData);
}
```

### 2. טופס יצירת קשר עם אינטגרציה למערכת ה-SMS

```html
<!-- contact-form.html -->
<form id="contactForm" class="contact-form">
  <h3>צור קשר</h3>
  
  <div class="form-group">
    <label for="phone">מספר טלפון *</label>
    <input type="tel" id="phone" name="phone" required pattern="05[0-9]{8}" placeholder="הזן מספר טלפון">
  </div>
  
  <div class="form-group">
    <label for="name">שם מלא *</label>
    <input type="text" id="name" name="name" required placeholder="הזן שם מלא">
  </div>
  
  <div class="form-group">
    <label for="email">אימייל</label>
    <input type="email" id="email" name="email" placeholder="הזן כתובת אימייל">
  </div>
  
  <div class="form-group">
    <label for="message">הודעה *</label>
    <textarea id="message" name="message" required placeholder="הזן את תוכן ההודעה" rows="4"></textarea>
  </div>
  
  <input type="hidden" id="propertyId" name="propertyId">
  <input type="hidden" id="propertyNotes" name="propertyNotes">
  
  <button type="submit" class="submit-button">שלח פנייה</button>
</form>

<script>
document.getElementById('contactForm').addEventListener('submit', async function(event) {
  event.preventDefault();
  
  const formData = {
    phone_number: document.getElementById('phone').value,
    name: document.getElementById('name').value,
    email: document.getElementById('email').value,
    message: document.getElementById('message').value,
    property_id: document.getElementById('propertyId').value || null,
    property_notes: document.getElementById('propertyNotes').value || null,
    source: 'website_contact'
  };
  
  try {
    // שליחת הנתונים למערכת המקומית של האתר (אם קיימת)
    // await saveContactToLocalDatabase(formData);
    
    // שליחת הנתונים למערכת ה-SMS
    const { createLeadFromContact } = await import('./utils/smsApi.js');
    const result = await createLeadFromContact(formData);
    
    if (result.status === 'success') {
      // הצגת הודעת הצלחה
      alert('תודה! פנייתך התקבלה בהצלחה.');
      this.reset();
    } else {
      throw new Error(result.message || 'שגיאה לא ידועה');
    }
  } catch (error) {
    console.error('Error submitting form:', error);
    alert('אירעה שגיאה בשליחת הטופס: ' + error.message);
  }
});

// פונקציה להגדרת פרטי נכס בטופס (לשימוש בדפי נכסים)
function setPropertyDetails(propertyId, propertyDetails) {
  document.getElementById('propertyId').value = propertyId;
  document.getElementById('propertyNotes').value = propertyDetails;
}
</script>
```

### 3. טופס רישום להתראות נכסים

```html
<!-- property-alerts-form.html -->
<form id="alertsForm" class="alerts-form">
  <h3>קבלת התראות לנכסים חדשים</h3>
  
  <div class="form-group">
    <label for="alertPhone">מספר טלפון *</label>
    <input type="tel" id="alertPhone" name="alertPhone" required pattern="05[0-9]{8}" placeholder="05xxxxxxxx">
  </div>
  
  <div class="form-group">
    <label for="alertName">שם מלא</label>
    <input type="text" id="alertName" name="alertName">
  </div>
  
  <div class="form-group">
    <label for="alertEmail">אימייל</label>
    <input type="email" id="alertEmail" name="alertEmail">
  </div>
  
  <div class="form-group">
    <label for="alertArea">אזור מבוקש *</label>
    <select id="alertArea" name="alertArea" required>
      <option value="">בחר אזור</option>
      <option value="השרון">השרון</option>
      <option value="מרכז">מרכז</option>
      <option value="ירושלים">ירושלים</option>
      <!-- הוסף אזורים נוספים כנדרש -->
    </select>
  </div>
  
  <div class="form-group">
    <label for="alertPropertyType">סוג נכס *</label>
    <select id="alertPropertyType" name="alertPropertyType" required>
      <option value="">בחר סוג נכס</option>
      <option value="דירה">דירה</option>
      <option value="בית פרטי">בית פרטי</option>
      <option value="קוטג'">קוטג'</option>
      <!-- הוסף סוגי נכסים נוספים כנדרש -->
    </select>
  </div>
  
  <div class="form-row">
    <div class="form-group half">
      <label for="alertRoomsMin">מספר חדרים מינימלי</label>
      <input type="number" id="alertRoomsMin" name="alertRoomsMin" min="1" max="10" step="0.5">
    </div>
    
    <div class="form-group half">
      <label for="alertRoomsMax">מספר חדרים מקסימלי</label>
      <input type="number" id="alertRoomsMax" name="alertRoomsMax" min="1" max="10" step="0.5">
    </div>
  </div>
  
  <div class="form-row">
    <div class="form-group half">
      <label for="alertPriceMin">מחיר מינימלי</label>
      <input type="number" id="alertPriceMin" name="alertPriceMin" min="0" step="100000">
    </div>
    
    <div class="form-group half">
      <label for="alertPriceMax">מחיר מקסימלי</label>
      <input type="number" id="alertPriceMax" name="alertPriceMax" min="0" step="100000">
    </div>
  </div>
  
  <div class="form-group">
    <label>תכונות מבוקשות</label>
    <div class="checkbox-group">
      <label><input type="checkbox" name="features" value="מרפסת"> מרפסת</label>
      <label><input type="checkbox" name="features" value="חניה"> חניה</label>
      <label><input type="checkbox" name="features" value="מחסן"> מחסן</label>
      <label><input type="checkbox" name="features" value="מעלית"> מעלית</label>
      <label><input type="checkbox" name="features" value="ממ״ד"> ממ״ד</label>
    </div>
  </div>
  
  <div class="form-group">
    <label for="alertFrequency">תדירות קבלת התראות</label>
    <select id="alertFrequency" name="alertFrequency">
      <option value="immediate">מיידי - ברגע שיש נכס חדש</option>
      <option value="daily">יומי - סיכום יומי</option>
      <option value="weekly">שבועי - סיכום שבועי</option>
    </select>
  </div>
  
  <button type="submit" class="submit-button">הירשם להתראות</button>
</form>

<script>
document.getElementById('alertsForm').addEventListener('submit', async function(event) {
  event.preventDefault();
  
  // אסוף את כל הפיצ'רים שסומנו
  const featureCheckboxes = document.querySelectorAll('input[name="features"]:checked');
  const selectedFeatures = Array.from(featureCheckboxes).map(cb => cb.value);
  
  const alertData = {
    phone_number: document.getElementById('alertPhone').value,
    name: document.getElementById('alertName').value,
    email: document.getElementById('alertEmail').value,
    property_criteria: {
      area: document.getElementById('alertArea').value,
      property_type: document.getElementById('alertPropertyType').value,
      rooms_min: parseInt(document.getElementById('alertRoomsMin').value) || 0,
      rooms_max: parseInt(document.getElementById('alertRoomsMax').value) || 0,
      price_min: parseInt(document.getElementById('alertPriceMin').value) || 0,
      price_max: parseInt(document.getElementById('alertPriceMax').value) || 0,
      features: selectedFeatures
    },
    frequency: document.getElementById('alertFrequency').value
  };
  
  try {
    // שליחת הנתונים למערכת ה-SMS
    const { registerForPropertyAlerts } = await import('./utils/smsApi.js');
    const result = await registerForPropertyAlerts(alertData);
    
    if (result.status === 'success') {
      // הצגת הודעת הצלחה
      alert('נרשמת בהצלחה לקבלת התראות! נשלח לך SMS כשיהיו נכסים שמתאימים לדרישותיך.');
      this.reset();
    } else {
      throw new Error(result.message || 'שגיאה לא ידועה');
    }
  } catch (error) {
    console.error('Error registering for property alerts:', error);
    alert('אירעה שגיאה ברישום להתראות: ' + error.message);
  }
});
</script>
```

### 4. ממשק צ'אט SMS

```html
<!-- sms-chat.html -->
<div class="sms-chat-widget">
  <h3>שלח SMS לגבי נכס זה</h3>
  
  <form id="smsChatForm" class="chat-form">
    <div class="form-group">
      <label for="chatPhone">מספר טלפון *</label>
      <input type="tel" id="chatPhone" name="chatPhone" required pattern="05[0-9]{8}" placeholder="הזן מספר טלפון">
    </div>
    
    <div class="form-group">
      <label for="chatName">שם מלא</label>
      <input type="text" id="chatName" name="chatName">
    </div>
    
    <div class="form-group">
      <label for="chatMessage">הודעה *</label>
      <textarea id="chatMessage" name="chatMessage" required placeholder="הזן את השאלה שלך לגבי הנכס" rows="3"></textarea>
    </div>
    
    <input type="hidden" id="chatPropertyId" name="chatPropertyId">
    
    <button type="submit" class="submit-button">שלח הודעה</button>
  </form>
</div>

<script>
document.getElementById('smsChatForm').addEventListener('submit', async function(event) {
  event.preventDefault();
  
  const chatData = {
    phone_number: document.getElementById('chatPhone').value,
    name: document.getElementById('chatName').value || '',
    message: document.getElementById('chatMessage').value,
    property_id: document.getElementById('chatPropertyId').value || null
  };
  
  try {
    // שליחת הודעת צ'אט למערכת ה-SMS
    const { sendChatMessage } = await import('./utils/smsApi.js');
    const result = await sendChatMessage(chatData);
    
    if (result.status === 'success') {
      // הצגת הודעת הצלחה
      alert('הודעתך נשלחה בהצלחה! נחזור אליך בהקדם.');
      this.reset();
    } else {
      throw new Error(result.message || 'שגיאה לא ידועה');
    }
  } catch (error) {
    console.error('Error sending chat message:', error);
    alert('אירעה שגיאה בשליחת ההודעה: ' + error.message);
  }
});

// פונקציה להגדרת פרטי נכס בטופס הצ'אט (לשימוש בדפי נכסים)
function setChatPropertyId(propertyId) {
  document.getElementById('chatPropertyId').value = propertyId;
}
</script>
```

### 5. כפתור "שלח SMS" להטמעה בכרטיסי נכסים

```html
<!-- property-card.html (קטע להוספה לכרטיסי נכסים) -->
<div class="property-actions">
  <button class="sms-btn" 
          data-property-id="P12345" 
          data-property-title="דירת 4 חדרים בהרצליה" 
          data-property-price="2,450,000 ₪"
          onclick="openSmsContactModal(this)">
    שלח SMS לבירור פרטים
  </button>
</div>

<script>
function openSmsContactModal(btn) {
  const propertyId = btn.dataset.propertyId;
  const propertyTitle = btn.dataset.propertyTitle;
  const propertyPrice = btn.dataset.propertyPrice;
  
  // פתח חלון מודאלי עם טופס יצירת קשר
  // (הקוד שלך לפתיחת מודאל)
  
  // הגדר את פרטי הנכס בטופס
  document.getElementById('propertyId').value = propertyId;
  document.getElementById('propertyNotes').value = `${propertyTitle} - ${propertyPrice}`;
}
</script>
```

## טיפול בשגיאות ומקרי קצה

1. **בדיקת תקינות נתונים**: תמיד בצע בדיקות תקינות בצד הלקוח לפני שליחת הטפסים:
   - מספר טלפון (פורמט ישראלי: 05XXXXXXXX)
   - אימייל (אם מוזן)
   - שדות חובה מלאים

2. **טיפול בחיבור לקוי**:
   - יש להוסיף retry mechanism במקרה של כשלון בחיבור
   - שמירת נתוני הטופס ב-localStorage במקרה של כשלון, ואפשרות לשלוח שוב

3. **ניהול מצבי טעינה**:
   - הצג מחוון טעינה (spinner) בזמן שליחת הנתונים לשרת
   - חסום את כפתור השליחה בזמן עיבוד הבקשה למניעת שליחות כפולות

## שיקולי אבטחה

1. **מפתח API**:
   - אין לחשוף את מפתח ה-API בקוד צד-לקוח
   - השתמש בפרוקסי שרת מאובטח לביצוע קריאות API
   - מומלץ להשתמש בשרת Node.js או PHP כדי להסתיר את מפתח ה-API

2. **CORS**:
   - וודא שהשרת שלך מאפשר קריאות רק מהדומיינים המורשים

3. **מניעת CSRF**:
   - הוסף טוקן אבטחה לטפסים

## המלצות לשיפור ביצועים

1. **טעינה עצלה (Lazy Loading)**:
   - טען את קוד האינטגרציה רק כאשר הוא נדרש (בדפי נכסים, בעמוד צור קשר, וכו')

2. **מטמון (Cache)**:
   - שקול לשמור במטמון רשימת אזורים וסוגי נכסים נפוצים

3. **הגבלת בקשות (Rate Limiting)**:
   - הגבל את מספר הבקשות שמשתמש בודד יכול לשלוח למערכת ה-SMS

## יצירת קשר ותמיכה

לשאלות טכניות או תמיכה בנושא האינטגרציה עם מערכת ה-SMS, ניתן לפנות ליעקב ב:  
טלפון: 054-4995151  
אימייל: [support@yaaqovbaydani.top](mailto:support@yaaqovbaydani.top)
