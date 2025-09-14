"""
Product Catalog Routes - נתיבי קטלוג מוצרים ושירותים
"""

from flask import render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required
import logging

from services.product_service import product_service
from services.brand_service import brand_service
from models import Product, Brand, ProductCategory

logger = logging.getLogger(__name__)

def register_product_catalog_routes(app):
    """Register all product catalog routes"""
    
    @app.route('/products')
    @login_required
    def products_dashboard():
        """דף ראשי לקטלוג המוצרים"""
        try:
            brands = brand_service.get_all_brands()
            
            # כל המוצרים
            products = Product.query.filter_by(is_active=True).all()
            
            # סטטיסטיקות
            total_products = len(products)
            featured_products = len([p for p in products if p.is_featured])
            
            return render_template('products/dashboard.html',
                                 brands=brands,
                                 products=products,
                                 total_products=total_products,
                                 featured_products=featured_products)
        except Exception as e:
            logger.error(f"Error in products dashboard: {str(e)}")
            flash('שגיאה בטעינת דף המוצרים', 'error')
            return redirect(url_for('dashboard'))
    
    @app.route('/products/brand/<int:brand_id>')
    @login_required
    def products_by_brand(brand_id):
        """מוצרים לפי מותג"""
        try:
            brand = brand_service.get_brand_by_id(brand_id)
            if not brand:
                flash('המותג לא נמצא', 'error')
                return redirect(url_for('products_dashboard'))
            
            products = product_service.get_products_by_brand(brand_id)
            categories = brand_service.get_brand_categories(brand_id)
            
            return render_template('products/brand_products.html',
                                 brand=brand,
                                 products=products,
                                 categories=categories)
        except Exception as e:
            logger.error(f"Error in products by brand: {str(e)}")
            flash('שגיאה בטעינת מוצרי המותג', 'error')
            return redirect(url_for('products_dashboard'))
    
    @app.route('/products/search')
    @login_required
    def search_products():
        """חיפוש מוצרים"""
        try:
            query = request.args.get('q', '')
            brand_id = request.args.get('brand_id', type=int)
            category = request.args.get('category')
            
            if not query:
                flash('נא להזין מילות חיפוש', 'warning')
                return redirect(url_for('products_dashboard'))
            
            products = product_service.search_products(query, brand_id, category)
            brands = brand_service.get_all_brands()
            
            return render_template('products/search_results.html',
                                 products=products,
                                 brands=brands,
                                 search_query=query,
                                 selected_brand=brand_id,
                                 selected_category=category)
        except Exception as e:
            logger.error(f"Error in search products: {str(e)}")
            flash('שגיאה בחיפוש מוצרים', 'error')
            return redirect(url_for('products_dashboard'))
    
    @app.route('/admin/products/<int:product_id>')
    @login_required
    def admin_product_detail(product_id):
        """פרטי מוצר בתצוגת ניהול - נתיב ניהול"""
        # מפנה לתצוגת המוצר הרגילה עם סמכויות ניהול
        return redirect(url_for('product_detail', product_id=product_id))
        
    @app.route('/products/<int:product_id>')
    @login_required
    def product_detail(product_id):
        """פרטי מוצר"""
        try:
            product = product_service.get_product_by_id(product_id)
            if not product:
                flash('המוצר לא נמצא', 'error')
                return redirect(url_for('products_dashboard'))
            
            # מוצרים דומים
            similar_products = product_service.get_products_by_category(
                product.category, product.brand_id
            )[:5]
            
            return render_template('products/product_detail.html',
                                 product=product,
                                 similar_products=similar_products)
        except Exception as e:
            logger.error(f"Error in product detail: {str(e)}")
            flash('שגיאה בטעינת פרטי המוצר', 'error')
            return redirect(url_for('products_dashboard'))
    
    @app.route('/products/create', methods=['GET', 'POST'])
    @login_required
    def create_product():
        """יצירת מוצר חדש"""
        if request.method == 'GET':
            brands = brand_service.get_all_brands()
            categories = ProductCategory.__members__.items()
            return render_template('products/create_product.html',
                                 brands=brands,
                                 categories=categories)
        
        try:
            product_data = {
                'name': request.form['name'],
                'description': request.form.get('description', ''),
                'short_description': request.form.get('short_description', ''),
                'sku': request.form.get('sku'),
                'price': float(request.form.get('price', 0)),
                'sale_price': float(request.form['sale_price']) if request.form.get('sale_price') else None,
                'category': request.form['category'],
                'brand_id': int(request.form['brand_id']),
                'duration': request.form.get('duration'),
                'complexity': request.form.get('complexity', 'medium'),
                'delivery_time': request.form.get('delivery_time'),
                'pricing_type': request.form.get('pricing_type', 'fixed'),
                'is_service': request.form.get('is_service') == 'on',
                'is_featured': request.form.get('is_featured') == 'on',
                'is_popular': request.form.get('is_popular') == 'on',
                'notes': request.form.get('notes'),
                'features': request.form.getlist('features'),
                'tags': request.form.getlist('tags')
            }
            
            product = product_service.create_product(product_data)
            if product:
                flash(f'המוצר "{product.name}" נוצר בהצלחה', 'success')
                return redirect(url_for('product_detail', product_id=product.id))
            else:
                flash('שגיאה ביצירת המוצר', 'error')
                
        except Exception as e:
            logger.error(f"Error creating product: {str(e)}")
            flash('שגיאה ביצירת המוצר', 'error')
        
        brands = brand_service.get_all_brands()
        categories = ProductCategory.__members__.items()
        return render_template('products/create_product.html',
                             brands=brands,
                             categories=categories)
    
    @app.route('/products/<int:product_id>/edit', methods=['GET', 'POST'])
    @login_required
    def edit_product(product_id):
        """עריכת מוצר"""
        product = product_service.get_product_by_id(product_id)
        if not product:
            flash('המוצר לא נמצא', 'error')
            return redirect(url_for('products_dashboard'))
        
        if request.method == 'GET':
            brands = brand_service.get_all_brands()
            categories = ProductCategory.__members__.items()
            return render_template('products/edit_product.html',
                                 product=product,
                                 brands=brands,
                                 categories=categories)
        
        try:
            product_data = {
                'name': request.form['name'],
                'description': request.form.get('description', ''),
                'short_description': request.form.get('short_description', ''),
                'sku': request.form.get('sku'),
                'price': float(request.form.get('price', 0)),
                'sale_price': float(request.form['sale_price']) if request.form.get('sale_price') else None,
                'category': request.form['category'],
                'brand_id': int(request.form['brand_id']),
                'duration': request.form.get('duration'),
                'complexity': request.form.get('complexity', 'medium'),
                'delivery_time': request.form.get('delivery_time'),
                'pricing_type': request.form.get('pricing_type', 'fixed'),
                'is_service': request.form.get('is_service') == 'on',
                'is_featured': request.form.get('is_featured') == 'on',
                'is_popular': request.form.get('is_popular') == 'on',
                'notes': request.form.get('notes'),
                'features': request.form.getlist('features'),
                'tags': request.form.getlist('tags')
            }
            
            updated_product = product_service.update_product(product_id, product_data)
            if updated_product:
                flash(f'המוצר "{updated_product.name}" עודכן בהצלחה', 'success')
                return redirect(url_for('product_detail', product_id=product_id))
            else:
                flash('שגיאה בעדכון המוצר', 'error')
                
        except Exception as e:
            logger.error(f"Error updating product: {str(e)}")
            flash('שגיאה בעדכון המוצר', 'error')
        
        brands = brand_service.get_all_brands()
        categories = ProductCategory.__members__.items()
        return render_template('products/edit_product.html',
                             product=product,
                             brands=brands,
                             categories=categories)
    
    @app.route('/products/<int:product_id>/delete', methods=['POST'])
    @login_required
    def delete_product(product_id):
        """מחיקת מוצר"""
        try:
            product = product_service.get_product_by_id(product_id)
            if not product:
                flash('המוצר לא נמצא', 'error')
                return redirect(url_for('products_dashboard'))
            
            product_name = product.name
            if product_service.delete_product(product_id):
                flash(f'המוצר "{product_name}" נמחק בהצלחה', 'success')
            else:
                flash('שגיאה במחיקת המוצר', 'error')
                
        except Exception as e:
            logger.error(f"Error deleting product: {str(e)}")
            flash('שגיאה במחיקת המוצר', 'error')
        
        return redirect(url_for('products_dashboard'))
    
    @app.route('/api/products/quote-suggestions')
    @login_required
    def quote_suggestions():
        """הצעות מוצרים להצעת מחיר"""
        try:
            business_category = request.args.get('business_category')
            service_type = request.args.get('service_type')
            
            if not business_category:
                return jsonify({'error': 'Missing business_category parameter'}), 400
            
            products = product_service.get_products_for_quote(business_category, service_type)
            
            products_data = []
            for product in products:
                products_data.append({
                    'id': product.id,
                    'name': product.name,
                    'description': product.description,
                    'price': product.get_current_price(),
                    'currency': product.currency,
                    'complexity': product.complexity,
                    'delivery_time': product.delivery_time,
                    'is_featured': product.is_featured
                })
            
            return jsonify({
                'products': products_data,
                'total': len(products_data)
            })
            
        except Exception as e:
            logger.error(f"Error getting quote suggestions: {str(e)}")
            return jsonify({'error': 'Internal server error'}), 500
    
    logger.info("Product catalog routes registered successfully")