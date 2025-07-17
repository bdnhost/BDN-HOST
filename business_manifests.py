import json

# Create manifests for each business category based on available data
manifests = {}

# Web Development (BDNHOST) manifest - based on scraped data
manifests["web_development"] = {
    "name": "BDNHOST",
    "business_type": "web_development",
    "description": "BDNHOST specializes in developing cutting-edge AI-powered applications that drive innovation and business growth.",
    "services": [
        "AI Application Development",
        "Website Development",
        "Intelligent Data Analysis",
        "Conversational AI & Chatbots",
        "Image & Voice Recognition",
        "Predictive Analytics",
        "Web Hosting",
        "Custom Software Solutions"
    ],
    "keywords": [
        "AI", 
        "artificial intelligence", 
        "machine learning", 
        "website", 
        "web development", 
        "hosting", 
        "chatbot", 
        "application",
        "data analysis",
        "software",
        "natural language processing",
        "computer vision"
    ],
    "unique_selling_points": [
        "Expertise in latest AI technologies",
        "Custom solutions for unique business needs",
        "Fast deployment through agile development",
        "Proven results with increased efficiency"
    ],
    "contact_info": {
        "phone": "054-4995151",
        "website": "https://bdnhost.net",
        "hours": "ימים א'-ה' 9:00-18:00, יום ו' 9:00-13:00"
    }
}

# Real Estate (נדל"ן בכפר) manifest
manifests["real_estate"] = {
    "name": "נדל\"ן בכפר",
    "business_type": "real_estate",
    "description": "נדל\"ן בכפר מתמחה במציאת נכסים איכותיים בגליל המערבי, עם התמקדות בנכסים כפריים ובעלי אופי ייחודי.",
    "services": [
        "ייעוץ נדל\"ן",
        "מכירת בתים ודירות",
        "השקעות נדל\"ן",
        "מכירת קרקעות",
        "נדל\"ן כפרי",
        "ליווי בתהליך הרכישה",
        "שיווק נכסים"
    ],
    "keywords": [
        "נדל\"ן", 
        "גליל מערבי", 
        "בתים", 
        "דירות", 
        "השקעה", 
        "כפר", 
        "קרקע", 
        "מגרש",
        "נכס",
        "מכירה",
        "רכישה"
    ],
    "unique_selling_points": [
        "התמחות באזור הגליל המערבי",
        "מומחיות בנכסים כפריים",
        "יחס אישי ומקצועי",
        "ליווי מלא בתהליך הרכישה"
    ],
    "contact_info": {
        "phone": "054-4995151",
        "website": "https://nadlan-bakfar.top",
        "hours": "ימים א'-ה' 9:00-18:00, יום ו' 9:00-13:00"
    }
}

# Education (הדרכות וקורסים) manifest
manifests["education"] = {
    "name": "הדרכות וקורסים",
    "business_type": "education",
    "description": "שירותי הדרכה מקצועיים בתחומי טכנולוגיה, תכנות ובינה מלאכותית, המותאמים לצרכי הלקוח ולרמת המיומנות הרצויה.",
    "services": [
        "קורסי בינה מלאכותית",
        "הדרכות פיתוח API",
        "לימודי תכנות",
        "סדנאות טכנולוגיה",
        "קורסים מקוונים",
        "הדרכות אישיות",
        "הכשרות מקצועיות",
        "פיתוח יישומי AI"
    ],
    "keywords": [
        "הדרכה", 
        "קורס", 
        "לימוד", 
        "בינה מלאכותית", 
        "תכנות", 
        "API", 
        "טכנולוגיה", 
        "סדנה",
        "פיתוח",
        "מיומנות",
        "מקצועי",
        "הכשרה"
    ],
    "unique_selling_points": [
        "התמחות בבינה מלאכותית ופיתוח API",
        "הדרכות מותאמות אישית",
        "מרצים בעלי ניסיון מעשי בתעשייה",
        "שילוב למידה תיאורטית ופרקטית"
    ],
    "contact_info": {
        "phone": "054-4995151",
        "website": "https://yaaqovbaydani.top",
        "hours": "ימים א'-ה' 9:00-18:00, יום ו' 9:00-13:00"
    }
}

# Save manifests to file
with open("business_manifests.json", "w", encoding="utf-8") as f:
    json.dump(manifests, f, ensure_ascii=False, indent=2)

print("Business manifests created!")
