/**
 * JavaScript עבור טפסי קלט בדפי נחיתה
 * מטפל בשליחת טפסים באמצעות AJAX ומציג הודעות למשתמש
 */

// רק כאשר המסמך מוכן
$(document).ready(function() {
    // לכידת אירועי שליחת טופס
    $('.sms-landing-form').on('submit', function(e) {
        e.preventDefault();
        
        const form = $(this);
        const submitBtn = form.find('button[type="submit"]');
        const originalBtnText = submitBtn.html();
        const formData = new FormData(form[0]);
        
        // הוספת שדה קטגוריית עסק אם לא קיים
        if (!formData.has('business_category') && form.data('business-category')) {
            formData.append('business_category', form.data('business-category'));
        }
        
        // בדיקת תקינות בסיסית
        if (!validateForm(form)) {
            return false;
        }
        
        // שינוי הכפתור למצב טעינה
        submitBtn.html('<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> שולח...');
        submitBtn.prop('disabled', true);
        
        // שליחת הטופס באמצעות AJAX
        $.ajax({
            url: form.attr('action'),
            type: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            success: function(response) {
                // הצגת הודעת הצלחה
                form.html('<div class="alert alert-success text-center p-4 mt-4">' +
                          '<i class="bi bi-check-circle-fill fs-1 d-block mb-3"></i>' +
                          '<h4>פנייתך התקבלה בהצלחה!</h4>' +
                          '<p>נצור עמך קשר בהקדם.</p>' +
                          '</div>');
                
                // הפנייה לכתובת אחרת אם הוגדרה
                if (response.redirect_url) {
                    setTimeout(function() {
                        window.location.href = response.redirect_url;
                    }, 1500);
                }
            },
            error: function(xhr, status, error) {
                // החזרת הכפתור למצב רגיל
                submitBtn.html(originalBtnText);
                submitBtn.prop('disabled', false);
                
                // הצגת הודעת שגיאה
                let errorMessage = 'אירעה שגיאה בשליחת הטופס. אנא נסו שוב בקרוב.';
                
                try {
                    const response = JSON.parse(xhr.responseText);
                    if (response.message) {
                        errorMessage = response.message;
                    }
                } catch (e) {}
                
                // הצגת הודעת שגיאה מתחת לכפתור
                if (!form.find('.error-message').length) {
                    form.append('<div class="error-message alert alert-danger mt-3">' + errorMessage + '</div>');
                } else {
                    form.find('.error-message').html(errorMessage).show();
                }
            }
        });
    });
    
    // תיקוף מספר טלפון בזמן אמת
    $('input[name="phone"]').on('blur', function() {
        validatePhoneNumber($(this));
    });
    
    // תיקוף אימייל בזמן אמת
    $('input[name="email"]').on('blur', function() {
        validateEmail($(this));
    });
});

/**
 * בדיקת תקינות טופס מלא
 */
function validateForm(form) {
    let isValid = true;
    
    // בדיקת שם
    const nameInput = form.find('input[name="name"]');
    if (nameInput.val().trim() === '') {
        showError(nameInput, 'שם הוא שדה חובה');
        isValid = false;
    } else {
        removeError(nameInput);
    }
    
    // בדיקת טלפון
    const phoneInput = form.find('input[name="phone"]');
    if (!validatePhoneNumber(phoneInput)) {
        isValid = false;
    }
    
    // בדיקת אימייל אם קיים ויש בו ערך
    const emailInput = form.find('input[name="email"]');
    if (emailInput.length && emailInput.val().trim() !== '' && !validateEmail(emailInput)) {
        isValid = false;
    }
    
    return isValid;
}

/**
 * בדיקת תקינות מספר טלפון
 */
function validatePhoneNumber(input) {
    const value = input.val().trim();
    // דגם למספר טלפון ישראלי - מתחיל ב05, 07, 0ד, והמשך המספר
    const phonePattern = /^0(5[^7]|[23489])[0-9]{7}$/;
    
    if (value === '') {
        showError(input, 'מספר טלפון הוא שדה חובה');
        return false;
    } else if (!phonePattern.test(value)) {
        showError(input, 'אנא הזינו מספר טלפון ישראלי תקין (10 ספרות)');
        return false;
    } else {
        removeError(input);
        return true;
    }
}

/**
 * בדיקת תקינות כתובת אימייל
 */
function validateEmail(input) {
    const value = input.val().trim();
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    
    if (value !== '' && !emailPattern.test(value)) {
        showError(input, 'אנא הזינו כתובת אימייל תקינה');
        return false;
    } else {
        removeError(input);
        return true;
    }
}

/**
 * הצגת הודעת שגיאה עבור שדה
 */
function showError(input, message) {
    input.addClass('is-invalid');
    
    // בדיקה אם יש כבר הודעת שגיאה
    const feedbackElement = input.next('.invalid-feedback');
    if (feedbackElement.length) {
        feedbackElement.html(message);
    } else {
        input.after('<div class="invalid-feedback">' + message + '</div>');
    }
}

/**
 * הסרת הודעת שגיאה משדה
 */
function removeError(input) {
    input.removeClass('is-invalid').addClass('is-valid');
    const feedbackElement = input.next('.invalid-feedback');
    if (feedbackElement.length) {
        feedbackElement.remove();
    }
}
