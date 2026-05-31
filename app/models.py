from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import uuid, enum

db = SQLAlchemy()

# ── Enums ──────────────────────────────────────────────────
class UserRole(enum.Enum):
    OWNER   = "OWNER"
    MANAGER = "MANAGER"
    CASHIER = "CASHIER"
    WAITER  = "WAITER"
    KITCHEN = "KITCHEN"

class OrderStatus(enum.Enum):
    DRAFT     = "DRAFT"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY     = "READY"
    SERVED    = "SERVED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class OrderType(enum.Enum):
    DINE_IN  = "DINE_IN"
    TAKEAWAY = "TAKEAWAY"
    DELIVERY = "DELIVERY"

class OrderItemStatus(enum.Enum):
    PENDING   = "PENDING"
    PREPARING = "PREPARING"
    READY     = "READY"
    SERVED    = "SERVED"
    CANCELLED = "CANCELLED"

class TableStatus(enum.Enum):
    FREE     = "FREE"
    OCCUPIED = "OCCUPIED"
    BILLED   = "BILLED"
    RESERVED = "RESERVED"
    CLEANING = "CLEANING"

class FoodType(enum.Enum):
    VEG    = "VEG"
    NONVEG = "NONVEG"
    EGG    = "EGG"
    VEGAN  = "VEGAN"

class PaymentMethod(enum.Enum):
    CASH   = "CASH"
    CARD   = "CARD"
    UPI    = "UPI"
    WALLET = "WALLET"
    CREDIT = "CREDIT"
    OTHER  = "OTHER"

class LeadStatus(enum.Enum):
    NEW       = "NEW"
    CONTACTED = "CONTACTED"
    QUALIFIED = "QUALIFIED"
    PROPOSAL  = "PROPOSAL"
    WON       = "WON"
    LOST      = "LOST"

class TaskPriority(enum.Enum):
    LOW    = "LOW"
    MEDIUM = "MEDIUM"
    HIGH   = "HIGH"
    URGENT = "URGENT"

class TaskStatus(enum.Enum):
    PENDING     = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    DONE        = "DONE"
    CANCELLED   = "CANCELLED"

# ── Helper ─────────────────────────────────────────────────
def new_id():
    return uuid.uuid4().hex

# ── Models ─────────────────────────────────────────────────

class Restaurant(db.Model):
    __tablename__ = "restaurants"
    id               = db.Column(db.String, primary_key=True, default=new_id)
    name             = db.Column(db.String(200), nullable=False)
    legal_name       = db.Column(db.String(200))
    gst_number       = db.Column(db.String(20))
    fssai_number     = db.Column(db.String(20))
    email            = db.Column(db.String(200))
    phone            = db.Column(db.String(20))
    address          = db.Column(db.Text)
    city             = db.Column(db.String(100))
    state            = db.Column(db.String(100))
    pincode          = db.Column(db.String(10))
    currency         = db.Column(db.String(10), default="INR")
    invoice_prefix   = db.Column(db.String(20), default="INV")
    next_invoice_seq = db.Column(db.Integer, default=1)
    next_order_seq   = db.Column(db.Integer, default=1)
    service_charge_pct = db.Column(db.Float, default=0.0)
    loyalty_points_per_100 = db.Column(db.Integer, default=1)
    active           = db.Column(db.Boolean, default=True)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    users      = db.relationship("User",      back_populates="restaurant", lazy="dynamic")
    categories = db.relationship("Category",  back_populates="restaurant", lazy="dynamic")
    sections   = db.relationship("Section",   back_populates="restaurant", lazy="dynamic")
    orders     = db.relationship("Order",     back_populates="restaurant", lazy="dynamic")
    customers  = db.relationship("Customer",  back_populates="restaurant", lazy="dynamic")
    stock_items= db.relationship("StockItem", back_populates="restaurant", lazy="dynamic")
    leads      = db.relationship("Lead",      back_populates="restaurant", lazy="dynamic")
    tasks      = db.relationship("Task",      back_populates="restaurant", lazy="dynamic")
    feedbacks  = db.relationship("Feedback",  back_populates="restaurant", lazy="dynamic")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    email         = db.Column(db.String(200), nullable=False)
    password_hash = db.Column(db.String(500), nullable=False)
    name          = db.Column(db.String(200), nullable=False)
    phone         = db.Column(db.String(20))
    role          = db.Column(db.Enum(UserRole), default=UserRole.WAITER)
    active        = db.Column(db.Boolean, default=True)
    last_login_at = db.Column(db.DateTime)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="users")

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    @property
    def role_label(self):
        return self.role.value.capitalize() if self.role else "—"


