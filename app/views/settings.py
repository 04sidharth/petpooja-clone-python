from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Restaurant, User

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")

@settings_bp.route("/")
@login_required
def index():
    rest = Restaurant.query.get(current_user.restaurant_id)
    return render_template("settings/index.html", rest=rest)


@settings_bp.route("/update", methods=["POST"])
@login_required
def update():
    rest = Restaurant.query.get(current_user.restaurant_id)
    f = request.form
    rest.name                   = f.get("name", rest.name).strip()
    rest.legal_name             = f.get("legal_name", "").strip() or None
    rest.gst_number             = f.get("gst_number", "").strip() or None
    rest.fssai_number           = f.get("fssai_number", "").strip() or None
    rest.phone                  = f.get("phone", "").strip() or None
    rest.address                = f.get("address", "").strip() or None
    rest.city                   = f.get("city", "").strip() or None
    rest.state                  = f.get("state", "").strip() or None
    rest.pincode                = f.get("pincode", "").strip() or None
    rest.invoice_prefix         = f.get("invoice_prefix", "INV").strip() or "INV"
    rest.service_charge_pct     = float(f.get("service_charge_pct", 0) or 0)
    rest.loyalty_points_per_100 = int(f.get("loyalty_points_per_100", 1) or 1)
    db.session.commit()
    flash("Settings saved.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/profile", methods=["POST"])
@login_required
def profile():
    user = User.query.get(current_user.id)
    user.name  = request.form.get("name", user.name).strip()
    user.phone = request.form.get("phone", "").strip() or None
    new_pw = request.form.get("new_password", "").strip()
    if new_pw and len(new_pw) >= 6:
        user.set_password(new_pw)
        flash("Password updated.", "success")
    db.session.commit()
    flash("Profile saved.", "success")
    return redirect(url_for("settings.index"))
