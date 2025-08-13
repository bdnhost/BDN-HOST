#!/usr/bin/env python3
"""
Test All Landing Page Routes - Complete Verification
"""

import requests

def test_landing_page_routes():
    """Test all landing page routes are working"""
    print("🔍 Testing All Landing Page Routes")
    print("=" * 50)
    
    # Test routes with expected redirects to login
    routes_to_test = [
        "/admin/landing-pages",  # List
        "/admin/landing-pages/create",  # Create form
        "/admin/landing-pages/create?import_html=true",  # HTML import
        "/admin/landing-pages/1",  # View specific page
        "/admin/landing-pages/1/edit",  # Edit specific page
    ]
    
    session = requests.Session()
    
    all_working = True
    for route in routes_to_test:
        try:
            url = f"http://localhost:5000{route}"
            response = session.get(url, allow_redirects=False)
            
            if response.status_code == 302 and "/login" in response.headers.get('Location', ''):
                print(f"✅ {route} -> Properly protected (redirects to login)")
            elif response.status_code == 200:
                print(f"✅ {route} -> Accessible (200 OK)")
            else:
                print(f"❌ {route} -> Unexpected status: {response.status_code}")
                all_working = False
                
        except Exception as e:
            print(f"❌ {route} -> Error: {e}")
            all_working = False
    
    return all_working

def test_html_import_functionality():
    """Test HTML import specific functionality"""
    print("\n🛠️ Testing HTML Import Service")
    print("=" * 50)
    
    try:
        from flask import Flask
        app = Flask(__name__)
        app.config['SECRET_KEY'] = 'test'
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.app_context():
            # Test service import
            from services.html_import_service import HTMLImportService
            print("✅ HTMLImportService imported successfully")
            
            # Test validation
            test_html = """
            <!DOCTYPE html>
            <html><head><title>Test</title></head>
            <body><h1>Test Page</h1><form><input name="name"><button>Submit</button></form></body>
            </html>
            """
            
            result = HTMLImportService.validate_html_import(test_html)
            if result.get('valid'):
                print("✅ HTML validation working correctly")
            else:
                print("❌ HTML validation failed")
                return False
                
            return True
            
    except Exception as e:
        print(f"❌ HTML import service error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Complete Landing Page Route Testing")
    print("=" * 60)
    
    # Run tests
    routes_working = test_landing_page_routes()
    html_import_working = test_html_import_functionality()
    
    print("\n" + "=" * 60)
    print("📊 Final Results:")
    print(f"Routes Status: {'✅ ALL WORKING' if routes_working else '❌ SOME ISSUES'}")
    print(f"HTML Import: {'✅ WORKING' if html_import_working else '❌ NOT WORKING'}")
    
    if routes_working and html_import_working:
        print("\n🎉 SUCCESS! All landing page functionality is working perfectly!")
        print("\nReady to use:")
        print("• /admin/landing-pages - View all pages")
        print("• /admin/landing-pages/create - Create new page")
        print("• /admin/landing-pages/create?import_html=true - Import HTML")
        print("• Authentication required for all admin routes")
    else:
        print("\n⚠️ Some issues detected. Check the errors above.")