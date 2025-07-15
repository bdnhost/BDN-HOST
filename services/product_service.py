"""
Product Service - שירות ניהול מוצרים ושירותים
מספק פונקציות לניהול קטלוג מוצרים ושירותים למותגים השונים
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Union
from sqlalchemy import desc, asc, or_, and_
from sqlalchemy.orm import joinedload

from app import db
from models import Product, Brand, ServiceCategory, ServiceVariant, ProductCategory

logger = logging.getLogger(__name__)

class ProductService:
    """שירות ניהול מוצרים ושירותים"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def get_all_brands(self) -> List[Brand]:
        """מחזיר את כל המותגים הפעילים"""
        return Brand.query.filter_by(is_active=True).order_by(Brand.name).all()
    
    def get_brand_by_code(self, brand_code: str) -> Optional[Brand]:
        """מחזיר מותג לפי קוד"""
        return Brand.query.filter_by(code=brand_code, is_active=True).first()
    
    def get_products_by_brand(self, brand_id: int, active_only: bool = True) -> List[Product]:
        """מחזיר מוצרים לפי מותג"""
        query = Product.query.filter_by(brand_id=brand_id)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.order_by(Product.sort_order, Product.name).all()
    
    def get_products_by_category(self, category: str, brand_id: int = None) -> List[Product]:
        """מחזיר מוצרים לפי קטגוריה"""
        query = Product.query.filter_by(category=category, is_active=True)
        if brand_id:
            query = query.filter_by(brand_id=brand_id)
        return query.order_by(Product.sort_order, Product.name).all()
    
    def search_products(self, query: str, brand_id: int = None, category: str = None) -> List[Product]:
        """חיפוש מוצרים לפי טקסט"""
        search_query = Product.query.filter(
            or_(
                Product.name.ilike(f'%{query}%'),
                Product.description.ilike(f'%{query}%'),
                Product.short_description.ilike(f'%{query}%')
            )
        ).filter_by(is_active=True)
        
        if brand_id:
            search_query = search_query.filter_by(brand_id=brand_id)
        
        if category:
            search_query = search_query.filter_by(category=category)
            
        return search_query.order_by(Product.sort_order, Product.name).all()
    
    def get_featured_products(self, brand_id: int = None, limit: int = 10) -> List[Product]:
        """מחזיר מוצרים מומלצים"""
        query = Product.query.filter_by(is_featured=True, is_active=True)
        if brand_id:
            query = query.filter_by(brand_id=brand_id)
        return query.order_by(Product.sort_order, Product.name).limit(limit).all()
    
    def get_popular_products(self, brand_id: int = None, limit: int = 10) -> List[Product]:
        """מחזיר מוצרים פופולריים"""
        query = Product.query.filter_by(is_popular=True, is_active=True)
        if brand_id:
            query = query.filter_by(brand_id=brand_id)
        return query.order_by(Product.sort_order, Product.name).limit(limit).all()
    
    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        """מחזיר מוצר לפי ID"""
        return Product.query.filter_by(id=product_id, is_active=True).first()
    
    def get_product_by_sku(self, sku: str) -> Optional[Product]:
        """מחזיר מוצר לפי SKU"""
        return Product.query.filter_by(sku=sku, is_active=True).first()
    
    def create_product(self, product_data: Dict) -> Optional[Product]:
        """יצירת מוצר חדש"""
        try:
            # בדיקה שהמותג קיים
            brand = Brand.query.get(product_data.get('brand_id'))
            if not brand:
                logger.error(f"Brand {product_data.get('brand_id')} not found")
                return None
            
            # יצירת המוצר
            product = Product(
                name=product_data['name'],
                description=product_data.get('description', ''),
                short_description=product_data.get('short_description', ''),
                sku=product_data.get('sku'),
                price=product_data.get('price', 0.0),
                sale_price=product_data.get('sale_price'),
                cost=product_data.get('cost'),
                currency=product_data.get('currency', 'ILS'),
                pricing_type=product_data.get('pricing_type', 'fixed'),
                category=product_data.get('category', ProductCategory.GENERAL),
                business_category=product_data.get('business_category', brand.code),
                brand_id=product_data['brand_id'],
                duration=product_data.get('duration'),
                complexity=product_data.get('complexity', 'medium'),
                delivery_time=product_data.get('delivery_time'),
                features=product_data.get('features', []),
                specifications=product_data.get('specifications', {}),
                requirements=product_data.get('requirements', {}),
                tags=product_data.get('tags', []),
                keywords=product_data.get('keywords', []),
                is_service=product_data.get('is_service', True),
                is_featured=product_data.get('is_featured', False),
                is_popular=product_data.get('is_popular', False),
                sort_order=product_data.get('sort_order', 0),
                tax_rate=product_data.get('tax_rate', 17.0),
                notes=product_data.get('notes'),
                image_path=product_data.get('image_path'),
                gallery_images=product_data.get('gallery_images', [])
            )
            
            db.session.add(product)
            db.session.commit()
            
            logger.info(f"Product {product.name} created successfully")
            return product
            
        except Exception as e:
            logger.error(f"Error creating product: {str(e)}")
            db.session.rollback()
            return None
    
    def update_product(self, product_id: int, product_data: Dict) -> Optional[Product]:
        """עדכון מוצר קיים"""
        try:
            product = Product.query.get(product_id)
            if not product:
                logger.error(f"Product {product_id} not found")
                return None
            
            # עדכון השדות
            for key, value in product_data.items():
                if hasattr(product, key):
                    setattr(product, key, value)
            
            product.updated_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"Product {product.name} updated successfully")
            return product
            
        except Exception as e:
            logger.error(f"Error updating product {product_id}: {str(e)}")
            db.session.rollback()
            return None
    
    def delete_product(self, product_id: int) -> bool:
        """מחיקת מוצר (soft delete)"""
        try:
            product = Product.query.get(product_id)
            if not product:
                logger.error(f"Product {product_id} not found")
                return False
            
            product.is_active = False
            product.updated_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"Product {product.name} deleted successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting product {product_id}: {str(e)}")
            db.session.rollback()
            return False
    
    def get_products_for_quote(self, business_category: str, service_type: str = None) -> List[Product]:
        """מחזיר מוצרים רלוונטיים להצעת מחיר"""
        query = Product.query.filter_by(
            business_category=business_category,
            is_active=True
        )
        
        # סינון לפי סוג השירות
        if service_type:
            query = query.filter(
                or_(
                    Product.name.ilike(f'%{service_type}%'),
                    Product.description.ilike(f'%{service_type}%'),
                    Product.tags.contains([service_type])
                )
            )
        
        return query.order_by(Product.is_featured.desc(), Product.sort_order, Product.name).all()
    
    def get_product_recommendations(self, customer_history: List[str], business_category: str, limit: int = 5) -> List[Product]:
        """מחזיר המלצות מוצרים בהתאם להיסטוריית הלקוח"""
        # מציאת מוצרים דומים לאלו שהלקוח הזמין בעבר
        recommended_products = []
        
        # חיפוש לפי תגיות ומילות מפתח
        for history_item in customer_history:
            products = self.search_products(history_item, category=business_category)
            recommended_products.extend(products[:2])  # מקסימום 2 מכל חיפוש
        
        # אם אין מספיק המלצות, נוסיף מוצרים מומלצים
        if len(recommended_products) < limit:
            featured = self.get_featured_products(limit=limit - len(recommended_products))
            recommended_products.extend(featured)
        
        # הסרת כפילויות ומגבלת התוצאות
        seen_ids = set()
        unique_products = []
        for product in recommended_products:
            if product.id not in seen_ids:
                seen_ids.add(product.id)
                unique_products.append(product)
                if len(unique_products) >= limit:
                    break
        
        return unique_products
    
    def create_product_from_quote_analysis(self, analysis: Dict, business_category: str) -> Optional[Product]:
        """יצירת מוצר חדש מתוצאות ניתוח הצעת מחיר"""
        try:
            # מציאת המותג המתאים
            brand = self.get_brand_by_code(business_category)
            if not brand:
                logger.error(f"Brand for category {business_category} not found")
                return None
            
            # יצירת נתוני המוצר מהניתוח
            product_data = {
                'name': analysis.get('service_type', 'שירות חדש'),
                'description': analysis.get('service_details', ''),
                'short_description': analysis.get('service_type', ''),
                'price': self._estimate_price_from_analysis(analysis),
                'category': self._map_category_from_analysis(analysis),
                'business_category': business_category,
                'brand_id': brand.id,
                'complexity': analysis.get('quote_complexity', 'medium'),
                'delivery_time': analysis.get('estimated_response_time', ''),
                'features': self._extract_features_from_analysis(analysis),
                'requirements': {'analysis': analysis},
                'tags': [analysis.get('service_type', '').lower()],
                'is_service': True,
                'is_active': True
            }
            
            return self.create_product(product_data)
            
        except Exception as e:
            logger.error(f"Error creating product from analysis: {str(e)}")
            return None
    
    def _estimate_price_from_analysis(self, analysis: Dict) -> float:
        """הערכת מחיר מניתוח"""
        complexity = analysis.get('quote_complexity', 'medium')
        urgency = analysis.get('urgency', 'medium')
        
        base_prices = {
            'simple': 1500,
            'medium': 5000,
            'complex': 15000
        }
        
        urgency_multiplier = {
            'low': 0.9,
            'medium': 1.0,
            'high': 1.3
        }
        
        base_price = base_prices.get(complexity, 5000)
        multiplier = urgency_multiplier.get(urgency, 1.0)
        
        return base_price * multiplier
    
    def _map_category_from_analysis(self, analysis: Dict) -> str:
        """מיפוי קטגוריה מניתוח"""
        service_type = analysis.get('service_type', '').lower()
        
        if 'אתר' in service_type or 'website' in service_type:
            return ProductCategory.WEB_DEVELOPMENT
        elif 'נדל' in service_type or 'real estate' in service_type:
            return ProductCategory.REAL_ESTATE
        elif 'הדרכ' in service_type or 'education' in service_type:
            return ProductCategory.EDUCATION
        elif 'ייעוץ' in service_type or 'consultation' in service_type:
            return ProductCategory.CONSULTATION
        else:
            return ProductCategory.GENERAL
    
    def _extract_features_from_analysis(self, analysis: Dict) -> List[str]:
        """חילוץ תכונות מניתוח"""
        features = []
        
        if analysis.get('service_details'):
            features.append(analysis['service_details'])
        
        if analysis.get('special_requirements'):
            features.append(analysis['special_requirements'])
        
        return features

# Global service instance
product_service = ProductService()