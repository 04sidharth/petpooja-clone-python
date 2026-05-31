from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..models import (db, Order, OrderItem, MenuItem, Category, Section, Table,
                      OrderStatus, OrderType, TableStatus, OrderItemStatus, Restaurant, Customer)
from datetime import datetime
import uuid

pos_bp = Blueprint("pos", __name__, url_prefix="/pos")


def recalc(order):
    items = [i for i in order.items if i.status.value != "CANCELLED"]
    sub  = round(sum(i.line_subtotal for i in items), 2)
    tax  = round(sum(i.line_tax      for i in items), 2)
    svc  = float(order.service_charge or 0)
    disc = float(order.discount_amount or 0)
    order.sub_total   = sub
    order.tax_amount  = tax
    order.service_charge = svc
    order.total       = round(sub + tax + svc - disc, 2)


@pos_bp.route("/")
@login_required
def index():
    rid        = current_user.restaurant_id
    categories = Category.query.filter_by(restaurant_id=rid, active=True).order_by(Category.sort_order).all()
    all_items  = MenuItem.query.filter_by(restaurant_id=rid, available=True).order_by(MenuItem.sort_order).all()
    sections   = Section.query.filter_by(restaurant_id=rid).order_by(Section.sort_order).all()
    return render_template("pos/index.html",
        categories=categories, all_items=all_items, sections=sections)


@pos_bp.route("/order/<order_id>")
@login_required
def edit_order(order_id):
    order      = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    rid        = current_user.restaurant_id
    categories = Category.query.filter_by(restaurant_id=rid, active=True).order_by(Category.sort_order).all()
    all_items  = MenuItem.query.filter_by(restaurant_id=rid, available=True).order_by(MenuItem.sort_order).all()
    sections   = Section.query.filter_by(restaurant_id=rid).order_by(Section.sort_order).all()
    return render_template("pos/index.html",
        categories=categories, all_items=all_items, sections=sections, order=order)


@pos_bp.route("/create-order", methods=["POST"])
@login_required
def create_order():
    rid        = current_user.restaurant_id
    order_type = request.form.get("order_type", "DINE_IN")
    table_id   = request.form.get("table_id") or None
    cust_phone = request.form.get("customer_phone", "").strip()
    guest_ct   = int(request.form.get("guest_count", 1) or 1)
    note       = request.form.get("notes", "").strip() or None

    # Customer lookup/create
    customer_id = None
    if cust_phone:
        cust = Customer.query.filter_by(restaurant_id=rid, phone=cust_phone).first()
        if not cust:
            cust = Customer(id=uuid.uuid4().hex, restaurant_id=rid, phone=cust_phone)
            db.session.add(cust)
            db.session.flush()
        customer_id = cust.id

    rest = Restaurant.query.get(rid)
    order_num = str(rest.next_order_seq).zfill(5)
    rest.next_order_seq += 1

    order = Order(
        id=uuid.uuid4().hex,
        restaurant_id=rid,
        order_number=order_num,
        type=OrderType[order_type],
        status=OrderStatus.CONFIRMED,
        table_id=table_id,
        customer_id=customer_id,
        created_by_id=current_user.id,
        guest_count=guest_ct,
        notes=note,
    )
    db.session.add(order)
    db.session.flush()

    item_ids = request.form.getlist("item_id")
    qtys     = request.form.getlist("qty")
    for item_id, qty_str in zip(item_ids, qtys):
        qty = int(qty_str or 1)
        if qty <= 0: continue
        mi = MenuItem.query.get(item_id)
        if not mi: continue
        oi = OrderItem(
            id=uuid.uuid4().hex, order_id=order.id,
            menu_item_id=mi.id, name_snapshot=mi.name,
            unit_price=mi.base_price, tax_rate=mi.tax_rate,
            quantity=qty, status=OrderItemStatus.PENDING,
        )
        db.session.add(oi)

    recalc(order)
    if table_id:
        tbl = Table.query.get(table_id)
        if tbl: tbl.status = TableStatus.OCCUPIED

    db.session.commit()
    flash(f"Order #{order_num} created!", "success")
    return redirect(url_for("billing.index", order_id=order.id))


@pos_bp.route("/order/<order_id>/send-kot", methods=["POST"])
@login_required
def send_kot(order_id):
    order = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    for item in order.items:
        if item.status == OrderItemStatus.PENDING:
            item.status = OrderItemStatus.PREPARING
            item.kot_printed = True
    order.status       = OrderStatus.PREPARING
    order.kot_printed_at = datetime.utcnow()
    db.session.commit()
    flash("KOT sent to kitchen!", "success")
    return redirect(url_for("billing.index", order_id=order_id))


@pos_bp.route("/order/<order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id):
    order = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = datetime.utcnow()
    order.cancel_reason = request.form.get("reason", "")
    if order.table_id:
        tbl = Table.query.get(order.table_id)
        if tbl: tbl.status = TableStatus.FREE
    db.session.commit()
    flash("Order cancelled.", "success")
    return redirect(url_for("orders.index"))
