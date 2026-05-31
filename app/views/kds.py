from flask import Blueprint, render_template, request, redirect, url_for, jsonify
from flask_login import login_required, current_user
from ..models import db, Order, OrderItem, OrderStatus, OrderItemStatus
from datetime import datetime

kds_bp = Blueprint("kds", __name__, url_prefix="/kds")

ACTIVE_STATUSES = [OrderStatus.CONFIRMED, OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED]

@kds_bp.route("/")
@login_required
def index():
    rid = current_user.restaurant_id
    orders = (Order.query
              .filter(Order.restaurant_id == rid,
                      Order.status.in_(ACTIVE_STATUSES))
              .order_by(Order.created_at.asc())
              .all())
    # Only show orders that have non-served items
    tickets = [o for o in orders if
               o.items.filter(OrderItem.status.in_([OrderItemStatus.PENDING,
                                                    OrderItemStatus.PREPARING,
                                                    OrderItemStatus.READY])).count() > 0]
    return render_template("kds/index.html", tickets=tickets, now=datetime.utcnow())


@kds_bp.route("/item/<item_id>/status", methods=["POST"])
@login_required
def update_item(item_id):
    item = OrderItem.query.get_or_404(item_id)
    # Verify belongs to restaurant
    if item.order.restaurant_id != current_user.restaurant_id:
        return "Forbidden", 403
    new_status = request.form.get("status")
    try:
        item.status = OrderItemStatus[new_status]
        db.session.commit()
        # If all items ready → update order status
        order = item.order
        all_items = list(order.items)
        active = [i for i in all_items if i.status not in (OrderItemStatus.SERVED, OrderItemStatus.CANCELLED)]
        if all(i.status == OrderItemStatus.READY for i in active):
            order.status = OrderStatus.READY
            db.session.commit()
        elif any(i.status == OrderItemStatus.PREPARING for i in active):
            order.status = OrderStatus.PREPARING
            db.session.commit()
    except KeyError:
        pass
    return redirect(url_for("kds.index"))
