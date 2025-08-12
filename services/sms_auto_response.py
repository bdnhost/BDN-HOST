import logging
from config import Config
from models import Brand

logger = logging.getLogger(__name__)

def get_brand_ai_context(analysis=None):
    """
    Get comprehensive brand context for AI responses
    
    Args:
        analysis (dict): Message analysis data
        
    Returns:
        dict: Brand context for AI prompts
    """
    # Get business category from analysis
    business_category = analysis.get('business_category') if analysis else None
    logger.info(f"Getting brand context for business category: {business_category}")
    
    # Get brand from database
    brand = Brand.get_brand_by_category(business_category) if business_category else None
    logger.info(f"Found brand from database: {brand.name if brand else 'None'}")
    
    if not brand:
        # Default brand context
        return {
            'name': 'השירותים שלנו',
            'personality': 'מקצועי ונגיש',
            'tone': 'ענייני וחברותי',
            'values': ['איכות', 'שירות', 'מהימנות'],
            'mission': 'לספק שירותים איכותיים',
            'guidelines': {
                'do': ['שפה נגישה', 'תגובה מהירה', 'פתרון בעיות'],
                'dont': ['שפה טכנית', 'הבטחות יתר', 'תגובות קרות']
            }
        }
    
    # Build comprehensive brand context
    context = {
        'name': brand.name,
        'description': brand.description,
        'industry': brand.industry,
        'personality': brand.brand_personality,
        'tone': brand.tone_of_voice,
        'mission': brand.mission,
        'vision': brand.vision,
        'values': brand.brand_values or [],
        'keywords': brand.keywords or [],
        'target_audience': brand.target_audience,
        'guidelines': brand.content_guidelines or {},
        'social_strategy': brand.social_media_strategy or {},
        'templates': brand.content_templates or [],
        'website_url': brand.website_url,  # Website URL for contact
        'contact_phone': brand.contact_phone,  # Brand phone number
        'contact_email': brand.contact_email  # Brand email
    }
    
    return context

