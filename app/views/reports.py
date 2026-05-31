from flask import Blueprint, render_template, request, make_response
from flask_login import login_required, current_user
from ..models import db, Order, OrderItem, OrderStatus, Customer, Payment
from sqlalchemy import func
from datetime import datetime, date, timedelta
import csv, io

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

@reports_bp.route("/")
@login_required
def index():
    rid    = current_user.restaurant_id
    from_s = request.args.get("from", (date.today() - timedelta(days=7)).isoformat())
    to_s   = request.args.get("to",   date.today().isoformat())

    try:
        from_dt = datetime.strptime(from_s, "%Y-%m-%d")
        to_dt   = datetime.strptime(to_s,   "%Y-%m-%d").replace(hour=23, minute=59, second=59)
    except ValueError:
        from_dt = datetime.combine(date.today() - timedelta(days=7), datetime.min.time())
        to_dt   = datetime.combine(date.today(), datetime.max.time())

    # Revenue & orders
    totals = db.session.query(
        func.count(Order.id).label("orders"),
        func.coalesce(func.sum(Order.total), 0).label("revenue"),
        func.coalesce(func.sum(Order.tax_amount), 0).label("tax"),
    ).filter(
        Order.restaurant_id == rid,
        Order.status == OrderStatus.COMPLETED,
        Order.created_at.between(from_dt, to_dt),
    ).first()

    avg_order = float(totals.revenue) / totals.orders if totals.orders else 0

    # Daily breakdown
    daily = db.session.query(
        func.date(Order.created_at).label("day"),
        func.count(Order.id).label("orders"),
        func.sum(Order.total).label("revenue"),
    ).filter(
        Order.restaurant_id == rid,
        Order.status == OrderStatus.COMPLETED,
        Order.created_at.between(from_dt, to_dt),
    ).group_by(func.date(Order.created_at)).order_by("day").all()

    # Payment mix
    payments = db.session.query(
        Payment.method,
        func.count(Payment.id).label("cnt"),
        func.sum(Payment.amount).label("total"),
    ).join(Order).filter(
        Order.restaurant_id == rid,
        Order.created_at.between(from_dt, to_dt),
    ).group_by(Payment.method).all()

    # Top customers
    top_customers = Customer.query.filter_by(restaurant_id=rid)\
        .order_by(Customer.total_spend.desc()).limit(10).all()

    return render_template("reports/index.html",
        from_s=from_s, to_s=to_s,
        totals=totals, avg_order=avg_order,
        daily=daily, payments=payments,
        top_customers=top_customers,
    )

@reports_bp.route("/export-csv")
@login_required
def export_csv():
    rid    = current_user.restaurant_id
    from_s = request.args.get("from", (date.today() - timedelta(days=7)).isoformat())
    to_s   = request.args.get("to",   date.today().isoformat())

    orders = Order.query.filter(
        Order.restaurant_id == rid,
        Order.status == OrderStatus.COMPLETED,
    ).order_by(Order.created_at.desc()).all()

    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(["Order#","Type","Total","Tax","Date","Status"])
    for o in orders:
        writer.writerow([o.order_number, o.type.value, float(o.total), float(o.tax_amount),
                         o.created_at.strftime("%Y-%m-%d %H:%M"), o.status.value])

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename=sales-report.csv"
    output.headers["Content-type"] = "text/csv"
    return output
