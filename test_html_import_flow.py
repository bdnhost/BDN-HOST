#!/usr/bin/env python3
"""
Test HTML Import Flow - Debug Authentication and Template Issues
"""

import requests

def test_html_import_flow():
    """Test the complete HTML import flow with authentication"""
    print("🔍 Testing HTML Import Flow")
    print("=" * 50)
    
    session = requests.Session()
    base_url = "http://localhost:5000"
    
    # Step 1: Test direct access (should redirect to login)
    print("1. Testing direct access to import page...")
    import_url = f"{base_url}/admin/landing-pages/create?import_html=true"
    response = session.get(import_url, allow_redirects=False)
    print(f"   Status: {response.status_code}")
    if response.status_code == 302:
        redirect_to = response.headers.get('Location', '')
        print(f"   Redirects to: {redirect_to}")
        if '/login' in redirect_to:
            print("   ✅ Correctly redirects to login (authentication required)")
        else:
            print("   ❌ Unexpected redirect")
    else:
        print("   ❌ Expected redirect to login")
    
    # Step 2: Test if regular create page works
    print("\n2. Testing regular create page...")
    regular_url = f"{base_url}/admin/landing-pages/create"
    response = session.get(regular_url, allow_redirects=False)
    print(f"   Status: {response.status_code}")
    if response.status_code == 302:
        redirect_to = response.headers.get('Location', '')
        print(f"   Redirects to: {redirect_to}")
        if '/login' in redirect_to:
            print("   ✅ Regular create page also requires login")
        else:
            print("   ❌ Unexpected redirect")
    else:
        print("   ❌ Expected redirect to login")
    
    # Step 3: Try to access with authentication simulation
    print("\n3. Testing route parameter detection...")
    
    try:
        # Import Flask to test parameter parsing
        from flask import Flask
        from werkzeug.test import Client
        from werkzeug.wrappers import Response
        
        # Create minimal app for testing
        app = Flask(__name__)
        
        @app.route('/test-params')
        def test_params():
            from flask import request
            import_html = request.args.get('import_html')
            return f"import_html parameter: '{import_html}', equals 'true': {import_html == 'true'}"
        
        # Test parameter parsing
        client = Client(app, Response)
        response = client.get('/test-params?import_html=true')
        result = response[1].decode('utf-8')
        print(f"   Parameter test result: {result}")
        
        if "'true', equals 'true': True" in result:
            print("   ✅ Parameter parsing works correctly")
        else:
            print("   ❌ Parameter parsing issue detected")
            
    except Exception as e:
        print(f"   ❌ Error testing parameters: {e}")
    
    print("\n" + "=" * 50)
    print("📊 Diagnosis:")
    print("- Routes are working (redirect to login as expected)")
    print("- Parameter parsing should work correctly")
    print("- Issue likely: Need to login first to see the HTML import page")
    print("\nTo test properly:")
    print("1. Login to the system first")
    print("2. Then navigate to /admin/landing-pages")
    print("3. Click 'יבוא HTML יצירתי' button")
    print("4. Should show the HTML import form")

if __name__ == "__main__":
    test_html_import_flow()