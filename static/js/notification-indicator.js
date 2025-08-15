/**
 * Notification Indicator System
 * מערכת מחוון התראות להודעות חדשות
 */

class NotificationIndicator {
    constructor() {
        this.messageCounter = 0;
        this.notifications = [];
        this.popupOpen = false;
        this.init();
    }

    init() {
        // Initialize counter from localStorage if available
        const savedCounter = localStorage.getItem('messageCounter');
        if (savedCounter) {
            this.messageCounter = parseInt(savedCounter, 10) || 0;
        }
        
        // Reset the last processed message ID to allow new messages to be detected
        // This ensures that when the app loads, it will detect recent messages as new
        const currentTime = Date.now();
        const lastResetTime = localStorage.getItem('lastResetTime') || '0';
        const timeSinceReset = currentTime - parseInt(lastResetTime, 10);
        
        // Reset every 30 minutes to ensure fresh detection
        if (timeSinceReset > 30 * 60 * 1000) {
            localStorage.removeItem('lastProcessedMessageId');
            localStorage.setItem('lastResetTime', currentTime.toString());
            console.log('NotificationIndicator: Reset detection system for fresh message tracking');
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
        
        // Close popup when clicking outside
        document.addEventListener('click', (e) => {
            if (this.popupOpen) {
                const popup = document.getElementById('notification-popup');
                const indicator = document.getElementById('new-message-indicator');
                
                if (popup && indicator && popup.contains && indicator.contains && 
                    !popup.contains(e.target) && !indicator.contains(e.target)) {
                    this.closePopup();
                }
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
            .then(response => {
                // Check if we're redirected to login (unauthenticated)
                if (response.url.includes('/login')) {
                    console.log('NotificationIndicator: User not authenticated, stopping polling');
                    return { success: false, not_authenticated: true };
                }
                return response.json();
            })
            .then(data => {
                // Stop polling if user is not authenticated
                if (data.not_authenticated) {
                    console.log('NotificationIndicator: User not authenticated, stopping further requests');
                    return;
                }
                
                if (data.success && data.messages && data.messages.length > 0) {
                    console.log('NotificationIndicator: Messages found via polling', data.messages.length, 'messages');
                    
                    // Get the last processed message ID from localStorage
                    const lastProcessedId = localStorage.getItem('lastProcessedMessageId') || '0';
                    const lastId = parseInt(lastProcessedId, 10);
                    
                    console.log('NotificationIndicator: Last processed ID:', lastId);
                    console.log('NotificationIndicator: Message IDs from API:', data.messages.map(msg => msg.id));
                    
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
                        
                        // Update the dashboard messages if we're on the dashboard
                        this.updateDashboardMessages(newMessages);
                        
                        // Update the last processed message ID
                        const latestMessageId = Math.max(...data.messages.map(msg => msg.id));
                        localStorage.setItem('lastProcessedMessageId', latestMessageId.toString());
                        console.log('NotificationIndicator: Updated last processed message ID to:', latestMessageId);
                    } else {
                        console.log('NotificationIndicator: No new messages found');
                        console.log('NotificationIndicator: All message IDs are <= lastId:', lastId);
                    }
                } else {
                    // Check if we have a not_authenticated flag
                    if (!data.not_authenticated) {
                        // Only log when we're authenticated but have no messages
                        // This reduces console noise when not logged in
                        console.log('NotificationIndicator: No messages returned from authenticated API call');
                    }
                }
            })
            .catch(error => {
                console.error('Error polling for messages:', error);
            });
    }

    updateDashboardMessages(newMessages) {
        // Update the dashboard messages teaser if we're on the dashboard
        const messagesContent = document.getElementById('dashboard-messages-content');
        if (!messagesContent) {
            console.log('NotificationIndicator: Not on dashboard, skipping message update');
            return;
        }
        
        console.log('NotificationIndicator: Updating dashboard messages with', newMessages.length, 'new messages');
        
        // Check if we have messages to show
        if (newMessages.length === 0) {
            console.log('NotificationIndicator: No new messages to update in dashboard');
            return;
        }
        
        // Add new messages to the top
        newMessages.forEach(message => {
            const messageElement = this.createMessageElement(message);
            messagesContent.insertBefore(messageElement, messagesContent.firstChild);
        });
        
        // Remove old messages to keep only the latest 5
        const allMessages = messagesContent.querySelectorAll('.d-flex.mb-4.align-items-start');
        if (allMessages.length > 5) {
            for (let i = 5; i < allMessages.length; i++) {
                allMessages[i].remove();
            }
        }
        
        // Re-initialize feather icons for new elements
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
        
        console.log('NotificationIndicator: Dashboard messages updated successfully');
    }

    createMessageElement(message) {
        // Create the message element HTML
        const messageDiv = document.createElement('div');
        messageDiv.className = 'd-flex mb-4 align-items-start animate-fade-in';
        messageDiv.style.animationDelay = '0s';
        
        // Format timestamp
        const messageTime = new Date(message.timestamp);
        const timeString = messageTime.toLocaleTimeString('he-IL', { 
            hour: '2-digit', 
            minute: '2-digit', 
            second: '2-digit' 
        });
        
        messageDiv.innerHTML = `
            <div class="flex-shrink-0">
                <div class="message-sender-icon ${message.direction === 'inbound' ? 'bg-success' : 'bg-primary'} text-white rounded-circle d-flex align-items-center justify-content-center" style="width: 42px; height: 42px;">
                    <i data-feather="${message.direction === 'inbound' ? 'user' : 'send'}" style="width: 18px; height: 18px;"></i>
                </div>
            </div>
            <div class="flex-grow-1 ms-3">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <h6 class="mb-0">${message.sender}</h6>
                    <small class="text-white-50">${timeString}</small>
                </div>
                <p class="mb-0 text-white-50">${message.content.length > 100 ? message.content.substring(0, 100) + '...' : message.content}</p>
                <div class="d-flex justify-content-end mt-2">
                    <a href="/messages" class="btn btn-sm btn-primary d-flex justify-content-center gap-1">הצג שיחה</a>
                </div>
            </div>
        `;
        
        return messageDiv;
    }

    updateDisplay() {
        const indicator = document.getElementById('new-message-indicator');
        const counter = document.getElementById('message-counter');
        
        // Check if elements exist and have classList before accessing them
        if (indicator && indicator.classList && counter && counter.classList) {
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
        localStorage.setItem('messageCounter', '0');
        
        // Also reset the last processed message ID to the latest message
        fetch('/api/messages/recent?minutes=1')
            .then(response => response.json())
            .then(data => {
                if (data.success && data.messages && data.messages.length > 0) {
                    const latestMessageId = Math.max(...data.messages.map(msg => msg.id));
                    localStorage.setItem('lastProcessedMessageId', latestMessageId.toString());
                    console.log('NotificationIndicator: Reset and updated last processed message ID to:', latestMessageId);
                }
            })
            .catch(error => {
                console.error('Error updating last processed message ID:', error);
            });
        
        this.updateDisplay();
        console.log('Message counter reset to 0');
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
        console.log('Notification indicator clicked');
        
        // Reset counter when clicking on the indicator
        this.resetCounter();
        
        if (this.popupOpen) {
            this.closePopup();
        } else {
            this.showPopup();
        }
    }
    
    showPopup() {
        console.log('Showing notification popup');
        
        // Fetch recent messages for popup
        this.fetchRecentMessages();
        
        const popup = document.getElementById('notification-popup');
        if (popup && popup.classList && popup.style) {
            popup.style.display = 'block';
            setTimeout(() => {
                if (popup && popup.classList) {
                    popup.classList.add('show');
                }
            }, 10);
            this.popupOpen = true;
        }
    }
    
    closePopup() {
        console.log('Closing notification popup');
        
        const popup = document.getElementById('notification-popup');
        if (popup && popup.classList && popup.style) {
            popup.classList.remove('show');
            setTimeout(() => {
                if (popup && popup.style) {
                    popup.style.display = 'none';
                }
            }, 300);
            this.popupOpen = false;
        }
    }
    
    fetchRecentMessages() {
        fetch('/api/messages/recent?limit=10')
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.updatePopupContent(data.messages);
                }
            })
            .catch(error => {
                console.error('Error fetching recent messages:', error);
            });
    }
    
    updatePopupContent(messages) {
        const notificationList = document.getElementById('notification-list');
        if (!notificationList) return;
        
        notificationList.innerHTML = '';
        
        if (messages.length === 0) {
            notificationList.innerHTML = '<div class="text-center text-muted py-3">אין הודעות חדשות</div>';
            return;
        }
        
        messages.forEach(message => {
            const item = document.createElement('div');
            item.className = 'notification-item';
            item.onclick = () => this.goToMessage(message.id);
            
            const timeStr = new Date(message.created_at).toLocaleString('he-IL');
            const content = message.content.substring(0, 60) + (message.content.length > 60 ? '...' : '');
            
            item.innerHTML = `
                <div class="notification-time">${timeStr}</div>
                <div class="notification-sender">${message.sender}</div>
                <div class="notification-message">${content}</div>
            `;
            
            notificationList.appendChild(item);
        });
    }
    
    goToMessage(messageId) {
        this.closePopup();
        window.location.href = `/messages?highlight=${messageId}`;
    }
    
    markAllAsRead() {
        // Reset counter
        this.resetCounter();
        
        // Close popup
        this.closePopup();
        
        console.log('All notifications marked as read');
    }
    
    goToMessages() {
        this.closePopup();
        window.location.href = '/messages';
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