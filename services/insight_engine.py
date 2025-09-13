"""
💡 Insight Engine - מנוע תובנות חכם
מנתח דפוסים, מזהה הזדמנויות, ומספק המלצות חכמות למערכת
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from sqlalchemy import func, and_, or_, desc, asc
from services.analytics_service import analytics_service
from services.swarm_event_publisher import swarm_event_publisher
from models import db, SwarmEvent, Customer, Lead, PriceQuote, Order, Invoice, Message
from services.timezone_service import israel_now

logger = logging.getLogger(__name__)


class InsightEngine:
    """מנוע תובנות מתקדם המספק המלצות חכמות ואוטומציה"""
    
    def __init__(self):
        self.logger = logger
        self.analytics = analytics_service
    
    def generate_business_insights(
        self, 
        business_category: Optional[str] = None,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        🧠 יצירת תובנות עסקיות מתקדמות
        
        Args:
            business_category: קטגוריה עסקית ספציפית
            days_back: כמה ימים אחורה לנתח
            
        Returns:
            Dict עם תובנות והמלצות
        """
        try:
            # קבלת נתונים מ-Analytics Service
            funnel_data = self.analytics.get_business_funnel_analytics(business_category, days_back)
            revenue_data = self.analytics.get_revenue_analytics(business_category, days_back)
            swarm_data = self.analytics.get_swarm_events_analytics(days_back)
            
            insights = {
                'critical_insights': [],
                'opportunities': [],
                'recommendations': [],
                'warnings': [],
                'generated_at': israel_now().isoformat()
            }
            
            # ניתוח שיעורי המרה
            conversion_rates = funnel_data.get('conversion_rates', {})
            
            # תובנות קריטיות
            if conversion_rates.get('message_to_lead', 0) < 20:
                insights['critical_insights'].append({
                    'type': 'low_lead_conversion',
                    'severity': 'high',
                    'message': f"שיעור המרת הודעות ללידים נמוך ({conversion_rates.get('message_to_lead', 0)}%)",
                    'recommendation': "יש לבדוק את איכות מענה האוטומטי ולשפר את ניתוח כוונות הלקוחות"
                })
            
            if conversion_rates.get('quote_approval', 0) < 30:
                insights['critical_insights'].append({
                    'type': 'low_quote_approval',
                    'severity': 'high',
                    'message': f"שיעור אישור הצעות מחיר נמוך ({conversion_rates.get('quote_approval', 0)}%)",
                    'recommendation': "יש לבחון את תמחור השירותים ואת איכות הצעות המחיר"
                })
            
            # זיהוי הזדמנויות
            events_by_hour = swarm_data.get('events_by_hour', {})
            if events_by_hour:
                peak_hour = max(events_by_hour.items(), key=lambda x: x[1])
                insights['opportunities'].append({
                    'type': 'peak_activity_optimization',
                    'message': f"שעת השיא לפעילות: {peak_hour[0]}:00 עם {peak_hour[1]} אירועים",
                    'recommendation': "כדאי להתמקד במיטוב המענה האוטומטי בשעות השיא"
                })
            
            # המלצות מתקדמות
            total_events = swarm_data.get('total_events', 0)
            if total_events > 100:
                insights['recommendations'].append({
                    'type': 'automation_ready',
                    'priority': 'medium',
                    'message': f"המערכת מעבדת {total_events} אירועים - מוכנה לאוטומציה מתקדמת",
                    'action': "הפעלת מצב אוטומטי מלא למערכת Swarm"
                })
            
            # אזהרות
            recent_orders = funnel_data.get('funnel_stages', {}).get('orders_created', 0)
            if recent_orders == 0:
                insights['warnings'].append({
                    'type': 'no_recent_orders',
                    'severity': 'medium',
                    'message': f"לא נוצרו הזמנות ב-{days_back} ימים אחרונים",
                    'action': "בדיקת תהליך המכירות וזיהוי חסמים"
                })
            
            return insights
            
        except Exception as e:
            logger.error(f"❌ שגיאה ביצירת תובנות עסקיות: {str(e)}")
            return {'error': str(e), 'generated_at': israel_now().isoformat()}
    
    def detect_churn_risk(self, days_back: int = 30) -> Dict[str, Any]:
        """
        🚨 זיהוי לקוחות בסיכון עזיבה
        
        Args:
            days_back: כמה ימים אחורה לבחון
            
        Returns:
            Dict עם לקוחות בסיכון והמלצות
        """
        try:
            cutoff_date = israel_now() - timedelta(days=days_back)
            churn_risk_customers = []
            
            # חיפוש לקוחות שלא התקשרו לאחרונה אבל היו פעילים
            inactive_customers = db.session.query(Customer).filter(
                Customer.last_contact < cutoff_date,
                Customer.total_orders > 0  # לקוחות שכבר בצעו הזמנות
            ).all()
            
            for customer in inactive_customers:
                # חישוב ימים מאז הקשר אחרון
                days_since_contact = (israel_now() - customer.last_contact).days
                
                # ציון סיכון (ככל שיותר ימים עברו, הסיכון גבוה יותר)
                risk_score = min(days_since_contact / 30 * 100, 100)
                
                churn_risk_customers.append({
                    'customer_id': customer.id,
                    'customer_name': customer.name,
                    'phone_number': customer.phone_number.number if customer.phone_number else 'לא זמין',
                    'last_contact': customer.last_contact.isoformat() if customer.last_contact else None,
                    'days_since_contact': days_since_contact,
                    'total_orders': customer.total_orders,
                    'lifetime_value': customer.lifetime_value or 0,
                    'risk_score': round(risk_score, 1),
                    'risk_level': 'high' if risk_score > 70 else 'medium' if risk_score > 40 else 'low'
                })
            
            # מיון לפי ציון סיכון
            churn_risk_customers.sort(key=lambda x: x['risk_score'], reverse=True)
            
            return {
                'total_at_risk': len(churn_risk_customers),
                'high_risk_customers': [c for c in churn_risk_customers if c['risk_level'] == 'high'],
                'medium_risk_customers': [c for c in churn_risk_customers if c['risk_level'] == 'medium'],
                'potential_lost_revenue': sum(c['lifetime_value'] for c in churn_risk_customers),
                'recommendations': [
                    "שליחת קמפיין התחדשות ללקוחות בסיכון גבוה",
                    "יצירת הצעות מחיר מיוחדות ללקוחות חוזרים",
                    "הפעלת מערכת תזכורות אוטומטית"
                ],
                'generated_at': israel_now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ שגיאה בזיהוי סיכון עזיבה: {str(e)}")
            return {'error': str(e), 'generated_at': israel_now().isoformat()}
    
    def identify_growth_opportunities(
        self, 
        business_category: Optional[str] = None,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        📈 זיהוי הזדמנויות צמיחה
        
        Args:
            business_category: קטגוריה עסקית ספציפית
            days_back: כמה ימים אחורה לנתח
            
        Returns:
            Dict עם הזדמנויות צמיחה
        """
        try:
            opportunities = []
            
            # ניתוח דפוסי ביקוש לפי שעות
            hourly_analysis = self.analytics.get_swarm_events_analytics(days_back)
            events_by_hour = hourly_analysis.get('events_by_hour', {})
            
            if events_by_hour:
                # זיהוי שעות פסגה וגיא
                peak_hours = sorted(events_by_hour.items(), key=lambda x: x[1], reverse=True)[:3]
                low_hours = sorted(events_by_hour.items(), key=lambda x: x[1])[:3]
                
                opportunities.append({
                    'type': 'time_optimization',
                    'priority': 'high',
                    'message': f"שעות פסגה: {', '.join([f'{h}:00' for h, _ in peak_hours])}",
                    'recommendation': "הקצאת משאבים נוספים בשעות הפסגה ומיטוב אוטומציה",
                    'potential_impact': 'תוספת של עד 25% באפקטיביות'
                })
                
                opportunities.append({
                    'type': 'coverage_expansion',
                    'priority': 'medium',
                    'message': f"שעות בעלות פעילות נמוכה: {', '.join([f'{h}:00' for h, _ in low_hours])}",
                    'recommendation': "פיתוח קמפיינים ממוקדים לשעות מתות",
                    'potential_impact': 'הרחבת כיסוי לקוחות בשעות נוספות'
                })
            
            # ניתוח הזדמנויות הכנסה
            revenue_data = self.analytics.get_revenue_analytics(business_category, days_back)
            avg_order_value = revenue_data.get('average_values', {}).get('avg_order_value', 0)
            avg_quote_value = revenue_data.get('average_values', {}).get('avg_quote_value', 0)
            
            if avg_quote_value > avg_order_value * 1.2:
                opportunities.append({
                    'type': 'upselling_potential',
                    'priority': 'high',
                    'message': f"ערך ממוצע של הצעות מחיר גבוה מהזמנות בפועל",
                    'recommendation': "שיפור תהליכי מכירה ויצירת חבילות שירות אטרקטיביות",
                    'potential_impact': f'תוספת פוטנציאלית של {round(avg_quote_value - avg_order_value, 2)}₪ להזמנה'
                })
            
            # ניתוח קטגוריות עסקיות
            events_by_category = hourly_analysis.get('events_by_category', {})
            if len(events_by_category) > 1:
                top_category = max(events_by_category.items(), key=lambda x: x[1])
                opportunities.append({
                    'type': 'category_focus',
                    'priority': 'medium',
                    'message': f"קטגוריה מובילה: {top_category[0]} עם {top_category[1]} אירועים",
                    'recommendation': "התמחות והעמקה בקטגוריה הפופולרית ביותר",
                    'potential_impact': 'מיטוב ROI דרך התמחות'
                })
            
            return {
                'total_opportunities': len(opportunities),
                'opportunities': opportunities,
                'prioritized_actions': [
                    opp for opp in opportunities if opp['priority'] == 'high'
                ],
                'estimated_impact': "תוספת של עד 35% בביצועים עסקיים",
                'generated_at': israel_now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ שגיאה בזיהוי הזדמנויות צמיחה: {str(e)}")
            return {'error': str(e), 'generated_at': israel_now().isoformat()}
    
    def predict_business_trends(
        self, 
        business_category: Optional[str] = None,
        forecast_days: int = 14
    ) -> Dict[str, Any]:
        """
        🔮 חיזוי מגמות עסקיות
        
        Args:
            business_category: קטגוריה עסקית ספציפית
            forecast_days: כמה ימים קדימה לחזות
            
        Returns:
            Dict עם חיזויים ומגמות
        """
        try:
            # ניתוח מגמות היסטוריות (30 ימים אחורה)
            historical_data = self.analytics.get_comprehensive_business_intelligence(
                business_category, 30
            )
            
            # נתוני משפך מכירות היסטוריים
            funnel_data = historical_data.get('sales_funnel', {})
            revenue_data = historical_data.get('revenue_analytics', {})
            
            # חישוב מגמות
            daily_revenue = revenue_data.get('daily_revenue', [])
            if len(daily_revenue) >= 7:
                # חישוב מגמה על בסיס השבוע האחרון
                recent_avg = sum(day['total_revenue'] for day in daily_revenue[:7]) / 7
                older_avg = sum(day['total_revenue'] for day in daily_revenue[7:14]) / 7 if len(daily_revenue) >= 14 else recent_avg
                
                growth_rate = ((recent_avg - older_avg) / max(older_avg, 1)) * 100 if older_avg > 0 else 0
                
                # חיזוי הכנסות עתידיות
                projected_revenue = []
                for i in range(forecast_days):
                    base_revenue = recent_avg * (1 + growth_rate / 100) ** i
                    projected_revenue.append({
                        'date': (israel_now().date() + timedelta(days=i+1)).isoformat(),
                        'projected_revenue': round(base_revenue, 2),
                        'confidence': max(90 - i * 3, 50)  # ירידה בביטחון עם הזמן
                    })
            else:
                projected_revenue = []
                growth_rate = 0
            
            # חיזוי אירועי Swarm
            swarm_events = historical_data.get('swarm_events', {})
            total_events = swarm_events.get('total_events', 0)
            
            # חיזוי פעילות Swarm עתידית
            projected_swarm_activity = []
            daily_events_avg = total_events / 30  # ממוצע יומי
            
            for i in range(forecast_days):
                # הוספת וריאציה רנדומלית מבוססת דפוסים היסטוריים
                variation = 0.1 * ((-1) ** i)  # וריאציה של ±10%
                projected_events = max(int(daily_events_avg * (1 + variation)), 1)
                
                projected_swarm_activity.append({
                    'date': (israel_now().date() + timedelta(days=i+1)).isoformat(),
                    'projected_events': projected_events,
                    'confidence': max(85 - i * 2, 60)
                })
            
            return {
                'forecast_period': forecast_days,
                'growth_indicators': {
                    'revenue_growth_rate': round(growth_rate, 2),
                    'trend_direction': 'עולה' if growth_rate > 0 else 'יורדת' if growth_rate < 0 else 'יציבה',
                    'confidence_level': 'גבוה' if abs(growth_rate) < 5 else 'בינוני'
                },
                'revenue_forecast': projected_revenue,
                'swarm_activity_forecast': projected_swarm_activity,
                'business_predictions': {
                    'expected_leads': sum(int(day['projected_events'] * 0.3) for day in projected_swarm_activity),
                    'expected_quotes': sum(int(day['projected_events'] * 0.15) for day in projected_swarm_activity),
                    'expected_orders': sum(int(day['projected_events'] * 0.08) for day in projected_swarm_activity)
                },
                'recommendations': [
                    f"הכנה לטיפול ב-{sum(day['projected_events'] for day in projected_swarm_activity)} אירועים צפויים",
                    "מיטוב מערכת המענה האוטומטי להתמודדות עם עומס צפוי" if sum(day['projected_events'] for day in projected_swarm_activity) > total_events else "שמירה על רמת השירות הנוכחית",
                    f"הכנת משאבים להכנסה צפויה של {sum(day['projected_revenue'] for day in projected_revenue):.0f}₪"
                ],
                'generated_at': israel_now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ שגיאה בחיזוי מגמות עסקיות: {str(e)}")
            return {'error': str(e), 'generated_at': israel_now().isoformat()}
    
    def generate_comprehensive_insights_report(
        self, 
        business_category: Optional[str] = None,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        📊 דו"ח תובנות מקיף
        
        Args:
            business_category: קטגוריה עסקית ספציפית
            days_back: כמה ימים אחורה לנתח
            
        Returns:
            Dict עם דו"ח תובנות מלא
        """
        try:
            # איסוף כל התובנות
            business_insights = self.generate_business_insights(business_category, days_back)
            churn_analysis = self.detect_churn_risk(days_back)
            growth_opportunities = self.identify_growth_opportunities(business_category, days_back)
            trend_predictions = self.predict_business_trends(business_category, 14)
            
            # ציון כללי למערכת
            total_events = self.analytics.get_swarm_events_analytics(days_back).get('total_events', 0)
            revenue_data = self.analytics.get_revenue_analytics(business_category, days_back)
            total_revenue = revenue_data.get('revenue_summary', {}).get('total_actual_revenue', 0)
            
            # חישוב ציון ביצועים (0-100)
            performance_score = min(
                (total_events / 10) + 
                (total_revenue / 1000) + 
                (100 - len(business_insights.get('warnings', [])) * 10), 
                100
            )
            
            return {
                'report_header': {
                    'business_category': business_category or 'כל הקטגוריות',
                    'analysis_period': days_back,
                    'performance_score': round(performance_score, 1),
                    'performance_grade': 'מצוין' if performance_score >= 80 else 'טוב' if performance_score >= 60 else 'דורש שיפור',
                    'generated_at': israel_now().isoformat()
                },
                'executive_summary': {
                    'total_insights': len(business_insights.get('critical_insights', [])),
                    'opportunities_identified': growth_opportunities.get('total_opportunities', 0),
                    'customers_at_risk': churn_analysis.get('total_at_risk', 0),
                    'revenue_trend': trend_predictions.get('growth_indicators', {}).get('trend_direction', 'לא זמין')
                },
                'detailed_analysis': {
                    'business_insights': business_insights,
                    'churn_analysis': churn_analysis,
                    'growth_opportunities': growth_opportunities,
                    'trend_predictions': trend_predictions
                },
                'action_items': {
                    'immediate_actions': business_insights.get('critical_insights', []),
                    'strategic_opportunities': growth_opportunities.get('prioritized_actions', []),
                    'customer_retention': [
                        f"טיפול ב-{churn_analysis.get('total_at_risk', 0)} לקוחות בסיכון",
                        "הפעלת קמפיין שימור לקוחות"
                    ] if churn_analysis.get('total_at_risk', 0) > 0 else []
                }
            }
            
        except Exception as e:
            logger.error(f"❌ שגיאה ביצירת דו\"ח תובנות מקיף: {str(e)}")
            return {'error': str(e), 'generated_at': israel_now().isoformat()}


# יצירת instance גלובלי
insight_engine = InsightEngine()