#!/usr/bin/env python3
"""
Test HTML Import Functionality for Landing Pages
"""

import requests
import json
from urllib.parse import urljoin

# Test configuration
BASE_URL = "http://localhost:5000"
ADMIN_BASE = "/admin/landing-pages"

def test_html_import_route():
    """Test if the HTML import route works correctly"""
    print("🔍 Testing HTML import functionality...")
    
    # Test 1: Check if the import HTML page loads
    try:
        import_url = urljoin(BASE_URL, ADMIN_BASE + "/create?import_html=true")
        print(f"Testing URL: {import_url}")
        
        response = requests.get(import_url, allow_redirects=False)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 302:
            print(f"Redirected to: {response.headers.get('Location', 'Unknown')}")
            return False
        elif response.status_code == 200:
            content = response.text
            if "יבוא HTML יצירתי" in content:
                print("✅ HTML import page loaded successfully")
                return True
            else:
                print("❌ HTML import content not found in page")
                return False
        else:
            print(f"❌ Unexpected status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing route: {e}")
        return False

def test_html_form_submission():
    """Test HTML form submission"""
    print("\n🔍 Testing HTML form submission...")
    
    try:
        # Prepare test data
        test_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Test Landing Page</title>
        </head>
        <body>
            <h1>בדיקה</h1>
            <p>דף נחיתה לבדיקה</p>
        </body>
        </html>
        """
        
        form_data = {
            'brand_id': '1',  # Assuming brand ID 1 exists
            'title': 'דף בדיקה - יבוא HTML',
            'html_content': test_html,
            'slug': 'test-html-import'
        }
        
        submit_url = urljoin(BASE_URL, ADMIN_BASE + "/create")
        response = requests.post(submit_url, data=form_data, allow_redirects=False)
        
        print(f"Form submission status: {response.status_code}")
        
        if response.status_code == 302:
            redirect_location = response.headers.get('Location', '')
            print(f"Redirected to: {redirect_location}")
            
            if 'edit' in redirect_location:
                print("✅ Form submission successful - redirected to edit page")
                return True
            elif 'create' in redirect_location:
                print("⚠️ Redirected back to create page - possible validation error")
                return False
            else:
                print("❌ Unexpected redirect location")
                return False
        else:
            print(f"❌ Unexpected response: {response.status_code}")
            print(f"Response content: {response.text[:500]}...")
            return False
            
    except Exception as e:
        print(f"❌ Error testing form submission: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing HTML Import Functionality")
    print("=" * 50)
    
    # Run tests
    route_test = test_html_import_route()
    form_test = test_html_form_submission()
    
    print("\n" + "=" * 50)
    print("📊 Test Results:")
    print(f"Route Loading: {'✅ PASS' if route_test else '❌ FAIL'}")
    print(f"Form Submission: {'✅ PASS' if form_test else '❌ FAIL'}")
    
    if route_test and form_test:
        print("\n🎉 All tests passed! HTML import is working correctly.")
    else:
        print("\n⚠️ Some tests failed. HTML import needs fixing.")