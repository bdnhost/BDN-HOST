/**
 * notifications-sse.js
 * 
 * Handles real-time notifications using Server-Sent Events (SSE)
 */

let eventSource;
let eventSourceActive = false;
let reconnectAttempts = 0;
const MAX_RECONNECT_ATTEMPTS = 5;
const RECONNECT_DELAY_MS = 3000;

/**
 * Initialize the Server-Sent Events connection
 */
function initSSEConnection() {
    if (eventSourceActive) return;
    
    try {
        // Close any existing connection
        if (eventSource) {
            eventSource.close();
        }
        
        // Create a new EventSource connection
        eventSource = new EventSource('/api/sse/notifications');
        eventSourceActive = true;
        reconnectAttempts = 0;
        
        // Connection opened
        eventSource.addEventListener('open', function(e) {
            console.log('SSE connection established');
            reconnectAttempts = 0; // Reset reconnect attempts on successful connection
        });
        
        // Listen for message events
        eventSource.addEventListener('message', function(e) {
            try {
                const data = JSON.parse(e.data);
                handleNotificationEvent(data);
            } catch (error) {
                console.error('Error parsing SSE event data:', error);
            }
        });
        
        // Listen for specific event types
        eventSource.addEventListener('ping', function(e) {
            // Just log the ping at debug level if needed
            console.debug('Ping received from server', e.data);
            // No need to handle ping data, it's just to keep the connection alive
        });
        
        eventSource.addEventListener('new_message', function(e) {
            try {
                const data = JSON.parse(e.data);
                notifyNewMessage(data);
            } catch (error) {
                console.error('Error parsing new_message event data:', error);
            }
        });
        
        eventSource.addEventListener('new_lead', function(e) {
            try {
                const data = JSON.parse(e.data);
                notifyNewLead(data);
            } catch (error) {
                console.error('Error parsing new_lead event data:', error);
            }
        });
        
        eventSource.addEventListener('lead_update', function(e) {
            try {
                const data = JSON.parse(e.data);
                notifyLeadUpdate(data);
            } catch (error) {
                console.error('Error parsing lead_update event data:', error);
            }
        });
        
        // Error handling
        eventSource.addEventListener('error', function(e) {
            console.error('SSE connection error:', e);
            eventSourceActive = false;
            
            // Attempt to reconnect
            if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
                reconnectAttempts++;
                console.log(`Attempting to reconnect (${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})...`);
                setTimeout(initSSEConnection, RECONNECT_DELAY_MS);
            } else {
                console.error('Max reconnection attempts reached. Giving up.');
            }
        });
    } catch (error) {
        console.error('Failed to initialize SSE connection:', error);
        eventSourceActive = false;
    }
}

/**
 * Process a generic notification event
 */
function handleNotificationEvent(data) {
    if (!data || !data.type) return;
    
    console.log('Received notification event:', data);
    
    switch (data.type) {
        case 'new_message':
            notifyNewMessage(data.payload || {});
            break;
        case 'new_lead':
            notifyNewLead(data.payload || {});
            break;
        case 'lead_update':
            notifyLeadUpdate(data.payload || {});
            break;
        case 'system':
            showAppNotification('הודעת מערכת', data.message || 'הודעת מערכת', 'info');
            break;
        default:
            console.log('Unhandled notification type:', data.type);
    }
}

/**
 * Close the SSE connection when the page is unloaded
 */
window.addEventListener('beforeunload', function() {
    if (eventSource) {
        eventSource.close();
        eventSourceActive = false;
    }
});

/**
 * Initialize when the DOM is loaded
 */
document.addEventListener('DOMContentLoaded', function() {
    // Initialize the notification system (from notifications.js)
    if (typeof initNotificationSystem === 'function') {
        initNotificationSystem();
    }
    
    // Initialize the SSE connection
    initSSEConnection();
});
