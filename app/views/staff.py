from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, User, UserRole
import uuid

staff_bp = Blueprint("staff", __name__, url_prefix="/staff")

ROLES = [r.value for r in UserRole]

@staff_bp.route("/")
@login_required
def index():
    staff = User.query.filter_by(restaurant_id=current_user.restaurant_id)\
        .order_by(User.role, User.name).all()
    return render_template("staff/index.html", staff=staff, roles=ROLES)


@staff_bp.route("/new", methods=["POST"])
@login_required
def new_staff():
    f = request.form
    email = f.get("email", "").strip().lower()
    if User.query.filter_by(restaurant_id=current_user.restaurant_id, email=email).first():
        flash("Email already exists.", "error")
        return redirect(url_for("staff.index"))
    u = User(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        email=email,
        name=f.get("name", "").strip(),
        phone=f.get("phone", "").strip() or None,
        role=UserRole[f.get("role", "WAITER")],
    )
    u.set_password(f.get("password", "staff123"))
    db.session.add(u)
    db.session.commit()
    flash(f"Staff member '{u.name}' added.", "success")
    return redirect(url_for("staff.index"))


@staff_bp.route("/<user_id>/toggle", methods=["POST"])
@login_required
def toggle(user_id):
    u = User.query.filter_by(id=user_id, restaurant_id=current_user.restaurant_id).first_or_404()
    if u.id == current_user.id:
        flash("Cannot deactivate yourself.", "error")
    else:
        u.active = not u.active
        db.session.commit()
        flash(f"{'Activated' if u.active else 'Deactivated'} {u.name}.", "success")
    return redirect(url_for("staff.index"))


@staff_bp.route("/<user_id>/reset-password", methods=["POST"])
@login_required
def reset_password(user_id):
    u = User.query.filter_by(id=user_id, restaurant_id=current_user.restaurant_id).first_or_404()
    new_pw = request.form.get("password", "").strip()
    if len(new_pw) >= 6:
        u.set_password(new_pw)
        db.session.commit()
        flash(f"Password reset for {u.name}.", "success")
    else:
        flash("Password must be at least 6 characters.", "error")
    return redirect(url_for("staff.index"))
