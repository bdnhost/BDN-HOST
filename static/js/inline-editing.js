/**
 * 🎯 מערכת עריכה מיידית מתקדמת
 * מאפשרת עריכה ישירה של שדות בלי מודלים קפואים
 */

class InlineEditor {
    constructor() {
        this.currentEditingElement = null;
        this.originalValue = null;
        this.init();
    }

    init() {
        console.log("🎯 מערכת עריכה מיידית הופעלה");
        this.setupEventListeners();
        this.markEditableFields();
    }

    /**
     * סימון שדות הניתנים לעריכה
     */
    markEditableFields() {
        // סימון שדות לעריכה מיידית
        const editableFields = document.querySelectorAll('.editable, [data-editable]');
        
        editableFields.forEach(field => {
            // הוספת אייקון עריכה
            if (!field.querySelector('.edit-icon')) {
                field.style.position = 'relative';
                field.style.cursor = 'pointer';
                field.style.padding = '8px';
                field.style.borderRadius = '4px';
                field.style.transition = 'all 0.2s ease';
                
                // הוספת hover אפקט
                field.addEventListener('mouseenter', () => {
                    field.style.backgroundColor = '#f8f9fa';
                    field.style.boxShadow = '0 2px 4px rgba(0,0,0,0.1)';
                });
                
                field.addEventListener('mouseleave', () => {
                    if (field !== this.currentEditingElement) {
                        field.style.backgroundColor = '';
                        field.style.boxShadow = '';
                    }
                });
            }
        });

        // אוטו-זיהוי שדות נוספים
        this.autoDetectEditableFields();
    }

    /**
     * זיהוי אוטומטי של שדות עריכה
     */
    autoDetectEditableFields() {
        // שדות שכדאי שיהיו ניתנים לעריכה
        const selectors = [
            '.lead-name', '.lead-email', '.lead-phone',
            '.lead-status', '.lead-category', '.lead-source',
            '.lead-notes', '.lead-assigned', '.lead-brand',
            '.customer-name', '.customer-email', '.customer-phone'
        ];

        selectors.forEach(selector => {
            const elements = document.querySelectorAll(selector);
            elements.forEach(el => {
                if (!el.classList.contains('editable')) {
                    el.classList.add('editable');
                    this.addEditableAttributes(el);
                }
            });
        });
    }

    /**
     * הוספת מאפיינים לשדה עריכה
     */
    addEditableAttributes(element) {
        // זיהוי סוג השדה
        const fieldType = this.detectFieldType(element);
        element.setAttribute('data-field-type', fieldType);
        
        // זיהוי שם השדה לשמירה
        const fieldName = this.detectFieldName(element);
        if (fieldName) {
            element.setAttribute('data-field-name', fieldName);
        }

        // הוספת tooltip
        element.title = 'לחץ לעריכה מיידית';
    }

    /**
     * זיהוי סוג השדה
     */
    detectFieldType(element) {
        const className = element.className.toLowerCase();
        const textContent = element.textContent.toLowerCase();

        if (className.includes('email') || textContent.includes('@')) return 'email';
        if (className.includes('phone') || /\d{3}-?\d{3}-?\d{4}/.test(textContent)) return 'tel';
        if (className.includes('date')) return 'date';
        if (className.includes('status')) return 'select-status';
        if (className.includes('category')) return 'select-category';
        if (className.includes('source')) return 'select-source';
        if (className.includes('brand')) return 'select-brand';
        if (className.includes('notes') || element.tagName === 'TEXTAREA') return 'textarea';
        
        return 'text';
    }

    /**
     * זיהוי שם השדה
     */
    detectFieldName(element) {
        // ניסיון להבין איזה שדה זה על פי הקלאסים
        if (element.classList.contains('lead-name')) return 'name';
        if (element.classList.contains('lead-email')) return 'email';
        if (element.classList.contains('lead-phone')) return 'phone_number';
        if (element.classList.contains('lead-status')) return 'status';
        if (element.classList.contains('lead-category')) return 'business_category';
        if (element.classList.contains('lead-source')) return 'source';
        if (element.classList.contains('lead-notes')) return 'notes';
        if (element.classList.contains('lead-assigned')) return 'assigned_to';
        if (element.classList.contains('lead-brand')) return 'brand_id';

        return null;
    }

