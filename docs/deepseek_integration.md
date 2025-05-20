# אינטגרציה עם DeepSeek עבור ניתוח הודעות

מסמך זה מתאר את האינטגרציה של מערכת SMS AI Dashboard עם שירות הבינה המלאכותית DeepSeek לניתוח הודעות והפקת תובנות.

## תוכן עניינים
1. [סקירה כללית](#סקירה-כללית)
2. [תהליך ניתוח הודעות](#תהליך-ניתוח-הודעות)
3. [מודל ה-DeepSeek בשימוש](#מודל-ה-deepseek-בשימוש)
4. [מבנה הפרומפט](#מבנה-הפרומפט)
5. [מבנה התשובה](#מבנה-התשובה)
6. [אופטימיזציה וביצועים](#אופטימיזציה-וביצועים)
7. [טיפול בשגיאות](#טיפול-בשגיאות)
8. [הגדרות וסודות](#הגדרות-וסודות)

## סקירה כללית

DeepSeek הוא מודל שפה רב עוצמה (LLM) המשמש במערכת שלנו לניתוח הודעות SMS וחילוץ מידע ותובנות מהן. האינטגרציה עם DeepSeek מאפשרת למערכת לנתח הודעות מטקסט חופשי ולהפיק מהן תובנות מובנות כגון:

- כוונת המשתמש (intent)
- רגש (sentiment)
- נושאים (topics)
- ישויות (entities)
- סיווג קטגוריה עסקית (business_category)
- רמת דחיפות (priority)
- סוג תגובה מומלץ (response_type)

הניתוח המבוסס על DeepSeek הוא חלק מרכזי במערכת ומאפשר את הפונקציונליות החכמה שלה.

## תהליך ניתוח הודעות

כאשר מתקבלת הודעת SMS חדשה במערכת, היא עוברת תהליך ניתוח אוטומטי:

1. **קבלת ההודעה** - המערכת מקבלת הודעה חדשה דרך הwebhook או API
2. **הכנת הפרומפט** - המערכת בונה פרומפט מותאם לניתוח ההודעה, כולל הקשר משיחות קודמות אם קיים
3. **שליחה ל-DeepSeek API** - הפרומפט נשלח ל-API של DeepSeek
4. **קבלת התשובה** - המערכת מקבלת את תוצאות הניתוח מ-DeepSeek
5. **עיבוד ושמירה** - תוצאות הניתוח מעובדות ונשמרות במסד הנתונים
6. **קבלת החלטות** - המערכת פועלת על בסיס הניתוח (למשל, שולחת תגובה אוטומטית אם צריך)

## מודל ה-DeepSeek בשימוש

המערכת משתמשת במודל הבא של DeepSeek:

```
deepseek-chat
```

מודל זה נבחר בשל יכולתו הגבוהה להבין הקשר, ניתוח רגשות, וסיווג טקסט בשפות שונות, כולל עברית. המודל תומך גם במשפטים קצרים שהם אופייניים להודעות SMS.

## מבנה הפרומפט

הפרומפט המועבר ל-DeepSeek בנוי באופן מיוחד כדי להפיק את הניתוח המדויק ביותר. הנה מבנה הפרומפט הבסיסי:

```
Analyze the following SMS message and provide detailed structured output with these fields:
- sentiment: (positive, negative, neutral, or mixed)
- primary_intent: (question, complaint, inquiry, feedback, request, response, etc.)
- secondary_intent: (additional intent if any, or null)
- category: (support, sales, billing, technical, personal, general, etc.) 
- topics: (array of specific topics mentioned in the message)
- entities: (array of specific named entities like products, services, dates, etc.)
- is_urgent: (true or false based on urgency)
- priority_level: (1-5 scale, where 5 is highest priority)
- suggested_response_type: (automated, template, personal_follow_up)
- tone: (formal, casual, angry, satisfied, confused, etc.)
- language: (detected language of the message - use 'he' for Hebrew)
- summary: (brief 1-2 sentence summary)
- business_category: Classify this message into EXACTLY ONE of these business categories, paying careful attention to these specific criteria:

1. "real_estate" - If the message mentions real estate, properties, apartments, houses, land, rentals, purchases of property, real estate agents, locations related to property, or property features.

2. "web_development" - If the message mentions websites, web applications, hosting, domains, AI development, software development, programming, digital services, or online tools.

3. "education" - If the message mentions courses, training, workshops, learning, teaching, educational materials, classes, or professional development.

4. "general" - If the message cannot be clearly classified as any of the above categories.

SMS Message:
{message_content}

Previous conversation context (if any):
{context}
```

במקרים בהם יש כמה הודעות קודמות באותו שרשור, המערכת מוסיפה את ההודעות הללו בחלק ה-context כדי לאפשר ניתוח בהקשר רחב יותר.

## מבנה התשובה

התשובה המתקבלת מ-DeepSeek היא בפורמט JSON ומכילה את כל השדות שהתבקשו בפרומפט. דוגמה לתשובה:

```json
{
  "sentiment": "positive",
  "primary_intent": "inquiry",
  "secondary_intent": "request",
  "category": "sales",
  "topics": ["property", "viewing", "apartment"],
  "entities": ["Haifa", "apartment", "next week"],
  "is_urgent": false,
  "priority_level": 3,
  "suggested_response_type": "template",
  "tone": "formal",
  "language": "he",
  "summary": "הלקוח מתעניין בצפייה בדירה בחיפה בשבוע הבא",
  "business_category": "real_estate"
}
```

## אופטימיזציה וביצועים

כדי לשפר את הביצועים ולהפחית עלויות, המערכת מיישמת מספר אסטרטגיות:

1. **ניתוח מבוסס סף** - רק הודעות מעל אורך מסוים או בעלות מאפיינים מסוימים נשלחות לניתוח
2. **מטמון (Caching)** - תוצאות ניתוח דומות נשמרות במטמון לשימוש חוזר
3. **ניתוח אסינכרוני** - הניתוח מתבצע בתהליך אסינכרוני כדי לא לעכב את המערכת
4. **הגבלת הקשר** - רק מספר מוגבל של הודעות קודמות נכללות בהקשר

## טיפול בשגיאות

במקרה של שגיאות בתקשורת עם DeepSeek API, המערכת נוקטת במספר אסטרטגיות:

1. **ניסיונות חוזרים** - במקרה של שגיאת רשת או תקשורת, המערכת מנסה שוב עד 3 פעמים
2. **ניתוח מינימלי** - במקרה של כשל מתמשך, המערכת משתמשת בניתוח בסיסי מבוסס חוקים
3. **רישום שגיאות** - כל השגיאות נרשמות לצורך ניטור ופתרון בעיות
4. **התראות** - במקרה של שגיאות חוזרות, המערכת שולחת התראה למנהל המערכת

## הגדרות וסודות

האינטגרציה עם DeepSeek מוגדרת בקובץ `config.py`:

```python
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = os.environ.get("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
```

המפתח (API Key) נשמר כמשתנה סביבה ולא מופיע בקוד עצמו מטעמי אבטחה.

---

האינטגרציה עם DeepSeek מהווה רכיב מרכזי במערכת SMS AI Dashboard, ומאפשרת את יכולות הניתוח החכמות שהופכות את המערכת מפתרון שליחת הודעות פשוט למערכת אינטליגנטית לניהול לקוחות ולידים. הניתוח האוטומטי של הודעות מסייע למשתמשי המערכת להבין טוב יותר את צרכי הלקוחות, לסווג פניות, ולהגיב באופן יעיל ומדויק יותר.