/**
 * Popup Notification System with Sound Alerts
 * מערכת התראות פופאפ עם צלילי התראה
 */

class PopupNotificationSystem {
    constructor() {
        this.initialized = false;
        this.audioContext = null;
        this.notificationQueue = [];
        this.currentNotification = null;
        this.settings = {
            soundEnabled: true,
            autoHide: true,
            autoHideDelay: 5000,
            maxNotifications: 3
        };
        
        this.init();
    }

    init() {
        if (this.initialized) return;
        
        this.createNotificationContainer();
        this.setupAudioContext();
        this.bindEvents();
        this.initialized = true;
        
        console.log('Popup notification system initialized');
    }

    createNotificationContainer() {
        // Create notification container if it doesn't exist
        if (!document.getElementById('notification-container')) {
            const container = document.createElement('div');
            container.id = 'notification-container';
            container.innerHTML = `
                <style>
                    #notification-container {
                        position: fixed;
                        top: 20px;
                        right: 20px;
                        z-index: 9999;
                        max-width: 400px;
                        direction: rtl;
                    }
                    
                    .popup-notification {
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white;
                        padding: 20px;
                        border-radius: 12px;
                        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
                        margin-bottom: 10px;
                        transform: translateX(120%);
                        opacity: 0;
                        transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55);
                        border: 2px solid rgba(255,255,255,0.1);
                        backdrop-filter: blur(10px);
                        position: relative;
                        overflow: hidden;
                    }
                    
                    .popup-notification.show {
                        transform: translateX(0);
                        opacity: 1;
                    }
                    
                    .popup-notification::before {
                        content: '';
                        position: absolute;
                        top: 0;
                        left: 0;
                        right: 0;
                        height: 4px;
                        background: linear-gradient(90deg, #ffd700, #ffed4e);
                        animation: pulse 2s infinite;
                    }
                    
                    @keyframes pulse {
                        0%, 100% { opacity: 1; }
                        50% { opacity: 0.5; }
                    }
                    
                    .notification-header {
                        display: flex;
                        align-items: center;
                        margin-bottom: 10px;
                    }
                    
                    .notification-icon {
                        width: 24px;
                        height: 24px;
                        margin-left: 10px;
                        fill: currentColor;
                    }
                    
                    .notification-title {
                        font-weight: bold;
                        font-size: 16px;
                        flex: 1;
                    }
                    
                    .notification-close {
                        background: none;
                        border: none;
                        color: white;
                        cursor: pointer;
                        font-size: 20px;
                        padding: 0;
                        width: 24px;
                        height: 24px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        opacity: 0.7;
                        transition: opacity 0.2s;
                    }
                    
                    .notification-close:hover {
                        opacity: 1;
                    }
                    
                    .notification-body {
                        font-size: 14px;
                        line-height: 1.4;
                        margin-bottom: 10px;
                    }
                    
                    .notification-meta {
                        display: flex;
                        justify-content: space-between;
                        font-size: 12px;
                        opacity: 0.8;
                    }
                    
                    .notification-actions {
                        margin-top: 15px;
                        display: flex;
                        gap: 10px;
                    }
                    
                    .notification-btn {
                        padding: 8px 16px;
                        background: rgba(255,255,255,0.2);
                        border: 1px solid rgba(255,255,255,0.3);
                        color: white;
                        border-radius: 6px;
                        cursor: pointer;
                        font-size: 12px;
                        transition: background 0.2s;
                    }
                    
                    .notification-btn:hover {
                        background: rgba(255,255,255,0.3);
                    }
                    
                    .notification-urgent {
                        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
                        animation: shake 0.5s infinite;
                    }
                    
                    @keyframes shake {
                        0%, 100% { transform: translateX(0); }
                        25% { transform: translateX(-5px); }
                        75% { transform: translateX(5px); }
                    }
                    
                    .notification-sms {
                        background: linear-gradient(135deg, #4ecdc4 0%, #44a08d 100%);
                    }
                    
                    .notification-lead {
                        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    }
                    
                    .notification-system {
                        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                    }
                </style>
            `;
            document.body.appendChild(container);
        }
    }

    setupAudioContext() {
        try {
            // Create audio context for notification sounds
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        } catch (e) {
            console.warn('Audio context not supported:', e);
        }
    }

    playNotificationSound(type = 'default') {
        if (!this.settings.soundEnabled || !this.audioContext) return;

        try {
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);
            
            // Different sounds for different notification types
            switch(type) {
                case 'urgent':
                    // Urgent: High-pitched double beep
                    oscillator.frequency.setValueAtTime(880, this.audioContext.currentTime);
                    oscillator.frequency.setValueAtTime(1100, this.audioContext.currentTime + 0.1);
                    gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
                    gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.3);
                    oscillator.start();
                    oscillator.stop(this.audioContext.currentTime + 0.3);
                    break;
                    
                case 'sms':
                    // SMS: Pleasant notification tone
                    oscillator.frequency.setValueAtTime(523.25, this.audioContext.currentTime); // C5
                    oscillator.frequency.setValueAtTime(659.25, this.audioContext.currentTime + 0.1); // E5
                    oscillator.frequency.setValueAtTime(783.99, this.audioContext.currentTime + 0.2); // G5
                    gainNode.gain.setValueAtTime(0.2, this.audioContext.currentTime);
                    gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.4);
                    oscillator.start();
                    oscillator.stop(this.audioContext.currentTime + 0.4);
                    break;
                    
