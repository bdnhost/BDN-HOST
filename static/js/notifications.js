/**
 * Notifications System for SMS Dashboard
 * 
 * This module handles notifications for incoming messages and leads
 * including sound alerts and visual notifications.
 */

// Initialize the notification sound
let notificationSound;
let notificationSystem = {
    initialized: false,
    soundEnabled: true,
    visualEnabled: true,
    soundVolume: 0.5  // Default volume (0.0 to 1.0)
};

/**
 * Initialize the notification system
 */
function initNotificationSystem() {
    if (notificationSystem.initialized) {
        return;
    }
    
    // Create the audio element
    notificationSound = new Audio('/static/sounds/notification.wav');
    notificationSound.volume = notificationSystem.soundVolume;
    
    // Load settings from localStorage if available
    if (localStorage.getItem('sms_dashboard_notification_settings')) {
        try {
            const settings = JSON.parse(localStorage.getItem('sms_dashboard_notification_settings'));
            notificationSystem.soundEnabled = settings.soundEnabled !== undefined ? settings.soundEnabled : true;
            notificationSystem.visualEnabled = settings.visualEnabled !== undefined ? settings.visualEnabled : true;
            notificationSystem.soundVolume = settings.soundVolume !== undefined ? settings.soundVolume : 0.5;
            
            // Update sound volume with saved settings
            if (notificationSound) {
                notificationSound.volume = notificationSystem.soundVolume;
            }
        } catch (e) {
            console.error('Error loading notification settings:', e);
        }
    }
    
    // Check for browser notification permission
    if ("Notification" in window && notificationSystem.visualEnabled) {
        if (Notification.permission !== "granted" && Notification.permission !== "denied") {
            // We need to ask for permission
            document.getElementById('notification-permission-alert').style.display = 'block';
        }
    }
    
    notificationSystem.initialized = true;
    
    console.log('Notification system initialized with settings:', notificationSystem);
}

/**
 * Request browser notification permission
 */
function requestNotificationPermission() {
    if ("Notification" in window) {
        Notification.requestPermission().then(function(permission) {
            if (permission === "granted") {
                console.log('Notification permission granted');
                document.getElementById('notification-permission-alert').style.display = 'none';
            }
        });
    }
}

/**
 * Play notification sound if enabled
 */
function playNotificationSound() {
    if (!notificationSystem.initialized) {
        initNotificationSystem();
    }
    
    if (notificationSystem.soundEnabled && notificationSound) {
        // Reset the sound to the beginning if it's already playing
        notificationSound.pause();
        notificationSound.currentTime = 0;
        
        // Play the sound
        notificationSound.play().catch(e => {
            console.warn('Could not play notification sound:', e);
        });
    }
}

/**
 * Show a browser notification if enabled
 * 
 * @param {string} title - The notification title
 * @param {string} message - The notification message
 * @param {string} icon - URL for the notification icon
 */
function showBrowserNotification(title, message, icon = '/static/img/logo.png') {
    if (!notificationSystem.initialized) {
        initNotificationSystem();
    }
    
    if (notificationSystem.visualEnabled && "Notification" in window && Notification.permission === "granted") {
        const notification = new Notification(title, {
            body: message,
            icon: icon
        });
        
        // Close the notification after 5 seconds
        setTimeout(() => notification.close(), 5000);
        
        // Handle notification click
        notification.onclick = function() {
            window.focus();
            this.close();
        };
    }
}

/**
 * Show an in-app notification alert
 * 
 * @param {string} title - The notification title
 * @param {string} message - The notification message
 * @param {string} type - The alert type (success, warning, info, primary)
 */
function showAppNotification(title, message, type = 'info') {
    const alertContainer = document.getElementById('alert-container');
    if (!alertContainer) return;
    
    const alertId = 'notification-' + Date.now();
    const alertHtml = `
    <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show d-flex align-items-center" role="alert">
        <div>
            <strong>${title}</strong> ${message}
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="סגור"></button>
    </div>
    `;
    
    alertContainer.innerHTML += alertHtml;
    
    // Remove the alert after 10 seconds
    setTimeout(() => {
        const alertElement = document.getElementById(alertId);
        if (alertElement) {
            const alert = bootstrap.Alert.getOrCreateInstance(alertElement);
            alert.close();
        }
    }, 10000);
}

/**
 * Trigger a notification for a new message
 * 
 * @param {object} messageData - The message data
 */
