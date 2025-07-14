/**
 * פתרון מחודש לחלונות נפתחים (Modals) - גרסה מבוטלת
 * פתרון הבעיה של חלונות שנפתחים ונעלמים
 */

class ModalManagerNew {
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
        console.log('Setting up modal fix system...');
        
        // מצא את כל ה-modals בעמוד
        this.findAllModals();
        
        // תקן את כל ה-modals
        this.fixAllModals();
        
        // הוסף event listeners
        this.setupEventListeners();
        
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
            modalData.isFixed = true;
            modalData.lastFixed = Date.now();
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
            
            console.log('Modal fixed:', modal.id);
        } catch (error) {
            console.error('Error fixing modal:', modal.id, error);
        }
    }
    
    fixModalStructure(modal) {
        if (!modal) return;
        
        // קבע z-index מספק
        modal.style.zIndex = '1055';
        
        // וודא שהמבנה תקין
        const modalDialog = modal.querySelector('.modal-dialog');
        if (modalDialog) {
            modalDialog.style.pointerEvents = 'auto';
            modalDialog.style.opacity = '1';
        }
        
        const modalContent = modal.querySelector('.modal-content');
        if (modalContent) {
            modalContent.style.pointerEvents = 'auto';
            modalContent.style.opacity = '1';
        }
        
        // הסרת backdrop אם קיים
        if (modal.hasAttribute('data-bs-backdrop')) {
            if (modal.getAttribute('data-bs-backdrop') === 'static') {
                modal.removeAttribute('data-bs-backdrop');
            }
        }
        
        // הסרת keyboard escape
        if (modal.hasAttribute('data-bs-keyboard')) {
            modal.removeAttribute('data-bs-keyboard');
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
    }
    
    openModal(modal) {
        if (!modal) return;
        
        try {
            // תיקון החלון לפני פתיחה
            this.fixModal(modal);
            
            // פתיחת החלון
            const bsModal = new bootstrap.Modal(modal, {
                backdrop: false,
                keyboard: false
            });
            
            bsModal.show();
            
            console.log('Opening modal:', modal.id);
        } catch (error) {
            console.error('Error opening modal:', modal.id, error);
        }
    }
    
    closeModal(modal) {
        if (!modal) return;
        
        try {
            const bsModal = bootstrap.Modal.getInstance(modal);
            if (bsModal) {
                bsModal.hide();
            }
            
            console.log('Closing modal:', modal.id);
        } catch (error) {
            console.error('Error closing modal:', modal.id, error);
        }
    }
}

// אתחול מנהל החלונות החדש
let modalManagerNew = null;

// אתחול כשה-DOM מוכן
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        modalManagerNew = new ModalManagerNew();
        console.log('Modal manager new initialized and ready');
    });
} else {
    modalManagerNew = new ModalManagerNew();
    console.log('Modal manager new initialized and ready');
}