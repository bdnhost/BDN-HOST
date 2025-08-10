/*
Top Navigation Enhancement Script
עיצוב תפריט ניווט עליון מתקדם עם טולטיפים ואנימציות
*/

document.addEventListener('DOMContentLoaded', function() {
    initTopNavigation();
});

function initTopNavigation() {
    // Enhanced tooltips for navigation icons
    const navIcons = document.querySelectorAll('.nav-icon[data-tooltip]');
    
    navIcons.forEach(icon => {
        // Enhanced hover effects
        icon.addEventListener('mouseenter', function() {
            this.style.position = 'relative';
            
            // Add ripple effect
            if (!this.querySelector('.ripple')) {
                const ripple = document.createElement('span');
                ripple.className = 'ripple';
                this.appendChild(ripple);
            }
        });
        
        icon.addEventListener('mouseleave', function() {
            // Remove ripple after animation
            setTimeout(() => {
                const ripple = this.querySelector('.ripple');
                if (ripple) {
                    ripple.remove();
                }
            }, 300);
        });
    });

    // Active navigation state management
    updateActiveNavigation();
    
    // Mobile navigation improvements
    optimizeForMobile();
    
    // Add smooth scrolling for mobile nav icons
    addSmoothScrolling();
}

function updateActiveNavigation() {
    const currentPath = window.location.pathname;
    const navIcons = document.querySelectorAll('.nav-icon');
    
    navIcons.forEach(icon => {
        icon.classList.remove('active');
        
        const href = icon.getAttribute('href');
        if (href) {
            // Exact match for home page
            if (currentPath === '/' && href === '/') {
                icon.classList.add('active');
            }
            // Prefix match for other pages
            else if (href !== '/' && currentPath.startsWith(href)) {
                icon.classList.add('active');
            }
            // Special cases
            else if (href.includes('smart-lead-generator') && currentPath.includes('smart-lead')) {
                icon.classList.add('active');
            }
            else if (href.includes('autonomous') && currentPath.includes('autonomous')) {
                icon.classList.add('active');
            }
        }
    });
}

function optimizeForMobile() {
    if (window.innerWidth <= 768) {
        const navIconsContainer = document.querySelector('.nav-icons');
        if (navIconsContainer) {
            // Enable horizontal scroll with smooth behavior
            navIconsContainer.style.overflowX = 'auto';
            navIconsContainer.style.scrollBehavior = 'smooth';
            navIconsContainer.style.webkitOverflowScrolling = 'touch';
            
            // Hide scrollbar but keep functionality
            navIconsContainer.style.scrollbarWidth = 'none';
            navIconsContainer.style.msOverflowStyle = 'none';
        }
    }
}

function addSmoothScrolling() {
    const navIconsContainer = document.querySelector('.nav-icons');
    if (!navIconsContainer) return;
    
    // Add scroll indicators for mobile
    if (window.innerWidth <= 768) {
        const scrollIndicator = document.createElement('div');
        scrollIndicator.className = 'scroll-indicator';
        scrollIndicator.innerHTML = '<i class="fas fa-chevron-left"></i>';
        scrollIndicator.style.cssText = `
            position: absolute;
            right: 10px;
            top: 50%;
            transform: translateY(-50%);
            background: rgba(255, 255, 255, 0.8);
            border-radius: 50%;
            width: 30px;
            height: 30px;
            display: flex;
            align-items: center;
            justify-content: center;
            pointer-events: none;
            opacity: 0;
            transition: opacity 0.3s ease;
            z-index: 1001;
        `;
        
        // Show indicator when there's content to scroll
        navIconsContainer.addEventListener('scroll', function() {
            const canScrollLeft = this.scrollLeft > 0;
            const canScrollRight = this.scrollLeft < (this.scrollWidth - this.clientWidth);
            
            if (canScrollLeft || canScrollRight) {
                scrollIndicator.style.opacity = '1';
                setTimeout(() => {
                    scrollIndicator.style.opacity = '0';
                }, 2000);
            }
        });
        
        navIconsContainer.parentNode.style.position = 'relative';
        navIconsContainer.parentNode.appendChild(scrollIndicator);
    }
}

// Update navigation on route changes (for SPAs)
window.addEventListener('popstate', updateActiveNavigation);

// Notification badge animation
function animateNotificationBadge() {
    const badges = document.querySelectorAll('.notification-badge');
    badges.forEach(badge => {
        badge.style.animation = 'pulse 1s ease-in-out';
        setTimeout(() => {
            badge.style.animation = '';
        }, 1000);
    });
}

// Export for global use
window.topNavigation = {
    updateActive: updateActiveNavigation,
    animateBadge: animateNotificationBadge
};