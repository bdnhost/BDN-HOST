# SMS4FREE Sender Verification Issue

## הבעיה
המספר 0584995151 לא יכול לקבל הודעות ב-SMS4FREE מכיוון שהוא לא מוכר כמספר נמען חוקי.

## הודעת השגיאה
```
{
  "status": -3,
  "message": "Please check that you entered recipients and that the numbers you entered are correct"
}
```

## הודעת השגיאה הקודמת (אימות שולח)
```
{
  "status": -6,
  "message": "Need to verify sender number, for the first time it is necessary to send a message through the website on the Send SMS page in this url: https://www.sms4free.co.il/SendSMS.html"
}
```

## הפתרון
כדי לתקן את זה, צריך לאשר את המספר 0584995151 כשולח חוקי:

1. **לכנס לאתר SMS4FREE**: https://www.sms4free.co.il/SendSMS.html
2. **לשלוח הודעה ראשונה** מהמספר 0584995151 דרך האתר (לא דרך API)
3. **לאשר את המספר** במערכת שלהם
4. **לבדוק שהמספר עובד** דרך API

## מספרי השולח הנוכחיים
- ✅ **0532062346** - מאושר ועובד (מספר ראשי)
- ✅ **0544995151** - מאושר ועובד (מספר טסט)
- ❌ **0584995151** - לא מאושר (צריך אישור)

## הנחיות לפעולה
1. אשר את המספר 0584995151 ב-SMS4FREE
2. לאחר האישור, המערכת תוכל לשלוח תגובות למספר המקורי
3. כל הודעה שמגיעה מ-0584995151 תקבל תגובה חזרה לאותו מספר

## הערות
- המערכת כבר מוגדרת נכון לשלוח למספר המקורי
- הבעיה היחידה היא שהמספר 0584995151 לא מאושר כשולח
- לאחר האישור, הכל יעבוד בצורה אוטומטית