/**
 * 🛠️ מערכת תיקון מודלים אוניברסלית
 * פותרת בעיות חלונות קפואים בכל האפליקציה
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log("🔧 מערכת תיקון מודלים הופעלה");
    
    // 1. תיקון פונקציות חסרות
    setupMissingFunctions();
    
    // 2. הבטחת פונקציונליות מודלים
    fixAllModals();
    
    // 3. ניטור שגיאות ותיקון אוטומטי
    setupErrorRecovery();
    
    // 4. תיקון טפסים
    fixAllForms();
});

/**
 * הגדרת פונקציות חסרות שגורמות לחלונות קפואים
 */
function setupMissingFunctions() {
    // פונקציה אוניברסלית לעריכת ליד
    if (typeof openEditLeadModal === 'undefined') {
        window.openEditLeadModal = function(leadId) {
            console.log("🔧 תיקון אוטומטי: פותח עריכת ליד", leadId);
            
            // אם יש מודל עריכה בעמוד הנוכחי
            const editModal = document.getElementById('editLeadModal');
            if (editModal) {
                const modal = new bootstrap.Modal(editModal);
                modal.show();
                return;
            }
            
            // אחרת, מעבר לעמוד פרטי הליד
            window.location.href = '/view_lead/' + leadId;
        };
    }
    
    // פונקציה אוניברסלית להמרת ליד
    if (typeof openConvertLeadModal === 'undefined') {
        window.openConvertLeadModal = function(leadId) {
            console.log("🔧 תיקון אוטומטי: פותח המרת ליד", leadId);
            
            const convertModal = document.getElementById('convertLeadModal');
            if (convertModal) {
                const modal = new bootstrap.Modal(convertModal);
                modal.show();
                return;
            }
            
            // fallback
            if (confirm('האם לפתוח את עמוד פרטי הליד להמרה?')) {
                window.location.href = '/view_lead/' + leadId;
            }
        };
    }
    
    // פונקציות נוספות שעלולות להיות חסרות
    if (typeof openDeleteModal === 'undefined') {
        window.openDeleteModal = function(id, type) {
            console.log("🔧 תיקון אוטומטי: פותח מחיקה", id, type);
            const deleteModal = document.getElementById('deleteModal') || 
                              document.getElementById('delete' + type + 'Modal');
            if (deleteModal) {
                const modal = new bootstrap.Modal(deleteModal);
                modal.show();
            }
        };
    }
}

/**
 * תיקון כל המודלים בעמוד
 */
function fixAllModals() {
    const modals = document.querySelectorAll('.modal');
    
    modals.forEach(modal => {
        try {
            // וידוא שהמודל נגיש
            modal.style.pointerEvents = 'auto';
            modal.style.zIndex = '1050';
            
            // תיקון כפתורי סגירה
            const closeButtons = modal.querySelectorAll('[data-bs-dismiss="modal"], .btn-close');
            closeButtons.forEach(btn => {
                btn.style.pointerEvents = 'auto';
                
                // הוספת מאזין עזר
                btn.addEventListener('click', function() {
                    const modalInstance = bootstrap.Modal.getInstance(modal);
                    if (modalInstance) {
                        modalInstance.hide();
                    }
                });
            });
            
            // תיקון כפתורי שמירה/אישור
            const saveButtons = modal.querySelectorAll('.btn-primary, #saveLeadBtn, #convertLeadBtn');
            saveButtons.forEach(btn => {
                btn.style.pointerEvents = 'auto';
                btn.style.opacity = '1';
            });
            
            console.log("✅ תוקן מודל:", modal.id || 'anonymous');
            
        } catch (error) {
            console.error("❌ שגיאה בתיקון מודל:", modal.id, error);
        }
    });
}

/**
 * מערכת התאוששות משגיאות
 */
function setupErrorRecovery() {
    // לכידת שגיאות JavaScript
    window.addEventListener('error', function(e) {
        console.error("🚨 נתפסה שגיאה:", e.error);
        
        // תיקון אוטומטי של פונקציות חסרות
        if (e.message.includes('is not defined')) {
            console.log("🔧 ניסיון תיקון אוטומטי...");
            setupMissingFunctions();
        }
    });
    
    // ניטור מודלים שלא נפתחים
    document.addEventListener('click', function(e) {
        const target = e.target.closest('[data-bs-toggle="modal"]');
        if (target) {
            const targetModalId = target.getAttribute('data-bs-target');
            
            // בדיקה שהמודל קיים
            setTimeout(() => {
                const targetModal = document.querySelector(targetModalId);
                if (!targetModal || !targetModal.classList.contains('show')) {
                    console.warn("⚠️ מודל לא נפתח כראוי:", targetModalId);
                    fixAllModals(); // תיקון מיידי
                }
            }, 100);
        }
    });
}

/**
 * תיקון כל הטפסים
 */
function fixAllForms() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        // הבטחת פונקציונליות שדות
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.style.pointerEvents = 'auto';
            input.style.opacity = '1';
            
            // הסרת מאפיינים בעייתיים
            if (input.hasAttribute('readonly') && input.type !== 'hidden') {
                console.log("🔧 הוסר readonly מ:", input.name || input.id);
                input.removeAttribute('readonly');
            }
        });
        
        // תיקון כפתורי הגשה
        const submitButtons = form.querySelectorAll('button[type="submit"], .btn-primary');
        submitButtons.forEach(btn => {
            btn.style.pointerEvents = 'auto';
            btn.style.opacity = '1';
        });
    });
}

/**
 * פונקציה ציבורית לתיקון מיידי
 */
window.fixModalIssues = function() {
    console.log("🔧 הפעלת תיקון מיידי...");
    setupMissingFunctions();
    fixAllModals();
    fixAllForms();
    console.log("✅ תיקון מיידי הושלם");
};

// הפעלה אוטומטית כל 5 שניות אם יש שגיאות
setInterval(() => {
    const hasModals = document.querySelectorAll('.modal').length > 0;
    const hasErrors = window.lastJSError && (Date.now() - window.lastJSError < 10000);
    
    if (hasModals && hasErrors) {
        console.log("🔄 תיקון תקופתי...");
        fixAllModals();
    }
}, 5000);

// רישום זמן שגיאה אחרונה
window.addEventListener('error', () => {
    window.lastJSError = Date.now();
});