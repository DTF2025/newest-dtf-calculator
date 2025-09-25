from datetime import datetime, timedelta
from sqlalchemy import func, text
import json

class BusinessAnalytics:
    def __init__(self, db):
        self.db = db
    
    def get_dashboard_stats(self):
        """Get key business metrics for dashboard"""
        from app import Quote, Order, Customer
        
        # Get date ranges
        today = datetime.now().date()
        this_month_start = today.replace(day=1)
        last_month_start = (this_month_start - timedelta(days=1)).replace(day=1)
        
        # Total stats
        total_quotes = Quote.query.count()
        total_orders = Order.query.count()
        total_customers = Customer.query.count()
        
        # This month stats
        this_month_quotes = Quote.query.filter(
            func.date(Quote.created_at) >= this_month_start
        ).count()
        
        this_month_orders = Order.query.filter(
            func.date(Order.created_at) >= this_month_start
        ).count()
        
        # Revenue calculations - use actual Orders instead of "approved" quotes
        total_revenue = self.db.session.query(
            func.sum(Order.total_amount)
        ).scalar() or 0
        
        this_month_revenue = self.db.session.query(
            func.sum(Order.total_amount)
        ).filter(
            func.date(Order.created_at) >= this_month_start
        ).scalar() or 0
        
        # Conversion rate - orders vs quotes
        conversion_rate = (total_orders / total_quotes * 100) if total_quotes > 0 else 0
        
        # Average order value - use actual order amounts
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        
        return {
            'total_quotes': total_quotes,
            'total_orders': total_orders,
            'total_customers': total_customers,
            'this_month_quotes': this_month_quotes,
            'this_month_orders': this_month_orders,
            'total_revenue': total_revenue,
            'this_month_revenue': this_month_revenue,
            'conversion_rate': round(conversion_rate, 1),
            'avg_order_value': round(avg_order_value, 2)
        }
    
    def get_daily_stats(self, days=30):
        """Get daily statistics for charts"""
        from app import Quote, Order
        
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        # Daily quotes
        daily_quotes = self.db.session.query(
            func.date(Quote.created_at).label('date'),
            func.count(Quote.id).label('count')
        ).filter(
            func.date(Quote.created_at) >= start_date
        ).group_by(func.date(Quote.created_at)).all()
        
        # Daily orders
        daily_orders = self.db.session.query(
            func.date(Order.created_at).label('date'),
            func.count(Order.id).label('count')
        ).filter(
            func.date(Order.created_at) >= start_date
        ).group_by(func.date(Order.created_at)).all()
        
        # Daily revenue from actual Orders
        daily_revenue = self.db.session.query(
            func.date(Order.created_at).label('date'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(
            func.date(Order.created_at) >= start_date
        ).group_by(func.date(Order.created_at)).all()
        
        return {
            'quotes': [(str(row.date), row.count) for row in daily_quotes],
            'orders': [(str(row.date), row.count) for row in daily_orders],
            'revenue': [(str(row.date), float(row.revenue or 0)) for row in daily_revenue]
        }
    
    def get_category_breakdown(self):
        """Get category breakdown with corrected revenue from Orders"""
        from app import Quote, Order
        
        # Get quote counts by category
        quote_stats = self.db.session.query(
            Quote.category,
            func.count(Quote.id).label('count')
        ).group_by(Quote.category).all()
        
        # Get revenue by category from actual Orders
        revenue_stats = self.db.session.query(
            Quote.category,
            func.sum(Order.total_amount).label('total_value')
        ).join(Order).group_by(Quote.category).all()
        
        # Build lists
        categories = [row.category for row in quote_stats]
        counts = [row.count for row in quote_stats]
        
        # Match revenue to categories
        revenue_dict = {row.category: float(row.total_value or 0) for row in revenue_stats}
        values = [revenue_dict.get(cat, 0.0) for cat in categories]
        
        return {
            'categories': categories,
            'counts': counts,
            'values': values
        }
    
    def get_customer_insights(self):
        """Get customer behavior insights with corrected revenue from Orders"""
        from app import Customer, Quote, Order
        
        # Top customers by actual money spent (from Orders)
        top_customers = self.db.session.query(
            Customer.name,
            Customer.email,
            func.sum(Order.total_amount).label('total_spent'),
            func.count(Quote.id).label('quote_count')
        ).select_from(Customer).join(Quote, Quote.customer_id == Customer.id).join(
            Order, Order.quote_id == Quote.id
        ).group_by(
            Customer.id, Customer.name, Customer.email
        ).order_by(
            func.sum(Order.total_amount).desc()
        ).limit(10).all()
        
        # Customer type breakdown
        customer_types = self.db.session.query(
            Customer.customer_type,
            func.count(Customer.id).label('count')
        ).group_by(Customer.customer_type).all()
        
        return {
            'top_customers': [
                {
                    'name': row.name,
                    'email': row.email,
                    'total_spent': float(row.total_spent or 0),
                    'quote_count': row.quote_count
                } for row in top_customers
            ],
            'customer_types': {row.customer_type: row.count for row in customer_types}
        }
    
    def get_quote_status_breakdown(self):
        """Get quote status breakdown"""
        from app import Quote
        
        status_counts = self.db.session.query(
            Quote.status,
            func.count(Quote.id).label('count')
        ).group_by(Quote.status).all()
        
        return {row.status: row.count for row in status_counts}
    
    def get_monthly_trends(self, months=6):
        """Get monthly quote and revenue trends with corrected calculations"""
        from app import Quote, Order
        
        # Get monthly quote counts
        monthly_quotes = self.db.session.query(
            func.date_trunc('month', Quote.created_at).label('month'),
            func.count(Quote.id).label('quote_count')
        ).filter(
            Quote.created_at >= datetime.now() - timedelta(days=30*months)
        ).group_by(
            func.date_trunc('month', Quote.created_at)
        ).order_by('month').all()
        
        # Get monthly revenue from actual Orders
        monthly_revenue = self.db.session.query(
            func.date_trunc('month', Order.created_at).label('month'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(
            Order.created_at >= datetime.now() - timedelta(days=30*months)
        ).group_by(
            func.date_trunc('month', Order.created_at)
        ).order_by('month').all()
        
        # Convert to dictionaries for easy lookup
        quote_dict = {row.month: row.quote_count for row in monthly_quotes}
        revenue_dict = {row.month: float(row.revenue or 0) for row in monthly_revenue}
        
        # Build final arrays ensuring all months are covered
        all_months = set()
        all_months.update(quote_dict.keys())
        all_months.update(revenue_dict.keys())
        all_months = sorted(list(all_months))
        
        return {
            'months': [month.strftime('%Y-%m') for month in all_months],
            'quote_counts': [quote_dict.get(month, 0) for month in all_months],
            'revenues': [revenue_dict.get(month, 0.0) for month in all_months]
        }