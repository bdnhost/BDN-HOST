# דוגמאות אינטגרציה עם מערכות חיצוניות
## SMS AI Dashboard - Integration Examples

---

## 🎯 אינטגרציה עם Facebook Lead Ads

### הגדרת Webhook בפייסבוק:
```javascript
// Facebook Webhook Handler
app.post('/webhooks/facebook', (req, res) => {
  const leadData = req.body.entry[0].changes[0].value.leadgen_id;
  
  // קבלת פרטי הליד מפייסבוק
  FB.api(`/${leadData}`, { access_token: FACEBOOK_ACCESS_TOKEN }, (response) => {
    if (response && !response.error) {
      // שליחה למערכת שלנו
      sendLeadToAPI({
        name: response.field_data.find(f => f.name === 'full_name')?.values[0],
        phone: response.field_data.find(f => f.name === 'phone_number')?.values[0],
        email: response.field_data.find(f => f.name === 'email')?.values[0],
        source: 'facebook_leads',
        campaign_id: response.campaign_id,
        ad_id: response.ad_id
      });
    }
  });
  
  res.status(200).send('EVENT_RECEIVED');
});

async function sendLeadToAPI(leadData) {
  try {
    const response = await fetch('https://your-domain.com/api/leads/create', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': 'facebook_leads'
      },
      body: JSON.stringify(leadData)
    });
    
    const result = await response.json();
    console.log('ליד נשלח בהצלחה:', result);
  } catch (error) {
    console.error('שגיאה בשליחת ליד:', error);
  }
}
```

---

## 📊 אינטגרציה עם Google Ads

### Google Apps Script לטפסי Google:
```javascript
function onFormSubmit(e) {
  const formResponse = e.response;
  const itemResponses = formResponse.getItemResponses();
  
  // חילוץ תשובות
  const leadData = {
    source: 'google_forms',
    utm_source: 'google_ads'
  };
  
  itemResponses.forEach(itemResponse => {
    const title = itemResponse.getItem().getTitle();
    const response = itemResponse.getResponse();
    
    if (title.includes('שם') || title.includes('Name')) {
      leadData.name = response;
    } else if (title.includes('טלפון') || title.includes('Phone')) {
      leadData.phone = response;
    } else if (title.includes('אימייל') || title.includes('Email')) {
      leadData.email = response;
    } else if (title.includes('הודעה') || title.includes('Message')) {
      leadData.notes = response;
    } else {
      // שדות נוספים
      leadData[title.toLowerCase().replace(/\s+/g, '_')] = response;
    }
  });
  
  // שליחה למערכת
  sendToLeadAPI(leadData);
}

function sendToLeadAPI(data) {
  const options = {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': 'google_ads'
    },
    payload: JSON.stringify(data)
  };
  
  try {
    const response = UrlFetchApp.fetch('https://your-domain.com/api/leads/create', options);
    const result = JSON.parse(response.getContentText());
    console.log('ליד נשלח:', result);
  } catch (error) {
    console.error('שגיאה:', error);
  }
}
```

---

## 🌐 אינטגרציה עם WordPress

### WordPress Plugin Hook:
```php
<?php
// הוספה ל-functions.php של הערכה

add_action('wpcf7_mail_sent', 'send_cf7_to_sms_api');

function send_cf7_to_sms_api($contact_form) {
    $submission = WPCF7_Submission::get_instance();
    
    if ($submission) {
        $posted_data = $submission->get_posted_data();
        
        $lead_data = array(
            'name' => isset($posted_data['your-name']) ? $posted_data['your-name'] : '',
            'phone' => isset($posted_data['your-phone']) ? $posted_data['your-phone'] : '',
            'email' => isset($posted_data['your-email']) ? $posted_data['your-email'] : '',
            'notes' => isset($posted_data['your-message']) ? $posted_data['your-message'] : '',
            'source' => 'wordpress_form',
            'form_id' => $contact_form->id(),
            'page_url' => $_SERVER['HTTP_REFERER'],
            'user_agent' => $_SERVER['HTTP_USER_AGENT']
        );
        
        send_lead_to_api($lead_data);
    }
}

function send_lead_to_api($data) {
    $api_url = 'https://your-domain.com/api/leads/create';
    $api_key = 'website_forms';
    
    $headers = array(
        'Content-Type' => 'application/json',
        'X-API-Key' => $api_key
    );
    
    $response = wp_remote_post($api_url, array(
        'headers' => $headers,
        'body' => json_encode($data),
        'timeout' => 45
    ));
    
    if (is_wp_error($response)) {
        error_log('שגיאה בשליחת ליד: ' . $response->get_error_message());
    } else {
        $body = wp_remote_retrieve_body($response);
        $result = json_decode($body, true);
        error_log('ליד נשלח: ' . print_r($result, true));
    }
}
?>
```

