from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import (db, Order, OrderItem, Payment, Invoice, Restaurant,
                      OrderStatus, TableStatus, PaymentMethod)
from datetime import datetime
import uuid

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")


def compute_totals(order, inter_state=False):
    items = [i for i in order.items if i.status.value != "CANCELLED"]
    sub = sum(i.line_subtotal for i in items)
    discount = float(order.discount_amount or 0)
    svc = float(order.service_charge or 0)
    taxable = sub - discount + svc
    if inter_state:
        igst = round(taxable * sum(i.tax_rate for i in items) / len(items) / 100 if items else 0, 2)
        cgst = sgst = 0
    else:
        # simple split: half/half
        total_tax = round(sum(i.line_tax for i in items), 2)
        cgst = sgst = round(total_tax / 2, 2)
        igst = 0
    tax_total = cgst + sgst + igst
    grand = round(sub - discount + svc + tax_total, 2)
    paid = sum(p.amount for p in order.payments)
    balance = round(grand - paid, 2)
    return dict(sub=sub, discount=discount, svc=svc, cgst=cgst, sgst=sgst, igst=igst,
                tax_total=tax_total, grand=grand, paid=paid, balance=balance, items=items)


@billing_bp.route("/<order_id>")
@login_required
def index(order_id):
    order = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    rest  = Restaurant.query.get(current_user.restaurant_id)
    inter_state = request.args.get("inter_state") == "1"
    totals = compute_totals(order, inter_state)
    payment_methods = [m.value for m in PaymentMethod]
    return render_template("billing/index.html",
        order=order, rest=rest, totals=totals,
        inter_state=inter_state, payment_methods=payment_methods)


@billing_bp.route("/<order_id>/add-payment", methods=["POST"])
@login_required
def add_payment(order_id):
    order = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    if order.status == OrderStatus.COMPLETED:
        flash("Order already completed.", "error")
        return redirect(url_for("billing.index", order_id=order_id))
    amount = float(request.form.get("amount", 0) or 0)
    method = request.form.get("method", "CASH")
    if amount > 0:
        p = Payment(id=uuid.uuid4().hex, restaurant_id=order.restaurant_id,
                    order_id=order.id, method=PaymentMethod[method], amount=amount,
                    reference=request.form.get("reference", "").strip() or None)
        db.session.add(p)
        db.session.commit()
        flash(f"₹{amount:,.0f} {method} payment recorded.", "success")
    return redirect(url_for("billing.index", order_id=order_id))


@billing_bp.route("/<order_id>/remove-payment/<pay_id>", methods=["POST"])
@login_required
def remove_payment(order_id, pay_id):
    p = Payment.query.filter_by(id=pay_id, order_id=order_id).first_or_404()
    db.session.delete(p)
    db.session.commit()
    flash("Payment removed.", "success")
    return redirect(url_for("billing.index", order_id=order_id))


@billing_bp.route("/<order_id>/finalize", methods=["POST"])
@login_required
def finalize(order_id):
    order = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    inter_state = request.form.get("inter_state") == "1"
    totals = compute_totals(order, inter_state)

    if totals["balance"] > 0.01:
        flash(f"₹{totals['balance']:,.2f} still unpaid. Add payment first.", "error")
        return redirect(url_for("billing.index", order_id=order_id))

    # Generate invoice number
    rest = Restaurant.query.get(current_user.restaurant_id)
    from datetime import date
    fy_year = date.today().year if date.today().month >= 4 else date.today().year - 1
    fy = f"{fy_year}-{str(fy_year+1)[-2:]}"
    inv_num = f"{rest.invoice_prefix}/{fy}/{rest.next_invoice_seq:05d}"
    rest.next_invoice_seq += 1

    inv = Invoice(
        id=uuid.uuid4().hex, restaurant_id=order.restaurant_id,
        order_id=order.id, invoice_number=inv_num,
        sub_total=totals["sub"], discount=totals["discount"],
        cgst=totals["cgst"], sgst=totals["sgst"], igst=totals["igst"],
        service_charge=totals["svc"], total=totals["grand"],
    )
    db.session.add(inv)

    # Update order
    order.status        = OrderStatus.COMPLETED
    order.total         = totals["grand"]
    order.sub_total     = totals["sub"]
    order.tax_amount    = totals["tax_total"]
    order.completed_at  = datetime.utcnow()

    # Free the table
    if order.table_id:
        from ..models import Table
        tbl = Table.query.get(order.table_id)
        if tbl:
            tbl.status = TableStatus.FREE

    # Update customer loyalty
    if order.customer_id:
        from ..models import Customer
        cust = Customer.query.get(order.customer_id)
        if cust:
            points = int(totals["grand"] / 100) * (rest.loyalty_points_per_100 or 1)
            cust.loyalty_points += points
            cust.total_orders   += 1
            cust.total_spend    += totals["grand"]
            cust.last_visit_at   = datetime.utcnow()

    db.session.commit()
    flash(f"🎉 Invoice {inv_num} generated!", "success")
    return redirect(url_for("billing.invoice", order_id=order_id))


@billing_bp.route("/<order_id>/invoice")
@login_required
def invoice(order_id):
    order = Order.query.filter_by(id=order_id, restaurant_id=current_user.restaurant_id).first_or_404()
    rest  = Restaurant.query.get(current_user.restaurant_id)
    totals = compute_totals(order)
    return render_template("billing/invoice.html", order=order, rest=rest, totals=totals)
