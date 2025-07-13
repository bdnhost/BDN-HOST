/**
 * פתרון מקיף לבעיות קלט במודלים
 * 
 * קובץ זה מתמקד בפתרון בעיות במודלים הקופצים ובטפסים שלהם
 * כולל תיקון לשדות קלט, כפתורים, ובחירות שנקפאים
 */

(function() {
    'use strict';
    
    // מנע הפעלה כפולה
    if (window.modalFixApplied) return;
    window.modalFixApplied = true;
    
    console.log('Modal fix initialization...');
    
    // CSS לתיקון מודלים
    const modalFixCSS = `
        /* תיקון מודלים - הכרח מוחלט */
        .modal, .modal-dialog, .modal-content, .modal-body, .modal-footer, .modal-header {
            pointer-events: auto !important;
            opacity: 1 !important;
            z-index: 1050 !important;
        }
        
        /* תיקון לכל השדות במודלים */
        .modal input, .modal textarea, .modal select, .modal button,
        .modal .form-control, .modal .form-select, .modal .form-check-input {
            pointer-events: auto !important;
            opacity: 1 !important;
            background-color: var(--bs-body-bg) !important;
            color: var(--bs-body-color) !important;
            border: 1px solid var(--bs-border-color) !important;
            cursor: text !important;
            -webkit-user-select: text !important;
            -moz-user-select: text !important;
            user-select: text !important;
            position: relative !important;
            z-index: 1060 !important;
        }
        
        /* תיקון מיוחד לטקסטאריאות במודלים */
        .modal textarea {
            resize: vertical !important;
            cursor: text !important;
            min-height: 100px !important;
        }
        
        /* תיקון לכפתורים במודלים */
        .modal button, .modal .btn, .modal input[type="submit"], .modal input[type="button"] {
            pointer-events: auto !important;
            cursor: pointer !important;
            opacity: 1 !important;
            z-index: 1060 !important;
        }
        
        /* תיקון למודלים ספציפיים */
        #sendBulkSmsModal, #sendBulkSmsModal * {
            pointer-events: auto !important;
            opacity: 1 !important;
        }
        
        #sendBulkSmsModal input, #sendBulkSmsModal textarea, #sendBulkSmsModal select {
            background-color: var(--bs-body-bg) !important;
            color: var(--bs-body-color) !important;
            border: 1px solid var(--bs-border-color) !important;
            cursor: text !important;
            pointer-events: auto !important;
            opacity: 1 !important;
        }
        
        /* תיקון לחלונות קופצים אחרים */
        .popup, .dropdown-menu, .offcanvas {
            pointer-events: auto !important;
            opacity: 1 !important;
        }
        
        .popup input, .popup textarea, .popup select,
        .dropdown-menu input, .dropdown-menu textarea, .dropdown-menu select,
        .offcanvas input, .offcanvas textarea, .offcanvas select {
            pointer-events: auto !important;
            opacity: 1 !important;
            cursor: text !important;
        }
        
        /* תיקון לאלמנטים עם data-bs-toggle */
        [data-bs-toggle] {
            pointer-events: auto !important;
            cursor: pointer !important;
        }
        
        /* תיקון לפוקוס */
        .modal input:focus, .modal textarea:focus, .modal select:focus {
            outline: 2px solid var(--bs-primary) !important;
            outline-offset: 2px !important;
        }
        
        /* וידוא שהרקע של המודל לא מפריע */
        .modal-backdrop {
            pointer-events: none !important;
        }
        
        /* תיקון לאלמנטים דינמיים */
        .dynamic-content input, .dynamic-content textarea, .dynamic-content select {
            pointer-events: auto !important;
            opacity: 1 !important;
            cursor: text !important;
        }
    `;
    
    // הוסף CSS לעמוד
    function addModalFixCSS() {
        const existingStyle = document.getElementById('modal-fix-css');
        if (existingStyle) {
            existingStyle.remove();
        }
        
        const style = document.createElement('style');
        style.id = 'modal-fix-css';
        style.textContent = modalFixCSS;
        document.head.appendChild(style);
    }
    
    // תיקון ישיר לאלמנטים
    function fixModalElements() {
        console.log('Fixing modal elements...');
        
        // תיקון כל השדות במודלים
        document.querySelectorAll('.modal input, .modal textarea, .modal select, .modal button').forEach(function(element) {
            element.style.pointerEvents = 'auto';
            element.style.opacity = '1';
            element.style.zIndex = '1060';
            
            // הסר readonly אם לא אמור להיות
            if (element.hasAttribute('readonly') && !element.getAttribute('data-original-readonly')) {
                element.removeAttribute('readonly');
            }
            
            // הסר disabled אם לא אמור להיות
            if (element.hasAttribute('disabled') && !element.getAttribute('data-original-disabled')) {
                element.removeAttribute('disabled');
            }
            
            // וודא שהאלמנט ניתן לבחירה
            if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                element.style.cursor = 'text';
                element.style.userSelect = 'text';
            } else if (element.tagName === 'BUTTON' || element.tagName === 'SELECT') {
                element.style.cursor = 'pointer';
            }
        });
        
        // תיקון מיוחד למודל SMS
        const smsModal = document.getElementById('sendBulkSmsModal');
        if (smsModal) {
            smsModal.style.pointerEvents = 'auto';
            smsModal.style.opacity = '1';
            
            const inputs = smsModal.querySelectorAll('input, textarea, select, button');
            inputs.forEach(function(input) {
                input.style.pointerEvents = 'auto';
                input.style.opacity = '1';
                input.style.cursor = input.tagName === 'BUTTON' ? 'pointer' : 'text';
                input.removeAttribute('readonly');
                input.removeAttribute('disabled');
            });
        }
        
        console.log('Modal elements fixed');
    }
    
    // מעקב אחרי מודלים שנפתחים
    function watchForModals() {
        // מעקב אחרי אירועי מודלים
        document.addEventListener('shown.bs.modal', function(event) {
            console.log('Modal shown:', event.target.id);
            setTimeout(function() {
                fixModalElements();
            }, 100);
        });
        
        // מעקב אחרי אירועי הצגה
        document.addEventListener('show.bs.modal', function(event) {
            console.log('Modal showing:', event.target.id);
            setTimeout(function() {
                fixModalElements();
            }, 50);
        });
        
        // מעקב אחרי שינויים בDOM
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.addedNodes && mutation.addedNodes.length > 0) {
                    for (let i = 0; i < mutation.addedNodes.length; i++) {
                        const node = mutation.addedNodes[i];
                        if (node.classList && node.classList.contains('modal')) {
                            console.log('New modal detected:', node.id);
                            setTimeout(function() {
                                fixModalElements();
                            }, 100);
                        }
                    }
                }
            });
        });
        
        observer.observe(document.body, { childList: true, subtree: true });
    }
    
    // אתחול המערכת
    function init() {
        console.log('Initializing modal fix...');
        
        // הוסף CSS
        addModalFixCSS();
        
        // תקן אלמנטים קיימים
        fixModalElements();
        
        // התחל מעקב
        watchForModals();
        
        // תיקון תקופתי
        setInterval(fixModalElements, 2000);
        
        console.log('Modal fix initialized successfully');
    }
    
    // התחל כשהמסמך נטען
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
    
    // חשף פונקציות לשימוש חיצוני
    window.fixModalElements = fixModalElements;
    window.addModalFixCSS = addModalFixCSS;
    
})();