---

## 📱 אינטגרציה עם Zapier

### Zapier Webhook:
```javascript
// Zapier Code Step
const leadData = {
    name: inputData.name || inputData.full_name,
    phone: inputData.phone || inputData.phone_number,
    email: inputData.email || inputData.email_address,
    source: inputData.source || 'zapier_integration',
    notes: inputData.message || inputData.comments,
    
    // שדות ספציפיים לזפייר
    zap_id: inputData.zap_id,
    trigger_source: inputData.trigger_source,
    utm_campaign: inputData.utm_campaign,
    utm_source: inputData.utm_source
};

const response = await fetch('https://your-domain.com/api/leads/create', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'X-API-Key': 'general_api_2024_secure_key'
    },
    body: JSON.stringify(leadData)
});

const result = await response.json();
return { lead_created: result.success, lead_id: result.lead_id };
```

---

## 💬 אינטגרציה עם WhatsApp Business API

### WhatsApp Webhook Handler:
```python
from flask import Flask, request, jsonify
import requests
import json

app = Flask(__name__)

@app.route('/webhook/whatsapp', methods=['POST'])
def whatsapp_webhook():
    data = request.get_json()
    
    # בדיקה אם זו הודעה נכנסת
    if 'messages' in data.get('entry', [{}])[0].get('changes', [{}])[0].get('value', {}):
        message_data = data['entry'][0]['changes'][0]['value']['messages'][0]
        contact_data = data['entry'][0]['changes'][0]['value']['contacts'][0]
        
        # חילוץ פרטי הליד
        phone = message_data['from']
        name = contact_data.get('profile', {}).get('name', '')
        message_text = message_data.get('text', {}).get('body', '')
        
        # יצירת ליד במערכת
        lead_data = {
            'name': name,
            'phone': phone,
            'source': 'whatsapp_business',
            'notes': f'הודעה מ-WhatsApp: {message_text}',
            'message_type': message_data.get('type'),
            'timestamp': message_data.get('timestamp')
        }
        
        send_lead_to_api(lead_data)
    
    return jsonify({'status': 'success'})

def send_lead_to_api(data):
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': 'general_api_2024_secure_key'
    }
    
    try:
        response = requests.post(
            'https://your-domain.com/api/leads/create',
            headers=headers,
            json=data
        )
        result = response.json()
        print(f"ליד נוצר: {result}")
        return result
    except Exception as e:
        print(f"שגיאה: {e}")
        return None
```

---

## 🔧 אינטגרציה עם CRM (HubSpot דוגמה)

