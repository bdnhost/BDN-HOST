#!/usr/bin/env python3
"""
יבוא ישיר של מותג באבא ג'אקו - פתרון ללא import cycles
"""
import os
import sys
import json
import random
import logging
import sqlite3
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def import_brand_direct():
    """יבוא ישיר של המותג לבסיס הנתונים"""
    
    # הנתונים של המותג באבא ג'אקו
    brand_data = {
        'name': 'באבא ג\'אקו - סניף שלומי',
        'code': f'babaJACO_{random.randint(1000, 9999)}',
        'company_name': 'באבא ג\'אקו בע"מ',
        'description': 'באבא ג\'אקו הוא בית לאוכל בלקני אותנטי עם טאץ\' ישראלי, המציע חווית טעם ייחודית של בורקסים טריים, מאפים עבודת יד ותוספות קלאסיות. הסניף בשלומי ידוע באווירה המשפחתית, השירות החם והמנות המפנקות שמרגישות כמו בבית.',
        'slogan': 'הטעם של הבית – מהתנור ישר ללב',
        'contact_phone': '051-5900901',
        'contact_email': 'info@babajako.co.il',
        'website_url': 'https://easy.co.il/page/10095450',
        'logo_url': 'https://bdnhost.net/landing/babajakologo.jpg',
        'primary_color': '#e8b44c',
        'secondary_color': '#8b4513',
        'accent_color': '#d62828',
        'address_line1': 'רחוב התעשייה 12',
        'city': 'שלומי',
        'postal_code': '2283200',
        'country': 'ישראל',
        'industry': 'מסעדות ואוכל רחוב',
        'target_audience': 'אוהבי אוכל ביתי, משפחות, מטיילים, ותושבי האזור',
        'brand_personality': 'חם, ידידותי, אותנטי ומפנק',
        'tone_of_voice': 'עממי, חם ומזמין – עם הרבה חיוך ושמחת חיים',
        'mission': 'להביא את טעמי הילדות והמטבח הבלקני לכל אחד ואחת, עם חומרי גלם איכותיים ואפייה טרייה יום־יום.',
        'vision': 'להפוך למותג האוכל הביתי המוביל בישראל, תוך שמירה על האותנטיות והאהבה לאוכל.',
        'keywords': json.dumps(['בורקס', 'מאפים', 'אוכל ביתי', 'מטבח בלקני', 'שלומי', 'פינוק', 'גבינות', 'ביצים קשות'], ensure_ascii=False),
        'brand_values': json.dumps(['טריות בכל ביס', 'שירות מכל הלב', 'איכות ללא פשרות', 'שימור מסורת בלקנית'], ensure_ascii=False),
        'specialties': json.dumps(['בורקסים בעבודת יד', 'מבחר גבינות ותוספות', 'ביצים קשות מתובלות', 'סלטים טריים', 'חריף ביתי', 'מלפפונים חמוצים'], ensure_ascii=False),
        'payment_terms': 'תשלום במעמד הקנייה',
        'quote_validity_days': 7,
        'ai_description': 'מאפייה-מסעדה בלקנית בסניף שלומי, המתמחה בבורקסים טריים, מאפים חמים, תוספות ביתיות ושירות משפחתי חם.',
        'ai_instructions': 'השתמש בטון עממי וחמים, תאר את הטעמים והאווירה של המקום, ותדגיש את הטריות והאותנטיות.',
        'is_active': True,
        'created_at': datetime.utcnow().isoformat(),
        'updated_at': datetime.utcnow().isoformat()
    }
    
    try:
        # Try PostgreSQL first (production database)
        database_url = os.environ.get('DATABASE_URL')
        if database_url and 'postgresql' in database_url:
            import psycopg2
            
            logger.info("Connecting to PostgreSQL database...")
            conn = psycopg2.connect(database_url)
            cursor = conn.cursor()
            
            # Check if brand table exists
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'brand'
                );
            """)
            
            if not cursor.fetchone()[0]:
                logger.error("Brand table does not exist in database")
                return False
            
            # Check if brand with this code already exists
            cursor.execute("SELECT id FROM brand WHERE code = %s", (brand_data['code'],))
            if cursor.fetchone():
                # Generate new unique code
                brand_data['code'] = f"babaJACO_{random.randint(10000, 99999)}"
                logger.info(f"Changed code to {brand_data['code']} to avoid duplicate")
            
            # Insert the brand
            insert_query = """
                INSERT INTO brand (
                    name, code, company_name, description, slogan,
                    contact_phone, contact_email, website_url, logo_url,
                    primary_color, secondary_color, accent_color,
                    address_line1, city, postal_code, country, industry,
                    target_audience, brand_personality, tone_of_voice,
                    mission, vision, keywords, brand_values, specialties,
                    payment_terms, quote_validity_days, ai_description,
                    ai_instructions, is_active, created_at, updated_at
                ) VALUES (
                    %(name)s, %(code)s, %(company_name)s, %(description)s, %(slogan)s,
                    %(contact_phone)s, %(contact_email)s, %(website_url)s, %(logo_url)s,
                    %(primary_color)s, %(secondary_color)s, %(accent_color)s,
                    %(address_line1)s, %(city)s, %(postal_code)s, %(country)s, %(industry)s,
                    %(target_audience)s, %(brand_personality)s, %(tone_of_voice)s,
                    %(mission)s, %(vision)s, %(keywords)s, %(brand_values)s, %(specialties)s,
                    %(payment_terms)s, %(quote_validity_days)s, %(ai_description)s,
                    %(ai_instructions)s, %(is_active)s, %(created_at)s, %(updated_at)s
                ) RETURNING id;
            """
            
            cursor.execute(insert_query, brand_data)
            brand_id = cursor.fetchone()[0]
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"✅ SUCCESS! Brand created with ID: {brand_id}")
            logger.info(f"   Name: {brand_data['name']}")
            logger.info(f"   Code: {brand_data['code']}")
            logger.info(f"   Phone: {brand_data['contact_phone']}")
            logger.info(f"   Email: {brand_data['contact_email']}")
            
            return True
            
    except Exception as e:
        logger.error(f"Database operation failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 יוצר מותג באבא ג'אקו ישירות בבסיס הנתונים...")
    success = import_brand_direct()
    
    if success:
        print("🎉 המותג נוצר בהצלחה!")
        print("עכשיו תוכל לראות אותו במערכת ניהול המותגים")
    else:
        print("❌ נכשל ביצירת המותג")