from datetime import datetime
from app import db
from flask_dance.consumer.storage.sqla import OAuthConsumerMixin
from flask_login import UserMixin
from sqlalchemy import UniqueConstraint

# ============================================
# AUTHENTICATION MODELS (Required for Replit Auth)
# ============================================

# (IMPORTANT) This table is mandatory for Replit Auth, don't drop it.
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String, unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=True)
    first_name = db.Column(db.String, nullable=True)
    last_name = db.Column(db.String, nullable=True)
    phone = db.Column(db.String, nullable=True)
    company = db.Column(db.String, nullable=True)
    profile_image_url = db.Column(db.String, nullable=True)
    user_type = db.Column(db.String(20), default='customer')  # customer, partner, admin, employee

    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime,
                           default=datetime.now,
                           onupdate=datetime.now)
    
    # Relationships to user data
    quotes = db.relationship('Quote', backref='user', lazy=True)
    orders = db.relationship('Order', backref='user', lazy=True)
    customers = db.relationship('Customer', backref='user', lazy=True)

# (IMPORTANT) This table is mandatory for Replit Auth, don't drop it.
class OAuth(OAuthConsumerMixin, db.Model):
    user_id = db.Column(db.String, db.ForeignKey(User.id))
    browser_session_key = db.Column(db.String, nullable=False)
    user = db.relationship(User)

    __table_args__ = (UniqueConstraint(
        'user_id',
        'browser_session_key',
        'provider',
        name='uq_user_browser_session_key_provider',
    ),)

# ============================================
# BUSINESS MODELS (Moved from app.py)
# ============================================

class PricingSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    setting_name = db.Column(db.String(50), nullable=False, unique=True)
    value = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))

class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    cost_per_sqft = db.Column(db.Float, nullable=False)
    material_type = db.Column(db.String(50), nullable=False, default='adhesive_vinyl')
    length_feet = db.Column(db.Float)
    width_inches = db.Column(db.Float)  
    total_cost = db.Column(db.Float)
    active = db.Column(db.Boolean, default=True)

class ApparelItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    garment_name = db.Column(db.String(100), nullable=False)
    sizes = db.Column(db.String(200))
    price = db.Column(db.Float, nullable=False)
    tier_1_5 = db.Column(db.Float)
    tier_6_10 = db.Column(db.Float)
    tier_11_20 = db.Column(db.Float)
    tier_21_50 = db.Column(db.Float)
    tier_51_100 = db.Column(db.Float)
    tier_101_plus = db.Column(db.Float)
    active = db.Column(db.Boolean, default=True)

class YardSignItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sku = db.Column(db.String(100))
    blank_cost = db.Column(db.Float, nullable=False)
    print_cost = db.Column(db.Float, nullable=False)
    stake_cost = db.Column(db.Float, nullable=False)
    retail_price = db.Column(db.Float, nullable=False)
    active = db.Column(db.Boolean, default=True)

class PartnerCategorySettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(50), nullable=False, unique=True)
    category = db.Column(db.String(50), nullable=False, unique=True)
    enabled = db.Column(db.Boolean, default=True)
    enabled_for_partners = db.Column(db.Boolean, default=True)
    discount_percentage = db.Column(db.Float, default=20.0)
    description = db.Column(db.String(200))

class StickerMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price_multiplier = db.Column(db.Float, default=1.0)
    active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

