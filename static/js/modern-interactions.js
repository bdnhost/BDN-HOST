/**
 * Modern Interactions - SMS AI Dashboard
 * אינטראקציות מתקדמות לעיצוב Glass Morphism
 */

// אתחול כשהדף נטען
document.addEventListener('DOMContentLoaded', function() {
    initializeModernTheme();
    initializeAnimations();
    initializeInteractions();
    initializeResponsiveFeatures();
});

/**
 * אתחול נושא מודרני
 */
function initializeModernTheme() {
    // הוספת מחלקות CSS דינמיות
    document.body.classList.add('modern-theme');
    
    // המרת כל הכרטיסיות הקיימות לגלאס
    const existingCards = document.querySelectorAll('.card, .panel, .well');
    existingCards.forEach(card => {
        card.classList.add('glass-card');
        card.classList.add('fade-in-up');
    });
    
    // המרת טבלאות
    const tables = document.querySelectorAll('.table');
    tables.forEach(table => {
        if (!table.closest('.table-wrapper')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-wrapper';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
    });
    
    // המרת כפתורים
    const buttons = document.querySelectorAll('.btn:not(.btn-primary):not(.btn-success):not(.btn-warning):not(.btn-danger)');
    buttons.forEach(btn => {
        if (!btn.classList.contains('btn-primary') && 
            !btn.classList.contains('btn-success') && 
            !btn.classList.contains('btn-warning') && 
            !btn.classList.contains('btn-danger')) {
            btn.classList.add('btn-glass');
        }
    });
    
    console.log('✨ Modern theme initialized');
}

/**
 * אתחול אנימציות
 */
function initializeAnimations() {
    // אנימציה של כרטיסיות בכניסה
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in-up');
                observer.unobserve(entry.target);
            }
        });
    });
    
    const animatedElements = document.querySelectorAll('.glass-card, .metric-card');
    animatedElements.forEach(el => observer.observe(el));
    
    // אנימציה של loading states
    addLoadingAnimations();
}

/**
 * הוספת אנימציות טעינה
 */
function addLoadingAnimations() {
    // יצירת spinner אוניברסלי
    window.showSpinner = function(container) {
        const spinner = document.createElement('div');
        spinner.className = 'spinner';
        spinner.id = 'universal-spinner';
        
        if (typeof container === 'string') {
            container = document.querySelector(container);
        }
        
        if (container) {
            container.appendChild(spinner);
        } else {
            document.body.appendChild(spinner);
        }
    };
    
    window.hideSpinner = function() {
        const spinner = document.getElementById('universal-spinner');
        if (spinner) {
            spinner.remove();
        }
    };
}

/**
 * אתחול אינטראקציות
 */
