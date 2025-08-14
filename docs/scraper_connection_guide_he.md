# איך לחבר את המגרד שלך ל-API הלידים
## מדריך פשוט וישיר

---

## 🎯 המטרה
לחבר את המגרד הקיים שלך למערכת הלידים כך שכל ליד שנגרד יישלח אוטומטיקית למערכת.

---

## ⚡ הדרך המהירה ביותר

### שלב 1: הוסף פונקציה פשוטה למגרד שלך

```python
import requests
import json

def send_lead_to_system(name, phone, email, notes=""):
    """שליחת ליד אחד למערכת"""
    
    # הגדרות התחברות
    API_URL = "http://localhost:5000/api/leads/create"  # החלף עם הכתובת שלך
    API_KEY = "general_api_2024_secure_key"
    
    # הכנת הנתונים
    lead_data = {
        'name': name,
        'phone': phone, 
        'email': email,
        'source': 'web_scraper',
        'notes': notes
    }
    
    # שליחה
    try:
        response = requests.post(
            API_URL,
            headers={
                'Content-Type': 'application/json',
                'X-API-Key': API_KEY
            },
            json=lead_data
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ נוצר ליד #{result['lead_id']}: {result['lead_name']}")
            return True
        else:
            print(f"❌ שגיאה: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ שגיאה בחיבור: {e}")
        return False
```

### שלב 2: הוסף קריאה לפונקציה במגרד שלך

```python
# במקום הזה במגרד שלך שאתה מחלץ מידע:

# הקוד המקורי שלך
scraped_name = "דוד כהן"
scraped_phone = "0521234567" 
scraped_email = "david@example.com"

# הוספה: שליחה למערכת (שורה אחת!)
send_lead_to_system(scraped_name, scraped_phone, scraped_email, "נגרד מהאתר")
```

**זהו! המגרד שלך עכשיו מחובר למערכת.**

---

## 🔄 אם יש לך הרבה לידים (שליחה בכמויות)

```python
def send_many_leads(leads_list):
    """שליחת מספר לידים בבת אחת"""
    
    API_URL = "http://localhost:5000/api/leads/bulk"
    API_KEY = "general_api_2024_secure_key"
    
    # הכנת הרשימה
    leads_for_api = []
    for lead in leads_list:
        leads_for_api.append({
            'name': lead['name'],
            'phone': lead['phone'],
            'email': lead['email'],
            'source': 'web_scraper'
        })
    
    # שליחה
    try:
        response = requests.post(
            API_URL,
            headers={
                'Content-Type': 'application/json',
                'X-API-Key': API_KEY
            },
            json={'leads': leads_for_api}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ נוצרו {result['created_count']} לידים")
            return True
        else:
            print(f"❌ שגיאה: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ שגיאה: {e}")
        return False

# שימוש:
all_scraped_leads = [
    {'name': 'יוסי', 'phone': '0521111111', 'email': 'yossi@test.com'},
    {'name': 'מירי', 'phone': '0522222222', 'email': 'miri@test.com'},
    # עוד לידים...
]

send_many_leads(all_scraped_leads)
```

---

## 📋 דוגמאות למגרדים שונים

### דוגמה 1: מגרד עם BeautifulSoup

```python
from bs4 import BeautifulSoup
import requests

def scrape_business_directory():
    url = "https://example-directory.co.il"
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # מציאת כל הכרטיסים
    business_cards = soup.find_all('div', class_='business-card')
    
    for card in business_cards:
        # חילוץ מידע
        name = card.find('h3').text.strip()
        phone = card.find('span', class_='phone').text.strip()
        
        # שליחה מיד למערכת
        send_lead_to_system(name, phone, "", f"נגרד מ-{url}")
```

### דוגמה 2: מגרד עם Selenium

```python
from selenium import webdriver
from selenium.webdriver.common.by import By

def scrape_with_selenium():
    driver = webdriver.Chrome()
    
    try:
        driver.get("https://example-site.com")
        
        # מציאת כל העסקים
        businesses = driver.find_elements(By.CLASS_NAME, "business-item")
        
        for business in businesses:
            name = business.find_element(By.CLASS_NAME, "name").text
            phone = business.find_element(By.CLASS_NAME, "phone").text
            
            # שליחה למערכת
            send_lead_to_system(name, phone, "", "נגרד עם Selenium")
            
    finally:
        driver.quit()
```

