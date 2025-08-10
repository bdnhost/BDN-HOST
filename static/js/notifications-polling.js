/**
 * notifications-polling.js
 * 
 * Handles real-time notifications using long polling instead of SSE 
 * (which has reliability issues with Gunicorn + Replit)
 */

let notificationClientId = null;
let lastNotificationId = 0;
let pollingActive = false;
let pollingTimeout = null;
let reconnectAttempts = 0;
const MAX_RECONNECT_ATTEMPTS = 10;
const RECONNECT_DELAY_MS = 2000;
const POLL_INTERVAL_MS = 5000; // Normal polling interval

/**
 * Start the notification polling system
 */
function startNotificationPolling() {
    if (pollingActive) return;
    
    pollingActive = true;
    reconnectAttempts = 0;
    console.log('Starting notification polling system');
    
    // Begin polling
    pollForNotifications();
}

/**
 * Poll the server for new notifications
 */
function pollForNotifications() {
    if (!pollingActive) return;
    
    // Clear any existing timeout
    if (pollingTimeout) {
        clearTimeout(pollingTimeout);
        pollingTimeout = null;
    }
    
    // Construct URL with last notification ID
    const url = `/api/notifications/poll?last_id=${lastNotificationId}`;
    
    fetch(url)
        .then(response => {
            if (!response.ok) {
                throw new Error(`Server returned ${response.status}: ${response.statusText}`);
            }
            return response.json();
        })
        .then(data => {
            // Reset reconnect attempts on successful poll
            reconnectAttempts = 0;
            
            // Handle not authenticated status
            if (data.status === 'not_authenticated') {
                console.log('NotificationIndicator: User not authenticated, stopping polling');
                pollingActive = false;
                return;
            }
            
            // Process received data
            if (data.status === 'success') {
                // Store client ID if we don't have one yet
                if (!notificationClientId) {
                    notificationClientId = data.client_id;
                    console.log('Notification client ID assigned:', notificationClientId);
                }
                
                // Process notifications
                if (data.notifications && data.notifications.length > 0) {
                    console.log(`Received ${data.notifications.length} notifications`);
                    
                    // Process each notification
                    data.notifications.forEach(notification => {
                        // Update last seen ID
                        if (notification.id > lastNotificationId) {
                            lastNotificationId = notification.id;
                        }
                        
                        // Process the notification
                        handleNotificationEvent(notification);
                    });
                }
            }
            
            // Schedule next poll
            pollingTimeout = setTimeout(pollForNotifications, POLL_INTERVAL_MS);
        })
        .catch(error => {
            console.error('Error polling for notifications:', error);
            
            // Connection error handling
            if (reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
                reconnectAttempts++;
                console.log(`Attempting to reconnect (${reconnectAttempts}/${MAX_RECONNECT_ATTEMPTS})...`);
                
                // Exponential backoff for reconnect
                const backoffDelay = RECONNECT_DELAY_MS * Math.pow(1.5, reconnectAttempts - 1);
                pollingTimeout = setTimeout(pollForNotifications, backoffDelay);
            } else {
                console.error('Max reconnection attempts reached. Giving up.');
                pollingActive = false;
            }
        });
}

/**
 * Process a notification event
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
 * Pause polling when the page is hidden
 */
document.addEventListener('visibilitychange', function() {
    if (document.visibilityState === 'hidden') {
        // Page is hidden, pause polling to save resources
        if (pollingTimeout) {
            clearTimeout(pollingTimeout);
            pollingTimeout = null;
        }
        console.log('Notification polling paused (page hidden)');
    } else if (document.visibilityState === 'visible') {
        // Page is visible again, resume polling
        if (pollingActive && !pollingTimeout) {
            console.log('Resuming notification polling');
            pollForNotifications();
        }
    }
});

/**
 * Clean up when the page is unloaded
 */
window.addEventListener('beforeunload', function() {
    pollingActive = false;
    if (pollingTimeout) {
        clearTimeout(pollingTimeout);
        pollingTimeout = null;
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
    
    // Start polling for notifications
    startNotificationPolling();
});