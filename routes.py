import logging
from datetime import datetime, date, timedelta
from flask import render_template, request, jsonify, redirect, url_for, flash
from sqlalchemy import func, desc

from app import db
from models import PhoneNumber, Thread, Message, Response, Template, Analytics, Setting
from services.sms_service import parse_incoming_sms, send_sms
from services.llm_service import analyze_message, generate_response
from services.analytics_service import update_analytics
from services.log_service import get_file_logs, get_recent_logs

logger = logging.getLogger(__name__)

def register_routes(app):
    
    @app.route('/')
    def index():
        """Dashboard homepage"""
        # Get statistics for dashboard
        today = date.today()
        
        # Get today's analytics
        analytics = Analytics.query.filter_by(date=today).first()
        if not analytics:
            analytics = Analytics(
                date=today,
                messages_received=0,
                messages_sent=0,
                ai_responses=0,
                template_responses=0,
                manual_responses=0,
                average_response_time=0
            )
        
        # Get recent messages
        recent_messages = Message.query.order_by(Message.sent_at.desc()).limit(5).all()
        
        # Get active threads
        active_threads = Thread.query.filter_by(status='active').count()
        
        # Get total phone numbers
        total_numbers = PhoneNumber.query.count()
        
        return render_template(
            'dashboard.html', 
            analytics=analytics,
            recent_messages=recent_messages,
            active_threads=active_threads,
            total_numbers=total_numbers
        )
    
    
    @app.route('/messages')
    def messages():
        """View all messages"""
        page = request.args.get('page', 1, type=int)
        direction = request.args.get('direction', None)
        status = request.args.get('status', None)
        
        # Base query
        query = Message.query
        
        # Apply filters if provided
        if direction:
            query = query.filter_by(direction=direction)
        if status:
            query = query.filter_by(status=status)
            
        # Order by sent time, newest first
        messages = query.order_by(Message.sent_at.desc()).paginate(page=page, per_page=20)
        
        return render_template('messages.html', messages=messages)
    
    
    @app.route('/thread/<int:thread_id>')
    def view_thread(thread_id):
        """View a specific conversation thread"""
        thread = Thread.query.get_or_404(thread_id)
        messages = Message.query.filter_by(thread_id=thread_id).order_by(Message.sent_at).all()
        templates = Template.query.filter_by(is_active=True).all()
        
        return render_template('thread.html', thread=thread, messages=messages, templates=templates)
    
    
    @app.route('/templates')
    def templates():
        """Manage message templates"""
        templates = Template.query.order_by(Template.category, Template.name).all()
        
        # Get custom categories (beyond the default ones)
        default_categories = ['general', 'support', 'sales', 'billing', 'reminder', 'other']
        custom_categories = db.session.query(Template.category).filter(
            Template.category.notin_(default_categories),
            Template.category != None,
            Template.category != ''
        ).distinct().all()
        custom_categories = [c[0] for c in custom_categories if c[0]]
        
        return render_template('templates.html', templates=templates, custom_categories=custom_categories)
    
    
    @app.route('/templates/new', methods=['GET', 'POST'])
    def new_template():
        """Create a new template"""
        if request.method == 'POST':
            name = request.form.get('name')
            content = request.form.get('content')
            category = request.form.get('category')
            
            if not name or not content:
                flash('Template name and content are required', 'danger')
                return redirect(url_for('templates'))
            
            # Extract variables from form
            variables = {}
            for key, value in request.form.items():
                if key.startswith('var_desc_'):
                    var_name = key.replace('var_desc_', '')
                    variables[var_name] = value
                
            template = Template(
                name=name,
                content=content,
                category=category,
                is_active=True,
                variables=variables
            )
            
            db.session.add(template)
            db.session.commit()
            
            flash('Template created successfully', 'success')
            return redirect(url_for('templates'))
        
        # Get custom categories for form
        default_categories = ['general', 'support', 'sales', 'billing', 'reminder', 'other']
        custom_categories = db.session.query(Template.category).filter(
            Template.category.notin_(default_categories),
            Template.category != None,
            Template.category != ''
        ).distinct().all()
        custom_categories = [c[0] for c in custom_categories if c[0]]
        
        return render_template('templates.html', mode='new', custom_categories=custom_categories)
    
    
    @app.route('/templates/edit/<int:template_id>', methods=['GET', 'POST'])
    def edit_template(template_id):
        """Edit an existing template"""
        template = Template.query.get_or_404(template_id)
        
        if request.method == 'POST':
            # Handle delete action
            if request.form.get('action') == 'delete':
                db.session.delete(template)
                db.session.commit()
                flash('Template deleted successfully', 'success')
                return redirect(url_for('templates'))
            
            template.name = request.form.get('name')
            template.content = request.form.get('content')
            template.category = request.form.get('category')
            template.is_active = 'is_active' in request.form
            template.updated_at = datetime.utcnow()
            
            # Extract variables from form
            variables = {}
            for key, value in request.form.items():
                if key.startswith('var_desc_'):
                    var_name = key.replace('var_desc_', '')
                    variables[var_name] = value
            
            template.variables = variables
            
            db.session.commit()
            
            flash('Template updated successfully', 'success')
            return redirect(url_for('templates'))
        
        # Get custom categories for form
        default_categories = ['general', 'support', 'sales', 'billing', 'reminder', 'other']
        custom_categories = db.session.query(Template.category).filter(
            Template.category.notin_(default_categories),
            Template.category != None,
            Template.category != ''
        ).distinct().all()
        custom_categories = [c[0] for c in custom_categories if c[0]]
        
        return render_template('templates.html', template=template, mode='edit', custom_categories=custom_categories)
    
    
    @app.route('/settings', methods=['GET', 'POST'])
    def settings():
        """System settings"""
        if request.method == 'POST':
            # Update settings
            auto_response = 'auto_response' in request.form
            
            # Save settings to database
            auto_setting = Setting.query.filter_by(key='auto_response_enabled').first()
            if not auto_setting:
                auto_setting = Setting(key='auto_response_enabled', description='Enable automatic AI responses')
            auto_setting.value = str(auto_response)
            
            db.session.add(auto_setting)
            db.session.commit()
            
            flash('Settings updated successfully', 'success')
            return redirect(url_for('settings'))
        
        # Get current settings
        settings = {}
        for setting in Setting.query.all():
            settings[setting.key] = setting.value
            
        return render_template('settings.html', settings=settings)
    
    
    @app.route('/api/sms/incoming', methods=['POST'])
    def incoming_sms():
        """Webhook endpoint for incoming SMS messages"""
        try:
            # Get webhook data, handling different content types
            if request.is_json:
                webhook_data = request.json
            else:
                # Try to handle form data or other formats
                webhook_data = request.form.to_dict() or request.get_data(as_text=True)
                # If it's a string (raw data), try to parse it as a potential JSON
                if isinstance(webhook_data, str):
                    try:
                        import json
                        webhook_data = json.loads(webhook_data)
                    except json.JSONDecodeError:
                        # If not JSON, make simple key-value pair assuming it's the message
                        webhook_data = {'message': webhook_data, 'from': 'unknown'}
            
            logger.debug(f"Received incoming SMS webhook data: {webhook_data}")
            
            # Parse the incoming SMS from webhook
            sms_data = parse_incoming_sms(webhook_data)
            
            if not sms_data:
                return jsonify({'status': 'error', 'message': 'Invalid SMS data format'}), 400
                
            sender_number = sms_data.get('from')
            message_content = sms_data.get('message')
            external_id = sms_data.get('id')
            
            # Find or create phone number record
            phone = PhoneNumber.query.filter_by(number=sender_number).first()
            if not phone:
                phone = PhoneNumber(number=sender_number)
                db.session.add(phone)
                db.session.commit()
            
            # Find active thread or create new one
            thread = Thread.query.filter_by(phone_number_id=phone.id, status='active').first()
            if not thread:
                thread = Thread(phone_number_id=phone.id, status='active')
                db.session.add(thread)
                db.session.commit()
            
            # Save the message
            message = Message(
                thread_id=thread.id,
                sender_id=phone.id,
                content=message_content,
                direction='inbound',
                status='received',
                external_id=external_id
            )
            db.session.add(message)
            db.session.commit()
            
            # Update the thread's last activity time
            thread.updated_at = datetime.utcnow()
            db.session.commit()
            
            # Update analytics
            update_analytics(message_received=True)
            
            # Process with AI if auto-response is enabled
            auto_response_setting = Setting.query.filter_by(key='auto_response_enabled').first()
            auto_response_enabled = auto_response_setting and auto_response_setting.value.lower() in ('true', '1', 't')
            
            if auto_response_enabled:
                # Get recent messages for context
                recent_messages = Message.query.filter_by(thread_id=thread.id).order_by(Message.sent_at.desc()).limit(5).all()
                message_context = {
                    'previous_messages': [
                        {
                            'content': msg.content,
                            'direction': msg.direction,
                            'sent_at': msg.sent_at.isoformat()
                        } for msg in recent_messages if msg.id != message.id
                    ]
                }
                
                # Analyze the message with context
                analysis = analyze_message(message_content, context=message_context)
                
                # Update message with all analysis data
                message.sentiment = analysis.get('sentiment')
                message.intent = analysis.get('intent')
                message.secondary_intent = analysis.get('secondary_intent')
                message.category = analysis.get('category')
                message.topics = analysis.get('topics', [])
                message.entities = analysis.get('entities', [])
                message.is_urgent = analysis.get('is_urgent', False)
                message.priority_level = analysis.get('priority_level', 3)
                message.tone = analysis.get('tone')
                message.language = analysis.get('language')
                message.response_type = analysis.get('response_type')
                db.session.commit()
                
                # Generate AI response
                ai_response_text = generate_response(message_content, analysis)
                
                # Save the response
                response = Response(
                    message_id=message.id,
                    content=ai_response_text,
                    method='ai'
                )
                db.session.add(response)
                db.session.commit()
                
                # Send the response via SMS4FREE
                sms_result = send_sms(phone.number, ai_response_text)
                
                if sms_result and sms_result.get('success'):
                    response.status = 'sent'
                    response.sent_at = datetime.utcnow()
                    response.external_id = sms_result.get('id')
                    db.session.commit()
                    
                    # Create outbound message record
                    outbound_message = Message(
                        thread_id=thread.id,
                        sender_id=phone.id,  # Using same sender id, but with direction 'outbound'
                        content=ai_response_text,
                        direction='outbound',
                        status='sent',
                        external_id=sms_result.get('id')
                    )
                    db.session.add(outbound_message)
                    db.session.commit()
                    
                    # Update analytics for sent message
                    update_analytics(message_sent=True, ai_response=True)
            
            return jsonify({'status': 'success', 'message_id': message.id}), 200
        
        except Exception as e:
            logger.error(f"Error processing incoming SMS: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    
    @app.route('/api/sms/send', methods=['POST'])
    def send_sms_api():
        """API to manually send SMS"""
        try:
            phone_number = request.form.get('phone_number')
            message = request.form.get('message')
            thread_id = request.form.get('thread_id')
            template_id = request.form.get('template_id')
            
            if not phone_number or not message:
                return jsonify({'status': 'error', 'message': 'Phone number and message are required'}), 400
                
            # Find the phone record
            phone = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone:
                phone = PhoneNumber(number=phone_number)
                db.session.add(phone)
                db.session.commit()
            
            # Get thread or create if needed
            if not thread_id:
                thread = Thread(phone_number_id=phone.id, status='active')
                db.session.add(thread)
                db.session.commit()
                thread_id = thread.id
            else:
                thread = Thread.query.get(thread_id)
                if not thread:
                    return jsonify({'status': 'error', 'message': 'Thread not found'}), 404
            
            # Send the SMS via SMS4FREE
            sms_result = send_sms(phone_number, message)
            
            if not sms_result or not sms_result.get('success'):
                return jsonify({'status': 'error', 'message': 'Failed to send SMS'}), 500
                
            # Record the outbound message
            outbound_message = Message(
                thread_id=thread_id,
                sender_id=phone.id,
                content=message,
                direction='outbound',
                status='sent',
                external_id=sms_result.get('id')
            )
            db.session.add(outbound_message)
            db.session.commit()
            
            # Record the response
            method = 'template' if template_id else 'manual'
            response = Response(
                message_id=outbound_message.id,
                content=message,
                method=method,
                template_id=template_id if template_id else None,
                status='sent',
                sent_at=datetime.utcnow(),
                external_id=sms_result.get('id')
            )
            db.session.add(response)
            db.session.commit()
            
            # Update thread timestamp
            thread.updated_at = datetime.utcnow()
            db.session.commit()
            
            # Update analytics
            update_analytics(
                message_sent=True, 
                template_response=(method == 'template'),
                manual_response=(method == 'manual')
            )
            
            return jsonify({
                'status': 'success', 
                'message_id': outbound_message.id,
                'thread_id': thread_id
            }), 200
            
        except Exception as e:
            logger.error(f"Error sending SMS: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    
    @app.route('/api/analytics', methods=['GET'])
    def get_analytics():
        """Get analytics data for charts"""
        try:
            days = request.args.get('days', 7, type=int)
            today = date.today()
            
            # Create a list of dates for the last N days
            date_list = [today - timedelta(days=i) for i in range(days)][::-1]
            
            # Initialize default data structure
            default_data = {
                'dates': [d.strftime('%Y-%m-%d') for d in date_list],
                'messages_received': [0] * days,
                'messages_sent': [0] * days,
                'ai_responses': [0] * days,
                'template_responses': [0] * days,
                'manual_responses': [0] * days,
                'average_response_times': [0.0] * days
            }
            
            # Get analytics for the specified number of days
            analytics = Analytics.query.filter(Analytics.date >= date_list[0]).order_by(Analytics.date).all()
            
            # If no data found, return defaults
            if not analytics:
                return jsonify(default_data)
            
            # Map analytics data to the dates
            for i, d in enumerate(date_list):
                matching = [a for a in analytics if a.date == d]
                if matching:
                    a = matching[0]
                    default_data['messages_received'][i] = a.messages_received
                    default_data['messages_sent'][i] = a.messages_sent
                    default_data['ai_responses'][i] = a.ai_responses
                    default_data['template_responses'][i] = a.template_responses
                    default_data['manual_responses'][i] = a.manual_responses
                    default_data['average_response_times'][i] = a.average_response_time or 0.0
            
            return jsonify(default_data)
        except Exception as e:
            logger.error(f"Error generating analytics data: {str(e)}", exc_info=True)
            # Return empty data on error
            return jsonify({
                'dates': [],
                'messages_received': [],
                'messages_sent': [],
                'ai_responses': [],
                'template_responses': [],
                'manual_responses': [],
                'average_response_times': []
            })
    
    
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('404.html'), 404
    
    
    @app.errorhandler(500)
    def server_error(e):
        return render_template('500.html'), 500
        
    
    @app.route('/test')
    def test_sms_page():
        """SMS testing page"""
        return render_template('test_sms.html', current_time=datetime.now().isoformat())
    
    
    @app.route('/api/logs')
    def get_logs_api():
        """API to get system logs"""
        try:
            # Get file logs as they're more complete
            logs = get_file_logs(limit=100)
            return jsonify({'status': 'success', 'logs': logs})
        except Exception as e:
            logger.error(f"Error retrieving logs: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500