    /**
     * הגדרת מאזינים
     */
    setupEventListeners() {
        // לחיצה על שדה עריכה
        document.addEventListener('click', (e) => {
            const editableField = e.target.closest('.editable, [data-editable]');
            if (editableField && editableField !== this.currentEditingElement) {
                this.startEditing(editableField);
            } else if (!e.target.closest('.inline-editor')) {
                this.stopEditing();
            }
        });

        // מקשי קיצור
        document.addEventListener('keydown', (e) => {
            if (this.currentEditingElement) {
                if (e.key === 'Escape') {
                    e.preventDefault();
                    this.cancelEditing();
                } else if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.saveEditing();
                }
            }
        });
    }

    /**
     * התחלת עריכה
     */
    startEditing(element) {
        if (this.currentEditingElement) {
            this.stopEditing();
        }

        this.currentEditingElement = element;
        this.originalValue = element.textContent.trim();
        
        const fieldType = element.getAttribute('data-field-type') || 'text';
        const currentValue = this.originalValue;

        // יצירת שדה עריכה
        const editor = this.createEditor(fieldType, currentValue);
        
        // החלפת התוכן
        element.style.display = 'none';
        element.parentNode.insertBefore(editor, element.nextSibling);

        // פוקוס על השדה
        const input = editor.querySelector('input, select, textarea');
        if (input) {
            input.focus();
            if (input.type === 'text' || input.tagName === 'TEXTAREA') {
                input.select();
            }
        }

        console.log("✏️ התחלת עריכת שדה:", element.getAttribute('data-field-name') || 'unknown');
    }

    /**
     * יצירת שדה עריכה לפי סוג
     */
    createEditor(fieldType, currentValue) {
        const wrapper = document.createElement('div');
        wrapper.className = 'inline-editor d-flex align-items-center gap-2';
        wrapper.style.minWidth = '200px';

        let input;

        switch (fieldType) {
            case 'select-status':
                input = this.createSelectInput([
                    { value: 'new', text: 'חדש' },
                    { value: 'contacted', text: 'נוצר קשר' },
                    { value: 'qualified', text: 'כשיר' },
                    { value: 'unqualified', text: 'לא מתאים' },
                    { value: 'converted', text: 'הומר' }
                ], currentValue);
                break;

            case 'select-category':
                input = this.createSelectInput([
                    { value: 'real_estate', text: 'נדל"ן' },
                    { value: 'web_development', text: 'פיתוח אתרים' },
                    { value: 'education', text: 'הדרכות' },
                    { value: 'general', text: 'כללי' }
                ], currentValue);
                break;

            case 'select-source':
                input = this.createSelectInput([
                    { value: 'sms', text: 'SMS' },
                    { value: 'website', text: 'אתר אינטרנט' },
                    { value: 'referral', text: 'הפניה' },
                    { value: 'campaign', text: 'קמפיין' },
                    { value: 'other', text: 'אחר' }
                ], currentValue);
                break;

            case 'textarea':
                input = document.createElement('textarea');
                input.className = 'form-control';
                input.value = currentValue;
                input.style.minHeight = '80px';
                break;

            case 'email':
                input = document.createElement('input');
                input.type = 'email';
                input.className = 'form-control';
                input.value = currentValue;
                break;

            case 'tel':
                input = document.createElement('input');
                input.type = 'tel';
                input.className = 'form-control';
                input.value = currentValue;
                break;

            case 'date':
                input = document.createElement('input');
                input.type = 'date';
                input.className = 'form-control';
                // המרת תאריך לפורמט נכון
                const dateValue = this.parseDate(currentValue);
                if (dateValue) input.value = dateValue;
                break;

            default: // text
                input = document.createElement('input');
                input.type = 'text';
                input.className = 'form-control';
                input.value = currentValue;
        }

        wrapper.appendChild(input);

        // כפתורי שמירה וביטול
        const saveBtn = document.createElement('button');
        saveBtn.className = 'btn btn-success btn-sm';
        saveBtn.innerHTML = '<i class="bi bi-check"></i>';
        saveBtn.title = 'שמור (Enter)';
        saveBtn.onclick = () => this.saveEditing();

        const cancelBtn = document.createElement('button');
        cancelBtn.className = 'btn btn-secondary btn-sm';
        cancelBtn.innerHTML = '<i class="bi bi-x"></i>';
        cancelBtn.title = 'ביטול (Esc)';
        cancelBtn.onclick = () => this.cancelEditing();

        wrapper.appendChild(saveBtn);
        wrapper.appendChild(cancelBtn);

        return wrapper;
    }

    /**
     * יצירת שדה בחירה
     */
    createSelectInput(options, currentValue) {
        const select = document.createElement('select');
        select.className = 'form-select';

        options.forEach(option => {
            const optionEl = document.createElement('option');
            optionEl.value = option.value;
            optionEl.textContent = option.text;
            
            // בחירת הערך הנוכחי
            if (option.text === currentValue || option.value === currentValue) {
                optionEl.selected = true;
            }
            
            select.appendChild(optionEl);
        });

        return select;
    }

    /**
     * המרת תאריך
     */
    parseDate(dateString) {
        try {
            const date = new Date(dateString);
            if (!isNaN(date.getTime())) {
                return date.toISOString().split('T')[0];
            }
        } catch (e) {
            // ignore
        }
        return null;
    }

    /**
     * שמירת עריכה
     */
    async saveEditing() {
        console.log("🔄 saveEditing נקרא");
        if (!this.currentEditingElement) {
            console.warn("⚠️ אין אלמנט עריכה נוכחי");
            return;
        }

        const wrapper = document.querySelector('.inline-editor');
        if (!wrapper) {
            console.warn("⚠️ לא נמצא wrapper של העריכה");
            return;
        }

        const input = wrapper.querySelector('input, select, textarea');
        if (!input) {
            console.warn("⚠️ לא נמצא שדה קלט");
            return;
        }

        const newValue = input.value.trim();
        console.log("📝 ערך חדש:", newValue, "ערך מקורי:", this.originalValue);

        if (newValue === this.originalValue) {
            console.log("🔄 הערך לא השתנה, מבטל עריכה");
            this.cancelEditing();
            return;
        }

        // הצגת מצב טעינה
        const saveBtn = wrapper.querySelector('.btn-success');
        if (!saveBtn) {
            console.warn("⚠️ לא נמצא כפתור שמירה");
            return;
        }

        const originalSaveBtnContent = saveBtn.innerHTML;
        saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
        saveBtn.disabled = true;
        console.log("⏳ מתחיל שמירה...");

        try {
            // שמירה לשרת
            const success = await this.saveToServer(newValue);
            console.log("📤 תוצאת שמירה:", success);
            
            if (success) {
                // עדכון הטקסט המוצג
                this.currentEditingElement.textContent = this.formatDisplayValue(newValue, input);
                this.stopEditing();
                
                // הצגת הודעת הצלחה
                this.showToast('✅ השדה עודכן בהצלחה', 'success');
                console.log("✅ עריכה הושלמה בהצלחה");
            } else {
                throw new Error('שגיאה בשמירה לשרת');
            }
        } catch (error) {
            console.error('❌ שגיאה בשמירת עריכה:', error);
            saveBtn.innerHTML = originalSaveBtnContent;
            saveBtn.disabled = false;
            this.showToast('❌ שגיאה בעדכון השדה', 'error');
        }
    }

    /**
     * עיצוב ערך לתצוגה
     */
    formatDisplayValue(value, input) {
        if (input.tagName === 'SELECT') {
            const selectedOption = input.querySelector(`option[value="${value}"]`);
            return selectedOption ? selectedOption.textContent : value;
        }
        return value;
    }

    /**
     * שמירה לשרת
     */
    async saveToServer(newValue) {
        const fieldName = this.currentEditingElement.getAttribute('data-field-name');
        console.log("🔍 שם השדה:", fieldName);
        
        if (!fieldName) {
            console.warn('⚠️ לא נמצא שם שדה לשמירה');
            return false;
        }

        // זיהוי הליד/לקוח מהדף
        const leadId = this.extractEntityId('lead');
        const customerId = this.extractEntityId('customer');
        console.log("🆔 Lead ID:", leadId, "Customer ID:", customerId);

        if (!leadId && !customerId) {
            console.warn('⚠️ לא נמצא ID של ליד או לקוח');
            return false;
        }

        const data = {
            field: fieldName,
            value: newValue
        };

        const url = leadId ? `/leads/${leadId}/inline-update` : `/customers/${customerId}/inline-update`;
        console.log("🌐 URL לשמירה:", url);
        console.log("📦 נתונים לשמירה:", data);

        try {
            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: JSON.stringify(data)
            });

            console.log("📡 תגובת שרת:", response.status, response.statusText);

            if (response.ok) {
                const result = await response.json();
                console.log("📄 תוכן התגובה:", result);
                return result.status === 'success' || result.success === true;
            } else {
                const errorText = await response.text();
                console.error("❌ שגיאת שרת:", response.status, errorText);
                return false;
            }
        } catch (error) {
            console.error("❌ שגיאת רשת:", error);
            return false;
        }
    }

    /**
     * חילוץ ID מהדף
     */
    extractEntityId(type) {
        // ניסיון חילוץ מהURL
        const urlMatch = window.location.pathname.match(new RegExp(`/${type}/(\\d+)`));
        if (urlMatch) return urlMatch[1];

        const viewMatch = window.location.pathname.match(new RegExp(`/view_${type}/(\\d+)`));
        if (viewMatch) return viewMatch[1];

        // ניסיון חילוץ מהדף
        const idElement = document.querySelector(`[data-${type}-id]`);
        if (idElement) return idElement.getAttribute(`data-${type}-id`);

        return null;
    }

    /**
     * ביטול עריכה
     */
    cancelEditing() {
        this.stopEditing();
    }

    /**
     * עצירת עריכה
     */
    stopEditing() {
        if (!this.currentEditingElement) return;

        const wrapper = document.querySelector('.inline-editor');
        if (wrapper) {
            wrapper.remove();
        }

        this.currentEditingElement.style.display = '';
        this.currentEditingElement.style.backgroundColor = '';
        this.currentEditingElement.style.boxShadow = '';
        
        this.currentEditingElement = null;
        this.originalValue = null;
    }

    /**
     * הצגת הודעת toast
     */
    showToast(message, type = 'info') {
        // יצירת toast אם לא קיים
        let toastContainer = document.querySelector('.toast-container');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            toastContainer.style.zIndex = '9999';
            document.body.appendChild(toastContainer);
        }

        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type === 'success' ? 'success' : 'danger'} border-0`;
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.parentNode.parentNode.remove()"></button>
            </div>
        `;

        toastContainer.appendChild(toast);

        // הסרה אוטומטית
        setTimeout(() => {
            if (toast.parentNode) {
                toast.remove();
            }
        }, 3000);
    }
}

// יצירת instance גלובלי
let inlineEditor;

document.addEventListener('DOMContentLoaded', () => {
    inlineEditor = new InlineEditor();
    window.inlineEditor = inlineEditor; // הפיכה לגלובלית
    console.log("🎯 InlineEditor זמין גלובלית");
});

// פונקציה ציבורית לסימון שדות חדשים
window.markAsEditable = function(selector, fieldName, fieldType = 'text') {
    const elements = document.querySelectorAll(selector);
    elements.forEach(el => {
        el.classList.add('editable');
        el.setAttribute('data-field-name', fieldName);
        el.setAttribute('data-field-type', fieldType);
        if (inlineEditor) {
            inlineEditor.addEditableAttributes(el);
        }
    });
};