class Category(db.Model):
    __tablename__ = "categories"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    name          = db.Column(db.String(100), nullable=False)
    description   = db.Column(db.Text)
    sort_order    = db.Column(db.Integer, default=0)
    active        = db.Column(db.Boolean, default=True)

    restaurant = db.relationship("Restaurant", back_populates="categories")
    items      = db.relationship("MenuItem", back_populates="category", lazy="dynamic")


class MenuItem(db.Model):
    __tablename__ = "menu_items"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    category_id   = db.Column(db.String, db.ForeignKey("categories.id"), nullable=False)
    name          = db.Column(db.String(200), nullable=False)
    description   = db.Column(db.Text)
    base_price    = db.Column(db.Float, nullable=False, default=0)
    tax_rate      = db.Column(db.Float, default=5)
    food_type     = db.Column(db.Enum(FoodType), default=FoodType.VEG)
    available     = db.Column(db.Boolean, default=True)
    is_recommended= db.Column(db.Boolean, default=False)
    sort_order    = db.Column(db.Integer, default=0)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    category    = db.relationship("Category", back_populates="items")
    order_items = db.relationship("OrderItem", back_populates="menu_item", lazy="dynamic")


class Section(db.Model):
    __tablename__ = "sections"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    name          = db.Column(db.String(100), nullable=False)
    sort_order    = db.Column(db.Integer, default=0)

    restaurant = db.relationship("Restaurant", back_populates="sections")
    tables     = db.relationship("Table", back_populates="section", lazy="dynamic")


class Table(db.Model):
    __tablename__ = "tables"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    section_id    = db.Column(db.String, db.ForeignKey("sections.id"), nullable=False)
    name          = db.Column(db.String(50), nullable=False)
    capacity      = db.Column(db.Integer, default=4)
    status        = db.Column(db.Enum(TableStatus), default=TableStatus.FREE)
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    section = db.relationship("Section", back_populates="tables")
    orders  = db.relationship("Order", back_populates="table", lazy="dynamic")

    @property
    def active_order(self):
        return self.orders.filter(
            Order.status.in_([OrderStatus.DRAFT, OrderStatus.CONFIRMED,
                               OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED])
        ).first()


class Customer(db.Model):
    __tablename__ = "customers"
    id             = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id  = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    phone          = db.Column(db.String(20), nullable=False)
    name           = db.Column(db.String(200))
    email          = db.Column(db.String(200))
    gst_number     = db.Column(db.String(20))
    address        = db.Column(db.Text)
    dob            = db.Column(db.Date)
    anniversary    = db.Column(db.Date)
    loyalty_points = db.Column(db.Integer, default=0)
    total_orders   = db.Column(db.Integer, default=0)
    total_spend    = db.Column(db.Float, default=0)
    last_visit_at  = db.Column(db.DateTime)
    active         = db.Column(db.Boolean, default=True)
    notes          = db.Column(db.Text)
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="customers")
    orders     = db.relationship("Order",    back_populates="customer", lazy="dynamic")
    feedbacks  = db.relationship("Feedback", back_populates="customer", lazy="dynamic")

    @property
    def tier(self):
        s = self.total_spend or 0
        if s >= 100000: return ("💎", "Diamond", "#06b6d4")
        if s >= 25000:  return ("🥇", "Gold",    "#f59e0b")
        if s >= 5000:   return ("🥈", "Silver",  "#9ca3af")
        return ("🥉", "Bronze", "#cd7f32")