function initializeInteractions() {
    // אפקט hover על כרטיסיות
    const cards = document.querySelectorAll('.glass-card, .metric-card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-5px) scale(1.02)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
    
    // אפקט ripple על כפתורים
    addRippleEffect();
    
    // שיפורי טפסים
    enhanceForms();
    
    // הודעות toast מודרניות
    initializeToast();
}

/**
 * הוספת אפקט ripple לכפתורים
 */
function addRippleEffect() {
    const buttons = document.querySelectorAll('.btn');
    
    buttons.forEach(button => {
        button.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.width = ripple.style.height = size + 'px';
            ripple.style.left = x + 'px';
            ripple.style.top = y + 'px';
            ripple.classList.add('ripple-effect');
            
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
    });
    
    // CSS for ripple effect
    if (!document.getElementById('ripple-styles')) {
        const style = document.createElement('style');
        style.id = 'ripple-styles';
        style.textContent = `
            .btn {
                position: relative;
                overflow: hidden;
            }
            .ripple-effect {
                position: absolute;
                border-radius: 50%;
                background: rgba(255, 255, 255, 0.6);
                transform: scale(0);
                animation: ripple-animation 0.6s ease-out;
                pointer-events: none;
            }
            @keyframes ripple-animation {
                to {
                    transform: scale(4);
                    opacity: 0;
                }
            }
        `;
        document.head.appendChild(style);
    }
}

/**
 * שיפורי טפסים
 */
function enhanceForms() {
    const formControls = document.querySelectorAll('.form-control, .form-select');
    
    formControls.forEach(control => {
        // אפקט focus
        control.addEventListener('focus', function() {
            this.parentElement.classList.add('form-group-focused');
        });
        
        control.addEventListener('blur', function() {
            this.parentElement.classList.remove('form-group-focused');
        });
        
        // Floating labels
        if (control.placeholder && !control.previousElementSibling?.classList.contains('form-label')) {
            const label = document.createElement('label');
            label.className = 'form-label floating-label';
            label.textContent = control.placeholder;
            control.parentNode.insertBefore(label, control);
            control.placeholder = '';
        }
    });
    
    // CSS for enhanced forms
    if (!document.getElementById('form-styles')) {
        const style = document.createElement('style');
        style.id = 'form-styles';
        style.textContent = `
            .form-group-focused .form-label {
                color: #667eea;
                transform: translateY(-2px);
            }
            .floating-label {
                transition: all 0.3s ease;
            }
        `;
        document.head.appendChild(style);
    }
}

/**
 * הודעות toast מודרניות
 */
function initializeToast() {
    // יצירת container לtoasts
    if (!document.getElementById('toast-container')) {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.style.cssText = `
            position: fixed;
            top: 20px;
            left: 20px;
            z-index: 9999;
            pointer-events: none;
        `;
        document.body.appendChild(container);
    }
    
    // פונקציה גלובלית להצגת toast
    window.showToast = function(message, type = 'info', duration = 5000) {
        const toast = document.createElement('div');
        toast.className = `glass-card toast toast-${type}`;
        toast.style.cssText = `
            background: var(--glass-white);
            backdrop-filter: blur(20px);
            margin-bottom: 10px;
            padding: 15px 20px;
            border-radius: 12px;
            box-shadow: var(--shadow-card);
            pointer-events: auto;
            cursor: pointer;
            opacity: 0;
            transform: translateX(-100%);
            transition: all 0.3s ease;
            max-width: 400px;
            border-right: 4px solid var(--primary-color, #667eea);
        `;
        
        const colors = {
            success: '#10b981',
            warning: '#f59e0b',
            danger: '#ef4444',
            info: '#3b82f6'
        };
        
        if (colors[type]) {
            toast.style.borderRightColor = colors[type];
        }
        
        toast.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <i class="fas fa-${getToastIcon(type)}" style="color: ${colors[type] || '#667eea'};"></i>
                <span style="color: var(--text-primary); font-weight: 500;">${message}</span>
                <i class="fas fa-times" style="margin-right: auto; cursor: pointer; opacity: 0.7;" onclick="this.closest('.toast').remove()"></i>
            </div>
        `;
        
        const container = document.getElementById('toast-container');
        container.appendChild(toast);
        
        // אנימציה כניסה
        setTimeout(() => {
            toast.style.opacity = '1';
            toast.style.transform = 'translateX(0)';
        }, 100);
        
        // הסרה אוטומטית
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(-100%)';
            setTimeout(() => toast.remove(), 300);
        }, duration);
        
        // הסרה בקליק
        toast.addEventListener('click', () => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(-100%)';
            setTimeout(() => toast.remove(), 300);
        });
    };
}

/**
 * קבלת אייקון לפי סוג toast
 */
function getToastIcon(type) {
    const icons = {
        success: 'check-circle',
        warning: 'exclamation-triangle', 
        danger: 'times-circle',
        info: 'info-circle'
    };
    return icons[type] || 'info-circle';
}

/**
 * אתחול תכונות רספונסיביות
 */
function initializeResponsiveFeatures() {
    // Mobile menu handling
    const navbarToggle = document.querySelector('.navbar-toggler');
    if (navbarToggle) {
        navbarToggle.addEventListener('click', function() {
            document.body.classList.toggle('mobile-menu-open');
        });
    }
    
    // Responsive table scrolling
    const tables = document.querySelectorAll('.table');
    tables.forEach(table => {
        if (!table.closest('.table-responsive')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
    });
    
    // Touch improvements for mobile
    if ('ontouchstart' in window) {
        document.body.classList.add('touch-device');
    }
}

/**
 * שיפורי נגישות
 */
function enhanceAccessibility() {
    // Focus indicators
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Tab') {
            document.body.classList.add('keyboard-navigation');
        }
    });
    
    document.addEventListener('mousedown', function() {
        document.body.classList.remove('keyboard-navigation');
    });
    
    // ARIA labels for interactive elements
    const interactiveElements = document.querySelectorAll('button, a, input, select, textarea');
    interactiveElements.forEach(element => {
        if (!element.getAttribute('aria-label') && !element.getAttribute('aria-labelledby')) {
            const text = element.textContent || element.value || element.placeholder;
            if (text && text.trim()) {
                element.setAttribute('aria-label', text.trim());
            }
        }
    });
}

// הפעלת שיפורי נגישות
document.addEventListener('DOMContentLoaded', enhanceAccessibility);

/**
 * Utility Functions
 */

// Debounce function for performance
function debounce(func, wait, immediate) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            timeout = null;
            if (!immediate) func(...args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func(...args);
    };
}

// Smooth scrolling utility
window.smoothScrollTo = function(target, duration = 800) {
    const targetElement = typeof target === 'string' ? document.querySelector(target) : target;
    if (!targetElement) return;
    
    const targetPosition = targetElement.getBoundingClientRect().top + window.pageYOffset;
    const startPosition = window.pageYOffset;
    const distance = targetPosition - startPosition;
    let startTime = null;
    
    function animateScroll(currentTime) {
        if (startTime === null) startTime = currentTime;
        const timeElapsed = currentTime - startTime;
        const run = easeInOutQuart(timeElapsed, startPosition, distance, duration);
        window.scrollTo(0, run);
        if (timeElapsed < duration) requestAnimationFrame(animateScroll);
    }
    
    function easeInOutQuart(t, b, c, d) {
        t /= d/2;
        if (t < 1) return c/2*t*t*t*t + b;
        t -= 2;
        return -c/2 * (t*t*t*t - 2) + b;
    }
    
    requestAnimationFrame(animateScroll);
};

console.log('🚀 Modern interactions initialized successfully');