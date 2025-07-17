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

if __name__ == "__main__":
    scraped_data = scrape_websites()
    print("Website scraping completed!")
