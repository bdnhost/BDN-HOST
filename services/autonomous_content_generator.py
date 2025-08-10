"""
Autonomous Content Generator - מנגנון אוטונומי ליצירת תוכן חסר

מערכת אוטונומית שמנתחת הודעות ושיחות ויוצרת תוכן חסר כדי לשפר תשובות עתידיות.
כאשר מזוהה חוסר במידע (קורסים, סיליבוסים, מוצרים וכו'), המערכת יוצרת אותם באופן אוטומטי.
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import re

from services.enhanced_llm_service import enhanced_llm_service
from services.timezone_service import israel_now
from models import db, Message, Product, Brand

logger = logging.getLogger(__name__)

class ContentType(Enum):
    """סוגי תוכן שניתן ליצור אוטונומית"""
    COURSE = "course"
    SYLLABUS = "syllabus" 
    PRODUCT = "product"
    SERVICE = "service"
    FAQ = "faq"
    GUIDE = "guide"
    TEMPLATE = "template"

@dataclass
class ContentGap:
    """תיאור פער תוכן שזוהה"""
    content_type: ContentType
    topic: str
    business_category: str
    customer_request: str
    context: str
    priority: int  # 1-10
    identified_at: datetime
    
class ContentRequest:
    """מחלקה לניהול בקשות תוכן"""
    def __init__(self):
        self.gaps: List[ContentGap] = []
        
    def add_gap(self, gap: ContentGap):
        """הוספת פער תוכן חדש"""
        self.gaps.append(gap)
        
    def get_high_priority_gaps(self) -> List[ContentGap]:
        """קבלת פערי תוכן בעדיפות גבוהה"""
        return [gap for gap in self.gaps if gap.priority >= 7]

class AutonomousContentGenerator:
    """מנגנון אוטונומי ליצירת תוכן חסר"""
    
    def __init__(self):
        self.content_requests = ContentRequest()
        self.analysis_patterns = self._init_analysis_patterns()
        self.generation_templates = self._init_generation_templates()
        
    def _init_analysis_patterns(self) -> Dict[str, List[str]]:
        """אתחול דפוסי ניתוח להזיהוי פערי תוכן"""
        return {
            'course_requests': [
                r'יש לכם (קורס|הדרכה|קורסים) ב?(.+)',
                r'אפשר (הסיליבוס|סילבוס|תכנית לימודים)',
                r'איך (קורס|הדרכה) על (.+)',
                r'מה לומדים ב(קורס|הדרכה) (.+)',
                r'יש (הדרכות|קורסים) על (.+)',
            ],
            'product_requests': [
                r'יש לכם (.+) עבור (.+)',
                r'מה המחיר של (.+)',
                r'איזה (.+) אתם מציעים',
                r'רוצה לקנות (.+)',
            ],
            'service_requests': [
                r'אתם עושים (.+)',
                r'יש לכם שירותי (.+)',
                r'מי מטפל ב(.+)',
                r'אפשר עזרה עם (.+)',
            ],
            'missing_info': [
                r'אין לי מידע על (.+)',
                r'לא יודע (.+)',
                r'צריך לבדוק (.+)',
                r'אחזור אליך עם (.+)',
            ]
        }
    
    def _init_generation_templates(self) -> Dict[ContentType, Dict]:
        """אתחול תבניות ליצירת תוכן"""
        return {
            ContentType.COURSE: {
                'structure': {
                    'title': 'שם הקורס',
                    'description': 'תיאור מקיף',
                    'duration': 'משך הקורס',
                    'target_audience': 'קהל יעד',
                    'prerequisites': 'דרישות קדם',
                    'syllabus': 'תכנית הלימודים',
                    'price': 'מחיר',
                    'outcomes': 'תוצאות הקורס'
                },
                'prompt_template': """
צור קורס מקצועי בנושא: {topic}
עבור תחום עסקי: {business_category}
על בסיס הבקשה: {customer_request}

הקורס צריך להיות:
- מקצועי וסמכותי
- מותאם לשוק הישראלי 
- עם תכנית לימודים מפורטת
- כולל דוגמאות מעשיות
- מחירי שוק הגוניים

החזר JSON עם המבנה הנדרש.
"""
            },
            ContentType.PRODUCT: {
                'structure': {
                    'name': 'שם המוצר',
                    'description': 'תיאור המוצר',
                    'features': 'תכונות עיקריות',
                    'benefits': 'יתרונות',
                    'price': 'מחיר',
                    'category': 'קטגוריה',
                    'target_market': 'שוק יעד'
                },
                'prompt_template': """
