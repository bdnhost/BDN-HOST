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
from trigger_mapping_system import get_enhanced_analysis, get_suggested_response

logger = logging.getLogger(__name__)

# Helper functions for DeepSeek API
def call_deepseek_api(prompt):
    """
    Call the DeepSeek API with a prompt
    
    Args:
        prompt (str): The prompt to send to the API
        
    Returns:
        dict: API response or None if failed
    """
    try:
        # Get API settings from config
        api_key = Config.DEEPSEEK_API_KEY
        api_url = Config.DEEPSEEK_API_URL
        model = Config.DEEPSEEK_MODEL
        
        if not api_key:
            logger.error("DeepSeek API key is not configured")
            return None
            
        # Prepare the request body
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,  # Lower for more factual responses
            "max_tokens": 1500
        }
        
        # Set up headers
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Make the API call with better error handling
        try:
            response = requests.post(api_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
        except requests.exceptions.Timeout:
            logger.error("DeepSeek API timeout - returning None")
            return None
        except requests.exceptions.ConnectionError:
            logger.error("DeepSeek API connection error - returning None")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"DeepSeek API request error: {e} - returning None")
            return None
        
        # Parse the response
        data = response.json()
        if 'choices' in data and len(data['choices']) > 0:
            return data['choices'][0]['message']
            
        logger.warning(f"Unexpected response format from DeepSeek API: {data}")
        return None
        
    except requests.exceptions.RequestException as e:
        logger.error(f"DeepSeek API request failed: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Error calling DeepSeek API: {str(e)}")
        return None


def default_analysis_result(message):
    """
    Return a default analysis result when the API fails
    
    Args:
        message (str): The original message
        
    Returns:
        dict: Default analysis with basic fields
    """
    # Determine if the message is likely Hebrew
    is_hebrew = any('\u0590' <= c <= '\u05FF' for c in message)
    
    return {
        'sentiment': 'neutral',
        'intent': 'general_inquiry',
        'category': 'general',
        'is_urgent': False,
        'priority_level': 3,
        'language': 'he' if is_hebrew else 'en',
        'topics': [],
        'entities': [],
        'summary': message[:100] + '...' if len(message) > 100 else message,
        'business_category': 'general'
    }


