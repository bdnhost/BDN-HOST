#!/usr/bin/env python3
"""
Create landing pages for all brands automatically
"""

import os
import sys
sys.path.insert(0, os.path.abspath('.'))

from app import app, db
from models import Brand
from models_landing_pages import LandingPage, LandingPageStatus
from services.landing_page_service import LandingPageService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_landing_pages_for_all_brands():
    """Create landing pages for all brands"""
    with app.app_context():
        brands = Brand.query.all()
        logger.info(f"Found {len(brands)} brands")
        
        for brand in brands:
            # Check if brand already has a landing page
            existing_page = LandingPage.query.filter_by(brand_id=brand.id).first()
            if existing_page:
                logger.info(f"Brand {brand.name} already has a landing page: {existing_page.slug}")
                continue
                
            try:
                # Create landing page using the service
                landing_page = LandingPageService.auto_generate_landing_page(brand.id)
                
                # Publish the page immediately
                landing_page.status = LandingPageStatus.PUBLISHED
                landing_page.published_at = db.func.now()
                db.session.commit()
                
                logger.info(f"Created and published landing page for {brand.name}: /lp/{landing_page.slug}")
                
            except Exception as e:
                logger.error(f"Error creating landing page for brand {brand.name}: {str(e)}")
                db.session.rollback()
        
        logger.info("Landing page creation completed!")

if __name__ == "__main__":
    create_landing_pages_for_all_brands()