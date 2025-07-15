/**
 * Notification Indicator System
 * מערכת מחוון התראות להודעות חדשות
 */

class NotificationIndicator {
    constructor() {
        this.messageCounter = 0;
        this.init();
    }

    init() {
        // Initialize counter from localStorage if available
        const savedCounter = localStorage.getItem('messageCounter');
        if (savedCounter) {
            this.messageCounter = parseInt(savedCounter, 10) || 0;
        }
        
        // Update display
        this.updateDisplay();
        
        // Bind events
        this.bindEvents();
        
        console.log('Notification indicator initialized with counter:', this.messageCounter);
    }

    bindEvents() {
        // Listen for new message events
        if (typeof window.notifyNewMessage === 'function') {
            const originalNotifyNewMessage = window.notifyNewMessage;
            window.notifyNewMessage = (messageData) => {
                // Call original handler
                originalNotifyNewMessage(messageData);
                
                // Update indicator
                this.incrementCounter();
                
                // Play sound
                this.playNotificationSound();
            };
        }
        
        // Listen for new lead events
        if (typeof window.notifyNewLead === 'function') {
            const originalNotifyNewLead = window.notifyNewLead;
            window.notifyNewLead = (leadData) => {
                // Call original handler
                originalNotifyNewLead(leadData);
                
                // Update indicator for leads too
                this.incrementCounter();
                
                // Play sound
                this.playNotificationSound();
            };
        }
    }

    updateDisplay() {
        const indicator = document.getElementById('new-message-indicator');
        const counter = document.getElementById('message-counter');
        
        if (indicator && counter) {
            counter.textContent = this.messageCounter;
            
            if (this.messageCounter > 0) {
                indicator.classList.add('active');
                counter.classList.remove('zero');
            } else {
                indicator.classList.remove('active');
                counter.classList.add('zero');
            }
        }
        
        // Save to localStorage
        localStorage.setItem('messageCounter', this.messageCounter.toString());
    }

    incrementCounter() {
        this.messageCounter++;
        this.updateDisplay();
        console.log('Message counter incremented to:', this.messageCounter);
    }

    resetCounter() {
        this.messageCounter = 0;
        this.updateDisplay();
        console.log('Message counter reset');
    }

    setCounter(count) {
        this.messageCounter = Math.max(0, count);
        this.updateDisplay();
    }

    playNotificationSound() {
        // Try to use popup notification sound system
        if (typeof popupNotifications !== 'undefined' && popupNotifications.playNotificationSound) {
            popupNotifications.playNotificationSound('sms');
            return;
        }
        
        // Fallback to simple audio context sound
        try {
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const oscillator = audioContext.createOscillator();
            const gainNode = audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(audioContext.destination);
            
            oscillator.frequency.setValueAtTime(523.25, audioContext.currentTime); // C5
            oscillator.frequency.setValueAtTime(659.25, audioContext.currentTime + 0.1); // E5
            gainNode.gain.setValueAtTime(0.2, audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.3);
            
            oscillator.start();
            oscillator.stop(audioContext.currentTime + 0.3);
        } catch (e) {
            console.warn('Could not play notification sound:', e);
        }
    }

    handleClick() {
        this.resetCounter();
        window.location.href = '/messages';
    }

    // Public API methods
    test() {
        this.incrementCounter();
        this.playNotificationSound();
    }
}

// Initialize the notification indicator
window.notificationIndicator = new NotificationIndicator();

// Global functions for backward compatibility
window.handleNotificationClick = function() {
    window.notificationIndicator.handleClick();
};

window.testNotificationIndicator = function() {
    window.notificationIndicator.test();
};

window.resetMessageCounter = function() {
    window.notificationIndicator.resetCounter();
};

window.incrementMessageCounter = function() {
    window.notificationIndicator.incrementCounter();
};

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = NotificationIndicator;
}