class LLMService:
    """
    Service for interacting with DeepSeek LLM API
    """
    def __init__(self):
        self.api_key = Config.DEEPSEEK_API_KEY
        self.api_url = Config.DEEPSEEK_API_URL
        self.model = Config.DEEPSEEK_MODEL
    
    def analyze_message(self, message, context=None):
        """
        Analyze an SMS message using DeepSeek LLM API with enhanced capabilities
        Enhanced with advanced trigger mapping system for better accuracy
        
        Args:
            message (str): The SMS message content to analyze
            context (dict, optional): Additional context like previous messages
            
        Returns:
            dict: Analysis results including sentiment, intent, etc.
        """
        try:
            # Step 1: Enhanced trigger analysis for better accuracy
            trigger_analysis = get_enhanced_analysis(message, context)
            logger.info(f"Enhanced trigger analysis: {trigger_analysis}")
            
            # Step 2: Use trigger analysis to improve LLM prompt
            # Create enhanced context from previous messages with better formatting
            context_info = ""
            if context and context.get('previous_messages'):
                previous_msgs = context['previous_messages'][:3]  # Use up to 3 most recent messages
                if previous_msgs:
                    context_lines = []
                    for msg in previous_msgs:
                        if isinstance(msg, dict):
                            direction = "👤 User" if msg.get('direction') == 'inbound' else "🤖 Assistant"
                            content = msg.get('content', '')
                            if content:
                                context_lines.append(f"{direction}: {content}")
                    
                    if context_lines:
                        context_info = f"""
                        CONVERSATION HISTORY (most recent first):
                        {chr(10).join(context_lines)}
                        
                        This conversation history helps understand the current message context and flow.
                        """
            
            # Add trigger analysis context to the prompt
            trigger_context = f"""
            ENHANCED TRIGGER ANALYSIS:
            - Detected Business Category: {trigger_analysis.get('business_category', 'unknown')}
            - Intent Level: {trigger_analysis.get('intent_level', 'unknown')}
            - Urgency: {trigger_analysis.get('urgency', 'unknown')}
            - Emotional State: {trigger_analysis.get('emotional_state', 'unknown')}
            - Decision Stage: {trigger_analysis.get('decision_stage', 'unknown')}
            - Confidence Score: {trigger_analysis.get('confidence_score', 0.0)}
            - Specific Triggers: {', '.join(trigger_analysis.get('specific_triggers', []))}
            
            Use this enhanced analysis to improve your classification accuracy.
            """
            
            analysis_prompt = f"""
            Analyze the following SMS message with its conversation context and enhanced trigger analysis:
            
            {context_info}
            
            {trigger_context}
            
            CURRENT MESSAGE TO ANALYZE: "{message}"
            
            Provide analysis with these fields:
            - sentiment: (positive, negative, neutral, or mixed) - consider the conversation flow
            - primary_intent: (question, complaint, inquiry, feedback, request, response, follow_up, etc.)
            - secondary_intent: (additional intent if any, or null)
            - category: (support, sales, billing, technical, personal, general, etc.) 
            - topics: (array of specific topics mentioned in the message)
            - entities: (array of specific named entities like products, services, dates, etc.)
            - is_urgent: (true or false based on urgency indicators and conversation context)
            - priority_level: (1-5 scale, where 5 is highest priority - consider conversation history)
            - suggested_response_type: (automated, template, personal_follow_up) - based on complexity and context
            - tone: (formal, casual, angry, satisfied, confused, etc.)
            - language: (detected language of the message - use 'he' for Hebrew)
            - summary: (brief 1-2 sentence summary including conversation context if relevant)
            - conversation_stage: (first_contact, follow_up, ongoing, closing, complaint_escalation)
            - business_category: Classify this message into EXACTLY ONE of these business categories, paying careful attention to these specific criteria:
            
              1. "real_estate" - Assign this category when the message mentions ANY of the following topics:
                 - The phrase "נדלן בכפר" or "נדל\"ן בכפר" (real estate in the village)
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
            
            {context_info}
            
            CURRENT MESSAGE TO ANALYZE: "{message}"
            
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
                
                # Enhance with trigger analysis data
                normalized_analysis['trigger_analysis'] = trigger_analysis
                normalized_analysis['enhanced_confidence'] = trigger_analysis.get('confidence_score', 0.0)
                
                # Override business category if trigger analysis is more confident
                if trigger_analysis.get('confidence_score', 0.0) > 0.7:
                    normalized_analysis['business_category'] = trigger_analysis.get('business_category', 'general')
                    logger.info(f"Overriding business category with trigger analysis: {trigger_analysis.get('business_category')}")
                        
                return normalized_analysis
                
            except Exception as e:
                logger.error(f"Error parsing analysis result: {str(e)}", exc_info=True)
                return default_analysis_result(message)
            
        except Exception as e:
            logger.error(f"Error in message analysis: {str(e)}", exc_info=True)
            return default_analysis_result(message)

    def generate_response(self, message, analysis=None, ticket_id=None, brand_context=None):
        """
        Generate a response to an SMS message using DeepSeek LLM API
        
        Args:
            message (str): The original SMS message
            analysis (dict, optional): Message analysis results
            ticket_id (str, optional): Ticket ID from external system
            brand_context (dict, optional): Brand profile context for response
            
        Returns:
            str: Generated response text
        """
        try:
            # Create detailed context from analysis if available
            context = ""
            conversation_memory_context = ""
            
            # Enhanced context building with conversation memory
            if analysis:
                # Get conversation memory data
                conversation_memory = analysis.get('conversation_memory', {})
                
                # Build conversation memory context
                if conversation_memory:
                    conversation_summary = conversation_memory.get('conversation_summary', '')
                    conversation_stage = conversation_memory.get('conversation_stage', 'initial_contact')
                    customer_needs = conversation_memory.get('customer_needs', [])
                    pending_actions = conversation_memory.get('pending_actions', [])
                    is_repeated_question = conversation_memory.get('is_repeated_question', False)
                    
                    conversation_memory_context = f"""
                    CONVERSATION MEMORY CONTEXT:
                    - Previous Conversation Summary: {conversation_summary or 'This is a new conversation'}
                    - Conversation Stage: {conversation_stage}
                    - Identified Customer Needs: {', '.join(customer_needs) if customer_needs else 'None identified yet'}
                    - Pending Actions: {', '.join([a.get('type', 'Unknown') for a in pending_actions]) if pending_actions else 'None'}
                    - Is Repeated Question: {'YES - Customer is asking again, provide more detailed/different response' if is_repeated_question else 'No'}
                    
                    IMPORTANT: Use this conversation context to:
                    1. Acknowledge previous interactions if relevant
                    2. Address pending actions the customer is waiting for
                    3. Provide progressive responses (don't repeat same information)
                    4. Show understanding of their identified needs
                    """
                
                # Prepare topics and entities as comma-separated lists if they exist
                topics_list = ", ".join(analysis.get('topics', [])) if isinstance(analysis.get('topics'), list) else ""
                entities_list = ", ".join(analysis.get('entities', [])) if isinstance(analysis.get('entities'), list) else ""
                
                # Build rich context from all available analysis data
                context = f"""
                MESSAGE ANALYSIS CONTEXT:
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
                - Conversation Stage: {analysis.get('conversation_stage', 'unknown')}
                - Suggested Response Type: {analysis.get('response_type', 'automated')}
                
                Use this analysis to craft a contextually appropriate response that matches the user's emotional state and intent.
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
            
            # Add comprehensive brand context for response generation
            business_context = ""
            if brand_context:
                # Use comprehensive brand profile
                brand_guidelines = brand_context.get('guidelines', {})
                do_list = brand_guidelines.get('do', [])
                dont_list = brand_guidelines.get('dont', [])
                
                business_context = f"""
                BRAND CONTEXT: You represent "{brand_context.get('name', 'השירותים שלנו')}"
                
                Brand Identity:
                - Description: {brand_context.get('description', 'פתרונות איכותיים לעסקים')}
                - Industry: {brand_context.get('industry', 'כללי')}
                - Brand Personality: {brand_context.get('personality', 'מקצועי ונגיש')}
                - Tone of Voice: {brand_context.get('tone', 'ענייני וחברותי')}
                - Mission: {brand_context.get('mission', 'לספק שירותים איכותיים')}
                - Vision: {brand_context.get('vision', 'להיות מובילים בתחום')}
                - Target Audience: {brand_context.get('target_audience', 'לקוחות עסקיים')}
                
                Brand Values: {', '.join(brand_context.get('values', []))}
                Keywords: {', '.join(brand_context.get('keywords', []))}
                
                Content Guidelines:
                DO: {', '.join(do_list)}
                DON'T: {', '.join(dont_list)}
                
                Response Style: Always maintain the brand's personality and tone. Use language that reflects the brand values and mission.
                """
            elif business_domain in manifests:
                # Fallback to manifest data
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
                You represent a multi-domain business offering services in real estate, web development, and education.
                Please customize your response to match the user's inquiry and business domain if possible.
                """
            
            # Create enhanced response prompt with conversation history
            response_prompt = f"""
            {business_context}
            
            {conversation_memory_context}
            
            {context}
            
            User SMS message: "{message}"
            {ticket_info}
            
            Write a contextual, intelligent response to this SMS message using the conversation memory context. The response must be:
            1. CONVERSATION-AWARE - Use the conversation summary and stage to provide progressive responses
            2. ACTION-ORIENTED - Address any pending actions the customer is waiting for
            3. PERSONALIZED - Build on identified customer needs and previous interactions
            4. BUSINESS-FOCUSED - Provide relevant information based on the business category
            5. CONCISE - SMS has a 160 character limit, so be direct and helpful
            6. NATURAL - Use conversational tone, not robotic or templated language
            {'7. In Hebrew since the user messaged in Hebrew' if is_hebrew else '7. In clear, simple English'}
            
            CRITICAL CONVERSATION RULES:
            - If customer is asking again (repeated question), provide MORE DETAILED or DIFFERENT information
            - If there are pending actions (syllabus, quote, meeting), ADDRESS THEM specifically
            - If conversation summary shows previous context, BUILD ON IT rather than starting fresh
            - If customer needs are identified, reference them in your response
            - Never repeat identical responses - each message should progress the conversation
            - If they asked for specific information before, either provide it or explain next steps
            
            RESPONSE STRATEGIES BY STAGE:
            - initial_contact: Welcome and understand their needs
            - inquiry: Provide specific information they're seeking
            - negotiation: Address concerns and show value
            - closing: Guide to next concrete steps
            - follow_up: Check satisfaction and offer additional help
            
            Format phone numbers with dashes (e.g., 054-499-5151) for better readability.
            Aim for under 160 characters while being contextually relevant and progressive.
            """
            
            # Call DeepSeek API
            response = call_deepseek_api(response_prompt)
            
            if not response:
                logger.warning("Failed to get response from DeepSeek API")
                return self._generate_fallback_response(message, is_hebrew, ticket_id)
                
            # Extract the response text
            response_text = response.get('content', '').strip()
            
            # If the response is too long, try to truncate it in a sensible way
            if len(response_text) > 160:
                # Try to find a natural breakpoint
                breakpoints = ['. ', '! ', '? ', '\n', ';']
                truncated = False
                
                for bp in breakpoints:
                    if bp in response_text[:160]:
                        last_index = response_text[:160].rindex(bp) + 1  # Include the period
                        response_text = response_text[:last_index].strip()
                        truncated = True
                        break
                        
                # If no natural breakpoint, just truncate and add ellipsis
                if not truncated:
                    response_text = response_text[:157] + "..."
            
            # Add ticket id to response if it was provided
            if ticket_id and ticket_id not in response_text:
                # If we're already close to limit, create a new shorter response with ticket
                if len(response_text) > 140:
                    short_response = f"Ref#{ticket_id}: "
                    remaining = 150 - len(short_response)
                    short_response += response_text[:remaining] + "..."
                    response_text = short_response
                else:
                    # Otherwise, prepend the ticket
                    response_text = f"Ref#{ticket_id}: {response_text}"
            
            return response_text
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}", exc_info=True)
            return self._generate_fallback_response(message, is_hebrew, ticket_id)
    
    def _generate_fallback_response(self, message, is_hebrew=False, ticket_id=None):
        """
        Generate a fallback response when API fails
        
        Args:
            message (str): The original message
            is_hebrew (bool): Whether to respond in Hebrew
            ticket_id (str, optional): Ticket ID to include
            
        Returns:
            str: Fallback response text
        """
        # Create simple responses for each language
        if is_hebrew:
            response = "תודה על פנייתך. נחזור אליך בהקדם האפשרי."
        else:
            response = "Thank you for your message. We'll get back to you as soon as possible."
            
        # Add ticket id if provided
        if ticket_id:
            prefix = f"Ref#{ticket_id}: "
            response = f"{prefix}{response}"
            
        return response

    def analyze_lead_from_history(self, message_history):
        """
        Analyze a lead based on their message history
        
        Args:
            message_history (str): Text containing message history
            
        Returns:
            dict: Analysis results including business_category
        """
        try:
            # Create a prompt specific to lead analysis
            analysis_prompt = f"""
            Analyze the following message history and classify this lead into the most appropriate business category.
            
            Message History:
            {message_history}
            
            Classify this lead into EXACTLY ONE of these business categories based on the conversation content:
            1. "real_estate" - Interested in properties, land, apartments, housing, etc.
            2. "web_development" - Interested in websites, web apps, software, hosting, etc.
            3. "education" - Interested in courses, training, workshops, education, etc.
            4. "general" - Cannot be classified into any specific category
            
            Provide the analysis as a JSON object with these fields:
            - business_category: (one of: "real_estate", "web_development", "education", "general")
            - confidence: (a value from 0 to 1 indicating certainty of the classification)
            - interests: (array of specific interests or topics mentioned)
            - potential_value: ("high", "medium", or "low" based on engagement level)
            
            Try to find specific indications of their business interest from the conversation.
            Pay special attention to Hebrew content containing business-related terms.
            """
            
            # Call DeepSeek API
            response = call_deepseek_api(analysis_prompt)
            
            if not response:
                logger.warning("Failed to get response from DeepSeek API for lead analysis")
                return {'business_category': 'general', 'confidence': 0.3}
                
            # Extract and parse the JSON
            try:
                content = response.get('content', '')
                json_str = content.strip()
                
                # If the response has markdown code blocks, extract the JSON portion
                if "```json" in json_str:
                    json_str = json_str.split("```json")[1].split("```")[0].strip()
                elif "```" in json_str:
                    json_str = json_str.split("```")[1].split("```")[0].strip()
                    
                analysis = json.loads(json_str)
                
                # Ensure we have at least the business category
                if 'business_category' not in analysis:
                    analysis['business_category'] = 'general'
                    
                return analysis
                
            except Exception as e:
                logger.error(f"Error parsing lead analysis result: {str(e)}", exc_info=True)
                return {'business_category': 'general', 'confidence': 0.3}
                
        except Exception as e:
            logger.error(f"Error in lead analysis: {str(e)}", exc_info=True)
            return {'business_category': 'general', 'confidence': 0.3}

# For backward compatibility with older code
def analyze_message(message, context=None):
    """
    Legacy function for backward compatibility
    """
    service = LLMService()
    return service.analyze_message(message, context)

def generate_response(message, analysis=None, ticket_id=None):
    """
    Legacy function for backward compatibility
    """
    service = LLMService()
    return service.generate_response(message, analysis, ticket_id)