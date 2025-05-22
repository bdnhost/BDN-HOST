/**
 * פתרון משופר לבעיית הזנת טקסט בשדות קלט תוך שמירה על אירועי טופס
 */
document.addEventListener('DOMContentLoaded', function() {
    console.log("Input fix script loaded");
    
    // שמירת כל טיפול באירועים על טפסים, שלא ישכפל אותם
    const formsToSkip = ['form[data-ajax="true"]', 'form[id*="edit"]', 'form[id*="create"]', '.edit-form', '.ajax-form'];
    const skipSelector = formsToSkip.join(', ');
    
    // רשימת שדות קלט שיש לשמור עליהם (לא לשכפל)
    const protectedElements = document.querySelectorAll(skipSelector + ' input, ' + skipSelector + ' textarea, ' + skipSelector + ' select');
    const protectedIds = Array.from(protectedElements).map(el => el.id || el.name).filter(id => id);
    
    console.log("Protected form elements:", protectedIds.length);
    
    // שמירה על טפסים דינמיים ומניעת שכפול שדות קלט בטפסים חשובים
    document.querySelectorAll('input, textarea, select').forEach(function(input) {
        // השמט אלמנטים בטפסים שמוגדרים לדילוג
        const isInProtectedForm = input.closest(skipSelector) !== null;
        
        // אם שדה הקלט נמצא בטופס מוגן, רק נוודא שיש לו אירועים נכונים
        if (isInProtectedForm) {
            // ודא שהשדה נגיש ונראה (אבל אל תשכפל)
            input.style.pointerEvents = 'auto';
            input.style.opacity = '1';
            input.style.position = 'relative';
            input.style.zIndex = '1000';
            return;
        }
        
        // אחרת (לא בטופס מוגן) - שכפל את האלמנט כמו קודם
        const clone = input.cloneNode(true);
        input.parentNode.replaceChild(clone, input);
        console.log("Cloned input field to remove event listeners:", clone.id || clone.name);
    });
    
    // הוספת מאזין לשדות קלט להגן עליהם מבעיות אירועים
    document.addEventListener('mousedown', function(e) {
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') {
            // בטל הפרעות פוטנציאליות לאירוע
            e.stopPropagation = function(){};
            
            // הוסף event listener רק לאלמנטים לא מוגנים
            const isInProtectedForm = e.target.closest(skipSelector) !== null;
            if (!isInProtectedForm) {
                console.log("Protected input interaction for:", e.target.id || e.target.name);
            }
        }
    }, true);
    
    // הוספת CSS להגדרות מינימליות שיבטיחו שהשדות יעבדו כראוי
    const styleOverride = document.createElement('style');
    styleOverride.textContent = `
        input, textarea, select, .form-control, .form-select {
            pointer-events: auto !important;
            opacity: 1 !important;
        }
        
        form, .form-group {
            pointer-events: auto !important;
        }
        
        /* הגדרות מיוחדות לטפסי עריכה */
        form[id*="edit"] button[type="submit"],
        form[id*="create"] button[type="submit"],
        .edit-form button[type="submit"],
        .ajax-form button[type="submit"] {
            pointer-events: auto !important;
            opacity: 1 !important;
            position: relative !important;
            z-index: 9999 !important;
        }
    `;
    document.head.appendChild(styleOverride);
    console.log("Added improved input style overrides");
    
    // להוסיף את מנגנון השמירה לכל הטפסים המוגנים
    document.querySelectorAll(skipSelector).forEach(function(form) {
        // אם אין כבר event listener על שליחת הטופס, נוסיף אחד בסיסי
        if (!form.getAttribute('data-has-submit-handler')) {
            form.setAttribute('data-has-submit-handler', 'true');
            
            // שמור על פונקציונליות submit
            if (!form.querySelector('button[type="submit"]')) {
                // צור כפתור submit אם לא קיים
                const submitBtn = document.createElement('button');
                submitBtn.type = 'submit';
                submitBtn.style.display = 'none';
                form.appendChild(submitBtn);
            }
        }
    });
    
    console.log("Input fix enhancement completed");
});