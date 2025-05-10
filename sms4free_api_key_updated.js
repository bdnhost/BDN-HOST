// קוד מעודכן לקבלת API Key לתקשורת עם המערכת

// קבלת API Key מאחד המקורות האפשריים
function getApiKey() {
  // נסה להשתמש במפתח API מוגדר מראש
  const predefinedKey = "356aa738-5edc-47df-ae92-9e685f167721"; 
  
  // בדוק אם יש מפתח מוגדר בסביבה - במידה ויש הגדרות סביבה שונות
  // const envKey = process.env.SMS_API_KEY;
  
  // החזר את המפתח המתאים
  return predefinedKey;
}

// החזרת האובייקט עם המפתח
return {
  apiKey: getApiKey(),
  timestamp: new Date().toISOString()
};