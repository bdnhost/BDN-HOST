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
        
        // Bind events after a short delay to ensure other scripts are loaded
        setTimeout(() => {
            this.bindEvents();
        }, 100);
        
        console.log('Notification indicator initialized with counter:', this.messageCounter);
    }

    bindEvents() {
        // Override notification functions immediately
        this.overrideNotificationFunctions();
        
        // Also set up SSE listener to catch notifications directly
        this.setupSSEListener();
        
        // Listen for localStorage changes (for cross-tab synchronization)
        window.addEventListener('storage', (e) => {
            if (e.key === 'messageCounter') {
                this.messageCounter = parseInt(e.newValue, 10) || 0;
                this.updateDisplay();
            }
        });
    }
    
    overrideNotificationFunctions() {
        // Override notification functions immediately
        const originalNotifyNewMessage = window.notifyNewMessage;
        window.notifyNewMessage = (messageData) => {
            console.log('NotificationIndicator: New message received', messageData);
            
            // Call original handler if it exists
            if (originalNotifyNewMessage) {
                originalNotifyNewMessage(messageData);
            }
            
            // Update indicator
            this.incrementCounter();
            
            // Play sound
            this.playNotificationSound();
        };
        
        const originalNotifyNewLead = window.notifyNewLead;
        window.notifyNewLead = (leadData) => {
            console.log('NotificationIndicator: New lead received', leadData);
            
            // Call original handler if it exists
            if (originalNotifyNewLead) {
                originalNotifyNewLead(leadData);
            }
            
            // Update indicator for leads too
            this.incrementCounter();
            
            // Play sound
            this.playNotificationSound();
        };
        
        console.log('NotificationIndicator: Overrode notification functions');
    }
    
    setupSSEListener() {
        // Use simple polling instead of SSE for better reliability on Replit
        setInterval(() => {
            this.pollForNotifications();
        }, 5000); // Check every 5 seconds
        
        console.log('NotificationIndicator: Polling listener set up');
    }
    
    pollForNotifications() {
        // Check for new messages by polling the database directly
        fetch('/api/messages/recent?minutes=10')
            .then(response => response.json())
            .then(data => {
                if (data.success && data.messages && data.messages.length > 0) {
                    console.log('NotificationIndicator: Messages found via polling', data.messages.length, 'messages');
                    
                    // Get the last processed message ID from localStorage
                    const lastProcessedId = localStorage.getItem('lastProcessedMessageId') || '0';
                    const lastId = parseInt(lastProcessedId, 10);
                    
                    // Count new messages
                    const newMessages = data.messages.filter(msg => msg.id > lastId);
                    
                    if (newMessages.length > 0) {
                        console.log(`NotificationIndicator: Found ${newMessages.length} new messages since last check`);
                        
                        // Increment counter for each new message
                        newMessages.forEach(message => {
                            console.log('NotificationIndicator: Processing new message:', message.id, message.content.substring(0, 50));
                            this.incrementCounter();
                        });
                        
                        // Play sound once for all new messages
                        this.playNotificationSound();
                        
                        // Update the last processed message ID
                        const latestMessageId = Math.max(...data.messages.map(msg => msg.id));
                        localStorage.setItem('lastProcessedMessageId', latestMessageId.toString());
                        console.log('NotificationIndicator: Updated last processed message ID to:', latestMessageId);
                    } else {
                        console.log('NotificationIndicator: No new messages found');
                    }
                } else {
                    console.log('NotificationIndicator: No messages returned from API');
                }
            })
            .catch(error => {
                console.error('Error polling for messages:', error);
            });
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
        window.location.href = '/';
    }

    // Public API methods
    test() {
        this.incrementCounter();
        this.playNotificationSound();
    }
}

// Initialize the notification indicator when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    window.notificationIndicator = new NotificationIndicator();
    console.log('Global notification indicator initialized');
});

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