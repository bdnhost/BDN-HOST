import logging
import time
import json
from queue import Empty
from flask import jsonify, request
from flask import Response as FlaskResponse
from flask_login import login_required

from services.notification_service import register_client, unregister_client, clients, notify_system_event

logger = logging.getLogger(__name__)

# Store recent notifications for clients who were disconnected
recent_notifications = {}
MAX_STORED_NOTIFICATIONS = 10
MAX_POLL_TIME = 2  # seconds to wait for new notifications

def register_notification_routes(app):
    """
    Register routes for SSE notifications
    
    Args:
        app: The Flask application
    """
    
    @app.route('/api/notifications/poll', methods=['GET'])
    def poll_notifications():
        """
        Long polling endpoint for notifications
        This is a more robust alternative to SSE for Replit environment
        """
        # Check if user is authenticated
        from flask_login import current_user
        if not current_user.is_authenticated:
            return jsonify({
                'status': 'not_authenticated',
                'message': 'User not logged in',
                'notifications': []
            }), 200
        
        # Get last seen notification ID from request
        last_id = request.args.get('last_id', '0')
        try:
            last_id = int(last_id)
        except (ValueError, TypeError):
            last_id = 0
            
        # Register a new client
        client_id = register_client()
        logger.debug(f"Client {client_id} started long polling from last_id {last_id}")
        
        start_time = time.time()
        notifications = []
        
        try:
            # Check for any stored notifications first
            if client_id in recent_notifications:
                stored = [n for n in recent_notifications[client_id] if n.get('id', 0) > last_id]
                if stored:
                    # We have stored notifications to return immediately
                    return jsonify({
                        'status': 'success',
                        'client_id': client_id,
                        'notifications': stored
                    })
            
            # Wait for new notifications with timeout
            while (time.time() - start_time) < MAX_POLL_TIME:
                if client_id in clients:
                    try:
                        # Try to get a notification (non-blocking)
                        data = clients[client_id].get(block=False)
                        if data:
                            # Parse the SSE data format to JSON
                            try:
                                # Extract JSON data from SSE format
                                data_lines = data.strip().split('\n')
                                for line in data_lines:
                                    if line.startswith('data: '):
                                        json_data = json.loads(line[6:])  # remove 'data: ' prefix
                                        # Add a unique ID for tracking
                                        notification_id = int(time.time() * 1000)
                                        json_data['id'] = notification_id
                                        notifications.append(json_data)
                            except Exception as e:
                                logger.error(f"Error parsing notification data: {e}")
                    except Empty:
                        # No notifications yet, sleep briefly
                        time.sleep(0.1)
                else:
                    # Client no longer registered
                    break
                
                # If we have notifications, return them early
                if notifications:
                    break
            
            # Store notifications for future polls
            if notifications:
                if client_id not in recent_notifications:
                    recent_notifications[client_id] = []
                recent_notifications[client_id].extend(notifications)
                # Keep only the most recent notifications
                recent_notifications[client_id] = recent_notifications[client_id][-MAX_STORED_NOTIFICATIONS:]
            
            # Return notifications or empty array if none found within timeout
            return jsonify({
                'status': 'success',
                'client_id': client_id,
                'notifications': notifications
            })
        except Exception as e:
            logger.error(f"Error during notification polling: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
        finally:
            # Don't unregister client here - keep them registered until they stop polling
            pass
    
    @app.route('/api/notifications/test')
    @login_required
    def test_notification():
        """
        Send a test notification to all clients
        """
        notify_system_event('זוהי הודעת בדיקה של מערכת ההתראות')
        return {'status': 'success', 'message': 'Test notification sent'}
