// תיקון חזק יותר לשדות קלט במודלים
class ModalInputFixer {
    constructor() {
        this.init();
    }

    init() {
        // תיקון מיידי כשהדף נטען
        document.addEventListener('DOMContentLoaded', () => {
            this.fixAllModals();
        });

        // תיקון כשמודל נפתח
        document.addEventListener('show.bs.modal', (e) => {
            setTimeout(() => this.fixModal(e.target), 100);
        });

        // תיקון כשמודל הוצג (לאחר אנימציה)
        document.addEventListener('shown.bs.modal', (e) => {
            setTimeout(() => this.fixModal(e.target), 100);
        });

        // תיקון רציף כל שנייה
        setInterval(() => {
            this.fixAllModals();
        }, 1000);
    }

    fixAllModals() {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            if (modal.classList.contains('show')) {
                this.fixModal(modal);
            }
        });
    }

    fixModal(modal) {
        if (!modal) return;

        // תיקון המבנה הבסיסי של המודל
        this.fixModalStructure(modal);
        
        // תיקון שדות הקלט
        this.fixInputFields(modal);
        
        // תיקון כפתורים
        this.fixButtons(modal);
        
        // תיקון טפסים
        this.fixForms(modal);
    }

    fixModalStructure(modal) {
        // וודא שהמודל עצמו פעיל
        modal.style.pointerEvents = 'auto';
        modal.style.zIndex = '1055';
        
        // תיקון modal-dialog
        const dialog = modal.querySelector('.modal-dialog');
        if (dialog) {
            dialog.style.pointerEvents = 'auto';
        }
        
        // תיקון modal-content
        const content = modal.querySelector('.modal-content');
        if (content) {
            content.style.pointerEvents = 'auto';
        }
    }

    fixInputFields(modal) {
        const inputs = modal.querySelectorAll('input, textarea, select');
        
        inputs.forEach(input => {
            // הסרת כל הגבלות
            input.style.pointerEvents = 'auto';
            input.style.opacity = '1';
            input.style.visibility = 'visible';
            input.style.zIndex = '1060';
            input.style.position = 'relative';
            
            // תיקון cursor
            if (input.type !== 'checkbox' && input.type !== 'radio') {
                input.style.cursor = 'text';
            } else {
                input.style.cursor = 'pointer';
            }
            
            // הסרת readonly/disabled אם לא נדרש באמת
            if (!input.hasAttribute('data-keep-readonly')) {
                input.removeAttribute('readonly');
            }
            if (!input.hasAttribute('data-keep-disabled')) {
                input.removeAttribute('disabled');
            }
            
            // תיקון עיצוב
            if (input.type !== 'checkbox' && input.type !== 'radio') {
                input.style.backgroundColor = '';
                input.style.color = '';
                input.style.border = '';
            }
            
            // וודא שאפשר לבחור טקסט
            input.style.userSelect = 'auto';
            input.style.webkitUserSelect = 'auto';
        });
    }

    fixButtons(modal) {
        const buttons = modal.querySelectorAll('button, .btn');
        
        buttons.forEach(button => {
            button.style.pointerEvents = 'auto';
            button.style.opacity = '1';
            button.style.visibility = 'visible';
            button.style.cursor = 'pointer';
            button.style.zIndex = '1060';
            
            // הסרת disabled אם לא נדרש
            if (!button.hasAttribute('data-keep-disabled')) {
                button.removeAttribute('disabled');
            }
        });
    }

    fixForms(modal) {
        const forms = modal.querySelectorAll('form');
        
        forms.forEach(form => {
            form.style.pointerEvents = 'auto';
            form.style.opacity = '1';
            form.style.visibility = 'visible';
        });
    }
}

// הפעלת המתקן
new ModalInputFixer();

console.log('Modal Input Fixer initialized');