צור מוצר מקצועי: {topic}
עבור תחום עסקי: {business_category}
על בסיס הבקשה: {customer_request}

המוצר צריך להיות:
- רלוונטי לשוק הישראלי
- תחרותי במחיר
- עם תכונות ברורות
- מותאם לקהל היעד

החזר JSON עם המבנה הנדרש.
"""
            }
        }
    
    async def analyze_conversation_gaps(self, messages: List[Message], 
                                      business_category: str = None) -> List[ContentGap]:
        """ניתוח שיחה לזיהוי פערי תוכן"""
        gaps = []
        conversation_text = "\n".join([f"{getattr(msg, 'phone_number', 'unknown')}: {msg.content}" for msg in messages])
        
        logger.info(f"Analyzing conversation for content gaps: {len(messages)} messages")
        
        # ניתוח דפוסי בקשות
        for pattern_type, patterns in self.analysis_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, conversation_text, re.IGNORECASE | re.DOTALL)
                for match in matches:
                    gap = self._create_content_gap(match, pattern_type, messages, business_category)
                    if gap:
                        gaps.append(gap)
        
        # ניתוח AI מתקדם
        ai_gaps = await self._ai_analyze_gaps(conversation_text, business_category)
        gaps.extend(ai_gaps)
        
        # מיון לפי עדיפות
        gaps.sort(key=lambda x: x.priority, reverse=True)
        
        logger.info(f"Identified {len(gaps)} content gaps")
        return gaps
    
    def _create_content_gap(self, match, pattern_type: str, messages: List[Message], 
                           business_category: str) -> Optional[ContentGap]:
        """יצירת פער תוכן מתוך התאמת דפוס"""
        try:
            topic = match.group(1) if match.groups() else match.group(0)
            
            # קביעת סוג התוכן
            content_type_map = {
                'course_requests': ContentType.COURSE,
                'product_requests': ContentType.PRODUCT,
                'service_requests': ContentType.SERVICE,
                'missing_info': ContentType.FAQ
            }
            
            content_type = content_type_map.get(pattern_type, ContentType.GUIDE)
            
            # חישוב עדיפות
            priority = self._calculate_priority(topic, pattern_type, messages)
            
            return ContentGap(
                content_type=content_type,
                topic=topic.strip(),
                business_category=business_category or "כללי",
                customer_request=match.group(0),
                context=self._extract_context(match, messages),
                priority=priority,
                identified_at=israel_now()
            )
            
        except Exception as e:
            logger.error(f"Error creating content gap: {e}")
            return None
    
    def _calculate_priority(self, topic: str, pattern_type: str, messages: List[Message]) -> int:
        """חישוב עדיפות לפער תוכן"""
        priority = 5  # בסיס
        
        # עדיפות לפי סוג הבקשה
        type_priorities = {
            'course_requests': 8,
            'product_requests': 7,
            'service_requests': 6,
            'missing_info': 9  # עדיפות גבוהה למידע חסר
        }
        priority = type_priorities.get(pattern_type, 5)
        
        # עדיפות לפי תכיפות הבקשה
        topic_mentions = sum(1 for msg in messages if topic.lower() in msg.content.lower())
        if topic_mentions > 1:
            priority += min(topic_mentions, 3)
        
        return min(priority, 10)
    
    def _extract_context(self, match, messages: List[Message]) -> str:
        """חילוץ הקשר לבקשה"""
        # מציאת ההודעה שבה נמצאה ההתאמה
        for msg in messages:
            if match.group(0) in msg.content:
                # לקיחת 2 הודעות לפני ואחרי להקשר
                msg_index = messages.index(msg)
                context_msgs = messages[max(0, msg_index-2):min(len(messages), msg_index+3)]
                return " | ".join([f"{getattr(m, 'phone_number', 'unknown')}: {m.content}" for m in context_msgs])
        
        return match.group(0)
    
    async def _ai_analyze_gaps(self, conversation_text: str, business_category: str) -> List[ContentGap]:
        """ניתוח AI מתקדם לזיהוי פערי תוכן"""
        try:
            analysis_prompt = f"""
נתח את השיחה הבאה וזהה פערי תוכן שיכולים לשפר תשובות עתידיות:

שיחה:
{conversation_text}

תחום עסקי: {business_category}

זהה:
1. מידע חסר שהלקוח ביקש
2. קורסים/הדרכות שהוזכרו אך לא קיימים
3. מוצרים/שירותים שנדרשים
4. שאלות נפוצות שחוזרות

