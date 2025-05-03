import os
import logging
import json
import requests
import sys
from datetime import datetime

# Add parent directory to path to import business_manifests
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from business_manifests import manifests
from config import Config

logger = logging.getLogger(__name__)

def analyze_message(message, context=None):
    """
    Analyze an SMS message using DeepSeek LLM API with enhanced capabilities
    
    Args:
        message (str): The SMS message content to analyze
        context (dict, optional): Additional context like previous messages
        
    Returns:
        dict: Analysis results including sentiment, intent, etc.
    """
    try:
        # Create context section if provided
        context_section = ""
        if context and 'previous_messages' in context:
            prev_msgs = context['previous_messages'][:3]  # Use up to 3 most recent messages
            if prev_msgs:
                context_section = "Previous messages:\n"
                for i, msg in enumerate(prev_msgs):
                    direction = "User" if msg.get('direction') == 'inbound' else "System"
                    context_section += f"{direction}: {msg.get('content')}\n"
                context_section += "\n"
                
        # Create enhanced analysis prompt with improved categorization guidance for DeepSeek
        analysis_prompt = f"""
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
        
          1. "real_estate" - Assign this category when the message mentions ANY of the following topics:
             - The phrase "נדלן בכפר" or "נדל"ן בכפר" (real estate in the village)
             - Properties in the Galilee or Western Galilee
             - Houses, apartments (דירה, דירות), land, plots for sale or rent (להשכרה, למכירה)
             - Mentions of specific locations like Acre (עכו), Nahariya (נהריה), etc.
             - Property investments, buying or selling real estate
             - Real estate agents, property viewings, property market
             - Rural properties, village housing
             - Land prices, property valuations, home values
             - Rental properties, vacation rentals
             - Real estate consulting services
             - Property taxation or regulations
             - ANY questions about apartments, houses, or properties in ANY location
          
          2. "web_development" - Assign this category when the message mentions ANY of the following topics:
             - The name "BDNHOST" or website hosting services
             - Website development, web design, programming
             - Domain names, DNS, website maintenance
             - Software development, mobile apps
             - AI systems, chatbots, machine learning
             - Data analysis, algorithms, automation
             - Computer vision, image or voice recognition
             - Custom software, web applications
             - Cloud solutions, APIs, technical implementations
             - SEO, digital marketing for websites
          
          3. "education" - Assign this category when the message mentions ANY of the following topics:
             - Training programs, courses, workshops
             - Tutorials, educational content
             - Learning, skill development, professional development
             - AI training, technology education
             - Lectures, classes, coursework
             - Online courses, professional certifications
             - Technical workshops, learning materials
             - Course pricing, class schedules
             - Educational consulting, tutoring
             - Course registration, learning paths
          
          4. "general" - ONLY assign this if the message definitely cannot be classified into any of the above categories.
        
        {context_section}Current SMS: "{message}"
        
        Analyze deeply, considering both Hebrew and English content, but respond only with a valid JSON object containing all these fields.  
        Make sure your business_category classification is ACCURATE based on the specific criteria above, and is one of: "real_estate", "web_development", "education", or "general".  
        Pay special attention to terms in Hebrew that might indicate the business category.  
        Remember, this classification is VERY IMPORTANT for proper message routing.  
        If the message contains multiple category indicators, choose the MOST PROMINENT one.  
        Always return your analysis as valid, parseable JSON.
        """
        
        # Call DeepSeek API
        response = call_deepseek_api(analysis_prompt)
        
        if not response:
            logger.warning("Failed to get response from DeepSeek API")
            return default_analysis_result(message)
            
        # Extract and parse the JSON from the response
        try:
            # Try to extract JSON from the text
            content = response.get('content', '')
            json_str = content.strip()
            
            # If the response has markdown code blocks, extract the JSON portion
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
                
            # Parse the JSON
            analysis = json.loads(json_str)
            
            # Validate and map required fields
            field_mapping = {
                'sentiment': 'sentiment',
                'primary_intent': 'intent',  # Map primary_intent to the existing intent field
                'category': 'category',
                'is_urgent': 'is_urgent',
                'summary': 'summary',
                'tone': 'tone',
                'language': 'language',
                'topics': 'topics',
                'entities': 'entities',
                'priority_level': 'priority_level',
                'secondary_intent': 'secondary_intent',
                'suggested_response_type': 'response_type',
                'business_category': 'business_category'  # New field for business domain classification
            }
            
            # Process each field with proper mapping
            normalized_analysis = {}
            for new_field, db_field in field_mapping.items():
                if new_field in analysis:
                    normalized_analysis[db_field] = analysis[new_field]
                else:
                    logger.warning(f"Missing field in analysis result: {new_field}")
                    if db_field in default_analysis_result(message):
                        normalized_analysis[db_field] = default_analysis_result(message)[db_field]
                    
            # Ensure all required fields from the old schema are present
            required_fields = ['sentiment', 'intent', 'category', 'is_urgent', 'summary']
            for field in required_fields:
                if field not in normalized_analysis:
                    normalized_analysis[field] = default_analysis_result(message)[field]
                    
            return normalized_analysis
            
        except Exception as e:
            logger.error(f"Error parsing analysis result: {str(e)}", exc_info=True)
            return default_analysis_result(message)
        
    except Exception as e:
        logger.error(f"Error in message analysis: {str(e)}", exc_info=True)
        return default_analysis_result(message)


