import os
import json
import logging
import trafilatura

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_website_text_content(url: str) -> str:
    """
    This function takes a url and returns the main text content of the website.
    The text content is extracted using trafilatura and easier to understand.
    """
    logger.info(f"Fetching content from: {url}")
    try:
        # Send a request to the website
        downloaded = trafilatura.fetch_url(url)
        if downloaded is None:
            logger.error(f"Failed to download content from {url}")
            return ""
        
        text = trafilatura.extract(downloaded)
        if text is None:
            logger.error(f"Failed to extract content from {url}")
            return ""
            
        return text
    except Exception as e:
        logger.error(f"Error while scraping {url}: {str(e)}")
        return ""

def scrape_websites():
    # List of websites to scrape
    websites = {
        "bdnhost": "https://bdnhost.net",
        "nadlan": "https://nadlan-bakfar.top",
        "training": "https://yaaqovbaydani.top"
    }
    
    results = {}
    
    for name, url in websites.items():
        content = get_website_text_content(url)
        results[name] = content
        
        # Save to file
        with open(f"scraped_{name}.txt", "w", encoding="utf-8") as f:
            f.write(content)
            
    return results

def create_business_manifests(scraped_data):
    """
    Create detailed business manifests from scraped website content
    """
    manifests = {}
    
    # Extract key information and format as business manifests
    for business_type, content in scraped_data.items():
        if business_type == "bdnhost":
            manifests["web_development"] = generate_web_dev_manifest(content)
        elif business_type == "nadlan":
            manifests["real_estate"] = generate_real_estate_manifest(content)
        elif business_type == "training":
            manifests["education"] = generate_education_manifest(content)
    
    # Save manifests to file
    for manifest_type, manifest in manifests.items():
        with open(f"manifest_{manifest_type}.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
    
    return manifests

def generate_web_dev_manifest(content):
    # Extract key phrases and services from BDNHOST content
    services = []
    description = "BDNHOST specializes in developing websites, AI systems, and technological services."
    
    # Simplified extraction - in a real implementation we would use NLP for better results
    if "website" in content.lower() or "web" in content.lower():
        services.append("Website Development")
    if "host" in content.lower() or "hosting" in content.lower():
        services.append("Web Hosting")
    if "ai" in content.lower() or "artificial intelligence" in content.lower():
        services.append("AI Solutions")
    if "app" in content.lower() or "application" in content.lower():
        services.append("App Development")
    if "domain" in content.lower():
        services.append("Domain Registration")
    
    # Add default services if none found
    if not services:
        services = ["Website Development", "Web Hosting", "AI Systems", "App Development", "Domain Registration"]
    
    return {
        "name": "BDNHOST",
        "business_type": "web_development",
        "description": description,
        "services": services,
        "keywords": ["website", "hosting", "development", "AI", "applications", "software", "domain", "web design"],
        "original_content": content[:500] if content else ""  # First 500 chars as sample
    }

def generate_real_estate_manifest(content):
    # Extract key phrases and services from Real Estate content
    services = []
    description = "נדל\"ן בכפר מתמחה במציאת נכסים איכותיים בגליל המערבי."
    
    # Simplified extraction
    if "נדל" in content or "נכס" in content:
        services.append("ייעוץ נדל״ן")
    if "בית" in content or "דירה" in content:
        services.append("מכירת בתים ודירות")
    if "השקעה" in content or "השקעות" in content:
        services.append("השקעות נדל״ן")
    if "קרקע" in content or "מגרש" in content:
        services.append("מכירת קרקעות")
    if "כפר" in content or "גליל" in content:
        services.append("נדל״ן כפרי")
    
    # Add default services if none found
    if not services:
        services = ["ייעוץ נדל״ן", "מכירת בתים ודירות", "השקעות נדל״ן", "מכירת קרקעות", "נדל״ן כפרי"]
    
    return {
        "name": "נדל"ן בכפר",
        "business_type": "real_estate",
        "description": description,
        "services": services,
        "keywords": ["נדל״ן", "דירות", "בתים", "השקעות", "גליל מערבי", "כפר", "קרקעות", "נכסים"],
        "original_content": content[:500] if content else ""  # First 500 chars as sample
    }

def generate_education_manifest(content):
    # Extract key phrases and services from Training/Education content
    services = []
    description = "שירותי הדרכה וקורסים בתחומי טכנולוגיה, תכנות ובינה מלאכותית."
    
    # Simplified extraction
    if "קורס" in content or "הדרכה" in content:
        services.append("קורסים והדרכות טכנולוגיות")
    if "ai" in content.lower() or "בינה מלאכותית" in content:
        services.append("הדרכות בבינה מלאכותית")
    if "תכנות" in content or "קוד" in content or "פיתוח" in content:
        services.append("לימודי תכנות")
    if "api" in content.lower() or "ממשק" in content:
        services.append("פיתוח API וממשקים")
    if "סדנה" in content or "וובינר" in content:
        services.append("סדנאות מקצועיות")
    
    # Add default services if none found
    if not services:
        services = ["קורסים והדרכות", "הדרכות בבינה מלאכותית", "לימודי תכנות", "פיתוח API וממשקים", "סדנאות מקצועיות"]
    
    return {
        "name": "הדרכות וקורסים",
        "business_type": "education",
        "description": description,
        "services": services,
        "keywords": ["הדרכה", "קורס", "לימוד", "בינה מלאכותית", "תכנות", "API", "טכנולוגיה", "סדנה"],
        "original_content": content[:500] if content else ""  # First 500 chars as sample
    }

def update_deepseek_context(manifests):
    """
    Generate updated DeepSeek context based on manifests
    """
    # Create context snippets for each business category
    contexts = {}
    
    for business_type, manifest in manifests.items():
        if business_type == "web_development":
            context = f"""
            Business context: You represent "{manifest['name']}", a company specializing in {manifest['description']}
            Services offered include: {', '.join(manifest['services'])}.
            Keywords: {', '.join(manifest['keywords'])}.
            """
        elif business_type == "real_estate":
            context = f"""
            Business context: You represent "{manifest['name']}", a real estate agency that {manifest['description']}
            Services offered include: {', '.join(manifest['services'])}.
            Keywords: {', '.join(manifest['keywords'])}.
            """
        elif business_type == "education":
            context = f"""
            Business context: You represent a professional education service providing {manifest['description']}
            Services offered include: {', '.join(manifest['services'])}.
            Keywords: {', '.join(manifest['keywords'])}.
            """
        else:
            continue
            
        contexts[business_type] = context
    
    return contexts

def create_response_templates(manifests):
    """
    Create SMS response templates based on manifests
    """
    templates = []
    
    # Create service inquiry response templates for each business type
    for business_type, manifest in manifests.items():
        if business_type == "web_development":
            templates.append({
                "name": "BDNHOST Service Inquiry",
                "content": "Thank you for your interest in our {{service}} services. We'd be happy to provide more information. Please call us at 05X-XXX-XXXX or visit bdnhost.net for details. Reference: {{ticket_id}}",
                "category": "web_development",
                "variables": {"service": "The specific service requested", "ticket_id": "Ticket reference number"}
            })
        elif business_type == "real_estate":
            templates.append({
                "name": "נדל"ן בכפר - פנייה כללית",
                "content": "תודה על פנייתך בנושא {{service}}. נשמח לסייע ולהציע מבחר נכסים באזור המבוקש. לפרטים נוספים ניתן ליצור קשר בטלפון 05X-XXX-XXXX. מספר פנייה: {{ticket_id}}",
                "category": "real_estate",
                "variables": {"service": "השירות המבוקש", "ticket_id": "מספר הפנייה"}
            })
        elif business_type == "education":
            templates.append({
                "name": "פנייה להדרכה טכנולוגית",
                "content": "תודה על התעניינותך בהדרכת {{course}}. אנו מציעים מגוון קורסים והדרכות בתחום. נשמח לתאם שיחה בנושא. מספר פנייה: {{ticket_id}}",
                "category": "education",
                "variables": {"course": "שם הקורס או תחום ההדרכה", "ticket_id": "מספר הפנייה"}
            })
    
    # Create common templates
    templates.append({
        "name": "General Information Request",
        "content": "Thank you for contacting us. We've received your inquiry and will get back to you soon with more information. Your reference number is {{ticket_id}}.",
        "category": "general",
        "variables": {"ticket_id": "Ticket reference number"}
    })
    
    templates.append({
        "name": "Business Hours",
        "content": "Our business hours are Sun-Thu 9:00-18:00, Friday 9:00-13:00. Feel free to call us during these hours at 05X-XXX-XXXX or visit our website. Reference: {{ticket_id}}",
        "category": "general",
        "variables": {"ticket_id": "Ticket reference number"}
    })
    
    # Save templates to file
    with open("generated_templates.json", "w", encoding="utf-8") as f:
        json.dump(templates, f, ensure_ascii=False, indent=2)
    
    return templates

def main():
    # Scrape websites and generate manifests
    logger.info("Starting website scraping")
    scraped_data = scrape_websites()
    
    logger.info("Creating business manifests")
    manifests = create_business_manifests(scraped_data)
    
    logger.info("Generating DeepSeek context")
    contexts = update_deepseek_context(manifests)
    
    logger.info("Creating response templates")
    templates = create_response_templates(manifests)
    
    return {
        "scraped_data": scraped_data,
        "manifests": manifests,
        "contexts": contexts,
        "templates": templates
    }

if __name__ == "__main__":
    main()
