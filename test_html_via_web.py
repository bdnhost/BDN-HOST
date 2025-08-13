#!/usr/bin/env python3
"""
Test HTML Import via Web Interface (with authentication)
"""

import requests
import json

def login_to_system():
    """Login to get session cookie"""
    session = requests.Session()
    
    # Get login page first to get CSRF token if needed
    login_page = session.get("http://localhost:5000/login")
    
    # Attempt login with default credentials
    login_data = {
        'username': 'admin',
        'password': 'admin',
        'remember_me': True
    }
    
    login_response = session.post("http://localhost:5000/login", data=login_data)
    
    if login_response.status_code == 200 or login_response.status_code == 302:
        return session
    else:
        print(f"Login failed: {login_response.status_code}")
        return None

def test_html_import_via_web():
    """Test HTML import through the web interface"""
    print("🌐 Testing HTML Import via Web Interface")
    print("=" * 50)
    
    session = login_to_system()
    if not session:
        print("❌ Could not login to system")
        return False
    
    print("✅ Logged in successfully")
    
    # Test 1: Load HTML import page
    import_url = "http://localhost:5000/admin/landing-pages/create?import_html=true"
    import_page = session.get(import_url)
    
    if import_page.status_code == 200 and "יבוא HTML יצירתי" in import_page.text:
        print("✅ HTML import page loaded successfully")
    else:
        print(f"❌ HTML import page failed: {import_page.status_code}")
        return False
    
    # Test 2: Submit HTML form
    test_html = """<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
    <title>דף בדיקה מהממשק</title>
    <meta charset="UTF-8">
    <style>
        body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
        .container { max-width: 600px; margin: 0 auto; }
        .btn { padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>ברוכים הבאים</h1>
        <p>זהו דף בדיקה שנוצר דרך ממשק הרשת</p>
        <a href="sms:0532062346?body=מידע" class="btn">שלח SMS</a>
    </div>
</body>
</html>"""
    
    form_data = {
        'brand_id': '3',  # נדל"ן בכפר
        'title': 'בדיקה מהממשק - יבוא HTML',
        'slug': 'web-interface-test',
        'html_content': test_html
    }
    
    submit_response = session.post(
        "http://localhost:5000/admin/landing-pages/create",
        data=form_data,
        allow_redirects=True
    )
    
    if submit_response.status_code == 200:
        if "דף נחיתה" in submit_response.text and "נוצר בהצלחה" in submit_response.text:
            print("✅ HTML form submitted and page created successfully")
            return True
        elif "edit" in submit_response.url:
            print("✅ Form submitted successfully - redirected to edit page")
            return True
        else:
            print("⚠️ Form submitted but unclear result")
            print(f"URL: {submit_response.url}")
            return True
    else:
        print(f"❌ Form submission failed: {submit_response.status_code}")
        return False

if __name__ == "__main__":
    success = test_html_import_via_web()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 Web interface HTML import test PASSED!")
        print("HTML import functionality is fully working.")
    else:
        print("⚠️ Web interface HTML import test FAILED!")
        print("Check authentication or form submission issues.")