class StickerShape(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

class StickerFinish(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

class StickerSize(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    width_inches = db.Column(db.Float)
    height_inches = db.Column(db.Float)
    active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

class StickerPricing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    base_price = db.Column(db.Float, nullable=False)
    discount_percent = db.Column(db.Float, default=0.0)
    active = db.Column(db.Boolean, default=True)
    size_id = db.Column(db.Integer, db.ForeignKey('sticker_size.id'), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey('sticker_material.id'), nullable=False)

# Customer and Quote models with User association
class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=True)  # Link to authenticated user
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    company = db.Column(db.String(100))
    address = db.Column(db.Text)
    customer_type = db.Column(db.String(20), default='retail')  # retail, partner
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    total_orders = db.Column(db.Integer, default=0)
    total_spent = db.Column(db.Float, default=0.0)
    
    # Relationships
    quotes = db.relationship('Quote', backref='customer', lazy=True)
    orders = db.relationship('Order', backref='customer', lazy=True)

class Quote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=True)  # Link to authenticated user
    quote_number = db.Column(db.String(20), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    
    # Quote details
    category = db.Column(db.String(50), nullable=False)
    product_details = db.Column(db.JSON)  # Store all form data as JSON
    calculated_price = db.Column(db.Float, nullable=False)
    cost_breakdown = db.Column(db.JSON)  # Store cost details
    
    # Status and dates
    status = db.Column(db.String(20), default='pending')  # pending, approved, declined, converted
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    expires_at = db.Column(db.DateTime)
    
    # Admin notes
    notes = db.Column(db.Text)
    admin_adjustments = db.Column(db.Float, default=0.0)
    final_price = db.Column(db.Float)
    
    # Communication
    email_sent = db.Column(db.Boolean, default=False)
    pdf_generated = db.Column(db.Boolean, default=False)
    
    # Relationships
    order = db.relationship('Order', backref='quote', uselist=False)
    files = db.relationship('QuoteFile', backref='quote', lazy=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, db.ForeignKey('users.id'), nullable=True)  # Link to authenticated user
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    quote_id = db.Column(db.Integer, db.ForeignKey('quote.id'), nullable=True)
    
    # Order details
    category = db.Column(db.String(50), nullable=False)
    product_details = db.Column(db.JSON)
    final_price = db.Column(db.Float, nullable=False)
    total_amount = db.Column(db.Float)
    deposit_amount = db.Column(db.Float)
    balance_due = db.Column(db.Float)
    
    # Status tracking
    status = db.Column(db.String(20), default='received')  # received, in_production, ready, completed
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    due_date = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    
    # Production notes
    production_notes = db.Column(db.Text)

class QuoteFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quote_id = db.Column(db.Integer, db.ForeignKey('quote.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    uploaded_at = db.Column(db.DateTime, default=db.func.current_timestamp())

# Analytics Models
# DISABLED TO FIX DATABASE CONFLICTS
# class BusinessAnalytics(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     date = db.Column(db.Date, nullable=False)
#     section = db.Column(db.String(50), nullable=False)  # 'customer', 'partner', 'employee'
#     metric_name = db.Column(db.String(100), nullable=False)  # 'page_view', 'quote_submitted', etc.
#     metric_value = db.Column(db.Float, default=0.0)
#     additional_data = db.Column(db.JSON)  # Store extra context
#     created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

# DISABLED TO FIX DATABASE CONFLICTS
# class UniqueDailyVisit(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     anon_id = db.Column(db.String(100), nullable=False)
#     date = db.Column(db.Date, nullable=False)
#     section = db.Column(db.String(50), nullable=False)  # 'customer', 'partner', 'employee'
#     first_visit_time = db.Column(db.DateTime, default=db.func.current_timestamp())
#     
#     # Add unique constraint for daily visits
#     __table_args__ = (db.UniqueConstraint('date', 'section', 'anon_id', name='unique_daily_visit_constraint'),)

# Temporarily disabled to fix database conflicts
# class UsageEvent(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     anon_id = db.Column(db.String(100), nullable=False)
#     date = db.Column(db.Date, nullable=False)
#     event_type = db.Column(db.String(50), nullable=False)
#     section = db.Column(db.String(50), nullable=False)
#     path = db.Column(db.String(200), nullable=False)
#     user_agent_hash = db.Column(db.String(100))
#     timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())
#     event_metadata = db.Column(db.JSON)  # Renamed from 'metadata' to avoid SQLAlchemy conflict

# DISABLED TO FIX DATABASE CONFLICTS
# class UsageDaily(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     date = db.Column(db.Date, nullable=False)
#     section = db.Column(db.String(50), nullable=False)
#     unique_visitors = db.Column(db.Integer, default=0)
#     pageviews = db.Column(db.Integer, default=0)

# Discount Code Model
class DiscountCode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    discount_percentage = db.Column(db.Float, nullable=False)
    active = db.Column(db.Boolean, default=True)
    usage_limit = db.Column(db.Integer)
    usage_count = db.Column(db.Integer, default=0)
    expires_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

# Inventory Models
class InventoryItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50), nullable=False)  # materials, inks, equipment, supplies
    unit = db.Column(db.String(20), nullable=False)  # sqft, gallons, pieces, etc
    
    # Stock levels
    current_stock = db.Column(db.Float, default=0.0)
    min_stock = db.Column(db.Float, nullable=False)  # Reorder point
    max_stock = db.Column(db.Float)  # Maximum stock level
    
    # Cost information
    cost_per_unit = db.Column(db.Float, nullable=False)
    supplier = db.Column(db.String(100))
    supplier_sku = db.Column(db.String(50))
    lead_time_days = db.Column(db.Integer, default=7)
    
    # Tracking
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    last_updated = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    # Relationships
    transactions = db.relationship('InventoryTransaction', backref='item', lazy=True)

class InventoryTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_item.id'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # 'add', 'remove', 'adjust', 'usage'
    quantity = db.Column(db.Float, nullable=False)
    reference_type = db.Column(db.String(20))  # 'order', 'adjustment', 'purchase', etc.
    reference_id = db.Column(db.String(50))  # Order number, PO number, etc.
    notes = db.Column(db.Text)
    stock_after = db.Column(db.Float, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('crm_users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

# CRM Models
class CRMUser(db.Model):
    __tablename__ = 'crm_users'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    is_active = db.Column(db.Boolean, default=True)
    role = db.Column(db.String(50), default='sales_rep')  # sales_rep, manager, admin
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

class CRMLead(db.Model):
    __tablename__ = 'crmlead'
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    company = db.Column(db.String(100))
    source = db.Column(db.String(50))  # website, referral, trade_show, etc.
    status = db.Column(db.String(20), default='new')  # new, contacted, qualified, converted, lost
    industry = db.Column(db.String(100))
    estimated_value = db.Column(db.Float)
    next_follow_up = db.Column(db.Date)
    notes = db.Column(db.Text)
    assigned_to = db.Column(db.String(50), nullable=True)  # Changed to String to fix deployment
    
    # Automation fields
    lead_score = db.Column(db.Integer, default=0)
    engagement_score = db.Column(db.Integer, default=0)
    last_activity = db.Column(db.DateTime)
    auto_assigned = db.Column(db.Boolean, default=False)
    
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    converted_at = db.Column(db.DateTime)
    converted_to_customer = db.Column(db.Boolean, default=False)
    
    # Relationships
    interactions = db.relationship('CRMInteraction', backref='lead', lazy=True)

class CRMDeal(db.Model):
    __tablename__ = 'crmdeal'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'))
    lead_id = db.Column(db.Integer, db.ForeignKey('crmlead.id'))
    stage = db.Column(db.String(20), default='prospecting')  # prospecting, proposal, negotiation, closed_won, closed_lost
    value = db.Column(db.Float, nullable=False)
    estimated_value = db.Column(db.Float, nullable=False)
    actual_value = db.Column(db.Float)
    probability = db.Column(db.Float, default=10.0)  # 0-100%
    expected_close_date = db.Column(db.Date)
    actual_close_date = db.Column(db.Date)
    description = db.Column(db.Text)
    assigned_to = db.Column(db.String(50), nullable=True)  # Changed to String to fix deployment
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    # Relationships
    customer = db.relationship('Customer', backref='deals', lazy=True)
    lead = db.relationship('CRMLead', backref='deals', lazy=True)
    tasks = db.relationship('CRMTask', backref='deal', lazy=True)

class CRMTask(db.Model):
    __tablename__ = 'crm_tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    task_type = db.Column(db.String(50))  # call, email, meeting, follow_up, demo
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, urgent
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, completed, cancelled
    due_date = db.Column(db.DateTime)
    completed_date = db.Column(db.DateTime)
    
    # Associations
    deal_id = db.Column(db.Integer, db.ForeignKey('crmdeal.id'))
    lead_id = db.Column(db.Integer, db.ForeignKey('crmlead.id'))
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'))
    
    assigned_to = db.Column(db.String(50), nullable=True)  # Changed to String to fix deployment
    created_by = db.Column(db.Integer, db.ForeignKey('crm_users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    # Relationships
    lead = db.relationship('CRMLead', backref='tasks', lazy=True)
    customer = db.relationship('Customer', backref='tasks', lazy=True)

class CRMInteraction(db.Model):
    __tablename__ = 'crm_interactions'
    id = db.Column(db.Integer, primary_key=True)
    interaction_type = db.Column(db.String(50), nullable=False)  # call, email, meeting, note
    subject = db.Column(db.String(200))
    description = db.Column(db.Text, nullable=False)
    interaction_date = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    # Associations
    lead_id = db.Column(db.Integer, db.ForeignKey('crmlead.id'))
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'))
    deal_id = db.Column(db.Integer, db.ForeignKey('crmdeal.id'))
    
    created_by = db.Column(db.Integer, db.ForeignKey('crm_users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    # Relationships
    customer = db.relationship('Customer', backref='interactions', lazy=True)
    deal = db.relationship('CRMDeal', backref='interactions', lazy=True)

# ============================================
# ANALYTICS AND SYSTEM MODELS
# ============================================

class CalculatorSettings(db.Model):
    __tablename__ = 'calculator_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    calculator_name = db.Column(db.String(100), unique=True, nullable=False)
    display_name = db.Column(db.String(200), nullable=False)
    enabled_for_customers = db.Column(db.Boolean, default=True)
    enabled_for_partners = db.Column(db.Boolean, default=True)
    enabled_for_employees = db.Column(db.Boolean, default=True)
    description = db.Column(db.String(500))
    sort_order = db.Column(db.Integer, default=0)