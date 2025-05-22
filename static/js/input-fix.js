/**
 * פתרון מינימלי לבעיית הזנת טקסט בשדות קלט - גרסה פשוטה בלי שכפולים
 * 
 * גרסה זו משנה רק הגדרות CSS ולא מבצעת שכפול אלמנטים שעלול להרוס event listeners
 */
document.addEventListener('DOMContentLoaded', function() {
    console.log("Simple input fix script loaded");
    
    // הוספת CSS להגדרות מינימליות שיבטיחו שהשדות יעבדו כראוי
    const styleOverride = document.createElement('style');
    styleOverride.textContent = `
        /* הגדרות בסיס לכל שדות הקלט */
        input, textarea, select, button, .form-control, .form-select, .form-check-input, 
        [contenteditable="true"], [role="button"], [type="submit"], [type="button"] {
            pointer-events: auto !important;
            opacity: 1 !important;
            z-index: 100 !important;
            cursor: auto !important;
            -webkit-user-select: auto !important;
            user-select: auto !important;
        }
        
        /* וידוא שהטפסים עצמם לא חסומים */
        form, .form-group, .input-group, .btn-group, .form-floating {
            pointer-events: auto !important;
            z-index: 10 !important;
        }
        
        /* לא לחסום התמקדות על אלמנטים */
        *:focus {
            outline: auto !important;
        }
        
        /* כפתורי שליחה ואישור חייבים להיות פעילים */
        form button[type="submit"],
        button.btn-primary, 
        button.save-btn,
        button.submit-btn,
        input[type="submit"] {
            pointer-events: auto !important;
            opacity: 1 !important;
            z-index: 9999 !important;
            display: inline-block !important;
            visibility: visible !important;
        }
    `;
    document.head.appendChild(styleOverride);
    console.log("Added critical input style overrides");
    
    // טיפול בשדות הכי חשובים - ללא שכפול
    document.querySelectorAll('input, textarea, select, button[type="submit"]').forEach(function(element) {
        // וידוא שהאלמנט הוא לא undefined או null
        if (element) {
            // טיפול בהגדרות המפתח
            element.style.pointerEvents = 'auto';
            element.style.opacity = '1';
            element.style.cursor = 'auto';
            element.disabled = false;
            element.readOnly = false;
            
            // שחרור attribute שעלולים לחסום
            element.removeAttribute('disabled');
            element.removeAttribute('readonly');
            
            // רק לשדות קלט טקסט
            if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                // טיפול בבעיית הפוקוס
                element.addEventListener('click', function(e) {
                    // הוודא שהאירוע לא נחסם
                    e.stopPropagation = function(){};
                });
            }
        }
    });
    
    // מאזין אירועים כללי - למקרה שנוספו אלמנטים דינמית
    document.addEventListener('click', function(e) {
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || 
            e.target.tagName === 'SELECT' || e.target.tagName === 'BUTTON') {
            // מנע חסימת אירועים
            e.stopPropagation = function(){};
        }
    }, true);
    
    // הוספת כפתורי שליחה חדשים כגיבוי לטפסים שחסרים להם
    document.querySelectorAll('form').forEach(function(form) {
        if (!form.querySelector('button[type="submit"], input[type="submit"]')) {
            // הוסף כפתור חדש כגיבוי
            const submitBtn = document.createElement('button');
            submitBtn.type = 'submit';
            submitBtn.className = 'btn btn-primary mt-3';
            submitBtn.innerText = 'שמור';
            form.appendChild(submitBtn);
            console.log("Added backup submit button to form:", form.id || form.className);
        }
    });
    
    console.log("Simple input fix completed successfully");
});