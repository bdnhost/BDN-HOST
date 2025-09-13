/**
 * תיקון סופי ומוחלט לבעיית המודלים הקפואים
 * פותר את הבעיה של שדות הקלט שלא עובדים
 */

console.log('🔧 Modal Fix Ultimate loading...');

// פתרון מיידי לבעיית השדות הקפואים
function fixModalInputs() {
    // תקן את כל השדות בכל המודלים
    const allInputs = document.querySelectorAll('.modal input, .modal textarea, .modal select');
    
    allInputs.forEach(input => {
        // הסר כל התכונות שעלולות לחסום
        input.removeAttribute('readonly');
        input.removeAttribute('disabled');
        input.style.pointerEvents = 'auto';
        input.style.userSelect = 'auto';
        input.style.cursor = 'text';
        
        // וודא שהשדה זמין לעריכה
        input.setAttribute('tabindex', '0');
        
        // הסר כל CSS שעלול לחסום
        input.style.opacity = '1';
        input.style.visibility = 'visible';
        input.style.zIndex = 'auto';
        
        // הוסף אירועים לוודא פעילות - ללא preventDefault
        input.addEventListener('focus', function(e) {
            console.log('📝 Input focused:', this.name || this.id);
            this.style.backgroundColor = '#ffffff';
            this.style.border = '2px solid #007bff';
        });
        
        input.addEventListener('click', function(e) {
            console.log('👆 Input clicked:', this.name || this.id);
            e.stopPropagation();
            this.focus();
        });
        
        // וודא שהשדה מקבל מיקוד במקלדת
        input.addEventListener('keydown', function(e) {
            console.log('⌨️ Key pressed:', e.key, 'in', this.name || this.id);
        });
    });
    
    console.log('✅ Fixed', allInputs.length, 'modal inputs');
}

// פתרון למודלים של Bootstrap שנתקעים
function fixBootstrapModals() {
    // אתחל מחדש את כל המודלים - אבל השאר את fade עבור אנימציות
    document.querySelectorAll('.modal').forEach(modal => {
        // וודא שהמודל זמין לאינטראקציה
        modal.style.pointerEvents = 'auto';
        modal.style.userSelect = 'auto';
        
        // תקן את תוכן המודל
        const modalContent = modal.querySelector('.modal-content');
        if (modalContent) {
            modalContent.style.pointerEvents = 'auto';
            modalContent.style.userSelect = 'auto';
        }
    });
    
    console.log('✅ Fixed Bootstrap modals');
}

// פתרון לכפתורים שלא עובדים
function fixModalButtons() {
    document.querySelectorAll('.modal button, .modal .btn').forEach(button => {
        button.style.pointerEvents = 'auto';
        button.style.userSelect = 'auto';
        button.removeAttribute('disabled');
        
        // אל תוסיף event listener נוסף שעלול להפריע
        // הכפתור צריך לעבוד עם האירועים המקוריים שלו (onclick)
    });
    
    console.log('✅ Fixed modal buttons');
}

// פונקציה מרכזית לתיקון כל הבעיות
function ultimateModalFix() {
    console.log('🚀 Running ultimate modal fix...');
    
    fixBootstrapModals();
    fixModalInputs();
    fixModalButtons();
    
    // תיקון מיידי יחיד במקום interval שגורם להקפאה
    setTimeout(() => {
        fixModalInputs();
        console.log('✅ Ultimate modal fix completed');
    }, 500);
}

// ביטול זמני של תיקונים אוטומטיים להבנת הבעיה
console.log('🔧 Modal fix disabled temporarily for debugging...');

// ביטול זמני - נבדוק אם המודל עובד ללא תיקונים
// document.addEventListener('shown.bs.modal', function(e) {
//     console.log('🔧 Modal opened, applying fixes...');
//     setTimeout(() => {
//         fixModalInputs();
//         fixModalButtons();
//     }, 100);
// });

// ביטול זמני - בודקים אם המודל עובד ללא תיקונים
// document.addEventListener('click', function(e) {
//     if (e.target.getAttribute('data-bs-toggle') === 'modal' || 
//         e.target.closest('[data-bs-toggle="modal"]')) {
//         console.log('🔧 Modal trigger clicked, preparing fixes...');
//         setTimeout(() => {
//             fixModalInputs();
//             fixModalButtons();
//         }, 300);
//     }
// });

console.log('✅ Modal Fix Ultimate loaded and ready!');