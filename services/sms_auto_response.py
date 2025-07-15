import logging
from config import Config

logger = logging.getLogger(__name__)

def get_auto_response(message_content, analysis=None, ticket_id=None):
    """
    Generate an automatic response to an SMS message based on its business category and analysis
    
    Args:
        message_content (str): The content of the message to respond to
        analysis (dict): The analysis results from the LLM analysis
        ticket_id (str): Optional ticket ID to include in the response
        
    Returns:
        str: The auto-generated response
    """
    # Import LLM service for AI-generated responses
    from services.llm_service import LLMService
    
    # Check if we should use AI-generated response or template
    use_ai_response = True
    
    # If analysis indicates complex conversation or specific intent, use AI
    if analysis:
        response_type = analysis.get('response_type', 'automated')
        conversation_stage = analysis.get('conversation_stage', 'first_contact')
        
        # Use AI for complex interactions
        if response_type in ['personal_follow_up'] or conversation_stage in ['follow_up', 'ongoing']:
            use_ai_response = True
    
    # Try AI-generated response first
    if use_ai_response:
        try:
            llm_service = LLMService()
            ai_response = llm_service.generate_response(message_content, analysis, ticket_id)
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