החזר JSON עם רשימת פערים:
{{
    "gaps": [
        {{
            "content_type": "course|product|service|faq",
            "topic": "נושא ספציפי",
            "description": "תיאור הפער",
            "priority": 1-10,
            "suggested_solution": "פתרון מוצע"
        }}
    ]
}}
"""
            
            response = enhanced_llm_service.analyze_message(
                analysis_prompt,
                business_category=business_category or "כללי",
                message_metadata={"analysis_type": "content_gap_analysis"}
            )
            
            if response and response.get('success'):
                ai_analysis = json.loads(response.get('analysis', '{}'))
                gaps = []
                
                for gap_data in ai_analysis.get('gaps', []):
                    content_type = ContentType(gap_data.get('content_type', 'guide'))
                    gap = ContentGap(
                        content_type=content_type,
                        topic=gap_data.get('topic', ''),
                        business_category=business_category or "כללי",
                        customer_request=gap_data.get('description', ''),
                        context=conversation_text[:200],  # חלק מההקשר
                        priority=gap_data.get('priority', 5),
                        identified_at=israel_now()
                    )
                    gaps.append(gap)
                
                return gaps
                
        except Exception as e:
            logger.error(f"Error in AI gap analysis: {e}")
            
        return []
    
    async def generate_missing_content(self, gap: ContentGap) -> Optional[Dict[str, Any]]:
        """יצירת תוכן חסר באופן אוטונומי"""
        try:
            logger.info(f"Generating content for gap: {gap.topic} ({gap.content_type.value})")
            
            template = self.generation_templates.get(gap.content_type)
            if not template:
                logger.warning(f"No template for content type: {gap.content_type}")
                return None
            
            # הכנת prompt ליצירת התוכן
            generation_prompt = template['prompt_template'].format(
                topic=gap.topic,
                business_category=gap.business_category,
                customer_request=gap.customer_request
            )
            
            # יצירת התוכן באמצעות AI
            response = enhanced_llm_service.analyze_message(
                generation_prompt,
                business_category=gap.business_category or "כללי",
                message_metadata={"analysis_type": "content_generation"}
            )
            
            if response and response.get('success'):
                generated_content = json.loads(response.get('analysis', '{}'))
                
                # הוספת מטא-דאטה
                generated_content.update({
                    'generated_at': israel_now().isoformat(),
                    'generated_by': 'autonomous_content_generator',
                    'source_gap': asdict(gap),
                    'content_type': gap.content_type.value
                })
                
                logger.info(f"Successfully generated content for: {gap.topic}")
                return generated_content
                
        except Exception as e:
            logger.error(f"Error generating content for gap {gap.topic}: {e}")
            
        return None
    
    async def process_and_store_content(self, gap: ContentGap) -> bool:
        """עיבוד ושמירת תוכן שנוצר"""
        try:
            content = await self.generate_missing_content(gap)
            if not content:
                return False
            
            # שמירה לפי סוג התוכן
            success = False
            
            if gap.content_type == ContentType.COURSE:
                success = await self._store_course(content, gap.business_category)
            elif gap.content_type == ContentType.PRODUCT:
                success = await self._store_product(content, gap.business_category)
            elif gap.content_type == ContentType.SERVICE:
                success = await self._store_service(content, gap.business_category)
            
            if success:
                logger.info(f"Successfully stored generated content: {gap.topic}")
                
            return success
            
        except Exception as e:
            logger.error(f"Error processing content for gap {gap.topic}: {e}")
            return False
    
    async def _store_product(self, content: Dict, business_category: str) -> bool:
        """שמירת מוצר שנוצר למאגר"""
        try:
            # מציאת הברנד המתאים
            brand = Brand.query.filter_by(business_category=business_category).first()
            if not brand:
                logger.warning(f"No brand found for category: {business_category}")
                return False
            
            # יצירת מוצר חדש
            product = Product()
            product.name = content.get('name', 'מוצר חדש')
            product.description = content.get('description', '')
            product.price = float(content.get('price', 0)) if content.get('price') else 0.0
            product.category = content.get('category', 'כללי')
            product.business_category = business_category
            product.brand_id = brand.id
            product.is_active = True
            product.created_at = israel_now()
            product.metadata = json.dumps({
                'auto_generated': True,
                'features': content.get('features', []),
                'benefits': content.get('benefits', []),
                'target_market': content.get('target_market', ''),
                'generated_content': content
            })
            
            db.session.add(product)
            db.session.commit()
            
            logger.info(f"Created new product: {product.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing product: {e}")
            db.session.rollback()
            return False
    
    async def _store_course(self, content: Dict, business_category: str) -> bool:
        """שמירת קורס שנוצר"""
        try:
            # כאן תוכל להוסיף טבלת קורסים או לשמור כמוצר מסוג מיוחד
            course_product = Product()
            course_product.name = content.get('title', 'קורס חדש')
            course_product.description = content.get('description', '')
            course_product.price = float(content.get('price', 0)) if content.get('price') else 0.0
            course_product.category = 'הדרכות וקורסים'
            course_product.business_category = business_category
            course_product.is_active = True
            course_product.created_at = israel_now()
            course_product.metadata = json.dumps({
                'auto_generated': True,
                'course_type': True,
                'duration': content.get('duration', ''),
                'target_audience': content.get('target_audience', ''),
                'prerequisites': content.get('prerequisites', ''),
                'syllabus': content.get('syllabus', ''),
                'outcomes': content.get('outcomes', ''),
                'generated_content': content
            })
            
            db.session.add(course_product)
            db.session.commit()
            
            logger.info(f"Created new course: {course_product.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing course: {e}")
            db.session.rollback()
            return False
    
    async def _store_service(self, content: Dict, business_category: str) -> bool:
        """שמירת שירות שנוצר"""
        # דומה ל_store_course אבל עבור שירותים
        return await self._store_course(content, business_category)
    
    async def autonomous_content_enhancement(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """תהליך אוטונומי לשיפור תוכן על בסיס הודעות אחרונות"""
        try:
            logger.info(f"Starting autonomous content enhancement for last {time_window_hours} hours")
            
            # קבלת הודעות אחרונות
            cutoff_time = israel_now() - timedelta(hours=time_window_hours)
            recent_messages = Message.query.filter(
                Message.created_at >= cutoff_time
            ).order_by(Message.created_at.desc()).all()
            
            if not recent_messages:
                logger.info("No recent messages to analyze")
                return {'status': 'no_messages', 'processed': 0}
            
            # קיבוץ הודעות לפי שרשור/שיחה
            conversations = self._group_messages_by_conversation(recent_messages)
            
            # ניתוח כל שיחה
            all_gaps = []
            for conversation in conversations:
                business_category = self._detect_business_category(conversation)
                gaps = await self.analyze_conversation_gaps(conversation, business_category)
                all_gaps.extend(gaps)
            
            # עיבוד פערים בעדיפות גבוהה
            high_priority_gaps = [gap for gap in all_gaps if gap.priority >= 7]
            processed_count = 0
            
            for gap in high_priority_gaps[:5]:  # עיבוד עד 5 פערים בכל ריצה
                success = await self.process_and_store_content(gap)
                if success:
                    processed_count += 1
            
            result = {
                'status': 'completed',
                'analyzed_messages': len(recent_messages),
                'conversations': len(conversations),
                'identified_gaps': len(all_gaps),
                'high_priority_gaps': len(high_priority_gaps),
                'processed_gaps': processed_count,
                'timestamp': israel_now().isoformat()
            }
            
            logger.info(f"Autonomous content enhancement completed: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Error in autonomous content enhancement: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _group_messages_by_conversation(self, messages: List[Message]) -> List[List[Message]]:
        """קיבוץ הודעות לשיחות לפי מספר טלפון וזמן"""
        conversations = {}
        
        for message in messages:
            # קיבוץ לפי מספר טלפון
            phone = getattr(message, 'phone_number', None) or getattr(message, 'sender_phone', None) or "unknown"
            if phone not in conversations:
                conversations[phone] = []
            conversations[phone].append(message)
        
        # מיון כל שיחה לפי זמן
        for phone in conversations:
            conversations[phone].sort(key=lambda x: getattr(x, 'created_at', israel_now()))
        
        return list(conversations.values())
    
    def _detect_business_category(self, messages: List[Message]) -> str:
        """זיהוי קטגוריה עסקית מתוך הודעות"""
        # ניתוח פשוט לפי מילות מפתח
        content = " ".join([msg.content for msg in messages])
        
        categories = {
            'web_development': ['אתר', 'אינטרנט', 'פיתוח', 'בניית אתרים', 'דומיין'],
            'real_estate': ['נדלן', 'דירה', 'בית', 'השכרה', 'מכירה'],
            'ai_training': ['AI', 'בינה מלאכותית', 'הדרכה', 'קורס'],
            'digital_marketing': ['שיווק', 'פרסום', 'קמפיין', 'פייסבוק', 'גוגל']
        }
        
        for category, keywords in categories.items():
            if any(keyword in content for keyword in keywords):
                return category
                
        return 'general'

# יצירת instance גלובלי
autonomous_content_generator = AutonomousContentGenerator()