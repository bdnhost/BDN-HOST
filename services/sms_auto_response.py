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
    
    # Get brand from database
    brand = Brand.get_brand_by_category(business_category) if business_category else None
    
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
        'templates': brand.content_templates or []
    }
    
    return context

def get_auto_response(message_content, analysis=None, ticket_id=None):
    """
    Generate an automatic response to an SMS message based on its business category and analysis
    Enhanced with trigger mapping system for better accuracy
    
    Args:
        message_content (str): The content of the message to respond to
        analysis (dict): The analysis results from the LLM analysis
        ticket_id (str): Optional ticket ID to include in the response
        
    Returns:
        str: The auto-generated response
    """
    # Import services
    from services.llm_service import LLMService
    from services.price_quote_service import PriceQuoteService
    from trigger_mapping_system import get_suggested_response
    from services.enhanced_response_optimizer import optimize_message_response
    from services.unsubscribe_handler import handle_unsubscribe_message
    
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
    
    # Step 2: Check if this is a price quote request (fallback if no template found)
    try:
        from models import Message
        # Create a temporary message object for the quote service
        temp_message = Message()
        temp_message.content = message_content
        temp_message.business_category = analysis.get('business_category') if analysis else None
        temp_message.intent = analysis.get('intent') if analysis else None
        
        quote_service = PriceQuoteService()
        
        # Check if we should create a quote
        if quote_service.should_create_quote(temp_message):
            logger.info("זוהתה בקשת הצעת מחיר, מפעיל שירות הצעות מחיר")
            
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
                            from datetime import datetime
                            quote.status = 'sent'
                            quote.sent_at = datetime.now()
                            db.session.commit()
                            
                            # Send the actual SMS message
                            from services.sms_service import send_sms
                            phone_number = actual_message.thread.phone_number.number
                            sms_result = send_sms(phone_number, personalized_response)
                            
                            if sms_result['success']:
                                logger.info(f"הודעת הצעת מחיר נשלחה בהצלחה עבור {quote_id} ל-{phone_number}")
                            else:
                                logger.error(f"שגיאה בשליחת הודעת הצעת מחיר עבור {quote_id}: {sms_result.get('error', 'Unknown error')}")
                            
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
    
    # Get comprehensive brand profile for AI response
    brand_context = get_brand_ai_context(analysis)
    
    # Check if we should use AI-generated response or template
    use_ai_response = True
    
    # If analysis indicates complex conversation or specific intent, use AI
    if analysis:
        response_type = analysis.get('response_type', 'automated')
        conversation_stage = analysis.get('conversation_stage', 'first_contact')
        
        # Use AI for complex interactions
        if response_type in ['personal_follow_up'] or conversation_stage in ['follow_up', 'ongoing']:
            use_ai_response = True
    
    # Try AI-generated response first with brand context
    if use_ai_response:
        try:
            llm_service = LLMService()
            ai_response = llm_service.generate_response(
                message_content, 
                analysis, 
                ticket_id, 
                brand_context=brand_context
            )
            if ai_response and len(ai_response.strip()) > 0:
                return ai_response
        except Exception as e:
            logger.warning(f"AI response failed, falling back to template: {str(e)}")
    
    # Fallback to template-based responses
    business_category = 'general'
    
    if analysis and 'business_category' in analysis:
        business_category = analysis.get('business_category')
    
    # Select response template based on business category
    if business_category == 'real_estate':
        response_text = "תודה על פנייתך בנושא נדל\"ן. אנו נחזור אליך בהקדם. לפרטים: 054-499-5151 או באתר nadlanbkfar.top"
    elif business_category == 'web_development':
        response_text = "תודה על פנייתך בנושא פיתוח אתרים. נחזור אליך בהקדם. לפרטים: 054-499-5151 או באתר bdnhost.net"
    elif business_category == 'education':
        response_text = "תודה על פנייתך בנושא הדרכות. נחזור אליך בהקדם. לפרטים: 054-499-5151 או באתר yaaqovbaydani.top"
    else:
        response_text = "תודה על פנייתך. אנו נחזור אליך בהקדם האפשרי. לפרטים: 054-499-5151"
    
    # Add ticket ID if available
    if ticket_id:
        response_text += f" מספר פנייה: {ticket_id}"
        
    # Ensure it's not too long
    if len(response_text) > Config.MAX_SMS_LENGTH:
        response_text = response_text[:Config.MAX_SMS_LENGTH-3] + "..."
        
    return response_text
