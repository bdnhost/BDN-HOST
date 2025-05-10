// פונקציה מעודכנת לחילוץ נתוני הודעה מבקשת webhook

// פונקציית עזר לחילוץ נתונים מהבקשה
function extractData(items) {
  // וידוא שיש פריטים
  if (!Array.isArray(items) || items.length === 0) {
    return { success: false, error: 'No items in request' };
  }
  
  const item = items[0];
  let sender = null;
  let message = null;
  let rawData = {};
  
  // בדיקה בגוף הבקשה (לפי הפורמט שקיבלנו)
  if (item.body) {
    rawData = item.body;
    sender = item.body.sender;
    message = item.body.msg;  // שים לב שהשדה נקרא msg ולא message
  }
  
  // בדיקת מיקומים אפשריים נוספים לנתוני השולח וההודעה
  if ((!sender || !message) && item.json) {
    sender = sender || item.json.sender || item.json.from || item.json.phoneNumber;
    message = message || item.json.message || item.json.text || item.json.msg;
  }
  
  // בדיקה בפרמטרים בכתובת ה-URL
  if ((!sender || !message) && item.params) {
    sender = sender || item.params.sender || item.params.from || item.params.phoneNumber;
    message = message || item.params.message || item.params.text || item.params.msg;
  }
  
  // בדיקה בפרמטרים מה-queryString
  if ((!sender || !message) && item.query) {
    sender = sender || item.query.sender || item.query.from || item.query.phoneNumber;
    message = message || item.query.message || item.query.text || item.query.msg;
  }
  
  // ניקוי מספר הטלפון (הסרת תווים לא רצויים)
  if (sender && typeof sender === 'string') {
    sender = sender.replace(/^\\+/, '').trim();
    // אם המספר מתחיל ב-972, המר אותו ל-0
    if (sender.startsWith('972')) {
      sender = '0' + sender.substring(3);
    }
  }
  
  if (!sender) {
    sender = 'unknown';
  }
  
  if (!message) {
    message = '';
  }
  
  console.log(`חילוץ נתונים: שולח=${sender}, הודעה=${message}`);
  
  // יצירת אובייקט עם הנתונים המחולצים
  return {
    success: true,
    data: {
      sender: sender,
      message: message,
      timestamp: new Date().toISOString(),
      raw: JSON.stringify(rawData)
    }
  };
}

// הפעלת הפונקציה על הקלט
const result = extractData($input.all());

// בניית התוצאה
return {
  success: result.success,
  sender: result.data ? result.data.sender : null,
  message: result.data ? result.data.message : null,
  timestamp: result.data ? result.data.timestamp : null,
  json: result.data ? result.data : null 
};