                default:
                    // Default: Simple beep
                    oscillator.frequency.setValueAtTime(800, this.audioContext.currentTime);
                    gainNode.gain.setValueAtTime(0.2, this.audioContext.currentTime);
                    gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.2);
                    oscillator.start();
                    oscillator.stop(this.audioContext.currentTime + 0.2);
                    break;
            }
        } catch (e) {
            console.warn('Could not play notification sound:', e);
        }
    }

    showNotification(options) {
        const notification = {
            id: Date.now() + Math.random(),
            title: options.title || 'התראה חדשה',
            message: options.message || '',
            type: options.type || 'default',
            phoneNumber: options.phoneNumber || '',
            timestamp: new Date(),
            urgent: options.urgent || false,
            actions: options.actions || [],
            autoHide: options.autoHide !== false,
            ...options
        };

        this.notificationQueue.push(notification);
        this.processQueue();
        this.playNotificationSound(notification.type);
        
        // Log notification
        console.log('New notification:', notification);
        
        return notification.id;
    }

    processQueue() {
        if (this.notificationQueue.length === 0) return;
        
        // Remove old notifications if queue is too long
        while (this.notificationQueue.length > this.settings.maxNotifications) {
            this.notificationQueue.shift();
        }
        
        // Show next notification
        const notification = this.notificationQueue.shift();
        this.displayNotification(notification);
    }

    displayNotification(notification) {
        const container = document.getElementById('notification-container');
        if (!container) return;

        const notificationEl = document.createElement('div');
        notificationEl.className = `popup-notification notification-${notification.type}`;
        if (notification.urgent) notificationEl.classList.add('notification-urgent');
        
        notificationEl.innerHTML = `
            <div class="notification-header">
                <svg class="notification-icon" viewBox="0 0 24 24">
                    ${this.getIconSVG(notification.type)}
                </svg>
                <div class="notification-title">${notification.title}</div>
                <button class="notification-close" onclick="popupNotifications.hideNotification('${notification.id}')">&times;</button>
            </div>
            <div class="notification-body">${notification.message}</div>
            <div class="notification-meta">
                <span>${notification.phoneNumber}</span>
                <span>${this.formatTime(notification.timestamp)}</span>
            </div>
            ${notification.actions.length > 0 ? `
                <div class="notification-actions">
                    ${notification.actions.map(action => `
                        <button class="notification-btn" onclick="${action.onClick}">
                            ${action.text}
                        </button>
                    `).join('')}
                </div>
            ` : ''}
        `;
        
        notificationEl.id = `notification-${notification.id}`;
        container.appendChild(notificationEl);
        
        // Show notification with animation
        setTimeout(() => {
            notificationEl.classList.add('show');
        }, 100);
        
        // Auto-hide if enabled
        if (notification.autoHide && this.settings.autoHide) {
            setTimeout(() => {
                this.hideNotification(notification.id);
            }, this.settings.autoHideDelay);
        }
    }

    hideNotification(notificationId) {
        const notificationEl = document.getElementById(`notification-${notificationId}`);
        if (notificationEl) {
            notificationEl.classList.remove('show');
            setTimeout(() => {
                notificationEl.remove();
                this.processQueue(); // Process next notification if any
            }, 400);
        }
    }

    getIconSVG(type) {
        switch(type) {
            case 'sms':
                return `<path d="M20 2H4c-1.1 0-1.99.9-1.99 2L2 22l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-2 12H6v-2h12v2zm0-3H6V9h12v2zm0-3H6V6h12v2z"/>`;
            case 'urgent':
                return `<path d="M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z"/>`;
            case 'lead':
                return `<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>`;
            default:
                return `<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/>`;
        }
    }

    formatTime(date) {
        return date.toLocaleTimeString('he-IL', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
    }

    bindEvents() {
        // Request permission for notifications
        if ('Notification' in window) {
            if (Notification.permission === 'default') {
                Notification.requestPermission();
            }
        }
        
        // Resume audio context on user interaction
        document.addEventListener('click', () => {
            if (this.audioContext && this.audioContext.state === 'suspended') {
                this.audioContext.resume();
            }
        }, { once: true });
    }

    // Public methods for external use
    showSMSNotification(message, phoneNumber) {
        return this.showNotification({
            title: 'הודעה חדשה התקבלה',
            message: message,
            phoneNumber: phoneNumber,
            type: 'sms',
            actions: [
                {
                    text: 'צפה בהודעה',
                    onClick: `window.location.href = '/?phone=${phoneNumber}'`
                }
            ]
        });
    }

    showUrgentNotification(message, phoneNumber) {
        return this.showNotification({
            title: 'הודעה דחופה!',
            message: message,
            phoneNumber: phoneNumber,
            type: 'urgent',
            urgent: true,
            autoHide: false,
            actions: [
                {
                    text: 'טפל עכשיו',
                    onClick: `window.location.href = '/?phone=${phoneNumber}'`
                }
            ]
        });
    }

    showLeadNotification(leadInfo) {
        return this.showNotification({
            title: 'ליד חדש נוצר',
            message: `${leadInfo.name} - ${leadInfo.businessCategory}`,
            phoneNumber: leadInfo.phoneNumber,
            type: 'lead',
            actions: [
                {
                    text: 'צפה בליד',
                    onClick: `window.location.href = '/leads'`
                }
            ]
        });
    }

    toggleSound() {
        this.settings.soundEnabled = !this.settings.soundEnabled;
        localStorage.setItem('notification_sound', this.settings.soundEnabled);
    }

    toggleAutoHide() {
        this.settings.autoHide = !this.settings.autoHide;
        localStorage.setItem('notification_autohide', this.settings.autoHide);
    }

    clearAll() {
        const container = document.getElementById('notification-container');
        if (container) {
            container.querySelectorAll('.popup-notification').forEach(el => el.remove());
        }
        this.notificationQueue = [];
    }
}

// Initialize the notification system
window.popupNotifications = new PopupNotificationSystem();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PopupNotificationSystem;
}