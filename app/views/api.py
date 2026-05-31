"""Lightweight JSON API for dynamic page interactions."""
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from ..models import db, MenuItem, Order, OrderStatus, Table, TableStatus

api_bp = Blueprint("api", __name__, url_prefix="/api")

@api_bp.route("/menu-items")
@login_required
def menu_items():
    rid  = current_user.restaurant_id
    cat  = request.args.get("category")
    q    = MenuItem.query.filter_by(restaurant_id=rid, available=True)
    if cat:
        q = q.filter_by(category_id=cat)
    items = q.order_by(MenuItem.sort_order).all()
    return jsonify([{
        "id": i.id, "name": i.name, "price": float(i.base_price),
        "tax_rate": float(i.tax_rate), "food_type": i.food_type.value,
        "category_id": i.category_id,
    } for i in items])

@api_bp.route("/tables")
@login_required
def tables():
    from ..models import Section
    sections = Section.query.filter_by(restaurant_id=current_user.restaurant_id).all()
    result = []
    for sec in sections:
        for t in sec.tables:
            result.append({
                "id": t.id, "name": t.name, "capacity": t.capacity,
                "status": t.status.value, "section": sec.name,
            })
    return jsonify(result)

@api_bp.route("/dashboard-stats")
@login_required
def dashboard_stats():
    rid = current_user.restaurant_id
    active = Order.query.filter(
        Order.restaurant_id == rid,
        Order.status.in_([OrderStatus.DRAFT, OrderStatus.CONFIRMED, OrderStatus.PREPARING])
    ).count()
    occupied = Table.query.filter(
        Table.restaurant_id == rid,
        Table.status.in_([TableStatus.OCCUPIED, TableStatus.BILLED])
    ).count()
    return jsonify({"active_orders": active, "occupied_tables": occupied})
