import logging
from flask import request, jsonify
from datetime import datetime

from app import db
from models import Setting
from services.integration_service import forward_event_to_webhook, receive_external_message, get_registered_webhooks
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)

def register_integration_routes(app):
    """
    Register routes for integration with external systems
    """
    
    @app.route('/api/integration/webhooks', methods=['GET'])
    def get_webhooks():
        """
        Get all registered webhooks
        """
        try:
            webhooks = get_registered_webhooks()
            
            # Mask sensitive auth tokens
            for webhook_id, config in webhooks.items():
                if 'auth_token' in config:
                    token = config['auth_token']
                    if token:
                        # Mask all but first and last 4 chars if long enough
                        if len(token) > 8:
                            config['auth_token'] = token[:4] + '*' * (len(token) - 8) + token[-4:]
                        else:
                            config['auth_token'] = '****'
            
            return jsonify({
                'status': 'success',
                'webhooks': webhooks
            })
        except Exception as e:
            logger.error(f"Error getting webhooks: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/webhooks', methods=['POST'])
    def update_webhook():
        """
        Add or update a webhook configuration
        """
        try:
            data = request.json
            
            if not data or not isinstance(data, dict):
                return jsonify({'status': 'error', 'message': 'Invalid webhook configuration'}), 400
                
            webhook_id = data.get('id')
            if not webhook_id:
                return jsonify({'status': 'error', 'message': 'Webhook ID is required'}), 400
                
            # Get current webhooks
            webhooks = get_registered_webhooks()
            
            # Update or add the webhook
            webhooks[webhook_id] = {
                'name': data.get('name', f'Webhook {webhook_id}'),
                'url': data.get('url'),
                'enabled': data.get('enabled', True),
                'events': data.get('events', []),
                'auth_type': data.get('auth_type'),
                'filter_rules': data.get('filter_rules', {})
            }
            
            # Add auth details if provided
            if data.get('auth_type') == 'bearer' and 'auth_token' in data:
                webhooks[webhook_id]['auth_token'] = data['auth_token']
            elif data.get('auth_type') == 'api_key':
                if 'auth_token' in data:
                    webhooks[webhook_id]['auth_token'] = data['auth_token']
                if 'auth_param_name' in data:
                    webhooks[webhook_id]['auth_param_name'] = data['auth_param_name']
                if 'auth_location' in data:
                    webhooks[webhook_id]['auth_location'] = data['auth_location']
            
            # Save to database
            webhook_setting = Setting.query.filter_by(key='sms_webhooks').first()
            if not webhook_setting:
                webhook_setting = Setting(key='sms_webhooks', value='{}', description='External webhook configurations')
                db.session.add(webhook_setting)
                
            import json
            webhook_setting.value = json.dumps(webhooks)
            db.session.commit()
            
            log_sms_event('webhook_updated', {'webhook_id': webhook_id})
            
            return jsonify({
                'status': 'success',
                'message': 'Webhook updated successfully',
                'webhook_id': webhook_id
            })
        except Exception as e:
            logger.error(f"Error updating webhook: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/webhooks/<webhook_id>', methods=['DELETE'])
    def delete_webhook(webhook_id):
        """
        Delete a webhook configuration
        """
        try:
            # Get current webhooks
            webhooks = get_registered_webhooks()
            
            if webhook_id not in webhooks:
                return jsonify({'status': 'error', 'message': 'Webhook not found'}), 404
                
            # Remove the webhook
            del webhooks[webhook_id]
            
            # Save to database
            webhook_setting = Setting.query.filter_by(key='sms_webhooks').first()
            if webhook_setting:
                import json
                webhook_setting.value = json.dumps(webhooks)
                db.session.commit()
            
            log_sms_event('webhook_deleted', {'webhook_id': webhook_id})
            
            return jsonify({
                'status': 'success',
                'message': 'Webhook deleted successfully'
            })
        except Exception as e:
            logger.error(f"Error deleting webhook: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/external/send', methods=['POST'])
    def external_send_message():
        """
        API endpoint for external systems to send SMS messages through our system
        """
        try:
            data = request.json
            
            required_fields = ['to', 'message']
            for field in required_fields:
                if field not in data:
                    return jsonify({'status': 'error', 'message': f'Missing required field: {field}'}), 400
            
            # Import here to avoid circular imports
            from routes import send_sms_api
            
            # Create a mock form request
            class MockForm:
                def __init__(self, data):
                    self.data = data
                
                def get(self, key, default=None):
                    return self.data.get(key, default)
                    
            # Prepare form data expected by send_sms_api
            form_data = {
                'phone_number': data.get('to'),
                'message': data.get('message'),
                'thread_id': data.get('thread_id'),
                'template_id': data.get('template_id')
            }
            
            # Add template variables if provided
            if 'template_vars' in data and isinstance(data['template_vars'], dict):
                for var_name, var_value in data['template_vars'].items():
                    form_data[f'var_{var_name}'] = var_value
            
            # Override request.form with our mock
            original_form = getattr(request, 'form', None)
            setattr(request, 'form', MockForm(form_data))
            
            try:
                # Call the SMS sending function
                result = send_sms_api()
                return result
            finally:
                # Restore original request.form
                if original_form is not None:
                    setattr(request, 'form', original_form)
                
        except Exception as e:
            logger.error(f"Error processing external send request: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/external/receive', methods=['POST'])
    def external_receive_message():
        """
        API endpoint for external systems to inject messages as if they were received via SMS
        """
        try:
            data = request.json
            
            # Process the external message
            result = receive_external_message(data)
            
            if result.get('success'):
                return jsonify(result), 200
            else:
                return jsonify(result), 400
                
        except Exception as e:
            logger.error(f"Error processing external receive request: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/n8n/setup', methods=['POST'])
    def setup_n8n_integration():
        """
        Quick setup for N8N integration
        """
        try:
            data = request.json
            
            if not data or 'webhook_url' not in data:
                return jsonify({'status': 'error', 'message': 'Missing webhook URL'}), 400
                
            # Get current webhooks
            webhooks = get_registered_webhooks()
            
            # Create or update N8N webhook
            webhooks['n8n_integration'] = {
                'name': 'N8N Workflow Integration',
                'url': data['webhook_url'],
                'enabled': True,
                'events': data.get('events', ['message_received', 'message_sent', 'message_analyzed']),
                'auth_type': data.get('auth_type'),
                'filter_rules': data.get('filter_rules', {})
            }
            
            # Add auth if provided
            if data.get('auth_type') == 'bearer' and 'auth_token' in data:
                webhooks['n8n_integration']['auth_token'] = data['auth_token']
            elif data.get('auth_type') == 'api_key' and 'auth_token' in data:
                webhooks['n8n_integration']['auth_type'] = 'api_key'
                webhooks['n8n_integration']['auth_token'] = data['auth_token']
                webhooks['n8n_integration']['auth_param_name'] = data.get('auth_param_name', 'api_key')
                webhooks['n8n_integration']['auth_location'] = data.get('auth_location', 'header')
            
            # Save to database
            webhook_setting = Setting.query.filter_by(key='sms_webhooks').first()
            if not webhook_setting:
                webhook_setting = Setting(key='sms_webhooks', value='{}', description='External webhook configurations')
                db.session.add(webhook_setting)
                
            import json
            webhook_setting.value = json.dumps(webhooks)
            db.session.commit()
            
            log_sms_event('n8n_integration_setup', {
                'webhook_url': data['webhook_url'][:20] + '...' if len(data['webhook_url']) > 20 else data['webhook_url']
            })
            
            return jsonify({
                'status': 'success',
                'message': 'N8N integration set up successfully',
                'webhook_id': 'n8n_integration',
                'integration_endpoints': {
                    'send_sms': f"{request.host_url.rstrip('/')}/api/integration/external/send",
                    'receive_sms': f"{request.host_url.rstrip('/')}/api/integration/external/receive"
                }
            })
        except Exception as e:
            logger.error(f"Error setting up N8N integration: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
            
    # Test route to check webhook forwarding
    @app.route('/api/integration/test', methods=['POST'])
    def test_webhook_forwarding():
        """
        Test webhook forwarding
        """
        try:
            data = request.json or {}
            event_type = data.get('event_type', 'test_event')
            
            # Forward a test event
            result = forward_event_to_webhook(event_type, {
                'test': True,
                'timestamp': datetime.utcnow().isoformat(),
                'message': data.get('message', 'This is a test message'),
                'custom_data': data.get('custom_data', {})
            })
            
            return jsonify({
                'status': 'success',
                'message': 'Test webhook forwarding completed',
                'result': result
            })
        except Exception as e:
            logger.error(f"Error testing webhook forwarding: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500