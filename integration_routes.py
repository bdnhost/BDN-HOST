import logging
import functools
import json
import time
from flask import request, jsonify
from datetime import datetime

from app import db
from models import Setting, Template, APIKey
from services.integration_service import forward_event_to_webhook, receive_external_message, get_registered_webhooks
from services.log_service import log_sms_event
from services.api_key_service import validate_api_key
from services.spreadsheet_integration import process_spreadsheet_message

logger = logging.getLogger(__name__)

def require_api_key(permission=None):
    """
    Decorator to require API key authentication for routes
    
    Args:
        permission (str, optional): Required permission (e.g., 'send_sms')
    """
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            # Get API key from header
            api_key = request.headers.get('X-API-Key')
            if not api_key:
                # Try to get it from query parameters
                api_key = request.args.get('api_key')
            
            if not api_key:
                logger.warning('API request denied: No API key provided')
                return jsonify({
                    'status': 'error',
                    'message': 'API key required'
                }), 401
            
            # Validate the API key
            api_key_obj = validate_api_key(api_key)
            if not api_key_obj:
                logger.warning(f'API request denied: Invalid API key: {api_key[:8]}...')
                return jsonify({
                    'status': 'error',
                    'message': 'Invalid API key'
                }), 401
            
            # Check permission if required
            if permission:
                permissions = api_key_obj.permissions
                if not permissions or permission not in permissions:
                    logger.warning(f'API request denied: Insufficient permissions for {permission}')
                    return jsonify({
                        'status': 'error',
                        'message': f'API key does not have {permission} permission'
                    }), 403
            
            # Store the validated API key for use in route handler
            request.api_key = api_key_obj
            return f(*args, **kwargs)
            
        return decorated_function
    return decorator


