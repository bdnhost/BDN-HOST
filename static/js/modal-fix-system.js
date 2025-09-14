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
    // 🧹 ניקוי backdrop וbody classes קודם
    cleanupModalBackdrop();
    
    const modals = document.querySelectorAll('.modal');
    
    modals.forEach(modal => {
        try {
            // 🔧 תיקון z-index חזק
            modal.style.setProperty('pointer-events', 'auto', 'important');
            modal.style.setProperty('z-index', '1055', 'important');
            
            // 🔧 תיקון modal-dialog
            const modalDialog = modal.querySelector('.modal-dialog');
            if (modalDialog) {
                modalDialog.style.setProperty('pointer-events', 'auto', 'important');
                modalDialog.style.setProperty('z-index', '1056', 'important');
            }
            
            // 🔧 תיקון modal-content
            const modalContent = modal.querySelector('.modal-content');
            if (modalContent) {
                modalContent.style.setProperty('pointer-events', 'auto', 'important');
                modalContent.style.setProperty('opacity', '1', 'important');
                modalContent.style.setProperty('transform', 'none', 'important');
            }
            
            // תיקון כפתורי סגירה
            const closeButtons = modal.querySelectorAll('[data-bs-dismiss="modal"], .btn-close');
            closeButtons.forEach(btn => {
                btn.style.setProperty('pointer-events', 'auto', 'important');
                btn.style.setProperty('opacity', '1', 'important');
                
                // הוספת מאזין עזר חזק
                btn.addEventListener('click', function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    forceCloseModal(modal);
                }, true);
            });
            
            // תיקון כפתורי שמירה/אישור
            const saveButtons = modal.querySelectorAll('.btn-primary, #saveLeadBtn, #convertLeadBtn, button[type="submit"]');
            saveButtons.forEach(btn => {
                btn.style.setProperty('pointer-events', 'auto', 'important');
                btn.style.setProperty('opacity', '1', 'important');
            });
            
            // 🔧 הוספת recovery hooks
            setupModalRecoveryHooks(modal);
            
            console.log("✅ תוקן מודל:", modal.id || 'anonymous');
            
        } catch (error) {
            console.error("❌ שגיאה בתיקון מודל:", modal.id, error);
        }
    });
}

/**
 * 🧹 ניקוי backdrop ו-body classes
 */
function cleanupModalBackdrop() {
    // הסרת backdrop קפוא
    const existingBackdrops = document.querySelectorAll('.modal-backdrop');
    existingBackdrops.forEach(backdrop => {
        if (!document.querySelector('.modal.show')) {
            backdrop.remove();
        }
    });
    
    // ניקוי body classes
    if (!document.querySelector('.modal.show')) {
        document.body.classList.remove('modal-open');
        document.body.style.removeProperty('overflow');
        document.body.style.removeProperty('padding-right');
    }
}

/**
 * 🔧 הגדרת recovery hooks למודל
 */
function setupModalRecoveryHooks(modal) {
    // hook לפתיחת מודל
    modal.addEventListener('show.bs.modal', function() {
        console.log('🔧 מודל נפתח:', modal.id);
        setTimeout(() => fixSingleModal(modal), 100);
    });
    
    // hook לסגירת מודל
    modal.addEventListener('hide.bs.modal', function() {
        console.log('🔧 מודל נסגר:', modal.id);
        setTimeout(cleanupModalBackdrop, 300);
    });
    
    // hook לטעינת מודל
    modal.addEventListener('shown.bs.modal', function() {
        fixSingleModal(modal);
    });
}

/**
 * 🔧 תיקון מודל יחיד
 */
function fixSingleModal(modal) {
    try {
        modal.style.setProperty('display', 'block', 'important');
        modal.style.setProperty('pointer-events', 'auto', 'important');
        modal.style.setProperty('z-index', '1055', 'important');
        
        const backdrop = document.querySelector('.modal-backdrop');
        if (backdrop) {
            backdrop.style.setProperty('z-index', '1050', 'important');
        }
    } catch (error) {
        console.error('❌ שגיאה בתיקון מודל יחיד:', error);
    }
}

/**
 * 🚫 סגירה מאולצת של מודל
 */
function forceCloseModal(modal) {
    try {
        const modalInstance = bootstrap.Modal.getInstance(modal);
        if (modalInstance) {
            modalInstance.hide();
        } else {
            modal.classList.remove('show');
            modal.style.display = 'none';
            modal.setAttribute('aria-hidden', 'true');
            modal.removeAttribute('aria-modal');
        }
        
        // ניקוי מיידי
        setTimeout(cleanupModalBackdrop, 100);
        
    } catch (error) {
        console.error('❌ שגיאה בסגירה מאולצת:', error);
        // fallback קיצוני
        modal.style.display = 'none';
        cleanupModalBackdrop();
    }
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