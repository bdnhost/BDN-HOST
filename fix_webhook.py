#!/usr/bin/env python
"""
Fix the integration_routes.py file to handle SMS4FREE webhook correctly
"""

import os
import sys
import re

def fix_integration_routes():
    """Fix the integration_routes.py file"""
    # Path to integration_routes.py
    filepath = "integration_routes.py"
    
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found.")
        return False
        
    # Read the file content
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if we need to add the webhook route
    if '/api/sms4free/incoming' not in content:
        print("Adding SMS4FREE webhook endpoint...")
        
        # Find the position to insert our new route
        # Look for existing imports first
        import_section = re.search(r"import.*?\n\n", content, re.DOTALL)
        
        if not import_section:
            print("Could not find import section in file.")
            return False
            
        # Add our new route after the register_integration_routes function
        register_pattern = r"def register_integration_routes\(app\):\s*"""""
        register_match = re.search(register_pattern, content)
        
        if not register_match:
            print("Could not find register_integration_routes function.")
            return False
            
        # Insert our new route definition
        route_definition = """
    # Special route just for SMS4FREE
    @app.route('/api/sms4free/incoming', methods=['POST', 'GET'])
    def sms4free_webhook():
        """Direct webhook endpoint optimized for SMS4FREE"""
        try:
            # For debugging - log all request info
            logger.info(f"SMS4FREE Webhook received - method: {request.method}, content-type: {request.content_type}, IP: {request.remote_addr}")
            
            # Handle GET requests (for webhook verification)
            if request.method == 'GET':
                logger.info("SMS4FREE webhook verification - GET request received")
                return jsonify({
                    'status': 'success',
                    'message': 'SMS4FREE webhook endpoint is active',
                    'timestamp': datetime.now().isoformat()
                })
            
            # Get data in whatever format it's sent
            if request.is_json:
                data = request.json
                logger.info(f"SMS4FREE Webhook - JSON data: {data}")
            elif request.form:
                data = request.form.to_dict()
                logger.info(f"SMS4FREE Webhook - Form data: {data}")
            else:
                try:
                    raw_data = request.get_data(as_text=True)
                    logger.info(f"SMS4FREE Webhook - Raw data: {raw_data[:500]}...")
                    # Try to parse as JSON
                    data = json.loads(raw_data)
                except Exception as e:
                    logger.warning(f"SMS4FREE Webhook - Could not parse data: {str(e)}")
                    # Fallback to handling as raw data
                    data = {'raw_data': raw_data}
            
            # Extract SMS data fields (prioritize SMS4FREE format)
            phone_number = data.get('sender', '') or data.get('from', '')
            message_content = data.get('msg', '') or data.get('message', '') or data.get('text', '')
            
            # Make sure we have the required fields
            if not phone_number or not message_content:
                logger.error(f"SMS4FREE Webhook - Missing required fields: phone_number={phone_number}, message={message_content}")
                return jsonify({
                    'status': 'error', 
                    'message': 'Missing required parameters: sender/from and msg/message',
                    'received': data
                }), 400
                
            logger.info(f"SMS4FREE Webhook - Processing message from {phone_number}: {message_content[:100]}...")
            
            # Import here to avoid circular imports
            from services.integration_service import receive_external_message
            
            # Process the message
            result = receive_external_message(
                phone_number=phone_number,
                message_content=message_content,
                source="sms4free_webhook",
                metadata={
                    'webhook_timestamp': datetime.now().isoformat(),
                    'raw_data': str(data)
                }
            )
            
            logger.info(f"SMS4FREE Webhook - Processing result: {result}")
            
            # Send notification about the new message
            try:
                from services.notification_service import notify_system_event
                notify_system_event(f"התקבלה הודעה חדשה מ{phone_number}")
            except Exception as e:
                logger.warning(f"Failed to send notification: {str(e)}")
                
            return jsonify(result), 200 if result.get('success') else 400
            
        except Exception as e:
            logger.error(f"SMS4FREE Webhook - Error: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500
        """
        
        # Find a good position to insert our new route - right after the routes imports
        from_imports_pattern = r"(from .+? import .+?\n)\n"
        imports_matches = re.finditer(from_imports_pattern, content)
        last_match = None
        
        for match in imports_matches:
            last_match = match
            
        if last_match:
            insert_position = last_match.end()
            new_content = content[:insert_position] + route_definition + content[insert_position:]
            
            # Write the updated content back to the file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
                
            print("Successfully added SMS4FREE webhook endpoint!")
            return True
        else:
            print("Could not find a suitable position to insert the webhook endpoint.")
            return False
    else:
        print("SMS4FREE webhook endpoint already exists in the file.")
        return True

if __name__ == "__main__":
    fix_integration_routes()