def generate_response(message, analysis=None, ticket_id=None):
    """
    Generate a response to an SMS message using DeepSeek LLM API
    
    Args:
        message (str): The original SMS message
        analysis (dict, optional): Message analysis results
        ticket_id (str, optional): Ticket ID from external system
        
    Returns:
        str: Generated response text
    """
    try:
        # Create detailed context from analysis if available
        context = ""
        if analysis:
            # Prepare topics and entities as comma-separated lists if they exist
            topics_list = ", ".join(analysis.get('topics', [])) if isinstance(analysis.get('topics'), list) else ""
            entities_list = ", ".join(analysis.get('entities', [])) if isinstance(analysis.get('entities'), list) else ""
            
            # Build rich context from all available analysis data
            context = f"""
            Message analysis:
            - Sentiment: {analysis.get('sentiment', 'unknown')}
            - Primary Intent: {analysis.get('intent', 'unknown')}
            - Secondary Intent: {analysis.get('secondary_intent', 'none')}
            - Category: {analysis.get('category', 'unknown')}
            - Business Domain: {analysis.get('business_category', 'general')}
            - Topics: {topics_list or 'none identified'}
            - Entities: {entities_list or 'none identified'}
            - Priority: {analysis.get('priority_level', 3)} (scale 1-5)
            - Urgency: {'Urgent' if analysis.get('is_urgent') else 'Not urgent'}
            - Tone: {analysis.get('tone', 'neutral')}
            - Language: {analysis.get('language', 'unknown')}
            - Suggested Response Type: {analysis.get('response_type', 'automated')}
            """
        
        # Add ticket information if available
        ticket_info = ""
        if ticket_id:
            # Log that we're including a ticket ID
            logger.debug(f"Including ticket ID in response prompt: {ticket_id}")
            ticket_info = f"\nTicket ID: {ticket_id} (Please include this reference number in your response, it should be prominently displayed)"

        # Detect language to adjust the prompt
        language = analysis.get('language', 'en') if analysis else 'en'
        is_hebrew = language == 'he' or language == 'iw'
        
        # Create response prompt with language specific instructions
        # Get business domain for adding context to response generation
        business_domain = analysis.get('business_category', 'general') if analysis else 'general'
        
        # Add specific business context based on the classified domain
        business_context = ""
        if business_domain in manifests:
            domain_info = manifests[business_domain]
            services_list = "\n".join([f"- {service}" for service in domain_info.get("services", [])])
            
            # Get contact info if available
            contact_info = ""
            if "contact_info" in domain_info:
                contact = domain_info["contact_info"]
                hours_default = 'ימים א-ה 9:00-18:00, יום ו 9:00-13:00'
                contact_info = f"""
                Contact Information:
                - Phone: {contact.get('phone', '054-4995151')}
                - Website: {contact.get('website', '')}
                - Business Hours: {contact.get('hours', hours_default)}
                """
                
            business_context = f"""
            Business context: You represent "{domain_info.get('name')}", {domain_info.get('description')}
            
            Services offered include:
            {services_list}
            {contact_info}
            """
        else:
            # Default business context with all domains
            business_context = """
            Business context: You represent a multi-service business that provides various services including real estate in the Western Galilee (נדל"ן בכפר), 
            website development through BDNHOST, and educational courses and training (הדרכות וקורסים).
            
            Contact Information:
            - Phone: 054-4995151
            - Websites: https://bdnhost.net (BDNHOST), https://nadlanbkfar.top (נדל"ן בכפר), https://yaaqovbaydani.top (הדרכות וקורסים)
            - Business Hours: ימים א-ה 9:00-18:00, יום ו 9:00-13:00
            """
            
        if is_hebrew:
            response_prompt = f"""
            You are an AI assistant for a business replying to SMS messages in Hebrew. Generate a brief, helpful, 
            and professional response to the following SMS message in Hebrew.
            
            {business_context}
            {context}{ticket_info}
            
            Original SMS: "{message}"
            
            Requirements:
            1. Keep the response concise (under 160 characters if possible)
            2. Be friendly but professional in Hebrew
            3. Address the customer's needs or questions directly
            4. Include a call to action if appropriate
            5. Do not include quotation marks or formatting in your response
            6. If a Ticket ID is provided above, make sure to include it in your response with text like "מספר פנייה: [TICKET_ID]"
            7. Write in Hebrew only, and ensure correct RTL formatting
            8. Your response should be appropriate for the business domain identified above
            
            Your SMS response in Hebrew:
            """
        else:
            response_prompt = f"""
            You are an AI assistant for a business replying to SMS messages. Generate a brief, helpful, 
            and professional response to the following SMS message.
            
            {business_context}
            {context}{ticket_info}
            
            Original SMS: "{message}"
            
            Requirements:
            1. Keep the response concise (under 160 characters if possible)
            2. Be friendly but professional
            3. Address the customer's needs or questions directly
            4. Include a call to action if appropriate
            5. Do not include quotation marks or formatting in your response
            6. If a Ticket ID is provided above, make sure to include it in your response with text like "Reference number: [TICKET_ID]"
            7. Your response should be appropriate for the business domain identified above
            
            Your SMS response:
            """
        
        # Call DeepSeek API
        try:
            response = call_deepseek_api(response_prompt)
            
            if not response:
                raise Exception("Failed to get valid response from DeepSeek API")
                
        except Exception as e:
            logger.warning(f"Failed to get response from DeepSeek API: {str(e)}")
            # Provide a default response based on the business category
            if analysis and 'business_category' in analysis:
                business_category = analysis.get('business_category')
            else:
                # If no analysis available, try to classify the message locally
                business_category = classify_message_locally(message)
                logger.info(f"Locally classified message as: {business_category}")
                
            # Generate appropriate response based on business category
            if business_category == 'real_estate':
                return "תודה על פנייתך בנושא נדל\"ן. אנו נחזור אליך בהקדם. לפרטים: 054-4995151 או באתר nadlanbkfar.top"
            elif business_category == 'web_development':
                return "תודה על פנייתך בנושא פיתוח אתרים. נחזור אליך בהקדם. לפרטים: 054-4995151 או באתר bdnhost.net"
            elif business_category == 'education':
                return "תודה על פנייתך בנושא הדרכות. נחזור אליך בהקדם. לפרטים: 054-4995151 או באתר yaaqovbaydani.top"
            else:
                return "תודה על פנייתך. אנו נחזור אליך בהקדם האפשרי. לפרטים: 054-4995151"
            
        # Extract the response text
        content = response.get('content', '').strip()
        
        # Clean up the response
        # Remove any markdown formatting or quotation marks
        if "Your SMS response:" in content:
            content = content.split("Your SMS response:")[1].strip()
        elif "Your SMS response in Hebrew:" in content:
            content = content.split("Your SMS response in Hebrew:")[1].strip()
        # Handle other potential markers
        elif "SMS response:" in content:
            content = content.split("SMS response:")[1].strip()
            
        # Remove any quotes
        content = content.replace('"', '').replace('\'', '')
        
        # Ensure it's not too long
        if len(content) > Config.MAX_SMS_LENGTH:
            content = content[:Config.MAX_SMS_LENGTH-3] + "..."
            
        return content
        
    except Exception as e:
        logger.error(f"Error generating response: {str(e)}", exc_info=True)
        return "Thank you for your message. We'll get back to you as soon as possible."