### דוגמה 3: מגרד קובץ Excel/CSV

```python
import pandas as pd

def scrape_from_excel(file_path):
    # קריאת הקובץ
    df = pd.read_excel(file_path)  # או pd.read_csv(file_path)
    
    leads_list = []
    
    # עיבוד כל שורה
    for index, row in df.iterrows():
        leads_list.append({
            'name': row['שם'],      # או row['Name']
            'phone': row['טלפון'],   # או row['Phone'] 
            'email': row['אימייל']   # או row['Email']
        })
    
    # שליחת כל הלידים
    send_many_leads(leads_list)
```

---

## 🛠️ התאמות למגרד שלך

### אם המגרד שלך מוצא שדות נוספים:

```python
def send_advanced_lead(scraped_data):
    """שליחת ליד עם שדות נוספים"""
    
    lead_data = {
        'name': scraped_data['name'],
        'phone': scraped_data['phone'],
        'email': scraped_data['email'],
        'source': 'web_scraper',
        'notes': f"נגרד מ-{scraped_data.get('website', 'אתר לא ידוע')}",
        
        # שדות נוספים - יישמרו אוטומטית
        'company': scraped_data.get('company', ''),
        'address': scraped_data.get('address', ''),
        'business_type': scraped_data.get('category', ''),
        'website': scraped_data.get('website', '')
    }
    
    # שליחה כרגיל
    response = requests.post(
        "http://localhost:5000/api/leads/create",
        headers={'Content-Type': 'application/json', 'X-API-Key': 'general_api_2024_secure_key'},
        json=lead_data
    )
```

### אם אתה רוצה לבדוק מה נשלח:

```python
def send_lead_with_confirmation(name, phone, email):
    """שליחה עם אישור של מה שנשלח"""
    
    print(f"📤 שולח ליד: {name}, {phone}, {email}")
    
    result = send_lead_to_system(name, phone, email)
    
    if result:
        print("✅ הליד נשלח בהצלחה!")
    else:
        print("❌ הליד לא נשלח - בדוק חיבור")
    
    return result
```

---

## 🚨 טיפול בשגיאות

### מגרד חזק שלא נתקע:

```python
def send_lead_safe(name, phone, email, retries=3):
    """שליחה בטוחה עם ניסיונות חוזרים"""
    
    for attempt in range(retries):
        try:
            success = send_lead_to_system(name, phone, email)
            if success:
                return True
                
            print(f"ניסיון {attempt + 1} נכשל, מנסה שוב...")
            time.sleep(2)  # המתנה לפני ניסיון הבא
            
        except Exception as e:
            print(f"שגיאה בניסיון {attempt + 1}: {e}")
            
    print("❌ כל הניסיונות נכשלו")
    return False
```

---

## ✅ בדיקה שהכל עובד

### בדיקה מהירה:

```python
# בדיקה שהמערכת עובדת
def test_connection():
    """בדיקה שהחיבור עובד"""
    
    test_result = send_lead_to_system(
        name="בדיקה", 
        phone="0501234567", 
        email="test@example.com", 
        notes="זו בדיקה"
    )
    
    if test_result:
        print("🎉 החיבור עובד מעולה!")
    else:
        print("🔧 יש בעיה בחיבור - בדוק הגדרות")

# הרץ את זה לפני שמתחיל
test_connection()
```

---

## 💡 טיפים מהניסיון

1. **התחל קטן**: תחיל בליד אחד לבדיקה
2. **שמור לוגים**: תמיד הדפס מה קורה
3. **טפל בשגיאות**: אל תניח שהחיבור יעבוד תמיד
4. **שדות ריקים**: המערכת מטפלת בשדות ריקים - לא דואגים
5. **מספרי טלפון**: המערכת מנקה אוטומטיקית מקווים ורווחים

---

## 📞 עזרה

אם משהו לא עובד:

1. בדוק שהכתובת נכונה: `http://localhost:5000`
2. בדוק שה-API Key נכון: `general_api_2024_secure_key`
3. בדוק שהמערכת רצה (היכנס לדשבורד)
4. הרץ את `test_connection()` לבדיקה

**זה הכל! המגרד שלך עכשיו מחובר למערכת הלידים.**