class Order(db.Model):
    __tablename__ = "orders"
    id              = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id   = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    order_number    = db.Column(db.String(20), nullable=False)
    type            = db.Column(db.Enum(OrderType), default=OrderType.DINE_IN)
    status          = db.Column(db.Enum(OrderStatus), default=OrderStatus.DRAFT)
    table_id        = db.Column(db.String, db.ForeignKey("tables.id"))
    customer_id     = db.Column(db.String, db.ForeignKey("customers.id"))
    created_by_id   = db.Column(db.String, db.ForeignKey("users.id"), nullable=False)
    guest_count     = db.Column(db.Integer, default=1)
    notes           = db.Column(db.Text)
    sub_total       = db.Column(db.Float, default=0)
    discount_amount = db.Column(db.Float, default=0)
    discount_reason = db.Column(db.String(200))
    service_charge  = db.Column(db.Float, default=0)
    tax_amount      = db.Column(db.Float, default=0)
    round_off       = db.Column(db.Float, default=0)
    total           = db.Column(db.Float, default=0)
    kot_printed_at  = db.Column(db.DateTime)
    billed_at       = db.Column(db.DateTime)
    completed_at    = db.Column(db.DateTime)
    cancelled_at    = db.Column(db.DateTime)
    cancel_reason   = db.Column(db.Text)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at      = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="orders")
    table      = db.relationship("Table",      back_populates="orders")
    customer   = db.relationship("Customer",   back_populates="orders")
    created_by = db.relationship("User")
    items      = db.relationship("OrderItem", back_populates="order", lazy="dynamic",
                                  cascade="all, delete-orphan")
    payments   = db.relationship("Payment",   back_populates="order", lazy="dynamic",
                                  cascade="all, delete-orphan")
    invoice    = db.relationship("Invoice",   back_populates="order",
                                  uselist=False, cascade="all, delete-orphan")
    feedbacks  = db.relationship("Feedback",  back_populates="order", lazy="dynamic")

    @property
    def balance(self):
        paid = sum(p.amount for p in self.payments)
        return round(self.total - paid, 2)

    @property
    def paid_amount(self):
        return sum(p.amount for p in self.payments)

    @property
    def elapsed_mins(self):
        return int((datetime.utcnow() - self.created_at).total_seconds() / 60)


class OrderItem(db.Model):
    __tablename__ = "order_items"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    order_id      = db.Column(db.String, db.ForeignKey("orders.id"), nullable=False)
    menu_item_id  = db.Column(db.String, db.ForeignKey("menu_items.id"), nullable=False)
    name_snapshot = db.Column(db.String(200), nullable=False)
    unit_price    = db.Column(db.Float, nullable=False)
    tax_rate      = db.Column(db.Float, default=5)
    quantity      = db.Column(db.Integer, default=1)
    notes         = db.Column(db.Text)
    status        = db.Column(db.Enum(OrderItemStatus), default=OrderItemStatus.PENDING)
    kot_printed   = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    order     = db.relationship("Order",    back_populates="items")
    menu_item = db.relationship("MenuItem", back_populates="order_items")

    @property
    def line_subtotal(self):
        return round(self.unit_price * self.quantity, 2)

    @property
    def line_tax(self):
        return round(self.line_subtotal * self.tax_rate / 100, 2)

    @property
    def line_total(self):
        return round(self.line_subtotal + self.line_tax, 2)


class Payment(db.Model):
    __tablename__ = "payments"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    order_id      = db.Column(db.String, db.ForeignKey("orders.id"), nullable=False)
    method        = db.Column(db.Enum(PaymentMethod), default=PaymentMethod.CASH)
    amount        = db.Column(db.Float, nullable=False)
    reference     = db.Column(db.String(200))
    received_at   = db.Column(db.DateTime, default=datetime.utcnow)

    order = db.relationship("Order", back_populates="payments")


