/**
 * לטיפול בטופס לידים לדפי נחיתה
 * הקוד מטפל בשליחת הטופס ל-API
 */

document.addEventListener('DOMContentLoaded', function() {
    // איתור כל הטפסים עם הclass 'sms-landing-form'
    const forms = document.querySelectorAll('.sms-landing-form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // השג את כל הנתונים מהטופס
            const formData = new FormData(form);
            const jsonData = {};
            
            // המר את הנתונים לJSON
            for (const [key, value] of formData.entries()) {
                jsonData[key] = value;
            }
            
            // הוסף את קטגוריית העסק מתוך data-attribute
            jsonData.business_category = form.dataset.businessCategory || 'real_estate';
            
            // הצג הודעת טעינה
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalBtnText = submitBtn.innerHTML;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> שולח...';
            
            // שלח את הנתונים ל-API
            fetch(form.action, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(jsonData)
            })
            .then(response => response.json())
            .then(data => {
                // איפוס הטופס
                form.reset();
                
                // הצג הודעת הצלחה
                const successMessageDiv = document.createElement('div');
                successMessageDiv.className = 'alert alert-success mt-3';
                successMessageDiv.role = 'alert';
                successMessageDiv.innerHTML = data.message || 'פנייתך התקבלה בהצלחה! ניצור איתך קשר בקרוב.';
                
                // הוסף את ההודעה אחרי הטופס
                form.parentNode.insertBefore(successMessageDiv, form.nextSibling);
                
                // הסתר את ההודעה אחרי 5 שניות
                setTimeout(() => {
                    successMessageDiv.remove();
                }, 5000);
                
                // שחזר את הכפתור
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalBtnText;
                
                // אם יש URL להפניה - עבור אליו
                if (data.redirect_url) {
                    setTimeout(() => {
                        window.location.href = data.redirect_url;
                    }, 500);
                }
            })
            .catch(error => {
                console.error('Error:', error);
                
                // הצג הודעת שגיאה
                const errorMessageDiv = document.createElement('div');
                errorMessageDiv.className = 'alert alert-danger mt-3';
                errorMessageDiv.role = 'alert';
                errorMessageDiv.textContent = 'אירעה שגיאה בשליחת הטופס. אנא נסה שוב מאוחר יותר.';
                
                // הוסף את ההודעה אחרי הטופס
                form.parentNode.insertBefore(errorMessageDiv, form.nextSibling);
                
                // הסתר את ההודעה אחרי 5 שניות
                setTimeout(() => {
                    errorMessageDiv.remove();
                }, 5000);
                
                // שחזר את הכפתור
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalBtnText;
            });
        });
    });
});
