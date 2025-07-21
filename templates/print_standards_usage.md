# מדריך שימוש בתקן הדפסה אחיד

## קבצים שנוצרו:
- `static/css/print-standard.css` - תקן CSS להדפסה
- התבנית `templates/quote_view.html` עודכנה לשימוש בתקן

## מחלקות CSS תקניות להדפסה:

### כותרת מסמך:
```html
<div class="document-header print-document-header">
    <h1>סוג המסמך</h1>
    <div class="document-details">
        פרטי המסמך
    </div>
</div>
```

### פרטי חברה ולקוח:
```html
<div class="company-customer-section print-company-customer document-section">
    <div class="row">
        <div class="col-md-6">
            <h4 class="section-title">פרטי החברה</h4>
            <div class="info-item">פרטים...</div>
        </div>
        <div class="col-md-6">
            <h4 class="section-title">פרטי הלקוח</h4>
            <div class="info-item">פרטים...</div>
        </div>
    </div>
</div>
```

### טבלת פריטים:
```html
<div class="print-items-table document-section">
    <h4 class="section-title">פריטי המסמך</h4>
    <table class="document-table">
        <thead>
            <tr>
                <th>עמודה 1</th>
                <th>עמודה 2</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td>נתונים</td>
                <td>נתונים</td>
            </tr>
        </tbody>
    </table>
</div>
```

### סיכום סכומים:
```html
<div class="document-total print-total-section document-section">
    <h3 class="section-title">סה"כ</h3>
    <div class="total-details">פירוט הסכומים</div>
    <div class="total-amount">₪1,000</div>
</div>
```

### הערות:
```html
<div class="document-notes print-notes-section document-section">
    <h4 class="section-title">הערות</h4>
    <div class="content-box">
        <p class="document-text">תוכן ההערות</p>
    </div>
</div>
```

### תנאים:
```html
<div class="document-terms print-terms-section document-section">
    <h4 class="section-title">תנאים</h4>
    <div class="content-box">
        <p class="document-text">תוכן התנאים</p>
    </div>
</div>
```

### חתימות:
```html
<div class="signature-section">
    <div class="signature-box">
        <div class="signature-title">חתימת הלקוח</div>
    </div>
    <div class="signature-box">
        <div class="signature-title">חתימת החברה</div>
    </div>
</div>
```

## מחלקות עזר:
- `.document-section` - מרווח תקני בין קטעים
- `.document-subsection` - מרווח תקני בין תת-קטעים
- `.document-text` - טקסט רגיל
- `.document-text-small` - טקסט קטן
- `.page-break` - מעבר דף
- `.page-break-avoid` - מניעת מעבר דף
- `.print-hide` - הסתרה בהדפסה
- `.rtl-fix` - תיקון RTL
- `.print-highlight` - הדגשה בהדפסה
- `.print-important` - טקסט חשוב בהדפסה

## הוראות יישום:
1. הוסף את הקישור ל-CSS בכותרת HTML:
   ```html
   <link href="{{ url_for('static', filename='css/print-standard.css') }}" rel="stylesheet">
   ```

2. השתמש במחלקות התקניות בתבנית

3. וודא שכל האלמנטים האינטראקטיביים מסומנים עם `.print-hide` או `.action-buttons`

## עדיפויות עיצוב:
- יישור RTL אוטומטי
- גופנים ברורים להדפסה
- גבולות ברורים לטבלאות
- מרווחים אחידים
- הסתרת אלמנטים לא רצויים בהדפסה
- תמיכה מלאה בעברית