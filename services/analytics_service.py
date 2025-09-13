import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from sqlalchemy import func, and_, or_, desc, asc
from sqlalchemy.orm import joinedload

from app import db
from models import (
    Analytics, Message, Response, SwarmEvent, Customer, Lead, PriceQuote, 
    Order, Invoice, Campaign, CampaignMessage, PhoneNumber, Brand
)
from services.timezone_service import israel_now, get_current_local_time
import json
from collections import defaultdict, Counter

logger = logging.getLogger(__name__)


class AdvancedAnalyticsService:
    """שירות אנליטיקס מתקדם למערכת Swarm"""
    
    def __init__(self):
        self.logger = logger
        
    def get_business_funnel_analytics(
        self, 
        business_category: Optional[str] = None,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        🎯 ניתוח משפך המכירות העסקי המלא
        
        Args:
            business_category: קטגוריה עסקית ספציפית או None לכל הקטגוריות
            days_back: כמה ימים אחורה לנתח
            
        Returns:
            Dict עם מידע מפורט על משפך המכירות
        """
        try:
            cutoff_date = israel_now() - timedelta(days=days_back)
            base_query = db.session.query
            
            # פילטר לפי קטגוריה עסקית אם צוין
            category_filter = {}
            if business_category:
                category_filter['business_category'] = business_category
            
            # שלב 1: הודעות נכנסות
            incoming_messages = base_query(Message).filter(
                Message.direction == 'incoming',
                Message.created_at >= cutoff_date,
                **({Message.business_category: business_category} if business_category else {})
            ).count()
            
            # שלב 2: לידים שנוצרו
            leads_created = base_query(Lead).filter(
                Lead.created_at >= cutoff_date,
                **({Lead.business_category: business_category} if business_category else {})
            ).count()
            
            # שלב 3: הצעות מחיר שנוצרו
            quotes_created = base_query(PriceQuote).filter(
                PriceQuote.created_at >= cutoff_date,
                **({PriceQuote.business_category: business_category} if business_category else {})
            ).count()
            
            # שלב 4: הצעות מחיר שאושרו
            quotes_approved = base_query(PriceQuote).filter(
                PriceQuote.created_at >= cutoff_date,
                PriceQuote.status == 'accepted',
                **({PriceQuote.business_category: business_category} if business_category else {})
            ).count()
            
            # שלב 5: הזמנות שנוצרו
            orders_created = base_query(Order).filter(
                Order.created_at >= cutoff_date,
                **({Order.business_category: business_category} if business_category else {})
            ).count()
            
            # שלב 6: חשבוניות שהונפקו
            invoices_issued = base_query(Invoice).filter(
                Invoice.created_at >= cutoff_date,
                **({Invoice.business_category: business_category} if business_category else {})
            ).count()
            
            # חישוב שיעורי המרה
            lead_conversion_rate = (leads_created / incoming_messages * 100) if incoming_messages > 0 else 0
            quote_conversion_rate = (quotes_created / leads_created * 100) if leads_created > 0 else 0
            approval_rate = (quotes_approved / quotes_created * 100) if quotes_created > 0 else 0
            order_conversion_rate = (orders_created / quotes_approved * 100) if quotes_approved > 0 else 0
            
            return {
                'funnel_stages': {
                    'incoming_messages': incoming_messages,
                    'leads_created': leads_created,
                    'quotes_created': quotes_created,
                    'quotes_approved': quotes_approved,
                    'orders_created': orders_created,
                    'invoices_issued': invoices_issued
                },
                'conversion_rates': {
                    'message_to_lead': round(lead_conversion_rate, 2),
                    'lead_to_quote': round(quote_conversion_rate, 2),
                    'quote_approval': round(approval_rate, 2),
                    'quote_to_order': round(order_conversion_rate, 2)
                },
                'business_category': business_category,
                'analysis_period': days_back,
                'generated_at': israel_now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ שגיאה בניתוח משפך מכירות: {str(e)}")
            return {'error': str(e), 'generated_at': israel_now().isoformat()}


# יצירת instance גלובלי חדש
advanced_analytics_service = AdvancedAnalyticsService()

# Backward compatibility alias
analytics_service = advanced_analytics_service


def update_analytics(message_received=False, message_sent=False, 
                     ai_response=False, template_response=False, manual_response=False):
    """
    Update analytics data for the current day
    
    Args:
        message_received (bool): Whether a message was received
        message_sent (bool): Whether a message was sent
        ai_response (bool): Whether an AI response was generated
        template_response (bool): Whether a template response was used
        manual_response (bool): Whether a manual response was sent
    """
    try:
        today = date.today()
        
        # Get or create today's analytics record
        analytics = Analytics.query.filter_by(date=today).first()
        if not analytics:
            analytics = Analytics(
                date=today,
                messages_received=0,
                messages_sent=0,
                ai_responses=0,
                template_responses=0,
                manual_responses=0,
                average_response_time=0
            )
            db.session.add(analytics)
        
        # Update counters
        if message_received:
            analytics.messages_received += 1
        
        if message_sent:
            analytics.messages_sent += 1
            
        if ai_response:
            analytics.ai_responses += 1
            
        if template_response:
            analytics.template_responses += 1
            
        if manual_response:
            analytics.manual_responses += 1
            
        # Calculate average response time if this is a response to a message
        if message_sent and (ai_response or template_response or manual_response):
            calculate_avg_response_time(analytics)
            
        db.session.commit()
        logger.debug(f"Updated analytics for {today}")
        
    except Exception as e:
        logger.error(f"Error updating analytics: {str(e)}", exc_info=True)
        db.session.rollback()


def calculate_avg_response_time(analytics):
    """
    Calculate the average response time for today
    
    Args:
        analytics (Analytics): The analytics record to update
    """
    try:
        today = date.today()
        tomorrow = today + timedelta(days=1)
        
        # Find all responses sent today
        responses = Response.query.filter(
            Response.sent_at.isnot(None),
            Response.sent_at >= today,
            Response.sent_at < tomorrow
        ).all()
        
        if not responses:
            return
            
        total_response_time = 0
        count = 0
        
        for response in responses:
            # Get the original message
            original_message = response.original_message
            
            if original_message and original_message.direction == 'inbound':
                # Calculate time difference in seconds
                time_diff = (response.sent_at - original_message.sent_at).total_seconds()
                
                # Only count if it's a reasonable time (less than 24 hours)
                if 0 <= time_diff < 86400:  # 24 hours in seconds
                    total_response_time += time_diff
                    count += 1
        
        # Update the average if we have valid data
        if count > 0:
            analytics.average_response_time = total_response_time / count
            
    except Exception as e:
        logger.error(f"Error calculating average response time: {str(e)}", exc_info=True)


def get_periodic_report(days=7):
    """
    Generate a periodic analytics report
    
    Args:
        days (int): Number of days to include in the report
        
    Returns:
        dict: Report data
    """
    try:
        end_date = date.today()
        start_date = end_date - timedelta(days=days-1)
        
        # Get analytics for the date range
        analytics = Analytics.query.filter(
            Analytics.date >= start_date,
            Analytics.date <= end_date
        ).order_by(Analytics.date).all()
        
        # Prepare report data
        report = {
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat(),
                'days': days
            },
            'totals': {
                'messages_received': sum(a.messages_received for a in analytics),
                'messages_sent': sum(a.messages_sent for a in analytics),
                'ai_responses': sum(a.ai_responses for a in analytics),
                'template_responses': sum(a.template_responses for a in analytics),
                'manual_responses': sum(a.manual_responses for a in analytics)
            },
            'average_response_time': sum(a.average_response_time for a in analytics) / len(analytics) if analytics else 0,
            'daily': [
                {
                    'date': a.date.isoformat(),
                    'messages_received': a.messages_received,
                    'messages_sent': a.messages_sent,
                    'ai_responses': a.ai_responses,
                    'template_responses': a.template_responses,
                    'manual_responses': a.manual_responses,
                    'average_response_time': a.average_response_time
                }
                for a in analytics
            ]
        }
        
        return report
        
    except Exception as e:
        logger.error(f"Error generating periodic report: {str(e)}", exc_info=True)
        return {
            'error': str(e),
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat(),
                'days': days
            }
        }