def get_auto_response(message_content, analysis=None, ticket_id=None, thread_id=None, message_direction='inbound'):
    """
    Generate an automatic response to an SMS message based on its business category and analysis
    Enhanced with conversation memory and context tracking for better accuracy
    
    Args:
        message_content (str): The content of the message to respond to
        analysis (dict): The analysis results from the LLM analysis
        ticket_id (str): Optional ticket ID to include in the response
        thread_id (int): Thread ID for conversation context
        message_direction (str): Direction of the message (inbound/outbound)
        
    Returns:
        str: The auto-generated response
    """
    # Import services
    from services.llm_service import LLMService
    from services.conversation_memory_service import conversation_memory_service
    from services.price_quote_service import PriceQuoteService
    from trigger_mapping_system import get_suggested_response
    from services.enhanced_response_optimizer import optimize_message_response
    from services.unsubscribe_handler import handle_unsubscribe_message
    from services.conversation_memory_service import conversation_memory_service
    
    # Step 1: Check if this is an unsubscribe request
    if analysis and analysis.get('business_category') == 'unsubscribe':
        logger.info("Detected unsubscribe request - processing removal")
        
        # Extract phone number from context if available
        phone_number = None
        if hasattr(analysis, 'phone_number'):
            phone_number = analysis.phone_number
        
        # Handle unsubscribe request
        unsubscribe_result = handle_unsubscribe_message(
            phone_number or "unknown", message_content, analysis
        )
        
        if unsubscribe_result.get('is_unsubscribe'):
            logger.info(f"Unsubscribe processed successfully: {unsubscribe_result.get('action_taken', {})}")
            return unsubscribe_result.get('response_message', 'הבקשה התבצעה בהצלחה')
    
    # Step 2: Check if we have a suggested response template from trigger analysis
    suggested_template = None
    if analysis and 'trigger_analysis' in analysis:
        suggested_template = get_suggested_response(analysis['trigger_analysis'])
        if suggested_template:
            logger.info(f"Using suggested response template from trigger analysis")
            
            # Optimize the template
            optimization_result = optimize_message_response(
                message_content, analysis, suggested_template
            )
            
            optimized_response = optimization_result['optimized_response']
            
            # Customize based on ticket_id if provided
            if ticket_id:
                optimized_response += f"\n\n📋 מספר פנייה: {ticket_id}"
                
            logger.info(f"Response optimized with quality score: {optimization_result['quality_score']}")
            return optimized_response
    
    # Step 2: Check if this is a price quote request ONLY for explicit price requests
    try:
        from models import Message
        # Create a temporary message object for the quote service
        temp_message = Message()
        temp_message.content = message_content
        temp_message.business_category = analysis.get('business_category') if analysis else None
        temp_message.intent = analysis.get('intent') if analysis else None
        
        quote_service = PriceQuoteService()
        
        # Check if we should create a quote - now with strict validation
        if quote_service.should_create_quote(temp_message):
            logger.info("זוהתה בקשת הצעת מחיר מפורשת, מפעיל שירות הצעות מחיר")
            
            # Find the actual message in the database - try different approaches
            try:
                from sqlalchemy import text
                from app import db
                
                # Try to find the message by content (exact match)
                actual_message = Message.query.filter_by(content=message_content).order_by(Message.id.desc()).first()
                
                # If not found, try finding by similar content
                if not actual_message:
                    # Search for messages with similar content
                    messages = Message.query.filter(
                        Message.content.contains(message_content.strip()[:30])  # First 30 chars
                    ).order_by(Message.id.desc()).limit(5).all()
                    
                    if messages:
                        # Find the most recent one that matches business category
                        for msg in messages:
                            if msg.business_category == analysis.get('business_category'):
                                actual_message = msg
                                break
                        
                        # If still not found, use the most recent one
                        if not actual_message:
                            actual_message = messages[0]
                
                if actual_message:
                    logger.info(f"נמצאה הודעה {actual_message.id} עבור יצירת הצעת מחיר")
                    
                    # Update the message with analysis data if not already set
                    if not actual_message.business_category and analysis:
                        actual_message.business_category = analysis.get('business_category', 'general')
                        actual_message.intent = analysis.get('intent')
                        db.session.commit()
                        logger.info(f"עודכנה הודעה {actual_message.id} עם נתוני ניתוח")
                    
                    quote_id = quote_service.create_quote(actual_message)
                    if quote_id:
                        logger.info(f"הצעת מחיר נוצרה: {quote_id}")
                        
                        # Get quote details for personalized response
                        quote = quote_service.get_quote_by_id(quote_id)
                        if quote:
                            # Generate the base URL
                            import os
                            base_url = os.environ.get("APP_BASE_URL", "https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev")
                            
                            # Create personalized response with single quote link
                            personalized_response = f"""הכנתי עבורך הצעת מחיר מותאמת אישית 📋

💰 סה"כ: {quote.total_amount:,} {quote.currency}
⏰ תוקף ההצעה: {quote.valid_until.strftime('%d/%m/%Y')}

👀 לצפיה ואישור/דחיית ההצעה:
{base_url}/quote/{quote_id}

ההצעה כוללת פירוט מלא של כל השירותים והעלויות.
תוכל לאשר או לדחות את ההצעה ישירות בדף באמצעות כפתורים.

יש לך שאלות? אשמח לעזור! 😊"""
                            
                            # Mark quote as sent
                            from services.timezone_service import get_current_local_time
                            quote.status = 'sent'
                            quote.sent_at = get_current_local_time()
                            db.session.commit()
                            
                            # Return the response - it will be sent by the calling function
                            logger.info(f"הצעת מחיר {quote_id} נוצרה, החזרת תגובה מותאמת אישית")
                            
                            return personalized_response
                        else:
                            # Fallback if quote not found
                            return f"הצעת מחיר {quote_id} נוצרה בהצלחה! אשלח אליך לינק לצפיה בקרוב."
                    else:
                        logger.warning("נכשל ביצירת הצעת מחיר, ממשיך לתגובה רגילה")
                else:
                    logger.warning(f"לא נמצאה הודעה במסד הנתונים עבור תוכן: {message_content[:50]}...")
            except Exception as e:
                logger.error(f"שגיאה במציאת הודעה: {str(e)}")
                
    except Exception as e:
        logger.error(f"שגיאה בבדיקת הצעת מחיר: {str(e)}")
    
    # STEP 1: Update conversation context if thread_id is provided
    conversation_context = {}
    if thread_id and message_direction == 'inbound':
        try:
            logger.info(f"Updating conversation context for thread {thread_id}")
            conversation_context = conversation_memory_service.update_conversation_context(
                thread_id, message_content, analysis or {}, message_direction
            )
            logger.info(f"Conversation context updated. Stage: {conversation_context.get('conversation_stage')}")
        except Exception as e:
            logger.error(f"Error updating conversation context: {str(e)}")
    
    # STEP 2: Get smart context for response generation
    smart_context = {}
    if thread_id:
        try:
            smart_context = conversation_memory_service.get_smart_context_for_response(
                thread_id, message_content
            )
            logger.info(f"Smart context retrieved. Repeated question: {smart_context.get('is_repeated_question')}")
        except Exception as e:
            logger.error(f"Error getting smart context: {str(e)}")
    
    # STEP 3: Get comprehensive brand profile for AI response
    brand_context = get_brand_ai_context(analysis)
    
    # STEP 4: Enhanced context merging for better AI responses
    enhanced_context = {
        **(analysis or {}),
        'conversation_memory': conversation_context,
        'smart_context': smart_context,
        'brand_context': brand_context
    }
    
    # Check if we should use AI-generated response or template
    use_ai_response = True
    
    # If analysis indicates complex conversation or specific intent, use AI
    if analysis:
        response_type = analysis.get('response_type', 'automated')
        conversation_stage = enhanced_context.get('conversation_memory', {}).get('conversation_stage', 'first_contact')
        
        # Use AI for complex interactions
        if response_type in ['personal_follow_up'] or conversation_stage in ['follow_up', 'ongoing']:
            use_ai_response = True
    
    # Try AI-generated response first with enhanced context
    if use_ai_response:
        try:
            llm_service = LLMService()
            
            # Create enhanced context for LLM with conversation memory
            llm_context = {
                'conversation_summary': conversation_context.get('conversation_summary', ''),
                'conversation_stage': conversation_context.get('conversation_stage', 'initial_contact'),
                'customer_needs': conversation_context.get('customer_needs', []),
                'pending_actions': conversation_context.get('pending_actions', []),
                'is_repeated_question': smart_context.get('is_repeated_question', False),
                'response_guidelines': smart_context.get('response_guidelines', {}),
                'previous_messages': smart_context.get('recent_messages', [])[:5]  # Last 5 messages
            }
            
            # Add conversation memory to analysis
            enhanced_analysis = (analysis or {}).copy()
            enhanced_analysis['conversation_memory'] = llm_context
            
            # Get relevant products for this message
            from services.product_integration_service import get_products_for_message, get_product_summary_for_sms
            relevant_products = get_products_for_message(message_content, enhanced_analysis.get('business_category'))
            products_summary = get_product_summary_for_sms(message_content, enhanced_analysis.get('business_category'))
            
            logger.info(f"Found {len(relevant_products)} relevant products for message")
            
            # Generate response with conversation context using Claude 3.5 Sonnet
            logger.info("Generating AI response using Claude 3.5 Sonnet via OpenRouter")
            try:
                from services.ai_provider_manager import get_ai_response, TaskType
                
                # Create enhanced system prompt optimized for Claude 3.5 Sonnet
                system_prompt = f"""אתה עוזר AI מקצועי ומתמחה בשירות לקוחות דרך SMS עבור {brand_context.get('name', 'BDNHOST')}.

🎯 הקשר עסקי מתקדם:
- חברה: {brand_context.get('name', 'BDNHOST')}
- תחום: {enhanced_analysis.get('business_category', 'פיתוח אתרים ושיווק דיגיטלי')}
- טלפון: {brand_context.get('contact_phone', '054-4995151')}
- אתר: {brand_context.get('website_url', '')}
- מוצרים רלוונטיים: {products_summary}
- מספר מוצרים זמינים: {len(relevant_products)}
- סגנון: מקצועי אך חם וידידותי

🧠 כישורי תקשורת מתקדמים:
- ניתוח רגשי מדויק של הלקוח (חרדה, דחיפות, ציפיות)
- זיהוי שלב המכירה (מודעות, עניין, שיקול, החלטה)
- התאמת טון לפי מצב הלקוח
- מתן מידע ערכי ומעשי

📱 אילוצי SMS:
- מקסימום 160 תווים (קריטי!)
- עברית ברורה וטבעית
- ללא אמוג'י מיותרים
- כל מילה חשובה

🎨 סגנון תגובה מתקדם:
- השתמש בשם הלקוח אם זמין
- התייחס לבקשה הספציפית
- ספק צעד פעולה ברור הבא
- צור תחושת דחיפות מתונה אך מקצועית"""

                # Create sophisticated prompt optimized for Claude's capabilities
                response_prompt = f"""📨 הודעת הלקוח: "{message_content}"

🔍 ניתוח מקצועי:
{_format_analysis_for_claude(enhanced_analysis)}

🧵 זיכרון שיחה:
- שלב נוכחי: {llm_context.get('conversation_stage', 'פנייה ראשונה')}
- סיכום קודם: {llm_context.get('conversation_summary', 'אין היסטוריה')}
- צרכים מזוהים: {_format_needs_list(llm_context.get('customer_needs', []))}
- פעולות ממתינות: {_format_pending_actions(llm_context.get('pending_actions', []))}

📊 אסטרטגיית תגובה:
{_get_response_strategy(enhanced_analysis, llm_context)}

💼 מוצרים רלוונטיים זמינים:
{chr(10).join([f"• {p['name']} - ₪{p['price']}" for p in relevant_products[:3]])}

🎯 המשימה שלך:
צור תגובה SMS (מקס 160 תווים) שהיא:
1. רלוונטית לבקשה הספציפית ומבוססת על המוצרים הזמינים
2. מתקדמת על בסיס ההיסטוריה
3. מכילה מידע ספציפי על המוצרים/שירותים שלנו
4. מכילה צעד פעולה ברור (טלפון/אתר)
5. מעוררת אמון ומקצועיות
6. נכתבת בעברית טבעית וזורמת

חשוב: השתמש במידע האמיתי על המוצרים שלנו, לא בתגובות כלליות!

התחל לכתוב את התגובה כעת:"""

                # Use the new AI Provider Manager for Claude 3.5 Sonnet
                ai_response_data = get_ai_response(
                    prompt=response_prompt,
                    task_type=TaskType.RESPONSE_GENERATION,
                    system_prompt=system_prompt,
                    preferences={
                        "quality": True,
                        "hebrew_support": True,
                        "provider": "openrouter",
                        "model": "anthropic/claude-3.5-sonnet"
                    }
                )
                
                if ai_response_data and 'content' in ai_response_data:
                    ai_response = ai_response_data.get('content', '')
                    logger.info(f"Claude 3.5 Sonnet response generated successfully: {len(ai_response)} chars")
                else:
                    logger.warning(f"Claude response unexpected format: {ai_response_data}")
                    raise Exception("Claude API failed")
                    
            except Exception as e:
                logger.error(f"Error with Claude 3.5 Sonnet: {e}")
                # Fallback to simple Hebrew response instead of the failing DeepSeek system
                ai_response = f"שלום! תודה על פנייתך. אני אחזור אליך בהקדם. קוד: {ticket_id}" if ticket_id else "שלום! תודה על פנייתך. אני אחזור אליך בהקדם."
            
            if ai_response and len(ai_response.strip()) > 0:
                # Update response history in conversation context
                if thread_id:
                    try:
                        from models import Thread
                        from app import db
                        from datetime import datetime
                        
                        thread = Thread.query.get(thread_id)
                        if thread:
                            response_history = thread.response_history or []
                            response_history.append({
                                'content': ai_response[:100],  # First 100 chars
                                'sent_at': datetime.now().isoformat(),
                                'strategy': smart_context.get('suggested_response_strategy', {}).get('type', 'standard')
                            })
                            thread.response_history = response_history[-10:]  # Keep last 10 responses
                            db.session.commit()
                    except Exception as e:
                        logger.error(f"Error updating response history: {str(e)}")
                
                logger.info(f"AI response generated with conversation context. Length: {len(ai_response)}")
                return ai_response
        except Exception as e:
            logger.warning(f"AI response failed, falling back to template: {str(e)}")
    
    # Fallback to template-based responses
    business_category = 'general'
    
    if analysis and 'business_category' in analysis:
        business_category = analysis.get('business_category')
    
    # Select response template based on business category
    if business_category == 'real_estate':
        response_text = "תודה על פנייתך בנושא נדל\"ן. אנו נחזור אליך בהקדם. לפרטים: 0544995151 או באתר https://nadlan-bakfar.top"
    elif business_category == 'web_development':
        response_text = "תודה על פנייתך בנושא פיתוח אתרים. נחזור אליך בהקדם. לפרטים: 0544995151 או באתר https://bdnhost.net"
    elif business_category == 'education':
        response_text = "תודה על פנייתך בנושא הדרכות. נחזור אליך בהקדם. לפרטים: 0544995151 או באתר https://bdnhost.net/tech-training-html/"
    else:
        response_text = "תודה על פנייתך. אנו נחזור אליך בהקדם האפשרי. לפרטים: 0544995151"
    
    # Add ticket ID if available
    if ticket_id:
        response_text += f" מספר פנייה: {ticket_id}"
        
    # Ensure it's not too long
    if len(response_text) > Config.MAX_SMS_LENGTH:
        response_text = response_text[:Config.MAX_SMS_LENGTH-3] + "..."
        
    return response_text

