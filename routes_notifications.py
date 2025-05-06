import logging
from flask import Response, stream_with_context
from flask_login import login_required

from services.notification_service import register_client, unregister_client, clients, format_sse_event, notify_system_event

logger = logging.getLogger(__name__)


def register_notification_routes(app):
    """
    Register routes for SSE notifications
    
    Args:
        app: The Flask application
    """
    
    @app.route('/api/sse/notifications')
    @login_required
    def sse_notifications():
        """
        Server-Sent Events (SSE) endpoint for notifications
        """
        def generate():
            client_id = register_client()
            
            # Send initial connection event
            yield format_sse_event({'message': 'Connection established'}, 'open')
            
            try:
                while True:
                    # Get notifications from the client's queue
                    if client_id in clients:
                        notification = clients[client_id].get()
                        yield notification
                    else:
                        # Client was unregistered
                        break
            except GeneratorExit:
                # Client disconnected
                unregister_client(client_id)
                logger.info(f"SSE client disconnected: {client_id}")
            except Exception as e:
                logger.error(f"Error in SSE stream: {str(e)}")
                unregister_client(client_id)
            
            return
        
        # Create SSE response
        response = Response(stream_with_context(generate()),
                           content_type='text/event-stream')
        
        # Set SSE-specific headers
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['Connection'] = 'keep-alive'
        response.headers['X-Accel-Buffering'] = 'no'  # For Nginx proxy support
        
        return response
    
    @app.route('/api/notifications/test')
    @login_required
    def test_notification():
        """
        Send a test notification to all clients
        """
        notify_system_event('זוהי הודעת בדיקה של מערכת ההתראות')
        return {'status': 'success', 'message': 'Test notification sent'}