def call_deepseek_api(prompt):
    """
    Make a call to the DeepSeek LLM API with improved parameters and error handling
    
    Args:
        prompt (str): The prompt to send to the API
        
    Returns:
        dict or None: The API response content or None if failed
    """
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {Config.DEEPSEEK_API_KEY}"
        }
        
        # Check if we're analyzing a message or generating a response
        is_analysis = "Analyze the following SMS message" in prompt
        
        # Tailor system prompt based on function
        system_prompt = ""  
        if is_analysis:
            system_prompt = """You are an advanced message analysis system that accurately categorizes and extracts insights from SMS messages. 
            You excel at business domain classification, particularly in distinguishing between real estate, web development, and educational content. 
            Always analyze thoroughly before categorizing."""
            # Use higher temperature for analyses to be more definitive in classifications
            temperature = 0.4
            max_tokens = 800
        else:
            system_prompt = """You are an AI assistant supporting both English and Hebrew, specializing in business communications.
            When responding in Hebrew, make sure to format responses properly for right-to-left text.
            Your responses are concise, helpful and directly address the customer's needs.
            You represent businesses in real estate, web development, and education."""
            # Lower temperature for responses to be more consistent and on-brand
            temperature = 0.7
            max_tokens = 300
        
        # Enhanced parameters for better DeepSeek API control
        data = {
            "model": Config.DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.95,        # Use nucleus sampling for more natural responses
            "frequency_penalty": 0.2  # Slightly reduce repetition in responses
        }
        
        response = requests.post(
            Config.DEEPSEEK_API_URL,
            headers=headers,
            json=data
        )
        
        logger.debug(f"DeepSeek API response: {response.status_code}")
        
        if response.status_code == 200:
            response_data = response.json()
            
            # Extract the assistant's message
            if 'choices' in response_data and len(response_data['choices']) > 0:
                message = response_data['choices'][0].get('message', {})
                return message
                
        # Log the error response
        logger.error(f"DeepSeek API error: {response.status_code} - {response.text}")
        return None
        
    except Exception as e:
        logger.error(f"Error calling DeepSeek API: {str(e)}", exc_info=True)
        return None