function notifyNewMessage(messageData) {
    if (!notificationSystem.initialized) {
        initNotificationSystem();
    }
    
    // Play sound
    playNotificationSound();
    
    const sender = messageData.phone_number || messageData.from || 'מספר לא ידוע';
    const content = messageData.message || messageData.content || 'הודעה חדשה';
    
    // Show browser notification
    showBrowserNotification(
        'הודעת SMS חדשה', 
        `מאת: ${sender}\n${content.substring(0, 50)}${content.length > 50 ? '...' : ''}`
    );
    
    // Show in-app notification
    showAppNotification(
        'הודעת SMS חדשה!',
        `התקבלה הודעה חדשה מ-${sender}`,
        'primary'
    );
    
    // Show popup notification if available
    if (typeof popupNotifications !== 'undefined') {
        popupNotifications.showSMSNotification(content, sender);
    }
    
    // Update notification indicator
    if (typeof window.notificationIndicator !== 'undefined') {
        window.notificationIndicator.incrementCounter();
        console.log('Notification indicator updated for new message');
    }
}

/**
 * Trigger a notification for a new lead
 * 
 * @param {object} leadData - The lead data
 */
function notifyNewLead(leadData) {
    if (!notificationSystem.initialized) {
        initNotificationSystem();
    }
    
    // Play sound
    playNotificationSound();
    
    const name = leadData.name || 'ליד חדש';
    const phone = leadData.phone_number || leadData.phone || 'מספר לא ידוע';
    
    // Show browser notification
    showBrowserNotification(
        'ליד חדש נרשם למערכת!', 
        `שם: ${name}\nטלפון: ${phone}`
    );
    
    // Show in-app notification
    showAppNotification(
        'ליד חדש!',
        `ליד חדש נרשם למערכת: ${name}`,
        'success'
    );
    
    // Show popup notification if available
    if (typeof popupNotifications !== 'undefined') {
        popupNotifications.showLeadNotification({
            name: name,
            phoneNumber: phone,
            businessCategory: leadData.business_category || 'כללי'
        });
    }
    
    // Update notification indicator
    if (typeof window.notificationIndicator !== 'undefined') {
        window.notificationIndicator.incrementCounter();
        console.log('Notification indicator updated for new lead');
    }
}

/**
 * Trigger a notification for an updated lead
 * 
 * @param {object} leadData - The lead data
 */
function notifyLeadUpdate(leadData) {
    if (!notificationSystem.initialized) {
        initNotificationSystem();
    }
    
    // Play sound
    playNotificationSound();
    
    const name = leadData.name || 'ליד';
    const phone = leadData.phone_number || leadData.phone || 'מספר לא ידוע';
    
    // Show browser notification
    showBrowserNotification(
        'עדכון ליד במערכת!', 
        `שם: ${name}\nטלפון: ${phone}`
    );
    
    // Show in-app notification
    showAppNotification(
        'עדכון ליד!',
        `ליד עודכן במערכת: ${name}`,
        'info'
    );
}

/**
 * Update notification settings
 * 
 * @param {object} settings - The new settings
 */
function updateNotificationSettings(settings) {
    if (!notificationSystem.initialized) {
        initNotificationSystem();
    }
    
    // Update settings
    if (settings.soundEnabled !== undefined) {
        notificationSystem.soundEnabled = settings.soundEnabled;
    }
    
    if (settings.visualEnabled !== undefined) {
        notificationSystem.visualEnabled = settings.visualEnabled;
    }
    
    if (settings.soundVolume !== undefined) {
        notificationSystem.soundVolume = settings.soundVolume;
        if (notificationSound) {
            notificationSound.volume = settings.soundVolume;
        }
    }
    
    // Save to localStorage
    localStorage.setItem('sms_dashboard_notification_settings', JSON.stringify({
        soundEnabled: notificationSystem.soundEnabled,
        visualEnabled: notificationSystem.visualEnabled,
        soundVolume: notificationSystem.soundVolume
    }));
    
    console.log('Notification settings updated:', notificationSystem);
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initNotificationSystem();
    
    // תיקון לבעיית קלט קפוא
    setTimeout(function() {
        const style = document.createElement('style');
        style.textContent = `
            /* תיקון קריטי לקלט קפוא */
            input, textarea, select, button {
                pointer-events: auto !important;
                opacity: 1 !important;
                cursor: text !important;
            }
            
            button, .btn {
                cursor: pointer !important;
            }
            
            .modal input, .modal textarea, .modal select {
                pointer-events: auto !important;
                opacity: 1 !important;
                cursor: text !important;
            }
        `;
        document.head.appendChild(style);
        
        // תיקון ישיר לכל השדות
        function fixInputs() {
            document.querySelectorAll('input, textarea, select').forEach(function(el) {
                el.style.pointerEvents = 'auto';
                el.style.opacity = '1';
                el.style.cursor = 'text';
                if (el.hasAttribute('readonly') && !el.hasAttribute('data-keep-readonly')) {
                    el.removeAttribute('readonly');
                }
            });
        }
        
        fixInputs();
        
        // הפעל כל 500ms לוודא שהתיקון נשמר
        setInterval(fixInputs, 500);
    }, 100);
});
