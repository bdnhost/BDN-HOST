/**
 * פתרון מקיף לחלונות נפתחים (Modals) 
 * התוספת מטפלת בכל הבעיות של Bootstrap modals ומספקת פתרון אמין
 */

class ModalManager {
    constructor() {
        this.modals = new Map();
        this.initialized = false;
        this.init();
    }
    
    init() {
        if (this.initialized) return;
        
        // אתחול כשה-DOM מוכן
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => this.setup());
        } else {
            this.setup();
        }
        
        this.initialized = true;
    }
    
    setup() {
        console.log('Setting up comprehensive modal fix...');
        
        // מצא את כל ה-modals בעמוד
        this.findAllModals();
        
        // תקן את כל ה-modals
        this.fixAllModals();
        
        // הוסף event listeners
        this.setupEventListeners();
        
        // בצע תיקון מחזורי (פחות תכוף)
        this.startPeriodicFix();
        
        console.log('Modal fix system initialized with', this.modals.size, 'modals');
    }
    
    findAllModals() {
        const modalElements = document.querySelectorAll('.modal');
        modalElements.forEach(modal => {
            const id = modal.id || `modal-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
            if (!modal.id) modal.id = id;
            
            this.modals.set(id, {
                element: modal,
                isFixed: false,
                lastFixed: 0
            });
        });
    }
    
    fixAllModals() {
        this.modals.forEach((modalData, id) => {
            this.fixModal(modalData.element);
        });
    }
    
    fixModal(modal) {
        if (!modal) return;
        
        try {
            // תיקון בסיסי לחלון
            this.fixModalStructure(modal);
            
            // תיקון לטפסים בתוך החלון
            this.fixModalForms(modal);
            
            // תיקון לכפתורים
            this.fixModalButtons(modal);
            
            // תיקון לשדות קלט
            this.fixModalInputs(modal);
            
            // תיקון לאירועים
            this.fixModalEvents(modal);
            
            // עדכון זמן התיקון
            if (this.modals.has(modal.id)) {
                this.modals.get(modal.id).lastFixed = Date.now();
                this.modals.get(modal.id).isFixed = true;
            }
            
            console.log('Modal fixed:', modal.id);
            
        } catch (error) {
            console.error('Error fixing modal:', modal.id, error);
        }
    }
    
    fixModalStructure(modal) {
        // וודא שהחלון יכול להיפתח
        modal.style.display = '';
        modal.style.opacity = '1';
        modal.style.visibility = 'visible';
        modal.style.pointerEvents = 'auto';
        
        // תיקון z-index
        modal.style.zIndex = '1055';
        
        // תיקון backdrop
        const backdrop = modal.querySelector('.modal-backdrop');
        if (backdrop) {
            backdrop.style.zIndex = '1050';
        }
        
        // תיקון modal-dialog
        const dialog = modal.querySelector('.modal-dialog');
        if (dialog) {
            dialog.style.pointerEvents = 'auto';
            dialog.style.opacity = '1';
        }
        
        // תיקון modal-content
        const content = modal.querySelector('.modal-content');
        if (content) {
            content.style.pointerEvents = 'auto';
            content.style.opacity = '1';
        }
    }
    
    fixModalForms(modal) {
        const forms = modal.querySelectorAll('form');
        forms.forEach(form => {
            form.style.pointerEvents = 'auto';
            form.style.opacity = '1';
            
            // וודא שהטופס יכול להישלח
            if (!form.hasAttribute('action')) {
                form.setAttribute('action', window.location.href);
            }
            
            if (!form.hasAttribute('method')) {
                form.setAttribute('method', 'post');
            }
        });
    }
    
    fixModalButtons(modal) {
        const buttons = modal.querySelectorAll('button, .btn, input[type="submit"], input[type="button"]');
        buttons.forEach(button => {
            button.style.pointerEvents = 'auto';
            button.style.opacity = '1';
            button.style.cursor = 'pointer';
            
            // תיקון לכפתורי סגירה
            if (button.hasAttribute('data-bs-dismiss') || button.classList.contains('btn-close')) {
                button.addEventListener('click', (e) => {
                    e.preventDefault();
                    this.closeModal(modal);
                });
            }
        });
    }
    
    fixModalInputs(modal) {
        const inputs = modal.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.style.pointerEvents = 'auto';
            input.style.opacity = '1';
            input.style.cursor = 'text';
            input.style.userSelect = 'text';
            input.style.webkitUserSelect = 'text';
            
            // תיקון background ו-color
            if (input.type !== 'checkbox' && input.type !== 'radio') {
                input.style.backgroundColor = 'var(--bs-body-bg)';
                input.style.color = 'var(--bs-body-color)';
                input.style.border = '1px solid var(--bs-border-color)';
            }
            
            // הסרת readonly/disabled אם לא נדרש
            if (!input.hasAttribute('data-readonly') && !input.hasAttribute('data-disabled')) {
                input.removeAttribute('readonly');
                input.removeAttribute('disabled');
            }
        });
    }
    
    fixModalEvents(modal) {
        // תיקון אירועי פתיחה
        modal.addEventListener('show.bs.modal', () => {
            console.log('Modal showing:', modal.id);
            this.fixModal(modal);
        });
        
        modal.addEventListener('shown.bs.modal', () => {
            console.log('Modal shown:', modal.id);
            this.fixModal(modal);
            
            // פוקוס על השדה הראשון
            const firstInput = modal.querySelector('input:not([type="hidden"]), textarea, select');
            if (firstInput) {
                setTimeout(() => firstInput.focus(), 100);
            }
        });
        
        // תיקון אירועי סגירה
        modal.addEventListener('hide.bs.modal', () => {
            console.log('Modal hiding:', modal.id);
        });
        
        modal.addEventListener('hidden.bs.modal', () => {
            console.log('Modal hidden:', modal.id);
        });
    }
    
    setupEventListeners() {
        // האזנה לכפתורי פתיחת חלונות
        document.addEventListener('click', (e) => {
            const trigger = e.target.closest('[data-bs-toggle="modal"]');
            if (trigger) {
                const targetId = trigger.getAttribute('data-bs-target');
                if (targetId) {
                    const modal = document.querySelector(targetId);
                    if (modal) {
                        this.openModal(modal);
                    }
                }
            }
        });
        
        // האזנה לשינויים ב-DOM
        this.observeDOM();
    }
    
    observeDOM() {
        const observer = new MutationObserver((mutations) => {
            let needsUpdate = false;
            
            mutations.forEach((mutation) => {
                if (mutation.type === 'childList') {
                    mutation.addedNodes.forEach((node) => {
                        if (node.nodeType === 1) { // Element node
                            if (node.classList && node.classList.contains('modal')) {
                                needsUpdate = true;
                            }
                            
                            const modals = node.querySelectorAll && node.querySelectorAll('.modal');
                            if (modals && modals.length > 0) {
                                needsUpdate = true;
                            }
                        }
                    });
                }
            });
            
            if (needsUpdate) {
                console.log('DOM changed, updating modals...');
                this.findAllModals();
                this.fixAllModals();
            }
        });
        
        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }
    
    openModal(modal) {
        if (!modal) return;
        
        console.log('Opening modal:', modal.id);
        
        // תקן את החלון לפני פתיחה
        this.fixModal(modal);
        
        // פתח את החלון
        try {
            const bsModal = new bootstrap.Modal(modal);
            bsModal.show();
        } catch (error) {
            console.error('Error opening modal:', error);
            // fallback - פתיחה ידנית
            modal.style.display = 'block';
            modal.classList.add('show');
            document.body.classList.add('modal-open');
        }
    }
    
    closeModal(modal) {
        if (!modal) return;
        
        console.log('Closing modal:', modal.id);
        
        try {
            const bsModal = bootstrap.Modal.getInstance(modal);
            if (bsModal) {
                bsModal.hide();
            } else {
                // fallback - סגירה ידנית
                modal.style.display = 'none';
                modal.classList.remove('show');
                document.body.classList.remove('modal-open');
            }
        } catch (error) {
            console.error('Error closing modal:', error);
        }
    }
    
    startPeriodicFix() {
        // בצע תיקון כל 2 שניות
        setInterval(() => {
            this.fixAllModals();
        }, 2000);
    }
    
    // API פומבי
    addModal(modalElement) {
        if (!modalElement || !modalElement.id) return;
        
        this.modals.set(modalElement.id, {
            element: modalElement,
            isFixed: false,
            lastFixed: 0
        });
        
        this.fixModal(modalElement);
    }
    
    removeModal(modalId) {
        this.modals.delete(modalId);
    }
    
    fixModalById(modalId) {
        const modalData = this.modals.get(modalId);
        if (modalData) {
            this.fixModal(modalData.element);
        }
    }
    
    // תיקון למען הפונקציה של הטפסים
    handleFormSubmission(modal) {
        const form = modal.querySelector('form');
        if (form) {
            // וודא שהטופס מתפקד כהלכה
            form.addEventListener('submit', (e) => {
                e.preventDefault();
                
                // בדוק תקינות הטופס
                if (form.checkValidity()) {
                    // שלח את הטופס
                    form.submit();
                } else {
                    // הראה הודעות שגיאה
                    form.reportValidity();
                }
            });
            
            // כפתור השליחה
            const submitButton = modal.querySelector('button[type="submit"], .btn-primary');
            if (submitButton) {
                submitButton.addEventListener('click', (e) => {
                    e.preventDefault();
                    const form = modal.querySelector('form');
                    if (form) {
                        if (form.checkValidity()) {
                            form.submit();
                        } else {
                            form.reportValidity();
                        }
                    }
                });
            }
        }
    }
}

// אתחול גלובלי
window.modalManager = new ModalManager();

// הוסף CSS נוסף לתיקון
const style = document.createElement('style');
style.textContent = `
    /* תיקון מקיף לחלונות נפתחים */
    .modal {
        pointer-events: auto !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    .modal-dialog {
        pointer-events: auto !important;
        opacity: 1 !important;
    }
    
    .modal-content {
        pointer-events: auto !important;
        opacity: 1 !important;
        background-color: var(--bs-body-bg) !important;
        color: var(--bs-body-color) !important;
    }
    
    .modal input,
    .modal textarea,
    .modal select {
        pointer-events: auto !important;
        opacity: 1 !important;
        cursor: text !important;
        user-select: text !important;
        -webkit-user-select: text !important;
        background-color: var(--bs-body-bg) !important;
        color: var(--bs-body-color) !important;
        border: 1px solid var(--bs-border-color) !important;
    }
    
    .modal button,
    .modal .btn {
        pointer-events: auto !important;
        opacity: 1 !important;
        cursor: pointer !important;
    }
    
    .modal form {
        pointer-events: auto !important;
        opacity: 1 !important;
    }
    
    .modal-backdrop {
        pointer-events: auto !important;
        opacity: 0.5 !important;
    }
    
    /* תיקון לז-index */
    .modal {
        z-index: 1055 !important;
    }
    
    .modal-backdrop {
        z-index: 1050 !important;
    }
    
    /* תיקון לטקסט RTL */
    .modal-body {
        text-align: right;
        direction: rtl;
    }
    
    .modal-header {
        text-align: right;
        direction: rtl;
    }
    
    .modal-footer {
        text-align: left;
        direction: rtl;
    }
`;
document.head.appendChild(style);

console.log('Modal manager initialized and ready');