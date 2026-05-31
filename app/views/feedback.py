from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Feedback, Customer
import uuid

feedback_bp = Blueprint("feedback", __name__, url_prefix="/feedback")

@feedback_bp.route("/")
@login_required
def index():
    rid = current_user.restaurant_id
    feedbacks = Feedback.query.filter_by(restaurant_id=rid)\
        .order_by(Feedback.created_at.desc()).limit(100).all()
    avg = 0
    if feedbacks:
        avg = round(sum(f.rating for f in feedbacks) / len(feedbacks), 1)
    return render_template("feedback/index.html", feedbacks=feedbacks, avg=avg)


@feedback_bp.route("/new", methods=["POST"])
@login_required
def new_feedback():
    f = request.form
    phone = f.get("phone", "").strip()
    customer = Customer.query.filter_by(restaurant_id=current_user.restaurant_id, phone=phone).first() if phone else None
    fb = Feedback(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        customer_id=customer.id if customer else None,
        rating=int(f.get("rating", 5)),
        food_rating=int(f.get("food_rating")) if f.get("food_rating") else None,
        service_rating=int(f.get("service_rating")) if f.get("service_rating") else None,
        comment=f.get("comment", "").strip() or None,
    )
    db.session.add(fb)
    db.session.commit()
    flash("Feedback recorded.", "success")
    return redirect(url_for("feedback.index"))
