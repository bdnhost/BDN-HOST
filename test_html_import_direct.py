#!/usr/bin/env python3
"""
Direct Test for HTML Import Functionality - Bypass Authentication
"""

import os
import sys
sys.path.append('.')

def test_html_import_service():
    """Test HTML import service directly"""
    print("🧪 Testing HTML Import Service Directly")
    print("=" * 50)
    
    try:
        # Test imports
        from services.html_import_service import HTMLImportService
        print("✅ HTMLImportService imported successfully")
        
        # Test HTML validation
        test_html = """
        <!DOCTYPE html>
        <html lang="he" dir="rtl">
        <head>
            <title>בדיקת יבוא HTML</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body>
            <h1>דף נחיתה לבדיקה</h1>
            <p>זהו דף בדיקה ליבוא HTML</p>
            <form action="/submit" method="POST">
                <input type="text" name="name" placeholder="השם שלך">
                <button type="submit">שלח</button>
            </form>
        </body>
        </html>
        """
        
        validation_result = HTMLImportService.validate_html_import(test_html)
        print(f"✅ HTML validation completed: {validation_result}")
        
        # Test HTML parsing without DB operations
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(test_html, 'html.parser')
        metadata = HTMLImportService._extract_metadata(soup)
        print(f"✅ Metadata extraction: {metadata}")
        
        print("\n🎉 All HTML import service tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Error testing HTML import service: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_test_html_page():
    """Create a test HTML page for direct testing"""
    print("\n🔨 Creating Test HTML Landing Page")
    print("=" * 50)
    
    try:
        # Initialize Flask app context
        from app import app, db
        
        with app.app_context():
            from services.html_import_service import HTMLImportService
            from models import Brand
            
            # Find first available brand
            brand = Brand.query.first()
            if not brand:
                print("❌ No brands found in database")
                return False
            
            print(f"✅ Using brand: {brand.name} (ID: {brand.id})")
            
            test_html = f"""
            <!DOCTYPE html>
            <html lang="he" dir="rtl">
            <head>
                <title>דף נחיתה - {brand.name}</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    body {{ 
                        font-family: Arial, sans-serif; 
                        margin: 0; 
                        padding: 20px; 
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white;
                        text-align: center;
                    }}
                    .container {{ 
                        max-width: 600px; 
                        margin: 0 auto; 
                        background: rgba(255,255,255,0.1);
                        backdrop-filter: blur(10px);
                        border-radius: 20px;
                        padding: 40px;
                    }}
                    .cta-button {{ 
                        display: inline-block;
                        padding: 15px 30px;
                        background: #ff6b6b;
                        color: white;
                        text-decoration: none;
                        border-radius: 10px;
                        margin: 20px;
                        transition: transform 0.3s;
                    }}
                    .cta-button:hover {{ transform: scale(1.05); }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>ברוכים הבאים ל{brand.name}</h1>
                    <p>אנו מספקים שירותים מתקדמים ופתרונות חכמים לעסק שלכם</p>
                    
                    <h2>צרו קשר עכשיו</h2>
                    <p>קבלו מענה מיידי ומקצועי</p>
                    
                    <a href="sms:0532062346?body=מבקש מידע נוסף" class="cta-button">
                        📱 שלחו SMS עכשיו
                    </a>
                    
                    <form action="/landing-submit" method="POST" style="margin-top: 30px;">
                        <input type="text" name="name" placeholder="השם שלכם" style="padding: 10px; margin: 5px; border-radius: 5px; border: none;">
                        <input type="tel" name="phone" placeholder="טלפון" style="padding: 10px; margin: 5px; border-radius: 5px; border: none;">
                        <br>
                        <button type="submit" style="padding: 12px 25px; background: #4ecdc4; color: white; border: none; border-radius: 5px; margin-top: 10px;">
                            📞 בקשו להתקשר אליכם
                        </button>
                    </form>
                </div>
            </body>
            </html>
            """
            
            page_data = {
                'title': f'דף נחיתה יצירתי - {brand.name}',
                'slug': f'creative-landing-{brand.id}',
                'description': f'דף נחיתה מותאם אישית עבור {brand.name}'
            }
            
            # Create the landing page
            landing_page = HTMLImportService.parse_and_import_html(
                html_content=test_html,
                brand_id=brand.id,
                page_data=page_data
            )
            
            if landing_page:
                print(f"✅ Successfully created landing page: {landing_page.title}")
                print(f"   ID: {landing_page.id}")
                print(f"   Slug: {landing_page.slug}")
                print(f"   Status: {landing_page.status}")
                return True
            else:
                print("❌ Failed to create landing page")
                return False
                
    except Exception as e:
        print(f"❌ Error creating test HTML page: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    service_test = test_html_import_service()
    page_creation_test = create_test_html_page()
    
    print("\n" + "=" * 50)
    print("📊 Test Results:")
    print(f"Service Test: {'✅ PASS' if service_test else '❌ FAIL'}")
    print(f"Page Creation: {'✅ PASS' if page_creation_test else '❌ FAIL'}")
    
    if service_test and page_creation_test:
        print("\n🎉 All tests passed! HTML import is working correctly.")
        print("You can now go to /admin/landing-pages/create?import_html=true")
    else:
        print("\n⚠️ Some tests failed. Check the errors above.")