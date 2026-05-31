from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Customer
import uuid

customers_bp = Blueprint("customers", __name__, url_prefix="/customers")

@customers_bp.route("/")
@login_required
def index():
    rid    = current_user.restaurant_id
    search = request.args.get("q", "")
    q = Customer.query.filter_by(restaurant_id=rid, active=True)
    if search:
        q = q.filter(
            (Customer.name.ilike(f"%{search}%")) |
            (Customer.phone.ilike(f"%{search}%")) |
            (Customer.email.ilike(f"%{search}%"))
        )
    customers = q.order_by(Customer.total_spend.desc()).all()
    return render_template("customers/index.html", customers=customers, search=search)

@customers_bp.route("/new", methods=["POST"])
@login_required
def new_customer():
    c = Customer(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        phone=request.form.get("phone", "").strip(),
        name=request.form.get("name", "").strip() or None,
        email=request.form.get("email", "").strip() or None,
    )
    db.session.add(c)
    db.session.commit()
    flash("Customer added.", "success")
    return redirect(url_for("customers.index"))