### HubSpot Webhook:
```python
import requests
from datetime import datetime

def sync_hubspot_contacts():
    """סינכרון קשרים מ-HubSpot למערכת שלנו"""
    
    hubspot_api_key = 'YOUR_HUBSPOT_API_KEY'
    
    # קבלת קשרים חדשים מהיום האחרון
    yesterday = datetime.now().strftime('%Y-%m-%d')
    
    url = f'https://api.hubapi.com/crm/v3/objects/contacts'
    params = {
        'hapikey': hubspot_api_key,
        'properties': 'firstname,lastname,phone,email,company,lifecyclestage,createdate',
        'createdSince': yesterday
    }
    
    response = requests.get(url, params=params)
    
    if response.status_code == 200:
        contacts = response.json().get('results', [])
        
        leads_to_send = []
        for contact in contacts:
            props = contact.get('properties', {})
            
            lead_data = {
                'name': f"{props.get('firstname', '')} {props.get('lastname', '')}".strip(),
                'phone': props.get('phone', ''),
                'email': props.get('email', ''),
                'source': 'hubspot_crm',
                'business_category': 'crm_import',
                'notes': f"מתוך HubSpot - {props.get('company', '')}",
                'lifecycle_stage': props.get('lifecyclestage', ''),
                'hubspot_id': contact.get('id'),
                'created_date': props.get('createdate')
            }
            
            # סינון לידים עם מידע מינימלי
            if lead_data['name'] or lead_data['phone'] or lead_data['email']:
                leads_to_send.append(lead_data)
        
        if leads_to_send:
            # שליחה בכמויות
            send_bulk_leads(leads_to_send)
    
def send_bulk_leads(leads_list):
    """שליחת מספר לידים בבת אחת"""
    
    # חלוקה לקבוצות של 100 (הגבלת המערכת)
    chunk_size = 100
    for i in range(0, len(leads_list), chunk_size):
        chunk = leads_list[i:i+chunk_size]
        
        headers = {
            'Content-Type': 'application/json',
            'X-API-Key': 'general_api_2024_secure_key'
        }
        
        payload = {'leads': chunk}
        
        try:
            response = requests.post(
                'https://your-domain.com/api/leads/bulk',
                headers=headers,
                json=payload
            )
            
            result = response.json()
            print(f"נשלחו {result.get('created_count', 0)} לידים מתוך {len(chunk)}")
            
        except Exception as e:
            print(f"שגיאה בשליחת קבוצה: {e}")
```

---

## 📈 מעקב ואנליטיקס

### Google Analytics Integration:
```javascript
// Google Tag Manager Custom Tag
function sendLeadToAnalytics(leadData) {
    // שליחת אירוע ל-Google Analytics
    gtag('event', 'lead_generated', {
        'event_category': 'leads',
        'event_label': leadData.source,
        'value': 1,
        'custom_parameters': {
            'lead_source': leadData.source,
            'has_phone': leadData.phone ? 'yes' : 'no',
            'has_email': leadData.email ? 'yes' : 'no'
        }
    });
    
    // שליחה למערכת הלידים שלנו
    fetch('https://your-domain.com/api/leads/create', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-API-Key': 'general_api_2024_secure_key'
        },
        body: JSON.stringify({
            ...leadData,
            source: 'website_analytics',
            ga_client_id: gtag.get('client_id'),
            page_url: window.location.href,
            referrer: document.referrer
        })
    });
}
```

---

## 🔄 אוטומציה מתקדמת

### Node.js Background Job:
```javascript
const cron = require('node-cron');
const axios = require('axios');

// רץ כל 15 דקות לסינכרון מקורות שונים
cron.schedule('*/15 * * * *', async () => {
    console.log('מתחיל סינכרון לידים...');
    
    try {
        // בדיקת מקורות שונים
        await syncEmailCampaigns();
        await syncSocialMediaLeads();
        await syncPartnerLeads();
        
        console.log('סינכרון הושלם בהצלחה');
    } catch (error) {
        console.error('שגיאה בסינכרון:', error);
    }
});

async function syncEmailCampaigns() {
    // לוגיקה לסינכרון קמפיינים מאימייל מרקטינג
    const newLeads = await getLeadsFromEmailProvider();
    
    if (newLeads.length > 0) {
        await sendBulkLeadsToAPI(newLeads, 'email_campaigns');
    }
}

async function sendBulkLeadsToAPI(leads, source) {
    const leadsWithSource = leads.map(lead => ({
        ...lead,
        source: source
    }));
    
    const response = await axios.post(
        'https://your-domain.com/api/leads/bulk',
        { leads: leadsWithSource },
        {
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': 'general_api_2024_secure_key'
            }
        }
    );
    
    console.log(`נוצרו ${response.data.created_count} לידים מ-${source}`);
}
```

---

**טיפ מתקדם:** השתמש בכלי ניטור כמו Uptime Robot כדי לוודא שה-webhooks שלך פועלים תמיד.