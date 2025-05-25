/**
 * פתרון פשוט לבעיות טפסים קפואים
 */
(function() {
    'use strict';
    
    // מניעת הפעלה כפולה
    if (window.simpleFormFixApplied) return;
    window.simpleFormFixApplied = true;
    
    function applyFormFixes() {
        // הוספת CSS בסיסי לפתרון הבעיה
        const style = document.createElement('style');
        style.textContent = `
            /* תיקון כללי לכל השדות */
            input, textarea, select, button {
                pointer-events: auto !important;
                opacity: 1 !important;
                background-color: var(--bs-body-bg) !important;
                color: var(--bs-body-color) !important;
                border: 1px solid var(--bs-border-color) !important;
            }
            
            /* תיקון לטפסים */
            form {
                pointer-events: auto !important;
            }
            
            /* תיקון למודלים */
            .modal textarea, .modal input, .modal select {
                pointer-events: auto !important;
                opacity: 1 !important;
            }
        `;
        document.head.appendChild(style);
        
        // תיקון ישיר לכל השדות
        setTimeout(() => {
            document.querySelectorAll('input, textarea, select').forEach(element => {
                element.style.pointerEvents = 'auto';
                element.style.opacity = '1';
                if (!element.hasAttribute('readonly') && !element.disabled) {
                    element.removeAttribute('readonly');
                }
            });
        }, 100);
    }
    
    // הפעלה מיידית
    applyFormFixes();
    
    // הפעלה חוזרת כשהדף נטען
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', applyFormFixes);
    }
    
    // הפעלה נוספת אחרי טעינה מלאה
    window.addEventListener('load', () => {
        setTimeout(applyFormFixes, 200);
    });
})();