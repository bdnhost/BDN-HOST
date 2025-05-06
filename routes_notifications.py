import logging
import time
from queue import Empty
from flask import Response, stream_with_context
from flask_login import login_required

from services.notification_service import register_client, unregister_client, clients, format_sse_event, format_sse_ping, notify_system_event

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
            ping_interval = 15  # seconds between ping events
            queue_timeout = 5   # seconds to wait for queue message
            last_ping = time.time()
            
            # Send initial connection event
            yield format_sse_event({'message': 'Connection established'}, 'open')
            
            try:
                while True:
                    current_time = time.time()
                    
                    # Send a ping/heartbeat every ping_interval seconds
                    if current_time - last_ping > ping_interval:
                        yield format_sse_ping()
                        last_ping = current_time
                        logger.debug(f"Sent ping to client {client_id}")
                    
                    # Get notifications from the client's queue with timeout
                    if client_id in clients:
                        try:
                            # Use non-blocking get with very short timeout to prevent worker blocking
                            # Then sleep a small amount to prevent CPU spinning
                            notification = clients[client_id].get(block=True, timeout=0.5)
                            yield notification
                        except Empty:
                            # No notification in the queue, sleep a bit before next check
                            # This prevents CPU spinning without blocking the worker too long
                            time.sleep(0.2)
                            continue
                    else:
                        # Client was unregistered
                        logger.info(f"Client {client_id} was unregistered")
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
