from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from ..models import db, Section, Table, TableStatus
import uuid

tables_bp = Blueprint("tables", __name__, url_prefix="/tables")

@tables_bp.route("/")
@login_required
def index():
    rid      = current_user.restaurant_id
    sections = Section.query.filter_by(restaurant_id=rid)\
        .order_by(Section.sort_order).all()
    return render_template("tables/index.html", sections=sections,
        statuses=[s.value for s in TableStatus])

@tables_bp.route("/section/new", methods=["POST"])
@login_required
def new_section():
    name = request.form.get("name", "").strip()
    if name:
        s = Section(id=uuid.uuid4().hex, restaurant_id=current_user.restaurant_id,
                    name=name, sort_order=int(request.form.get("sort_order", 0)))
        db.session.add(s)
        db.session.commit()
        flash(f"Section '{name}' created.", "success")
    return redirect(url_for("tables.index"))

@tables_bp.route("/new", methods=["POST"])
@login_required
def new_table():
    t = Table(
        id=uuid.uuid4().hex,
        restaurant_id=current_user.restaurant_id,
        section_id=request.form.get("section_id"),
        name=request.form.get("name", "").strip(),
        capacity=int(request.form.get("capacity", 4)),
    )
    db.session.add(t)
    db.session.commit()
    flash(f"Table '{t.name}' added.", "success")
    return redirect(url_for("tables.index"))

@tables_bp.route("/<table_id>/status", methods=["POST"])
@login_required
def update_status(table_id):
    t = Table.query.filter_by(id=table_id, restaurant_id=current_user.restaurant_id).first_or_404()
    new_status = request.form.get("status")
    try:
        t.status = TableStatus[new_status]
        db.session.commit()
    except KeyError:
        pass
    return redirect(url_for("tables.index"))
