/**
 * פתרון פשוט לבעיית הזנת טקסט בשדות קלט
 */
document.addEventListener('DOMContentLoaded', function() {
    console.log("Input fix script loaded");
    
    // חשוב מאוד - הסרת כל event listeners קיימים שעלולים להפריע לקלט
    document.querySelectorAll('input, textarea, select').forEach(function(input) {
        const clone = input.cloneNode(true);
        input.parentNode.replaceChild(clone, input);
        console.log("Cloned input field to remove event listeners:", clone.id || clone.name);
    });
    
    // הוספת מאזין למניעת אירועים דיגיטליים על שדות קלט
    document.addEventListener('mousedown', function(e) {
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') {
            // ודא שהאירוע לא נעצר
            e.stopPropagation = function(){};
            console.log("Protected input interaction for:", e.target.id || e.target.name);
        }
    }, true);
    
    // בטל כל הגדרות CSS שעלולות להפריע לקלט
    const styleOverride = document.createElement('style');
    styleOverride.textContent = `
        input, textarea, select, .form-control, .form-select {
            pointer-events: auto !important;
            opacity: 1 !important;
            position: relative !important;
            z-index: 9999 !important;
        }
        
        form, .form-group {
            pointer-events: auto !important;
            position: relative !important;
            z-index: 9000 !important;
        }
    `;
    document.head.appendChild(styleOverride);
    console.log("Added input style overrides");
});