class Invoice(db.Model):
    __tablename__ = "invoices"
    id             = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id  = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    order_id       = db.Column(db.String, db.ForeignKey("orders.id"), nullable=False, unique=True)
    invoice_number = db.Column(db.String(50), nullable=False)
    sub_total      = db.Column(db.Float, default=0)
    discount       = db.Column(db.Float, default=0)
    cgst           = db.Column(db.Float, default=0)
    sgst           = db.Column(db.Float, default=0)
    igst           = db.Column(db.Float, default=0)
    service_charge = db.Column(db.Float, default=0)
    round_off      = db.Column(db.Float, default=0)
    total          = db.Column(db.Float, default=0)
    issued_at      = db.Column(db.DateTime, default=datetime.utcnow)

    order = db.relationship("Order", back_populates="invoice")


class StockItem(db.Model):
    __tablename__ = "stock_items"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    name          = db.Column(db.String(200), nullable=False)
    unit          = db.Column(db.String(20), default="KG")
    current_qty   = db.Column(db.Float, default=0)
    min_qty       = db.Column(db.Float, default=0)
    cost_per_unit = db.Column(db.Float, default=0)
    active        = db.Column(db.Boolean, default=True)
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="stock_items")

    @property
    def status_info(self):
        c, m = self.current_qty or 0, self.min_qty or 0
        if c <= 0:   return ("🚨", "Out of Stock", "red")
        if c <= m:   return ("⚠️",  "Low Stock",    "amber")
        if c <= m*2: return ("📉", "Warning",       "yellow")
        return ("✓", "Good", "green")

    @property
    def stock_pct(self):
        c, m = self.current_qty or 0, max(self.min_qty or 1, 0.001)
        return min(100, round(c / max(m * 4, c * 1.2, 0.001) * 100))


class Feedback(db.Model):
    __tablename__ = "feedbacks"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    customer_id   = db.Column(db.String, db.ForeignKey("customers.id"))
    order_id      = db.Column(db.String, db.ForeignKey("orders.id"))
    rating        = db.Column(db.Integer, default=5)   # 1-5
    food_rating   = db.Column(db.Integer)
    service_rating= db.Column(db.Integer)
    comment       = db.Column(db.Text)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="feedbacks")
    customer   = db.relationship("Customer",   back_populates="feedbacks")
    order      = db.relationship("Order",      back_populates="feedbacks")


class Lead(db.Model):
    __tablename__ = "leads"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    name          = db.Column(db.String(200), nullable=False)
    phone         = db.Column(db.String(20))
    email         = db.Column(db.String(200))
    company       = db.Column(db.String(200))
    status        = db.Column(db.Enum(LeadStatus), default=LeadStatus.NEW)
    source        = db.Column(db.String(50), default="OTHER")
    value         = db.Column(db.Float, default=0)
    notes         = db.Column(db.Text)
    created_by_id = db.Column(db.String, db.ForeignKey("users.id"), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="leads")
    created_by = db.relationship("User")
    tasks      = db.relationship("Task", back_populates="lead", lazy="dynamic")


class Task(db.Model):
    __tablename__ = "tasks"
    id            = db.Column(db.String, primary_key=True, default=new_id)
    restaurant_id = db.Column(db.String, db.ForeignKey("restaurants.id"), nullable=False)
    title         = db.Column(db.String(300), nullable=False)
    description   = db.Column(db.Text)
    due_date      = db.Column(db.DateTime)
    status        = db.Column(db.Enum(TaskStatus), default=TaskStatus.PENDING)
    priority      = db.Column(db.Enum(TaskPriority), default=TaskPriority.MEDIUM)
    lead_id       = db.Column(db.String, db.ForeignKey("leads.id"))
    customer_id   = db.Column(db.String, db.ForeignKey("customers.id"))
    created_by_id = db.Column(db.String, db.ForeignKey("users.id"), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    restaurant = db.relationship("Restaurant", back_populates="tasks")
    lead       = db.relationship("Lead",  back_populates="tasks")
    created_by = db.relationship("User")

    @property
    def is_overdue(self):
        return (self.due_date and self.due_date < datetime.utcnow()
                and self.status.value not in ("DONE", "CANCELLED"))
