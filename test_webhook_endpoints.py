"""
Script to check webhook endpoints and create a diagnostic page.
This will help identify if there are routing issues.
"""
import os
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)

# Basic HTML template for diagnostic page
DIAGNOSTIC_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Webhook Diagnostic</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        h1 { color: #333; }
        .endpoint { margin-bottom: 20px; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
        .endpoint h2 { margin-top: 0; }
        .status-ok { color: green; }
        .status-error { color: red; }
        .code { font-family: monospace; background-color: #f5f5f5; padding: 10px; border-radius: 4px; white-space: pre-wrap; }
    </style>
</head>
<body>
    <h1>Webhook Endpoint Diagnostic</h1>
    
    <div class="endpoint">
        <h2>Server Information</h2>
        <p>Application URL: {{ app_url }}</p>
        <p>Environment: {{ environment }}</p>
    </div>
    
    <div class="endpoint">
        <h2>Test Endpoints</h2>
        <ul>
            {% for endpoint in endpoints %}
            <li><a href="{{ endpoint.url }}" target="_blank">{{ endpoint.path }}</a></li>
            {% endfor %}
        </ul>
    </div>
    
    <div class="endpoint">
        <h2>Webhook Endpoints Configuration</h2>
        <div class="code">{{ routes }}</div>
    </div>
    
    <div class="endpoint">
        <h2>SMS4FREE Webhook Test</h2>
        <form method="post" action="/webhook-test">
            <p>
                <label for="webhook_path">Webhook Path:</label>
                <select name="webhook_path" id="webhook_path">
                    {% for path in webhook_paths %}
                    <option value="{{ path }}">{{ path }}</option>
                    {% endfor %}
                </select>
            </p>
            <p>
                <label for="sender">Sender:</label>
                <input type="text" name="sender" id="sender" value="0544995151" />
            </p>
            <p>
                <label for="message">Message:</label>
                <input type="text" name="message" id="message" value="בדיקת_webhook" />
            </p>
            <p>
                <input type="submit" value="Test Webhook" />
            </p>
        </form>
        {% if test_result %}
        <div class="{% if test_result.success %}status-ok{% else %}status-error{% endif %}">
            <h3>Test Result:</h3>
            <p>Status: {{ test_result.status }}</p>
            <p>Response Code: {{ test_result.code }}</p>
            <div class="code">{{ test_result.response }}</div>
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

# List of webhook paths to test
WEBHOOK_PATHS = [
    '/sms4free',
    '/sms',
    '/webhook/sms',
    '/webhook/sms4free',
    '/webhooks/sms4free/direct',
    '/api/sms4free/webhook'
]

@app.route('/')
def diagnostic():
    """Display diagnostic information about webhook endpoints"""
    # Get application URL
    app_url = os.environ.get('REPLIT_APP_URL', 'http://localhost:5000')
    
    # Create list of test endpoints
    endpoints = [
        {'path': path, 'url': f"{app_url}{path}"}
        for path in WEBHOOK_PATHS
    ]
    
    # Get list of routes from the main app
    routes = []
    try:
        import main
        for rule in main.app.url_map.iter_rules():
            routes.append(f"{rule.endpoint}: {', '.join(rule.methods)} {rule.rule}")
    except Exception as e:
        routes = [f"Error getting routes: {str(e)}"]
    
    return render_template_string(
        DIAGNOSTIC_HTML,
        app_url=app_url,
        environment="Production" if os.environ.get('REPLIT_APP_URL') else "Development",
        endpoints=endpoints,
        routes="\n".join(routes),
        webhook_paths=WEBHOOK_PATHS
    )

@app.route('/webhook-test', methods=['POST'])
def test_webhook():
    """Test a webhook endpoint"""
    import requests
    
    webhook_path = request.form.get('webhook_path', '/sms4free')
    sender = request.form.get('sender', '0544995151')
    message = request.form.get('message', 'בדיקת_webhook')
    
    app_url = os.environ.get('REPLIT_APP_URL', 'http://localhost:5000')
    test_url = f"{app_url}{webhook_path}"
    
    # Parameters for the webhook test
    test_params = {
        'sender': sender,
        'receiver': '0532062346',
        'msg': message
    }
    
    try:
        response = requests.post(
            test_url,
            data=test_params,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        test_result = {
            'success': response.status_code == 200,
            'status': 'Success' if response.status_code == 200 else 'Failed',
            'code': response.status_code,
            'response': response.text[:500]  # Limit response text
        }
    except Exception as e:
        test_result = {
            'success': False,
            'status': 'Error',
            'code': 'N/A',
            'response': str(e)
        }
    
    # Re-render the diagnostic page with the test result
    return render_template_string(
        DIAGNOSTIC_HTML,
        app_url=app_url,
        environment="Production" if os.environ.get('REPLIT_APP_URL') else "Development",
        endpoints=[{'path': path, 'url': f"{app_url}{path}"} for path in WEBHOOK_PATHS],
        routes=[],
        webhook_paths=WEBHOOK_PATHS,
        test_result=test_result
    )

if __name__ == '__main__':
    # Get port from environment or use 8080 (to avoid conflicts with main app)
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)