def _format_analysis_for_claude(analysis):
    """Format analysis data for Claude's understanding"""
    if not analysis:
        return "אין ניתוח זמין"
    
    formatted = []
    if analysis.get('intent_level'):
        formatted.append(f"רמת כוונה: {analysis['intent_level']}")
    if analysis.get('urgency'):
        formatted.append(f"דחיפות: {analysis['urgency']}")
    if analysis.get('emotional_state'):
        formatted.append(f"מצב רגשי: {analysis['emotional_state']}")
    if analysis.get('decision_stage'):
        formatted.append(f"שלב החלטה: {analysis['decision_stage']}")
    
    return " | ".join(formatted) if formatted else "ניתוח בסיסי"

def _format_needs_list(needs):
    """Format customer needs for better Claude processing"""
    if not needs:
        return "לא זוהו צרכים ספציפיים"
    return ", ".join(needs[:3])  # Top 3 needs only

def _format_pending_actions(actions):
    """Format pending actions clearly"""
    if not actions:
        return "אין פעולות ממתינות"
    return ", ".join(actions[:2])  # Top 2 actions only

def _get_response_strategy(analysis, context):
    """Determine optimal response strategy for Claude"""
    stage = context.get('conversation_stage', 'initial_contact')
    intent_level = analysis.get('intent_level', 'low') if analysis else 'low'
    
    strategies = {
        'initial_contact': "בנה קשר ראשוני, הבן צרכים",
        'inquiry': "ספק מידע ספציפי, הוביל לפעולה",
        'negotiation': "התמודד עם התנגדויות, הראה ערך",
        'closing': "דחף להחלטה, צור דחיפות",
        'follow_up': "בדוק שביעות רצון, הצע שירותים נוספים"
    }
    
    base_strategy = strategies.get(stage, "בנה קשר מקצועי")
    
    if intent_level == 'high':
        base_strategy += " | לקוח עם כוונה גבוהה - התמקד בפעולה"
    elif intent_level == 'low':
        base_strategy += " | בנה עניין ומודעות"
        
    return base_strategy