def classify_message_locally(message):
    """
    Perform basic classification of a message when the API fails
    to ensure critical messages are properly categorized
    
    Args:
        message (str): The message text to classify
        
    Returns:
        str: The business category
    """
    message_lower = message.lower()
    
    # Real estate keywords in Hebrew and English
    real_estate_keywords = [
        'דירה', 'דירות', 'נדל"ן', 'נדלן', 'להשכרה', 'למכירה', 
        'בית', 'נכס', 'מגרש', 'קרקע', 'יחידה', 'יחידות', 'מטר', 
        'חדרים', 'חדר', 'סוויטה', 'מגורים', 'עכו', 'נהריה', 'כפר', 
        'גליל', 'צפון', 'מחיר', 'שכירות', 'רכישה', 'מכירה',
        'apartment', 'house', 'property', 'rent', 'sale', 'real estate',
        'acre', 'nahariya', 'galilee'
    ]
    
    # Web development keywords in Hebrew and English
    # Web development keywords in Hebrew and English
    web_dev_keywords = [
        'אתר', 'אינטרנט', 'דומיין', 'אחסון', 'פיתוח', 'תכנות', 'מתכנת',
        'אפליקציה', 'אפליקצייה', 'תוכנה', 'קידום', 'פרסום', 'מערכת',
        'בינה מלאכותית', 'צאטבוט', 'בוט', 'api',
        'website', 'hosting', 'domain', 'development', 'programming', 'software',
        'app', 'application', 'seo', 'ai', 'chatbot', 'bdnhost'
    ]
    
    # Education keywords in Hebrew and English
    education_keywords = [
        'קורס', 'קורסים', 'הדרכה', 'הדרכות', 'לימוד', 'לימודים', 'סדנה',
        'סדנאות', 'הרצאה', 'הרצאות', 'מורה', 'מרצה', 'שיעור', 'שיעורים',
        'למידה', 'השתלמות', 'תעודה', 'הכשרה', 'מקצועי',
        'course', 'training', 'workshop', 'lecture', 'learn', 'teacher',
        'education', 'class', 'certification'
    ]
    
    # Check for specific keywords in each category
    for keyword in real_estate_keywords:
        if keyword in message_lower:
            return 'real_estate'
            
    for keyword in web_dev_keywords:
        if keyword in message_lower:
            return 'web_development'
            
    for keyword in education_keywords:
        if keyword in message_lower:
            return 'education'
    
    # Default to general if no keywords match
    return 'general'


def default_analysis_result(message=None):
    """Return default analysis result when API fails"""
    result = {
        'sentiment': 'neutral',
        'intent': 'general',
        'secondary_intent': 'none',
        'category': 'general',
        'is_urgent': False,
        'summary': 'Unable to analyze message',
        'topics': [],
        'entities': [],
        'priority_level': 3,
        'response_type': 'automated',
        'tone': 'neutral',
        'language': 'en',
        'business_category': 'general'
    }
    
    # Try to classify the message locally if provided
    if message:
        result['business_category'] = classify_message_locally(message)
        # Set the language to Hebrew if message contains Hebrew characters
        if any('\u0590' <= c <= '\u05FF' for c in message):
            result['language'] = 'he'
    
    return result
