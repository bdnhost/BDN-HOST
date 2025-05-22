/**
 * קונסולידציה של כל פתרונות הטפסים
 * 
 * משלב את יכולות הטיפול בטפסים לקובץ אחד מרכזי עם התנגשויות מינימליות
 * במקום להתעסק עם שכפול אלמנטים, פשוט מנקה חסימות ומאפשר אירועים
 */
(function() {
    // הגדר קבוע גלובלי שמונע הפעלה כפולה של הסקריפט
    if (window.formFixApplied) {
        console.log("Form fix already applied - skipping duplicate execution");
        return;
    }
    
    // סמן שהסקריפט הופעל
    window.formFixApplied = true;
    
    console.log("Comprehensive form fix initializing...");
    
    // הפעל רק כאשר המסמך נטען
    function initializeFormFixes() {
        console.log("Form fixes initialization started");
        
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
            
            /* לוודא שמודלים (חלונות צפים) לא נחסמים בגלל שינויי CSS */
            .modal, .modal-dialog, .modal-content, .modal-body, .modal-footer, .modal-header {
                pointer-events: auto !important;
                z-index: 1050 !important;
            }
        `;
        document.head.appendChild(styleOverride);
        console.log("Added critical input style overrides");
        
        // מסיר אלמנטים שעלולים לכסות את שדות הקלט
        function removeBlockingElements() {
            // הסר שכבות חוסמות
            const overlays = document.querySelectorAll('.overlay, .blocker, [style*="position: absolute"]');
            overlays.forEach(overlay => {
                if (overlay.style.zIndex > 10) {
                    overlay.style.pointerEvents = 'none';
                    console.log("Fixed overlay:", overlay);
                }
            });
        }
        
        // טיפול בשדות הכי חשובים - ללא שכפול
        function fixFormElements() {
            document.querySelectorAll('input, textarea, select, button').forEach(function(element) {
                // וידוא שהאלמנט הוא לא undefined או null
                if (element) {
                    try {
                        // טיפול בהגדרות המפתח
                        element.style.pointerEvents = 'auto';
                        element.style.opacity = '1';
                        element.style.cursor = 'auto';
                        
                        // אל תשנה disabled אם זה כפתור במצב פעיל
                        if (!element.dataset.originallyDisabled) {
                            element.disabled = false;
                        }
                        
                        // אל תשנה readonly אם זה מוגדר במקור
                        if (!element.hasAttribute('readonly')) {
                            element.readOnly = false;
                        }
                    } catch (e) {
                        console.error("Error fixing element:", e);
                    }
                }
            });
            
            // טיפול גם במדורי הטפסים
            document.querySelectorAll('.form-group, .form-control, .form-select, .form-label, .input-group').forEach(control => {
                control.style.pointerEvents = 'auto';
                control.style.position = 'relative';
                control.style.zIndex = '50';
            });
            
            console.log("Fixed form elements");
        }
        
        // התאמה למסמכי RTL (עברית)
        function fixRTLInputs() {
            // ודא שקלט RTL מיושר נכון
            const rtlInputs = document.querySelectorAll('[dir="rtl"] input, [dir="rtl"] textarea, [lang="he"] input, [lang="he"] textarea');
            rtlInputs.forEach(input => {
                input.style.textAlign = 'right';
            });
        }
        
        // טיפול בטפסי wizard מיוחדים
        function fixWizardForms() {
            const wizardSteps = document.querySelectorAll('.wizard-step, .step-form, .multi-step-form');
            wizardSteps.forEach(step => {
                step.style.display = 'block';
                step.style.visibility = 'visible';
                step.style.opacity = '1';
                step.style.pointerEvents = 'auto';
                
                // טיפול בכפתורי wizard
                const wizardButtons = step.querySelectorAll('.next-step, .prev-step, .finish-step, .wizard-button');
                wizardButtons.forEach(button => {
                    button.style.pointerEvents = 'auto';
                    button.style.opacity = '1';
                    button.style.display = 'inline-block';
                    button.disabled = false;
                });
            });
            
            console.log("Fixed wizard forms");
        }
        
        // הפעלת כל הפתרונות
        removeBlockingElements();
        fixFormElements();
        fixRTLInputs();
        fixWizardForms();
        
        console.log("Form fixes applied successfully");
    }
    
    // הפעל כשהדף טעון
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initializeFormFixes);
    } else {
        initializeFormFixes();
    }
    
    // הוסף הפעלה נוספת לאחר טעינת העמוד
    window.addEventListener('load', function() {
        setTimeout(initializeFormFixes, 500);
    });
})();