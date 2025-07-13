/**
 * פתרון מלא לבעיות טפסים קפואים
 */
(function() {
    'use strict';
    
    // מניעת הפעלה כפולה
    if (window.formFixApplied) return;
    window.formFixApplied = true;
    
    console.log('Starting comprehensive form fix...');
    
    function applyFormFixes() {
        console.log('Applying form fixes...');
        
        // הוספת CSS מקיף לפתרון הבעיה
        const style = document.createElement('style');
        style.id = 'form-fix-styles';
        style.textContent = `
            /* תיקון כללי לכל השדות */
            input, textarea, select, button,
            .form-control, .form-select, .form-check-input {
                pointer-events: auto !important;
                opacity: 1 !important;
                background-color: var(--bs-body-bg) !important;
                color: var(--bs-body-color) !important;
                border: 1px solid var(--bs-border-color) !important;
                cursor: text !important;
                -webkit-user-select: text !important;
                -moz-user-select: text !important;
                -ms-user-select: text !important;
                user-select: text !important;
            }
            
            /* תיקון מיוחד לטקסטאריאות */
            textarea {
                resize: vertical !important;
                cursor: text !important;
            }
            
            /* תיקון לטפסים */
            form, .form-group, .input-group {
                pointer-events: auto !important;
                opacity: 1 !important;
            }
            
            /* תיקון למודלים */
            .modal textarea, .modal input, .modal select,
            .modal .form-control, .modal .form-select {
                pointer-events: auto !important;
                opacity: 1 !important;
                cursor: text !important;
                background-color: var(--bs-body-bg) !important;
                color: var(--bs-body-color) !important;
            }
            
            /* תיקון לכפתורים */
            button, .btn, input[type="submit"], input[type="button"] {
                pointer-events: auto !important;
                cursor: pointer !important;
            }
            
            /* הסרת חסימות מכלים */
            .container, .container-fluid, .row, .col, [class*="col-"] {
                pointer-events: auto !important;
            }
            
            /* תיקון לאלמנטים עם data-bs-toggle */
            [data-bs-toggle] {
                pointer-events: auto !important;
                cursor: pointer !important;
            }
        `;
        
        // הסר סטיילים קיימים ואז הוסף חדשים
        const existingStyle = document.getElementById('form-fix-styles');
        if (existingStyle) {
            existingStyle.remove();
        }
        document.head.appendChild(style);
        
        // תיקון ישיר לכל השדות
        function fixElements() {
            const elements = document.querySelectorAll('input, textarea, select, button, .form-control, .form-select');
            elements.forEach(element => {
                // הסר תכונות שעלולות לחסום
                element.style.pointerEvents = 'auto';
                element.style.opacity = '1';
                element.style.cursor = element.tagName === 'BUTTON' ? 'pointer' : 'text';
                
                // הסר readonly אם זה לא מוגדר במקור
                if (!element.hasAttribute('data-original-readonly') && !element.hasAttribute('readonly')) {
                    element.removeAttribute('readonly');
                }
                
                // הסר disabled אם זה לא מוגדר במקור
                if (!element.hasAttribute('data-original-disabled') && !element.disabled) {
                    element.disabled = false;
                }
                
                // הוסף event listeners להבטחת פעילות
                if (element.tagName === 'TEXTAREA' || element.tagName === 'INPUT') {
                    element.addEventListener('focus', function() {
                        this.style.pointerEvents = 'auto';
                        this.style.opacity = '1';
                    });
                    
                    element.addEventListener('click', function() {
                        this.focus();
                    });
                }
            });
            
            console.log(`Fixed ${elements.length} form elements`);
        }
        
        // הפעל מיידית
        fixElements();
        
        // הפעל שוב אחרי זמן קצר
        setTimeout(fixElements, 100);
        setTimeout(fixElements, 500);
        setTimeout(fixElements, 1000);
        
        // הוסף mutation observer לתיקון אלמנטים חדשים
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
                    setTimeout(fixElements, 50);
                }
            });
        });
        
        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
        
        console.log('Form fixes applied successfully');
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
    
    // הפעלה כשמודל נפתח
    document.addEventListener('shown.bs.modal', function() {
        setTimeout(applyFormFixes, 100);
    });
    
    console.log('Form fix system initialized');
})();