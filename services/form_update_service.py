# -*- coding: utf-8 -*-
"""
Form Update Service
עדכון טפסים בדפי נחיתה קיימים
"""

import logging
from typing import Dict, Any, Optional
from services.form_integration_service import FormIntegrationService

logger = logging.getLogger(__name__)


class FormUpdateService:
    """שירות לעדכון טפסים בדפי נחיתה קיימים"""
    
    @staticmethod
    def update_existing_landing_page_forms(landing_page_id: int) -> Dict[str, Any]:
        """
        עדכון טפסים בדף נחיתה קיים
        
        Args:
            landing_page_id: מזהה דף הנחיתה
        
        Returns:
            דיקטשן עם תוצאות העדכון
        """
        try:
            from models_landing_pages import LandingPage
            from app import db
            
            # חיפוש דף הנחיתה
            landing_page = LandingPage.query.get(landing_page_id)
            if not landing_page:
                return {'success': False, 'error': f'דף נחיתה #{landing_page_id} לא נמצא'}
            
            if not landing_page.custom_html:
                return {'success': False, 'error': 'אין תוכן HTML בדף הנחיתה'}
            
            logger.info(f"מתחיל עדכון טפסים בדף נחיתה #{landing_page_id}")
            
            # עדכון הטפסים
            updated_html, integration_info = FormIntegrationService.detect_and_integrate_forms(
                landing_page.custom_html, 
                landing_page_id
            )
            
            # שמירת ה-HTML המעודכן
            landing_page.custom_html = updated_html
            db.session.commit()
            
            result = {
                'success': True,
                'landing_page_id': landing_page_id,
                'forms_found': integration_info.get('forms_found', 0),
                'forms_integrated': integration_info.get('forms_integrated', 0),
                'forms_details': integration_info.get('forms_details', []),
                'message': f'נמצאו {integration_info.get("forms_found", 0)} טפסים, {integration_info.get("forms_integrated", 0)} שולבו במערכת'
            }
            
            logger.info(f"הושלם עדכון טפסים בדף #{landing_page_id}: {result['message']}")
            return result
            
        except Exception as e:
            logger.error(f"שגיאה בעדכון טפסים בדף #{landing_page_id}: {str(e)}")
            return {
                'success': False, 
                'error': f'שגיאה בעדכון: {str(e)}'
            }
    
    @staticmethod
    def update_all_landing_pages_forms() -> Dict[str, Any]:
        """עדכון טפסים בכל דפי הנחיתה הקיימים"""
        try:
            from models_landing_pages import LandingPage
            
            # חיפוש כל דפי הנחיתה עם HTML
            landing_pages = LandingPage.query.filter(LandingPage.custom_html.isnot(None)).all()
            
            results = {
                'total_pages': len(landing_pages),
                'successful_updates': 0,
                'failed_updates': 0,
                'total_forms_found': 0,
                'total_forms_integrated': 0,
                'details': []
            }
            
            logger.info(f"מתחיל עדכון טפסים ב-{len(landing_pages)} דפי נחיתה")
            
            for landing_page in landing_pages:
                update_result = FormUpdateService.update_existing_landing_page_forms(landing_page.id)
                
                if update_result['success']:
                    results['successful_updates'] += 1
                    results['total_forms_found'] += update_result.get('forms_found', 0)
                    results['total_forms_integrated'] += update_result.get('forms_integrated', 0)
                else:
                    results['failed_updates'] += 1
                
                results['details'].append({
                    'page_id': landing_page.id,
                    'title': landing_page.title,
                    'result': update_result
                })
            
            logger.info(f"הושלם עדכון טפסים: {results['successful_updates']} הצליחו, {results['failed_updates']} נכשלו")
            return results
            
        except Exception as e:
            logger.error(f"שגיאה כללית בעדכון טפסים: {str(e)}")
            return {
                'success': False,
                'error': f'שגיאה כללית: {str(e)}'
            }