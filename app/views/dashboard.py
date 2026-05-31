from flask import Blueprint, render_template
from flask_login import login_required, current_user
from ..models import db, Order, OrderStatus, StockItem, Customer, Table, TableStatus
from sqlalchemy import func
from datetime import datetime, date

dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/")
@login_required
def index():
    rid = current_user.restaurant_id
    today_start = datetime.combine(date.today(), datetime.min.time())

    # Today's sales
    today_stats = db.session.query(
        func.count(Order.id).label("orders"),
        func.coalesce(func.sum(Order.total), 0).label("revenue")
    ).filter(
        Order.restaurant_id == rid,
        Order.status == OrderStatus.COMPLETED,
        Order.created_at >= today_start
    ).first()

    # Active orders
    active_orders = Order.query.filter(
        Order.restaurant_id == rid,
        Order.status.in_([OrderStatus.DRAFT, OrderStatus.CONFIRMED, OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED])
    ).count()

    # Occupied tables
    occupied_tables = Table.query.filter(
        Table.restaurant_id == rid,
        Table.status.in_([TableStatus.OCCUPIED, TableStatus.BILLED])
    ).count()

    # Low stock
    low_stock = StockItem.query.filter(
        StockItem.restaurant_id == rid,
        StockItem.active == True,
        StockItem.current_qty <= StockItem.min_qty
    ).count()

    # Recent orders (last 10)
    recent_orders = Order.query.filter_by(restaurant_id=rid)\
        .order_by(Order.created_at.desc()).limit(10).all()

    # Top customers
    top_customers = Customer.query.filter_by(restaurant_id=rid, active=True)\
        .order_by(Customer.total_spend.desc()).limit(5).all()

    return render_template("dashboard/index.html",
        today_orders=today_stats.orders,
        today_revenue=float(today_stats.revenue),
        active_orders=active_orders,
        occupied_tables=occupied_tables,
        low_stock=low_stock,
        recent_orders=recent_orders,
        top_customers=top_customers,
    )
