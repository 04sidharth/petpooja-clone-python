from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, StockItem
import uuid

inventory_bp = Blueprint("inventory", __name__, url_prefix="/inventory")

@inventory_bp.route("/")
@login_required
def index():
    rid   = current_user.restaurant_id
    items = StockItem.query.filter_by(restaurant_id=rid, active=True)\
        .order_by(StockItem.name).all()
    return render_template("inventory/index.html", items=items)

@inventory_bp.route("/new", methods=["POST"])
@login_required
def new_item():
    f = request.form
    item = StockItem(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        name=f.get("name","").strip(),
        unit=f.get("unit","KG"),
        current_qty=float(f.get("current_qty",0)),
        min_qty=float(f.get("min_qty",0)),
        cost_per_unit=float(f.get("cost_per_unit",0)),
    )
    db.session.add(item); db.session.commit()
    flash(f"'{item.name}' added.", "success")
    return redirect(url_for("inventory.index"))

@inventory_bp.route("/<item_id>/adjust", methods=["POST"])
@login_required
def adjust(item_id):
    item = StockItem.query.filter_by(id=item_id, restaurant_id=current_user.restaurant_id).first_or_404()
    delta = float(request.form.get("qty", 0))
    item.current_qty = float(item.current_qty) + delta
    db.session.commit()
    flash(f"Stock updated for {item.name}.", "success")
    return redirect(url_for("inventory.index"))
