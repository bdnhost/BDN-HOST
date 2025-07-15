#!/usr/bin/env python3
"""
Test script to import the BDNHOST brand from JSON
"""
import json
import sys
import os

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Brand

def test_brand_import():
    """Test importing brand from JSON"""
    
    bdnhost_json = {
        "name": "BDNHOST פתרונות AI ואוטומציה",
        "description": "מובילים בפתרונות AI, אוטומציה מתקדמת ויצירת מערכות חכמות לעסקים קטנים ובינוניים",
        "industry": "טכנולוגיה ובינה מלאכותית",
        "targetAudience": "יזמים, בעלי עסקים קטנים, מקבלי החלטות, מפתחי מערכות, אנשי שיווק דיגיטלי",
        "brandPersonality": "חכם, חדשני, מקצועי, נגיש, מלווה",
        "toneOfVoice": "ענייני, בגובה העיניים, נלהב לטכנולוגיה, ממוקד פתרונות",
        "keywords": [
            "AI לעסקים",
            "אוטומציה",
            "n8n",
            "פיתוח מערכות",
            "זרימות עבודה",
            "למידת מכונה",
            "Edge Functions",
            "DeepSeek",
            "בינה מלאכותית",
            "ייעול עסקי",
            "ייעוץ טכנולוגי",
            "מיקרו SaaS"
        ],
        "contentGuidelines": {
            "doList": [
                "שימוש בדוגמאות אמיתיות מהשטח",
                "הדגשת תועלות ממשיות לעסקים",
                "הצגת פתרונות פשוטים וישימים",
                "שילוב קישורים לכלי דמו או תבניות מוכנות",
                "עידוד לפעולה ויצירת קשר",
                "כתיבה בגוף ראשון רבים עם שפה נגישה",
                "המחשה באמצעות ויזואליות (אייקונים, תרשימים)"
            ],
            "dontList": [
                "שימוש במונחים טכניים לא מוסברים",
                "הבטחות-יתר לא ריאליסטיות",
                "זילזול בכלים קיימים של הלקוח",
                "התנשאות טכנולוגית",
                "כתיבה מרוחקת או מנוכרת",
                "תוכן ארוך מדי או עמוס מדי"
            ]
        },
        "visualStyle": {
            "primaryColors": ["#0f172a", "#2563eb", "#3b82f6"],
            "secondaryColors": ["#f1f5f9", "#cbd5e1", "#94a3b8"],
            "logoUrl": "https://bdnhost.net/logo.png",
            "fontFamily": "Inter, Assistant, Rubik",
            "imageStyle": "מודרני, מינימליסטי, מבוסס UI Tech"
        },
        "socialMediaStrategy": {
            "platforms": ["linkedin", "facebook", "youtube", "twitter", "whatsapp"],
            "postingFrequency": "3 פעמים בשבוע",
            "bestPostingTimes": ["09:00", "14:00", "20:00"],
            "contentTypes": [
                "דוגמאות לאוטומציות חכמות",
                "פרויקטים אמיתיים של לקוחות",
                "מדריכים ליישום AI",
                "תובנות מהשטח",
                "השוואות בין פתרונות",
                "הדרכות LIVE ו-Webinars"
            ],
            "hashtagStrategy": "3-5 האשטגים פר פוסט, מתמקדים ב-AI, אוטומציה, עסקים קטנים"
        },
        "competitorAnalysis": {
            "mainCompetitors": ["Zapier", "Make.com", "OpenAI Consulting", "חברות ייעוץ טכנולוגי"],
            "differentiators": [
                "פיתוח מותאם אישית לפי פרופיל עסק",
                "תמיכה מלאה בעברית",
                "שירות אישי עם מומחה",
                "מוצרים מוגמרים מוכנים להפעלה (Plug & Play)",
                "שילוב LLMs בעולמות תוכן ספציפיים"
            ]
        },
        "contentTemplates": [
            {
                "name": "המלצה אוטומטית",
                "template": "⚙️ זרימת עבודה חכמה ל-{businessType}:\n\n📌 בעיה: {problem}\n✅ פתרון אוטומטי: {solution}\n📈 תוצאה: {result}\n\nרוצה שנבנה לך משהו דומה?\n#AI #אוטומציה #n8n #BDNHOST"
            },
            {
                "name": "הדרכה קצרה",
                "template": "🎓 מדריך קצר: איך {useCase} בעזרת AI?\n\n1️⃣ פתח חשבון ב-{tool}\n2️⃣ חבר ל-{platform}\n3️⃣ הוסף טריגר חכם\n4️⃣ התוצאה? {benefit}\n\n📬 רוצה שנשלח לך תבנית מוכנה?\n#אוטומציה #עסקיםקטנים #AI"
            },
            {
                "name": "קריאה לפעולה",
                "template": "🚀 מרגיש שהעסק שלך יכול לעבוד חכם יותר?\n\nאנחנו ב-BDNHOST מתמחים בבניית סוכני AI, אוטומציות מתקדמות, ומערכות חכמות שמייעלות זמן וכסף.\n\n✅ אפיון חינם ללקוחות חדשים\n\n📩 השאר פרטים וניצור קשר תוך 24 שעות\n#יעילות #AI #טכנולוגיה #ייעוץעסקי"
            }
        ],
        "brandValues": [
            "חדשנות זמינה לכל אחד",
            "פרקטיקה לפני תיאוריה",
            "שירות מותאם אישית",
            "העצמה טכנולוגית לעסקים קטנים",
            "שותפות אמיתית עם הלקוח"
        ],
        "mission": "ליצור שינוי משמעותי בעסקים קטנים ובינוניים באמצעות פתרונות AI נגישים, ישימים ויעילים",
        "vision": "להיות החברה המובילה בישראל לאוטומציה חכמה ויישומי AI לעסקים קטנים",
        "sampleContent": {
            "facebook": "🚀 איך להפוך פעולה שחוזרת על עצמה בעסק – לאוטומציה שעובדת בשבילך?\n\nBDNHOST בונה עבורך זרימות עבודה חכמות עם n8n + AI מותאם אישית!\n\n📈 חסכון של עשרות שעות בחודש\n📩 קבלת לידים אוטומטית\n💬 תגובות ללקוחות – 24/7\n\nמוכן לגלות איך?\n#AI #n8n #עסקיםחכמים #BDNHOST",
            "linkedin": "🤖 כל עסק יכול להפוך לעסק חכם – גם בלי מחלקת IT.\n\nBDNHOST עוזרת לעסקים קטנים להטמיע בינה מלאכותית, אוטומציה, ומערכות יעילות באמצעות פתרונות שממש עובדים.\n\n🔥 החל מ־שירותי SMS חכמים ועד לבניית סוכן AI שמגיב ללקוחות\n\n📞 בואו נדבר.\n#AI #n8n #ייעוץטכנולוגי #EdgeFunctions #BDNHOST",
            "twitter": "💡 למה לבזבז זמן כשאפשר לאוטומט?\n\nBDNHOST עושה את זה חכם:\n• AI אישי לעסק\n• חיבור ל-CRM\n• תגובות אוטומטיות ללידים\n\n#n8n #AI #עסקיםקטנים #BDNHOST",
            "instagram": "📸 בינה מלאכותית כבר כאן – אז למה העסק שלך נשאר מאחור?\n\nBDNHOST יוצרת עבורך פתרונות AI, אוטומציות, וסוכנים חכמים בלחיצת כפתור.\n\n🧠 כי גם לעסקים קטנים מגיע לעבוד בגדול.\n\n#AI #אוטומציה #עסקיםקטנים #חדשנות"
        }
    }
    
    with app.app_context():
        # Import brand
        brand = Brand.import_from_json(bdnhost_json)
        if brand:
            # Check if brand already exists
            existing_brand = Brand.query.filter_by(code=brand.code).first()
            if existing_brand:
                print(f"Brand {brand.name} already exists with ID {existing_brand.id}")
                # Update existing brand
                existing_brand.name = brand.name
                existing_brand.description = brand.description
                existing_brand.industry = brand.industry
                existing_brand.target_audience = brand.target_audience
                existing_brand.brand_personality = brand.brand_personality
                existing_brand.tone_of_voice = brand.tone_of_voice
                existing_brand.keywords = brand.keywords
                existing_brand.content_guidelines = brand.content_guidelines
                existing_brand.visual_style = brand.visual_style
                existing_brand.social_media_strategy = brand.social_media_strategy
                existing_brand.competitor_analysis = brand.competitor_analysis
                existing_brand.content_templates = brand.content_templates
                existing_brand.brand_values = brand.brand_values
                existing_brand.mission = brand.mission
                existing_brand.vision = brand.vision
                existing_brand.sample_content = brand.sample_content
                
                # Update visual elements
                if brand.primary_color:
                    existing_brand.primary_color = brand.primary_color
                if brand.secondary_color:
                    existing_brand.secondary_color = brand.secondary_color
                if brand.logo_url:
                    existing_brand.logo_url = brand.logo_url
                if brand.font_family:
                    existing_brand.font_family = brand.font_family
                if brand.image_style:
                    existing_brand.image_style = brand.image_style
                
                db.session.commit()
                print(f"Brand {brand.name} updated successfully!")
            else:
                # Add new brand
                db.session.add(brand)
                db.session.commit()
                print(f"Brand {brand.name} imported successfully with ID {brand.id}")
                
            # Print brand details
            print("\nBrand Details:")
            print(f"Name: {brand.name}")
            print(f"Code: {brand.code}")
            print(f"Industry: {brand.industry}")
            print(f"Target Audience: {brand.target_audience}")
            print(f"Brand Personality: {brand.brand_personality}")
            print(f"Tone of Voice: {brand.tone_of_voice}")
            print(f"Keywords: {brand.keywords}")
            print(f"Mission: {brand.mission}")
            print(f"Vision: {brand.vision}")
            print(f"Primary Color: {brand.primary_color}")
            print(f"Font Family: {brand.font_family}")
            
        else:
            print("Failed to import brand")

if __name__ == '__main__':
    test_brand_import()