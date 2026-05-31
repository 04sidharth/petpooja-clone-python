from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..models import db, Order, OrderItem, OrderStatus, OrderType

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

@orders_bp.route("/")
@login_required
def index():
    rid    = current_user.restaurant_id
    status = request.args.get("status", "ALL")
    otype  = request.args.get("type",   "ALL")

    q = Order.query.filter_by(restaurant_id=rid)
    if status != "ALL":
        try: q = q.filter(Order.status == OrderStatus[status])
        except KeyError: pass
    if otype != "ALL":
        try: q = q.filter(Order.type == OrderType[otype])
        except KeyError: pass

    orders = q.order_by(Order.created_at.desc()).limit(100).all()
    return render_template("orders/index.html",
        orders=orders, status=status, otype=otype,
        statuses=["ALL"] + [s.value for s in OrderStatus],
        types=["ALL"] + [t.value for t in OrderType],
    )

@orders_bp.route("/<order_id>/cancel", methods=["POST"])
@login_required
def cancel(order_id):
    o = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    o.status = OrderStatus.CANCELLED
    db.session.commit()
    flash(f"Order #{o.order_number} cancelled.", "success")
    return redirect(url_for("orders.index"))


@orders_bp.route("/<order_id>/adjust", methods=["POST"])
@login_required
def adjust(order_id):
    o = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    o.discount_amount  = float(request.form.get("discount", 0) or 0)
    o.discount_reason  = request.form.get("discount_reason", "").strip() or None
    # Recalc
    items = [i for i in o.items if i.status.value != "CANCELLED"]
    sub   = round(sum(i.unit_price * i.quantity for i in items), 2)
    tax   = round(sum(i.unit_price * i.quantity * i.tax_rate / 100 for i in items), 2)
    o.sub_total  = sub
    o.tax_amount = tax
    o.total      = round(sub + tax + float(o.service_charge or 0) - float(o.discount_amount or 0), 2)
    db.session.commit()
    flash("Adjustments applied.", "success")
    inter = "1" if request.form.get("inter_state") else "0"
    return redirect(url_for("billing.index", order_id=order_id, inter_state=inter))
