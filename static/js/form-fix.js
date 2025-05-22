/**
 * טיפול בבעיית קלט בטפסים
 * קובץ זה מסיר גורמים שעלולים לחסום קלט בשדות טופס
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log("Form fix script loaded - fixing input fields");
    
    // מסיר אלמנטים שעלולים לכסות את שדות הקלט
    function removeBlockingElements() {
        // Remove any blocking overlays
        const overlays = document.querySelectorAll('.overlay, .blocker, [style*="position: absolute"]');
        overlays.forEach(overlay => {
            if (overlay.style.zIndex > 10) {
                overlay.style.pointerEvents = 'none';
                console.log("Fixed overlay:", overlay);
            }
        });
    }
    
    // הגדיר אירועים לחלון להבטיח שהתיקון יישאר
    function setupEventListeners() {
        // Apply fixes whenever a form is about to be interacted with
        document.querySelectorAll('form').forEach(form => {
            form.addEventListener('mouseenter', function() {
                fixFormInputs(form);
            });
            
            // Fix the form on initial page load
            fixFormInputs(form);
        });
        
        // Make sure fixes apply to dynamically loaded content
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.addedNodes && mutation.addedNodes.length > 0) {
                    for (let i = 0; i < mutation.addedNodes.length; i++) {
                        const node = mutation.addedNodes[i];
                        if (node.querySelectorAll) {
                            const forms = node.querySelectorAll('form');
                            forms.forEach(form => fixFormInputs(form));
                        }
                    }
                }
            });
        });
        
        observer.observe(document.body, { childList: true, subtree: true });
    }
    
    // תיקון ספציפי לשדות קלט בטופס
    function fixFormInputs(form) {
        const inputFields = form.querySelectorAll('input, textarea, select');
        
        inputFields.forEach(field => {
            // Ensure inputs are clickable
            field.style.pointerEvents = 'auto';
            field.style.position = 'relative';
            field.style.zIndex = '100';
            
            // Remove any inline styles that might be causing issues
            if (field.style.opacity === '0' || field.style.visibility === 'hidden') {
                field.style.opacity = '1';
                field.style.visibility = 'visible';
            }
            
            // Fix any parent elements that might be blocking inputs
            let parent = field.parentElement;
            while (parent && parent !== document.body) {
                if (getComputedStyle(parent).pointerEvents === 'none') {
                    parent.style.pointerEvents = 'auto';
                }
                parent = parent.parentElement;
            }
            
            // Make sure the input is not disabled
            if (field.disabled && !field.dataset.originallyDisabled) {
                field.disabled = false;
            }
            
            // Make sure readonly is not accidentally set
            if (field.readOnly && !field.dataset.originallyReadOnly && !field.hasAttribute('readonly')) {
                field.readOnly = false;
            }
        });
        
        // Also fix labels and form groups
        const formControls = form.querySelectorAll('.form-group, .form-control, .form-select, .form-label, .input-group');
        formControls.forEach(control => {
            control.style.pointerEvents = 'auto';
            control.style.position = 'relative';
            control.style.zIndex = '50';
        });
        
        console.log(`Fixed ${inputFields.length} input fields in form`);
    }
    
    // התאמה למסמכי RTL (עברית)
    function fixRTLInputs() {
        // Make sure RTL inputs are properly aligned
        const rtlInputs = document.querySelectorAll('[dir="rtl"] input, [dir="rtl"] textarea, [lang="he"] input, [lang="he"] textarea');
        rtlInputs.forEach(input => {
            input.style.textAlign = 'right';
        });
    }
    
    // הפעלת כל הפתרונות
    removeBlockingElements();
    setupEventListeners();
    fixRTLInputs();
    
    // תיקון לטעינת מאוחרת (למקרה שהדף נטען באיחור)
    window.addEventListener('load', function() {
        setTimeout(function() {
            document.querySelectorAll('form').forEach(form => fixFormInputs(form));
            console.log("Applied delayed form fixes");
        }, 500);
    });
});