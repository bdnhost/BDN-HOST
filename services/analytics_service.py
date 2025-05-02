import logging
from datetime import date, datetime, timedelta
from sqlalchemy import func

from app import db
from models import Analytics, Message, Response

logger = logging.getLogger(__name__)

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