def register_integration_routes(app):
    """
    Register routes for integration with external systems
    """
    
    @app.route('/api/sms/incoming', methods=['POST', 'GET'])
    @app.route('/api/sms4free/webhook', methods=['POST', 'GET'])
    @app.route('/webhook/sms4free', methods=['POST', 'GET'])
    def direct_webhook():
        """
        Direct webhook endpoint for SMS with minimal processing
        This endpoint is designed to be accessible via the direct Replit URL
        """
        try:
            # Handle GET requests for webhook verification
            if request.method == 'GET':
                logger.info(f"DIRECT SMS WEBHOOK VERIFICATION - Method: {request.method}, Source IP: {request.remote_addr}")
                # Return a simple success message for verification
                return jsonify({
                    'status': 'success',
                    'message': 'SMS webhook endpoint is valid and accessible',
                    'timestamp': datetime.utcnow().isoformat()
                })
                
            # Log detailed information about the incoming request
            logger.info(f"DIRECT SMS WEBHOOK RECEIVED - Method: {request.method}, Content-Type: {request.content_type}, Source IP: {request.remote_addr}")
            logger.info(f"DIRECT SMS WEBHOOK HEADERS: {dict(request.headers)}")
            
            # Get raw data for inspection
            raw_data = request.get_data(as_text=True)
            logger.info(f"DIRECT SMS WEBHOOK RAW DATA: {raw_data[:500]}")
            
            # Parse the webhook data
            if request.is_json:
                webhook_data = request.json
                logger.info(f"DIRECT SMS WEBHOOK: Parsed as JSON: {webhook_data}")
            else:
                # Try to handle form data
                if request.form:
                    webhook_data = request.form.to_dict()
                    logger.info(f"DIRECT SMS WEBHOOK: Parsed as form data: {webhook_data}")
                else:
                    # Try parsing as JSON
                    webhook_data = raw_data
                    if webhook_data:
                        try:
                            webhook_data = json.loads(webhook_data)
                            logger.info(f"DIRECT SMS WEBHOOK: Parsed raw data as JSON: {webhook_data}")
                        except json.JSONDecodeError as e:
                            # Parse as query string if it contains '='
                            if '=' in webhook_data:
                                try:
                                    from urllib.parse import parse_qs
                                    params = parse_qs(webhook_data)
                                    webhook_data = {k: v[0] if len(v)==1 else v for k, v in params.items()}
                                    logger.info(f"DIRECT SMS WEBHOOK: Parsed as query string: {webhook_data}")
                                except Exception as qe:
                                    logger.warning(f"DIRECT SMS WEBHOOK: Failed to parse as query string: {str(qe)}")
                                    webhook_data = {'message': webhook_data, 'from': 'unknown'}
                            else:
                                webhook_data = {'message': webhook_data, 'from': 'unknown'}
                                logger.warning(f"DIRECT SMS WEBHOOK: Using fallback parsing: {webhook_data}")
            
            # Parse into the expected format
            from services.sms_service import parse_incoming_sms
            
            # Try to extract SMS data from various webhook formats
            sms_data = parse_incoming_sms(webhook_data)
            if not sms_data:
                # If no data could be parsed, look for more SMS4FREE-specific formats
                if 'text' in webhook_data and 'from' in webhook_data:
                    # Standard SMS4FREE format
                    sms_data = {
                        'from': webhook_data['from'],
                        'message': webhook_data['text']
                    }
                elif 'text' in webhook_data and 'phoneNumber' in webhook_data:
                    # Alternate format sometimes used
                    sms_data = {
                        'from': webhook_data['phoneNumber'],
                        'message': webhook_data['text']
                    }
                elif 'message' in webhook_data and 'sender' in webhook_data:
                    # Another common format
                    sms_data = {
                        'from': webhook_data['sender'],
                        'message': webhook_data['message']
                    }
                else:
                    # Fallback if we can't identify the format
                    logger.warning(f"DIRECT SMS WEBHOOK: Could not parse data format: {webhook_data}")
                    return jsonify({
                        'status': 'error',
                        'message': 'Could not parse SMS data from incoming webhook',
                        'received_data': webhook_data
                    }), 400
            
            # Add instrumentation log for performance monitoring
            start_time = time.time()
            
            # Process the message without requiring API key auth
            try:
                # Forward to the service layer directly
                # Ensure all required parameters are available with proper fallbacks
                # First try SMS4FREE parameters (sender, msg)
                phone_number = sms_data.get('sender', '')
                message_content = sms_data.get('msg', '')
                
                # If not found, try alternative parameter names
                if not phone_number:
                    phone_number = sms_data.get('from', '')
                    
                if not message_content:
                    message_content = sms_data.get('message', '')
                    
                # Log exact parameters received
                logger.info(f"SMS parameters received: sender={phone_number}, message content={message_content[:30]}...")
                
                # Set optional parameters with defaults
                source = sms_data.get('source', 'sms4free_webhook')
                metadata = sms_data.get('metadata', {})
                
                # Add additional info to metadata
                if isinstance(metadata, dict):
                    metadata['webhook_timestamp'] = datetime.now().isoformat()
                    metadata['raw_data'] = str(sms_data)
                else:
                    metadata = {
                        'webhook_timestamp': datetime.now().isoformat(),
                        'raw_data': str(sms_data)
                    }
                
                # Log all parameters for debugging
                logger.debug(f"Final parameters: phone_number={phone_number}, message_content={message_content[:30]}..., source={source}, metadata keys={list(metadata.keys()) if isinstance(metadata, dict) else 'not a dict'}")
                
                logger.info(f"Processing message from {phone_number} with content: {message_content[:100]}...")
                
                # Make sure we have all required parameters
                if not phone_number or not message_content:
                    logger.error(f"Missing required parameters: phone_number={phone_number}, message_content={message_content}")
                    return jsonify({
                        'status': 'error',
                        'message': 'Missing required parameters: sender/phone_number and/or msg/message_content',
                        'received_data': webhook_data
                    }), 400
                
                # Call the service with all required parameters
                result = receive_external_message(
                    phone_number=phone_number,
                    message_content=message_content,
                    source=source,
                    metadata=metadata
                )
                
                # Record processing time
                processing_time = time.time() - start_time
                logger.info(f"SMS webhook processing completed in {processing_time:.3f} seconds")
                
                # Notify system about the new message - done in a non-blocking way
                try:
                    from services.notification_service import notify_system_event
                    notify_system_event(f"התקבלה הודעה חדשה מ{sms_data.get('from', 'מספר לא ידוע')}")
                except Exception as notify_error:
                    # Just log the error but continue - notifications are not critical
                    logger.warning(f"Failed to send notification for new message: {str(notify_error)}")
                
                return jsonify(result), 200 if result.get('success') else 400
            except Exception as e:
                logger.error(f"Error processing direct webhook SMS: {str(e)}", exc_info=True)
                return jsonify({'status': 'error', 'message': str(e)}), 500
            
        except Exception as e:
            logger.error(f"Error in direct webhook: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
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
    @require_api_key(permission='send_sms')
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
            from services.sms_service import send_sms
            
            # Extract data for sending SMS
            to_number = data.get('to')
            message = data.get('message')
            thread_id = data.get('thread_id')
            template_id = data.get('template_id')
            
            # Template variables handling
            template_vars = {}
            if 'template_vars' in data and isinstance(data['template_vars'], dict):
                template_vars = data['template_vars']
                
            # If template ID is provided, use the template system
            if template_id:
                from services.template_service import render_template
                from models import Template
                
                template = Template.query.get(template_id)
                if not template:
                    return jsonify({'status': 'error', 'message': f'Template ID {template_id} not found'}), 404
                    
                # Render the template with variables
                message = render_template(template.content, template_vars)
            
            # Send the SMS
            result = send_sms(to_number, message, thread_id=thread_id)
            
            if result.get('status') == 'success':
                return jsonify({
                    'status': 'success',
                    'message': 'SMS sent successfully',
                    'message_id': result.get('message_id')
                })
            else:
                return jsonify({
                    'status': 'error',
                    'message': result.get('message', 'Failed to send SMS')
                }), 400
                
        except Exception as e:
            logger.error(f"Error processing external send request: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/external/receive', methods=['POST'])
    @require_api_key(permission='receive_sms')
    def external_receive_message():
        """
        API endpoint for external systems to inject messages as if they were received via SMS
        """
        try:
            data = request.json
            
            # Process the external message
            phone_number = data.get('from') or data.get('phone_number')
            message_content = data.get('message') or data.get('text') or data.get('content')
            source = data.get('source')
            metadata = data.get('metadata')
            
            if not phone_number or not message_content:
                return jsonify({
                    'status': 'error',
                    'message': 'Missing required fields: phone_number and message'
                }), 400
                
            result = receive_external_message(phone_number, message_content, source, metadata)
            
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
                'filter_rules': data.get('filter_rules', {}),
                'ticket_format': data.get('ticket_format', 'SMS-{number}'),  # Default format for ticket IDs
                'ticket_counter_start': data.get('ticket_counter_start', 1000)  # Starting counter for ticket IDs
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
            
            # Also save the ticket format settings separately
            ticket_format_setting = Setting.query.filter_by(key='n8n_ticket_format').first()
            if not ticket_format_setting:
                ticket_format_setting = Setting(key='n8n_ticket_format', value=webhooks['n8n_integration'].get('ticket_format'), 
                                           description='Format for N8N ticket IDs')
                db.session.add(ticket_format_setting)
            else:
                ticket_format_setting.value = webhooks['n8n_integration'].get('ticket_format')
            
            ticket_counter_setting = Setting.query.filter_by(key='n8n_ticket_counter').first()
            if not ticket_counter_setting:
                ticket_counter_setting = Setting(key='n8n_ticket_counter', value=str(webhooks['n8n_integration'].get('ticket_counter_start')), 
                                            description='Counter for N8N ticket IDs')
                db.session.add(ticket_counter_setting)
                
            webhook_setting.value = json.dumps(webhooks)
            db.session.commit()
            
            log_sms_event('n8n_integration_setup', {
                'webhook_url': data['webhook_url'][:20] + '...' if len(data['webhook_url']) > 20 else data['webhook_url'],
                'ticket_format': webhooks['n8n_integration'].get('ticket_format')
            })
            
            return jsonify({
                'status': 'success',
                'message': 'N8N integration set up successfully',
                'webhook_id': 'n8n_integration',
                'integration_endpoints': {
                    'send_sms': f"{request.host_url.rstrip('/')}/api/integration/external/send",
                    'receive_sms': f"{request.host_url.rstrip('/')}/api/integration/external/receive",
                    'templates': f"{request.host_url.rstrip('/')}/api/integration/templates"
                },
                'ticket_settings': {
                    'format': webhooks['n8n_integration'].get('ticket_format'),
                    'counter_start': webhooks['n8n_integration'].get('ticket_counter_start')
                }
            })
        except Exception as e:
            logger.error(f"Error setting up N8N integration: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
            
    @app.route('/api/integration/ticket', methods=['GET', 'POST'])
    def manage_ticket_settings():
        """
        API endpoint to get or update ticket ID settings
        """
        try:
            # For POST requests - update settings
            if request.method == 'POST':
                data = request.json
                if not data:
                    return jsonify({'status': 'error', 'message': 'Missing data'}), 400
                    
                # Update ticket format if provided
                if 'format' in data:
                    ticket_format_setting = Setting.query.filter_by(key='n8n_ticket_format').first()
                    if not ticket_format_setting:
                        ticket_format_setting = Setting(key='n8n_ticket_format', value=data['format'], 
                                              description='Format for N8N ticket IDs')
                        db.session.add(ticket_format_setting)
                    else:
                        ticket_format_setting.value = data['format']
                
                # Update counter if provided
                if 'counter' in data:
                    try:
                        counter_value = int(data['counter'])
                        ticket_counter_setting = Setting.query.filter_by(key='n8n_ticket_counter').first()
                        if not ticket_counter_setting:
                            ticket_counter_setting = Setting(key='n8n_ticket_counter', value=str(counter_value), 
                                                description='Counter for N8N ticket IDs')
                            db.session.add(ticket_counter_setting)
                        else:
                            ticket_counter_setting.value = str(counter_value)
                    except ValueError:
                        return jsonify({'status': 'error', 'message': 'Counter must be an integer'}), 400
                
                db.session.commit()
                
                log_sms_event('ticket_settings_updated', {
                    'format': data.get('format'),
                    'counter': data.get('counter')
                })
                
                return jsonify({
                    'status': 'success',
                    'message': 'Ticket settings updated successfully'
                })
            
            # For GET requests - return current settings
            ticket_format_setting = Setting.query.filter_by(key='n8n_ticket_format').first()
            ticket_counter_setting = Setting.query.filter_by(key='n8n_ticket_counter').first()
            
            ticket_format = ticket_format_setting.value if ticket_format_setting else 'SMS-{number}'
            
            try:
                ticket_counter = int(ticket_counter_setting.value) if ticket_counter_setting else 1000
            except (ValueError, TypeError):
                ticket_counter = 1000
            
            return jsonify({
                'status': 'success',
                'ticket_settings': {
                    'format': ticket_format,
                    'counter': ticket_counter,
                    'example': ticket_format.replace('{number}', str(ticket_counter))
                }
            })
            
        except Exception as e:
            logger.error(f"Error managing ticket settings: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
            
    @app.route('/api/integration/templates', methods=['GET'])
    def get_templates():
        """
        API endpoint to expose all templates for external systems like N8N with enhanced business category support
        """
        try:
            # Get query parameters
            business_category = request.args.get('business_category')
            template_type = request.args.get('type')
            
            # Start with base query
            query = Template.query.filter_by(is_active=True)
            
            # Add filters if specified
            if business_category:
                # Filter templates by business category
                query = query.filter_by(business_category=business_category)
                
            if template_type:
                # Filter by template type (normal vs campaign)
                is_campaign = template_type == 'campaign'
                query = query.filter_by(is_campaign_template=is_campaign)
            
            # Get filtered templates
            templates = query.all()
            
            # Format for API response with enhanced details
            templates_list = [{
                'id': template.id,
                'name': template.name,
                'content': template.content,
                'category': template.category,
                'variables': template.variables,
                'business_category': getattr(template, 'business_category', 'general'),
                'is_campaign_template': getattr(template, 'is_campaign_template', False),
                'created_at': template.created_at.isoformat() if template.created_at else None,
                'updated_at': template.updated_at.isoformat() if template.updated_at else None,
                # Add human-readable names for frontend display
                'business_category_name': {
                    'real_estate': 'נדל"ן',
                    'web_development': 'פיתוח אתרים',
                    'education': 'הדרכות',
                    'general': 'כללי'
                }.get(getattr(template, 'business_category', 'general'), 'כללי')
            } for template in templates]
            
            # Include business categories in response for UI dropdowns
            business_categories = [
                {'id': 'real_estate', 'name': 'נדל"ן'},
                {'id': 'web_development', 'name': 'פיתוח אתרים'},
                {'id': 'education', 'name': 'הדרכות'},
                {'id': 'general', 'name': 'כללי'}
            ]
            
            return jsonify({
                'status': 'success',
                'templates': templates_list,
                'business_categories': business_categories,
                'template_types': [
                    {'id': 'normal', 'name': 'רגיל'},
                    {'id': 'campaign', 'name': 'קמפיין'}
                ]
            })
        except Exception as e:
            logger.error(f"Error getting templates: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/real-estate/lead', methods=['POST'])
    @require_api_key(permission='create_lead')
    def create_real_estate_lead():
        """
        API endpoint for the Nadlan BaKfar website to create leads directly from contact forms
        """
        try:
            data = request.json
            
            # Validate required fields
            required_fields = ['phone_number']
            for field in required_fields:
                if field not in data:
                    return jsonify({'status': 'error', 'message': f'Missing required field: {field}'}), 400
            
            # Get optional fields with defaults
            name = data.get('name', '')
            email = data.get('email')
            notes = data.get('notes', '')
            property_interest = data.get('property_interest')
            location = data.get('location')
            price_range = data.get('price_range')
            property_type = data.get('property_type')
            message = data.get('message', '')
            
            # Construct additional notes from property data
            property_info = []
            
            if property_interest:
                property_info.append(f"סוג עסקה: {property_interest}")
            if location:
                property_info.append(f"מיקום: {location}")
            if price_range:
                property_info.append(f"טווח מחירים: {price_range}")
            if property_type:
                property_info.append(f"סוג נכס: {property_type}")
            
            if property_info:
                property_notes = "\n".join(property_info)
                full_notes = f"פרטי נכס:\n{property_notes}\n\nהודעה:\n{message}\n\nהערות נוספות:\n{notes}"
            else:
                full_notes = f"הודעה: {message}\n\nהערות: {notes}"
            
            # Import lead service here to avoid circular imports
            from services.lead_service import create_lead_from_external_source
            
            # Create the lead
            lead = create_lead_from_external_source(
                phone_number=data.get('phone_number'),
                name=name,
                email=email,
                business_category='real_estate',  # Specific for real estate leads
                source='website_nadlan_bakfar',  # Track the specific source
                notes=full_notes,
                interest_level=data.get('interest_level', 3),  # Default medium interest
                custom_fields={
                    'property_interest': property_interest,
                    'location': location,
                    'price_range': price_range,
                    'property_type': property_type,
                    'website_form_id': data.get('form_id'),
                    'website_page': data.get('page_url')
                }
            )
            
            # If a message was provided, also create an SMS
            sms_id = None
            if message and lead:
                from services.integration_service import receive_external_message
                
                sms_data = {
                    'from': data.get('phone_number'),
                    'message': message,
                    'business_category': 'real_estate',
                    'source': 'website_nadlan_bakfar'
                }
                
                # Process as incoming SMS to create thread and message
                sms_result = receive_external_message(
                    phone_number=sms_data.get('from'), 
                    message_content=sms_data.get('message'),
                    source=sms_data.get('source'),
                    metadata={'business_category': sms_data.get('business_category')}
                )
                if sms_result.get('success'):
                    sms_id = sms_result.get('message_id')
            
            return jsonify({
                'status': 'success',
                'message': 'ליד נוצר בהצלחה',
                'lead_id': lead.id if lead else None,
                'sms_id': sms_id
            })
                
        except Exception as e:
            logger.error(f"Error creating real estate lead: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    # === Realestate Integration API Endpoints ===
    
    @app.route('/api/integration/realestate/contact', methods=['POST'])
    @require_api_key(permission='create_lead')
    def realestate_contact():
        """
        API endpoint for the Nadlan BaKfar website contact form
        """
        try:
            data = request.json
            
            # Validate required fields
            required_fields = ['phone_number']
            for field in required_fields:
                if field not in data:
                    return jsonify({'status': 'error', 'message': f'Missing required field: {field}'}), 400
            
            # Get optional fields with defaults
            name = data.get('name', '')
            email = data.get('email')
            message = data.get('message', '')
            property_id = data.get('property_id')
            property_notes = data.get('property_notes', '')
            notes = data.get('notes', '')
            source = data.get('source', 'website_contact')
            
            # Construct lead notes based on available data
            if property_id and property_notes:
                full_notes = f"פרטי נכס: {property_id}\n{property_notes}\n\nהודעה: {message}\n\n{notes}"
            else:
                full_notes = f"הודעה: {message}\n\n{notes}"
            
            # Import lead service to avoid circular imports
            from services.lead_service import create_lead_from_external_source
            
            # Create the lead
            lead = create_lead_from_external_source(
                phone_number=data.get('phone_number'),
                name=name,
                email=email,
                business_category='real_estate',
                source=source,
                notes=full_notes,
                interest_level=data.get('interest_level', 3),
                custom_fields={
                    'property_id': property_id,
                    'property_details': property_notes,
                    'website_page': data.get('page_url')
                }
            )
            
            # If a message was provided, also create an SMS message
            sms_id = None
            if message and lead:
                from services.integration_service import receive_external_message
                from services.sms_service import send_sms
                from datetime import datetime
                from models import Response, Message, PhoneNumber, Thread
                
                sms_data = {
                    'from': data.get('phone_number'),
                    'message': message,
                    'business_category': 'real_estate',
                    'source': source
                }
                
                # Process as incoming SMS
                sms_result = receive_external_message(
                    phone_number=sms_data.get('from'),
                    message_content=sms_data.get('message'),
                    source=sms_data.get('source'),
                    metadata={'business_category': sms_data.get('business_category')}
                )
                if sms_result.get('success'):
                    sms_id = sms_result.get('details', {}).get('message_id')
                    
                    # Now send an auto-response
                    phone_number = data.get('phone_number')
                    # Get the phone object
                    phone_obj = PhoneNumber.query.filter_by(number=phone_number).first()
                    if phone_obj:
                        # Get the thread for this phone number
                        thread = Thread.query.filter_by(phone_number_id=phone_obj.id).first()
                        if thread:
                            # Get the message we just created
                            message_obj = Message.query.filter_by(thread_id=thread.id).order_by(Message.id.desc()).first()
                            if message_obj:
                                # Create a response
                                response_text = f"שלום {name or 'לקוח יקר'}, תודה על פנייתך בנושא נדל\"ן. נחזור אליך בהקדם. לפרטים נוספים: 054-4995151"
                                
                                # Send the SMS
                                sms_response = send_sms(phone_number, response_text)
                                
                                if sms_response and sms_response.get('success'):
                                    # Save the response
                                    response = Response(
                                        message_id=message_obj.id,
                                        content=response_text,
                                        method='template',
                                        sent_at=datetime.utcnow(),
                                        status='sent',
                                        external_id=sms_response.get('id')
                                    )
                                    db.session.add(response)
                                    
                                    # Create outbound message
                                    outbound = Message(
                                        thread_id=thread.id,
                                        sender_id=phone_obj.id,
                                        content=response_text,
                                        direction='outbound',
                                        status='sent',
                                        external_id=sms_response.get('id'),
                                        business_category='real_estate'
                                    )
                                    db.session.add(outbound)
                                    db.session.commit()
            
            return jsonify({
                'status': 'success',
                'message': 'הליד נוצר בהצלחה ונשלחה הודעת אישור',
                'lead_id': lead.id if lead else None,
                'sms_id': sms_id
            })
                
        except Exception as e:
            logger.error(f"Error in realestate contact endpoint: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/realestate/chat', methods=['POST'])
    @require_api_key(permission='send_sms')
    def realestate_chat():
        """
        API endpoint for the Nadlan BaKfar website to send chat messages
        """
        try:
            data = request.json
            
            # Validate required fields
            required_fields = ['phone_number', 'message']
            for field in required_fields:
                if field not in data:
                    return jsonify({'status': 'error', 'message': f'Missing required field: {field}'}), 400
            
            name = data.get('name', '')
            property_id = data.get('property_id')
            
            # Process the message as an SMS
            from services.integration_service import receive_external_message
            
            # Prepare message with property context if provided
            message = data.get('message')
            if property_id:
                message = f"[נכס {property_id}] {message}"
            
            # We need to reformat the data to match what receive_external_message expects
            sms_data = {
                'from': data.get('phone_number'),  # This is the key field that needs to match
                'name': name,
                'message': message,
                'business_category': 'real_estate',
                'source': 'website_chat',
                'property_id': property_id,
                'to': '0532062346'  # Default system number
            }
            
            # Process as incoming SMS to create thread and message
            # Add extra logging to debug the issue
            logger.debug(f"Sending to receive_external_message: {sms_data}")
            
            result = receive_external_message(
                phone_number=sms_data.get('from'),
                message_content=sms_data.get('message'),
                source=sms_data.get('source'),
                metadata={'business_category': sms_data.get('business_category')}
            )
            logger.debug(f"Result from receive_external_message: {result}")
            
            if result.get('success'):
                return jsonify({
                    'status': 'success',
                    'message': 'ההודעה נשלחה בהצלחה',
                    'message_id': result.get('details', {}).get('message_id'),
                    'thread_id': result.get('details', {}).get('thread_id')
                })
            else:
                error_msg = result.get('error') or result.get('message', 'אירעה שגיאה בשליחת ההודעה')
                logger.error(f"Error in chat integration: {error_msg}")
                return jsonify({
                    'status': 'error',
                    'message': error_msg
                }), 400
                
        except Exception as e:
            logger.error(f"Error in realestate chat endpoint: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/realestate/campaign', methods=['POST'])
    @require_api_key(permission='create_campaign')
    def realestate_campaign():
        """
        API endpoint to add a lead/contact to a specific campaign type
        """
        try:
            data = request.json
            
            # Validate required fields
            required_fields = ['phone_number', 'campaign_type']
            for field in required_fields:
                if field not in data:
                    return jsonify({'status': 'error', 'message': f'Missing required field: {field}'}), 400
            
            phone_number = data.get('phone_number')
            campaign_type = data.get('campaign_type', 'real_estate_alerts')
            
            # First check if this phone number exists as a lead
            from services.lead_service import get_or_create_lead_by_phone, create_lead_from_external_source
            
            # Try to find existing lead
            lead = get_or_create_lead_by_phone(phone_number)
            
            # If no lead exists, create one
            if not lead:
                lead = create_lead_from_external_source(
                    phone_number=phone_number,
                    name=data.get('name', ''),
                    email=data.get('email'),
                    business_category='real_estate',
                    source='campaign_subscription',
                    notes=f"נרשם לקמפיין: {campaign_type}",
                    interest_level=3
                )
            
            # Now add the lead to the campaign
            from services.campaign_service import add_recipient_to_campaign_by_type
            
            success = add_recipient_to_campaign_by_type(
                campaign_type=campaign_type,
                lead_id=lead.id if lead else None
            )
            
            if success:
                return jsonify({
                    'status': 'success',
                    'message': 'הליד נוסף לקמפיין בהצלחה',
                    'lead_id': lead.id if lead else None
                })
            else:
                return jsonify({
                    'status': 'error',
                    'message': 'לא נמצא קמפיין פעיל מהסוג המבוקש'
                }), 404
                
        except Exception as e:
            logger.error(f"Error in realestate campaign endpoint: {str(e)}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/integration/realestate/alerts', methods=['POST'])
    @require_api_key(permission='register_alerts')
    def register_property_alerts():
        """
        API endpoint for the Nadlan BaKfar website to register users for property alerts
        """
        try:
            data = request.json
            
            # Validate required fields
            required_fields = ['phone_number', 'property_criteria']
            for field in required_fields:
                if field not in data:
                    return jsonify({'status': 'error', 'message': f'Missing required field: {field}'}), 400
            
            # Get criteria
            criteria = data.get('property_criteria', {})
            if not isinstance(criteria, dict):
                return jsonify({'status': 'error', 'message': 'property_criteria must be an object'}), 400
            
            # Create or update lead
            from services.lead_service import create_lead_from_external_source, get_or_create_lead_by_phone
            
            phone_number = data.get('phone_number')
            name = data.get('name', '')
            email = data.get('email')
            
            # Check if lead exists or create new one
            lead = get_or_create_lead_by_phone(phone_number)
            if not lead:
                lead = create_lead_from_external_source(
                    phone_number=phone_number,
                    name=name,
                    email=email,
                    business_category='real_estate',
                    source='website_property_alerts',
                    notes=f"נרשם להתראות נכסים\nקריטריונים: {str(criteria)}",
                    interest_level=4,  # Higher interest for alert registrations
                    custom_fields={
                        'property_criteria': criteria,
                        'alert_subscriptions': ['new_properties'],
                        'alert_frequency': data.get('frequency', 'immediate')
                    }
                )
            else:
                # Update existing lead with alert info
                # Parse custom_fields from JSON if it's a string
                if lead.custom_fields:
                    if isinstance(lead.custom_fields, dict):
                        custom_fields = lead.custom_fields
                    else:
                        try:
                            custom_fields = json.loads(lead.custom_fields)
                        except Exception as e:
                            logger.error(f"Error parsing custom_fields for property alerts: {str(e)}")
                            custom_fields = {}
                else:
                    custom_fields = {}
                            
                custom_fields['property_criteria'] = criteria
                
                # Handle alert subscriptions
                if 'alert_subscriptions' in custom_fields and isinstance(custom_fields['alert_subscriptions'], list):
                    if 'new_properties' not in custom_fields['alert_subscriptions']:
                        custom_fields['alert_subscriptions'].append('new_properties')
                else:
                    custom_fields['alert_subscriptions'] = ['new_properties']
                    
                custom_fields['alert_frequency'] = data.get('frequency', 'immediate')
                
                # Convert to JSON string for storage
                lead.custom_fields = json.dumps(custom_fields)
                lead.interest_level = max(lead.interest_level, 4)  # Increase interest level
                
                if not lead.notes:
                    lead.notes = ""
                lead.notes += f"\n\nnנרשם להתראות נכסים\nקריטריונים: {str(criteria)}"
                
                db.session.commit()
            
            # Add to a campaign for property alerts if it exists
            from services.campaign_service import add_recipient_to_campaign_by_type
            campaign_added = add_recipient_to_campaign_by_type(
                campaign_type='real_estate_alerts',
                lead_id=lead.id if lead else None,
                customer_id=None
            )
            
            return jsonify({
                'status': 'success',
                'message': 'נרשם להתראות נכסים בהצלחה',
                'lead_id': lead.id if lead else None,
                'campaign_added': campaign_added
            })
                
        except Exception as e:
            logger.error(f"Error registering for property alerts: {str(e)}")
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