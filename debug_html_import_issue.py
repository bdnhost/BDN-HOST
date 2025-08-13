#!/usr/bin/env python3
"""
Debug HTML Import Issue - Test Route Functionality Directly
"""

from flask import Flask, request
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.getcwd())

def test_create_landing_page_route():
    """Test the create_landing_page route directly"""
    print("🔧 Testing create_landing_page Route Logic")
    print("=" * 50)
    
    # Create test Flask app
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'test'
    
    # Test the route logic
    with app.test_request_context('/admin/landing-pages/create?import_html=true'):
        # Simulate the logic from our route
        import_html_param = request.args.get('import_html')
        print(f"import_html parameter: '{import_html_param}'")
        print(f"Equals 'true': {import_html_param == 'true'}")
        
        if request.args.get('import_html') == 'true':
            print("✅ Should render create_html.html template")
            template_to_use = 'create_html.html'
        else:
            print("❌ Will render regular create.html template")
            template_to_use = 'create.html'
        
        print(f"Template decision: {template_to_use}")

def test_url_generation():
    """Test URL generation from templates"""
    print("\n🔗 Testing URL Generation")
    print("=" * 50)
    
    app = Flask(__name__)
    
    # Register a test blueprint with the same structure
    from flask import Blueprint, url_for
    
    test_bp = Blueprint('landing_pages_admin', __name__)
    
    @test_bp.route('/landing-pages/create', methods=['GET', 'POST'])
    def create_landing_page():
        return "test"
    
    app.register_blueprint(test_bp, url_prefix='/admin')
    
    with app.test_request_context():
        # Test URL generation like in the template
        regular_url = url_for('landing_pages_admin.create_landing_page')
        import_url = url_for('landing_pages_admin.create_landing_page', import_html='true')
        
        print(f"Regular URL: {regular_url}")
        print(f"Import HTML URL: {import_url}")
        
        if 'import_html=true' in import_url:
            print("✅ URL generation includes parameter correctly")
        else:
            print("❌ URL generation missing parameter")

def test_template_existence():
    """Check if templates exist"""
    print("\n📁 Testing Template Files")
    print("=" * 50)
    
    templates = [
        'templates/landing_pages/create.html',
        'templates/landing_pages/create_html.html',
        'templates/landing_pages/list.html'
    ]
    
    for template in templates:
        if os.path.exists(template):
            print(f"✅ {template} - EXISTS")
        else:
            print(f"❌ {template} - MISSING")

def suggest_debugging_steps():
    """Suggest debugging steps for the user"""
    print("\n🔍 Debugging Steps for User")
    print("=" * 50)
    print("To test the HTML import functionality:")
    print("1. Open browser and go to the application")
    print("2. Login with your credentials")
    print("3. Navigate to /admin/landing-pages")
    print("4. Click the 'יבוא HTML יצירתי' button")
    print("5. Check if you see the HTML import form OR the regular form")
    print()
    print("Expected behavior:")
    print("- Should show HTML import form with textarea for HTML content")
    print("- Should have title 'יצירת דף נחיתה יצירתי - יבוא HTML'")
    print("- Should have different fields than regular create form")
    print()
    print("If you still see the regular form:")
    print("- The issue might be browser caching")
    print("- Try hard refresh (Ctrl+F5)")
    print("- Check browser developer tools for errors")

if __name__ == "__main__":
    test_create_landing_page_route()
    test_url_generation()
    test_template_existence()
    suggest_debugging_steps()