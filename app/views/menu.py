from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Category, MenuItem, FoodType
import uuid

menu_bp = Blueprint("menu", __name__, url_prefix="/menu")

@menu_bp.route("/")
@login_required
def index():
    rid        = current_user.restaurant_id
    categories = Category.query.filter_by(restaurant_id=rid)\
        .order_by(Category.sort_order).all()
    items      = MenuItem.query.filter_by(restaurant_id=rid)\
        .order_by(MenuItem.category_id, MenuItem.sort_order).all()
    return render_template("menu/index.html", categories=categories, items=items,
        food_types=[f.value for f in FoodType])

@menu_bp.route("/category/new", methods=["POST"])
@login_required
def new_category():
    c = Category(id=uuid.uuid4().hex, restaurant_id=current_user.restaurant_id,
                 name=request.form.get("name","").strip())
    db.session.add(c); db.session.commit()
    flash("Category added.", "success")
    return redirect(url_for("menu.index"))

@menu_bp.route("/item/new", methods=["POST"])
@login_required
def new_item():
    f = request.form
    item = MenuItem(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        category_id=f.get("category_id"),
        name=f.get("name","").strip(),
        description=f.get("description","").strip() or None,
        base_price=float(f.get("base_price", 0)),
        tax_rate=float(f.get("tax_rate", 5)),
        food_type=FoodType[f.get("food_type","VEG")],
    )
    db.session.add(item); db.session.commit()
    flash(f"'{item.name}' added to menu.", "success")
    return redirect(url_for("menu.index"))

@menu_bp.route("/item/<item_id>/toggle", methods=["POST"])
@login_required
def toggle_item(item_id):
    item = MenuItem.query.filter_by(id=item_id, restaurant_id=current_user.restaurant_id).first_or_404()
    item.available = not item.available
    db.session.commit()
    return redirect(url_for("menu.index"))
