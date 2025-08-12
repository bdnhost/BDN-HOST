"""
Product Integration Service for AI Responses

This service retrieves relevant products and services from the database
to generate accurate, contextual SMS responses instead of generic templates.
"""

import logging
from typing import Dict, List, Any, Optional
from models import Product, Brand
from app import db
import re

logger = logging.getLogger(__name__)

class ProductIntegrationService:
    """Service for integrating product data into AI responses"""
    
    @classmethod
    def get_relevant_products(cls, message_content: str, business_category: str = None, brand_name: str = None) -> List[Dict]:
        """Get products relevant to the customer's message"""
        
        try:
            # Build base query
            query = db.session.query(Product)
            
            # Filter by brand if specified
            if brand_name:
                brand = db.session.query(Brand).filter_by(name=brand_name).first()
                if brand:
                    query = query.filter_by(brand_id=brand.id)
            
            # Filter by business category if specified
            if business_category:
                query = query.filter(Product.category.ilike(f'%{business_category}%'))
            
            # Get all products and filter by relevance
            products = query.filter(Product.is_active == True).all()
            
            # Score products by relevance to message
            relevant_products = []
            message_lower = message_content.lower()
            
            for product in products:
                relevance_score = cls._calculate_relevance_score(product, message_lower)
                if relevance_score > 0:
                    relevant_products.append({
                        'product': product,
                        'score': relevance_score,
                        'name': product.name,
                        'price': product.price,
                        'description': product.description,
                        'category': product.category
                    })
            
            # Sort by relevance score
            relevant_products.sort(key=lambda x: x['score'], reverse=True)
            
            return relevant_products[:5]  # Return top 5 most relevant
            
        except Exception as e:
            logger.error(f"Error getting relevant products: {e}")
            return []
    
    @classmethod
    def _calculate_relevance_score(cls, product: Product, message_lower: str) -> float:
        """Calculate how relevant a product is to the message"""
        score = 0.0
        
        # Check product name
        if product.name and any(word in message_lower for word in product.name.lower().split()):
            score += 3.0
            
        # Check product description
        if product.description:
            desc_words = product.description.lower().split()
            matching_words = sum(1 for word in desc_words if word in message_lower)
            score += matching_words * 0.5
            
        # Check category
        if product.category and product.category.lower() in message_lower:
            score += 2.0
            
        # Keyword matching for common requests
        keyword_matches = {
            'אתר': ['website', 'site', 'web', 'אתר'],
            'דומיין': ['domain', 'דומיין'],
            'אחסון': ['hosting', 'אחסון'],
            'ssl': ['ssl', 'certificate', 'תעודה'],
            'שרת': ['server', 'שרת', 'vps'],
            'מסחר': ['ecommerce', 'store', 'חנות'],
            'עיצוב': ['design', 'עיצוב'],
            'seo': ['seo', 'קידום'],
            'פרסום': ['ads', 'פרסום', 'marketing'],
            'הדרכה': ['training', 'course', 'הדרכה', 'קורס']
        }
        
        for keyword, variations in keyword_matches.items():
            if any(var in message_lower for var in variations):
                if product.name and any(var in product.name.lower() for var in variations):
                    score += 1.5
                if product.category and any(var in product.category.lower() for var in variations):
                    score += 1.0
        
        return score
    
    @classmethod
    def generate_product_summary(cls, products: List[Dict], max_chars: int = 100) -> str:
        """Generate a concise summary of relevant products for SMS"""
        
        if not products:
            return "מגוון שירותים דיגיטליים מתקדמים"
        
        # Group products by category
        categories = {}
        for item in products[:3]:  # Top 3 products
            product = item['product']
            category = product.category or 'שירותים'
            if category not in categories:
                categories[category] = []
            categories[category].append({
                'name': product.name,
                'price': product.price
            })
        
        # Build summary
        summary_parts = []
        
        for category, items in categories.items():
            if len(items) == 1:
                item = items[0]
                price_str = f" מ-₪{item['price']}" if item['price'] else ""
                summary_parts.append(f"{item['name']}{price_str}")
            else:
                # Multiple items in category
                category_clean = category.replace('_', ' ')
                summary_parts.append(f"{category_clean}")
        
        summary = ", ".join(summary_parts)
        
        # Optimize for Hebrew SMS
        summary = cls._optimize_for_sms(summary, max_chars)
        
        return summary
    
    @classmethod
    def _optimize_for_sms(cls, text: str, max_chars: int) -> str:
        """Optimize text for SMS character limits"""
        
        if len(text) <= max_chars:
            return text
            
        # Hebrew SMS optimizations
        optimizations = {
            'אתרים': 'אתרי',
            'מתחילים': 'מ-',
            'שירותים': 'שירותי',
            'מקצועיים': 'מקצועי',
            'דיגיטליים': 'דיגיטלי',
            'ועוד': '+עוד',
            'מגוון': '',
            'פתרונות': 'פתרונות',
            'איכות גבוהה': 'איכותי'
        }
        
        optimized = text
        for long_form, short_form in optimizations.items():
            optimized = optimized.replace(long_form, short_form)
            
        # If still too long, truncate intelligently
        if len(optimized) > max_chars:
            # Try to keep the first few items
            parts = optimized.split(', ')
            result = parts[0]
            for i in range(1, len(parts)):
                test = result + ', ' + parts[i]
                if len(test) + 10 <= max_chars:  # Leave room for "ועוד"
                    result = test
                else:
                    result += ' ועוד'
                    break
            optimized = result
            
        return optimized[:max_chars]
    
    @classmethod
    def get_price_range_summary(cls, products: List[Dict]) -> str:
        """Get price range summary for products"""
        
        prices = [item['price'] for item in products if item['price']]
        
        if not prices:
            return "מחירים תחרותיים"
            
        min_price = min(prices)
        max_price = max(prices)
        
        if min_price == max_price:
            return f"₪{min_price}"
        else:
            return f"₪{min_price}-{max_price}"
    
    @classmethod
    def get_business_context_with_products(cls, business_category: str, brand_name: str = None) -> Dict:
        """Get enhanced business context with actual product information"""
        
        try:
            # Get products for this business/brand
            query = db.session.query(Product).filter(Product.is_active == True)
            
            if brand_name:
                brand = db.session.query(Brand).filter_by(name=brand_name).first()
                if brand:
                    query = query.filter_by(brand_id=brand.id)
            
            if business_category:
                query = query.filter(Product.category.ilike(f'%{business_category}%'))
            
            products = query.limit(10).all()
            
            # Build context
            context = {
                'total_products': len(products),
                'categories': list(set([p.category for p in products if p.category])),
                'price_ranges': {},
                'featured_products': [],
                'specialties': []
            }
            
            # Group by category and get price ranges
            for product in products:
                if product.category:
                    if product.category not in context['price_ranges']:
                        context['price_ranges'][product.category] = []
                    if product.price:
                        context['price_ranges'][product.category].append(product.price)
                        
                # Add to featured products (top 5)
                if len(context['featured_products']) < 5:
                    context['featured_products'].append({
                        'name': product.name,
                        'price': product.price,
                        'category': product.category
                    })
            
            # Calculate price ranges per category
            for category, prices in context['price_ranges'].items():
                if prices:
                    context['price_ranges'][category] = {
                        'min': min(prices),
                        'max': max(prices),
                        'avg': sum(prices) // len(prices)
                    }
            
            # Generate specialties based on actual products
            context['specialties'] = list(set([
                product.name.split()[0] for product in products[:5] 
                if product.name
            ]))
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting business context with products: {e}")
            return {
                'total_products': 0,
                'categories': [],
                'price_ranges': {},
                'featured_products': [],
                'specialties': []
            }

# Global helper functions
def get_products_for_message(message: str, business_category: str = None) -> List[Dict]:
    """Get relevant products for a message"""
    return ProductIntegrationService.get_relevant_products(message, business_category)

def get_product_summary_for_sms(message: str, business_category: str = None) -> str:
    """Get product summary optimized for SMS"""
    products = get_products_for_message(message, business_category)
    return ProductIntegrationService.generate_product_summary(products, 80)