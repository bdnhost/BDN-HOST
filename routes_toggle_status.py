from flask import jsonify, request
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def register_toggle_status_routes(app):
    """רישום נתיבים לעדכון סטטוס לקוח"""
    from app import db
    from models import Customer
    
    @app.route('/api/customers/<int:customer_id>/toggle_status', methods=['POST'])
    def toggle_customer_status(customer_id):
        """Toggle customer status between active/inactive/former"""
        try:
            customer = Customer.query.get_or_404(customer_id)
            
            # Toggle status in a cycle: active -> inactive -> former -> active
            if customer.status == 'active':
                customer.status = 'inactive'
                status_message = 'הלקוח סומן כלא פעיל'
            elif customer.status == 'inactive':
                customer.status = 'former'
                status_message = 'הלקוח סומן כלקוח לשעבר'
            else:
                customer.status = 'active'
                status_message = 'הלקוח סומן כפעיל'
            
            # Update timestamp
            customer.updated_at = datetime.utcnow()
            
            db.session.commit()
            return jsonify({'status': 'success', 'message': status_message, 'new_status': customer.status})
        except Exception as e:
            logger.error(f"Error toggling customer status: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500