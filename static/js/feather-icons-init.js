/**
 * Feather Icons Global Initialization
 * מבטיח טעינה נכונה של אייקוני Feather Icons בכל האפליקציה
 */

(function() {
    'use strict';
    
    // מעקב אחר ניסיונות הטעינה
    let initAttempts = 0;
    const maxAttempts = 10;
    
    /**
     * פונקציה לאתחול אייקוני Feather Icons
     */
    function initializeFeatherIcons() {
        if (typeof feather === 'undefined') {
            console.warn('⚠️ Feather Icons library not loaded yet, attempt:', initAttempts + 1);
            return false;
        }
        
        try {
            // החלפת כל האייקונים
            feather.replace();
            
            // בדיקה אם יש אייקונים שלא נטענו
            const missingIcons = document.querySelectorAll('[data-feather]:empty, [data-feather]:not(:has(svg))');
            if (missingIcons.length > 0) {
                console.log('🔄 Re-initializing', missingIcons.length, 'missing icons');
                
                // ניסיון חוזר לאייקונים חסרים
                setTimeout(() => {
                    feather.replace();
                    
                    // בדיקה אחרונה
                    const stillMissing = document.querySelectorAll('[data-feather]:empty, [data-feather]:not(:has(svg))');
                    if (stillMissing.length > 0) {
                        console.warn('❌ Some icons still missing:', stillMissing.length);
                        addFallbackIcons(stillMissing);
                    } else {
                        console.log('✅ All Feather icons loaded successfully');
                    }
                }, 300);
            } else {
                console.log('✅ All Feather icons loaded successfully');
            }
            
            return true;
        } catch (error) {
            console.error('❌ Error initializing Feather icons:', error);
            return false;
        }
    }
    
    /**
     * הוספת אייקונים חלופיים עבור אייקונים שלא נטענו
     */
    function addFallbackIcons(missingElements) {
        const fallbackIcons = {
            'download': '⬇️',
            'upload': '⬆️',
            'list': '📋',
            'grid': '⊞',
            'home': '🏠',
            'code': '💻',
            'book': '📚',
            'trash-2': '🗑️',
            'trash': '🗑️',
            'x': '✖️',
            'message-square': '💬',
            'reply': '↩️',
            'check-circle': '✅',
            'corner-up-right': '↗️',
            'user-plus': '👤+',
            'plus': '➕',
            'users': '👥',
            'filter': '🔍',
            'edit': '✏️',
            'plus-circle': '⊕',
            'send': '📤',
            'phone': '📞',
            'mail': '📧',
            'settings': '⚙️',
            'calendar': '📅',
            'clock': '🕐',
            'file-text': '📄',
            'shopping-cart': '🛒',
            'package': '📦',
            'credit-card': '💳',
            'layers': '📚',
            'globe': '🌐',
            'link': '🔗',
            'key': '🔑',
            'bar-chart-2': '📊',
            'user': '👤',
            'cpu': '🖥️',
            'briefcase': '💼',
            'target': '🎯',
            'message-circle': '💬',
            'chevron-down': '▼'
        };
        
        missingElements.forEach(element => {
            const iconName = element.getAttribute('data-feather');
            const fallback = fallbackIcons[iconName] || '●';
            element.innerHTML = `<span style="font-size: 14px;">${fallback}</span>`;
            element.setAttribute('title', `Icon: ${iconName}`);
        });
    }
    
    /**
     * ניסיון אתחול עם חזרות
     */
    function attemptInitialization() {
        initAttempts++;
        
        if (initializeFeatherIcons()) {
            console.log('🎉 Feather Icons initialization completed successfully');
            return;
        }
        
        if (initAttempts < maxAttempts) {
            const delay = Math.min(100 * initAttempts, 1000);
            setTimeout(attemptInitialization, delay);
        } else {
            console.error('❌ Failed to initialize Feather Icons after', maxAttempts, 'attempts');
            // הוספת אייקונים חלופיים לכל האייקונים החסרים
            const allMissing = document.querySelectorAll('[data-feather]');
            addFallbackIcons(allMissing);
        }
    }
    
    /**
     * אתחול כאשר הדף נטען
     */
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', attemptInitialization);
    } else {
        attemptInitialization();
    }
    
    /**
     * פונקציה גלובלית לאתחול מחדש (לשימוש בתוכן דינמי)
     */
    window.reinitializeFeatherIcons = function() {
        if (typeof feather !== 'undefined') {
            feather.replace();
            console.log('🔄 Feather icons re-initialized');
        }
    };
    
})();